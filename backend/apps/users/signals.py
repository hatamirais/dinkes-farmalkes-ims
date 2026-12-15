"""
Signals for the users app.

Auto-syncs Django Groups and is_staff flag based on the User.role field,
so that setting a user's role automatically assigns the correct group,
its permissions, and the appropriate Admin panel access.
"""

from contextlib import contextmanager
from contextvars import ContextVar

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db.models.deletion import ProtectedError
from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import receiver

from apps.core.audit_logging import log_user_access_change

from .access import (
    ensure_default_module_access,
    invalidate_module_scope_cache_for_user_id,
)
from .models import AuthorityExercise, User


# Maps User.role values → Django Group names
ROLE_GROUP_MAP = {
    "ADMIN": "ADMIN",
    "KEPALA": "KEPALA INSTALASI",
    "ADMIN_UMUM": "ADMIN UMUM",
    "GUDANG": "GUDANG",
    "AUDITOR": "AUDITOR",
    "PUSKESMAS": "OPERATOR PUSKESMAS",
}

# Roles that should have Django Admin panel access (is_staff=True)
STAFF_ROLES = {"ADMIN"}

# Fields that determine the role group, is_staff and the seeded module scopes.
# A save restricted to other fields (``update_fields={"last_login"}`` on every
# login, ``{"password"}`` and so on) cannot change them, so the sync is skipped.
GROUP_SYNC_FIELDS = frozenset({"role", "is_superuser", "is_staff"})


# Set while the role-to-group sync runs so its remove/re-add churn is not
# logged as separate membership changes; the net result is logged once.
_role_sync_active = ContextVar("users_role_sync_active", default=False)


@contextmanager
def _role_group_sync_audit(user):
    before = set(user.groups.values_list("name", flat=True))
    token = _role_sync_active.set(True)
    try:
        yield
    finally:
        _role_sync_active.reset(token)
    after = set(user.groups.values_list("name", flat=True))
    if after - before:
        log_user_access_change(
            user, "groups", "added", after - before, source="role_sync"
        )
    if before - after:
        log_user_access_change(
            user, "groups", "removed", before - after, source="role_sync"
        )


@receiver(post_save, sender="users.User")
def sync_user_group(sender, instance, **kwargs):
    """
    When a User is saved:
    1. Assign them to the Django Group matching their role (remove others).
    2. Sync is_staff so ADMIN-role users can access the Django Admin panel.
    3. Seed ModuleAccess defaults for dashboard feature gating.

    Uses queryset.update() for is_staff to avoid re-triggering this signal.

    Skipped for saves that name ``update_fields`` without any role-determining
    field (for example the ``last_login`` update on every login). Creates,
    full saves and role changes always sync.
    """
    update_fields = kwargs.get("update_fields")
    if (
        not kwargs.get("created")
        and update_fields is not None
        and GROUP_SYNC_FIELDS.isdisjoint(update_fields)
    ):
        return

    group_name = ROLE_GROUP_MAP.get(instance.role)
    if not group_name:
        return

    # ── 1. Sync Django Group ──────────────────────────────────────────────
    all_role_groups = Group.objects.filter(name__in=ROLE_GROUP_MAP.values())
    with _role_group_sync_audit(instance):
        instance.groups.remove(*all_role_groups)
        group, _ = Group.objects.get_or_create(name=group_name)
        instance.groups.add(group)

    # ── 2. Sync is_staff (Django Admin access) ────────────────────────────
    # Superusers always keep is_staff=True regardless of role; skip them.
    # Use queryset.update() instead of instance.save() to avoid signal loop.
    if not instance.is_superuser:
        needs_staff = instance.role in STAFF_ROLES
        if instance.is_staff != needs_staff:
            sender.objects.filter(pk=instance.pk).update(is_staff=needs_staff)

    # ── 3. Seed ModuleAccess defaults ────────────────────────────────────
    ensure_default_module_access(instance)


@receiver(post_save, sender="users.ModuleAccess")
@receiver(post_delete, sender="users.ModuleAccess")
def invalidate_cached_module_scopes(sender, instance, **kwargs):
    """Drop every live per-instance scope cache of the row's user."""
    invalidate_module_scope_cache_for_user_id(instance.user_id)


def protect_authority_exercise_target(sender, instance, **kwargs):
    """Prevent hard deletion from orphaning append-only authority evidence."""
    content_type = ContentType.objects.get_for_model(
        instance,
        for_concrete_model=False,
    )
    exercises = AuthorityExercise.objects.filter(
        content_type=content_type,
        object_id=instance.pk,
    )
    if exercises.exists():
        raise ProtectedError(
            "Dokumen tidak dapat dihapus karena memiliki riwayat penggunaan "
            "delegasi wewenang.",
            exercises,
        )


# ── Audit of group and permission assignment ────────────────────────────
# Changes to User.groups / User.user_permissions are excluded from the
# auditlog LogEntry diff, so they are recorded through the security logger.
# pre_* handlers compute the effective change (ignoring no-op adds/removes)
# and post_* handlers log it once the database operation has succeeded.


def _item_labels(model, pks):
    if model is Permission:
        return [
            f"{perm.content_type.app_label}.{perm.codename}"
            for perm in Permission.objects.filter(pk__in=pks).select_related(
                "content_type"
            )
        ]
    return list(Group.objects.filter(pk__in=pks).values_list("name", flat=True))


def _make_m2m_audit_receivers(field_name):
    stash_attr = f"_m2m_audit_pending_{field_name}"

    def current_ids(instance):
        return set(getattr(instance, field_name).values_list("pk", flat=True))

    def handler(sender, instance, action, reverse, model, pk_set, **kwargs):
        if _role_sync_active.get():
            return
        if reverse:
            # e.g. group.user_set.add(user): ``instance`` is the Group or
            # Permission and ``pk_set`` holds user ids.
            if action in {"post_add", "post_remove"} and pk_set:
                verb = "added" if action == "post_add" else "removed"
                for target in User.objects.filter(pk__in=pk_set):
                    log_user_access_change(
                        target,
                        field_name,
                        verb,
                        _item_labels(type(instance), [instance.pk]),
                    )
            return
        if not isinstance(instance, User):
            return
        if action in {"pre_add", "pre_remove", "pre_clear"}:
            existing = current_ids(instance)
            if action == "pre_add":
                effective = set(pk_set or ()) - existing
            elif action == "pre_remove":
                effective = set(pk_set or ()) & existing
            else:
                effective = existing
            setattr(instance, stash_attr, {action[4:]: effective})
        elif action in {"post_add", "post_remove", "post_clear"}:
            pending = getattr(instance, stash_attr, {}).pop(action[5:], None)
            if not pending:
                return
            verb = {"add": "added", "remove": "removed", "clear": "cleared"}[
                action[5:]
            ]
            log_user_access_change(
                instance, field_name, verb, _item_labels(model, pending)
            )

    return handler


for _field_name in ("groups", "user_permissions"):
    m2m_changed.connect(
        _make_m2m_audit_receivers(_field_name),
        sender=getattr(User, _field_name).through,
        weak=False,
        dispatch_uid=f"users.audit_m2m.{_field_name}",
    )
