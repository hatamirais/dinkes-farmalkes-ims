"""Deterministic lookups from capture fixture tokens to rows seeded by ``seed_document_capture``.

``docs/dokumen-formal/screens.json`` names screen arguments with fixture tokens
such as ``@lplpo_1`` and lists the data states each screen needs. The same token
can point to different documents on different screens (for example one
distribution shown as Draft, Submitted and Verified), so every token resolver
receives the screen's data states and picks the matching seeded row by status
and facility. No marker columns or extra tables are needed; the seeder's plan is
deterministic and the smoke test proves that every screen resolves.

The module only reads the database. It is used by the ``build_capture_screens``
management command and by tests.
"""

from django.db.models import Count, Sum
from django.utils import timezone

ANGGREK = "PKM-ANGGREK"
MELATI = "PKM-MELATI"
KENANGA = "PKM-KENANGA"
DAHLIA = "PKM-DAHLIA"
WAREHOUSE_KEY = "warehouse"


class LookupFailure(LookupError):
    """A token or data state could not be resolved against the capture database."""


def _first(queryset, description):
    row = queryset.order_by("pk").first()
    if row is None:
        raise LookupFailure(f"no row for {description}")
    return row


def _pick(token, states, table):
    """Return the table entry of the first data state of the screen that the token knows."""
    for state in states:
        if state in table:
            return state, table[state]
    raise LookupFailure(
        f"token {token} has no lookup for data states {sorted(states)} "
        f"(known: {sorted(table)})"
    )


# -- document tokens -----------------------------------------------------------


def _allocation(states):
    from apps.allocation.models import Allocation

    status = Allocation.Status
    table = {
        "alokasi_draft": status.DRAFT,
        "alokasi_diajukan": status.SUBMITTED,
        "alokasi_disetujui": status.APPROVED,
    }
    name, wanted = _pick("@alokasi_1", states, table)
    return _first(Allocation.objects.filter(status=wanted), f"allocation {name}").pk


def _delegation(states):
    from apps.users.models import AuthorityDelegation

    return _first(
        AuthorityDelegation.objects.filter(revoked_at__isnull=True), "active delegation"
    ).pk


def _special_distribution(states):
    from apps.distribution.models import Distribution

    status = Distribution.Status
    table = {
        "dist_draft": (status.DRAFT, ANGGREK),
        "dist_prepared": (status.PREPARED, MELATI),
        "dist_submitted": (status.SUBMITTED, "RS-HARAPAN"),
        "dist_verified": (status.VERIFIED, "KLN-SEHAT"),
        "dist_selesai": (status.DISTRIBUTED, ANGGREK),
    }
    name, (wanted, facility) = _pick("@dist_khusus", states, table)
    queryset = Distribution.objects.filter(
        distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
        allocation__isnull=True, status=wanted, facility__code=facility,
    )
    return _first(queryset, f"distribution {name}").pk


def _expired(states):
    from apps.expired.models import Expired

    status = Expired.Status
    table = {
        "expired_draft": status.DRAFT,
        "expired_diajukan": status.SUBMITTED,
        "expired_verified": status.VERIFIED,
    }
    name, wanted = _pick("@expired_1", states, table)
    return _first(Expired.objects.filter(status=wanted), f"expired document {name}").pk


def _item(states):
    from apps.items.models import Item

    return _first(Item.objects.filter(kode_barang="OBT-001"), "item OBT-001").pk


def _puskesmas_expiry(states):
    from apps.puskesmas.expiry_models import PuskesmasExpiry

    return _first(
        PuskesmasExpiry.objects.filter(facility__code=ANGGREK), "Puskesmas expiry withdrawal"
    ).pk


def _location_key(states):
    return WAREHOUSE_KEY


def _lplpo(states):
    from apps.lplpo.models import LPLPO

    status = LPLPO.Status
    if "saldo_posted" in states and "lplpo_draft" in states:
        # Unbound January document whose facility has a later posted opening.
        queryset = LPLPO.objects.filter(
            facility__code=DAHLIA, bulan=1, status=status.REJECTED_PUSKESMAS
        )
        return _first(queryset, "unbound January LPLPO with posted opening").pk
    table = {
        "lplpo_draft": (status.DRAFT, ANGGREK),
        "lplpo_diajukan": (status.SUBMITTED, KENANGA),
        "lplpo_pic_verified": (status.PIC_VERIFIED, MELATI),
        "lplpo_approved": (status.APPROVED, ANGGREK),
    }
    name, (wanted, facility) = _pick("@lplpo_1", states, table)
    queryset = LPLPO.objects.filter(status=wanted, facility__code=facility)
    return _first(queryset, f"LPLPO {name}").pk


