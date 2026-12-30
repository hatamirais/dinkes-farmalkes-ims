# core AGENTS.md

App-specific guidance for shared configuration, permissions, numbering, error handling, and infrastructure.

## Purpose

`core` owns shared abstractions, the dashboard, system settings, centralized error handlers, maintenance mode, trusted client-IP resolution, rate-limit plumbing, app versioning, and official document numbering.

Navbar LPLPO activity counts delegate to `apps.lplpo.access.pending_lplpo_queryset`; keep role, facility, stage, and legacy-delegation eligibility owned by LPLPO rather than deriving its pending work from module scope alone.
Navbar opening-stock counts delegate to `apps.puskesmas.inventory.opening_notification_queryset`: reviewers receive independently reviewable SUBMITTED work through pending_openings; eligible Kepala receives informational SUBMITTED notices across active Puskesmas. Both link to the scoped submitted list. Notifications never grant mutation authority.

## Permission And Error Infrastructure

- `@perm_required` allows access when either the required Django permission or sufficient `ModuleAccess` scope grants it.
- Permission failures raise `PermissionDenied` and flow through the centralized `handler403`; do not return ad-hoc denial fragments.
- `/settings/` and `/settings/numbering/` do not use module-scope fallback. They allow only superusers and users whose role is `ADMIN` or `KEPALA`.
- Both settings forms render through the Tailwind desktop base with bound Django fields. Keep the general form's clearable logo widget and the numbering formset's management inputs, hidden rule IDs, preview hooks, and Bootstrap-JavaScript help collapse.
- Throttled requests use the centralized error pipeline and render HTTP `429`.

## Document Numbering

- `DocumentNumberRule`, `DocumentNumberSequence`, `DocumentNumberIssue`, and `apps.core.numbering` are the source of truth for official non-Puskesmas numbering.
- Rules are configured at `/settings/numbering/`; counters are internal and cannot be edited through workflow forms.
- Template validation reserves space for the full 19-digit `PositiveBigIntegerField` sequence, not merely the configured minimum padding.
- Period selection uses the workflow business date. Live issue/void timestamps use server time for audit.
- Once an issue exists, its exact business date and scope are immutable. Repeated issuance must reject date/scope mismatches.
- Issued strings are globally unique across rules and never reused after voiding. Database uniqueness and collision retry protect concurrent counters.
- `DocumentNumberIssue.issued_at` is nullable. Migrated history with no reconstructable checkpoint remains unknown; never substitute migration time.
- Historical cross-workflow duplicates remain unrenumbered: one issue is canonical, additional copies are marked `is_legacy_duplicate`, and every copy reserves the value while the conditional constraint protects normal/new rows.
- Legacy Distribution `BORROW_RS` and `SWAP_RS` rows stay outside active rules, but their nonblank numbers remain global reservations during preview and issuance.
- Legacy Distribution templates that fail current validation fall back to safe defaults during migration; valid custom templates are preserved.
- Puskesmas documents and the LPLPO parent document remain outside this numbering system.

Workflow-specific issuance checkpoints, dates, migration metadata, and delete/void rules live in each workflow app's `AGENTS.md`.

## Authentication, Client IP, And Throttling

