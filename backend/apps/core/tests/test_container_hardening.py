"""Tests for container and deployment hardening (settings guards, entrypoint, checks)."""

import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import skipUnless

from django.test import SimpleTestCase, override_settings

from apps.core.checks import check_rate_limit_cache_is_shared

BACKEND_DIR = Path(__file__).resolve().parents[3]
ENTRYPOINT = BACKEND_DIR / "entrypoint.sh"
GOOD_SECRET = "k" * 50


def _import_settings(**env_overrides):
    """Import config.settings in a clean subprocess with the given environment."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key
        not in {
            "DJANGO_SECRET_KEY",
            "DJANGO_DEBUG",
            "DEBUG",
            "DB_CONN_MAX_AGE",
            "REDIS_URL",
        }
    }
    env["PYTHONPATH"] = str(BACKEND_DIR)
    env["PYTHON_DOTENV_DISABLED"] = "1"
    env.update(env_overrides)
    return subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import config.settings as s; "
                "d = s.DATABASES['default']; "
                "print(d['CONN_MAX_AGE'], d['CONN_HEALTH_CHECKS'])"
            ),
        ],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


class SecretKeyGuardTests(SimpleTestCase):
    def test_placeholder_secret_is_rejected_when_debug_is_off(self):
        result = _import_settings(
            DJANGO_SECRET_KEY="your-secret-key-here", DJANGO_DEBUG="False"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)
        self.assertIn("placeholder", result.stderr)

    def test_short_secret_is_not_a_hard_error_when_debug_is_off(self):
        # Existing deployments with shorter keys keep starting; Django's
        # security.W009 deploy check reports weak keys instead.
        result = _import_settings(DJANGO_SECRET_KEY="s" * 29, DJANGO_DEBUG="False")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_debug_defaults_to_off_so_placeholder_is_rejected_when_unset(self):
        result = _import_settings(DJANGO_SECRET_KEY="your-secret-key-here")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)

    def test_long_unique_secret_is_accepted_when_debug_is_off(self):
        result = _import_settings(DJANGO_SECRET_KEY=GOOD_SECRET, DJANGO_DEBUG="False")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_placeholder_secret_is_accepted_for_local_development(self):
        result = _import_settings(
            DJANGO_SECRET_KEY="your-secret-key-here", DJANGO_DEBUG="True"
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class DatabaseConnectionSettingsTests(SimpleTestCase):
    def test_conn_max_age_defaults_to_60_with_health_checks(self):
        result = _import_settings(DJANGO_SECRET_KEY=GOOD_SECRET)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "60 True")

    def test_conn_max_age_is_read_from_environment(self):
        result = _import_settings(DJANGO_SECRET_KEY=GOOD_SECRET, DB_CONN_MAX_AGE="0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0 True")

    def test_invalid_conn_max_age_is_rejected(self):
        for value in ("abc", "-1"):
            with self.subTest(value=value):
                result = _import_settings(
                    DJANGO_SECRET_KEY=GOOD_SECRET, DB_CONN_MAX_AGE=value
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("DB_CONN_MAX_AGE", result.stderr)


class RateLimitCacheCheckTests(SimpleTestCase):
    @override_settings(DEBUG=False, REDIS_URL="")
    def test_warns_without_redis_in_production(self):
        messages = check_rate_limit_cache_is_shared(None)
        self.assertEqual([m.id for m in messages], ["core.W001"])
        self.assertEqual(messages[0].level, 30)  # WARNING, never an error

    @override_settings(DEBUG=False, REDIS_URL="redis://localhost:6379/1")
    def test_silent_with_redis_in_production(self):
        self.assertEqual(check_rate_limit_cache_is_shared(None), [])

    @override_settings(DEBUG=True, REDIS_URL="")
    def test_silent_in_debug(self):
        self.assertEqual(check_rate_limit_cache_is_shared(None), [])


@skipUnless(os.name == "posix", "The container entrypoint requires a POSIX shell.")
class EntrypointTests(SimpleTestCase):
    """Run entrypoint.sh with stub python/gunicorn executables that log their arguments."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.bin_dir = Path(self._tmp.name)
        self.log = self.bin_dir / "calls.log"
        stub = '#!/bin/sh\necho "$(basename "$0") $*" >> "$STUB_LOG"\n'
        for name in ("python", "gunicorn"):
            path = self.bin_dir / name
            path.write_text(stub, encoding="utf-8")
            path.chmod(path.stat().st_mode | stat.S_IXUSR)

    def _run(self, *args, **env_overrides):
        env = {
            "PATH": f"{self.bin_dir}:/usr/bin:/bin",
            "STUB_LOG": str(self.log),
        }
        env.update(env_overrides)
        result = subprocess.run(
            ["sh", str(ENTRYPOINT), *args],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        calls = self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []
        return result, calls

    def test_non_gunicorn_command_is_passed_through_unchanged(self):
        result, calls = self._run("python", "manage.py", "shell", DB_HOST="db", DB_PORT="5432")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ["python manage.py shell"])

    def test_default_gunicorn_command_migrates_collects_static_and_adds_flags(self):
        result, calls = self._run(
            "gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            calls,
            [
                "python manage.py migrate --noinput",
                "python manage.py collectstatic --noinput",
                "gunicorn config.wsgi:application --bind 0.0.0.0:8000"
                " --workers 3 --timeout 120"
                " --max-requests 1000 --max-requests-jitter 100",
            ],
        )

    def test_gunicorn_flags_follow_environment_knobs(self):
        result, calls = self._run(
            "gunicorn",
            "config.wsgi:application",
            GUNICORN_WORKERS="5",
            GUNICORN_TIMEOUT="30",
            GUNICORN_MAX_REQUESTS="200",
            GUNICORN_MAX_REQUESTS_JITTER="20",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            calls[-1],
            "gunicorn config.wsgi:application --workers 5 --timeout 30"
            " --max-requests 200 --max-requests-jitter 20",
        )

    def test_migrations_can_be_disabled_for_explicit_release_step(self):
        for value in ("false", "False", "0", "no", "off"):
            with self.subTest(value=value):
                self.log.unlink(missing_ok=True)
                result, calls = self._run(
                    "gunicorn", "config.wsgi:application", DJANGO_MIGRATE_ON_START=value
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("python manage.py migrate --noinput", calls)
                self.assertIn("python manage.py collectstatic --noinput", calls)
                self.assertTrue(calls[-1].startswith("gunicorn "))
