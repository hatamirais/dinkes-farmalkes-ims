# items AGENTS.md

App-specific guidance for the item catalog and shared item lookup mutations.

## Purpose

`items` owns item codes, barcodes, flags, therapeutic classes, expiry requirements, filtering, and XLSX export.

XLSX export accepts GET and shares the per-user `REPORT_EXPORT_RATE_LIMIT` quota with covered report and stock downloads.

## Catalog Invariants

- `Item.requires_expiry_date` controls whether receiving and opening-balance imports may accept a blank expiry date.
- Item identifiers and other comparable strings must be stripped, NFC-normalized, length-checked, and rejected when they contain null bytes.
- Numeric catalog inputs reject `NaN` and `Infinity`.
- The Admin CSV import of `minimum_stock` (`MinimumStockWidget`) rejects `NaN`/`Infinity`, negative values and more than two decimal places. It accepts decimal commas and grouped Indonesian export values such as `1.000,50`. A blank cell keeps the model default.
- `Item.generate_kode_barang()` returns the next `ITM-YYYY-NNNNN` using the numeric maximum of the year's generated codes (codes outside that pattern are ignored). Saving an item without a code serializes generation with a PostgreSQL transaction advisory lock and retries when the generated code was taken meanwhile; other integrity errors are not retried.
- Foreign-key and choice values must be validated against the allowed queryset/choices rather than trusting client IDs.

## Mutation Throttling

- `@item_mutation_ratelimit` covers item catalog lookup POST mutations and the receiving/procurement quick-create lookup POST mutations.
- Keep quick-create validation consistent with the canonical item/catalog forms and models.
