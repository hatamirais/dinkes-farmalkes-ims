import time

from django.core.exceptions import PermissionDenied
from django.conf import settings

from apps.core.audit_logging import security_audit_request
from apps.users.access import has_module_scope
from apps.users.models import ModuleAccess


SESSION_REFRESHED_AT_KEY = "_refreshed_at"


class SessionSlidingExpiryMiddleware:
    """Keep the sliding session expiry without a DB write on every request.

    ``SESSION_SAVE_EVERY_REQUEST`` rewrites the session row (and re-sends the
    cookie) on every response. Instead, an active session is marked modified,
    and therefore saved with a fresh ``SESSION_COOKIE_AGE`` expiry, only when it
    was last saved more than ``SESSION_REFRESH_INTERVAL`` seconds ago (clamped to
    half of ``SESSION_COOKIE_AGE``). Idle sessions still expire
    ``SESSION_COOKIE_AGE`` seconds after their last save, so the effective idle
    timeout is within ``SESSION_REFRESH_INTERVAL`` of the configured age.

    It must sit after ``SessionMiddleware`` so that its response phase runs
    before the session is saved.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    @staticmethod
    def _refresh_interval():
        interval = int(getattr(settings, "SESSION_REFRESH_INTERVAL", 300))
        return max(0, min(interval, int(settings.SESSION_COOKIE_AGE) // 2))

    def __call__(self, request):
        response = self.get_response(request)
        session = getattr(request, "session", None)
        if session is None or not session.accessed or session.is_empty():
            return response
        now = int(time.time())
        if session.modified:
            # Already saved by SessionMiddleware, which renews the expiry.
            session[SESSION_REFRESHED_AT_KEY] = now
            return response
        refreshed_at = session.get(SESSION_REFRESHED_AT_KEY)
        if (
            not isinstance(refreshed_at, int)
            or refreshed_at > now
            or now - refreshed_at >= self._refresh_interval()
        ):
            session[SESSION_REFRESHED_AT_KEY] = now
        return response


class SecurityAuditContextMiddleware:
    """Scope security event attribution to the current request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        with security_audit_request(request):
            return self.get_response(request)


class AdminPanelAccessMiddleware:
    """Restrict /admin access to users with admin_panel manage scope."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/admin/"):
            user = getattr(request, "user", None)
            if user and user.is_authenticated:
                allowed = has_module_scope(
                    user,
                    ModuleAccess.Module.ADMIN_PANEL,
                    ModuleAccess.Scope.MANAGE,
                )
                if not allowed:
                    raise PermissionDenied("Akses Admin Panel hanya untuk Admin.")

        return self.get_response(request)


class CSPMiddleware:
    """Inject Content-Security-Policy header from SECURE_CSP setting."""

    def __init__(self, get_response):
        self.get_response = get_response
        csp_dict = getattr(settings, "SECURE_CSP", {})
        parts = []
        for directive, values in csp_dict.items():
            parts.append(f"{directive} {' '.join(values)}")
        self._header = "; ".join(parts) if parts else ""

    def __call__(self, request):
        response = self.get_response(request)
        if self._header:
            response["Content-Security-Policy"] = self._header
        return response
