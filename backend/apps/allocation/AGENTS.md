# allocation AGENTS.md

App-specific guidance for pre-distribution allocation planning.

## Purpose

`allocation` owns pre-distribution planning and orchestration.

## Workflow

- The lifecycle is `DRAFT -> SUBMITTED -> APPROVED`.
- Allocation creation, draft editing, and submission require a nonblank title. The list displays and searches titles. Legacy untitled records display a dash in the list.
- The create wizard initially selects the logged-in creator as Petugas. The creator can be unchecked. Saving and validation errors use the submitted selection, and an edit starts with the draft's saved assignments.
- Approval auto-generates one `Distribution` per facility.
- Approval immediately reserves the approved batch quantities for each generated child distribution.
- Approved allocations may be stepped back to `SUBMITTED` by approvers.
- Rejecting a `SUBMITTED` allocation returns it to `DRAFT` and stores `rejection_reason`; the `REJECTED` status value is defined on the model but no code path currently sets it (views still accept it as resettable/deletable for legacy rows).
- Approval re-validates stock first (`_validate_stock_at_approval`). On shortage it raises `AllocationWorkflowError` before any write, so the allocation stays `SUBMITTED`; the message tells the approver to reject the allocation to adjust quantities.
- Stepping an allocation back releases generated child distribution reservations.
- Stepping back also deletes the auto-generated child distributions so approval can be re-run cleanly.

## Generated Distributions

Allocation approval snapshots all parent assigned staff into each generated child DistributionStaffAssignment. Child detail and SBBK list every assigned name, including each name under Yang Menyerahkan, ordered by full name then username. Historical children with no assignments display the current parent staff without backfilling historical rows; existing child assignments always take precedence. Step-back deletes child assignments with the children; re-approval snapshots the then-current parent staff. Workflow actors and delegated signers remain separate from assigned staff.

- `Distribution(distribution_type=SPECIAL_REQUEST, allocation_id=<parent>)` is system-generated from allocation approval.
- Children use the same `DISTRIBUTION_SPECIAL_REQUEST` numbering rule and continuing sequence as standalone Permintaan Khusus; `allocation_id` is the only origin discriminator.
- Children are included in both the general Permintaan Khusus report and the allocation-origin report.
- Generated child distributions start in `VERIFIED` status with selected stock already reserved.
- When allocation approval uses delegated authority, generated children render the delegated signer from the parent Allocation `approve` exercise. Do not create child `verify` exercises: approval is one parent action and child exercises would prevent the documented step-back deletion.
- Generated child distribution quantities are locked and cannot be edited.
- Delivery locks the child stock rows in one query ordered by `pk` (same lock order as the other stock workflows).
- Allocation-generated child distributions remain parent-managed by the Allocation module.
- Successful preparation and delivery redirects return to the acted-on card in parent Allocation detail using a fragment derived from the generated child's ID; the card's scroll margin is a deliberate custom CSS exception.
- Revert generated child distributions from the parent Allocation workflow, not generic distribution reset/step-back endpoints.
- Stepping back voids every issued child number before deleting the child rows; sequence values are not reused.

## Numbering

- Allocation drafts have no official number. The `ALLOCATION` rule is issued atomically on submit using `allocation_date`.
- Submission locks and rechecks the parent is still `DRAFT` before issuance so repeated requests cannot overwrite the original `submitted_by` / `submitted_at` metadata.
- Legacy Allocation numbers predate centralized issuance and may have survived rejection/reset/resubmission while `submitted_by` / `submitted_at` changed. Their migrated issue actor/time must remain unknown unless an immutable original checkpoint exists; never attribute the retained number to the latest submission.
- Once issued, `allocation_date` remains locked even if the Allocation returns to Draft; changing it would invalidate the number's recorded business-date binding.
- Templates/reset/padding are configured centrally on `/settings/numbering/`; users cannot enter official numbers or edit counters.
- Django Admin keeps lifecycle fields read-only, locks the Allocation plus all related rows after Draft, and disables parent/bulk deletion. Submission, approval, and deletion must use the application workflow services; deletion rechecks Draft/Rejected status after locking the row.

## Stock Behavior

The allocation wizard posts matrix cells as `alloc_<form_row_index>_<facility_id>` on create and edit. The server validates quantities and selected facilities before writing and resolves rows through their saved form instances; deleted rows are excluded.

- Stock deduction is deferred to per-distribution delivery confirmation.
- Allocation approval reserves stock only; it does not consume physical stock.
- Item batch selection can span all available stock sources.
- Allocation no longer stores a header-level funding source.
- The create/edit wizard uses a native popover for the Step 2 batch picker so Bootstrap's responsive table cannot clip batch options. Matrix-specific custom CSS bounds Step 3 and Step 4 scrolling and keeps the header and first item column sticky; retain those exceptions when changing the wizard layout.

## Fulfillment

- Allocation auto-transitions to `PARTIALLY_FULFILLED` when any child distribution is delivered.
- Allocation auto-transitions to `FULFILLED` when all child distributions are delivered.

## Permissions

- Allocation is active and gated by `ModuleAccess` scopes like all other modules.
- The detail page displays approve, reject, and approval step-back controls only when the viewer has Allocation approval authority and the status permits the action.
- Allocation approval, rejection, and step-back accept an active Allocation-specific Acting Kepala delegation as an alternative approval basis. Delegation never bypasses the workflow-status checks, and its use must be recorded atomically in `AuthorityExercise`.
