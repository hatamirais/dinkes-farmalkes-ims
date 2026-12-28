# expired AGENTS.md

App-specific guidance for expired-stock and disposal workflows.

## Approval And Stock

- Monitoring reuses `core.expiry_monitoring` and the shared expiry status partial, retaining the 90-day horizon, warehouse reservation/pending-document calculation and workflow permissions. The critical filter includes ED day through 30 days ahead; only dates before today display as expired. These labels never post stock.
- Item/batch forms use `core.form_fields.ItemBatchSelect` (imported as `StockByItemSelect`) and the shared JavaScript filter. Puskesmas reuse is presentation only; warehouse verification, approval and ledger services remain separate.

- Verification is restricted to superusers or role `ADMIN` / `KEPALA` with expired module scope `APPROVE`. Elevated scope alone does not authorize another role; an active Expired-specific Acting Kepala delegation is the only documented exception.
- Delegated approval is re-resolved and locked in the workflow transaction and recorded atomically in `AuthorityExercise`.
- Verification locks the affected stock rows with `.order_by("pk")` so lock order matches the other stock workflows.
- `ExpiredItem.quantity` must be finite, positive and fit `DecimalField(12, 2)`. Forms and Django Admin inlines validate these rules, and migration `0006` adds the `chk_expired_item_quantity_gt_0` database constraint. Migration `0005` stops and reports any nonpositive quantities by document, line and status. Correct Draft quantities through the edit workflow and route other statuses to the workflow owner before retrying the migration.
- Availability checks use `Stock.available_quantity`. Stock-changing checkpoints append ledger rows against the exact source-document layer.

## Step-back Gate

- Stepping a `DISPOSED` document back to `VERIFIED` uses the same rule in the detail page and POST. The actor needs the `expired.change_expired` Django permission or its module-scope fallback, plus Expired `APPROVE` scope or active Expired approval delegation. Superusers pass both gates. Disposal needs `OPERATE` with role `ADMIN` / `KEPALA` / `GUDANG`. Stepping `SUBMITTED` back to `DRAFT` uses the ordinary `expired.change_expired` gate. `VERIFIED` documents cannot be stepped back because stock is already posted.

## Concurrency, Numbering, And Admin

- Edit POSTs lock and reload the parent before binding forms, then re-check live status inside the same transaction so stale drafts cannot overwrite a number, status, or business date issued concurrently.
- Drafts have no official number. Issuance uses the central numbering service and workflow business date atomically.
- Legacy numbered step-back Draft/Prepared rows retain their number, issue row, and sequence position.
- Django Admin must not hard-delete Expired parents. Lifecycle transitions and deletion/voiding use workflow services.

## Print presentation

Standalone print templates use the generated Tailwind stylesheet and scoped document rules in `static_src/css/print.css`. Preserve every data expression, source-layer identifier, quantity/price formatter, status/facility gate and signature branch. Print styles use named A4 pages and hide action toolbars; printing never mutates stock or changes workflow status.
