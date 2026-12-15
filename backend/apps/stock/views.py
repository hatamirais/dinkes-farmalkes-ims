from collections import defaultdict
from decimal import Decimal
from datetime import datetime
from itertools import zip_longest
import csv
import logging
import unicodedata

from django.contrib import messages
from django.db import transaction as db_transaction
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import (
    Case,
    Count,
    Q,
    F,
    OuterRef,
    Min,
    Subquery,
    Sum,
    Value,
    When,
)
from django.db.models.functions import Coalesce
from django.http import JsonResponse, StreamingHttpResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from apps.core.csv_exports import sanitize_csv_row
from apps.core.date_ranges import local_day_start, local_next_day_start
from apps.core.decimal_validation import (
    STOCK_QUANTITY_DECIMAL_PLACES,
    STOCK_QUANTITY_MAX_DIGITS,
    parse_decimal_input,
    validate_decimal_precision,
)
from apps.core.decorators import perm_required
from apps.core.query_params import clean_search_term, parse_id_param
from apps.core.models import DocumentNumberRule
from apps.core.numbering import issue_document_number
from apps.core.rate_limits import export_endpoint_ratelimit
from apps.items.models import Facility, FundingSource, Item, Location
from apps.lplpo.models import LPLPO, LPLPOItem, normalize_whole_number
from apps.puskesmas.models import PuskesmasConsumptionEntry, PuskesmasReceiptConfirmation, PuskesmasReceiptConfirmationItem
from apps.users.models import User

from .forms import PuskesmasStockFilterForm, StockTransferForm
from .models import Stock, StockTransfer, StockTransferItem, Transaction
from .services import build_stock_list_context, iter_stock_list_csv_rows


logger = logging.getLogger(__name__)


INDONESIAN_MONTH_LABELS = {
    1: "Januari",
    2: "Februari",
    3: "Maret",
    4: "April",
    5: "Mei",
    6: "Juni",
    7: "Juli",
    8: "Agustus",
    9: "September",
    10: "Oktober",
    11: "November",
    12: "Desember",
}


def _get_month_label(month_number):
    return INDONESIAN_MONTH_LABELS.get(int(month_number), str(month_number))


SNAPSHOT_BASELINE_LPLPO_STATUSES = frozenset(
    {
        LPLPO.Status.SUBMITTED,
        LPLPO.Status.PIC_VERIFIED,
        LPLPO.Status.REJECTED_PIC,
        LPLPO.Status.REVIEWED,
        LPLPO.Status.APPROVED,
        LPLPO.Status.DISTRIBUTED,
        LPLPO.Status.CLOSED,
    }
)


def _get_latest_lplpo_facilities(year, facility_id=""):
    facilities = Facility.objects.filter(
        facility_type=Facility.FacilityType.PUSKESMAS,
        is_active=True,
    ).order_by("name")
    if facility_id:
        facilities = facilities.filter(pk=int(facility_id))

    latest_lplpo_queryset = (
        LPLPO.objects.filter(
            facility=OuterRef("pk"),
            tahun=year,
            status__in=SNAPSHOT_BASELINE_LPLPO_STATUSES,
        )
        .order_by("-bulan", "-id")
    )
    return list(
        facilities.annotate(
            latest_lplpo_id=Subquery(latest_lplpo_queryset.values("id")[:1]),
            latest_lplpo_month=Subquery(latest_lplpo_queryset.values("bulan")[:1]),
        )
    )


def _build_ledgers_stats(rows, *, quantity_key, quantity_alias=None):
    total_quantity = 0
    visible_facilities = set()
    for row in rows:
        visible_facilities.add(row["facility_id"])
        total_quantity += row[quantity_key]

    stats = {
        "total_facilities": len(visible_facilities),
        "total_rows": len(rows),
        "total_quantity": total_quantity,
    }
    if quantity_alias:
        stats[quantity_alias] = total_quantity
    return stats


def _matches_stock_search(item_obj, search_term):
    if not search_term:
        return True
    normalized_search = search_term.casefold()
    return normalized_search in (item_obj.kode_barang or "").casefold() or normalized_search in (
        item_obj.nama_barang or ""
    ).casefold()


def _default_ledger_stats(*, quantity_alias=None):
    stats = {
        "total_facilities": 0,
        "total_rows": 0,
        "total_quantity": 0,
    }
    if quantity_alias:
        stats[quantity_alias] = 0
    return stats


def _get_receiving_ledger_base_queryset(year, facility_id="", search_term=""):
    queryset = PuskesmasReceiptConfirmationItem.objects.filter(
        sbbk__status=PuskesmasReceiptConfirmation.ReceiptStatus.CONFIRMED,
        sbbk__received_date__year=year,
    )
    if facility_id:
        queryset = queryset.filter(sbbk__facility_id=int(facility_id))
    if search_term:
        queryset = queryset.filter(
            Q(item__kode_barang__icontains=search_term)
            | Q(item__nama_barang__icontains=search_term)
        )
    return queryset


def _get_receiving_ledger_queryset(base_queryset):
    return (
        base_queryset.values(
            "sbbk__facility_id",
            "sbbk__facility__name",
            "item_id",
            "item__kode_barang",
            "item__nama_barang",
            "batch_lot",
            "expiry_date",
            "unit_price",
        )
        .annotate(total_received=Coalesce(Sum("quantity"), Value(Decimal("0"))))
        .order_by(
            "sbbk__facility__name",
            "item__nama_barang",
            "batch_lot",
            "expiry_date",
            "unit_price",
        )
    )


def _build_receiving_ledger_stats(year, facility_id="", search_term=""):
    base_queryset = _get_receiving_ledger_base_queryset(
        year,
        facility_id=facility_id,
        search_term=search_term,
    )
    grouped_queryset = _get_receiving_ledger_queryset(base_queryset)
    aggregates = base_queryset.aggregate(
        total_facilities=Count("sbbk__facility_id", distinct=True),
        total_received=Coalesce(Sum("quantity"), Value(Decimal("0"))),
    )
    return {
        "total_facilities": aggregates["total_facilities"] or 0,
        "total_rows": grouped_queryset.count(),
        "total_quantity": normalize_whole_number(aggregates["total_received"]),
        "total_received": normalize_whole_number(aggregates["total_received"]),
    }


def _build_receiving_ledger_page(year, facility_id="", search_term="", page_number=None):
    base_queryset = _get_receiving_ledger_base_queryset(
        year,
        facility_id=facility_id,
        search_term=search_term,
    )
    grouped_queryset = _get_receiving_ledger_queryset(base_queryset)
    page = _paginate_ledger_rows(grouped_queryset, page_number)
    rows = []
    for row in page.object_list:
        rows.append(
            {
                "facility_id": row["sbbk__facility_id"],
                "facility_name": row["sbbk__facility__name"],
                "item_id": row["item_id"],
                "kode_barang": row["item__kode_barang"],
                "nama_barang": row["item__nama_barang"],
                "batch_lot": row["batch_lot"] or "-",
                "expiry_date": row["expiry_date"],
                "expiry_display": row["expiry_date"].strftime("%d/%m/%Y")
                if row["expiry_date"]
                else "-",
                "unit_price": row["unit_price"] or Decimal("0"),
                "total_received": normalize_whole_number(row["total_received"]),
            }
        )
    page.object_list = rows
    return {
        "rows": rows,
        "page": page,
        "stats": _build_receiving_ledger_stats(
            year,
            facility_id=facility_id,
            search_term=search_term,
        ),
    }


def _get_consumption_ledger_base_queryset(year, facility_id="", search_term=""):
    queryset = PuskesmasConsumptionEntry.objects.filter(consumption__tahun=year)
    if facility_id:
        queryset = queryset.filter(consumption__facility_id=int(facility_id))
    if search_term:
        queryset = queryset.filter(
            Q(item__kode_barang__icontains=search_term)
            | Q(item__nama_barang__icontains=search_term)
        )
    return queryset


def _get_consumption_ledger_queryset(base_queryset):
    return (
        base_queryset.values(
            "consumption__facility_id",
            "consumption__facility__name",
            "item_id",
            "item__kode_barang",
            "item__nama_barang",
            "item__kategori__name",
            "item__satuan__name",
        )
        .annotate(total_consumption=Coalesce(Sum("quantity"), Value(0)))
        .order_by(
            "consumption__facility__name",
            "item__kategori__sort_order",
            "item__nama_barang",
        )
    )


