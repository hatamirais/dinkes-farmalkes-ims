"""
Logging helpers shared by the security/audit loggers and the LOGGING config.

- ``sanitize_for_log`` neutralizes control characters in request-derived
  strings so a value can never forge or split a log line.
- ``ExtraFieldsFormatter`` (plain text) and ``JsonFormatter`` (``LOG_FORMAT=json``)
  print the ``extra={...}`` fields that audit helpers attach to a record.
  Both tolerate records without extras and never print values for keys that
  look secret (password, token, session, cookie, ...).
"""

import copy
import json
import logging
import re

from django.utils.log import ServerFormatter

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f-\x9f  ]")
_NAMED_ESCAPES = {"\r": "\\r", "\n": "\\n", "\t": "\\t"}

# Attributes every LogRecord has; anything else on a record came from ``extra``.
_STANDARD_RECORD_ATTRS = frozenset(
    logging.LogRecord("x", logging.INFO, "x", 0, "x", None, None).__dict__
) | {"message", "asctime", "server_time", "taskName"}

_SENSITIVE_KEY_PARTS = (
    "password",
    "passwd",
    "secret",
    "token",
    "session",
    "cookie",
    "authorization",
    "credential",
)
_ACCESS_CHANGE_EVENTS = ("user_access_change", "group_permission_change")


def _escape_match(match):
    char = match.group(0)
    named = _NAMED_ESCAPES.get(char)
    if named:
        return named
    code = ord(char)
    return f"\\x{code:02x}" if code <= 0xFF else f"\\u{code:04x}"


def sanitize_for_log(value, max_length=None):
    """Return ``value`` as a single-line string safe to embed in a log line.

    CR, LF, tab, NUL and other control characters (including the Unicode line
    and paragraph separators) are replaced by printable escape sequences.
    ``max_length`` optionally truncates the result.
    """
    text = "" if value is None else str(value)
    text = _CONTROL_CHARS_RE.sub(_escape_match, text)
    if max_length is not None and len(text) > max_length:
        text = text[:max_length] + "..."
    return text


def _is_sensitive_key(key):
    lowered = key.lower()
    return any(part in lowered for part in _SENSITIVE_KEY_PARTS)


def get_record_extras(record):
    """Return the non-sensitive ``extra`` fields of a record as a dict."""
    return {
        key: value
        for key, value in record.__dict__.items()
        if key not in _STANDARD_RECORD_ATTRS
        and not key.startswith("_")
        and not _is_sensitive_key(key)
    }


def _sanitized_copy(record):
    """Copy a record with its message already formatted and sanitized."""
    clone = copy.copy(record)
    clone.msg = sanitize_for_log(record.getMessage())
    clone.args = None
    return clone


def _format_extra(record, key, value):
    # Audit events may contain a whole group's permissions in a single change.
    if key == "items" and getattr(record, "event", None) in _ACCESS_CHANGE_EVENTS:
        return sanitize_for_log(value)
    return sanitize_for_log(value, max_length=512)


class ExtraFieldsFormatter(ServerFormatter):
    """Plain-text formatter that appends ``extra`` fields as ``key=value``."""

    def format(self, record):
        clone = _sanitized_copy(record)
        output = super().format(clone)
        extras = get_record_extras(record)
        if not extras:
            return output
        # Insert before any traceback so the first line stays self-contained.
        head, sep, tail = output.partition("\n")
        parts = " ".join(
            f"{sanitize_for_log(key)}={_format_extra(record, key, value)}"
            for key, value in sorted(extras.items())
        )
        return f"{head} {parts}{sep}{tail}"


class JsonFormatter(logging.Formatter):
    """One JSON object per line; ``extra`` fields become top-level keys."""

    def format(self, record):
        payload = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": sanitize_for_log(record.getMessage()),
        }
        for key, value in get_record_extras(record).items():
            if key in payload:
                key = f"extra_{key}"
            if not isinstance(value, (str, int, float, bool, type(None))):
                value = str(value)
            payload[key] = (
                _format_extra(record, key, value)
                if isinstance(value, str)
                else value
            )
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=True, default=str)
