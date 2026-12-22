from django.conf import settings
from django.db import OperationalError, ProgrammingError
from django.urls import reverse


def app_version(_request):
    return {"app_version": settings.APP_VERSION}


def system_settings_processor(_request):
    try:
        from apps.core.models import SystemSettings

        return {"system_settings": SystemSettings.get_settings()}
    except Exception:
        return {"system_settings": None}


def nav_notifications(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"nav_notification_count": 0, "nav_notification_items": []}

    from apps.users.access import get_user_module_scopes, is_super_admin
    from apps.users.models import ModuleAccess, User

    notification_items = []

    def safe_count(queryset_or_factory):
        try:
            queryset = (
                queryset_or_factory()
                if callable(queryset_or_factory)
                else queryset_or_factory
            )
            return queryset.count()
        except (OperationalError, ProgrammingError):
            return 0

    def add_notification_item(label, count, url, icon):
        if count > 0:
            notification_items.append(
                {
                    "label": label,
                    "count": count,
                    "url": url,
                    "icon": icon,
                }
            )

    if user.role == User.Role.PUSKESMAS:
        from apps.lplpo.models import LPLPO

        rejected_count = 0
        if user.facility_id:
            rejected_count = safe_count(
                lambda: LPLPO.objects.filter(
                    facility=user.facility,
                    status=LPLPO.Status.REJECTED_PUSKESMAS,
                )
            )
        add_notification_item(
            "LPLPO Ditolak",
            rejected_count,
            f"{reverse('lplpo:lplpo_my_list')}?status=REJECTED_PUSKESMAS",
            "bi-file-earmark-x",
        )
        total = sum(item["count"] for item in notification_items)
        return {
            "nav_notification_count": total,
            "nav_notification_items": notification_items,
        }

    scopes = get_user_module_scopes(user)
    no_scope = ModuleAccess.Scope.NONE
    receiving_scope = scopes.get(ModuleAccess.Module.RECEIVING, no_scope)
    procurement_scope = scopes.get(ModuleAccess.Module.PROCUREMENT, no_scope)
    distribution_scope = scopes.get(ModuleAccess.Module.DISTRIBUTION, no_scope)
    allocation_scope = scopes.get(ModuleAccess.Module.ALLOCATION, no_scope)
    recall_scope = scopes.get(ModuleAccess.Module.RECALL, no_scope)
    expired_scope = scopes.get(ModuleAccess.Module.EXPIRED, no_scope)
    stock_opname_scope = scopes.get(ModuleAccess.Module.STOCK_OPNAME, no_scope)
    puskesmas_scope = scopes.get(ModuleAccess.Module.PUSKESMAS, no_scope)

    if receiving_scope >= ModuleAccess.Scope.OPERATE:
        from apps.receiving.models import Receiving

        receiving_statuses = []
        if receiving_scope >= ModuleAccess.Scope.APPROVE:
            receiving_statuses.append(Receiving.Status.SUBMITTED)
        if receiving_scope in (ModuleAccess.Scope.OPERATE, ModuleAccess.Scope.MANAGE):
            receiving_statuses.extend(
                [Receiving.Status.APPROVED, Receiving.Status.PARTIAL]
            )

        if receiving_statuses:
            planned_count = Receiving.objects.filter(
                is_planned=True,
                status__in=receiving_statuses,
            ).count()
            add_notification_item(
                "Rencana Penerimaan",
                planned_count,
                reverse("receiving:receiving_plan_list"),
                "bi-clipboard-check",
            )

            regular_count = Receiving.objects.filter(
                is_planned=False,
                status__in=receiving_statuses,
            ).count()
            add_notification_item(
                "Penerimaan",
                regular_count,
                reverse("receiving:receiving_list"),
                "bi-inbox-fill",
            )

    if procurement_scope >= ModuleAccess.Scope.APPROVE:
        from apps.procurement.models import ProcurementAmendment, ProcurementContract

        contract_count = ProcurementContract.objects.filter(
            status=ProcurementContract.Status.SUBMITTED
        ).count()
        amendment_count = ProcurementAmendment.objects.filter(
            status=ProcurementAmendment.Status.SUBMITTED
        ).count()
        add_notification_item(
            "SPJ / Pengadaan",
            contract_count + amendment_count,
            reverse("procurement:contract_list"),
            "bi-file-earmark-text",
        )

    if distribution_scope >= ModuleAccess.Scope.OPERATE:
        from apps.distribution.models import Distribution

        distribution_statuses = []
        if distribution_scope >= ModuleAccess.Scope.APPROVE:
            distribution_statuses.append(Distribution.Status.SUBMITTED)
        if distribution_scope in (ModuleAccess.Scope.OPERATE, ModuleAccess.Scope.MANAGE):
            distribution_statuses.extend(
                [Distribution.Status.VERIFIED, Distribution.Status.PREPARED]
            )

        base_qs = Distribution.objects.filter(status__in=distribution_statuses)
        add_notification_item(
            "Distribusi dari LPLPO",
            base_qs.filter(
                distribution_type=Distribution.DistributionType.LPLPO
            ).count(),
            reverse("distribution:distribution_list"),
            "bi-truck",
        )
        add_notification_item(
            "Distribusi Permintaan Khusus",
            base_qs.filter(
                distribution_type=Distribution.DistributionType.SPECIAL_REQUEST,
                allocation__isnull=True,
            ).count(),
            reverse("distribution:special_request_list"),
            "bi-send",
        )

    if allocation_scope >= ModuleAccess.Scope.OPERATE:
        from apps.allocation.models import Allocation

        allocation_statuses = []
        if allocation_scope >= ModuleAccess.Scope.APPROVE:
            allocation_statuses.append(Allocation.Status.SUBMITTED)
        if allocation_scope in (ModuleAccess.Scope.OPERATE, ModuleAccess.Scope.MANAGE):
            allocation_statuses.extend(
                [Allocation.Status.APPROVED, Allocation.Status.PARTIALLY_FULFILLED]
            )

        count = (
            safe_count(
                lambda: Allocation.objects.filter(status__in=allocation_statuses)
            )
            if allocation_statuses
            else 0
        )
        add_notification_item(
            "Alokasi",
            count,
            reverse("allocation:allocation_list"),
            "bi-diagram-3",
        )

    if recall_scope >= ModuleAccess.Scope.APPROVE:
        from apps.recall.models import Recall

        count = Recall.objects.filter(
            status__in=[Recall.Status.SUBMITTED, Recall.Status.VERIFIED]
        ).count()
        add_notification_item(
            "Recall / Retur",
            count,
            reverse("recall:recall_list"),
            "bi-arrow-return-left",
        )

    if expired_scope >= ModuleAccess.Scope.APPROVE:
        from apps.expired.models import Expired

        count = Expired.objects.filter(
            status__in=[Expired.Status.SUBMITTED, Expired.Status.VERIFIED]
        ).count()
        add_notification_item(
            "Kadaluarsa",
            count,
            reverse("expired:expired_list"),
            "bi-trash",
        )

    if stock_opname_scope >= ModuleAccess.Scope.OPERATE:
        from apps.stock_opname.models import StockOpname

        count = StockOpname.objects.filter(
            status=StockOpname.Status.IN_PROGRESS
        ).count()
        add_notification_item(
            "Stock Opname",
            count,
            reverse("stock_opname:opname_list"),
            "bi-clipboard-check",
        )

    if is_super_admin(user) and puskesmas_scope >= ModuleAccess.Scope.VIEW:
        from apps.puskesmas.models import PuskesmasRequest

        count = PuskesmasRequest.objects.filter(
            status=PuskesmasRequest.Status.SUBMITTED
        ).count()
        add_notification_item(
            "Permintaan Puskesmas",
            count,
            reverse("puskesmas:request_list"),
            "bi-file-earmark-arrow-up",
        )

    from apps.lplpo.access import pending_lplpo_queryset
    from apps.puskesmas.inventory import can_inspect_openings, can_verify, opening_notification_queryset

    add_notification_item(
        "Saldo Awal Menunggu Verifikasi" if can_inspect_openings(user) and not can_verify(user) else "Saldo Awal Puskesmas",
        safe_count(lambda: opening_notification_queryset(user)),
        f"{reverse('puskesmas:opening_list')}?status=SUBMITTED",
        "bi-journal-check",
    )

    add_notification_item(
        "LPLPO",
        safe_count(lambda: pending_lplpo_queryset(user)),
        reverse("lplpo:lplpo_list"),
        "bi-file-earmark-medical",
    )

    total = sum(item["count"] for item in notification_items)
    return {
        "nav_notification_count": total,
        "nav_notification_items": notification_items,
    }