def _build_consumption_ledger_stats(year, facility_id="", search_term=""):
    base_queryset = _get_consumption_ledger_base_queryset(
        year,
        facility_id=facility_id,
        search_term=search_term,
    )
    grouped_queryset = _get_consumption_ledger_queryset(base_queryset)
    aggregates = base_queryset.aggregate(
        total_facilities=Count("consumption__facility_id", distinct=True),
        total_consumption=Coalesce(Sum("quantity"), Value(0)),
    )
    return {
        "total_facilities": aggregates["total_facilities"] or 0,
        "total_rows": grouped_queryset.count(),
        "total_quantity": int(aggregates["total_consumption"] or 0),
        "total_consumption": int(aggregates["total_consumption"] or 0),
    }


def _build_consumption_ledger_page(year, facility_id="", search_term="", page_number=None):
    base_queryset = _get_consumption_ledger_base_queryset(
        year,
        facility_id=facility_id,
        search_term=search_term,
    )
    grouped_queryset = _get_consumption_ledger_queryset(base_queryset)
    page = _paginate_ledger_rows(grouped_queryset, page_number)
    rows = []
    for row in page.object_list:
        rows.append(
            {
                "facility_id": row["consumption__facility_id"],
                "facility_name": row["consumption__facility__name"],
                "item_id": row["item_id"],
                "kode_barang": row["item__kode_barang"],
                "nama_barang": row["item__nama_barang"],
                "kategori": row["item__kategori__name"] or "Lainnya",
                "satuan": row["item__satuan__name"] or "-",
                "total_consumption": int(row["total_consumption"] or 0),
            }
        )
    page.object_list = rows
    return {
        "rows": rows,
        "page": page,
        "stats": _build_consumption_ledger_stats(
            year,
            facility_id=facility_id,
            search_term=search_term,
        ),
    }


def _build_puskesmas_stock_snapshot(
    year,
    facility_id="",
    search_term="",
    page_number=None,
    include_rows=True,
    paginate=True,
):
    facilities = _get_latest_lplpo_facilities(year, facility_id=facility_id)
    latest_facilities = [facility for facility in facilities if facility.latest_lplpo_id]
    if not latest_facilities:
        return {
            "rows": [],
            "page": _paginate_ledger_rows([], page_number),
            "stats": {
                "total_facilities": 0,
                "total_rows": 0,
                "total_quantity": 0,
                "total_item_rows": 0,
                "total_stock": 0,
            },
        }

    facility_state = {
        facility.pk: {
            "facility_name": facility.name,
            "base_month": int(facility.latest_lplpo_month),
            "latest_lplpo_id": int(facility.latest_lplpo_id),
        }
        for facility in latest_facilities
    }
    facility_ids = list(facility_state.keys())
    latest_lplpo_ids = [state["latest_lplpo_id"] for state in facility_state.values()]

    receipt_adjustments = defaultdict(int)
    receipt_rows = (
        PuskesmasReceiptConfirmationItem.objects.filter(
            sbbk__facility_id__in=facility_ids,
            sbbk__received_date__year=year,
            sbbk__status=PuskesmasReceiptConfirmation.ReceiptStatus.CONFIRMED,
        )
        .values("sbbk__facility_id", "item_id", "sbbk__received_date__month")
        .annotate(total=Coalesce(Sum("quantity"), Value(Decimal("0"))))
    )
    for row in receipt_rows:
        facility_pk = row["sbbk__facility_id"]
        if row["sbbk__received_date__month"] > facility_state[facility_pk]["base_month"]:
            receipt_adjustments[(facility_pk, row["item_id"])] += normalize_whole_number(row["total"])

    consumption_adjustments = defaultdict(int)
    consumption_rows = (
        PuskesmasConsumptionEntry.objects.filter(
            consumption__facility_id__in=facility_ids,
            consumption__tahun=year,
        )
        .values("consumption__facility_id", "item_id", "consumption__bulan")
        .annotate(total=Coalesce(Sum("quantity"), Value(0)))
    )
    for row in consumption_rows:
        facility_pk = row["consumption__facility_id"]
        if row["consumption__bulan"] > facility_state[facility_pk]["base_month"]:
            consumption_adjustments[(facility_pk, row["item_id"])] += int(row["total"] or 0)

    lplpo_items = list(
        LPLPOItem.objects.filter(lplpo_id__in=latest_lplpo_ids)
        .select_related("item", "item__satuan", "item__kategori", "lplpo", "lplpo__facility")
        .order_by("lplpo__facility__name", "item__kategori__sort_order", "item__nama_barang")
    )
    baseline_items = {(row.lplpo.facility_id, row.item_id): row for row in lplpo_items}
    adjustment_keys = set(receipt_adjustments.keys()) | set(consumption_adjustments.keys())
    row_keys = set(baseline_items.keys()) | adjustment_keys

    if not row_keys:
        return {
            "rows": [],
            "page": _paginate_ledger_rows([], page_number),
            "stats": {
                "total_facilities": 0,
                "total_rows": 0,
                "total_quantity": 0,
                "total_item_rows": 0,
                "total_stock": 0,
            },
        }

    baseline_item_ids = {row.item_id for row in lplpo_items}
    missing_item_ids = {item_id for _, item_id in row_keys if item_id not in baseline_item_ids}
    adjustment_items = {
        item.pk: item
        for item in Item.objects.filter(pk__in=missing_item_ids).select_related("satuan", "kategori")
    }

    def _get_snapshot_item_obj(row_key):
        baseline_row = baseline_items.get(row_key)
        if baseline_row is not None:
            return baseline_row.item
        return adjustment_items[row_key[1]]

    stock_rows = []
    total_stock = 0
    total_rows = 0
    visible_facilities = set()
    for facility_pk, item_id in sorted(
        row_keys,
        key=lambda key: (
            facility_state[key[0]]["facility_name"],
            _get_snapshot_item_obj(key).kategori.sort_order
            if _get_snapshot_item_obj(key).kategori
            else 999999,
            _get_snapshot_item_obj(key).nama_barang,
        ),
    ):
        baseline_row = baseline_items.get((facility_pk, item_id))
        item_obj = _get_snapshot_item_obj((facility_pk, item_id))
        if not _matches_stock_search(item_obj, search_term):
            continue

        receipt_adjustment = receipt_adjustments[(facility_pk, item_id)]
        consumption_adjustment = consumption_adjustments[(facility_pk, item_id)]
        baseline_stock = (
            normalize_whole_number(baseline_row.stock_keseluruhan)
            if baseline_row is not None
            else 0
        )
        current_stock = baseline_stock + receipt_adjustment - consumption_adjustment
        total_stock += current_stock
        total_rows += 1
        visible_facilities.add(facility_pk)

        if not include_rows:
            continue

        category_name = item_obj.kategori.name if item_obj.kategori else "Lainnya"
        minimum_stock = normalize_whole_number(item_obj.minimum_stock)
        base_month = facility_state[facility_pk]["base_month"]
        stock_rows.append(
            {
                "facility_id": facility_pk,
                "facility_name": facility_state[facility_pk]["facility_name"],
                "item_id": item_obj.pk,
                "kode_barang": item_obj.kode_barang,
                "nama_barang": item_obj.nama_barang,
                "kategori": category_name,
                "kategori_key": unicodedata.normalize("NFC", category_name).strip().casefold(),
                "satuan": item_obj.satuan.name if item_obj.satuan else "-",
                "stock_current": current_stock,
                "minimum_stock": minimum_stock,
                "is_below_threshold": current_stock < minimum_stock,
                "base_month": base_month,
                "base_month_label": _get_month_label(base_month),
                "receipt_adjustment": receipt_adjustment,
                "consumption_adjustment": consumption_adjustment,
            }
        )

    stats = {
        "total_facilities": len(visible_facilities),
        "total_rows": total_rows,
        "total_quantity": total_stock,
        "total_item_rows": total_rows,
        "total_stock": total_stock,
    }
    if not include_rows:
        return {
            "rows": [],
            "page": _paginate_ledger_rows([], page_number),
            "stats": stats,
        }

    if not paginate:
        return {
            "rows": stock_rows,
            "page": None,
            "stats": stats,
        }

    page = _paginate_ledger_rows(stock_rows, page_number)
    page.object_list = list(page.object_list)
    return {
        "rows": list(page.object_list),
        "page": page,
        "stats": stats,
    }


