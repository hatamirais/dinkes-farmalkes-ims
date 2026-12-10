import csv
import io
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier

from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connections
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from apps.core.models import DocumentNumberIssue, DocumentNumberRule, StockImportBatch
from apps.core.stock_csv_import import confirm_stock_import
from apps.core.tests.mixins import SecureClientDefaultsMixin
from apps.distribution.csv_import import HEADERS as DISTRIBUTION_HEADERS
from apps.distribution.csv_import import post_distribution_csv, prepare_distribution_csv
from apps.distribution.models import Distribution
from apps.items.models import Category, Facility, FundingSource, Item, Location, Unit
from apps.receiving.csv_import import APP_RECEIVING_CSV_HEADERS
from apps.receiving.models import Receiving
from apps.stock.models import Stock, Transaction
from apps.users.models import AuthorityDelegation, AuthorityExercise, ModuleAccess, User


RECEIVING_COLUMNS_ID = (
    "grup_impor", "tipe_penerimaan", "tanggal_penerimaan", "kode_pemasok",
    "kode_sumber_dana", "kode_lokasi", "kode_barang", "jumlah", "nomor_batch",
    "tanggal_kedaluwarsa", "harga_satuan", "nomor_dokumen_asli",
)
DISTRIBUTION_COLUMNS_ID = (
    "grup_impor", "nomor_dokumen_asli", "tipe_distribusi", "kode_fasilitas",
    "tanggal_permintaan", "tanggal_distribusi", "kode_barang",
    "nomor_batch", "kode_sumber_dana", "nomor_dokumen_sumber", "jumlah_diminta",
    "jumlah_disetujui",
)


class StockCSVImportFixture:
    @classmethod
    def setUpTestData(cls):
        for key, template in (
            (DocumentNumberRule.Key.RECEIVING, "RCV-{year}-{seq}"),
            (DocumentNumberRule.Key.DISTRIBUTION_LPLPO, "LPLPO-{year}-{seq}"),
            (DocumentNumberRule.Key.DISTRIBUTION_SPECIAL_REQUEST, "PK-{year}-{seq}"),
        ):
            DocumentNumberRule.objects.get_or_create(
                key=key, defaults={
                    "label": key.label, "template": template,
                    "reset_period": DocumentNumberRule.ResetPeriod.YEARLY, "padding": 5,
                },
            )
        cls.kepala = User.objects.create_user(username="csv-kepala", role=User.Role.KEPALA)
        cls.admin = User.objects.create_superuser(username="csv-admin")
        cls.other_kepala = User.objects.create_user(username="csv-other", role=User.Role.KEPALA)
        cls.gudang = User.objects.create_user(username="csv-gudang", role=User.Role.GUDANG)
        cls.location = Location.objects.create(code="CSV-WH", name="Gudang")
        cls.funding = FundingSource.objects.create(code="CSV-DAK", name="Dana")
        cls.facility = Facility.objects.create(code="CSV-PKM", name="Puskesmas")
        cls.item = Item.objects.create(
            kode_barang="CSV-ITEM", nama_barang="Barang Uji",
            satuan=Unit.objects.create(code="CSV-BOX", name="Box"),
            kategori=Category.objects.create(code="CSV-CAT", name="Kategori"),
        )
        cls.today = timezone.localdate()
        cls.paper_date = cls.today - timedelta(days=45)
        cls.expiry = cls.today + timedelta(days=365)

    def _upload(self, module, headers, rows, *, delimiter=",", csv_columns=None):
        file = io.StringIO(newline="")
        writer = csv.writer(file, delimiter=delimiter)
        writer.writerow(csv_columns or headers)
        writer.writerows([row.get(field, "") for field in headers] for row in rows)
        return self.client.post(reverse(f"{module}:import_csv"), {
            "action": "preview", "reason": "Pencatatan dokumen sebelum IMS digunakan",
            "file": SimpleUploadedFile("rollout.csv", file.getvalue().encode("utf-8-sig"), "text/csv"),
        })

    def _receipt(self, **overrides):
        return {
            "import_group": "original-in", "paper_reference": "BAST/006",
            "receiving_date": self.paper_date.isoformat(), "receiving_type": "GRANT",
            "sumber_dana_code": self.funding.code, "location_code": self.location.code,
            "item_code": self.item.kode_barang, "batch_lot": "B-1",
            "expiry_date": self.expiry.isoformat(), "quantity": "10",
            "unit_price": "8893,3198500001", **overrides,
        }

    def _stock(self, *, location=None, quantity=10):
        return Stock.objects.create(
            item=self.item, location=location or self.location, batch_lot="B-1",
            sumber_dana=self.funding, source_document_number="SOURCE-TEST",
            expiry_date=self.expiry, unit_price=Decimal("123.99999"), quantity=quantity,
        )

    def _distribution(self, stock, **overrides):
        return {
            "import_group": "original-out", "paper_reference": "SBBK/023",
            "distribution_type": "LPLPO", "facility_code": self.facility.code,
            "request_date": self.paper_date.isoformat(),
            "distributed_date": (self.paper_date + timedelta(days=1)).isoformat(),
            "item_code": self.item.kode_barang, "location_code": stock.location.code,
            "batch_lot": stock.batch_lot, "sumber_dana_code": self.funding.code,
            "source_document_number": stock.source_document_number,
            "quantity_requested": "7", "quantity_approved": "6", **overrides,
        }

    def _confirm(self, module, batch):
        return self.client.post(reverse(f"{module}:import_csv"), {
            "action": "confirm", "batch_id": batch.pk,
        })


