from datetime import timedelta
from decimal import Decimal

from django.core.paginator import Paginator
from django.db.models import Q
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.db import connection
from django.urls import reverse
from django.utils import timezone

from apps.core.tests.ledger import unguarded_ledger
from apps.items.models import Category, Item, Location, Unit
from apps.stock.models import Transaction
from apps.users.models import User


def legacy_transaction_list_queryset(search="", tx_type=""):
    """Frozen copy of the pre-optimization transaction_list queryset (reference)."""
    queryset = Transaction.objects.select_related("item", "user", "location").order_by(
        "-created_at"
    )
    search = search.strip()
    if search:
        queryset = queryset.filter(
            Q(item__kode_barang__icontains=search)
            | Q(item__nama_barang__icontains=search)
            | Q(batch_lot__icontains=search)
            | Q(notes__icontains=search)
        )
    if tx_type:
        queryset = queryset.filter(transaction_type=tx_type)
    return queryset


class TransactionListTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(
            username="tx-list-admin", password="secret12345"
        )
        cls.unit = Unit.objects.create(code="TAB", name="Tablet")
        cls.category = Category.objects.create(code="OBAT", name="Obat", sort_order=1)
        cls.location = Location.objects.create(code="GUD", name="Gudang Utama")
        cls.items = {
            "para": Item.objects.create(
                kode_barang="ITM-PARA", nama_barang="Paracetamol 500mg",
                satuan=cls.unit, kategori=cls.category,
            ),
            "amox": Item.objects.create(
                kode_barang="ITM-AMOX", nama_barang="Amoxicillin 250mg",
                satuan=cls.unit, kategori=cls.category,
            ),
            "zinc": Item.objects.create(
                kode_barang="ZNC-001", nama_barang="Zinc Sulfat",
                satuan=cls.unit, kategori=cls.category,
            ),
        }

    def _make_tx(self, item_key, tx_type, batch="B01", notes="", minutes_ago=0):
        tx = Transaction.objects.create(
            transaction_type=tx_type,
            item=self.items[item_key],
            location=self.location,
            batch_lot=batch,
            quantity=Decimal("5"),
            reference_type=Transaction.ReferenceType.RECEIVING,
            reference_id=1,
            user=self.user,
            notes=notes,
        )
        unguarded_ledger().filter(pk=tx.pk).update(
            created_at=timezone.now() - timedelta(minutes=minutes_ago)
        )
        return tx


