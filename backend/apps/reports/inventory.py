from django.core.paginator import Paginator
from django.db.models import (
    Case, Count, DecimalField, F, OuterRef, Q, Subquery, Sum, Value, Window, When,
)
from django.db.models.functions import Concat

from apps.core.date_ranges import local_day_start, through_local_day
from apps.core.query_params import MAX_DB_INTEGER, parse_int_param
from apps.stock.models import OpeningBalanceImportItem, Stock, Transaction


RINCIAN_COLUMNS = (
    ("item__nama_barang", "Nama Barang", "item"),
    ("item__satuan__name", "Satuan", "text"),
    ("location_label", "Lokasi", "text"),
    ("batch_lot", "Batch", "audit"),
    ("source_document_number", "Dokumen Sumber", "audit"),
    ("expiry_date", "Kedaluwarsa", "date"),
    ("sumber_dana__name", "Sumber Dana", "audit"),
    ("unit_price", "Harga Satuan", "price"),
    ("initial_stock", "Stok Awal", "quantity"),
    ("received", "Diterima", "quantity"),
    ("transfer_in", "Transfer Masuk", "quantity"),
    ("distributed", "Didistribusi", "quantity"),
    ("transfer_out", "Transfer Keluar", "quantity"),
    ("expired", "ED/Rusak", "quantity"),
    ("ending_stock", "Stok Akhir", "quantity"),
)
RINCIAN_LAYOUTS = {
    "operasional": ("Mutasi Stok", {"item", "price", "quantity"}),
    "audit": ("Audit Batch", {"item", "text", "audit", "date", "price"}),
    "lengkap": ("Semua Kolom", {column[2] for column in RINCIAN_COLUMNS}),
}
RINCIAN_SORTS = {
    "kategori": ("Kategori & nama", ()),
    "nama": ("Nama barang A–Z", ("item__nama_barang",)),
    "nama_desc": ("Nama barang Z–A", ("-item__nama_barang",)),
    "lokasi": ("Lokasi A–Z", ("location__name",)),
    "batch": ("Batch A–Z", ("batch_lot",)),
    "kedaluwarsa": ("Kedaluwarsa terdekat", (F("expiry_date").asc(nulls_last=True),)),
    "stok_akhir_desc": ("Stok akhir tertinggi", ("-ending_stock",)),
    "stok_akhir": ("Stok akhir terendah", ("ending_stock",)),
}
UNKNOWN_FUNDING = "unknown"


def rincian_inventory_rows(filters, *, grouped=False):
    """Return filtered, ordered stock layers before the screen applies pagination."""
    transactions = Transaction.objects.all()
    if filters["q"]:
        term = filters["q"]
        transactions = transactions.filter(
            Q(item__nama_barang__icontains=term)
            | Q(item__kode_barang__icontains=term)
            | Q(batch_lot__icontains=term)
            | Q(source_document_number__icontains=term)
        )
    if filters["location"]:
        transactions = transactions.filter(location=filters["location"])
    if filters["category"]:
        transactions = transactions.filter(item__kategori=filters["category"])
    if filters["sumber_dana"] == UNKNOWN_FUNDING:
        transactions = transactions.filter(sumber_dana__isnull=True)
    elif filters["sumber_dana"]:
        transactions = transactions.filter(sumber_dana_id=filters["sumber_dana"])

    stock_layer = Stock.objects.filter(
        item_id=OuterRef("item_id"),
        location_id=OuterRef("location_id"),
        batch_lot=OuterRef("batch_lot"),
        sumber_dana_id=OuterRef("sumber_dana_id"),
        source_document_number=OuterRef("source_document_number"),
    ).order_by()
    layers = transactions.values(
        "item_id", "item__kode_barang", "item__nama_barang", "item__satuan__name",
        "item__kategori__name", "item__kategori__sort_order", "location_id",
        "location__code", "location__name", "batch_lot", "source_document_number",
        "sumber_dana_id", "sumber_dana__code", "sumber_dana__name", "unit_price",
    ).annotate(
        location_label=Case(
            When(location__code="", then=F("location__name")),
            default=Concat("location__code", Value(" - "), "location__name"),
        ),
        expiry_date=Subquery(stock_layer.values("expiry_date")[:1]),
    )
    rows = annotate_inventory_totals(layers, filters["start_date"], filters["end_date"])
    rows = rows.exclude(
        initial_stock=0, received=0, transfer_in=0, distributed=0, transfer_out=0, expired=0,
    ).annotate(
        ending_stock=F("initial_stock") + F("received") + F("transfer_in")
        - F("distributed") - F("transfer_out") - F("expired"),
    )
    sort = RINCIAN_SORTS[filters["sort"]][1]
    category_order = ("item__kategori__sort_order", "item__kategori__name") if grouped else ()
    return rows.order_by(
        *category_order, *sort, "item__nama_barang", "location__code", "location__name",
        "batch_lot", "item_id", "location_id", "sumber_dana_id", "source_document_number", "unit_price",
    )


