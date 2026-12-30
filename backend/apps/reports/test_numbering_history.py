"""Pagination, equivalence and query-count tests for the numbering history report."""

from datetime import date, datetime, timedelta, timezone as dt_timezone
from io import BytesIO

from django.contrib.contenttypes.models import ContentType
from django.core.cache import caches
from django.db import connection
from django.db.models import F
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from openpyxl import load_workbook

from apps.core.models import DocumentNumberIssue, DocumentNumberRule
from apps.distribution.models import Distribution
from apps.items.models import Facility
from apps.receiving.models import Receiving
from apps.reports import views as report_views
from apps.users.models import User


def legacy_numbering_history_rows(year, rule_key=""):
    """Frozen copy of the pre-pagination row building in reports_numbering_history."""
    qs = (
        DocumentNumberIssue.objects.select_related(
            "rule", "content_type", "issued_by", "voided_by"
        )
        .filter(business_date__year=year)
        .order_by("-business_date", F("issued_at").desc(nulls_last=True), "-id")
    )
    if rule_key:
        qs = qs.filter(rule__key=rule_key)
    issues = list(qs)
    targets_by_key = {}
    ids_by_content_type = {}
    for issue in issues:
        ids_by_content_type.setdefault(issue.content_type_id, []).append(issue.object_id)
    processed = set()
    for issue in issues:
        if issue.content_type_id in processed:
            continue
        processed.add(issue.content_type_id)
        model_class = issue.content_type.model_class()
        if model_class is None:
            continue
        for object_id, target in model_class.objects.in_bulk(
            ids_by_content_type[issue.content_type_id]
        ).items():
            targets_by_key[(issue.content_type_id, object_id)] = target
    rows = []
    for issue in issues:
        target = targets_by_key.get((issue.content_type_id, issue.object_id))
        is_void = issue.status == DocumentNumberIssue.Status.VOID
        actor = issue.issued_by
        actor_name = "-"
        if actor is not None:
            actor_name = actor.full_name or actor.username
        void_actor = issue.voided_by
        void_actor_name = "Pelaku tidak diketahui" if is_void else "-"
        if void_actor is not None:
            void_actor_name = void_actor.full_name or void_actor.username
        target_status = "-"
        if target is not None and hasattr(target, "get_status_display"):
            target_status = target.get_status_display()
        rows.append(
            {
                "document_number": issue.document_number,
                "rule_label": issue.rule_label_snapshot,
                "issue_status": issue.get_status_display(),
                "is_void": is_void,
                "status_badge_class": report_views._numbering_status_badge(issue.status),
                "target_status": target_status,
                "business_date": issue.business_date,
                "period_key": issue.period_key or "-",
                "sequence_value": issue.sequence_value,
                "issued_at": issue.issued_at,
                "issued_by": actor_name,
                "voided_at": issue.voided_at,
                "voided_by": void_actor_name,
                "void_reason": issue.void_reason
                or ("Alasan tidak diketahui" if is_void else "-"),
                "target_label": issue.target_label,
                "workflow_url": report_views._numbering_workflow_url(target),
            }
        )
    return rows


def without_row_number(rows):
    return [{k: v for k, v in row.items() if k != "row_number"} for row in rows]


