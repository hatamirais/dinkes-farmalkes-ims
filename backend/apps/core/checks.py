"""Deployment-level system checks for the core app."""

from django.conf import settings
from django.core.checks import Tags, Warning, register


@register(Tags.security, deploy=True)
def check_rate_limit_cache_is_shared(app_configs, **kwargs):
    """Warn when production rate limits are tracked per process.

    Without REDIS_URL the default cache is LocMemCache, so each Gunicorn
    worker keeps separate django-ratelimit counters and the effective limit is
    multiplied by the number of workers.
    """
    if settings.DEBUG or getattr(settings, "REDIS_URL", ""):
        return []
    return [
        Warning(
            "REDIS_URL is not set, so rate limits are tracked per process.",
            hint=(
                "Set REDIS_URL to a shared Redis instance so django-ratelimit "
                "counters are shared across Gunicorn workers. Without it the "
                "effective limit is multiplied by the worker count."
            ),
            id="core.W001",
        )
    ]
