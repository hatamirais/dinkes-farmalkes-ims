from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.contrib.auth.models import Group
from django.contrib.auth.models import update_last_login

from apps.users.access import (
    can_approve_module,
    default_scope_for_role,
    ensure_default_module_access,
    get_user_module_scope,
    has_module_permission,
    has_module_scope,
    invalidate_module_scope_cache,
    lock_authority_user_state,
    resolve_approval_authority,
)
from apps.users.models import ModuleAccess, User
from apps.users.signals import ROLE_GROUP_MAP


ALL_MODULES = [code for code, _ in ModuleAccess.Module.choices]


def _scope_queries(captured):
    return [q for q in captured.captured_queries if "user_module_accesses" in q["sql"]]


class ModuleScopeRequestCacheTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="cache_gudang",
            password="VeryStrongPass123!",
            role=User.Role.GUDANG,
        )

    def test_many_scope_checks_run_one_query(self):
        fresh = User.objects.get(pk=self.user.pk)
        with CaptureQueriesContext(connection) as captured:
            for _ in range(3):
                for module in ALL_MODULES:
                    get_user_module_scope(fresh, module)
                    has_module_scope(fresh, module, ModuleAccess.Scope.VIEW)
            has_module_permission(fresh, "stock.view_stock")
        self.assertEqual(len(captured), 1)
        self.assertEqual(len(_scope_queries(captured)), 1)

    def test_results_match_rows_and_role_defaults(self):
        ModuleAccess.objects.filter(user=self.user, module="stock").update(
            scope=ModuleAccess.Scope.MANAGE
        )
        ModuleAccess.objects.filter(user=self.user, module="items").delete()
        fresh = User.objects.get(pk=self.user.pk)
        explicit = dict(
            ModuleAccess.objects.filter(user=fresh).values_list("module", "scope")
        )
        for module in ALL_MODULES:
            expected = explicit.get(
                module, default_scope_for_role(fresh.role, module)
            )
            with self.subTest(module=module):
                self.assertEqual(get_user_module_scope(fresh, module), expected)
        self.assertEqual(
            get_user_module_scope(fresh, "stock"), ModuleAccess.Scope.MANAGE
        )
        # A module without a row still falls back to the role default.
        self.assertEqual(
            get_user_module_scope(fresh, "items"),
            default_scope_for_role(User.Role.GUDANG, "items"),
        )

    def test_explicit_none_row_overrides_role_default(self):
        ModuleAccess.objects.filter(user=self.user, module="stock").update(
            scope=ModuleAccess.Scope.NONE
        )
        fresh = User.objects.get(pk=self.user.pk)
        self.assertEqual(get_user_module_scope(fresh, "stock"), ModuleAccess.Scope.NONE)
        self.assertFalse(has_module_scope(fresh, "stock", ModuleAccess.Scope.VIEW))

    def test_unauthenticated_user_is_still_denied_without_queries(self):
        from django.contrib.auth.models import AnonymousUser

        with CaptureQueriesContext(connection) as captured:
            self.assertFalse(
                has_module_scope(AnonymousUser(), "stock", ModuleAccess.Scope.VIEW)
            )
        self.assertEqual(len(captured), 0)

    def test_save_of_loaded_row_invalidates_cache(self):
        user = User.objects.get(pk=self.user.pk)
        self.assertEqual(get_user_module_scope(user, "stock"), ModuleAccess.Scope.OPERATE)
        access = ModuleAccess.objects.select_related("user").get(
            user=user, module="stock"
        )
        # Same in-memory instance as the cached user.
        access.user = user
        access.scope = ModuleAccess.Scope.NONE
        access.save()
        self.assertEqual(get_user_module_scope(user, "stock"), ModuleAccess.Scope.NONE)

    def test_scope_read_in_rolled_back_savepoint_is_not_cached(self):
        user = self.user
        module = ModuleAccess.Module.STOCK
        self.assertEqual(get_user_module_scope(user, module), ModuleAccess.Scope.OPERATE)

        with transaction.atomic():
            with transaction.atomic():
                access = user.module_accesses.get(module=module)
                access.scope = ModuleAccess.Scope.MANAGE
                access.save(update_fields=["scope"])
                self.assertEqual(get_user_module_scope(user, module), ModuleAccess.Scope.MANAGE)
                transaction.set_rollback(True)

            self.assertEqual(get_user_module_scope(user, module), ModuleAccess.Scope.OPERATE)

        self.assertEqual(get_user_module_scope(user, module), ModuleAccess.Scope.OPERATE)

    def test_update_or_create_invalidates_every_live_instance_of_the_user(self):
        first = User.objects.get(pk=self.user.pk)
        second = User.objects.get(pk=self.user.pk)
        self.assertEqual(get_user_module_scope(first, "stock"), ModuleAccess.Scope.OPERATE)
        self.assertEqual(get_user_module_scope(second, "stock"), ModuleAccess.Scope.OPERATE)
        ModuleAccess.objects.update_or_create(
            user=first, module="stock", defaults={"scope": ModuleAccess.Scope.NONE}
        )
        self.assertEqual(get_user_module_scope(first, "stock"), ModuleAccess.Scope.NONE)
        self.assertEqual(get_user_module_scope(second, "stock"), ModuleAccess.Scope.NONE)

    def test_cache_registry_does_not_keep_instances_alive(self):
        import gc
        import weakref

        user = User.objects.get(pk=self.user.pk)
        get_user_module_scope(user, "stock")
        ref = weakref.ref(user)
        del user
        gc.collect()
        self.assertIsNone(ref())

    def test_creating_row_through_user_instance_invalidates_cache(self):
        user = User.objects.get(pk=self.user.pk)
        ModuleAccess.objects.filter(user=user, module="reports").delete()
        invalidate_module_scope_cache(user)
        self.assertEqual(get_user_module_scope(user, "reports"), ModuleAccess.Scope.VIEW)
        ModuleAccess.objects.create(
            user=user, module="reports", scope=ModuleAccess.Scope.MANAGE
        )
        self.assertEqual(get_user_module_scope(user, "reports"), ModuleAccess.Scope.MANAGE)

    def test_delete_of_loaded_row_invalidates_cache(self):
        user = User.objects.get(pk=self.user.pk)
        ModuleAccess.objects.filter(user=user, module="stock").update(
            scope=ModuleAccess.Scope.MANAGE
        )
        invalidate_module_scope_cache(user)
        self.assertEqual(get_user_module_scope(user, "stock"), ModuleAccess.Scope.MANAGE)
        access = ModuleAccess.objects.get(user=user, module="stock")
        access.user = user
        access.delete()
        self.assertEqual(
            get_user_module_scope(user, "stock"),
            default_scope_for_role(User.Role.GUDANG, "stock"),
        )

    def test_ensure_default_module_access_overwrite_invalidates_cache(self):
        user = User.objects.get(pk=self.user.pk)
        ModuleAccess.objects.filter(user=user, module="stock").update(
            scope=ModuleAccess.Scope.MANAGE
        )
        invalidate_module_scope_cache(user)
        self.assertEqual(get_user_module_scope(user, "stock"), ModuleAccess.Scope.MANAGE)
        ensure_default_module_access(user, overwrite=True)
        self.assertEqual(
            get_user_module_scope(user, "stock"),
            default_scope_for_role(User.Role.GUDANG, "stock"),
        )

    def test_explicit_invalidation_and_refresh_from_db_drop_cache(self):
        user = User.objects.get(pk=self.user.pk)
        self.assertEqual(get_user_module_scope(user, "stock"), ModuleAccess.Scope.OPERATE)
        ModuleAccess.objects.filter(user=user, module="stock").update(
            scope=ModuleAccess.Scope.VIEW
        )
        # Queryset.update() cannot signal; the cached value is kept until dropped.
        self.assertEqual(get_user_module_scope(user, "stock"), ModuleAccess.Scope.OPERATE)
        invalidate_module_scope_cache(user)
        self.assertEqual(get_user_module_scope(user, "stock"), ModuleAccess.Scope.VIEW)

        ModuleAccess.objects.filter(user=user, module="stock").update(
            scope=ModuleAccess.Scope.APPROVE
        )
        user.refresh_from_db()
        self.assertEqual(get_user_module_scope(user, "stock"), ModuleAccess.Scope.APPROVE)

    def test_reloaded_user_instance_sees_fresh_data(self):
        stale = User.objects.get(pk=self.user.pk)
        self.assertEqual(get_user_module_scope(stale, "stock"), ModuleAccess.Scope.OPERATE)
        ModuleAccess.objects.filter(user=stale, module="stock").update(
            scope=ModuleAccess.Scope.NONE
        )
        reloaded = User.objects.get(pk=stale.pk)
        self.assertEqual(get_user_module_scope(reloaded, "stock"), ModuleAccess.Scope.NONE)

    def test_locked_actor_reload_ignores_stale_cache(self):
        stale = User.objects.get(pk=self.user.pk)
        self.assertTrue(has_module_scope(stale, "stock", ModuleAccess.Scope.OPERATE))
        ModuleAccess.objects.filter(user=stale, module="stock").update(
            scope=ModuleAccess.Scope.NONE
        )
        with transaction.atomic():
            locked = lock_authority_user_state(stale, "stock")
            self.assertIsNot(locked, stale)
            self.assertFalse(has_module_scope(locked, "stock", ModuleAccess.Scope.VIEW))

    def test_for_update_authority_resolution_ignores_stale_cache(self):
        kepala = User.objects.create_user(
            username="cache_kepala", password="VeryStrongPass123!", role=User.Role.KEPALA
        )
        stale = User.objects.get(pk=kepala.pk)
        self.assertTrue(can_approve_module(stale, ModuleAccess.Module.DISTRIBUTION))
        ModuleAccess.objects.filter(
            user=stale, module=ModuleAccess.Module.DISTRIBUTION
        ).update(scope=ModuleAccess.Scope.VIEW)
        with transaction.atomic():
            decision = resolve_approval_authority(
                stale,
                ModuleAccess.Module.DISTRIBUTION,
                role_gated=True,
                for_update=True,
            )
        self.assertFalse(decision.allowed)


