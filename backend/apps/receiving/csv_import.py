"""Validation and posting shared by receiving CSV entry points."""

import csv
import io
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.decimal_validation import (
    PRICE_DECIMAL_PLACES,
    PRICE_MAX_DIGITS,
)
from apps.core.models import DocumentNumberRule
from apps.core.numbering import issue_document_number
from apps.core.stock_csv_import import (
    CSV_COLUMN_NAMES,
    check_group_fields,
    group_stock_import_rows,
    parse_stock_csv_date,
    parse_stock_csv_decimal,
    posted_import_group_errors,
)
from apps.items.models import FundingSource, Item, Location, Supplier
from apps.stock.models import Transaction

from .models import (
    Receiving, ReceivingItem, increment_receiving_stock,
    resolve_receiving_source_document_number,
)


CSV_TEXT_LIMITS = {
    "import_group": 100,
    "receiving_type": 20,
    "supplier_code": 20,
    "sumber_dana_code": 20,
    "location_code": 20,
    "item_code": 50,
    "batch_lot": 100,
}

RECEIVING_CSV_HEADERS = (
    "import_group",
    "receiving_type",
    "receiving_date",
    "supplier_code",
    "sumber_dana_code",
    "location_code",
    "item_code",
    "quantity",
    "batch_lot",
    "expiry_date",
    "unit_price",
)

APP_RECEIVING_CSV_HEADERS = (*RECEIVING_CSV_HEADERS, "paper_reference")


def _normalize_csv_text(value, *, row_num, field_name):
    normalized = unicodedata.normalize("NFC", str(value or "")).strip()
    if "\x00" in normalized:
        raise ValueError(
            f"Baris {row_num}: {field_name} mengandung null byte yang tidak diizinkan"
        )
    return normalized

def _validate_text_length(value, field_name, row_num, *, label=None):
    max_length = CSV_TEXT_LIMITS.get(field_name)
    if max_length is None:
        return
    if len(value) > max_length:
        raise ValueError(
            f"Baris {row_num}: {label or field_name} maksimal {max_length} karakter"
        )

def _read_legacy_groups(csv_file):
    decoded = csv_file.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(decoded))

    # Normalize headers (strip whitespace, lowercase)
    if not reader.fieldnames:
        raise ValueError("Header CSV tidak ditemukan.")
    reader.fieldnames = [
        _normalize_csv_text(h, row_num=1, field_name="header").lower()
        for h in reader.fieldnames
    ]

    required_columns = {
        "import_group",
        "receiving_date",
        "item_code",
        "sumber_dana_code",
        "location_code",
        "quantity",
    }
    missing_columns = sorted(required_columns - set(reader.fieldnames))
    if missing_columns:
        raise ValueError(
            "Kolom wajib tidak ditemukan: " + ", ".join(missing_columns)
        )

    # Group rows by import_group; official numbers are issued on commit.
    grouped = defaultdict(list)
    for row_num, row in enumerate(reader, start=2):
        row = {
            (k or "").strip(): _normalize_csv_text(
                v,
                row_num=row_num,
                field_name=(k or "kolom"),
            )
            for k, v in row.items()
            if k is not None
        }
        if not row.get("import_group"):
            raise ValueError(f"Baris {row_num}: import_group kosong")
        _validate_text_length(
            row["import_group"],
            "import_group",
            row_num,
        )
        grouped[row["import_group"]].append((row_num, row))

    return grouped


@dataclass
class PreparedReceipt:
    document: Receiving
    lines: list


