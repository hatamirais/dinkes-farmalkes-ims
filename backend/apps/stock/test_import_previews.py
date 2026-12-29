import json
import os
import tempfile
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.contrib.admin.sites import AdminSite
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.db import connection
from django.urls import reverse

from apps.core.logging_utils import ExtraFieldsFormatter, JsonFormatter
from apps.items.models import Category, FundingSource, Item, Location, Unit
from apps.stock import import_previews
from apps.stock.admin import StockAdmin
from apps.stock.models import (
    OpeningBalanceImport,
    OpeningBalanceImportItem,
    Stock,
)
from apps.users.models import User

CSV_HEADER = (
    "document_number,effective_date,sumber_dana_code,location_code,item_code,"
    "quantity,batch_lot,expiry_date,unit_price\n"
)


class PrivateMediaMixin:
    def use_private_media(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.private_root = Path(directory.name)
        override = override_settings(PRIVATE_MEDIA_ROOT=directory.name)
        override.enable()
        self.addCleanup(override.disable)

    def preview_files(self):
        base = self.private_root / "import_previews" / "opening_balance"
        return sorted(base.glob("*.csv")) if base.exists() else []


@override_settings(SECURE_SSL_REDIRECT=False, ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class OpeningBalancePreviewLifecycleTests(PrivateMediaMixin, TestCase):
    def setUp(self):
        self.use_private_media()
        unit = Unit.objects.create(code="PV-TAB", name="Tablet")
        category = Category.objects.create(code="PV-CAT", name="Obat")
        self.item = Item.objects.create(
            kode_barang="PV-ITEM-001", nama_barang="Preview Item", satuan=unit, kategori=category,
        )
        self.location = Location.objects.create(code="PV-LOC", name="Gudang Preview")
        self.funding = FundingSource.objects.create(code="PV-FUND", name="Dana Preview")
        self.admin_user = User.objects.create_superuser(username="preview-admin", password="secret12345")
        self.other_admin = User.objects.create_superuser(username="preview-other", password="secret12345")
        self.url = reverse("admin:stock_opening_balance_import_csv")

    def csv_content(self, document="SALDO-PV-1", quantity=10, batch="BATCH-PV"):
        return (
            CSV_HEADER
            + f"{document},01/01/2026,{self.funding.code},{self.location.code},"
            f"{self.item.kode_barang},{quantity},{batch},01/01/2028,2500\n"
        )

    def upload(self, client=None, **kwargs):
        client = client or self.client
        upload = SimpleUploadedFile(
            "saldo awal.csv", self.csv_content(**kwargs).encode("utf-8"), content_type="text/csv",
        )
        response = client.post(self.url, {"csv_file": upload})
        self.assertEqual(response.status_code, 200)
        return response.context["preview_token"]

    def test_preview_is_a_private_file_and_session_keeps_only_metadata(self):
        self.client.force_login(self.admin_user)

        token = self.upload()

        files = self.preview_files()
        self.assertEqual([path.name for path in files], [f"{token}.csv"])
        if os.name == "posix":
            self.assertEqual(files[0].stat().st_mode & 0o777, 0o600)
        self.assertIn("SALDO-PV-1", files[0].read_text(encoding="utf-8"))
        entry = self.client.session[import_previews.PREVIEW_SESSION_KEY][token]
        self.assertEqual(
            set(entry), {"created_at", "user_id", "filename", "sha256"},
        )
        self.assertEqual(entry["user_id"], self.admin_user.pk)
        self.assertEqual(entry["filename"], "saldo awal.csv")
        self.assertNotIn("SALDO-PV-1", json.dumps(dict(self.client.session)))

    def test_confirm_posts_deletes_file_and_blocks_replay(self):
        self.client.force_login(self.admin_user)
        token = self.upload()

        first = self.client.post(self.url, {"action": "confirm", "preview_token": token})
        replay = self.client.post(self.url, {"action": "confirm", "preview_token": token})

        self.assertEqual(first.status_code, 302)
        self.assertEqual(self.preview_files(), [])
        self.assertNotIn(import_previews.PREVIEW_SESSION_KEY, self.client.session)
        self.assertEqual(replay.status_code, 302)
        self.assertEqual(replay.url, self.url)
        self.assertEqual(OpeningBalanceImport.objects.count(), 1)
        self.assertEqual(OpeningBalanceImportItem.objects.count(), 1)
        self.assertEqual(Stock.objects.get().quantity, Decimal("10"))

    def test_cancel_deletes_file_and_confirm_afterwards_is_rejected(self):
        self.client.force_login(self.admin_user)
        token = self.upload()

        cancel = self.client.post(self.url, {"action": "cancel", "preview_token": token})
        confirm = self.client.post(self.url, {"action": "confirm", "preview_token": token})

        self.assertEqual(cancel.status_code, 302)
        self.assertEqual(self.preview_files(), [])
        self.assertNotIn(import_previews.PREVIEW_SESSION_KEY, self.client.session)
        self.assertEqual(confirm.status_code, 302)
        self.assertFalse(OpeningBalanceImport.objects.exists())
        self.assertFalse(Stock.objects.exists())

    def test_cancel_with_unknown_token_does_not_touch_other_previews(self):
        self.client.force_login(self.admin_user)
        token = self.upload()

        response = self.client.post(
            self.url, {"action": "cancel", "preview_token": "../../etc/passwd"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual([path.name for path in self.preview_files()], [f"{token}.csv"])

    def test_expired_preview_is_rejected_and_file_deleted(self):
        self.client.force_login(self.admin_user)
        token = self.upload()
        later = import_previews._now() + import_previews.PREVIEW_TTL_SECONDS + 1

        with patch("apps.stock.import_previews._now", return_value=later):
            response = self.client.post(self.url, {"action": "confirm", "preview_token": token})

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.preview_files(), [])
        self.assertFalse(OpeningBalanceImport.objects.exists())
        self.assertNotIn(import_previews.PREVIEW_SESSION_KEY, self.client.session)

    def test_new_upload_purges_expired_previews_of_the_session(self):
        self.client.force_login(self.admin_user)
        old_token = self.upload()
        later = import_previews._now() + import_previews.PREVIEW_TTL_SECONDS + 1

        with patch("apps.stock.import_previews._now", return_value=later):
            new_token = self.upload(document="SALDO-PV-2")

        self.assertEqual([path.name for path in self.preview_files()], [f"{new_token}.csv"])
        self.assertNotIn(old_token, self.client.session[import_previews.PREVIEW_SESSION_KEY])

    def test_session_keeps_at_most_five_previews_and_deletes_the_oldest_file(self):
        self.client.force_login(self.admin_user)
        tokens = [self.upload(document=f"SALDO-PV-{n}") for n in range(6)]

        self.assertEqual(
            sorted(self.client.session[import_previews.PREVIEW_SESSION_KEY]), sorted(tokens[1:]),
        )
        self.assertEqual(
            sorted(path.name for path in self.preview_files()),
            sorted(f"{token}.csv" for token in tokens[1:]),
        )

    def test_token_validation_rejects_traversal_and_malformed_values(self):
        outside = self.private_root / "outside.csv"
        outside.write_text("x", encoding="utf-8")
        malformed = [
            "",
            "../" * 4 + "outside",
            "..",
            "/etc/passwd",
            "a" * 31,
            "a" * 33,
            "a" * 31 + "/",
            "a" * 31 + "\n",
            "a" * 31 + "\x00",
            "aaaa/../" + "a" * 24,
            "é" * 32,
        ]
        for token in malformed:
            with self.subTest(token=token):
                self.assertFalse(import_previews.is_valid_token(token))
                self.assertIsNone(import_previews.preview_path(token))
        self.assertIsNone(import_previews.preview_path(None))
        valid = "A" * 32
        self.assertEqual(
            import_previews.preview_path(valid).parent, import_previews.preview_directory(),
        )
        self.client.force_login(self.admin_user)
        for token in malformed:
            with self.subTest(view_token=token):
                response = self.client.post(self.url, {"action": "confirm", "preview_token": token})
                self.assertEqual(response.status_code, 302)
        self.assertTrue(outside.exists())
        self.assertFalse(OpeningBalanceImport.objects.exists())

    def test_token_that_escapes_through_a_symlink_is_not_served(self):
        directory = import_previews.preview_directory(create=True)
        outside = self.private_root / "outside.csv"
        outside.write_text(self.csv_content(), encoding="utf-8")
        token = "B" * 32
        (directory / f"{token}.csv").symlink_to(outside)

        self.assertIsNone(import_previews.preview_path(token))

    def test_another_users_token_is_rejected(self):
        self.client.force_login(self.admin_user)
        token = self.upload()
        other_client = self.client_class()
        other_client.force_login(self.other_admin)

        stolen = other_client.post(self.url, {"action": "confirm", "preview_token": token})

        self.assertEqual(stolen.status_code, 302)
        self.assertFalse(OpeningBalanceImport.objects.exists())
        other_client.post(self.url, {"action": "cancel", "preview_token": token})
        self.assertEqual(len(self.preview_files()), 1)

        # Even when the entry sits in the other user's session, the file is bound to its uploader.
        session = other_client.session
        session[import_previews.PREVIEW_SESSION_KEY] = {
            token: dict(self.client.session[import_previews.PREVIEW_SESSION_KEY][token]),
        }
        session.save()
        forged = other_client.post(self.url, {"action": "confirm", "preview_token": token})
        self.assertEqual(forged.status_code, 302)
        self.assertFalse(OpeningBalanceImport.objects.exists())
        other_client.post(self.url, {"action": "cancel", "preview_token": token})
        self.assertEqual(len(self.preview_files()), 1)

        # The owner can still confirm.
        owner = self.client.post(self.url, {"action": "confirm", "preview_token": token})
        self.assertEqual(owner.status_code, 302)
        self.assertTrue(OpeningBalanceImport.objects.exists())

    def test_tampered_preview_file_is_rejected(self):
        self.client.force_login(self.admin_user)
        token = self.upload()
        path = self.preview_files()[0]
        path.write_text(self.csv_content(quantity=999999), encoding="utf-8")

        response = self.client.post(self.url, {"action": "confirm", "preview_token": token})

        self.assertEqual(response.status_code, 302)
        self.assertFalse(OpeningBalanceImport.objects.exists())
        self.assertEqual(self.preview_files(), [])

    def test_confirm_failure_is_logged_without_row_data_and_keeps_generic_message(self):
        self.client.force_login(self.admin_user)
        token = self.upload()

        for exc_class in (RuntimeError, DatabaseError):
            with self.subTest(exc_class=exc_class.__name__):
                with patch.object(
                    StockAdmin,
                    "_process_opening_balance_csv",
                    side_effect=exc_class("boom"),
                ), self.assertLogs("apps.stock.admin", level="ERROR") as logs:
                    response = self.client.post(
                        self.url, {"action": "confirm", "preview_token": token}, follow=True,
                    )

                self.assertEqual(len(logs.records), 1)
                record = logs.records[0]
                self.assertIsNone(record.exc_info)
                for formatter in (ExtraFieldsFormatter(), JsonFormatter()):
                    message = formatter.format(record)
                    self.assertIn(f"user_id={self.admin_user.pk}", message)
                    self.assertIn(f"error_type={exc_class.__name__}", message)
                    self.assertNotIn("boom", message)
                    self.assertNotIn("SALDO-PV-1", message)
                    self.assertNotIn("BATCH-PV", message)
                page = response.content.decode()
                self.assertIn("Import saldo awal gagal karena kesalahan internal.", page)
                self.assertNotIn("boom", page)
        # A failed confirm keeps the preview, as before, so the user can retry until it expires.
        self.assertEqual(len(self.preview_files()), 1)
        self.assertFalse(OpeningBalanceImport.objects.exists())

    def test_expected_validation_errors_are_shown_and_not_logged_as_exceptions(self):
        self.client.force_login(self.admin_user)
        token = self.upload()

        with patch.object(
            StockAdmin, "_process_opening_balance_csv", side_effect=ValueError("Data tidak valid"),
        ), self.assertNoLogs("apps.stock.admin", level="ERROR"):
            response = self.client.post(
                self.url, {"action": "confirm", "preview_token": token}, follow=True,
            )

        self.assertContains(response, "Import saldo awal gagal: Data tidak valid")

    def test_preview_store_failure_is_logged_and_reported(self):
        self.client.force_login(self.admin_user)
        upload = SimpleUploadedFile(
            "saldo.csv", self.csv_content().encode("utf-8"), content_type="text/csv",
        )

        with patch(
            "apps.stock.import_previews.os.open", side_effect=PermissionError("disk"),
        ), self.assertLogs("apps.stock.admin", level="ERROR"):
            response = self.client.post(self.url, {"csv_file": upload})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "tidak dapat disimpan")
        self.assertFalse(OpeningBalanceImport.objects.exists())

    def test_cleanup_command_removes_only_stale_token_files(self):
        directory = import_previews.preview_directory(create=True)
        stale = directory / f"{'S' * 32}.csv"
        fresh = directory / f"{'F' * 32}.csv"
        unrelated = directory / "notes.txt"
        odd_name = directory / "not-a-token.csv"
        for path in (stale, fresh, unrelated, odd_name):
            path.write_text("x", encoding="utf-8")
        old = import_previews._now() - 3 * 3600
        for path in (stale, unrelated, odd_name):
            os.utime(path, (old, old))
        out = StringIO()

        call_command("cleanup_import_previews", stdout=out)

        self.assertIn("Deleted 1 stale", out.getvalue())
        self.assertFalse(stale.exists())
        self.assertTrue(fresh.exists())
        self.assertTrue(unrelated.exists())
        self.assertTrue(odd_name.exists())

    def test_cleanup_command_honors_max_age_and_validates_it(self):
        directory = import_previews.preview_directory(create=True)
        path = directory / f"{'M' * 32}.csv"
        path.write_text("x", encoding="utf-8")
        ten_minutes_ago = import_previews._now() - 600
        os.utime(path, (ten_minutes_ago, ten_minutes_ago))

        call_command("cleanup_import_previews", stdout=StringIO())
        self.assertTrue(path.exists())
        call_command("cleanup_import_previews", "--max-age-minutes=5", stdout=StringIO())
        self.assertFalse(path.exists())
        with self.assertRaises(CommandError):
            call_command("cleanup_import_previews", "--max-age-minutes=0", stdout=StringIO())

    def test_cleanup_command_without_directory_is_a_noop(self):
        out = StringIO()

        call_command("cleanup_import_previews", stdout=out)

        self.assertIn("Deleted 0 stale", out.getvalue())


@override_settings(SECURE_SSL_REDIRECT=False, ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class OpeningBalanceParseQueryCountTests(TestCase):
    """The parse step must use a fixed number of queries regardless of row count."""

    def setUp(self):
        unit = Unit.objects.create(code="QC-TAB", name="Tablet")
        category = Category.objects.create(code="QC-CAT", name="Obat")
        self.items = [
            Item.objects.create(
                kode_barang=f"QC-ITEM-{n:03d}", nama_barang=f"Query Item {n}", satuan=unit, kategori=category,
            )
            for n in range(30)
        ]
        self.location = Location.objects.create(code="QC-LOC", name="Gudang QC")
        self.funding = FundingSource.objects.create(code="QC-FUND", name="Dana QC")
        self.user = User.objects.create_superuser(username="qc-admin", password="secret12345")
        self.admin = StockAdmin(Stock, AdminSite())

    def csv_for(self, count, document="SALDO-QC-1", quantity=10):
        lines = [
            f"{document},01/01/2026,{self.funding.code},{self.location.code},"
            f"{item.kode_barang},{quantity},BATCH-{item.pk},01/01/2028,2500"
            for item in self.items[:count]
        ]
        return CSV_HEADER + "\n".join(lines) + "\n"

    def parse_queries(self, decoded):
        with CaptureQueriesContext(connection) as queries:
            preview = self.admin._parse_opening_balance_csv(decoded)
        return preview, len(queries)

    def test_new_document_query_count_does_not_scale_with_rows(self):
        small, small_queries = self.parse_queries(self.csv_for(3))
        large, large_queries = self.parse_queries(self.csv_for(30))

        self.assertEqual(small["total_rows"], 3)
        self.assertEqual(large["total_rows"], 30)
        self.assertEqual(small_queries, large_queries)
        self.assertLessEqual(large_queries, 8)

    def test_reimport_query_count_does_not_scale_with_rows(self):
        self.admin._process_opening_balance_csv(self.csv_for(3), self.user)

        small, small_queries = self.parse_queries(self.csv_for(5, quantity=12))
        large, large_queries = self.parse_queries(self.csv_for(30, quantity=12))

        self.assertEqual(small["total_rows"], 5)
        self.assertEqual(large["total_rows"], 30)
        self.assertEqual(small_queries, large_queries)
        deltas = [row["quantity_delta"] for row in large["documents"][0]["rows"][:3]]
        self.assertEqual(deltas, [Decimal("2")] * 3)
        self.assertTrue(all(not row["is_existing"] for row in large["documents"][0]["rows"]))

    def test_unchanged_reimport_rows_are_marked_existing(self):
        self.admin._process_opening_balance_csv(self.csv_for(4), self.user)

        preview, _ = self.parse_queries(self.csv_for(6))

        rows = preview["documents"][0]["rows"]
        self.assertEqual([row["is_existing"] for row in rows], [True] * 4 + [False] * 2)
        self.assertEqual([row["quantity_delta"] for row in rows], [Decimal("0")] * 4 + [Decimal("10")] * 2)

    def test_lookup_errors_still_name_the_first_failing_row(self):
        decoded = self.csv_for(2) + (
            f"SALDO-QC-1,01/01/2026,{self.funding.code},{self.location.code},NOPE-ITEM,1,B,01/01/2028,1\n"
        )

        with self.assertRaisesMessage(ValueError, "Baris 4: item_code 'NOPE-ITEM' tidak ditemukan"):
            self.admin._parse_opening_balance_csv(decoded)

    def test_existing_stock_with_different_expiry_is_still_rejected(self):
        self.admin._process_opening_balance_csv(self.csv_for(1), self.user)
        changed = self.csv_for(1).replace("01/01/2028", "02/02/2029")

        with self.assertRaises(ValueError):
            self.admin._parse_opening_balance_csv(changed)
        self.assertEqual(date(2028, 1, 1), Stock.objects.get().expiry_date)


class PreviewModuleTests(SimpleTestCase):
    def test_generated_tokens_match_the_validation_pattern(self):
        import secrets

        for _ in range(50):
            self.assertTrue(import_previews.is_valid_token(secrets.token_urlsafe(24)))
