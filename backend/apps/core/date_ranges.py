"""Helpers that turn local calendar dates into index-friendly datetime ranges.

``created_at__date`` filters wrap the column in a timezone conversion and cannot
use a plain index on the timestamp. A half-open ``[start, end)`` range of aware
datetimes selects exactly the same rows (day boundaries are evaluated in the
active ``settings.TIME_ZONE``) while staying sargable.
"""

import calendar
from datetime import date, datetime, time, timedelta

from django.utils import timezone


def local_day_start(day):
    """Return the aware datetime at local midnight that starts ``day``."""
    return timezone.make_aware(datetime.combine(day, time.min))


def local_next_day_start(day):
    """Return the aware datetime at local midnight that starts the day after ``day``."""
    try:
        following_day = day + timedelta(days=1)
    except OverflowError:
        return timezone.make_aware(datetime.max)
    return timezone.make_aware(datetime.combine(following_day, time.min))


def local_date_bounds(start_date, end_date):
    """Return ``(start, end_exclusive)`` aware datetimes covering both local dates."""
    return local_day_start(start_date), local_next_day_start(end_date)


MAX_REPORT_RANGE_MONTHS = 24
REPORT_RANGE_TOO_LONG_MESSAGE = (
    f"Rentang tanggal laporan maksimal {MAX_REPORT_RANGE_MONTHS} bulan. "
    "Persempit rentang atau pecah menjadi beberapa laporan."
)


def add_months(day, months):
    """Return ``day`` shifted by ``months`` calendar months, clamping the day of month."""
    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last_day))


def range_exceeds_months(start_date, end_date, max_months=MAX_REPORT_RANGE_MONTHS):
    """Return True when ``end_date`` falls on or after ``start_date`` plus ``max_months``."""
    try:
        limit = add_months(start_date, max_months)
    except ValueError:
        # The limit lies beyond the supported calendar, so no valid end date exceeds it.
        return False
    return end_date >= limit
