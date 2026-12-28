from django.contrib.auth.models import Group, Permission
from django.db import transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from apps.users.models import User


def _extras(record):
    return {
        key: value
        for key, value in record.__dict__.items()
        if key
        in {
            "event",
            "actor",
            "actor_id",
            "target_user",
            "target_user_id",
            "field",
            "action",
            "items",
            "source",
        }
    }


@override_settings(SECURE_SSL_REDIRECT=False)
class AdminPasswordResetAuditTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="log-admin", email="log-admin@example.com", password="StrongPass123!"
        )
        self.target = User.objects.create_user(
            username="log-target",
            email="log-target@example.com",
            password="OldPass12345!",
            role=User.Role.GUDANG,
        )
        self.client.force_login(self.admin)

    def test_admin_password_reset_is_logged_without_password(self):
        with (
            self.assertLogs("security", level="INFO") as captured,
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = self.client.post(
                reverse("users:user_reset_password", args=[self.target.pk]),
                {"password1": "BrandNewPass123!", "password2": "BrandNewPass123!"},
            )
        self.assertEqual(response.status_code, 302)
        records = [r for r in captured.records if r.getMessage() == "admin_password_reset"]
        self.assertEqual(len(records), 1)
        extras = _extras(records[0])
        self.assertEqual(extras["actor"], "log-admin")
        self.assertEqual(extras["actor_id"], self.admin.pk)
        self.assertEqual(extras["target_user"], "log-target")
        self.assertEqual(extras["target_user_id"], self.target.pk)
        self.assertNotIn("BrandNewPass123!", "\n".join(captured.output))

    def test_failed_password_reset_is_not_logged(self):
        with (
            self.assertNoLogs("security", level="INFO"),
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.client.post(
                reverse("users:user_reset_password", args=[self.target.pk]),
                {"password1": "BrandNewPass123!", "password2": "Different123!"},
            )


class UserAccessChangeAuditTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="log-member",
            email="log-member@example.com",
            password="StrongPass123!",
            role=User.Role.GUDANG,
        )
        self.extra_group = Group.objects.create(name="Extra Audit Group")
        self.permission = Permission.objects.get(codename="view_user")

    def _access_records(self, captured):
        return [
            r for r in captured.records if r.getMessage() == "user_access_change"
        ]

    def test_group_add_and_remove_are_logged(self):
        with (
            self.assertLogs("security", level="INFO") as captured,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.user.groups.add(self.extra_group)
            self.user.groups.remove(self.extra_group)
        records = self._access_records(captured)
        self.assertEqual(
            [(_extras(r)["field"], _extras(r)["action"], _extras(r)["items"]) for r in records],
            [
                ("groups", "added", "Extra Audit Group"),
                ("groups", "removed", "Extra Audit Group"),
            ],
        )
        self.assertEqual(_extras(records[0])["target_user"], "log-member")

    def test_permission_change_is_logged_with_app_label(self):
        with (
            self.assertLogs("security", level="INFO") as captured,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.user.user_permissions.add(self.permission)
        records = self._access_records(captured)
        self.assertEqual(len(records), 1)
        extras = _extras(records[0])
        self.assertEqual(extras["field"], "user_permissions")
        self.assertEqual(extras["items"], "users.view_user")

    def test_reverse_group_add_and_clear_are_logged(self):
        with (
            self.assertLogs("security", level="INFO") as captured,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.extra_group.user_set.add(self.user)
            self.extra_group.user_set.clear()
        records = self._access_records(captured)
        self.assertEqual([record.action for record in records], ["added", "cleared"])
        self.assertEqual({record.target_user_id for record in records}, {self.user.pk})
        self.assertEqual({record.items for record in records}, {self.extra_group.name})
        self.assertFalse(self.user.groups.filter(pk=self.extra_group.pk).exists())

    def test_reverse_remove_only_reports_users_with_the_permission(self):
        other = User.objects.create_user(username="log-nonmember")
        self.permission.user_set.add(self.user)
        with (
            self.assertLogs("security", level="INFO") as captured,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.permission.user_set.remove(self.user, other)
        (record,) = self._access_records(captured)
        self.assertEqual(record.target_user_id, self.user.pk)
        self.assertEqual(record.action, "removed")
        self.assertEqual(record.items, "users.view_user")

    def test_noop_changes_are_not_logged(self):
        self.user.user_permissions.add(self.permission)
        with (
            self.assertNoLogs("security", level="INFO"),
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.user.user_permissions.add(self.permission)
            self.extra_group.user_set.remove(self.user)
            self.extra_group.user_set.clear()

    def test_plain_user_save_does_not_log_role_group_churn(self):
        self.user.full_name = "Renamed"
        with (
            self.assertNoLogs("security", level="INFO"),
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.user.save()

    def test_role_change_logs_net_group_change_once(self):
        self.user.role = User.Role.AUDITOR
        with (
            self.assertLogs("security", level="INFO") as captured,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.user.save()
        records = self._access_records(captured)
        self.assertEqual(
            sorted((_extras(r)["action"], _extras(r)["items"], _extras(r)["source"]) for r in records),
            [("added", "AUDITOR", "role_sync"), ("removed", "GUDANG", "role_sync")],
        )


class AccessAuditTransactionTests(TransactionTestCase):
    def test_audit_events_follow_commit_and_rollback(self):
        user = User.objects.create_user(username="audit-transaction-user")
        group = Group.objects.create(name="Audit transaction group")

        with self.assertNoLogs("security", level="INFO"):
            with transaction.atomic():
                user.groups.add(group)
                transaction.set_rollback(True)
            self.assertFalse(user.groups.filter(pk=group.pk).exists())

        with self.assertLogs("security", level="INFO") as captured:
            with transaction.atomic():
                with self.assertNoLogs("security", level="INFO"):
                    user.groups.add(group)
        (record,) = captured.records
        self.assertEqual((record.action, record.target_user_id), ("added", user.pk))
        self.assertTrue(user.groups.filter(pk=group.pk).exists())


@override_settings(SECURE_SSL_REDIRECT=False)
class GroupPermissionAuditTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username="audit-group-admin", email="group-admin@example.com"
        )
        cls.group = Group.objects.create(name="Audit permission group")
        permissions = Permission.objects.filter(content_type__app_label="users")
        cls.view_permission = permissions.get(codename="view_user")
        cls.change_permission = permissions.get(codename="change_user")

    def test_admin_logs_permission_changes_with_request_attribution(self):
        self.client.force_login(self.admin)
        peer = "192.0.2.10"
        forwarded_address = "198.51.100.20"
        self.group.permissions.add(self.view_permission)

        for trusted, expected_ip, permission in (
            ((), peer, self.change_permission),
            ((peer,), forwarded_address, self.view_permission),
        ):
            with self.subTest(trusted_proxies=trusted):
                with (
                    self.settings(AUTH_AUDIT_TRUSTED_PROXIES=trusted),
                    self.assertLogs("security", level="INFO") as captured,
                    self.captureOnCommitCallbacks(execute=True),
                ):
                    response = self.client.post(
                        reverse("admin:auth_group_change", args=[self.group.pk]),
                        {"name": self.group.name, "permissions": [permission.pk]},
                        REMOTE_ADDR=peer,
                        HTTP_X_FORWARDED_FOR=forwarded_address,
                    )
                    self.assertEqual(response.status_code, 302)
                self.assertEqual(
                    list(self.group.permissions.values_list("pk", flat=True)),
                    [permission.pk],
                )
                removed, added = captured.records
                self.assertEqual(removed.action, "removed")
                self.assertNotEqual(removed.items, added.items)
                self.assertEqual(added.action, "added")
                self.assertEqual(added.items, f"users.{permission.codename}")
                for record in captured.records:
                    self.assertEqual(record.event, "group_permission_change")
                    self.assertEqual(record.target_group, self.group.name)
                    self.assertEqual(record.target_group_id, self.group.pk)
                    self.assertEqual(record.actor, self.admin.username)
                    self.assertEqual(record.actor_id, self.admin.pk)
                    self.assertEqual(record.source, "request")
                    self.assertEqual(record.ip, expected_ip)

        with (
            self.assertLogs("security", level="INFO") as captured,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.view_permission.group_set.clear()
        (record,) = captured.records
        self.assertEqual(record.event, "group_permission_change")
        self.assertEqual(record.action, "cleared")
        self.assertEqual(record.actor, "system")
        self.assertIsNone(record.actor_id)
        self.assertEqual(record.ip, "")
        self.assertEqual(record.source, "system")
