# lplpo AGENTS.md

App-specific guidance for monthly LPLPO reports and stock requests.

## Purpose

`lplpo` owns monthly reporting and stock requests from Puskesmas.

The create, edit, PIC review, and existing-document XLSX import screens use the Tailwind desktop base and scoped `lplpo-forms.css`; list and detail were migrated earlier. Their bound fields, POST names, status/facility gates, XLSX upload contract, and edit-side `lplpo-edit.js` calculations remain workflow-owned. The two wide item tables scroll inside their cards on narrow screens. Dedicated print pages remain separate.

## Facility Scope And Cross-Facility Access

- Puskesmas-owned stages (`DRAFT`, `REJECTED_PUSKESMAS`, edit, submit, delete, XLSX import/export, and prefill helpers) require a linked `user.facility` for every non-superuser and remain same-facility only.
- Instalasi Farmasi stages are cross-facility only in stage-gated ways.
- `GUDANG` may verify/reject `SUBMITTED` documents and review `PIC_VERIFIED` / `REJECTED_PIC` documents across facilities.
- A facility-linked `GUDANG` user with an active LPLPO delegation additionally sees own-facility legacy `REVIEWED` rows in the normal queue. Delegation must never expose another facility's `REVIEWED` rows; expired or revoked delegation removes this addition.
- `KEPALA` uses cross-facility LPLPO access only for the legacy `REVIEWED/finalize` compatibility path plus read-only historical visibility on `APPROVED` / `CLOSED`.
- Navbar LPLPO activity counts use `lplpo.access.pending_lplpo_queryset`: intersect normal queue and detail boundaries with verification/review or legacy-finalize authority. Non-super-admin counts require `submitted_at`; Kepala receives only actionable legacy `REVIEWED` notifications, and delegated legacy notifications stay within the actor's facility and current delegation/queue access. Read-only history is not pending work.
- "Instalasi Farmasi staff" is defined by role plus module scope, not by a facility link: there is no Instalasi Farmasi `Facility` type (`PUSKESMAS`, `RS`, `CLINIC`, `LABORATORIUM` only), and `GUDANG` / `ADMIN_UMUM` users may keep an optional Puskesmas link for delegation. Verification, review, reject and legacy-finalize checkpoints therefore gate on role (`PUSKESMAS` denied), module scope (`OPERATE` for verify/review, `APPROVE` or delegation for legacy finalize) and the stage-gated facility rules above; a facility link alone neither grants nor removes access.
- Users with role exactly `ADMIN` (not `ADMIN_UMUM`) may reject active no-distribution LPLPO documents back to Puskesmas from later pre-distribution stages such as `PIC_VERIFIED`.

## Workflow

- Active workflow is `DRAFT -> SUBMITTED -> PIC_VERIFIED -> APPROVED -> CLOSED`.
- PIC review records the review audit fields and immediately creates the linked draft `Distribution`; there is no active Kepala approval checkpoint in the normal path.
- Legacy rows may still exist in `REVIEWED` or `REJECTED_PIC`; compatibility finalize/reject actions remain only for those older documents.
- Successful rejection redirects to detail only when the actor can still read the resulting status; otherwise it returns to the normal LPLPO queue with the success message. Do not widen rejected-stage facility access to make the redirect work.
- Approved LPLPO documents that already spawned a draft distribution can be explicitly returned to `REJECTED_PUSKESMAS` only by cancelling that generated distribution before any stock distribution completes.
- `Distribution(distribution_type=LPLPO)` is normally system-generated from PIC review submission in `lplpo_review`.
- The legacy `lplpo_finalize` route remains only to finish older `REVIEWED` rows and should not be treated as the primary workflow path.
- An active LPLPO-specific Acting Kepala delegation applies only to the legacy `REVIEWED` finalize/reject compatibility checkpoint. It does not create a new approval stage, bypass facility/stage visibility, or alter the normal PIC-driven path; same-facility access is rechecked between the locked actor and locked LPLPO before mutation, and delegated use must be recorded atomically in `AuthorityExercise`.
- Legacy reject and finalize transactions acquire locks in one order: the applicable delegation first, then the LPLPO row.

## Document Numbers

- `LPLPO-YYYYMM-NNNNN` numbers are allocated per period across all facilities in `LPLPO.save()`. A collision on `document_number` is retried (bounded by `DOCUMENT_NUMBER_MAX_ATTEMPTS`) inside a savepoint with a freshly generated number; any other `IntegrityError`, such as the facility/period constraint, is re-raised unchanged. Explicit numbers are never regenerated.

## Creation And Carry-Forward

- The manual and weighted-price rules below describe legacy, unbound documents. Inventory-bound documents use the Feature 2 contract below instead.

- LPLPO creation for each Puskesmas facility is locked to the active server-calendar year.
- Creation must be contiguous from January; users cannot skip months.
- The next create action must always target the earliest missing month in that same year.
- The first active-year January LPLPO is the yearly bootstrap baseline.
- Create/edit pages must explain that January `stock_awal` is entered manually from opening stock records.
- February onward carries forward from the previous month's `stock_keseluruhan`, including negative balances when the prior period closed below zero.
- LPLPO creation auto-fills `stock_awal` from the immediately previous month's LPLPO for the same facility when one exists and is not `REJECTED_PUSKESMAS` or `REJECTED_PIC`; carry-over no longer waits for the prior document to reach `CLOSED`.