class StockCSVImportTests(StockCSVImportFixture, SecureClientDefaultsMixin, TestCase):
    def test_receiving_and_distribution_keep_paper_dates_and_post_on_confirmation(self):
        self.client.force_login(self.kepala)
        upload = self._upload(
            "receiving", APP_RECEIVING_CSV_HEADERS, [self._receipt(receiving_type="")],
            delimiter=";", csv_columns=RECEIVING_COLUMNS_ID,
        )
        self.assertContains(upload, "Konfirmasi dan Posting Stok")
        self.assertFalse(Transaction.objects.exists())
        self.assertFalse(Stock.objects.exists())
        batch = upload.context["batch"]
        self.assertContains(self._confirm("receiving", batch), "1 dokumen berhasil diposting")
        batch.refresh_from_db()
        self.assertEqual(batch.rows, [])
        self.assertEqual(batch.actor, self.kepala)
        self.assertEqual(batch.source_filename, "rollout.csv")
        self.assertIn("sebelum IMS", batch.reason)
        receipt = Receiving.objects.get(import_group="original-in")
        self.assertEqual(receipt.status, Receiving.Status.VERIFIED)
        self.assertEqual(receipt.receiving_type, "GRANT")
        self.assertEqual(receipt.receiving_date, self.paper_date)
        self.assertEqual(receipt.paper_reference, "BAST/006")
        self.assertEqual(receipt.import_batch, batch)
        self.assertNotEqual(receipt.paper_reference, receipt.document_number)
        stock = Stock.objects.get(receiving_ref=receipt)
        self.assertEqual(stock.source_document_number, receipt.document_number)
        self.assertEqual(stock.quantity, 10)
        self.assertEqual(stock.unit_price, Decimal("8893.3198500001"))
        self.assertContains(self._confirm("receiving", batch), "sudah digunakan")
        duplicate = self._upload("receiving", APP_RECEIVING_CSV_HEADERS, [self._receipt()])
        self.assertContains(duplicate, "sudah diposting")
        self.assertEqual(Transaction.objects.count(), 1)

        stock.reserved = Decimal("2")
        stock.save(update_fields=["reserved"])
        other_layer = self._stock()
        upload = self._upload(
            "distribution", DISTRIBUTION_HEADERS, [self._distribution(stock)],
            csv_columns=DISTRIBUTION_COLUMNS_ID,
        )
        self.assertContains(upload, "Konfirmasi dan Posting Stok")
        self.assertEqual(Transaction.objects.count(), 1)
        self.assertContains(self._confirm("distribution", upload.context["batch"]), "1 dokumen berhasil diposting")
        dist = Distribution.objects.get(import_group="original-out")
        self.assertEqual(dist.status, Distribution.Status.DISTRIBUTED)
        self.assertEqual(dist.request_date, self.paper_date)
        self.assertEqual(dist.distributed_date, self.paper_date + timedelta(days=1))
        self.assertFalse(dist.is_generated_lplpo_distribution)
        self.assertEqual(dist.items.get().issued_unit_price, stock.unit_price)
        self.assertEqual(dist.items.get().reserved_quantity, 0)
        stock.refresh_from_db()
        other_layer.refresh_from_db()
        self.assertEqual((stock.quantity, stock.reserved, other_layer.quantity), (4, 2, 10))
        outgoing = Transaction.objects.get(reference_type=Transaction.ReferenceType.DISTRIBUTION)
        self.assertEqual(outgoing.source_document_number, receipt.document_number)
        self.assertEqual(outgoing.location, stock.location)
        self.assertEqual(outgoing.unit_price, stock.unit_price)
        for movement in Transaction.objects.all():
            self.assertEqual(timezone.localdate(movement.created_at), self.today)
        self.assertEqual(
            set(DocumentNumberIssue.objects.values_list("business_date", flat=True)),
            {self.paper_date},
        )
        for module, doc in (("receiving", receipt), ("distribution", dist)):
            listing = self.client.get(reverse(f"{module}:{module}_list"), {"q": doc.paper_reference})
            self.assertContains(listing, doc.document_number)
            detail = self.client.get(reverse(f"{module}:{module}_detail", args=[doc.pk]))
            self.assertContains(detail, doc.paper_reference)
            self.assertContains(detail, "rollout.csv")
        stock_card = reverse("stock:stock_card_detail", args=[self.item.pk])
        historical = self.client.get(stock_card, {"date_to": self.paper_date.isoformat()})
        current = self.client.get(stock_card, {"date_from": self.today.isoformat()})
        self.assertNotContains(historical, receipt.document_number)
        self.assertContains(current, receipt.document_number)

    def test_role_gate_covers_templates_direct_requests_and_legacy_admin(self):
        legacy_admin = User.objects.create_superuser(username="csv-role-admin")
        User.objects.filter(pk=legacy_admin.pk).update(is_superuser=False, is_staff=False)
        legacy_admin.refresh_from_db()
        for module, headers in (("receiving", RECEIVING_COLUMNS_ID), ("distribution", DISTRIBUTION_COLUMNS_ID)):
            for actor in (self.kepala, self.admin):
                with self.subTest(module=module, actor=actor.username):
                    self.client.force_login(actor)
                    response = self.client.get(reverse(f"{module}:import_csv_template"))
                    self.assertEqual(response.content.decode().strip(), ",".join(headers))
                    page = self.client.get(reverse(f"{module}:import_csv"))
                    self.assertTemplateUsed(page, "components/forms/csv_import_page.html")
                    self.assertContains(page, "1. Unduh Template dan Panduan CSV")
                    self.assertContains(page, 'id="csv-import-section" open')
                    self.assertContains(page, "ims-opening-upload")
                    for column in headers:
                        self.assertContains(page, f"<code>{column}</code>", html=True)
                    if module == "distribution":
                        self.assertNotContains(page, "<code>kode_lokasi</code>", html=True)
                        special_requests = self.client.get(reverse("distribution:special_request_list"))
                        self.assertContains(special_requests, reverse("distribution:import_csv"))
            self.gudang.module_accesses.filter(module=module).update(scope=ModuleAccess.Scope.MANAGE)
            self.client.force_login(self.gudang)
            self.assertEqual(self.client.get(reverse(f"{module}:import_csv")).status_code, 403)
            self.assertEqual(self.client.get(reverse(f"{module}:import_csv_template")).status_code, 403)
            self.assertEqual(self.client.post(reverse(f"{module}:import_csv"), {"action": "confirm"}).status_code, 403)
            if module == "distribution":
                special_requests = self.client.get(reverse("distribution:special_request_list"))
                self.assertNotContains(special_requests, reverse("distribution:import_csv"))
            self.client.force_login(legacy_admin)
            self.assertEqual(self.client.get(reverse(f"{module}:import_csv")).status_code, 403)
        self.client.force_login(self.gudang)
        User.objects.filter(pk=self.gudang.pk).update(is_staff=True)
        self.gudang.user_permissions.add(Permission.objects.get(codename="add_receiving"))
        self.assertEqual(self.client.get(reverse("admin:receiving_import_csv")).status_code, 403)

    def test_acting_kepala_can_import_distributions_and_audits_each_document(self):
        self.client.force_login(self.gudang)
        distribution = ModuleAccess.Module.DISTRIBUTION
        self.gudang.module_accesses.filter(module=distribution).update(scope=ModuleAccess.Scope.VIEW)
        grant_fields = {
            "delegate": self.gudang,
            "starts_at": timezone.now() - timedelta(minutes=10),
            "reason": "Penugasan Plh. Kepala Instalasi",
            "granted_by": self.kepala,
        }
        AuthorityDelegation.objects.create(module=ModuleAccess.Module.RECEIVING, **grant_fields)
        self.assertEqual(self.client.get(reverse("distribution:import_csv")).status_code, 403)
        self.assertEqual(self.client.get(reverse("receiving:import_csv_template")).status_code, 403)
        grant = AuthorityDelegation.objects.create(module=distribution, **grant_fields)

        import_url = reverse("distribution:import_csv")
        for name in ("distribution:distribution_list", "distribution:special_request_list"):
            self.assertContains(self.client.get(reverse(name)), import_url)
        self.assertContains(self.client.get(import_url), "Impor Data Distribusi")
        self.assertContains(self.client.get(reverse("distribution:import_csv_template")), "grup_impor")
        stock = self._stock()
        preview = self._upload("distribution", DISTRIBUTION_HEADERS, [
            self._distribution(stock, quantity_approved="2"),
            self._distribution(stock, import_group="second", paper_reference="SBBK/024", quantity_approved="2"),
        ])
        batch = preview.context["batch"]
        self.assertFalse(AuthorityExercise.objects.exists())
        self.assertContains(self._confirm("distribution", batch), "2 dokumen berhasil diposting")
        self.assertContains(self._confirm("distribution", batch), "sudah digunakan")
        batch.refresh_from_db()
        exercises = AuthorityExercise.objects.filter(delegation=grant, action="import_csv")
        self.assertEqual(exercises.count(), 2)
        self.assertEqual(
            {exercise.content_object for exercise in exercises},
            set(Distribution.objects.filter(import_batch=batch, approved_by=self.gudang)),
        )
        for exercise in exercises:
            self.assertEqual(exercise.actor, self.gudang)
            self.assertEqual(exercise.module, distribution)
            self.assertEqual(exercise.exercised_at, batch.confirmed_at)

    def test_distribution_confirmation_rechecks_expired_or_revoked_delegation(self):
        self.client.force_login(self.gudang)
        grant = AuthorityDelegation.objects.create(
            module=ModuleAccess.Module.DISTRIBUTION,
            delegate=self.gudang,
            starts_at=timezone.now() - timedelta(minutes=10),
            reason="Penugasan Plh. Kepala Instalasi",
            granted_by=self.kepala,
        )
        stock = self._stock()
        preview = self._upload("distribution", DISTRIBUTION_HEADERS, [self._distribution(stock)])
        batch = preview.context["batch"]
        now = timezone.now()
        AuthorityDelegation.objects.filter(pk=grant.pk).update(ends_at=now)
        self.assertEqual(self._confirm("distribution", batch).status_code, 403)
        AuthorityDelegation.objects.filter(pk=grant.pk).update(
            ends_at=None, revoked_at=now, revoked_by=self.kepala,
        )
        self.assertEqual(self._confirm("distribution", batch).status_code, 403)
        with self.assertRaises(PermissionDenied):
            confirm_stock_import(
                self.gudang, ModuleAccess.Module.DISTRIBUTION, batch.pk,
                prepare_distribution_csv, post_distribution_csv,
            )
        batch.refresh_from_db()
        stock.refresh_from_db()
        self.assertIsNone(batch.confirmed_at)
        self.assertEqual(stock.quantity, 10)
        self.assertFalse(Distribution.objects.exists())
        self.assertFalse(Transaction.objects.exists())
        self.assertFalse(AuthorityExercise.objects.exists())

    def test_imported_sbbk_uses_delivery_date_in_history_and_pengeluaran(self):
        self.client.force_login(self.admin)
        stock = self._stock()
        delivery_date = self.paper_date.replace(day=1)
        request_date = delivery_date - timedelta(days=1)
        row = self._distribution(
            stock,
            request_date=request_date.strftime("%d/%m/%Y"),
            distributed_date=delivery_date.strftime("%d/%m/%Y"),
        )
        preview = self._upload("distribution", DISTRIBUTION_HEADERS, [row])
        batch = preview.context["batch"]
        self.assertFalse(Transaction.objects.exists())
        self.assertContains(self._confirm("distribution", batch), "1 dokumen berhasil diposting")
        self.assertContains(self._confirm("distribution", batch), "sudah digunakan")
        self.assertContains(
            self._upload("distribution", DISTRIBUTION_HEADERS, [row]), "sudah diposting",
        )
        dist = Distribution.objects.get(import_group=row["import_group"])
        self.assertEqual(dist.request_date, request_date)
        self.assertEqual(dist.distributed_date, delivery_date)
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, 4)
        movement = Transaction.objects.get(reference_type=Transaction.ReferenceType.DISTRIBUTION)
        self.assertEqual(movement.reference_id, dist.pk)
        self.assertEqual(timezone.localdate(movement.created_at), self.today)

        history_url = reverse("distribution:distribution_list")
        listing = self.client.get(history_url, {
            "q": row["paper_reference"], "delivered_from": delivery_date, "delivered_to": delivery_date,
        })
        self.assertContains(listing, dist.document_number)
        self.assertContains(listing, row["paper_reference"])
        self.assertNotContains(self.client.get(history_url, {"delivered_to": request_date}), dist.document_number)
        invalid = self.client.get(history_url, {"delivered_from": delivery_date, "delivered_to": request_date})
        self.assertContains(invalid, "Tanggal akhir tidak boleh sebelum tanggal awal.")
        self.assertNotContains(invalid, dist.document_number)

        report_url = reverse("distribution:distribution_report_lplpo")
        report = self.client.get(report_url, {"start_date": request_date, "end_date": request_date})
        self.assertNotContains(report, dist.document_number)
        dates = {"start_date": delivery_date, "end_date": delivery_date}
        report = self.client.get(report_url, dates)
        self.assertContains(report, dist.document_number)
        self.assertContains(report, delivery_date.strftime("%d/%m/%Y"))
        excel = self.client.get(report_url, {**dates, "format": "excel"})
        workbook = load_workbook(io.BytesIO(excel.content))
        sheet = workbook.active
        self.assertEqual(sheet["B5"].value, dist.document_number)
        self.assertEqual(sheet["L4"].value, "Tanggal Acuan")
        self.assertEqual(sheet["L5"].value, delivery_date.strftime("%d/%m/%Y"))
        workbook.close()

    def test_preview_is_actor_bound_expiring_and_rechecks_module_scope(self):
        self.client.force_login(self.kepala)
        batch = self._upload("receiving", APP_RECEIVING_CSV_HEADERS, [self._receipt()]).context["batch"]
        self.client.force_login(self.other_kepala)
        self.assertContains(self._confirm("receiving", batch), "tidak tersedia")
        self.client.force_login(self.kepala)
        self.kepala.module_accesses.filter(module=ModuleAccess.Module.RECEIVING).update(scope=ModuleAccess.Scope.OPERATE)
        self.assertEqual(self._confirm("receiving", batch).status_code, 403)
        self.kepala.module_accesses.filter(module=ModuleAccess.Module.RECEIVING).update(scope=ModuleAccess.Scope.APPROVE)
        StockImportBatch.objects.filter(pk=batch.pk).update(expires_at=timezone.now())
        self.assertContains(self._confirm("receiving", batch), "kedaluwarsa")
        self.assertFalse(Receiving.objects.exists())
        self.assertFalse(Transaction.objects.exists())

    def test_receiving_reports_invalid_groups_without_posting_a_partial_file(self):
        self.client.force_login(self.admin)
        response = self._upload("receiving", APP_RECEIVING_CSV_HEADERS, [
            self._receipt(),
            self._receipt(import_group="invalid-1", quantity="NaN"),
            self._receipt(import_group="invalid-2", expiry_date=""),
        ])
        self.assertContains(response, "Baris 3")
        self.assertContains(response, "Baris 4: tanggal_kedaluwarsa")
        self.assertFalse(StockImportBatch.objects.exists())
        self.assertFalse(Receiving.objects.exists())
        self.assertFalse(DocumentNumberIssue.objects.exists())

    def test_csv_rejects_two_names_for_the_same_column(self):
        self.client.force_login(self.admin)
        duplicate_columns = (*RECEIVING_COLUMNS_ID[:-1], "import_group")
        response = self._upload(
            "receiving", APP_RECEIVING_CSV_HEADERS, [self._receipt()],
            csv_columns=duplicate_columns,
        )
        self.assertContains(response, "Gunakan judul kolom dari template")
        self.assertNotIn("batch", response.context)

    def test_distribution_checks_cumulative_demand_and_stale_reservations(self):
        self.client.force_login(self.kepala)
        stock = self._stock()
        row = self._distribution(stock)
        over_capacity = self._upload("distribution", DISTRIBUTION_HEADERS, [
            row, self._distribution(stock, import_group="second", paper_reference="SBBK/024"),
        ])
        self.assertContains(over_capacity, "stok tidak cukup")
        self.assertFalse(StockImportBatch.objects.exists())
        valid_upload = self._upload("distribution", DISTRIBUTION_HEADERS, [row])
        stock.reserved = Decimal("5")
        stock.save(update_fields=["reserved"])
        self.assertContains(self._confirm("distribution", valid_upload.context["batch"]), "stok tidak cukup")
        stock.refresh_from_db()
        self.assertEqual((stock.quantity, stock.reserved), (10, 5))
        self.assertFalse(Distribution.objects.exists())
        self.assertFalse(Transaction.objects.exists())

    def test_distribution_requires_unique_location_and_accepts_legacy_location(self):
        self.client.force_login(self.kepala)
        stock = self._stock()
        other_location = Location.objects.create(code="CSV-OTHER", name="Gudang Lain")
        other_stock = self._stock(location=other_location, quantity=0)
        row = self._distribution(stock)

        ambiguous = self._upload("distribution", DISTRIBUTION_HEADERS, [row])
        self.assertContains(ambiguous, "lapisan stok cocok di beberapa lokasi")
        self.assertContains(ambiguous, other_location.code)
        self.assertContains(ambiguous, stock.location.code)
        self.assertFalse(StockImportBatch.objects.exists())
        self.assertFalse(Transaction.objects.exists())

        preview = self._upload(
            "distribution", (*DISTRIBUTION_HEADERS, "location_code"), [row],
            csv_columns=(*DISTRIBUTION_COLUMNS_ID, "kode_lokasi"),
        )
        batch = preview.context["batch"]
        self.assertContains(self._confirm("distribution", batch), "1 dokumen berhasil diposting")
        stock.refresh_from_db()
        other_stock.refresh_from_db()
        self.assertEqual((stock.quantity, other_stock.quantity), (4, 0))
        self.assertEqual(Transaction.objects.get().location_id, stock.location_id)

    def test_distribution_does_not_switch_location_after_preview(self):
        self.client.force_login(self.kepala)
        stock = self._stock()
        preview = self._upload("distribution", DISTRIBUTION_HEADERS, [self._distribution(stock)])
        batch = preview.context["batch"]
        self.assertContains(preview, stock.location.code)

        other_location = Location.objects.create(code="CSV-OTHER", name="Gudang Lain")
        other_stock = self._stock(location=other_location)
        self.assertContains(self._confirm("distribution", batch), "lapisan stok cocok di beberapa lokasi")
        stock.delete()
        self.assertContains(self._confirm("distribution", batch), "lapisan stok berubah")
        other_stock.refresh_from_db()
        batch.refresh_from_db()
        self.assertEqual(other_stock.quantity, 10)
        self.assertIsNone(batch.confirmed_at)
        self.assertFalse(Distribution.objects.exists())
        self.assertFalse(Transaction.objects.exists())

    def test_failed_numbering_rolls_back_the_whole_distribution_batch(self):
        self.client.force_login(self.admin)
        stock = self._stock()
        upload = self._upload("distribution", DISTRIBUTION_HEADERS, [
            self._distribution(stock, import_group="a", quantity_approved="2"),
            self._distribution(stock, import_group="b", paper_reference="SBBK/024",
                               distribution_type="SPECIAL_REQUEST", quantity_approved="2"),
        ])
        batch = upload.context["batch"]
        DocumentNumberRule.objects.filter(key=DocumentNumberRule.Key.DISTRIBUTION_SPECIAL_REQUEST).delete()
        self.assertContains(self._confirm("distribution", batch), "belum dikonfigurasi")
        self.assertFalse(Distribution.objects.exists())
        self.assertFalse(DocumentNumberIssue.objects.exists())
        self.assertFalse(Transaction.objects.exists())
        batch.refresh_from_db()
        stock.refresh_from_db()
        self.assertIsNone(batch.confirmed_at)
        self.assertEqual(stock.quantity, 10)


