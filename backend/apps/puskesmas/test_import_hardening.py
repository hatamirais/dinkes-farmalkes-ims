"""Journal bulk inserts during consumption posting and the opening-template throttle."""
from decimal import Decimal

from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core.tests.mixins import SecureClientDefaultsMixin
from apps.items.models import Item, Location, FundingSource
from apps.stock.models import Stock
from .inventory import worksheet_rows
from .inventory_models import (
    PuskesmasConsumptionAllocation, PuskesmasInventoryBalance, PuskesmasInventoryMovement,
)
from .models import PuskesmasConsumption, PuskesmasConsumptionEntry, PuskesmasSubunit
from .consumption_inventory import snapshot
from .test_consumption_inventory import ConsumptionFixture
from .test_inventory import InventoryFixture


def insert_statements(queries, model):
    needle = f'INSERT INTO "{model._meta.db_table}"'
    return [query["sql"] for query in queries if query["sql"].startswith(needle)]


@override_settings(RATELIMIT_ENABLE=False)
class ConsumptionBulkInsertTests(ConsumptionFixture, SecureClientDefaultsMixin, TestCase):
    def test_finalize_writes_the_same_rows_with_one_insert_per_journal_table(self):
        with CaptureQueriesContext(connection) as queries:
            revision = self.engine()

        self.assertEqual(len(insert_statements(queries, PuskesmasConsumptionAllocation)), 1)
        self.assertEqual(len(insert_statements(queries, PuskesmasInventoryMovement)), 1)
        self.assertEqual(
            list(revision.allocations.order_by("pk").values_list("quantity", "unit_price", "subunit_id")),
            [(10, Decimal("100.1234567890"), self.subunit.pk), (2, Decimal("200"), self.subunit.pk)],
        )
        movements = list(revision.posting.movements.order_by("layer_id").values_list(
            "quantity_delta", "unit_price"))
        self.assertEqual(movements, [(Decimal("-10"), Decimal("100.1234567890")),
                                     (Decimal("-2"), Decimal("200"))])
        self.assertEqual(
            list(PuskesmasInventoryBalance.objects.order_by("pk").values_list("quantity", flat=True)),
            [0, 8],
        )

    def test_correction_bulk_inserts_reversal_movements_and_entries(self):
        first = self.engine()
        data = snapshot(self.consumption)
        data["entries"][0]["quantity"] = 8

        with CaptureQueriesContext(connection) as queries:
            second = self.engine(data, reason="Koreksi catatan poli")

        # Reversal movements and the replacement posting's movements are separate postings.
        self.assertEqual(len(insert_statements(queries, PuskesmasInventoryMovement)), 2)
        self.assertEqual(len(insert_statements(queries, PuskesmasConsumptionAllocation)), 1)
        from .models import PuskesmasConsumptionEntry as Entry
        self.assertEqual(len(insert_statements(queries, Entry)), 1)
        self.assertEqual(
            list(first.posting.reversal.movements.order_by("layer_id").values_list("quantity_delta", flat=True)),
            [10, 2],
        )
        self.assertEqual(list(second.allocations.values_list("quantity", flat=True)), [8])
        self.assertEqual(self.consumption.entries.get().quantity, 8)
        self.assertEqual(
            list(PuskesmasInventoryBalance.objects.order_by("pk").values_list("quantity", flat=True)),
            [2, 10],
        )

    def test_many_items_and_subunits_allocate_each_item_from_its_own_layers(self):
        self.facility = self.other
        self.operator.facility = self.other
        self.operator.save(update_fields=["facility"])
        items = [self.item]
        for number in range(5):
            items.append(Item.objects.create(
                kode_barang=f"INV-MULTI-{number}", nama_barang=f"Multi {number}",
                satuan=self.item.satuan, kategori=self.item.kategori, requires_expiry_date=False))
        rows = []
        for number, item in enumerate(items):
            row = self.row(f"multi-{number}", str(10 + number), "10")
            row["item"] = item
            rows.append(row)
        self.post(self.opening(rows=rows))
        poli_a = PuskesmasSubunit.objects.create(facility=self.other, name="Poli A", subunit_type="TREATMENT_ROOM")
        poli_b = PuskesmasSubunit.objects.create(facility=self.other, name="Poli B", subunit_type="TREATMENT_ROOM")
        self.consumption = PuskesmasConsumption.objects.create(
            facility=self.other, tahun=2026, bulan=1, created_by=self.operator)
        for item in items:
            PuskesmasConsumptionEntry.objects.create(consumption=self.consumption, item=item, subunit=poli_a, quantity=3)
            PuskesmasConsumptionEntry.objects.create(consumption=self.consumption, item=item, subunit=poli_b, quantity=2)

        with CaptureQueriesContext(connection) as queries:
            revision = self.engine()

        self.assertEqual(len(insert_statements(queries, PuskesmasConsumptionAllocation)), 1)
        self.assertEqual(len(insert_statements(queries, PuskesmasInventoryMovement)), 1)
        allocations = list(revision.allocations.order_by("layer__item__kode_barang", "subunit_id")
                           .values_list("layer__item_id", "subunit_id", "quantity", "unit_price"))
        expected = []
        for number, item in sorted(enumerate(items), key=lambda pair: pair[1].kode_barang):
            expected += [(item.pk, poli_a.pk, 3, Decimal(10 + number)), (item.pk, poli_b.pk, 2, Decimal(10 + number))]
        self.assertEqual(allocations, expected)
        self.assertEqual(
            sorted(revision.posting.movements.values_list("quantity_delta", flat=True)), [Decimal("-5")] * 6)
        self.assertEqual(
            sorted(PuskesmasInventoryBalance.objects.filter(layer__posting__facility=self.other)
                   .values_list("quantity", flat=True)), [5] * 6)

    def test_outside_callers_still_cannot_bulk_create_journal_rows(self):
        from django.core.exceptions import ValidationError
        revision = self.engine()
        with self.assertRaises(ValidationError):
            PuskesmasConsumptionAllocation.objects.bulk_create([
                PuskesmasConsumptionAllocation(revision=revision, layer=revision.allocations.first().layer,
                    subunit=self.subunit, quantity=1, unit_price=Decimal("1"))])


