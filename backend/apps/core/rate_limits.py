from django.conf import settings
from django_ratelimit.decorators import ratelimit

DEFAULT_USER_BULK_ACTION_RATE_LIMIT = "10/m"
DEFAULT_LOGIN_RATE_LIMIT = "10/m"
DEFAULT_USER_MUTATION_RATE_LIMIT = "20/m"
DEFAULT_ITEM_MUTATION_RATE_LIMIT = "20/m"
DEFAULT_RECEIVING_MUTATION_RATE_LIMIT = "20/m"
DEFAULT_DISTRIBUTION_IMPORT_RATE_LIMIT = "20/m"
DEFAULT_USER_PASSWORD_RESET_RATE_LIMIT = "5/m"
DEFAULT_PASSWORD_CHANGE_RATE_LIMIT = "5/m"
DEFAULT_PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT = "20/m"
DEFAULT_PUSKESMAS_CONSUMPTION_MUTATION_RATE_LIMIT = "20/m"
DEFAULT_PROCUREMENT_MUTATION_RATE_LIMIT = "20/m"
DEFAULT_LPLPO_IMPORT_RATE_LIMIT = "5/h"
DEFAULT_PUSKESMAS_OPENING_TEMPLATE_RATE_LIMIT = "10/m"
DEFAULT_REPORT_EXPORT_RATE_LIMIT = "20/m"


def _setting_rate(name, default):
    def _rate(group, request):
        return getattr(settings, name, default)

    return _rate


def login_username_or_ip_key(group, request):
    username = (request.POST.get("username") or "").strip().casefold()
    if username:
        return f"username:{username}"
    return f"ip:{request.META.get('REMOTE_ADDR', '')}"


def _receipt_confirmation_rate(group, request):
    return getattr(
        settings,
        "PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT",
        getattr(
            settings,
            "PUSKESMAS_SBBK_MUTATION_RATE_LIMIT",
            DEFAULT_PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT,
        ),
    )


login_ratelimit = ratelimit(
    key=login_username_or_ip_key,
    method="POST",
    rate=_setting_rate(
        "LOGIN_RATE_LIMIT",
        DEFAULT_LOGIN_RATE_LIMIT,
    ),
    block=True,
    group="auth.login",
)

user_bulk_action_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_setting_rate(
        "USER_BULK_ACTION_RATE_LIMIT",
        DEFAULT_USER_BULK_ACTION_RATE_LIMIT,
    ),
    block=True,
    group="users.bulk_action",
)

user_mutation_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_setting_rate(
        "USER_MUTATION_RATE_LIMIT",
        DEFAULT_USER_MUTATION_RATE_LIMIT,
    ),
    block=True,
    group="users.mutation",
)

item_mutation_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_setting_rate(
        "ITEM_MUTATION_RATE_LIMIT",
        DEFAULT_ITEM_MUTATION_RATE_LIMIT,
    ),
    block=True,
    group="items.mutation",
)

receiving_mutation_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_setting_rate(
        "RECEIVING_MUTATION_RATE_LIMIT",
        DEFAULT_RECEIVING_MUTATION_RATE_LIMIT,
    ),
    block=True,
    group="receiving.mutation",
)

distribution_import_ratelimit = ratelimit(
    key="user_or_ip", method="POST",
    rate=_setting_rate("DISTRIBUTION_IMPORT_RATE_LIMIT", DEFAULT_DISTRIBUTION_IMPORT_RATE_LIMIT),
    block=True, group="distribution.import_mutation",
)

user_password_reset_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_setting_rate(
        "USER_PASSWORD_RESET_RATE_LIMIT",
        DEFAULT_USER_PASSWORD_RESET_RATE_LIMIT,
    ),
    block=True,
    group="users.password_reset",
)

password_change_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_setting_rate(
        "PASSWORD_CHANGE_RATE_LIMIT",
        DEFAULT_PASSWORD_CHANGE_RATE_LIMIT,
    ),
    block=True,
    group="auth.password_change",
)

puskesmas_receipt_confirmation_mutation_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_receipt_confirmation_rate,
    block=True,
    group="puskesmas.receipt_confirmation_mutation",
)

puskesmas_sbbk_mutation_ratelimit = puskesmas_receipt_confirmation_mutation_ratelimit

puskesmas_consumption_mutation_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_setting_rate(
        "PUSKESMAS_CONSUMPTION_MUTATION_RATE_LIMIT",
        DEFAULT_PUSKESMAS_CONSUMPTION_MUTATION_RATE_LIMIT,
    ),
    block=True,
    group="puskesmas.consumption_mutation",
)

procurement_mutation_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_setting_rate(
        "PROCUREMENT_MUTATION_RATE_LIMIT",
        DEFAULT_PROCUREMENT_MUTATION_RATE_LIMIT,
    ),
    block=True,
    group="procurement.mutation",
)

lplpo_import_ratelimit = ratelimit(
    key="user_or_ip",
    method="POST",
    rate=_setting_rate(
        "LPLPO_IMPORT_RATE_LIMIT",
        DEFAULT_LPLPO_IMPORT_RATE_LIMIT,
    ),
    block=True,
    group="lplpo.import_mutation",
)

puskesmas_opening_template_ratelimit = ratelimit(
    key="user_or_ip",
    method=("GET", "HEAD"),
    rate=_setting_rate(
        "PUSKESMAS_OPENING_TEMPLATE_RATE_LIMIT",
        DEFAULT_PUSKESMAS_OPENING_TEMPLATE_RATE_LIMIT,
    ),
    block=True,
    group="puskesmas.opening_template",
)


def _report_export_format_rate(group, request):
    """Rate for report views that only export when a ``format`` parameter is present."""
    if not request.GET.get("format"):
        return None
    return getattr(settings, "REPORT_EXPORT_RATE_LIMIT", DEFAULT_REPORT_EXPORT_RATE_LIMIT)


# Report screens that switch to an Excel, print, or CSV rendering with ?format=...
# All methods accepted by the views share one per-user bucket with the dedicated
# endpoints. Requests without a format leave the bucket untouched.
report_export_ratelimit = ratelimit(
    key="user_or_ip",
    rate=_report_export_format_rate,
    block=True,
    group="reports.export",
)

# Dedicated export endpoints check the allowed method before this decorator.
export_endpoint_ratelimit = ratelimit(
    key="user_or_ip",
    rate=_setting_rate(
        "REPORT_EXPORT_RATE_LIMIT",
        DEFAULT_REPORT_EXPORT_RATE_LIMIT,
    ),
    block=True,
    group="reports.export",
)
