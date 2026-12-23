"""Turn the planned screen inventory into concrete capture-script screen lists.

Reads ``docs/dokumen-formal/screens.json`` (URL names, arguments, fixture tokens
and data states), resolves every screen against the seeded capture database and
writes one capture-script file per group to ``tools/dokumen-formal/out/``:

* ``screens.inti.json``      core, users, items, stock, reports, mobile
* ``screens.gudang.json``    receiving, procurement, distribution, allocation,
                             recall, expired, stock_opname
* ``screens.puskesmas.json`` puskesmas, lplpo

It also writes the synthetic CSV upload fixtures that two data states need into
``tools/dokumen-formal/out/fixtures/``.

The command guards like the seeder (capture database name, ``DOCUMENT_CAPTURE=1``,
``DEBUG``) and only reads the database. It fails with a clear message for
unknown tokens, unresolvable URLs, missing data states and unknown roles.
"""

import csv
import json
import secrets
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from apps.core import document_capture_lookup as lookup

from .seed_document_capture import check_guards

REPO_ROOT = Path(settings.BASE_DIR).parent
DEFAULT_SCREENS = REPO_ROOT / "docs" / "dokumen-formal" / "screens.json"
DEFAULT_OUTPUT = REPO_ROOT / "tools" / "dokumen-formal" / "out"
ACCOUNTS_FILE = REPO_ROOT / "tools" / "dokumen-formal" / "akun-contoh.json"

GROUPS = {
    "inti": ("core", "users", "items", "stock", "reports", "mobile"),
    "gudang": (
        "receiving", "procurement", "distribution", "allocation", "recall", "expired",
        "stock_opname",
    ),
    "puskesmas": ("puskesmas", "lplpo"),
}
MODULE_GROUP = {module: group for group, modules in GROUPS.items() for module in modules}
ROLE_ALIASES = {"ANON": "ANONYMOUS"}
# Optional per-screen fields that executors may add to screens.json; copied unchanged.
PASSTHROUGH_FIELDS = ("actions", "wait_for", "expect_status", "full_page")


def screen_name(raw_id, slug):
    """Return the screen number from an inventory id such as ``UI-001-login``."""
    suffix = f"-{slug}"
    if not raw_id.endswith(suffix):
        raise CommandError(f"screen id {raw_id!r} does not end with its slug {slug!r}")
    return raw_id[: -len(suffix)]


