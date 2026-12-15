from apps.core.tests.ledger import unguarded_ledger
import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
from import_export.formats import base_formats
from tablib import Dataset

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import ProgrammingError
from django.test import TestCase
from django.test import SimpleTestCase
from django.test import RequestFactory
from django.test import override_settings
from django.template import Context, Template
from django.urls import resolve, reverse
from django.utils import timezone
from django_ratelimit.exceptions import Ratelimited
from axes.models import AccessAttempt

from apps.allocation.models import Allocation
from apps.core.admin_mixins import ImportGuideMixin
from apps.core.context_processors import nav_notifications
from apps.core.csv_exports import SanitizedCSV, escape_csv_formula
from apps.core.forms import DocumentNumberRuleForm, SystemSettingsForm
from apps.core.forms import CrispyAuthenticationForm
from apps.core.form_fields import IndonesianDateInput
from apps.core.models import DocumentNumberRule, SystemSettings
from apps.core.xlsx_exports import escape_xlsx_formula
from apps.core.templatetags.number_format import plain_decimal, safe_media_url
from apps.core.views import (
    bad_request,
    maintenance_mode,
    page_not_found_handler,
    permission_denied_handler,
    server_error_handler,
)
from apps.core.versioning import DEFAULT_VERSION, SemanticVersion, read_version, write_version
from apps.distribution.models import Distribution
from apps.items.models import Category, Facility, FundingSource, Item, Location, Unit
from apps.lplpo.models import LPLPO
from apps.puskesmas.models import PuskesmasRequest
from apps.receiving.models import Receiving
from apps.stock.models import Stock, Transaction
from apps.users.models import ModuleAccess, User
from PIL import Image


class TypeaheadStaticBehaviorTests(SimpleTestCase):
    def test_dropdown_repositions_and_preserves_page_scroll_at_edges(self):
        app_js = Path(__file__).resolve().parents[3] / "static" / "js" / "app.js"
        script = app_js.read_text(encoding="utf-8")

        self.assertIn("const spaceBelow = Math.max(window.innerHeight - rect.bottom", script)
        self.assertIn("const shouldOpenAbove = spaceBelow < minimumMenuHeight", script)
        self.assertLess(
            script.index("dropdown.style.width = `${width}px`;"),
            script.index("const renderedHeight = Math.min(dropdown.scrollHeight, maxHeight);"),
        )
        self.assertIn("const renderedHeight = Math.min(dropdown.scrollHeight, maxHeight);", script)
        self.assertIn("rect.top - dropdownGap - renderedHeight", script)
        self.assertIn("dropdown.style.maxHeight = `${maxHeight}px`;", script)
        self.assertIn("initDateMaskInputs();", script)
        self.assertNotIn("dropdown.addEventListener('wheel'", script)
        self.assertNotIn("window.scrollBy({ top: e.deltaY, behavior: 'auto' });", script)


class DateMaskStaticBehaviorTests(SimpleTestCase):
    def test_mask_initialization_preserves_iso_date_values(self):
        app_js = Path(__file__).resolve().parents[3] / "static" / "js" / "app.js"
        script = app_js.read_text(encoding="utf-8")

        self.assertIn("const normalizeDateMaskValue = (value) => maskValue(isoToDmy(value) || value);", script)
        self.assertIn("input.value = normalizeDateMaskValue(input.value);", script)
        self.assertIn("input.value = normalizeDateMaskValue(text);", script)

    def test_native_picker_controls_follow_input_disabled_state(self):
        app_js = Path(__file__).resolve().parents[3] / "static" / "js" / "app.js"
        script = app_js.read_text(encoding="utf-8")

        self.assertIn("const syncPickerDisabledState = () => {", script)
        self.assertIn("picker.disabled = input.disabled;", script)
        self.assertIn("button.disabled = input.disabled;", script)
        self.assertIn("if (input.disabled) return;", script)
        self.assertIn("new MutationObserver(syncPickerDisabledState)", script)
        self.assertIn("attributeFilter: ['disabled']", script)


class IndonesianDateInputTests(SimpleTestCase):
    def test_widget_formats_server_rendered_dates_with_slashes(self):
        widget = IndonesianDateInput()

        self.assertEqual(widget.format_value(date(2026, 9, 1)), "01/09/2026")


class SemanticVersionTests(SimpleTestCase):
    def test_parse_valid_semver(self):
        parsed = SemanticVersion.parse("2.4.9")
        self.assertEqual(parsed.major, 2)
        self.assertEqual(parsed.minor, 4)
        self.assertEqual(parsed.patch, 9)

    def test_parse_rejects_invalid_semver(self):
        with self.assertRaisesMessage(ValueError, "Invalid semantic version"):
            SemanticVersion.parse("1.0")

    def test_bump_rules(self):
        initial = SemanticVersion.parse("3.7.8")
        self.assertEqual(str(initial.bump_major()), "4.0.0")
        self.assertEqual(str(initial.bump_minor()), "3.8.0")
        self.assertEqual(str(initial.bump_patch()), "3.7.9")

    def test_read_missing_file_uses_default(self):
        with TemporaryDirectory() as temp_dir:
            version_file = Path(temp_dir) / "VERSION"
            self.assertEqual(str(read_version(version_file)), DEFAULT_VERSION)

    def test_write_and_read_round_trip(self):
        with TemporaryDirectory() as temp_dir:
            version_file = Path(temp_dir) / "VERSION"
            expected = SemanticVersion.parse("1.2.3")

            write_version(version_file, expected)

            self.assertEqual(str(read_version(version_file)), "1.2.3")


class NumberFormatFilterTests(SimpleTestCase):
    def test_plain_decimal_trims_only_insignificant_zeroes_by_default(self):
        self.assertEqual(plain_decimal(Decimal("50000.00")), "50000")
        self.assertEqual(plain_decimal(Decimal("1.50")), "1.5")
        self.assertEqual(plain_decimal(Decimal("0.40")), "0.4")


class SafeMediaUrlFilterTests(SimpleTestCase):
    def test_allows_root_relative_url(self):
        self.assertEqual(safe_media_url("/media/settings/logo.png"), "/media/settings/logo.png")

    def test_rejects_https_url(self):
        self.assertEqual(safe_media_url("https://example.com/logo.png"), "")

    def test_rejects_http_url(self):
        self.assertEqual(safe_media_url("http://example.com/logo.png"), "")

    def test_rejects_javascript_scheme(self):
        self.assertEqual(safe_media_url("javascript:alert(1)"), "")

    def test_rejects_protocol_relative_url(self):
        self.assertEqual(safe_media_url("//example.com/logo.png"), "")

    def test_returns_empty_for_none(self):
        self.assertEqual(safe_media_url(None), "")

    def test_returns_empty_for_blank(self):
        self.assertEqual(safe_media_url(""), "")

    def test_returns_empty_for_whitespace(self):
        self.assertEqual(safe_media_url("   "), "")

    def test_returns_empty_for_data_uri(self):
        self.assertEqual(safe_media_url("data:image/png;base64,abc123"), "")

    def test_rejects_ftp_scheme(self):
        self.assertEqual(safe_media_url("ftp://example.com/logo.png"), "")

    def test_root_relative_with_special_chars(self):
        self.assertEqual(
            safe_media_url("/media/settings/my-logo_v2.png"),
            "/media/settings/my-logo_v2.png",
        )


class CsvExportSecurityTests(SimpleTestCase):
    def test_escape_csv_formula_escapes_leading_whitespace_formulae(self):
        for value in (" =SUM(A1:A2)", "\t=SUM(A1:A2)", "\r=SUM(A1:A2)"):
            with self.subTest(value=value):
                self.assertEqual(escape_csv_formula(value), f"'{value}")

    def test_escape_csv_formula_does_not_double_escape_existing_apostrophe(self):
        value = "'=SUM(A1:A2)"

        self.assertEqual(escape_csv_formula(value), value)

    def test_sanitized_csv_export_uses_headers_and_sanitizes_rows(self):
        dataset = Dataset(headers=["Name", "Notes"])
        dataset.append(["Paracetamol", "\t=HYPERLINK(\"http://example.com\")"])

        csv_output = SanitizedCSV().export_data(dataset)

        self.assertIn("Name,Notes", csv_output)
        self.assertIn("'\t=HYPERLINK", csv_output)

    def test_import_guide_mixin_replaces_csv_subclasses_without_instantiating_them(self):
        class NoInitCsvFormat(base_formats.CSV):
            def __init__(self, *args, **kwargs):
                raise AssertionError("CSV format subclasses should not be instantiated here")

        class NonCsvFormat:
            pass

        class ExportFormatsBase:
            def get_export_formats(self):
                return [NoInitCsvFormat, NonCsvFormat]

        class TestAdmin(ImportGuideMixin, ExportFormatsBase):
            pass

        self.assertEqual(TestAdmin().get_export_formats(), [SanitizedCSV, NonCsvFormat])


class XlsxExportSecurityTests(SimpleTestCase):
    def test_escape_xlsx_formula_escapes_leading_whitespace_formulae(self):
        for value in (" =SUM(A1:A2)", "\t=SUM(A1:A2)", "\r=SUM(A1:A2)", " @cmd"):
            with self.subTest(value=value):
                self.assertEqual(escape_xlsx_formula(value), f"'{value}")

    def test_escape_xlsx_formula_does_not_double_escape_existing_apostrophe(self):
        value = "'=SUM(A1:A2)"

        self.assertEqual(escape_xlsx_formula(value), value)

    def test_escape_xlsx_formula_leaves_normal_text_and_non_strings_unchanged(self):
        self.assertEqual(escape_xlsx_formula("Paracetamol"), "Paracetamol")
        self.assertEqual(escape_xlsx_formula(Decimal("12.50")), Decimal("12.50"))


