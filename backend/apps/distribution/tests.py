from datetime import date, datetime, timedelta
from decimal import Decimal
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import patch

from django.apps import apps as django_apps
from django.contrib import admin
from django.contrib.messages import get_messages
from django.contrib.staticfiles import finders
from django.db import connection
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.distribution.forms import DistributionForm, DistributionItemForm
from apps.core.tests.mixins import SecureClientDefaultsMixin
from apps.distribution.models import Distribution, DistributionItem
from apps.allocation.models import Allocation
from apps.distribution.services import (
    DistributionWorkflowError,
    execute_distribution_preparation,
    execute_distribution_rejection,
    execute_distribution_submission,
    execute_distribution_verification,
)
from apps.core.models import (
    DocumentNumberIssue,
    DocumentNumberRule,
    DocumentNumberSequence,
)
from apps.core.numbering import issue_document_number
from apps.items.models import Category, Facility, FundingSource, Item, Location, Unit
from apps.lplpo.models import LPLPO
from apps.stock.models import Stock, Transaction
from apps.users.access import ensure_default_module_access
from apps.users.models import AuthorityDelegation, AuthorityExercise, ModuleAccess, User

from .admin import DistributionAdmin, DistributionItemInline


class DistributionWorkflowTest(SecureClientDefaultsMixin, TestCase):
    """Tests for the distribution module workflow transitions and stock posting."""

    @classmethod
    def setUpTestData(cls):
        for key, label, template in (
            (
                DocumentNumberRule.Key.DISTRIBUTION_LPLPO,
                "Distribusi LPLPO",
                "440/{seq}/SBBK.RF/{year}",
            ),
            (
                DocumentNumberRule.Key.DISTRIBUTION_SPECIAL_REQUEST,
                "Permintaan Khusus",
                "440/{seq}/KD.F/{year}",
            ),
        ):
            DocumentNumberRule.objects.get_or_create(
                key=key,
                defaults={
                    "label": label,
                    "template": template,
                    "reset_period": DocumentNumberRule.ResetPeriod.YEARLY,
                    "padding": 1,
                },
            )
        cls.user = User.objects.create_superuser(
            username="gudang_dist",
            password="secret12345",
        )
        cls.preparer_user = User.objects.create_user(
            username="petugas_prepare",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(cls.preparer_user, overwrite=True)
        cls.other_preparer_user = User.objects.create_user(
            username="petugas_lain",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(cls.other_preparer_user, overwrite=True)
        cls.kepala_user = User.objects.create_user(
            username="kepala_dist",
            password="secret12345",
            role=User.Role.KEPALA,
        )
        ensure_default_module_access(cls.kepala_user, overwrite=True)

        cls.unit = Unit.objects.create(code="TAB", name="Tablet")
        cls.category = Category.objects.create(
            code="TABLET", name="Tablet", sort_order=1
        )
        cls.item = Item.objects.create(
            nama_barang="Amoxicillin 500mg",
            satuan=cls.unit,
            kategori=cls.category,
            minimum_stock=Decimal("0"),
        )
        cls.location = Location.objects.create(code="LOC-01", name="Gudang Utama")
        cls.funding_source = FundingSource.objects.create(
            code="DAK", name="Dana Alokasi Khusus"
        )
        cls.facility = Facility.objects.create(
            code="PKM-01", name="Puskesmas Kota"
        )
        cls.rs_facility = Facility.objects.create(
            code="RS-02",
            name="RSUD Cut Nyak Dhien",
            facility_type=Facility.FacilityType.RS,
        )

        cls.stock = Stock.objects.create(
            item=cls.item,
            location=cls.location,
            batch_lot="BATCH-D01",
            expiry_date="2027-12-31",
            quantity=Decimal("200"),
            reserved=Decimal("0"),
            unit_price=Decimal("5000"),
            sumber_dana=cls.funding_source,
        )

    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def test_admin_does_not_expose_workflow_managed_fields(self):
        request = RequestFactory().get("/admin/distribution/")
        request.user = self.user
        form = DistributionAdmin(Distribution, admin.site).get_form(request)

        for field_name in {
            "document_number",
            "status",
            "verified_by",
            "verified_at",
            "approved_by",
            "approved_at",
            "distributed_date",
        }:
            self.assertNotIn(field_name, form.base_fields)

    def test_admin_locks_distribution_and_items_after_draft(self):
        request = RequestFactory().get("/admin/distribution/")
        request.user = self.user
        distribution = self._create_distribution(status=Distribution.Status.PREPARED)
        distribution_admin = DistributionAdmin(Distribution, admin.site)
        item_inline = DistributionItemInline(Distribution, admin.site)

        self.assertFalse(
            distribution_admin.has_change_permission(request, distribution)
        )
        self.assertFalse(item_inline.has_add_permission(request, distribution))
        self.assertFalse(item_inline.has_change_permission(request, distribution))
        self.assertFalse(item_inline.has_delete_permission(request, distribution))

    def test_admin_disables_distribution_deletion_and_bulk_delete(self):
        request = RequestFactory().get("/admin/distribution/")
        request.user = self.user
        distribution = self._create_distribution(status=Distribution.Status.DRAFT)
        distribution_admin = DistributionAdmin(Distribution, admin.site)

        self.assertFalse(distribution_admin.has_delete_permission(request))
        self.assertFalse(
            distribution_admin.has_delete_permission(request, distribution)
        )
        self.assertNotIn("delete_selected", distribution_admin.get_actions(request))

    def test_admin_locks_business_date_after_number_issuance(self):
        request = RequestFactory().get("/admin/distribution/")
        request.user = self.user
        distribution = self._create_distribution(
            status=Distribution.Status.SUBMITTED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        )
        distribution.status = Distribution.Status.DRAFT
        distribution.save(update_fields=["status", "updated_at"])
        distribution_admin = DistributionAdmin(Distribution, admin.site)

        self.assertIn(
            "request_date",
            distribution_admin.get_readonly_fields(request, distribution),
        )

    def test_numbering_backfill_preserves_numbered_step_back_states(self):
        for rule_key, label in DocumentNumberRule.Key.choices:
            DocumentNumberRule.objects.get_or_create(
                key=rule_key,
                defaults={
                    "label": label,
                    "template": "{seq}",
                    "reset_period": DocumentNumberRule.ResetPeriod.NEVER,
                    "padding": 1,
                },
            )
        prepared = self._create_distribution(status=Distribution.Status.PREPARED)
        prepared.document_number = "440/900/SBBK.RF/2026"
        prepared.save(update_fields=["document_number", "updated_at"])
        numbered_draft = self._create_distribution(status=Distribution.Status.DRAFT)
        numbered_draft.document_number = "440/901/SBBK.RF/2026"
        numbered_draft.save(update_fields=["document_number", "updated_at"])
        unnumbered_draft = self._create_distribution(status=Distribution.Status.DRAFT)

        migration = import_module(
            "apps.core.migrations.0005_backfill_document_number_issues"
        )
        migration.backfill_document_number_issues(
            django_apps,
            SimpleNamespace(connection=connection),
        )

        prepared.refresh_from_db()
        numbered_draft.refresh_from_db()
        self.assertEqual(prepared.document_number, "440/900/SBBK.RF/2026")
        self.assertEqual(numbered_draft.document_number, "440/901/SBBK.RF/2026")
        self.assertTrue(
            DocumentNumberIssue.objects.filter(object_id=prepared.pk).exists()
        )
        self.assertTrue(
            DocumentNumberIssue.objects.filter(object_id=numbered_draft.pk).exists()
        )
        self.assertFalse(
            DocumentNumberIssue.objects.filter(object_id=unnumbered_draft.pk).exists()
        )

        repeated_issue = issue_document_number(
            DocumentNumberRule.Key.DISTRIBUTION_LPLPO,
            business_date=prepared.request_date,
            target=prepared,
            actor=self.user,
        )
        self.assertEqual(repeated_issue.document_number, prepared.document_number)

    def test_numbering_backfill_preserves_parsed_values_out_of_date_order(self):
        for rule_key, label in DocumentNumberRule.Key.choices:
            DocumentNumberRule.objects.get_or_create(
                key=rule_key,
                defaults={
                    "label": label,
                    "template": "{seq}",
                    "reset_period": DocumentNumberRule.ResetPeriod.NEVER,
                    "padding": 1,
                },
            )
        rule = DocumentNumberRule.objects.get(
            key=DocumentNumberRule.Key.DISTRIBUTION_LPLPO
        )
        number_one = self._create_distribution(status=Distribution.Status.PREPARED)
        number_one.request_date = date(2026, 3, 20)
        number_one.document_number = "440/1/SBBK.RF/2026"
        number_one.save(
            update_fields=["request_date", "document_number", "updated_at"]
        )
        number_two = self._create_distribution(status=Distribution.Status.PREPARED)
        number_two.request_date = date(2026, 3, 10)
        number_two.document_number = "440/2/SBBK.RF/2026"
        number_two.save(
            update_fields=["request_date", "document_number", "updated_at"]
        )

        backfill = import_module(
            "apps.core.migrations.0005_backfill_document_number_issues"
        )
        backfill.backfill_document_number_issues(
            django_apps,
            SimpleNamespace(connection=connection),
        )

        issue_one = DocumentNumberIssue.objects.get(
            rule=rule,
            object_id=number_one.pk,
        )
        issue_two = DocumentNumberIssue.objects.get(
            rule=rule,
            object_id=number_two.pk,
        )
        sequence = DocumentNumberSequence.objects.get(
            rule=rule,
            period_key="2026",
            scope_key="",
        )
        self.assertEqual(issue_one.sequence_value, 1)
        self.assertEqual(issue_two.sequence_value, 2)
        self.assertEqual(sequence.last_value, 2)

        issue_one.sequence_value = 3
        issue_one.save(update_fields=["sequence_value", "updated_at"])
        sequence.last_value = 3
        sequence.save(update_fields=["last_value", "updated_at"])
        repair = import_module(
            "apps.core.migrations.0010_repair_document_number_sequences"
        )
        repair.repair_document_number_sequences(
            django_apps,
            SimpleNamespace(connection=connection),
        )

        issue_one.refresh_from_db()
        sequence.refresh_from_db()
        self.assertEqual(issue_one.sequence_value, 1)
        self.assertEqual(sequence.last_value, 2)

    def _create_distribution(
        self,
        status=Distribution.Status.DRAFT,
        with_items=True,
        distribution_type=Distribution.DistributionType.LPLPO,
        assigned_users=None,
        allocation=None,
        facility=None,
    ):
        """Helper to create a distribution with optional items."""
        dist = Distribution.objects.create(
            distribution_type=distribution_type,
            request_date="2026-03-10",
            facility=facility or self.facility,
            status=status,
            created_by=self.user,
            allocation=allocation,
        )
        if with_items:
            distribution_item = DistributionItem.objects.create(
                distribution=dist,
                item=self.item,
                quantity_requested=Decimal("50"),
                quantity_approved=Decimal("40"),
                stock=self.stock,
            )
            if status == Distribution.Status.VERIFIED or (
                allocation is not None and status == Distribution.Status.PREPARED
            ):
                distribution_item.reserved_quantity = distribution_item.quantity_approved
                distribution_item.save(update_fields=["reserved_quantity"])
                self.stock.reserved = self.stock.reserved + distribution_item.quantity_approved
                self.stock.save(update_fields=["reserved", "updated_at"])
        for user in assigned_users or []:
            dist.staff_assignments.create(user=user)
        if status in {
            Distribution.Status.SUBMITTED,
            Distribution.Status.VERIFIED,
            Distribution.Status.DISTRIBUTED,
            Distribution.Status.REJECTED,
        } or allocation is not None:
            rule_key = (
                DocumentNumberRule.Key.DISTRIBUTION_LPLPO
                if distribution_type == Distribution.DistributionType.LPLPO
                else DocumentNumberRule.Key.DISTRIBUTION_SPECIAL_REQUEST
            )
            issue_document_number(
                rule_key,
                business_date=dist.request_date,
                target=dist,
                actor=self.user,
            )
        return dist

    def _link_lplpo_source(self, distribution, *, status=LPLPO.Status.APPROVED):
        request_date = distribution.request_date
        if isinstance(request_date, str):
            request_date = date.fromisoformat(request_date)
        return LPLPO.objects.create(
            facility=distribution.facility,
            bulan=request_date.month,
            tahun=request_date.year,
            status=status,
            created_by=self.user,
            distribution=distribution,
        )

    # --- Official document number issuance ---

    def test_draft_has_no_document_number(self):
        dist = self._create_distribution()
        self.assertIsNone(dist.document_number)

    def test_submit_issues_number_from_type_rule_and_business_date(self):
        lplpo_dist = self._create_distribution(
            status=Distribution.Status.PREPARED,
            distribution_type=Distribution.DistributionType.LPLPO,
            assigned_users=[self.user],
        )
        special_dist = self._create_distribution(
            status=Distribution.Status.PREPARED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            assigned_users=[self.user],
        )

        execute_distribution_submission(lplpo_dist, self.user)
        execute_distribution_submission(special_dist, self.user)
        lplpo_dist.refresh_from_db()
        special_dist.refresh_from_db()

        self.assertEqual(lplpo_dist.document_number, "440/1/SBBK.RF/2026")
        self.assertEqual(special_dist.document_number, "440/1/KD.F/2026")

    def test_document_number_uses_request_date_not_server_date(self):
        dist = self._create_distribution(
            status=Distribution.Status.PREPARED,
            distribution_type=Distribution.DistributionType.LPLPO,
            assigned_users=[self.user],
        )
        dist.request_date = date(2027, 1, 10)
        dist.save(update_fields=["request_date", "updated_at"])

        execute_distribution_submission(dist, self.user)
        dist.refresh_from_db()

        self.assertEqual(dist.document_number, "440/1/SBBK.RF/2027")

    def test_numbered_distribution_form_ignores_changed_business_date(self):
        distribution = self._create_distribution(
            status=Distribution.Status.REJECTED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        )
        distribution.refresh_from_db()
        original_date = distribution.request_date
        form = DistributionForm(
            data={
                "distribution_type": Distribution.DistributionType.SPECIAL_REQUEST,
                "request_date": "2026-04-10",
                "facility": self.facility.pk,
                "program": "Program uji",
                "notes": "Catatan diperbarui",
            },
            instance=distribution,
            user=self.user,
            forced_distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        )

        self.assertTrue(form.fields["request_date"].disabled)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        distribution.refresh_from_db()
        self.assertEqual(distribution.request_date, original_date)

        draft_form = DistributionForm(
            instance=self._create_distribution(
                distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            ),
            user=self.user,
            forced_distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        )
        self.assertFalse(draft_form.fields["request_date"].disabled)

    def test_custom_rule_template_is_used_on_submit(self):
        rule = DocumentNumberRule.objects.get(
            key=DocumentNumberRule.Key.DISTRIBUTION_LPLPO
        )
        rule.template = "DOC/LPLPO/{year}/{seq}"
        rule.save(update_fields=["template", "updated_at"])
        dist = self._create_distribution(
            status=Distribution.Status.PREPARED,
            distribution_type=Distribution.DistributionType.LPLPO,
            assigned_users=[self.user],
        )

        execute_distribution_submission(dist, self.user)
        dist.refresh_from_db()

        self.assertEqual(dist.document_number, "DOC/LPLPO/2026/1")

    # --- Submit workflow ---

    def test_submit_draft_to_submitted(self):
        dist = self._create_distribution(
            status=Distribution.Status.PREPARED,
            assigned_users=[self.user],
        )
        response = self.client.post(
            reverse("distribution:distribution_submit", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)

    def test_submit_requires_items(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT, with_items=False
        )
        response = self.client.post(
            reverse("distribution:distribution_submit", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DRAFT)  # unchanged

    def test_submit_only_from_draft(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        response = self.client.post(
            reverse("distribution:distribution_submit", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)

    def test_submit_requires_assigned_staff(self):
        dist = self._create_distribution(status=Distribution.Status.PREPARED)
        response = self.client.post(
            reverse("distribution:distribution_submit", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.PREPARED)

    def test_submit_with_assigned_staff_moves_to_submitted(self):
        dist = self._create_distribution(
            status=Distribution.Status.PREPARED,
            assigned_users=[self.user],
        )

        response = self.client.post(
            reverse("distribution:distribution_submit", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)

    # --- Form validation ---

    def test_distribution_item_form_rejects_non_positive_approved_quantity(self):
        form = DistributionItemForm(
            data={
                "item": self.item.pk,
                "quantity_requested": "10",
                "quantity_approved": "0",
                "stock": self.stock.pk,
                "notes": "",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("quantity_approved", form.errors)

    def test_distribution_item_form_rejects_non_positive_requested_quantity(self):
        form = DistributionItemForm(
            data={
                "item": self.item.pk,
                "quantity_requested": "0",
                "quantity_approved": "10",
                "stock": self.stock.pk,
                "notes": "",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("quantity_requested", form.errors)

    def test_distribution_item_form_allows_approved_quantity_above_requested(self):
        form = DistributionItemForm(
            data={
                "item": self.item.pk,
                "quantity_requested": "10",
                "quantity_approved": "12",
                "stock": self.stock.pk,
                "notes": "",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_distribution_item_form_rejects_non_finite_quantities(self):
        form = DistributionItemForm(
            data={
                "item": self.item.pk,
                "quantity_requested": "NaN",
                "quantity_approved": "Infinity",
                "stock": self.stock.pk,
                "notes": "",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["quantity_requested"],
            ["Masukkan sebuah bilangan."],
        )
        self.assertEqual(
            form.errors["quantity_approved"],
            ["Masukkan sebuah bilangan."],
        )

    def test_distribution_item_form_rejects_approved_quantity_above_available_stock(self):
        self.stock.quantity = Decimal("8")
        self.stock.save(update_fields=["quantity", "updated_at"])

        form = DistributionItemForm(
            data={
                "item": self.item.pk,
                "quantity_requested": "10",
                "quantity_approved": "9",
                "stock": self.stock.pk,
                "notes": "",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("quantity_approved", form.errors)

    def test_distribution_item_form_stock_queryset_filters_and_orders_fefo(self):
        early_stock = Stock.objects.create(
            item=self.item,
            location=self.location,
            batch_lot="BATCH-D00",
            expiry_date="2027-01-01",
            quantity=Decimal("25"),
            reserved=Decimal("0"),
            unit_price=Decimal("5000"),
            sumber_dana=self.funding_source,
        )
        depleted_stock = Stock.objects.create(
            item=self.item,
            location=Location.objects.create(code="LOC-02", name="Gudang Cadangan"),
            batch_lot="BATCH-ZERO",
            expiry_date="2027-06-01",
            quantity=Decimal("5"),
            reserved=Decimal("5"),
            unit_price=Decimal("5000"),
            sumber_dana=self.funding_source,
        )

        form = DistributionItemForm()
        stock_ids = list(form.fields["stock"].queryset.values_list("id", flat=True))

        self.assertEqual(stock_ids[:2], [early_stock.id, self.stock.id])
        self.assertNotIn(depleted_stock.id, stock_ids)

    def test_distribution_form_hides_manual_lplpo_type(self):
        form = DistributionForm(user=self.user)

        type_values = [value for value, _label in form.fields["distribution_type"].choices]

        self.assertNotIn(Distribution.DistributionType.LPLPO, type_values)

    def test_distribution_form_rejects_manual_lplpo_type_submission(self):
        form = DistributionForm(
            data={
                "document_number": "",
                "distribution_type": Distribution.DistributionType.LPLPO,
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "program": "",
                "notes": "",
                "assigned_staff": [self.user.pk],
            },
            user=self.user,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("distribution_type", form.errors)

    def test_distribution_form_forces_special_request_type(self):
        form = DistributionForm(
            data={
                "document_number": "",
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "program": "",
                "notes": "",
                "assigned_staff": [self.user.pk],
            },
            user=self.user,
            forced_distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        )

        self.assertTrue(form.is_valid())
        self.assertEqual(
            form.cleaned_data["distribution_type"],
            Distribution.DistributionType.SPECIAL_REQUEST,
        )

    def test_distribution_form_forces_manual_lplpo_type(self):
        form = DistributionForm(
            data={
                "document_number": "",
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "program": "",
                "notes": "Distribusi rollout manual.",
                "assigned_staff": [self.user.pk],
            },
            user=self.user,
            forced_distribution_type=Distribution.DistributionType.LPLPO,
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data["distribution_type"],
            Distribution.DistributionType.LPLPO,
        )

    def test_distribution_form_does_not_expose_document_number(self):
        form = DistributionForm(
            user=self.user,
            forced_distribution_type=Distribution.DistributionType.LPLPO,
        )
        self.assertNotIn("document_number", form.fields)

    def test_distribution_form_edit_keeps_instance_distribution_type_when_hidden(self):
        dist = self._create_distribution(
            distribution_type=Distribution.DistributionType.LPLPO,
        )
        self._link_lplpo_source(dist)

        form = DistributionForm(
            data={
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "program": "",
                "notes": "Direvisi",
                "assigned_staff": [self.user.pk],
            },
            instance=dist,
            user=self.user,
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data["distribution_type"],
            Distribution.DistributionType.LPLPO,
        )

    def test_distribution_form_special_request_does_not_allow_manual_number(self):
        form = DistributionForm(
            data={
                "document_number": "MANUAL-NUMBER",
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "program": "",
                "notes": "",
                "assigned_staff": [self.user.pk],
            },
            user=self.user,
            forced_distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertNotIn("document_number", form.cleaned_data)

    # --- Verify workflow ---

    def test_verify_submitted_to_verified(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        response = self.client.post(
            reverse("distribution:distribution_verify", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.stock.refresh_from_db()
        reserved_item = dist.items.get()
        self.assertEqual(dist.status, Distribution.Status.VERIFIED)
        self.assertEqual(dist.verified_by, self.user)
        self.assertIsNotNone(dist.verified_at)
        self.assertEqual(self.stock.reserved, Decimal("40"))
        self.assertEqual(reserved_item.reserved_quantity, Decimal("40"))

    def test_verify_rechecks_locked_distribution_state_before_reserving(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        stale_distribution = Distribution.objects.get(pk=dist.pk)

        execute_distribution_verification(dist, self.user)

        with self.assertRaises(DistributionWorkflowError):
            execute_distribution_verification(stale_distribution, self.user)

        dist.refresh_from_db()
        self.stock.refresh_from_db()
        reserved_item = dist.items.get()
        self.assertEqual(dist.status, Distribution.Status.VERIFIED)
        self.assertEqual(self.stock.reserved, Decimal("40"))
        self.assertEqual(reserved_item.reserved_quantity, Decimal("40"))

    def test_verify_requires_approved_qty(self):
        dist = self._create_distribution(
            status=Distribution.Status.SUBMITTED, with_items=False
        )
        DistributionItem.objects.create(
            distribution=dist,
            item=self.item,
            quantity_requested=Decimal("50"),
            quantity_approved=None,
            stock=self.stock,
        )
        response = self.client.post(
            reverse("distribution:distribution_verify", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)  # unchanged

    def test_verify_requires_stock_batch(self):
        dist = self._create_distribution(
            status=Distribution.Status.SUBMITTED, with_items=False
        )
        DistributionItem.objects.create(
            distribution=dist,
            item=self.item,
            quantity_requested=Decimal("50"),
            quantity_approved=Decimal("40"),
            stock=None,
        )
        response = self.client.post(
            reverse("distribution:distribution_verify", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)  # unchanged

    def test_verify_insufficient_stock_fails(self):
        self.stock.quantity = Decimal("10")
        self.stock.save(update_fields=["quantity", "updated_at"])
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)

        response = self.client.post(
            reverse("distribution:distribution_verify", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)

    def test_verified_distribution_reduces_lplpo_review_stock_column(self):
        verified_dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        response = self.client.post(
            reverse("distribution:distribution_verify", args=[verified_dist.pk])
        )
        self.assertEqual(response.status_code, 302)

        lplpo = LPLPO.objects.create(
            facility=self.facility,
            bulan=3,
            tahun=2026,
            status=LPLPO.Status.PIC_VERIFIED,
            created_by=self.user,
        )
        lplpo.items.create(
            item=self.item,
            pemberian_jumlah=Decimal("10"),
            stock_awal=Decimal("0"),
            penerimaan=Decimal("0"),
            pemakaian=Decimal("0"),
        )

        response = self.client.get(reverse("lplpo:lplpo_review", args=[lplpo.pk]))

        self.assertEqual(response.status_code, 200)
        first_group = next(iter(response.context["grouped"].values()))
        self.assertEqual(first_group[0]["stock_gudang"], Decimal("160"))

    # --- Prepare workflow ---

    def test_prepare_verified_to_prepared(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            assigned_users=[self.user],
        )
        response = self.client.post(
            reverse("distribution:distribution_prepare", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.PREPARED)

    def test_assigned_staff_can_prepare_draft_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_prepare", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.PREPARED)

    def test_non_assigned_staff_cannot_prepare_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.other_preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_prepare", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 403)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DRAFT)

    def test_assigned_staff_can_submit_prepared_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.PREPARED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_submit", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)

    def test_generic_prepare_is_blocked_for_allocation_child(self):
        allocation = Allocation.objects.create(
            allocation_date=date(2026, 3, 10),
            created_by=self.user,
        )
        dist = self._create_distribution(
            status=Distribution.Status.VERIFIED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            allocation=allocation,
        )

        response = self.client.post(
            reverse("distribution:distribution_prepare", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.VERIFIED)

    # --- Distribute workflow (stock deduction + transaction) ---

    def test_distribute_deducts_stock_and_creates_transaction(self):
        precise_price = Decimal("5000.123456789123456")
        self.stock.unit_price = precise_price
        self.stock.save(update_fields=["unit_price", "updated_at"])
        dist = self._create_distribution(status=Distribution.Status.VERIFIED)
        response = self.client.post(
            reverse("distribution:distribution_distribute", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)

        dist.refresh_from_db()
        self.stock.refresh_from_db()

        self.assertEqual(dist.status, Distribution.Status.DISTRIBUTED)
        self.assertEqual(dist.approved_by, self.user)
        self.assertIsNotNone(dist.approved_at)
        self.assertIsNotNone(dist.distributed_date)
        self.assertEqual(self.stock.quantity, Decimal("160"))  # 200 - 40
        self.assertEqual(self.stock.reserved, Decimal("0"))

        txn = Transaction.objects.get(
            reference_type=Transaction.ReferenceType.DISTRIBUTION,
            reference_id=dist.id,
        )
        self.assertEqual(txn.transaction_type, Transaction.TransactionType.OUT)
        self.assertEqual(txn.quantity, Decimal("40"))
        self.assertEqual(txn.item, self.item)
        self.assertEqual(txn.unit_price, precise_price)

        distribution_item = dist.items.get()
        self.assertEqual(distribution_item.reserved_quantity, Decimal("0"))
        self.assertEqual(distribution_item.issued_batch_lot, "BATCH-D01")
        self.assertEqual(distribution_item.issued_expiry_date.isoformat(), "2027-12-31")
        self.assertEqual(distribution_item.issued_unit_price, precise_price)
        self.assertEqual(distribution_item.issued_sumber_dana, self.funding_source)

    def test_assigned_gudang_can_distribute_verified_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.VERIFIED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_distribute", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.stock.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DISTRIBUTED)
        self.assertEqual(dist.approved_by, self.preparer_user)
        self.assertEqual(self.stock.quantity, Decimal("160"))
        self.assertEqual(self.stock.reserved, Decimal("0"))

    def test_non_assigned_gudang_cannot_distribute_assigned_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.VERIFIED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.other_preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_distribute", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 403)
        dist.refresh_from_db()
        self.stock.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.VERIFIED)
        self.assertIsNone(dist.approved_by)
        self.assertEqual(self.stock.quantity, Decimal("200"))
        self.assertEqual(self.stock.reserved, Decimal("40"))

    def test_distribute_insufficient_stock_fails(self):
        dist = self._create_distribution(status=Distribution.Status.VERIFIED)
        # reserved must never exceed physical quantity (database constraint).
        self.stock.quantity = Decimal("10")
        self.stock.reserved = Decimal("10")
        self.stock.save()
        response = self.client.post(
            reverse("distribution:distribution_distribute", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.VERIFIED)  # unchanged
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, Decimal("10"))  # unchanged

    def test_generic_distribute_is_blocked_for_allocation_child(self):
        allocation = Allocation.objects.create(
            allocation_date=date(2026, 3, 10),
            created_by=self.user,
        )
        dist = self._create_distribution(
            status=Distribution.Status.PREPARED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            allocation=allocation,
        )

        response = self.client.post(
            reverse("distribution:distribution_distribute", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.stock.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.PREPARED)
        self.assertEqual(self.stock.quantity, Decimal("200"))
        self.assertEqual(self.stock.reserved, Decimal("40"))

    # --- Reject workflow ---

    def test_reject_submitted_to_rejected(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        response = self.client.post(
            reverse("distribution:distribution_reject", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.REJECTED)

    def test_reject_only_from_submitted(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        response = self.client.post(
            reverse("distribution:distribution_reject", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DRAFT)  # unchanged

    # --- Reset-to-draft workflow ---

    def test_reset_to_draft_from_submitted(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        response = self.client.post(
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DRAFT)

    def test_reset_to_draft_clears_verification_and_distribution_fields(self):
        dist = self._create_distribution(status=Distribution.Status.VERIFIED)
        dist.verified_by = self.user
        dist.verified_at = timezone.now()
        dist.approved_by = self.user
        dist.approved_at = timezone.now()
        dist.distributed_date = timezone.now().date()
        dist.save(
            update_fields=[
                "verified_by",
                "verified_at",
                "approved_by",
                "approved_at",
                "distributed_date",
                "updated_at",
            ]
        )

        response = self.client.post(
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)

        dist.refresh_from_db()
        self.stock.refresh_from_db()
        reserved_item = dist.items.get()
        self.assertEqual(dist.status, Distribution.Status.DRAFT)
        self.assertIsNone(dist.verified_by)
        self.assertIsNone(dist.verified_at)
        self.assertIsNone(dist.approved_by)
        self.assertIsNone(dist.approved_at)
        self.assertIsNone(dist.distributed_date)
        self.assertEqual(self.stock.reserved, Decimal("0"))
        self.assertEqual(reserved_item.reserved_quantity, Decimal("0"))

    def test_reset_to_draft_blocked_for_distributed(self):
        dist = self._create_distribution(status=Distribution.Status.DISTRIBUTED)
        response = self.client.post(
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DISTRIBUTED)  # unchanged

    def test_assigned_staff_can_reset_to_draft_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.SUBMITTED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DRAFT)

    def test_non_assigned_staff_cannot_reset_to_draft_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.SUBMITTED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.other_preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 403)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)

    def test_approve_scope_fallback_can_reset_without_assignments(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        self.client.force_login(self.kepala_user)

        response = self.client.post(
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DRAFT)

    # --- Step-back workflow ---

    def test_step_back_submitted_to_draft(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.PREPARED)

    def test_step_back_prepared_to_verified(self):
        dist = self._create_distribution(status=Distribution.Status.PREPARED)
        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DRAFT)


    def test_reset_to_draft_blocked_for_allocation_distribution(self):
        allocation = Allocation.objects.create(
            allocation_date=date(2026, 3, 10),
            created_by=self.user,
        )
        dist = self._create_distribution(
            status=Distribution.Status.VERIFIED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            allocation=allocation,
        )

        response = self.client.post(
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)

        dist.refresh_from_db()
        self.stock.refresh_from_db()
        reserved_item = dist.items.get()
        self.assertEqual(dist.status, Distribution.Status.VERIFIED)
        self.assertEqual(self.stock.reserved, Decimal("40"))
        self.assertEqual(reserved_item.reserved_quantity, Decimal("40"))
        messages = [message.message for message in get_messages(response.wsgi_request)]
        self.assertIn(
            "Distribusi alokasi tidak dapat dikembalikan ke Draft dari modul distribusi. Gunakan step-back pada alokasi induk.",
            messages,
        )

    def test_step_back_blocked_for_allocation_distribution(self):
        allocation = Allocation.objects.create(
            allocation_date=date(2026, 3, 10),
            created_by=self.user,
        )
        dist = self._create_distribution(
            status=Distribution.Status.PREPARED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            allocation=allocation,
        )

        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)

        dist.refresh_from_db()
        self.stock.refresh_from_db()
        reserved_item = dist.items.get()
        self.assertEqual(dist.status, Distribution.Status.PREPARED)
        self.assertEqual(self.stock.reserved, Decimal("40"))
        self.assertEqual(reserved_item.reserved_quantity, Decimal("40"))
        messages = [message.message for message in get_messages(response.wsgi_request)]
        self.assertIn(
            "Distribusi alokasi tidak dapat dikembalikan ke status sebelumnya dari modul distribusi. Gunakan step-back pada alokasi induk.",
            messages,
        )

    def test_step_back_rejected_to_submitted(self):
        dist = self._create_distribution(status=Distribution.Status.REJECTED)
        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)

    def test_step_back_clears_verification_when_back_to_submitted(self):
        dist = self._create_distribution(status=Distribution.Status.VERIFIED)
        dist.verified_by = self.user
        dist.verified_at = timezone.now()
        dist.save(update_fields=["verified_by", "verified_at", "updated_at"])

        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)

        dist.refresh_from_db()
        self.stock.refresh_from_db()
        reserved_item = dist.items.get()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)
        self.assertIsNone(dist.verified_by)
        self.assertIsNone(dist.verified_at)
        self.assertEqual(self.stock.reserved, Decimal("0"))
        self.assertEqual(reserved_item.reserved_quantity, Decimal("0"))

    def test_step_back_blocked_for_distributed(self):
        dist = self._create_distribution(status=Distribution.Status.DISTRIBUTED)
        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.DISTRIBUTED)  # unchanged

    def test_assigned_staff_can_step_back_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.SUBMITTED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.PREPARED)

    def test_non_assigned_staff_cannot_step_back_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.SUBMITTED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.other_preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 403)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)

    def test_approve_scope_fallback_can_step_back_without_assignments(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        self.client.force_login(self.kepala_user)

        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.PREPARED)

    # --- Delete workflow ---

    def test_delete_allowed_for_draft(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        response = self.client.post(
            reverse("distribution:distribution_delete", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Distribution.objects.filter(pk=dist.pk).exists())


    def test_delete_allowed_for_empty_draft(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            with_items=False,
        )
        response = self.client.post(
            reverse("distribution:distribution_delete", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Distribution.objects.filter(pk=dist.pk).exists())

    def test_delete_allowed_for_rejected(self):
        dist = self._create_distribution(status=Distribution.Status.REJECTED)
        response = self.client.post(
            reverse("distribution:distribution_delete", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Distribution.objects.filter(pk=dist.pk).exists())

    def test_delete_blocked_for_generated_lplpo_distribution(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        lplpo = self._link_lplpo_source(dist, status=LPLPO.Status.APPROVED)

        response = self.client.post(
            reverse("distribution:distribution_delete", args=[dist.pk]),
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Distribution.objects.filter(pk=dist.pk).exists())
        lplpo.refresh_from_db()
        self.assertEqual(lplpo.distribution_id, dist.pk)
        self.assertTrue(
            any(
                "Distribusi hasil generate LPLPO tidak dapat dihapus."
                in message.message
                for message in get_messages(response.wsgi_request)
            )
        )

    def test_delete_blocked_for_submitted(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        response = self.client.post(
            reverse("distribution:distribution_delete", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Distribution.objects.filter(pk=dist.pk).exists())

    def test_delete_blocked_for_distributed(self):
        dist = self._create_distribution(status=Distribution.Status.DISTRIBUTED)
        response = self.client.post(
            reverse("distribution:distribution_delete", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Distribution.objects.filter(pk=dist.pk).exists())

    def test_assigned_staff_can_delete_draft_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_delete", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Distribution.objects.filter(pk=dist.pk).exists())

    def test_non_assigned_staff_cannot_delete_draft_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.other_preparer_user)

        response = self.client.post(
            reverse("distribution:distribution_delete", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Distribution.objects.filter(pk=dist.pk).exists())

    def test_approve_scope_fallback_can_delete_without_assignments(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        self.client.force_login(self.kepala_user)

        response = self.client.post(
            reverse("distribution:distribution_delete", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Distribution.objects.filter(pk=dist.pk).exists())

    def test_generated_lplpo_distribution_can_be_returned_to_puskesmas(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        lplpo = self._link_lplpo_source(dist, status=LPLPO.Status.APPROVED)
        lplpo.verified_by = self.preparer_user
        lplpo.verified_at = timezone.now()
        lplpo.reviewed_by = self.kepala_user
        lplpo.reviewed_at = timezone.now()
        lplpo.approved_by = self.user
        lplpo.approved_at = timezone.now()
        lplpo.save(
            update_fields=[
                "verified_by",
                "verified_at",
                "reviewed_by",
                "reviewed_at",
                "approved_by",
                "approved_at",
                "updated_at",
            ]
        )

        response = self.client.post(
            reverse(
                "distribution:distribution_return_lplpo_to_puskesmas",
                args=[dist.pk],
            ),
            {"rejection_reason": "Perbaiki data permintaan dan ajukan ulang."},
        )

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(
            response,
            reverse("lplpo:lplpo_detail", args=[lplpo.pk]),
        )
        self.assertFalse(Distribution.objects.filter(pk=dist.pk).exists())
        lplpo.refresh_from_db()
        self.assertEqual(lplpo.status, LPLPO.Status.REJECTED_PUSKESMAS)
        self.assertIsNone(lplpo.distribution)
        self.assertIsNone(lplpo.verified_by)
        self.assertIsNone(lplpo.verified_at)
        self.assertIsNone(lplpo.reviewed_by)
        self.assertIsNone(lplpo.reviewed_at)
        self.assertIsNone(lplpo.approved_by)
        self.assertIsNone(lplpo.approved_at)
        self.assertEqual(
            lplpo.rejection_reason,
            "Perbaiki data permintaan dan ajukan ulang.",
        )

    def test_return_to_puskesmas_requires_rejection_reason(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        lplpo = self._link_lplpo_source(dist, status=LPLPO.Status.APPROVED)

        response = self.client.post(
            reverse(
                "distribution:distribution_return_lplpo_to_puskesmas",
                args=[dist.pk],
            ),
            {"rejection_reason": "   "},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Distribution.objects.filter(pk=dist.pk).exists())
        lplpo.refresh_from_db()
        self.assertEqual(lplpo.status, LPLPO.Status.APPROVED)
        self.assertEqual(lplpo.distribution_id, dist.pk)
        self.assertEqual(lplpo.rejection_reason, "")
        self.assertIn(
            "Alasan penolakan wajib diisi.",
            [message.message for message in get_messages(response.wsgi_request)],
        )

    def test_return_to_puskesmas_blocked_for_non_lplpo_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        )

        response = self.client.post(
            reverse(
                "distribution:distribution_return_lplpo_to_puskesmas",
                args=[dist.pk],
            ),
            {"rejection_reason": "Tidak relevan."},
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Distribution.objects.filter(pk=dist.pk).exists())

    def test_return_to_puskesmas_blocked_for_distributed_lplpo(self):
        dist = self._create_distribution(status=Distribution.Status.DISTRIBUTED)
        lplpo = self._link_lplpo_source(dist, status=LPLPO.Status.CLOSED)

        response = self.client.post(
            reverse(
                "distribution:distribution_return_lplpo_to_puskesmas",
                args=[dist.pk],
            ),
            {"rejection_reason": "Terlambat."},
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Distribution.objects.filter(pk=dist.pk).exists())
        lplpo.refresh_from_db()
        self.assertEqual(lplpo.status, LPLPO.Status.CLOSED)

    def test_distribution_detail_shows_return_to_puskesmas_button_for_generated_lplpo(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        self._link_lplpo_source(dist, status=LPLPO.Status.APPROVED)

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="return-lplpo-btn"')

    def test_generated_lplpo_detail_hides_generic_delete_for_assigned_gudang(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            assigned_users=[self.preparer_user],
        )
        self._link_lplpo_source(dist, status=LPLPO.Status.APPROVED)
        self.client.force_login(self.preparer_user)

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="return-lplpo-btn"')
        self.assertNotContains(response, "Hapus Dokumen")

    def test_assigned_gudang_can_return_generated_lplpo_to_puskesmas(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            assigned_users=[self.preparer_user],
        )
        lplpo = self._link_lplpo_source(dist, status=LPLPO.Status.APPROVED)
        self.client.force_login(self.preparer_user)

        response = self.client.post(
            reverse(
                "distribution:distribution_return_lplpo_to_puskesmas",
                args=[dist.pk],
            ),
            {"rejection_reason": "Data perlu diperbaiki sebelum distribusi."},
        )

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(
            response,
            reverse("distribution:distribution_list"),
        )
        self.assertFalse(Distribution.objects.filter(pk=dist.pk).exists())
        lplpo.refresh_from_db()
        self.assertEqual(lplpo.status, LPLPO.Status.REJECTED_PUSKESMAS)
        self.assertIsNone(lplpo.distribution)
        self.assertEqual(
            lplpo.rejection_reason,
            "Data perlu diperbaiki sebelum distribusi.",
        )

    # --- Edit access ---

    def test_edit_allowed_for_draft(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        response = self.client.get(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            secure=True,
            HTTP_HOST="localhost",
        )
        self.assertEqual(response.status_code, 200)

    def test_edit_reloads_row_after_concurrent_submission(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            assigned_users=[self.user],
        )
        item_line = dist.items.get()
        stale_draft = Distribution.objects.get(pk=dist.pk)

        execute_distribution_preparation(dist)
        execute_distribution_submission(dist, self.user)
        dist.refresh_from_db()
        issued_number = dist.document_number

        with patch(
            "apps.distribution.views.get_object_or_404", return_value=stale_draft
        ):
            response = self.client.post(
                reverse("distribution:distribution_edit", args=[dist.pk]),
                {
                    "request_date": "2026-04-10",
                    "facility": self.facility.pk,
                    "notes": "Perubahan yang terlambat",
                    "assigned_staff": [self.user.pk],
                    "items-TOTAL_FORMS": "1",
                    "items-INITIAL_FORMS": "1",
                    "items-MIN_NUM_FORMS": "0",
                    "items-MAX_NUM_FORMS": "1000",
                    "items-0-id": item_line.pk,
                    "items-0-item": self.item.pk,
                    "items-0-quantity_requested": "50",
                    "items-0-quantity_approved": "40",
                    "items-0-stock": self.stock.pk,
                    "items-0-notes": "",
                },
                secure=True,
                HTTP_HOST="localhost",
            )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)
        self.assertEqual(dist.document_number, issued_number)
        self.assertEqual(str(dist.request_date), "2026-03-10")
        self.assertEqual(dist.notes, "")

    def test_generated_lplpo_edit_locks_quantity_fields(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        self._link_lplpo_source(dist)

        response = self.client.get(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            secure=True,
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Distribusi ini dibuat dari review LPLPO")
        self.assertFalse(response.context["allow_item_row_mutation"])

        item_form = response.context["formset"].forms[0]
        self.assertTrue(item_form.fields["item"].disabled)
        self.assertTrue(item_form.fields["quantity_requested"].disabled)
        self.assertTrue(item_form.fields["quantity_approved"].disabled)

    def test_generated_lplpo_edit_post_ignores_quantity_tampering(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        self._link_lplpo_source(dist)
        item_line = dist.items.get()
        original_requested = item_line.quantity_requested
        original_approved = item_line.quantity_approved

        response = self.client.post(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            {
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "Batch dipilih",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "1",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-id": item_line.pk,
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "999",
                "items-0-quantity_approved": "888",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "Pilih batch utama",
            },
            secure=True,
            HTTP_HOST="localhost",
        )
        self.assertEqual(response.status_code, 302)

        item_line.refresh_from_db()
        dist.refresh_from_db()
        self.assertEqual(item_line.quantity_requested, original_requested)
        self.assertEqual(item_line.quantity_approved, original_approved)
        self.assertEqual(item_line.stock_id, self.stock.pk)
        self.assertEqual(item_line.notes, "Pilih batch utama")
        self.assertEqual(dist.notes, "Batch dipilih")

    def test_generated_lplpo_edit_allows_zero_requested_split(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        self._link_lplpo_source(dist)
        item_line = dist.items.get()
        item_line.quantity_requested = Decimal("0.00")
        item_line.save(update_fields=["quantity_requested"])

        response = self.client.post(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            {
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "Batch zero split",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "1",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-id": item_line.pk,
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "0",
                "items-0-quantity_approved": "40",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "Pilih batch untuk split kecil",
            },
            secure=True,
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 302)
        item_line.refresh_from_db()
        dist.refresh_from_db()
        self.assertEqual(item_line.quantity_requested, Decimal("0.00"))
        self.assertEqual(item_line.quantity_approved, Decimal("40.00"))
        self.assertEqual(item_line.notes, "Pilih batch untuk split kecil")
        self.assertEqual(dist.notes, "Batch zero split")

    def test_generated_lplpo_edit_reallocates_stale_source_layer_splits(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            with_items=False,
        )
        self._link_lplpo_source(dist)
        self.stock.quantity = Decimal("0.00")
        self.stock.save(update_fields=["quantity", "updated_at"])
        stale_stock = Stock.objects.create(
            item=self.item,
            location=self.location,
            batch_lot="BATCH-STALE-A",
            expiry_date=date(2099, 1, 1),
            quantity=Decimal("0.00"),
            reserved=Decimal("0.00"),
            unit_price=Decimal("5000"),
            sumber_dana=self.funding_source,
            source_document_number="RCV-STALE-A",
        )
        replacement_stock = Stock.objects.create(
            item=self.item,
            location=self.location,
            batch_lot="BATCH-STALE-B",
            expiry_date=date(2099, 1, 1),
            quantity=Decimal("3.00"),
            reserved=Decimal("0.00"),
            unit_price=Decimal("5000"),
            sumber_dana=self.funding_source,
            source_document_number="RCV-STALE-B",
        )
        another_replacement_stock = Stock.objects.create(
            item=self.item,
            location=self.location,
            batch_lot="BATCH-STALE-C",
            expiry_date=date(2099, 1, 1),
            quantity=Decimal("3.00"),
            reserved=Decimal("0.00"),
            unit_price=Decimal("5000"),
            sumber_dana=self.funding_source,
            source_document_number="RCV-STALE-C",
        )
        remaining_stock = Stock.objects.create(
            item=self.item,
            location=self.location,
            batch_lot="BATCH-STALE-D",
            expiry_date=date(2099, 1, 1),
            quantity=Decimal("4.00"),
            reserved=Decimal("0.00"),
            unit_price=Decimal("5000"),
            sumber_dana=self.funding_source,
            source_document_number="RCV-STALE-D",
        )
        first_line = DistributionItem.objects.create(
            distribution=dist,
            item=self.item,
            quantity_requested=Decimal("6.00"),
            quantity_approved=Decimal("6.00"),
            stock=stale_stock,
        )
        second_line = DistributionItem.objects.create(
            distribution=dist,
            item=self.item,
            quantity_requested=Decimal("4.00"),
            quantity_approved=Decimal("4.00"),
            stock=remaining_stock,
        )

        response = self.client.post(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            {
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "Batch disesuaikan ulang",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "2",
                "items-INITIAL_FORMS": "2",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-id": first_line.pk,
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "6",
                "items-0-quantity_approved": "6",
                "items-0-stock": stale_stock.pk,
                "items-0-notes": "Rebuild split A",
                "items-1-id": second_line.pk,
                "items-1-item": self.item.pk,
                "items-1-quantity_requested": "4",
                "items-1-quantity_approved": "4",
                "items-1-stock": remaining_stock.pk,
                "items-1-notes": "Rebuild split B",
            },
            secure=True,
            HTTP_HOST="localhost",
        )

        dist.refresh_from_db()
        distribution_items = list(
            dist.items.select_related("stock").order_by("stock__batch_lot")
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(distribution_items), 3)
        self.assertEqual(
            {item.stock for item in distribution_items},
            {
                replacement_stock,
                another_replacement_stock,
                remaining_stock,
            },
        )
        self.assertEqual(
            sum(item.quantity_requested for item in distribution_items),
            Decimal("10.00"),
        )
        self.assertEqual(
            sum(item.quantity_approved for item in distribution_items),
            Decimal("10.00"),
        )
        self.assertTrue(
            all(
                item.quantity_approved <= item.stock.available_quantity
                for item in distribution_items
            )
        )
        self.assertTrue(
            all(
                item.notes == "Rebuild split A\nRebuild split B"
                for item in distribution_items
            )
        )
        self.assertEqual(dist.notes, "Batch disesuaikan ulang")

    def test_generated_lplpo_reallocation_preserves_valid_submitted_batches(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            with_items=False,
        )
        self._link_lplpo_source(dist)
        self.stock.quantity = Decimal("0.00")
        self.stock.save(update_fields=["quantity", "updated_at"])
        other_item = Item.objects.create(
            nama_barang="Cefixime 100mg",
            satuan=self.unit,
            kategori=self.category,
            minimum_stock=Decimal("0"),
        )
        stale_stock = Stock.objects.create(
            item=self.item,
            location=self.location,
            batch_lot="BATCH-PARTIAL-STALE",
            expiry_date=date(2099, 1, 1),
            quantity=Decimal("0.00"),
            reserved=Decimal("0.00"),
            unit_price=Decimal("5000"),
            sumber_dana=self.funding_source,
            source_document_number="RCV-PARTIAL-STALE",
        )
        replacement_stock = Stock.objects.create(
            item=self.item,
            location=self.location,
            batch_lot="BATCH-PARTIAL-REPLACEMENT",
            expiry_date=date(2099, 1, 1),
            quantity=Decimal("5.00"),
            reserved=Decimal("0.00"),
            unit_price=Decimal("5000"),
            sumber_dana=self.funding_source,
            source_document_number="RCV-PARTIAL-REPLACEMENT",
        )
        original_other_stock = Stock.objects.create(
            item=other_item,
            location=self.location,
            batch_lot="BATCH-OTHER-FEFO",
            expiry_date=date(2099, 1, 1),
            quantity=Decimal("4.00"),
            reserved=Decimal("0.00"),
            unit_price=Decimal("6000"),
            sumber_dana=self.funding_source,
            source_document_number="RCV-OTHER-FEFO",
        )
        submitted_other_stock = Stock.objects.create(
            item=other_item,
            location=self.location,
            batch_lot="BATCH-OTHER-SUBMITTED",
            expiry_date=date(2099, 2, 1),
            quantity=Decimal("4.00"),
            reserved=Decimal("0.00"),
            unit_price=Decimal("6000"),
            sumber_dana=self.funding_source,
            source_document_number="RCV-OTHER-SUBMITTED",
        )
        first_line = DistributionItem.objects.create(
            distribution=dist,
            item=self.item,
            quantity_requested=Decimal("5.00"),
            quantity_approved=Decimal("5.00"),
            stock=stale_stock,
        )
        second_line = DistributionItem.objects.create(
            distribution=dist,
            item=other_item,
            quantity_requested=Decimal("4.00"),
            quantity_approved=Decimal("4.00"),
            stock=original_other_stock,
        )

        response = self.client.post(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            {
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "Batch sebagian disesuaikan",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "2",
                "items-INITIAL_FORMS": "2",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-id": first_line.pk,
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "5",
                "items-0-quantity_approved": "5",
                "items-0-stock": stale_stock.pk,
                "items-0-notes": "Reallocate unavailable item",
                "items-1-id": second_line.pk,
                "items-1-item": other_item.pk,
                "items-1-quantity_requested": "4",
                "items-1-quantity_approved": "4",
                "items-1-stock": submitted_other_stock.pk,
                "items-1-notes": "Keep submitted batch",
            },
            secure=True,
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 302)
        rebuilt_rows = {
            item.item_id: item
            for item in dist.items.select_related("stock").order_by("item_id")
        }
        self.assertEqual(rebuilt_rows[self.item.pk].stock, replacement_stock)
        self.assertEqual(rebuilt_rows[other_item.pk].stock, submitted_other_stock)
        self.assertEqual(rebuilt_rows[other_item.pk].notes, "Keep submitted batch")

    def test_generated_lplpo_edit_rejects_added_rows(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        self._link_lplpo_source(dist)
        item_line = dist.items.get()

        response = self.client.post(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            {
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "2",
                "items-INITIAL_FORMS": "1",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-id": item_line.pk,
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "50",
                "items-0-quantity_approved": "40",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "",
                "items-1-item": self.item.pk,
                "items-1-quantity_requested": "10",
                "items-1-quantity_approved": "10",
                "items-1-stock": self.stock.pk,
                "items-1-notes": "Baris tambahan",
            },
            secure=True,
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Baris distribusi hasil LPLPO tidak dapat ditambah, dihapus, atau diganti pada tahap pemilihan batch.",
        )
        self.assertEqual(dist.items.count(), 1)

    def test_create_distribution_saves_assigned_staff(self):
        staff = User.objects.create_user(
            username="petugas_bantu",
            password="secret12345",
            full_name="Petugas Bantu",
        )
        response = self.client.post(
            reverse("distribution:special_request_create"),
            {
                "document_number": "",
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "",
                "assigned_staff": [self.user.pk, staff.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "50",
                "items-0-quantity_approved": "40",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)

        dist = Distribution.objects.latest("id")
        self.assertEqual(
            dist.distribution_type,
            Distribution.DistributionType.SPECIAL_REQUEST,
        )
        assigned_usernames = list(
            dist.staff_assignments.order_by("user__username").values_list(
                "user__username", flat=True
            )
        )
        self.assertEqual(assigned_usernames, ["gudang_dist", "petugas_bantu"])

    def test_create_distribution_saves_program(self):
        response = self.client.post(
            reverse("distribution:special_request_create"),
            {
                "document_number": "",
                "request_date": "2026-03-11",
                "facility": self.facility.pk,
                "program": "Imunisasi",
                "notes": "Distribusi program imunisasi",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "10",
                "items-0-quantity_approved": "10",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)

        dist = Distribution.objects.latest("id")
        self.assertEqual(dist.program, "Imunisasi")

    def test_special_request_create_hides_distribution_type_field(self):
        response = self.client.get(reverse("distribution:special_request_create"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Distribution Type")
        self.assertNotContains(response, "Tipe Distribusi")

    def test_special_request_create_keeps_item_row_mutation_enabled(self):
        response = self.client.get(reverse("distribution:special_request_create"))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["allow_item_row_mutation"])
        self.assertContains(response, "Tambah Baris")
        self.assertContains(response, "Hapus Semua")
        self.assertNotContains(
            response,
            "Baris item berasal dari LPLPO sumber dan tidak dapat ditambah atau dihapus pada tahap ini.",
        )

    def test_special_request_create_explains_system_issued_document_number(self):
        response = self.client.get(reverse("distribution:special_request_create"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Nomor dokumen resmi dikelola sistem dan diterbitkan saat diajukan.",
        )
        self.assertNotContains(response, 'name="document_number"', html=False)
        self.assertNotContains(response, "Konfirmasi Edit Nomor Dokumen")

    def test_special_request_create_uses_versioned_distribution_form_script(self):
        response = self.client.get(reverse("distribution:special_request_create"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "js/item-picker-table.js?v=")
        self.assertContains(response, "js/distribution-form.js?v=")

    def test_special_request_create_exposes_available_stock_column_and_catalog(self):
        response = self.client.get(reverse("distribution:special_request_create"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Stok Tersedia")
        self.assertContains(response, "distribution-stock-catalog")
        self.assertContains(response, '"availableQty": 200.0', html=False)

    def test_distribution_item_form_uses_name_only_item_labels(self):
        form = DistributionItemForm()

        self.assertEqual(form.fields["item"].label_from_instance(self.item), self.item.nama_barang)

    def test_distribution_form_static_asset_removes_old_approved_vs_requested_guard(self):
        asset_path = finders.find("js/distribution-form.js")

        self.assertIsNotNone(asset_path)
        with open(asset_path, encoding="utf-8") as asset_file:
            asset_content = asset_file.read()

        self.assertNotIn(
            "Jumlah disetujui tidak boleh melebihi jumlah diminta.",
            asset_content,
        )
        self.assertNotIn("validateApprovedQty", asset_content)

    def test_special_request_create_keeps_number_unissued_while_draft(self):
        response = self.client.post(
            reverse("distribution:special_request_create"),
            {
                "document_number": "440/1/KD.F/2026",
                "document_number_preview": "440/1/KD.F/2026",
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "50",
                "items-0-quantity_approved": "40",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "",
            },
        )

        self.assertEqual(response.status_code, 302)
        dist = Distribution.objects.latest("id")
        self.assertIsNone(dist.document_number)

    def test_manual_lplpo_create_hides_distribution_type_field(self):
        response = self.client.get(reverse("distribution:manual_lplpo_create"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Distribution Type")
        self.assertNotContains(response, "Tipe Distribusi")

    def test_manual_lplpo_create_keeps_item_row_mutation_enabled(self):
        response = self.client.get(reverse("distribution:manual_lplpo_create"))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["allow_item_row_mutation"])
        self.assertContains(response, "Tambah Baris")
        self.assertContains(response, "Hapus Semua")
        self.assertNotContains(
            response,
            "Baris item berasal dari LPLPO sumber dan tidak dapat ditambah atau dihapus pada tahap ini.",
        )

    def test_manual_lplpo_create_does_not_expose_manual_number_controls(self):
        response = self.client.get(reverse("distribution:manual_lplpo_create"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Buat Distribusi LPLPO")
        self.assertNotContains(response, "Konfirmasi Edit Nomor Dokumen")
        self.assertNotContains(response, "Ubah Nomor")
        self.assertNotContains(response, 'name="document_number"', html=False)

    def test_manual_lplpo_create_saves_lplpo_distribution_without_source_document(self):
        response = self.client.post(
            reverse("distribution:manual_lplpo_create"),
            {
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "Distribusi manual untuk rollout tengah tahun.",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "50",
                "items-0-quantity_approved": "40",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "Batch rollout",
            },
        )

        self.assertEqual(response.status_code, 302)
        dist = Distribution.objects.latest("id")
        self.assertEqual(dist.distribution_type, Distribution.DistributionType.LPLPO)
        self.assertEqual(dist.status, Distribution.Status.DRAFT)
        self.assertIsNone(dist.document_number)
        self.assertFalse(dist.is_generated_lplpo_distribution)
        self.assertEqual(dist.notes, "Distribusi manual untuk rollout tengah tahun.")
        self.assertFalse(hasattr(dist, "lplpo_source"))

    def test_manual_lplpo_edit_keeps_item_row_mutation_enabled(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)

        response = self.client.get(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            secure=True,
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["allow_item_row_mutation"])
        self.assertNotContains(response, "Distribusi ini dibuat dari review LPLPO")

    def test_distribution_list_no_longer_shows_manual_lplpo_create_button(self):
        response = self.client.get(reverse("distribution:distribution_list"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, reverse("distribution:manual_lplpo_create"))
        self.assertNotContains(response, "Buat Distribusi LPLPO")

    def test_history_shows_newest_first_and_special_request_queue_prioritizes_active(self):
        active_recent = Distribution.objects.create(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            document_number="QUEUE-RECENT",
            request_date=date(2026, 1, 1),
            facility=self.facility,
            status=Distribution.Status.DRAFT,
            created_by=self.user,
        )
        allocation = Allocation.objects.create(
            allocation_date=date(2026, 6, 1),
            created_by=self.user,
        )
        active_older = Distribution.objects.create(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            document_number="QUEUE-OLDER",
            request_date=date(2026, 6, 1),
            facility=self.facility,
            status=Distribution.Status.VERIFIED,
            created_by=self.user,
            allocation=allocation,
        )
        distributed_newer = Distribution.objects.create(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            document_number="QUEUE-DISTRIBUTED",
            request_date=date(2026, 7, 1),
            facility=self.facility,
            status=Distribution.Status.DISTRIBUTED,
            created_by=self.user,
        )
        Distribution.objects.filter(pk=active_recent.pk).update(
            created_at=timezone.make_aware(datetime(2026, 7, 17, 9, 0))
        )
        Distribution.objects.filter(pk=active_older.pk).update(
            created_at=timezone.make_aware(datetime(2026, 7, 16, 9, 0))
        )
        Distribution.objects.filter(pk=distributed_newer.pk).update(
            created_at=timezone.make_aware(datetime(2026, 7, 18, 9, 0))
        )

        response = self.client.get(reverse("distribution:distribution_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dibuat")
        self.assertContains(response, "Tanggal Dokumen")
        self.assertContains(response, "17/07/2026")
        self.assertEqual(
            list(response.context["distributions"]),
            [distributed_newer, active_recent, active_older],
        )

        queue_response = self.client.get(reverse("distribution:special_request_list"))
        self.assertEqual(queue_response.status_code, 200)
        self.assertEqual(
            list(queue_response.context["distributions"]), [active_recent, distributed_newer],
        )

    def test_edit_distribution_updates_assigned_staff(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        )
        dist.staff_assignments.create(user=self.user)
        staff = User.objects.create_user(
            username="petugas_ganti",
            password="secret12345",
            full_name="Petugas Ganti",
        )
        item_line = dist.items.first()

        response = self.client.post(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            {
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "Direvisi",
                "assigned_staff": [staff.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "1",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-id": item_line.pk,
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "50",
                "items-0-quantity_approved": "40",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)

        dist.refresh_from_db()
        assigned_usernames = list(
            dist.staff_assignments.order_by("user__username").values_list(
                "user__username", flat=True
            )
        )
        self.assertEqual(assigned_usernames, ["petugas_ganti"])

    def test_distribution_history_shows_report_button(self):
        response = self.client.get(reverse("distribution:distribution_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("distribution:distribution_report"))
        self.assertNotContains(response, "Buat Distribusi")

    def test_distribution_report_endpoint_renders_outbound_report(self):
        response = self.client.get(reverse("distribution:distribution_report"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Laporan Pengeluaran / Distribusi")
        self.assertContains(response, "Semua Distribusi")

    def test_distribution_report_special_request_endpoint_filters_to_special_request(self):
        special_request = self._create_distribution(
            status=Distribution.Status.DISTRIBUTED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            with_items=True,
        )
        allocation = Allocation.objects.create(
            allocation_date=date(2026, 3, 10),
            created_by=self.user,
        )
        allocation_child = self._create_distribution(
            status=Distribution.Status.DISTRIBUTED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            with_items=True,
            allocation=allocation,
        )
        lplpo = self._create_distribution(
            status=Distribution.Status.DISTRIBUTED,
            distribution_type=Distribution.DistributionType.LPLPO,
            with_items=True,
        )

        response = self.client.get(
            reverse("distribution:distribution_report_special_request"),
            {
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, special_request.document_number)
        self.assertContains(response, allocation_child.document_number)
        self.assertNotContains(response, lplpo.document_number)

        allocation_response = self.client.get(
            reverse("distribution:distribution_report_allocation"),
            {
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
            },
        )
        self.assertContains(allocation_response, allocation_child.document_number)
        self.assertNotContains(allocation_response, special_request.document_number)

    def test_distribution_report_tabs_use_dedicated_distribution_urls(self):
        response = self.client.get(reverse("distribution:distribution_report"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("distribution:distribution_report"))
        self.assertContains(response, reverse("distribution:distribution_report_special_request"))
        self.assertContains(response, reverse("distribution:distribution_report_allocation"))
        self.assertContains(response, reverse("distribution:distribution_report_lplpo"))

    def test_distribution_report_endpoints_require_reports_permission(self):
        restricted_user = User.objects.create_user(
            username="puskesmas_no_reports_view",
            role=User.Role.PUSKESMAS,
        )
        self.client.force_login(restricted_user)

        for url_name in (
            "distribution:distribution_report",
            "distribution:distribution_report_special_request",
            "distribution:distribution_report_allocation",
            "distribution:distribution_report_lplpo",
        ):
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 403)

    def test_distribution_list_requires_view_permission(self):
        restricted_user = User.objects.create_user(
            username="puskesmas_no_distribution_view",
            password="secret12345",
            role=User.Role.PUSKESMAS,
        )
        self.client.force_login(restricted_user)

        response = self.client.get(reverse("distribution:distribution_list"))

        self.assertEqual(response.status_code, 403)

    def test_manual_lplpo_create_requires_add_permission(self):
        restricted_user = User.objects.create_user(
            username="puskesmas_no_manual_lplpo_add",
            password="secret12345",
            role=User.Role.PUSKESMAS,
        )
        self.client.force_login(restricted_user)

        response = self.client.get(reverse("distribution:manual_lplpo_create"))

        self.assertEqual(response.status_code, 403)

    def test_manual_lplpo_create_post_requires_add_permission(self):
        restricted_user = User.objects.create_user(
            username="puskesmas_no_manual_lplpo_post",
            password="secret12345",
            role=User.Role.PUSKESMAS,
        )
        self.client.force_login(restricted_user)

        response = self.client.post(
            reverse("distribution:manual_lplpo_create"),
            {
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "Unauthorized manual LPLPO attempt.",
                "assigned_staff": [restricted_user.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "50",
                "items-0-quantity_approved": "40",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "Batch rollout",
            },
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(
            Distribution.objects.filter(
                notes="Unauthorized manual LPLPO attempt.",
                distribution_type=Distribution.DistributionType.LPLPO,
            ).exists()
        )

    def test_distribution_list_hides_report_button_without_reports_permission(self):
        restricted_user = User.objects.create_user(
            username="gudang_without_reports_access",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(restricted_user, overwrite=True)
        ModuleAccess.objects.filter(
            user=restricted_user,
            module=ModuleAccess.Module.REPORTS,
        ).update(scope=ModuleAccess.Scope.NONE)
        self.client.force_login(restricted_user)

        response = self.client.get(reverse("distribution:distribution_list"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(
            response,
            reverse("distribution:distribution_report"),
        )

    def test_special_request_list_filters_special_request_records(self):
        special_request = self._create_distribution(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST
        )
        allocation = Allocation.objects.create(
            allocation_date=date(2026, 3, 10),
            created_by=self.user,
        )
        allocation_child = self._create_distribution(
            status=Distribution.Status.VERIFIED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            allocation=allocation,
            facility=self.rs_facility,
        )
        history_only = self._create_distribution(
            distribution_type=Distribution.DistributionType.LPLPO,
            with_items=False,
            facility=self.rs_facility,
        )

        response = self.client.get(reverse("distribution:special_request_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.facility.name)
        self.assertNotContains(response, allocation_child.document_number)
        self.assertNotContains(response, self.rs_facility.name)

    def test_allocation_child_detail_hides_parent_actions_without_allocation_access(self):
        allocation = Allocation.objects.create(
            allocation_date=date(2026, 3, 10),
            created_by=self.user,
        )
        verified_child = self._create_distribution(
            status=Distribution.Status.VERIFIED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            allocation=allocation,
        )
        prepared_child = self._create_distribution(
            status=Distribution.Status.PREPARED,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            allocation=allocation,
        )
        distribution_only_user = User.objects.create_user(
            username="distribution_without_allocation_access",
            password="secret12345",
            role=User.Role.ADMIN_UMUM,
        )
        ModuleAccess.objects.update_or_create(
            user=distribution_only_user,
            module=ModuleAccess.Module.DISTRIBUTION,
            defaults={"scope": ModuleAccess.Scope.VIEW},
        )
        ModuleAccess.objects.update_or_create(
            user=distribution_only_user,
            module=ModuleAccess.Module.ALLOCATION,
            defaults={"scope": ModuleAccess.Scope.NONE},
        )
        self.client.force_login(distribution_only_user)

        verified_response = self.client.get(
            reverse("distribution:distribution_detail", args=[verified_child.pk])
        )
        prepared_response = self.client.get(
            reverse("distribution:distribution_detail", args=[prepared_child.pk])
        )

        self.assertEqual(verified_response.status_code, 200)
        self.assertNotContains(
            verified_response,
            reverse(
                "allocation:allocation_distribution_prepare",
                args=[allocation.pk, verified_child.pk],
            ),
        )
        self.assertNotContains(
            verified_response,
            reverse("allocation:allocation_detail", args=[allocation.pk]),
        )
        self.assertEqual(prepared_response.status_code, 200)
        self.assertNotContains(
            prepared_response,
            reverse(
                "allocation:allocation_distribution_deliver",
                args=[allocation.pk, prepared_child.pk],
            ),
        )

    def test_special_request_list_requires_view_permission(self):
        restricted_user = User.objects.create_user(
            username="puskesmas_no_special_request_view",
            password="secret12345",
            role=User.Role.PUSKESMAS,
        )
        self.client.force_login(restricted_user)

        response = self.client.get(reverse("distribution:special_request_list"))

        self.assertEqual(response.status_code, 403)

    def test_detail_shows_assigned_staff(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        dist.staff_assignments.create(user=self.user)

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Petugas")
        self.assertContains(response, str(self.user))

    def test_detail_displays_exact_high_precision_prices_and_values(self):
        self.stock.unit_price = Decimal("1000.1234567890")
        self.stock.save(update_fields=["unit_price", "updated_at"])
        dist = self._create_distribution(status=Distribution.Status.DISTRIBUTED)
        line = dist.items.get()
        line.quantity_requested = Decimal("1.01")
        line.quantity_approved = Decimal("1.01")
        line.save(update_fields=["quantity_requested", "quantity_approved"])

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "1.000,123456789")
        self.assertContains(response, "1.010,12469135689")
        self.assertNotContains(
            response,
            '<td class="text-end">1.000,12</td>',
            html=True,
        )
        self.assertNotContains(
            response,
            '<td class="text-end fw-semibold">1.010,12</td>',
            html=True,
        )

    def test_distribution_detail_requires_view_permission(self):
        dist = self._create_distribution(status=Distribution.Status.DRAFT)
        restricted_user = User.objects.create_user(
            username="puskesmas_no_distribution_detail_view",
            password="secret12345",
            role=User.Role.PUSKESMAS,
        )
        self.client.force_login(restricted_user)

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 403)

    def test_quick_create_facility_adds_option_for_distribution_form(self):
        response = self.client.post(
            reverse("items:quick_create_facility"),
            {
                "code": "PKM-02",
                "name": "Puskesmas Arongan",
                "facility_type": "PUSKESMAS",
                "phone": "0655123456",
                "address": "Jl. Meulaboh",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(
            response.content,
            {
                "id": Facility.objects.get(code="PKM-02").pk,
                "text": "PKM-02 - Puskesmas Arongan",
            },
        )

    def test_quick_create_facility_rejects_duplicate_code(self):
        response = self.client.post(
            reverse("items:quick_create_facility"),
            {
                "code": self.facility.code,
                "name": "Nama Lain",
                "facility_type": "PUSKESMAS",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 400)

    def test_edit_blocked_for_verified(self):
        dist = self._create_distribution(status=Distribution.Status.VERIFIED)
        response = self.client.get(
            reverse("distribution:distribution_edit", args=[dist.pk])
        )
        self.assertEqual(response.status_code, 302)  # redirect with error

    def test_gudang_cannot_verify_distribution(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        gudang = User.objects.create_user(
            username="gudang_only_dist",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(gudang, overwrite=True)
        self.client.force_login(gudang)

        response = self.client.post(
            reverse("distribution:distribution_verify", args=[dist.pk]),
            secure=True,
        )
        self.assertEqual(response.status_code, 403)

    def test_custom_non_kepala_approver_cannot_verify_distribution(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        custom_approver = User.objects.create_user(
            username="distribution_custom_approver",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(custom_approver, overwrite=True)
        ModuleAccess.objects.update_or_create(
            user=custom_approver,
            module=ModuleAccess.Module.DISTRIBUTION,
            defaults={"scope": ModuleAccess.Scope.APPROVE},
        )
        self.client.force_login(custom_approver)

        response = self.client.post(
            reverse("distribution:distribution_verify", args=[dist.pk]),
            secure=True,
        )

        self.assertEqual(response.status_code, 403)
        dist.refresh_from_db()
        self.stock.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.SUBMITTED)
        self.assertEqual(self.stock.reserved, Decimal("0"))

    def test_acting_kepala_can_verify_and_records_authority_exercise(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        delegate = User.objects.create_user(
            username="distribution_acting_kepala",
            password="secret12345",
            role=User.Role.GUDANG,
            full_name="Pelaksana Harian Distribusi",
            nip="1987654321",
        )
        ensure_default_module_access(delegate, overwrite=True)
        now = timezone.now()
        delegation = AuthorityDelegation.objects.create(
            module=ModuleAccess.Module.DISTRIBUTION,
            delegate=delegate,
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(hours=8),
            reason="Kepala Instalasi sedang bertugas di luar kantor.",
            granted_by=self.kepala_user,
        )
        self.client.force_login(delegate)

        response = self.client.post(
            reverse("distribution:distribution_verify", args=[dist.pk]),
            secure=True,
        )

        self.assertEqual(response.status_code, 302)
        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.VERIFIED)
        self.assertEqual(dist.verified_by, delegate)
        exercise = AuthorityExercise.objects.get(
            delegation=delegation,
            actor=delegate,
            action="verify",
            object_id=dist.pk,
        )
        self.assertEqual(exercise.module, ModuleAccess.Module.DISTRIBUTION)
        self.assertEqual(exercise.actor_name_snapshot, delegate.full_name)
        self.assertEqual(exercise.actor_nip_snapshot, delegate.nip)
        self.assertEqual(exercise.authority_title_snapshot, "Plh. Kepala Instalasi")

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk]),
            secure=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["delegated_signature"]["name"],
            delegate.full_name,
        )
        self.assertContains(response, "Plh. Kepala Instalasi")

    def test_permanent_reverification_does_not_render_stale_delegate_signature(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        delegate = User.objects.create_user(
            username="distribution_previous_acting_kepala",
            password="secret12345",
            role=User.Role.GUDANG,
            full_name="Plh Lama Distribusi",
            nip="1987654322",
        )
        ensure_default_module_access(delegate, overwrite=True)
        now = timezone.now()
        AuthorityDelegation.objects.create(
            module=ModuleAccess.Module.DISTRIBUTION,
            delegate=delegate,
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(hours=8),
            reason="Kepala Instalasi sedang bertugas di luar kantor.",
            granted_by=self.kepala_user,
        )
        self.client.force_login(delegate)
        response = self.client.post(
            reverse("distribution:distribution_verify", args=[dist.pk]),
            secure=True,
        )
        self.assertEqual(response.status_code, 302)

        self.client.force_login(self.kepala_user)
        response = self.client.post(
            reverse("distribution:distribution_step_back", args=[dist.pk]),
            secure=True,
        )
        self.assertEqual(response.status_code, 302)
        response = self.client.post(
            reverse("distribution:distribution_verify", args=[dist.pk]),
            secure=True,
        )
        self.assertEqual(response.status_code, 302)

        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.VERIFIED)
        self.assertEqual(dist.verified_by, self.kepala_user)
        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk]),
            secure=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["delegated_signature"])
        self.assertNotContains(response, delegate.full_name)
        self.assertNotContains(response, "Plh. Kepala Instalasi")

    def test_reject_rechecks_locked_distribution_state(self):
        dist = self._create_distribution(status=Distribution.Status.SUBMITTED)
        stale_distribution = Distribution.objects.get(pk=dist.pk)

        execute_distribution_rejection(dist)

        with self.assertRaises(DistributionWorkflowError):
            execute_distribution_rejection(stale_distribution)

        dist.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.REJECTED)

    def test_unassigned_gudang_cannot_distribute_distribution_without_fallback(self):
        dist = self._create_distribution(status=Distribution.Status.VERIFIED)
        gudang = User.objects.create_user(
            username="gudang_only_distribute",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(gudang, overwrite=True)
        self.client.force_login(gudang)

        response = self.client.post(
            reverse("distribution:distribution_distribute", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 403)
        dist.refresh_from_db()
        self.stock.refresh_from_db()
        self.assertEqual(dist.status, Distribution.Status.VERIFIED)
        self.assertIsNone(dist.approved_by)
        self.assertEqual(self.stock.quantity, Decimal("200"))

    def test_unassigned_gudang_does_not_see_distribute_action_for_verified_distribution(self):
        dist = self._create_distribution(status=Distribution.Status.VERIFIED)
        gudang = User.objects.create_user(
            username="gudang_detail_distribute",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(gudang, overwrite=True)
        self.client.force_login(gudang)

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Distribusikan")
        self.assertNotContains(response, 'id="distributeModal"')

    def test_assigned_gudang_sees_distribute_action_for_verified_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.VERIFIED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.preparer_user)

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Distribusikan")
        self.assertContains(response, 'id="distributeModal"')

    def test_kepala_does_not_see_reset_or_step_back_for_assigned_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.VERIFIED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.kepala_user)

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(
            response,
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk]),
        )
        self.assertNotContains(
            response,
            reverse("distribution:distribution_step_back", args=[dist.pk]),
        )
        self.assertNotContains(response, "Kembalikan ke Draft")
        self.assertNotContains(response, "Kembali ke status sebelumnya")

    def test_assigned_gudang_sees_reset_and_step_back_for_verified_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.VERIFIED,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.preparer_user)

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk]),
        )
        self.assertContains(
            response,
            reverse("distribution:distribution_step_back", args=[dist.pk]),
        )
        self.assertContains(response, "Kembalikan ke Draft")
        self.assertContains(response, "Kembali ke status sebelumnya")

    def test_kepala_sees_reset_and_step_back_fallback_without_assignments(self):
        dist = self._create_distribution(status=Distribution.Status.VERIFIED)
        self.client.force_login(self.kepala_user)

        response = self.client.get(
            reverse("distribution:distribution_detail", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            reverse("distribution:distribution_reset_to_draft", args=[dist.pk]),
        )
        self.assertContains(
            response,
            reverse("distribution:distribution_step_back", args=[dist.pk]),
        )

    def test_non_assigned_staff_cannot_edit_draft_distribution(self):
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            assigned_users=[self.preparer_user],
        )
        self.client.force_login(self.other_preparer_user)

        response = self.client.get(
            reverse("distribution:distribution_edit", args=[dist.pk])
        )

        self.assertEqual(response.status_code, 403)

    # --- Model-level validation (Issue #11) ---

    def test_model_clean_allows_approved_above_requested(self):
        """DistributionItem.full_clean() should allow approved quantity above requested."""
        dist = self._create_distribution(with_items=False)
        di = DistributionItem(
            distribution=dist,
            item=self.item,
            quantity_requested=Decimal("50"),
            quantity_approved=Decimal("100"),
            stock=self.stock,
        )
        di.full_clean()

    def test_create_post_allows_approved_above_requested(self):
        """POST to special_request_create may save even when approved quantity exceeds requested."""
        response = self.client.post(
            reverse("distribution:special_request_create"),
            {
                "document_number": "",
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "50",
                "items-0-quantity_approved": "100",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)

        dist = Distribution.objects.latest("id")
        self.assertEqual(dist.items.get().quantity_requested, Decimal("50"))
        self.assertEqual(dist.items.get().quantity_approved, Decimal("100"))

    def test_edit_post_allows_approved_above_requested(self):
        """POST to distribution_edit may save even when approved quantity exceeds requested."""
        dist = self._create_distribution(
            status=Distribution.Status.DRAFT,
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        )
        item_line = dist.items.first()

        response = self.client.post(
            reverse("distribution:distribution_edit", args=[dist.pk]),
            {
                "request_date": "2026-03-10",
                "facility": self.facility.pk,
                "notes": "",
                "assigned_staff": [self.user.pk],
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "1",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-id": item_line.pk,
                "items-0-item": self.item.pk,
                "items-0-quantity_requested": "50",
                "items-0-quantity_approved": "100",
                "items-0-stock": self.stock.pk,
                "items-0-notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)

        item_line.refresh_from_db()
        self.assertEqual(item_line.quantity_requested, Decimal("50"))
        self.assertEqual(item_line.quantity_approved, Decimal("100"))
