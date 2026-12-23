import re
from decimal import Decimal, InvalidOperation

from django.contrib import admin
from import_export import fields, resources
from import_export.admin import ImportExportModelAdmin
from import_export.widgets import DecimalWidget, ForeignKeyWidget, ManyToManyWidget

from django.core.exceptions import ValidationError

from apps.core.admin_mixins import ImportGuideMixin
from apps.core.decimal_validation import (
    STOCK_QUANTITY_DECIMAL_PLACES,
    STOCK_QUANTITY_MAX_DIGITS,
    validate_decimal_precision,
)
from .models import (
    Category,
    Facility,
    FundingSource,
    Item,
    Location,
    Program,
    Supplier,
    TherapeuticClass,
    Unit,
)


def _normalize_code_token(value):
    token = str(value or "")
    if "\x00" in token:
        raise ValueError("Kode mengandung karakter yang tidak valid.")
    return token.strip().upper()


class MinimumStockWidget(DecimalWidget):
    """Decimal widget that rejects NaN/Infinity, negatives and over-precise values.

    A decimal comma also permits Indonesian thousands grouping, as used in
    Admin exports. With no decimal comma, a single dot is a decimal separator.
    """

    def clean(self, value, row=None, **kwargs):
        if self.is_empty(value):
            return None
        if isinstance(value, str):
            if "\x00" in value:
                raise ValueError("Stok minimum mengandung karakter yang tidak valid.")
            text = value.strip().replace(" ", "")
            if re.fullmatch(r"[+-]?[0-9]{1,3}(?:\.[0-9]{3})+,[0-9]+", text):
                text = text.replace(".", "")
            text = text.replace(",", ".")
        else:
            text = str(value)
        try:
            cleaned = Decimal(text)
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"Stok minimum tidak valid: '{value}'") from exc
        try:
            validate_decimal_precision(
                cleaned,
                max_digits=STOCK_QUANTITY_MAX_DIGITS,
                decimal_places=STOCK_QUANTITY_DECIMAL_PLACES,
                field_label="Stok minimum",
            )
        except ValidationError as exc:
            raise ValueError(" ".join(exc.messages)) from exc
        if cleaned < 0:
            raise ValueError("Stok minimum tidak boleh negatif.")
        return cleaned


class StrictCodeManyToManyWidget(ManyToManyWidget):
    def clean(self, value, row=None, **kwargs):
        if not value:
            return self.model.objects.none()

        if isinstance(value, (float, int)):
            tokens = [str(int(value))]
        else:
            tokens = [_normalize_code_token(part) for part in str(value).split(self.separator)]
            tokens = [token for token in tokens if token]

        if not tokens:
            return self.model.objects.none()

        queryset = self.model.objects.filter(**{f"{self.field}__in": tokens})
        found_tokens = {
            _normalize_code_token(getattr(obj, self.field)) for obj in queryset
        }
        missing_tokens = [token for token in tokens if token not in found_tokens]
        if missing_tokens:
            raise ValueError(
                "Kode kelas terapi tidak ditemukan: " + ", ".join(missing_tokens)
            )
        return queryset


# -- Resources ---------------------------------------------------------------


class UnitResource(resources.ModelResource):
    class Meta:
        model = Unit
        fields = ("id", "code", "name", "description")
        import_id_fields = ("code",)
        skip_unchanged = True
        report_skipped = False


class CategoryResource(resources.ModelResource):
    class Meta:
        model = Category
        fields = ("id", "code", "name", "description", "sort_order")
        import_id_fields = ("code",)
        skip_unchanged = True
        report_skipped = False


class FundingSourceResource(resources.ModelResource):
    class Meta:
        model = FundingSource
        fields = ("id", "code", "name", "description", "is_active")
        import_id_fields = ("code",)
        skip_unchanged = True
        report_skipped = False


class LocationResource(resources.ModelResource):
    class Meta:
        model = Location
        fields = ("id", "code", "name", "description", "is_active")
        import_id_fields = ("code",)
        skip_unchanged = True
        report_skipped = False