def _transfer(states):
    from apps.stock.models import StockTransfer

    return _first(
        StockTransfer.objects.filter(status=StockTransfer.Status.DRAFT), "draft transfer"
    ).pk


def _puskesmas_count(states):
    from apps.puskesmas.opname_models import FacilityOpname

    counts = FacilityOpname.objects.filter(facility__code=ANGGREK)
    today = timezone.localdate()
    if "opname_pkm_counting" in states:
        return _first(counts.filter(cutoff__gte=today), "running Puskesmas count").pk
    if states & {"opname_pkm_selisih", "opname_pkm_tindakan", "opname_pkm_ditutup"}:
        return _first(counts.filter(cutoff__lt=today), "closed Puskesmas count").pk
    raise LookupFailure(f"token @opn_pkm_1 has no lookup for data states {sorted(states)}")


def _warehouse_opname(states):
    from apps.stock_opname.models import StockOpname

    status = StockOpname.Status
    table = {
        "opname_draft": status.DRAFT,
        "opname_berjalan": status.IN_PROGRESS,
        "opname_selesai": status.COMPLETED,
    }
    name, wanted = _pick("@opname_1", states, table)
    return _first(StockOpname.objects.filter(status=wanted), f"warehouse opname {name}").pk


def _consumption(states):
    from apps.puskesmas.models import PuskesmasConsumption

    return _first(
        PuskesmasConsumption.objects.filter(facility__code=ANGGREK, bulan=2),
        "draft consumption document",
    ).pk


def _receiving(states):
    from apps.receiving.models import Receiving

    return _first(
        Receiving.objects.filter(import_group="DOK-R3", status=Receiving.Status.VERIFIED),
        "verified receiving with attachment",
    ).pk


def _recall(states):
    from apps.recall.models import Recall

    status = Recall.Status
    table = {
        "recall_draft": status.DRAFT,
        "recall_diajukan": status.SUBMITTED,
        "recall_verified": status.VERIFIED,
    }
    name, wanted = _pick("@recall_1", states, table)
    return _first(Recall.objects.filter(status=wanted), f"recall {name}").pk


def _receiving_plan(states):
    from apps.receiving.models import Receiving

    table = {
        "spj_disetujui": Receiving.Status.APPROVED,
        "spj_sebagian": Receiving.Status.PARTIAL,
    }
    name, wanted = _pick("@rencana_1", states, table)
    return _first(
        Receiving.objects.filter(is_planned=True, contract__isnull=False, status=wanted),
        f"receiving plan {name}",
    ).pk


def _puskesmas_request(states):
    from apps.puskesmas.models import PuskesmasRequest

    table = {
        "req_draft": (ANGGREK, "DRAFT"),
        "req_diajukan": (MELATI, "SUBMITTED"),
        "req_disetujui": (KENANGA, "APPROVED"),
    }
    name, (facility, wanted) = _pick("@req_1", states, table)
    return _first(
        PuskesmasRequest.objects.filter(facility__code=facility, status=wanted),
        f"Puskesmas request {name}",
    ).pk


def _opening(states):
    from apps.puskesmas.models import PuskesmasOpeningVerification

    table = {
        "saldo_pratinjau": (KENANGA, "DRAFT"),
        "saldo_diajukan": (KENANGA, "SUBMITTED"),
        "saldo_posted": (ANGGREK, "POSTED"),
    }
    name, (facility, wanted) = _pick("@saldo_1", states, table)
    return _first(
        PuskesmasOpeningVerification.objects.filter(facility__code=facility, status=wanted),
        f"opening {name}",
    ).pk


def _contract(states):
    from apps.procurement.models import ProcurementContract
    from apps.receiving.models import Receiving

    status = ProcurementContract.Status
    if "spj_diajukan" in states:
        return _first(ProcurementContract.objects.filter(status=status.SUBMITTED), "submitted SPJ").pk
    table = {
        "spj_disetujui": Receiving.Status.APPROVED,
        "spj_sebagian": Receiving.Status.PARTIAL,
    }
    name, plan_status = _pick("@spj_1", states, table)
    plan = _first(
        Receiving.objects.filter(is_planned=True, contract__isnull=False, status=plan_status),
        f"receiving plan {name}",
    )
    return plan.contract_id


def _opname_action(states):
    from apps.puskesmas.opname_models import OpnameAction

    return _first(
        OpnameAction.objects.filter(count__facility__code=ANGGREK, decision__isnull=True),
        "pending opname action request",
    ).pk