def _paginate_ledger_rows(rows, page_number):
    paginator = Paginator(rows, 25)
    return paginator.get_page(page_number)


@login_required
@perm_required("stock.view_stock")
def puskesmas_stock(request):
    if request.user.role == User.Role.PUSKESMAS:
        raise PermissionDenied("Operator Puskesmas tidak dapat mengakses stok Puskesmas lintas fasilitas.")

    initial = PuskesmasStockFilterForm.get_default_initial()
    effective_get = request.GET.copy()
    for key, value in initial.items():
        if not effective_get.get(key):
            effective_get[key] = str(value)

    filter_form = PuskesmasStockFilterForm(effective_get)
    selected_facility = None
    active_tab = PuskesmasStockFilterForm.TAB_STOCK
    search_term = ""
    selected_year = initial["year"]
    ledger_rows = []
    ledger_page = _paginate_ledger_rows([], request.GET.get("page"))
    ledger_stats = _default_ledger_stats()
    receiving_rows = []
    consumption_rows = []
    stock_rows = []
    receiving_stats = _default_ledger_stats(quantity_alias="total_received")
    consumption_stats = _default_ledger_stats(quantity_alias="total_consumption")
    stock_stats = {
        "total_facilities": 0,
        "total_rows": 0,
        "total_quantity": 0,
        "total_item_rows": 0,
        "total_stock": 0,
    }

    if filter_form.is_valid():
        selected_year = filter_form.cleaned_data["year"]
        selected_facility_id = filter_form.cleaned_data["facility"]
        active_tab = filter_form.cleaned_data["tab"]
        search_term = filter_form.cleaned_data["q"]
        if selected_facility_id:
            selected_facility = Facility.objects.filter(pk=int(selected_facility_id)).first()

        if active_tab == PuskesmasStockFilterForm.TAB_RECEIVING:
            receiving_ledger = _build_receiving_ledger_page(
                selected_year,
                facility_id=selected_facility_id,
                search_term=search_term,
                page_number=request.GET.get("page"),
            )
            receiving_rows = receiving_ledger["rows"]
            receiving_stats = receiving_ledger["stats"]
            ledger_rows = receiving_rows
            ledger_page = receiving_ledger["page"]
            ledger_stats = receiving_stats
            consumption_stats = _build_consumption_ledger_stats(
                selected_year,
                facility_id=selected_facility_id,
                search_term=search_term,
            )
            stock_stats = _build_puskesmas_stock_snapshot(
                selected_year,
                facility_id=selected_facility_id,
                search_term=search_term,
                include_rows=False,
            )["stats"]
        elif active_tab == PuskesmasStockFilterForm.TAB_CONSUMPTION:
            consumption_ledger = _build_consumption_ledger_page(
                selected_year,
                facility_id=selected_facility_id,
                search_term=search_term,
                page_number=request.GET.get("page"),
            )
            consumption_rows = consumption_ledger["rows"]
            consumption_stats = consumption_ledger["stats"]
            ledger_rows = consumption_rows
            ledger_page = consumption_ledger["page"]
            ledger_stats = consumption_stats
            receiving_stats = _build_receiving_ledger_stats(
                selected_year,
                facility_id=selected_facility_id,
                search_term=search_term,
            )
            stock_stats = _build_puskesmas_stock_snapshot(
                selected_year,
                facility_id=selected_facility_id,
                search_term=search_term,
                include_rows=False,
            )["stats"]
        else:
            stock_snapshot = _build_puskesmas_stock_snapshot(
                selected_year,
                facility_id=selected_facility_id,
                search_term=search_term,
                page_number=request.GET.get("page"),
            )
            stock_rows = stock_snapshot["rows"]
            stock_stats = stock_snapshot["stats"]
            ledger_rows = stock_rows
            ledger_page = stock_snapshot["page"]
            ledger_stats = stock_stats
            receiving_stats = _build_receiving_ledger_stats(
                selected_year,
                facility_id=selected_facility_id,
                search_term=search_term,
            )
            consumption_stats = _build_consumption_ledger_stats(
                selected_year,
                facility_id=selected_facility_id,
                search_term=search_term,
            )

        logger.info(
            "puskesmas_stock_viewed",
            extra={
                "username": request.user.username,
                "role": request.user.role,
                "year": selected_year,
                "facility_id": int(selected_facility_id) if selected_facility_id else None,
                "tab": active_tab,
                "has_search_term": bool(search_term),
            },
        )

    tabs = [
        {
            "key": PuskesmasStockFilterForm.TAB_RECEIVING,
            "label": "Penerimaan",
            "count": receiving_stats.get("total_rows", 0),
        },
        {
            "key": PuskesmasStockFilterForm.TAB_CONSUMPTION,
            "label": "Pemakaian",
            "count": consumption_stats.get("total_rows", 0),
        },
        {
            "key": PuskesmasStockFilterForm.TAB_STOCK,
            "label": "Stok Saat Ini",
            "count": stock_stats.get("total_rows", 0),
        },
    ]

    return render(
        request,
        "stock/puskesmas_stock.html",
        {
            "filter_form": filter_form,
            "selected_facility": selected_facility,
            "selected_year": selected_year,
            "search_term": search_term,
            "active_tab": active_tab,
            "tabs": tabs,
            "ledger_page": ledger_page,
            "ledger_rows": ledger_rows,
            "ledger_stats": ledger_stats,
            "receiving_rows": receiving_rows,
            "receiving_stats": receiving_stats,
            "consumption_rows": consumption_rows,
            "consumption_stats": consumption_stats,
            "stock_rows": stock_rows,
            "stock_stats": stock_stats,
        },
    )


@login_required
@perm_required("stock.view_stock")
def stock_list(request):
    return render(
        request,
        "stock/stock_list.html",
        build_stock_list_context(request.GET),
    )


class _CsvEcho:
    def write(self, value):
        return value


@login_required
@perm_required("stock.view_stock")
@export_endpoint_ratelimit
@require_safe
@never_cache
def stock_export_csv(request):
    def generate_csv():
        writer = csv.writer(_CsvEcho())
        yield "\ufeff"
        yield writer.writerow((
            "Kode Barang",
            "Nama Barang",
            "Satuan",
            "Lokasi",
            "Batch / Lot",
            "Nomor Dokumen Sumber",
            "Tanggal Kedaluwarsa",
            "Status Kedaluwarsa",
            "Stok Fisik",
            "Reserved",
            "Stok Tersedia",
            "Sumber Dana",
        ))
        for row in iter_stock_list_csv_rows(request.GET):
            yield writer.writerow(sanitize_csv_row(row))

    return StreamingHttpResponse(
        generate_csv(),
        content_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="stok-barang.csv"'},
    )


@login_required
@perm_required("stock.view_transaction")
def transaction_list(request):
    # The id tiebreaker keeps page boundaries stable for rows sharing a timestamp.
    queryset = Transaction.objects.select_related("item", "user", "location").order_by(
        "-created_at", "-id"
    )

    search = clean_search_term(request.GET.get("q", ""))
    if search:
        # Match the small Item table first and filter the ledger by item_id, so
        # the ledger query does not join Item to evaluate the item icontains.
        matching_items = Item.objects.filter(
            Q(kode_barang__icontains=search) | Q(nama_barang__icontains=search)
        ).values("pk")
        queryset = queryset.filter(
            Q(item_id__in=matching_items)
            | Q(batch_lot__icontains=search)
            | Q(notes__icontains=search)
        )

    tx_type = clean_search_term(request.GET.get("type"), 50)
    if tx_type:
        queryset = queryset.filter(transaction_type=tx_type)

    paginator = Paginator(queryset, 25)
    transactions = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "stock/transaction_list.html",
        {
            "transactions": transactions,
            "search": search,
            "selected_type": tx_type or "",
            "type_in": "selected" if tx_type == "IN" else "",
            "type_out": "selected" if tx_type == "OUT" else "",
            "type_adjust": "selected" if tx_type == "ADJUST" else "",
            "type_return": "selected" if tx_type == "RETURN" else "",
        },
    )


