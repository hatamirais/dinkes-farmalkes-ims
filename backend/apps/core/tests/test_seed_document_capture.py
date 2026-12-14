"""Tests for the synthetic data seeder used by the formal-document screenshot tooling."""

import json
from io import StringIO
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase

from apps.core.management.commands import seed_document_capture as seeder

User = get_user_model()

GOOD_ENVIRON = {"DOCUMENT_CAPTURE": "1", "DOCUMENT_CAPTURE_PASSWORD": "synthetic-password-1"}
ACCOUNTS_FILE = (
    Path(__file__).resolve().parents[4] / "tools" / "dokumen-formal" / "akun-contoh.json"
)


class CaptureGuardTests(SimpleTestCase):
    """The seeder must fail loudly unless every guard holds."""

    def check(self, **overrides):
        arguments = {
            "database_name": "ims_capture_dok1",
            "environ": dict(GOOD_ENVIRON),
            "debug": True,
        }
        arguments.update(overrides)
        seeder.check_guards(**arguments)

    def test_all_guards_satisfied(self):
        self.check()

    def test_refuses_database_name_without_capture_prefix(self):
        for name in ("ims", "ims_prod", "test_ims_capture", "capture_ims"):
            with self.subTest(name=name), self.assertRaisesMessage(
                CommandError, "database name must start with 'ims_capture'"
            ):
                self.check(database_name=name)

    def test_refuses_without_debug(self):
        with self.assertRaisesMessage(CommandError, "DEBUG is off"):
            self.check(debug=False)

    def test_refuses_without_enable_variable(self):
        for value in (None, "", "0", "true"):
            environ = dict(GOOD_ENVIRON)
            if value is None:
                del environ["DOCUMENT_CAPTURE"]
            else:
                environ["DOCUMENT_CAPTURE"] = value
            with self.subTest(value=value), self.assertRaisesMessage(
                CommandError, "DOCUMENT_CAPTURE=1 is not set"
            ):
                self.check(environ=environ)

    def test_refuses_without_password_variable(self):
        environ = dict(GOOD_ENVIRON)
        del environ["DOCUMENT_CAPTURE_PASSWORD"]
        with self.assertRaisesMessage(CommandError, "DOCUMENT_CAPTURE_PASSWORD is not set"):
            self.check(environ=environ)

    def test_reports_every_problem_at_once(self):
        with self.assertRaises(CommandError) as raised:
            self.check(database_name="ims", environ={}, debug=False)
        message = str(raised.exception)
        for fragment in ("database name", "DOCUMENT_CAPTURE=1", "DEBUG is off", "PASSWORD"):
            self.assertIn(fragment, message)

    def test_password_value_is_never_in_the_message(self):
        with self.assertRaises(CommandError) as raised:
            self.check(database_name="ims")
        self.assertNotIn(GOOD_ENVIRON["DOCUMENT_CAPTURE_PASSWORD"], str(raised.exception))


class AccountListTests(SimpleTestCase):
    def test_account_file_matches_seeder_usernames(self):
        data = json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
        self.assertEqual(data["roles"], seeder.ACCOUNT_USERNAMES)
        self.assertEqual(set(data), {"note", "roles"})


class SeedCommandRefusalTests(TestCase):
    """Run against the real command; the test database is not a capture database."""

    def test_refuses_on_test_database_even_with_variables_set(self):
        with mock.patch.dict("os.environ", GOOD_ENVIRON), self.assertRaises(CommandError):
            call_command("seed_document_capture", stdout=StringIO())
        self.assertFalse(User.objects.exists())

    def test_refuses_when_database_already_has_users(self):
        User.objects.create_user(username="existing", password="x-synthetic-pw-1")
        with mock.patch.dict("os.environ", GOOD_ENVIRON), \
             mock.patch.object(seeder, "check_guards"), \
             self.assertRaisesMessage(CommandError, "empty"):
            call_command("seed_document_capture", stdout=StringIO())


class SeedCommandSmokeTests(TestCase):
    """Run the whole seeder on the empty test database with the guards switched off."""

    def test_seeds_every_role_and_workflow_status(self):
        out = StringIO()
        with mock.patch.dict("os.environ", GOOD_ENVIRON), \
             mock.patch.object(seeder, "check_guards"):
            call_command("seed_document_capture", stdout=out)
        self.assertIn("Synthetic capture data created", out.getvalue())

        for role, username in seeder.ACCOUNT_USERNAMES.items():
            user = User.objects.get(username=username)
            self.assertTrue(user.check_password(GOOD_ENVIRON["DOCUMENT_CAPTURE_PASSWORD"]))
            self.assertTrue(user.email.endswith("@example.org"), role)
            self.assertTrue(user.full_name.endswith("(contoh)"), role)
        self.assertEqual(
            set(User.objects.values_list("role", flat=True)),
            {choice for choice, _ in User.Role.choices},
        )

        from apps.allocation.models import Allocation
        from apps.distribution.models import Distribution
        from apps.expired.models import Expired
        from apps.lplpo.models import LPLPO
        from apps.receiving.models import Receiving
        from apps.recall.models import Recall
        from apps.stock.models import Stock, Transaction
        from apps.stock_opname.models import StockOpname

        minimum_statuses = {
            Distribution: 5, Allocation: 5, Recall: 4, Expired: 4,
            StockOpname: 3, LPLPO: 4, Receiving: 2,
        }
        for model, minimum in minimum_statuses.items():
            statuses = set(model.objects.values_list("status", flat=True))
            self.assertGreaterEqual(len(statuses), minimum, f"{model.__name__}: {statuses}")
        self.assertTrue(Stock.objects.filter(quantity__gt=0).exists())
        self.assertTrue(Transaction.objects.exists())
        # Every ledger row must carry its source-document layer (no raw stock saves).
        self.assertFalse(Transaction.objects.filter(source_document_number="").exists())