def _gudang_user(states):
    from apps.users.models import User

    return _first(User.objects.filter(username="gudang.contoh"), "warehouse officer account").pk


TOKEN_RESOLVERS = {
    "@alokasi_1": _allocation,
    "@delegasi_aktif": _delegation,
    "@dist_khusus": _special_distribution,
    "@expired_1": _expired,
    "@item_1": _item,
    "@kdl_1": _puskesmas_expiry,
    "@lokasi_1": _location_key,
    "@lplpo_1": _lplpo,
    "@mutasi_draft": _transfer,
    "@opn_pkm_1": _puskesmas_count,
    "@opname_1": _warehouse_opname,
    "@pemakaian_1": _consumption,
    "@penerimaan_1": _receiving,
    "@recall_1": _recall,
    "@rencana_1": _receiving_plan,
    "@req_1": _puskesmas_request,
    "@saldo_1": _opening,
    "@spj_1": _contract,
    "@tindakan_1": _opname_action,
    "@user_gudang": _gudang_user,
}


def resolve_token(token, states):
    """Resolve one fixture token for a screen whose data states are ``states``."""
    resolver = TOKEN_RESOLVERS.get(token)
    if resolver is None:
        raise LookupFailure(f"unknown fixture token {token} (known: {sorted(TOKEN_RESOLVERS)})")
    return resolver(frozenset(states))


def first_closed_revision_number(count_pk):
    """Number of the first non-counting revision of a Puskesmas count (the printable one)."""
    from apps.puskesmas.opname_models import OpnameRevision

    revision = (
        OpnameRevision.objects.filter(count_id=count_pk)
        .exclude(state=OpnameRevision.State.COUNTING)
        .order_by("number")
        .first()
    )
    if revision is None:
        raise LookupFailure(f"Puskesmas count {count_pk} has no closed revision to print")
    return revision.number


# Arguments that cannot be a plain token: (url name, argument) -> function(value, resolved arguments, states).
def _print_number(value, arguments, states):
    # screens.json carries the planning guess "1", but revision 1 is always the
    # initial counting revision, which the print view rejects.
    return first_closed_revision_number(arguments["pk"])


ARGUMENT_RESOLVERS = {("puskesmas:opname_print", "number"): _print_number}


# -- data state checks -----------------------------------------------------------
# Each check returns True when the seeded database holds the described state. The
# build command refuses to continue when a state used by a screen is missing.


def _check_base():
    from apps.items.models import Facility, FundingSource, Item, Location
    from apps.users.models import User

    roles = set(User.objects.values_list("role", flat=True))
    return (
        roles >= {choice for choice, _ in User.Role.choices}
        and Item.objects.count() >= 12
        and Facility.objects.filter(facility_type="PUSKESMAS").count() >= 3
        and FundingSource.objects.count() >= 2
        and Location.objects.count() >= 2
    )


def _check_items_stock():
    from datetime import timedelta

    from apps.items.models import Item
    from apps.stock.models import Stock, Transaction

    today = timezone.localdate()
    locations = Stock.objects.filter(quantity__gt=0).values("location").distinct().count()
    near_expiry = Stock.objects.filter(
        quantity__gt=0, expiry_date__gte=today, expiry_date__lte=today + timedelta(days=90)
    ).exists()
    below_minimum = any(
        (Stock.objects.filter(item=item).aggregate(total=Sum("quantity"))["total"] or 0)
        < item.minimum_stock
        for item in Item.objects.filter(minimum_stock__gt=0)
    )
    return locations >= 2 and near_expiry and below_minimum and Transaction.objects.exists()


def _check_receiving_with_attachment():
    from apps.receiving.models import Receiving

    receiving = Receiving.objects.filter(
        import_group="DOK-R3", status=Receiving.Status.VERIFIED
    ).annotate(lines=Count("items", distinct=True), files=Count("documents", distinct=True)).first()
    return bool(receiving and receiving.lines >= 2 and receiving.files >= 1)


def _status_check(model_path, **filters):
    def check():
        from django.apps import apps as django_apps

        model = django_apps.get_model(model_path)
        return model.objects.filter(**filters).exists()

    return check


def _check_pkm_basic():
    from apps.puskesmas.models import PuskesmasOpeningVerification, PuskesmasReceiptConfirmation

    return (
        PuskesmasOpeningVerification.objects.filter(facility__code=ANGGREK, status="POSTED").exists()
        and PuskesmasReceiptConfirmation.objects.filter(
            facility__code=ANGGREK, status="CONFIRMED"
        ).exists()
    )


