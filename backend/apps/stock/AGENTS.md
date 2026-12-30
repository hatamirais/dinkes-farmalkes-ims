# stock AGENTS.md

App-specific guidance for stock balances and ledger behavior.

## Purpose

`stock` owns stock entries, immutable transactions, stock card, location-based stock search, stock transfer, admin-only opening balance (`Saldo Awal`) CSV import, and a read-only `Stok Puskesmas` snapshot page for Instalasi Farmasi-side planning/audit visibility.

## Stock Quantities

- The stock list and summaries distinguish `stok fisik`, `reserved`, and `stok tersedia`.
- `stok tersedia` is `quantity - reserved`.
- Availability checks across distribution, recall, expired, transfer, and several selectors use `Stock.available_quantity`.
- Batch selectors should order dated stock by FEFO and place `expiry_date=NULL` rows last as non-expiring stock.
- Database check constraints keep `quantity >= 0`, `reserved >= 0` and `reserved <= quantity` on `Stock`. Workflows that reduce `quantity` must check `available_quantity` first, and changes to `quantity` and `reserved` that belong together must be saved in one statement.
- Before adding the upper bound, migration `0016` stops if an over-reserved stock layer has a positive distribution line reservation, including an allocation child. Reconcile the reported distribution lines through the owning workflow before retrying. The migration clamps over-reserved layers without recorded commitments to their physical quantity.
- Every `select_for_update()` over `Stock` rows that can touch more than one row must add `.order_by("pk")` (or lock all rows in one `pk__in` query ordered by `pk`) so concurrent workflows acquire row locks in the same order and cannot deadlock. Stock transfer completion pre-locks its source rows this way before posting.
- Stock rows are source-document layers. The unique stock tuple is `item + location + batch_lot + sumber_dana + source_document_number`.
- Do not merge same-batch rows from different source documents by averaging prices; accounting values stay tied to the posted source layer.

## Stock List CSV Export

- GET and HEAD share the per-user `REPORT_EXPORT_RATE_LIMIT` quota with the other covered exports.
- `Unduh CSV` calls `/stock/export/csv/` with the applied stock list filters. The download includes all matching positive-quantity source layers in table order across all pages. It uses the same `stock.view_stock` Django permission or stock module scope of at least `VIEW` as the list.
- The comma-delimited UTF-8 CSV has a BOM and includes the source document number, expiry status, and exact physical, reserved, and available quantities. Expiry dates use `YYYY-MM-DD`, with an empty date for stock without expiry. Text cells use the shared spreadsheet formula sanitizer. An empty result downloads the header row.

## Ledger Rules

- `stock.Transaction` is the authoritative append-only stock movement ledger.
- `stock.Transaction.source_document_number` identifies the source stock layer moved by the transaction and must be set by every stock-changing workflow.
- Never mutate historical `Transaction` rows. `Transaction.save()` forces an insert and raises `ImmutableLedgerError` on loaded rows. Instance deletion and queryset updates, deletes and bulk conflict updates also raise. Django Admin disables add, change and delete for `Transaction`. Workflows append rows with `create()` or plain `bulk_create()` and correct posted movements with new reversing rows. Historical data migrations use migration-state models. Tests that must rewrite history on purpose use `apps.core.tests.ledger.unguarded_ledger()`.
- Do not replace stock movement reporting with auditlog entries.
- The ledger list at `/stock/transactions/` searches item codes and names through an `Item` subquery and searches batch and notes on the ledger. Pages preserve the search and transaction type and sort by descending timestamp, then descending ID for ties.
- Stock transfer completion writes paired `OUT` and `IN` transactions.
- Stock Transfer drafts have no official number; completion issues the central `STOCK_TRANSFER` rule atomically using `transfer_date` before writing the paired ledger rows.
- Django Admin keeps Stock Transfer lifecycle/completion fields read-only, locks transfer lines after Draft, and disables global bulk actions; completion must use the workflow so numbering and paired `OUT` / `IN` ledger writes remain atomic.
- Source-layer migrations must keep paired transfer `OUT` and `IN` movements on the same source document layer.
- Source-layer migrations must disambiguate historical receiving/opening-balance document-number collisions.

## Stock Transfer Creation Table

- Transfer quantities must be finite, positive and fit `DecimalField(12, 2)`; values with more than two decimal places (for example `0.001`, which would round to `0.00`) are rejected on create and in `StockTransferItem.clean()` (Django Admin inline).

- The location stock-search endpoint filters available source-layer rows and paginates the full filtered queryset with Django `Paginator`; allowed page sizes are 25, 50, 100, and 200, defaulting to 200. Stock-field sorts run before pagination, with expiry dates null-last. Unsaved transfer-quantity sorting is limited to the visible page.
- The create page retains selected stock IDs and entered quantities across page, page-size, search, and sort changes. A selected source layer that becomes unavailable remains visible as a removable validation error even when the stock-search endpoint excludes it. Its POST still sends paired `stock_id` and `quantity` values through the existing draft validation and does not move stock or issue a document number.

