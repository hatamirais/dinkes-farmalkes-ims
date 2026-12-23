"""Ledger append-only guard and quantity constraints (issue #350)."""

import importlib
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from django.contrib.admin.sites import AdminSite
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.forms import modelform_factory
from django.test import RequestFactory, TestCase

from apps.distribution.admin import DistributionItemInline
from apps.distribution.models import Distribution, DistributionItem
from apps.distribution.services import release_distribution_reservations
from apps.expired.admin import ExpiredItemInline
from apps.expired.models import Expired, ExpiredItem
from apps.items.models import (
    Category,
    Facility,
    FundingSource,
    Item,
    Location,
    Supplier,
    Unit,
)
from apps.recall.admin import RecallItemInline
from apps.recall.models import Recall, RecallItem
from apps.stock.admin import TransactionAdmin
from apps.stock.models import ImmutableLedgerError, Stock, Transaction
from apps.users.models import User


class LedgerFixture:
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(
            username="ledger_integrity_admin", password="secret12345"
        )
        cls.unit = Unit.objects.create(code="LGU", name="Ledger Unit")
        cls.category = Category.objects.create(code="LGC", name="Ledger Cat", sort_order=1)
        cls.item = Item.objects.create(
            nama_barang="Ledger Item",
            satuan=cls.unit,
            kategori=cls.category,
            minimum_stock=Decimal("0"),
        )
        cls.other_item = Item.objects.create(
            nama_barang="Ledger Other Item",
            satuan=cls.unit,
            kategori=cls.category,
            minimum_stock=Decimal("0"),
        )
        cls.location = Location.objects.create(code="LGL", name="Ledger Location")
        cls.funding = FundingSource.objects.create(code="LGF", name="Ledger Funding")
        cls.supplier = Supplier.objects.create(code="LGS", name="Ledger Supplier")
        cls.facility = Facility.objects.create(code="LGK", name="Ledger Facility")
        cls.stock = Stock.objects.create(
            item=cls.item,
            location=cls.location,
            batch_lot="LG-1",
            expiry_date=date(2030, 1, 1),
            quantity=Decimal("10"),
            reserved=Decimal("0"),
            unit_price=Decimal("1000"),
            sumber_dana=cls.funding,
        )

    def make_transaction(self, **overrides):
        values = {
            "transaction_type": Transaction.TransactionType.IN,
            "item": self.item,
            "location": self.location,
            "batch_lot": "LG-1",
            "quantity": Decimal("5"),
            "reference_type": Transaction.ReferenceType.INITIAL_IMPORT,
            "user": self.user,
        }
        values.update(overrides)
        return Transaction.objects.create(**values)

    def request(self):
        request = RequestFactory().get("/admin/")
        request.user = self.user
        return request