def _prepare_receipts(groups, actor, *, application_format):
    """Validate receipt groups with the same rules for both CSV entry points.

    Both the application import and the legacy Admin import reject inactive
    master data, future dates, conflicting header values inside a group, and
    groups that are already posted. ``application_format`` only selects the
    presentation: Indonesian column labels, the required paper reference and
    aggregated error reporting (application) versus the legacy column names and
    fail-on-first-error behavior (Admin).
    """
    lookups = {}
    for field, model, key in (
        ("item_code", Item, "kode_barang"),
        ("location_code", Location, "code"),
        ("sumber_dana_code", FundingSource, "code"),
        ("supplier_code", Supplier, "code"),
    ):
        codes = {row.get(field) for rows in groups.values() for _, row in rows if row.get(field)}
        lookups[field] = model.objects.filter(is_active=True).in_bulk(codes, field_name=key)

    prepared, errors = [], []
    for group, rows in groups.items():
        try:
            prepared.append(
                _prepare_receipt(
                    group, rows, actor, lookups, application_format=application_format,
                )
            )
        except (ValueError, ValidationError) as exc:
            if not application_format:
                raise
            errors.extend(exc.messages if isinstance(exc, ValidationError) else [str(exc)])
    if errors:
        raise ValidationError(errors)
    return prepared


def _prepare_receipt(group, rows, actor, lookups, *, application_format):
    column_names = CSV_COLUMN_NAMES if application_format else {}

    def lookup(field, code, line):
        label = column_names.get(field, field)
        if not code:
            raise ValueError(f"Baris {line}: {label} kosong")
        _validate_text_length(code, field, line, label=label)
        if code not in lookups[field]:
            raise ValueError(f"Baris {line}: {label} '{code}' tidak ditemukan")
        return lookups[field][code]

    first_line, first = rows[0]
    check_group_fields(
        rows,
        (
            ("paper_reference",) if application_format else ()
        ) + ("receiving_date", "receiving_type", "supplier_code"),
        labels=column_names,
    )
    receiving_date = parse_stock_csv_date(
        first.get("receiving_date"), first_line, column_names.get("receiving_date", "receiving_date"),
    )
    if receiving_date > timezone.localdate():
        date_label = column_names.get("receiving_date", "receiving_date")
        raise ValueError(f"Baris {first_line}: {date_label} tidak boleh di masa depan.")
    receiving_type = first.get("receiving_type") or "GRANT"
    _validate_text_length(
        receiving_type, "receiving_type", first_line, label=column_names.get("receiving_type"),
    )
    header_funding = lookup("sumber_dana_code", first.get("sumber_dana_code"), first_line)
    header_location = lookup("location_code", first.get("location_code"), first_line)
    supplier_code = first.get("supplier_code")
    supplier = lookup("supplier_code", supplier_code, first_line) if supplier_code else None
    document = Receiving(
        import_group=group,
        paper_reference=first["paper_reference"] if application_format else "",
        receiving_type=receiving_type,
        receiving_date=receiving_date,
        supplier=supplier,
        sumber_dana=header_funding,
        status=Receiving.Status.VERIFIED,
        created_by=actor,
        verified_by=actor,
    )
    try:
        document.full_clean(
            validate_unique=not application_format,
            exclude=["sumber_dana", "supplier", "created_by", "verified_by"],
        )
    except ValidationError as exc:
        raise ValueError(f"Baris {first_line}: " + "; ".join(exc.messages)) from exc

    parsed_lines = []
    layer_totals = defaultdict(Decimal)
    layer_metadata = {}
    for line, row in rows:
        item = lookup("item_code", row.get("item_code"), line)
        quantity = parse_stock_csv_decimal(
            row.get("quantity"), line, column_names.get("quantity", "quantity"),
            required=True, must_be_positive=True, max_digits=12, decimal_places=2,
        )
        unit_price = parse_stock_csv_decimal(
            row.get("unit_price", "0"), line, column_names.get("unit_price", "unit_price"),
            must_be_non_negative=True, max_digits=PRICE_MAX_DIGITS,
            decimal_places=PRICE_DECIMAL_PLACES,
        )
        batch_lot = row.get("batch_lot") or f"SALDO-{line:04d}"
        _validate_text_length(batch_lot, "batch_lot", line, label=column_names.get("batch_lot"))
        expiry = row.get("expiry_date")
        expiry_label = column_names.get("expiry_date", "expiry_date")
        expiry_date = parse_stock_csv_date(expiry, line, expiry_label) if expiry else None
        if expiry_date is None and item.requires_expiry_date:
            raise ValueError(f"Baris {line}: {expiry_label} wajib diisi untuk item '{item.kode_barang}'.")
        funding = (
            lookup("sumber_dana_code", row["sumber_dana_code"], line)
            if row.get("sumber_dana_code") else header_funding
        )
        location = (
            lookup("location_code", row["location_code"], line)
            if row.get("location_code") else header_location
        )
        layer = (item.pk, location.pk, batch_lot, funding.pk)
        if layer_metadata.setdefault(layer, (expiry_date, unit_price)) != (expiry_date, unit_price):
            price_label = column_names.get("unit_price", "unit_price")
            raise ValueError(
                f"Baris {line}: {expiry_label} atau {price_label} berbeda pada lapisan stok yang sama."
            )
        layer_totals[layer] += quantity
        parse_stock_csv_decimal(
            str(layer_totals[layer]), line, "total jumlah" if application_format else "total quantity",
            max_digits=12, decimal_places=2,
        )
        parsed_lines.append(
            ReceivingItem(
                receiving=document, item=item, quantity=quantity, batch_lot=batch_lot,
                expiry_date=expiry_date, unit_price=unit_price, location=location,
                posted_sumber_dana=funding, received_by=actor,
            )
        )
    return PreparedReceipt(document, parsed_lines)