class UserGroupSyncTests(TestCase):
    def test_group_and_scopes_sync_on_create(self):
        user = User.objects.create_user(
            username="sync_create", password="VeryStrongPass123!", role=User.Role.GUDANG
        )
        self.assertEqual(
            list(user.groups.values_list("name", flat=True)),
            [ROLE_GROUP_MAP[User.Role.GUDANG]],
        )
        self.assertEqual(
            ModuleAccess.objects.filter(user=user).count(), len(ALL_MODULES)
        )

    def test_group_syncs_on_role_change(self):
        user = User.objects.create_user(
            username="sync_role", password="VeryStrongPass123!", role=User.Role.GUDANG
        )
        user.role = User.Role.AUDITOR
        user.save()
        self.assertEqual(
            list(user.groups.values_list("name", flat=True)),
            [ROLE_GROUP_MAP[User.Role.AUDITOR]],
        )

        user.role = User.Role.KEPALA
        user.save(update_fields=["role"])
        self.assertEqual(
            list(user.groups.values_list("name", flat=True)),
            [ROLE_GROUP_MAP[User.Role.KEPALA]],
        )

    def test_last_login_update_skips_group_sync(self):
        user = User.objects.create_user(
            username="sync_login", password="VeryStrongPass123!", role=User.Role.GUDANG
        )
        with CaptureQueriesContext(connection) as captured:
            update_last_login(sender=User, user=user)
        sql = " ".join(q["sql"] for q in captured.captured_queries)
        self.assertIn("last_login", sql)
        self.assertNotIn("auth_group", sql)
        self.assertNotIn("users_groups", sql)
        self.assertNotIn("user_module_accesses", sql)

    def test_update_fields_without_role_fields_skip_sync(self):
        user = User.objects.create_user(
            username="sync_skip", password="VeryStrongPass123!", role=User.Role.GUDANG
        )
        user.groups.clear()
        user.full_name = "Renamed"
        user.save(update_fields=["full_name"])
        self.assertEqual(user.groups.count(), 0)

    def test_full_save_still_repairs_group(self):
        user = User.objects.create_user(
            username="sync_full", password="VeryStrongPass123!", role=User.Role.GUDANG
        )
        user.groups.clear()
        user.save()
        self.assertEqual(
            list(user.groups.values_list("name", flat=True)),
            [ROLE_GROUP_MAP[User.Role.GUDANG]],
        )
        self.assertTrue(Group.objects.filter(name=ROLE_GROUP_MAP["GUDANG"]).exists())


class DashboardQueryBudgetTests(TransactionTestCase):
    def test_dashboard_loads_module_scopes_once_for_non_superuser(self):
        user = User.objects.create_user(
            username="dash_gudang", password="VeryStrongPass123!", role=User.Role.GUDANG
        )
        self.client.force_login(user)
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(_scope_queries(captured)), 1)
