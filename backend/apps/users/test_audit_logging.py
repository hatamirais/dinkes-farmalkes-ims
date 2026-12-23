from django.contrib.auth.models import Group, Permission
from django.test import TestCase, override_settings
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
        with self.assertLogs("security", level="INFO") as captured:
            response = self.client.post(
                reverse("users:user_reset_password", args=[self.target.pk]),
                {"password1": "BrandNewPass123!", "password2": "BrandNewPass123!"},
            )
        self.assertEqual(response.status_code, 302)
        records = [r for r in captured.records if r.getMessage() == "admin_password_reset"]
        self.assertEqual(len(records), 1)
        extras = _extras(records[0])
        self.assertEqual(extras["actor"], "log-admin")
        self.assertEqual(extras["target_user"], "log-target")
        self.assertEqual(extras["target_user_id"], self.target.pk)
        self.assertNotIn("BrandNewPass123!", "\n".join(captured.output))

    def test_failed_password_reset_is_not_logged(self):
        with self.assertNoLogs("security", level="INFO"):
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
        with self.assertLogs("security", level="INFO") as captured:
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
        with self.assertLogs("security", level="INFO") as captured:
            self.user.user_permissions.add(self.permission)
        records = self._access_records(captured)
        self.assertEqual(len(records), 1)
        extras = _extras(records[0])
        self.assertEqual(extras["field"], "user_permissions")
        self.assertEqual(extras["items"], "users.view_user")

    def test_reverse_relation_change_is_logged(self):
        with self.assertLogs("security", level="INFO") as captured:
            self.extra_group.user_set.add(self.user)
        records = self._access_records(captured)
        self.assertEqual(len(records), 1)
        self.assertEqual(_extras(records[0])["target_user"], "log-member")
        self.assertEqual(_extras(records[0])["items"], "Extra Audit Group")

    def test_noop_add_is_not_logged(self):
        self.user.user_permissions.add(self.permission)
        with self.assertNoLogs("security", level="INFO"):
            self.user.user_permissions.add(self.permission)

    def test_plain_user_save_does_not_log_role_group_churn(self):
        self.user.full_name = "Renamed"
        with self.assertNoLogs("security", level="INFO"):
            self.user.save()

    def test_role_change_logs_net_group_change_once(self):
        self.user.role = User.Role.AUDITOR
        with self.assertLogs("security", level="INFO") as captured:
            self.user.save()
        records = self._access_records(captured)
        self.assertEqual(
            sorted((_extras(r)["action"], _extras(r)["items"], _extras(r)["source"]) for r in records),
            [("added", "AUDITOR", "role_sync"), ("removed", "GUDANG", "role_sync")],
        )
