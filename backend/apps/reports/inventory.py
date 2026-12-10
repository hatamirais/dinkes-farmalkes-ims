from django.db.models import Case, DecimalField, F, OuterRef, Q, Subquery, Sum, When

from apps.stock.models import OpeningBalanceImportItem, Transaction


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