class SystemSettingsFormTests(TestCase):
    @staticmethod
    def _uploaded_file(name, content, content_type):
        return SimpleUploadedFile(name, content, content_type)

    def test_accepts_valid_general_settings(self):
        form = SystemSettingsForm(
            data={
                "platform_label": "Healthcare IMS",
                "facility_name": "Instalasi Farmasi",
                "facility_address": "",
                "facility_phone": "",
                "header_title": "Dinas Kesehatan",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_rejects_unknown_numbering_placeholder(self):
        rule, _ = DocumentNumberRule.objects.get_or_create(
            key=DocumentNumberRule.Key.ALLOCATION,
            defaults={
                "label": "Alokasi",
                "template": "ALK-{year}-{seq}",
                "reset_period": DocumentNumberRule.ResetPeriod.YEARLY,
                "padding": 4,
            },
        )
        form = DocumentNumberRuleForm(
            data={
                "template": "ALK-{year}-{unknown}-{seq}",
                "reset_period": DocumentNumberRule.ResetPeriod.YEARLY,
                "padding": 4,
            },
            instance=rule,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("template", form.errors)

    def test_rejects_non_image_logo_with_png_extension(self):
        form = SystemSettingsForm(
            data={
                "platform_label": "Healthcare IMS",
                "facility_name": "Instalasi Farmasi",
                "facility_address": "",
                "facility_phone": "",
                "header_title": "Dinas Kesehatan",
            },
            files={
                "logo": self._uploaded_file(
                    "logo.png",
                    b"not-a-real-image",
                    "image/png",
                )
            },
        )

        self.assertFalse(form.is_valid())
        self.assertIn("logo", form.errors)

    def test_accepts_existing_logo_without_revalidation(self):
        with TemporaryDirectory() as temp_dir:
            logo_path = Path(temp_dir) / "settings" / "logo.png"
            logo_path.parent.mkdir(parents=True, exist_ok=True)
            logo_path.write_bytes(b"existing-logo")

            with override_settings(MEDIA_ROOT=temp_dir):
                form = SystemSettingsForm(
                    data={
                        "platform_label": "Healthcare IMS",
                        "facility_name": "Instalasi Farmasi",
                        "facility_address": "",
                        "facility_phone": "",
                        "header_title": "Dinas Kesehatan",
                    },
                    instance=SystemSettings(logo="settings/logo.png"),
                )

                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["logo"].name, "settings/logo.png")
                if form.cleaned_data.get("logo"):
                    form.cleaned_data["logo"].close()
                if form.instance and form.instance.logo:
                    form.instance.logo.close()

    @patch("apps.core.upload_validation.Image.open", side_effect=Image.DecompressionBombError("bomb"))
    def test_rejects_decompression_bomb_logo(self, mocked_image_open):
        form = SystemSettingsForm(
            data={
                "platform_label": "Healthcare IMS",
                "facility_name": "Instalasi Farmasi",
                "facility_address": "",
                "facility_phone": "",
                "header_title": "Dinas Kesehatan",
            },
            files={
                "logo": self._uploaded_file(
                    "logo.png",
                    b"not-a-real-image",
                    "image/png",
                )
            },
        )

        self.assertFalse(form.is_valid())
        self.assertIn("logo", form.errors)
        mocked_image_open.assert_called_once()


class SystemSettingsModelTests(TestCase):
    def test_get_settings_exposes_default_numbering_templates(self):
        SystemSettings.get_settings()
        self.assertEqual(
            DocumentNumberRule.objects.get(
                key=DocumentNumberRule.Key.DISTRIBUTION_LPLPO
            ).template,
            "440/{seq}/SBBK.RF/{year}",
        )
        self.assertEqual(
            DocumentNumberRule.objects.get(
                key=DocumentNumberRule.Key.DISTRIBUTION_SPECIAL_REQUEST
            ).template,
            "440/{seq}/KD.F/{year}",
        )


@override_settings(SECURE_SSL_REDIRECT=False)
class DashboardViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.facility = Facility.objects.create(
            code="PKM-A",
            name="Puskesmas A",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        cls.other_facility = Facility.objects.create(
            code="PKM-B",
            name="Puskesmas B",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        cls.puskesmas_user = User.objects.create_user(
            username="operator-a",
            password="TestPassword123!",
            role=User.Role.PUSKESMAS,
            facility=cls.facility,
        )

    def _set_scope(self, user, module, scope):
        ModuleAccess.objects.update_or_create(
            user=user,
            module=module,
            defaults={"scope": scope},
        )

    def test_both_dashboard_variants_use_tailwind_without_bootstrap_css(self):
        admin_user = User.objects.create_superuser(
            username="dashboard-css-admin",
            email="dashboard-css-admin@example.com",
            password="TestPassword123!",
        )
        for user, template_name in (
            (admin_user, "dashboard.html"),
            (self.puskesmas_user, "dashboard_puskesmas.html"),
        ):
            with self.subTest(template_name=template_name):
                self.client.force_login(user)
                response = self.client.get(reverse("dashboard"))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template_name)
                self.assertTemplateUsed(response, "base_tailwind.html")
                self.assertContains(response, "/static/css/app.tailwind.css")
                self.assertNotContains(response, "bootstrap.min.css")

    def test_dashboards_keep_empty_state_messages(self):
        admin_user = User.objects.create_superuser(
            username="dashboard-empty-admin",
            email="dashboard-empty-admin@example.com",
            password="TestPassword123!",
        )
        self.client.force_login(admin_user)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Belum ada transaksi")
        self.assertContains(response, "Tidak ada barang mendekati kedaluwarsa")

        self.client.force_login(self.puskesmas_user)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Belum ada LPLPO untuk puskesmas ini.")
        self.assertContains(response, "Belum ada permintaan barang untuk puskesmas ini.")

    def test_sidebar_brand_uses_configured_navbar_logo(self):
        admin_user = User.objects.create_superuser(
            username="dashboard-logo-admin",
            email="dashboard-logo-admin@example.com",
            password="TestPassword123!",
        )
        settings = SystemSettings.get_settings()
        settings.platform_label = "Configured IMS"
        settings.logo.name = "settings/custom-navbar.png"
        settings.save(update_fields=["platform_label", "logo"])

        self.client.force_login(admin_user)
        response = self.client.get(reverse("dashboard"))

        self.assertContains(response, 'src="/media/settings/custom-navbar.png"', html=False)
        self.assertContains(response, 'class="sidebar-brand-logo"', html=False)
        self.assertContains(response, "<span>Configured IMS</span>", html=False)

    def test_puskesmas_dashboard_uses_facility_scoped_template(self):
        own_lplpo = LPLPO.objects.create(
            facility=self.facility,
            bulan=3,
            tahun=2026,
            status=LPLPO.Status.DRAFT,
            created_by=self.puskesmas_user,
        )
        other_lplpo = LPLPO.objects.create(
            facility=self.other_facility,
            bulan=3,
            tahun=2026,
            status=LPLPO.Status.SUBMITTED,
            created_by=self.puskesmas_user,
        )
        own_request = PuskesmasRequest.objects.create(
            facility=self.facility,
            created_by=self.puskesmas_user,
            status=PuskesmasRequest.Status.DRAFT,
        )
        other_request = PuskesmasRequest.objects.create(
            facility=self.other_facility,
            created_by=self.puskesmas_user,
            status=PuskesmasRequest.Status.SUBMITTED,
        )

        self.client.force_login(self.puskesmas_user)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard_puskesmas.html")
        self.assertEqual(response.context["facility"], self.facility)
        self.assertEqual(response.context["latest_lplpo"], own_lplpo)
        self.assertEqual(response.context["draft_lplpo_count"], 1)
        self.assertEqual(response.context["submitted_lplpo_count"], 0)
        self.assertEqual(response.context["reviewed_lplpo_count"], 0)
        self.assertEqual(list(response.context["recent_lplpos"]), [own_lplpo])
        self.assertEqual(list(response.context["recent_requests"]), [own_request])
        self.assertNotIn(other_lplpo, response.context["recent_lplpos"])
        self.assertNotIn(other_request, response.context["recent_requests"])

    def test_puskesmas_dashboard_handles_missing_facility(self):
        user = User.objects.create_user(
            username="operator-no-facility",
            password="TestPassword123!",
            role=User.Role.PUSKESMAS,
        )

        self.client.force_login(user)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 403)
        self.assertContains(
            response,
            "Akun Anda belum terhubung ke fasilitas puskesmas.",
            status_code=403,
        )

    def test_unlinked_puskesmas_user_sidebar_hides_facility_scoped_navigation(self):
        user = User.objects.create_user(
            username="sidebar-no-facility",
            password="TestPassword123!",
            role=User.Role.PUSKESMAS,
        )

        self.client.force_login(user)
        response = self.client.get(reverse("password_change"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Konfirmasi Penerimaan")
        self.assertNotContains(response, "Poli/Pustu Puskesmas")
        self.assertNotContains(response, "Input Pemakaian")
        self.assertNotContains(response, "Permintaan Barang")
        self.assertNotContains(response, '<span>LPLPO</span>', html=False)

    def test_linked_puskesmas_user_sidebar_keeps_facility_scoped_navigation(self):
        self.client.force_login(self.puskesmas_user)
        response = self.client.get(reverse("password_change"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Konfirmasi Penerimaan")
        self.assertContains(response, "Poli/Pustu Puskesmas")
        self.assertContains(response, "Input Pemakaian")
        self.assertContains(response, "Permintaan Barang")
        self.assertContains(response, '<span>LPLPO</span>', html=False)

    def test_puskesmas_sidebar_lplpo_link_targets_my_list(self):
        self.client.force_login(self.puskesmas_user)
        response = self.client.get(reverse("password_change"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/lplpo/my/"', html=False)

    def test_admin_panel_sidebar_link_uses_noopener_noreferrer(self):
        user = User.objects.create_user(
            username="admin-panel-sidebar-user",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self._set_scope(
            user,
            ModuleAccess.Module.ADMIN_PANEL,
            ModuleAccess.Scope.MANAGE,
        )

        self.client.force_login(user)
        response = self.client.get(reverse("password_change"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'href="/admin/" class="sidebar-link" target="_blank" rel="noopener noreferrer" data-label="Admin Panel" title="Admin Panel"',
            html=False,
        )
    def test_global_dashboard_requires_stock_view_scope(self):
        user = User.objects.create_user(
            username="dashboard-blocked",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self._set_scope(user, ModuleAccess.Module.STOCK, ModuleAccess.Scope.NONE)

        self.client.force_login(user)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 403)
        self.assertContains(
            response,
            "Anda tidak memiliki izin untuk mengakses dashboard inventaris.",
            status_code=403,
        )

    def test_global_dashboard_hides_transaction_user_without_users_scope(self):
        viewer = User.objects.create_user(
            username="dashboard-viewer",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        actor = User.objects.create_user(
            username="dashboard-actor",
            password="TestPassword123!",
            role=User.Role.GUDANG,
        )
        self._set_scope(viewer, ModuleAccess.Module.STOCK, ModuleAccess.Scope.VIEW)
        self._set_scope(viewer, ModuleAccess.Module.USERS, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.ADMIN_PANEL, ModuleAccess.Scope.NONE)

        unit = Unit.objects.create(code="TAB", name="Tablet")
        category = Category.objects.create(code="OBT", name="Obat")
        funding_source = FundingSource.objects.create(code="DAK", name="Dana Alokasi Khusus")
        location = Location.objects.create(code="GUD", name="Gudang Utama")
        item = Item.objects.create(
            nama_barang="Paracetamol 500mg",
            satuan=unit,
            kategori=category,
        )
        Transaction.objects.create(
            transaction_type=Transaction.TransactionType.IN,
            item=item,
            location=location,
            batch_lot="BATCH-001",
            quantity="10",
            unit_price="1000",
            sumber_dana=funding_source,
            reference_type=Transaction.ReferenceType.RECEIVING,
            reference_id=1,
            user=actor,
        )

        self.client.force_login(viewer)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard.html")
        self.assertContains(response, "Paracetamol 500mg")
        self.assertNotContains(response, "dashboard-actor")
        self.assertNotContains(response, "Pengguna")

    def test_global_dashboard_recent_transactions_excludes_transfer_rows(self):
        viewer = User.objects.create_user(
            username="dashboard-transfer-recent",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        actor = User.objects.create_user(
            username="dashboard-transfer-recent-actor",
            password="TestPassword123!",
            role=User.Role.GUDANG,
        )
        self._set_scope(viewer, ModuleAccess.Module.STOCK, ModuleAccess.Scope.VIEW)
        self._set_scope(viewer, ModuleAccess.Module.EXPIRED, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.ITEMS, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.USERS, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.ADMIN_PANEL, ModuleAccess.Scope.NONE)

        unit = Unit.objects.create(code="TRR", name="Transfer Recent")
        category = Category.objects.create(code="TRR", name="Transfer Recent")
        funding_source = FundingSource.objects.create(code="TRR", name="Transfer Recent")
        source_location = Location.objects.create(code="TRRSRC", name="Gudang A")
        destination_location = Location.objects.create(code="TRRDST", name="Gudang B")
        item = Item.objects.create(
            nama_barang="Item Recent Dashboard",
            satuan=unit,
            kategori=category,
        )

        normal_tx = Transaction.objects.create(
            transaction_type=Transaction.TransactionType.IN,
            item=item,
            location=source_location,
            batch_lot="RCV-001",
            quantity=Decimal("12"),
            unit_price=Decimal("1000"),
            sumber_dana=funding_source,
            reference_type=Transaction.ReferenceType.RECEIVING,
            reference_id=1,
            user=actor,
        )
        transfer_tx = Transaction.objects.create(
            transaction_type=Transaction.TransactionType.OUT,
            item=item,
            location=destination_location,
            batch_lot="TRF-RECENT-001",
            quantity=Decimal("4"),
            unit_price=Decimal("1000"),
            sumber_dana=funding_source,
            reference_type=Transaction.ReferenceType.TRANSFER,
            reference_id=2,
            user=actor,
        )
        fixed_now = timezone.now().replace(hour=11, minute=0, second=0, microsecond=0)
        unguarded_ledger().filter(pk=normal_tx.pk).update(created_at=fixed_now)
        unguarded_ledger().filter(pk=transfer_tx.pk).update(
            created_at=fixed_now + timedelta(minutes=1)
        )

        self.client.force_login(viewer)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        recent_transactions = list(response.context["recent_transactions"])
        self.assertEqual(len(recent_transactions), 1)
        self.assertEqual(recent_transactions[0].reference_type, Transaction.ReferenceType.RECEIVING)

    def test_global_dashboard_expiring_soon_excludes_already_expired_batches(self):
        viewer = User.objects.create_user(
            username="dashboard-expiring-soon",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self._set_scope(viewer, ModuleAccess.Module.STOCK, ModuleAccess.Scope.VIEW)
        self._set_scope(viewer, ModuleAccess.Module.EXPIRED, ModuleAccess.Scope.VIEW)
        self._set_scope(viewer, ModuleAccess.Module.ITEMS, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.USERS, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.ADMIN_PANEL, ModuleAccess.Scope.NONE)

        unit = Unit.objects.create(code="BOT", name="Botol")
        category = Category.objects.create(code="EXP", name="Expiring Test")
        funding_source = FundingSource.objects.create(code="BOK", name="Bantuan Operasional")
        location = Location.objects.create(code="GDEXP", name="Gudang Expired Test")
        expired_item = Item.objects.create(
            nama_barang="Stok Sudah Expired",
            satuan=unit,
            kategori=category,
        )
        near_expiry_item = Item.objects.create(
            nama_barang="Stok Mendekati Expired",
            satuan=unit,
            kategori=category,
        )

        today = timezone.now().date()
        Stock.objects.create(
            item=expired_item,
            location=location,
            batch_lot="EXP-OLD-001",
            expiry_date=today - timedelta(days=5),
            quantity=Decimal("10"),
            reserved=Decimal("0"),
            unit_price=Decimal("1000"),
            sumber_dana=funding_source,
        )
        near_expiry_stock = Stock.objects.create(
            item=near_expiry_item,
            location=location,
            batch_lot="EXP-SOON-001",
            expiry_date=today + timedelta(days=20),
            quantity=Decimal("12"),
            reserved=Decimal("0"),
            unit_price=Decimal("1000"),
            sumber_dana=funding_source,
        )

        self.client.force_login(viewer)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["expiring_soon"]), [near_expiry_stock])
        self.assertContains(response, "Stok Mendekati Expired")
        self.assertNotContains(response, "Stok Sudah Expired")

    def test_global_dashboard_hides_unscoped_cards_and_actions(self):
        viewer = User.objects.create_user(
            username="dashboard-stock-only",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self._set_scope(viewer, ModuleAccess.Module.STOCK, ModuleAccess.Scope.VIEW)
        self._set_scope(viewer, ModuleAccess.Module.ITEMS, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.EXPIRED, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.RECEIVING, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.DISTRIBUTION, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.USERS, ModuleAccess.Scope.NONE)
        self._set_scope(viewer, ModuleAccess.Module.ADMIN_PANEL, ModuleAccess.Scope.NONE)

        self.client.force_login(viewer)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aksi Cepat")
        self.assertContains(response, "Transaksi Terakhir")
        self.assertContains(response, 'href="/stock/transactions/"', html=False)
        self.assertNotContains(response, "Total Jenis Barang")
        self.assertNotContains(response, "Total Stok Aktif")
        self.assertNotContains(response, "Stok Rendah")
        self.assertNotContains(response, "Total Kuantitas Tersedia")
        self.assertNotContains(response, "Estimasi Nilai Stok")
        self.assertNotContains(response, "Transaksi Hari Ini")
        self.assertNotContains(response, "Pergerakan Stok")
        self.assertNotContains(response, 'href="/expired/alerts/?level=all&amp;pending=1"', html=False)
        self.assertNotContains(response, "Buat Penerimaan")
        self.assertNotContains(response, "Buat Permintaan Khusus")
        self.assertNotContains(response, "Buat Mutasi Lokasi")
        self.assertNotContains(response, "Konfirmasi Penerimaan")
        self.assertNotContains(response, "Poli/Pustu Puskesmas")
        self.assertNotContains(response, "Input Pemakaian")
        self.assertNotContains(response, "Permintaan Barang")

    def test_auditor_sidebar_only_shows_reports_group(self):
        auditor = User.objects.create_user(
            username="auditor-sidebar",
            password="TestPassword123!",
            role=User.Role.AUDITOR,
        )

        self.client.force_login(auditor)
        response = self.client.get(reverse("password_change"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<div class="sidebar-section-title">Laporan</div>', html=False)
        self.assertContains(response, 'href="/reports/"', html=False)
        self.assertContains(response, 'href="/reports/riwayat-penomoran/"', html=False)
        self.assertNotContains(response, '<div class="sidebar-section-title">Menu Utama</div>', html=False)
        self.assertNotContains(response, '<div class="sidebar-section-title">Master Data</div>', html=False)
        self.assertNotContains(response, '<div class="sidebar-section-title">Transaksi</div>', html=False)
        self.assertNotContains(response, '<div class="sidebar-section-title">Transaksi Stok</div>', html=False)
        self.assertNotContains(response, '<div class="sidebar-section-title">Administrasi</div>', html=False)
        self.assertNotContains(response, '<div class="sidebar-section-title">Konfigurasi</div>', html=False)
        self.assertNotContains(response, 'href="/stock/"', html=False)
        self.assertNotContains(response, 'href="/receiving/"', html=False)
        self.assertNotContains(response, 'href="/distribution/"', html=False)

    def test_auditor_dashboard_hides_linked_drill_through_sections(self):
        auditor = User.objects.create_user(
            username="auditor-dashboard",
            password="TestPassword123!",
            role=User.Role.AUDITOR,
        )

        self.client.force_login(auditor)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "dashboard-reports-landing")
        self.assertContains(response, "Daftar Laporan")
        self.assertContains(response, 'href="/reports/"', html=False)
        self.assertContains(response, 'href="/reports/rekap/"', html=False)
        self.assertNotContains(response, "Total Jenis Barang")
        self.assertNotContains(response, "Total Stok Aktif")
        self.assertNotContains(response, "Total Kuantitas Tersedia")
        self.assertNotContains(response, "Estimasi Nilai Stok")
        self.assertNotContains(response, "Transaksi Hari Ini")
        self.assertNotContains(response, "Pergerakan Stok")
        self.assertNotContains(response, "Transaksi Terakhir")
        self.assertNotContains(response, "Aksi Cepat")
        self.assertNotContains(response, "Mendekati Kedaluwarsa")
        self.assertNotContains(response, 'href="/stock/transactions/"', html=False)
        self.assertNotContains(response, 'href="/expired/alerts/?level=all&amp;pending=1"', html=False)

    def test_auditor_dashboard_requires_reports_scope_for_reports_landing(self):
        auditor = User.objects.create_user(
            username="auditor-dashboard-no-reports",
            password="TestPassword123!",
            role=User.Role.AUDITOR,
        )
        self._set_scope(auditor, ModuleAccess.Module.STOCK, ModuleAccess.Scope.VIEW)
        self._set_scope(auditor, ModuleAccess.Module.REPORTS, ModuleAccess.Scope.NONE)

        self.client.force_login(auditor)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 403)
        self.assertContains(
            response,
            "Anda tidak memiliki izin untuk mengakses dashboard inventaris.",
            status_code=403,
        )
        self.assertNotContains(response, "dashboard-reports-landing", status_code=403)
        self.assertNotContains(response, 'href="/reports/"', status_code=403, html=False)

    def test_auditor_dashboard_hides_reports_landing_without_reports_scope(self):
        auditor = User.objects.create_user(
            username="auditor-dashboard-no-reports-scope",
            password="TestPassword123!",
            role=User.Role.AUDITOR,
        )
        self._set_scope(auditor, ModuleAccess.Module.STOCK, ModuleAccess.Scope.NONE)
        self._set_scope(auditor, ModuleAccess.Module.REPORTS, ModuleAccess.Scope.NONE)
        auditor.user_permissions.add(
            Permission.objects.get(
                codename="view_reports",
                content_type__app_label="reports",
                content_type__model="reportpermission",
            )
        )

        self.client.force_login(auditor)
        response = self.client.get(reverse("dashboard"))

        # The report screens deny this user, so the dashboard must not link to them.
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "dashboard-reports-landing")
        self.assertNotContains(response, 'href="/reports/"', html=False)
        self.assertEqual(self.client.get(reverse("reports:index")).status_code, 403)

    def test_auditor_dashboard_allows_django_reports_permission(self):
        auditor = User.objects.create_user(
            username="auditor-dashboard-django-reports",
            password="TestPassword123!",
            role=User.Role.AUDITOR,
        )
        self._set_scope(auditor, ModuleAccess.Module.STOCK, ModuleAccess.Scope.NONE)
        self._set_scope(auditor, ModuleAccess.Module.REPORTS, ModuleAccess.Scope.VIEW)
        reports_permission = Permission.objects.get(
            codename="view_reports",
            content_type__app_label="reports",
            content_type__model="reportpermission",
        )
        auditor.user_permissions.add(reports_permission)

        self.client.force_login(auditor)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "dashboard-reports-landing")
        self.assertContains(response, 'href="/reports/"', html=False)
        self.assertContains(response, 'href="/reports/rekap/"', html=False)
        self.assertNotContains(response, "Transaksi Terakhir")
        self.assertNotContains(response, "Aksi Cepat")

    def test_superuser_dashboard_keeps_puskesmas_sidebar_visible(self):
        admin_user = User.objects.create_superuser(
            username="dashboard-admin-puskesmas",
            email="dashboard-admin-puskesmas@example.com",
            password="TestPassword123!",
        )
        self.client.force_login(admin_user)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Konfirmasi Penerimaan")
        self.assertContains(response, "Poli/Pustu Puskesmas")
        self.assertContains(response, "Input Pemakaian")
        self.assertContains(response, "Permintaan Barang")

    def test_legacy_admin_role_dashboard_keeps_puskesmas_sidebar_visible(self):
        admin_user = User.objects.create_superuser(
            username="dashboard-legacy-admin-puskesmas",
            email="dashboard-legacy-admin-puskesmas@example.com",
            password="TestPassword123!",
        )
        User.objects.filter(pk=admin_user.pk).update(is_superuser=False, is_staff=False)
        admin_user.refresh_from_db()

        self.client.force_login(admin_user)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Konfirmasi Penerimaan")
        self.assertContains(response, "Poli/Pustu Puskesmas")
        self.assertContains(response, "Input Pemakaian")
        self.assertContains(response, "Permintaan Barang")

@override_settings(SECURE_SSL_REDIRECT=False)
class ErrorPageTemplateTests(TestCase):
    def test_password_change_pages_use_tailwind_without_bootstrap_css(self):
        user = User.objects.create_user(username="password-style", password="TestPassword123!")
        self.client.force_login(user)
        for route in ("password_change", "password_change_done"):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "css/app.tailwind.css", status_code=200)
                self.assertNotContains(response, "vendor/bootstrap/css/bootstrap.min.css")
                self.assertNotContains(response, "css/style.css")

    def test_password_change_groups_multiple_validator_errors_for_accessibility(self):
        user = User.objects.create_user(
            username="password-multiple-errors", password="TestPassword123!"
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse("password_change"),
            {
                "old_password": "TestPassword123!",
                "new_password1": "123456789",
                "new_password2": "123456789",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.context["form"].errors["new_password2"]), 2)
        html = response.content.decode()
        self.assertEqual(html.count('id="id_new_password2_error"'), 1)
        self.assertIn('aria-describedby="id_new_password2_error"', html)
        user.refresh_from_db()
        self.assertTrue(user.check_password("TestPassword123!"))

    def test_login_page_renders_for_anonymous_user(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/login.html")
        self.assertContains(response, '<form method="post" action="/login/" class="auth-form" autocomplete="on">', status_code=200)
        self.assertIsInstance(response.context["form"], CrispyAuthenticationForm)
        self.assertContains(response, 'autocomplete="username"', status_code=200)
        self.assertContains(response, 'autocomplete="current-password"', status_code=200)
        self.assertContains(response, 'name="csrfmiddlewaretoken"', status_code=200)
        self.assertContains(response, 'name="next"', status_code=200)
        self.assertNotContains(response, "auth-showcase")
        self.assertContains(response, 'class="auth-layout auth-layout-centered"', status_code=200)
        self.assertContains(response, 'class="auth-panel"', status_code=200)
        self.assertContains(response, 'class="auth-card-brand auth-login-brand"', status_code=200)
        self.assertContains(response, 'class="auth-brand-name"', status_code=200)
        self.assertContains(response, 'id="passwordToggle"', status_code=200)
        self.assertContains(response, 'type="button"', status_code=200)
        self.assertContains(response, 'aria-pressed="false"', status_code=200)
        self.assertContains(response, 'data-password-toggle="id_password"', status_code=200)
        self.assertContains(response, f'css/app.tailwind.css?v={settings.APP_VERSION}-', status_code=200)
        self.assertNotContains(response, 'vendor/bootstrap/css/bootstrap.min.css')
        self.assertNotContains(response, 'css/style.css')
        self.assertContains(response, f'js/app.js?v={settings.APP_VERSION}-', status_code=200)
        self.assertContains(response, 'js/login.js', status_code=200)
        self.assertNotContains(response, 'value="super_admin"')

    def test_failed_login_renders_bound_form_errors_without_user_enumeration(self):
        user = User.objects.create_user(
            username="login-form-user",
            password="TestPassword123!",
        )

        known_response = self.client.post(
            reverse("login"),
            {"username": user.username, "password": "WrongPassword123!"},
        )
        unknown_response = self.client.post(
            reverse("login"),
            {"username": "missing-login-user", "password": "WrongPassword123!"},
        )

        self.assertEqual(known_response.status_code, 200)
        self.assertEqual(unknown_response.status_code, 200)
        self.assertTemplateUsed(known_response, "registration/login.html")
        self.assertContains(
            known_response,
            '<div class="ims-alert ims-alert--danger auth-alert" role="alert" aria-live="polite">',
            status_code=200,
            html=False,
        )
        self.assertContains(known_response, "Invalid username or password", status_code=200)
        self.assertContains(known_response, "ims-control--invalid", status_code=200)
        self.assertContains(known_response, "id_username_invalid_feedback", status_code=200)
        self.assertTrue(known_response.context["form"].non_field_errors())
        self.assertEqual(
            list(known_response.context["form"].non_field_errors()),
            list(unknown_response.context["form"].non_field_errors()),
        )
        self.assertNotContains(known_response, "tidak ditemukan")
        self.assertNotContains(unknown_response, "tidak ditemukan")

    def test_successful_login_redirects_to_safe_next_value(self):
        User.objects.create_user(
            username="login-safe-next",
            password="TestPassword123!",
        )

        response = self.client.post(
            reverse("login"),
            {
                "username": "login-safe-next",
                "password": "TestPassword123!",
                "next": reverse("items:item_list"),
            },
        )

        self.assertRedirects(
            response,
            reverse("items:item_list"),
            fetch_redirect_response=False,
        )

    def test_successful_login_rejects_external_next_value(self):
        User.objects.create_user(
            username="login-unsafe-next",
            password="TestPassword123!",
        )

        response = self.client.post(
            reverse("login"),
            {
                "username": "login-unsafe-next",
                "password": "TestPassword123!",
                "next": "https://evil.example/phish/",
            },
        )

        self.assertRedirects(response, reverse("dashboard"))

    def test_404_page_renders_back_and_fallback_actions(self):
        response = self.client.get("/halaman-yang-tidak-ada/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Kembali ke Halaman Sebelumnya", status_code=404)
        self.assertContains(response, "Buka Login", status_code=404)
        self.assertContains(response, 'src="/static/img/default-logo.svg"', status_code=404)

    def test_404_page_uses_configured_logo(self):
        system_settings = SystemSettings.get_settings()
        system_settings.logo.name = "settings/custom-error-logo.png"
        system_settings.save(update_fields=["logo"])

        response = self.client.get("/halaman-yang-tidak-ada/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'src="/media/settings/custom-error-logo.png"', status_code=404)
        self.assertNotContains(response, 'src="/static/img/default-logo.svg"', status_code=404)

    def test_403_page_keeps_same_error_layout_actions(self):
        user = User.objects.create_user(
            username="forbidden-user",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self.client.force_login(user)

        response = self.client.get(reverse("settings"))

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Kembali ke Halaman Sebelumnya", status_code=403)
        self.assertContains(response, "Buka Dashboard", status_code=403)

    def test_admin_middleware_uses_custom_403_page(self):
        user = User.objects.create_user(
            username="admin-panel-blocked",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self.client.force_login(user)

        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Kembali ke Halaman Sebelumnya", status_code=403)
        self.assertContains(response, "Buka Dashboard", status_code=403)


@override_settings(
    SECURE_SSL_REDIRECT=False,
    AXES_FAILURE_LIMIT=3,
    AXES_COOLOFF_TIME=1,
    AXES_LOCKOUT_PARAMETERS=["username", "ip_address"],
    AXES_CLIENT_IP_CALLABLE="apps.core.client_ip.get_axes_client_ip",
    AXES_RESET_ON_SUCCESS=False,
)
class LoginLockoutTests(TestCase):
    def setUp(self):
        AccessAttempt.objects.all().delete()
        self.user = User.objects.create_user(
            username="spray-target",
            password="TestPassword123!",
        )

    def tearDown(self):
        AccessAttempt.objects.all().delete()

    def _post_login(
        self,
        username,
        password="WrongPassword123!",
        remote_addr="127.0.0.1",
    ):
        return self.client.post(
            reverse("login"),
            {"username": username, "password": password},
            REMOTE_ADDR=remote_addr,
        )

    def test_username_lockout_blocks_distributed_source_ips(self):
        for index in range(2):
            response = self._post_login(
                self.user.username,
                remote_addr=f"10.0.0.{index + 1}",
            )
            self.assertEqual(response.status_code, 200)

        response = self._post_login(self.user.username, remote_addr="10.0.0.3")

        self.assertEqual(response.status_code, 429)
        self.assertTemplateUsed(response, "registration/lockout.html")
        self.assertContains(response, "css/app.tailwind.css", status_code=429)
        self.assertNotContains(response, "vendor/bootstrap/css/bootstrap.min.css", status_code=429)
        self.assertContains(
            response,
            '<div class="ims-alert ims-alert--warning auth-alert auth-alert-lockout" role="alert" aria-live="polite">',
            status_code=429,
            html=False,
        )
        self.assertContains(response, "Account locked, try again in 60 minutes.", status_code=429)

    def test_shared_source_ip_locks_unrelated_usernames(self):
        for index in range(3):
            response = self._post_login(
                f"unknown-user-{index}",
                remote_addr="10.0.1.10",
            )
            expected_status = 200 if index < 2 else 429
            self.assertEqual(response.status_code, expected_status)

        response = self._post_login("unknown-user-4", remote_addr="10.0.1.10")

        self.assertEqual(response.status_code, 429)
        self.assertTemplateUsed(response, "registration/lockout.html")

    def test_successful_login_preserves_unrelated_source_ip_failures(self):
        shared_ip = "10.0.2.10"
        self._post_login(self.user.username, remote_addr="10.0.2.1")
        for index in range(2):
            response = self._post_login(
                f"unknown-shared-ip-{index}",
                remote_addr=shared_ip,
            )
            self.assertEqual(response.status_code, 200)

        response = self._post_login(
            self.user.username,
            password="TestPassword123!",
            remote_addr=shared_ip,
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            AccessAttempt.objects.filter(username=self.user.username).exists()
        )
        self.assertTrue(AccessAttempt.objects.filter(ip_address=shared_ip).exists())

        response = self._post_login("unknown-shared-ip-2", remote_addr=shared_ip)

        self.assertEqual(response.status_code, 429)
        self.assertTemplateUsed(response, "registration/lockout.html")

    def test_login_page_does_not_disclose_exact_failure_limit(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "terlalu banyak percobaan gagal")
        self.assertNotContains(response, "5 percobaan gagal")


@override_settings(
    SECURE_SSL_REDIRECT=False,
    LOGIN_RATE_LIMIT="1/m",
    AXES_FAILURE_LIMIT=100,
    AXES_LOCKOUT_PARAMETERS=["username", "ip_address"],
    AXES_CLIENT_IP_CALLABLE="apps.core.client_ip.get_axes_client_ip",
)
class LoginRateLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        AccessAttempt.objects.all().delete()

    def tearDown(self):
        cache.clear()
        AccessAttempt.objects.all().delete()

    def test_login_post_is_rate_limited(self):
        first_response = self.client.post(
            reverse("login"),
            {"username": "rate-limit-user", "password": "WrongPassword123!"},
            REMOTE_ADDR="10.2.0.10",
        )
        second_response = self.client.post(
            reverse("login"),
            {"username": "rate-limit-user", "password": "WrongPassword123!"},
            REMOTE_ADDR="10.2.0.10",
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 429)

    def test_login_rate_limit_uses_submitted_username_not_shared_ip(self):
        first_response = self.client.post(
            reverse("login"),
            {"username": "shared-ip-user-one", "password": "WrongPassword123!"},
            REMOTE_ADDR="10.2.0.20",
        )
        second_response = self.client.post(
            reverse("login"),
            {"username": "shared-ip-user-two", "password": "WrongPassword123!"},
            REMOTE_ADDR="10.2.0.20",
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)


@override_settings(
    SECURE_SSL_REDIRECT=False,
    AUTH_AUDIT_TRUSTED_PROXIES=(),
    AXES_LOCKOUT_PARAMETERS=["username", "ip_address"],
    AXES_CLIENT_IP_CALLABLE="apps.core.client_ip.get_axes_client_ip",
)
class AuthenticationAuditClientIpTests(TestCase):
    def setUp(self):
        AccessAttempt.objects.all().delete()
        self.user = User.objects.create_user(
            username="audit-login-user",
            password="TestPassword123!",
        )

    def tearDown(self):
        AccessAttempt.objects.all().delete()

    @staticmethod
    def _record_for_event(captured_logs, event):
        for record in captured_logs.records:
            if getattr(record, "event", None) == event:
                return record
        raise AssertionError(f"No log record captured for event={event}")

    def _post_login(self, password, **request_meta):
        return self.client.post(
            reverse("login"),
            {"username": self.user.username, "password": password},
            **request_meta,
        )

    def test_login_success_logs_remote_addr_without_forwarded_header(self):
        with self.assertLogs("security", level="INFO") as captured:
            response = self._post_login(
                "TestPassword123!",
                REMOTE_ADDR="198.51.100.10",
            )

        self.assertEqual(response.status_code, 302)
        record = self._record_for_event(captured, "login_success")
        self.assertEqual(record.ip, "198.51.100.10")

    def test_login_failure_logs_remote_addr_without_forwarded_header(self):
        with self.assertLogs("security", level="WARNING") as captured:
            response = self._post_login(
                "WrongPassword123!",
                REMOTE_ADDR="198.51.100.11",
            )

        self.assertEqual(response.status_code, 200)
        record = self._record_for_event(captured, "login_failed")
        self.assertEqual(record.ip, "198.51.100.11")

    def test_untrusted_forwarded_for_is_not_logged_as_client_ip(self):
        with self.assertLogs("security", level="WARNING") as captured:
            response = self._post_login(
                "WrongPassword123!",
                REMOTE_ADDR="198.51.100.12",
                HTTP_X_FORWARDED_FOR="203.0.113.200",
            )

        self.assertEqual(response.status_code, 200)
        record = self._record_for_event(captured, "login_failed")
        self.assertEqual(record.ip, "198.51.100.12")

    @override_settings(AUTH_AUDIT_TRUSTED_PROXIES=("10.10.0.1",))
    def test_trusted_proxy_forwarded_for_is_logged_as_client_ip(self):
        with self.assertLogs("security", level="WARNING") as captured:
            response = self._post_login(
                "WrongPassword123!",
                REMOTE_ADDR="10.10.0.1",
                HTTP_X_FORWARDED_FOR="203.0.113.25, 10.10.0.1",
            )

        self.assertEqual(response.status_code, 200)
        record = self._record_for_event(captured, "login_failed")
        self.assertEqual(record.ip, "203.0.113.25")

    @override_settings(AUTH_AUDIT_TRUSTED_PROXIES=("10.10.0.1",))
    def test_malformed_forwarded_for_from_trusted_proxy_falls_back_to_remote_addr(self):
        with self.assertLogs("security", level="WARNING") as captured:
            response = self._post_login(
                "WrongPassword123!",
                REMOTE_ADDR="10.10.0.1",
                HTTP_X_FORWARDED_FOR="not-an-ip",
            )

        self.assertEqual(response.status_code, 200)
        record = self._record_for_event(captured, "login_failed")
        self.assertEqual(record.ip, "10.10.0.1")



@override_settings(SECURE_SSL_REDIRECT=False)
class SystemSettingsAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        defaults = (
            ("ALLOCATION", "Alokasi", "ALK-{year}-{seq}", "YEARLY", 4),
            ("DISTRIBUTION_LPLPO", "Distribusi LPLPO", "440/{seq}/SBBK.RF/{year}", "YEARLY", 1),
            ("DISTRIBUTION_SPECIAL_REQUEST", "Permintaan Khusus", "440/{seq}/KD.F/{year}", "YEARLY", 1),
            ("PROCUREMENT_CONTRACT", "SPJ / Kontrak", "SPJ-{year}-{seq}", "YEARLY", 5),
            (
                "PROCUREMENT_AMENDMENT",
                "Amandemen SPJ",
                "SPJ/{year}/{month}/{seq}",
                "MONTHLY",
                1,
            ),
            ("RECEIVING", "Penerimaan", "RCV-{year}-{seq}", "YEARLY", 5),
            ("RECALL", "Recall", "REC-{year}{month}-{seq}", "MONTHLY", 5),
            ("EXPIRED", "Kedaluwarsa", "EXP-{year}{month}-{seq}", "MONTHLY", 5),
            ("STOCK_TRANSFER", "Mutasi Lokasi", "TRF-{year}-{seq}", "YEARLY", 5),
            ("STOCK_OPNAME", "Stock Opname", "SO-{year}{month}-{seq}", "MONTHLY", 5),
        )
        for key, label, template, reset_period, padding in defaults:
            DocumentNumberRule.objects.get_or_create(
                key=key,
                defaults={
                    "label": label,
                    "template": template,
                    "reset_period": reset_period,
                    "padding": padding,
                },
            )

    def test_anonymous_user_is_redirected_to_login(self):
        for url_name in ("settings", "numbering_settings"):
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 302)
                self.assertIn("/login/", response.url)

    def test_non_admin_user_is_denied_access(self):
        user = User.objects.create_user(
            username="settings-operator",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self.client.force_login(user)

        for url_name in ("settings", "numbering_settings"):
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 403)

    def test_kepala_user_sees_settings_menu_and_can_open_settings(self):
        user = User.objects.create_user(
            username="settings-kepala",
            password="TestPassword123!",
            role=User.Role.KEPALA,
        )
        self.client.force_login(user)

        sidebar_response = self.client.get(reverse("password_change"))
        self.assertEqual(sidebar_response.status_code, 200)
        self.assertContains(sidebar_response, "Pengaturan")
        self.assertContains(sidebar_response, 'href="/settings/"', html=False)
        self.assertContains(
            sidebar_response,
            'href="/settings/numbering/"',
            html=False,
        )
        self.assertContains(sidebar_response, "Umum")
        self.assertContains(sidebar_response, "Penomoran")

        settings_response = self.client.get(reverse("settings"))
        numbering_response = self.client.get(reverse("numbering_settings"))
        self.assertEqual(settings_response.status_code, 200)
        self.assertEqual(numbering_response.status_code, 200)

    def test_admin_panel_manager_without_admin_or_kepala_role_is_denied_settings(self):
        user = User.objects.create_user(
            username="settings-manager-denied",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        ModuleAccess.objects.update_or_create(
            user=user,
            module=ModuleAccess.Module.ADMIN_PANEL,
            defaults={"scope": ModuleAccess.Scope.MANAGE},
        )
        self.client.force_login(user)

        sidebar_response = self.client.get(reverse("password_change"))
        self.assertEqual(sidebar_response.status_code, 200)
        self.assertNotContains(sidebar_response, "Pengaturan")

        settings_response = self.client.get(reverse("settings"))
        numbering_response = self.client.get(reverse("numbering_settings"))
        self.assertEqual(settings_response.status_code, 403)
        self.assertEqual(numbering_response.status_code, 403)

    def test_general_and_numbering_settings_are_separate(self):
        user = User.objects.create_superuser(
            username="settings-admin",
            email="settings-admin@example.com",
            password="TestPassword123!",
        )
        self.client.force_login(user)

        general_response = self.client.get(reverse("settings"))
        numbering_response = self.client.get(reverse("numbering_settings"))

        self.assertEqual(general_response.status_code, 200)
        self.assertContains(general_response, "Pengaturan Umum")
        self.assertNotContains(general_response, "DISTRIBUTION_LPLPO")
        self.assertNotContains(general_response, "Preview Rule")

        self.assertEqual(numbering_response.status_code, 200)
        self.assertNotContains(numbering_response, "Preview Rule")
        self.assertContains(numbering_response, "DISTRIBUTION_LPLPO")
        self.assertContains(numbering_response, "DISTRIBUTION_SPECIAL_REQUEST")
        self.assertContains(numbering_response, "Minimum digit urutan")
        self.assertNotContains(numbering_response, "{parent}")
        self.assertContains(numbering_response, "data-numbering-preview", count=10)
        self.assertContains(numbering_response, "bi-info-circle")
        self.assertContains(
            numbering_response,
            f"js/system-settings.js?v={settings.APP_VERSION}-20260922b",
        )
        self.assertNotContains(numbering_response, "facility_name")
        self.assertNotContains(numbering_response, "last_value")

    def test_settings_pages_use_tailwind_with_bound_fields(self):
        user = User.objects.create_superuser(
            username="settings-tailwind-admin",
            email="settings-tailwind-admin@example.com",
            password="TestPassword123!",
        )
        self.client.force_login(user)

        general_response = self.client.get(reverse("settings"))
        numbering_response = self.client.get(reverse("numbering_settings"))
        for response in (general_response, numbering_response):
            self.assertContains(response, "css/app.tailwind.css")
            self.assertNotContains(response, "vendor/bootstrap/css")

        for field_name in (
            "platform_label", "facility_name", "facility_phone",
            "header_title", "facility_address", "logo",
        ):
            self.assertContains(general_response, f'name="{field_name}"')
            self.assertContains(general_response, f'for="id_{field_name}"')
        self.assertContains(numbering_response, 'name="numbering_rules-TOTAL_FORMS"')
        self.assertContains(numbering_response, 'data-numbering-rule', count=10)
        self.assertContains(numbering_response, 'data-numbering-preview', count=10)

    def test_admin_can_update_rule_format_without_exposing_counter(self):
        user = User.objects.create_superuser(
            username="settings-numbering-admin",
            email="settings-numbering-admin@example.com",
            password="TestPassword123!",
        )
        self.client.force_login(user)
        rules = list(DocumentNumberRule.objects.order_by("label", "key"))
        data = {
            "numbering_rules-TOTAL_FORMS": str(len(rules)),
            "numbering_rules-INITIAL_FORMS": str(len(rules)),
            "numbering_rules-MIN_NUM_FORMS": "0",
            "numbering_rules-MAX_NUM_FORMS": "1000",
        }
        for index, rule in enumerate(rules):
            data[f"numbering_rules-{index}-id"] = str(rule.pk)
            data[f"numbering_rules-{index}-template"] = (
                "SBBK/{year}/{seq}"
                if rule.key == DocumentNumberRule.Key.DISTRIBUTION_LPLPO
                else rule.template
            )
            data[f"numbering_rules-{index}-reset_period"] = rule.reset_period
            data[f"numbering_rules-{index}-padding"] = str(rule.padding)

        response = self.client.post(reverse("numbering_settings"), data)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("numbering_settings"))
        rule = DocumentNumberRule.objects.get(
            key=DocumentNumberRule.Key.DISTRIBUTION_LPLPO
        )
        self.assertEqual(rule.template, "SBBK/{year}/{seq}")

    def test_invalid_numbering_rule_is_rejected_without_saving(self):
        user = User.objects.create_superuser(
            username="settings-numbering-invalid-admin",
            email="settings-numbering-invalid-admin@example.com",
            password="TestPassword123!",
        )
        self.client.force_login(user)
        rules = list(DocumentNumberRule.objects.order_by("label", "key"))
        stock_opname_rule = next(
            rule
            for rule in rules
            if rule.key == DocumentNumberRule.Key.STOCK_OPNAME
        )
        original_template = stock_opname_rule.template
        data = {
            "numbering_rules-TOTAL_FORMS": str(len(rules)),
            "numbering_rules-INITIAL_FORMS": str(len(rules)),
            "numbering_rules-MIN_NUM_FORMS": "0",
            "numbering_rules-MAX_NUM_FORMS": "1000",
        }
        for index, rule in enumerate(rules):
            data[f"numbering_rules-{index}-id"] = str(rule.pk)
            data[f"numbering_rules-{index}-template"] = (
                "SO-{seq}"
                if rule.key == DocumentNumberRule.Key.STOCK_OPNAME
                else rule.template
            )
            data[f"numbering_rules-{index}-reset_period"] = rule.reset_period
            data[f"numbering_rules-{index}-padding"] = str(rule.padding)

        response = self.client.post(reverse("numbering_settings"), data)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Rule bulanan harus memuat")
        self.assertContains(response, 'aria-invalid="true"')
        stock_opname_index = rules.index(stock_opname_rule)
        self.assertContains(
            response,
            f'id="id_numbering_rules-{stock_opname_index}-template_errors"',
        )
        stock_opname_rule.refresh_from_db()
        self.assertEqual(stock_opname_rule.template, original_template)

    def test_admin_user_logo_upload_is_audit_logged(self):
        user = User.objects.create_superuser(
            username="settings-audit-admin",
            email="settings-audit-admin@example.com",
            password="TestPassword123!",
        )
        self.client.force_login(user)

        image_buffer = BytesIO()
        from PIL import Image

        Image.new("RGBA", (16, 16), (255, 0, 0, 255)).save(image_buffer, format="PNG")
        image_buffer.seek(0)

        with self.assertLogs("security", level="INFO") as logs:
            response = self.client.post(
                reverse("settings"),
                {
                    "platform_label": "Healthcare IMS",
                    "facility_name": "Instalasi Farmasi",
                    "facility_address": "",
                    "facility_phone": "",
                    "header_title": "Dinas Kesehatan",
                    "logo": SimpleUploadedFile(
                        "audit-logo.png",
                        image_buffer.read(),
                        content_type="image/png",
                    ),
                },
            )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            any("system_settings_logo_upload_succeeded" in message for message in logs.output)
        )

    def test_invalid_logo_upload_is_audit_logged_as_json(self):
        user = User.objects.create_superuser(
            username="settings-audit-fail-admin",
            email="settings-audit-fail-admin@example.com",
        )
        self.client.force_login(user)

        with self.assertLogs("security", level="WARNING") as logs:
            response = self.client.post(
                reverse("settings"),
                {
                    "platform_label": "Healthcare IMS",
                    "facility_name": "Instalasi Farmasi",
                    "facility_address": "",
                    "facility_phone": "",
                    "header_title": "Dinas Kesehatan",
                    "logo": SimpleUploadedFile(
                        'bad"\nlogo.png',
                        b"not-a-real-image",
                        content_type="image/png",
                    ),
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = json.loads(logs.output[0].split(":", 2)[2])
        self.assertEqual(payload["event"], "system_settings_logo_upload_failed")
        self.assertEqual(payload["filename"], 'bad"logo.png')
        self.assertIn("logo", payload["errors"])


class ErrorHandlerTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_all_centralized_errors_use_standalone_tailwind_css(self):
        request = self.factory.get("/missing-wave3/")
        request.user = AnonymousUser()
        responses = (
            bad_request(request, ValueError("bad request")),
            permission_denied_handler(request, PermissionDenied()),
            page_not_found_handler(request, FileNotFoundError()),
            permission_denied_handler(request, Ratelimited()),
            server_error_handler(request),
            maintenance_mode(request),
        )
        for status, response in zip((400, 403, 404, 429, 500, 503), responses):
            with self.subTest(status=status):
                self.assertEqual(response.status_code, status)
                self.assertContains(response, str(status), status_code=status)
                self.assertContains(response, "css/app.tailwind.css", status_code=status)
                self.assertNotContains(response, "vendor/bootstrap/css/bootstrap.min.css", status_code=status)
                self.assertNotContains(response, "css/style.css", status_code=status)
                self.assertContains(response, 'id="fallbackLink"', status_code=status)
        self.assertContains(responses[3], "Terlalu banyak percobaan pada aksi ini", status_code=429)
        self.assertContains(responses[4], "Terjadi kesalahan pada server", status_code=500)

    def test_maintenance_route_and_error_handlers_are_registered(self):
        from config import urls as root_urls

        self.assertEqual(resolve("/maintenance/").func, maintenance_mode)
        self.assertEqual(root_urls.handler400, "apps.core.views.bad_request")
        self.assertEqual(
            root_urls.handler403, "apps.core.views.permission_denied_handler"
        )
        self.assertEqual(root_urls.handler404, "apps.core.views.page_not_found_handler")
        self.assertEqual(root_urls.handler500, "apps.core.views.server_error_handler")
    def test_maintenance_mode_renders_503_template(self):
        request = self.factory.get("/maintenance/")
        request.user = AnonymousUser()

        response = maintenance_mode(request)

        self.assertEqual(response.status_code, 503)
        self.assertContains(response, "503", status_code=503)
        self.assertContains(response, "Layanan sedang dalam perawatan", status_code=503)

    def test_bad_request_renders_400_template(self):
        request = self.factory.get("/bad-request/")
        request.user = AnonymousUser()

        response = bad_request(request, ValueError("invalid input"))

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "400", status_code=400)
        self.assertContains(response, "Permintaan tidak dapat diproses", status_code=400)

    def test_bad_request_handles_request_without_user_attribute(self):
        request = self.factory.get("/bad-request/")
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        with self.assertLogs("security", level="WARNING") as captured:
            response = bad_request(request, ValueError("invalid host"))

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Buka Login", status_code=400)
        self.assertIn("username=anonymous", captured.output[0])
        self.assertIn("event=bad_request", captured.output[0])

    def test_permission_denied_handler_renders_403_template(self):
        request = self.factory.get("/forbidden/")
        request.user = AnonymousUser()

        response = permission_denied_handler(request, PermissionError("forbidden"))

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "403", status_code=403)
        self.assertContains(
            response,
            "Anda tidak memiliki akses ke halaman ini",
            status_code=403,
        )

    def test_permission_denied_handler_surfaces_specific_exception_message(self):
        request = self.factory.get("/forbidden/")
        request.user = AnonymousUser()

        response = permission_denied_handler(
            request,
            PermissionDenied("Hanya operator Puskesmas yang dapat membuat LPLPO."),
        )

        self.assertContains(
            response,
            "Hanya operator Puskesmas yang dapat membuat LPLPO.",
            status_code=403,
        )

    def test_permission_denied_handler_returns_429_for_ratelimit_exception(self):
        request = self.factory.post("/users/bulk-action/")
        request.user = AnonymousUser()

        response = permission_denied_handler(request, Ratelimited())

        self.assertEqual(response.status_code, 429)
        self.assertContains(
            response,
            "Terlalu banyak percobaan pada aksi ini",
            status_code=429,
        )

    def test_maintenance_mode_logs_through_core_logger(self):
        request = self.factory.get("/maintenance/")
        request.user = AnonymousUser()
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        with self.assertLogs("core", level="WARNING") as captured:
            maintenance_mode(request)

        self.assertIn("event=service_unavailable", captured.output[0])
        self.assertIn("status_code=503", captured.output[0])
        self.assertIn("path=/maintenance/", captured.output[0])

    def test_page_not_found_handler_logs_contextual_request_details(self):
        request = self.factory.get("/missing-page/")
        request.user = AnonymousUser()
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        with self.assertLogs("core", level="INFO") as captured:
            page_not_found_handler(request, FileNotFoundError("missing"))

        self.assertIn("event=page_not_found", captured.output[0])
        self.assertIn("status_code=404", captured.output[0])
        self.assertIn("exception=FileNotFoundError", captured.output[0])

    @override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False)
    def test_unmatched_route_uses_custom_404_page_in_debug(self):
        # Reload the URLconf module to pick up DEBUG=True setting
        import importlib
        from django.urls import clear_url_caches
        from config import urls
        importlib.reload(urls)
        clear_url_caches()
        
        response = self.client.get("/route-yang-tidak-ada/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Halaman yang Anda cari tidak ditemukan", status_code=404)
        self.assertContains(response, "Buka Login", status_code=404)

class NavNotificationsContextProcessorTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def _set_scope(self, user, module, scope):
        ModuleAccess.objects.update_or_create(
            user=user,
            module=module,
            defaults={"scope": scope},
        )

    def test_unauthenticated_user_gets_zero_notification_count(self):
        request = self.factory.get("/")
        request.user = type("AnonymousUser", (), {"is_authenticated": False})()

        context = nav_notifications(request)

        self.assertEqual(context["nav_notification_count"], 0)

    def test_puskesmas_user_gets_zero_notification_count_without_rejected_lplpo(self):
        facility = Facility.objects.create(
            code="PKM-NAV",
            name="Puskesmas NAV",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        puskesmas_user = User.objects.create_user(
            username="nav-puskesmas",
            password="TestPassword123!",
            role=User.Role.PUSKESMAS,
            facility=facility,
        )
        request = self.factory.get("/")
        request.user = puskesmas_user

        context = nav_notifications(request)

        self.assertEqual(context["nav_notification_count"], 0)
        self.assertEqual(context["nav_notification_items"], [])

    def test_puskesmas_user_gets_rejected_lplpo_notification_for_own_facility(self):
        facility = Facility.objects.create(
            code="PKM-NAV-REJ",
            name="Puskesmas NAV Rejected",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        other_facility = Facility.objects.create(
            code="PKM-NAV-OTHER",
            name="Puskesmas NAV Other",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        puskesmas_user = User.objects.create_user(
            username="nav-puskesmas-rejected",
            password="TestPassword123!",
            role=User.Role.PUSKESMAS,
            facility=facility,
        )
        LPLPO.objects.create(
            facility=facility,
            bulan=4,
            tahun=2026,
            status=LPLPO.Status.REJECTED_PUSKESMAS,
            created_by=puskesmas_user,
            rejection_reason="Perlu perbaikan.",
        )
        LPLPO.objects.create(
            facility=other_facility,
            bulan=5,
            tahun=2026,
            status=LPLPO.Status.REJECTED_PUSKESMAS,
            created_by=puskesmas_user,
            rejection_reason="Fasilitas lain.",
        )

        request = self.factory.get("/")
        request.user = puskesmas_user

        context = nav_notifications(request)

        self.assertEqual(context["nav_notification_count"], 1)
        self.assertTrue(
            any(
                item["label"] == "LPLPO Ditolak"
                and item["count"] == 1
                and item["url"].endswith("/lplpo/my/?status=REJECTED_PUSKESMAS")
                for item in context["nav_notification_items"]
            )
        )

    def test_admin_user_counts_pending_receiving_documents(self):
        admin_user = User.objects.create_superuser(
            username="nav-admin",
            email="nav-admin@example.com",
            password="TestPassword123!",
        )
        self._set_scope(
            admin_user, ModuleAccess.Module.RECEIVING, ModuleAccess.Scope.MANAGE
        )
        funding_source = FundingSource.objects.create(code="DAK-NAV", name="DAK NAV")
        Receiving.objects.create(
            receiving_type=Receiving.ReceivingType.PROCUREMENT,
            receiving_date="2026-04-03",
            sumber_dana=funding_source,
            status=Receiving.Status.SUBMITTED,
            is_planned=True,
            created_by=admin_user,
        )

        request = self.factory.get("/")
        request.user = admin_user
        context = nav_notifications(request)

        self.assertGreaterEqual(context["nav_notification_count"], 1)

    def test_receiving_notifications_for_approve_scope_only_include_submitted(self):
        kepala_user = User.objects.create_user(
            username="nav-kepala",
            password="TestPassword123!",
            role=User.Role.KEPALA,
        )
        self._set_scope(
            kepala_user, ModuleAccess.Module.RECEIVING, ModuleAccess.Scope.APPROVE
        )
        funding_source = FundingSource.objects.create(
            code="DAK-APPROVE", name="DAK Approve"
        )
        Receiving.objects.create(
            receiving_type=Receiving.ReceivingType.PROCUREMENT,
            receiving_date="2026-04-03",
            sumber_dana=funding_source,
            status=Receiving.Status.SUBMITTED,
            is_planned=True,
            created_by=kepala_user,
        )
        Receiving.objects.create(
            receiving_type=Receiving.ReceivingType.PROCUREMENT,
            receiving_date="2026-04-03",
            sumber_dana=funding_source,
            status=Receiving.Status.APPROVED,
            is_planned=True,
            created_by=kepala_user,
        )

        request = self.factory.get("/")
        request.user = kepala_user
        context = nav_notifications(request)

        self.assertEqual(context["nav_notification_count"], 1)

    def test_receiving_notifications_for_operate_scope_exclude_submitted(self):
        operator_user = User.objects.create_user(
            username="nav-operator",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self._set_scope(
            operator_user, ModuleAccess.Module.RECEIVING, ModuleAccess.Scope.OPERATE
        )
        funding_source = FundingSource.objects.create(
            code="DAK-OPERATE", name="DAK Operate"
        )
        Receiving.objects.create(
            receiving_type=Receiving.ReceivingType.PROCUREMENT,
            receiving_date="2026-04-03",
            sumber_dana=funding_source,
            status=Receiving.Status.SUBMITTED,
            is_planned=True,
            created_by=operator_user,
        )
        Receiving.objects.create(
            receiving_type=Receiving.ReceivingType.PROCUREMENT,
            receiving_date="2026-04-03",
            sumber_dana=funding_source,
            status=Receiving.Status.APPROVED,
            is_planned=True,
            created_by=operator_user,
        )

        request = self.factory.get("/")
        request.user = operator_user
        context = nav_notifications(request)

        self.assertEqual(context["nav_notification_count"], 1)

    def test_allocation_notifications_ignore_missing_table(self):
        operator_user = User.objects.create_user(
            username="nav-allocation-operator",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self._set_scope(
            operator_user, ModuleAccess.Module.ALLOCATION, ModuleAccess.Scope.OPERATE
        )
        request = self.factory.get("/")
        request.user = operator_user

        with patch(
            "apps.allocation.models.Allocation.objects.filter",
            side_effect=ProgrammingError('relation "allocations" does not exist'),
        ):
            context = nav_notifications(request)

        self.assertEqual(context["nav_notification_count"], 0)
        self.assertEqual(context["nav_notification_items"], [])

    def test_special_request_notifications_exclude_allocation_children(self):
        operator_user = User.objects.create_user(
            username="nav-distribution-operator",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self._set_scope(
            operator_user,
            ModuleAccess.Module.DISTRIBUTION,
            ModuleAccess.Scope.OPERATE,
        )
        self._set_scope(
            operator_user,
            ModuleAccess.Module.ALLOCATION,
            ModuleAccess.Scope.NONE,
        )
        facility = Facility.objects.create(
            code="PKM-NAV-DIST",
            name="Puskesmas NAV Distribution",
        )
        allocation = Allocation.objects.create(
            allocation_date=date(2026, 4, 1),
            created_by=operator_user,
        )
        Distribution.objects.create(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            request_date=date(2026, 4, 1),
            facility=facility,
            status=Distribution.Status.VERIFIED,
            created_by=operator_user,
        )
        Distribution.objects.create(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            request_date=date(2026, 4, 1),
            facility=facility,
            status=Distribution.Status.VERIFIED,
            allocation=allocation,
            created_by=operator_user,
        )
        request = self.factory.get("/")
        request.user = operator_user

        context = nav_notifications(request)

        special_request_notification = next(
            item
            for item in context["nav_notification_items"]
            if item["label"] == "Distribusi Permintaan Khusus"
        )
        self.assertEqual(special_request_notification["count"], 1)
        self.assertEqual(
            special_request_notification["url"],
            reverse("distribution:special_request_list"),
        )

    def test_verified_regular_receiving_does_not_show_when_only_plan_is_actionable(self):
        operator_user = User.objects.create_user(
            username="nav-operator-plan",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self._set_scope(
            operator_user, ModuleAccess.Module.RECEIVING, ModuleAccess.Scope.OPERATE
        )
        funding_source = FundingSource.objects.create(
            code="DAK-PLANONLY", name="DAK Plan Only"
        )
        Receiving.objects.create(
            receiving_type=Receiving.ReceivingType.GRANT,
            receiving_date="2026-04-03",
            sumber_dana=funding_source,
            status=Receiving.Status.VERIFIED,
            is_planned=False,
            created_by=operator_user,
        )
        Receiving.objects.create(
            receiving_type=Receiving.ReceivingType.PROCUREMENT,
            receiving_date="2026-04-03",
            sumber_dana=funding_source,
            status=Receiving.Status.APPROVED,
            is_planned=True,
            created_by=operator_user,
        )

        request = self.factory.get("/")
        request.user = operator_user
        context = nav_notifications(request)

        self.assertTrue(
            any(
                item["label"] == "Rencana Penerimaan" and item["count"] == 1
                for item in context["nav_notification_items"]
            )
        )
        self.assertFalse(
            any(item["label"] == "Penerimaan" for item in context["nav_notification_items"])
        )

    def test_admin_umum_does_not_get_puskesmas_request_notifications_when_sidebar_is_hidden(self):
        admin_umum = User.objects.create_user(
            username="nav-admin-umum-puskesmas",
            password="TestPassword123!",
            role=User.Role.ADMIN_UMUM,
        )
        self._set_scope(
            admin_umum, ModuleAccess.Module.PUSKESMAS, ModuleAccess.Scope.VIEW
        )
        facility = Facility.objects.create(
            code="PKM-NAV-AU",
            name="Puskesmas Admin Umum",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        PuskesmasRequest.objects.create(
            facility=facility,
            created_by=admin_umum,
            status=PuskesmasRequest.Status.SUBMITTED,
        )

        request = self.factory.get("/")
        request.user = admin_umum
        context = nav_notifications(request)

        self.assertFalse(
            any(item["label"] == "Permintaan Puskesmas" for item in context["nav_notification_items"])
        )

    def test_gudang_does_not_get_puskesmas_request_notifications_when_sidebar_is_hidden(self):
        gudang = User.objects.create_user(
            username="nav-gudang-puskesmas",
            password="TestPassword123!",
            role=User.Role.GUDANG,
        )
        self._set_scope(gudang, ModuleAccess.Module.PUSKESMAS, ModuleAccess.Scope.VIEW)
        facility = Facility.objects.create(
            code="PKM-NAV-GD",
            name="Puskesmas Gudang",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        PuskesmasRequest.objects.create(
            facility=facility,
            created_by=gudang,
            status=PuskesmasRequest.Status.SUBMITTED,
        )

        request = self.factory.get("/")
        request.user = gudang
        context = nav_notifications(request)

        self.assertFalse(
            any(item["label"] == "Permintaan Puskesmas" for item in context["nav_notification_items"])
        )

    def test_legacy_admin_role_keeps_puskesmas_request_notifications(self):
        admin_user = User.objects.create_superuser(
            username="nav-legacy-admin-puskesmas",
            email="nav-legacy-admin-puskesmas@example.com",
            password="TestPassword123!",
        )
        User.objects.filter(pk=admin_user.pk).update(is_superuser=False, is_staff=False)
        admin_user.refresh_from_db()
        self._set_scope(
            admin_user,
            ModuleAccess.Module.PUSKESMAS,
            ModuleAccess.Scope.MANAGE,
        )
        facility = Facility.objects.create(
            code="PKM-NAV-ADM",
            name="Puskesmas Legacy Admin",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        PuskesmasRequest.objects.create(
            facility=facility,
            created_by=admin_user,
            status=PuskesmasRequest.Status.SUBMITTED,
        )

        request = self.factory.get("/")
        request.user = admin_user
        context = nav_notifications(request)

        self.assertTrue(
            any(
                item["label"] == "Permintaan Puskesmas"
                for item in context["nav_notification_items"]
            )
        )

    def test_explicit_none_scope_hides_puskesmas_request_notifications(self):
        auditor = User.objects.create_user(
            username="nav-auditor-none-puskesmas",
            password="TestPassword123!",
            role=User.Role.AUDITOR,
        )
        self._set_scope(auditor, ModuleAccess.Module.PUSKESMAS, ModuleAccess.Scope.NONE)
        facility = Facility.objects.create(
            code="PKM-NAV-NONE",
            name="Puskesmas None",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        PuskesmasRequest.objects.create(
            facility=facility,
            created_by=auditor,
            status=PuskesmasRequest.Status.SUBMITTED,
        )

        request = self.factory.get("/")
        request.user = auditor
        context = nav_notifications(request)

        self.assertFalse(
            any(
                item["label"] == "Permintaan Puskesmas"
                for item in context["nav_notification_items"]
            )
        )

    def test_admin_user_gets_module_summary_items(self):
        admin_user = User.objects.create_superuser(
            username="nav-admin-summary",
            email="nav-admin-summary@example.com",
            password="TestPassword123!",
        )
        facility = Facility.objects.create(
            code="PKM-SUM",
            name="Puskesmas Summary",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        Distribution.objects.create(
            distribution_type=Distribution.DistributionType.LPLPO,
            request_date="2026-04-03",
            facility=facility,
            status=Distribution.Status.SUBMITTED,
            created_by=admin_user,
        )

        request = self.factory.get("/")
        request.user = admin_user
        context = nav_notifications(request)

        self.assertIn("nav_notification_items", context)
        self.assertTrue(
            any(
                item["label"] == "Distribusi dari LPLPO" and item["count"] == 1
                for item in context["nav_notification_items"]
            )
        )

    def test_kepala_has_no_lplpo_notification_for_inaccessible_submitted_documents(self):
        kepala_user = User.objects.create_user(
            username="nav-kepala-lplpo",
            password="TestPassword123!",
            role=User.Role.KEPALA,
        )
        self._set_scope(
            kepala_user, ModuleAccess.Module.LPLPO, ModuleAccess.Scope.APPROVE
        )
        facility = Facility.objects.create(
            code="PKM-NAV-LPLPO",
            name="Puskesmas LPLPO",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )
        LPLPO.objects.create(
            facility=facility,
            bulan=4,
            tahun=2026,
            status=LPLPO.Status.SUBMITTED,
            submitted_at=timezone.now(),
            created_by=kepala_user,
        )

        request = self.factory.get("/")
        request.user = kepala_user
        context = nav_notifications(request)

        self.assertFalse(
            any(
                item["label"] == "LPLPO" and item["count"] == 1
                for item in context["nav_notification_items"]
            )
        )


class SafeMediaUrlIntegrationTests(TestCase):
    """
    Integration tests for safe_media_url template filter.

    MEDIA_ROOT is overridden to an isolated temp directory so that logo
    writes do not touch the real backend/media/settings/ path.  This
    prevents PermissionError on Windows-managed workspaces where the
    production media directory may be restricted.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media_temp = TemporaryDirectory()
        cls._override = override_settings(MEDIA_ROOT=cls._media_temp.name)
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._media_temp.cleanup()
        super().tearDownClass()

    @classmethod
    def setUpTestData(cls):
        img = BytesIO()
        from PIL import Image
        Image.new("RGBA", (100, 100), (255, 0, 0, 255)).save(img, format="PNG")
        img.seek(0)
        cls.test_image = SimpleUploadedFile(
            "test_logo.png",
            img.read(),
            "image/png",
        )

    def setUp(self):
        self.settings = SystemSettings.get_settings()

    def test_logo_renders_local_url_in_template(self):
        self.settings.logo = self.test_image
        self.settings.save()

        template = Template(
            "{% load number_format %}"
            "{% if system_settings.logo %}"
            "{% with logo_url=system_settings.logo.url|safe_media_url %}"
            "{% if logo_url %}{{ logo_url }}{% else %}NO_URL{% endif %}"
            "{% endwith %}"
            "{% else %}"
            "FALLBACK"
            "{% endif %}"
        )
        rendered = template.render(Context({"system_settings": self.settings}))

        self.assertTrue(rendered.strip().startswith("/media/settings/"))

    def test_null_logo_renders_fallback_in_template(self):
        self.settings.logo = None
        self.settings.save()

        template = Template(
            "{% load number_format %}"
            "{% if system_settings.logo %}"
            "{% with logo_url=system_settings.logo.url|safe_media_url %}"
            "{% if logo_url %}{{ logo_url }}{% else %}NO_URL{% endif %}"
            "{% endwith %}"
            "{% else %}"
            "FALLBACK"
            "{% endif %}"
        )
        rendered = template.render(Context({"system_settings": self.settings}))

        self.assertEqual(rendered.strip(), "FALLBACK")

    def test_external_url_blocked_in_template(self):
        template = Template(
            "{% load number_format %}"
            '{{ "https://evil.com/malware.png"|safe_media_url }}'
        )
        rendered = template.render(Context({}))

        self.assertEqual(rendered.strip(), "")

    def test_http_url_blocked_in_template(self):
        template = Template(
            "{% load number_format %}"
            '{{ "http://evil.com/malware.png"|safe_media_url }}'
        )
        rendered = template.render(Context({}))

        self.assertEqual(rendered.strip(), "")

    def test_protocol_relative_url_blocked_in_template(self):
        template = Template(
            "{% load number_format %}"
            '{{ "//evil.com/malware.png"|safe_media_url }}'
        )
        rendered = template.render(Context({}))

        self.assertEqual(rendered.strip(), "")

    def test_javascript_scheme_blocked_in_template(self):
        template = Template(
            "{% load number_format %}"
            '{{ "javascript:alert(1)"|safe_media_url }}'
        )
        rendered = template.render(Context({}))

        self.assertEqual(rendered.strip(), "")

    def test_empty_string_blocked_in_template(self):
        template = Template(
            "{% load number_format %}"
            '{{ ""|safe_media_url }}'
        )
        rendered = template.render(Context({}))

        self.assertEqual(rendered.strip(), "")

    def test_root_relative_logo_passes_template_guard_and_renders(self):
        self.settings.logo = self.test_image
        self.settings.save()

        template = Template(
            "{% load number_format %}"
            "{% with logo_url=system_settings.logo.url|safe_media_url %}"
            "{% if logo_url %}"
            '<img src="{{ logo_url }}" alt="Logo">'
            "{% else %}"
            '<i class="bi bi-hospital"></i>'
            "{% endif %}"
            "{% endwith %}"
        )
        rendered = template.render(Context({"system_settings": self.settings}))

        self.assertIn('<img src="/media/settings/', rendered)

    def test_blocked_url_triggers_fallback_icon(self):
        self.settings.logo = self.test_image
        self.settings.save()

        template = Template(
            "{% load number_format %}"
            '{% with logo_url="https://external.com/bad.png"|safe_media_url %}'
            "{% if logo_url %}"
            '<img src="{{ logo_url }}" alt="Logo">'
            "{% else %}"
            '<i class="bi bi-hospital"></i>'
            "{% endif %}"
            "{% endwith %}"
        )
        rendered = template.render(Context({}))

        self.assertIn('<i class="bi bi-hospital"></i>', rendered)
        self.assertNotIn("<img", rendered)