def prepare_receiving_csv(rows, actor):
    # Confirmation runs this validation again before any receipt is posted.
    return _prepare_receipts(
        group_stock_import_rows(rows, Receiving), actor, application_format=True,
    )


def post_receiving_csv(receipts, actor, batch=None):
    # Lock the numbering rule before inserting import identities in either entry point.
    list(DocumentNumberRule.objects.select_for_update().filter(key=DocumentNumberRule.Key.RECEIVING))
    counts = {"receivings": 0, "items": 0, "stock": 0, "transactions": 0}
    for receipt in receipts:
        document = receipt.document
        document.import_batch = batch
        document.verified_at = timezone.now()
        if batch is None:
            document.notes = (
                f"Imported via CSV (group {document.import_group}) on "
                f"{document.verified_at:%Y-%m-%d %H:%M}"
            )
        document.save()
        issue_document_number(
            DocumentNumberRule.Key.RECEIVING,
            business_date=document.receiving_date, target=document, actor=actor,
        )
        counts["receivings"] += 1
        for item in receipt.lines:
            source = resolve_receiving_source_document_number(
                document, item=item.item, location=item.location,
                batch_lot=item.batch_lot, sumber_dana=item.posted_sumber_dana,
            )
            item.posted_source_document_number = source
            item.received_at = document.verified_at
            item.save()
            layer = {
                "item": item.item, "location": item.location, "batch_lot": item.batch_lot,
                "sumber_dana": item.posted_sumber_dana, "source_document_number": source,
                "quantity": item.quantity, "unit_price": item.unit_price,
            }
            increment_receiving_stock(
                **layer, expiry_date=item.expiry_date, receiving_ref=document,
            )
            Transaction.objects.create(
                **layer, transaction_type=Transaction.TransactionType.IN,
                reference_type=Transaction.ReferenceType.RECEIVING,
                reference_id=document.pk, user=actor,
                notes=f"Import penerimaan: {document.document_number}",
            )
            counts["items"] += 1
            counts["stock"] += 1
            counts["transactions"] += 1
    return counts


@transaction.atomic
def post_legacy_receiving_csv(csv_file, actor):
    groups = _read_legacy_groups(csv_file)
    posted_errors = posted_import_group_errors(groups, Receiving, label="import_group")
    if posted_errors:
        raise ValueError(posted_errors[0])
    receipts = _prepare_receipts(groups, actor, application_format=False)
    return post_receiving_csv(receipts, actor)