class NumberingHistoryPaginationTests(TestCase):
    TOTAL = 120  # 3 pages of 50 (50 + 50 + 20)

    @classmethod
    def setUpTestData(cls):
        cls.rule_a = DocumentNumberRule.objects.update_or_create(
            key=DocumentNumberRule.Key.DISTRIBUTION_LPLPO,
            defaults={"label": "Distribusi LPLPO", "template": "{seq}/L/{year}",
                      "reset_period": DocumentNumberRule.ResetPeriod.YEARLY, "padding": 1},
        )[0]
        cls.rule_b = DocumentNumberRule.objects.update_or_create(
            key=DocumentNumberRule.Key.DISTRIBUTION_SPECIAL_REQUEST,
            defaults={"label": "Permintaan Khusus", "template": "{seq}/K/{year}",
                      "reset_period": DocumentNumberRule.ResetPeriod.YEARLY, "padding": 1},
        )[0]
        cls.user = User.objects.create_superuser(username="num-hist-admin", password="secret12345")
        cls.other_user = User.objects.create_user(
            username="num-hist-other", password="secret12345", full_name="Petugas Lain"
        )
        cls.facility = Facility.objects.create(code="PKM-NH", name="Puskesmas NH")
        cls.dist_ct = ContentType.objects.get_for_model(Distribution, for_concrete_model=False)
        cls.recv_ct = ContentType.objects.get_for_model(Receiving, for_concrete_model=False)

        real = [
            Distribution.objects.create(
                distribution_type=Distribution.DistributionType.LPLPO,
                request_date=date(2026, 3, 1), facility=cls.facility,
                status=Distribution.Status.DRAFT, created_by=cls.user,
            )
            for _ in range(3)
        ]
        base_issue = datetime(2026, 3, 1, 8, 0, tzinfo=dt_timezone.utc)
        issues = []
        for n in range(cls.TOTAL):
            is_void = n % 7 == 0
            use_real = n < len(real)
            issues.append(
                DocumentNumberIssue(
                    rule=cls.rule_a if n % 2 else cls.rule_b,
                    document_number=f"DOC-{n:04d}",
                    sequence_value=n + 1,
                    period_key="2026",
                    # Several issues share a business date and issue time to exercise ties.
                    business_date=date(2026, 3, 1) + timedelta(days=n // 5),
                    status=(DocumentNumberIssue.Status.VOID if is_void
                            else DocumentNumberIssue.Status.ISSUED),
                    content_type=cls.dist_ct if n % 3 else cls.recv_ct,
                    object_id=real[n].pk if use_real else 900000 + n,
                    target_label=f"Label {n}",
                    rule_label_snapshot=(cls.rule_a if n % 2 else cls.rule_b).label,
                    template_snapshot="{seq}",
                    reset_period_snapshot="YEARLY",
                    padding_snapshot=1,
                    issued_by=cls.user if n % 4 else (cls.other_user if n % 8 else None),
                    issued_at=None if n % 11 == 0 else base_issue + timedelta(hours=n // 3),
                    voided_by=cls.other_user if is_void and n % 14 else None,
                    voided_at=base_issue if is_void and n % 14 else None,
                    void_reason="Salah ketik" if is_void and n % 14 else "",
                )
            )
        # Fix content type for the real targets so workflow URLs resolve.
        for i in range(len(real)):
            issues[i].content_type = cls.dist_ct
        DocumentNumberIssue.objects.bulk_create(issues)
        # One issue in another year must stay out of the 2026 report.
        DocumentNumberIssue.objects.create(
            rule=cls.rule_a, document_number="DOC-2025", sequence_value=1,
            period_key="2025", business_date=date(2025, 6, 1), content_type=cls.dist_ct,
            object_id=999999, target_label="x", rule_label_snapshot="Distribusi LPLPO",
            template_snapshot="{seq}", reset_period_snapshot="YEARLY", padding_snapshot=1,
        )

    def setUp(self):
        caches["locmem"].clear()
        self.client.force_login(self.user)
        self.url = reverse("reports:numbering_history")

    def _get(self, **params):
        params.setdefault("year", 2026)
        response = self.client.get(self.url, params, secure=True)
        self.assertEqual(response.status_code, 200)
        return response

    def test_pages_partition_rows_in_legacy_order_with_continuous_numbers(self):
        legacy = legacy_numbering_history_rows(2026)
        self.assertEqual(len(legacy), self.TOTAL)
        collected = []
        numbers = []
        for page in (1, 2, 3):
            response = self._get(page=page)
            rows = response.context["history_rows"]
            collected.extend(without_row_number(rows))
            numbers.extend(row["row_number"] for row in rows)
            self.assertEqual(response.context["history_page"].number, page)
            self.assertEqual(response.context["history_total"], self.TOTAL)
        self.assertEqual(collected, legacy)
        self.assertEqual(numbers, list(range(1, self.TOTAL + 1)))

    def test_page_sizes_and_content_of_first_two_pages(self):
        legacy = legacy_numbering_history_rows(2026)
        first = self._get(page=1).context["history_rows"]
        second = self._get(page=2).context["history_rows"]
        third = self._get(page=3).context["history_rows"]
        self.assertEqual((len(first), len(second), len(third)), (50, 50, 20))
        self.assertEqual(without_row_number(first), legacy[:50])
        self.assertEqual(without_row_number(second), legacy[50:100])
        self.assertEqual(second[0]["row_number"], 51)
        # Ordering: business date descending.
        dates = [row["business_date"] for row in first + second + third]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_out_of_range_page_serves_last_page_and_invalid_page_serves_first(self):
        legacy = legacy_numbering_history_rows(2026)
        last = self._get(page=999)
        self.assertEqual(last.context["history_page"].number, 3)
        self.assertEqual(without_row_number(last.context["history_rows"]), legacy[100:])
        # Django's Paginator.get_page: non-integer -> first page; out of range -> last.
        for bad in ("abc", ""):
            with self.subTest(page=bad):
                response = self._get(page=bad)
                self.assertEqual(response.context["history_page"].number, 1)
                self.assertEqual(
                    without_row_number(response.context["history_rows"]), legacy[:50]
                )
        for bad in ("0", "-3"):
            with self.subTest(page=bad):
                response = self._get(page=bad)
                self.assertEqual(response.context["history_page"].number, 3)
                self.assertEqual(
                    without_row_number(response.context["history_rows"]), legacy[100:]
                )

    def test_rule_filter_matches_legacy_and_is_kept_in_pagination_links(self):
        key = DocumentNumberRule.Key.DISTRIBUTION_LPLPO
        legacy = legacy_numbering_history_rows(2026, key)
        self.assertEqual(len(legacy), self.TOTAL // 2)
        response = self._get(rule_key=key)
        self.assertEqual(without_row_number(response.context["history_rows"]), legacy[:50])
        self.assertEqual(response.context["history_total"], self.TOTAL // 2)
        self.assertContains(response, "year=2026")
        self.assertContains(response, f"rule_key={key}")
        self.assertContains(response, "page=2")
        second = self._get(rule_key=key, page=2)
        self.assertEqual(without_row_number(second.context["history_rows"]), legacy[50:])
        self.assertEqual(second.context["history_rows"][0]["row_number"], 51)

    def test_bare_page_parameter_keeps_default_filters(self):
        response = self.client.get(self.url, {"page": 1}, secure=True)
        form = response.context["form"]
        self.assertTrue(form.is_valid())
        self.assertContains(response, f'href="?year={form.cleaned_data["year"]}&amp;format=print"')

    def test_single_page_has_no_pagination_nav(self):
        response = self._get(rule_key=DocumentNumberRule.Key.DISTRIBUTION_LPLPO, year=2025)
        self.assertNotContains(response, "Paginasi riwayat penomoran")

    def test_large_history_shows_elided_page_range(self):
        DocumentNumberIssue.objects.bulk_create([
            DocumentNumberIssue(
                rule=self.rule_a,
                document_number=f"NH-PAGE-{number}",
                sequence_value=1_000 + number,
                period_key="2026",
                business_date=date(2026, 6, 1),
                content_type=self.dist_ct,
                object_id=1_000_000 + number,
                rule_label_snapshot=self.rule_a.label,
                template_snapshot=self.rule_a.template,
                reset_period_snapshot=self.rule_a.reset_period,
                padding_snapshot=self.rule_a.padding,
            )
            for number in range(540)
        ])
        response = self._get(rule_key=self.rule_a.key, page=6)
        paginator = response.context["history_page"].paginator
        self.assertEqual(paginator.num_pages, 12)
        gap = paginator.ELLIPSIS
        self.assertEqual(response.context["history_page_range"], (1, gap, 4, 5, 6, 7, 8, gap, 12))
        self.assertContains(response, f'<span class="ims-page-link">{gap}</span>', count=2, html=True)
        self.assertContains(response, '<span class="ims-page-link" aria-current="page">6</span>', html=True)

    def test_excel_export_contains_every_filtered_row(self):
        response = self.client.get(self.url, {"year": 2026, "format": "excel"}, secure=True)
        self.assertEqual(response.status_code, 200)
        sheet = load_workbook(BytesIO(response.content)).active
        numbers = [sheet.cell(row=r, column=2).value for r in range(5, sheet.max_row + 1)]
        legacy = legacy_numbering_history_rows(2026)
        self.assertEqual(numbers, [row["document_number"] for row in legacy])
        self.assertEqual(len(numbers), self.TOTAL)

    def test_print_view_lists_every_row_without_pagination(self):
        response = self._get(format="print")
        self.assertTrue(response.context["print_mode"])
        self.assertIsNone(response.context["history_page"])
        self.assertEqual(len(response.context["history_rows"]), self.TOTAL)
        self.assertEqual(
            without_row_number(response.context["history_rows"]),
            legacy_numbering_history_rows(2026),
        )
        self.assertNotContains(response, "Paginasi riwayat penomoran")

    def test_print_link_uses_applied_filters_for_all_pages(self):
        key = self.rule_a.key
        screen = self._get(rule_key=key, page=2)
        self.assertContains(screen, f'href="?year=2026&amp;rule_key={key}&amp;format=print" target="_blank"')
        self.assertNotContains(screen, 'value="print"')

        print_url = f"{self.url}?year=2026&rule_key={key}&format=print"
        printed = self.client.get(print_url, secure=True)
        self.assertEqual(printed.status_code, 200)
        self.assertEqual(
            without_row_number(printed.context["history_rows"]),
            legacy_numbering_history_rows(2026, key),
        )

    def test_empty_excel_export_falls_back_to_html(self):
        response = self.client.get(self.url, {"year": 2031, "format": "excel"}, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["history_rows"], [])
        self.assertEqual(response.context["history_total"], 0)

    def test_html_query_count_is_constant_in_row_count(self):
        self._get(page=1)  # warm content type and settings caches
        with CaptureQueriesContext(connection) as full_page:
            self._get(page=1)
        with CaptureQueriesContext(connection) as short_page:
            self._get(page=3)
        self.assertEqual(len(full_page), len(short_page))
        with CaptureQueriesContext(connection) as small_set:
            self._get(year=2025)
        # A page with one row loads the same number of ledger queries up to the
        # per-content-type target lookup, never one query per row.
        self.assertLessEqual(len(small_set), len(full_page))
        self.assertLessEqual(len(full_page) - len(small_set), 2)