@login_required
@perm_required("stock.view_stock")
def stock_card_select(request):
    """Landing page for selecting an item to view its stock card."""
    recent_ids = request.session.get("stock_card_recent_items", [])
    recent_items = []
    if recent_ids:
        items_by_id = {
            item.id: item
            for item in Item.objects.filter(
                id__in=recent_ids, is_active=True
            ).select_related("satuan", "kategori")
        }
        recent_items = [
            items_by_id[item_id] for item_id in recent_ids if item_id in items_by_id
        ]

    return render(
        request,
        "stock/stock_card_select.html",
        {"recent_items": recent_items},
    )


def _parse_filter_date(value):
    """Parse a date string from dd/mm/yyyy or yyyy-mm-dd format."""
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _get_day_range_bounds(*, date_from=None, date_to=None):
    """Return half-open ``[start_at, end_before)`` aware bounds for local dates.

    ``end_before`` is local midnight of the day after ``date_to``; use it with
    ``created_at__lt``. This selects the same rows as an inclusive 23:59:59.999999
    upper bound while keeping the filter sargable.
    """
    start_at = local_day_start(date_from) if date_from else None
    end_before = local_next_day_start(date_to) if date_to else None
    return start_at, end_before


def _stock_card_funding_key(sumber_dana_id):
    return sumber_dana_id or 0


def _stock_card_source_key(source_document_number):
    return source_document_number or ""


def _stock_card_batch_key(batch_lot):
    return batch_lot or ""


def _get_stock_card_activity_label(tx):
    if tx.reference_type == Transaction.ReferenceType.TRANSFER:
        if tx.transaction_type == Transaction.TransactionType.IN:
            return "Mutasi Masuk"
        return "Mutasi Keluar"

    activity_labels = {
        Transaction.ReferenceType.RECEIVING: "Penerimaan",
        Transaction.ReferenceType.DISTRIBUTION: "Distribusi",
        Transaction.ReferenceType.RECALL: "Recall",
        Transaction.ReferenceType.EXPIRED: "Kedaluwarsa",
        Transaction.ReferenceType.ALLOCATION: "Alokasi",
        Transaction.ReferenceType.ADJUSTMENT: "Penyesuaian",
        Transaction.ReferenceType.INITIAL_IMPORT: "Import Awal",
    }
    return activity_labels.get(tx.reference_type, tx.get_reference_type_display())


def _get_stock_card_counterparty_label(tx, *, facility_name, receiving_map, distribution_map, recall_map):
    internal_reference_types = {
        Transaction.ReferenceType.TRANSFER,
        Transaction.ReferenceType.EXPIRED,
        Transaction.ReferenceType.ALLOCATION,
        Transaction.ReferenceType.ADJUSTMENT,
        Transaction.ReferenceType.INITIAL_IMPORT,
    }
    if tx.reference_type in internal_reference_types:
        return facility_name
    if tx.reference_type == Transaction.ReferenceType.RECEIVING:
        return receiving_map.get(tx.reference_id, facility_name)
    if tx.reference_type == Transaction.ReferenceType.DISTRIBUTION:
        return distribution_map.get(tx.reference_id, "")
    if tx.reference_type == Transaction.ReferenceType.RECALL:
        return recall_map.get(tx.reference_id, "")
    return receiving_map.get(tx.reference_id, "")


