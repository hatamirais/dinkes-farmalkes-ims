from django.db.models import Case, DecimalField, F, OuterRef, Q, Subquery, Sum, Value, When
from django.db.models.functions import Concat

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


def annotate_inventory_totals(queryset, start_date, end_date, *, by_value=False):
    """Summarize ledger movements within each inventory report group."""
    reference = Transaction.ReferenceType
    incoming = Q(transaction_type=Transaction.TransactionType.IN)
    outgoing = Q(transaction_type=Transaction.TransactionType.OUT)
    before_period = Q(created_at__date__lt=start_date)
    during_period = Q(created_at__date__range=(start_date, end_date))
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
    unlinked_import = Q(import_effective_date__isnull=True)
    opening_import = initial_import & incoming & (
        Q(import_effective_date__lte=start_date)
        | (unlinked_import & Q(created_at__date__lte=start_date))
    )
    received_import = initial_import & incoming & (
        Q(import_effective_date__gt=start_date, import_effective_date__lte=end_date)
        | (unlinked_import & Q(created_at__date__gt=start_date, created_at__date__lte=end_date))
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