class TransactionAppendOnlyTests(LedgerFixture, TestCase):
    def test_admin_blocks_add_change_and_delete(self):
        admin_obj = TransactionAdmin(Transaction, AdminSite())
        request = self.request()
        self.assertFalse(admin_obj.has_add_permission(request))
        self.assertFalse(admin_obj.has_change_permission(request))
        self.assertFalse(admin_obj.has_delete_permission(request))

    def test_insert_paths_still_work(self):
        self.make_transaction()
        Transaction.objects.bulk_create(
            [
                Transaction(
                    transaction_type=Transaction.TransactionType.OUT,
                    item=self.item,
                    location=self.location,
                    batch_lot="LG-1",
                    quantity=Decimal("1"),
                    reference_type=Transaction.ReferenceType.RECALL,
                    user=self.user,
                )
            ]
        )
        self.assertEqual(Transaction.objects.count(), 2)

    def test_saving_a_loaded_row_raises(self):
        tx = self.make_transaction()
        tx.quantity = Decimal("99")
        with self.assertRaises(ImmutableLedgerError):
            tx.save()
        loaded = Transaction.objects.get(pk=tx.pk)
        loaded.notes = "changed"
        with self.assertRaises(ImmutableLedgerError):
            loaded.save(update_fields=["notes"])
        self.assertEqual(Transaction.objects.get(pk=tx.pk).quantity, Decimal("5.00"))

    def test_bulk_create_rejects_conflict_updates(self):
        tx = self.make_transaction()
        tx.quantity = Decimal("99")
        with self.assertRaises(ImmutableLedgerError):
            Transaction.objects.bulk_create(
                [tx],
                update_conflicts=True,
                update_fields=["quantity"],
                unique_fields=["pk"],
            )
        tx.refresh_from_db()
        self.assertEqual(tx.quantity, Decimal("5.00"))

    def test_saving_an_unsaved_instance_with_existing_pk_never_updates(self):
        tx = self.make_transaction()
        clone = Transaction(
            pk=tx.pk,
            transaction_type=Transaction.TransactionType.OUT,
            item=self.item,
            location=self.location,
            batch_lot="LG-1",
            quantity=Decimal("77"),
            reference_type=Transaction.ReferenceType.RECALL,
            user=self.user,
        )
        with transaction.atomic(), self.assertRaises(IntegrityError):
            clone.save()
        self.assertEqual(Transaction.objects.get(pk=tx.pk).quantity, Decimal("5.00"))

    def test_instance_delete_raises(self):
        tx = self.make_transaction()
        with self.assertRaises(ImmutableLedgerError):
            tx.delete()
        self.assertTrue(Transaction.objects.filter(pk=tx.pk).exists())

    def test_queryset_update_and_delete_raise(self):
        tx = self.make_transaction()
        with self.assertRaises(ImmutableLedgerError):
            Transaction.objects.filter(pk=tx.pk).update(quantity=Decimal("1"))
        with self.assertRaises(ImmutableLedgerError):
            Transaction.objects.all().delete()
        # bulk_update() runs inside atomic(savepoint=False); isolate the failure.
        with transaction.atomic(), self.assertRaises(ImmutableLedgerError):
            Transaction.objects.bulk_update([tx], ["notes"])
        with self.assertRaises(ImmutableLedgerError):
            self.item.transactions.all().delete()
        self.assertEqual(Transaction.objects.get(pk=tx.pk).quantity, Decimal("5.00"))

    def test_deleting_a_referenced_parent_cannot_cascade_into_the_ledger(self):
        self.make_transaction()
        from django.db.models import ProtectedError

        for parent in (self.item, self.location, self.funding, self.user):
            with self.subTest(parent=type(parent).__name__):
                with transaction.atomic(), self.assertRaises(
                    (ProtectedError, IntegrityError)
                ):
                    parent.delete()
        self.assertEqual(Transaction.objects.count(), 1)


class StockReservedConstraintTests(LedgerFixture, TestCase):
    def test_reserved_cannot_exceed_quantity(self):
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Stock.objects.filter(pk=self.stock.pk).update(reserved=Decimal("10.01"))

    def test_reserved_equal_to_quantity_is_allowed(self):
        Stock.objects.filter(pk=self.stock.pk).update(reserved=Decimal("10"))
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.available_quantity, Decimal("0"))

    def test_quantity_cannot_drop_below_reserved(self):
        Stock.objects.filter(pk=self.stock.pk).update(reserved=Decimal("6"))
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Stock.objects.filter(pk=self.stock.pk).update(quantity=Decimal("5"))

    def test_negative_reserved_and_quantity_are_rejected(self):
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Stock.objects.filter(pk=self.stock.pk).update(reserved=Decimal("-1"))
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Stock.objects.filter(pk=self.stock.pk).update(quantity=Decimal("-1"))


