"""Safe parsing helpers for raw GET/POST values that reach ORM filters.

Raw request values must never reach ``int()`` or an ORM lookup unchecked:
non-numeric ids, NUL bytes, non-ASCII digits, and out-of-range years all
raise unhandled exceptions (HTTP 500). These helpers return ``None`` or an
empty string for invalid input so callers can ignore the filter.
"""

import re
import unicodedata

MIN_YEAR = 1000
MAX_YEAR = 9999
MAX_DB_INTEGER = 2**63 - 1

_ASCII_INT_RE = re.compile(r"-?[0-9]{1,19}")
DEFAULT_SEARCH_MAX_LENGTH = 255


def parse_int_param(value, *, min_value=None, max_value=None):
    """Return ``value`` as an int, or ``None`` when it is not a safe integer.

    Only ASCII digits (with an optional leading minus sign) are accepted.
    NUL bytes, other Unicode digits, whitespace inside the number, and values
    outside ``min_value``/``max_value`` yield ``None``. Surrounding whitespace
    is stripped.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        parsed = value
    else:
        if not isinstance(value, str):
            return None
        stripped = value.strip()
        if not _ASCII_INT_RE.fullmatch(stripped):
            return None
        parsed = int(stripped)
    if min_value is not None and parsed < min_value:
        return None
    if max_value is not None and parsed > max_value:
        return None
    if abs(parsed) > MAX_DB_INTEGER:
        return None
    return parsed


def parse_id_param(value):
    """Parse a positive primary-key value from a query parameter."""
    return parse_int_param(value, min_value=1)


def parse_year_param(value):
    """Parse a four-digit year within the supported range (1000..9999)."""
    return parse_int_param(value, min_value=MIN_YEAR, max_value=MAX_YEAR)


def parse_month_param(value):
    """Parse a calendar month (1..12)."""
    return parse_int_param(value, min_value=1, max_value=12)


def clean_search_term(value, max_length=DEFAULT_SEARCH_MAX_LENGTH):
    """Return a normalized search term that is safe to use in ORM filters.

    The value is stripped and NFC-normalized. A value containing a NUL byte is
    dropped entirely (empty string). A value longer than ``max_length`` is
    truncated so an oversized query cannot produce an expensive filter.
    """
    if not value or not isinstance(value, str):
        return ""
    if "\x00" in value:
        return ""
    normalized = unicodedata.normalize("NFC", value).strip()
    return normalized[:max_length]
