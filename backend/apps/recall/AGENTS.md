# recall AGENTS.md

App-specific guidance for the supplier-return workflow.

## Workflow And Stock

- `StockByItemSelect` remains a compatibility import alias for `core.form_fields.ItemBatchSelect`; the shared widget emits item IDs for batch filtering. Recall availability, validation and stock checkpoints remain workflow-owned.

- Recall availability checks use `Stock.available_quantity`, not physical quantity alone.
- Batch selection follows FEFO and puts `expiry_date=NULL` last.
- Stock mutation occurs only at the documented recall workflow checkpoint and appends ledger rows on the exact source-document layer.
- Verification locks every affected stock row in one `select_for_update().filter(pk__in=...).order_by("pk")` query before posting, so lock order matches the other stock workflows.
- `RecallItem.quantity` must be finite, positive and fit `DecimalField(12, 2)`. Forms and Django Admin inlines validate these rules, and migration `0005` adds the `chk_recall_item_quantity_gt_0` database constraint. Migration `0004` stops and reports any nonpositive quantities by document, line and status. Correct Draft quantities through the edit workflow and route other statuses to the workflow owner before retrying the migration.

## Approval Gates

- Completion and verification use their approval and delegation rules in the view. Stepping a `COMPLETED` recall back to `VERIFIED` uses the same rule in the detail page and POST. The actor needs the `recall.change_recall` Django permission or its module-scope fallback, plus Recall `APPROVE` scope or active Recall approval delegation. Superusers pass both gates. Stepping `SUBMITTED` back to `DRAFT` uses the ordinary `recall.change_recall` gate. `VERIFIED` recalls cannot be stepped back because stock is already posted.

## Concurrency, Numbering, And Admin

- Edit POSTs lock and reload the parent before binding forms, then re-check live status inside the same transaction so stale drafts cannot overwrite a number, status, or business date issued concurrently.
- Drafts have no official number. Issuance uses the central numbering service and the workflow business date atomically.
- Legacy numbered step-back Draft rows retain their consumed number, issue row, and sequence position; only genuinely unnumbered drafts remain outside the issue ledger.
- Django Admin must not hard-delete Recall parents. Lifecycle transitions and deletion/voiding use workflow services so audit and issued-number reservations survive.