- `django-axes` controls login brute force by username and resolved source IP using `AXES_LOCKOUT_PARAMETERS = ["username", "ip_address"]` and the configured `AXES_CLIENT_IP_CALLABLE`.
- `AXES_RESET_ON_SUCCESS=False`; project-owned successful-login cleanup deletes only the successful username's failed attempts, never unrelated attempts sharing an IP.
- Login uses Django `LoginView` with `apps.core.forms.CrispyAuthenticationForm`; the Tailwind template renders its bound fields and keeps their widget attributes and generic errors. Do not hand-code username/password inputs in `registration/login.html`.
- Authentication and centralized error logs use `apps.core.client_ip.get_client_ip()`. Trust `X-Forwarded-For` only when the immediate peer matches `AUTH_AUDIT_TRUSTED_PROXIES`; otherwise use `REMOTE_ADDR`.
- `SecurityAuditContextMiddleware` runs after Django authentication and clears the request context on exit. Access audit helpers capture the actor and trusted client IP before scheduling the event on the write connection's commit. Outside requests, the actor is `system`.
- Logging is configured in `config/settings.py`: loggers `apps` (all `apps.<app>.<module>` loggers), `core`, `security`, `axes` share one console handler; `APP_LOG_LEVEL` (default INFO) and `LOG_FORMAT=plain|json` select level and format. `apps.core.logging_utils` provides `sanitize_for_log()` (escapes CR/LF/NUL/control characters; use it for any request-derived string put in a log message or `extra`) and the formatters, which print `extra` fields, escape messages, and never print secret-looking keys (password, token, session, cookie). Audit helpers live in `apps/core/audit_logging.py`.
- Authenticated POST throttling uses `django-ratelimit`, `CACHES["default"]`, and `RATELIMIT_USE_CACHE`. `RATELIMIT_FAIL_OPEN` defaults to `True` for cache failures handled by django-ratelimit. Redis connection errors can propagate regardless of this setting.
- Settings-backed limits include `LOGIN_RATE_LIMIT`, `USER_BULK_ACTION_RATE_LIMIT`, `USER_MUTATION_RATE_LIMIT`, `ITEM_MUTATION_RATE_LIMIT`, `RECEIVING_MUTATION_RATE_LIMIT`, `USER_PASSWORD_RESET_RATE_LIMIT`, `PASSWORD_CHANGE_RATE_LIMIT`, `PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT`, `PUSKESMAS_CONSUMPTION_MUTATION_RATE_LIMIT`, `PROCUREMENT_MUTATION_RATE_LIMIT`, `LPLPO_IMPORT_RATE_LIMIT`, and `PUSKESMAS_OPENING_TEMPLATE_RATE_LIMIT` (shared per-user quota for GET and HEAD). `PUSKESMAS_SBBK_MUTATION_RATE_LIMIT` remains a compatibility fallback.
- `REPORT_EXPORT_RATE_LIMIT` sets one shared per-user quota for report requests with a nonempty `format`, item XLSX GET, and stock CSV GET/HEAD. Export throttling uses the same cache configuration. Both export decorators must use the same method configuration because django-ratelimit includes it in the cache key. Dedicated endpoints check their allowed methods before consuming the quota.

## Query Parameter Validation

- `date_ranges.py` converts local calendar dates into aware datetime bounds and owns the report range cap (`MAX_REPORT_RANGE_MONTHS`).
- `query_params.py` owns safe parsing of raw GET/POST values: `parse_int_param` (ASCII digits only, bounded), `parse_id_param`, `parse_month_param`, `parse_year_param` (1000..9999) and `clean_search_term` (NFC, stripped, NUL bytes dropped, length-capped). Raw request values must not reach `int()` or ORM filters directly.
- List and report filters ignore invalid values (HTTP 200 with the filter unset); JSON helper endpoints answer HTTP 400. Report filter forms reject dates outside years 1000..9999.
- Pagination links in templates must pass search/filter values through `|urlencode`; prebuilt `QueryDict.urlencode()` strings are already encoded and must not be encoded twice.

## Configuration Documentation

- `expiry_monitoring.py` owns shared dated-batch display statuses and level predicates only. Callers supply authorized stock querysets and warning horizons; these helpers never authorize withdrawals or alter accounting cutoffs. ED day displays as critical; past ED displays as expired.
- `form_fields.ItemBatchSelect` emits `data-item-id` for the shared item-to-batch JavaScript filter. Warehouse and facility forms must still validate item/batch membership server-side. Stock writers remain owned by their workflows.

- CSV upload sampling uses an incremental UTF-8 decoder so a sample ending inside a multibyte character is valid. Owning import parsers must still decode/validate the full file and reject null bytes anywhere.
- `stock_csv_import.py` owns shared warehouse CSV staging, role checks and confirmation. `StockImportBatch` rows expire for confirmation after 15 minutes. Confirmed batches retain provenance and clear the uploaded rows. Receiving POSTs use `RECEIVING_MUTATION_RATE_LIMIT`, and distribution import POSTs use `DISTRIBUTION_IMPORT_RATE_LIMIT`.
- Acting Kepala authority applies to the Distribution CSV flow. At confirmation, resolve the delegation under lock before locking the preview batch and record one `AuthorityExercise` per posted distribution in the same transaction.
- Warehouse CSV downloads, column guides and upload aliases share `CSV_COLUMN_NAMES`. Staged rows use canonical keys to preserve compatibility with earlier previews and English-header uploads.

- Keep `AUTH_USER_MODEL` explicit and `SECRET_KEY` environment-driven.
- Keep `DJANGO_DEBUG=False` production guidance, WhiteNoise middleware, and `STORAGES["staticfiles"]` documentation aligned with settings.
- Keep import documentation aligned with django-import-export dry-run/confirm semantics.
- Keep axes backend/middleware, trusted-proxy behavior, rate-limit behavior, and centralized `429` documentation synchronized with implementation.
