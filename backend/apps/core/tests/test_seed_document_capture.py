"""Tests for the synthetic data seeder used by the formal-document screenshot tooling."""

import json
import tempfile
from contextlib import ExitStack
from io import StringIO
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings

from apps.core import document_capture_lookup as lookup
from apps.core.management.commands import build_capture_screens as builder
from apps.core.management.commands import seed_document_capture as seeder

User = get_user_model()

GOOD_ENVIRON = {"DOCUMENT_CAPTURE": "1", "DOCUMENT_CAPTURE_PASSWORD": "synthetic-password-1"}
REPO_ROOT = Path(__file__).resolve().parents[4]
ACCOUNTS_FILE = REPO_ROOT / "tools" / "dokumen-formal" / "akun-contoh.json"
SCREENS_FILE = REPO_ROOT / "docs" / "dokumen-formal" / "screens.json"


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


def seed_without_guards(testcase, media_root):
    """Run the seeder on the test database with the guards off and attachments in a temp folder."""
    out = StringIO()
    with override_settings(PRIVATE_MEDIA_ROOT=Path(media_root)), \
         mock.patch.dict("os.environ", GOOD_ENVIRON), \
         mock.patch.object(seeder, "check_guards"):
        call_command("seed_document_capture", stdout=out)
    testcase.assertIn("Synthetic capture data created", out.getvalue())


class SeedCommandSmokeTests(TestCase):
    """Run the whole seeder on the empty test database with the guards switched off."""

    def test_seeds_every_role_and_workflow_status(self):
        with tempfile.TemporaryDirectory() as media_root:
            seed_without_guards(self, media_root)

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

    def test_seeds_the_states_added_for_the_screen_inventory(self):
        from apps.puskesmas.expiry_models import PuskesmasExpiry
        from apps.puskesmas.opname_models import FacilityOpname, OpnameAction, OpnameRevision
        from apps.receiving.models import Receiving
        from apps.users.models import AuthorityDelegation

        with tempfile.TemporaryDirectory() as media_root:
            seed_without_guards(self, media_root)

        self.assertTrue(Receiving.objects.filter(status=Receiving.Status.CANCELLED).exists())
        self.assertEqual(Receiving.objects.get(import_group="DOK-R3").documents.count(), 1)
        self.assertTrue(PuskesmasExpiry.objects.filter(facility__code="PKM-ANGGREK").exists())
        self.assertTrue(AuthorityDelegation.objects.filter(revoked_at__isnull=True).exists())
        states = {
            count.cutoff: count.revisions.order_by("-number").first().state
            for count in FacilityOpname.objects.filter(facility__code="PKM-ANGGREK")
        }
        self.assertEqual(
            sorted(states.values()),
            [OpnameRevision.State.CLOSED_OPEN, OpnameRevision.State.COUNTING],
        )
        self.assertEqual(OpnameAction.objects.filter(decision__isnull=True).count(), 1)

        # Every data state named by the inventory exists in the seeded database.
        inventory = json.loads(SCREENS_FILE.read_text(encoding="utf-8"))
        used = {state for screen in inventory["screens"] for state in screen["data_state"]}
        self.assertEqual(lookup.missing_states(used - set(lookup.FIXTURE_FILE_STATES)), [])


    def test_locks_only_the_synthetic_username_from_a_documentation_address(self):
        from axes.models import AccessAttempt
        from django.conf import settings
        from django.test import Client
        from django.urls import reverse

        with tempfile.TemporaryDirectory() as media_root:
            seed_without_guards(self, media_root)

        attempt = AccessAttempt.objects.get(username=seeder.LOCKOUT_USERNAME)
        self.assertGreaterEqual(attempt.failures_since_start, settings.AXES_FAILURE_LIMIT)
        self.assertEqual(attempt.ip_address, seeder.LOCKOUT_SOURCE_ADDRESS)
        self.assertTrue(seeder.LOCKOUT_SOURCE_ADDRESS.startswith("203.0.113."))
        self.assertFalse(User.objects.filter(username=seeder.LOCKOUT_USERNAME).exists())

        # A capture account signing in from another address is not affected by the lock.
        response = Client(SERVER_NAME="localhost", REMOTE_ADDR="127.0.0.1").post(
            reverse("login"),
            {
                "username": seeder.ACCOUNT_USERNAMES["GUDANG"],
                "password": GOOD_ENVIRON["DOCUMENT_CAPTURE_PASSWORD"],
            },
            secure=True,
        )
        self.assertEqual(response.status_code, 302)


class InventoryConsistencyTests(SimpleTestCase):
    """screens.json must only use tokens and data states that the lookup module knows."""

    def setUp(self):
        self.inventory = json.loads(SCREENS_FILE.read_text(encoding="utf-8"))

    def test_every_declared_token_has_a_resolver(self):
        declared = set(self.inventory["fixture_tokens"])
        self.assertEqual(declared, set(lookup.TOKEN_RESOLVERS))

    def test_every_data_state_has_a_check_or_a_fixture_file(self):
        known = set(lookup._build_state_checks()) | set(lookup.FIXTURE_FILE_STATES)
        self.assertEqual(set(self.inventory["data_states"]), known)

    def test_every_module_belongs_to_one_group(self):
        modules = {screen["module"] for screen in self.inventory["screens"]}
        self.assertEqual(modules - set(builder.MODULE_GROUP), set())
        grouped = [module for modules_ in builder.GROUPS.values() for module in modules_]
        self.assertEqual(len(grouped), len(set(grouped)))

    def test_every_role_is_a_capture_account(self):
        accounts = json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))["roles"]
        for screen in self.inventory["screens"]:
            role = builder.ROLE_ALIASES.get(screen["role"], screen["role"])
            self.assertTrue(role == "ANONYMOUS" or role in accounts, screen["id"])


