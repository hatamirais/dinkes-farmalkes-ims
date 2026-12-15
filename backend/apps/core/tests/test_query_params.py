"""Tests for the shared query-parameter helpers and endpoint hardening."""

from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from apps.core.query_params import (
    clean_search_term,
    parse_id_param,
    parse_int_param,
    parse_month_param,
    parse_year_param,
)
from apps.items.models import Category, Facility, FundingSource, Item, Location, Unit
from apps.users.models import User


class ParseIntParamTests(SimpleTestCase):
    def test_accepts_ascii_digits(self):
        self.assertEqual(parse_int_param("42"), 42)
        self.assertEqual(parse_int_param(" 7 "), 7)
        self.assertEqual(parse_int_param("-3"), -3)
        self.assertEqual(parse_int_param(5), 5)

    def test_rejects_invalid_values(self):
        for value in (
            None,
            "",
            "abc",
            "1.5",
            "1e3",
            "+1",
            "1 2",
            "\x00",
            "1\x00",
            "²",
            "١٢",  # Arabic-Indic digits
            "９",  # fullwidth digit
            "9" * 40,
            True,
            [],
        ):
            with self.subTest(value=value):
                self.assertIsNone(parse_int_param(value))

    def test_bounds(self):
        self.assertIsNone(parse_int_param("0", min_value=1))
        self.assertEqual(parse_int_param("1", min_value=1), 1)
        self.assertIsNone(parse_int_param("13", max_value=12))

    def test_id_month_year_helpers(self):
        self.assertIsNone(parse_id_param("0"))
        self.assertEqual(parse_id_param("9"), 9)
        self.assertIsNone(parse_month_param("13"))
        self.assertEqual(parse_month_param("12"), 12)
        self.assertIsNone(parse_year_param("0"))
        self.assertIsNone(parse_year_param("999"))
        self.assertIsNone(parse_year_param("99999"))
        self.assertEqual(parse_year_param("1000"), 1000)
        self.assertEqual(parse_year_param("9999"), 9999)


class CleanSearchTermTests(SimpleTestCase):
    def test_strips_and_normalizes(self):
        self.assertEqual(clean_search_term("  abc  "), "abc")
        self.assertEqual(clean_search_term("é"), "é")

    def test_nul_byte_is_dropped(self):
        self.assertEqual(clean_search_term("ab\x00cd"), "")

    def test_none_and_non_string(self):
        self.assertEqual(clean_search_term(None), "")
        self.assertEqual(clean_search_term(5), "")

    def test_length_is_capped(self):
        self.assertEqual(clean_search_term("a" * 500, 10), "a" * 10)
        self.assertEqual(len(clean_search_term("a" * 500)), 255)


class ReportFormYearRangeTests(TestCase):
    def test_report_filter_forms_reject_years_outside_range(self):
        from apps.expired.forms import ExpiredAuditReportFilterForm
        from apps.reports.forms import (
            InventoryReportFilterForm,
            PengeluaranReportFilterForm,
            RincianReportFilterForm,
        )

        for form_class in (
            InventoryReportFilterForm,
            PengeluaranReportFilterForm,
            RincianReportFilterForm,
            ExpiredAuditReportFilterForm,
        ):
            for start in ("0001-01-01", "0999-12-31"):
                with self.subTest(form=form_class.__name__, start=start):
                    data = {"start_date": start, "end_date": "2026-01-31"}
                    if form_class is ExpiredAuditReportFilterForm:
                        data["date_field"] = "disposed_at"
                    form = form_class(data)
                    self.assertFalse(form.is_valid())
                    self.assertIn("start_date", form.errors)

    def test_report_filter_form_accepts_boundary_year(self):
        from apps.reports.forms import InventoryReportFilterForm

        # Each boundary year is checked with its own short range, because a
        # single 1000..9999 range exceeds the report range cap.
        for start, end in (
            ("1000-01-01", "1000-12-31"),
            ("9999-01-01", "9999-12-31"),
        ):
            with self.subTest(start=start, end=end):
                form = InventoryReportFilterForm(
                    {"start_date": start, "end_date": end}
                )
                self.assertTrue(form.is_valid(), form.errors)