@override_settings(PUSKESMAS_OPENING_TEMPLATE_RATE_LIMIT="2/m", RATELIMIT_USE_CACHE="locmem",
                   RATELIMIT_ENABLE=True)
class OpeningTemplateThrottleTests(InventoryFixture, SecureClientDefaultsMixin, TestCase):
    def setUp(self):
        super().setUp()
        from django.core.cache import caches
        caches["locmem"].clear()

    def test_template_download_is_throttled_per_user(self):
        url = reverse("puskesmas:opening_template")
        self.client.force_login(self.operator)

        statuses = [self.client.get(url, {"year": 2026}).status_code for _ in range(3)]

        self.assertEqual(statuses, [200, 200, 429])
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(url, {"year": 2026, "facility": self.facility.pk}).status_code, 200)

    def test_throttled_response_uses_the_shared_message(self):
        url = reverse("puskesmas:opening_template")
        self.client.force_login(self.operator)
        for _ in range(2):
            self.client.get(url, {"year": 2026})

        response = self.client.get(url, {"year": 2026})

        self.assertContains(response, "Terlalu banyak percobaan pada aksi ini", status_code=429)

    @override_settings(PUSKESMAS_OPENING_TEMPLATE_RATE_LIMIT="2/h")
    def test_template_accepts_only_get_and_head_with_one_quota(self):
        url = reverse("puskesmas:opening_template")
        self.client.force_login(self.operator)
        params = {"year": 2026}

        rejected = self.client.post(url, query_params=params)
        self.assertEqual(rejected.status_code, 405)
        self.assertEqual(rejected["Allow"], "GET, HEAD")
        self.assertEqual(self.client.get(url, params).status_code, 200)
        head = self.client.head(url, query_params=params)
        self.assertEqual(head.status_code, 200)
        self.assertEqual(head.content, b"")
        self.assertEqual(self.client.head(url, query_params=params).status_code, 429)
        self.assertEqual(self.client.get(url, params).status_code, 429)

    def test_unauthenticated_request_redirects_before_throttling(self):
        response = self.client.get(reverse("puskesmas:opening_template"))

        self.assertEqual(response.status_code, 302)


@override_settings(RATELIMIT_ENABLE=False)
class WarehouseWorksheetRowsTests(InventoryFixture, SecureClientDefaultsMixin, TestCase):
    def make_stock(self, count):
        location = Location.objects.create(code="WS-LOC", name="Gudang")
        funding = FundingSource.objects.create(code="WS-FUND", name="Dana")
        stocks = []
        for number in range(count):
            item = Item.objects.create(
                kode_barang=f"WS-ITEM-{number:02d}", nama_barang=f"Worksheet {number}",
                satuan=self.item.satuan, kategori=self.item.kategori, requires_expiry_date=False)
            stocks.append(Stock.objects.create(
                item=item, location=location, batch_lot=f"WB-{number}", sumber_dana=funding,
                source_document_number=f"DOC-{number}", quantity=Decimal("5"),
                unit_price=Decimal("1500.5"), expiry_date=None))
        return stocks

    def rows_and_queries(self):
        with CaptureQueriesContext(connection) as queries:
            rows = list(worksheet_rows(facility_id=self.facility.pk, year=2026))
        return rows, len(queries)

    def test_warehouse_rows_content(self):
        stocks = self.make_stock(2)

        rows, _ = self.rows_and_queries()

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], [
            f"STOCK-{stocks[0].pk}", "WS-ITEM-00", "Worksheet 0", "Tablet", "", "'1500.5000000000",
            "WB-0", "", "WS-FUND", ""])
        self.assertEqual(rows[1][0], f"STOCK-{stocks[1].pk}")
        self.assertEqual(rows[1][1], "WS-ITEM-01")

    def test_query_count_does_not_scale_with_warehouse_stock(self):
        self.make_stock(1)
        _, one_row_queries = self.rows_and_queries()
        Stock.objects.filter(item__kode_barang__startswith="WS-ITEM").delete()
        Item.objects.filter(kode_barang__startswith="WS-ITEM").delete()
        Location.objects.filter(code="WS-LOC").delete()
        FundingSource.objects.filter(code="WS-FUND").delete()
        self.make_stock(8)

        rows, many_rows_queries = self.rows_and_queries()

        self.assertEqual(len(rows), 8)
        self.assertEqual(one_row_queries, many_rows_queries)