class StockCSVImportConcurrencyTests(StockCSVImportFixture, TransactionTestCase):
    def test_concurrent_imports_cannot_spend_the_same_available_stock(self):
        self.setUpTestData()
        stock = self._stock()
        module = ModuleAccess.Module.DISTRIBUTION
        barrier = Barrier(2)
        batches = [
            StockImportBatch.objects.create(
                module=module, actor=actor, actor_username=actor.username,
                source_filename="rollout.csv", reason="Verifikasi stok",
                expires_at=timezone.now() + timedelta(minutes=15),
                rows=[(2, self._distribution(
                    stock, import_group=f"out-{actor.pk}", paper_reference=f"PAPER-{actor.pk}",
                ))],
            )
            for actor in (self.kepala, self.other_kepala)
        ]

        def confirm(batch):
            try:
                barrier.wait(timeout=10)
                confirm_stock_import(
                    batch.actor, module, batch.pk, prepare_distribution_csv, post_distribution_csv,
                )
            except ValidationError as exc:
                return exc.messages[0]
            finally:
                connections.close_all()
            return "posted"

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(confirm, batches, timeout=15))
        self.assertEqual(results.count("posted"), 1, results)
        self.assertEqual(sum("stok tidak cukup" in outcome for outcome in results), 1)
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, 4)
        self.assertEqual(Transaction.objects.count(), 1)
        self.assertEqual(Distribution.objects.count(), 1)
        self.assertEqual(StockImportBatch.objects.filter(confirmed_at__isnull=False).count(), 1)