class BuildCaptureScreensTests(TestCase):
    """The resolver command: guards, error messages, and a full resolution of the inventory."""

    def run_command(self, screens_file=None, output_dir=None, guards=True):
        out = StringIO()
        options = {"output_dir": str(output_dir)} if output_dir else {}
        if screens_file:
            options["screens"] = str(screens_file)
        with ExitStack() as stack:
            stack.enter_context(mock.patch.dict("os.environ", GOOD_ENVIRON))
            if not guards:
                stack.enter_context(mock.patch.object(builder, "check_guards"))
            call_command("build_capture_screens", stdout=out, **options)
        return out.getvalue()

    def write_inventory(self, folder, screens, tokens=()):
        path = Path(folder) / "screens.json"
        path.write_text(
            json.dumps({"fixture_tokens": {token: "x" for token in tokens}, "screens": screens}),
            encoding="utf-8",
        )
        return path

    def screen(self, **overrides):
        base = {
            "id": "UI-900-uji", "slug": "uji", "url_name": "login", "args": {}, "query": {},
            "role": "ANON", "viewport": {"name": "desktop"}, "module": "core",
            "description": "Uji.", "data_state": [], "labels": [],
        }
        base.update(overrides)
        return base

    def test_refuses_on_a_database_that_is_not_a_capture_database(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesMessage(
            CommandError, "database name must start with 'ims_capture'"
        ):
            self.run_command(output_dir=folder)

    def test_fails_clearly_for_unknown_token_url_role_and_module(self):
        cases = {
            "unknown fixture token @nope": self.screen(url_name="users:user_detail", args={"pk": "@nope"}),
            "cannot reverse does:not_exist": self.screen(url_name="does:not_exist"),
            "role 'WIZARD' is not in akun-contoh.json": self.screen(role="WIZARD"),
            "module 'ghost' belongs to no group": self.screen(module="ghost"),
            "does not end with its slug": self.screen(id="UI-900-lain"),
        }
        for fragment, screen in cases.items():
            with self.subTest(fragment), tempfile.TemporaryDirectory() as folder:
                inventory = self.write_inventory(folder, [screen])
                with self.assertRaisesMessage(CommandError, fragment):
                    self.run_command(inventory, Path(folder) / "out", guards=False)

    def test_resolves_plain_screens_and_passes_optional_fields_through(self):
        screen = self.screen(
            query={"q": "uji"}, actions=[{"type": "click", "selector": "button"}],
            wait_for="#id_username", expect_status=200, full_page=True,
            labels=[{"label": "Kolom", "selector": "#id_username"}],
        )
        with tempfile.TemporaryDirectory() as folder:
            inventory = self.write_inventory(folder, [screen])
            self.run_command(inventory, Path(folder) / "out", guards=False)
            data = json.loads((Path(folder) / "out" / "screens.inti.json").read_text(encoding="utf-8"))
        entry = data["screens"][0]
        self.assertEqual((entry["id"], entry["slug"], entry["role"]), ("UI-900", "uji", "ANONYMOUS"))
        self.assertEqual(entry["route"], "/login/?q=uji")
        self.assertEqual(entry["actions"], screen["actions"])
        self.assertEqual((entry["wait_for"], entry["expect_status"], entry["full_page"]), ("#id_username", 200, True))
        self.assertEqual(entry["highlights"], [{"label": "Kolom", "selector": "#id_username"}])

    def test_resolves_the_whole_inventory_after_seeding(self):
        with tempfile.TemporaryDirectory() as media_root, tempfile.TemporaryDirectory() as folder:
            seed_without_guards(self, media_root)
            output = Path(folder) / "out"
            self.run_command(output_dir=output, guards=False)

            inventory = json.loads(SCREENS_FILE.read_text(encoding="utf-8"))
            resolved = {}
            for group in builder.GROUPS:
                data = json.loads((output / f"screens.{group}.json").read_text(encoding="utf-8"))
                self.assertEqual(data["group"], group)
                for entry in data["screens"]:
                    resolved[f"{entry['id']}-{entry['slug']}"] = (group, entry)
            self.assertEqual(set(resolved), {screen["id"] for screen in inventory["screens"]})
            for group, entry in resolved.values():
                self.assertTrue(entry["route"].startswith("/") and entry["route"].endswith(("/", "")), entry)
                self.assertNotIn("@", entry["route"])
                self.assertEqual(builder.MODULE_GROUP[entry["module"]], group)

            # The print route points at a closed revision, never the initial counting one.
            print_route = resolved["UI-125-pkm-opn-cetak"][1]["route"]
            self.assertFalse(print_route.endswith("/cetak/1/"), print_route)
            # Fixture files for the two upload states exist and are valid CSV.
            for name in lookup.FIXTURE_FILE_STATES.values():
                self.assertTrue((output / "fixtures" / name).read_text(encoding="utf-8").count("\n") >= 3)
