"""Helpers that turn local calendar dates into index-friendly datetime ranges.

``created_at__date`` filters wrap the column in a timezone conversion.
Compare the timestamp directly with aware bounds in Django's current time zone.
"""

import calendar
from datetime import date, datetime, time, timedelta

from django.db.models import Q
from django.utils import timezone


def local_day_start(day):
    """Return the aware datetime at local midnight that starts ``day``."""
    return timezone.make_aware(datetime.combine(day, time.min))


def through_local_day(field, day):
    """Include every datetime through the given local calendar date."""
    if day == date.max:
        return Q(**{f"{field}__lte": timezone.make_aware(datetime.combine(day, time.max))})
    return Q(**{f"{field}__lt": local_day_start(day + timedelta(days=1))})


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