def _check_pkm_without_opening():
    from apps.puskesmas.models import PuskesmasOpeningVerification

    return PuskesmasOpeningVerification.objects.filter(
        facility__code=KENANGA, status="SUBMITTED"
    ).exists() and not PuskesmasOpeningVerification.objects.filter(
        facility__code=KENANGA, status="POSTED"
    ).exists()


def _check_distribution_undelivered_receipt():
    from apps.distribution.models import Distribution

    return Distribution.objects.filter(
        facility__code=ANGGREK, status=Distribution.Status.DISTRIBUTED,
        receipt_confirmation__isnull=True,
    ).exists()


def _check_allocation_children():
    from apps.allocation.models import Allocation
    from apps.distribution.models import Distribution

    approved = Allocation.objects.filter(status=Allocation.Status.APPROVED).first()
    return bool(
        approved
        and approved.distributions.filter(status=Distribution.Status.VERIFIED).count() >= 2
    )


def _check_open_plan_lines():
    from apps.receiving.models import Receiving

    plan = Receiving.objects.filter(
        is_planned=True, contract__isnull=False, status=Receiving.Status.APPROVED
    ).first()
    return bool(plan and plan.order_items.count() >= 2)


def _check_consumption_final():
    from apps.puskesmas.inventory_models import PuskesmasConsumptionRevision

    return PuskesmasConsumptionRevision.objects.filter(consumption__facility__code=ANGGREK).exists()


def _check_count_counting():
    from apps.puskesmas.opname_models import FacilityOpname

    count = FacilityOpname.objects.filter(
        facility__code=ANGGREK, cutoff__gte=timezone.localdate()
    ).first()
    if count is None:
        return False
    revision = count.revisions.order_by("-number").first()
    return revision.state == "COUNTING" and len(revision.observations) >= 2


def _check_count_closed(with_action=False):
    def check():
        from apps.puskesmas.opname_models import FacilityOpname

        count = FacilityOpname.objects.filter(
            facility__code=ANGGREK, cutoff__lt=timezone.localdate()
        ).first()
        if count is None:
            return False
        revision = count.revisions.order_by("-number").first()
        if revision.state != "CLOSED_OPEN":
            return False
        if with_action:
            return count.actions.filter(decision__isnull=True).exists()
        return True

    return check


def _check_expiry_withdrawal():
    from apps.puskesmas.expiry_models import PuskesmasExpiry

    return PuskesmasExpiry.objects.filter(facility__code=ANGGREK).exists()


def _check_unbound_posted():
    from apps.lplpo.models import LPLPO
    from apps.puskesmas.models import PuskesmasOpeningVerification

    return (
        LPLPO.objects.filter(facility__code=DAHLIA, bulan=1, status="REJECTED_PUSKESMAS").exists()
        and PuskesmasOpeningVerification.objects.filter(
            facility__code=DAHLIA, status="POSTED"
        ).exists()
    )


def _check_draft_consumption_matrix():
    from apps.puskesmas.models import PuskesmasConsumption

    document = PuskesmasConsumption.objects.filter(facility__code=ANGGREK, bulan=2).first()
    return bool(document and document.entries.count() >= 3)


