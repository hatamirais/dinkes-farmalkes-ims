"""Shared upload and confirmation flow for warehouse movement imports."""

import csv
import io
import logging
import unicodedata
from collections import defaultdict
from datetime import datetime, timedelta

from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from apps.users.access import (
    AuthorityDecision,
    has_module_scope,
    lock_authority_user_state,
    record_authority_exercise,
    resolve_approval_authority,
)
from apps.users.models import ModuleAccess, User

from .decimal_validation import parse_decimal_input, validate_decimal_precision
from .models import StockImportBatch
from .upload_validation import validate_csv_upload


MAX_CSV_SIZE = 2 * 1024 * 1024
PREVIEW_LIFETIME = timedelta(minutes=15)
logger = logging.getLogger(__name__)

CSV_COLUMN_NAMES = {
    "import_group": "grup_impor",
    "paper_reference": "nomor_dokumen_asli",
    "receiving_type": "tipe_penerimaan",
    "receiving_date": "tanggal_penerimaan",
    "supplier_code": "kode_pemasok",
    "sumber_dana_code": "kode_sumber_dana",
    "location_code": "kode_lokasi",
    "item_code": "kode_barang",
    "quantity": "jumlah",
    "batch_lot": "nomor_batch",
    "expiry_date": "tanggal_kedaluwarsa",
    "unit_price": "harga_satuan",
    "distribution_type": "tipe_distribusi",
    "facility_code": "kode_fasilitas",
    "request_date": "tanggal_permintaan",
    "distributed_date": "tanggal_distribusi",
    "source_document_number": "nomor_dokumen_sumber",
    "quantity_requested": "jumlah_diminta",
    "quantity_approved": "jumlah_disetujui",
}


