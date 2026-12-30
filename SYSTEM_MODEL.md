# SYSTEM_MODEL.md

## Puskesmas Stock Opname and Reconciliation

The monthly count workspace is under `/puskesmas/stock-opname/`. A
`FacilityOpname` fixes the facility, month-end cutoff, initial journal and
location roster. `OpnameRevision` retains observations and cutoff comparisons,
including earlier printable closures. The current journal is compared by item,
batch and expiry, preserving identified original-price layers. Confirmed empty
locations, recorded unit conversions and documented movement timing are
distinct from missing evidence. A closed count with discrepancies and a
reconciled count have distinct states.

`OpnameAuthority` records separate facility grants for count review, stock
adjustment, posted-receipt correction and reopening. Count review with open
discrepancies additionally requires role `GUDANG` and an independent reviewer.
Posting and reopening require LPLPO module scope `OPERATE` or higher, the
applicable facility grant and a different requester and approver. Grants are
maintained by superusers in Django Admin. `OpnameAction` and `OpnameDecision`
retain the request, evidence, actors, outcome and posting reference.

Approved, evidenced loss/damage reductions affect an existing source-price
layer at the month-end cutoff after finalized consumption. An exact reversal
retains the original movement. A documented receipt overstatement uses the
owning receiving correction path and original receipt date, line and cost,
without editing the posted receipt. The same-month FEFO rerun is atomic and
checks that prior approved loss or damage postings still fit their layers.
Submitted affected LPLPO and later finalized consumption remain period guards.
Reconciliation adjustments are classified separately from medical use and
expiry; posted-receipt corrections reduce net receipts. These operations do
not mutate Instalasi Farmasi stock.

`OpnameActivation` sets the first gated month per facility after a verified
opening, coverage and a supported inventory binding transition. From that
month, create and submit/resubmit check current reconciled evidence under the
facility mutex. `LPLPOOpnameLink` retains count-link history. Gated LPLPOs use
the journal for digital stock and the linked count's comparable warehouse
quantity for the physical warehouse field. Existing editable drafts in gated
months need both bindings before submission. Reopening retains prior links and
requires authorized return of affected submitted LPLPO where available.

See the [Feature 3 design](docs/puskesmas-stock-opname-design.md) and the owning
app guides for rollout and verification details. The Feature 2 sections below
describe their original delivery.

Canonical reference for current schema, route topology, permission model, and stock mutation behavior.

## Puskesmas expiry integration (2026-11-23)

This section supersedes the historical Feature 2 staging gate below. Public
consumption finalization and bound LPLPO submission now integrate explicit
operator expiry withdrawals in code, without a setting bypass.

Migration `puskesmas.0017_puskesmas_expiry` adds immutable `PuskesmasExpiry`
(facility, UUID idempotency key, creator/time), `PuskesmasExpiryRevision`
(number, fixed actual withdrawal date, reference/reason, digest, VOID, actor/time)
and protected original-price layer lines. Inventory posting has exactly one
source among opening, receipt, consumption, expiry or reversal; consumption
revisions can reference the expiry that caused reallocation. Before expanding the
source constraint, the local audit counted 2 postings and 0 invalid combinations.
The expansion does not tighten historical validity; no applied migration changed.

Routes under `/puskesmas/kedaluwarsa/`: list/dated-batch monitor, `buat/` confirmed
posting, `<pk>/` retained detail/history/print and `<pk>/koreksi/` reasoned correction
or VOID. Puskesmas permissions/module scope and facility isolation apply. Active
own-facility PUSKESMAS and existing Super Admin helper can mutate; ADMIN_UMUM or
module elevation alone cannot. The default 30-day viewing window is adjustable
(1..365), never an automatic deduction trigger. No reviewer, warehouse deduction,
central official number, disposal or physical-return certificate is introduced.

Facility and warehouse monitors share `core.expiry_monitoring` display/level
predicates and the expiry status partial; each retains its own authorized stock
source and warning horizon (Puskesmas 30 days, IF 90 days). Puskesmas adds scoped
category/search and allowlisted ordering. ED day displays as critical, independent
of the accounting cutoff policy below. `core.form_fields.ItemBatchSelect` and the
shared JavaScript filter support item-first batch selection in both workflows;
facility forms validate item/layer membership server-side. Ledger writers,
availability calculations and approval paths remain workflow-specific.

`expiry.py` locks actor/module, facility, document/consumption and balances. It
validates verified opening coverage, actual date (not future/before acquisition),
known layer ED, whole quantity, original cost and projection/journal agreement.
Corrections require the latest digest and a reason, append exact reversal and
replacement/VOID, and retain the original date and all old evidence. Duplicate
requests are idempotent; audit rows are transactional and logs emit on commit.

The user approved same-month replay: restore finalized consumption, apply expiry
replacement/VOID, reallocate FEFO as a linked new consumption revision and sync
editable bound LPLPO/carries atomically. Any affected submitted LPLPO, later
finalized month, shortage or unresolved expiry rolls everything back. Existing
authorized LPLPO return paths remain mandatory; cross-period reopening is deferred.

Earlier consumption finalization/correction rejects net later-dated expiry
movements on cutoff-eligible layers of the items being allocated. This prevents
current projections from selecting incorrect historical FEFO layers and costs.
Fully reversed/VOID withdrawals net to zero; zero-use months allocate nothing.
Poli/Pustu deletion preserves protected historical allocations and returns the
existing deactivate-instead instruction, even when no live entries remain.
Remaining dated-journal quantity with ED on/before month end holds finalization,
even zero use, until explicitly withdrawn in that period. Later-dated expiry
cannot satisfy earlier coverage. No automatic write-off or expired allocation.
Monthly allocation does not prove actual batch-use dates.

Reports separate expiry and its reversals: closing = opening + receipts - medical
consumption - expiry. `lplpo.0018_puskesmas_expiry` adds readonly
`LPLPOItem.kedaluwarsa`, shown on bound edit/detail/print and included in live
preview. Offline Q is appended information; the first 16 columns remain compatible
and import recomputes protected quantities. Historical fallback cannot certify
expiry outside journal coverage. Account readiness stays `FOUNDATION_INCOMPLETE`;
physical stock opname, unsupported adjustments/returns and Feature 3 stay deferred.

## Puskesmas Feature 2 staging (historical, 2026-11-18)

