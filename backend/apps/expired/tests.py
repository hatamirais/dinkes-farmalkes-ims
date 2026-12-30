from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

from apps.core.tests.ledger import unguarded_ledger
from django.contrib import admin
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.core.tests.mixins import SecureClientDefaultsMixin
from apps.core.models import DocumentNumberRule
from apps.core.numbering import issue_document_number
from apps.expired.forms import ExpiredForm, ExpiredItemForm
from apps.expired.models import Expired, ExpiredItem
from apps.expired.services import (
    ExpiredWorkflowError,
    build_expired_audit_report,
    execute_expired_verification,
)
from apps.items.models import Category, FundingSource, Item, Location, Unit
from apps.stock.models import Stock, Transaction
from apps.users.access import ensure_default_module_access
from apps.users.models import AuthorityDelegation, ModuleAccess, User

from .admin import ExpiredAdmin, ExpiredItemInline


class FormInputParser(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.inputs = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and "name" in attrs:
            self.inputs[attrs["name"]] = attrs


class ExpiredWorkflowTest(SecureClientDefaultsMixin, TestCase):
    """Tests for the expired module workflow transitions, stock posting, and edge cases."""

    def setUp(self):
        super().setUp()
        DocumentNumberRule.objects.get_or_create(
            key=DocumentNumberRule.Key.EXPIRED,
            defaults={
                "label": "Kedaluwarsa",
                "template": "EXP-{year}{month}-{seq}",
                "reset_period": DocumentNumberRule.ResetPeriod.MONTHLY,
                "padding": 5,
            },
        )
        self.user = User.objects.create_superuser(
            username="gudang_expired",
            password="secret12345",
        )
        self.kepala_user = User.objects.create_user(
            username="kepala_instalasi",
            password="secret12345",
            role=User.Role.KEPALA,
            full_name="Kepala Instalasi",
            nip="1212121212",
            is_active=True,
        )

        self.unit = Unit.objects.create(code="BOT", name="Botol")
        self.category = Category.objects.create(
            code="SYRUP", name="Sirup", sort_order=1
        )
        self.item = Item.objects.create(
            nama_barang="Sirup Cough 60ml",
            satuan=self.unit,
            kategori=self.category,
            minimum_stock=Decimal("0"),
        )
        self.location = Location.objects.create(code="LOC-02", name="Gudang Farmasi")
        self.funding_source = FundingSource.objects.create(
            code="APBD", name="Anggaran APBD"
        )

        self.stock = Stock.objects.create(
            item=self.item,
            location=self.location,
            batch_lot="BATCH-EXP-01",
            expiry_date="2026-01-01",
            quantity=Decimal("50"),
            reserved=Decimal("0"),
            unit_price=Decimal("2500"),
            sumber_dana=self.funding_source,
        )

        self.client.force_login(self.user)

    def _create_expired(
        self, status=Expired.Status.DRAFT, with_items=True, document_number=""
    ):
        """Helper to create an expired document with optional items."""
        kwargs = {
            "report_date": "2026-03-10",
            "status": status,
            "created_by": self.user,
        }
        if document_number:
            kwargs["document_number"] = document_number
        expired_doc = Expired.objects.create(**kwargs)
        if with_items:
            ExpiredItem.objects.create(
                expired=expired_doc,
                item=self.item,
                stock=self.stock,
                quantity=Decimal("5"),
                notes="Melewati tanggal ED",
            )
        if status != Expired.Status.DRAFT:
            issue_document_number(
                DocumentNumberRule.Key.EXPIRED,
                business_date=expired_doc.report_date,
                target=expired_doc,
                actor=self.user,
            )
            expired_doc.refresh_from_db()
        return expired_doc

    # --- Auto-generated document number ---

    def test_auto_generated_document_number(self):
        expired_doc = self._create_expired()
        self.assertIsNone(expired_doc.document_number)

        self.client.post(reverse("expired:expired_submit", args=[expired_doc.pk]))
        expired_doc.refresh_from_db()

        self.assertEqual(expired_doc.document_number, "EXP-202603-00001")

    def test_form_does_not_expose_document_number(self):
        form = ExpiredForm()
        self.assertNotIn("document_number", form.fields)

    def test_create_saves_unnumbered_draft_without_stock_movement(self):
        response = self.client.post(
            reverse("expired:expired_create"),
            {
                "report_date": "2026-03-10",
                "notes": "Pemusnahan terjadwal",
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-item": self.item.pk,
                "items-0-stock": self.stock.pk,
                "items-0-quantity": "2",
                "items-0-notes": "Melewati tanggal ED",
            },
        )
        expired_doc = Expired.objects.get()
        self.assertRedirects(response, reverse("expired:expired_detail", args=[expired_doc.pk]))
        self.assertEqual(expired_doc.status, Expired.Status.DRAFT)
        self.assertIsNone(expired_doc.document_number)
        self.assertEqual(expired_doc.items.get().quantity, Decimal("2"))
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, Decimal("50"))
        self.assertFalse(Transaction.objects.exists())

    def test_create_quantity_error_keeps_submitted_values(self):
        response = self.client.post(
            reverse("expired:expired_create"),
            {
                "report_date": "2026-03-10",
                "notes": "Pemusnahan terjadwal",
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-item": self.item.pk,
                "items-0-stock": self.stock.pk,
                "items-0-quantity": "0.00",
                "items-0-notes": "Melewati tanggal ED",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jumlah harus lebih dari 0.")
        self.assertEqual(response.context["formset"].forms[0]["quantity"].value(), "0.00")
        inputs = FormInputParser(response.content.decode()).inputs
        self.assertEqual(inputs["items-0-quantity"]["value"], "0.00")
        self.assertEqual(response.context["form"]["notes"].value(), "Pemusnahan terjadwal")
        self.assertFalse(Expired.objects.exists())

    def test_numbered_expired_form_ignores_changed_business_date(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        original_date = expired_doc.report_date
        form = ExpiredForm(
            data={
                "report_date": "2026-04-10",
                "notes": "Catatan diperbarui",
            },
            instance=expired_doc,
        )

        self.assertTrue(form.fields["report_date"].disabled)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.report_date, original_date)

        draft_form = ExpiredForm(instance=self._create_expired())
        self.assertFalse(draft_form.fields["report_date"].disabled)

    def test_admin_locks_workflow_and_items_after_draft(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        request = RequestFactory().get("/admin/expired/")
        request.user = self.user
        expired_admin = ExpiredAdmin(Expired, admin.site)
        item_inline = ExpiredItemInline(Expired, admin.site)
        form = ExpiredAdmin(Expired, admin.site).get_form(request)

        for field_name in {
            "document_number",
            "status",
            "verified_by",
            "verified_at",
            "disposed_by",
            "disposed_at",
        }:
            self.assertNotIn(field_name, form.base_fields)
        self.assertNotIn("mark_disposed", expired_admin.get_actions(request))
        self.assertNotIn("delete_selected", expired_admin.get_actions(request))
        self.assertIn(
            "report_date",
            expired_admin.get_readonly_fields(request, expired_doc),
        )
        self.assertFalse(expired_admin.has_change_permission(request, expired_doc))
        self.assertFalse(expired_admin.has_delete_permission(request))
        self.assertFalse(expired_admin.has_delete_permission(request, expired_doc))
        self.assertFalse(item_inline.has_add_permission(request, expired_doc))
        self.assertFalse(item_inline.has_change_permission(request, expired_doc))
        self.assertFalse(item_inline.has_delete_permission(request, expired_doc))

    # --- Submit workflow ---

    def test_submit_draft_to_submitted(self):
        expired_doc = self._create_expired(status=Expired.Status.DRAFT)
        response = self.client.post(
            reverse("expired:expired_submit", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.SUBMITTED)

    def test_submit_requires_items(self):
        expired_doc = self._create_expired(
            status=Expired.Status.DRAFT, with_items=False
        )
        response = self.client.post(
            reverse("expired:expired_submit", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.DRAFT)  # unchanged

    def test_submit_only_from_draft(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        response = self.client.post(
            reverse("expired:expired_submit", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.SUBMITTED)  # unchanged

    # --- Verify workflow (stock deduction + transaction) ---

    def test_verify_deducts_stock_and_creates_transaction(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        response = self.client.post(
            reverse("expired:expired_verify", args=[expired_doc.pk]),
            secure=True,
        )
        self.assertEqual(response.status_code, 302)

        expired_doc.refresh_from_db()
        self.stock.refresh_from_db()

        self.assertEqual(expired_doc.status, Expired.Status.VERIFIED)
        self.assertEqual(expired_doc.verified_by, self.user)
        self.assertIsNotNone(expired_doc.verified_at)
        self.assertEqual(self.stock.quantity, Decimal("45"))  # 50 - 5

        txn = Transaction.objects.get(
            reference_type=Transaction.ReferenceType.EXPIRED,
            reference_id=expired_doc.id,
        )
        self.assertEqual(txn.transaction_type, Transaction.TransactionType.OUT)
        self.assertEqual(txn.quantity, Decimal("5"))
        self.assertEqual(txn.item, self.item)

    def test_verify_locks_stock_rows_ordered_by_pk(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)

        with CaptureQueriesContext(connection) as queries:
            response = self.client.post(
                reverse("expired:expired_verify", args=[expired_doc.pk]),
                secure=True,
            )

        self.assertEqual(response.status_code, 302)
        stock_locks = [
            q["sql"]
            for q in queries.captured_queries
            if 'FROM "stock"' in q["sql"] and "FOR UPDATE" in q["sql"]
        ]
        self.assertTrue(stock_locks)
        for sql in stock_locks:
            self.assertIn('ORDER BY "stock"."id"', sql)

    def test_verify_insufficient_stock_fails(self):
        self.stock.quantity = Decimal("3")
        self.stock.save()
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        response = self.client.post(
            reverse("expired:expired_verify", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.SUBMITTED)  # unchanged
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, Decimal("3"))  # unchanged

    def test_verify_only_from_submitted(self):
        expired_doc = self._create_expired(status=Expired.Status.DRAFT)
        response = self.client.post(
            reverse("expired:expired_verify", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.DRAFT)  # unchanged

    def test_verify_rechecks_locked_document_state_before_deducting_again(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        stale_document = Expired.objects.get(pk=expired_doc.pk)

        execute_expired_verification(expired_doc, self.user)

        with self.assertRaises(ExpiredWorkflowError):
            execute_expired_verification(stale_document, self.user)

        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, Decimal("45"))
        self.assertEqual(
            Transaction.objects.filter(
                reference_type=Transaction.ReferenceType.EXPIRED,
                reference_id=expired_doc.pk,
            ).count(),
            1,
        )

    # --- Dispose workflow ---

    def test_dispose_verified_to_disposed(self):
        expired_doc = self._create_expired(status=Expired.Status.VERIFIED)
        expired_doc.verified_by = self.user
        expired_doc.verified_at = timezone.now()
        expired_doc.save()

        response = self.client.post(
            reverse("expired:expired_dispose", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.DISPOSED)
        self.assertEqual(expired_doc.disposed_by, self.user)
        self.assertIsNotNone(expired_doc.disposed_at)

    def test_dispose_only_from_verified(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        response = self.client.post(
            reverse("expired:expired_dispose", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.SUBMITTED)  # unchanged

    def test_reset_to_draft_from_submitted(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        response = self.client.post(
            reverse("expired:expired_reset_to_draft", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.DRAFT)

    def test_reset_to_draft_blocked_for_verified(self):
        expired_doc = self._create_expired(status=Expired.Status.VERIFIED)
        response = self.client.post(
            reverse("expired:expired_reset_to_draft", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.VERIFIED)

    def test_step_back_disposed_to_verified(self):
        expired_doc = self._create_expired(status=Expired.Status.DISPOSED)
        expired_doc.disposed_by = self.user
        expired_doc.disposed_at = timezone.now()
        expired_doc.save(update_fields=["disposed_by", "disposed_at", "updated_at"])

        response = self.client.post(
            reverse("expired:expired_step_back", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.VERIFIED)
        self.assertIsNone(expired_doc.disposed_by)
        self.assertIsNone(expired_doc.disposed_at)

    def _login_as_role(self, role, username):
        user = User.objects.create_user(
            username=username, password="secret12345", role=role
        )
        ensure_default_module_access(user)
        self.client.force_login(user)
        return user

    def test_step_back_disposed_requires_approve_scope(self):
        for role, username, allowed in (
            (User.Role.KEPALA, "kepala_stepback", True),
            (User.Role.GUDANG, "gudang_stepback", False),
            (User.Role.ADMIN_UMUM, "admin_umum_stepback", False),
            (User.Role.AUDITOR, "auditor_stepback", False),
        ):
            with self.subTest(role=role):
                expired_doc = self._create_expired(status=Expired.Status.DISPOSED)
                self._login_as_role(role, username)
                action = reverse("expired:expired_step_back", args=[expired_doc.pk])
                detail = self.client.get(
                    reverse("expired:expired_detail", args=[expired_doc.pk])
                )
                if allowed:
                    self.assertContains(detail, f'action="{action}"')
                else:
                    self.assertNotContains(detail, f'action="{action}"')
                response = self.client.post(action)
                expired_doc.refresh_from_db()
                if allowed:
                    self.assertEqual(response.status_code, 302)
                    self.assertEqual(expired_doc.status, Expired.Status.VERIFIED)
                else:
                    self.assertEqual(response.status_code, 403)
                    self.assertEqual(expired_doc.status, Expired.Status.DISPOSED)

    def test_step_back_disposed_accepts_active_approval_delegation(self):
        expired_doc = self._create_expired(status=Expired.Status.DISPOSED)
        delegate = self._login_as_role(User.Role.GUDANG, "gudang_delegate_stepback")
        AuthorityDelegation.objects.create(
            module=ModuleAccess.Module.EXPIRED,
            delegate=delegate,
            granted_by=self.user,
            starts_at=timezone.now(),
            reason="Kepala Instalasi sedang bertugas di luar kantor.",
        )
        action = reverse("expired:expired_step_back", args=[expired_doc.pk])
        detail = self.client.get(reverse("expired:expired_detail", args=[expired_doc.pk]))
        self.assertContains(detail, f'action="{action}"')
        response = self.client.post(action)
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.VERIFIED)

    def test_step_back_submitted_keeps_operate_requirement(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        self._login_as_role(User.Role.GUDANG, "gudang_submitted_stepback")
        response = self.client.post(
            reverse("expired:expired_step_back", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.DRAFT)

    def test_step_back_blocked_for_verified(self):
        expired_doc = self._create_expired(status=Expired.Status.VERIFIED)
        response = self.client.post(
            reverse("expired:expired_step_back", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.VERIFIED)

    # --- Edit access ---

    def test_edit_allowed_for_draft(self):
        expired_doc = self._create_expired(status=Expired.Status.DRAFT)
        response = self.client.get(
            reverse("expired:expired_edit", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "css/app.tailwind.css")
        self.assertNotContains(response, "bootstrap.min.css")
        self.assertContains(response, 'name="items-TOTAL_FORMS"')
        self.assertContains(response, f'value="{self.item.pk}"')

    def test_edit_allowed_for_submitted(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        response = self.client.get(
            reverse("expired:expired_edit", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].fields["report_date"].disabled)

    def test_edit_reloads_row_after_concurrent_submission(self):
        expired_doc = self._create_expired(status=Expired.Status.DRAFT)
        expired_item = expired_doc.items.get()
        stale_draft = Expired.objects.get(pk=expired_doc.pk)

        self.client.post(reverse("expired:expired_submit", args=[expired_doc.pk]))
        expired_doc.refresh_from_db()
        issued_number = expired_doc.document_number

        with patch("apps.expired.views.get_object_or_404", return_value=stale_draft):
            response = self.client.post(
                reverse("expired:expired_edit", args=[expired_doc.pk]),
                {
                    "report_date": "2026-04-10",
                    "notes": "Catatan setelah pengajuan",
                    "items-TOTAL_FORMS": "1",
                    "items-INITIAL_FORMS": "1",
                    "items-MIN_NUM_FORMS": "0",
                    "items-MAX_NUM_FORMS": "1000",
                    "items-0-id": str(expired_item.pk),
                    "items-0-item": str(self.item.pk),
                    "items-0-stock": str(self.stock.pk),
                    "items-0-quantity": "5",
                    "items-0-notes": "Melewati tanggal ED",
                },
            )

        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.SUBMITTED)
        self.assertEqual(expired_doc.document_number, issued_number)
        self.assertEqual(str(expired_doc.report_date), "2026-03-10")
        self.assertEqual(expired_doc.notes, "Catatan setelah pengajuan")

    def test_edit_blocked_for_verified(self):
        expired_doc = self._create_expired(status=Expired.Status.VERIFIED)
        response = self.client.get(
            reverse("expired:expired_edit", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)  # redirect with error

    def test_edit_blocked_for_disposed(self):
        expired_doc = self._create_expired(status=Expired.Status.DISPOSED)
        response = self.client.get(
            reverse("expired:expired_edit", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)  # redirect with error

    # --- Delete ---

    def test_delete_draft_expired(self):
        expired_doc = self._create_expired(status=Expired.Status.DRAFT)
        pk = expired_doc.pk
        response = self.client.post(reverse("expired:expired_delete", args=[pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Expired.objects.filter(pk=pk).exists())

    def test_delete_blocked_for_submitted(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        response = self.client.post(
            reverse("expired:expired_delete", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Expired.objects.filter(pk=expired_doc.pk).exists()
        )  # still exists

    def test_gudang_cannot_verify_expired(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        gudang = User.objects.create_user(
            username="gudang_only_exp",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(gudang, overwrite=True)
        self.client.force_login(gudang)

        response = self.client.post(
            reverse("expired:expired_verify", args=[expired_doc.pk])
        )
        self.assertEqual(response.status_code, 403)

    def test_gudang_can_dispose_verified_expired(self):
        expired_doc = self._create_expired(status=Expired.Status.VERIFIED)
        expired_doc.verified_by = self.kepala_user
        expired_doc.verified_at = timezone.now()
        expired_doc.save(update_fields=["verified_by", "verified_at", "updated_at"])
        gudang = User.objects.create_user(
            username="gudang_dispose_exp",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(gudang, overwrite=True)
        self.client.force_login(gudang)

        response = self.client.post(
            reverse("expired:expired_dispose", args=[expired_doc.pk])
        )

        self.assertEqual(response.status_code, 302)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.DISPOSED)
        self.assertEqual(expired_doc.disposed_by, gudang)
        self.assertIsNotNone(expired_doc.disposed_at)

    def test_admin_umum_cannot_dispose_verified_expired(self):
        expired_doc = self._create_expired(status=Expired.Status.VERIFIED)
        expired_doc.verified_by = self.kepala_user
        expired_doc.verified_at = timezone.now()
        expired_doc.save(update_fields=["verified_by", "verified_at", "updated_at"])
        admin_umum = User.objects.create_user(
            username="admin_umum_dispose_blocked",
            password="secret12345",
            role=User.Role.ADMIN_UMUM,
        )
        ensure_default_module_access(admin_umum, overwrite=True)
        self.client.force_login(admin_umum)

        response = self.client.post(
            reverse("expired:expired_dispose", args=[expired_doc.pk])
        )

        self.assertEqual(response.status_code, 403)
        expired_doc.refresh_from_db()
        self.assertEqual(expired_doc.status, Expired.Status.VERIFIED)
        self.assertIsNone(expired_doc.disposed_by)
        self.assertIsNone(expired_doc.disposed_at)

    def test_custom_non_kepala_approver_cannot_verify_expired(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        custom_approver = User.objects.create_user(
            username="expired_custom_approver",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(custom_approver, overwrite=True)
        ModuleAccess.objects.update_or_create(
            user=custom_approver,
            module=ModuleAccess.Module.EXPIRED,
            defaults={"scope": ModuleAccess.Scope.APPROVE},
        )
        self.client.force_login(custom_approver)

        response = self.client.post(
            reverse("expired:expired_verify", args=[expired_doc.pk]),
            secure=True,
        )

        self.assertEqual(response.status_code, 403)

    def test_expired_detail_hides_verify_button_for_gudang(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        gudang = User.objects.create_user(
            username="gudang_hidden_verify",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(gudang, overwrite=True)
        self.client.force_login(gudang)

        response = self.client.get(reverse("expired:expired_detail", args=[expired_doc.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '<i class="bi bi-patch-check me-1"></i>Verifikasi', html=False)

    def test_expired_detail_shows_dispose_button_for_gudang_after_verification(self):
        expired_doc = self._create_expired(status=Expired.Status.VERIFIED)
        expired_doc.verified_by = self.kepala_user
        expired_doc.verified_at = timezone.now()
        expired_doc.save(update_fields=["verified_by", "verified_at", "updated_at"])
        gudang = User.objects.create_user(
            username="gudang_show_dispose",
            password="secret12345",
            role=User.Role.GUDANG,
        )
        ensure_default_module_access(gudang, overwrite=True)
        self.client.force_login(gudang)

        response = self.client.get(reverse("expired:expired_detail", args=[expired_doc.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<i class="bi bi-check2-circle me-1"></i>Tandai Dimusnahkan', html=False)

    def test_expired_detail_hides_verify_button_for_admin_umum(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        admin_umum = User.objects.create_user(
            username="admin_umum_hidden_verify",
            password="secret12345",
            role=User.Role.ADMIN_UMUM,
        )
        ensure_default_module_access(admin_umum, overwrite=True)
        self.client.force_login(admin_umum)

        response = self.client.get(reverse("expired:expired_detail", args=[expired_doc.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '<i class="bi bi-patch-check me-1"></i>Verifikasi', html=False)

    def test_expired_detail_shows_verify_button_for_kepala(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        ensure_default_module_access(self.kepala_user, overwrite=True)
        self.client.force_login(self.kepala_user)

        response = self.client.get(reverse("expired:expired_detail", args=[expired_doc.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<i class="bi bi-patch-check me-1"></i>Verifikasi', html=False)

    def test_expired_detail_displays_stock_expiry_date_next_to_batch(self):
        expired_doc = self._create_expired(status=Expired.Status.DRAFT)

        response = self.client.get(
            reverse("expired:expired_detail", args=[expired_doc.pk]),
            secure=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "<th>Batch</th>\n                                <th>Kedaluwarsa</th>",
            html=False,
        )
        self.assertContains(
            response,
            "<td>BATCH-EXP-01</td>\n                                <td>01/01/2026</td>",
            html=False,
        )

    # --- Pending quantity handling ---

    def test_detail_formats_whole_and_fractional_quantities(self):
        expired_doc = self._create_expired()
        expired_item = expired_doc.items.get()
        for quantity, expected in [
            ("5000.00", "5.000"),
            ("36300.00", "36.300"),
            ("2.00", "2"),
            ("1234.50", "1.234,50"),
            ("0.01", "0,01"),
        ]:
            with self.subTest(quantity=quantity):
                expired_item.quantity = Decimal(quantity)
                expired_item.save(update_fields=["quantity"])
                response = self.client.get(
                    reverse("expired:expired_detail", args=[expired_doc.pk])
                )
                self.assertContains(
                    response,
                    f'<td class="text-end fw-semibold">{expected}</td>',
                    html=True,
                )

    def test_alerts_format_actionable_and_pending_quantities(self):
        expired_doc = self._create_expired(status=Expired.Status.SUBMITTED)
        expired_item = expired_doc.items.get()
        for actionable, pending, expected_actionable, expected_pending in [
            ("801.00", "2.00", "801", "2"),
            ("90300.00", "5000.00", "90.300", "5.000"),
            ("6.00", "36300.00", "6", "36.300"),
            ("1234.50", "0.01", "1.234,50", "0,01"),
        ]:
            with self.subTest(actionable=actionable):
                self.stock.reserved = Decimal("3.00")
                self.stock.quantity = (
                    Decimal(actionable) + Decimal(pending) + self.stock.reserved
                )
                self.stock.save(update_fields=["quantity", "reserved"])
                expired_item.quantity = Decimal(pending)
                expired_item.save(update_fields=["quantity"])
                response = self.client.get(reverse("expired:expired_alerts"))
                row = response.context["items"].object_list[0]
                self.assertEqual(row["actionable"], Decimal(actionable))
                self.assertEqual(row["pending_quantity"], Decimal(pending))
                self.assertContains(
                    response,
                    f'<div class="fw-semibold">{expected_actionable}</div>',
                    html=True,
                )
                self.assertContains(
                    response,
                    f'<small class="text-muted">Dalam dokumen: {expected_pending}</small>',
                    html=True,
                )

    def test_selected_stock_prefill_renders_and_submits_exact_quantities(self):
        self._create_expired(status=Expired.Status.SUBMITTED)
        for quantity, expected in [
            ("6.00", "6"), ("90300.00", "90300"), ("801.00", "801"),
            ("1234.50", "1234.5"), ("0.01", "0.01"),
        ]:
            with self.subTest(quantity=quantity):
                self.stock.reserved = Decimal("3.00")
                self.stock.quantity = (
                    Decimal(quantity) + Decimal("5.00") + self.stock.reserved
                )
                self.stock.save(update_fields=["quantity", "reserved"])
                response = self.client.get(
                    reverse("expired:expired_create"), {"stocks": str(self.stock.pk)}
                )
                inputs = FormInputParser(response.content.decode()).inputs
                quantity_input = inputs["items-0-quantity"]
                self.assertEqual(quantity_input["type"], "number")
                self.assertEqual(quantity_input["value"], expected)
                self.assertEqual(quantity_input["step"], "0.01")
                self.assertEqual(quantity_input["min"], "0.01")
                data = {
                    name: attrs.get("value", "")
                    for name, attrs in inputs.items()
                    if name.startswith("items-") and attrs.get("type") != "checkbox"
                }
                data.update({
                    "report_date": "2026-03-10",
                    "items-0-item": str(self.item.pk),
                    "items-0-stock": str(self.stock.pk),
                })
                response = self.client.post(reverse("expired:expired_create"), data)
                draft = Expired.objects.filter(status=Expired.Status.DRAFT).latest("pk")
                self.assertRedirects(
                    response, reverse("expired:expired_detail", args=[draft.pk])
                )
                self.assertEqual(draft.items.get().quantity, Decimal(quantity))
                self.stock.refresh_from_db()
                self.assertEqual(self.stock.quantity, Decimal(quantity) + Decimal("8"))
                self.assertEqual(self.stock.reserved, Decimal("3"))
                self.assertFalse(Transaction.objects.exists())

    def test_expired_create_prefills_only_remaining_quantity_after_submitted_docs(self):
        self._create_expired(status=Expired.Status.SUBMITTED)

        response = self.client.get(
            reverse("expired:expired_create") + f"?stocks={self.stock.pk}"
        )

        self.assertEqual(response.status_code, 200)
        formset = response.context["formset"]
        self.assertEqual(formset.forms[0].initial["quantity"], Decimal("45"))

    def test_expired_create_prefills_high_stock_id_without_localized_separator(self):
        high_id_stock = Stock.objects.create(
            id=1965,
            item=self.item,
            location=self.location,
            batch_lot="BATCH-EXP-1965",
            source_document_number="TEST-1965",
            expiry_date="2026-01-15",
            quantity=Decimal("12"),
            reserved=Decimal("0"),
            unit_price=Decimal("2500"),
            sumber_dana=self.funding_source,
        )

        response = self.client.get(
            reverse("expired:expired_create") + f"?stocks={high_id_stock.pk}",
            secure=True,
        )

        self.assertEqual(response.status_code, 200)
        formset = response.context["formset"]
        self.assertEqual(formset.total_form_count(), 1)
        self.assertEqual(formset.forms[0].initial["item"], self.item.pk)
        self.assertEqual(formset.forms[0].initial["stock"], high_id_stock.pk)
        self.assertEqual(formset.forms[0].initial["quantity"], Decimal("12"))

    def test_expired_create_prefills_one_form_per_selected_stock(self):
        other_item = Item.objects.create(
            nama_barang="Paracetamol 500mg",
            satuan=self.unit,
            kategori=self.category,
            minimum_stock=Decimal("0"),
        )
        third_item = Item.objects.create(
            nama_barang="Vitamin C 100mg",
            satuan=self.unit,
            kategori=self.category,
            minimum_stock=Decimal("0"),
        )
        other_stock = Stock.objects.create(
            item=other_item,
            location=self.location,
            batch_lot="BATCH-EXP-02",
            expiry_date="2026-02-01",
            quantity=Decimal("25"),
            reserved=Decimal("0"),
            unit_price=Decimal("1500"),
            sumber_dana=self.funding_source,
        )
        third_stock = Stock.objects.create(
            item=third_item,
            location=self.location,
            batch_lot="BATCH-EXP-03",
            expiry_date="2026-03-01",
            quantity=Decimal("10"),
            reserved=Decimal("0"),
            unit_price=Decimal("500"),
            sumber_dana=self.funding_source,
        )

        response = self.client.get(
            reverse("expired:expired_create")
            + f"?stocks={self.stock.pk},{other_stock.pk},{third_stock.pk}"
        )

        self.assertEqual(response.status_code, 200)
        formset = response.context["formset"]
        self.assertEqual(formset.total_form_count(), 3)
        self.assertEqual(len(formset.forms), 3)

        initial_by_stock = {
            form.initial["stock"]: {
                "item": form.initial["item"],
                "quantity": form.initial["quantity"],
            }
            for form in formset.forms
        }
        self.assertEqual(
            initial_by_stock,
            {
                self.stock.pk: {
                    "item": self.item.pk,
                    "quantity": Decimal("50"),
                },
                other_stock.pk: {
                    "item": other_item.pk,
                    "quantity": Decimal("25"),
                },
                third_stock.pk: {
                    "item": third_item.pk,
                    "quantity": Decimal("10"),
                },
            },
        )

    def test_expired_create_rejects_quantity_reserved_by_other_submitted_docs(self):
        self._create_expired(status=Expired.Status.SUBMITTED)

        response = self.client.post(
            reverse("expired:expired_create"),
            {
                "document_number": "",
                "report_date": "2026-03-15",
                "notes": "Dokumen baru",
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-item": str(self.item.pk),
                "items-0-stock": str(self.stock.pk),
                "items-0-quantity": "46",
                "items-0-notes": "Perlu diproses",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Expired.objects.count(), 1)
        error_message = response.context["formset"].forms[0].errors["quantity"][0]
        self.assertIn(
            "Jumlah melebihi stok yang masih bisa diproses.", error_message
        )
        self.assertIn(
            "dokumen kedaluwarsa yang masih diajukan sebanyak", error_message
        )

    def test_expired_item_form_uses_picker_label_without_suffixes(self):
        self.item.nama_barang = "Sirup Cough 60ml [P]"
        self.item.save(update_fields=["nama_barang", "updated_at"])

        form = ExpiredItemForm()

        self.assertEqual(form.fields["item"].label_from_instance(self.item), "Sirup Cough 60ml")

    def test_expired_create_includes_item_picker_table_script(self):
        response = self.client.get(reverse("expired:expired_create"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "js/item-picker-table.js?v=")

    def test_build_expired_audit_report_includes_destroy_rows_only(self):
        out_transaction = Transaction.objects.create(
            transaction_type=Transaction.TransactionType.OUT,
            item=self.item,
            location=self.location,
            batch_lot=self.stock.batch_lot,
            quantity=Decimal("7"),
            unit_price=self.stock.unit_price,
            sumber_dana=self.funding_source,
            reference_type=Transaction.ReferenceType.DISTRIBUTION,
            reference_id=999,
            user=self.user,
            notes="Distribusi darurat",
        )
        unguarded_ledger().filter(pk=out_transaction.pk).update(
            created_at=timezone.make_aware(timezone.datetime(2026, 3, 15, 8, 0, 0))
        )

        expired_doc = self._create_expired(status=Expired.Status.DISPOSED)
        expired_doc.verified_by = self.user
        expired_doc.verified_at = timezone.make_aware(timezone.datetime(2026, 3, 16, 9, 0, 0))
        expired_doc.disposed_by = self.user
        expired_doc.disposed_at = timezone.make_aware(timezone.datetime(2026, 3, 17, 10, 0, 0))
        expired_doc.save(update_fields=["verified_by", "verified_at", "disposed_by", "disposed_at", "updated_at"])

        report = build_expired_audit_report(
            {
                "start_date": timezone.datetime(2026, 3, 1).date(),
                "end_date": timezone.datetime(2026, 3, 31).date(),
                "date_field": "disposed_at",
                "location": self.location,
                "item": self.item,
                "outcome_type": "BOTH",
                "funding_source": self.funding_source,
            }
        )

        self.assertEqual(len(report["rows"]), 1)
        self.assertEqual(report["totals_by_outcome"]["DESTROY"], Decimal("5"))
        self.assertEqual(report["totals_value_by_outcome"]["DESTROY"], Decimal("12500"))
        self.assertEqual(len(report["summary_rows"]), 1)
        self.assertFalse(report["reconciliation_notes"])
        self.assertEqual(report["rows"][0]["document_type"], "Expired/Disposal")
        self.assertEqual(report["rows"][0]["unit_price"], Decimal("2500"))
        self.assertEqual(report["rows"][0]["total_price"], Decimal("12500"))
        self.assertEqual(report["summary_rows"][0]["destroy_total_value"], Decimal("12500"))

    def test_expired_audit_report_preserves_large_price_total_precision(self):
        self.stock.quantity = Decimal("9999999999.99")
        self.stock.unit_price = Decimal("9999999999999.1234567891")
        self.stock.save(update_fields=["quantity", "unit_price", "updated_at"])
        expired_doc = self._create_expired(status=Expired.Status.DISPOSED)
        expired_doc.disposed_by = self.user
        expired_doc.disposed_at = timezone.make_aware(timezone.datetime(2026, 3, 18, 9, 0, 0))
        expired_doc.save(update_fields=["disposed_by", "disposed_at", "updated_at"])
        expired_item = expired_doc.items.get()
        expired_item.quantity = Decimal("9999999999.99")
        expired_item.save(update_fields=["quantity"])

        report = build_expired_audit_report(
            {
                "start_date": timezone.datetime(2026, 3, 1).date(),
                "end_date": timezone.datetime(2026, 3, 31).date(),
                "date_field": "disposed_at",
                "location": self.location,
                "item": self.item,
                "outcome_type": "BOTH",
                "funding_source": self.funding_source,
            }
        )

        expected_total = Decimal("99999999999891234567891.008765432109")
        self.assertEqual(report["rows"][0]["total_price"], expected_total)
        self.assertEqual(report["totals_value_by_outcome"]["DESTROY"], expected_total)
        self.assertEqual(report["summary_rows"][0]["destroy_total_value"], expected_total)

        response = self.client.get(
            reverse("expired:expired_audit_report"),
            {
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
                "date_field": "disposed_at",
                "outcome_type": "BOTH",
                "location": str(self.location.pk),
                "item": str(self.item.pk),
                "funding_source": str(self.funding_source.pk),
                "format": "csv",
            },
            secure=True,
        )

        csv_output = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn(str(expected_total), csv_output)

    def test_expired_audit_report_csv_endpoint_returns_destroy_rows_only(self):
        out_transaction = Transaction.objects.create(
            transaction_type=Transaction.TransactionType.OUT,
            item=self.item,
            location=self.location,
            batch_lot=self.stock.batch_lot,
            quantity=Decimal("4"),
            unit_price=self.stock.unit_price,
            sumber_dana=self.funding_source,
            reference_type=Transaction.ReferenceType.DISTRIBUTION,
            reference_id=777,
            user=self.user,
            notes="Distribusi uji",
        )
        unguarded_ledger().filter(pk=out_transaction.pk).update(
            created_at=timezone.make_aware(timezone.datetime(2026, 3, 12, 8, 0, 0))
        )
        expired_doc = self._create_expired(status=Expired.Status.DISPOSED)
        expired_doc.disposed_by = self.user
        expired_doc.disposed_at = timezone.make_aware(timezone.datetime(2026, 3, 18, 9, 0, 0))
        expired_doc.save(update_fields=["disposed_by", "disposed_at", "updated_at"])

        response = self.client.get(
            reverse("expired:expired_audit_report"),
            {
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
                "date_field": "disposed_at",
                "outcome_type": "BOTH",
                "location": str(self.location.pk),
                "item": str(self.item.pk),
                "funding_source": str(self.funding_source.pk),
                "format": "csv",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        csv_output = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("Outcome Type", csv_output)
        self.assertIn("DESTROY", csv_output)
        self.assertIn(self.item.nama_barang, csv_output)
        self.assertIn("Unit Price", csv_output)
        self.assertIn("Total Price", csv_output)
        self.assertNotIn("Distribusi uji", csv_output)

    def test_expired_audit_report_csv_neutralizes_formula_prefixed_values(self):
        expired_doc = self._create_expired(status=Expired.Status.DISPOSED)
        expired_doc.disposed_by = self.user
        expired_doc.disposed_at = timezone.make_aware(timezone.datetime(2026, 3, 18, 9, 0, 0))
        expired_doc.save(update_fields=["disposed_by", "disposed_at", "updated_at"])
        expired_doc.items.update(notes="=hapus-semua")

        response = self.client.get(
            reverse("expired:expired_audit_report"),
            {
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
                "date_field": "disposed_at",
                "outcome_type": "BOTH",
                "location": str(self.location.pk),
                "item": str(self.item.pk),
                "funding_source": str(self.funding_source.pk),
                "format": "csv",
            },
        )

        self.assertEqual(response.status_code, 200)
        csv_output = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("'=hapus-semua", csv_output)

    def test_expired_audit_report_print_endpoint_returns_printable_html(self):
        response = self.client.get(
            reverse("expired:expired_audit_report"),
            {
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
                "date_field": "disposed_at",
                "outcome_type": "BOTH",
                "format": "print",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Expired Audit Report")
        self.assertContains(response, 'data-action="print"')
        self.assertContains(response, "Harga Satuan")
        self.assertContains(response, "<th>Satuan</th>", html=True)
        self.assertContains(response, "Total Nilai Barang di Musnahkan")
        self.assertContains(response, self.user.username)
        self.assertContains(response, "Kepala Instalasi")
        self.assertContains(response, self.kepala_user.nip)
        self.assertNotContains(response, "<th>User</th>", html=True)
        self.assertNotContains(response, "<th>Ref Item</th>", html=True)
        self.assertNotContains(
            response,
            "generated_by.get_full_name|default:generated_by.username|default:generated_by",
        )

    def test_expired_audit_report_print_displays_exact_high_precision_unit_price(self):
        self.stock.unit_price = Decimal("9999999999999.1234567891")
        self.stock.save(update_fields=["unit_price", "updated_at"])
        expired_doc = self._create_expired(status=Expired.Status.DISPOSED)
        expired_doc.disposed_by = self.user
        expired_doc.disposed_at = timezone.make_aware(
            timezone.datetime(2026, 3, 18, 9, 0, 0)
        )
        expired_doc.save(update_fields=["disposed_by", "disposed_at", "updated_at"])

        response = self.client.get(
            reverse("expired:expired_audit_report"),
            {
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
                "date_field": "disposed_at",
                "outcome_type": "BOTH",
                "location": str(self.location.pk),
                "item": str(self.item.pk),
                "funding_source": str(self.funding_source.pk),
                "format": "print",
            },
            secure=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Rp 49.999.999.999.995,6172839455")
        self.assertContains(response, "Rp 9.999.999.999.999,1234567891")
        self.assertNotContains(
            response,
            '<td class="text-right">Rp 9.999.999.999.999,12</td>',
            html=True,
        )
        self.assertNotContains(
            response,
            '<td class="text-right">Rp 49.999.999.999.996</td>',
            html=True,
        )

    def test_expired_audit_report_print_empty_state_uses_current_column_count(self):
        response = self.client.get(
            reverse("expired:expired_audit_report"),
            {
                "start_date": "2027-03-01",
                "end_date": "2027-03-31",
                "date_field": "disposed_at",
                "format": "print",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            '<td colspan="12">Tidak ada data untuk filter yang dipilih.</td>',
            html=True,
        )

    def test_expired_document_print_endpoint_returns_printable_html(self):
        expired_doc = self._create_expired(status=Expired.Status.DRAFT)

        response = self.client.get(
            reverse("expired:expired_print", args=[expired_doc.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, expired_doc.document_number)
        self.assertContains(response, 'data-action="print"')
        self.assertContains(response, self.item.nama_barang)

    def test_expired_alerts_show_remaining_actionable_quantity(self):
        self._create_expired(status=Expired.Status.SUBMITTED)

        response = self.client.get(reverse("expired:expired_alerts") + "?pending=0")

        self.assertEqual(response.status_code, 200)
        row = response.context["items"].object_list[0]
        self.assertEqual(row["pending_quantity"], Decimal("5"))
        self.assertEqual(row["actionable"], Decimal("45"))

    def test_expired_alerts_hide_fully_allocated_batch_when_pending_only(self):
        expired_doc = Expired.objects.create(
            report_date="2026-03-10",
            status=Expired.Status.SUBMITTED,
            created_by=self.user,
        )
        ExpiredItem.objects.create(
            expired=expired_doc,
            item=self.item,
            stock=self.stock,
            quantity=Decimal("50"),
            notes="Menunggu verifikasi",
        )

        response = self.client.get(reverse("expired:expired_alerts"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["items"].object_list), [])

    def test_expired_alerts_render_high_stock_id_without_localized_separator(self):
        Stock.objects.create(
            id=1965,
            item=self.item,
            location=self.location,
            batch_lot="BATCH-EXP-1965",
            source_document_number="TEST-1965",
            expiry_date="2026-01-15",
            quantity=Decimal("12"),
            reserved=Decimal("0"),
            unit_price=Decimal("2500"),
            sumber_dana=self.funding_source,
        )

        response = self.client.get(reverse("expired:expired_alerts"), secure=True)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            '<input type="checkbox" class="expired-stock-check" value="1965">',
            html=True,
        )
        self.assertNotContains(response, 'value="1.965"')

    def test_expired_alerts_forbid_user_without_expired_view_scope(self):
        limited_user = User.objects.create_user(
            username="expired-alerts-blocked",
            password="secret12345",
            role=User.Role.ADMIN_UMUM,
        )
        ensure_default_module_access(limited_user, overwrite=True)
        ModuleAccess.objects.update_or_create(
            user=limited_user,
            module=ModuleAccess.Module.EXPIRED,
            defaults={"scope": ModuleAccess.Scope.NONE},
        )
        self.client.force_login(limited_user)

        response = self.client.get(reverse("expired:expired_alerts"))

        self.assertEqual(response.status_code, 403)


class ExpiredAlertsFrontendSecurityTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            username="expired_alerts_frontend",
            password="secret12345",
        )
        self.client.force_login(self.user)

    def test_alerts_script_submits_fixed_create_form(self):
        script_path = (
            Path(__file__).resolve().parents[2] / 'static' / 'js' / 'expired-alerts.js'
        )
        script = script_path.read_text(encoding='utf-8')

        self.assertIn("createForm.addEventListener('submit'", script)
        self.assertIn('selectedStocksField.value = selected;', script)
        self.assertNotIn('window.location.assign(', script)
        self.assertNotIn('new URL(createUrl, window.location.origin)', script)

    def test_alerts_template_uses_fixed_create_form_action(self):
        response = self.client.get(reverse("expired:expired_alerts"), secure=True)

        self.assertContains(
            response,
            f'action="{reverse("expired:expired_create")}"',
            html=False,
        )
        self.assertContains(response, 'id="createExpiredFromSelectedForm"', html=False)
        self.assertContains(response, 'name="stocks"', html=False)
