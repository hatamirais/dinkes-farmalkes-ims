"""Equivalence and query-bound tests for the stock card builder.

``frozen_build_stock_card_data`` is a verbatim copy of the builder as it was before
the half-open ``created_at`` range change (inclusive ``time.max`` upper bound,
``select_related("user")``). The live builder must return identical cards.
"""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.db import connection
from django.db.models import Case, F, Min, Q, Sum, Value, When
from django.db.models.functions import Coalesce
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.core.models import SystemSettings
from apps.core.tests.ledger import unguarded_ledger
from apps.items.models import Category, FundingSource, Item, Location, Supplier, Unit
from apps.stock import views as stock_views
from apps.stock.models import Stock, StockTransfer, Transaction
from apps.users.models import User


# --- Frozen reference implementation (do not edit) ---------------------------

def frozen_get_day_range_bounds(*, date_from=None, date_to=None):
    current_timezone = timezone.get_current_timezone()
    start_at = None
    end_at = None

    if date_from:
        start_at = timezone.make_aware(
            datetime.combine(date_from, time.min),
            current_timezone,
        )
    if date_to:
        end_at = timezone.make_aware(
            datetime.combine(date_to, time.max),
            current_timezone,
        )

    return start_at, end_at


def frozen_build_stock_card_data(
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

    date_from_at, date_to_at = frozen_get_day_range_bounds(
        date_from=date_from,
        date_to=date_to,
    )

    queryset = (
        Transaction.objects.filter(item=item)
        .select_related("location", "user", "sumber_dana")
        .order_by("created_at", "id")
    )

    if location_id:
        queryset = queryset.filter(location_id=location_id)
    if sumber_dana_id:
        queryset = queryset.filter(sumber_dana_id=sumber_dana_id)
    if date_from_at:
        queryset = queryset.filter(created_at__gte=date_from_at)
    if date_to_at:
        queryset = queryset.filter(created_at__lte=date_to_at)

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
            stock_views._stock_card_funding_key(tx.sumber_dana_id),
            stock_views._stock_card_source_key(tx.source_document_number),
            tx.location_id or 0,
            stock_views._stock_card_batch_key(tx.batch_lot),
        )
        if card_key not in sd_groups:
            sd_groups[card_key] = {
                "sumber_dana": tx.sumber_dana,
                "source_document_number": stock_views._stock_card_source_key(
                    tx.source_document_number
                ),
                "location_id": tx.location_id or 0,
                "batch_lot": stock_views._stock_card_batch_key(tx.batch_lot),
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
                stock_views._stock_card_funding_key(row["sumber_dana_id"]),
                stock_views._stock_card_source_key(row["source_document_number"]),
                row["location_id"] or 0,
                stock_views._stock_card_batch_key(row["batch_lot"]),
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
                stock_views._stock_card_funding_key(sumber_dana_id),
                stock_views._stock_card_source_key(document_number),
                receiving_location_id or 0,
                stock_views._stock_card_batch_key(batch_lot),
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
                stock_views._stock_card_funding_key(sumber_dana_id),
                stock_views._stock_card_source_key(source_document_number),
                stock_location_id or 0,
                stock_views._stock_card_batch_key(batch_lot),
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
            stock_views._stock_card_funding_key(tx.sumber_dana_id),
            stock_views._stock_card_source_key(tx.source_document_number),
            tx.location_id or 0,
            stock_views._stock_card_batch_key(tx.batch_lot),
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
                stock_views._stock_card_funding_key(sumber_dana_id),
                stock_views._stock_card_source_key(source_document_number),
                tx_location_id or 0,
                stock_views._stock_card_batch_key(batch_lot),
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
                stock_views._stock_card_funding_key(row["sumber_dana_id"]),
                stock_views._stock_card_source_key(row["document_number"]),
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
                stock_views._stock_card_funding_key(sumber_dana_id),
                stock_views._stock_card_source_key(source_document_number),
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
            tx.dari_kepada = stock_views._get_stock_card_counterparty_label(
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
            tx.activity_label = stock_views._get_stock_card_activity_label(tx)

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


# --- Tests -------------------------------------------------------------------

TX = Transaction.TransactionType
REF = Transaction.ReferenceType


def local_dt(year, month, day, hour=0, minute=0, second=0, microsecond=0):
    return timezone.make_aware(
        datetime(year, month, day, hour, minute, second, microsecond)
    )


def snapshot_tx(tx):
    return {
        "pk": tx.pk,
        "created_at": tx.created_at,
        "transaction_type": tx.transaction_type,
        "reference_type": tx.reference_type,
        "reference_id": tx.reference_id,
        "quantity": tx.quantity,
        "unit_price": tx.unit_price,
        "batch_lot": tx.batch_lot,
        "source_document_number": tx.source_document_number,
        "location_id": tx.location_id,
        "sumber_dana_id": tx.sumber_dana_id,
        "notes": tx.notes,
        "tx_in": tx.tx_in,
        "tx_out": tx.tx_out,
        "running_balance": tx.running_balance,
        "reference_label": tx.reference_label,
        "dari_kepada": tx.dari_kepada,
        "location_label": tx.location_label,
        "expiry_display": tx.expiry_display,
        "is_transfer_transaction": tx.is_transfer_transaction,
        "transfer_quantity": tx.transfer_quantity,
        "activity_label": tx.activity_label,
    }


def snapshot_data(data):
    cards = []
    for card in data["funding_source_cards"]:
        cards.append(
            {
                **{
                    key: value
                    for key, value in card.items()
                    if key not in {"transactions", "sumber_dana"}
                },
                "sumber_dana_id": card["sumber_dana"].pk if card["sumber_dana"] else None,
                "transactions": [snapshot_tx(tx) for tx in card["transactions"]],
            }
        )
    return {
        "cards": cards,
        "locations": data["locations"],
        "funding_sources": data["funding_sources"],
        "budget_year": data["budget_year"],
        "current_stock": data.get("current_stock"),
    }


class StockCardLedgerFixtureMixin:
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(username="card_admin", password="secret12345")
        unit = Unit.objects.create(code="TAB", name="Tablet")
        category = Category.objects.create(code="OBAT", name="Obat", sort_order=1)
        cls.item = Item.objects.create(
            kode_barang="CARD-1",
            nama_barang="Card Item",
            satuan=unit,
            kategori=category,
            minimum_stock=Decimal("0"),
        )
        cls.other_item = Item.objects.create(
            kode_barang="CARD-2",
            nama_barang="Other Item",
            satuan=unit,
            kategori=category,
            minimum_stock=Decimal("0"),
        )
        cls.loc1 = Location.objects.create(code="L1", name="Gudang Satu")
        cls.loc2 = Location.objects.create(code="L2", name="Gudang Dua")
        cls.inactive_loc = Location.objects.create(code="L3", name="Gudang Mati", is_active=False)
        cls.fund1 = FundingSource.objects.create(code="APBD", name="APBD")
        cls.fund2 = FundingSource.objects.create(code="DAK", name="DAK")
        settings = SystemSettings.get_settings()
        settings.facility_name = "Instalasi Farmasi"
        settings.save()

        from apps.receiving.models import Receiving, ReceivingItem

        supplier = Supplier.objects.create(code="SUP1", name="PT Supplier")
        cls.receiving_a = Receiving.objects.create(
            receiving_type=Receiving.ReceivingType.GRANT,
            document_number="REC-A",
            receiving_date=date(2025, 12, 5),
            sumber_dana=cls.fund1,
            supplier=supplier,
            created_by=cls.user,
        )
        cls.receiving_b = Receiving.objects.create(
            receiving_type=Receiving.ReceivingType.GRANT,
            document_number="REC-B",
            receiving_date=date(2026, 1, 5),
            sumber_dana=cls.fund2,
            grant_origin="Hibah Pusat",
            created_by=cls.user,
        )
        ReceivingItem.objects.create(
            receiving=cls.receiving_a,
            item=cls.item,
            batch_lot="B1",
            quantity=Decimal("500"),
            unit_price=Decimal("1250.50"),
            location=cls.loc1,
        )
        ReceivingItem.objects.create(
            receiving=cls.receiving_b,
            item=cls.item,
            batch_lot="B2",
            quantity=Decimal("300"),
            unit_price=Decimal("990"),
            location=cls.loc2,
        )
        cls.transfer = StockTransfer.objects.create(
            source_location=cls.loc1,
            destination_location=cls.loc2,
            created_by=cls.user,
        )
        Stock.objects.create(
            item=cls.item,
            location=cls.loc1,
            batch_lot="B1",
            source_document_number="REC-A",
            sumber_dana=cls.fund1,
            expiry_date=date(2028, 1, 31),
            quantity=Decimal("400"),
            unit_price=Decimal("1300"),
        )
        Stock.objects.create(
            item=cls.item,
            location=cls.loc2,
            batch_lot="B2",
            source_document_number="REC-B",
            sumber_dana=cls.fund2,
            expiry_date=None,
            quantity=Decimal("120"),
            reserved=Decimal("20"),
            unit_price=Decimal("0"),
        )
        cls._seq = 0

    @classmethod
    def make_tx(cls, when, tx_type, qty, *, loc, fund, doc, batch, ref=REF.ADJUSTMENT,
                ref_id=0, price=None, notes="", item=None):
        tx = Transaction.objects.create(
            transaction_type=tx_type,
            item=item or cls.item,
            location=loc,
            batch_lot=batch,
            source_document_number=doc,
            quantity=Decimal(qty),
            unit_price=Decimal(price) if price is not None else None,
            sumber_dana=fund,
            reference_type=ref,
            reference_id=ref_id,
            user=cls.user,
            notes=notes,
        )
        unguarded_ledger().filter(pk=tx.pk).update(created_at=when)
        return tx

    @classmethod
    def build_ledger(cls):
        """Create a ledger straddling 2026-03-10 .. 2026-03-20 local days."""
        mk = cls.make_tx
        a = {"loc": cls.loc1, "fund": cls.fund1, "doc": "REC-A", "batch": "B1"}
        b = {"loc": cls.loc2, "fund": cls.fund2, "doc": "REC-B", "batch": "B2"}
        legacy = {"loc": cls.loc1, "fund": None, "doc": "LEGACY", "batch": ""}
        only_before = {"loc": cls.loc2, "fund": cls.fund1, "doc": "REC-A", "batch": "B9"}
        zeroed = {"loc": cls.loc1, "fund": cls.fund2, "doc": "REC-Z", "batch": "BZ"}

        # Group A: layers before, on and after the boundaries.
        mk(local_dt(2026, 1, 5, 9), TX.IN, "500", ref=REF.RECEIVING, ref_id=cls.receiving_a.pk, price="1250.50", **a)
        mk(local_dt(2026, 2, 1, 10), TX.OUT, "40", ref=REF.DISTRIBUTION, ref_id=777, **a)
        mk(local_dt(2026, 3, 9, 23, 59, 59, 999999), TX.OUT, "10", ref=REF.EXPIRED, ref_id=5, **a)
        mk(local_dt(2026, 3, 10, 0, 0, 0), TX.RETURN, "5", ref=REF.RECALL, ref_id=9, **a)
        mk(local_dt(2026, 3, 12, 8, 30), TX.ADJUST, "7", ref=REF.ADJUSTMENT, notes="count adj", **a)
        mk(local_dt(2026, 3, 15, 12), TX.OUT, "25", ref=REF.TRANSFER, ref_id=cls.transfer.pk, **a)
        mk(local_dt(2026, 3, 20, 23, 59, 59, 999999), TX.OUT, "3", ref=REF.DISTRIBUTION, ref_id=778, **a)
        mk(local_dt(2026, 3, 21, 0, 0, 0), TX.IN, "11", ref=REF.RECEIVING, ref_id=cls.receiving_a.pk, **a)
        mk(local_dt(2026, 4, 2, 9), TX.OUT, "6", ref=REF.ALLOCATION, ref_id=3, **a)

        # Group B: different funding source, location and batch.
        mk(local_dt(2026, 1, 10, 9), TX.IN, "300", ref=REF.RECEIVING, ref_id=cls.receiving_b.pk, price="990", **b)
        mk(local_dt(2026, 3, 14, 11), TX.IN, "25", ref=REF.TRANSFER, ref_id=cls.transfer.pk, **b)
        mk(local_dt(2026, 3, 18, 14), TX.OUT, "50", ref=REF.RECALL, ref_id=9, **b)
        mk(local_dt(2026, 3, 25, 14), TX.OUT, "1", ref=REF.INITIAL_IMPORT, **b)

        # Legacy group: no funding source, no batch, and a unit price on a transaction.
        mk(local_dt(2026, 2, 3, 9), TX.IN, "80", ref=REF.INITIAL_IMPORT, price="500", **legacy)
        mk(local_dt(2026, 3, 11, 9), TX.OUT, "30", ref=REF.DISTRIBUTION, ref_id=4242, **legacy)

        # Group with balance only before the range (card with zero in-range rows).
        mk(local_dt(2026, 2, 20, 9), TX.IN, "15", ref=REF.RECEIVING, ref_id=cls.receiving_a.pk, **only_before)
        # Group fully netted out before the range (opening balance zero, no card).
        mk(local_dt(2026, 2, 21, 9), TX.IN, "9", ref=REF.RECEIVING, ref_id=cls.receiving_b.pk, **zeroed)
        mk(local_dt(2026, 2, 22, 9), TX.OUT, "9", ref=REF.DISTRIBUTION, ref_id=1, **zeroed)

        # Noise on another item must never leak in.
        mk(local_dt(2026, 3, 12, 9), TX.IN, "999", item=cls.other_item, **a)


class StockCardEquivalenceTests(StockCardLedgerFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.build_ledger()

    def assert_equivalent(self, **kwargs):
        include = kwargs.pop("include_current_stock", True)
        old = frozen_build_stock_card_data(self.item, include_current_stock=include, **kwargs)
        new = stock_views._build_stock_card_data(self.item, include_current_stock=include, **kwargs)
        self.assertEqual(snapshot_data(new), snapshot_data(old), msg=str(kwargs))
        return new

    def test_no_filters(self):
        data = self.assert_equivalent()
        cards = data["funding_source_cards"]
        self.assertGreaterEqual(len(cards), 4)
        self.assertEqual(sum(len(card["transactions"]) for card in cards), 18)

    def test_both_dates_inclusive_at_local_midnight_and_last_microsecond(self):
        data = self.assert_equivalent(date_from=date(2026, 3, 10), date_to=date(2026, 3, 20))
        card_a = next(c for c in data["funding_source_cards"] if c["batch_lot"] == "B1" and c["transactions"])
        stamps = [tx.created_at for tx in card_a["transactions"]]
        self.assertIn(local_dt(2026, 3, 10, 0, 0, 0), stamps)
        self.assertIn(local_dt(2026, 3, 20, 23, 59, 59, 999999), stamps)
        self.assertNotIn(local_dt(2026, 3, 9, 23, 59, 59, 999999), stamps)
        self.assertNotIn(local_dt(2026, 3, 21, 0, 0, 0), stamps)
        # Opening balance: 500 - 40 - 10 = 450
        self.assertEqual(card_a["opening_balance"], Decimal("450"))

    def test_boundary_single_days(self):
        for day in (date(2026, 3, 9), date(2026, 3, 10), date(2026, 3, 20), date(2026, 3, 21)):
            self.assert_equivalent(date_from=day, date_to=day)

    def test_date_from_only_and_date_to_only(self):
        self.assert_equivalent(date_from=date(2026, 3, 10))
        self.assert_equivalent(date_from=date(2026, 3, 21))
        self.assert_equivalent(date_to=date(2026, 3, 9))
        self.assert_equivalent(date_to=date(2026, 3, 20))

    def test_range_with_no_rows_keeps_opening_cards(self):
        # 2026-03-22..2026-03-24 holds no rows; groups with a balance still get a
        # card carrying the opening balance, fully netted groups get none.
        data = self.assert_equivalent(date_from=date(2026, 3, 22), date_to=date(2026, 3, 24))
        cards = data["funding_source_cards"]
        self.assertTrue(cards)
        self.assertTrue(all(card["transactions"] == [] for card in cards))
        self.assertTrue(all(card["show_opening_balance"] for card in cards))
        self.assertNotIn("BZ", {card["batch_lot"] for card in cards})

    def test_range_before_all_rows_has_zero_opening_and_no_cards(self):
        data = self.assert_equivalent(date_from=date(2025, 1, 1), date_to=date(2025, 1, 2))
        self.assertEqual(data["funding_source_cards"], [])

    def test_location_filter(self):
        self.assert_equivalent(location_id=str(self.loc1.pk))
        self.assert_equivalent(
            location_id=str(self.loc2.pk), date_from=date(2026, 3, 10), date_to=date(2026, 3, 20)
        )

    def test_funding_filter(self):
        self.assert_equivalent(sumber_dana_id=str(self.fund1.pk))
        self.assert_equivalent(
            sumber_dana_id=str(self.fund2.pk), date_from=date(2026, 3, 1), date_to=date(2026, 3, 31)
        )

    def test_location_and_funding_filters_combined(self):
        self.assert_equivalent(
            location_id=str(self.loc1.pk),
            sumber_dana_id=str(self.fund1.pk),
            date_from=date(2026, 3, 10),
            date_to=date(2026, 3, 20),
        )

    def test_without_current_stock(self):
        self.assert_equivalent(include_current_stock=False, date_from=date(2026, 3, 10))


class StockCardViewEquivalenceTests(StockCardLedgerFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.build_ledger()

    def setUp(self):
        self.client.force_login(self.user)

    def test_detail_and_print_views_match_frozen_builder(self):
        params = {"date_from": "10/03/2026", "date_to": "20/03/2026"}
        expected = snapshot_data(
            frozen_build_stock_card_data(
                self.item,
                date_from=date(2026, 3, 10),
                date_to=date(2026, 3, 20),
                include_current_stock=True,
            )
        )
        detail = self.client.get(reverse("stock:stock_card_detail", args=[self.item.pk]), params)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(snapshot_data(detail.context)["cards"], expected["cards"])
        self.assertEqual(detail.context["current_stock"], expected["current_stock"])

        printed = self.client.get(reverse("stock:stock_card_print", args=[self.item.pk]), params)
        self.assertEqual(printed.status_code, 200)
        self.assertEqual(snapshot_data(printed.context)["cards"], expected["cards"])


    def test_last_supported_date_includes_last_microsecond(self):
        last_date = date.max.isoformat()
        params = {"date_from": last_date, "date_to": last_date}
        transaction = self.make_tx(
            local_dt(9999, 12, 31, 23, 59, 59, 999999),
            TX.IN,
            "1",
            loc=self.loc1,
            fund=self.fund1,
            doc="REC-A",
            batch="B1",
        )

        for name in ("stock_card_detail", "stock_card_print"):
            with self.subTest(view=name):
                url = reverse(f"stock:{name}", args=[self.item.pk])
                response = self.client.get(url, params)
                self.assertEqual(response.status_code, 200)
                transaction_ids = [
                    row.pk
                    for card in response.context["funding_source_cards"]
                    for row in card["transactions"]
                ]
                self.assertEqual(transaction_ids, [transaction.pk])


class StockCardQueryBoundTests(StockCardLedgerFixtureMixin, TestCase):
    def count_queries(self, **kwargs):
        with CaptureQueriesContext(connection) as ctx:
            data = stock_views._build_stock_card_data(self.item, **kwargs)
        return len(ctx), data

    def add_rows(self, count, start, step_minutes=1):
        a = {"loc": self.loc1, "fund": self.fund1, "doc": "REC-A", "batch": "B1"}
        for index in range(count):
            self.make_tx(
                start + timedelta(minutes=index * step_minutes),
                TX.IN if index % 2 == 0 else TX.OUT,
                "2",
                ref=REF.RECEIVING if index % 2 == 0 else REF.DISTRIBUTION,
                ref_id=self.receiving_a.pk if index % 2 == 0 else 1000 + index,
                **a,
            )

    def test_dated_card_query_count_is_constant_in_pre_range_rows(self):
        self.build_ledger()
        kwargs = {"date_from": date(2026, 3, 10), "date_to": date(2026, 3, 20)}
        baseline, baseline_data = self.count_queries(**kwargs)

        self.add_rows(60, local_dt(2026, 1, 1, 6))
        grown, grown_data = self.count_queries(**kwargs)

        self.assertEqual(grown, baseline)
        # The extra pre-range rows only move the opening balance (30 IN, 30 OUT of 2).
        by_batch = lambda data: next(
            c for c in data["funding_source_cards"] if c["batch_lot"] == "B1" and c["transactions"]
        )
        self.assertEqual(by_batch(grown_data)["opening_balance"], by_batch(baseline_data)["opening_balance"])
        self.assertEqual(len(by_batch(grown_data)["transactions"]), len(by_batch(baseline_data)["transactions"]))

    def test_dated_card_only_reads_in_range_rows(self):
        self.build_ledger()
        self.add_rows(25, local_dt(2026, 1, 1, 6))
        table = connection.ops.quote_name(Transaction._meta.db_table)
        created_at = f'{table}."created_at"'
        movement_queries = []

        def capture_movement_query(execute, sql, params, many, context):
            if f"FROM {table}" in sql and f"ORDER BY {created_at} ASC" in sql:
                movement_queries.append((sql, params))
            return execute(sql, params, many, context)

        with connection.execute_wrapper(capture_movement_query):
            data = stock_views._build_stock_card_data(
                self.item, date_from=date(2026, 3, 10), date_to=date(2026, 3, 20)
            )

        self.assertEqual(len(movement_queries), 1)
        sql, params = movement_queries[0]
        self.assertIn(f"{created_at} >= %s", sql)
        self.assertIn(f"{created_at} < %s", sql)
        start = local_dt(2026, 3, 10)
        end = local_dt(2026, 3, 21)
        self.assertIn(start, params)
        self.assertIn(end, params)

        transactions = [
            tx for card in data["funding_source_cards"] for tx in card["transactions"]
        ]
        self.assertTrue(transactions)
        for tx in transactions:
            self.assertGreaterEqual(tx.created_at, start)
            self.assertLess(tx.created_at, end)

    def test_unfiltered_card_has_no_per_row_queries(self):
        self.build_ledger()
        baseline, _ = self.count_queries(include_current_stock=True)
        self.add_rows(60, local_dt(2026, 3, 13, 6))
        grown, data = self.count_queries(include_current_stock=True)
        self.assertEqual(grown, baseline)
        self.assertGreater(
            sum(len(card["transactions"]) for card in data["funding_source_cards"]), 60
        )
