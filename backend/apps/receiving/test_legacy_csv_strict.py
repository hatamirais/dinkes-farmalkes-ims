"""The legacy Admin receiving CSV import enforces the application import's rules."""
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from apps.items.models import Category, FundingSource, Item, Location, Supplier, Unit
from apps.receiving.csv_import import post_legacy_receiving_csv
from apps.receiving.models import Receiving, ReceivingItem
from apps.receiving.tests import _ensure_receiving_number_rule
from apps.stock.models import Stock, Transaction
from apps.users.models import User

HEADER = (
    "import_group,receiving_type,receiving_date,supplier_code,sumber_dana_code,"
    "location_code,item_code,quantity,batch_lot,expiry_date,unit_price\n"
)


class LegacyReceivingCSVStrictTests(TestCase):
    def setUp(self):
        _ensure_receiving_number_rule()
        self.user = User.objects.create_superuser(username="legacy-strict", password="secret12345")
        unit = Unit.objects.create(code="LS-TAB", name="Tablet")
        category = Category.objects.create(code="LS-CAT", name="Obat")
        self.item = Item.objects.create(
            kode_barang="LS-ITEM", nama_barang="Legacy Item", satuan=unit, kategori=category,
        )
        self.funding = FundingSource.objects.create(code="LS-FUND", name="Dana")
        self.location = Location.objects.create(code="LS-LOC", name="Gudang")
        self.supplier = Supplier.objects.create(code="LS-SUP", name="Pemasok")
        self.today = timezone.localdate()

    def line(self, group="LS-G1", date=None, item=None, funding=None, location=None, supplier="",
             receiving_type="GRANT", quantity="10", batch="B-1"):
        date = date or self.today
        return (
            f"{group},{receiving_type},{date:%d/%m/%Y},{supplier},{funding or self.funding.code},"
            f"{location or self.location.code},{item or self.item.kode_barang},{quantity},{batch},"
            f"01/01/2035,1000\n"
        )

    def upload(self, *lines):
        return SimpleUploadedFile(
            "legacy.csv", (HEADER + "".join(lines)).encode("utf-8"), content_type="text/csv",
        )

    def assertNothingPosted(self):
        self.assertEqual(Receiving.objects.count(), 0)
        self.assertEqual(ReceivingItem.objects.count(), 0)
        self.assertEqual(Stock.objects.count(), 0)
        self.assertEqual(Transaction.objects.count(), 0)

    def test_valid_file_still_posts(self):
        result = post_legacy_receiving_csv(
            self.upload(self.line(supplier=self.supplier.code)), self.user,
        )

        self.assertEqual(result["receivings"], 1)
        self.assertEqual(Stock.objects.get().quantity, Decimal("10"))
        self.assertEqual(Receiving.objects.get().supplier, self.supplier)

    def test_receiving_dated_today_is_accepted(self):
        post_legacy_receiving_csv(self.upload(self.line(date=self.today)), self.user)

        self.assertEqual(Receiving.objects.get().receiving_date, self.today)

    def test_future_date_is_rejected(self):
        tomorrow = self.today + timedelta(days=1)

        with self.assertRaisesMessage(
            ValueError, "Baris 2: receiving_date tidak boleh di masa depan.",
        ):
            post_legacy_receiving_csv(self.upload(self.line(date=tomorrow)), self.user)

        self.assertNothingPosted()

    def test_inactive_master_data_is_rejected(self):
        cases = (
            ("item", "item_code", dict(item="LS-ITEM"), Item, self.item),
            ("funding", "sumber_dana_code", dict(funding="LS-FUND"), FundingSource, self.funding),
            ("location", "location_code", dict(location="LS-LOC"), Location, self.location),
            ("supplier", "supplier_code", dict(supplier="LS-SUP"), Supplier, self.supplier),
        )
        for name, label, kwargs, model, obj in cases:
            with self.subTest(name=name):
                model.objects.filter(pk=obj.pk).update(is_active=False)
                try:
                    code = kwargs[name]
                    with self.assertRaisesMessage(
                        ValueError, f"Baris 2: {label} '{code}' tidak ditemukan",
                    ):
                        post_legacy_receiving_csv(self.upload(self.line(**kwargs)), self.user)
                finally:
                    model.objects.filter(pk=obj.pk).update(is_active=True)
                self.assertNothingPosted()

    def test_already_posted_import_group_is_rejected(self):
        post_legacy_receiving_csv(self.upload(self.line(group="LS-DUP")), self.user)

        with self.assertRaisesMessage(ValueError, "Baris 2: import_group 'LS-DUP' sudah diposting."):
            post_legacy_receiving_csv(self.upload(self.line(group="LS-DUP", batch="B-2")), self.user)

        self.assertEqual(Receiving.objects.count(), 1)
        self.assertEqual(Stock.objects.get().quantity, Decimal("10"))

    def test_conflicting_header_values_inside_a_group_are_rejected(self):
        yesterday = self.today - timedelta(days=1)
        with self.assertRaisesMessage(
            ValidationError, "Baris 3: receiving_date berbeda dalam grup impor yang sama.",
        ):
            post_legacy_receiving_csv(
                self.upload(self.line(), self.line(date=yesterday, batch="B-2")), self.user,
            )
        self.assertNothingPosted()

        with self.assertRaisesMessage(
            ValidationError, "Baris 3: receiving_type berbeda dalam grup impor yang sama.",
        ):
            post_legacy_receiving_csv(
                self.upload(self.line(), self.line(receiving_type="PROCUREMENT", batch="B-2")),
                self.user,
            )
        self.assertNothingPosted()

    def test_rows_of_the_same_group_may_leave_header_fields_blank(self):
        second = (
            f"LS-G1,,,,{self.funding.code},{self.location.code},{self.item.kode_barang},5,B-2,01/01/2035,1000\n"
        )

        result = post_legacy_receiving_csv(self.upload(self.line(), second), self.user)

        self.assertEqual(result["receivings"], 1)
        self.assertEqual(result["items"], 2)

    def test_one_invalid_group_rolls_back_the_whole_file(self):
        tomorrow = self.today + timedelta(days=1)

        with self.assertRaises(ValueError):
            post_legacy_receiving_csv(
                self.upload(self.line(group="LS-OK"), self.line(group="LS-FUTURE", date=tomorrow)),
                self.user,
            )

        self.assertNothingPosted()