## Opening Balance Import

- Initial stock bootstrap must use the Stock Admin opening-balance import at `/admin/stock/stock/opening-balance/import-csv/`.
- Do not use `receiving.csv` or direct `stock.csv` import for initial stock bootstrap.
- Generic Stock admin import plus direct Stock add/change/delete mutations are disabled so stock cannot be written without ledger transactions.
- Opening-balance import is restricted to superuser / role `ADMIN`.
- Opening-balance import uses one consistent non-future `effective_date` per `document_number` for report classification.
- Opening-balance CSV imports accept comma or semicolon delimiters.
- Decimal-comma unit prices such as `8893,31985` are normalized internally, and `unit_price` preserves up to 15 decimal places and 13 whole digits through preview, stock, and the ledger.
- It rejects populated `receiving_type` / `supplier_code`.
- It validates decimal precision before preview/confirm.
- It rejects negative unit prices.
- It generates blank batches with document identity.
- It rejects conflicts inside the same source document layer when `expiry_date` or `unit_price` differs.
- It rejects duplicate stock-layer rows inside the same CSV; combine `quantity` into one row or use a different `batch_lot` / `document_number`.
- Reimporting an already posted opening-balance `document_number` is allowed for partial completion: exact existing stock-layer totals are skipped, higher totals for an existing layer post only the quantity delta, and new rows under that document are posted to the existing import header. Reimport rows must provide `batch_lot` explicitly because generated blank-batch names include the CSV row number.
- Confirmed imports create `OpeningBalanceImport` and `OpeningBalanceImportItem`, update stock with `source_document_number=document_number` and `receiving_ref=NULL`, and write `Transaction(IN, reference_type=INITIAL_IMPORT)`. Migrated historical receiving/opening-balance document-number collisions continue on their existing disambiguated `OBI-...` opening-balance source layer during reimport.
- Rekap/yearly reports classify opening-balance rows as `saldo_awal` when effective on/before the report start, or as in-period received stock when effective after the start and within the selected period.
- Later years carry forward from the ledger and do not require re-import.
- `import_previews.py` stages validated previews in private, randomly named files under `PRIVATE_MEDIA_ROOT/import_previews/opening_balance/`. The session holds `{token: {created_at, user_id, filename, sha256}}`. Confirm and the `action=cancel` POST both require the uploading user and a token in the current session. Tokens use 32 URL-safe characters and resolve to a direct child of the preview directory. Confirm verifies the SHA-256 digest before parsing. Each session can hold 5 previews for up to 30 minutes. Successful confirm, cancel and expiry discard the preview. A failed confirm keeps the preview for retry.
- For internal confirmation failures, log the user ID and exception type, plus the SQLSTATE when available. Exception messages and tracebacks can contain CSV values.
- Schedule `python manage.py cleanup_import_previews` every 15 minutes (`--max-age-minutes`, default 30) to remove files whose session was lost. See `docs/developer_guide.md`.
- Confirm failures: expected validation errors (`ValueError`, `csv.Error`, `UnicodeDecodeError`) are shown to the admin; database and unexpected errors show the generic internal-error message and are logged with `logger.exception` (user id only, never row data).
- `_parse_opening_balance_csv` loads items, funding sources, locations, existing opening headers, stock layers and posted import layers with a fixed number of queries per import (see `_prefetch_opening_balance_parse_lookups`); keep new per-row lookups out of its loop. The confirm posting loop still locks and writes per row on purpose.

## Puskesmas Stock Snapshot

- The read-only `Stok Puskesmas` snapshot page is for Instalasi Farmasi-side planning/audit visibility.
- It derives current per-Puskesmas stock from the latest usable LPLPO closing stock plus later confirmed receipt confirmations minus later detailed consumption in the same year.

## Expiry Handling

- Opening-balance imports enforce `Item.requires_expiry_date`.
- Blank `expiry_date` is allowed only for catalog items marked as non-expiring.
- Legacy no-expiry sentinel backfills normalize copied outbound history fields (`DistributionItem.issued_expiry_date` and downstream Puskesmas receipt-confirmation `expiry_date`) to `NULL` so historical UI/reporting renders `Tanpa kedaluwarsa` consistently.

## Print presentation

Standalone print templates use the generated Tailwind stylesheet and scoped document rules in `static_src/css/print.css`. Preserve every data expression, source-layer identifier, quantity/price formatter, status/facility gate and signature branch. Print styles use named A4 pages and hide action toolbars; printing never mutates stock or changes workflow status.

The opening-balance import guide, validation and preview use scoped `admin/css/ims-import.css` with Django theme variables. Native Admin controls, preview tokens, CSRF and the explicit confirmation checkpoint are unchanged; do not load application Tailwind preflight into Admin.
