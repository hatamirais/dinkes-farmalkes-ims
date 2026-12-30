"""
Audit logging signals for security events.
Logs authentication events (login, logout, lockout) as structured JSON to stdout.
"""

import logging
from contextlib import contextmanager
from contextvars import ContextVar
from functools import partial

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db import transaction
from django.dispatch import receiver

from axes.models import AccessAttempt

from apps.core.client_ip import get_client_ip
from apps.core.logging_utils import sanitize_for_log

logger = logging.getLogger("security")

_MAX_USER_AGENT_LENGTH = 256
_MAX_USERNAME_LENGTH = 150
_audit_request = ContextVar("security_audit_request", default=None)


@contextmanager
def security_audit_request(request):
    token = _audit_request.set(request)
    try:
        yield
    finally:
        _audit_request.reset(token)


def _log_on_commit(event, using, **fields):
    extra = {"event": event, **fields}
    transaction.on_commit(partial(logger.info, event, extra=extra), using=using)


def log_admin_password_reset(request, target_user):
    """Record that an administrator reset another account's password.

    Never receives or logs the password value.
    """
    _log_on_commit(
        "admin_password_reset",
        target_user._state.db,
        actor=request.user.username,
        actor_id=request.user.pk,
        target_user=target_user.username,
        target_user_id=target_user.pk,
        ip=get_client_ip(request),
    )


def _log_access_change(event, *, using, field, action, names, source=None, **target):
    request = _audit_request.get()
    actor = request.user if request and request.user.is_authenticated else None
    _log_on_commit(
        event,
        using,
        actor=actor.get_username() if actor else "system",
        actor_id=actor.pk if actor else None,
        ip=get_client_ip(request) if request else "",
        field=field,
        action=action,
        items=",".join(sorted(names)),
        source=source or ("request" if request else "system"),
        **target,
    )


def log_user_access_change(user, field, action, names, *, using, source=None):
    """Record a committed change to a user's groups or direct permissions."""
    _log_access_change(
        "user_access_change",
        using=using,
        field=field,
        action=action,
        names=names,
        source=source,
        target_user=user.username,
        target_user_id=user.pk,
    )


def log_group_permission_change(group, field, action, names, *, using):
    """Record a committed change to a Django group's permissions."""
    _log_access_change(
        "group_permission_change",
        using=using,
        field=field,
        action=action,
        names=names,
        target_group=group.name,
        target_group_id=group.pk,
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
