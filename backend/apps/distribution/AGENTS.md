# distribution AGENTS.md

App-specific guidance for outbound distribution workflows.

## Purpose

`distribution` owns outbound distribution workflow, step-back/reset actions before distribution, issued batch/value snapshots on `DistributionItem`, row-level `reserved_quantity` bookkeeping for outbound commitments, object-level preparer assignment for regular/special-request preparation, special-request numbering, generated LPLPO distributions, allocation-generated child distributions, and distribution-owned report variants.

## Quantity Integrity

- Database check constraints keep `quantity_requested >= 0`, `quantity_approved` NULL or `>= 0`, and `reserved_quantity >= 0`. Zero is allowed because LPLPO-derived lines may carry a zero requested quantity; the forms still require positive values for editable lines. `DistributionItem.clean()` applies the same finite/non-negative/two-decimal rules so Django Admin inlines match the forms. Migration `0017` audits negative values before the constraints in `0018`: negative `reserved_quantity` is clamped to zero, Draft requested/approved values are reset to `0` / NULL with a note, and non-Draft rows stop the migration for manual review.

## Core Workflow

- Regular and special-request distributions use `DRAFT/REJECTED -> PREPARED -> SUBMITTED -> VERIFIED -> DISTRIBUTED`.
- Verification/rejection at `SUBMITTED` is restricted to superusers or role `ADMIN` / `KEPALA` with distribution module scope `APPROVE`; elevated scope alone does not authorize another role. A current Distribution-specific Acting Kepala delegation is the only exception and its use must be recorded atomically in `AuthorityExercise`.
- Assigned `DistributionStaffAssignment` users control draft/rejected preparation, submission, and final fulfillment.
- When no preparers are assigned, approve-scope users remain the fallback managers.
- Final distribution for standalone documents follows the same assignee/fallback authorization rule as preparation.
- Reset-to-draft, step-back, delete, final fulfillment, and generated-LPLPO return-to-Puskesmas follow the same object-level assignee/fallback rule as edit, prepare, and submit.

## Reservation And Stock Deduction

- `/distribution/import/` posts already documented standalone Permintaan Khusus and manual LPLPO deliveries. Riwayat Pengeluaran and Permintaan Khusus both expose this importer to active superusers, active `KEPALA` with distribution scope `APPROVE` or higher, and eligible users with an active Distribution-specific Acting Kepala delegation. Confirmation rechecks delegated authority under lock and records one `AuthorityExercise` with action `import_csv` per imported document in the same transaction. It issues numbers from the original request dates, locks exact stock layers, validates total CSV demand against available quantities, and records fulfillment and ledger entries. Imported delivery dates and paper references remain on the documents. The import records actor/time in its own batch and does not infer historical signatories.
- Distribution CSV templates use item, batch, funding source, and IMS source-document number to resolve a single stock layer across locations. Preview displays the resolved location and confirmation must revalidate the same stock row. Ambiguous matches fail even if one location has zero stock. Legacy files can still supply a verified location explicitly.

- Verification reserves the selected batch quantities on `Stock`.
- Verification and rejection lock and re-check the distribution status so repeated or stale approval actions cannot apply twice.
- Reset, step-back, delete, and reversal release reservations for standalone distributions.
- Final distribution consumes both `quantity` and `reserved` together in one transaction-safe workflow step.
- Verification reserves the selected stock batch per `DistributionItem`.
- Step-back from `VERIFIED` and generated-LPLPO reversal release reservations for standalone distributions.
- Final distribution clears the reservation while deducting physical stock. Its issued-price snapshot and OUT ledger movement retain the source layer’s full unit-price precision.

## LPLPO Distributions

- `Distribution(distribution_type=LPLPO)` is normally system-generated from PIC review submission in `lplpo_review`.
- A separate `manual_lplpo_create` route exists as a permanent operational fallback for mid-year rollout/catch-up work when Puskesmas LPLPO documents have not been backfilled.
- Do not expose `LPLPO` as a manual distribution type in the generic distribution create/edit flow.
- LPLPO-generated draft distributions lock item identity plus requested/approved quantities during edit; the edit step is only for batch selection, notes, and staffing.
- LPLPO-generated draft distributions preserve `quantity_requested=permintaan_jumlah` and `quantity_approved=pemberian_jumlah`.
- Manually created LPLPO distributions do not have an `lplpo_source` document and remain editable like normal draft distributions while still using the LPLPO numbering/report bucket.
- Generated LPLPO distributions provide a dedicated reversal action that cancels the generated distribution and returns the parent LPLPO to `REJECTED_PUSKESMAS` with a required reason while the document is still pending distribution.
- That reversal action follows the same distribution assignee/fallback authorization rule and requires LPLPO module scope `OPERATE`.

