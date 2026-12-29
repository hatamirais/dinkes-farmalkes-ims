"""Boundary, query-count, cap, and throttling tests for the bounded report paths."""

from datetime import date, datetime, timezone as dt_timezone
from decimal import Decimal
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from django.core.cache import caches
from django.db import connection
from django.db.models import Q
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from apps.core.date_ranges import (
    add_months,
    local_day_start,
    range_exceeds_months,
    through_local_day,
)
from apps.core.tests.ledger import unguarded_ledger
from apps.expired.models import Expired
from apps.expired.services import _build_destroy_rows
from apps.items.models import Category, FundingSource, Item, Location, Supplier, Unit
from apps.receiving.models import Receiving, ReceivingItem
from apps.reports.forms import InventoryReportFilterForm
from apps.stock.models import OpeningBalanceImport, OpeningBalanceImportItem, Transaction
from apps.users.models import User


def local(year, month, day, hour=0, minute=0, second=0, microsecond=0):
    return timezone.make_aware(datetime(year, month, day, hour, minute, second, microsecond))


class DateRangeHelperTests(TestCase):
    def test_bounds_are_local_midnights_in_settings_time_zone(self):
        self.assertEqual(
            local_day_start(date(2026, 1, 1)), datetime(2025, 12, 31, 17, 0, tzinfo=dt_timezone.utc),
        )
        self.assertEqual(
            through_local_day("created_at", date(2026, 1, 31)),
            Q(created_at__lt=datetime(2026, 1, 31, 17, 0, tzinfo=dt_timezone.utc)),
        )

    def test_year_end_and_date_max_do_not_overflow(self):
        self.assertEqual(
            through_local_day("created_at", date(2026, 12, 31)),
            Q(created_at__lt=local_day_start(date(2027, 1, 1))),
        )
        self.assertEqual(
            through_local_day("created_at", date.max),
            Q(created_at__lte=local(9999, 12, 31, 23, 59, 59, 999999)),
        )

    def test_range_lookup_selects_same_rows_as_date_lookup(self):
        user = User.objects.create_user(username="range-user", password="secret12345")
        unit = Unit.objects.create(code="RNG", name="Range")
        category = Category.objects.create(code="RNG", name="Range")
        item = Item.objects.create(nama_barang="Range", satuan=unit, kategori=category)
        location = Location.objects.create(code="RNG", name="Range")
        instants = [
            local(2025, 12, 31, 23, 59, 59, 999999),
            local(2026, 1, 1),
            local(2026, 1, 1, 0, 0, 0, 1),
            local(2026, 1, 15, 12),
            local(2026, 1, 31, 23, 59, 59, 999999),
            local(2026, 2, 1),
            datetime(2026, 1, 31, 16, 59, 59, tzinfo=dt_timezone.utc),
            datetime(2026, 1, 31, 17, 0, 0, tzinfo=dt_timezone.utc),
            datetime(2026, 2, 28, 16, 59, 59, 999999, tzinfo=dt_timezone.utc),
            datetime(2026, 2, 28, 17, 0, 0, tzinfo=dt_timezone.utc),
            local(9999, 12, 31, 23, 59, 59, 999999),
        ]
        for index, instant in enumerate(instants):
            created = Transaction.objects.create(
                transaction_type=Transaction.TransactionType.IN, item=item, location=location,
                batch_lot=f"B{index}", quantity=1, unit_price=1,
                reference_type=Transaction.ReferenceType.RECEIVING, reference_id=index + 1,
                user=user,
            )
            unguarded_ledger().filter(pk=created.pk).update(created_at=instant)

        for start, end in (
            (date(2026, 1, 1), date(2026, 1, 31)),
            (date(2026, 1, 31), date(2026, 1, 31)),
            (date(2026, 2, 1), date(2026, 2, 28)),
            (date(2025, 12, 31), date(2026, 2, 1)),
            (date.max, date.max),
        ):
            legacy = set(
                Transaction.objects.filter(created_at__date__range=(start, end))
                .values_list("pk", flat=True)
            )
            ranged = set(
                Transaction.objects.filter(
                    through_local_day("created_at", end), created_at__gte=local_day_start(start),
                ).values_list("pk", flat=True)
            )
            self.assertEqual(ranged, legacy, (start, end))
            self.assertTrue(legacy)

    def test_add_months_clamps_day_of_month(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(add_months(date(2026, 3, 15), 24), date(2028, 3, 15))
        self.assertEqual(add_months(date(2026, 11, 30), 3), date(2027, 2, 28))

    def test_range_exceeds_months_boundaries(self):
        start = date(2025, 1, 1)
        self.assertFalse(range_exceeds_months(start, date(2026, 12, 31)))
        self.assertTrue(range_exceeds_months(start, date(2027, 1, 1)))
        self.assertFalse(range_exceeds_months(date(9998, 1, 1), date(9999, 12, 31)))


class RincianFixtureMixin:
    @classmethod
    def build_fixture(cls):
        cls.user = User.objects.create_superuser(username="perf-admin", password="secret12345")
        cls.unit = Unit.objects.create(code="PF-TAB", name="Tablet")
        cls.category = Category.objects.create(code="PF-CAT", name="Obat", sort_order=1)
        cls.location = Location.objects.create(code="PF-LOC", name="Gudang Uji")
        cls.funding = FundingSource.objects.create(code="PF-FUND", name="Dana Uji")

    @classmethod
    def make_item(cls, name):
        return Item.objects.create(
            kode_barang=name.upper().replace(" ", "-"), nama_barang=name,
            satuan=cls.unit, kategori=cls.category,
        )

    @classmethod
    def make_transaction(cls, item, instant, quantity=5, **overrides):
        values = {
            "transaction_type": Transaction.TransactionType.IN,
            "item": item,
            "location": cls.location,
            "batch_lot": "PF-B",
            "quantity": Decimal(quantity),
            "unit_price": Decimal("10"),
            "sumber_dana": cls.funding,
            "reference_type": Transaction.ReferenceType.RECEIVING,
            "reference_id": item.pk,
            "user": cls.user,
        }
        values.update(overrides)
        created = Transaction.objects.create(**values)
        unguarded_ledger().filter(pk=created.pk).update(created_at=instant)
        return created

    def rincian(self, start, end, **extra):
        response = self.client.get(
            reverse("reports:index"),
            {"start_date": start, "end_date": end, "page_size": 200, **extra},
            secure=True,
        )
        self.assertEqual(response.status_code, 200)
        return response

    @staticmethod
    def rows_by_name(response):
        return {row["item__nama_barang"]: row for row in response.context["report_data"]}


class RincianDayBoundaryTests(RincianFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.build_fixture()
        cls.before = cls.make_item("Sebelum Tengah Malam")
        cls.at_start = cls.make_item("Tepat Mulai")
        cls.at_end = cls.make_item("Akhir Periode")
        cls.after = cls.make_item("Sesudah Periode")
        cls.make_transaction(cls.before, local(2025, 12, 31, 23, 59, 59, 999999))
        cls.make_transaction(cls.at_start, local(2026, 1, 1, 0, 0, 0))
        cls.make_transaction(cls.at_end, local(2026, 1, 31, 23, 59, 59, 999999))
        cls.make_transaction(cls.after, local(2026, 2, 1, 0, 0, 0))

    def setUp(self):
        self.client.force_login(self.user)

    def test_january_period_classifies_rows_at_local_midnight(self):
        rows = self.rows_by_name(self.rincian("2026-01-01", "2026-01-31"))

        self.assertEqual(rows["Sebelum Tengah Malam"]["initial_stock"], Decimal("5"))
        self.assertEqual(rows["Sebelum Tengah Malam"]["received"], Decimal("0"))
        self.assertEqual(rows["Tepat Mulai"]["initial_stock"], Decimal("0"))
        self.assertEqual(rows["Tepat Mulai"]["received"], Decimal("5"))
        self.assertEqual(rows["Akhir Periode"]["received"], Decimal("5"))
        self.assertNotIn("Sesudah Periode", rows)

    def test_february_period_moves_the_same_rows_across_the_boundary(self):
        rows = self.rows_by_name(self.rincian("2026-02-01", "2026-02-28"))

        for name in ("Sebelum Tengah Malam", "Tepat Mulai", "Akhir Periode"):
            self.assertEqual(rows[name]["initial_stock"], Decimal("5"), name)
            self.assertEqual(rows[name]["received"], Decimal("0"), name)
        self.assertEqual(rows["Sesudah Periode"]["initial_stock"], Decimal("0"))
        self.assertEqual(rows["Sesudah Periode"]["received"], Decimal("5"))

    def test_utc_instants_use_jakarta_day_boundaries(self):
        item = self.make_item("Batas UTC")
        self.make_transaction(item, datetime(2026, 1, 31, 16, 59, 59, tzinfo=dt_timezone.utc))
        late = self.make_item("Batas UTC Berikutnya")
        self.make_transaction(late, datetime(2026, 1, 31, 17, 0, 0, tzinfo=dt_timezone.utc))

        january = self.rows_by_name(self.rincian("2026-01-01", "2026-01-31"))
        self.assertEqual(january["Batas UTC"]["received"], Decimal("5"))
        self.assertNotIn("Batas UTC Berikutnya", january)

        february = self.rows_by_name(self.rincian("2026-02-01", "2026-02-01"))
        self.assertEqual(february["Batas UTC Berikutnya"]["received"], Decimal("5"))
        self.assertEqual(february["Batas UTC"]["initial_stock"], Decimal("5"))

    def test_single_day_period_includes_only_that_local_day(self):
        rows = self.rows_by_name(self.rincian("2026-01-01", "2026-01-01"))

        self.assertEqual(rows["Tepat Mulai"]["received"], Decimal("5"))
        self.assertEqual(rows["Sebelum Tengah Malam"]["initial_stock"], Decimal("5"))
        self.assertNotIn("Akhir Periode", rows)
        self.assertNotIn("Sesudah Periode", rows)

    def test_last_instant_of_maximum_date_is_included_in_rincian_and_rekap(self):
        item = self.make_item("Akhir Kalender")
        self.make_transaction(item, local(9999, 12, 31, 23, 59, 59, 999999))
        day = "9999-12-31"

        rows = self.rows_by_name(self.rincian(day, day))
        self.assertIn("Akhir Kalender", rows)
        self.assertEqual(rows["Akhir Kalender"]["received"], Decimal("5"))
        response = self.client.get(
            reverse("reports:rekap"), {"start_date": day, "end_date": day}, secure=True,
        )
        self.assertEqual(response.context["grand_totals"]["nilai_terima"], Decimal("50"))

    def test_backdated_opening_import_posted_after_period_still_counts(self):
        item = self.make_item("Saldo Awal Mundur")
        header = OpeningBalanceImport.objects.create(
            document_number="PF-OPENING", effective_date=date(2026, 1, 1), created_by=self.user,
        )
        OpeningBalanceImport.objects.filter(pk=header.pk).update(created_at=local(2026, 2, 1))
        OpeningBalanceImportItem.objects.create(
            opening_balance=header, item=item, location=self.location, batch_lot="PF-B",
            quantity=Decimal("7"), unit_price=Decimal("10"), sumber_dana=self.funding,
        )
        self.make_transaction(
            item, local(2026, 3, 1), quantity=7,
            reference_type=Transaction.ReferenceType.INITIAL_IMPORT, reference_id=header.pk,
        )

        rows = self.rows_by_name(self.rincian("2026-01-01", "2026-01-31"))

        self.assertEqual(rows["Saldo Awal Mundur"]["initial_stock"], Decimal("7"))

    def test_rekap_uses_the_same_day_boundaries(self):
        response = self.client.get(
            reverse("reports:rekap"),
            {"start_date": "2026-01-01", "end_date": "2026-01-31"},
            secure=True,
        )
        category_row = response.context["rekap_data"][0]["categories"][0]

        # Opening: 5 x 10; received in January: 2 items x 5 x 10.
        self.assertEqual(category_row["saldo_awal"], Decimal("50"))
        self.assertEqual(category_row["nilai_terima"], Decimal("100"))


class RincianPaginationQueryTests(RincianFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.build_fixture()
        for index in range(60):
            cls.make_transaction(
                cls.make_item(f"Barang {index:02d}"), local(2026, 1, 15, 8), quantity=index + 1,
            )

    def setUp(self):
        self.client.force_login(self.user)

    def _group_by_queries(self, params):
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(
                reverse("reports:index"),
                {"start_date": "2026-01-01", "end_date": "2026-01-31", "sort": "nama", **params},
                secure=True,
            )
        self.assertEqual(response.status_code, 200)
        return response, [q for q in queries.captured_queries if "GROUP BY" in q["sql"]]

    def test_aggregate_runs_once_per_page_view(self):
        response, aggregates = self._group_by_queries({"page_size": 25})

        self.assertEqual(len(aggregates), 1)
        self.assertEqual(response.context["page_obj"].paginator.count, 60)
        self.assertEqual(len(response.context["report_data"]), 25)

    def test_later_page_returns_the_same_total_and_correct_rows(self):
        response, aggregates = self._group_by_queries({"page_size": 25, "page": 3})

        self.assertEqual(len(aggregates), 1)
        page = response.context["page_obj"]
        self.assertEqual((page.number, page.paginator.count, len(page)), (3, 60, 10))
        names = [row["item__nama_barang"] for row in response.context["report_data"]]
        self.assertEqual(names, [f"Barang {index:02d}" for index in range(50, 60)])
        self.assertEqual(response.context["report_data"][0]["row_number"], 51)

    def test_out_of_range_page_clamps_to_last_page(self):
        response, aggregates = self._group_by_queries({"page_size": 25, "page": 99})

        self.assertEqual(len(aggregates), 2)
        page = response.context["page_obj"]
        self.assertEqual((page.number, page.paginator.count, len(page)), (3, 60, 10))
        self.assertEqual(response.context["report_data"][0]["item__nama_barang"], "Barang 50")

    def test_huge_page_number_clamps_to_last_page(self):
        response, aggregates = self._group_by_queries({"page_size": 25, "page": "9" * 30})

        self.assertEqual(len(aggregates), 1)
        page = response.context["page_obj"]
        self.assertEqual((page.number, page.paginator.count, len(page)), (3, 60, 10))

    def test_invalid_page_text_uses_first_page_and_nonpositive_numbers_use_last(self):
        for bad_page, expected_page in (("abc", 1), ("0", 3), ("-3", 3)):
            response, aggregates = self._group_by_queries({"page_size": 25, "page": bad_page})
            page = response.context["page_obj"]
            self.assertEqual(len(aggregates), 1)
            self.assertEqual(page.number, expected_page, bad_page)
            self.assertEqual(page.paginator.count, 60, bad_page)
            self.assertNotIn("page_total", response.context["report_data"][0])

    def test_tail_matches_normal_last_page_for_full_descending_page(self):
        params = {"q": "Barang 0", "page_size": 25, "sort": "nama_desc"}
        # A second batch on each of the first ten items plus five distinct layers
        # makes the only page contain exactly 25 sorted rows.
        items = Item.objects.filter(nama_barang__startswith="Barang 0").order_by("nama_barang")
        for index, item in enumerate(items):
            for batch in ("PF-X", "PF-Y") if index < 5 else ("PF-X",):
                self.make_transaction(item, local(2026, 1, 15), batch_lot=batch)
        first, _ = self._group_by_queries(params)
        last, aggregates = self._group_by_queries({**params, "page": 99})
        self.assertEqual(len(aggregates), 2)
        self.assertEqual(last.context["page_obj"].paginator.count, 25)
        self.assertEqual(last.context["report_data"], first.context["report_data"])

    def test_empty_result_reports_zero_rows(self):
        response, aggregates = self._group_by_queries({"q": "no-such-item"})
        self.assertEqual(len(aggregates), 1)

        self.assertEqual(response.context["page_obj"].paginator.count, 0)
        self.assertEqual(response.context["report_data"], [])


class PengadaanDayBoundaryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(username="pg-admin", password="secret12345")
        unit = Unit.objects.create(code="PG-PCS", name="Pcs")
        category = Category.objects.create(code="PG-CAT", name="Pengadaan", sort_order=1)
        cls.item = Item.objects.create(
            kode_barang="PG-001", nama_barang="Barang Pengadaan", satuan=unit, kategori=category,
        )
        cls.location = Location.objects.create(code="PG-LOC", name="Gudang")
        cls.supplier = Supplier.objects.create(code="PG-SUP", name="Pemasok")
        cls.funding = FundingSource.objects.create(code="PG-FUND", name="Dana")

    def setUp(self):
        self.client.force_login(self.user)

    def _receipt(self, number, receiving_date, received_at):
        receiving = Receiving.objects.create(
            document_number=number,
            receiving_type=Receiving.ReceivingType.PROCUREMENT,
            receiving_date=receiving_date,
            supplier=self.supplier,
            sumber_dana=self.funding,
            status=Receiving.Status.RECEIVED,
            created_by=self.user,
        )
        ReceivingItem.objects.create(
            receiving=receiving, item=self.item, quantity=Decimal("1"), batch_lot=number,
            expiry_date=date(2031, 12, 31), unit_price=Decimal("10"), location=self.location,
            received_by=self.user, received_at=received_at,
        )

    def test_received_at_and_fallback_dates_follow_local_day_boundaries(self):
        self._receipt("PG-IN-END", date(2026, 6, 1), local(2026, 7, 31, 23, 59, 59, 999999))
        self._receipt("PG-IN-START", date(2026, 6, 1), local(2026, 7, 1, 0, 0, 0))
        self._receipt("PG-OUT-NEXT", date(2026, 7, 15), local(2026, 8, 1, 0, 0, 0))
        self._receipt("PG-OUT-PREV", date(2026, 7, 15), local(2026, 6, 30, 23, 59, 59))
        self._receipt("PG-FALLBACK-IN", date(2026, 7, 15), None)
        self._receipt("PG-FALLBACK-OUT", date(2026, 8, 1), None)

        response = self.client.get(
            reverse("reports:pengadaan"),
            {"start_date": "2026-07-01", "end_date": "2026-07-31"},
            secure=True,
        )

        documents = sorted(row["document_number"] for row in response.context["report_data"])
        self.assertEqual(documents, ["PG-FALLBACK-IN", "PG-IN-END", "PG-IN-START"])
        by_number = {row["document_number"]: row for row in response.context["report_data"]}
        self.assertEqual(by_number["PG-IN-END"]["receiving_date"], date(2026, 7, 31))
        self.assertEqual(by_number["PG-FALLBACK-IN"]["receiving_date"], date(2026, 7, 15))

    def test_includes_last_possible_received_timestamp(self):
        self._receipt("PG-MAX", date(9999, 12, 30), local(9999, 12, 31, 23, 59, 59, 999999))
        response = self.client.get(
            reverse("reports:pengadaan"), {"start_date": date.max, "end_date": date.max}, secure=True,
        )
        self.assertEqual([row["document_number"] for row in response.context["report_data"]], ["PG-MAX"])


class ExpiredDestroyRowsBoundaryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(username="ex-admin", password="secret12345")
        unit = Unit.objects.create(code="EX-PCS", name="Pcs")
        category = Category.objects.create(code="EX-CAT", name="Expired", sort_order=1)
        cls.item = Item.objects.create(
            kode_barang="EX-001", nama_barang="Barang Expired", satuan=unit, kategori=category,
        )
        cls.location = Location.objects.create(code="EX-LOC", name="Gudang")
        cls.funding = FundingSource.objects.create(code="EX-FUND", name="Dana")

    def _document(self, number, **timestamps):
        from apps.expired.models import ExpiredItem
        from apps.stock.models import Stock

        stock = Stock.objects.create(
            item=self.item, location=self.location, sumber_dana=self.funding, batch_lot=number,
            expiry_date=date(2025, 1, 1), quantity=Decimal("1"), unit_price=Decimal("10"),
        )
        doc = Expired.objects.create(
            document_number=number, report_date=date(2026, 1, 1),
            status=Expired.Status.DISPOSED, created_by=self.user,
        )
        ExpiredItem.objects.create(expired=doc, item=self.item, stock=stock, quantity=Decimal("1"))
        Expired.objects.filter(pk=doc.pk).update(**timestamps)

    def _numbers(self, date_field):
        rows = _build_destroy_rows({
            "start_date": date(2026, 1, 1), "end_date": date(2026, 1, 31), "date_field": date_field,
        })
        return sorted(row["document_reference"] for row in rows)

    def test_each_timestamp_field_follows_local_day_boundaries(self):
        for field in ("created_at", "verified_at", "disposed_at"):
            self._document(f"{field}-IN-START", **{field: local(2026, 1, 1, 0, 0, 0)})
            self._document(f"{field}-IN-END", **{field: local(2026, 1, 31, 23, 59, 59, 999999)})
            self._document(f"{field}-OUT-PREV", **{field: local(2025, 12, 31, 23, 59, 59)})
            self._document(f"{field}-OUT-NEXT", **{field: local(2026, 2, 1, 0, 0, 0)})

        for field in ("created_at", "verified_at", "disposed_at"):
            numbers = [n for n in self._numbers(field) if n.startswith(f"{field}-")]
            self.assertEqual(numbers, [f"{field}-IN-END", f"{field}-IN-START"], field)

    def test_includes_last_possible_disposal_timestamp(self):
        self._document("EX-MAX", disposed_at=local(9999, 12, 31, 23, 59, 59, 999999))
        rows = _build_destroy_rows({"start_date": date.max, "end_date": date.max})
        self.assertEqual([row["document_reference"] for row in rows], ["EX-MAX"])


class ReportRangeCapTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(username="cap-admin", password="secret12345")

    def setUp(self):
        self.client.force_login(self.user)

    def test_form_accepts_exactly_twenty_four_months(self):
        form = InventoryReportFilterForm(
            {"start_date": "2025-01-01", "end_date": "2026-12-31"}
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_form_rejects_longer_ranges_with_clear_message(self):
        form = InventoryReportFilterForm(
            {"start_date": "2025-01-01", "end_date": "2027-01-01"}
        )
        self.assertFalse(form.is_valid())
        self.assertIn("maksimal 24 bulan", form.non_field_errors()[0])

    def test_every_report_view_refuses_overlong_ranges(self):
        params = {"start_date": "2020-01-01", "end_date": "2026-12-31"}
        for name in (
            "reports:index", "reports:rekap", "reports:penerimaan_hibah", "reports:pengadaan",
            "reports:kadaluarsa", "reports:pengeluaran",
        ):
            response = self.client.get(reverse(name), params, secure=True)
            self.assertEqual(response.status_code, 200, name)
            self.assertContains(response, "maksimal 24 bulan", msg_prefix=name)
            self.assertEqual(response.context.get("report_data", []), [], name)

    def test_puskesmas_receiving_report_refuses_overlong_ranges(self):
        response = self.client.get(
            reverse("puskesmas:report_penerimaan"),
            {"start_date": "2020-01-01", "end_date": "2026-12-31"},
            secure=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "maksimal 24 bulan")
        self.assertEqual(response.context["report_data"], [])

        accepted = self.client.get(
            reverse("puskesmas:report_penerimaan"),
            {"start_date": "2025-01-01", "end_date": "2026-12-31"},
            secure=True,
        )
        self.assertNotContains(accepted, "maksimal 24 bulan")

    def test_excel_export_is_not_generated_for_overlong_range(self):
        response = self.client.get(
            reverse("reports:pengadaan"),
            {"start_date": "2020-01-01", "end_date": "2026-12-31", "format": "excel"},
            secure=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("spreadsheetml", response["Content-Type"])

    def test_default_month_to_date_range_is_unaffected(self):
        response = self.client.get(reverse("reports:pengadaan"), secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "maksimal 24 bulan")


@override_settings(REPORT_EXPORT_RATE_LIMIT="2/m", RATELIMIT_USE_CACHE="locmem")
class ReportExportThrottleTests(RincianFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.build_fixture()
        cls.other_user = User.objects.create_superuser(username="perf-other", password="secret12345")
        cls.make_transaction(cls.make_item("Barang Throttle"), local(2026, 1, 15, 8))

    def setUp(self):
        caches["locmem"].clear()
        # Pin the rate-limit clock mid-minute so a window rollover cannot split a test.
        clock = patch("django_ratelimit.core.time", SimpleNamespace(time=lambda: 1_800_000_030.0))
        clock.start()
        self.addCleanup(clock.stop)
        self.client.force_login(self.user)

    def _export(self, name="reports:index", **params):
        return self.client.get(
            reverse(name),
            {"start_date": "2026-01-01", "end_date": "2026-01-31", **params},
            secure=True,
        )

    def test_exports_are_limited_per_user(self):
        self.assertEqual(self._export(format="excel").status_code, 200)
        self.assertEqual(self._export(format="excel-analysis").status_code, 200)

        blocked = self._export(format="excel")

        self.assertEqual(blocked.status_code, 429)

    def test_limit_is_shared_across_report_screens(self):
        self.assertEqual(self._export(format="excel").status_code, 200)
        self.assertEqual(self._export("reports:rekap", format="excel").status_code, 200)

        self.assertEqual(self._export("reports:pengeluaran", format="excel").status_code, 429)

    def test_screen_views_are_not_counted(self):
        for _ in range(6):
            self.assertEqual(self._export().status_code, 200)

        self.assertEqual(self._export(format="excel").status_code, 200)

    def test_limit_is_per_user(self):
        self._export(format="excel")
        self._export(format="excel")
        self.assertEqual(self._export(format="excel").status_code, 429)

        self.client.force_login(self.other_user)

        self.assertEqual(self._export(format="excel").status_code, 200)

    def test_puskesmas_report_exports_are_limited(self):
        for name in ("puskesmas:report_penerimaan", "puskesmas:report_pemakaian"):
            caches["locmem"].clear()
            params = {"year": 2026, "format": "excel"} if name.endswith("pemakaian") else {
                "start_date": "2026-01-01", "end_date": "2026-01-31", "format": "excel",
            }
            self.client.get(reverse(name), params, secure=True)
            self.client.get(reverse(name), params, secure=True)

            self.assertEqual(self.client.get(reverse(name), params, secure=True).status_code, 429, name)

    def test_print_mode_is_limited_too(self):
        self._export(format="print")
        self._export(format="print")

        self.assertEqual(self._export(format="print").status_code, 429)

    def test_dedicated_export_endpoints_share_the_bucket(self):
        self.assertEqual(self.client.get(reverse("items:item_export"), secure=True).status_code, 200)
        self.assertEqual(self.client.get(reverse("stock:stock_export_csv"), secure=True).status_code, 200)

        self.assertEqual(self.client.get(reverse("items:item_export"), secure=True).status_code, 429)
        self.assertEqual(self._export(format="excel").status_code, 429)

    def test_distribution_variants_share_the_report_bucket(self):
        for variant in (
            "distribution_report",
            "distribution_report_special_request",
            "distribution_report_allocation",
            "distribution_report_lplpo",
        ):
            with self.subTest(variant=variant):
                caches["locmem"].clear()
                name = f"distribution:{variant}"
                self.assertEqual(self._export(name, format="excel").status_code, 200)
                self.assertEqual(self._export(format="excel").status_code, 200)
                self.assertEqual(self._export("reports:pengeluaran", format="excel").status_code, 429)
                self.assertEqual(self._export(name).status_code, 200)

    def test_supported_head_exports_share_quota_across_routes(self):
        self.assertEqual(self.client.head(reverse("items:item_export"), secure=True).status_code, 405)
        self.assertEqual(self.client.head(reverse("stock:stock_export_csv"), secure=True).status_code, 200)
        report = self.client.head(
            reverse("reports:index"), {"format": "excel"}, secure=True,
        )
        self.assertEqual(report.status_code, 200)
        self.assertEqual(self._export(format="excel").status_code, 429)

    @override_settings(REPORT_EXPORT_RATE_LIMIT="100/m")
    def test_default_style_limit_leaves_normal_use_untouched(self):
        for _ in range(10):
            self.assertEqual(self._export(format="excel").status_code, 200)


class RincianExcelWriteOnlyTests(RincianFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.build_fixture()
        cls.make_transaction(cls.make_item("=Rumus Berbahaya"), local(2026, 1, 15, 8))
        cls.make_transaction(cls.make_item("Barang Biasa"), local(2026, 1, 16, 8), quantity=3)

    def setUp(self):
        self.client.force_login(self.user)

    def _workbook(self, output):
        response = self.client.get(
            reverse("reports:index"),
            {"start_date": "2026-01-01", "end_date": "2026-01-31", "format": output},
            secure=True,
        )
        self.assertEqual(response.status_code, 200)
        return load_workbook(BytesIO(response.content))

    def test_detail_workbook_keeps_layout_styles_and_sheets(self):
        workbook = self._workbook("excel")
        sheet = workbook["Laporan Rincian"]

        self.assertEqual(workbook.sheetnames, ["Laporan Rincian", "Kriteria Laporan"])
        self.assertEqual(
            sheet["A1"].value, "LAPORAN PERSEDIAAN OBAT DAN PERBEKALAN KESEHATAN (RINCIAN)"
        )
        self.assertEqual(sheet["A2"].value, "Periode: 2026-01-01 s/d 2026-01-31")
        self.assertIn("A1:P1", {str(r) for r in sheet.merged_cells.ranges})
        self.assertEqual(sheet["A4"].value, "No")
        self.assertTrue(sheet["A4"].font.b)
        self.assertEqual(sheet.column_dimensions["B"].width, 30)
        self.assertEqual(sheet["A5"].value, "Obat")
        self.assertIn("A5:P5", {str(r) for r in sheet.merged_cells.ranges})
        names = {sheet.cell(row, 2).value for row in range(6, 8)}
        self.assertEqual(names, {"'=Rumus Berbahaya", "Barang Biasa"})
        first_data_row = 6
        self.assertEqual(sheet.cell(first_data_row, 9).number_format, "@")
        self.assertEqual(sheet.cell(first_data_row, 9).value, "10")
        self.assertEqual(sheet.cell(first_data_row, 11).number_format, "#,##0")
        criteria = workbook["Kriteria Laporan"]
        self.assertEqual(criteria["A9"].value, "Jumlah Baris")
        self.assertEqual(criteria["B9"].value, 2)

    def test_analysis_workbook_keeps_filter_freeze_panes_and_rows(self):
        workbook = self._workbook("excel-analysis")
        sheet = workbook["Data Persediaan"]

        self.assertEqual(sheet.freeze_panes, "A2")
        self.assertEqual(sheet.auto_filter.ref, "A1:S3")
        self.assertEqual(sheet["A1"].value, "Kode Barang")
        self.assertEqual(sheet.max_row, 3)
        received_column = [c.value for c in sheet[1]].index("Diterima") + 1
        self.assertEqual({sheet.cell(2, received_column).value, sheet.cell(3, received_column).value}, {5, 3})
