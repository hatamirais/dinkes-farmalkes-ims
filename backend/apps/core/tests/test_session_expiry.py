from datetime import timedelta
from unittest import mock

from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.users.models import User

REAL_NOW = timezone.now


class FakeClock:
    """Shift timezone.now() and the middleware's time.time() together."""

    def __init__(self):
        self.offset = timedelta()
        self._patches = [
            mock.patch("django.utils.timezone.now", side_effect=self.now),
            mock.patch("apps.core.middleware.time.time", side_effect=self.epoch),
        ]

    def now(self):
        return REAL_NOW() + self.offset

    def epoch(self):
        return self.now().timestamp()

    def advance(self, **kwargs):
        self.offset += timedelta(**kwargs)

    def __enter__(self):
        for patch in self._patches:
            patch.start()
        return self

    def __exit__(self, *exc):
        for patch in reversed(self._patches):
            patch.stop()


def _session_writes(captured):
    return [
        q
        for q in captured.captured_queries
        if "django_session" in q["sql"]
        and q["sql"].lstrip().upper().startswith(("UPDATE", "INSERT"))
    ]


class SessionSettingsTests(TestCase):
    def test_session_contract_is_unchanged_except_save_every_request(self):
        self.assertEqual(settings.SESSION_COOKIE_AGE, 3600)
        self.assertTrue(settings.SESSION_EXPIRE_AT_BROWSER_CLOSE)
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)
        self.assertEqual(settings.SESSION_COOKIE_SAMESITE, "Lax")
        self.assertFalse(settings.SESSION_SAVE_EVERY_REQUEST)
        self.assertIn(
            "apps.core.middleware.SessionSlidingExpiryMiddleware",
            settings.MIDDLEWARE,
        )
        self.assertLess(
            settings.MIDDLEWARE.index("django.contrib.sessions.middleware.SessionMiddleware"),
            settings.MIDDLEWARE.index("apps.core.middleware.SessionSlidingExpiryMiddleware"),
        )


class SessionSlidingExpiryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="session_gudang",
            password="VeryStrongPass123!",
            role=User.Role.GUDANG,
        )
        self.url = reverse("dashboard")

    def _expire_date(self):
        return Session.objects.get(
            session_key=self.client.session.session_key
        ).expire_date

    def test_rapid_requests_do_not_write_the_session(self):
        self.client.force_login(self.user)
        self.client.get(self.url)  # first request records the refresh time
        with CaptureQueriesContext(connection) as captured:
            for _ in range(3):
                response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)
        self.assertEqual(len(_session_writes(captured)), 0)

    def test_active_session_is_extended_before_it_expires(self):
        with FakeClock() as clock:
            self.client.force_login(self.user)
            self.client.get(self.url)
            first_expiry = self._expire_date()

            clock.advance(seconds=settings.SESSION_REFRESH_INTERVAL + 10)
            self.assertEqual(self.client.get(self.url).status_code, 200)
            self.assertGreater(self._expire_date(), first_expiry)
            self.assertGreaterEqual(
                self._expire_date() - clock.now(),
                timedelta(seconds=settings.SESSION_COOKIE_AGE - 5),
            )

    def test_continuous_activity_outlives_the_cookie_age(self):
        with FakeClock() as clock:
            self.client.force_login(self.user)
            # 18 requests, 10 minutes apart: three hours of activity.
            for _ in range(18):
                clock.advance(minutes=10)
                response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)

    def test_idle_session_still_expires(self):
        with FakeClock() as clock:
            self.client.force_login(self.user)
            clock.advance(minutes=10)
            self.assertEqual(self.client.get(self.url).status_code, 200)

            clock.advance(seconds=settings.SESSION_COOKIE_AGE + 1)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 302)
            self.assertIn(settings.LOGIN_URL, response["Location"])

    def test_session_just_inside_the_age_is_still_valid(self):
        with FakeClock() as clock:
            self.client.force_login(self.user)
            clock.advance(minutes=10)
            self.client.get(self.url)
            clock.advance(seconds=settings.SESSION_COOKIE_AGE - 60)
            self.assertEqual(self.client.get(self.url).status_code, 200)

    @override_settings(SESSION_REFRESH_INTERVAL=10**6)
    def test_refresh_interval_is_clamped_to_half_the_cookie_age(self):
        with FakeClock() as clock:
            self.client.force_login(self.user)
            self.client.get(self.url)
            first_expiry = self._expire_date()
            clock.advance(seconds=settings.SESSION_COOKIE_AGE // 2 + 10)
            self.client.get(self.url)
            self.assertGreater(self._expire_date(), first_expiry)

    def test_anonymous_requests_do_not_create_sessions(self):
        before = Session.objects.count()
        self.client.get(reverse("login"))
        self.assertEqual(Session.objects.count(), before)