class SupplierResource(resources.ModelResource):
    class Meta:
        model = Supplier
        fields = (
            "id",
            "code",
            "name",
            "address",
            "phone",
            "email",
            "notes",
            "is_active",
        )
        import_id_fields = ("code",)
        skip_unchanged = True
        report_skipped = False


class FacilityResource(resources.ModelResource):
    class Meta:
        model = Facility
        fields = (
            "id",
            "code",
            "name",
            "facility_type",
            "address",
            "phone",
            "is_active",
        )
        import_id_fields = ("code",)
        skip_unchanged = True
        report_skipped = False


class ProgramResource(resources.ModelResource):
    class Meta:
        model = Program
        fields = ("id", "code", "name", "description", "is_active")
        import_id_fields = ("code",)
        skip_unchanged = True
        report_skipped = False


class TherapeuticClassResource(resources.ModelResource):
    class Meta:
        model = TherapeuticClass
        fields = ("id", "code", "name", "description", "is_active")
        import_id_fields = ("code",)
        skip_unchanged = True
        report_skipped = False


class ItemResource(resources.ModelResource):
    satuan = fields.Field(
        column_name="satuan",
        attribute="satuan",
        widget=ForeignKeyWidget(Unit, field="code"),
    )
    kategori = fields.Field(
        column_name="kategori",
        attribute="kategori",
        widget=ForeignKeyWidget(Category, field="code"),
    )
    program = fields.Field(
        column_name="program",
        attribute="program",
        widget=ForeignKeyWidget(Program, field="code"),
    )
    minimum_stock = fields.Field(
        column_name="minimum_stock",
        attribute="minimum_stock",
        widget=MinimumStockWidget(),
        default=Item._meta.get_field("minimum_stock").default,
    )
    therapeutic_classes = fields.Field(
        column_name="therapeutic_classes",
        attribute="therapeutic_classes",
        widget=StrictCodeManyToManyWidget(
            TherapeuticClass,
            field="code",
            separator="|",
        ),
    )

    class Meta:
        model = Item
        fields = (
            "id",
            "kode_barang",
            "barcode",
            "nama_barang",
            "satuan",
            "kategori",
            "is_program_item",
            "is_essential",
            "program",
            "therapeutic_classes",
            "requires_expiry_date",
            "minimum_stock",
            "description",
            "is_active",
        )
        import_id_fields = ("nama_barang",)
        skip_unchanged = True
        report_skipped = False

    def before_import_row(self, row, **kwargs):
        """Ensure program column is populated for program items."""
        if "barcode" in row:
            barcode = str(row.get("barcode") or "").strip()
            row["barcode"] = barcode or None

        is_prog = str(row.get("is_program_item") or "").strip()
        prog_val = _normalize_code_token(row.get("program") or "")

        truthy = {"1", "true", "True", "TRUE", "yes", "Yes", "YES"}
        if is_prog in truthy and not prog_val:
            default = (
                Program.objects.filter(code__iexact="DEFAULT").first()
                or Program.objects.filter(name__iexact="DEFAULT").first()
            )
            if not default:
                default = Program.objects.create(
                    code="DEFAULT", name="DEFAULT", is_active=True
                )
            row["program"] = default.code


# -- Admin -------------------------------------------------------------------


@admin.register(Unit)
class UnitAdmin(ImportGuideMixin, ImportExportModelAdmin):
    resource_classes = [UnitResource]
    list_display = ("code", "name", "description")
    search_fields = ("code", "name")
    import_guide = {
        "title": "Satuan (Unit)",
        "columns": [
            {"name": "code", "required": True, "description": "Kode unik (maks 20 karakter)"},
            {"name": "name", "required": True, "description": "Nama satuan (misal: Tablet, Botol, Ampul)"},
            {"name": "description", "required": False, "description": "Keterangan"},
        ],
    }


