"""Validate and post completed standalone distributions from a CSV."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.core.models import DocumentNumberRule
from apps.core.stock_csv_import import (
    CSV_COLUMN_NAMES,
    check_group_fields,
    group_stock_import_rows,
    parse_stock_csv_date,
    parse_stock_csv_decimal,
)
from apps.items.models import Facility
from apps.stock.models import Stock

from .models import Distribution, DistributionItem
from .services import execute_stock_distribution, issue_distribution_number


LAYER_FIELDS = (
    "item_code", "batch_lot", "sumber_dana_code", "source_document_number",
)
HEADERS = (
    "import_group", "paper_reference", "distribution_type", "facility_code",
    "request_date", "distributed_date", *LAYER_FIELDS,
    "quantity_requested", "quantity_approved",
)
LEGACY_HEADERS = ("location_code",)
STOCK_FIELDS = (
    "item__kode_barang", "batch_lot", "sumber_dana__code",
    "source_document_number",
)


@dataclass
class PreparedDistribution:
    document: Distribution
    lines: list
    first_line: int


def _stock_key(stock):
    return (
        stock.item.kode_barang, stock.batch_lot, stock.sumber_dana.code,
        stock.source_document_number,
    )


def _prepare_distribution(group, rows, actor, facilities, stocks):
    first_line, first = rows[0]
    check_group_fields(rows, ("paper_reference", "distribution_type", "facility_code", "request_date", "distributed_date"))
    distribution_type = first["distribution_type"]
    if distribution_type not in Distribution.DistributionType.values:
        raise ValueError(f"Baris {first_line}: tipe_distribusi harus LPLPO atau SPECIAL_REQUEST.")
    facility = facilities.get(first["facility_code"])
    if facility is None:
        raise ValueError(f"Baris {first_line}: kode_fasilitas aktif tidak ditemukan.")
    if distribution_type == Distribution.DistributionType.LPLPO and facility.facility_type != Facility.FacilityType.PUSKESMAS:
        raise ValueError(f"Baris {first_line}: tujuan distribusi LPLPO harus Puskesmas.")
    request_date = parse_stock_csv_date(first["request_date"], first_line, CSV_COLUMN_NAMES["request_date"])
    delivered_on = parse_stock_csv_date(
        first["distributed_date"], first_line, CSV_COLUMN_NAMES["distributed_date"],
    )
    if not request_date <= delivered_on <= timezone.localdate():
        raise ValueError(
            f"Baris {first_line}: gunakan tanggal_permintaan ≤ tanggal_distribusi ≤ tanggal hari ini."
        )
    document = Distribution(
        import_group=group, paper_reference=first["paper_reference"],
        distribution_type=distribution_type, facility=facility,
        request_date=request_date, distributed_date=delivered_on, created_by=actor,
    )
    lines = []
    for line, row in rows:
        layer_key = tuple(row[field] for field in LAYER_FIELDS)
        matches = stocks.get(layer_key, {})
        location_code = row.get("location_code")
        if location_code:
            stock = matches.get(location_code)
        else:
            if len(matches) > 1:
                locations = ", ".join(sorted(matches))
                raise ValueError(
                    f"Baris {line}: lapisan stok cocok di beberapa lokasi ({locations}). "
                    "Periksa lokasi asal di catatan stok."
                )
            stock = next(iter(matches.values()), None)
        if not all(layer_key) or stock is None:
            raise ValueError(
                f"Baris {line}: lapisan stok tidak ditemukan. Periksa item, batch, sumber dana, "
                "nomor dokumen sumber, dan kode lokasi jika diisi pada CSV lama."
            )
        # Keep the preview tied to the same stock row when confirmation resolves it again.
        if row.setdefault("resolved_stock_id", stock.pk) != stock.pk:
            raise ValueError(f"Baris {line}: lapisan stok berubah. Unggah kembali CSV.")
        quantities = {
            field: parse_stock_csv_decimal(
                row[field], line, CSV_COLUMN_NAMES[field], required=True, must_be_positive=True,
                max_digits=12, decimal_places=2,
            )
            for field in ("quantity_requested", "quantity_approved")
        }
        lines.append(DistributionItem(distribution=document, stock=stock, item=stock.item, **quantities))
    return PreparedDistribution(document, lines, first_line)


def _check_available_stock(documents, stocks):
    demand = defaultdict(Decimal)
    for prepared in documents:
        for item in prepared.lines:
            stock = stocks.get(item.stock_id)
            if (
                stock is None
                or _stock_key(stock) != _stock_key(item.stock)
                or stock.location_id != item.stock.location_id
                or stock.location.code != item.stock.location.code
                or stock.expiry_date != item.stock.expiry_date
                or stock.unit_price != item.stock.unit_price
            ):
                raise ValidationError(f"Grup {prepared.document.import_group}: lapisan stok berubah. Unggah kembali CSV.")
            demand[stock.pk] += item.quantity_approved
            if demand[stock.pk] > stock.available_quantity:
                raise ValidationError(
                    f"Grup {prepared.document.import_group} (baris {prepared.first_line}): "
                    f"stok tidak cukup untuk {stock.picker_label}. "
                    f"Tersedia {stock.available_quantity}, total CSV {demand[stock.pk]}."
                )


def prepare_distribution_csv(rows, actor):
    groups = group_stock_import_rows(rows, Distribution)
    facility_codes = {row["facility_code"] for _, row in rows if row["facility_code"]}
    facilities = Facility.objects.filter(is_active=True).in_bulk(facility_codes, field_name="code")
    # Restrict SQL by the CSV's layer fields and retain every matching location.
    filters = {
        f"{lookup}__in": {row[field] for _, row in rows}
        for field, lookup in zip(LAYER_FIELDS, STOCK_FIELDS)
    }
    stock_rows = Stock.objects.filter(item__is_active=True, **filters).select_related(
        "item", "location", "sumber_dana",
    )
    requested_layers = {tuple(row[field] for field in LAYER_FIELDS) for _, row in rows}
    stocks = defaultdict(dict)
    for stock in stock_rows:
        key = _stock_key(stock)
        if key in requested_layers:
            stocks[key][stock.location.code] = stock
    documents, errors = [], []
    for group, group_rows in groups.items():
        try:
            documents.append(_prepare_distribution(group, group_rows, actor, facilities, stocks))
        except (ValueError, ValidationError) as exc:
            errors.extend(exc.messages if isinstance(exc, ValidationError) else [str(exc)])
    if errors:
        raise ValidationError(errors)
    _check_available_stock(documents, {
        item.stock_id: item.stock for prepared in documents for item in prepared.lines
    })
    return documents


def post_distribution_csv(documents, actor, batch):
    # Allocation also issues numbers before locking stock for reservations.
    list(DocumentNumberRule.objects.select_for_update().filter(
        key__in=(
            DocumentNumberRule.Key.DISTRIBUTION_LPLPO,
            DocumentNumberRule.Key.DISTRIBUTION_SPECIAL_REQUEST,
        ),
    ).order_by("key"))
    for prepared in documents:
        document = prepared.document
        document.import_batch = batch
        document.save()
        issue_distribution_number(document, actor)

    stock_ids = {item.stock_id for prepared in documents for item in prepared.lines}
    locked_stocks = {
        stock.pk: stock
        for stock in Stock.objects.select_for_update(of=("self",)).filter(
            pk__in=stock_ids, item__is_active=True,
        ).select_related("item", "location", "sumber_dana").order_by("pk")
    }
    _check_available_stock(documents, locked_stocks)
    for prepared in documents:
        for item in prepared.lines:
            item.save()
        document = prepared.document
        execute_stock_distribution(document, actor, delivered_on=document.distributed_date)
