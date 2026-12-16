"""Seed synthetic demonstration data for formal documentation screenshots.

The command is a developer tool for producing guide, SOP and video material
from a throw-away database. It is guarded on three independent axes and is
never meant to run against a real database:

* the database name must start with ``ims_capture``;
* the environment variable ``DOCUMENT_CAPTURE=1`` must be set;
* ``DEBUG`` must be enabled.

It requires an empty (freshly migrated) database and refuses to run when any
user already exists; it is therefore not idempotent. To start over, drop and
recreate the capture database and migrate again (``tools/dokumen-formal/``
runner does this).

Stock and workflow state are produced through the apps' own services and
views (the Django test client is used to drive view-owned checkpoints), so the
append-only ledger, reservations and document-number ledger stay consistent.
All names are fictional; passwords come from ``DOCUMENT_CAPTURE_PASSWORD`` and
are never printed.
"""

import os
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

CAPTURE_DB_PREFIX = "ims_capture"
ENABLE_VARIABLE = "DOCUMENT_CAPTURE"
PASSWORD_VARIABLE = "DOCUMENT_CAPTURE_PASSWORD"
EMAIL_DOMAIN = "example.org"
SUFFIX = " (contoh)"
# Synthetic username that screen UI-003 shows as locked out, and the documentation-range
# source address the seeder fails its login from (RFC 5737).
LOCKOUT_USERNAME = "akun.terkunci.contoh"
LOCKOUT_SOURCE_ADDRESS = "203.0.113.77"
# A tiny valid one-page PDF used as the synthetic attachment.
MINIMAL_PDF = (
    b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\n"
    b"trailer<</Root 1 0 R>>\n%%EOF\n"
)

# Usernames per role. Keep in sync with tools/dokumen-formal/akun-contoh.json
# (a unit test compares both). No passwords live here or in the JSON file.
ACCOUNT_USERNAMES = {
    "ADMIN": "admin.contoh",
    "KEPALA": "kepala.contoh",
    "ADMIN_UMUM": "admin-umum.contoh",
    "GUDANG": "gudang.contoh",
    "GUDANG2": "gudang2.contoh",
    "AUDITOR": "auditor.contoh",
    "PUSKESMAS": "pkm-anggrek.contoh",
    "PUSKESMAS_MELATI": "pkm-melati.contoh",
    "PUSKESMAS_KENANGA": "pkm-kenanga.contoh",
    "PUSKESMAS_DAHLIA": "pkm-dahlia.contoh",
}


def check_guards(*, database_name=None, environ=None, debug=None):
    """Raise CommandError unless every capture guard holds."""
    database_name = (
        connection.settings_dict["NAME"] if database_name is None else database_name
    )
    environ = os.environ if environ is None else environ
    debug = settings.DEBUG if debug is None else debug
    problems = []
    if not str(database_name).startswith(CAPTURE_DB_PREFIX):
        problems.append(
            f"database name must start with '{CAPTURE_DB_PREFIX}' (got '{database_name}')"
        )
    if environ.get(ENABLE_VARIABLE) != "1":
        problems.append(f"environment variable {ENABLE_VARIABLE}=1 is not set")
    if not debug:
        problems.append("DEBUG is off; run with DJANGO_DEBUG=True")
    if not environ.get(PASSWORD_VARIABLE):
        problems.append(f"environment variable {PASSWORD_VARIABLE} is not set")
    if problems:
        raise CommandError(
            "Refusing to seed synthetic capture data: " + "; ".join(problems) + "."
        )


@dataclass(frozen=True)
class ItemSpec:
    code: str
    name: str
    unit: str
    category: str
    minimum_stock: int = 0
    essential: bool = False
    program: str = ""
    program_item: bool = False
    expiry: bool = True
    therapeutic: str = ""


UNITS = [
    ("TAB", "Tablet"),
    ("KAP", "Kapsul"),
    ("BTL", "Botol"),
    ("SAC", "Sachet"),
    ("AMP", "Ampul"),
    ("VIAL", "Vial"),
    ("BOX", "Boks"),
]
CATEGORIES = [
    ("TABLET", "Tablet", 10),
    ("KAPSUL", "Kapsul", 20),
    ("SIRUP", "Sirup dan Cairan", 30),
    ("INJEKSI", "Injeksi", 40),
    ("SERBUK", "Serbuk dan Sachet", 50),
    ("BMHP", "Bahan Medis Habis Pakai", 60),
]
FUNDING_SOURCES = [
    ("DAK", "Dana Alokasi Khusus"),
    ("DAU", "Dana Alokasi Umum"),
    ("APBD", "APBD Kabupaten"),
    ("HIBAH", "Hibah Program"),
]
PROGRAMS = [("TB", "Program Tuberkulosis"), ("KIA", "Program Kesehatan Ibu dan Anak")]
THERAPEUTIC_CLASSES = [
    ("ANALGESIK", "Analgesik dan Antipiretik"),
    ("ANTIBIOTIK", "Antibiotik"),
    ("KARDIOVASKULER", "Kardiovaskuler"),
    ("ANTIDIABETES", "Antidiabetes"),
    ("SALURAN-CERNA", "Saluran Cerna"),
    ("VITAMIN", "Vitamin dan Mineral"),
]
LOCATIONS = [
    ("GUD-OBAT", "Gudang Obat"),
    ("GUD-ALKES", "Gudang Alat dan Bahan Medis"),
    ("GUD-DINGIN", "Lemari Pendingin"),
]
SUPPLIERS = [
    ("SUP-01", "PT Farma Sentosa Contoh", "Jl. Contoh Raya No. 1", "021-5550101"),
    ("SUP-02", "PT Medika Nusantara Contoh", "Jl. Contoh Timur No. 2", "021-5550102"),
    ("SUP-03", "CV Alkes Mandiri Contoh", "Jl. Contoh Barat No. 3", "021-5550103"),
]
ITEMS = [
    ItemSpec("OBT-001", "Parasetamol 500 mg Tablet", "TAB", "TABLET", 2000, True, therapeutic="ANALGESIK"),
    ItemSpec("OBT-002", "Amoksisilin 500 mg Kapsul", "KAP", "KAPSUL", 1500, True, therapeutic="ANTIBIOTIK"),
    ItemSpec("OBT-003", "Parasetamol Sirup 120 mg/5 ml", "BTL", "SIRUP", 300, True, therapeutic="ANALGESIK"),
    ItemSpec("OBT-004", "Deksametason 0,5 mg Tablet", "TAB", "TABLET", 500),
    ItemSpec("OBT-005", "Amlodipin 5 mg Tablet", "TAB", "TABLET", 1000, True, therapeutic="KARDIOVASKULER"),
    ItemSpec("OBT-006", "Metformin 500 mg Tablet", "TAB", "TABLET", 1000, True, therapeutic="ANTIDIABETES"),
    ItemSpec("OBT-007", "Zinc 20 mg Tablet Dispersibel", "TAB", "TABLET", 1000, True, therapeutic="SALURAN-CERNA"),
    ItemSpec("OBT-008", "Oralit Serbuk", "SAC", "SERBUK", 1000, True, therapeutic="SALURAN-CERNA"),
    ItemSpec("OBT-009", "Vitamin B Kompleks Tablet", "TAB", "TABLET", 500, therapeutic="VITAMIN"),
    ItemSpec("INJ-001", "Seftriakson 1 g Injeksi", "VIAL", "INJEKSI", 200, True, therapeutic="ANTIBIOTIK"),
    ItemSpec("INJ-002", "Lidokain 2% Injeksi", "AMP", "INJEKSI", 100),
    # Minimum above the remaining stock, so the stock list shows one item below its minimum.
    ItemSpec("INJ-003", "Oksitosin 10 IU/ml Injeksi", "AMP", "INJEKSI", 150, True),
    ItemSpec("PRG-001", "OAT Kategori 1 (FDC) Paket", "BOX", "TABLET", 50, True, "TB", True),
    ItemSpec("PRG-002", "Tablet Tambah Darah 60 Tablet", "BTL", "TABLET", 200, True, "KIA", True, therapeutic="VITAMIN"),
    ItemSpec("BMH-001", "Sarung Tangan Nitril Ukuran M", "BOX", "BMHP", 100, expiry=False),
    ItemSpec("BMH-002", "Spuit Sekali Pakai 3 ml", "BOX", "BMHP", 100),
]
# Facility code, name, type. The first four Puskesmas get operator accounts.
FACILITIES = [
    ("PKM-ANGGREK", "Puskesmas Anggrek", "PUSKESMAS"),
    ("PKM-MELATI", "Puskesmas Melati", "PUSKESMAS"),
    ("PKM-KENANGA", "Puskesmas Kenanga", "PUSKESMAS"),
    ("PKM-DAHLIA", "Puskesmas Dahlia", "PUSKESMAS"),
    ("PKM-TERATAI", "Puskesmas Teratai", "PUSKESMAS"),
    ("RS-HARAPAN", "RSUD Harapan Contoh", "RS"),
    ("KLN-SEHAT", "Klinik Sehat Contoh", "CLINIC"),
]


