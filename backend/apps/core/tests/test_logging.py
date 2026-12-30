import json
import logging

from django.conf import settings
from django.test import SimpleTestCase, TestCase

from apps.core.logging_utils import (
    ExtraFieldsFormatter,
    JsonFormatter,
    sanitize_for_log,
)


def _record(msg="hello", args=None, name="security", **extra):
    record = logging.LogRecord(name, logging.INFO, __file__, 1, msg, args, None)
    for key, value in extra.items():
        setattr(record, key, value)
    return record


class SanitizeForLogTests(SimpleTestCase):
    def test_escapes_cr_lf_and_tab(self):
        self.assertEqual(
            sanitize_for_log("a\r\nb\tc"), "a\\r\\nb\\tc"
        )

    def test_escapes_nul_and_other_control_characters(self):
        self.assertEqual(sanitize_for_log("a\x00b\x1bc\x7f"), "a\\x00b\\x1bc\\x7f")

    def test_escapes_unicode_line_separators(self):
        self.assertEqual(sanitize_for_log("a b c"), "a\\u2028b\\u2029c")

    def test_none_and_non_string_values(self):
        self.assertEqual(sanitize_for_log(None), "")
        self.assertEqual(sanitize_for_log(42), "42")

    def test_max_length_truncates(self):
        self.assertEqual(sanitize_for_log("abcdef", max_length=3), "abc...")

    def test_keeps_normal_text_and_non_ascii(self):
        self.assertEqual(sanitize_for_log("/stok/Obat Ä/"), "/stok/Obat Ä/")


class ExtraFieldsFormatterTests(SimpleTestCase):
    def setUp(self):
        self.formatter = ExtraFieldsFormatter("%(levelname)s %(name)s %(message)s")

    def test_record_without_extras_is_plain(self):
        self.assertEqual(self.formatter.format(_record()), "INFO security hello")

    def test_extras_are_appended_sorted(self):
        output = self.formatter.format(_record(username="alice", ip="10.0.0.1"))
        self.assertEqual(output, "INFO security hello ip=10.0.0.1 username=alice")

    def test_secret_like_extras_are_never_printed(self):
        output = self.formatter.format(
            _record(password="hunter2", api_token="t0k", sessionid="s1", username="a")
        )
        self.assertNotIn("hunter2", output)
        self.assertNotIn("t0k", output)
        self.assertNotIn("s1", output)
        self.assertIn("username=a", output)

    def test_message_and_extras_cannot_inject_new_lines(self):
        output = self.formatter.format(
            _record("path=%s", ("/x\nINFO forged",), username="a\r\nINFO forged2")
        )
        self.assertEqual(len(output.splitlines()), 1)
        self.assertIn("\\n", output)

    def test_traceback_is_kept_after_first_line(self):
        try:
            raise ValueError("boom")
        except ValueError:
            import sys

            record = _record(username="a")
            record.exc_info = sys.exc_info()
        lines = self.formatter.format(record).splitlines()
        self.assertTrue(lines[0].endswith("username=a"))
        self.assertTrue(any("ValueError: boom" in line for line in lines))


class JsonFormatterTests(SimpleTestCase):
    def test_json_output_with_and_without_extras(self):
        formatter = JsonFormatter()
        bare = json.loads(formatter.format(_record()))
        self.assertEqual(bare["message"], "hello")
        self.assertEqual(bare["logger"], "security")
        rich = json.loads(
            formatter.format(_record(username="alice", ip="10.0.0.1", password="x"))
        )
        self.assertEqual(rich["username"], "alice")
        self.assertEqual(rich["ip"], "10.0.0.1")
        self.assertNotIn("password", rich)

    def test_json_output_is_single_line(self):
        output = JsonFormatter().format(_record("a\nb", username="x\ny"))
        self.assertEqual(len(output.splitlines()), 1)

    def test_both_formats_preserve_full_access_change_items(self):
        items = ",".join(f"users.example_permission_{index}" for index in range(20))
        plain = ExtraFieldsFormatter("%(levelname)s %(name)s %(message)s")
        for event in ("user_access_change", "group_permission_change"):
            with self.subTest(event=event):
                record = _record(event, event=event, items=items)
                self.assertIn(f"items={items}", plain.format(record))
                self.assertEqual(json.loads(JsonFormatter().format(record))["items"], items)


class LoggingConfigurationTests(TestCase):
    def test_apps_logger_is_configured_with_handler(self):
        config = settings.LOGGING["loggers"]
        self.assertIn("apps", config)
        self.assertEqual(config["apps"]["handlers"], config["core"]["handlers"])

    def test_module_info_events_are_emitted_under_apps(self):
        module_logger = logging.getLogger("apps.procurement.views")
        with self.assertLogs("apps", level="INFO") as captured:
            module_logger.info("procurement_probe")
        self.assertEqual(captured.records[0].getMessage(), "procurement_probe")
        self.assertTrue(logging.getLogger("apps").isEnabledFor(logging.INFO))

    def test_core_named_logger_reaches_handler(self):
        logger = logging.getLogger("core")
        self.assertTrue(logger.isEnabledFor(logging.INFO))
        self.assertTrue(logger.handlers)

    def test_error_event_log_sanitizes_request_path(self):
        from django.test import RequestFactory

        from apps.core.views import _log_error_event

        request = RequestFactory().get("/x%0d%0aINFO forged/")
        request.path = "/x\r\nINFO forged/"
        with self.assertLogs("core", level="WARNING") as captured:
            _log_error_event(logging.getLogger("core"), "warning", "probe", request, 404)
        message = captured.records[0].getMessage()
        self.assertNotIn("\n", message)
        self.assertNotIn("\r", message)
        self.assertIn("\\r\\n", message)