class _PrefetchedRincianPage:
    """Sequence facade for ``Paginator`` over an aggregated queryset.

    The total row count and the requested page come from a single query (a
    ``COUNT(*) OVER ()`` window), so the whole-ledger aggregate runs once instead
    of once for ``Paginator.count`` and once for the page slice. If another page
    is requested from this paginator, it can still read that slice normally.
    """

    def __init__(self, queryset, total, offset, rows):
        self._queryset = queryset
        self._total = total
        self._offset = offset
        self._rows = rows

    def count(self):
        return self._total

    def __len__(self):
        return self._total

    def __getitem__(self, key):
        if key == slice(self._offset, self._offset + len(self._rows)):
            return self._rows
        return self._queryset[key]


def _rincian_page_number(page_param):
    """Map invalid text to the first page and oversized integers to the last."""
    text = (page_param or "").strip()
    negative = text.startswith("-")
    digits = text[1:] if negative else text.removeprefix("+")
    if not digits.isascii() or not digits.isdecimal():
        return 1
    number = parse_int_param(digits.lstrip("0") or "0")
    if number is None:
        return 0
    return -number if negative else number


def paginate_rincian(rows, page_size, page_param):
    """Read a requested page and its total, or resolve the last page in one retry."""
    number = _rincian_page_number(page_param)
    offset = (number - 1) * page_size
    counted_rows = rows.annotate(page_total=Window(Count("*")))
    page_rows = []
    total = 0
    if 0 <= offset <= MAX_DB_INTEGER:
        page_rows = list(counted_rows[offset:offset + page_size])
    if page_rows:
        total = page_rows[0]["page_total"]
    elif offset != 0:
        tail = list(counted_rows.reverse()[:page_size])
        if tail:
            total = tail[0]["page_total"]
            last_page_size = (total - 1) % page_size + 1
            page_rows = list(reversed(tail[:last_page_size]))
        offset = total - len(page_rows)
    for row in page_rows:
        del row["page_total"]
    paginator = Paginator(_PrefetchedRincianPage(rows, total, offset, page_rows), page_size)
    return paginator.page(offset // page_size + 1)


def annotate_inventory_totals(queryset, start_date, end_date, *, by_value=False):
    """Summarize ledger movements within each inventory report group."""
    reference = Transaction.ReferenceType
    incoming = Q(transaction_type=Transaction.TransactionType.IN)
    outgoing = Q(transaction_type=Transaction.TransactionType.OUT)
    period_start = local_day_start(start_date)
    through_start = through_local_day("created_at", start_date)
    through_end = through_local_day("created_at", end_date)
    before_period = Q(created_at__lt=period_start)
    during_period = Q(created_at__gte=period_start) & through_end
    initial_import = Q(reference_type=reference.INITIAL_IMPORT)

    # Legacy import IDs can collide with dedicated opening balances. Require a
    # matching import line and a header that existed when the ledger row posted.
    matching_import = OpeningBalanceImportItem.objects.filter(
        opening_balance_id=OuterRef("reference_id"),
        opening_balance__created_at__lte=OuterRef("created_at"),
        item_id=OuterRef("item_id"),
        location_id=OuterRef("location_id"),
        batch_lot=OuterRef("batch_lot"),
        sumber_dana_id=OuterRef("sumber_dana_id"),
        quantity=OuterRef("quantity"),
        unit_price=OuterRef("unit_price"),
    ).order_by()
    queryset = queryset.alias(
        import_effective_date=Subquery(matching_import.values("opening_balance__effective_date")[:1])
    )
    # All earlier movements may contribute to opening stock. After the cutoff
    # only a matching opening-balance import with an earlier effective date can count.
    queryset = queryset.filter(
        through_end | (initial_import & incoming & Q(import_effective_date__lte=end_date))
    )
    unlinked_import = Q(import_effective_date__isnull=True)
    opening_import = initial_import & incoming & (
        Q(import_effective_date__lte=start_date)
        | (unlinked_import & through_start)
    )
    received_import = initial_import & incoming & (
        Q(import_effective_date__gt=start_date, import_effective_date__lte=end_date)
        | (unlinked_import & ~through_start & through_end)
    )

    receiving = during_period & Q(reference_type=reference.RECEIVING)
    distribution = during_period & outgoing & Q(
        reference_type__in=(reference.DISTRIBUTION, reference.ALLOCATION, reference.RECALL)
    )
    expiry = during_period & outgoing & Q(reference_type=reference.EXPIRED)

    amount = F("quantity")
    if by_value:
        amount = amount * F("unit_price")
    totals = {
        "initial_stock": Sum(
            Case(
                When(opening_import | (before_period & incoming & ~initial_import), then=amount),
                When(before_period & outgoing, then=-amount),
                output_field=DecimalField(),
            ),
            default=0,
        ),
        "received": Sum(
            Case(
                When((receiving & incoming) | received_import, then=amount),
                When(receiving & outgoing, then=-amount),
                output_field=DecimalField(),
            ),
            default=0,
        ),
        "distributed": Sum(amount, filter=distribution, default=0),
        "expired": Sum(amount, filter=expiry, default=0),
    }
    if not by_value:
        transfer = during_period & Q(reference_type=reference.TRANSFER)
        totals["transfer_in"] = Sum(amount, filter=transfer & incoming, default=0)
        totals["transfer_out"] = Sum(amount, filter=transfer & outgoing, default=0)
    return queryset.annotate(**totals)