class DocumentItemConstraintTests(LedgerFixture, TestCase):
    def make_recall(self):
        return Recall.objects.create(
            recall_date=date(2026, 7, 1), supplier=self.supplier, created_by=self.user
        )

    def make_expired(self):
        return Expired.objects.create(report_date=date(2026, 7, 1), created_by=self.user)

    def make_distribution(self):
        return Distribution.objects.create(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            request_date=date(2026, 7, 1),
            facility=self.facility,
            created_by=self.user,
        )

    def test_recall_item_quantity_must_be_positive(self):
        recall = self.make_recall()
        for quantity in (Decimal("0"), Decimal("-1")):
            with self.subTest(quantity=quantity):
                with transaction.atomic(), self.assertRaises(IntegrityError):
                    RecallItem.objects.create(
                        recall=recall, item=self.item, stock=self.stock, quantity=quantity
                    )
        RecallItem.objects.create(
            recall=recall, item=self.item, stock=self.stock, quantity=Decimal("0.01")
        )

    def test_expired_item_quantity_must_be_positive(self):
        expired = self.make_expired()
        for quantity in (Decimal("0"), Decimal("-1")):
            with self.subTest(quantity=quantity):
                with transaction.atomic(), self.assertRaises(IntegrityError):
                    ExpiredItem.objects.create(
                        expired=expired, item=self.item, stock=self.stock, quantity=quantity
                    )
        ExpiredItem.objects.create(
            expired=expired, item=self.item, stock=self.stock, quantity=Decimal("0.01")
        )

    def test_distribution_item_quantities_cannot_be_negative(self):
        distribution = self.make_distribution()
        invalid_values = (
            {"quantity_requested": Decimal("-1")},
            {"quantity_requested": Decimal("1"), "quantity_approved": Decimal("-1")},
            {"quantity_requested": Decimal("1"), "reserved_quantity": Decimal("-1")},
        )
        for values in invalid_values:
            with self.subTest(values=values):
                with transaction.atomic(), self.assertRaises(IntegrityError):
                    DistributionItem.objects.create(
                        distribution=distribution, item=self.item, **values
                    )

    def test_distribution_item_allows_zero_requested_and_missing_approval(self):
        distribution = self.make_distribution()
        DistributionItem.objects.create(
            distribution=distribution,
            item=self.item,
            quantity_requested=Decimal("0"),
        )
        DistributionItem.objects.create(
            distribution=distribution,
            item=self.item,
            quantity_requested=Decimal("2"),
            quantity_approved=Decimal("0"),
        )


class AdminInlineValidationTests(LedgerFixture, TestCase):
    """Admin inlines must reject what the workflow forms reject."""

    def inline_form_class(self, inline_class, model, parent_model):
        inline = inline_class(parent_model, AdminSite())
        return inline.get_formset(self.request()).form

    def bound_form(self, form_class, data):
        form = form_class(data)
        form.full_clean()
        return form

    def test_recall_inline_rejects_invalid_quantities(self):
        form_class = self.inline_form_class(RecallItemInline, RecallItem, Recall)
        base = {"item": self.item.pk, "stock": self.stock.pk, "notes": ""}
        for bad in ("0", "-1", "NaN", "Infinity", "1.001"):
            with self.subTest(quantity=bad):
                form = self.bound_form(form_class, {**base, "quantity": bad})
                self.assertIn("quantity", form.errors)
        good = self.bound_form(form_class, {**base, "quantity": "1.25"})
        self.assertNotIn("quantity", good.errors)

    def test_expired_inline_rejects_invalid_quantities(self):
        form_class = self.inline_form_class(ExpiredItemInline, ExpiredItem, Expired)
        base = {"item": self.item.pk, "stock": self.stock.pk, "notes": ""}
        for bad in ("0", "-1", "NaN", "Infinity", "1.001"):
            with self.subTest(quantity=bad):
                form = self.bound_form(form_class, {**base, "quantity": bad})
                self.assertIn("quantity", form.errors)
        good = self.bound_form(form_class, {**base, "quantity": "1.25"})
        self.assertNotIn("quantity", good.errors)

    def test_recall_inline_rejects_stock_of_another_item(self):
        form_class = self.inline_form_class(RecallItemInline, RecallItem, Recall)
        form = self.bound_form(
            form_class,
            {"item": self.other_item.pk, "stock": self.stock.pk, "quantity": "1", "notes": ""},
        )
        self.assertTrue(form.errors)

    def test_distribution_inline_rejects_negative_and_non_finite_quantities(self):
        form_class = self.inline_form_class(
            DistributionItemInline, DistributionItem, Distribution
        )
        base = {"item": self.item.pk, "quantity_requested": "1", "notes": ""}
        for field, bad in (
            ("quantity_requested", "-1"),
            ("quantity_requested", "NaN"),
            ("quantity_approved", "-1"),
            ("quantity_approved", "Infinity"),
        ):
            with self.subTest(field=field, value=bad):
                form = self.bound_form(form_class, {**base, field: bad})
                self.assertIn(field, form.errors)

    def test_model_clean_rejects_what_forms_reject(self):
        recall = self.make_recall_for_clean()
        for bad in (Decimal("0"), Decimal("-1"), Decimal("NaN"), Decimal("1.001")):
            with self.subTest(quantity=bad):
                line = RecallItem(recall=recall, item=self.item, stock=self.stock, quantity=bad)
                with self.assertRaises(ValidationError) as caught:
                    line.clean()
                self.assertIn("quantity", caught.exception.message_dict)

    def make_recall_for_clean(self):
        return Recall.objects.create(
            recall_date=date(2026, 7, 1), supplier=self.supplier, created_by=self.user
        )


