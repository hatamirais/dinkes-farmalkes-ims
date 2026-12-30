from io import BytesIO
from datetime import date, datetime
from decimal import Decimal

from apps.core.tests.ledger import unguarded_ledger
from django.contrib.auth.models import Permission
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from apps.allocation.models import Allocation
from apps.core.models import DocumentNumberIssue, DocumentNumberRule
from apps.core.numbering import issue_document_number, void_document_number
from apps.distribution.models import Distribution
from apps.items.models import Category, Facility, FundingSource, Item, Location, Supplier, Unit
from apps.procurement.models import ProcurementContract
from apps.receiving.models import Receiving, ReceivingItem
from apps.reports.exports import (
	export_numbering_history_excel,
	export_pengeluaran_excel,
	export_rekap_excel,
)
from apps.reports.forms import ALLOCATION_ORIGIN_FILTER
from apps.stock.models import OpeningBalanceImport, OpeningBalanceImportItem, Stock, Transaction
from apps.users.access import can_view_global_reports, ensure_default_module_access
from apps.users.context_processors import access_flags
from apps.users.models import ModuleAccess, User


class NumberingHistoryReportTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		for key, label, template in (
			(DocumentNumberRule.Key.DISTRIBUTION_LPLPO, "Distribusi LPLPO", "440/{seq}/SBBK.RF/{year}"),
			(DocumentNumberRule.Key.DISTRIBUTION_SPECIAL_REQUEST, "Permintaan Khusus", "440/{seq}/KD.F/{year}"),
		):
			DocumentNumberRule.objects.update_or_create(
				key=key,
				defaults={
					"label": label,
					"template": template,
					"reset_period": DocumentNumberRule.ResetPeriod.YEARLY,
					"padding": 1,
				},
			)
		cls.user = User.objects.create_superuser(
			username="reports-admin",
			password="secret12345",
		)
		cls.unit = Unit.objects.create(code="TAB", name="Tablet")
		cls.category = Category.objects.create(
			code="REPORT-CAT", name="Report Category", sort_order=1
		)
		cls.item = Item.objects.create(
			nama_barang="Paracetamol 500mg",
			satuan=cls.unit,
			kategori=cls.category,
		)
		cls.location = Location.objects.create(code="REP-LOC", name="Gudang Laporan")
		cls.funding_source = FundingSource.objects.create(code="BOK", name="BOK")
		cls.facility = Facility.objects.create(code="PKM-REP", name="Puskesmas Laporan")
		cls.stock = Stock.objects.create(
			item=cls.item,
			location=cls.location,
			batch_lot="REP-01",
			expiry_date="2027-12-31",
			quantity=10,
			reserved=0,
			unit_price=1000,
			sumber_dana=cls.funding_source,
		)

	def setUp(self):
		self.client.force_login(self.user)

	def _create_distribution(self, distribution_type, document_number=None):
		dist = Distribution.objects.create(
			distribution_type=distribution_type,
			request_date="2026-04-01",
			facility=self.facility,
			status=Distribution.Status.DRAFT,
			created_by=self.user,
			notes="Catatan ringkas",
		)
		dist.items.create(
			item=self.item,
			quantity_requested=5,
			quantity_approved=5,
			stock=self.stock,
		)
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
		dist.refresh_from_db()
		return dist

	def test_numbering_history_page_lists_lplpo_and_special_request(self):
		lplpo_dist = self._create_distribution(Distribution.DistributionType.LPLPO)
		special_dist = self._create_distribution(Distribution.DistributionType.SPECIAL_REQUEST)

		response = self.client.get(reverse('reports:numbering_history'), secure=True)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, lplpo_dist.document_number)
		self.assertContains(response, special_dist.document_number)
		self.assertContains(response, "Riwayat Penomoran")
		self.assertContains(response, "Buka")

	def test_numbering_history_page_filters_by_document_type(self):
		lplpo_dist = self._create_distribution(Distribution.DistributionType.LPLPO)
		self._create_distribution(Distribution.DistributionType.SPECIAL_REQUEST)

		response = self.client.get(
			reverse('reports:numbering_history'),
			{'rule_key': DocumentNumberRule.Key.DISTRIBUTION_LPLPO, 'year': 2026},
			secure=True,
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, lplpo_dist.document_number)
		self.assertNotContains(response, 'KD.F/2026')

	def test_numbering_history_page_shows_print_and_export_actions(self):
		self._create_distribution(Distribution.DistributionType.LPLPO)

		response = self.client.get(reverse('reports:numbering_history'), secure=True)

		self.assertContains(response, 'Cetak')
		self.assertContains(response, 'Export Excel')

	def test_numbering_history_marks_unknown_issuance_time_explicitly(self):
		distribution = self._create_distribution(Distribution.DistributionType.LPLPO)
		DocumentNumberIssue.objects.filter(object_id=distribution.pk).update(
			issued_at=None
		)

		response = self.client.get(reverse('reports:numbering_history'), secure=True)

		self.assertContains(response, 'Tidak diketahui')

	def test_numbering_history_page_shows_complete_void_audit(self):
		distribution = self._create_distribution(Distribution.DistributionType.LPLPO)
		void_document_number(
			distribution,
			actor=self.user,
			reason="Dibatalkan karena dokumen pengganti",
		)
		issue = DocumentNumberIssue.objects.get(object_id=distribution.pk)

		response = self.client.get(reverse('reports:numbering_history'), secure=True)

		self.assertContains(
			response,
			timezone.localtime(issue.voided_at).strftime('%d/%m/%Y %H:%M'),
		)
		self.assertContains(response, self.user.username)
		self.assertContains(response, 'Alasan: Dibatalkan karena dokumen pengganti')

	def test_numbering_history_page_keeps_void_reason_when_audit_is_unknown(self):
		distribution = self._create_distribution(Distribution.DistributionType.LPLPO)
		void_document_number(
			distribution,
			actor=self.user,
			reason="Migrasi tanpa metadata pembatalan",
		)
		DocumentNumberIssue.objects.filter(object_id=distribution.pk).update(
			voided_at=None,
			voided_by=None,
		)

		response = self.client.get(reverse('reports:numbering_history'), secure=True)

		self.assertContains(response, 'Alasan: Migrasi tanpa metadata pembatalan')
		self.assertContains(response, 'Waktu tidak diketahui')
		self.assertContains(response, 'Pelaku tidak diketahui')

	def test_numbering_history_excel_export_returns_workbook(self):
		self._create_distribution(Distribution.DistributionType.LPLPO)

		response = self.client.get(
			reverse('reports:numbering_history'),
			{'year': 2026, 'format': 'excel'},
			secure=True,
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(
			response['Content-Type'],
			'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
		)
		self.assertIn('Riwayat_Penomoran_2026.xlsx', response['Content-Disposition'])

	def test_numbering_history_excel_includes_void_audit_details(self):
		distribution = self._create_distribution(Distribution.DistributionType.LPLPO)
		void_document_number(
			distribution,
			actor=self.user,
			reason="Dibatalkan karena dokumen pengganti",
		)
		issue = DocumentNumberIssue.objects.get(object_id=distribution.pk)

		response = self.client.get(
			reverse('reports:numbering_history'),
			{'year': 2026, 'format': 'excel'},
			secure=True,
		)
		workbook = load_workbook(BytesIO(response.content))
		sheet = workbook.active

		self.assertEqual(sheet['H4'].value, 'Diterbitkan')
		self.assertEqual(sheet['I4'].value, 'Diterbitkan Oleh')
		self.assertEqual(sheet['J4'].value, 'Dibatalkan')
		self.assertEqual(sheet['K4'].value, 'Dibatalkan Oleh')
		self.assertEqual(sheet['L4'].value, 'Alasan Pembatalan')
		self.assertEqual(
			sheet['H5'].value,
			timezone.localtime(issue.issued_at).strftime('%d/%m/%Y %H:%M'),
		)
		self.assertEqual(sheet['I5'].value, self.user.username)
		self.assertEqual(
			sheet['J5'].value,
			timezone.localtime(issue.voided_at).strftime('%d/%m/%Y %H:%M'),
		)
		self.assertEqual(sheet['K5'].value, self.user.username)
		self.assertEqual(
			sheet['L5'].value,
			'Dibatalkan karena dokumen pengganti',
		)

	def test_numbering_history_excel_neutralizes_formula_prefixed_strings(self):
		response = export_numbering_history_excel(
			[
				{
					"document_number": "=DOC-001",
					"rule_label": "+LPLPO",
					"issue_status": "@Diterbitkan",
					"target_status": "-Draft",
					"business_date": date(2026, 4, 1),
					"sequence_value": 1,
					"issued_at": None,
					"issued_by": "@Penerbit",
					"voided_at": datetime(2026, 4, 2, 9, 30),
					"voided_by": "=Pembatal",
					"void_reason": "+Alasan",
				}
			],
			2026,
			"=Semua Dokumen",
			)

		workbook = load_workbook(BytesIO(response.content))
		sheet = workbook.active

		self.assertEqual(sheet["A2"].value, "Tahun: 2026 | Jenis Dokumen: =Semua Dokumen")
		self.assertEqual(sheet["B5"].value, "'=DOC-001")
		self.assertEqual(sheet["C5"].value, "'+LPLPO")
		self.assertEqual(sheet["D5"].value, "'@Diterbitkan")
		self.assertEqual(sheet["E5"].value, "'-Draft")
		self.assertEqual(sheet["F5"].value, "01/04/2026")
		self.assertEqual(sheet["I5"].value, "'@Penerbit")
		self.assertEqual(sheet["K5"].value, "'=Pembatal")
		self.assertEqual(sheet["L5"].value, "'+Alasan")
		self.assertEqual(sheet["A2"].data_type, "s")
		self.assertEqual(sheet["B5"].data_type, "s")


@override_settings(SECURE_SSL_REDIRECT=False, ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'])
class RekapOpeningBalanceReportTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		cls.user = User.objects.create_superuser(
			username="rekap-opening-admin",
			password="secret12345",
		)
		cls.unit = Unit.objects.create(code="RO-TAB", name="Tablet")
		cls.category = Category.objects.create(
			code="RO-CAT", name="Obat Rekap", sort_order=1
		)
		cls.item = Item.objects.create(
			kode_barang="RO-ITEM-001",
			nama_barang="Item Rekap Saldo Awal",
			satuan=cls.unit,
			kategori=cls.category,
		)
		cls.location = Location.objects.create(code="RO-LOC", name="Gudang Rekap")
		cls.funding = FundingSource.objects.create(code="RO-FUND", name="Dana Rekap")
		cls.opening_balance = OpeningBalanceImport.objects.create(
			document_number="SALDO-AWAL-2026-REKAP",
			effective_date=date(2026, 1, 1),
			created_by=cls.user,
		)
		OpeningBalanceImportItem.objects.create(
			opening_balance=cls.opening_balance,
			item=cls.item,
			location=cls.location,
			batch_lot="RO-BATCH-001",
			quantity=Decimal("10"),
			unit_price=Decimal("100"),
			sumber_dana=cls.funding,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=cls.item,
			location=cls.location,
			batch_lot="RO-BATCH-001",
			quantity=Decimal("10"),
			unit_price=Decimal("100"),
			sumber_dana=cls.funding,
			reference_type=Transaction.ReferenceType.INITIAL_IMPORT,
			reference_id=cls.opening_balance.pk,
			user=cls.user,
		)

	def setUp(self):
		self.client.force_login(self.user)

	def _category_row(self, response):
		return response.context["rekap_data"][0]["categories"][0]

	def test_rincian_applies_filters_and_sort_across_pages_and_exports(self):
		alt_location = Location.objects.create(code="RO-ALT", name="Gudang Lain")
		alt_funding = FundingSource.objects.create(code="RO-ALT", name="Dana Lain")
		alt_category = Category.objects.create(code="RO-ALT", name="Kategori Lain")
		alt_item = Item.objects.create(
			kode_barang="RO-ALT", nama_barang="Barang Lain", satuan=self.unit, kategori=alt_category,
		)
		price = Decimal("100.123456789012345")
		matching = [
			Transaction(
				transaction_type=Transaction.TransactionType.IN, reference_type=Transaction.ReferenceType.RECEIVING,
				item=self.item, location=self.location, sumber_dana=self.funding, user=self.user,
				batch_lot="FILTERED-BATCH", source_document_number=f"FILTER-DOC-{quantity:02}",
				quantity=Decimal(quantity) + Decimal("0.25"), unit_price=price,
			)
			for quantity in range(1, 30)
		]
		excluded = [
			Transaction(
				transaction_type=Transaction.TransactionType.IN, reference_type=Transaction.ReferenceType.RECEIVING,
				item=item, location=location, sumber_dana=funding, user=self.user,
				batch_lot="FILTERED-BATCH", source_document_number=number,
				quantity=Decimal("100"), unit_price=price,
			)
			for item, location, funding, number in (
				(self.item, alt_location, self.funding, "FILTER-DOC-OTHER-LOCATION"),
				(self.item, self.location, alt_funding, "FILTER-DOC-OTHER-FUNDING"),
				(alt_item, self.location, self.funding, "FILTER-DOC-OTHER-CATEGORY"),
				(self.item, self.location, self.funding, "DIFFERENT-DOCUMENT"),
			)
		]
		created = Transaction.objects.bulk_create(matching + excluded)
		unguarded_ledger().filter(pk__in=[row.pk for row in created]).update(
			created_at=timezone.make_aware(datetime(2026, 1, 15, 8))
		)
		url = reverse("reports:index")
		filters = {
			"start_date": "2026-01-01", "end_date": "2026-01-31", "q": "filter-doc",
			"location": self.location.pk, "sumber_dana": self.funding.pk, "category": self.category.pk,
			"layout": "audit", "sort": "stok_akhir_desc", "page_size": 25,
		}
		response = self.client.get(url, filters)
		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context["page_obj"].paginator.count, 29)
		self.assertEqual(len(response.context["report_data"]), 25)
		self.assertContains(response, "FILTER-DOC-29")
		self.assertNotContains(response, "FILTER-DOC-01")
		self.assertNotContains(response, "FILTER-DOC-OTHER-LOCATION")
		self.assertContains(response, "01/01/2026")
		self.assertContains(response, "RO-LOC – Gudang Rekap")
		self.assertContains(response, "RO-FUND - Dana Rekap")

		fragment = self.client.get(url, {**filters, "page": 2}, headers={
			"HX-Request": "true", "HX-Target": "section#rincian-results",
		})
		self.assertTemplateUsed(fragment, "reports/_rincian_results.html")
		self.assertTemplateNotUsed(fragment, "base_tailwind.html")
		self.assertEqual(
			[row["source_document_number"] for row in fragment.context["report_data"]],
			[f"FILTER-DOC-{quantity:02}" for quantity in range(4, 0, -1)],
		)
		self.assertContains(fragment, "26–29 dari 29 baris")
		self.assertIn("HX-Target", fragment["Vary"])

		print_view = self.client.get(url, {**filters, "page": 2, "format": "print"})
		self.assertEqual(len(print_view.context["report_data"]), 29)
		self.assertContains(print_view, "FILTER-DOC-29")
		self.assertContains(print_view, "FILTER-DOC-01")
		self.assertContains(print_view, "Kepala Instalasi Farmasi")
		self.assertContains(print_view, "Dicetak oleh")
		self.assertContains(print_view, f'<div class="report-sign-name">{self.user.username}</div>', html=True)

		for export_format, header_row in (("excel", 4), ("excel-analysis", 1)):
			with self.subTest(format=export_format):
				export = self.client.get(url, {**filters, "page": 2, "format": export_format})
				workbook = load_workbook(BytesIO(export.content))
				self.addCleanup(workbook.close)
				sheet = workbook.active
				headings = [cell.value for cell in sheet[header_row]]
				document_col = headings.index("Dokumen Sumber")
				price_col = headings.index("Harga Satuan")
				closing_col = headings.index("Stok Akhir")
				exported = [row for row in sheet.iter_rows(min_row=header_row + 1, values_only=True) if row[document_col]]
				self.assertEqual(
					[row[document_col] for row in exported],
					[f"FILTER-DOC-{quantity:02}" for quantity in range(29, 0, -1)],
				)
				self.assertEqual(exported[0][price_col], str(price))
				self.assertEqual(exported[0][closing_col], 29.25)
				criteria = dict(workbook["Kriteria Laporan"].iter_rows(min_row=2, values_only=True))
				self.assertEqual(criteria["Jumlah Baris"], 29)
				self.assertEqual(criteria["Lokasi"], str(self.location))

	def test_rekap_links_to_audit_details_for_the_same_period_and_category(self):
		period = {"start_date": "2026-01-01", "end_date": "2026-01-31"}
		rekap = self.client.get(reverse("reports:rekap"), period)
		group = rekap.context["rekap_data"][0]
		category_url = group["categories"][0]["detail_url"]
		self.assertContains(rekap, 'class="ims-report-detail-link"')
		detail = self.client.get(category_url)
		self.assertEqual(detail.context["applied_query"], {
			**period, "category": self.category.pk, "sumber_dana": str(self.funding.pk),
			"layout": "audit", "sort": "kategori", "page_size": 50,
		})
		self.assertContains(detail, "Dokumen Sumber")
		self.assertNotContains(detail, "Transfer Masuk")
		self.assertEqual(detail.context["report_data"][0]["ending_stock"], Decimal("10"))

	def test_rincian_print_identifies_kepala_as_the_printing_user(self):
		kepala = User.objects.create_user(
			username="rincian-print-kepala", role=User.Role.KEPALA,
			full_name="Kepala Uji Rincian", nip="12345",
		)
		self.client.force_login(kepala)

		response = self.client.get(reverse("reports:index"), {"format": "print"})

		self.assertContains(response, "Dicetak oleh")
		self.assertContains(response, '<div class="report-sign-name">Kepala Uji Rincian</div>', html=True, count=1)
		self.assertContains(response, "<div>NIP. 12345</div>", html=True, count=1)
		self.assertContains(response, '<div class="report-sign-name">[Nama Kepala Instalasi]</div>', html=True)

	def test_rincian_rejects_invalid_filters_before_downloading(self):
		url = reverse("reports:index")
		for query, field in (({"sumber_dana": "invalid"}, "sumber_dana"),
							 ({"start_date": "0999-01-01", "end_date": "2026-01-01"}, "start_date")):
			with self.subTest(query=query):
				response = self.client.get(url, {**query, "format": "excel-analysis"})
				self.assertNotIn("Content-Disposition", response)
				self.assertIn(field, response.context["form"].errors)

	def test_rekap_unknown_funding_drilldown_keeps_legacy_ledger_rows(self):
		layer = {
			"item": self.item, "location": self.location, "sumber_dana": None,
			"batch_lot": "RO-UNKNOWN", "source_document_number": "RO-UNKNOWN-SOURCE",
			"quantity": Decimal("2"), "unit_price": Decimal("100"),
		}
		movement = Transaction.objects.create(
			**layer, transaction_type=Transaction.TransactionType.IN,
			reference_type=Transaction.ReferenceType.RECEIVING, user=self.user,
		)
		unguarded_ledger().filter(pk=movement.pk).update(
			created_at=timezone.make_aware(datetime(2026, 1, 15, 8))
		)
		rekap = self.client.get(reverse("reports:rekap"), {
			"start_date": "2026-01-01", "end_date": "2026-01-31",
		})
		unknown = next(group for group in rekap.context["rekap_data"] if group["sd_id"] is None)
		response = self.client.get(unknown["detail_url"])
		self.assertEqual(response.context["applied_query"]["sumber_dana"], "unknown")
		rows = response.context["report_data"]
		self.assertEqual(len(rows), 1)
		self.assertEqual(rows[0]["source_document_number"], "RO-UNKNOWN-SOURCE")
		self.assertIsNone(rows[0]["expiry_date"])

	def test_allocation_delivery_reconciles_both_reports_and_excel(self):
		delivery = Transaction.objects.create(
			transaction_type=Transaction.TransactionType.OUT,
			reference_type=Transaction.ReferenceType.ALLOCATION,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-001",
			quantity=Decimal("2.50"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			user=self.user,
		)
		unguarded_ledger().filter(pk=delivery.pk).update(
			created_at=timezone.make_aware(datetime(2026, 1, 31, 23, 59))
		)
		period = {"start_date": "2026-01-01", "end_date": "2026-01-31"}
		next_period = {"start_date": "2026-02-01", "end_date": "2026-02-28"}
		for route, get_row, fields, expected, export_cells in (
			(
				"reports:index",
				lambda response: response.context["report_data"][0],
				("initial_stock", "distributed", "ending_stock"),
				(Decimal("10"), Decimal("2.50"), Decimal("7.50")),
				{"M6": 2.5, "P6": 7.5},
			),
			(
				"reports:rekap",
				self._category_row,
				("saldo_awal", "nilai_distribusi", "saldo_akhir"),
				(Decimal("1000"), Decimal("250"), Decimal("750")),
				{"E6": "250", "G6": "750"},
			),
		):
			with self.subTest(route=route):
				url = reverse(route)
				row = get_row(self.client.get(url, period))
				self.assertEqual(tuple(row[field] for field in fields), expected)
				next_row = get_row(self.client.get(url, next_period))
				self.assertEqual(next_row[fields[0]], expected[-1])
				self.assertEqual(next_row[fields[1]], 0)
				response = self.client.get(url, {**period, "format": "excel"})
				workbook = load_workbook(BytesIO(response.content))
				self.addCleanup(workbook.close)
				self.assertEqual(
					{cell: workbook.active[cell].value for cell in export_cells},
					export_cells,
				)

	def test_same_names_do_not_merge_stock_layers_or_funding_subtotals(self):
		same_name_item = Item.objects.create(
			kode_barang="RO-ITEM-002",
			nama_barang=self.item.nama_barang,
			satuan=self.unit,
			kategori=self.category,
		)
		same_name_funding = FundingSource.objects.create(
			code="RO-FUND-2", name=self.funding.name
		)
		for item, funding, quantity in (
			(self.item, self.funding, 2),
			(same_name_item, self.funding, 3),
			(self.item, same_name_funding, 5),
		):
			receipt = Transaction.objects.create(
				transaction_type=Transaction.TransactionType.IN,
				reference_type=Transaction.ReferenceType.RECEIVING,
				item=item,
				location=self.location,
				batch_lot="RO-BATCH-SAME-NAMES",
				source_document_number="RO-SOURCE-SAME-NAMES",
				quantity=quantity,
				unit_price=Decimal("100"),
				sumber_dana=funding,
				user=self.user,
			)
			unguarded_ledger().filter(pk=receipt.pk).update(
				created_at=timezone.make_aware(datetime(2026, 1, 15, 8))
			)
		period = {"start_date": "2026-01-01", "end_date": "2026-01-31"}
		with self.subTest(report="Rincian"):
			response = self.client.get(reverse("reports:index"), period)
			rows = [
				row["received"] for row in response.context["report_data"]
				if row["batch_lot"] == "RO-BATCH-SAME-NAMES"
			]
			self.assertCountEqual(rows, [Decimal("2"), Decimal("3"), Decimal("5")])
		with self.subTest(report="Rekap"):
			response = self.client.get(reverse("reports:rekap"), period)
			self.assertCountEqual(
				[(group["sd_id"], group["subtotal_nilai_terima"])
				 for group in response.context["rekap_data"]],
				[(self.funding.pk, Decimal("500")), (same_name_funding.pk, Decimal("500"))],
			)

	def test_rekap_classifies_effective_opening_import_as_saldo_awal(self):
		response = self.client.get(
			reverse("reports:rekap"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = self._category_row(response)
		self.assertEqual(row["saldo_awal"], Decimal("1000"))
		self.assertEqual(row["nilai_terima"], Decimal("0"))
		self.assertEqual(row["saldo_akhir"], Decimal("1000"))

	def test_rekap_includes_funding_beyond_first_hundred_selections(self):
		sources = FundingSource.objects.bulk_create([
			FundingSource(code=f"RO-FUND-{index:03}", name=f"Dana Rekap {index:03}")
			for index in range(1, 101)
		])
		selected_ids = [source.pk for source in sources] + [self.funding.pk]
		response = self.client.get(reverse("reports:rekap"), {
			"start_date": "2026-01-01",
			"end_date": "2026-01-31",
			"sumber_dana": ["invalid", *selected_ids],
		})

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context["selected_sd_ids"], selected_ids)
		self.assertEqual(response.context["grand_totals"]["saldo_akhir"], Decimal("1000"))

	def test_rekap_preserves_precise_values_and_displays_two_decimals(self):
		precise_total = Decimal("99999999999891234567891.008765432109")
		OpeningBalanceImportItem.objects.filter(
			opening_balance=self.opening_balance,
			item=self.item,
		).update(
			quantity=Decimal("9999999999.99"),
			unit_price=Decimal("9999999999999.1234567891"),
		)
		unguarded_ledger().filter(
			reference_type=Transaction.ReferenceType.INITIAL_IMPORT,
			reference_id=self.opening_balance.pk,
			item=self.item,
		).update(
			quantity=Decimal("9999999999.99"),
			unit_price=Decimal("9999999999999.1234567891"),
		)

		response = self.client.get(
			reverse("reports:rekap"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = self._category_row(response)
		group = response.context["rekap_data"][0]
		self.assertEqual(row["saldo_awal"], precise_total)
		self.assertEqual(row["saldo_akhir"], precise_total)
		self.assertEqual(group["subtotal_saldo_awal"], precise_total)
		self.assertEqual(group["subtotal_saldo_akhir"], precise_total)
		self.assertEqual(response.context["grand_totals"]["saldo_awal"], precise_total)
		self.assertEqual(response.context["grand_totals"]["saldo_akhir"], precise_total)
		self.assertContains(
			response,
			"Rp 99.999.999.999.891.234.567.891,01",
		)
		self.assertNotContains(
			response,
			"Rp 99.999.999.999.891.234.567.891,008765432109",
		)

	def test_rekap_negates_large_precise_outbound_values_without_rounding(self):
		precise_total = Decimal("99999999999891234567891.008765432109")
		expected_saldo_akhir = Decimal("-99999999999891234566891.008765432109")
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.OUT,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-OUT",
			quantity=Decimal("9999999999.99"),
			unit_price=Decimal("9999999999999.1234567891"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.DISTRIBUTION,
			reference_id=999,
			user=self.user,
		)

		response = self.client.get(
			reverse("reports:rekap"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = self._category_row(response)
		group = response.context["rekap_data"][0]
		self.assertEqual(row["nilai_distribusi"], precise_total)
		self.assertEqual(row["saldo_awal"], Decimal("1000"))
		self.assertEqual(row["saldo_akhir"], expected_saldo_akhir)
		self.assertEqual(group["subtotal_saldo_akhir"], expected_saldo_akhir)
		self.assertEqual(
			response.context["grand_totals"]["saldo_akhir"],
			expected_saldo_akhir,
		)

	def test_rekap_keeps_legacy_unlinked_initial_import_as_saldo_awal(self):
		legacy_tx = Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LEGACY",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.INITIAL_IMPORT,
			reference_id=999999,
			user=self.user,
		)
		unguarded_ledger().filter(pk=legacy_tx.pk).update(
			created_at=timezone.make_aware(datetime(2026, 1, 1, 8, 0))
		)

		response = self.client.get(
			reverse("reports:rekap"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = self._category_row(response)
		self.assertEqual(row["saldo_awal"], Decimal("1700"))
		self.assertEqual(row["nilai_terima"], Decimal("0"))
		self.assertEqual(row["saldo_akhir"], Decimal("1700"))

	def test_rekap_keeps_legacy_initial_import_when_reference_id_collides_with_future_header(self):
		future_header = OpeningBalanceImport.objects.create(
			document_number="SALDO-AWAL-2027-FUTURE",
			effective_date=date(2027, 1, 1),
			created_by=self.user,
		)
		legacy_tx = Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LEGACY-COLLIDE",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.INITIAL_IMPORT,
			reference_id=future_header.pk,
			user=self.user,
		)
		unguarded_ledger().filter(pk=legacy_tx.pk).update(
			created_at=timezone.make_aware(datetime(2026, 1, 1, 8, 0))
		)

		response = self.client.get(
			reverse("reports:rekap"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = self._category_row(response)
		self.assertEqual(row["saldo_awal"], Decimal("1700"))
		self.assertEqual(row["nilai_terima"], Decimal("0"))
		self.assertEqual(row["saldo_akhir"], Decimal("1700"))

	def test_rekap_keeps_in_period_legacy_initial_import_as_received(self):
		legacy_tx = Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LEGACY-IN-PERIOD",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.INITIAL_IMPORT,
			reference_id=999998,
			user=self.user,
		)
		unguarded_ledger().filter(pk=legacy_tx.pk).update(
			created_at=timezone.make_aware(datetime(2026, 1, 15, 8, 0))
		)

		response = self.client.get(
			reverse("reports:rekap"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = self._category_row(response)
		self.assertEqual(row["saldo_awal"], Decimal("1000"))
		self.assertEqual(row["nilai_terima"], Decimal("700"))
		self.assertEqual(row["saldo_akhir"], Decimal("1700"))

	def test_detailed_report_keeps_in_period_legacy_initial_import_as_received(self):
		legacy_tx = Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LEGACY-DETAIL",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.INITIAL_IMPORT,
			reference_id=999997,
			user=self.user,
		)
		unguarded_ledger().filter(pk=legacy_tx.pk).update(
			created_at=timezone.make_aware(datetime(2026, 1, 15, 8, 0))
		)

		response = self.client.get(
			reverse("reports:index"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = next(
			row for row in response.context["report_data"]
			if row["batch_lot"] == "RO-BATCH-LEGACY-DETAIL"
		)
		self.assertEqual(row["initial_stock"], Decimal("0"))
		self.assertEqual(row["received"], Decimal("7"))
		self.assertEqual(row["ending_stock"], Decimal("7"))

	def test_rekap_classifies_in_period_linked_opening_import_as_received(self):
		in_period_opening = OpeningBalanceImport.objects.create(
			document_number="SALDO-AWAL-2026-IN-PERIOD",
			effective_date=date(2026, 1, 15),
			created_by=self.user,
		)
		OpeningBalanceImportItem.objects.create(
			opening_balance=in_period_opening,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LINKED-IN-PERIOD",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LINKED-IN-PERIOD",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.INITIAL_IMPORT,
			reference_id=in_period_opening.pk,
			user=self.user,
		)

		response = self.client.get(
			reverse("reports:rekap"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = self._category_row(response)
		self.assertEqual(row["saldo_awal"], Decimal("1000"))
		self.assertEqual(row["nilai_terima"], Decimal("700"))
		self.assertEqual(row["saldo_akhir"], Decimal("1700"))

	def test_detailed_report_classifies_in_period_linked_opening_import_as_received(self):
		in_period_opening = OpeningBalanceImport.objects.create(
			document_number="SALDO-AWAL-2026-IN-PERIOD-DETAIL",
			effective_date=date(2026, 1, 15),
			created_by=self.user,
		)
		OpeningBalanceImportItem.objects.create(
			opening_balance=in_period_opening,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LINKED-IN-PERIOD-DETAIL",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LINKED-IN-PERIOD-DETAIL",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.INITIAL_IMPORT,
			reference_id=in_period_opening.pk,
			user=self.user,
		)

		response = self.client.get(
			reverse("reports:index"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = next(
			row for row in response.context["report_data"]
			if row["batch_lot"] == "RO-BATCH-LINKED-IN-PERIOD-DETAIL"
		)
		self.assertEqual(row["initial_stock"], Decimal("0"))
		self.assertEqual(row["received"], Decimal("7"))
		self.assertEqual(row["ending_stock"], Decimal("7"))

	def test_detailed_report_separates_same_batch_price_by_source_document(self):
		Stock.objects.create(
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-SOURCE-SPLIT",
			source_document_number="SALDO-AWAL-SOURCE-A",
			expiry_date=date(2030, 1, 1),
			quantity=Decimal("5"),
			reserved=Decimal("0"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
		)
		Stock.objects.create(
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-SOURCE-SPLIT",
			source_document_number="SALDO-AWAL-SOURCE-B",
			expiry_date=date(2031, 1, 1),
			quantity=Decimal("7"),
			reserved=Decimal("0"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-SOURCE-SPLIT",
			source_document_number="SALDO-AWAL-SOURCE-A",
			quantity=Decimal("5"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=11,
			user=self.user,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-SOURCE-SPLIT",
			source_document_number="SALDO-AWAL-SOURCE-B",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=12,
			user=self.user,
		)

		response = self.client.get(
			reverse("reports:index"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		rows = sorted(
			(
				row["source_document_number"],
				row["expiry_date"],
				row["received"],
			)
			for row in response.context["report_data"]
			if row["batch_lot"] == "RO-BATCH-SOURCE-SPLIT"
		)
		self.assertEqual(
			rows,
			[
				("SALDO-AWAL-SOURCE-A", date(2030, 1, 1), Decimal("5")),
				("SALDO-AWAL-SOURCE-B", date(2031, 1, 1), Decimal("7")),
			],
		)
		self.assertContains(response, "SALDO-AWAL-SOURCE-A")
		self.assertContains(response, "SALDO-AWAL-SOURCE-B")
		self.assertContains(response, "Identitas Persediaan")
		self.assertContains(response, "Batch RO-BATCH-SOURCE-SPLIT", count=2)
		self.assertContains(response, '<time datetime="2030-01-01">01/01/2030</time>', html=True)
		self.assertContains(response, '<time datetime="2031-01-01">01/01/2031</time>', html=True)

		export_response = self.client.get(
			reverse("reports:index"),
			{
				"start_date": "2026-01-01",
				"end_date": "2026-12-31",
				"format": "excel",
			},
		)
		self.assertEqual(export_response.status_code, 200)
		workbook = load_workbook(BytesIO(export_response.content))
		sheet = workbook.active
		self.assertEqual(sheet["D4"].value, "Lokasi")
		self.assertEqual(sheet["F4"].value, "Dokumen Sumber")
		source_values = {
			sheet.cell(row=row_idx, column=6).value
			for row_idx in range(5, sheet.max_row + 1)
		}
		self.assertIn("SALDO-AWAL-SOURCE-A", source_values)
		self.assertIn("SALDO-AWAL-SOURCE-B", source_values)

	def test_detailed_report_displays_whole_quantities_and_two_decimal_unit_prices(self):
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-EXACT-PRICE",
			source_document_number="RCV-EXACT-PRICE-A",
			quantity=Decimal("40000"),
			unit_price=Decimal("1000.1234567890"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=21,
			user=self.user,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-EXACT-PRICE",
			source_document_number="RCV-EXACT-PRICE-B",
			quantity=Decimal("7.50"),
			unit_price=Decimal("1000.1240000000"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=22,
			user=self.user,
		)

		url = reverse("reports:index")
		period = {"start_date": "2026-01-01", "end_date": "2026-12-31", "layout": "lengkap"}
		response = self.client.get(url, period)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, '<th scope="col" class="ims-rincian-cell-item">Nama Barang</th>', html=True)
		self.assertContains(response, '<th scope="col" class="ims-rincian-cell-quantity ims-rincian-closing">Stok Akhir</th>', html=True)
		self.assertContains(response, '<td class="ims-rincian-cell-quantity">40.000</td>', html=True)
		self.assertContains(response, '<td class="ims-rincian-cell-quantity ims-rincian-closing">8</td>', html=True)
		self.assertNotContains(response, "40.000,00")
		self.assertContains(response, "1.000,12")
		self.assertNotContains(response, "1.000,123456789")
		self.assertNotContains(response, "1.000,124")

		export_response = self.client.get(url, {**period, "format": "excel"})
		workbook = load_workbook(BytesIO(export_response.content))
		self.addCleanup(workbook.close)
		exported_row = next(
			row for row in workbook.active.iter_rows(min_row=5)
			if row[5].value == "RCV-EXACT-PRICE-B"
		)
		self.assertEqual(exported_row[8].value, "1000.124")
		self.assertEqual(exported_row[10].value, 7.5)
		self.assertEqual([cell.number_format for cell in exported_row[9:]], ["#,##0"] * 7)

	def test_detailed_report_nets_receiving_reversal_rows(self):
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-RCV-CORR",
			source_document_number="RCV-CORR-001",
			quantity=Decimal("10"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=41,
			user=self.user,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.OUT,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-RCV-CORR",
			source_document_number="RCV-CORR-001",
			quantity=Decimal("3"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=41,
			user=self.user,
		)

		response = self.client.get(
			reverse("reports:index"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = next(
			row
			for row in response.context["report_data"]
			if row["batch_lot"] == "RO-BATCH-RCV-CORR"
		)
		self.assertEqual(row["received"], Decimal("7"))
		self.assertEqual(row["ending_stock"], Decimal("7"))

	def test_detailed_report_separates_same_source_batch_by_location_expiry(self):
		other_location = Location.objects.create(
			code="RO-LOC-OTHER",
			name="Gudang Pembantu",
		)
		Stock.objects.create(
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LOCATION-SPLIT",
			source_document_number="RCV-LOCATION-SPLIT",
			expiry_date=date(2030, 1, 1),
			quantity=Decimal("5"),
			reserved=Decimal("0"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
		)
		Stock.objects.create(
			item=self.item,
			location=other_location,
			batch_lot="RO-BATCH-LOCATION-SPLIT",
			source_document_number="RCV-LOCATION-SPLIT",
			expiry_date=date(2031, 1, 1),
			quantity=Decimal("7"),
			reserved=Decimal("0"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-LOCATION-SPLIT",
			source_document_number="RCV-LOCATION-SPLIT",
			quantity=Decimal("5"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=21,
			user=self.user,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=other_location,
			batch_lot="RO-BATCH-LOCATION-SPLIT",
			source_document_number="RCV-LOCATION-SPLIT",
			quantity=Decimal("7"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=22,
			user=self.user,
		)

		response = self.client.get(
			reverse("reports:index"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		rows = sorted(
			(
				row["location_label"],
				row["expiry_date"],
				row["received"],
			)
			for row in response.context["report_data"]
			if row["batch_lot"] == "RO-BATCH-LOCATION-SPLIT"
		)
		self.assertEqual(
			rows,
			[
				("RO-LOC - Gudang Rekap", date(2030, 1, 1), Decimal("5")),
				("RO-LOC-OTHER - Gudang Pembantu", date(2031, 1, 1), Decimal("7")),
			],
		)
		self.assertContains(response, "RO-LOC-OTHER - Gudang Pembantu")

	def test_detailed_report_groups_locations_by_unique_location_id(self):
		same_name_location = Location.objects.create(
			code="RO-LOC-DUP",
			name=self.location.name,
		)
		for location, quantity in (
			(self.location, Decimal("5")),
			(same_name_location, Decimal("7")),
		):
			Stock.objects.create(
				item=self.item,
				location=location,
				batch_lot="RO-BATCH-DUP-LOCATION",
				source_document_number="RCV-DUP-LOCATION",
				expiry_date=date(2030, 1, 1),
				quantity=quantity,
				reserved=Decimal("0"),
				unit_price=Decimal("100"),
				sumber_dana=self.funding,
			)
			Transaction.objects.create(
				transaction_type=Transaction.TransactionType.IN,
				item=self.item,
				location=location,
				batch_lot="RO-BATCH-DUP-LOCATION",
				source_document_number="RCV-DUP-LOCATION",
				quantity=quantity,
				unit_price=Decimal("100"),
				sumber_dana=self.funding,
				reference_type=Transaction.ReferenceType.RECEIVING,
				reference_id=30 + location.pk,
				user=self.user,
			)

		response = self.client.get(
			reverse("reports:index"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		rows = sorted(
			(row["location_label"], row["received"])
			for row in response.context["report_data"]
			if row["batch_lot"] == "RO-BATCH-DUP-LOCATION"
		)
		self.assertEqual(
			rows,
			[
				("RO-LOC - Gudang Rekap", Decimal("5")),
				("RO-LOC-DUP - Gudang Rekap", Decimal("7")),
			],
		)
		self.assertContains(response, "RO-LOC-DUP - Gudang Rekap")

	def test_detailed_report_applies_in_period_transfers_by_location(self):
		destination = Location.objects.create(
			code="RO-LOC-TRANSFER",
			name="Gudang Transfer",
		)
		Stock.objects.create(
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-TRANSFER",
			source_document_number="RCV-TRANSFER-SOURCE",
			expiry_date=date(2030, 1, 1),
			quantity=Decimal("6"),
			reserved=Decimal("0"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
		)
		Stock.objects.create(
			item=self.item,
			location=destination,
			batch_lot="RO-BATCH-TRANSFER",
			source_document_number="RCV-TRANSFER-SOURCE",
			expiry_date=date(2030, 1, 1),
			quantity=Decimal("4"),
			reserved=Decimal("0"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-TRANSFER",
			source_document_number="RCV-TRANSFER-SOURCE",
			quantity=Decimal("10"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=31,
			user=self.user,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.OUT,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-TRANSFER",
			source_document_number="RCV-TRANSFER-SOURCE",
			quantity=Decimal("4"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.TRANSFER,
			reference_id=32,
			user=self.user,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=destination,
			batch_lot="RO-BATCH-TRANSFER",
			source_document_number="RCV-TRANSFER-SOURCE",
			quantity=Decimal("4"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.TRANSFER,
			reference_id=32,
			user=self.user,
		)

		response = self.client.get(
			reverse("reports:index"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		rows = {
			row["location_label"]: row
			for row in response.context["report_data"]
			if row["batch_lot"] == "RO-BATCH-TRANSFER"
		}
		self.assertEqual(rows["RO-LOC - Gudang Rekap"]["received"], Decimal("10"))
		self.assertEqual(rows["RO-LOC - Gudang Rekap"]["transfer_out"], Decimal("4"))
		self.assertEqual(rows["RO-LOC - Gudang Rekap"]["ending_stock"], Decimal("6"))
		self.assertEqual(rows["RO-LOC-TRANSFER - Gudang Transfer"]["transfer_in"], Decimal("4"))
		self.assertEqual(rows["RO-LOC-TRANSFER - Gudang Transfer"]["ending_stock"], Decimal("4"))
		self.assertContains(response, '<th scope="col" class="ims-rincian-cell-quantity">Transfer Masuk</th>', html=True)
		self.assertContains(response, '<th scope="col" class="ims-rincian-cell-quantity">Transfer Keluar</th>', html=True)

	def test_rekap_next_year_carries_prior_year_ending_balance_without_reimport(self):
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-002",
			quantity=Decimal("5"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=1,
			user=self.user,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.OUT,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-001",
			quantity=Decimal("3"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.DISTRIBUTION,
			reference_id=1,
			user=self.user,
		)

		response = self.client.get(
			reverse("reports:rekap"),
			{"start_date": "2027-01-01", "end_date": "2027-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = self._category_row(response)
		self.assertEqual(row["saldo_awal"], Decimal("1200"))
		self.assertEqual(row["nilai_terima"], Decimal("0"))
		self.assertEqual(row["saldo_akhir"], Decimal("1200"))

	def test_rekap_nets_receiving_reversal_values(self):
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.IN,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-RCV-CORR",
			source_document_number="RCV-CORR-REKAP-001",
			quantity=Decimal("10"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=42,
			user=self.user,
		)
		Transaction.objects.create(
			transaction_type=Transaction.TransactionType.OUT,
			item=self.item,
			location=self.location,
			batch_lot="RO-BATCH-RCV-CORR",
			source_document_number="RCV-CORR-REKAP-001",
			quantity=Decimal("3"),
			unit_price=Decimal("100"),
			sumber_dana=self.funding,
			reference_type=Transaction.ReferenceType.RECEIVING,
			reference_id=42,
			user=self.user,
		)

		response = self.client.get(
			reverse("reports:rekap"),
			{"start_date": "2026-01-01", "end_date": "2026-12-31"},
		)

		self.assertEqual(response.status_code, 200)
		row = self._category_row(response)
		self.assertEqual(row["saldo_awal"], Decimal("1000"))
		self.assertEqual(row["nilai_terima"], Decimal("700"))
		self.assertEqual(row["saldo_akhir"], Decimal("1700"))


class PengeluaranReportTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		cls.user = User.objects.create_superuser(
			username="pengeluaran-admin",
			password="secret12345",
		)
		cls.unit = Unit.objects.create(code="BOT", name="Botol")
		cls.category = Category.objects.create(
			code="OUT-CAT", name="Outbound Category", sort_order=1
		)
		cls.item = Item.objects.create(
			nama_barang="Amoxicillin Syrup",
			satuan=cls.unit,
			kategori=cls.category,
		)
		cls.location = Location.objects.create(code="OUT-LOC", name="Gudang Pengeluaran")
		cls.funding_source = FundingSource.objects.create(code="DAU", name="DAU")
		cls.facility = Facility.objects.create(code="PKM-OUT", name="Puskesmas Pengeluaran")
		cls.other_facility = Facility.objects.create(code="PKM-ALT", name="Puskesmas Alternatif")
		cls.stock = Stock.objects.create(
			item=cls.item,
			location=cls.location,
			batch_lot="OUT-01",
			expiry_date="2027-10-31",
			quantity=50,
			reserved=0,
			unit_price=2500,
			sumber_dana=cls.funding_source,
		)

	def setUp(self):
		self.client.force_login(self.user)

	def _create_distribution(self, distribution_type, facility=None, document_number=None):
		allocation = None
		if distribution_type == ALLOCATION_ORIGIN_FILTER:
			allocation = Allocation.objects.create(
				document_number=f"ALLOC-PARENT-{document_number}",
				title="Alokasi laporan",
				allocation_date="2026-04-15",
				status=Allocation.Status.APPROVED,
				created_by=self.user,
			)
			distribution_type = Distribution.DistributionType.SPECIAL_REQUEST
		dist = Distribution.objects.create(
			distribution_type=distribution_type,
			document_number=document_number,
			request_date="2026-04-15",
			facility=facility or self.facility,
			status=Distribution.Status.DISTRIBUTED,
			created_by=self.user,
			allocation=allocation,
			notes="Pengeluaran terverifikasi",
		)
		dist.items.create(
			item=self.item,
			quantity_requested=7,
			quantity_approved=5,
			stock=self.stock,
		)
		return dist

	def test_pengeluaran_report_filters_by_distribution_type(self):
		allocation_dist = self._create_distribution(
			ALLOCATION_ORIGIN_FILTER,
			document_number="ALLOC-REP-001",
		)
		self._create_distribution(
			Distribution.DistributionType.LPLPO,
			document_number="LPLPO-REP-001",
		)

		response = self.client.get(
			reverse('reports:pengeluaran'),
			{
				'start_date': '2026-04-01',
				'end_date': '2026-04-30',
				'distribution_type': ALLOCATION_ORIGIN_FILTER,
			},
			secure=True,
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, allocation_dist.document_number)
		self.assertNotContains(response, 'LPLPO-REP-001')

	def test_pengeluaran_report_combined_view_remains_available(self):
		allocation_dist = self._create_distribution(
			ALLOCATION_ORIGIN_FILTER,
			document_number="ALLOC-REP-ALL",
		)
		lplpo_dist = self._create_distribution(
			Distribution.DistributionType.LPLPO,
			document_number="LPLPO-REP-ALL",
		)
		lplpo_dist.distributed_date = date(2026, 5, 1)
		lplpo_dist.save(update_fields=["distributed_date"])

		response = self.client.get(
			reverse('reports:pengeluaran'),
			{
				'start_date': '2026-04-01',
				'end_date': '2026-04-30',
			},
			secure=True,
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, allocation_dist.document_number)
		self.assertContains(response, lplpo_dist.document_number)
		self.assertEqual(
			{row["report_date"] for row in response.context["report_data"]}, {date(2026, 4, 15)},
		)
		self.assertContains(response, 'Semua Distribusi')
		self.assertContains(response, 'Permintaan Khusus')
		self.assertContains(response, 'Alokasi')
		self.assertContains(response, 'LPLPO')

	def test_pengeluaran_report_combines_facility_and_distribution_type_filters(self):
		matching_dist = self._create_distribution(
			Distribution.DistributionType.SPECIAL_REQUEST,
			facility=self.facility,
			document_number="SPEC-REP-001",
		)
		self._create_distribution(
			Distribution.DistributionType.SPECIAL_REQUEST,
			facility=self.other_facility,
			document_number="SPEC-REP-ALT",
		)
		allocation_child = self._create_distribution(
			ALLOCATION_ORIGIN_FILTER,
			facility=self.facility,
			document_number="ALLOC-REP-FAC",
		)

		response = self.client.get(
			reverse('reports:pengeluaran'),
			{
				'start_date': '2026-04-01',
				'end_date': '2026-04-30',
				'facility': self.facility.pk,
				'distribution_type': Distribution.DistributionType.SPECIAL_REQUEST,
			},
			secure=True,
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, matching_dist.document_number)
		self.assertNotContains(response, 'SPEC-REP-ALT')
		self.assertContains(response, allocation_child.document_number)

	def test_pengeluaran_report_invalid_distribution_type_keeps_report_empty(self):
		self._create_distribution(
			ALLOCATION_ORIGIN_FILTER,
			document_number="ALLOC-REP-INVALID",
		)

		response = self.client.get(
			reverse('reports:pengeluaran'),
			{
				'start_date': '2026-04-01',
				'end_date': '2026-04-30',
				'distribution_type': 'NOT_A_REAL_TYPE',
			},
			secure=True,
		)

		self.assertEqual(response.status_code, 200)
		self.assertFalse(response.context['form'].is_valid())
		self.assertEqual(response.context['report_data'], [])
		self.assertNotContains(response, 'ALLOC-REP-INVALID')

	def test_pengeluaran_report_excel_export_uses_active_tab_label(self):
		self._create_distribution(
			ALLOCATION_ORIGIN_FILTER,
			document_number="ALLOC-REP-EXPORT",
		)

		response = self.client.get(
			reverse('reports:pengeluaran'),
			{
				'start_date': '2026-04-01',
				'end_date': '2026-04-30',
				'distribution_type': ALLOCATION_ORIGIN_FILTER,
				'format': 'excel',
			},
			secure=True,
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(
			response['Content-Type'],
			'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
		)
		self.assertIn(
			'Laporan_Pengeluaran_Asal_Alokasi_2026-04-01_2026-04-30.xlsx',
			response['Content-Disposition'],
		)

	def test_pengeluaran_report_tabs_include_distribution_type_query(self):
		response = self.client.get(
			reverse('reports:pengeluaran'),
			{
				'start_date': '2026-04-01',
				'end_date': '2026-04-30',
			},
			secure=True,
		)

		self.assertEqual(response.status_code, 200)
		tabs = response.context['tabs']
		self.assertTrue(any(tab['value'] == '' for tab in tabs))
		self.assertTrue(any(tab['value'] == ALLOCATION_ORIGIN_FILTER for tab in tabs))

		allocation_tab = next(
			tab for tab in tabs if tab['value'] == ALLOCATION_ORIGIN_FILTER
		)
		self.assertIn('distribution_type=ALLOCATION', allocation_tab['url'])
		self.assertIn('start_date=2026-04-01', allocation_tab['url'])
		self.assertIn('end_date=2026-04-30', allocation_tab['url'])

	def test_pengeluaran_excel_neutralizes_formula_prefixed_text_and_keeps_numeric_cells(self):
		response = export_pengeluaran_excel(
			[
				{
					"document_number": "=DOC-OUT-1",
					"facility_name": "+Puskesmas Formula",
					"nama_barang": "@Amoxicillin",
					"satuan": "-Botol",
					"batch_lot": "=BATCH-01",
					"expiry_date": None,
					"sumber_dana": "=DAU",
					"unit_price": Decimal("9999999999999.123456789123456"),
					"quantity": Decimal("1.01"),
					"total_price": Decimal("10099999999999.11469135701469056"),
				}
			],
			"2026-04-01",
			"2026-04-30",
			facility_name="=Semua Fasilitas",
			distribution_type_label="+Semua Distribusi",
		)

		workbook = load_workbook(BytesIO(response.content))
		sheet = workbook.active

		self.assertEqual(
			sheet["A2"].value,
			"Periode: 2026-04-01 s/d 2026-04-30 | Fasilitas: =Semua Fasilitas | Jenis Distribusi: +Semua Distribusi",
		)
		self.assertEqual(sheet["B5"].value, "'=DOC-OUT-1")
		self.assertEqual(sheet["C5"].value, "'+Puskesmas Formula")
		self.assertEqual(sheet["D5"].value, "'@Amoxicillin")
		self.assertEqual(sheet["E5"].value, "'-Botol")
		self.assertEqual(sheet["F5"].value, "'=BATCH-01")
		self.assertEqual(sheet["H5"].value, "'=DAU")
		self.assertEqual(sheet["A2"].data_type, "s")
		self.assertEqual(sheet["I5"].value, "9999999999999.123456789123456")
		self.assertEqual(sheet["J5"].value, 1.01)
		self.assertEqual(sheet["K5"].value, "10099999999999.11469135701469056")
		self.assertEqual(sheet["I5"].data_type, "s")
		self.assertEqual(sheet["J5"].data_type, "n")
		self.assertEqual(sheet["K5"].data_type, "s")
		self.assertEqual(sheet["K6"].value, "10099999999999.11469135701469056")

	def test_rekap_excel_preserves_negative_decimal_text_without_escape_prefix(self):
		response = export_rekap_excel(
			[
				{
					"sd_name": "DAU",
					"subtotal_saldo_awal": Decimal("-1.23"),
					"subtotal_nilai_terima": Decimal("0"),
					"subtotal_nilai_distribusi": Decimal("0"),
					"subtotal_nilai_ed": Decimal("0"),
					"subtotal_saldo_akhir": Decimal("-1.23"),
					"categories": [
						{
							"kategori": "Obat",
							"saldo_awal": Decimal("-1.23"),
							"nilai_terima": Decimal("0"),
							"nilai_distribusi": Decimal("0"),
							"nilai_ed": Decimal("0"),
							"saldo_akhir": Decimal("-1.23"),
						}
					],
				}
			],
			{
				"saldo_awal": Decimal("-1.23"),
				"nilai_terima": Decimal("0"),
				"nilai_distribusi": Decimal("0"),
				"nilai_ed": Decimal("0"),
				"saldo_akhir": Decimal("-1.23"),
			},
			"2026-04-01",
			"2026-04-30",
		)

		workbook = load_workbook(BytesIO(response.content))
		sheet = workbook.active

		self.assertEqual(sheet["C5"].value, "-1.23")
		self.assertEqual(sheet["C6"].value, "-1.23")
		self.assertEqual(sheet["C7"].value, "-1.23")
		self.assertEqual(sheet["G7"].value, "-1.23")
		self.assertEqual(sheet["C5"].data_type, "s")


class ProcurementReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(
            username="proc-report-admin",
            password="secret12345",
        )
        cls.unit = Unit.objects.create(code="PRT", name="Pcs")
        cls.category = Category.objects.create(code="PRC", name="Procurement Category", sort_order=3)
        cls.item = Item.objects.create(
            kode_barang="REP-PROC-001",
            nama_barang="Vitamin C 500mg",
            satuan=cls.unit,
            kategori=cls.category,
        )
        cls.location = Location.objects.create(code="REP-PROC-LOC", name="Gudang Pengadaan")
        cls.funding = FundingSource.objects.create(code="APBD", name="APBD")
        cls.supplier = Supplier.objects.create(code="REP-SUP", name="PT Report Supplier")
        cls.contract = ProcurementContract.objects.create(
            document_number="SPJ-2026-00077",
            contract_date="2026-07-01",
            supplier=cls.supplier,
            sumber_dana=cls.funding,
            status=ProcurementContract.Status.APPROVED,
            created_by=cls.user,
            approved_by=cls.user,
        )
        cls.receiving = Receiving.objects.create(
            document_number="RCV-2026-00999",
            receiving_type=Receiving.ReceivingType.PROCUREMENT,
            receiving_date="2026-07-10",
            supplier=cls.supplier,
            sumber_dana=cls.funding,
            status=Receiving.Status.VERIFIED,
            is_planned=False,
            contract=cls.contract,
            created_by=cls.user,
            verified_by=cls.user,
        )
        ReceivingItem.objects.create(
            receiving=cls.receiving,
            item=cls.item,
            quantity=5,
            batch_lot="REP-BATCH-001",
            expiry_date="2030-01-01",
            unit_price=1200,
            location=cls.location,
            received_by=cls.user,
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_procurement_report_shows_contract_reference(self):
        response = self.client.get(
            reverse("reports:pengadaan"),
            {"start_date": "2026-07-01", "end_date": "2026-07-31"},
            secure=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "SPJ-2026-00077")
        self.assertEqual(response.context["report_data"][0]["contract_document_number"], "SPJ-2026-00077")

    def test_procurement_report_excel_includes_spj_column(self):
        response = self.client.get(
            reverse("reports:pengadaan"),
            {"start_date": "2026-07-01", "end_date": "2026-07-31", "format": "excel"},
            secure=True,
        )

        workbook = load_workbook(BytesIO(response.content))
        sheet = workbook.active
        self.assertEqual(sheet["C4"].value, "No. SPJ")
        self.assertEqual(sheet["C5"].value, "SPJ-2026-00077")

    def test_procurement_report_excel_calculates_large_totals_with_widened_precision(self):
        ReceivingItem.objects.filter(receiving=self.receiving, item=self.item).update(
            quantity=Decimal("9999999999.99"),
            unit_price=Decimal("9999999999999.1234567891"),
        )

        response = self.client.get(
            reverse("reports:pengadaan"),
            {"start_date": "2026-07-01", "end_date": "2026-07-31", "format": "excel"},
            secure=True,
        )

        workbook = load_workbook(BytesIO(response.content))
        sheet = workbook.active

        self.assertEqual(sheet["I5"].value, "9999999999999.1234567891")
        self.assertEqual(sheet["K5"].value, "99999999999891234567891.008765432109")
        self.assertEqual(sheet["K6"].value, "99999999999891234567891.008765432109")

    def test_procurement_report_html_displays_two_decimal_prices_and_values(self):
        ReceivingItem.objects.filter(receiving=self.receiving, item=self.item).update(
            quantity=Decimal("9999999999.99"),
            unit_price=Decimal("9999999999999.1234567891"),
        )

        response = self.client.get(
            reverse("reports:pengadaan"),
            {"start_date": "2026-07-01", "end_date": "2026-07-31"},
            secure=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Rp 9.999.999.999.999,12")
        self.assertContains(
            response,
            "Rp 99.999.999.999.891.234.567.891,01",
        )
        self.assertNotContains(
            response,
            "Rp 9.999.999.999.999,1234567891",
        )

    def test_procurement_report_excludes_cancelled_receiving(self):
        self.receiving.status = Receiving.Status.CANCELLED
        self.receiving.save(update_fields=["status", "updated_at"])

        response = self.client.get(
            reverse("reports:pengadaan"),
            {"start_date": "2026-07-01", "end_date": "2026-07-31"},
            secure=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["report_data"], [])
        self.assertNotContains(response, self.receiving.document_number)


class ProcurementReceivingReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        DocumentNumberRule.objects.get_or_create(
            key=DocumentNumberRule.Key.RECEIVING,
            defaults={
                "label": "Penerimaan",
                "template": "RCV-{year}-{seq}",
                "reset_period": DocumentNumberRule.ResetPeriod.YEARLY,
                "padding": 5,
            },
        )
        cls.user = User.objects.create_superuser(
            username="report-proc-admin",
            password="secret12345",
        )
        cls.unit = Unit.objects.create(code="PRT", name="Pcs")
        cls.category = Category.objects.create(
            code="PROC-REP",
            name="Procurement Report",
            sort_order=2,
        )
        cls.item = Item.objects.create(
            kode_barang="PROC-REP-001",
            nama_barang="Rapid Test",
            satuan=cls.unit,
            kategori=cls.category,
            minimum_stock=0,
        )
        cls.location = Location.objects.create(code="PROC-REP-LOC", name="Gudang Report")
        cls.funding_source = FundingSource.objects.create(code="PROC-REP-FS", name="Procurement FS")
        cls.supplier = Supplier.objects.create(code="PROC-REP-SUP", name="Supplier Report")

    def setUp(self):
        self.client.force_login(self.user)

    def test_pengadaan_report_includes_contract_reference(self):
        from apps.procurement.models import ProcurementContract, ProcurementContractLine
        from apps.procurement.services import approve_contract
        from apps.receiving.models import Receiving, ReceivingOrderItem

        contract = ProcurementContract.objects.create(
            document_number="",
            contract_date=date(2026, 6, 28),
            supplier=self.supplier,
            sumber_dana=self.funding_source,
            notes="Kontrak report",
            created_by=self.user,
            status=ProcurementContract.Status.SUBMITTED,
            submitted_by=self.user,
            submitted_at=timezone.now(),
        )
        line = ProcurementContractLine.objects.create(
            contract=contract,
            item=self.item,
            original_quantity=Decimal("8"),
            original_unit_price=Decimal("11000"),
        )
        approve_contract(contract, self.user)
        receiving = Receiving.objects.get(contract=contract)
        order_item = ReceivingOrderItem.objects.get(receiving=receiving, contract_line=line)
        receiving.receiving_date = date(2026, 6, 28)
        receiving.save(update_fields=["receiving_date", "updated_at"])

        response = self.client.post(
            reverse("receiving:receiving_plan_receive", args=[receiving.pk]),
            {
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-order_item": str(order_item.pk),
                "items-0-quantity": "8",
                "items-0-batch_lot": "PROC-REPORT-BATCH",
                "items-0-expiry_date": "2031-12-31",
                "items-0-unit_price": "11000",
                "items-0-location": str(self.location.pk),
            },
            secure=True,
        )
        self.assertEqual(response.status_code, 302)
        receipt = ReceivingItem.objects.get(receiving=receiving)
        receipt.received_at = timezone.make_aware(datetime(2026, 7, 10, 9, 0, 0))
        receipt.save(update_fields=["received_at"])

        page = self.client.get(
            reverse("reports:pengadaan"),
            {"start_date": "2026-07-01", "end_date": "2026-07-31"},
            secure=True,
        )

        self.assertEqual(page.status_code, 200)
        self.assertContains(page, contract.document_number)
        self.assertContains(page, receiving.document_number)
        self.assertContains(page, "NO. SPJ")
        self.assertEqual(page.context["report_data"][0]["receiving_date"], date(2026, 7, 10))

    def test_pengadaan_report_includes_partial_procurement_receipts(self):
        from apps.receiving.models import Receiving

        contract = ProcurementContract.objects.create(
            document_number="SPJ-2026-00123",
            contract_date=date(2026, 7, 1),
            supplier=self.supplier,
            sumber_dana=self.funding_source,
            notes="Kontrak partial report",
            created_by=self.user,
            status=ProcurementContract.Status.APPROVED,
            approved_by=self.user,
            approved_at=timezone.now(),
        )
        receiving = Receiving.objects.create(
            document_number="RCV-2026-00123",
            receiving_type=Receiving.ReceivingType.PROCUREMENT,
            receiving_date=date(2026, 7, 1),
            supplier=self.supplier,
            sumber_dana=self.funding_source,
            status=Receiving.Status.PARTIAL,
            is_planned=True,
            contract=contract,
            created_by=self.user,
            approved_by=self.user,
            approved_at=timezone.now(),
        )
        ReceivingItem.objects.create(
            receiving=receiving,
            item=self.item,
            quantity=Decimal("4"),
            batch_lot="PROC-PARTIAL-BATCH",
            expiry_date=date(2031, 12, 31),
            unit_price=Decimal("12000"),
            location=self.location,
            received_by=self.user,
            received_at=timezone.make_aware(datetime(2026, 7, 11, 10, 0, 0)),
        )

        page = self.client.get(
            reverse("reports:pengadaan"),
            {"start_date": "2026-07-01", "end_date": "2026-07-31"},
            secure=True,
        )

        self.assertEqual(page.status_code, 200)
        self.assertContains(page, contract.document_number)
        self.assertContains(page, receiving.document_number)
        self.assertTrue(
            any(
                row["contract_document_number"] == contract.document_number
                and row["receiving_date"] == date(2026, 7, 11)
                and row["quantity"] == Decimal("4")
                for row in page.context["report_data"]
            )
        )


class ReportModuleScopeGateTests(TestCase):
    """Reports need the Django permission and the REPORTS module scope."""

    REPORT_URL_NAMES = (
        "reports:index",
        "reports:numbering_history",
        "reports:rekap",
        "reports:penerimaan_hibah",
        "reports:pengadaan",
        "reports:kadaluarsa",
        "reports:pengeluaran",
        "distribution:distribution_report",
        "distribution:distribution_report_special_request",
        "distribution:distribution_report_allocation",
        "distribution:distribution_report_lplpo",
    )

    def _make_user(self, username, role, *, reports_scope=None, with_permission=False):
        user = User.objects.create_user(
            username=username, password="secret12345", role=role
        )
        ensure_default_module_access(user, overwrite=True)
        if reports_scope is not None:
            ModuleAccess.objects.update_or_create(
                user=user,
                module=ModuleAccess.Module.REPORTS,
                defaults={"scope": reports_scope},
            )
        if with_permission:
            user.user_permissions.add(
                Permission.objects.get(
                    content_type__app_label="reports", codename="view_reports"
                )
            )
        return user

    def _statuses(self, user):
        self.client.force_login(user)
        return {
            name: self.client.get(reverse(name)).status_code
            for name in self.REPORT_URL_NAMES
        }

    def test_roles_with_default_reports_scope_still_see_reports(self):
        for role in (
            User.Role.KEPALA,
            User.Role.ADMIN_UMUM,
            User.Role.GUDANG,
            User.Role.AUDITOR,
        ):
            with self.subTest(role=role):
                user = self._make_user(f"reports_{role.lower()}", role)
                for name, status in self._statuses(user).items():
                    self.assertEqual(status, 200, f"{role} {name}")

    def test_superuser_still_sees_reports(self):
        user = User.objects.create_superuser(
            username="reports_root", password="secret12345"
        )
        for name, status in self._statuses(user).items():
            self.assertEqual(status, 200, name)

    def test_django_permission_without_reports_scope_is_denied(self):
        for role in (User.Role.GUDANG, User.Role.AUDITOR, User.Role.PUSKESMAS):
            with self.subTest(role=role):
                user = self._make_user(
                    f"reports_noscope_{role.lower()}",
                    role,
                    reports_scope=ModuleAccess.Scope.NONE,
                    with_permission=True,
                )
                for name, status in self._statuses(user).items():
                    self.assertEqual(status, 403, f"{role} {name}")

    def test_reports_scope_without_django_permission_is_denied(self):
        user = self._make_user(
            "reports_scope_only",
            User.Role.PUSKESMAS,
            reports_scope=ModuleAccess.Scope.NONE,
        )
        for name, status in self._statuses(user).items():
            self.assertEqual(status, 403, name)

    def test_puskesmas_role_default_has_no_global_report_access(self):
        user = self._make_user("reports_pkm_default", User.Role.PUSKESMAS)
        for name, status in self._statuses(user).items():
            self.assertEqual(status, 403, name)

    def test_report_link_flags_match_report_view_access(self):
        users = [
            self._make_user("flag_gudang_default", User.Role.GUDANG),
            self._make_user("flag_auditor_default", User.Role.AUDITOR),
            self._make_user(
                "flag_gudang_noscope",
                User.Role.GUDANG,
                reports_scope=ModuleAccess.Scope.NONE,
                with_permission=True,
            ),
            self._make_user(
                "flag_auditor_noscope",
                User.Role.AUDITOR,
                reports_scope=ModuleAccess.Scope.NONE,
            ),
            self._make_user("flag_pkm_default", User.Role.PUSKESMAS),
            self._make_user(
                "flag_pkm_scope_and_perm",
                User.Role.PUSKESMAS,
                reports_scope=ModuleAccess.Scope.VIEW,
                with_permission=True,
            ),
            User.objects.create_superuser(username="flag_root", password="secret12345"),
        ]
        for user in users:
            with self.subTest(user=user.username):
                user = User.objects.get(pk=user.pk)
                self.client.force_login(user)
                can_open = self.client.get(reverse("reports:index")).status_code == 200
                request = RequestFactory().get("/")
                request.user = user
                self.assertEqual(can_view_global_reports(user), can_open)
                self.assertEqual(access_flags(request)["can_view_reports"], can_open)
