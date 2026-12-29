"""
Django settings for Healthcare IMS project.
Environment-specific values are controlled via .env file.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

from django.core.exceptions import ImproperlyConfigured

from apps.core.versioning import get_version_file, read_version

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent

# Load environment variables from .env file
load_dotenv(BASE_DIR.parent / ".env")

# SECURITY: SECRET_KEY must be set via environment variable.
# Fail-fast if missing to prevent running with an insecure key.
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

# Prefer the Django-specific name because generic DEBUG variables are commonly
# set by unrelated developer tools. Keep DEBUG as a compatibility fallback for
# existing deployments while they migrate their environment configuration.
DEBUG = os.getenv("DJANGO_DEBUG", os.getenv("DEBUG", "False")) == "True"

# Refuse the sample secret shipped in .env.example whenever production
# hardening is active (DEBUG off). Weak keys in general are reported by
# Django's own deploy check (security.W009 in `manage.py check --deploy`);
# they are not a hard error so existing deployments keep starting.
SECRET_KEY_PLACEHOLDERS = frozenset({"your-secret-key-here"})
if not DEBUG and SECRET_KEY.strip() in SECRET_KEY_PLACEHOLDERS:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY is set to the placeholder value from .env.example. "
        "Generate a unique key before running with DJANGO_DEBUG=False."
    )

# ─── URL Trailing Slash Convention ──────────────────────────────────
# All URL patterns in this project MUST end with a trailing slash (/).
# APPEND_SLASH=True (Django default) ensures that requests to URLs without
# trailing slashes are redirected to their slash-terminated versions.
# This prevents 301 redirect issues in tests and ensures consistent URLs.
APPEND_SLASH = True

APP_VERSION = str(read_version(get_version_file(PROJECT_ROOT)))

FEATURE_ALLOCATION_UI_ENABLED = (
    os.getenv("FEATURE_ALLOCATION_UI_ENABLED", "False") == "True"
)

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

AUTH_AUDIT_TRUSTED_PROXIES = tuple(
    proxy.strip()
    for proxy in os.getenv("AUTH_AUDIT_TRUSTED_PROXIES", "").split(",")
    if proxy.strip()
)

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.postgres",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "django_filters",
    "import_export",
    "axes",
    "auditlog",
    # Local apps
    "apps.core",
    "apps.users",
    "apps.items",
    "apps.stock",
    "apps.receiving",
    "apps.distribution",
    "apps.allocation",
    "apps.recall",
    "apps.expired",
    "apps.reports",
    "apps.procurement",
    "apps.stock_opname",
    "apps.puskesmas",
    "apps.lplpo",
    "apps.mobile",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "apps.core.middleware.CSPMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "apps.core.middleware.SessionSlidingExpiryMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.core.middleware.SecurityAuditContextMiddleware",
    "auditlog.middleware.AuditlogMiddleware",
    "apps.core.middleware.AdminPanelAccessMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

# Authentication backends (axes must be first)
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.csrf",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.app_version",
                "apps.core.context_processors.system_settings_processor",
                "apps.users.context_processors.access_flags",
                "apps.core.context_processors.nav_notifications",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database
try:
    DB_CONN_MAX_AGE = int(os.getenv("DB_CONN_MAX_AGE", "60"))
except ValueError as exc:
    raise ImproperlyConfigured("DB_CONN_MAX_AGE must be an integer number of seconds.") from exc
if DB_CONN_MAX_AGE < 0:
    raise ImproperlyConfigured("DB_CONN_MAX_AGE must not be negative.")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME", "healthcare_ims"),
        "USER": os.getenv("DB_USER", "postgres"),
        "PASSWORD": os.getenv("DB_PASSWORD", ""),
        "HOST": os.getenv("DB_HOST", "localhost"),
        "PORT": os.getenv("DB_PORT", "5432"),
        # Reuse database connections across requests instead of reconnecting
        # on every request. Set DB_CONN_MAX_AGE=0 to close after each request.
        "CONN_MAX_AGE": DB_CONN_MAX_AGE,
        # Validate a reused connection before use so a connection dropped by
        # the database or a proxy is replaced instead of failing the request.
        "CONN_HEALTH_CHECKS": True,
    }
}

# Custom user model
AUTH_USER_MODEL = "users.User"

# Password validation (strengthened)
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    {"NAME": "apps.users.validators.StrongPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "id"
TIME_ZONE = "Asia/Jakarta"
USE_I18N = True
USE_TZ = True
USE_THOUSAND_SEPARATOR = True
THOUSAND_SEPARATOR = "."
DECIMAL_SEPARATOR = ","
NUMBER_GROUPING = 3

# Static files (CSS, JavaScript, Images)
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

# Media files (uploads)
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
PRIVATE_MEDIA_ROOT = Path(
    os.getenv("PRIVATE_MEDIA_ROOT") or (BASE_DIR / "private_media")
)

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ─── django-auditlog: Object Change History ─────────────────────────
# django-auditlog stores create/update/delete history in database-backed
# LogEntry rows. Stock.Transaction remains the authoritative movement
# ledger; auditlog complements it for object-level administrative history.
AUDITLOG_TRACKING_TIMESTAMP_FIELDS = ["created_at", "updated_at"]
AUDITLOG_USER_EXCLUDE_FIELDS = [
    "password",
    "last_login",
    "date_joined",
    "groups",
    "user_permissions",
]
AUDITLOG_INCLUDE_TRACKING_MODELS = (
    {
        "model": "users.User",
        "exclude_fields": AUDITLOG_USER_EXCLUDE_FIELDS,
        "mask_fields": ["email", "nip"],
    },
    {
        "model": "users.ModuleAccess",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "users.AuthorityDelegation",
        "exclude_fields": ["created_at"],
    },
    {
        "model": "items.Item",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
        "m2m_fields": ["therapeutic_classes"],
    },
    {
        "model": "items.FundingSource",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "items.Location",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "items.Supplier",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
        "mask_fields": ["address", "phone", "email"],
    },
    {
        "model": "items.Facility",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
        "mask_fields": ["address", "phone"],
    },
    {
        "model": "stock.Stock",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "stock.StockTransfer",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "receiving.Receiving",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "procurement.ProcurementContract",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "procurement.ProcurementAmendment",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "distribution.Distribution",
        "exclude_fields": [*AUDITLOG_TRACKING_TIMESTAMP_FIELDS, "ocr_text"],
    },
    {
        "model": "allocation.Allocation",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "recall.Recall",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "expired.Expired",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "stock_opname.StockOpname",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "core.DocumentNumberRule",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "core.DocumentNumberIssue",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "puskesmas.PuskesmasReceiptConfirmation",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "puskesmas.PuskesmasConsumption",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "puskesmas.PuskesmasRequest",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
    {
        "model": "lplpo.LPLPO",
        "exclude_fields": AUDITLOG_TRACKING_TIMESTAMP_FIELDS,
    },
)

# Login/Logout URLs
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"

# Email
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)

# LPLPO and similar wide table forms can submit thousands of fields in one POST.
# Raise Django's default field-count limit so bulk monthly forms can be saved.
DATA_UPLOAD_MAX_NUMBER_FIELDS = int(
    os.getenv("DATA_UPLOAD_MAX_NUMBER_FIELDS", "10000")
)

# ─── Session Security ────────────────────────────────────────────────
SESSION_COOKIE_AGE = 3600  # 1 hour
# Sliding expiry is handled by apps.core.middleware.SessionSlidingExpiryMiddleware:
# the session row is rewritten at most once per SESSION_REFRESH_INTERVAL seconds
# of activity instead of on every request.
SESSION_SAVE_EVERY_REQUEST = False
SESSION_REFRESH_INTERVAL = 300  # seconds; clamped to half of SESSION_COOKIE_AGE
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

# ─── CSRF Security ───────────────────────────────────────────────────
# Expose CSRF token to templates but keep the cookie HttpOnly for
# better protection against XSS (JS cannot read the cookie). We inject
# the token into pages via a meta tag so client-side code can still
# obtain the token when needed without making the cookie readable.
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"

# ─── django-axes: Brute-Force Protection ─────────────────────────────
AXES_FAILURE_LIMIT = 5  # Lock after 5 failed attempts
AXES_COOLOFF_TIME = 0.5  # 30-minute cooldown (in hours)
AXES_RESET_ON_SUCCESS = False  # Project handler resets only the successful username.
# Lock by username and source IP address. The username counter blocks
# distributed attempts against one account, while the IP counter blocks source
# rotation across usernames and satisfies django-axes system check axes.W006.
AXES_LOCKOUT_PARAMETERS = ["username", "ip_address"]
AXES_CLIENT_IP_CALLABLE = "apps.core.client_ip.get_axes_client_ip"
AXES_LOCKOUT_TEMPLATE = "registration/lockout.html"

# ─── Cache ───────────────────────────────────────────────────────────
REDIS_URL = os.getenv("REDIS_URL", "").strip()

CACHES = {
    "default": (
        {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
        if REDIS_URL
        else {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "healthcare-ims-cache",
        }
    ),
    "locmem": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    },
}

# ─── django-ratelimit: Sensitive POST Protection ────────────────────
# Rate-limit counters live in the "default" cache. Without REDIS_URL that cache
# is per-process LocMemCache, so every Gunicorn worker keeps its own counters
# and the effective limit is multiplied by the worker count; production should
# set REDIS_URL (the deploy system check warns when it is empty).
# RATELIMIT_FAIL_OPEN controls failures handled by django-ratelimit. Redis
# connection errors can propagate regardless of this setting.
RATELIMIT_USE_CACHE = "default"
RATELIMIT_FAIL_OPEN = os.getenv("RATELIMIT_FAIL_OPEN", "True") == "True"
LOGIN_RATE_LIMIT = os.getenv("LOGIN_RATE_LIMIT", "10/m")
USER_BULK_ACTION_RATE_LIMIT = os.getenv("USER_BULK_ACTION_RATE_LIMIT", "10/m")
USER_MUTATION_RATE_LIMIT = os.getenv("USER_MUTATION_RATE_LIMIT", "20/m")
ITEM_MUTATION_RATE_LIMIT = os.getenv("ITEM_MUTATION_RATE_LIMIT", "20/m")
RECEIVING_MUTATION_RATE_LIMIT = os.getenv("RECEIVING_MUTATION_RATE_LIMIT", "20/m")
DISTRIBUTION_IMPORT_RATE_LIMIT = os.getenv("DISTRIBUTION_IMPORT_RATE_LIMIT", "20/m")
USER_PASSWORD_RESET_RATE_LIMIT = os.getenv("USER_PASSWORD_RESET_RATE_LIMIT", "5/m")
PASSWORD_CHANGE_RATE_LIMIT = os.getenv("PASSWORD_CHANGE_RATE_LIMIT", "5/m")
PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT = os.getenv(
    "PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT",
    os.getenv("PUSKESMAS_SBBK_MUTATION_RATE_LIMIT", "20/m"),
)
PUSKESMAS_SBBK_MUTATION_RATE_LIMIT = (
    PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT
)
PUSKESMAS_CONSUMPTION_MUTATION_RATE_LIMIT = os.getenv(
    "PUSKESMAS_CONSUMPTION_MUTATION_RATE_LIMIT", "20/m"
)
PROCUREMENT_MUTATION_RATE_LIMIT = os.getenv("PROCUREMENT_MUTATION_RATE_LIMIT", "20/m")
LPLPO_IMPORT_RATE_LIMIT = os.getenv("LPLPO_IMPORT_RATE_LIMIT", "5/h")
PUSKESMAS_OPENING_TEMPLATE_RATE_LIMIT = os.getenv(
    "PUSKESMAS_OPENING_TEMPLATE_RATE_LIMIT", "10/m"
)
REPORT_EXPORT_RATE_LIMIT = os.getenv("REPORT_EXPORT_RATE_LIMIT", "20/m")

# ─── Production Security (enabled when DEBUG=False) ──────────────────
if not DEBUG:
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    X_FRAME_OPTIONS = "DENY"
    SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "True") == "True"

    # HSTS (HTTP Strict Transport Security)
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

    # Additional security headers
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
    SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# ─── Content Security Policy ─────────────────────────────────────────
# Enforced via SecurityMiddleware's SECURE_CONTENT_TYPE_NOSNIFF and a
# custom CSP header. All inline scripts have been refactored to external
# files to allow a strict script-src.
SECURE_CSP = {
    "default-src": ["'self'"],
    "script-src": ["'self'"],
    "style-src": ["'self'", "'unsafe-inline'"],  # Existing template and widget inline styles
    "img-src": ["'self'", "data:"],
    "font-src": ["'self'"],
    "connect-src": ["'self'"],
    "frame-ancestors": ["'none'"],
    "base-uri": ["'self'"],
    "form-action": ["'self'"],
}

# ─── Logging (stdout) ───────────────────────────────────────────────
# LOG_FORMAT=plain (default) prints text lines followed by key=value pairs for
# any ``extra`` fields; LOG_FORMAT=json prints one JSON object per line.
# APP_LOG_LEVEL controls the project loggers (default INFO).
LOG_FORMAT = os.getenv("LOG_FORMAT", "plain").strip().lower()
if LOG_FORMAT not in {"plain", "json"}:
    LOG_FORMAT = "plain"
APP_LOG_LEVEL = os.getenv("APP_LOG_LEVEL", "INFO").strip().upper() or "INFO"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {
            "()": "apps.core.logging_utils.ExtraFieldsFormatter",
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
        },
        "json": {
            "()": "apps.core.logging_utils.JsonFormatter",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": LOG_FORMAT,
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": os.getenv("DJANGO_LOG_LEVEL", "WARNING"),
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        # Project modules log through logging.getLogger(__name__), i.e.
        # ``apps.<app>.<module>``; this logger makes their records reach a handler.
        "apps": {
            "handlers": ["console"],
            "level": APP_LOG_LEVEL,
            "propagate": False,
        },
        # Named loggers used directly by modules (also catches ``core.*``).
        "core": {
            "handlers": ["console"],
            "level": APP_LOG_LEVEL,
            "propagate": False,
        },
        "security": {
            "handlers": ["console"],
            "level": APP_LOG_LEVEL,
            "propagate": False,
        },
        "axes": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