class MigrationDataFixTests(LedgerFixture, TestCase):
    """Run the audit migrations against rows that violate the new constraints."""

    CONSTRAINTS = (
        ("stock", "chk_stock_reserved_lte_quantity"),
        ("recall_items", "chk_recall_item_quantity_gt_0"),
        ("expired_items", "chk_expired_item_quantity_gt_0"),
        ("distribution_items", "chk_dist_item_qty_requested_gte_0"),
        ("distribution_items", "chk_dist_item_qty_approved_gte_0"),
        ("distribution_items", "chk_dist_item_reserved_gte_0"),
    )

    def setUp(self):
        from django.apps import apps as global_apps

        self.apps = global_apps
        self.schema_editor = SimpleNamespace(connection=connection)
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
            for table, name in self.CONSTRAINTS:
                cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT {name}")

    def migration(self, app, name):
        return importlib.import_module(f"apps.{app}.migrations.{name}")

    def test_stock_reserved_is_clamped_to_quantity(self):
        Stock.objects.filter(pk=self.stock.pk).update(reserved=Decimal("25"))
        ok = Stock.objects.create(
            item=self.other_item,
            location=self.location,
            batch_lot="LG-OK",
            quantity=Decimal("4"),
            reserved=Decimal("3"),
            sumber_dana=self.funding,
        )

        module = self.migration("stock", "0016_fix_reserved_exceeding_quantity")
        module.clamp_reserved_to_quantity(self.apps, self.schema_editor)

        self.stock.refresh_from_db()
        ok.refresh_from_db()
        self.assertEqual(self.stock.reserved, Decimal("10.00"))
        self.assertEqual(self.stock.quantity, Decimal("10.00"))
        self.assertEqual(ok.reserved, Decimal("3.00"))

    def test_stock_audit_preserves_shared_distribution_reservations(self):
        Stock.objects.filter(pk=self.stock.pk).update(reserved=Decimal("16"))
        lines = []
        for _ in range(2):
            distribution = Distribution.objects.create(
                distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
                request_date=date(2026, 7, 1),
                facility=self.facility,
                created_by=self.user,
                status=Distribution.Status.VERIFIED,
            )
            lines.append(
                DistributionItem.objects.create(
                    distribution=distribution,
                    item=self.item,
                    stock=self.stock,
                    quantity_requested=Decimal("8"),
                    quantity_approved=Decimal("8"),
                    reserved_quantity=Decimal("8"),
                )
            )

        module = self.migration("stock", "0016_fix_reserved_exceeding_quantity")
        with self.assertRaisesRegex(RuntimeError, "recorded distribution commitments") as caught:
            module.clamp_reserved_to_quantity(self.apps, self.schema_editor)
        for line in lines:
            self.assertIn(f"({self.stock.pk}, {line.distribution_id}, {line.pk},", str(caught.exception))
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.reserved, Decimal("16"))

        release_distribution_reservations(lines[0].distribution)
        module.clamp_reserved_to_quantity(self.apps, self.schema_editor)
        self.stock.refresh_from_db()
        lines[1].refresh_from_db()
        self.assertEqual(self.stock.reserved, lines[1].reserved_quantity)
        self.assertEqual(self.stock.available_quantity, Decimal("2"))

    def test_recall_and_expired_draft_rows_keep_quantities_until_corrected(self):
        recall = Recall.objects.create(
            recall_date=date(2026, 7, 1), supplier=self.supplier, created_by=self.user
        )
        expired = Expired.objects.create(report_date=date(2026, 7, 1), created_by=self.user)
        recall_row = RecallItem.objects.create(
            recall=recall, item=self.item, stock=self.stock, quantity=Decimal("-2"), notes="x"
        )
        expired_row = ExpiredItem.objects.create(
            expired=expired, item=self.item, stock=self.stock, quantity=Decimal("0")
        )

        for app, migration, row, document_id, original_quantity, original_notes in (
            ("recall", "0004_fix_nonpositive_item_quantities", recall_row, recall.pk, Decimal("-2"), "x"),
            ("expired", "0005_fix_nonpositive_item_quantities", expired_row, expired.pk, Decimal("0"), ""),
        ):
            with self.subTest(app=app):
                audit = self.migration(app, migration).fix_nonpositive_quantities
                with self.assertRaisesRegex(RuntimeError, "Correct Draft documents") as caught:
                    audit(self.apps, self.schema_editor)
                self.assertIn(f"({document_id}, {row.pk}, 'DRAFT',", str(caught.exception))
                row.refresh_from_db()
                self.assertEqual(row.quantity, original_quantity)
                self.assertEqual(row.notes, original_notes)

                row.quantity = Decimal("2")
                row.save(update_fields=["quantity"])
                audit(self.apps, self.schema_editor)
                row.refresh_from_db()
                self.assertEqual(row.quantity, Decimal("2"))

    def test_recall_and_expired_rows_past_draft_stop_the_migration(self):
        recall = Recall.objects.create(
            recall_date=date(2026, 7, 1),
            supplier=self.supplier,
            created_by=self.user,
            status=Recall.Status.VERIFIED,
        )
        expired = Expired.objects.create(
            report_date=date(2026, 7, 1),
            created_by=self.user,
            status=Expired.Status.VERIFIED,
        )
        RecallItem.objects.create(
            recall=recall, item=self.item, stock=self.stock, quantity=Decimal("0")
        )
        ExpiredItem.objects.create(
            expired=expired, item=self.item, stock=self.stock, quantity=Decimal("-1")
        )

        with self.assertRaises(RuntimeError):
            self.migration(
                "recall", "0004_fix_nonpositive_item_quantities"
            ).fix_nonpositive_quantities(self.apps, self.schema_editor)
        with self.assertRaises(RuntimeError):
            self.migration(
                "expired", "0005_fix_nonpositive_item_quantities"
            ).fix_nonpositive_quantities(self.apps, self.schema_editor)

    def test_distribution_negative_values_are_fixed_on_drafts(self):
        distribution = Distribution.objects.create(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            request_date=date(2026, 7, 1),
            facility=self.facility,
            created_by=self.user,
        )
        row = DistributionItem.objects.create(
            distribution=distribution,
            item=self.item,
            quantity_requested=Decimal("-3"),
            quantity_approved=Decimal("-1"),
            reserved_quantity=Decimal("-2"),
        )
        untouched = DistributionItem.objects.create(
            distribution=distribution,
            item=self.item,
            quantity_requested=Decimal("0"),
            quantity_approved=Decimal("0"),
        )

        self.migration(
            "distribution", "0017_fix_negative_item_quantities"
        ).fix_negative_quantities(self.apps, self.schema_editor)

        row.refresh_from_db()
        untouched.refresh_from_db()
        self.assertEqual(row.quantity_requested, Decimal("0.00"))
        self.assertIsNone(row.quantity_approved)
        self.assertEqual(row.reserved_quantity, Decimal("0.00"))
        self.assertIn("quantity_requested was -3", row.notes)
        self.assertEqual(untouched.quantity_approved, Decimal("0.00"))

    def test_distribution_negative_values_past_draft_stop_the_migration(self):
        distribution = Distribution.objects.create(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            request_date=date(2026, 7, 1),
            facility=self.facility,
            created_by=self.user,
            status=Distribution.Status.VERIFIED,
        )
        DistributionItem.objects.create(
            distribution=distribution, item=self.item, quantity_requested=Decimal("-3")
        )

        with self.assertRaises(RuntimeError):
            self.migration(
                "distribution", "0017_fix_negative_item_quantities"
            ).fix_negative_quantities(self.apps, self.schema_editor)
