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
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import receiver

from apps.core.audit_logging import log_group_permission_change, log_user_access_change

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
def _role_group_sync_audit(user, using):
    group_names = user.groups.using(using).values_list("name", flat=True)
    before = set(group_names)
    token = _role_sync_active.set(True)
    try:
        yield
    finally:
        _role_sync_active.reset(token)
    after = set(group_names.all())
    if after - before:
        log_user_access_change(
            user, "groups", "added", after - before, using=using, source="role_sync"
        )
    if before - after:
        log_user_access_change(
            user, "groups", "removed", before - after, using=using, source="role_sync"
        )


@receiver(post_save, sender="users.User")
def sync_user_group(sender, instance, using, **kwargs):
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
    groups = Group.objects.using(using)
    all_role_groups = groups.filter(name__in=ROLE_GROUP_MAP.values())
    with transaction.atomic(using=using), _role_group_sync_audit(instance, using):
        instance.groups.remove(*all_role_groups)
        group, _ = groups.get_or_create(name=group_name)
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
# Django supplies the actual set of missing IDs for an add. Remove supplies
# requested IDs and clear supplies none, so snapshot those associations first.


def _item_labels(items, model):
    if model is Permission:
        return [
            f"{perm.content_type.app_label}.{perm.codename}"
            for perm in items.select_related("content_type")
        ]
    return list(items.values_list("name", flat=True))


def _make_m2m_audit_receiver(field_name, reverse_accessor, log_change):
    stash_attr = f"_m2m_audit_pending_{field_name}"

    def handler(sender, instance, action, reverse, model, pk_set, using, **kwargs):
        if field_name == "groups" and _role_sync_active.get():
            return

        if action in {"pre_remove", "pre_clear"}:
            accessor = reverse_accessor if reverse else field_name
            related = getattr(instance, accessor).using(using)
            if action == "pre_remove":
                related = related.filter(pk__in=pk_set)
            setattr(instance, stash_attr, set(related.values_list("pk", flat=True)))
            return

        if action == "post_add":
            changed_ids = pk_set
            verb = "added"
        elif action in {"post_remove", "post_clear"}:
            changed_ids = instance.__dict__.pop(stash_attr, None)
            verb = "removed" if action == "post_remove" else "cleared"
        else:
            return
        if not changed_ids:
            return

        changed = model.objects.using(using).filter(pk__in=changed_ids)
        if reverse:
            if isinstance(instance, Permission):
                label = f"{instance.content_type.app_label}.{instance.codename}"
            else:
                label = instance.name
            for target in changed:
                log_change(target, field_name, verb, [label], using=using)
        else:
            log_change(
                instance, field_name, verb, _item_labels(changed, model), using=using
            )

    return handler


for _owner, _field_name, _reverse_accessor, _log_change in (
    (User, "groups", "user_set", log_user_access_change),
    (User, "user_permissions", "user_set", log_user_access_change),
    (Group, "permissions", "group_set", log_group_permission_change),
):
    m2m_changed.connect(
        _make_m2m_audit_receiver(_field_name, _reverse_accessor, _log_change),
        sender=getattr(_owner, _field_name).through,
        weak=False,
        dispatch_uid=f"users.audit_m2m.{_field_name}",
    )