class TransactionListEquivalenceTests(TransactionListTestBase):
    def setUp(self):
        self.client.force_login(self.user)
        T = Transaction.TransactionType
        specs = [
            ("para", T.IN, "LOT-ALFA", "penerimaan awal", 1),
            ("para", T.OUT, "LOT-BETA", "", 2),
            ("amox", T.IN, "LOT-ALFA", "Catatan Khusus", 3),
            ("amox", T.ADJUST, "XYZ", "koreksi stok para", 4),
            ("zinc", T.RETURN, "ZNC-LOT", "", 5),
            ("zinc", T.OUT, "", "kode ITM mention", 6),
            ("zinc", T.IN, "para-lot", "", 7),
        ]
        for item_key, tx_type, batch, notes, minutes in specs:
            self._make_tx(item_key, tx_type, batch, notes, minutes)

    def _new_ids(self, query, tx_type=""):
        params = {}
        if query:
            params["q"] = query
        if tx_type:
            params["type"] = tx_type
        response = self.client.get(reverse("stock:transaction_list"), params)
        self.assertEqual(response.status_code, 200)
        return [tx.pk for tx in response.context["transactions"].object_list]

    def _new_ids_page(self, query, tx_type, page):
        response = self.client.get(
            reverse("stock:transaction_list"),
            {"q": query, "type": tx_type, "page": page},
        )
        return [tx.pk for tx in response.context["transactions"].object_list]

    def test_matching_rows_and_order_equal_legacy_for_search_and_type(self):
        queries = [
            "", "ITM-PARA", "itm-para", "ITM", "Paracetamol", "PARACETAMOL", "amox",
            "250mg", "LOT-ALFA", "lot-alfa", "lot", "Catatan Khusus", "catatan",
            "koreksi", "para", "ZNC", "nomatchatall", "  para  ", "%", "_",
        ]
        types = ["", "IN", "OUT", "ADJUST", "RETURN", "BOGUS"]
        for query in queries:
            for tx_type in types:
                with self.subTest(q=query, type=tx_type):
                    expected = [
                        tx.pk for tx in legacy_transaction_list_queryset(query, tx_type)
                    ]
                    self.assertEqual(self._new_ids(query, tx_type), expected)

    def test_search_matches_item_fields_batch_and_notes(self):
        # "para" hits item code/name (2 rows), a batch (para-lot) and notes.
        self.assertEqual(len(self._new_ids("para")), 4)
        self.assertEqual(self._new_ids("nomatchatall"), [])

    def test_count_and_page_numbers_equal_legacy_across_pages(self):
        for i in range(30):
            self._make_tx("para", Transaction.TransactionType.IN, "BULK", "", 100 + i)
        legacy = legacy_transaction_list_queryset("para", "IN")
        legacy_pages = Paginator(legacy, 25)
        for page in (1, 2, 3):
            response = self.client.get(
                reverse("stock:transaction_list"),
                {"q": "para", "type": "IN", "page": page},
            )
            current = response.context["transactions"]
            self.assertEqual(current.paginator.count, legacy_pages.count)
            self.assertEqual(current.paginator.num_pages, legacy_pages.num_pages)
            self.assertEqual(
                [tx.pk for tx in current.object_list],
                [tx.pk for tx in legacy_pages.get_page(page).object_list],
            )

    def test_page_links_keep_search_and_type_filters(self):
        for i in range(60):
            self._make_tx("para", Transaction.TransactionType.IN, "BULK", "", 100 + i)
        response = self.client.get(
            reverse("stock:transaction_list"), {"q": "para", "type": "IN", "page": 2}
        )
        self.assertContains(response, "?q=para&amp;type=IN&amp;page=1")
        self.assertContains(response, "?q=para&amp;type=IN&amp;page=3")

    def test_rows_sharing_a_timestamp_page_in_stable_id_order(self):
        tied = [
            self._make_tx("para", Transaction.TransactionType.IN, "TIE", "", 500)
            for _ in range(30)
        ]
        stamp = tied[0].created_at
        unguarded_ledger().filter(pk__in=[tx.pk for tx in tied]).update(created_at=stamp)
        seen = []
        for page in (1, 2):
            seen += self._new_ids_page("TIE", "IN", page)
        self.assertEqual(seen, sorted((tx.pk for tx in tied), reverse=True))

    def test_item_search_uses_item_id_subquery_not_a_join(self):
        with CaptureQueriesContext(connection) as queries:
            self.client.get(reverse("stock:transaction_list"), {"q": "para"})
        ledger_sql = [
            q["sql"] for q in queries if 'FROM "transactions"' in q["sql"]
        ]
        self.assertTrue(ledger_sql)
        for sql in ledger_sql:
            self.assertIn('"transactions"."item_id" IN (SELECT', sql)


class TransactionListQueryCountTests(TransactionListTestBase):
    def setUp(self):
        self.client.force_login(self.user)

    def _count_queries(self, params):
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(reverse("stock:transaction_list"), params)
        self.assertEqual(response.status_code, 200)
        return len(queries), len(response.context["transactions"].object_list)

    def test_query_count_is_constant_in_row_count(self):
        T = Transaction.TransactionType
        for i in range(3):
            self._make_tx("para", T.IN, f"B{i}", "n", i)
        self.client.get(reverse("stock:transaction_list"))  # warm caches
        few_queries, few_rows = self._count_queries({"q": "para"})
        for i in range(25):
            self._make_tx("zinc" if i % 2 else "para", T.OUT, f"C{i}", "para", 10 + i)
        many_queries, many_rows = self._count_queries({"q": "para"})
        self.assertEqual(few_rows, 3)
        self.assertEqual(many_rows, 25)
        self.assertEqual(few_queries, many_queries)