def _build_stock_card_data(
    item, location_id=None, sumber_dana_id=None, date_from=None, date_to=None,
    *, include_current_stock=False,
):
    """Build per-sumber-dana stock card data for a given item.

    Returns a dict with:
      - funding_source_cards: list of card dicts grouped by sumber_dana
      - locations: available location filter options
      - funding_sources: available sumber_dana filter options
      - date_from / date_to: parsed dates
      - budget_year: current year
    """
    from collections import OrderedDict
    from apps.receiving.models import Receiving, ReceivingItem
    from apps.core.models import SystemSettings

    date_from_at, date_to_before = _get_day_range_bounds(
        date_from=date_from,
        date_to=date_to,
    )

    # Only the requested range is read as rows; the balance carried in from
    # before ``date_from`` is computed by a grouped aggregate further below.
    queryset = (
        Transaction.objects.filter(item=item)
        .select_related("location", "sumber_dana")
        .order_by("created_at", "id")
    )

    if location_id:
        queryset = queryset.filter(location_id=location_id)
    if sumber_dana_id:
        queryset = queryset.filter(sumber_dana_id=sumber_dana_id)
    if date_from_at:
        queryset = queryset.filter(created_at__gte=date_from_at)
    if date_to_before:
        queryset = queryset.filter(created_at__lt=date_to_before)

    transactions = list(queryset)
    facility_name = SystemSettings.get_settings().facility_name

    # Pre-fetch batch expiry dates keyed by the same stock scope used by transactions.
    stock_queryset = Stock.objects.filter(item=item)
    if location_id:
        stock_queryset = stock_queryset.filter(location_id=location_id)
    if sumber_dana_id:
        stock_queryset = stock_queryset.filter(sumber_dana_id=sumber_dana_id)
    batch_expiry_map = {
        (
            batch_lot,
            stock_location_id,
            stock_sumber_dana_id,
            source_document_number,
        ): expiry_date
        for (
            batch_lot,
            stock_location_id,
            stock_sumber_dana_id,
            source_document_number,
            expiry_date,
        ) in (
            stock_queryset
            .values_list(
                "batch_lot",
                "location_id",
                "sumber_dana_id",
                "source_document_number",
                "expiry_date",
            )
            .distinct()
        )
    }

    # ── Resolve document number labels ───────────────────────────────
    ref_id_sets = {}
    for tx in transactions:
        if tx.reference_id:
            ref_id_sets.setdefault(tx.reference_type, set()).add(tx.reference_id)

    reference_labels = {}
    receiving_supplier_map = {}
    distribution_facility_map = {}
    recall_supplier_map = {}

    recv_ids = ref_id_sets.get(Transaction.ReferenceType.RECEIVING, set())
    if recv_ids:
        from apps.receiving.models import Receiving
        receiving_docs = Receiving.objects.filter(id__in=recv_ids).select_related(
            "supplier",
            "facility",
        ).only(
            "id",
            "document_number",
            "supplier__name",
            "facility__name",
            "grant_origin",
        )
        reference_labels[Transaction.ReferenceType.RECEIVING] = {
            doc.id: doc.document_number for doc in receiving_docs
        }
        for r in receiving_docs:
            if r.supplier:
                receiving_supplier_map[r.id] = r.supplier.name
            elif r.grant_origin:
                receiving_supplier_map[r.id] = r.grant_origin
            elif r.facility:
                receiving_supplier_map[r.id] = r.facility.name

    dist_ids = ref_id_sets.get(Transaction.ReferenceType.DISTRIBUTION, set())
    if dist_ids:
        from apps.distribution.models import Distribution
        distribution_docs = Distribution.objects.filter(id__in=dist_ids).select_related(
            "facility"
        ).only("id", "document_number", "facility__name")
        reference_labels[Transaction.ReferenceType.DISTRIBUTION] = {
            doc.id: doc.document_number for doc in distribution_docs
        }
        for d in distribution_docs:
            if d.facility:
                distribution_facility_map[d.id] = d.facility.name

    recall_ids = ref_id_sets.get(Transaction.ReferenceType.RECALL, set())
    if recall_ids:
        from apps.recall.models import Recall
        recall_docs = Recall.objects.filter(id__in=recall_ids).select_related(
            "supplier"
        ).only("id", "document_number", "supplier__name")
        reference_labels[Transaction.ReferenceType.RECALL] = {
            doc.id: doc.document_number for doc in recall_docs
        }
        for recall in recall_docs:
            recall_supplier_map[recall.id] = recall.supplier.name if recall.supplier else ""

    expired_ids = ref_id_sets.get(Transaction.ReferenceType.EXPIRED, set())
    if expired_ids:
        from apps.expired.models import Expired

        reference_labels[Transaction.ReferenceType.EXPIRED] = {
            doc.id: doc.document_number
            for doc in Expired.objects.filter(id__in=expired_ids).only(
                "id",
                "document_number",
            )
        }

    transfer_ids = ref_id_sets.get(Transaction.ReferenceType.TRANSFER, set())
    if transfer_ids:
        reference_labels[Transaction.ReferenceType.TRANSFER] = {
            doc.id: doc.document_number
            for doc in StockTransfer.objects.filter(id__in=transfer_ids).only(
                "id",
                "document_number",
            )
        }

    # ── Group by funding source, source document, location, and batch ─
    sd_groups = OrderedDict()
    for tx in transactions:
        card_key = (
            _stock_card_funding_key(tx.sumber_dana_id),
            _stock_card_source_key(tx.source_document_number),
            tx.location_id or 0,
            _stock_card_batch_key(tx.batch_lot),
        )
        if card_key not in sd_groups:
            sd_groups[card_key] = {
                "sumber_dana": tx.sumber_dana,
                "source_document_number": _stock_card_source_key(
                    tx.source_document_number
                ),
                "location_id": tx.location_id or 0,
                "batch_lot": _stock_card_batch_key(tx.batch_lot),
                "transactions": [],
            }
        sd_groups[card_key]["transactions"].append(tx)

    opening_balances = {}
    if date_from_at:
        past_qs = Transaction.objects.filter(item=item, created_at__lt=date_from_at)
        if location_id:
            past_qs = past_qs.filter(location_id=location_id)
        if sumber_dana_id:
            past_qs = past_qs.filter(sumber_dana_id=sumber_dana_id)
        opening_balances = {
            (
                _stock_card_funding_key(row["sumber_dana_id"]),
                _stock_card_source_key(row["source_document_number"]),
                row["location_id"] or 0,
                _stock_card_batch_key(row["batch_lot"]),
            ): row["balance"]
            for row in past_qs.values(
                "sumber_dana_id",
                "source_document_number",
                "location_id",
                "batch_lot",
            ).annotate(
                balance=Coalesce(
                    Sum(
                        Case(
                            When(
                                transaction_type__in=[
                                    Transaction.TransactionType.IN,
                                    Transaction.TransactionType.RETURN,
                                ],
                                then=F("quantity"),
                            ),
                            default=-F("quantity"),
                        )
                    ),
                    Value(Decimal("0")),
                )
            )
        }
        opening_funding_ids = {
            funding_key
            for funding_key, _source_key, _location_key, _batch_key
            in opening_balances
            if funding_key
        }
        opening_funding_by_id = {
            funding.pk: funding
            for funding in FundingSource.objects.filter(pk__in=opening_funding_ids)
        }
        for card_key, opening_balance in opening_balances.items():
            if not opening_balance or card_key in sd_groups:
                continue
            sd_key, source_document_number, stock_location_id, batch_lot = card_key
            sd_groups[card_key] = {
                "sumber_dana": opening_funding_by_id.get(sd_key),
                "source_document_number": source_document_number,
                "location_id": stock_location_id,
                "batch_lot": batch_lot,
                "transactions": [],
            }

    grouped_sumber_dana_ids = [
        group["sumber_dana"].id
        for group in sd_groups.values()
        if group["sumber_dana"] is not None
    ]
    grouped_source_keys = [
        group["source_document_number"]
        for group in sd_groups.values()
    ]
    grouped_source_numbers = [
        group["source_document_number"]
        for group in sd_groups.values()
        if group["source_document_number"]
    ]
    grouped_location_ids = [
        group["location_id"]
        for group in sd_groups.values()
        if group["location_id"]
    ]
    location_rows = list(
        Location.objects.filter(
            Q(is_active=True) | Q(pk__in=grouped_location_ids)
        ).order_by("name")
    )
    location_names_by_id = {
        location.pk: location.name
        for location in location_rows
    }

    latest_receiving_prices = {}
    if grouped_sumber_dana_ids and grouped_source_numbers:
        latest_receiving_prices = {
            (
                _stock_card_funding_key(sumber_dana_id),
                _stock_card_source_key(document_number),
                receiving_location_id or 0,
                _stock_card_batch_key(batch_lot),
            ): unit_price
            for (
                sumber_dana_id,
                document_number,
                receiving_location_id,
                batch_lot,
                unit_price,
            ) in (
                ReceivingItem.objects.filter(
                    item=item,
                    receiving__sumber_dana_id__in=grouped_sumber_dana_ids,
                    receiving__document_number__in=grouped_source_numbers,
                    unit_price__gt=0,
                )
                .order_by(
                    "receiving__sumber_dana_id",
                    "receiving__document_number",
                    "location_id",
                    "batch_lot",
                    "-receiving__receiving_date",
                    "-pk",
                )
                .distinct(
                    "receiving__sumber_dana_id",
                    "receiving__document_number",
                    "location_id",
                    "batch_lot",
                )
                .values_list(
                    "receiving__sumber_dana_id",
                    "receiving__document_number",
                    "location_id",
                    "batch_lot",
                    "unit_price",
                )
            )
        }

    latest_stock_prices = {}
    if grouped_sumber_dana_ids or grouped_source_keys:
        stock_price_filter = Q()
        if grouped_sumber_dana_ids:
            stock_price_filter |= Q(sumber_dana_id__in=grouped_sumber_dana_ids)
        if any(group["sumber_dana"] is None for group in sd_groups.values()):
            stock_price_filter |= Q(sumber_dana__isnull=True)
        stock_price_filter &= Q(source_document_number__in=grouped_source_keys)
        latest_stock_prices = {
            (
                _stock_card_funding_key(sumber_dana_id),
                _stock_card_source_key(source_document_number),
                stock_location_id or 0,
                _stock_card_batch_key(batch_lot),
            ): unit_price
            for (
                sumber_dana_id,
                source_document_number,
                stock_location_id,
                batch_lot,
                unit_price,
            ) in (
                Stock.objects.filter(
                    item=item,
                )
                .filter(stock_price_filter)
                .exclude(unit_price=0)
                .order_by(
                    "sumber_dana_id",
                    "source_document_number",
                    "location_id",
                    "batch_lot",
                    "-pk",
                )
                .distinct(
                    "sumber_dana_id",
                    "source_document_number",
                    "location_id",
                    "batch_lot",
                )
                .values_list(
                    "sumber_dana_id",
                    "source_document_number",
                    "location_id",
                    "batch_lot",
                    "unit_price",
                )
            )
        }

    tx_price_keys = {
        (
            _stock_card_funding_key(tx.sumber_dana_id),
            _stock_card_source_key(tx.source_document_number),
            tx.location_id or 0,
            _stock_card_batch_key(tx.batch_lot),
        )
        for tx in transactions
    }
    tx_price_filter = Q()
    has_tx_price_filter = False
    if grouped_sumber_dana_ids:
        tx_price_filter |= Q(sumber_dana_id__in=grouped_sumber_dana_ids)
        has_tx_price_filter = True
    if any(
        funding_key == 0
        for funding_key, _source_key, _location_key, _batch_key in tx_price_keys
    ):
        tx_price_filter |= Q(sumber_dana__isnull=True)
        has_tx_price_filter = True
    tx_price_filter &= Q(source_document_number__in=grouped_source_keys)
    latest_transaction_prices = {}
    if has_tx_price_filter:
        latest_transaction_prices = {
            (
                _stock_card_funding_key(sumber_dana_id),
                _stock_card_source_key(source_document_number),
                tx_location_id or 0,
                _stock_card_batch_key(batch_lot),
            ): unit_price
            for (
                sumber_dana_id,
                source_document_number,
                tx_location_id,
                batch_lot,
                unit_price,
            ) in (
                Transaction.objects.filter(item=item)
                .filter(tx_price_filter)
                .exclude(unit_price__isnull=True)
                .exclude(unit_price=0)
                .order_by(
                    "sumber_dana_id",
                    "source_document_number",
                    "location_id",
                    "batch_lot",
                    "-created_at",
                    "-id",
                )
                .distinct(
                    "sumber_dana_id",
                    "source_document_number",
                    "location_id",
                    "batch_lot",
                )
                .values_list(
                    "sumber_dana_id",
                    "source_document_number",
                    "location_id",
                    "batch_lot",
                    "unit_price",
                )
            )
        }

    earliest_receiving_years = {}
    if grouped_sumber_dana_ids and grouped_source_numbers:
        earliest_receiving_years = {
            (
                _stock_card_funding_key(row["sumber_dana_id"]),
                _stock_card_source_key(row["document_number"]),
            ): row["first_date"].year
            for row in (
                Receiving.objects.filter(
                    sumber_dana_id__in=grouped_sumber_dana_ids,
                    document_number__in=grouped_source_numbers,
                    items__item=item,
                )
                .values("sumber_dana_id", "document_number")
                .annotate(first_date=Min("receiving_date"))
            )
            if row["first_date"] is not None
        }
        receiving_transaction_refs = list(
            Transaction.objects.filter(
                item=item,
                reference_type=Transaction.ReferenceType.RECEIVING,
                sumber_dana_id__in=grouped_sumber_dana_ids,
                source_document_number__in=grouped_source_numbers,
            )
            .exclude(reference_id__isnull=True)
            .values_list("sumber_dana_id", "source_document_number", "reference_id")
            .distinct()
        )
        receiving_dates = {
            receiving_id: receiving_date
            for receiving_id, receiving_date in Receiving.objects.filter(
                pk__in={
                    reference_id
                    for _sumber_dana_id, _source_document_number, reference_id
                    in receiving_transaction_refs
                }
            ).values_list("pk", "receiving_date")
        }
        for sumber_dana_id, source_document_number, reference_id in receiving_transaction_refs:
            receiving_date = receiving_dates.get(reference_id)
            if receiving_date is None:
                continue
            key = (
                _stock_card_funding_key(sumber_dana_id),
                _stock_card_source_key(source_document_number),
            )
            year = receiving_date.year
            existing_year = earliest_receiving_years.get(key)
            if existing_year is None or year < existing_year:
                earliest_receiving_years[key] = year

    # ── Compute opening balances, running balances, and unit prices ───
    funding_source_cards = []
    for card_key, group in sd_groups.items():
        sd_key, source_document_number, stock_location_id, batch_lot = card_key
        sd_txs = group["transactions"]
        sd_obj = group["sumber_dana"]

        opening_balance = opening_balances.get(card_key, Decimal("0"))

        # Unit price from the exact stock-card source layer.
        # Fallback chain:
        #   1. Stock.unit_price matching funding source + source document + location + batch
        #   2. Latest Transaction.unit_price matching that same scope
        #   3. ReceivingItem matching funding source + source document + location + batch
        unit_price = Decimal("0")
        unit_price = latest_stock_prices.get(card_key, Decimal("0"))

        if not unit_price:
            unit_price = latest_transaction_prices.get(card_key, Decimal("0"))

        if not unit_price and sd_key:
            unit_price = latest_receiving_prices.get(card_key, Decimal("0"))

        # Running balance and totals
        current_balance = opening_balance
        total_in = Decimal("0")
        total_out = Decimal("0")

        for tx in sd_txs:
            tx_in = Decimal("0")
            tx_out = Decimal("0")

            if tx.transaction_type in [
                Transaction.TransactionType.IN,
                Transaction.TransactionType.RETURN,
            ]:
                tx_in = tx.quantity
                current_balance += tx_in
                if tx.reference_type != Transaction.ReferenceType.TRANSFER:
                    total_in += tx_in
            else:
                tx_out = tx.quantity
                current_balance -= tx_out
                if tx.reference_type != Transaction.ReferenceType.TRANSFER:
                    total_out += tx_out

            tx.tx_in = tx_in
            tx.tx_out = tx_out
            tx.running_balance = current_balance
            tx.reference_label = reference_labels.get(
                tx.reference_type, {}
            ).get(
                tx.reference_id,
                f"{tx.reference_type}-{tx.reference_id}",
            )
            tx.dari_kepada = _get_stock_card_counterparty_label(
                tx,
                facility_name=facility_name,
                receiving_map=receiving_supplier_map,
                distribution_map=distribution_facility_map,
                recall_map=recall_supplier_map,
            )
            tx.location_label = tx.location.name if tx.location_id else ""

            # Expiry date from batch if available (pre-fetched)
            tx.expiry_display = ""
            if tx.batch_lot:
                batch_scope = (
                    tx.batch_lot,
                    tx.location_id,
                    tx.sumber_dana_id,
                    tx.source_document_number,
                )
                expiry_date = batch_expiry_map.get(batch_scope)
                if expiry_date:
                    tx.expiry_display = expiry_date.strftime("%d/%m/%Y")
                elif batch_scope in batch_expiry_map:
                    tx.expiry_display = "Tanpa kedaluwarsa"

            # Mark transfers for informational display
            tx.is_transfer_transaction = tx.reference_type == Transaction.ReferenceType.TRANSFER
            tx.transfer_quantity = tx.quantity if tx.is_transfer_transaction else None
            tx.activity_label = _get_stock_card_activity_label(tx)

        # Determine Tahun Anggaran from earliest receiving year
        tahun_anggaran = earliest_receiving_years.get(
            (sd_key, source_document_number),
            timezone.now().year,
        )

        funding_source_cards.append({
            "sumber_dana": sd_obj,
            "source_document_number": source_document_number,
            "location_id": stock_location_id,
            "location_name": location_names_by_id.get(stock_location_id, ""),
            "batch_lot": batch_lot,
            "unit_price": unit_price,
            "opening_balance": opening_balance,
            "show_opening_balance": bool(date_from),
            "closing_balance": current_balance,
            "total_in": total_in,
            "total_out": total_out,
            "transactions": sd_txs,
            "tahun_anggaran": tahun_anggaran,
        })

    # ── Filter dropdown data ─────────────────────────────────────────
    locations_list = []
    for loc in location_rows:
        if not loc.is_active:
            continue
        locations_list.append({
            "id": loc.id,
            "name": loc.name,
            "selected": "selected" if location_id == str(loc.id) else "",
        })

    funding_sources_list = []
    for sd in FundingSource.objects.filter(is_active=True):
        funding_sources_list.append({
            "id": sd.id,
            "name": f"{sd.code} - {sd.name}",
            "selected": "selected" if sumber_dana_id == str(sd.id) else "",
        })

    data = {
        "funding_source_cards": funding_source_cards,
        "locations": locations_list,
        "funding_sources": funding_sources_list,
        "budget_year": timezone.now().year,
    }
    if include_current_stock:
        current_stock = stock_queryset.aggregate(
            physical=Sum("quantity", default=0),
            reserved=Sum("reserved", default=0),
        )
        current_stock["available"] = current_stock["physical"] - current_stock["reserved"]
        data["current_stock"] = current_stock
    return data