## Allocation Distributions

Allocation approval snapshots all parent assigned staff into each generated child DistributionStaffAssignment. Child detail and SBBK list every assigned name, including each name under Yang Menyerahkan, ordered by full name then username. Historical children with no assignments display the current parent staff without backfilling historical rows; existing child assignments always take precedence. Step-back deletes child assignments with the children; re-approval snapshots the then-current parent staff. Workflow actors and delegated signers remain separate from assigned staff.

- Allocation approval generates `Distribution(distribution_type=SPECIAL_REQUEST, allocation_id=<parent>)`.
- Allocation children share the normal Permintaan Khusus number rule and sequence. Use `allocation_id`, never a distinct distribution type, to distinguish their origin.
- Allocation-generated child distributions remain parent-managed by the Allocation module and do not use generic distribution reset/step-back actions.
- Standalone Permintaan Khusus operational lists and notifications exclude Allocation children with `allocation__isnull=True`; Permintaan Khusus and Allocation reports keep them included.
- Distribution detail may remain readable through Distribution access, but parent links and prepare/deliver controls render only when the user also has the matching Allocation permission.
- Allocation-generated child distributions start in `VERIFIED` with selected stock already reserved.
- Quantities are locked and cannot be edited.
- Stock deduction is deferred to per-distribution delivery confirmation.
- Allocation-generated child distributions must be reverted from the parent Allocation workflow instead of generic distribution endpoints.

## Routes And Numbering

- User-facing manual create paths are `special_request_create` for permintaan khusus and `manual_lplpo_create` for manual LPLPO rollout/catch-up distributions.
- Keep the generic `distribution_create` route reserved for internal or compatibility flows tied to broader distribution orchestration.
- Distribution drafts have no official number and forms do not accept manual overrides.
- Draft-facing messages and links use `Distribution.display_identifier` (`Draft #<pk>` until issuance) instead of rendering a blank/`None` document number.
- Submission issues the LPLPO or Permintaan Khusus rule atomically using `request_date`; Allocation children are issued during parent approval from the same Permintaan Khusus rule.
- Edit POSTs lock and reload the parent before binding forms, then recheck the live status, Allocation restriction, and object-level preparation authorization in the same transaction so stale Draft edits cannot overwrite a concurrent submission.
- Once issued, `request_date` remains locked through rejection/reset/step-back states so the workflow cannot diverge from its numbering-ledger business date.
- Rule template/reset/padding are configured centrally on `/settings/numbering/`; counters remain internal and issued values are never reused.
- Retired `BORROW_RS` and `SWAP_RS` rows remain historical-only and outside active rule/ledger backfills, but every nonblank number on those rows is a global reservation that preview and issuance must skip.
- Django Admin keeps lifecycle fields read-only, locks Distribution headers/items after Draft, and disables deletion; workflow transitions and deletion must use the application services.
- Numbering migration must preserve nonblank numbers on legacy `DRAFT` / `PREPARED` rows because submitted documents can be stepped back without voiding their issued number; genuinely unnumbered drafts remain unissued.

## Reports

- The combined outbound report remains on `/reports/pengeluaran/`.
- Distribution owns dedicated route-based report variants at `/distribution/report/`, `/distribution/report/special-requests/`, `/distribution/report/allocation/`, and `/distribution/report/lplpo/`.
- All Pengeluaran variants share the 24-month filter and the per-user export quota through the common report renderer. Keep route permissions and module scope checks ahead of the renderer.
- The Special Request report includes standalone and Allocation-generated children; the allocation route additionally filters `allocation_id IS NOT NULL`.
- Riwayat Pengeluaran sorts by creation time, newest first. It shows the original SBBK reference and filters on actual delivery dates. The Permintaan Khusus queue prioritizes records that have yet to reach `DISTRIBUTED`. Pengeluaran HTML and Excel use the actual delivery date for imported rows and the request date for other rows. The ledger keeps the confirmation timestamp for stock cards and Rekap.