class StockCSVForm(forms.Form):
    file = forms.FileField(
        label="File CSV", help_text="UTF-8, maksimal 2 MiB.",
        widget=forms.ClearableFileInput(attrs={
            "accept": ".csv,text/csv", "class": "ims-opening-upload",
        }),
    )
    reason = forms.CharField(
        label="Alasan Import", max_length=500,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def clean_file(self):
        upload = validate_csv_upload(self.cleaned_data["file"], max_size_bytes=MAX_CSV_SIZE)
        if len(upload.name) > StockImportBatch._meta.get_field("source_filename").max_length:
            raise ValidationError("Nama file terlalu panjang.")
        return upload

    def clean_reason(self):
        reason = unicodedata.normalize("NFC", self.cleaned_data["reason"])
        if len(reason) > self.fields["reason"].max_length:
            raise ValidationError("Alasan import terlalu panjang.")
        return reason


class StockCSVConfirmationForm(forms.Form):
    batch_id = forms.UUIDField()


def _resolve_stock_import_authority(user, module, *, for_update=False):
    if module == ModuleAccess.Module.DISTRIBUTION:
        decision = resolve_approval_authority(
            user, module, role_gated=True, for_update=for_update,
        )
        if decision.allowed and decision.actor.is_active and (
            decision.basis in {"superuser", "delegation"}
            or decision.actor.role == User.Role.KEPALA
        ):
            return decision
        return AuthorityDecision(False)

    if for_update:
        user = lock_authority_user_state(user, module)
    if user and user.is_authenticated and user.is_active:
        if user.is_superuser:
            return AuthorityDecision(True, "superuser", actor=user)
        if user.role == User.Role.KEPALA and has_module_scope(user, module, ModuleAccess.Scope.APPROVE):
            return AuthorityDecision(True, "role", actor=user)
    return AuthorityDecision(False)


def can_import_stock(user, module):
    return _resolve_stock_import_authority(user, module).allowed


def require_stock_import_access(user, module, *, for_update=False):
    decision = _resolve_stock_import_authority(user, module, for_update=for_update)
    if not decision.allowed:
        raise PermissionDenied("Anda tidak memiliki izin untuk mengimpor transaksi stok.")
    return decision


def stock_csv_template(request, *, module, headers):
    require_stock_import_access(request.user, module)
    response = HttpResponse(
        content_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{module}_import_template.csv"'},
    )
    csv.writer(response).writerow(CSV_COLUMN_NAMES[field] for field in headers)
    return response


def read_stock_csv(upload, headers, *, legacy_headers=()):
    try:
        content = upload.read(MAX_CSV_SIZE + 1)
        if len(content) > MAX_CSV_SIZE:
            raise ValidationError("File CSV melebihi 2 MiB.")
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValidationError("File CSV harus menggunakan encoding UTF-8.") from exc
    if "\x00" in decoded:
        raise ValidationError("File CSV mengandung null byte yang tidak diizinkan.")

    first_line = decoded.partition("\n")[0]
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.reader(io.StringIO(decoded, newline=""), delimiter=delimiter, strict=True)
    rows, errors = [], []
    aliases = {CSV_COLUMN_NAMES[field]: field for field in (*headers, *legacy_headers)}
    try:
        submitted_columns = [cell.strip().lower() for cell in next(reader)]
        columns = [aliases.get(column, column) for column in submitted_columns]
        column_set = set(columns)
        if len(columns) != len(column_set) or not set(headers) <= column_set <= set(aliases.values()):
            template_columns = ", ".join(CSV_COLUMN_NAMES[field] for field in headers)
            raise ValidationError("Gunakan judul kolom dari template: " + template_columns)
        for cells in reader:
            if not cells or not any(cell.strip() for cell in cells):
                continue
            line = reader.line_num
            if len(cells) != len(columns):
                errors.append(f"Baris {line}: jumlah kolom tidak sesuai header.")
                continue
            row = {
                key: unicodedata.normalize("NFC", cell.strip())
                for key, cell in zip(columns, cells)
            }
            rows.append((line, row))
    except (csv.Error, StopIteration) as exc:
        raise ValidationError("Struktur CSV tidak valid.") from exc
    if errors:
        raise ValidationError(errors)
    if not rows:
        raise ValidationError("File CSV harus berisi minimal satu baris data.")
    return rows


def parse_stock_csv_date(value, row_num=None, field_name="tanggal"):
    """Parse date from DD/MM/YYYY or YYYY-MM-DD format."""
    value = (value or "").strip()
    if not value:
        if row_num is not None:
            raise ValueError(f"Baris {row_num}: {field_name} kosong")
        raise ValueError(f"{field_name} kosong")

    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y"):
        try:
            parsed_date = datetime.strptime(value, fmt).date()
            if parsed_date.year < 1000 or parsed_date.year > 9999:
                raise ValueError
            return parsed_date
        except ValueError:
            continue
    year_message = _date_year_error(value, row_num, field_name)
    if year_message:
        raise ValueError(year_message)
    if row_num is not None:
        raise ValueError(
            f"Baris {row_num}: format {field_name} tidak dikenali: '{value}'. Gunakan DD/MM/YYYY."
        )
    raise ValueError(
        f"Format {field_name} tidak dikenali: '{value}'. Gunakan DD/MM/YYYY."
    )

def _date_year_error(value, row_num, field_name):
    parts = value.replace("-", "/").split("/")
    year_text = ""
    if len(parts) == 3:
        if len(parts[0]) >= 4:
            year_text = parts[0]
        elif len(parts[2]) >= 4:
            year_text = parts[2]

    if not year_text or not year_text.isdigit():
        return ""

    year = int(year_text)
    if 1000 <= year <= 9999:
        return ""

    message = f"{field_name} harus memiliki tahun antara 1000 dan 9999"
    if row_num is not None:
        return f"Baris {row_num}: {message}"
    return message

def parse_stock_csv_decimal(
    value,
    row_num=None,
    field_name="nilai",
    *,
    required=False,
    must_be_positive=False,
    must_be_non_negative=False,
    max_digits=None,
    decimal_places=None,
):
    """Parse decimal value, handling comma as decimal separator."""
    raw_value = (value or "").strip()
    if required and not raw_value:
        if row_num is not None:
            raise ValueError(f"Baris {row_num}: {field_name} wajib diisi")
        raise ValueError(f"{field_name} wajib diisi")

    try:
        decimal_value = parse_decimal_input(value, field_label=field_name)
    except forms.ValidationError as exc:
        if row_num is not None:
            raise ValueError(f"Baris {row_num}: {exc.messages[0]}") from exc
        raise ValueError(exc.messages[0]) from exc

    if must_be_positive and decimal_value <= 0:
        message = f"{field_name} harus lebih dari 0"
        if row_num is not None:
            raise ValueError(f"Baris {row_num}: {message}")
        raise ValueError(message)
    if must_be_non_negative and decimal_value < 0:
        message = f"{field_name} tidak boleh negatif"
        if row_num is not None:
            raise ValueError(f"Baris {row_num}: {message}")
        raise ValueError(message)

    if max_digits is not None and decimal_places is not None:
        try:
            decimal_value = validate_decimal_precision(
                decimal_value,
                max_digits=max_digits,
                decimal_places=decimal_places,
                field_label=field_name,
            )
        except forms.ValidationError as exc:
            if row_num is not None:
                raise ValueError(f"Baris {row_num}: {exc.messages[0]}") from exc
            raise ValueError(exc.messages[0]) from exc

    return decimal_value


def posted_import_group_errors(groups, model, label=None):
    """Return one error per import group that already exists on ``model``."""
    label = label or CSV_COLUMN_NAMES["import_group"]
    existing = (
        model.objects.filter(import_group__in=groups)
        .order_by("import_group")
        .values_list("import_group", flat=True)
    )
    return [
        f"Baris {groups[group][0][0]}: {label} '{group}' sudah diposting."
        for group in existing
    ]


def group_stock_import_rows(rows, model):
    groups = defaultdict(list)
    errors = []
    for line, row in rows:
        for key in ("import_group", "paper_reference"):
            max_length = model._meta.get_field(key).max_length
            if not row[key] or len(row[key]) > max_length:
                errors.append(
                    f"Baris {line}: {CSV_COLUMN_NAMES[key]} wajib diisi, maksimal {max_length} karakter."
                )
        groups[row["import_group"]].append((line, row))
    errors.extend(posted_import_group_errors(groups, model))
    if errors:
        raise ValidationError(errors)
    # Stable document order also gives concurrent imports a consistent lock order.
    return dict(sorted(groups.items()))


def check_group_fields(rows, fields, labels=None):
    labels = CSV_COLUMN_NAMES if labels is None else labels
    first_row = rows[0][1]
    for line, row in rows[1:]:
        for field in fields:
            value = row.get(field)
            if value and value != first_row.get(field):
                label = labels.get(field, field)
                raise ValidationError(
                    f"Baris {line}: {label} berbeda dalam grup impor yang sama."
                )


@transaction.atomic
def confirm_stock_import(actor, module, batch_id, prepare, post):
    decision = require_stock_import_access(actor, module, for_update=True)
    actor = decision.actor
    batch = StockImportBatch.objects.select_for_update().filter(
        pk=batch_id, actor=actor, module=module,
    ).first()
    if batch is None or batch.confirmed_at is not None:
        raise ValidationError("Pratinjau tidak tersedia atau sudah digunakan.")
    if batch.expires_at <= timezone.now():
        raise ValidationError("Pratinjau kedaluwarsa. Unggah kembali CSV.")
    documents = prepare(batch.rows, actor)
    post(documents, actor, batch)
    batch.confirmed_at = timezone.now()
    if decision.basis == "delegation":
        for prepared in documents:
            record_authority_exercise(
                decision,
                actor=actor,
                module=module,
                action="import_csv",
                target=prepared.document,
                exercised_at=batch.confirmed_at,
            )
    batch.rows = []
    batch.save(update_fields=["confirmed_at", "rows"])
    return len(documents)


def stock_csv_import(request, *, module, headers, prepare, post, legacy_headers=()):
    require_stock_import_access(request.user, module)
    receiving = module == ModuleAccess.Module.RECEIVING
    url_prefix = f"{module}:"
    context = {
        "title": "Import Penerimaan" if receiving else "Import Distribusi",
        "list_url": url_prefix + f"{module}_list",
        "template_url": url_prefix + "import_csv_template",
        "csv_columns": CSV_COLUMN_NAMES,
        "receiving": receiving,
        "direction": "Masuk" if receiving else "Keluar",
        "form": StockCSVForm(),
    }
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "preview":
                form = StockCSVForm(request.POST, request.FILES)
                context["form"] = form
                if form.is_valid():
                    upload = form.cleaned_data["file"]
                    rows = read_stock_csv(upload, headers, legacy_headers=legacy_headers)
                    documents = prepare(rows, request.user)
                    StockImportBatch.objects.filter(
                        confirmed_at__isnull=True, expires_at__lte=timezone.now(),
                    ).delete()
                    context["batch"] = StockImportBatch.objects.create(
                        module=module, actor=request.user, actor_username=request.user.get_username(),
                        source_filename=upload.name, reason=form.cleaned_data["reason"],
                        expires_at=timezone.now() + PREVIEW_LIFETIME, rows=rows,
                    )
                    context["preview"] = documents
            elif action == "confirm":
                form = StockCSVConfirmationForm(request.POST)
                if not form.is_valid():
                    raise ValidationError("Pratinjau tidak valid. Unggah kembali CSV.")
                context["posted_count"] = confirm_stock_import(
                    request.user, module, form.cleaned_data["batch_id"], prepare, post,
                )
            else:
                raise ValidationError("Aksi import tidak valid.")
        except ValidationError as exc:
            context["import_errors"] = exc.messages
        except ValueError as exc:
            context["import_errors"] = [str(exc)]
        except IntegrityError:
            logger.exception("Stock CSV import failed integrity checks module=%s", module)
            context["import_errors"] = [
                "Data berubah atau grup sudah diposting. Unggah kembali CSV untuk memeriksa data terbaru."
            ]
    return render(request, "core/stock_csv_import.html", context)