@login_required
@perm_required("stock.view_stock")
def stock_card_detail(request, item_id):
    """View the stock card (running balance) for a specific item, grouped by sumber dana."""
    item = get_object_or_404(Item, pk=item_id)

    recent_ids = request.session.get("stock_card_recent_items", [])
    recent_ids = [rid for rid in recent_ids if rid != item.id]
    recent_ids.insert(0, item.id)
    request.session["stock_card_recent_items"] = recent_ids[:8]

    location_id = parse_id_param(request.GET.get("location"))
    sumber_dana_id = parse_id_param(request.GET.get("sumber_dana"))
    date_from_raw = request.GET.get("date_from", "").strip()
    date_to_raw = request.GET.get("date_to", "").strip()
    date_from = _parse_filter_date(date_from_raw)
    date_to = _parse_filter_date(date_to_raw)

    data = _build_stock_card_data(
        item,
        location_id=location_id,
        sumber_dana_id=sumber_dana_id,
        date_from=date_from,
        date_to=date_to,
        include_current_stock=True,
    )

    context = {
        "item": item,
        **data,
        "date_from": date_from.strftime("%d/%m/%Y")
        if date_from
        else (date_from_raw or ""),
        "date_to": date_to.strftime("%d/%m/%Y") if date_to else (date_to_raw or ""),
        "selected_location": str(location_id) if location_id else "",
        "selected_sumber_dana": str(sumber_dana_id) if sumber_dana_id else "",
    }
    return render(request, "stock/stock_card_detail.html", context)


@login_required
@perm_required("stock.view_stock")
def stock_card_print(request, item_id):
    """Standalone print view for government-style Kartu Stok."""
    item = get_object_or_404(Item, pk=item_id)

    location_id = parse_id_param(request.GET.get("location"))
    sumber_dana_id = parse_id_param(request.GET.get("sumber_dana"))
    date_from_raw = request.GET.get("date_from", "").strip()
    date_to_raw = request.GET.get("date_to", "").strip()
    date_from = _parse_filter_date(date_from_raw)
    date_to = _parse_filter_date(date_to_raw)

    data = _build_stock_card_data(
        item,
        location_id=location_id,
        sumber_dana_id=sumber_dana_id,
        date_from=date_from,
        date_to=date_to,
    )

    context = {
        "item": item,
        **data,
        "date_from": date_from.strftime("%d/%m/%Y")
        if date_from
        else (date_from_raw or ""),
        "date_to": date_to.strftime("%d/%m/%Y") if date_to else (date_to_raw or ""),
    }
    return render(request, "stock/stock_card_print.html", context)