class Command(BaseCommand):
    help = (
        "Seed fictional data for documentation screenshots. Requires a database "
        "named ims_capture*, DOCUMENT_CAPTURE=1 and DEBUG=True; needs an empty database."
    )

    def handle(self, *args, **options):
        check_guards()
        from apps.users.models import User

        if User.objects.exists():
            raise CommandError(
                "The capture database is not empty (users exist). Recreate the "
                "database and migrate again; this command is not idempotent."
            )
        self.password = os.environ[PASSWORD_VARIABLE]
        today = timezone.localdate()
        self.today = today
        self.year = today.year
        self._clients = {}
        # Seeding drives many POST checkpoints from one process; the per-user
        # rate limits are meant for people, not for this tool.
        with override_settings(RATELIMIT_ENABLE=False):
            with transaction.atomic():
                self.seed_settings()
                self.seed_lookups()
                self.seed_users()
                self.seed_items()
            self.seed_receivings()
            self.seed_receiving_attachment_and_cancellation()
            self.seed_procurement()
            self.seed_planned_receipt()
            self.seed_distributions()
            self.seed_allocations()
            self.seed_recalls()
            self.seed_expired()
            self.seed_transfers()
            self.seed_puskesmas()
            self.seed_opnames()
            self.seed_puskesmas_extras()
            self.seed_delegation()
            self.seed_login_lockout()
        self.stdout.write(self.style.SUCCESS("Synthetic capture data created."))

    # -- helpers ---------------------------------------------------------

    def ago(self, days):
        """A date `days` before today, never earlier than January 1 of this year."""
        return max(self.today - timedelta(days=days), date(self.year, 1, 1))

    def ahead(self, days):
        return self.today + timedelta(days=days)

    def client_for(self, user):
        client = self._clients.get(user.pk)
        if client is None:
            client = Client(SERVER_NAME="localhost", raise_request_exception=True)
            client.force_login(
                user, backend="django.contrib.auth.backends.ModelBackend"
            )
            self._clients[user.pk] = client
        return client

    def post(self, user, route, *args, data=None):
        """POST a view-owned workflow checkpoint as `user` through the real view."""
        response = self.client_for(user).post(
            reverse(route, args=args), data or {}, secure=True
        )
        if response.status_code >= 400:
            raise CommandError(
                f"{route} returned HTTP {response.status_code} for {user.username}"
            )
        return response

    def expect(self, instance, **fields):
        instance.refresh_from_db()
        for name, value in fields.items():
            if getattr(instance, name) != value:
                raise CommandError(
                    f"Unexpected state: {type(instance).__name__} #{instance.pk} "
                    f"{name}={getattr(instance, name)!r}, wanted {value!r}"
                )

    # -- stage 1: settings, lookups, users, items --------------------------

    def seed_settings(self):
        from apps.core.models import SystemSettings

        system_settings = SystemSettings.get_settings()
        system_settings.platform_label = "Sistem Informasi Persediaan"
        system_settings.facility_name = "UPTD Instalasi Farmasi (contoh)"
        system_settings.facility_address = "Jl. Contoh Raya No. 10, Kabupaten Contoh"
        system_settings.facility_phone = "021-5550100"
        system_settings.header_title = "PEMERINTAH KABUPATEN CONTOH"
        system_settings.save()

    def seed_lookups(self):
        from apps.items.models import (
            Category,
            Facility,
            FundingSource,
            Location,
            Program,
            Supplier,
            TherapeuticClass,
            Unit,
        )

        for code, name in UNITS:
            Unit.objects.create(code=code, name=name)
        for code, name, order in CATEGORIES:
            Category.objects.create(code=code, name=name, sort_order=order)
        for code, name in FUNDING_SOURCES:
            FundingSource.objects.create(code=code, name=name)
        for code, name in PROGRAMS:
            Program.objects.create(code=code, name=name)
        for code, name in THERAPEUTIC_CLASSES:
            TherapeuticClass.objects.create(code=code, name=name)
        for code, name in LOCATIONS:
            Location.objects.create(code=code, name=name)
        for code, name, address, phone in SUPPLIERS:
            Supplier.objects.create(
                code=code,
                name=name,
                address=address,
                phone=phone,
                email=f"{code.lower()}@{EMAIL_DOMAIN}",
            )
        for code, name, facility_type in FACILITIES:
            Facility.objects.create(
                code=code,
                name=name,
                facility_type=facility_type,
                address="Jl. Contoh No. 1, Kabupaten Contoh",
                phone="021-5550199",
            )

    def seed_users(self):
        from apps.items.models import Facility
        from apps.users.access import ensure_default_module_access
        from apps.users.models import User

        specs = [
            ("ADMIN", "Admin Sistem"),
            ("KEPALA", "Kepala Instalasi"),
            ("ADMIN_UMUM", "Admin Umum"),
            ("GUDANG", "Petugas Gudang"),
            ("AUDITOR", "Auditor Internal"),
        ]
        self.users = {}
        for role, label in specs:
            username = ACCOUNT_USERNAMES[role]
            kwargs = dict(
                email=f"{username}@{EMAIL_DOMAIN}",
                full_name=f"{label}{SUFFIX}",
            )
            if role == "ADMIN":
                user = User.objects.create_superuser(
                    username=username, password=self.password, **kwargs
                )
            else:
                user = User.objects.create_user(
                    username=username, password=self.password, role=role, **kwargs
                )
            ensure_default_module_access(user)
            self.users[role] = user
        # A second warehouse officer: independent preparer/verifier pairs.
        second = User.objects.create_user(
            username=ACCOUNT_USERNAMES["GUDANG2"],
            password=self.password,
            role="GUDANG",
            email=f"{ACCOUNT_USERNAMES['GUDANG2']}@{EMAIL_DOMAIN}",
            full_name=f"Petugas Gudang Kedua{SUFFIX}",
        )
        ensure_default_module_access(second)
        self.users["GUDANG2"] = second
        # One Puskesmas operator per first four Puskesmas.
        self.operators = {}
        for code, key in [
            ("PKM-ANGGREK", "PUSKESMAS"),
            ("PKM-MELATI", "PUSKESMAS_MELATI"),
            ("PKM-KENANGA", "PUSKESMAS_KENANGA"),
            ("PKM-DAHLIA", "PUSKESMAS_DAHLIA"),
        ]:
            facility = Facility.objects.get(code=code)
            operator = User.objects.create_user(
                username=ACCOUNT_USERNAMES[key],
                password=self.password,
                role="PUSKESMAS",
                facility=facility,
                email=f"{ACCOUNT_USERNAMES[key]}@{EMAIL_DOMAIN}",
                full_name=f"Operator {facility.name}{SUFFIX}",
            )
            ensure_default_module_access(operator)
            self.operators[code] = operator
        self.users["PUSKESMAS"] = self.operators["PKM-ANGGREK"]

    def seed_items(self):
        from apps.items.models import (
            Category,
            Item,
            Program,
            TherapeuticClass,
            Unit,
        )

        self.items = {}
        for spec in ITEMS:
            item = Item.objects.create(
                kode_barang=spec.code,
                nama_barang=spec.name,
                satuan=Unit.objects.get(code=spec.unit),
                kategori=Category.objects.get(code=spec.category),
                minimum_stock=spec.minimum_stock,
                is_essential=spec.essential,
                is_program_item=spec.program_item,
                program=Program.objects.get(code=spec.program) if spec.program else None,
                requires_expiry_date=spec.expiry,
            )
            if spec.therapeutic:
                item.therapeutic_classes.add(
                    TherapeuticClass.objects.get(code=spec.therapeutic)
                )
            self.items[spec.code] = item

    # -- stage 2: receivings -------------------------------------------------

    def seed_receivings(self):
        """Post VERIFIED receivings through the shared CSV validation/posting service."""
        from apps.receiving.csv_import import (
            post_receiving_csv,
            prepare_receiving_csv,
        )

        gudang = self.users["GUDANG"]

        def fmt(value):
            return value.strftime("%d/%m/%Y")

        # (group, type, days ago, supplier, funding, location, paper ref, lines)
        # line: (item, quantity, batch, expiry days from today or None, price)
        documents = [
            ("DOK-R1", "PROCUREMENT", 160, "SUP-01", "DAK", "GUD-OBAT", "BA-001/2026", [
                ("OBT-001", 6000, "PCT-A01", 300, 150),
                ("OBT-002", 4000, "AMX-A01", 240, 420),
                ("OBT-005", 3000, "AML-A01", 400, 210),
                ("OBT-006", 3500, "MET-A01", 380, 180),
                ("OBT-009", 600, "VBK-OLD", -25, 90),
                ("OBT-009", 1200, "VBK-A02", 45, 95),
            ]),
            ("DOK-R2", "PROCUREMENT", 120, "SUP-02", "DAU", "GUD-OBAT", "BA-002/2026", [
                ("OBT-003", 700, "SIR-A01", 55, 6500),
                ("OBT-003", 500, "SIR-A02", 380, 6600),
                ("OBT-007", 5000, "ZNC-A01", 330, 350),
                ("OBT-008", 4000, "ORL-A01", 360, 1100),
                ("OBT-004", 1800, "DEX-A01", 280, 130),
            ]),
            ("DOK-R3", "GRANT", 100, None, "HIBAH", "GUD-OBAT", "HB-001/2026", [
                ("PRG-001", 90, "OAT-H01", 420, 185000),
                ("PRG-002", 600, "TTD-H01", 500, 8500),
            ]),
            ("DOK-R4", "PROCUREMENT", 70, "SUP-02", "DAK", "GUD-DINGIN", "BA-003/2026", [
                ("INJ-001", 900, "CFT-A01", 330, 9800),
                ("INJ-002", 450, "LDK-A01", 290, 2900),
                ("INJ-003", 180, "OKS-A01", 120, 8700),
            ]),
            ("DOK-R5", "PROCUREMENT", 45, "SUP-03", "APBD", "GUD-ALKES", "BA-004/2026", [
                ("BMH-001", 400, "SRG-A01", None, 62000),
                ("BMH-002", 350, "SPT-A01", 600, 48000),
            ]),
            ("DOK-R6", "PROCUREMENT", 20, "SUP-01", "DAU", "GUD-OBAT", "BA-005/2026", [
                ("OBT-001", 3000, "PCT-B02", 520, 160),
                ("OBT-002", 1500, "AMX-B02", 480, 430),
            ]),
        ]
        self.receivings = []
        for group, rtype, days, supplier, funding, location, paper, lines in documents:
            rows = []
            for index, (code, qty, batch, expiry_days, price) in enumerate(lines, start=2):
                rows.append((index, {
                    "import_group": group,
                    "paper_reference": paper,
                    "receiving_type": rtype,
                    "receiving_date": fmt(self.ago(days)),
                    "supplier_code": supplier or "",
                    "sumber_dana_code": funding,
                    "location_code": location,
                    "item_code": code,
                    "quantity": str(qty),
                    "batch_lot": batch,
                    "expiry_date": fmt(self.ahead(expiry_days)) if expiry_days is not None else "",
                    "unit_price": str(price),
                }))
            with transaction.atomic():
                receipts = prepare_receiving_csv(rows, gudang)
                post_receiving_csv(receipts, gudang)
            self.receivings.extend(r.document for r in receipts)

    def seed_receiving_attachment_and_cancellation(self):
        """One supporting document on the grant receiving, plus one cancelled receiving."""
        from django.core.files.base import ContentFile

        from apps.receiving.csv_import import post_receiving_csv, prepare_receiving_csv
        from apps.receiving.models import Receiving, ReceivingDocument

        grant = Receiving.objects.get(import_group="DOK-R3")
        document = ReceivingDocument(
            receiving=grant,
            file_name="surat-hibah-contoh.pdf",
            file_type="application/pdf",
        )
        document.file.save("surat-hibah-contoh.pdf", ContentFile(MINIMAL_PDF), save=False)
        document.save()

        # A small receiving that is cancelled through the real correction view
        # (stock reversal and voided document number), so the list shows the status.
        gudang = self.users["GUDANG"]
        rows = [(2, {
            "import_group": "DOK-R7",
            "paper_reference": "BA-006/2026",
            "receiving_type": "PROCUREMENT",
            "receiving_date": self.ago(30).strftime("%d/%m/%Y"),
            "supplier_code": "SUP-03",
            "sumber_dana_code": "APBD",
            "location_code": "GUD-ALKES",
            "item_code": "BMH-002",
            "quantity": "20",
            "batch_lot": "SPT-X07",
            "expiry_date": self.ahead(500).strftime("%d/%m/%Y"),
            "unit_price": "48000",
        })]
        with transaction.atomic():
            receipts = prepare_receiving_csv(rows, gudang)
            post_receiving_csv(receipts, gudang)
        wrong = Receiving.objects.get(import_group="DOK-R7")
        self.post(
            self.users["KEPALA"],
            "receiving:receiving_delete",
            wrong.pk,
            data={"cancel_reason": "Salah input jumlah barang; dibatalkan dan dicatat ulang."},
        )
        self.expect(wrong, status=Receiving.Status.CANCELLED)

    # -- stock helpers -----------------------------------------------------------

    def fefo_stock(self, code, quantity, *, location=None, min_days=1):
        """First stock layer for the item that can cover `quantity` (FEFO order)."""
        from django.db.models import F

        from apps.stock.models import Stock

        queryset = Stock.objects.filter(item=self.items[code], quantity__gt=F("reserved"))
        queryset = queryset.exclude(expiry_date__lt=self.today + timedelta(days=min_days))
        if location:
            queryset = queryset.filter(location__code=location)
        for stock in queryset.order_by("expiry_date", "pk"):
            if stock.available_quantity >= Decimal(quantity):
                return stock
        raise CommandError(f"No stock layer with {quantity} available for {code}")

    # -- stage 3: procurement contracts (SPJ) ----------------------------------

    def seed_procurement(self):
        from apps.items.models import FundingSource, Supplier
        from apps.procurement import services
        from apps.procurement.models import (
            ProcurementAmendment,
            ProcurementAmendmentLine,
            ProcurementContract,
            ProcurementContractLine,
        )

        admin_umum = self.users["ADMIN_UMUM"]
        kepala = self.users["KEPALA"]

        def contract(supplier, funding, days, lines, note):
            doc = ProcurementContract.objects.create(
                contract_date=self.ago(days),
                supplier=Supplier.objects.get(code=supplier),
                sumber_dana=FundingSource.objects.get(code=funding),
                notes=note,
                created_by=admin_umum,
                external_document_number=f"EXT-{supplier[-2:]}-{days}",
            )
            for code, qty, price in lines:
                ProcurementContractLine.objects.create(
                    contract=doc,
                    item=self.items[code],
                    original_quantity=Decimal(qty),
                    original_unit_price=Decimal(price),
                )
            return doc

        # Draft: no number issued yet.
        self.contract_draft = contract(
            "SUP-01", "DAK", 6,
            [("OBT-001", 4000, 155), ("OBT-005", 2000, 215)],
            "Pengadaan obat tablet triwulan berikutnya (draf).",
        )
        # Submitted: waiting for approval by the head of the installation.
        self.contract_submitted = contract(
            "SUP-02", "DAU", 12,
            [("OBT-007", 4000, 360), ("OBT-008", 3000, 1150)],
            "Pengadaan zinc dan oralit.",
        )
        services.submit_contract(self.contract_submitted, admin_umum)
        # Approved: creates the planned receiving automatically.
        self.contract_approved = contract(
            "SUP-03", "APBD", 30,
            [("BMH-001", 300, 63000), ("BMH-002", 250, 49000)],
            "Pengadaan bahan medis habis pakai.",
        )
        services.submit_contract(self.contract_approved, admin_umum)
        services.approve_contract(self.contract_approved, kepala)
        amendment = ProcurementAmendment.objects.create(
            contract=self.contract_approved,
            amendment_date=self.ago(3),
            notes="Penyesuaian jumlah spuit sesuai kebutuhan.",
            created_by=admin_umum,
        )
        line = self.contract_approved.lines.get(item=self.items["BMH-002"])
        ProcurementAmendmentLine.objects.create(
            amendment=amendment,
            contract_line=line,
            revised_quantity=Decimal("200"),
            revised_unit_price=Decimal("49000"),
        )
        services.submit_amendment(amendment, admin_umum)
        self.amendment_submitted = amendment
        # Approved with an untouched receiving plan (two open lines).
        open_contract = contract(
            "SUP-02", "DAU", 9,
            [("OBT-004", 1000, 140), ("OBT-009", 800, 92)],
            "Pengadaan deksametason dan vitamin B kompleks.",
        )
        services.submit_contract(open_contract, admin_umum)
        services.approve_contract(open_contract, kepala)
        self.contract_open = open_contract
        # Cancelled with reason.
        cancelled = contract(
            "SUP-01", "DAK", 40,
            [("OBT-004", 1000, 140)],
            "Pengadaan dibatalkan karena duplikasi.",
        )
        services.submit_contract(cancelled, admin_umum)
        services.cancel_contract(cancelled, admin_umum, "Dibatalkan karena duplikasi dengan SPJ lain.")
        self.contract_cancelled = cancelled

    def seed_planned_receipt(self):
        """Receive part of the approved SPJ plan through the real planned-receipt view."""
        from apps.items.models import Location
        from apps.receiving.models import Receiving

        gudang = self.users["GUDANG"]
        plan = Receiving.objects.get(contract=self.contract_approved)
        order_item = plan.order_items.filter(item=self.items["BMH-001"]).get()
        location = Location.objects.get(code="GUD-ALKES")
        self.post(
            gudang,
            "receiving:receiving_plan_receive",
            plan.pk,
            data={
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "0",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-order_item": str(order_item.pk),
                "items-0-quantity": "120",
                "items-0-batch_lot": "SRG-PLN-01",
                "items-0-expiry_date": "",
                "items-0-unit_price": "63000",
                "items-0-location": str(location.pk),
            },
        )
        self.expect(plan, status=Receiving.Status.PARTIAL)
        self.planned_receiving = plan

    # -- stage 4: distributions ------------------------------------------------

    def make_distribution(self, facility_code, lines, *, days=0, notes="", program=""):
        from apps.distribution.models import (
            Distribution,
            DistributionItem,
        )
        from apps.distribution.services import assign_default_distribution_staff
        from apps.items.models import Facility

        gudang = self.users["GUDANG"]
        distribution = Distribution.objects.create(
            distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
            request_date=self.ago(days),
            facility=Facility.objects.get(code=facility_code),
            program=program,
            created_by=gudang,
            notes=notes,
        )
        for code, quantity in lines:
            stock = self.fefo_stock(code, quantity)
            DistributionItem.objects.create(
                distribution=distribution,
                item=self.items[code],
                quantity_requested=Decimal(quantity),
                quantity_approved=Decimal(quantity),
                stock=stock,
            )
        assign_default_distribution_staff(distribution, gudang)
        assign_default_distribution_staff(distribution, self.users["GUDANG2"])
        return distribution

    def advance_distribution(self, distribution, target):
        """Move a draft distribution to `target` using the distribution services."""
        from apps.distribution import services
        from apps.distribution.models import Distribution

        status = Distribution.Status
        gudang, kepala = self.users["GUDANG"], self.users["KEPALA"]
        order = [status.DRAFT, status.PREPARED, status.SUBMITTED, status.VERIFIED, status.DISTRIBUTED]
        steps = {
            status.PREPARED: lambda d: services.execute_distribution_preparation(d),
            status.SUBMITTED: lambda d: services.execute_distribution_submission(d, gudang),
            status.VERIFIED: lambda d: services.execute_distribution_verification(d, kepala),
            status.DISTRIBUTED: lambda d: services.execute_stock_distribution(d, kepala),
        }
        if target == status.REJECTED:
            self.advance_distribution(distribution, status.SUBMITTED)
            distribution.refresh_from_db()
            services.execute_distribution_rejection(distribution)
        else:
            for step in order[1 : order.index(target) + 1]:
                distribution.refresh_from_db()
                steps[step](distribution)
        distribution.refresh_from_db()
        self.expect(distribution, status=target)
        return distribution

    def seed_distributions(self):
        from apps.distribution.models import Distribution

        status = Distribution.Status
        self.distributions = {}
        plan = [
            ("draft", "PKM-ANGGREK", [("OBT-001", 500), ("OBT-008", 300)], status.DRAFT, 2, "Permintaan khusus kegiatan posyandu."),
            ("prepared", "PKM-MELATI", [("OBT-002", 400)], status.PREPARED, 4, "Siap diajukan ke Kepala Instalasi."),
            ("submitted", "RS-HARAPAN", [("INJ-001", 60), ("INJ-002", 40)], status.SUBMITTED, 5, "Permintaan injeksi rumah sakit."),
            ("verified", "KLN-SEHAT", [("OBT-005", 300), ("OBT-006", 300)], status.VERIFIED, 7, "Menunggu pengiriman."),
            ("rejected", "PKM-KENANGA", [("OBT-004", 200)], status.REJECTED, 9, "Ditolak: jumlah melebihi kebutuhan."),
            ("done_anggrek", "PKM-ANGGREK", [("OBT-001", 800), ("OBT-002", 600), ("OBT-007", 500), ("OBT-008", 400)], status.DISTRIBUTED, 15, "Distribusi rutin."),
            ("done_melati", "PKM-MELATI", [("OBT-001", 600), ("OBT-005", 400), ("OBT-006", 400)], status.DISTRIBUTED, 14, "Distribusi rutin."),
            ("done_kenanga", "PKM-KENANGA", [("OBT-003", 80), ("OBT-007", 300)], status.DISTRIBUTED, 13, "Distribusi rutin."),
            ("done_rs", "RS-HARAPAN", [("INJ-003", 60), ("BMH-001", 40)], status.DISTRIBUTED, 11, "Distribusi ke rumah sakit."),
        ]
        for key, facility, lines, target, days, notes in plan:
            distribution = self.make_distribution(facility, lines, days=days, notes=notes)
            if target != status.DRAFT:
                self.advance_distribution(distribution, target)
            self.distributions[key] = distribution

    # -- stage 5: allocations ----------------------------------------------------

    def make_allocation(self, title, rows, facility_codes, *, days, reference=""):
        """rows: [(item code, {facility code: quantity})]."""
        from apps.allocation.models import (
            Allocation,
            AllocationFacility,
            AllocationItem,
            AllocationItemFacility,
            AllocationStaffAssignment,
        )
        from apps.items.models import Facility

        gudang = self.users["GUDANG"]
        allocation = Allocation.objects.create(
            title=title,
            referensi=reference,
            allocation_date=self.ago(days),
            created_by=gudang,
            notes="Alokasi program (data contoh).",
        )
        facilities = {c: Facility.objects.get(code=c) for c in facility_codes}
        for facility in facilities.values():
            AllocationFacility.objects.create(allocation=allocation, facility=facility)
        for user in (gudang, self.users["GUDANG2"]):
            AllocationStaffAssignment.objects.create(allocation=allocation, user=user)
        for code, per_facility in rows:
            total = sum(per_facility.values())
            stock = self.fefo_stock(code, total)
            allocation_item = AllocationItem.objects.create(
                allocation=allocation,
                item=self.items[code],
                stock=stock,
                total_qty_available=stock.available_quantity,
            )
            for facility_code, quantity in per_facility.items():
                AllocationItemFacility.objects.create(
                    allocation_item=allocation_item,
                    facility=facilities[facility_code],
                    qty_allocated=Decimal(quantity),
                )
        return allocation

    def seed_allocations(self):
        from apps.allocation import services
        from apps.allocation.models import Allocation

        gudang, kepala = self.users["GUDANG"], self.users["KEPALA"]
        pkm = ["PKM-ANGGREK", "PKM-MELATI", "PKM-KENANGA"]
        self.allocations = {}

        self.allocations["draft"] = self.make_allocation(
            "Alokasi Tablet Tambah Darah Triwulan IV",
            [("PRG-002", {"PKM-ANGGREK": 60, "PKM-MELATI": 60, "PKM-KENANGA": 50})],
            pkm, days=3, reference="SP-004/2026",
        )
        submitted = self.make_allocation(
            "Alokasi OAT Kategori 1 Semester II",
            [("PRG-001", {"PKM-ANGGREK": 10, "PKM-MELATI": 8})],
            pkm[:2], days=6, reference="SP-003/2026",
        )
        services.execute_allocation_submission(submitted, gudang)
        self.allocations["submitted"] = submitted

        approved = self.make_allocation(
            "Alokasi Parasetamol dan Zinc Musim Penyakit",
            [("OBT-001", {"PKM-ANGGREK": 400, "PKM-MELATI": 300}), ("OBT-007", {"PKM-ANGGREK": 300, "PKM-MELATI": 200})],
            pkm[:2], days=9, reference="SP-002/2026",
        )
        services.execute_allocation_submission(approved, gudang)
        services.execute_allocation_approval(approved, kepala)
        self.allocations["approved"] = approved

        partial = self.make_allocation(
            "Alokasi Amlodipin dan Metformin Program Penyakit Tidak Menular",
            [("OBT-005", {"PKM-ANGGREK": 300, "PKM-MELATI": 300, "PKM-KENANGA": 200}), ("OBT-006", {"PKM-ANGGREK": 300, "PKM-MELATI": 300, "PKM-KENANGA": 200})],
            pkm, days=12, reference="SP-001/2026",
        )
        services.execute_allocation_submission(partial, gudang)
        services.execute_allocation_approval(partial, kepala)
        first = partial.distributions.order_by("pk").first()
        services.execute_distribution_preparation(first, gudang)
        services.execute_distribution_delivery(first, kepala, partial)
        partial.refresh_from_db()
        self.expect(partial, status=Allocation.Status.PARTIALLY_FULFILLED)
        self.allocations["partial"] = partial

        done = self.make_allocation(
            "Alokasi Oralit Penanggulangan Diare",
            [("OBT-008", {"PKM-ANGGREK": 400, "PKM-KENANGA": 300})],
            ["PKM-ANGGREK", "PKM-KENANGA"], days=18, reference="SP-000/2026",
        )
        services.execute_allocation_submission(done, gudang)
        services.execute_allocation_approval(done, kepala)
        for distribution in list(done.distributions.order_by("pk")):
            services.execute_distribution_preparation(distribution, gudang)
            services.execute_distribution_delivery(distribution, kepala, done)
        done.refresh_from_db()
        self.expect(done, status=Allocation.Status.FULFILLED)
        self.allocations["done"] = done

    # -- stage 6: recall, expired, location transfers ------------------------------

    def seed_recalls(self):
        """Recall to supplier. Verification posts the stock deduction through the view."""
        from apps.items.models import Supplier
        from apps.recall.models import Recall, RecallItem

        gudang, kepala = self.users["GUDANG"], self.users["KEPALA"]
        self.recalls = {}
        plan = [
            ("draft", "SUP-01", "OBT-002", 60, 4, "Persiapan penarikan batch oleh pemasok.", None),
            ("submitted", "SUP-02", "OBT-003", 40, 6, "Kemasan botol bocor pada beberapa unit.", None),
            ("verified", "SUP-01", "OBT-001", 150, 10, "Hasil uji mutu tidak memenuhi syarat.", "verify"),
            ("completed", "SUP-02", "OBT-008", 120, 16, "Sachet rusak saat penyimpanan.", "complete"),
        ]
        for key, supplier, code, quantity, days, reason, upto in plan:
            recall = Recall.objects.create(
                recall_date=self.ago(days),
                supplier=Supplier.objects.get(code=supplier),
                created_by=gudang,
                notes=reason,
            )
            RecallItem.objects.create(
                recall=recall,
                item=self.items[code],
                stock=self.fefo_stock(code, quantity),
                quantity=Decimal(quantity),
                notes=reason,
            )
            if key != "draft":
                self.post(gudang, "recall:recall_submit", recall.pk)
            if upto in {"verify", "complete"}:
                self.post(kepala, "recall:recall_verify", recall.pk)
            if upto == "complete":
                self.post(kepala, "recall:recall_complete", recall.pk)
            expected = {
                "draft": Recall.Status.DRAFT,
                "submitted": Recall.Status.SUBMITTED,
                "verified": Recall.Status.VERIFIED,
                "completed": Recall.Status.COMPLETED,
            }[key]
            self.expect(recall, status=expected)
            self.recalls[key] = recall

    def seed_expired(self):
        """Disposal documents for the expired batch received earlier."""
        from apps.expired.models import Expired, ExpiredItem
        from apps.stock.models import Stock

        gudang, kepala = self.users["GUDANG"], self.users["KEPALA"]
        expired_stock = Stock.objects.get(item=self.items["OBT-009"], batch_lot="VBK-OLD")
        self.expired_docs = {}
        for key, days, quantity, note in [
            ("draft", 1, 100, "Batch kedaluwarsa menunggu pengajuan."),
            ("submitted", 3, 100, "Batch kedaluwarsa diajukan untuk pemusnahan."),
            ("verified", 6, 100, "Batch kedaluwarsa terverifikasi."),
            ("disposed", 9, 100, "Pemusnahan selesai dengan berita acara."),
        ]:
            doc = Expired.objects.create(
                report_date=self.ago(days), created_by=gudang, notes=note
            )
            ExpiredItem.objects.create(
                expired=doc, item=expired_stock.item, stock=expired_stock,
                quantity=Decimal(quantity), notes=note,
            )
            if key != "draft":
                self.post(gudang, "expired:expired_submit", doc.pk)
            if key in {"verified", "disposed"}:
                self.post(kepala, "expired:expired_verify", doc.pk)
            if key == "disposed":
                self.post(gudang, "expired:expired_dispose", doc.pk)
            expected = {
                "draft": Expired.Status.DRAFT,
                "submitted": Expired.Status.SUBMITTED,
                "verified": Expired.Status.VERIFIED,
                "disposed": Expired.Status.DISPOSED,
            }[key]
            self.expect(doc, status=expected)
            self.expired_docs[key] = doc

    def seed_transfers(self):
        """Location transfers created and completed through the real views."""
        from apps.items.models import Location
        from apps.stock.models import StockTransfer

        gudang = self.users["GUDANG"]
        source = Location.objects.get(code="GUD-OBAT")
        destination = Location.objects.get(code="GUD-DINGIN")
        self.transfers = {}
        for key, days, code, batch, quantity in [
            ("draft", 1, "OBT-003", "SIR-A02", 50),
            ("completed", 8, "OBT-003", "SIR-A02", 100),
        ]:
            from apps.stock.models import Stock

            stock = Stock.objects.get(item=self.items[code], batch_lot=batch, location=source)
            response = self.post(
                gudang,
                "stock:transfer_create",
                data={
                    "transfer_date": self.ago(days).isoformat(),
                    "source_location": source.pk,
                    "destination_location": destination.pk,
                    "notes": "Pemindahan ke lemari pendingin.",
                    "stock_id": [str(stock.pk)],
                    "quantity": [str(quantity)],
                },
            )
            transfer = StockTransfer.objects.order_by("-pk").first()
            if transfer is None or transfer.status != StockTransfer.Status.DRAFT:
                raise CommandError("Stock transfer draft was not created.")
            if key == "completed":
                self.post(gudang, "stock:transfer_complete", transfer.pk)
                self.expect(transfer, status=StockTransfer.Status.COMPLETED)
            self.transfers[key] = transfer

    # -- stage 7: Puskesmas (subunits, opening inventory, receipts, consumption, LPLPO, requests)

    def seed_puskesmas(self):
        from apps.items.models import Facility

        self.facilities = {f.code: f for f in Facility.objects.all()}
        self.seed_subunits()
        self.seed_openings()
        self.seed_receipts()
        self.seed_consumptions()
        self.seed_lplpo()
        self.seed_requests()

    def seed_subunits(self):
        from apps.puskesmas.models import PuskesmasSubunit

        self.subunits = {}
        plan = {
            "PKM-ANGGREK": [
                ("Poli Umum", "TREATMENT_ROOM"),
                ("Poli Gigi", "TREATMENT_ROOM"),
                ("Pustu Anggrek I", "HELPER_SITE"),
            ],
            "PKM-MELATI": [("Poli Umum", "TREATMENT_ROOM"), ("Pustu Melati I", "HELPER_SITE")],
            "PKM-KENANGA": [("Poli Umum", "TREATMENT_ROOM")],
        }
        for code, rows in plan.items():
            self.subunits[code] = [
                PuskesmasSubunit.objects.create(
                    facility=self.facilities[code], name=name, subunit_type=kind, sort_order=index
                )
                for index, (name, kind) in enumerate(rows)
            ]

    def opening_rows(self, scale=1):
        """Manual opening lines with explicit batch, expiry, price and provenance note."""
        from apps.items.models import FundingSource

        funding = FundingSource.objects.get(code="DAK")
        spec = [
            ("OBT-001", 1200, "PKM-PCT-01", 200, "140"),
            ("OBT-002", 800, "PKM-AMX-01", 220, "400"),
            ("OBT-005", 600, "PKM-AML-01", 260, "200"),
            ("OBT-006", 600, "PKM-MET-01", 250, "170"),
            ("OBT-007", 400, "PKM-ZNC-01", 240, "340"),
            ("OBT-008", 500, "PKM-ORL-01", 280, "1050"),
            ("BMH-001", 20, "PKM-SRG-01", None, "60000"),
        ]
        rows = []
        for index, (code, quantity, batch, expiry_days, price) in enumerate(spec, start=1):
            rows.append(dict(
                line_key=f"MANUAL-{index:03d}",
                item=self.items[code],
                quantity=Decimal(quantity * scale),
                unit_price=Decimal(price),
                batch_lot=batch,
                expiry_date=self.ahead(expiry_days) if expiry_days else None,
                sumber_dana=funding,
                source_document_number="",
                provenance_note="Saldo awal sesuai berita acara stok Januari (data contoh).",
            ))
        return rows

    def seed_openings(self):
        from apps.puskesmas.inventory import (
            prepare_opening,
            review_opening,
            submit_opening,
        )

        gudang = self.users["GUDANG"]
        self.openings = {}
        plan = [
            ("PKM-ANGGREK", "POSTED", 1),
            ("PKM-MELATI", "POSTED", 1),
            ("PKM-KENANGA", "SUBMITTED", 1),
            ("PKM-DAHLIA", "REJECTED", 1),
        ]
        for code, target, scale in plan:
            operator = self.operators[code]
            opening = prepare_opening(
                user=operator,
                facility_id=self.facilities[code].pk,
                year=self.year,
                reference=f"BA-SALDO-{code[-3:]}/{self.year}",
                notes="Saldo awal persediaan Puskesmas (data contoh).",
                rows=self.opening_rows(scale),
            )
            opening = submit_opening(user=operator, opening_id=opening.pk, digest=opening.digest)
            if target == "POSTED":
                opening = review_opening(user=gudang, opening_id=opening.pk, digest=opening.digest)
            elif target == "REJECTED":
                opening = review_opening(
                    user=gudang, opening_id=opening.pk, digest=opening.digest,
                    reject_reason="Berita acara belum dilampirkan; mohon unggah ulang setelah dilengkapi.",
                )
            self.expect(opening, status=target)
            self.openings[code] = opening

    def make_receipt(self, facility_code, distribution, *, confirmed, partial=False):
        from apps.puskesmas.inventory import post_receipt
        from apps.puskesmas.models import (
            PuskesmasReceiptConfirmation,
            PuskesmasReceiptConfirmationItem,
        )

        operator = self.operators[facility_code]
        receipt = PuskesmasReceiptConfirmation.objects.create(
            facility=self.facilities[facility_code],
            distribution=distribution,
            received_date=self.today,
            status="CONFIRMED" if confirmed else "DRAFT",
            notes="Barang diterima lengkap." if confirmed else "Sebagian barang belum diterima.",
            created_by=operator,
        )
        lines = list(distribution.items.select_related("item").order_by("pk"))
        for line in lines[: 1 if partial else None]:
            PuskesmasReceiptConfirmationItem.objects.create(
                sbbk=receipt,
                distribution_item=line,
                item=line.item,
                quantity=line.quantity_approved,
                unit_price=line.issued_unit_price,
                batch_lot=line.issued_batch_lot,
                expiry_date=line.issued_expiry_date,
            )
        if confirmed and getattr(self.facilities[facility_code], "code", "") in self.openings:
            if self.openings[facility_code].status == "POSTED":
                post_receipt(receipt=receipt, user=operator)
        return receipt

    def seed_receipts(self):
        from apps.distribution.models import Distribution

        self.receipts = {}
        self.receipts["anggrek"] = self.make_receipt("PKM-ANGGREK", self.distributions["done_anggrek"], confirmed=True)
        self.receipts["melati"] = self.make_receipt("PKM-MELATI", self.distributions["done_melati"], confirmed=True)
        self.receipts["kenanga"] = self.make_receipt("PKM-KENANGA", self.distributions["done_kenanga"], confirmed=True)
        # Allocation-generated distribution delivered to Kenanga: receipt saved as a draft.
        pending = (
            Distribution.objects.filter(facility=self.facilities["PKM-KENANGA"], allocation__isnull=False,
                                        status=Distribution.Status.DISTRIBUTED)
            .order_by("pk").first()
        )
        if pending is not None:
            self.receipts["kenanga_draft"] = self.make_receipt(
                "PKM-KENANGA", pending, confirmed=False, partial=True
            )

    def seed_consumptions(self):
        from apps.puskesmas.consumption_inventory import (
            finalize_consumption,
            snapshot,
            snapshot_digest,
        )
        from apps.puskesmas.models import PuskesmasConsumption, PuskesmasConsumptionEntry
        from apps.puskesmas.services import sync_consumption_month

        usage = {
            "OBT-001": [300, 120, 60],
            "OBT-002": [200, 90, 40],
            "OBT-005": [150, 80, 30],
            "OBT-006": [140, 60, 20],
            "OBT-007": [100, 40, 20],
            "OBT-008": [120, 50, 30],
        }
        self.consumptions = {}
        for code, finalize in [("PKM-ANGGREK", True), ("PKM-MELATI", True), ("PKM-KENANGA", False)]:
            operator = self.operators[code]
            consumption = PuskesmasConsumption.objects.create(
                facility=self.facilities[code], tahun=self.year, bulan=1, created_by=operator,
                notes="Pemakaian bulan Januari dari buku harian poli (data contoh).",
            )
            subunits = self.subunits[code]
            factor = 1 if code == "PKM-ANGGREK" else Decimal("0.7")
            for item_code, per_unit in usage.items():
                for subunit, quantity in zip(subunits, per_unit):
                    PuskesmasConsumptionEntry.objects.create(
                        consumption=consumption, item=self.items[item_code], subunit=subunit,
                        quantity=int(quantity * factor),
                    )
            if finalize:
                digest = snapshot_digest(consumption, snapshot(consumption))
                finalize_consumption(user=operator, consumption_id=consumption.pk, digest=digest)
            self.consumptions[code] = consumption
        self._sync_consumption_month = sync_consumption_month

    def tune_lplpo_inputs(self, lplpo):
        """Operator inputs that are not stock: physical count, stockout days and the request."""
        for line in lplpo.items.select_related("item"):
            if line.pemakaian > 0:
                line.stock_gudang_puskesmas = max(line.stock_keseluruhan, 0)
                line.waktu_kosong = 2 if line.item.kode_barang == "OBT-008" else 0
                line.permintaan_jumlah = int(line.pemakaian * 1.2)
                line.permintaan_alasan = "Kebutuhan pelayanan bulan berikutnya."
                line.compute_fields()
                line.save()

    def seed_lplpo(self):
        from apps.lplpo.models import LPLPO

        gudang, kepala = self.users["GUDANG"], self.users["KEPALA"]
        status = LPLPO.Status
        self.lplpos = {}
        plan = [
            # Approved (ready for distribution, linked draft distribution) so the
            # approved-document screens exist for the Anggrek operator account.
            ("PKM-ANGGREK", status.APPROVED),
            ("PKM-MELATI", status.PIC_VERIFIED),
            ("PKM-KENANGA", status.SUBMITTED),
            ("PKM-DAHLIA", status.REJECTED_PUSKESMAS),
        ]
        for code, target in plan:
            operator = self.operators[code]
            self.post(operator, "lplpo:lplpo_create",
                      data={"bulan": 1, "tahun": self.year, "notes": ""})
            lplpo = LPLPO.objects.get(facility=self.facilities[code], bulan=1, tahun=self.year)
            if code == "PKM-KENANGA":
                self._sync_consumption_month(facility=self.facilities[code], bulan=1, tahun=self.year)
            if code == "PKM-DAHLIA":
                # Legacy (unbound) document: manual January opening figures.
                for line in lplpo.items.all():
                    line.stock_awal = 100
                    line.pemakaian = 40
                    line.compute_fields()
                    line.save()
            lplpo.refresh_from_db()
            self.tune_lplpo_inputs(lplpo)
            self.post(operator, "lplpo:lplpo_submit", lplpo.pk)
            lplpo.refresh_from_db()
            if target == status.SUBMITTED:
                self.expect(lplpo, status=status.SUBMITTED)
            elif target == status.REJECTED_PUSKESMAS:
                self.post(gudang, "lplpo:lplpo_reject", lplpo.pk,
                          data={"rejection_reason": "Angka pemakaian belum sesuai buku harian; mohon diperbaiki."})
                self.expect(lplpo, status=status.REJECTED_PUSKESMAS)
            else:
                self.post(gudang, "lplpo:lplpo_verify", lplpo.pk)
                self.expect(lplpo, status=status.PIC_VERIFIED)
                if target in {status.APPROVED, status.CLOSED}:
                    data = {}
                    for line in lplpo.items.all():
                        data[f"review_{line.pk}-pemberian_jumlah"] = int(
                            line.jumlah_kebutuhan.to_integral_value()
                        )
                        data[f"review_{line.pk}-pemberian_alasan"] = ""
                    self.post(gudang, "lplpo:lplpo_review", lplpo.pk, data=data)
                    lplpo.refresh_from_db()
                    self.expect(lplpo, status=status.APPROVED)
                    if target == status.CLOSED:
                        self.advance_distribution(lplpo.distribution, "DISTRIBUTED")
                        self.expect(lplpo, status=status.CLOSED)
            self.lplpos[code] = lplpo
        # Next month for the fully processed Puskesmas stays a draft.
        self.post(self.operators["PKM-ANGGREK"], "lplpo:lplpo_create",
                  data={"bulan": 2, "tahun": self.year, "notes": ""})
        february = LPLPO.objects.get(facility=self.facilities["PKM-ANGGREK"], bulan=2, tahun=self.year)
        self.expect(february, status=status.DRAFT)
        self.lplpos["PKM-ANGGREK-FEB"] = february

    def seed_requests(self):
        from apps.items.models import Program
        from apps.puskesmas.models import PuskesmasRequest, PuskesmasRequestItem

        # Request decisions are facility-scoped for non-super users, so the system
        # administrator (a super admin) decides them; see the capture notes.
        kepala = self.users["ADMIN"]
        plan = [
            ("PKM-ANGGREK", "DRAFT", "PRG-002", 40, "KIA"),
            ("PKM-MELATI", "SUBMITTED", "PRG-001", 6, "TB"),
            ("PKM-KENANGA", "APPROVED", "PRG-002", 50, "KIA"),
            ("PKM-DAHLIA", "REJECTED", "PRG-001", 20, "TB"),
        ]
        self.requests = {}
        for code, target, item_code, quantity, program in plan:
            operator = self.operators[code]
            req = PuskesmasRequest.objects.create(
                facility=self.facilities[code],
                request_date=self.ago(5),
                program=Program.objects.get(code=program),
                notes="Permintaan khusus program (data contoh).",
                created_by=operator,
            )
            line = PuskesmasRequestItem.objects.create(
                request=req, item=self.items[item_code], quantity_requested=Decimal(quantity),
                notes="Untuk kegiatan program.",
            )
            if target != "DRAFT":
                self.post(operator, "puskesmas:request_submit", req.pk)
            if target == "APPROVED":
                self.post(kepala, "puskesmas:request_approve", req.pk,
                          data={f"approve_{line.pk}-quantity_approved": quantity})
            elif target == "REJECTED":
                self.post(kepala, "puskesmas:request_reject", req.pk,
                          data={"rejection_reason": "Jumlah melebihi kebutuhan sasaran program."})
            self.expect(req, status=target)
            self.requests[code] = req

    # -- stage 8: warehouse stock opname (last, so the counts match current stock) ---

    def seed_opnames(self):
        from apps.items.models import Category
        from apps.stock_opname.models import StockOpname

        gudang, kepala = self.users["GUDANG"], self.users["KEPALA"]
        Q = StockOpname.PeriodType
        first_of_month = self.today.replace(day=1)
        prior_month_end = first_of_month - timedelta(days=1)
        self.opnames = {}

        def make(key, period, start, end, categories, note):
            opname = StockOpname.objects.create(
                period_type=period, period_start=start, period_end=end,
                created_by=gudang, notes=note,
            )
            opname.categories.set(Category.objects.filter(code__in=categories))
            opname.assigned_to.set([gudang, self.users["GUDANG2"]])
            self.opnames[key] = opname
            return opname

        # Completed with one discrepancy (needs an approver to complete).
        done = make("completed", Q.MONTHLY, prior_month_end.replace(day=1), prior_month_end,
                    ["INJEKSI", "BMHP", "SERBUK"], "Hitung fisik gudang pendingin dan alat medis (data contoh).")
        self.post(gudang, "stock_opname:opname_start", done.pk)
        data = {}
        for index, row in enumerate(done.items.order_by("pk")):
            actual = row.system_quantity - (5 if index == 0 else 0)
            data[f"qty_{row.pk}"] = str(actual)
            if index == 0:
                data[f"notes_{row.pk}"] = "Selisih 5 unit; ampul pecah saat penataan."
        self.post(gudang, "stock_opname:opname_input", done.pk, data=data)
        self.post(kepala, "stock_opname:opname_complete", done.pk)
        self.expect(done, status=StockOpname.Status.COMPLETED)

        # In progress: half of the rows counted.
        running = make("in_progress", Q.MONTHLY, first_of_month, self.today,
                       ["TABLET", "KAPSUL", "SIRUP"], "Hitung fisik gudang obat sedang berjalan.")
        self.post(gudang, "stock_opname:opname_start", running.pk)
        rows = list(running.items.order_by("pk"))
        data = {f"qty_{row.pk}": str(row.system_quantity) for row in rows[: len(rows) // 2]}
        self.post(gudang, "stock_opname:opname_input", running.pk, data=data)
        self.expect(running, status=StockOpname.Status.IN_PROGRESS)

        # Draft for the next period.
        next_month = (first_of_month + timedelta(days=32)).replace(day=1)
        draft = make("draft", Q.QUARTERLY, first_of_month, next_month - timedelta(days=1),
                     ["TABLET", "KAPSUL", "SIRUP", "INJEKSI", "SERBUK", "BMHP"],
                     "Rencana hitung fisik triwulan berikutnya.")
        self.expect(draft, status=StockOpname.Status.DRAFT)

    # -- stage 9: Puskesmas extras (draft consumption, expiry, openings, stock opname) ---

    def seed_puskesmas_extras(self):
        self.seed_consumption_draft()
        self.seed_expiry_withdrawal()
        self.seed_extra_openings()
        self.seed_puskesmas_opnames()

    def seed_consumption_draft(self):
        """A draft consumption document with a loaded matrix for the Anggrek operator."""
        from apps.puskesmas.models import PuskesmasConsumption, PuskesmasConsumptionEntry

        operator = self.operators["PKM-ANGGREK"]
        consumption = PuskesmasConsumption.objects.create(
            facility=self.facilities["PKM-ANGGREK"], tahun=self.year, bulan=2,
            created_by=operator, notes="Pemakaian Februari dari buku harian poli (draf, data contoh).",
        )
        usage = {"OBT-001": [260, 110, 50], "OBT-002": [180, 80, 30], "OBT-005": [120, 70, 20]}
        for item_code, per_unit in usage.items():
            for subunit, quantity in zip(self.subunits["PKM-ANGGREK"], per_unit):
                PuskesmasConsumptionEntry.objects.create(
                    consumption=consumption, item=self.items[item_code], subunit=subunit,
                    quantity=quantity,
                )
        self.consumption_draft = consumption

    def seed_expiry_withdrawal(self):
        """One expiry withdrawal document posted by the Anggrek operator through the service."""
        import uuid

        from apps.puskesmas.expiry import post_expiry
        from apps.puskesmas.inventory_models import PuskesmasInventoryLayer

        operator = self.operators["PKM-ANGGREK"]
        layer = (
            PuskesmasInventoryLayer.objects.filter(
                posting__facility=self.facilities["PKM-ANGGREK"],
                expiry_date__isnull=False, balance__quantity__gt=100,
            )
            .order_by("expiry_date", "pk")
            .first()
        )
        if layer is None:
            raise CommandError("No Puskesmas inventory layer with an expiry date to withdraw.")
        revision = post_expiry(
            user=operator,
            facility_id=self.facilities["PKM-ANGGREK"].pk,
            effective_date=self.today,
            reference="BA-KDL-001",
            reason="Stok mendekati kedaluwarsa dipisahkan dari stok yang boleh digunakan (data contoh).",
            entries=[{"layer_id": layer.pk, "quantity": 25}],
            request_key=uuid.uuid5(uuid.NAMESPACE_URL, "capture:puskesmas-expiry:anggrek"),
        )
        self.expiry_document = revision.expiry

    def seed_extra_openings(self):
        """A preview (draft) opening for Kenanga and a posted opening for Dahlia.

        Dahlia's January LPLPO was created before its opening was posted, so it
        stays an unbound document that the opening-adoption screen can compare.
        """
        from apps.puskesmas.inventory import prepare_opening, review_opening, submit_opening

        gudang = self.users["GUDANG"]
        kenanga = self.operators["PKM-KENANGA"]
        self.opening_preview = prepare_opening(
            user=kenanga, facility_id=self.facilities["PKM-KENANGA"].pk, year=self.year,
            reference=f"BA-SALDO-KNG-PRATINJAU/{self.year}",
            notes="Pratinjau saldo awal yang belum diajukan (data contoh).",
            rows=self.opening_rows(1),
        )
        dahlia = self.operators["PKM-DAHLIA"]
        opening = prepare_opening(
            user=dahlia, facility_id=self.facilities["PKM-DAHLIA"].pk, year=self.year,
            reference=f"BA-SALDO-DHL-ULANG/{self.year}",
            notes="Saldo awal diajukan ulang setelah berita acara dilengkapi (data contoh).",
            rows=self.opening_rows(1),
        )
        opening = submit_opening(user=dahlia, opening_id=opening.pk, digest=opening.digest)
        opening = review_opening(user=gudang, opening_id=opening.pk, digest=opening.digest)
        self.expect(opening, status="POSTED")
        self.openings["PKM-DAHLIA-REPOST"] = opening

    def seed_puskesmas_opnames(self):
        """Anggrek stock opname: a closed January count with a shortage and a pending
        adjustment request, plus a running count for the current month."""
        import uuid
        from datetime import datetime, time

        from apps.puskesmas.consumption_inventory import month_end
        from apps.puskesmas.opname import (
            WAREHOUSE, close_count, compare_revision, current_revision, cutoff_snapshot,
            save_location, start_count,
        )
        from apps.puskesmas.opname_actions import request_action
        from apps.puskesmas.opname_models import OpnameAuthority

        facility = self.facilities["PKM-ANGGREK"]
        operator = self.operators["PKM-ANGGREK"]
        gudang = self.users["GUDANG"]
        january_end = month_end(self.year, 1)
        if self.today <= january_end:
            raise CommandError(
                "The Puskesmas stock opname seed needs a date after January 31 of the current year."
            )
        for user in (gudang, self.users["GUDANG2"]):
            OpnameAuthority.objects.create(
                facility=facility, user=user, review_count=True, approve_adjustment=True,
                correct_receipt=True, reopen_count=True,
            )

        def observation_lines(count, shortage_layer=None):
            lines = []
            journal = cutoff_snapshot(facility.pk, count.cutoff)
            for layer in journal["layers"]:
                quantity = int(Decimal(layer["quantity"]))
                if quantity <= 0:
                    continue
                observed = quantity - 5 if layer["layer"] == shortage_layer else quantity
                lines.append({
                    "item": layer["item"], "batch": layer["batch"],
                    "expiry": date.fromisoformat(layer["expiry"]) if layer["expiry"] else None,
                    "layer": layer["layer"], "observed": observed, "condition": "",
                })
            return lines

        # January: every location confirmed; the warehouse count is 5 units short on one layer.
        january = start_count(user=operator, year=self.year, month=1)
        boundary = timezone.make_aware(datetime.combine(january.cutoff + timedelta(days=1), time.min))
        journal = cutoff_snapshot(facility.pk, january.cutoff)
        shortage_layer = next(
            layer["layer"] for layer in journal["layers"] if Decimal(layer["quantity"]) >= 50
        )
        for location in january.roster:
            revision = current_revision(january)
            lines = observation_lines(january, shortage_layer) if location["key"] == WAREHOUSE else []
            save_location(
                user=operator, count_id=january.pk, expected_revision=revision.pk,
                location_key=location["key"], counted_at=boundary, evidence="",
                lines=lines, confirmed=True,
            )
        revision = current_revision(january)
        comparison = compare_revision(january, revision)
        close_count(
            user=gudang, count_id=january.pk, expected_revision=revision.pk,
            expected_journal=comparison["digest"],
        )
        revision = current_revision(january)
        comparison = compare_revision(january, revision)
        case = next(row for row in comparison["rows"] if row["open"])
        request_action(
            user=operator, count_id=january.pk, expected_revision=revision.pk,
            key=uuid.uuid5(uuid.NAMESPACE_URL, "capture:puskesmas-opname-action:anggrek"),
            kind="ADJUST", reason="Selisih 5 unit akibat kemasan rusak saat penataan (data contoh).",
            reference="BA-OPN-001", case_key=case["key"], layer_id=shortage_layer, quantity=5,
            incident_date=january.cutoff,
        )
        self.puskesmas_count_closed = january

        # Current month: counting phase with two locations entered.
        current = start_count(user=operator, year=self.today.year, month=self.today.month)
        roster = current.roster
        for position, location in enumerate(roster[:2]):
            revision = current_revision(current)
            lines = observation_lines(current) if location["key"] == WAREHOUSE else []
            save_location(
                user=operator, count_id=current.pk, expected_revision=revision.pk,
                location_key=location["key"], counted_at=timezone.now() - timedelta(minutes=5),
                evidence="Hitung fisik dilakukan petugas; tidak ada mutasi sesudahnya (data contoh).",
                lines=lines, confirmed=position == 0,
            )
        self.puskesmas_count_counting = current

    # -- stage 10: delegation of the Head of Installation approval --------------------

    def seed_delegation(self):
        """A standing acting-authority delegation for the Distribution module, created through the view."""
        from apps.users.models import AuthorityDelegation, ModuleAccess

        now = timezone.localtime().replace(second=0, microsecond=0)
        self.post(
            self.users["KEPALA"],
            "users:authority_delegation_create",
            data={
                "delegate": self.users["GUDANG"].pk,
                "modules": [ModuleAccess.Module.DISTRIBUTION.value],
                "duration_mode": "UNTIL_REVOKED",
                "starts_at": now.strftime("%Y-%m-%dT%H:%M"),
                "reason": "Kepala Instalasi sedang dinas luar; penugasan Plh. sampai dicabut (data contoh).",
            },
        )
        if not AuthorityDelegation.objects.filter(revoked_at__isnull=True).exists():
            raise CommandError("The acting-authority delegation was not created.")

    # -- stage 11: locked-out login (screen UI-003) -----------------------------------

    def seed_login_lockout(self):
        """Lock one synthetic username by failing its login through the real login view.

        The failures come from a documentation-range address (203.0.113.0/24), so the lock
        applies to the username only; the loopback address used by the capture browser
        stays usable and every capture account can still sign in.
        """
        from axes.models import AccessAttempt

        client = Client(SERVER_NAME="localhost", REMOTE_ADDR=LOCKOUT_SOURCE_ADDRESS)
        for _ in range(settings.AXES_FAILURE_LIMIT):
            client.post(
                reverse("login"),
                {"username": LOCKOUT_USERNAME, "password": "WrongPassword-Example1"},
                secure=True,
            )
        attempt = AccessAttempt.objects.filter(username=LOCKOUT_USERNAME).first()
        if attempt is None or attempt.failures_since_start < settings.AXES_FAILURE_LIMIT:
            raise CommandError("The synthetic lockout state was not created.")
