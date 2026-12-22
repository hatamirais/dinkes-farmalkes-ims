from .access import (
    can_approve_workflow,
    can_manage_authority_delegations,
    can_view_mobile_stock,
    get_user_module_scopes,
    has_module_permission,
    is_super_admin,
    puskesmas_report_access,
)
from .models import ModuleAccess


def access_flags(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {
            "can_view_user_management": False,
            "can_manage_authority_delegations": False,
            "can_open_admin_panel": False,
            "can_view_items": False,
            "can_view_stock": False,
            "can_view_mobile_stock": False,
            "can_view_mobile_approvals": False,
            "can_view_receiving": False,
            "can_view_procurement": False,
            "can_view_distribution": False,
            "can_view_allocation": False,
            "can_view_recall": False,
            "can_view_expired": False,
            "can_view_stock_opname": False,
            "can_view_reports": False,
            "can_view_puskesmas_reports": False,
            "can_aggregate_puskesmas_reports": False,
            "can_view_puskesmas": False,
            "can_view_puskesmas_opening": False,
            "can_view_puskesmas_opname": False,
            "can_view_lplpo": False,
            "is_super_admin_user": False,
            "is_auditor_user": False,
        }

    scopes = get_user_module_scopes(user)

    def has_view_scope(module):
        return scopes.get(module, ModuleAccess.Scope.NONE) >= ModuleAccess.Scope.VIEW

    is_super_admin_user = is_super_admin(user)
    has_linked_puskesmas_facility = is_super_admin_user or (
        getattr(user, "role", None) != "PUSKESMAS"
        or bool(getattr(user, "facility_id", None))
    )

    report_access = puskesmas_report_access(user)
    from apps.puskesmas.inventory import can_prepare, can_verify, can_inspect_openings
    from apps.puskesmas.opname import operator, visible_counts
    return {
        "can_view_puskesmas_opname": operator(user, user.facility_id) or visible_counts(user).exists(),
        "can_view_puskesmas_opening": can_prepare(user) or can_verify(user) or can_inspect_openings(user) or report_access.allowed,
        "can_view_puskesmas_reports": report_access.allowed,
        "can_aggregate_puskesmas_reports": report_access.can_aggregate,
        "can_view_user_management": has_view_scope(ModuleAccess.Module.USERS),
        "can_manage_authority_delegations": can_manage_authority_delegations(user),
        "can_open_admin_panel": (
            scopes.get(ModuleAccess.Module.ADMIN_PANEL, ModuleAccess.Scope.NONE)
            >= ModuleAccess.Scope.MANAGE
        ),
        "can_view_items": has_view_scope(ModuleAccess.Module.ITEMS),
        "can_view_stock": has_view_scope(ModuleAccess.Module.STOCK),
        "can_view_mobile_stock": can_view_mobile_stock(user),
        "can_view_mobile_approvals": any(
            can_approve_workflow(user, module)
            for module in (
                ModuleAccess.Module.DISTRIBUTION,
                ModuleAccess.Module.EXPIRED,
            )
        ),
        "can_view_receiving": has_view_scope(ModuleAccess.Module.RECEIVING),
        "can_view_procurement": has_view_scope(ModuleAccess.Module.PROCUREMENT),
        "can_view_distribution": has_view_scope(ModuleAccess.Module.DISTRIBUTION),
        "can_view_allocation": has_view_scope(ModuleAccess.Module.ALLOCATION),
        "can_view_recall": has_view_scope(ModuleAccess.Module.RECALL),
        "can_view_expired": has_view_scope(ModuleAccess.Module.EXPIRED),
        "can_view_stock_opname": has_view_scope(ModuleAccess.Module.STOCK_OPNAME),
        "can_view_reports": user.has_perm("reports.view_reports")
        or has_module_permission(user, "reports.view_reports"),
        "can_view_puskesmas": has_view_scope(ModuleAccess.Module.PUSKESMAS)
        and has_linked_puskesmas_facility,
        "can_view_lplpo": has_view_scope(ModuleAccess.Module.LPLPO)
        and has_linked_puskesmas_facility,
        "is_super_admin_user": is_super_admin_user,
        "is_auditor_user": getattr(user, "role", None) == "AUDITOR",
    }