@login_required
@perm_required("stock.view_stock")
def api_item_search(request):
    """AJAX endpoint for item typeahead."""
    q = clean_search_term(request.GET.get("q", ""))
    if not q:
        return JsonResponse({"results": []})

    items = (
        Item.objects.filter(is_active=True)
        .filter(Q(kode_barang__icontains=q) | Q(nama_barang__icontains=q))
        .annotate(
            total_stock=Coalesce(
                Sum("stock_entries__quantity"), Value(Decimal("0"))
            )
        )
        .select_related("satuan", "kategori")[:20]
    )

    results = []
    for item in items:
        results.append(
            {
                "id": item.id,
                "text": f"{item.kode_barang} - {item.nama_barang}",
                "satuan": item.satuan.name if item.satuan else "",
                "kategori": item.kategori.name if item.kategori else "",
                "stock": float(item.total_stock.quantize(Decimal("0.01"))),
            }
        )

    return JsonResponse({"results": results})


@login_required
@perm_required("stock.view_stocktransfer")
def transfer_list(request):
    queryset = StockTransfer.objects.select_related(
        "source_location", "destination_location", "created_by", "completed_by"
    ).order_by("-transfer_date", "-created_at")

    search = clean_search_term(request.GET.get("q", ""))
    if search:
        queryset = queryset.filter(
            Q(document_number__icontains=search)
            | Q(source_location__name__icontains=search)
            | Q(destination_location__name__icontains=search)
        )

    status = clean_search_term(request.GET.get("status", ""), 50)
    if status:
        queryset = queryset.filter(status=status)

    paginator = Paginator(queryset, 25)
    transfers = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "stock/transfer_list.html",
        {
            "transfers": transfers,
            "search": search,
            "selected_status": status,
            "status_draft": "selected" if status == StockTransfer.Status.DRAFT else "",
            "status_completed": "selected"
            if status == StockTransfer.Status.COMPLETED
            else "",
        },
    )


def _validate_transfer_create_lines(stock_ids, qty_values, source_location_id):
    submitted_lines = []
    row_errors = []
    valid_lines = []
    referenced_stock_ids = set()

    for index, (stock_id_raw, qty_raw) in enumerate(
        zip_longest(stock_ids, qty_values, fillvalue=""),
        start=1,
    ):
        stock_id_text = str(stock_id_raw or "").strip()
        quantity_text = str(qty_raw or "").strip()
        submitted_lines.append(
            {
                "row_number": index,
                "stock_id": stock_id_text,
                "quantity": quantity_text,
                "errors": [],
            }
        )
        if stock_id_text:
            try:
                referenced_stock_ids.add(int(stock_id_text))
            except (TypeError, ValueError):
                continue

    stocks_by_id = (
        Stock.objects.filter(pk__in=referenced_stock_ids)
        .select_related("item", "location")
        .in_bulk()
    )

    for submitted_line in submitted_lines:
        quantity_text = submitted_line["quantity"]
        if not quantity_text:
            continue

        try:
            quantity = parse_decimal_input(
                quantity_text,
                field_label="Jumlah mutasi",
                allow_empty=True,
            )
        except ValidationError as exc:
            submitted_line["errors"].extend(exc.messages)
            row_errors.extend(
                f"Baris {submitted_line['row_number']}: {message}"
                for message in exc.messages
            )
            continue

        if quantity is None or quantity == 0:
            continue

        if quantity < 0:
            error_message = "Jumlah mutasi harus lebih dari 0."
            submitted_line["errors"].append(error_message)
            row_errors.append(f"Baris {submitted_line['row_number']}: {error_message}")
            continue

        # Reject values the quantity column cannot store exactly (more than two
        # decimal places or too many digits); otherwise a tiny value such as
        # 0.001 would be rounded to 0.00 when the draft line is saved.
        try:
            quantity = validate_decimal_precision(
                quantity,
                max_digits=STOCK_QUANTITY_MAX_DIGITS,
                decimal_places=STOCK_QUANTITY_DECIMAL_PLACES,
                field_label="Jumlah mutasi",
            )
        except ValidationError as exc:
            submitted_line["errors"].extend(exc.messages)
            row_errors.extend(
                f"Baris {submitted_line['row_number']}: {message}"
                for message in exc.messages
            )
            continue

        stock_id_text = submitted_line["stock_id"]
        try:
            stock_id = int(stock_id_text)
        except (TypeError, ValueError):
            error_message = "Batch stok sumber tidak valid."
            submitted_line["errors"].append(error_message)
            row_errors.append(f"Baris {submitted_line['row_number']}: {error_message}")
            continue

        stock = stocks_by_id.get(stock_id)
        if not stock:
            error_message = "Batch stok sumber tidak ditemukan."
            submitted_line["errors"].append(error_message)
            row_errors.append(f"Baris {submitted_line['row_number']}: {error_message}")
            continue
        if stock.location_id != source_location_id:
            error_message = "Batch stok tidak berada di lokasi asal yang dipilih."
            submitted_line["errors"].append(error_message)
            row_errors.append(f"Baris {submitted_line['row_number']}: {error_message}")
            continue
        if quantity > stock.available_quantity:
            error_message = (
                f"Jumlah mutasi melebihi stok tersedia untuk "
                f"{stock.item.nama_barang} batch {stock.batch_lot}."
            )
            submitted_line["errors"].append(error_message)
            row_errors.append(f"Baris {submitted_line['row_number']}: {error_message}")
            continue

        valid_lines.append({"stock": stock, "quantity": quantity})

    return valid_lines, row_errors, submitted_lines


@login_required
@perm_required("stock.add_stocktransfer")
def transfer_create(request):
    transfer_line_state = []
    if request.method == "POST":
        form = StockTransferForm(request.POST)
        stock_ids = request.POST.getlist("stock_id")
        qty_values = request.POST.getlist("quantity")
        transfer_line_state = [
            {
                "row_number": index,
                "stock_id": str(stock_id or "").strip(),
                "quantity": str(quantity or "").strip(),
                "errors": [],
            }
            for index, (stock_id, quantity) in enumerate(
                zip_longest(stock_ids, qty_values, fillvalue=""), start=1
            )
        ]

        if form.is_valid():
            valid_lines, row_errors, transfer_line_state = _validate_transfer_create_lines(
                stock_ids,
                qty_values,
                form.cleaned_data["source_location"].pk,
            )

            if row_errors:
                form.add_error(
                    None,
                    "Periksa kembali baris mutasi yang tidak valid.",
                )
                for error_message in row_errors:
                    messages.error(request, error_message)
            elif not valid_lines:
                messages.error(
                    request,
                    "Pilih minimal satu item dengan jumlah mutasi valid (> 0).",
                )
            else:
                with db_transaction.atomic():
                    transfer = form.save(commit=False)
                    transfer.created_by = request.user
                    transfer.status = StockTransfer.Status.DRAFT
                    transfer.save()

                    StockTransferItem.objects.bulk_create(
                        [
                            StockTransferItem(
                                transfer=transfer,
                                stock=line["stock"],
                                item=line["stock"].item,
                                quantity=line["quantity"],
                                notes="",
                            )
                            for line in valid_lines
                        ]
                    )

                messages.success(
                    request,
                    "Draft mutasi lokasi berhasil dibuat. Nomor dokumen akan diterbitkan saat diselesaikan.",
                )
                return redirect("stock:transfer_detail", transfer_id=transfer.pk)
    else:
        form = StockTransferForm()

    return render(
        request,
        "stock/transfer_form.html",
        {
            "form": form,
            "title": "Buat Mutasi Lokasi",
            "transfer_line_state": transfer_line_state,
        },
    )


@login_required
@perm_required("stock.view_stocktransfer")
def transfer_detail(request, transfer_id):
    transfer = get_object_or_404(
        StockTransfer.objects.select_related(
            "source_location", "destination_location", "created_by", "completed_by"
        ),
        pk=transfer_id,
    )
    items = transfer.items.select_related(
        "item", "stock", "stock__sumber_dana"
    ).order_by("id")
    return render(
        request,
        "stock/transfer_detail.html",
        {"transfer": transfer, "items": items},
    )