class Command(BaseCommand):
    help = (
        "Resolve docs/dokumen-formal/screens.json against the capture database and write "
        "per-group screen lists for tools/dokumen-formal/tangkap-layar.mjs. Requires a "
        "seeded database named ims_capture*, DOCUMENT_CAPTURE=1 and DEBUG=True."
    )

    def add_arguments(self, parser):
        parser.add_argument("--screens", default=str(DEFAULT_SCREENS), help="Screen inventory file.")
        parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT), help="Folder for the group files.")

    def handle(self, *args, **options):
        check_guards()
        screens_path = Path(options["screens"])
        output_dir = Path(options["output_dir"])
        inventory = self.read_json(screens_path, "screen inventory")
        accounts = self.read_json(ACCOUNTS_FILE, "accounts file")["roles"]
        screens = inventory.get("screens")
        if not screens:
            raise CommandError(f"{screens_path} has no screens")

        known_tokens = set(inventory.get("fixture_tokens", {}))
        grouped = {group: [] for group in GROUPS}
        errors = []
        for screen in screens:
            try:
                entry, group = self.build_entry(screen, accounts, known_tokens)
            except (CommandError, lookup.LookupFailure) as exc:
                errors.append(f"{screen.get('id', '?')}: {exc}")
                continue
            grouped[group].append(entry)
        if errors:
            raise CommandError(
                f"{len(errors)} screen(s) could not be resolved:\n  - " + "\n  - ".join(errors)
            )

        states = {state for screen in screens for state in screen.get("data_state", [])}
        self.check_database_states(states - set(lookup.FIXTURE_FILE_STATES))
        output_dir.mkdir(parents=True, exist_ok=True)
        fixtures = self.write_fixtures(output_dir / "fixtures", states)
        self.check_fixture_states(states, fixtures)

        for group, entries in grouped.items():
            path = output_dir / f"screens.{group}.json"
            path.write_text(
                json.dumps({"group": group, "screens": entries}, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            self.stdout.write(f"{group}: {len(entries)} screens -> {path}")
        self.stdout.write(self.style.SUCCESS(f"Resolved {len(screens)} screens."))

    # -- inventory ---------------------------------------------------------------

    def read_json(self, path, label):
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CommandError(f"cannot read {label} ({path}): {exc}") from exc

    def check_database_states(self, states):
        missing = lookup.missing_states(states)
        if missing:
            raise CommandError(
                "data states missing from the capture database: " + ", ".join(sorted(missing))
            )

    def check_fixture_states(self, states, fixtures):
        missing = [
            state for state in sorted(states & set(lookup.FIXTURE_FILE_STATES)) if not fixtures.get(state)
        ]
        if missing:
            raise CommandError("fixture files missing for data states: " + ", ".join(missing))

    def build_entry(self, screen, accounts, known_tokens):
        module = screen.get("module")
        group = MODULE_GROUP.get(module)
        if group is None:
            raise CommandError(f"module {module!r} belongs to no group (known: {sorted(MODULE_GROUP)})")
        role = ROLE_ALIASES.get(screen["role"], screen["role"])
        if role != "ANONYMOUS" and role not in accounts:
            raise CommandError(f"role {screen['role']!r} is not in akun-contoh.json")
        viewport = screen.get("viewport", {}).get("name", "desktop")
        states = frozenset(screen.get("data_state", []))

        arguments = {}
        for name, value in screen.get("args", {}).items():
            arguments[name] = self.resolve_value(value, states, known_tokens)
        for name, value in list(arguments.items()):
            override = lookup.ARGUMENT_RESOLVERS.get((screen["url_name"], name))
            if override:
                arguments[name] = override(value, arguments, states)
        try:
            route = reverse(screen["url_name"], kwargs=arguments)
        except NoReverseMatch as exc:
            raise CommandError(f"cannot reverse {screen['url_name']} with {arguments}: {exc}") from exc
        query = {
            key: self.resolve_value(value, states, known_tokens)
            for key, value in screen.get("query", {}).items()
        }
        if query:
            route = f"{route}?{urlencode(query)}"

        entry = {
            "id": screen_name(screen["id"], screen["slug"]),
            "slug": screen["slug"],
            "route": route,
            "role": role,
            "viewport": viewport,
            "description": screen.get("description", ""),
            "module": module,
            "title": screen.get("title", ""),
            "data_state": sorted(states),
            "chapters": screen.get("chapters", []),
            "highlights": [
                {"label": box["label"], "selector": box["selector"]} for box in screen.get("labels", [])
            ],
        }
        for key in PASSTHROUGH_FIELDS:
            if key in screen:
                entry[key] = screen[key]
        return entry, group

    def resolve_value(self, value, states, known_tokens):
        if isinstance(value, str) and value.startswith("@"):
            if value not in known_tokens:
                raise CommandError(
                    f"unknown fixture token {value} (inventory declares: {sorted(known_tokens)})"
                )
            return lookup.resolve_token(value, states)
        return value

    # -- upload fixtures -----------------------------------------------------------

    def write_fixtures(self, folder, states):
        """Write the synthetic CSV files that the used data states need; return {state: valid}."""
        writers = {
            "csv_pengguna_diunggah": (self.write_users_fixture, "users-import.csv"),
            "csv_penerimaan": (self.write_receiving_fixture, "receiving-import.csv"),
        }
        needed = [state for state in writers if state in states]
        if needed:
            folder.mkdir(parents=True, exist_ok=True)
        return {state: writers[state][0](folder / writers[state][1]) for state in needed}

    def write_users_fixture(self, path):
        from apps.users.csv_import import HEADERS, parse_user_csv

        # Throw-away passwords for the two fictional accounts; the accounts are never created.
        # The suffix satisfies the password policy (upper, lower, digit and symbol).
        def password():
            return f"{secrets.token_urlsafe(14)}-Aa1#"

        rows = [
            ("staf.baru1.contoh", "Staf Baru Satu (contoh)", "", "staf.baru1.contoh@example.org",
             "GUDANG", "", "true", password()),
            ("staf.baru2.contoh", "Staf Baru Dua (contoh)", "", "staf.baru2.contoh@example.org",
             "PUSKESMAS", "PKM-MELATI", "true", password()),
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(HEADERS)
            writer.writerows(rows)
        upload = SimpleUploadedFile(path.name, path.read_bytes(), content_type="text/csv")
        try:
            parse_user_csv(upload)
        except ValidationError as exc:
            raise CommandError(f"users import fixture is invalid: {'; '.join(exc.messages)}") from exc
        return True

    def write_receiving_fixture(self, path):
        from apps.core.stock_csv_import import read_stock_csv
        from apps.receiving.csv_import import APP_RECEIVING_CSV_HEADERS, prepare_receiving_csv
        from apps.users.models import User

        date = (timezone.localdate() - timedelta(days=2)).strftime("%d/%m/%Y")
        expiry = (timezone.localdate() + timedelta(days=700)).strftime("%d/%m/%Y")
        lines = [
            ("OBT-004", "600", "DEX-CSV01", "130"),
            ("OBT-009", "900", "VBK-CSV01", "92"),
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(APP_RECEIVING_CSV_HEADERS)
            for item_code, quantity, batch, price in lines:
                writer.writerow([
                    "CSV-CONTOH-01", "PROCUREMENT", date, "SUP-01", "DAK", "GUD-OBAT", item_code,
                    quantity, batch, expiry, price, "BA-CSV-001/2026",
                ])
        actor = User.objects.filter(username="gudang.contoh").first()
        if actor is None:
            raise CommandError("the seeded warehouse account is missing; seed the database first")
        upload = SimpleUploadedFile(path.name, path.read_bytes(), content_type="text/csv")
        try:
            rows = read_stock_csv(upload, APP_RECEIVING_CSV_HEADERS)
            # Validation only: the savepoint is rolled back so nothing is written.
            with transaction.atomic():
                prepare_receiving_csv(rows, actor)
                transaction.set_rollback(True)
        except (ValidationError, ValueError) as exc:
            messages = getattr(exc, "messages", [str(exc)])
            raise CommandError(f"receiving import fixture is invalid: {'; '.join(messages)}") from exc
        return True
