import re
import unicodedata

from django.db import IntegrityError, connection, models, transaction
from django.db.models import IntegerField, Max
from django.db.models.functions import Cast, Substr
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.core.models import TimeStampedModel


def _normalize_spaces(value: str) -> str:
    normalized = unicodedata.normalize("NFC", value or "")
    return " ".join(normalized.split())


def _strip_picker_suffixes(value: str) -> str:
    cleaned = (value or "").strip()
    return re.sub(r"(?:\s*\[(?:P|E)\])+$", "", cleaned).strip()


def _validate_case_insensitive_name_uniqueness(
    instance, model_class, field_name="name"
):
    value = getattr(instance, field_name, "")
    if not value:
        return

    queryset = model_class.objects.filter(**{f"{field_name}__iexact": value})
    if instance.pk:
        queryset = queryset.exclude(pk=instance.pk)
    if queryset.exists():
        raise ValidationError({field_name: "Nama sudah digunakan. Gunakan nama lain."})


class Unit(TimeStampedModel):
    """Measurement unit lookup table (TAB, BTL, AMP, etc.)."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "units"
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name}"

    def save(self, *args, **kwargs):
        self.code = (self.code or "").strip().upper()
        self.name = _normalize_spaces((self.name or "").strip())
        _validate_case_insensitive_name_uniqueness(self, Unit)
        super().save(*args, **kwargs)


class Category(TimeStampedModel):
    """Item category lookup table (TABLET, INJEKSI, VAKSIN, etc.)."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = "categories"
        ordering = ["sort_order", "code"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return f"{self.code} - {self.name}"

    def save(self, *args, **kwargs):
        self.code = (self.code or "").strip().upper()
        self.name = _normalize_spaces((self.name or "").strip())
        _validate_case_insensitive_name_uniqueness(self, Category)
        super().save(*args, **kwargs)


class FundingSource(TimeStampedModel):
    """Funding source lookup table (DAK, DAU, APBD, HIBAH, etc.)."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "funding_sources"
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class Program(TimeStampedModel):
    """Health program lookup table (TB, HIV, MALARIA, etc.)."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "programs"
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name}"

    def save(self, *args, **kwargs):
        self.code = (self.code or "").strip().upper()
        self.name = _normalize_spaces((self.name or "").strip())
        _validate_case_insensitive_name_uniqueness(self, Program)
        super().save(*args, **kwargs)


class TherapeuticClass(TimeStampedModel):
    """Drug therapeutic grouping lookup table for reporting."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "therapeutic_classes"
        ordering = ["code"]
        verbose_name = "Therapeutic Class"
        verbose_name_plural = "Therapeutic Classes"

    def __str__(self):
        return f"{self.code} - {self.name}"

    def save(self, *args, **kwargs):
        self.code = (self.code or "").strip().upper()
        self.name = _normalize_spaces((self.name or "").strip())
        self.description = _normalize_spaces((self.description or "").strip())
        _validate_case_insensitive_name_uniqueness(self, TherapeuticClass)
        super().save(*args, **kwargs)


class Location(TimeStampedModel):
    """Storage location lookup table."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "locations"
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class Supplier(TimeStampedModel):
    """Vendor/supplier for procurement tracking."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=255)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "suppliers"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Facility(TimeStampedModel):
    """Distribution destination (Puskesmas, RS, Clinic)."""

    class FacilityType(models.TextChoices):
        PUSKESMAS = "PUSKESMAS", "Puskesmas"
        RS = "RS", "Rumah Sakit"
        CLINIC = "CLINIC", "Klinik"
        LABORATORIUM = "LABORATORIUM", "Laboratorium"

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=255)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    facility_type = models.CharField(
        max_length=20,
        choices=FacilityType.choices,
        default=FacilityType.PUSKESMAS,
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "facilities"
        ordering = ["code"]
        verbose_name_plural = "Facilities"

    def __str__(self):
        return f"{self.code} - {self.name}"


class Item(TimeStampedModel):
    """Central item registry (Master Barang)."""

    kode_barang = models.CharField(max_length=50, unique=True, blank=True)
    barcode = models.CharField(max_length=100, unique=True, blank=True, null=True)
    nama_barang = models.CharField(max_length=255)
    satuan = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="items",
    )
    kategori = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="items",
    )
    is_program_item = models.BooleanField(
        default=False,
        help_text="Designated program item [P]",
    )
    is_essential = models.BooleanField(
        default=False,
        help_text="Designated essential item [E]",
    )
    program = models.ForeignKey(
        Program,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="items",
        help_text="Health program (TB, HIV, Malaria, etc.)",
    )
    therapeutic_classes = models.ManyToManyField(
        TherapeuticClass,
        blank=True,
        related_name="items",
        help_text="Drug therapeutic groups used for reporting.",
    )
    requires_expiry_date = models.BooleanField(
        default=True,
        help_text="Whether stock batches for this item are expected to carry an expiry date.",
    )
    minimum_stock = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Threshold for low stock alerts",
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "items"
        ordering = ["kode_barang"]
        indexes = [
            models.Index(
                fields=["kategori", "is_program_item"], name="idx_item_category_program"
            ),
        ]

    def __str__(self):
        return f"{self.kode_barang} - {self.nama_barang}"
    
    @property
    def picker_label(self):
        return _strip_picker_suffixes(self.nama_barang)

    @staticmethod
    def generate_kode_barang():
        """Generate next sequential code: ITM-YYYY-00001, ITM-YYYY-00002, etc.

        The next number is the numeric maximum of the existing sequence for the
        year (a lexical maximum breaks once the sequence outgrows five digits).
        Codes that do not follow the generated pattern are ignored.
        """
        year = timezone.now().year
        prefix = f"ITM-{year}-"
        last_number = (
            Item.objects.filter(kode_barang__regex=rf"^ITM-{year}-[0-9]{{1,9}}$")
            .annotate(
                sequence_number=Cast(
                    Substr("kode_barang", len(prefix) + 1), IntegerField()
                )
            )
            .aggregate(last=Max("sequence_number"))["last"]
        )
        return f"{prefix}{(last_number or 0) + 1:05d}"

    KODE_BARANG_LOCK_KEY = "items.item.kode_barang"
    KODE_BARANG_MAX_ATTEMPTS = 5

    def _save_with_generated_kode_barang(self, *args, **kwargs):
        """Insert with a generated code, serialized and retried on collisions."""
        for attempt in range(self.KODE_BARANG_MAX_ATTEMPTS):
            with transaction.atomic():
                if connection.vendor == "postgresql":
                    # Serialize generation across concurrent writers; the lock
                    # is released when this transaction ends.
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "SELECT pg_advisory_xact_lock(hashtext(%s))",
                            [self.KODE_BARANG_LOCK_KEY],
                        )
                self.kode_barang = self.generate_kode_barang()
                try:
                    with transaction.atomic():
                        super().save(*args, **kwargs)
                    return
                except IntegrityError:
                    # Retry only when the generated code was taken meanwhile;
                    # any other integrity problem (barcode, FK) is real.
                    taken = Item.objects.filter(kode_barang=self.kode_barang).exists()
                    if not taken or attempt == self.KODE_BARANG_MAX_ATTEMPTS - 1:
                        self.kode_barang = ""
                        raise
                    self.kode_barang = ""

    def save(self, *args, **kwargs):
        self.barcode = (self.barcode or "").strip() or None
        if not self.kode_barang:
            self._save_with_generated_kode_barang(*args, **kwargs)
            return
        super().save(*args, **kwargs)