## Receiving And Price Autofill

- Create/edit/XLSX-import/submit serialize on the facility mutex shared with Puskesmas receipt checkpoints. This closes the receipt-versus-submission race; monthly quantities, weighted prices and January opening rules remain unchanged.
- LPLPO module scope `OPERATE` or higher plus role `GUDANG` authorizes only the new Puskesmas initial-opening verification checkpoint across active facilities. It does not widen ordinary Puskesmas draft access. See `puskesmas/AGENTS.md`.

- January `stock_awal` stays manual.
- January `penerimaan` may be auto-suggested from same-facility/month confirmed `PuskesmasReceiptConfirmationItem` totals and remains editable by the operator.
- February onward, `penerimaan` autofill is sourced from same-facility/month confirmed receipt-confirmation rows.
- January `harga_satuan` follows the same rule as `penerimaan`: when confirmed January receipt rows exist, the form may auto-suggest a same-month weighted-average confirmed receipt price per item as the yearly asset-valuation baseline, while still allowing operator edits.
- February onward uses same-facility/month confirmed receipt `unit_price` values and falls back to the previous month's LPLPO unit price when no new confirmed receipt exists for the period.

## Item Calculations And Editing

- LPLPO no longer tracks `pembelian_puskesmas`.
- Computed `persediaan` is `stock_awal + penerimaan`, so negative ending stock acts as the safeguard for underreported balances.
- LPLPO edit no longer accepts manual `pemakaian` overrides; operators must update the matching `puskesmas` detailed-consumption document instead.
- `pemakaian` is server-authoritative from detailed consumption.

## Offline XLSX Round Trip

- Draft and rejected LPLPO documents support offline XLSX round trip: export the current workbook from detail/edit, fill editable columns offline, then import into the same `DRAFT` / `REJECTED_PUSKESMAS` document.
- Offline XLSX import is available only after a monthly LPLPO document has been created through the standard site flow.
- Import updates only the existing document's editable Puskesmas fields: `stock_awal`, `penerimaan`, `harga_satuan`, `stock_gudang_puskesmas`, `waktu_kosong`, `permintaan_jumlah`, and `permintaan_alasan`.
- Import preserves `pemakaian` as server-authoritative from detailed consumption and recomputes all derived fields server-side.
- Import is POST-limited by `LPLPO_IMPORT_RATE_LIMIT`.

## Print presentation

Standalone print templates use the generated Tailwind stylesheet and scoped document rules in `static_src/css/print.css`. Preserve every data expression, source-layer identifier, quantity/price formatter, status/facility gate and signature branch. Print styles use named A4 pages and hide action toolbars; printing never mutates stock or changes workflow status.

## Feature 2 inventory binding

- A new January LPLPO automatically binds to an existing verified posted same-year opening. Existing editable January documents require the `/puskesmas/lplpo/<pk>/adopsi/` difference preview and digest-bound confirmation. Binding retains the previous values, opening, actor and time; it is protected from deletion. Submitted documents must follow existing authorized return paths first.
- February onward inherits a bound previous document's opening link. `puskesmas.inventory_reporting.sync_inventory_lplpo` derives opening, receipts, consumption and monetary values from original-price journal layers; requests and unrelated operator inputs survive synchronization. Calls require atomic facility serialization. Draft consumption has no journal outflow and therefore does not reduce bound LPLPO.
- Bound forms disable stock_awal/penerimaan/harga_satuan. The single-price column is hidden on edit/detail; stored legacy prices remain. Offline XLSX retains the compatible schema with hidden price column, and rejects changed locked source fields; held inactive catalog items remain valid for the existing document. No average price replaces layer valuation.
- Submission requires matching finalized monthly consumption. The expiry integration is active in code: remaining expired-by-cutoff journal quantities block finalization until the operator records explicit withdrawals, including for zero-use months. No environment bypass or automatic deduction exists. Physical-count completeness remains separate.
- Consumption corrections append reversal/replacement and synchronize editable bound LPLPO atomically; same-month submitted stages or later finalized consumption block correction. Ordinary bound-document deletion is rejected. Legacy unbound documents keep existing workflow and offline behavior.
- Bound LPLPO has readonly journal-derived `kedaluwarsa` (migration 0018), distinct from `pemakaian`; closing subtracts both. Edit/detail/print show the expiry quantity and the JS preview includes it. Offline export appends informational Q without changing the compatible first 16 columns; import recomputes from saved source values. Stock optimum remains based on medical use only.
- Reasoned expiry correction/VOID can atomically reverse/reallocate same-month finalized use and resynchronize editable bound carries. Any affected submitted LPLPO, later finalized consumption or unsupported stock holds the entire expiry change; existing authorized return paths remain mandatory.

## Feature 3 Stock Opname gate

- From a facility's recorded first gated month, LPLPO creation and submission require inventory binding and a fresh reconciled count for the same facility and month. Drafts from earlier months retain the existing workflow. Existing gated drafts stay editable and require current evidence before submission.
- Count links are retained across corrections and reopening. The warehouse physical field is derived from the count's warehouse portion and protected in the form and XLSX. Net approved loss/damage reductions lower journal closing stock separately from medical use and expiry. Receipt corrections reduce net receipts.
- The active-year creation sequence still starts in January. An eligible prior-year gated December with January–November already present remains creatable after rollover, since its count closes after the cutoff. Gated January can carry the previous December's verified inventory binding.