@admin.register(Category)
class CategoryAdmin(ImportGuideMixin, ImportExportModelAdmin):
    resource_classes = [CategoryResource]
    list_display = ("code", "name", "sort_order")
    search_fields = ("code", "name")
    list_editable = ("sort_order",)
    import_guide = {
        "title": "Kategori Barang",
        "columns": [
            {"name": "code", "required": True, "description": "Kode unik (maks 20 karakter)"},
            {"name": "name", "required": True, "description": "Nama kategori (misal: Obat, Alkes, BHP)"},
            {"name": "description", "required": False, "description": "Keterangan"},
            {"name": "sort_order", "required": False, "description": "Urutan tampilan (default: 0)"},
        ],
    }


@admin.register(FundingSource)
class FundingSourceAdmin(ImportGuideMixin, ImportExportModelAdmin):
    resource_classes = [FundingSourceResource]
    list_display = ("code", "name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("code", "name")
    import_guide = {
        "title": "Sumber Dana",
        "columns": [
            {"name": "code", "required": True, "description": "Kode unik (misal: DAK, APBD, HIBAH)"},
            {"name": "name", "required": True, "description": "Nama sumber dana"},
            {"name": "description", "required": False, "description": "Keterangan"},
            {"name": "is_active", "required": False, "description": "1 = aktif, 0 = nonaktif (default: 1)"},
        ],
    }


@admin.register(Location)
class LocationAdmin(ImportGuideMixin, ImportExportModelAdmin):
    resource_classes = [LocationResource]
    list_display = ("code", "name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("code", "name")
    import_guide = {
        "title": "Lokasi Gudang",
        "columns": [
            {"name": "code", "required": True, "description": "Kode unik (misal: GUD-001)"},
            {"name": "name", "required": True, "description": "Nama lokasi gudang"},
            {"name": "description", "required": False, "description": "Keterangan"},
            {"name": "is_active", "required": False, "description": "1 = aktif, 0 = nonaktif (default: 1)"},
        ],
    }


@admin.register(Supplier)
class SupplierAdmin(ImportGuideMixin, ImportExportModelAdmin):
    resource_classes = [SupplierResource]
    list_display = ("code", "name", "phone", "email", "is_active")
    list_filter = ("is_active",)
    search_fields = ("code", "name", "email")
    import_guide = {
        "title": "Supplier / Pemasok",
        "columns": [
            {"name": "code", "required": True, "description": "Kode unik (misal: SUP-001)"},
            {"name": "name", "required": True, "description": "Nama supplier"},
            {"name": "address", "required": False, "description": "Alamat"},
            {"name": "phone", "required": False, "description": "Nomor telepon"},
            {"name": "email", "required": False, "description": "Alamat email"},
            {"name": "notes", "required": False, "description": "Catatan tambahan"},
            {"name": "is_active", "required": False, "description": "1 = aktif, 0 = nonaktif (default: 1)"},
        ],
    }


@admin.register(Facility)
class FacilityAdmin(ImportGuideMixin, ImportExportModelAdmin):
    resource_classes = [FacilityResource]
    list_display = ("code", "name", "facility_type", "phone", "is_active")
    list_filter = ("facility_type", "is_active")
    search_fields = ("code", "name")
    import_guide = {
        "title": "Faskes / Fasilitas Kesehatan",
        "columns": [
            {"name": "code", "required": True, "description": "Kode unik (misal: PKM-001)"},
            {"name": "name", "required": True, "description": "Nama faskes"},
            {"name": "facility_type", "required": True, "description": "PUSKESMAS / RUMAH_SAKIT / KLINIK / PUSTU / POLINDES"},
            {"name": "address", "required": False, "description": "Alamat"},
            {"name": "phone", "required": False, "description": "Nomor telepon"},
            {"name": "is_active", "required": False, "description": "1 = aktif, 0 = nonaktif (default: 1)"},
        ],
    }


@admin.register(Program)
class ProgramAdmin(ImportGuideMixin, ImportExportModelAdmin):
    resource_classes = [ProgramResource]
    list_display = ("code", "name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("code", "name")
    import_guide = {
        "title": "Program Kesehatan",
        "columns": [
            {"name": "code", "required": True, "description": "Kode unik (misal: TB, HIV, MAL)"},
            {"name": "name", "required": True, "description": "Nama program"},
            {"name": "description", "required": False, "description": "Keterangan"},
            {"name": "is_active", "required": False, "description": "1 = aktif, 0 = nonaktif (default: 1)"},
        ],
    }


@admin.register(TherapeuticClass)
class TherapeuticClassAdmin(ImportGuideMixin, ImportExportModelAdmin):
    resource_classes = [TherapeuticClassResource]
    list_display = ("code", "name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("code", "name")
    import_guide = {
        "title": "Terapi Obat",
        "columns": [
            {"name": "code", "required": True, "description": "Kode unik kelas terapi (misal: ABX, ANALGESIK)"},
            {"name": "name", "required": True, "description": "Nama kelas terapi obat"},
            {"name": "description", "required": False, "description": "Keterangan"},
            {"name": "is_active", "required": False, "description": "1 = aktif, 0 = nonaktif (default: 1)"},
        ],
    }


@admin.register(Item)
class ItemAdmin(ImportGuideMixin, ImportExportModelAdmin):
    resource_classes = [ItemResource]
    list_display = (
        "kode_barang",
        "barcode",
        "nama_barang",
        "satuan",
        "kategori",
        "is_program_item",
        "is_essential",
        "program",
        "therapeutic_class_list",
        "requires_expiry_date",
        "minimum_stock",
        "is_active",
    )
    list_filter = (
        "kategori",
        "is_program_item",
        "is_essential",
        "is_active",
        "requires_expiry_date",
        "satuan",
        "program",
        "therapeutic_classes",
    )
    search_fields = (
        "kode_barang",
        "barcode",
        "nama_barang",
        "program__code",
        "program__name",
        "therapeutic_classes__code",
        "therapeutic_classes__name",
    )
    list_per_page = 50
    import_guide = {
        "title": "Master Barang",
        "description": "Identifier unik: nama_barang. Re-import akan update data yg sudah ada.",
        "columns": [
            {"name": "kode_barang", "required": False, "description": "Kode barang internal; otomatis dibuat jika kosong"},
            {"name": "barcode", "required": False, "description": "Barcode unik opsional untuk kebutuhan pemindaian masa depan"},
            {"name": "nama_barang", "required": True, "description": "Nama barang (unik, dipakai sebagai ID import)"},
            {"name": "satuan", "required": True, "description": "Kode satuan dari tabel Units"},
            {"name": "kategori", "required": True, "description": "Kode kategori dari tabel Categories"},
            {"name": "is_program_item", "required": False, "description": "1 = item program, 0 = bukan (default: 0)"},
            {"name": "is_essential", "required": False, "description": "1 = item esensial, 0 = bukan (default: 0)"},
            {"name": "program", "required": False, "description": "Kode program dari tabel Programs (jika program item)"},
            {"name": "therapeutic_classes", "required": False, "description": "Daftar kode terapi obat, pisahkan dengan | (contoh: ABX|RESP)"},
            {"name": "requires_expiry_date", "required": False, "description": "1 = wajib tanggal kedaluwarsa, 0 = tanpa kedaluwarsa (default: 1)"},
            {"name": "minimum_stock", "required": False, "description": "Batas minimum stok (default: 0)"},
            {"name": "description", "required": False, "description": "Keterangan"},
            {"name": "is_active", "required": False, "description": "1 = aktif, 0 = nonaktif (default: 1)"},
        ],
    }

    @admin.display(description="Terapi Obat")
    def therapeutic_class_list(self, obj):
        return ", ".join(
            obj.therapeutic_classes.order_by("name").values_list("name", flat=True)
        ) or "-"
