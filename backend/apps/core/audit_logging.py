"""
Audit logging signals for security events.
Logs authentication events (login, logout, lockout) as structured JSON to stdout.
"""

import logging

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from axes.models import AccessAttempt

from apps.core.client_ip import get_client_ip
from apps.core.logging_utils import sanitize_for_log

logger = logging.getLogger("security")

_MAX_USER_AGENT_LENGTH = 256
_MAX_USERNAME_LENGTH = 150


def _current_actor():
    """Return (username, ip) of the request user known to django-auditlog."""
    try:
        from auditlog.context import auditlog_value

        context = auditlog_value.get()
    except LookupError:
        return "system", ""
    actor = context.get("actor")
    username = getattr(actor, "username", None) or "system"
    return username, context.get("remote_addr") or ""


def log_admin_password_reset(request, target_user):
    """Record that an administrator reset another account's password.

    Never receives or logs the password value.
    """
    logger.info(
        "admin_password_reset",
        extra={
            "event": "admin_password_reset",
            "actor": request.user.username,
            "target_user": target_user.username,
            "target_user_id": target_user.pk,
            "ip": get_client_ip(request),
        },
    )


def log_user_access_change(target_user, field, action, names, source="request"):
    """Record a change to a user's groups or permissions.

    ``field`` is ``groups`` or ``user_permissions``; ``action`` is one of
    ``added``, ``removed`` or ``cleared``; ``names`` is a list of group names
    or permission labels.
    """
    actor, ip = _current_actor()
    logger.info(
        "user_access_change",
        extra={
            "event": "user_access_change",
            "actor": actor,
            "target_user": target_user.username,
            "target_user_id": target_user.pk,
            "field": field,
            "action": action,
            "items": ",".join(sorted(names)),
            "source": source,
            "ip": ip,
        },
    )



@receiver(user_logged_in)
def log_login(sender, request, user, **kwargs):
    logger.info(
        "login_success",
        extra={
            "event": "login_success",
            "username": user.username,
            "ip": get_client_ip(request),
            "user_agent": sanitize_for_log(
                request.META.get("HTTP_USER_AGENT", ""),
                max_length=_MAX_USER_AGENT_LENGTH,
            ),
        },
    )


@receiver(user_logged_in)
def reset_successful_username_attempts(sender, request, user, **kwargs):
    username = user.get_username()
    if username:
        AccessAttempt.objects.filter(username=username).delete()


@receiver(user_logged_out)
def log_logout(sender, request, user, **kwargs):
    username = (
        sanitize_for_log(user.username, max_length=_MAX_USERNAME_LENGTH)
        if user
        else "anonymous"
    )
    logger.info(
        "logout",
        extra={
            "event": "logout",
            "username": username,
            "ip": get_client_ip(request),
        },
    )


@receiver(user_login_failed)
def log_login_failed(sender, credentials, request, **kwargs):
    username = sanitize_for_log(
        credentials.get("username", "unknown"), max_length=_MAX_USERNAME_LENGTH
    )
    logger.warning(
        "login_failed",
        extra={
            "event": "login_failed",
            "username": username,
            "ip": get_client_ip(request) if request else "unknown",
        },
    )