def _build_state_checks():
    from apps.allocation.models import Allocation
    from apps.distribution.models import Distribution
    from apps.expired.models import Expired
    from apps.lplpo.models import LPLPO
    from apps.procurement.models import ProcurementContract
    from apps.receiving.models import Receiving
    from apps.recall.models import Recall
    from apps.stock.models import StockTransfer
    from apps.stock_opname.models import StockOpname
    from apps.users.models import AuthorityDelegation

    dist = Distribution.Status
    special = dict(
        distribution_type=Distribution.DistributionType.SPECIAL_REQUEST, allocation__isnull=True
    )
    return {
        "base": _check_base,
        "items_stok": _check_items_stock,
        "penerimaan": _check_receiving_with_attachment,
        "delegasi_aktif": lambda: AuthorityDelegation.objects.filter(
            revoked_at__isnull=True, module="distribution"
        ).exists(),
        "mutasi_draft": lambda: StockTransfer.objects.filter(status="DRAFT").exists(),
        "spj_diajukan": lambda: ProcurementContract.objects.filter(status="SUBMITTED").exists(),
        "spj_disetujui": _check_open_plan_lines,
        "spj_sebagian": lambda: Receiving.objects.filter(
            is_planned=True, contract__isnull=False, status=Receiving.Status.PARTIAL
        ).exists(),
        "dist_draft": lambda: Distribution.objects.filter(status=dist.DRAFT, **special).exists(),
        "dist_prepared": lambda: Distribution.objects.filter(status=dist.PREPARED, **special).exists(),
        "dist_submitted": lambda: Distribution.objects.filter(status=dist.SUBMITTED, **special).exists(),
        "dist_verified": lambda: Distribution.objects.filter(status=dist.VERIFIED, **special).exists(),
        "dist_selesai": lambda: Distribution.objects.filter(status=dist.DISTRIBUTED, **special).exists(),
        "alokasi_draft": lambda: Allocation.objects.filter(status=Allocation.Status.DRAFT).exists(),
        "alokasi_diajukan": lambda: Allocation.objects.filter(status=Allocation.Status.SUBMITTED).exists(),
        "alokasi_disetujui": _check_allocation_children,
        "recall_draft": lambda: Recall.objects.filter(status=Recall.Status.DRAFT).exists(),
        "recall_diajukan": lambda: Recall.objects.filter(status=Recall.Status.SUBMITTED).exists(),
        "recall_verified": lambda: Recall.objects.filter(status=Recall.Status.VERIFIED).exists(),
        "expired_draft": lambda: Expired.objects.filter(status=Expired.Status.DRAFT).exists(),
        "expired_diajukan": lambda: Expired.objects.filter(status=Expired.Status.SUBMITTED).exists(),
        "expired_verified": lambda: Expired.objects.filter(status=Expired.Status.VERIFIED).exists(),
        "opname_draft": lambda: StockOpname.objects.filter(status=StockOpname.Status.DRAFT).exists(),
        "opname_berjalan": lambda: StockOpname.objects.filter(status=StockOpname.Status.IN_PROGRESS).exists(),
        "opname_selesai": lambda: StockOpname.objects.filter(status=StockOpname.Status.COMPLETED).exists(),
        "pkm_dasar": _check_pkm_basic,
        "pkm_tanpa_saldo": _check_pkm_without_opening,
        "saldo_pratinjau": _status_check("puskesmas.PuskesmasOpeningVerification", facility__code=KENANGA, status="DRAFT"),
        "saldo_diajukan": _status_check("puskesmas.PuskesmasOpeningVerification", facility__code=KENANGA, status="SUBMITTED"),
        "saldo_posted": _check_unbound_posted,
        "req_draft": _status_check("puskesmas.PuskesmasRequest", facility__code=ANGGREK, status="DRAFT"),
        "req_diajukan": _status_check("puskesmas.PuskesmasRequest", facility__code=MELATI, status="SUBMITTED"),
        "req_disetujui": _status_check("puskesmas.PuskesmasRequest", facility__code=KENANGA, status="APPROVED"),
        "distribusi_selesai": _check_distribution_undelivered_receipt,
        "pemakaian_draft": _check_draft_consumption_matrix,
        "pemakaian_final": _check_consumption_final,
        "kdl_ada": _check_expiry_withdrawal,
        "opname_pkm_counting": _check_count_counting,
        "opname_pkm_selisih": _check_count_closed(),
        "opname_pkm_tindakan": _check_count_closed(with_action=True),
        "opname_pkm_ditutup": _check_count_closed(),
        "lplpo_draft": _status_check("lplpo.LPLPO", facility__code=ANGGREK, status=LPLPO.Status.DRAFT),
        "lplpo_diajukan": _status_check("lplpo.LPLPO", facility__code=KENANGA, status=LPLPO.Status.SUBMITTED),
        "lplpo_pic_verified": _status_check("lplpo.LPLPO", facility__code=MELATI, status=LPLPO.Status.PIC_VERIFIED),
        "lplpo_approved": _status_check("lplpo.LPLPO", facility__code=ANGGREK, status=LPLPO.Status.APPROVED),
    }


def missing_states(states):
    """Return the states (of the names given) whose check fails; unknown names count as missing."""
    checks = _build_state_checks()
    missing = []
    for state in sorted(states):
        check = checks.get(state)
        if check is None or not check():
            missing.append(state)
    return missing


# States satisfied by fixture files that the build command writes, not by database rows.
FIXTURE_FILE_STATES = {
    "csv_pengguna_diunggah": "users-import.csv",
    "csv_penerimaan": "receiving-import.csv",
}


__all__ = [
    "ARGUMENT_RESOLVERS", "FIXTURE_FILE_STATES", "LookupFailure", "TOKEN_RESOLVERS",
    "missing_states", "resolve_token",
]