This section supersedes the feature-1-only restrictions below. Operational
consumption finalization and inventory-backed LPLPO submission remain closed:
`puskesmas.consumption_inventory.expiry_integration_ready()` returns false until
the separate Puskesmas expiry module (#325) is integrated and verified. There is
no configuration bypass. Account readiness remains `FOUNDATION_INCOMPLETE`;
monthly accounting does not prove physical stock or actual batch-use dates.

Migration `puskesmas.0016_consumption_inventory` adds protected, immutable records:
`PuskesmasConsumptionRevision` (document/revision number, digest, month-end date,
snapshot, reason, actor/time), `PuskesmasConsumptionAllocation` (revision/layer/
subunit, positive quantity and original price), `PuskesmasConsumptionAudit`
(facility, retained consumption ID, event, before/after, actor/time), and
`PuskesmasLPLPOInventoryBinding` (unique LPLPO, verified opening, previous values,
actor/time). Posting now has exactly one source among opening, receipt,
consumption revision or reversal-of-posting. Journal history remains append-only;
only the locked service updates balance projections.

The private consumption engine allocates at month end using expiry ascending,
NULL last, acquisition date, posting ID and layer ID. It requires consecutive
finalized months, including explicit zero-use revisions, supported posted
receipts and journal/projection agreement. Shortage or unresolved expired-by-
cutoff candidates hold the entire operation. Corrections append exact reversal
and replacement at original costs with a mandatory reason and expected digest;
old revisions/allocations survive. Submitted LPLPO or later finalized months block
correction; new receipts dated at/before a finalized cutoff are held. Shared lock
order is actor/module, facility, document/source then balances. Public mutation
authority is active own-facility PUSKESMAS with permission/module scope or the
existing Super Admin helper (including legacy ADMIN, never ADMIN_UMUM alone).
Draft writes retain audit snapshots/logs; ordinary ORM edits/deletes/reparenting
of finalized documents are rejected and Consumption Admin is read-only.

New routes (Puskesmas namespace, trailing slash):

- `/puskesmas/pemakaian/<pk>/finalisasi/`: CSRF POST, existing consumption rate
  limit, permission/period/digest checks and expiry activation gate.
- `/puskesmas/lplpo/<pk>/adopsi/`: editable January difference preview and explicit
  digest-bound adoption of posted opening, preserving previous values and requests.
- `/puskesmas/persediaan/`: read-only year/start_month/month interval report under
  dedicated `puskesmas_reports` facility selection/aggregation rules; 25-row HTML
  summaries with original-layer details, full print and three-sheet XLSX. Exact
  Decimal export amounts are text. Missing accounts are excluded with coverage
  warnings. January boundary opening is opening, not receipts.

New January LPLPO auto-binds if a posted opening exists; later months inherit the
binding. Existing January drafts require adoption; submitted history is retained.
Bound quantities and values use the shared journal report service, preserve
unrelated inputs, hide the single unit-price column and reject locked source
overrides through forms/XLSX. Historical price data and unbound legacy behavior
remain. Bound documents cannot be deleted. Persediaan/Rincian/Rekap share
`stock_reports.stock_report_snapshot`, selecting journal per facility when verified
opening covers the interval start, otherwise labelled historical LPLPO fallback.
Selection does not require adoption; each URL retains its format without redirects.
Custom-month filters and cross-links preserve intervals. HTML/print/XLSX share
source/opening reference/cutoff and missing-finalization coverage; zero posted
outflow is not proof of zero use. Mixed scopes never double-count sources.
The shared period calculation reads opening balances and in-period movements
from one journal snapshot, preserving original-price valuation by layer.
Historical values retain per-document LPLPO prices and their disclosed
reconciliation limitations. The separate IF-facing stock snapshot remains a legacy
LPLPO-based planning view, not complete journal availability.

Physical opname/reconciliation (Feature 3), expiry (#325), returns/transfers
(#326), purchases/donations and annual opening differences remain deferred.
See `docs/puskesmas-fefo-consumption-design.md` and the owning app guides.

## Puskesmas inventory foundation (2026-11-11)

The first-opening foundation is separate from warehouse Stock/Transaction and from
the existing LPLPO-derived reports. New model definitions live in
`backend/apps/puskesmas/inventory_models.py`, re-exported from `models.py`:

- `PuskesmasOpeningVerification`: facility/year/reference, retained legacy zero-stock flag,
  digest, preparer, 24-hour preview submission expiry, status
  DRAFT/SUBMITTED/REJECTED/POSTED/CANCELLED, submission and reviewer timestamps/reason,
  nullable protected cancelled_by and cancelled_at (migration 0015).
  Only one POSTED initial opening per facility. Submitted versions are frozen.
- `PuskesmasOpeningVerificationLine`: protected opening/item/funding links and
  nullable protected `source_distribution_item` (migration 0013) or `source_stock`
  (migration 0014; warehouse identity reference, never evidence of delivery),
  unique opening/line_key, positive whole-unit quantity, nullable original price,
  batch, expiry, source-document number and provenance note. Missing price or
  catalog-required expiry remains unposted; unknown optional provenance is explicit.
- `PuskesmasInventoryAccount`: unique protected facility, January 1 coverage date,
  recorded creation time; readiness is always FOUNDATION_INCOMPLETE in feature 1.
- `PuskesmasInventoryPosting`: protected facility/actor and exactly one protected
  unique opening or receipt source; effective date, recorded timestamp and digest.
- `PuskesmasInventoryLayer`: protected posting/item/funding and exactly one unique
  opening-line or receipt-line origin, original price/batch/expiry/source snapshots.
- `PuskesmasInventoryBalance`: one protected layer projection and nonnegative
  quantity. `PuskesmasInventoryMovement`: protected posting/layer, nonzero signed
  delta and price snapshot; unique posting/layer. Feature 1 emits initial positive
  opening and receipt movements only. No consumption/reversal/annual posting UI.

Puskesmas opening lines, inventory layers, movements, consumption allocations and
expiry line price snapshots support 13 whole digits and 15 decimal places
(`max_digits=28`, `decimal_places=15`). Existing opening digests retain their
original price representation when the stored price fits the former scale.

Routes (all in the Puskesmas namespace): `/puskesmas/saldo-awal/` list,
`template/` facility/year-specific CSV download, `buat/` preparation/preview, `<pk>/` detail and POST-only
submit/cancel-preview/reject/verify-and-post actions. Sidebar visibility follows preparation,
verification, Kepala opening oversight or dedicated Puskesmas report access. Staff report readers retain
their explicit facility-selection/aggregation boundaries.

Preparation requires superuser or role PUSKESMAS with add-opening Django permission
or PUSKESMAS OPERATE module scope, bounded to own active facility. Verification
requires superuser or GUDANG with LPLPO OPERATE or higher, and a different actor
from the preparer. The GUDANG cross-facility permission is specific to this
checkpoint. Mutations use CSRF POST and a shared 10/minute opening rate bucket.
Navbar opening-stock notifications use inventory.opening_notification_queryset
and link to `/puskesmas/saldo-awal/?status=SUBMITTED`. Reviewers receive only
independently reviewable SUBMITTED documents for active Puskesmas through
pending_openings, including the different-preparer rule. Kepala has no opening review authority from role or elevated scope alone.
Active KEPALA with LPLPO VIEW or higher may inspect SUBMITTED/REJECTED/POSTED
openings across active Puskesmas without a facility link or separate report grant.
This read-only oversight excludes DRAFT/CANCELLED and grants no other facility or
report access. It exposes no preparation/review controls; detail POSTs are denied
server-side, including with MANAGE scope. No new module scope or approval stage is
introduced. The bell includes informational Saldo Awal Menunggu Verifikasi
notices for eligible Kepala covering SUBMITTED openings across active Puskesmas.
The submitted filter opens that read-only inspection scope. Counts clear when
documents leave SUBMITTED; no acknowledgement/read-tracking state is stored.

The active preparer may cancel their own DRAFT preview, including after preview
expiry, through action=cancel on the existing detail route. The atomic service
locks actor/module, facility and opening, checks live authority/status and digest,
then retains the document/rows with cancellation actor/time and status CANCELLED.
Repeat cancellation is idempotent. Submitted/rejected/posted documents cannot
be cancelled through this action. The browser asks for confirmation and success
redirects to the list. Cancelled previews emit no inventory posting or movement.

Posting takes actor/module then facility/source locks, revalidates source digest,
catalog policy and independent authority, and creates account, layers, projections
and journal atomically. Every confirmed linked receipt dated on/after January 1
is posted once (including existing source rows during opening); earlier receipts
are not additional stock. Receipt confirmation uses issued distribution price,
batch, expiry and funding, plus source number from its protected warehouse stock
link when present. Missing issued price is rejected, never substituted with zero.
Drafts/uninitialized receipts retain their existing workflow. Once posted, receipt
headers/rows cannot be edited, deleted or recreated. Facility/date changes cannot
move existing receipts across the opening boundary after initialization.

Receipt mutations and LPLPO create/edit/import/submit share the facility mutex
before form binding/status checks. Initial/receipt event uniqueness provides
idempotency. New records are read-only in Admin and application mutation guards
protect journal history; direct database SQL is not covered by those guards.
Receipt administration also retains the pre-existing active legacy ADMIN role
authorization without requiring is_superuser. These accounts use the selected
facility mutex and may post confirmed receipts through the receipt checkpoint;
this grants no initial-opening preparation/verification authority. Existing view
permissions and posted-receipt immutability still apply.

All-facility stock (warehouse, rooms and Pustu) is included in verified opening.
The new projections exclude consumption and must not be presented as reliable
current stock. Existing January LPLPO behavior, weighted receipt prices and
rincian/rekap calculations are unchanged. Annual differences require complete
prior-year coverage and are deferred with correction UI/FEFO consumption.
See `docs/puskesmas-opening-inventory-design.md` and `backend/seed/README.md`.

The template first prefills each historical DISTRIBUTED row for the selected facility
strictly before January 1, excluding receipts confirmed on/after cutover. It uses
issued prices/batches/expiry/funding, master item code/name/unit, and known source
numbers; quantity stays blank. `DIST-<id>` keys resolve protected source rows and
are validated against scope/date/snapshot at import and posting. It then adds active
item/funding warehouse Stock identities, including zero-quantity rows, with STOCK-<id>
keys and their recorded price/batch/expiry/funding/source number. These are candidates
for independent ownership, historical price and cutoff verification, not deliveries.
Warehouse candidates with the same economic identity already offered are omitted
(including copies across locations); historical distribution rows remain distinct.
Selected warehouse metadata is rechecked under a Stock row lock during preparation
and posting. Posting copies its snapshot without mutating warehouse quantities or
transactions; later warehouse price changes cannot reprice posted facility layers.
Manual rows with blank line_key receive unique MANUAL- references (UUID4) at import,
stored in the preview and used through posting. Explicit manual keys outside both
reserved prefixes remain supported and must be unique. Ten worksheet columns include item_name/unit as informational fields;
source_document_number is omitted from downloads and resolved internally from the
linked source at import. provenance_note is blank in downloads; when the operator
leaves it blank, factual missing-source/candidate information is recorded internally
for linked rows. Manual rows still require a note for incomplete provenance.
Legacy nine/eleven-column formats with the source document column remain accepted
and validate the supplied number against linked sources. Blank-quantity rows are
skipped, but at least one positive quantity is required. Zero-stock checkbox/new
zero-stock posting is removed; historical flags/digests are preserved.
The upload form shows whole-facility/cutoff instructions as plain text and accepts
valid CSVs without the former boundary_attested checkbox. Independent review and
its posting confirmation remain part of the posting checkpoint.

Numeric-looking worksheet item/batch/funding codes and known prices are apostrophe-prefixed for
spreadsheet text preservation. Import restores code prefixes against linked source
values. Source identity mismatch errors include the differing field and both
submitted/source values. Prices accept an optional leading apostrophe and decimal
commas, followed by existing finite-value, precision and source-price validation.

Last verified: 2026-09-15
Verification sources: `backend/apps/*/models.py`, `backend/config/urls.py`, `backend/apps/*/urls.py`, `backend/apps/core/decorators.py`, `backend/apps/users/access.py`, `backend/apps/users/context_processors.py`, `backend/apps/mobile/views.py`, `backend/config/settings.py`, `backend/apps/receiving/admin.py`, `backend/apps/distribution/services.py`, `backend/apps/allocation/services.py`, `backend/apps/stock/views.py`, `backend/apps/lplpo/models.py`, `backend/apps/core/rate_limits.py`, `backend/apps/users/views.py`, `backend/apps/core/tests/test_auditlog_integration.py`

## 1) Domain Overview

Healthcare IMS is a Django monolith with server-rendered templates. Warehouse inventory is tracked at batch/location granularity with append-only `stock.Transaction` movements. Separate Puskesmas layers support opening/receipts and the staged Feature 2 consumption engine and bound reports described above; operational finalization remains gated by expiry integration.

Core domains:

- Master data and item catalog (`items`)
- Stock and movement journal (`stock`)
- Procurement contracts and amendments (`procurement`)
- Inbound receiving (`receiving`)
- Outbound distribution (`distribution`)
- Pre-distribution allocation orchestration (`allocation`)
- Supplier return (`recall`)
- Expired disposal (`expired`)
- Physical counting (`stock_opname`)
- Puskesmas ad-hoc requests (`puskesmas`)
- LPLPO reporting and requests (`lplpo`)
- Access and module scope control (`users`)

## 2) Route Topology

Root route include map from `backend/config/urls.py`:

- `/` -> dashboard (`apps.core.views.dashboard`)
- `/admin/` -> Django admin, including the `django-auditlog` `LogEntry` webview for authorized staff/admin users
- `/login/`, `/logout/`, `/password/change/`, `/password/change/done/`
  - `/login/` uses Django `LoginView` with `apps.core.forms.CrispyAuthenticationForm`, a subclass of Django `AuthenticationForm`; the Tailwind login template renders its bound fields
  - `/password/change/` uses a rate-limited subclass of Django's `PasswordChangeView`
- `/settings/` -> general system settings (`apps.core.views.SystemSettingsUpdateView`), restricted to superusers plus roles `ADMIN` and `KEPALA`
- `/settings/numbering/` -> document-number rule settings (`apps.core.views.DocumentNumberSettingsUpdateView`), with the same explicit role gate
- `/maintenance/` -> maintenance preview / service unavailable page (`apps.core.views.maintenance_mode`, HTTP 503)
- `/users/`, `/items/`, `/stock/`, `/receiving/`, `/procurement/`, `/distribution/`, `/allocation/`, `/recall/`, `/expired/`, `/reports/`, `/stock-opname/`, `/puskesmas/`, `/lplpo/`
- `/mobile/`, `/mobile/stocks/`, `/mobile/stocks/<item_id>/card/`, `/mobile/approvals/`, `/mobile/approvals/distributions/<pk>/`, `/mobile/approvals/expired/<pk>/` and their POST-only approval actions

Global error handlers in `backend/config/urls.py`:

- `handler400` -> `apps.core.views.bad_request`
- `handler403` -> `apps.core.views.permission_denied_handler`
- `handler404` -> `apps.core.views.page_not_found_handler`
- `handler500` -> `apps.core.views.server_error_handler`

Module highlights:

- Warehouse stock list: `/stock/`. Its read-only CSV download at `/stock/export/csv/` uses the same `stock.view_stock` Django permission or stock module scope of at least `VIEW`. It exports all matching positive-quantity stock layers in table order across all pages. The UTF-8 CSV preserves source document numbers, expiry status, and exact physical, reserved, and available quantities. Expiry dates use `YYYY-MM-DD` and are blank for stock without expiry. Text cells use the shared formula sanitizer.
- Stock card: `/stock/stock-card/`, `/stock/stock-card/<item_id>/`
  - The web detail shows current physical, reserved, and available stock above the transaction ledger. Location and funding source filter both the summary and the ledger. The date range applies to the transaction ledger.
- Puskesmas stock snapshot: `/stock/puskesmas-stock/`
- Stock transfer: `/stock/transfers/*`. The create page's location stock-search JSON paginates matching available stock layers at 25, 50, 100, or 200 rows and preserves selected quantities across pages before the existing draft POST.
- Receiving regular: `/receiving/`, `/receiving/create/`, `/receiving/<pk>/`, `/receiving/<pk>/edit/`, `/receiving/<pk>/delete/`, `/receiving/<pk>/documents/<document_pk>/download/`
- Warehouse CSV imports: `/receiving/import/` and `/distribution/import/` handle upload preview and confirmation. Each has a matching `import/template/` download route. Riwayat Pengeluaran and Permintaan Khusus both link to the Distribution importer for eligible users.
- Receiving plan: `/receiving/plans/*`
  - Procurement-linked plans (`Receiving.contract != NULL`) are created and synchronized from approved SPJ contracts/amendments. New no-contract planned receiving creation is redirected to the SPJ create flow; legacy manual planned receivings without `contract` remain readable and executable through receiving routes. SPJ-linked leftover close action routes to procurement amendment creation, and the receiving-side close-items endpoint redirects direct access back to that amendment flow.
- Procurement: `/procurement/`, `/procurement/create/`, `/procurement/api/quick-create-supplier/`, `/procurement/api/quick-create-funding-source/`, `/procurement/<pk>/`, `/procurement/<pk>/edit/`, `/procurement/<pk>/submit/`, `/procurement/<pk>/approve/`, `/procurement/<pk>/close/`, `/procurement/<pk>/cancel/`, `/procurement/<pk>/amend/`, `/procurement/amendments/<pk>/`, `/procurement/amendments/<pk>/edit/`, `/procurement/amendments/<pk>/submit/`, `/procurement/amendments/<pk>/approve/`
- Receiving quick-create APIs: `/receiving/api/quick-create-supplier/`, `/receiving/api/quick-create-funding-source/`, `/receiving/api/quick-create-receiving-type/`
- Items: `/items/`, `/items/export/`, `/items/create/`, `/items/<pk>/edit/`, `/items/<pk>/delete/`, plus quick-create lookup APIs under `/items/api/`
- Distribution history: `/distribution/`, `/distribution/report/`, `/distribution/report/special-requests/`, `/distribution/report/allocation/`, `/distribution/report/lplpo/`, `/distribution/create/`, `/distribution/lplpo/create/`, `/distribution/<pk>/`, `/distribution/<pk>/edit/`, `/distribution/<pk>/delete/`, `/distribution/<pk>/step-back/`, `/distribution/<pk>/reset-to-draft/`, `/distribution/<pk>/submit/`, `/distribution/<pk>/verify/`, `/distribution/<pk>/prepare/`, `/distribution/<pk>/distribute/`, `/distribution/<pk>/reject/`, `/distribution/<pk>/return-lplpo-to-puskesmas/`
  - Riwayat Pengeluaran sorts by creation time, newest first, and shows the original SBBK number and actual delivery date. Its inclusive `delivered_from` and `delivered_to` filters accept `YYYY-MM-DD`. The Permintaan Khusus queue prioritizes records that have yet to reach `DISTRIBUTED`.
- Special requests: `/distribution/special-requests/`, `/distribution/special-requests/create/`
- Expiry alerts: `/expired/alerts/`
- Stock opname: `/stock-opname/`, `/stock-opname/create/`, `/stock-opname/<pk>/`, `/stock-opname/<pk>/edit/`, `/stock-opname/<pk>/start/`, `/stock-opname/<pk>/input/`, `/stock-opname/<pk>/complete/`, `/stock-opname/<pk>/report/`, `/stock-opname/<pk>/print/`, `/stock-opname/<pk>/delete/`
- Reports: `/reports/`, `/reports/riwayat-penomoran/`, `/reports/rekap/`, `/reports/penerimaan-hibah/`, `/reports/pengadaan/`, `/reports/kadaluarsa/`, `/reports/pengeluaran/`
- Mobile entry and stock: `/mobile/`, `/mobile/stocks/`, `/mobile/stocks/<item_id>/card/`
  - Server-rendered Django mobile/PWA surface using the existing login/session, CSRF, Django permissions, and module-scope fallback. Its independent mobile base loads generated Tailwind CSS and Bootstrap Icons without Bootstrap CSS or the unused Bootstrap bundle; existing `mobile.js` owns search, native confirmations, installation guidance, and service-worker registration.
  - The desktop shell exposes `/mobile/` to users with stock-view access or distribution/expired approval access. The PWA manifest and mobile brand also start at `/mobile/`: stock-view users land on stock, approval-only users land on the approval inbox, and users with neither access receive 403. Mobile pages provide dismissible install guidance for supported PWA-capable browsers.
  - `/mobile/stocks/` groups active stock rows by item/SKU, shows aggregated physical and available stock totals, supports live search, lazy loading, program flag, therapeutic class, location, funding source, low-stock threshold, and item-level expiry quick filters.
  - `/mobile/stocks/<item_id>/card/` renders the selected item's batch/location stock rows in a mobile layout, including document reference, physical stock, available stock, reserved stock when non-zero, and expiry status filtering.
- Mobile approvals: `/mobile/approvals/`, `/mobile/approvals/distributions/<pk>/`, `/mobile/approvals/distributions/<pk>/approve/`, `/mobile/approvals/distributions/<pk>/reject/`, `/mobile/approvals/expired/<pk>/`, `/mobile/approvals/expired/<pk>/approve/`
  - The combined inbox is visible only to superusers or role `ADMIN` / `KEPALA` with `APPROVE` scope for at least one supported module; each section and detail/action route independently enforces its module scope.
  - Only `SUBMITTED` documents are listed. Allocation-generated child distributions are excluded because they remain controlled by the parent Allocation workflow.
  - Distribution inbox cards show an ORM-annotated item count rather than querying each document's items separately.
  - Distribution and expired approval detail cards identify the selected stock layer by funding source and source document number alongside batch, location, and expiry, so approvers can distinguish otherwise identical-looking rows before reserving or deducting stock.
  - Distribution approval reserves stock and rejection returns the document to `REJECTED`; expired approval immediately deducts stock and appends `Transaction(OUT)`. Final distribution and physical-disposal completion remain outside the mobile approval surface.
  - All approval mutations require an online, CSRF-protected POST. The PWA service worker does not cache or queue approval writes.
- LPLPO: `/lplpo/` (All), `/lplpo/my/` (Puskesmas scoped), `/lplpo/create/`, `/lplpo/print-report/`, `/lplpo/api/prefill-penerimaan/`, `/lplpo/<pk>/`, `/lplpo/<pk>/edit/`, `/lplpo/<pk>/export-xlsx/`, `/lplpo/<pk>/import-xlsx/`, `/lplpo/<pk>/submit/`, `/lplpo/<pk>/verify/`, `/lplpo/<pk>/reject/`, `/lplpo/<pk>/review/`, `/lplpo/<pk>/finalize/`, `/lplpo/<pk>/delete/`, `/lplpo/<pk>/print/`
  - `review/` is the active stock-planning checkpoint: PIC review saves `pemberian_*`, stamps review audit fields, and atomically creates the linked draft LPLPO distribution.
  - `finalize/` remains only as a compatibility endpoint for older rows still stuck in `REVIEWED` from the previous workflow.
  - Super Admin sees all statuses on `/lplpo/` and can perform create/edit/submit/delete across facilities.
  - Puskesmas-owned routes and states stay facility-scoped for all non-superusers: `DRAFT`, `REJECTED_PUSKESMAS`, edit, submit, delete, XLSX export/import, and the prefill helper all require a linked `user.facility` and stay same-facility only.
  - Instalasi Farmasi LPLPO access is stage-gated across facilities: `GUDANG` may access queue/detail/print on `SUBMITTED`, `PIC_VERIFIED`, `REJECTED_PIC`, `APPROVED`, and `CLOSED` documents, verify/reject `SUBMITTED` documents, and review `PIC_VERIFIED` / `REJECTED_PIC` documents; `KEPALA` only gets cross-facility LPLPO access on legacy `REVIEWED/finalize` and read-only historical `APPROVED` / `CLOSED` states. Users whose role is exactly `ADMIN` (not `ADMIN_UMUM`) may directly reject active LPLPO documents without a linked distribution back to `REJECTED_PUSKESMAS`, including `PIC_VERIFIED`.
  - A facility-linked `GUDANG` user with a current LPLPO delegation gets own-facility legacy `REVIEWED` rows added to that queue; the addition never includes another facility and disappears when the delegation expires or is revoked.
  - Non-Puskesmas non-superuser staff continue to use `/lplpo/` as the submitted queue only.
  - `api/prefill-penerimaan/` sources monthly totals and weighted-average unit prices from same-facility/month `puskesmas.PuskesmasReceiptConfirmationItem` rows, including January bootstrap as an editable suggestion baseline when confirmed receipt data exists.
  - `/export-xlsx/` and `/import-xlsx/` are draft-only offline-entry helpers for Puskesmas operators and super admins. They work only on existing `DRAFT` / `REJECTED_PUSKESMAS` documents after the standard monthly create flow has already generated the item rows.
- Puskesmas stock self-check: `/puskesmas/stok/`
  - Only users with role `PUSKESMAS` may access this page, and every request is scoped to `request.user.facility`; unlinked Puskesmas users receive `403`.
  - Uses the latest non-rejected LPLPO for the linked facility/year and compares `LPLPOItem.stock_keseluruhan` against `LPLPOItem.stock_gudang_puskesmas` as a read-only digital-vs-physical check. It does not apply post-LPLPO receipt/consumption adjustments and does not mutate stock.
- Puskesmas requests: `/puskesmas/permintaan/`, `/puskesmas/permintaan/buat/`, `/puskesmas/permintaan/<pk>/`, `/puskesmas/permintaan/<pk>/edit/`, `/puskesmas/permintaan/<pk>/delete/`, `/puskesmas/permintaan/<pk>/submit/`, `/puskesmas/permintaan/<pk>/approve/`, `/puskesmas/permintaan/<pk>/reject/`, `/puskesmas/permintaan/<pk>/reset-draft/`
  - The operator form, list, and detail omit request-level Program. The list has search and status filters only; `?program=` is ignored. The nullable model field is retained for historical records and downstream distribution behavior. Item-level `[P]` markers remain on detail rows.
  - Create/edit uses the `items` inline formset. The browser Add Row control increments `items-TOTAL_FORMS` and initializes the item typeahead; removing a row marks `items-<index>-DELETE`, disables its editable controls to avoid native validation blocking submission, retains its ID/DELETE inputs, and keeps at least one row visible. Server validation and facility isolation remain authoritative.
  - Superusers may work across facilities, while every non-superuser request is forced to the linked `user.facility` and receives `403` when no facility is linked or the object belongs to another facility.
  - Report routes `/puskesmas/laporan/penerimaan/`, `/puskesmas/laporan/pemakaian/`, `/puskesmas/laporan/persediaan/`, and `/puskesmas/laporan/rekap-persediaan/` use dedicated report module scope. Facility-bound readers see only their linked active Puskesmas; eligible staff require explicit Django permissions for facility selection and all-facility aggregation (see Permissions below). Superusers retain full report scope.
- Puskesmas subunits: `/puskesmas/subunit/`, `/puskesmas/subunit/buat/`, `/puskesmas/subunit/<pk>/edit/`, `/puskesmas/subunit/<pk>/delete/`
  - Stores dynamic room/helper-site columns per facility for the detailed consumption matrix.
  - Only `PUSKESMAS` role users and superusers may mutate subunit rows.
- Puskesmas detailed consumption: `/puskesmas/pemakaian/`, `/puskesmas/pemakaian/buat/`, `/puskesmas/pemakaian/<pk>/`, `/puskesmas/pemakaian/<pk>/edit/`, `/puskesmas/pemakaian/<pk>/delete/`
  - The create/edit matrix displays all eligible items under Kategori separators. The category display groups bound quantity controls without changing their POST names or the server-authoritative monthly totals.
  - The same matrix displays the latest non-rejected same-facility LPLPO `stock_keseluruhan` per item next to Satuan. This is an informational digital snapshot labelled with its LPLPO period and status; missing rows show `—`, while zero and negative values remain visible. It does not constrain or mutate consumption quantities.
  - Each create/edit matrix row displays a live Total of its subunit quantity inputs; saved edit values appear on initial render. Total is display-only and the server still validates and sums the submitted quantity fields.
  - Only `PUSKESMAS` role users and superusers may create, edit, or delete detailed consumption.
  - Detailed-consumption mutations are blocked when the same facility-month LPLPO already exists in any status beyond `DRAFT` or `REJECTED_PUSKESMAS`.
  - Create/edit/delete is rate-limited by `PUSKESMAS_CONSUMPTION_MUTATION_RATE_LIMIT` and each mutation atomically re-syncs same-month editable LPLPO `pemakaian` totals. Opening or re-saving an editable LPLPO also refreshes those totals when the matching detailed-consumption document already exists.
- Puskesmas receipt confirmation: `/puskesmas/penerimaan/`, `/puskesmas/penerimaan/buat/`, `/puskesmas/penerimaan/<pk>/`, `/puskesmas/penerimaan/<pk>/edit/`, `/puskesmas/penerimaan/<pk>/delete/`
  - Only `PUSKESMAS` role users and superusers may create, edit, or delete receipt confirmations.
  - Linked operational create/edit uses a fixed checklist per `distribution.DistributionItem`; checked rows become stored receipt items and unchecked rows require a header note while staying out of LPLPO aggregation.
  - Receipt-confirmation mutations are blocked when the same facility-month LPLPO already exists in any status beyond `DRAFT` or `REJECTED_PUSKESMAS`.
  - Create/edit/delete is rate-limited by `PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT` and each mutation atomically re-syncs same-month editable LPLPO lines. Opening or re-saving an editable LPLPO also refreshes same-month `penerimaan` and weighted `harga_satuan` when confirmed receipt-confirmation rows already exist.
- Allocation: `/allocation/`, `/allocation/create/`, `/allocation/<pk>/`, `/allocation/<pk>/edit/`, `/allocation/<pk>/delete/`, `/allocation/<pk>/reset-to-draft/`, `/allocation/<pk>/submit/`, `/allocation/<pk>/approve/`, `/allocation/<pk>/step-back/`, `/allocation/<pk>/reject/`, `/allocation/<pk>/distributions/<dist_pk>/prepare/`, `/allocation/<pk>/distributions/<dist_pk>/deliver/`
- Users sensitive POST actions: `/users/bulk-action/`, `/users/<pk>/toggle-active/`, `/users/<pk>/delete/`, `/users/<pk>/reset-password/`, `/users/acting-authority/new/`, `/users/acting-authority/<pk>/revoke/`

## 3) Permission and Access Model

Hybrid authorization in `@perm_required`:

1. Django permission (`request.user.has_perm`)
2. Module-scope fallback (`has_module_permission`)

Permission denials are expected to raise `PermissionDenied` so the centralized 403 handler can render the standard fallback-aware error page and emit structured logs.

`ModuleAccess.module` values:

- `users`, `items`, `stock`, `receiving`, `procurement`, `distribution`, `allocation`, `recall`, `expired`, `stock_opname`, `reports`, `puskesmas_reports`, `puskesmas`, `lplpo`, `admin_panel`

`ModuleAccess.scope` values:

- `0 NONE`, `1 VIEW`, `2 OPERATE`, `3 APPROVE`, `4 MANAGE`

Special rule:

- For `users.*` permissions, non-view actions require `MANAGE` scope.
- User edits lock the target before form validation and commit the account and scope changes together. When the role changes, an authorized scope editor's posted values are compared with the previous effective scopes, including defaults for missing rows, before role-save signals can seed those rows.
- `puskesmas` operational facility isolation applies to every non-superuser account, with Super Admin users (`is_superuser`) as the only fully cross-facility operational users. Reports have the explicit staff capability exception below. `lplpo` is split: Puskesmas-owned stages remain same-facility for non-superusers, while Instalasi Farmasi roles receive limited cross-facility access based on route/action and `LPLPO.status`.
- Puskesmas reports require dedicated `puskesmas_reports` module scope VIEW or higher. PUSKESMAS defaults to VIEW, other roles to NONE; explicit NONE wins over generic Reports grants. Facility-bound readers require an active Puskesmas link. Internal roles ADMIN, KEPALA, ADMIN_UMUM, GUDANG, and AUDITOR can select active facilities only with `users.select_puskesmas_report_facility`; all-facility aggregation also requires `users.aggregate_puskesmas_reports`. Superusers retain full report scope. These Django permissions cannot widen PUSKESMAS operator scope and do not grant workflow authority. HTML/Excel and sidebar use the same access helper.
- Puskesmas receipt-confirmation create/edit/delete routes add a role gate on top of module access: only `User.Role.PUSKESMAS` and superusers can manage receipt-confirmation mutations.
- Puskesmas subunit and detailed-consumption create/edit/delete routes add the same role gate: only `User.Role.PUSKESMAS` and superusers can manage those mutations.
- `/settings/` and `/settings/numbering/` are explicit role-gated exceptions outside the hybrid `@perm_required` path: only superusers plus `User.Role.ADMIN` and `User.Role.KEPALA` may open or update their respective settings.
- Procurement SPJ and amendment approval actions combine module scope with an explicit role gate: superusers/Admin and `KEPALA` may approve when they have the required procurement approval scope, while `GUDANG` remains limited to operate/create/submit behavior and cannot approve even if its procurement module scope is elevated.
- Distribution and expired verification use the same explicit approver rule: superusers or role `ADMIN` / `KEPALA` with the relevant module scope at `APPROVE` or higher. Elevated scope alone does not authorize another role.
- The `COMPLETED` Recall and `DISPOSED` Expired step-back buttons and POSTs share the same gate. Non-superusers need the workflow's Django change permission or its scope fallback, plus `APPROVE` scope or an active approval delegation for that module.
- Warehouse CSV import allows active Django superusers and active `KEPALA` with the corresponding receiving/distribution scope at `APPROVE` or higher. Distribution CSV import also accepts eligible users with an active Distribution-specific Acting Kepala delegation. The receiving gate applies to the legacy receiving Admin importer in addition to its Admin and add-permission checks. Confirmation reloads and locks the actor and relevant module access, revalidates any delegated Distribution authority, and records an `AuthorityExercise` for each document posted using the delegation.
- Active `ADMIN_UMUM` or `GUDANG` users may additionally exercise selected approval checkpoints through a current `AuthorityDelegation`. The transactional resolver locks and reloads the actor and relevant module access, locks candidate delegations, then evaluates current eligibility and time before the workflow row is locked. Facility-bound delegated mutations recheck the locked actor against the locked workflow object before changing state. This delegated path is recognized only on views already marked as approval checkpoints (plus documented mixed-purpose legacy rejection branches) and does not change the user's role, Django permissions, or module scope. For Puskesmas requests, delegation covers approve/reject only and never reset-to-draft.
- Stock Opname completion is marked as an approval-fallback endpoint so a current delegate with baseline `VIEW` scope can reach the dynamic discrepancy checkpoint. The locked transaction then requires normal `OPERATE` authority for matching counts or revalidated delegated/permanent approval authority for discrepancies; delegation does not grant routine no-discrepancy completion.
- The `/users/acting-authority/new/` form progressively enhances its native `datetime-local` fields with locally vendored Flatpickr 4.6.13, forcing Indonesian 24-hour `DD/MM/YYYY HH:mm` presentation while retaining `YYYY-MM-DDTHH:mm` as the submitted value and native controls as the no-JavaScript fallback.
- `AUDITOR` retains read-only module scopes for direct authorized pages, but the global sidebar renders only the `Laporan` group for this role and the dashboard suppresses linked drill-through cards/sections that open operational menus.

Role default scopes are seeded in `backend/apps/users/access.py` via `ROLE_DEFAULT_SCOPES`.

## 4) Canonical Schema

This section reflects model code in `backend/apps/*/models.py`.

### 4.1 Shared base & Settings

- `TimeStampedModel` (`apps.core.models`)
  - `created_at`, `updated_at`

- `core.SystemSettings` (`system_settings`)
  - Singleton model (forced `id=1`) for global dynamic settings.
  - Fields: `platform_label`, `facility_name`, `facility_address`, `facility_phone`, `header_title`, `logo`

- `core.DocumentNumberRule` (`document_number_rules`)
  - One row per configurable non-Puskesmas document family: Allocation, Distribution LPLPO, Permintaan Khusus, SPJ, SPJ amendment, Receiving, Recall, Expired, Stock Transfer, and Stock Opname.
  - User-editable fields on `/settings/numbering/`: `template`, `reset_period` (`NEVER`, `YEARLY`, `MONTHLY`), and `padding`; counters are intentionally not exposed.
  - Templates require `{seq}` exactly once and require period tokens that match the reset policy. Supported tokens are `{seq}`, `{year}`, and `{month}` for every rule.

- `core.DocumentNumberSequence` (`document_number_sequences`)
  - Internal atomic counter keyed by `(rule, period_key, scope_key)`; rows are locked during issuance.
  - `period_key` comes from the document business date, never the server timestamp. Current workflows use an empty `scope_key`.

- `core.DocumentNumberIssue` (`document_number_issues`)
  - Authoritative issuance ledger linking one official number to one target through a generic relation.
  - Stores rule/template/reset/padding snapshots, business date, sequence value, nullable issuance actor/time, and `ISSUED` / `VOID` state with void actor/time/reason. Live issuance records server time; migrated timestamps remain null when the original checkpoint is not reconstructable.
  - `document_number` is globally unique for all normal and newly issued rows across centralized rules. Issuance checks every ledger row, retains VOID values as consumed, and relies on the database constraint plus retry to resolve concurrent cross-rule collisions. Historical cross-workflow duplicates that predate centralization retain their exact numbers; the first ledger row is canonical and additional rows are marked `is_legacy_duplicate`, excluded only from the conditional uniqueness constraint, and still treated as consumed by issuance.
  - Retained `Distribution` rows with retired types `BORROW_RS` / `SWAP_RS` have no active rule and are not represented as fabricated issue records. Preview and issuance check their nonblank `document_number` values directly as immutable global reservations before accepting any candidate from any current rule.
  - Legacy Distribution rule templates are preserved when valid; migrated templates that cannot satisfy the current token and maximum-length contract are replaced with the corresponding safe default before numbering becomes operational.
  - Migrated non-planned Receiving issues reconstruct issuance from the verification checkpoint (`verified_by`, `verified_at`); contract-linked plans use the original contract approval checkpoint (`contract.approved_by`, `contract.approved_at`) because amendment synchronization overwrites the Receiving plan's own approval metadata, while legacy manual plans without an exact checkpoint remain unknown.
  - Migrated Allocation issues do not use current `submitted_by` / `submitted_at` as issuance metadata. Legacy numbers may survive rejection/reset/resubmission while those fields are cleared or overwritten, so actor/time remain unknown unless an immutable original checkpoint can be proven.
  - Legacy nonblank Allocation, Distribution, Recall, and Expired numbers remain consumed and are backfilled even when the current row is Draft/Prepared after a workflow step-back; unnumbered drafts are excluded.
  - Legacy backfill preserves a sequence parsed from the document number even when editable business-date ordering differs from issuance ordering; each sequence counter is rebuilt from the maximum value in its rule/period/scope bucket.
  - Issued numbers and consumed sequence values are never reused. Deletion/cancellation paths mark the issue `VOID` where the workflow invalidates the official document.
  - Django Admin disables hard deletion for Allocation, Distribution, Procurement, Recall, Expired, and Stock Opname parents. Receiving and Stock Transfer disable global bulk actions and retain only their object-level safe Draft deletion behavior.
  - Distribution, Recall, Expired, Allocation, and Stock Opname edit POSTs lock and reload the parent before binding forms and recheck its live status in the same transaction, serializing edits with number-issuing submission/start actions. Allocation submission also rechecks `DRAFT` after locking so repeated requests cannot replace the original submission audit metadata.

### 4.2 Users and authorization

- `users.User` (`db_table=users`)
  - Extends `AbstractUser`
  - Extra fields: `role`, `full_name`, `nip`, `facility` (nullable FK)
  - Role enum: `ADMIN`, `KEPALA`, `ADMIN_UMUM`, `GUDANG`, `AUDITOR`, `PUSKESMAS`

- `users.ModuleAccess` (`db_table=user_module_accesses`)
  - `user` FK -> `users.User`
  - `module` (enum)
  - `scope` (int enum)
  - Unique: `(user, module)`

- `users.AuthorityDelegation` (`db_table=user_authority_delegations`)
  - Required `starts_at`, nullable `ends_at`, one module, delegate, grantor, reason, and optional revocation actor/time/reason. `ends_at=NULL` explicitly represents `Sampai dicabut`; fixed periods require `ends_at > starts_at`.
  - Creation locks and reloads both users plus their relevant module-access rows. For Puskesmas/LPLPO it also locks and revalidates the delegate's linked `Facility` as an active Puskesmas before any selected module is persisted.
  - Revocation is available only while the actor remains authorized to delegate that module. The mutation locks and reloads the actor and relevant module access before the delegation row, then rechecks module authority and rejects finite delegations whose `ends_at` has been reached so naturally expired records remain `Berakhir` without misleading revocation metadata.
  - Delegate roles are limited by the application to active `ADMIN_UMUM` / `GUDANG` accounts with at least `VIEW` on the delegated module.
  - PostgreSQL exclusion constraint prevents overlapping non-revoked Kepala-approval delegations for the same module. Fixed periods use half-open `[starts_at, ends_at)` ranges, while a null upper bound is unbounded and blocks every later delegation for that module until revocation; adjacent finite periods are allowed.

- `users.AuthorityExercise` (`db_table=user_authority_exercises`)
  - Append-only evidence for successful delegated workflow actions through a generic target relation.
  - Stores the actual actor plus immutable name, NIP, `Plh. Kepala Instalasi` title, nullable delegation-period end, grantor, and reason snapshots used by historical rendering.
  - A rendered delegated signature must match the target workflow's current checkpoint actor and timestamp; an older append-only exercise remains audit history but cannot identify a later permanent or delegated reprocessing action.
  - Supported workflow target models are protected by `pre_delete` guards, including queryset/bulk and cascading deletion, so an exercise cannot be orphaned.
  - Eligible delegate roles remain `ADMIN_UMUM` and `GUDANG`; either may have an optional active Puskesmas `facility` used to enforce Puskesmas/LPLPO same-facility scope. Other facility types are rejected for this link, and existing delegations stop resolving when that facility is deactivated or changes type. Role `PUSKESMAS` is never eligible to receive delegated authority.

### 4.3 Master data and item registry

- `items.Unit` (`units`): `code`, `name`, `description`
- `items.Category` (`categories`): `code`, `name`, `sort_order`
- `items.FundingSource` (`funding_sources`): `code`, `name`, `description`, `is_active`
- `items.Program` (`programs`): `code`, `name`, `description`, `is_active`
- `items.TherapeuticClass` (`therapeutic_classes`): `code`, `name`, `description`, `is_active`
- `items.Location` (`locations`): `code`, `name`, `description`, `is_active`
- `items.Supplier` (`suppliers`): `code`, `name`, `address`, `phone`, `email`, `notes`, `is_active`
- `items.Facility` (`facilities`): `code`, `name`, `address`, `phone`, `facility_type`, `is_active`
  - `facility_type` choices: `PUSKESMAS`, `RS`, `CLINIC`, `LABORATORIUM`
- `items.Item` (`items`):
  - `kode_barang` (unique, auto-generated `ITM-YYYY-NNNNN` when blank)
  - `barcode` (optional, unique when present, reserved for future scanner workflows)
  - `nama_barang`
  - `satuan` FK -> `Unit`
  - `kategori` FK -> `Category`
  - `is_program_item` — designated program item `[P]`
  - `is_essential` — designated essential item `[E]`
  - `program` FK -> `Program` (nullable)
  - M2M: `therapeutic_classes` -> `TherapeuticClass` (optional, multi-value reporting groups)
  - `requires_expiry_date` — item-level control for whether receiving/stock batches must capture an expiry date
  - `minimum_stock`, `description`, `is_active`
  - Index: `idx_item_category_program` on `(kategori, is_program_item)`

### 4.4 Stock and transactions

- `stock.Stock` (`stock`):
  - FKs: `item`, `location`, `sumber_dana`, `receiving_ref` (nullable)
  - Fields: `batch_lot`, `source_document_number`, `expiry_date` (nullable for non-expiring stock), `quantity`, `reserved`, `unit_price` (`max_digits=28`, `decimal_places=15`)
  - Semantics: `quantity` is physical stock, `reserved` is outbound stock already booked by active distribution documents, and `available_quantity = quantity - reserved` is the allocatable balance shown on LPLPO review, allocation, special-request, and stock summary surfaces
  - Unique: `uq_stock_batch` on `(item, location, batch_lot, sumber_dana, source_document_number)`
  - Checks: `quantity >= 0`, `reserved >= 0`
  - Indexes: `idx_stock_fefo`, `idx_stock_expiry`, `idx_stock_item_loc`, `idx_stock_source_doc`
  - Check constraints: `chk_stock_quantity` (`quantity >= 0`), `chk_stock_reserved_gte_0`, `chk_stock_reserved_lte_quantity` (`reserved <= quantity`)
  - Properties: `available_quantity`, `total_value`, `is_expired`, `is_near_expiry`

- `stock.Transaction` (`transactions`):
  - Types: `IN`, `OUT`, `ADJUST`, `RETURN`
  - Reference types: `RECEIVING`, `DISTRIBUTION`, `ADJUSTMENT`, `INITIAL_IMPORT`, `RECALL`, `EXPIRED`, `TRANSFER`, `ALLOCATION`
  - FKs: `item`, `location`, `sumber_dana` (nullable), `user`
  - Fields: `batch_lot`, `source_document_number`, `quantity`, `unit_price` (`max_digits=28`, `decimal_places=15`, nullable), `reference_type`, `reference_id`, `notes`, `created_at`
  - Indexes: `idx_trans_item_date`, `idx_trans_reference`, `idx_trans_source_doc`, `idx_trans_created`
  - Append-only ORM guards reject `save()` on an existing row, instance and queryset deletes, queryset updates, and bulk inserts with conflict updates. Django Admin disables add, change and delete.
  - Current workflows write `IN` and `OUT`; `RETURN` remains available in the enum but is not emitted by the main document flows verified on 2026-04-10

- `stock.OpeningBalanceImport` (`opening_balance_imports`):
  - Admin-only batch header for first-time stock bootstrap
  - Fields: `document_number` (unique), `effective_date`, `posted_at`, `notes`
  - FK: `created_by`
  - Report semantics: matching `INITIAL_IMPORT` transactions count as opening balance (`saldo_awal`) when `effective_date <= report.start_date`; when `report.start_date < effective_date <= report.end_date`, they count as in-period received stock

- `stock.SourceDocumentNumberClaim` (`source_document_number_claims`):
  - Shared uniqueness registry for new stock source document numbers
  - Fields: `document_number` (unique), `source_type` (`RECEIVING` or `OPENING_BALANCE`), `source_id`
  - Receiving creation/update and opening-balance confirmation claim numbers here in the same transaction so concurrent workflows cannot commit the same source-layer identifier

- `stock.OpeningBalanceImportItem` (`opening_balance_import_items`):
  - FKs: `opening_balance`, `item`, `location`, `sumber_dana`
  - Fields: `batch_lot`, `expiry_date`, `quantity`, `unit_price` (`max_digits=28`, `decimal_places=15`), `created_at`
  - Created only by the Stock Admin opening-balance CSV import; rows are treated as immutable audit detail

- `stock.StockTransfer` (`stock_transfers`):
  - Status: `DRAFT`, `COMPLETED`
  - `document_number` remains `NULL` in draft and is issued from the `STOCK_TRANSFER` rule at successful completion, using `transfer_date`
  - FKs: `source_location`, `destination_location`, `created_by`, `completed_by` (nullable)
  - Fields: `transfer_date`, `notes`, `completed_at`
  - Validation: source and destination locations must differ
  - Completion behavior: writes paired `Transaction(OUT)` and `Transaction(IN)` rows with `reference_type=TRANSFER`

- `stock.StockTransferItem` (`stock_transfer_items`):
  - FKs: `transfer`, `stock`, `item`
  - Fields: `quantity`, `notes`
  - Validation: quantity must be `> 0` and selected `item` must match the source stock batch

### 4.5 Procurement

- `procurement.ProcurementContract` (`procurement_contracts`):
  - Status: `DRAFT`, `SUBMITTED`, `APPROVED`, `CLOSED`, `CANCELLED`
  - Fields: `document_number` (`NULL` in draft; internal IMS number issued from `PROCUREMENT_CONTRACT` on submit using `contract_date`; no manual override), `external_document_number` (optional user-entered reference from another application), `contract_date`, `notes`, `cancel_reason`
  - FKs: `supplier`, `sumber_dana`, `created_by`, `submitted_by` (nullable), `approved_by` (nullable), `closed_by` (nullable), `cancelled_by` (nullable)
  - Timestamps: `submitted_at`, `approved_at`, `closed_at`, `cancelled_at`
  - Index: `idx_proc_contract_status_date`
  - Contract create/edit templates expose authenticated quick-create modals for `Supplier` and `FundingSource` through procurement-scoped POST endpoints that reuse receiving lookup validation
  - Django Admin keeps `contract_date` read-only once `document_number` exists because the issued number is bound to that business date.
  - Approval is restricted to Admin/Superuser or `KEPALA` with procurement approval scope and atomically creates or updates exactly one linked planned `receiving.Receiving(contract=this, is_planned=True)` document

- `procurement.ProcurementContractLine` (`procurement_contract_lines`):
  - FKs: `contract`, `item`
  - Fields: `original_quantity`, `original_unit_price` (`max_digits=23`, `decimal_places=10`), `notes`
  - Unique: `(contract, item)`

- `procurement.ProcurementAmendment` (`procurement_amendments`):
  - Status: `DRAFT`, `SUBMITTED`, `APPROVED`
  - Fields: `document_number` (`NULL` in draft; issued on submit from the configured `PROCUREMENT_AMENDMENT` period counter, default `SPJ/{year}/{month}/{seq}`), `amendment_date`, `notes`
  - FKs: `contract`, `created_by`, `submitted_by` (nullable), `approved_by` (nullable)
  - Timestamps: `submitted_at`, `approved_at`
  - Index: `idx_proc_amend_status_date`
  - Django Admin keeps `amendment_date` read-only once `document_number` exists because the issued number is bound to that business date.
  - Approval is restricted to Admin/Superuser or `KEPALA` with procurement approval scope, re-syncs the linked planned procurement receiving against the newly effective contract state, and rejects revised quantities below already received quantities

- `procurement.ProcurementAmendmentLine` (`procurement_amendment_lines`):
  - FKs: `amendment`, `contract_line`
  - Fields: `revised_quantity`, `revised_unit_price` (`max_digits=23`, `decimal_places=10`), `notes`
  - Unique: `(amendment, contract_line)`

### 4.6 Receiving

- `receiving.ReceivingTypeOption` (`receiving_type_options`): `code`, `name`, `is_active`, `is_system`, `requires_supplier`, `sort_order`
  - Single lookup source for receiving type dropdowns and labels. System rows include `PROCUREMENT` / `Pengadaan` and `GRANT` / `Hibah`; quick-create rows are non-system custom types.

- `receiving.Receiving` (`receivings`):
  - Application CSV records store a searchable `paper_reference` and link to a retained `core.StockImportBatch` with a protected FK.
  - Type code stored in `receiving_type`, validated against active `ReceivingTypeOption.code`
  - Status: `DRAFT`, `SUBMITTED`, `APPROVED`, `PARTIAL`, `RECEIVED`, `CLOSED`, `VERIFIED`, `CANCELLED`
  - Fields: `document_number` (system-issued, no manual override), `import_group` (nullable unique CSV grouping identity), `receiving_date`, `is_planned`, `grant_origin`, `program`, `closed_reason`, `cancel_reason`, `notes`
  - Regular/manual CSV receiving gets its official number atomically with stock posting; procurement-linked plans get it when the approved contract creates the plan; legacy manual plans get it on submit.
  - FKs: `contract` (nullable FK to `procurement.ProcurementContract`), `supplier` (nullable), `facility` (nullable), `sumber_dana`, `created_by`, `verified_by` (nullable), `approved_by` (nullable), `closed_by` (nullable), `cancelled_by` (nullable)
  - Timestamps: `verified_at`, `approved_at`, `closed_at`, `cancelled_at`
  - Index: `idx_recv_status_date`
  - Properties: `receiving_type_label`
  - `receiving_type_label` resolves labels from active `ReceivingTypeOption` rows, with a code-level fallback for migration-adjacent states.

- `receiving.ReceivingItem` (`receiving_items`):
  - FKs: `receiving`, `order_item` (nullable), `item`, `location` (nullable), `settlement_distribution_item` (nullable), `posted_sumber_dana` (nullable), `received_by` (nullable)
  - Fields: `quantity`, `batch_lot`, `expiry_date` (nullable only when `item.requires_expiry_date=False`), `unit_price` (`max_digits=23`, `decimal_places=10`), `posted_source_document_number`, `received_at`, `created_at`
  - `posted_sumber_dana` and `posted_source_document_number` retain the exact stock layer written for the item so corrections can reverse imported row-level funding overrides deterministically.
  - Property: `total_price`

- `receiving.ReceivingDocument` (`receiving_documents`):
  - FK: `receiving`
  - File fields: `file`, `file_name`, `file_type`, `uploaded_at`
  - `file` uses private filesystem storage rooted at `PRIVATE_MEDIA_ROOT`; user access is mediated by the authenticated receiving download route rather than `MEDIA_URL`

- `receiving.ReceivingOrderItem` (`receiving_order_items`):
  - FKs: `receiving`, `item`, `contract_line` (nullable FK to `procurement.ProcurementContractLine`)
  - Fields: `planned_quantity`, `received_quantity`, `unit_price` (`max_digits=23`, `decimal_places=10`), `notes`, `is_cancelled`, `cancel_reason`
  - Property: `remaining_quantity`

### 4.6 Distribution

- Application CSV distributions store a nullable unique `import_group`, a searchable `paper_reference`, and a protected FK to `core.StockImportBatch`.

- `distribution.Distribution` (`distributions`):
  - Type: `LPLPO`, `SPECIAL_REQUEST`; `ALLOCATION` is no longer a document type
  - Status: `DRAFT`, `SUBMITTED`, `VERIFIED`, `PREPARED`, `DISTRIBUTED`, `REJECTED`
  - Allocation workflow auto-generates child distributions directly in `VERIFIED`; historical `GENERATED` rows were migrated to `VERIFIED`
  - Current regular/special-request workflow is `DRAFT/REJECTED -> PREPARED -> SUBMITTED -> VERIFIED -> DISTRIBUTED`
  - Generated LPLPO draft distributions keep the reviewed LPLPO quantities immutable on the distribution edit screen; that edit step is limited to batch selection, notes, staff, and other header metadata
  - Manual LPLPO distributions can also be created from `/distribution/lplpo/create/` as an operational fallback when monthly LPLPO documents are not yet available. These records still use `distribution_type=LPLPO` and the same numbering/reporting bucket, but they do not have an `lplpo_source` document and therefore remain editable like normal draft distributions.
  - Workflow includes manual reset action back to `DRAFT` from `SUBMITTED`, `VERIFIED`, `PREPARED`, and `REJECTED` (but not from `DISTRIBUTED`)
  - Provides `kepala_instalasi` and `petugas` assignments logic for print outputs
  - Fields: `document_number` (`NULL` before commitment; system-issued on submit from the LPLPO or Permintaan Khusus rule using `request_date`; no manual override), `request_date`, `program`, `distributed_date`, `notes`, `ocr_text`
  - FKs: `facility`, `created_by`, `verified_by` (nullable), `approved_by` (nullable), `allocation` (nullable, links to parent `allocation.Allocation` for auto-generated distributions)
  - Indexes: `idx_dist_status_date`, `idx_dist_facility_date`

- `distribution.DistributionItem` (`distribution_items`):
  - FKs: `distribution`, `item`, `stock` (nullable)
  - Fields: `quantity_requested`, `quantity_approved` (nullable), `reserved_quantity`, `issued_batch_lot`, `issued_expiry_date`, `issued_unit_price` (`max_digits=28`, `decimal_places=15`, nullable), `notes`, `created_at`
  - `reserved_quantity` stores how much stock is currently booked for that row so reservation release/reapply remains deterministic across edits, standalone reset/step-back, allocation step-back, delete, and final fulfillment
  - FKs also include `issued_sumber_dana` (nullable) to preserve the book-value source used when stock is distributed
  - Check constraints: `chk_dist_item_qty_requested_gte_0`, `chk_dist_item_qty_approved_gte_0` (NULL or `>= 0`), `chk_dist_item_reserved_gte_0`; zero is allowed for LPLPO-derived lines

- `distribution.DistributionStaffAssignment` (`distribution_staff_assignments`):
  - FKs: `distribution`, `user`
  - Purpose: stores staff involved in a distribution document, surfaces them in detail/print output, and acts as the object-level authorization source for draft/rejected preparation, submission, and final fulfillment
  - Constraint: unique pair per (`distribution`, `user`)

### 4.7 Allocation

The Allocation create wizard preselects the logged-in creator as Petugas. The draft saves the submitted selection, including an empty selection. Editing loads the saved assignments. Submission requires at least one assigned Petugas.

Allocation approval snapshots all parent assigned staff into each generated child DistributionStaffAssignment. Child detail and SBBK list every assigned name, including each name under Yang Menyerahkan, ordered by full name then username. Historical children with no assignments display the current parent staff without backfilling historical rows; existing child assignments always take precedence. Step-back deletes child assignments with the children; re-approval snapshots the then-current parent staff. Workflow actors and delegated signers remain separate from assigned staff.

The allocation wizard posts matrix cells as `alloc_<form_row_index>_<facility_id>` on create and edit. The server validates quantities and selected facilities before writing and resolves rows through their saved form instances; deleted rows are excluded.

- `allocation.Allocation` (`allocations`):
  - Status: `DRAFT`, `SUBMITTED`, `APPROVED`, `PARTIALLY_FULFILLED`, `FULFILLED`, `REJECTED` (`REJECTED` is defined but currently unreachable: rejection sets `DRAFT`; a stock shortage at approval leaves the allocation `SUBMITTED`)
  - Fields: `document_number` (`NULL` in draft; issued from the Allocation rule on submit using `allocation_date`), `title`, `allocation_date`, `referensi`, `notes`, `rejection_reason`
  - FKs: `created_by`, `submitted_by` (nullable), `approved_by` (nullable)
  - Timestamps: `submitted_at`, `approved_at`
  - Index: `idx_alloc_status_date` on `(status, allocation_date)`
  - Approval atomically generates one `Distribution(type=SPECIAL_REQUEST, allocation=this, status=VERIFIED)` per facility and issues each child from the normal Permintaan Khusus counter.
  - `allocation_id`, not a separate distribution type, identifies origin. Children appear in both the general Permintaan Khusus report and the allocation-origin report and remain parent-managed.
  - `title` is required on create, draft edit, and submit. The allocation list shows the title and supports title search. Legacy untitled records display a dash.
  - Funding source is derived from each selected stock batch rather than stored on the allocation header
  - Stock deduction occurs at each child Distribution's delivery confirmation, not on the Allocation itself
  - Allocation auto-transitions to `PARTIALLY_FULFILLED` / `FULFILLED` based on child Distribution delivery progress

- `allocation.AllocationItem` (`allocation_items`):
  - FKs: `allocation`, `item`, `stock` (nullable)
  - Fields: `total_qty_available` (snapshot at draft time), `notes`
  - Property: `total_qty_allocated` (computed sum of child facility allocations)

- `allocation.AllocationItemFacility` (`allocation_item_facilities`):
  - FKs: `allocation_item`, `facility`
  - Fields: `qty_allocated`
  - Unique: `(allocation_item, facility)`
  - Quantities are locked after approval

- `allocation.AllocationFacility` (`allocation_facilities`):
  - FKs: `allocation`, `facility`
  - Purpose: header-level facility selection for the matrix UI
  - Unique: `(allocation, facility)`

- `allocation.AllocationStaffAssignment` (`allocation_staff_assignments`):
  - FKs: `allocation`, `user`
  - Unique: `(allocation, user)`

### 4.8 Recall

- `recall.Recall` (`recalls`):
  - Status: `DRAFT`, `SUBMITTED`, `VERIFIED`, `COMPLETED`
  - Fields: `document_number` (`NULL` in draft; issued from the Recall rule on submit using `recall_date`), `recall_date`, `notes`
  - FKs: `supplier`, `created_by`, `verified_by` (nullable), `completed_by` (nullable)
  - Timestamps: `verified_at`, `completed_at`

- `recall.RecallItem` (`recall_items`):
  - FKs: `recall`, `item`, `stock`
  - Fields: `quantity`, `notes`, `created_at`
  - Check constraint: `chk_recall_item_quantity_gt_0` (`quantity > 0`)

### 4.9 Expired

- `expired.Expired` (`expired_docs`):
  - Status: `DRAFT`, `SUBMITTED`, `VERIFIED`, `DISPOSED`
  - Fields: `document_number` (`NULL` in draft; issued from the Expired rule on submit using `report_date`), `report_date`, `notes`
  - FKs: `created_by`, `verified_by` (nullable), `disposed_by` (nullable)
  - Timestamps: `verified_at`, `disposed_at`

- `expired.ExpiredItem` (`expired_items`):
  - FKs: `expired`, `item`, `stock`
  - Fields: `quantity`, `notes`, `created_at`
  - Check constraint: `chk_expired_item_quantity_gt_0` (`quantity > 0`)

### 4.10 Stock opname

- `stock_opname.StockOpname` (`stock_opnames`):
  - Period type: `MONTHLY`, `QUARTERLY`, `SEMESTER`, `YEARLY`
  - Status: `DRAFT`, `IN_PROGRESS`, `COMPLETED`
  - Fields: `document_number` (`NULL` in draft; issued from the Stock Opname rule on start using `period_end`), `period_start`, `period_end`, `notes`, `completed_at`
  - FK: `created_by`, `completed_by` (nullable)
  - M2M: `categories` -> `items.Category`, `assigned_to` -> `users.User`

- `stock_opname.StockOpnameItem` (`stock_opname_items`):
  - FKs: `stock_opname`, `stock`
  - Fields: `system_quantity`, `actual_quantity` (nullable), `completion_stock_quantity` (nullable), `notes`, `created_at`, `updated_at`
  - `system_quantity` is the frozen stock snapshot from opname start; `completion_stock_quantity` freezes the refreshed stock quantity when the opname is completed so completed views/reports do not recalculate against later live stock movements.
  - Unique: `(stock_opname, stock)`

### 4.11 Reports

- Instalasi Farmasi `Rincian Persediaan` (`/reports/`) and `Rekap Persediaan`
  (`/reports/rekap/`) use the same ledger movement rules for the selected dates.
  Posted `OUT` movements for `DISTRIBUTION`, `ALLOCATION`, and `RECALL` reduce
  the closing balance through the distribution column. Allocation approval
  reserves stock. Delivery confirmation posts the movement counted by the reports.
  Rincian keeps the item, location, batch, funding source, document, and unit
  price of each layer. Rekap values each movement at its recorded unit price
  and calculates separate subtotals for each funding source ID. HTML, print,
  and Excel use the resulting report rows.
  Rincian accepts `q`, `location`, `sumber_dana`, `category`, `layout`, `sort`,
  `page_size`, and `page` alongside the reporting dates. Django validates the
  filters and sorts the full result before pagination. htmx updates the results
  section through the same authenticated report view. `format=excel`,
  `format=excel-analysis`, and `format=print` use all matching rows. The formatted
  workbook and print view retain category grouping. The flat analysis workbook
  follows the screen sort. Both workbooks record the period and applied criteria.
  Rekap funding and category rows link to Rincian with the same period and
  corresponding IDs, including the explicit filter for unknown funding.
- Rincian, Rekap, Penerimaan Hibah, Pengadaan, Kadaluarsa, Pengeluaran
  (including the Distribution variants), and Puskesmas Riwayat Penerimaan use
  inclusive calendar dates. The end date must precede the start date plus
  24 calendar months, with the anniversary day clamped to the target month.
- Riwayat Penomoran (`/reports/riwayat-penomoran/`) shows 50 ledger issues per
  HTML page and preserves the document type and year across page links.
  `Cetak` opens `format=print` with the applied filters and shows all matching
  issues. `format=excel` exports all matches when the result contains rows.
  Both formats share the report export quota.
- `reports`: Contains views, templates, and services for inventory, expiry, receiving, outbound, and document-numbering-history reporting with Excel export capabilities. Report HTML displays monetary amounts to two Indonesian decimal digits while Decimal calculations and Excel exports retain their existing precision. Numbering history reads the immutable `DocumentNumberIssue` ledger, including complete VOID reason/actor/time metadata with explicit unknown fallbacks, rather than inferring issuance from current workflow tables. The procurement receiving report includes `Receiving.contract.document_number` so realized receipts can be traced back to SPJ contracts. The combined outbound recap remains available on `/reports/pengeluaran/`; the distribution module exposes route-based variants for all distributions, `SPECIAL_REQUEST`, allocation origin (`allocation_id IS NOT NULL`), and `LPLPO` under `/distribution/report/*`. Reporting aggregates data from other apps. `reports.ReportPermission` is an unmanaged permission marker used to provision the `reports.view_reports` Django permission. Global report views (including the `distribution:distribution_report*` variants) additionally require `reports` module scope `VIEW` or higher.
- `stock` also exposes an Instalasi Farmasi-facing read-only `/stock/puskesmas-stock/` page that computes current Puskesmas stock from the latest usable yearly LPLPO baseline plus later same-year `CONFIRMED` receipt confirmations minus later same-year detailed consumption. The page is intentionally non-CRUD and hidden from `PUSKESMAS` role users.
  Outside verified inventory coverage, Puskesmas-side `Rincian Persediaan` retains this historical source model. Within coverage, Persediaan/Rincian/Rekap share original-layer journal accounting as described in the Feature 2 section; an LPLPO is not required.
  `Rincian Persediaan` labels the calculated balance `Stok Akhir Digital`. HTML/print and the Excel `Sumber dan Cakupan` sheet expose the selected facility, period-end month, each active scoped facility's baseline month/status and adjustment window, included receipt/consumption detail-row counts, and skipped-baseline coverage. Draft LPLPO is usable; rejected statuses are excluded. Quarter/semester filters select the ending-stock cutoff, not a movement-only start/end range. All-facility item balances are summed, so negative-row counts describe aggregated balances and can mask individual facility shortages. Numbering is continuous across categories. Valid empty Excel exports retain an explanation distinguishing missing baselines, no active facilities, or no resulting item rows; invalid filters remain HTML errors. Authorization, stock calculations, routes, and import formats are unchanged.
  Historical Rekap fallback retains per-document `lplpo.LPLPOItem.harga_satuan` valuation; journal coverage uses original prices. Both aggregate categories through the shared snapshot.
  Puskesmas-side Rincian/Rekap filters offer yearly, quarterly (`Triwulan I-IV`), semester (`Semester I-II`) and validated custom-month intervals with matching links to Persediaan.

### 4.12 Puskesmas

- `puskesmas.PuskesmasReceiptConfirmation` (`puskesmas_sbbks`):
  - Fields: `document_number` (auto-generated `RCVCONF-YYYYMM-XXXXX` when blank), `received_date`, `status` (`DRAFT` / `CONFIRMED`), `notes`
  - FKs: `facility` (puskesmas only), `distribution` (nullable OneToOne to `distribution.Distribution`), `created_by`
  - Indexes: `idx_sbbk_facility_date` on `(facility, received_date)`
  - Purpose: receiver-side confirmation header for goods actually received from Instalasi Farmasi; source of truth for Puskesmas receipt history and monthly LPLPO `penerimaan`
  - Behavior: linked operational receipts can be saved as `DRAFT` when goods are incomplete; only `CONFIRMED` rows are treated as finalized receipt data for LPLPO
  - Compatibility: legacy migrated rows may remain `distribution=NULL` and are still editable through a dedicated compatibility path

- `puskesmas.PuskesmasReceiptConfirmationItem` (`puskesmas_sbbk_items`):
  - FKs: `sbbk`, `item`, `distribution_item` (nullable FK to `distribution.DistributionItem`)
  - Fields: `quantity`, `unit_price` (`max_digits=28`, `decimal_places=15`), `batch_lot`, `expiry_date`, `notes`, `created_at`
  - Behavior: linked operational rows are now copied directly from checked `distribution_item` source rows, one stored row per confirmed source line; duplicate/manual split rows remain possible only on legacy compatibility edits
  - Compatibility: legacy migrated rows may remain `distribution_item=NULL`; new operational rows are expected to carry source linkage
  - Derived usage: same-facility/month aggregates from `sbbk.status='CONFIRMED'` feed LPLPO `penerimaan` totals and weighted-average `harga_satuan` autofill

- `puskesmas.PuskesmasSubunit` (`puskesmas_subunits`):
  - Purpose: facility-specific reporting bucket for treatment rooms and helper sites
  - Fields: `name`, `subunit_type`, `sort_order`, `is_active`
  - FKs: `facility` (puskesmas only)
  - Constraint: unique `(facility, name)`

- `puskesmas.PuskesmasConsumption` (`puskesmas_consumptions`):
  - Purpose: monthly detailed consumption header per Puskesmas
  - Fields: `bulan`, `tahun`, `notes`
  - FKs: `facility` (puskesmas only), `created_by`, `updated_by` (nullable)
  - Constraint: unique `(facility, bulan, tahun)`
  - Index: `idx_pkcons_fac_period` on `(facility, tahun, bulan)`

- `puskesmas.PuskesmasConsumptionEntry` (`puskesmas_consumption_entries`):
  - Purpose: normalized item-by-subunit quantity rows for one monthly detailed-consumption document
  - FKs: `consumption`, `item`, `subunit`
  - Fields: `quantity`
  - Constraint: unique `(consumption, item, subunit)`
  - Summed per item, same facility/month, into `lplpo.LPLPOItem.pemakaian`

- `puskesmas.PuskesmasRequest` (`puskesmas_requests`):
  - Status: `DRAFT`, `SUBMITTED`, `APPROVED`, `REJECTED`
  - Fields: `document_number` (auto-generated `REQ-YYYYMM-XXXXX` when blank), `request_date`, `notes`, `rejection_reason`
  - FKs: `facility` (puskesmas only), `program` (nullable), `created_by`, `approved_by` (nullable), `distribution` (nullable OneToOne)
  - Timestamps: `approved_at`
  - Indexes: `idx_pkreq_status_date`, `idx_pkreq_facility_date`

- `puskesmas.PuskesmasRequestItem` (`puskesmas_request_items`):
  - FKs: `request`, `item`
  - Fields: `quantity_requested`, `quantity_approved` (nullable), `notes`

Puskesmas stock self-check:

- Route `/puskesmas/stok/` is a read-only view, not a database model.
- It selects the latest same-year LPLPO for the logged-in Puskesmas user's linked facility, excluding `REJECTED_PUSKESMAS` and `REJECTED_PIC`.
- It renders each selected `LPLPOItem` with digital stock (`stock_keseluruhan`), recorded physical stock (`stock_gudang_puskesmas`), and the difference for manual reconciliation.

### 4.13 LPLPO

- `lplpo.LPLPO` (`lplpos`):
  - Status: `DRAFT`, `SUBMITTED`, `PIC_VERIFIED`, `REJECTED_PUSKESMAS`, `REVIEWED`, `REJECTED_PIC`, `APPROVED`, `DISTRIBUTED`, `CLOSED`
  - Fields: `bulan`, `tahun`, `document_number` (auto-generated `LPLPO-YYYYMM-XXXXX` when blank), `rejection_reason`, `notes`
  - FKs: `facility` (puskesmas only), `created_by`, `verified_by` (nullable), `reviewed_by` (nullable), `approved_by` (nullable), `distribution` (nullable OneToOne)
  - Timestamps: `submitted_at`, `verified_at`, `reviewed_at`, `approved_at`
  - Constraints/Indexes: `uq_lplpo_facility_period` unique on `(facility, bulan, tahun)`, `idx_lplpo_facility_period` on `(facility, tahun, bulan)`, `idx_lplpo_status` on `(status)`
  - Workflow is `DRAFT -> SUBMITTED -> PIC_VERIFIED -> APPROVED -> CLOSED` for active documents; `REVIEWED` remains as a legacy compatibility status for older rows.
  - Navbar LPLPO activity counts intersect queue/detail visibility with verification/review or legacy-finalize authority via `lplpo.access.pending_lplpo_queryset`. Non-super-admin documents must have `submitted_at` to be counted, matching the queue. Kepala notifications cover legacy `REVIEWED` work only; active delegates receive legacy work only within their existing facility/queue scope. `APPROVED` / `CLOSED` history is not pending work. This does not introduce a Kepala checkpoint for new documents.
  - The active rejection loop is `SUBMITTED -> REJECTED_PUSKESMAS`. The legacy `REVIEWED -> REJECTED_PIC` loop remains only for older documents. The `ADMIN` role has an override to reject active no-distribution LPLPO documents from later pre-distribution statuses back to `REJECTED_PUSKESMAS`; `ADMIN_UMUM` does not receive this override.
  - Successful rejection returns to detail only if the actor retains access to the resulting stage, otherwise to the LPLPO queue with a success message. Cross-facility GUDANG rejection to `REJECTED_PUSKESMAS` and Kepala rejection to `REJECTED_PIC` must not redirect into an inaccessible detail page; rejected-stage facility boundaries remain unchanged.
  - While the generated distribution is still pending fulfillment, an approved LPLPO may also be returned to `REJECTED_PUSKESMAS` by cancelling its generated distribution with a required rejection reason

- `lplpo.LPLPOItem` (`lplpo_items`):
  - FKs: `lplpo`, `item`
  - Puskesmas fields: `stock_awal`, `penerimaan`, `harga_satuan` (`max_digits=23`, `decimal_places=10`), `pemakaian`, `stock_gudang_puskesmas`, `waktu_kosong`, `permintaan_jumlah`, `permintaan_alasan`
  - Computed fields (auto): `persediaan` (`stock_awal + penerimaan`), `stock_keseluruhan`, `stock_optimum`, `jumlah_kebutuhan`
  - IF fields: `pemberian_jumlah` (nullable), `pemberian_alasan`
  - Audit: `penerimaan_auto_filled`
  - Create flow is locked to the active server-calendar year and must be contiguous from January; each facility can only create the earliest missing month for that year
  - The first January document in the active server year is the annual bootstrap baseline; the create/edit UI explains that `stock_awal` is entered manually from facility opening records
  - That same January bootstrap still keeps `stock_awal` manual, but may auto-suggest `penerimaan`, set `penerimaan_auto_filled=True`, and fill `harga_satuan` from the same-month confirmed receipt weighted average while remaining editable by the operator
  - February onward auto-fills `stock_awal` from the previous month's LPLPO for the same facility when that prior document exists and is not `REJECTED_PUSKESMAS` or `REJECTED_PIC`; negative closing balances are carried forward as-is so operators can see and correct underreported stock
- February onward derives `penerimaan` from same-facility/month `puskesmas.PuskesmasReceiptConfirmationItem.quantity` totals
- February onward derives `harga_satuan` from the weighted-average same-facility/month `puskesmas.PuskesmasReceiptConfirmationItem.unit_price` values and falls back to the previous month's LPLPO unit price when there is no new receipt
- `pemakaian` is now derived from same-facility/month `puskesmas.PuskesmasConsumptionEntry.quantity` totals and is read-only on the LPLPO edit screen
- Draft/rejected rows can also be updated through the XLSX offline-entry round trip; import updates only `stock_awal`, `penerimaan`, `harga_satuan`, `stock_gudang_puskesmas`, `waktu_kosong`, `permintaan_jumlah`, and `permintaan_alasan`, then recomputes derived fields server-side while preserving `pemakaian` and reviewer fields

## 5) Stock Mutation Checkpoints

Operational mutation points (from app behavior and admin import logic):

- Procurement contract/amendment approval is restricted to Admin/Superuser or `KEPALA` with procurement approval scope and never mutates stock; it only creates or re-syncs the linked planned receiving execution document.
- Procurement contract cancellation is a soft-cancel workflow, not a delete. `DRAFT` and `SUBMITTED` SPJ can be cancelled with a required reason. `APPROVED` SPJ can be cancelled only while the linked planned receiving is still unused: not `PARTIAL` / `RECEIVED` / `CLOSED`, with no `ReceivingItem` rows and no received quantity; unused linked receiving plans are marked `CANCELLED` with the same reason/user/time. Once procurement receiving has any realization or completed receiving status, cancellation is blocked and users must use amendment/close workflow.
- Procurement-linked receiving leftovers are closed audit-first through procurement amendments; direct receiving-side close-items cancellation is reserved for non-contract planned receivings.
- Receiving verify/receive path posts `Transaction(IN)` and updates/creates `Stock` with the receiving source document number. This is normally `Receiving.document_number`; migrated historical collisions continue on their existing disambiguated receiving stock layer. Manual regular receiving normalizes blank Batch/Lot input to `"-"` before posting the receiving item, stock row, and ledger transaction.
- Regular receiving edit/delete is an auditable correction workflow for `VERIFIED` documents, restricted to superusers/Admin plus roles `GUDANG` and `KEPALA` with receiving operate access. It never deletes historical ledger rows: edit atomically reverses the current receiving stock effect with `Transaction(OUT)` rows, rewrites the current `ReceivingItem` rows, and posts corrected `Transaction(IN)` rows; delete marks the header `CANCELLED` and appends reversal `Transaction(OUT)` rows. Once numbered, `receiving_date` is immutable because it is bound to `DocumentNumberIssue.business_date`; both the correction form and the locked update preserve it against forged POST values. Both actions are blocked when reversing would make stock quantity fall below reserved stock or below zero, and reversal preserves zero-quantity `Stock` rows instead of deleting them so draft workflows with protected stock references remain valid. Corrected reposting may reuse an unreserved zero-quantity receiving stock row with updated expiry or unit price; normal receiving and planned receiving execution still reject same-source metadata mismatches. Correction forms preserve an existing expiry date for a non-expiring item when the browser omits the optional expiry field. When a CSV-imported receiving item used a row-level `sumber_dana_code` override, `ReceivingItem.posted_sumber_dana` and `posted_source_document_number` record the actual stock layer so reversal writes the correction `OUT` against that layer rather than assuming the header `Receiving.sumber_dana`.
- Receiving `document_number` values are system-issued and claimed against opening-balance import document numbers; candidate numbers already owned by `SourceDocumentNumberClaim` or `OpeningBalanceImport` are skipped so source-layer identifiers remain workflow-unique.
- An issued Receiving `document_number` is immutable and its source-document claim survives cancellation/deletion so the number cannot be reused.
- Receiving CSV admin import (`import-csv/`) posts:
  - `Receiving(status=VERIFIED)`
  - `ReceivingItem` with `posted_sumber_dana` / `posted_source_document_number` set to the effective row stock layer
  - `Stock(source_document_number=document_number)` update/create
  - `Transaction(IN, source_document_number=document_number)`
  - Rows are grouped by `import_group`; the first row supplies header-level values, while row-level `sumber_dana_code` and `location_code` can override header defaults. The official `document_number` is issued only after the group has passed validation, in the same transaction as stock posting.
- Receiving CSV admin template download (`export-csv-template/`) returns a blank `receiving_template.csv` with the exact columns accepted by the dedicated importer and does not mutate data.
- Opening balance CSV admin import (`/admin/stock/stock/opening-balance/import-csv/`) is restricted to superuser / role `ADMIN`. Generic Stock admin import plus direct Stock add/change/delete mutations are disabled so stock cannot be written without ledger transactions. Upload first validates and renders a preview; only the explicit `Konfirmasi Import` submit posts:
  - `OpeningBalanceImport`
  - `OpeningBalanceImportItem`
  - `Stock(source_document_number=<opening-balance source layer>, receiving_ref=NULL)` update/create
  - `Transaction(IN, source_document_number=<opening-balance source layer>, reference_type=INITIAL_IMPORT, reference_id=OpeningBalanceImport.pk)`
- Opening balance CSV template download (`/admin/stock/stock/opening-balance/export-csv-template/`) returns `opening_balance_template.csv`. The importer accepts comma or semicolon delimiters, uses one consistent non-future `effective_date` per `document_number` for report classification, accepts `receiving_date` only as a compatibility alias, rejects populated `receiving_type` / `supplier_code` columns, rejects or serializes `document_number` collisions with receiving documents or non-opening-balance source-document claims, validates destination decimal precision before preview, rejects negative `unit_price`, accepts decimal-comma prices such as `8893,31985` and preserves up to 15 decimal places and 13 whole digits, generates blank batches with document identity on first import, rejects duplicate stock-layer rows in the same CSV, and rejects same-source-document collisions with different `expiry_date` or exact `unit_price`. Reimporting a posted opening-balance `document_number` is allowed for partial completion: rows whose exact stock-layer total already exists are skipped, higher totals for an existing layer post only the quantity delta, and new rows under the same document are posted to the existing `OpeningBalanceImport`; these reimport rows must provide `batch_lot` explicitly so row-number-based generated batches cannot drift across partial files. Legacy migrated receiving/opening-balance document-number collisions may reuse the posted opening-balance `document_number`; new rows remain on the migrated `OBI-...` source layer instead of the receiving layer.
- Reports classify dedicated opening-balance `INITIAL_IMPORT` rows by `effective_date`: rows effective on/before the report start count as `saldo_awal`, while rows effective after the start and within the report period count as `nilai_terima` so ending stock stays aligned with posted stock. Later-year opening balance is derived from the prior ledger balance and does not require re-import. Legacy unlinked `INITIAL_IMPORT` rows still use compatibility behavior: rows up to the report start date count as opening balance, and rows after the start date count as in-period received stock.
- LPLPO approval/finalize creates a Distribution document mapped 1:1, marks the LPLPO `APPROVED`, and closes the LPLPO once the linked Distribution reaches `DISTRIBUTED`.
- For generated LPLPO draft distributions, the preparation edit UI displays both requested and approved quantities for reference but locks those values and rejects added/deleted rows; users only assign batches and preparation metadata there.
- Generated LPLPO distributions cannot use the generic delete action. While still pending distribution, assigned distribution preparers or fallback distribution approvers with LPLPO module scope `OPERATE` may use `/distribution/<pk>/return-lplpo-to-puskesmas/` with a required reason to cancel the generated distribution and return the parent LPLPO to `REJECTED_PUSKESMAS`.
- Distribution:
  - verification and distribution validations use `Stock.available_quantity` (`quantity - reserved`) when checking the selected batch
  - prepare phase updates document status only (no stock mutation and no reservation write)
  - draft/rejected preparation, submission, and final standalone distribution are restricted to assigned `DistributionStaffAssignment` users, with approve-scope users as a fallback only when no staff assignments exist
  - reset-to-draft, step-back, and delete use that same object-level assignee/fallback authorization rule before their status guards run
  - verify phase locks and re-checks the submitted distribution plus selected stock rows, then increments `Stock.reserved` while copying the same amount into `DistributionItem.reserved_quantity`; rejection also locks and re-checks submitted state
  - reset-to-draft, step-back from `VERIFIED`, generated-LPLPO reversal, and delete release `reserved` using `DistributionItem.reserved_quantity` for standalone distributions, while allocation-generated child distributions release reservations only through parent allocation step-back
  - once a document number is issued, its exact business date and numbering scope remain immutable across editable step-back states; repeated issuance rejects a binding mismatch
  - generated-LPLPO reversal uses the same object-level assignee/fallback authorization as preparation actions and requires LPLPO module scope `OPERATE`
  - distribute phase decreases `Stock.quantity`, clears the matching reserved balance, snapshots the issued batch/value fields, and posts `Transaction(OUT)`
- Recall verify decreases stock and posts `Transaction(OUT, reference_type=RECALL)`
- Expired verify is restricted to Kepala/Admin approvers, locks and re-checks the submitted document plus affected stock rows, decreases stock exactly once, and posts `Transaction(OUT, reference_type=EXPIRED)`. After verification, Gudang/Kepala/Admin users with expired operate scope may mark the document `DISPOSED` to finalize the physical disposal audit stamp without another stock mutation.
- Stock transfer complete posts paired `OUT` and `IN` transfer transactions and adjusts source/destination stock
- Stock opname start issues the number from `period_end`, freezes the counting scope, and makes the header view-only after Draft in both the operational workflow and Django Admin. Completion requires at least one counted row and no remaining uncounted snapshot rows, records `status=COMPLETED`, `completed_by`, `completed_at`, and each row's `completion_stock_quantity`, and does not mutate `Stock` or write `Transaction` rows. `GUDANG` / operate-scope users may complete only when the physical count matches the current refreshed stock quantity for every counted row; if any current discrepancy remains, completion requires stock-opname approve scope (`KEPALA`/Admin/superuser by default). In-progress views compare `Stok Fisik` to live refreshed `Stock.quantity`; completed views and reports compare against the frozen `completion_stock_quantity`.
- Allocation:
  - Approval phase auto-generates `Distribution(type=SPECIAL_REQUEST, allocation_id=<parent>, status=VERIFIED)` per facility, issues each child from the shared Permintaan Khusus sequence, and reserves the selected stock for each child row
  - A generated child's delegated signer is resolved from the current parent Allocation `approve` exercise. No duplicate child `verify` exercise is created, preserving parent step-back deletion of generated children.
  - Generated children remain included in Permintaan Khusus and Allocation reports, but the standalone Permintaan Khusus operational queue and notification count require `allocation IS NULL`; direct Distribution detail hides parent links and Allocation actions when the user lacks the corresponding Allocation permission
  - For legacy generated children, the initial `verified_by` / `verified_at` values identify the same create-and-number checkpoint and are retained as migrated `DocumentNumberIssue` issuance metadata
  - Stepping an approved allocation back releases those child reservations before deleting the generated distributions
  - Per-distribution delivery confirmation decreases `Stock.quantity`, clears the child's reserved balance, and posts `Transaction(OUT, reference_type=ALLOCATION, reference_id=allocation.pk)`
  - Parent Allocation auto-transitions to `PARTIALLY_FULFILLED` / `FULFILLED` based on child distribution delivery progress

## 6) Settings and Security Model

From `backend/config/settings.py`:

- `AUTH_USER_MODEL = "users.User"`
- `APP_VERSION` is loaded from root `VERSION` (semantic version `MAJOR.MINOR.PATCH`)
- `SECRET_KEY` loaded from environment and required (`os.environ[...]`)
- `django-auditlog` is installed for database-backed create/update/delete history on selected critical models; the initial audit-log webview is available through Django Admin `/admin/`
- `DEBUG` defaults to `False` unless overridden by environment
- `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` are environment-driven comma-separated lists
- `AUTH_AUDIT_TRUSTED_PROXIES` is an environment-driven comma-separated list of trusted immediate reverse proxy IPs/CIDRs for authentication logging, centralized error logging, and django-axes client-IP lockout resolution. When unset, client IPs are derived from `REMOTE_ADDR`. `X-Forwarded-For` is accepted only from a trusted immediate proxy and only when the forwarded chain is syntactically valid. Reverse-proxy deployments must configure this setting before relying on IP-wide Axes lockouts; otherwise the shared proxy address can become the lockout key for all users behind it.
- `FEATURE_ALLOCATION_UI_ENABLED` is still loaded into settings for compatibility/tests, but current runtime routing and navigation rely on permissions/module scope instead of branching on this flag
- Static assets are collected to `STATIC_ROOT = backend/staticfiles` and served by `whitenoise.middleware.WhiteNoiseMiddleware` using `STORAGES["staticfiles"] = "whitenoise.storage.CompressedStaticFilesStorage"`. The `default` storage alias remains Django `FileSystemStorage` for uploaded media, so this staticfiles setting does not replace media-file handling.
- The frontend build uses Bun 1.3.14 for package management and commands, Node.js 24 for the Tailwind CLI, and Tailwind CSS 4.3.3 during development/CI. `backend/static_src/css/app.css` imports scoped component layers including `workflow.css`, `reports.css`, `stock-transfer-form.css`, `receiving-forms.css`, and `allocation-forms.css`; these sources are outside Django static discovery. Their committed generated output `backend/static/css/app.tailwind.css` is discoverable and collected by the existing staticfiles/WhiteNoise path. The desktop and Puskesmas dashboards, Item List, desktop stock list/cards/transaction history, Puskesmas stock report and stock self-check, stock transfer list/detail/create, procurement contract/amendment create/edit, receiving lists/details and active forms, allocation list/detail/create/edit, other Wave 4 workflow lists/details, reports and numbering history, four Puskesmas read-only reports, user detail and delegation list/create/revoke, login, lockout, and password-change pages load it through `base_tailwind.html` without Bootstrap CSS; centralized error pages load it directly as standalone responses. Other desktop templates stay on `base.html` with Bootstrap CSS. Both desktop bases retain Bootstrap JavaScript. Production does not need Bun or Node.
- `AUTHENTICATION_BACKENDS` order:
  1. `axes.backends.AxesStandaloneBackend`
  2. `django.contrib.auth.backends.ModelBackend`
- `PRIVATE_MEDIA_ROOT` is environment-configurable and defaults to `backend/private_media`. Receiving attachments and opening-balance CSV preview files use this private tree. The `import_previews/opening_balance/` subdirectory holds 30-minute previews. Confirm and cancel require the uploading user and the preview token in the current session. Expired files can be removed by `python manage.py cleanup_import_previews`.
- `auditlog.middleware.AuditlogMiddleware` is loaded after Django `AuthenticationMiddleware` so auditlog can attach the logged-in actor to `LogEntry` rows
- `axes.middleware.AxesMiddleware` included after standard auth/session middleware
- `AUDITLOG_INCLUDE_TRACKING_MODELS` registers critical user/access, master-data, operational-header, and `Stock` models. No custom IMS audit-log page is implemented yet.
- Auditlog does not replace `stock.Transaction`, and signal-driven audit entries do not automatically cover `bulk_create`, `bulk_update`, or `QuerySet.update()` changes. User bulk activate/deactivate avoids `QuerySet.update()` and saves locked rows individually so account-status changes are captured.
- `AXES_FAILURE_LIMIT = 5`, `AXES_COOLOFF_TIME = 0.5`, `AXES_RESET_ON_SUCCESS = False`
- `AXES_LOCKOUT_PARAMETERS = ["username", "ip_address"]` and `AXES_CLIENT_IP_CALLABLE = "apps.core.client_ip.get_axes_client_ip"`, so django-axes locks repeated failures by submitted username and by the trusted-proxy-resolved source IP. Username lockout blocks distributed attempts against one account; source-IP lockout blocks password spraying across many usernames from one resolved source.
- Successful login cleanup is handled by `apps.core.audit_logging.reset_successful_username_attempts`, which deletes only failed attempts for the successful username and preserves unrelated failures for the same resolved source IP.
- Request throttling uses `django-ratelimit` with settings-backed defaults:
  - `LOGIN_RATE_LIMIT = 10/m`
  - `USER_BULK_ACTION_RATE_LIMIT = 10/m`
  - `USER_MUTATION_RATE_LIMIT = 20/m`
  - `ITEM_MUTATION_RATE_LIMIT = 20/m` (shared by item lookup quick-create POSTs plus receiving and procurement lookup quick-create POSTs)
  - `RECEIVING_MUTATION_RATE_LIMIT = 20/m`
  - `DISTRIBUTION_IMPORT_RATE_LIMIT = 20/m`
  - `USER_PASSWORD_RESET_RATE_LIMIT = 5/m`
  - `PASSWORD_CHANGE_RATE_LIMIT = 5/m`
  - `PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT = 20/m` (legacy `PUSKESMAS_SBBK_MUTATION_RATE_LIMIT` remains accepted as fallback)
  - `PUSKESMAS_CONSUMPTION_MUTATION_RATE_LIMIT = 20/m`
  - `PROCUREMENT_MUTATION_RATE_LIMIT = 20/m`
  - `LPLPO_IMPORT_RATE_LIMIT = 5/h`
  - `PUSKESMAS_OPENING_TEMPLATE_RATE_LIMIT = 10/m` (shared per-user quota for GET and HEAD on `/puskesmas/saldo-awal/template/`)
  - `REPORT_EXPORT_RATE_LIMIT = 20/m` (one per-user quota for requests with a
    nonempty `format` across the seven `reports:*` views, four Distribution
    variants of Pengeluaran, and five Puskesmas report views. GET on
    `items:item_export` and GET/HEAD on `stock:stock_export_csv` share that quota.)
- Rate-limited requests are rendered through the centralized error pipeline as HTTP `429`
- `EMAIL_BACKEND` is environment-configurable and defaults to Django's console backend
- `DJANGO_LOG_LEVEL` controls the Django logger level and defaults to `WARNING`
- `DATA_UPLOAD_MAX_NUMBER_FIELDS` defaults to `10000` to support wide LPLPO and similar bulk forms
- Session hardening: `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SAMESITE="Lax"`, browser-close expiry
- Session lifetime: `SESSION_COOKIE_AGE = 3600` with a sliding expiry. `SESSION_SAVE_EVERY_REQUEST` is `False`; `apps.core.middleware.SessionSlidingExpiryMiddleware` (right after `SessionMiddleware`) marks an accessed, non-empty session modified, and so rewrites its DB row with a fresh expiry, only when the last save is at least `SESSION_REFRESH_INTERVAL` seconds old (default 300, clamped to half of `SESSION_COOKIE_AGE`). Idle sessions still expire one hour after their last save, so the effective idle timeout is between `SESSION_COOKIE_AGE - SESSION_REFRESH_INTERVAL` and `SESSION_COOKIE_AGE`. The refresh time is kept in the session key `_refreshed_at`.
- Module scopes are cached per `User` instance in autocommit mode. Scope checks in transactions read live rows so uncommitted values cannot persist in the cache after rollback. See `backend/apps/users/AGENTS.md`.
- CSRF hardening: `CSRF_COOKIE_HTTPONLY`, `CSRF_COOKIE_SAMESITE="Lax"`
- Additional hardening when `DJANGO_DEBUG=False`: secure cookies, HSTS, frame deny, SSL redirect toggle, referrer policy. The legacy generic `DEBUG` environment variable remains a lower-priority compatibility fallback.

## 7) CSV Import Contract

### User creation CSV

The main application Users page (`/users/`) exposes Import CSV to callers with
add-user authorization (superuser, Django `users.add_user`, or USERS module scope
MANAGE). `/users/import/` handles upload/preview and CSRF-protected confirm/cancel
POSTs under `USER_MUTATION_RATE_LIMIT`; `/users/import/template/` downloads a blank
template. This is not a Django Admin import.

Exact headers: `username,full_name,nip,email,role,facility_code,is_active,password`.
UTF-8 with optional BOM, comma/semicolon separators, up to 1 MiB and 25 rows.
The shared CSV upload sampler tolerates a UTF-8 character split at the sample
boundary; the user importer additionally decodes and checks the entire file.
All headers are required; optional profile values may be blank. `is_active` must
be `true` or `false`. Roles exclude ADMIN. Facility codes resolve active Puskesmas:
required for PUSKESMAS, optional for ADMIN_UMUM/GUDANG, forbidden for other roles.
Initial passwords are required (maximum 1024 characters), validated with user context, and hashed before
preview storage. Password changes at first login are not mandatory. Role-default
module scopes and role groups are provisioned; custom privileges cannot be imported.
Existing usernames/nonblank emails and in-file duplicates are rejected
case-insensitively; existing users are never updated.

`users.UserImportBatch` stores UUID, actor FK, expiry and JSON rows containing
password hashes, never plaintext. It is not registered in Admin or auditlog.
Previews expire after 15 minutes, are bound to their actor, and are deleted on
successful confirmation/cancellation. Expired rows are purged on import-page
access/new preview; schedule `python manage.py cleanup_user_imports` at least
every 15 minutes for cleanup during idle periods. Deploy with `manage.py migrate`.

`users.UserCreationLock` provides a singleton row lock shared by import confirmation
and ordinary `UserCreateForm.save()` creation. Confirmation reloads actor/module
access and locks/revalidates facilities, creates each user through save signals
and consumes the preview in one transaction. Errors roll back users, scopes and
audit entries. CLI/Admin creation and account edits do not share this lock;
case-insensitive identity uniqueness is not a global database constraint.

### Generic admin import

- Uses django-import-export resources in `backend/apps/items/admin.py`
- `skip_unchanged = True` is enabled in multiple resources
- Standard flow includes dry-run then confirm import in admin UI
- `StockResource` remains configured for sanitized stock export, but generic Stock import is disabled. Initial stock must use the dedicated opening-balance importer below so stock and ledger rows are created together.

### Dedicated receiving CSV import

Defined in `backend/apps/receiving/admin.py` (`ReceivingAdmin.import_csv_view`):

- Endpoint: `/admin/receiving/receiving/import-csv/`
- The legacy Admin upload posts immediately and retains its header format. Access requires the warehouse import role gate plus Django Admin access and add permission.
- Template endpoint: `/admin/receiving/receiving/export-csv-template/`, returning `receiving_template.csv` with the importer headers only
- Required columns: `import_group`, `receiving_date`, `item_code`, `sumber_dana_code`, `location_code`, `quantity` (`quantity` must be a finite decimal greater than `0`)
- Optional columns: `receiving_type` (defaults to `GRANT`), `supplier_code`, `batch_lot`, `expiry_date`, `unit_price`
- Rows are grouped by `import_group`; first-row supplier and header values seed the parent `Receiving`. `import_group` is never copied into the official number field.
- An already-posted `import_group`, a future `receiving_date`, or an inactive item, funding source, location, supplier, or receiving type rejects the upload. Later rows may leave `receiving_date`, `receiving_type`, and `supplier_code` blank to inherit the first row. Any supplied value for those fields must match the first row's CSV value. The legacy import reports the first validation error and posts nothing if validation fails.
- Row-level `sumber_dana_code` and `location_code` may override the first-row values for each line item; the effective row funding/source layer is retained on `ReceivingItem` for later correction reversal.
- Blank `expiry_date` values in the dedicated receiving import are accepted only for items with `requires_expiry_date=False`; older sentinel `2099-12-31` values are normalized by follow-up data migrations rather than being generated for new imports
- The follow-up item backfill migration marks legacy catalog items with null-expiry stock/receiving history as `requires_expiry_date=False`, and the opening-balance importer follows the same conditional blank-expiry rule
- Historical copied sentinel dates in `DistributionItem.issued_expiry_date` and `PuskesmasReceiptConfirmationItem.expiry_date` are normalized to `NULL` by follow-up data migrations so downstream history and reports do not keep rendering `31/12/2099`
- Parser-level validation normalizes CSV headers and text cells with stripped NFC text, rejects null bytes anywhere in the parsed CSV, enforces model-backed maximum lengths before saving, and rejects receiving/expiry dates whose years are outside `1000` through `9999`
- Supported date formats in parser:
  - `DD/MM/YYYY`
  - `YYYY-MM-DD`
  - `DD-MM-YYYY`
  - `DD/MM/YY`
- Decimal parser supports comma decimal separator and rejects blank, `0`, negative, `NaN`, and `Infinity` quantities
- Runs in `@transaction.atomic`

### Warehouse movement CSV imports

- `/receiving/import/` and `/distribution/import/` use an actor-bound, 15-minute `core.StockImportBatch` preview. Preview validates the full file and displays document lines and stock quantities. Confirmation revalidates current data and commits documents, numbering, stock, ledger and batch provenance together. Confirmed batches retain their actor and username snapshot, filename, reason and confirmation time, and clear their staged rows. New valid previews purge expired unconfirmed batches.
- Application CSV downloads and column guides use Indonesian headers, including `grup_impor` and `nomor_dokumen_asli`. The upload parser also accepts the previous English headers and normalizes them to the same internal fields. Each module enforces a unique group, including groups on existing legacy Receiving imports. Paper references appear in document details and are searchable in the lists.
- Receiving posts regular `VERIFIED` documents. Distribution posts standalone `DISTRIBUTED` documents for `SPECIAL_REQUEST` or manual `LPLPO`, using `request_date` for numbering and the supplied `distributed_date` as the actual delivery date. Its privileged confirmation checks cumulative approved quantities against exact locked source layers and posts the issued snapshots and `OUT` movements without consuming other documents' reservations. Puskesmas confirms actual receipt separately.
- Distribution CSV identifies a stock layer by item, batch, funding source, and IMS source-document number. It resolves the location when there is exactly one match, shows it in preview, and rechecks the same stock row at confirmation. Legacy uploads can still supply `kode_lokasi` or `location_code` to select a verified location.
- Pengeluaran HTML and Excel filter imported distribution rows by `distributed_date` and other rows by `request_date`. Both display the date used as **Tanggal Acuan**.
- Rekap and stock cards use the confirmation day's ledger timestamps. Use the warehouse imports for movements still missing from the live stock balance. See [CSV templates and examples](backend/seed/README.md#warehouse-movement-imports) for the accepted columns.

## Print and Admin presentation

Wave 8 standalone print pages load the generated Tailwind stylesheet with scoped rules in `backend/static_src/css/print.css`. Named A4 page rules keep stock cards and expired documents portrait, and wide Stock Opname, expired audit and LPLPO reports landscape. Repeated table headings, row/signature break protection and print-only control hiding are shared. Embedded desktop reports retain their content and report-specific styles while using named A4 page sizes and white paper backgrounds. Django Admin keeps native Admin CSS; only the two import-guide overrides load scoped `admin/css/ims-import.css`, without application Tailwind preflight. Views, route names, workflow checkpoints, import formats and stock calculations are unchanged. The LPLPO submitted-queue print button uses the existing external print handler to comply with the unchanged CSP.

## 8) Documentation Maintenance Policy

If model fields, routes, settings, permission logic, or import behavior change:

1. Update this file first.
2. Update `docs/application_reference.md` when functional descriptions change, and the owning app's `AGENTS.md` when workflow guidance changes. Keep root `README.md` focused on orientation and links, and root `AGENTS.md` focused on shared rules (under 150 lines); update them only when their summaries, shared instructions, or links change.
3. Update `docs/developer_guide.md` when developer workflow, release, or documentation-process guidance changes.
4. Update `backend/seed/README.md` when CSV import behavior, columns, or ordering changes.
5. Verify references against Context7 primary IDs:
   - `/django/django`
   - `/websites/django-import-export_readthedocs_io_en`
   - `/jazzband/django-axes`
   - `/jazzband/django-auditlog`


## Wave 9 presentation dependency cleanup

All IMS surfaces use the generated Tailwind stylesheet. `base.html` aliases the Tailwind desktop shell; native Django Admin styling remains isolated. Bound-field rendering replaces remaining Crispy calls, and unused helpers, Crispy packages/settings, Bootstrap CSS, legacy stylesheets and the Tom Select Bootstrap theme are removed. Bootstrap JavaScript, behavior hooks, Bootstrap Icons, Flatpickr and the CSP remain. No route, model, workflow, permission or stock calculation changes. The historical `CrispyAuthenticationForm` class name remains a compatibility name for the existing Django AuthenticationForm subclass; it does not import Crispy.

## v2.0.0 presentation release closeout

Wave 9 is merged through PR #311 (`1a7c305`). VERSION advances from `1.35.0` to `2.0.0` to mark the completed CSS implementation and changed presentation/dependency contract. This closeout changes documentation/version metadata only; the schema, routes, permissions and stock/workflow contracts above are unchanged. See [the migration closeout](docs/css-refactoring/MIGRATION_CLOSEOUT.md) for requirement-level evidence and the still-pending native PWA/device acceptance tracked in issue #309. Bootstrap JavaScript/behavior styles, Bootstrap Icons, Flatpickr and native Admin remain intentional dependencies.