class TemplatePaginationQueryTests(SimpleTestCase):
    def test_pagination_links_urlencode_search_terms(self):
        import re
        from pathlib import Path

        from django.conf import settings

        templates_dir = Path(settings.BASE_DIR) / "templates"
        offenders = []
        for path in templates_dir.rglob("*.html"):
            for href in re.findall(r'href="\?[^"]*"', path.read_text(encoding="utf-8")):
                if re.search(r"\{\{\s*(search|q|selected_\w+)\s*\}\}", href):
                    offenders.append(f"{path.relative_to(templates_dir)}: {href[:80]}")
        self.assertEqual(offenders, [])


BAD_VALUES = ("abc", "%00", "²", "٣", "0", "99999", "9" * 40, "-1")


@override_settings(SECURE_SSL_REDIRECT=False)
class InvalidQueryParameterEndpointTests(TestCase):
    """Hostile GET values must never produce HTTP 500."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username="qp-admin",
            email="qp-admin@example.com",
            password="TestPassword123!",
        )
        cls.unit = Unit.objects.create(code="TAB", name="Tablet")
        cls.category = Category.objects.create(code="CAT", name="Category")
        cls.item = Item.objects.create(
            kode_barang="QP-1",
            nama_barang="Query Item",
            satuan=cls.unit,
            kategori=cls.category,
        )
        cls.location = Location.objects.create(code="LOC", name="Location")
        cls.funding = FundingSource.objects.create(code="APBD", name="APBD")
        cls.facility = Facility.objects.create(
            code="PKM-QP",
            name="Puskesmas QP",
            facility_type=Facility.FacilityType.PUSKESMAS,
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def _assert_not_server_error(self, url, params):
        response = self.client.get(url, params)
        self.assertLess(
            response.status_code,
            500,
            f"{url} with {params!r} returned {response.status_code}",
        )
        return response

    def _sweep(self, url, param_names):
        for name in param_names:
            for bad in BAD_VALUES:
                with self.subTest(url=url, param=name, value=bad):
                    self._assert_not_server_error(url, {name: bad.replace("%00", "\x00")})

    def test_stock_card_detail_and_print(self):
        for name in ("stock_card_detail", "stock_card_print"):
            url = reverse(f"stock:{name}", kwargs={"item_id": self.item.pk})
            self._sweep(url, ("location", "sumber_dana", "date_from", "date_to"))

    def test_stock_card_selected_ids_are_valid_when_numeric(self):
        url = reverse("stock:stock_card_detail", kwargs={"item_id": self.item.pk})
        response = self.client.get(
            url, {"location": str(self.location.pk), "sumber_dana": str(self.funding.pk)}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected_location"], str(self.location.pk))

    def test_stock_card_invalid_filter_is_ignored(self):
        url = reverse("stock:stock_card_detail", kwargs={"item_id": self.item.pk})
        response = self.client.get(url, {"location": "abc", "sumber_dana": "\x00"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected_location"], "")
        self.assertEqual(response.context["selected_sumber_dana"], "")

    def test_stock_views_text_filters(self):
        for name in ("transaction_list", "transfer_list"):
            self._sweep(reverse(f"stock:{name}"), ("q", "type", "status"))
        self._sweep(reverse("stock:api_location_stock_search"), ("q", "location"))
        self._sweep(reverse("stock:api_item_search"), ("q",))

    def test_item_list_filters(self):
        self._sweep(
            reverse("items:item_list"),
            ("q", "kategori", "program", "essential", "therapeutic_class", "per_page"),
        )

    def test_lplpo_list_filters(self):
        self._sweep(
            reverse("lplpo:lplpo_list"),
            ("q", "status", "submitted_month", "submitted_year"),
        )

    def test_lplpo_prefill_rejects_invalid_values_with_400(self):
        url = reverse("lplpo:api_prefill_penerimaan")
        for params in (
            {"facility": "abc", "bulan": "1", "tahun": "2026"},
            {"facility": "\x00", "bulan": "1", "tahun": "2026"},
            {"facility": str(self.facility.pk), "bulan": "²", "tahun": "2026"},
            {"facility": str(self.facility.pk), "bulan": "1", "tahun": "0"},
            {"facility": str(self.facility.pk), "bulan": "1", "tahun": "99999"},
            {"facility": str(self.facility.pk), "bulan": "\x00", "tahun": "2026"},
        ):
            with self.subTest(params=params):
                self.assertEqual(self.client.get(url, params).status_code, 400)

    def test_puskesmas_list_filters(self):
        self._sweep(reverse("puskesmas:consumption_list"), ("year", "month", "q"))
        self._sweep(reverse("puskesmas:request_list"), ("q", "status"))
        self._sweep(reverse("puskesmas:receiving_list"), ("q",))
        self._sweep(reverse("puskesmas:subunit_list"), ("q", "subunit_type"))

    def test_puskesmas_consumption_invalid_year_is_ignored(self):
        response = self.client.get(
            reverse("puskesmas:consumption_list"), {"year": "99999", "month": "13"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected_year"], "")
        self.assertEqual(response.context["selected_month"], "")

    def test_reports_rekap_sumber_dana(self):
        url = reverse("reports:rekap")
        for bad in ("²", "abc", "\x00", "9" * 40):
            with self.subTest(value=bad):
                self._assert_not_server_error(
                    url,
                    {"start_date": "2026-01-01", "end_date": "2026-01-31", "sumber_dana": bad},
                )

    def test_reports_year_range(self):
        for name in ("rekap", "penerimaan_hibah", "pengadaan", "kadaluarsa", "pengeluaran"):
            url = reverse(f"reports:{name}")
            for start in ("0001-01-01", "0999-12-31", "abc", "\x00"):
                with self.subTest(report=name, start=start):
                    self._assert_not_server_error(
                        url, {"start_date": start, "end_date": "2026-01-31"}
                    )
        url = reverse("reports:numbering_history")
        for year in ("0", "99999", "²", "\x00"):
            with self.subTest(report="numbering_history", year=year):
                self._assert_not_server_error(url, {"year": year})

    def test_rincian_report(self):
        url = reverse("reports:index")
        for name in ("q", "location", "sumber_dana", "category", "layout", "sort", "page_size", "page"):
            for bad in BAD_VALUES:
                with self.subTest(param=name, value=bad):
                    self._assert_not_server_error(
                        url,
                        {
                            "start_date": "2026-01-01",
                            "end_date": "2026-01-31",
                            name: bad.replace("%00", "\x00"),
                        },
                    )

    def test_expired_views(self):
        self._sweep(reverse("expired:expired_alerts"), ("q", "location", "level", "pending", "page"))
        self._sweep(reverse("expired:expired_list"), ("q", "status"))
        self._sweep(reverse("expired:expired_create"), ("stocks",))
        self._sweep(
            reverse("expired:expired_audit_report"),
            ("start_date", "end_date", "location", "item", "funding_source", "date_field"),
        )

    def test_other_list_filters(self):
        self._sweep(reverse("recall:recall_list"), ("q", "status"))
        self._sweep(reverse("distribution:distribution_list"), ("q", "status", "type"))
        self._sweep(reverse("receiving:receiving_list"), ("q", "type"))
        self._sweep(reverse("procurement:contract_list"), ("q", "status"))
        self._sweep(reverse("allocation:allocation_list"), ("q", "status"))
        self._sweep(reverse("stock_opname:opname_list"), ("q", "status", "period"))
        self._sweep(reverse("users:user_list"), ("q", "jabatan", "role", "active", "sort", "order"))

    def test_user_bulk_action_rejects_non_integer_ids(self):
        url = reverse("users:user_bulk_action")
        target = User.objects.create_user(username="bulk-target", password="TestPassword123!")
        for bad in ("abc", "\x00", "²", "9" * 40):
            with self.subTest(value=bad):
                response = self.client.post(
                    url, {"action": "deactivate", "selected_users": [str(target.pk), bad]}
                )
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.url, reverse("users:user_list"))
        target.refresh_from_db()
        self.assertTrue(target.is_active)
