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
- Apply `apps.core.date_ranges` to timestamp fields using Django's current time zone. The upper bound uses the next local midnight, with an inclusive last microsecond on `9999-12-31`. Rincian and Rekap filter ledger movements before grouping. Keep earlier movements for opening stock and include later-posted linked opening imports whose effective date falls on or before the report end. Verify access paths with PostgreSQL `EXPLAIN`.
- `InventoryReportFilterForm` and Puskesmas Riwayat Penerimaan reject an end date on or after the start date plus 24 calendar months. The Distribution variants of Pengeluaran use the same filter form. Rincian Persediaan reads a requested page and its total in one `COUNT(*) OVER ()` query. An out-of-range request may read the last page and total with one additional query in reverse order.
- Rincian Excel exports (`export_rincian_excel`, `export_rincian_analysis_excel`) use openpyxl `write_only` workbooks fed by `queryset.iterator()`. Preserve styles, widths, merged ranges, and formula escaping.
- Report requests with a nonempty `format` use `report_export_ratelimit` and share the per-user `REPORT_EXPORT_RATE_LIMIT` quota with the covered Puskesmas and dedicated item/stock exports. Apply the quota after authorization on the warehouse report views. The combined Pengeluaran report and all four Distribution variants invoke the decorator on their common renderer.
- Keep report links, route names, and documented report variants synchronized with actual URLconfs.
- `/reports/riwayat-penomoran/` reads 50 numbering issues per HTML page and resolves workflow targets for the visible rows. Page links preserve the document type and year, use an elided page range, and accept a bare `page` parameter with the default filters. `Cetak` opens a full report in a new tab with the applied filters. Excel processes all matches for the submitted filters and renders the empty report when no issues match.
