# reports AGENTS.md

App-specific guidance for report authorization and stock/accounting semantics.

## Authorization

- Puskesmas report routes require dedicated `puskesmas_reports` module scope VIEW or higher; generic Reports permissions do not grant access. See `puskesmas/AGENTS.md` for facility isolation and explicit eligible-staff selection/aggregation permissions. Superusers retain full scope.
- Global report views (`reports:*` and the `distribution:distribution_report*` variants) require both layers: Django permission `reports.view_reports` (or its module-scope fallback) and `reports` module scope `VIEW` or higher. Default scopes: `ADMIN` MANAGE; `KEPALA`, `ADMIN_UMUM`, `GUDANG`, `AUDITOR` VIEW; `PUSKESMAS` NONE, so operators use only the dedicated Puskesmas reports. An explicit NONE scope denies even with the Django permission. Superusers pass.
- Report permission never grants access to another facility's underlying operational objects.

## Stock Reporting

- Stock movement reports derive from the append-only `stock.Transaction` ledger, not django-auditlog.
- Detailed reports and stock cards preserve `source_document_number` and location where rows are location-specific.
- Do not average unit prices across source-document layers. Source-price Excel cells preserve up to 15 decimal places as text, and source-price amounts multiplied by stock quantities preserve up to 17.
- Puskesmas inventory/report views share the owning app's `stock_reports` snapshot: original-layer journal within verified opening coverage, labelled historical LPLPO/receipt/consumption fallback outside coverage, and excluded facilities without either source. Sources are selected per facility and never counted twice.
- Report HTML shows monetary amounts with two Indonesian decimal digits. Keep underlying Decimal calculations and Excel export precision intact; quantity formatting is separate.
- Ledger date filters use half-open aware ranges (`created_at >= local midnight of start`, `< local midnight after end`, via `apps.core.date_ranges`) in `settings.TIME_ZONE`; never reintroduce `created_at__date` on `Transaction` or other timestamped report sources, because it prevents index use.
- Report date ranges are capped at `MAX_REPORT_RANGE_MONTHS` (24) in `InventoryReportFilterForm` and the Puskesmas Riwayat Penerimaan form (`range_exceeds_months`); longer ranges show a form validation error and generate no HTML rows or Excel file. Rincian Persediaan runs its whole-ledger aggregate once per page view: `rincian_page_source` reads the total and the requested page in one `COUNT(*) OVER ()` query, with a count/slice fallback only for empty or out-of-range pages.
- Rincian Excel exports (`export_rincian_excel`, `export_rincian_analysis_excel`) use openpyxl `write_only` workbooks fed by `queryset.iterator()`; styles, widths, merged ranges and formula escaping must stay identical to the normal-mode layout. The other exports still build normal workbooks from lists that the 24-month cap bounds.
- Any report view that switches rendering with `?format=` (Excel, print) is throttled per user by `report_export_ratelimit` (`REPORT_EXPORT_RATE_LIMIT`, default `20/m`, shared with the dedicated item/stock export endpoints); plain HTML screens are not counted. Keep the decorator below the authorization decorators.
- Numbering history (`/reports/riwayat-penomoran/`) paginates the HTML view in SQL at 50 rows per page (`NUMBERING_HISTORY_PAGE_SIZE`) with the existing ordering, resolving workflow targets per content type for the visible page only. Pagination links use `{% querystring %}` so the rule/year filters survive, and a bare `?page=N` keeps the default filters. `format=excel` and `format=print` (the `Cetak` button, which opens an unpaginated view in a new tab) always include every filtered row.
- Keep report links, route names, and documented report variants synchronized with actual URLconfs.