def _get_locked_transfer_for_completion(transfer_id):
    return StockTransfer.objects.select_for_update().get(pk=transfer_id)


@login_required
@perm_required("stock.change_stocktransfer")
def transfer_complete(request, transfer_id):
    transfer = get_object_or_404(StockTransfer, pk=transfer_id)
    if request.method != "POST":
        return redirect("stock:transfer_detail", transfer_id=transfer.pk)

    try:
        with db_transaction.atomic():
            transfer = _get_locked_transfer_for_completion(transfer_id)
            if transfer.status != StockTransfer.Status.DRAFT:
                raise ValueError("Hanya mutasi Draft yang dapat diselesaikan.")

            transfer_items = list(
                transfer.items.select_related("item", "stock", "stock__sumber_dana")
            )
            if not transfer_items:
                raise ValueError("Mutasi tidak memiliki item.")

            issue_document_number(
                DocumentNumberRule.Key.STOCK_TRANSFER,
                business_date=transfer.transfer_date,
                target=transfer,
                actor=request.user,
            )

            # Lock all source stock rows up front in primary-key order so this
            # workflow shares one lock order with the other stock workflows.
            list(
                Stock.objects.select_for_update()
                .filter(pk__in={line.stock_id for line in transfer_items})
                .order_by("pk")
            )

            for line in transfer_items:
                source_stock = Stock.objects.select_for_update().get(pk=line.stock_id)

                if source_stock.location_id != transfer.source_location_id:
                    raise ValueError(
                        f"Batch {source_stock.batch_lot} tidak berada di lokasi asal dokumen."
                    )

                if line.quantity > source_stock.available_quantity:
                    raise ValueError(
                        f"Stok tidak cukup untuk {line.item.nama_barang} batch {source_stock.batch_lot}."
                    )

                source_stock.quantity = source_stock.quantity - line.quantity
                source_stock.save(update_fields=["quantity", "updated_at"])

                destination_stock, created = (
                    Stock.objects.select_for_update().get_or_create(
                        item=source_stock.item,
                        location=transfer.destination_location,
                        batch_lot=source_stock.batch_lot,
                        sumber_dana=source_stock.sumber_dana,
                        source_document_number=source_stock.source_document_number,
                        defaults={
                            "expiry_date": source_stock.expiry_date,
                            "quantity": line.quantity,
                            "reserved": Decimal("0"),
                            "unit_price": source_stock.unit_price,
                            "receiving_ref": source_stock.receiving_ref,
                        },
                    )
                )
                if not created:
                    if destination_stock.expiry_date != source_stock.expiry_date:
                        raise ValueError(
                            "Batch tujuan dengan dokumen sumber yang sama memiliki tanggal kedaluwarsa berbeda."
                        )
                    if destination_stock.unit_price != source_stock.unit_price:
                        raise ValueError(
                            "Batch tujuan dengan dokumen sumber yang sama memiliki harga satuan berbeda."
                        )
                    destination_stock.quantity = (
                        destination_stock.quantity + line.quantity
                    )
                    destination_stock.save(update_fields=["quantity", "updated_at"])

                Transaction.objects.create(
                    transaction_type=Transaction.TransactionType.OUT,
                    item=line.item,
                    location=transfer.source_location,
                    batch_lot=source_stock.batch_lot,
                    quantity=line.quantity,
                    unit_price=source_stock.unit_price,
                    source_document_number=source_stock.source_document_number,
                    sumber_dana=source_stock.sumber_dana,
                    reference_type=Transaction.ReferenceType.TRANSFER,
                    reference_id=transfer.pk,
                    user=request.user,
                    notes=f"Mutasi lokasi {transfer.document_number} ke {transfer.destination_location.name}",
                )
                Transaction.objects.create(
                    transaction_type=Transaction.TransactionType.IN,
                    item=line.item,
                    location=transfer.destination_location,
                    batch_lot=source_stock.batch_lot,
                    quantity=line.quantity,
                    unit_price=source_stock.unit_price,
                    source_document_number=source_stock.source_document_number,
                    sumber_dana=source_stock.sumber_dana,
                    reference_type=Transaction.ReferenceType.TRANSFER,
                    reference_id=transfer.pk,
                    user=request.user,
                    notes=f"Mutasi lokasi {transfer.document_number} dari {transfer.source_location.name}",
                )

            transfer.status = StockTransfer.Status.COMPLETED
            transfer.completed_by = request.user
            transfer.completed_at = timezone.now()
            transfer.save(
                update_fields=["status", "completed_by", "completed_at", "updated_at"]
            )
    except (ValueError, ValidationError) as exc:
        messages.error(request, str(exc))
        return redirect("stock:transfer_detail", transfer_id=transfer.pk)

    messages.success(
        request, f"Mutasi lokasi {transfer.document_number} selesai diproses."
    )
    return redirect("stock:transfer_detail", transfer_id=transfer.pk)


@login_required
@perm_required("stock.add_stocktransfer", "stock.change_stocktransfer")
def api_location_stock_search(request):
    location_id = parse_id_param(request.GET.get("location"))
    q = clean_search_term(request.GET.get("q", ""))
    allowed_page_sizes = {25, 50, 100, 200}
    requested_page_size = request.GET.get("page_size", "200")
    page_size = (
        int(requested_page_size)
        if requested_page_size in {str(size) for size in allowed_page_sizes}
        else 200
    )
    sort_key = request.GET.get("sort", "")
    direction = "desc" if request.GET.get("direction") == "desc" else "asc"

    queryset = Stock.objects.none()
    if location_id:
        queryset = (
            Stock.objects.select_related(
                "item", "item__kategori", "sumber_dana", "location"
            )
            .filter(location_id=location_id)
            .filter(quantity__gt=F("reserved"))
        )
        if q:
            queryset = queryset.filter(
                Q(item__kode_barang__icontains=q)
                | Q(item__nama_barang__icontains=q)
                | Q(item__kategori__name__icontains=q)
                | Q(batch_lot__icontains=q)
                | Q(source_document_number__icontains=q)
            )

        sort_fields = {
            "kode": "item__kode_barang",
            "nama": "item__nama_barang",
            "kategori": "item__kategori__name",
            "batch": "batch_lot",
            "document": "source_document_number",
            "funding": "sumber_dana__name",
        }
        if sort_key in sort_fields:
            field = sort_fields[sort_key]
            queryset = queryset.order_by(
                f"-{field}" if direction == "desc" else field, "pk"
            )
        elif sort_key == "available":
            available = F("quantity") - F("reserved")
            queryset = queryset.order_by(
                available.desc() if direction == "desc" else available.asc(), "pk"
            )
        elif sort_key == "expiry":
            expiry = F("expiry_date")
            queryset = queryset.order_by(
                expiry.desc(nulls_last=True)
                if direction == "desc"
                else expiry.asc(nulls_last=True),
                "item__nama_barang",
                "batch_lot",
                "pk",
            )
        else:
            queryset = queryset.order_by(
                F("expiry_date").asc(nulls_last=True),
                "item__nama_barang",
                "batch_lot",
                "pk",
            )

    paginator = Paginator(queryset, page_size)
    stock_page = paginator.get_page(request.GET.get("page"))

    results = []
    for stock in stock_page.object_list:
        results.append(
            {
                "stock_id": stock.id,
                "item_id": stock.item_id,
                "kode": stock.item.kode_barang,
                "nama": stock.item.nama_barang,
                "kategori": stock.item.kategori.name if stock.item.kategori else "-",
                "batch": stock.batch_lot,
                "expiry": stock.expiry_date_display,
                "qty": str(stock.quantity),
                "reserved": str(stock.reserved),
                "available": str(stock.available_quantity),
                "funding": stock.sumber_dana.name,
                "unit_price": str(stock.unit_price),
                "source_document_number": stock.source_document_number,
                "label": stock.picker_label,
            }
        )

    return JsonResponse(
        {
            "results": results,
            "pagination": {
                "page": stock_page.number,
                "page_size": page_size,
                "total": paginator.count,
                "pages": paginator.num_pages,
                "start": stock_page.start_index(),
                "end": stock_page.end_index(),
                "has_previous": stock_page.has_previous(),
                "has_next": stock_page.has_next(),
                "page_range": list(
                    paginator.get_elided_page_range(
                        stock_page.number, on_each_side=2, on_ends=1
                    )
                ),
            },
        }
    )
