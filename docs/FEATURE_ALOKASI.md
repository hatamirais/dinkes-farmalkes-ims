# Feature: Alokasi (Allocation Orchestrator)

> Functional description of the Alokasi feature. This is the source document for the allocation business flow; [ALLOCATION_IMPLEMENTATION.md](ALLOCATION_IMPLEMENTATION.md) is a historical design draft. When anything here conflicts with the code, the code wins: see `backend/apps/allocation/`, `backend/apps/allocation/AGENTS.md`, and `SYSTEM_MODEL.md`. Document numbers come from the central numbering service (`/settings/numbering/`); this file only lists the current defaults.

## Overview

Alokasi is a pre-distribution planning and orchestration feature for the government pharmacy warehouse (Instalasi Farmasi). It formalizes the existing informal allocation printout process into a documented, approval-gated workflow that auto-generates distribution records per facility.

**Business context:** The warehouse receives items from Kemenkes, APBD, Hibah, etc. and must distribute them to multiple Puskesmas and Rumah Sakit based on need. Previously, allocation plans were printed and undocumented — distributions were created manually with no traceability back to the allocation decision.

---

## Flow

```
Draft → Submitted → Approved (Kepala Instalasi) → Child Distributions auto-created in VERIFIED → Partially Fulfilled → Fulfilled
```

An approved allocation can be stepped back to `Submitted` by an approver; this releases the child reservations, voids the child numbers, and deletes the generated children.

---

## Hard Rules

- Quantities are set in **Draft only** — immutable after approval
- Cannot over-allocate: `SUM(qty per facility) <= stock available` per item
- Rejection returns to Draft — fully editable again (the `REJECTED` status value exists on the model but no code path sets it)
- Approval triggers **atomic generation** of all distributions simultaneously (one per facility)
- Approval **reserves** the selected stock for each child distribution; physical stock is deducted **at delivery confirmation**, not at approval
- Warehouse is the **only party** that confirms delivery — no facility-side interaction
- Quantities on generated distributions are **locked** — cannot be edited post-approval
- Alokasi header **does not** store `sumber_dana`; funding source follows the selected stock batch per item
- Each generated distribution is created as `distribution_type=SPECIAL_REQUEST` with `allocation` pointing at the parent (`ALLOCATION` is no longer a distribution type), `status=VERIFIED`, and `verified_by` / `verified_at` filled from the allocation approver

---

## Status Lifecycle

### Alokasi Status
| Status | Description |
|---|---|
| `draft` | Being created, fully editable |
| `submitted` | Sent for approval, locked from editing |
| `approved` | Kepala Instalasi approved, distributions auto-generated |
| `partially_fulfilled` | Some distributions confirmed delivered |
| `fulfilled` | All distributions confirmed delivered |
| `rejected` | Defined on the model but currently unreachable: rejection by Kepala Instalasi sets the status back to `draft` and stores `rejection_reason` |

### Distribution Status (per facility)
| Status | Description |
|---|---|
| `verified` | Auto-created from Alokasi approval and ready for warehouse preparation |
| `prepared` | Warehouse has prepared the items |
| `distributed` | Warehouse confirmed delivery and stock has been posted out |

---

## Data Model

```
Alokasi
├── id                        bigint, PK
├── nomor_alokasi             string, issued on submit by the `ALLOCATION` numbering rule (default `ALK-{year}-{seq}`, e.g. ALK-2025-0042); empty while draft
├── title                     string, required on draft save and submission
├── referensi                 string, nullable (BAST number, SP, etc.)
├── tanggal_alokasi           date
├── catatan                   string, nullable
├── status                    enum (see above)
├── created_by                FK → User
├── submitted_at              timestamp, nullable
├── approved_by               FK → User, nullable
├── approved_at               timestamp, nullable
├── rejection_reason          string, nullable
│
├── AlokasiItems[]
│   ├── id                    bigint, PK
│   ├── alokasi_id            FK → Alokasi
│   ├── item_id               FK → Item
│   ├── stock_id              FK → Stock (nullable while draft is incomplete)
│   ├── total_qty_available   integer (snapshot at draft time)
│   ├── total_qty_allocated   integer (sum of all facility allocations)
│   │
│   └── AlokasiItemFacilities[]
│       ├── id                bigint, PK
│       ├── alokasi_item_id   FK → AlokasiItem
│       ├── facility_id       FK → Facility
│       └── qty_allocated     integer (LOCKED after approval)
│
└── Distributions[]           (auto-generated on approval, one per facility)
    ├── id                    bigint, PK
    ├── nomor_distribusi      string, issued on approval by the `DISTRIBUTION_SPECIAL_REQUEST` rule (default `440/{seq}/KD.F/{year}`, e.g. 440/1/KD.F/2025)
    ├── alokasi_id            FK → Alokasi (traceability link)
    ├── facility_id           FK → Facility
    ├── status                enum: verified | prepared | distributed
    ├── verified_by           FK → User, nullable
    ├── verified_at           timestamp, nullable
    ├── distributed_date      date, nullable
    │
    └── DistributionItems[]   (copied from AlokasiItemFacilities, immutable)
        ├── id                bigint, PK
        ├── distribution_id   FK → Distribution
        ├── item_id           FK → Item
        ├── stock_id          FK → Stock
        ├── quantity_requested / quantity_approved
        ├── issued_batch_lot / issued_expiry_date / issued_unit_price / issued_sumber_dana
        └── notes
```

---

## Validation Rules

### On Submit
- Per item: `SUM(AlokasiItemFacilities.qty_allocated) <= AlokasiItem.total_qty_available`
- At least 1 selected facility, 1 assigned staff, and 1 item row must be present
- Each item row must already choose a stock batch
- No null or zero quantities across all persisted facility allocations

### On Approval
- Re-validate stock availability (stock may have changed between draft and approval)
- If stock is insufficient at approval time, the approval fails with an error message and nothing is generated or written. The allocation stays `submitted`; it is not returned to draft automatically. An approver can then reject it (which returns it to draft) or the stock can be corrected and approval retried. Note: the error text currently still says "Alokasi dikembalikan ke Draft"; that wording does not match the behavior

### Auto-close Alokasi
- When all child `Distributions` have status `distributed` → Alokasi auto-transitions to `fulfilled`

---

## Business Logic

### Stock Deduction Timing
- Stock is **NOT deducted at approval**; it is **reserved** for each generated child (reservations reduce `Stock.available_quantity`)
- Physical stock is deducted, and `Transaction(OUT, reference_type=ALLOCATION)` rows are written, when a child Distribution status changes to `distributed`
- Step-back of an approved allocation releases the reservations

### Auto-generation of Distributions
- Triggered atomically on approval
- One `Distribution` record per unique `facility_id` in `AlokasiItemFacilities`
- Each generated child distribution starts in `VERIFIED`, because allocation approval already re-validates stock and approved quantities
- `DistributionItems` are copied from `AlokasiItemFacilities` into immutable requested/approved quantities plus issued batch/value snapshots

### Numbering
All numbers are issued by `apps.core.numbering` from rules configured at `/settings/numbering/`; users cannot type official numbers or edit counters. Defaults (as seeded by core migration `0004`; the live templates may have been changed by an administrator):

- **Nomor Alokasi** — rule `ALLOCATION`, default `ALK-{year}-{seq}`, yearly reset, 4-digit padding, e.g. `ALK-2025-0042`. Issued on submit using `allocation_date`; drafts have no number.
- **Nomor Distribusi (children)** — rule `DISTRIBUTION_SPECIAL_REQUEST`, default `440/{seq}/KD.F/{year}`, yearly reset, no zero padding, e.g. `440/1/KD.F/2025`. Children share the counter with standalone Permintaan Khusus and are issued at approval.
- Step-back voids the issued child numbers; numbers are never reused.

The earlier formats `ALC-YYYYMM-XXXXX` and `DIST-YYYYMM-XXXXX` were never part of the live numbering rules.

---

## UI Screens

### Screen 1 — Alokasi List
- Table/list of all Alokasi records
- Columns: Nomor, Item count, Facility count, Petugas count, Tanggal, Status
- Progress bar per row showing delivery completion (distributed / total distributions)
- Filter by: keyword search + status
- CTA: "Buat Alokasi" → creates new Draft

### Screen 2 — Create/Edit Draft (4-step form)
**Step 1 — Info Umum**
- Nomor Alokasi (read-only; issued on submit, so empty while the allocation is a draft)
- Judul Alokasi (optional)
- Referensi / BAST / SP (optional)
- Tanggal Alokasi (defaults to today)
- Catatan (optional)
- Pilih fasilitas tujuan
- Pilih petugas

**Step 2 — Pilih Item**
- Select items from inventory
- Select batch per item
- System shows available stock per batch

**Step 3 — Alokasi per Fasilitas**
- Table: Item | Batch Stok | Stok Tersedia | Total Dialokasi | Per Fasilitas breakdown
- Per-facility qty input inline per item
- Real-time validation: total allocated vs available — red warning if over-allocated
- Cannot proceed to next step if any item is over-allocated

**Step 4 — Review & Kirim**
- Read-only summary of all items and per-facility quantities
- Submit button → status changes to `submitted`

### Screen 3 — Approval View (Kepala Instalasi)
- Read-only — no editing allowed
- Shows: Info Umum, summary table of distributions that will be created (per facility: item count, total qty, total value)
- Alert: "After approval, distributions will be auto-generated and cannot be changed"
- Actions:
  - **Tolak** → modal with required rejection reason field → status back to `draft`
  - **Setujui & Buat Distribusi** → atomic approval + distribution generation

### Screen 4 — Post-Approval Distribution Tracking
- Header: Alokasi info + approved by + approved at
- Table of all generated distributions:
  - Columns: Fasilitas | Nomor Distribusi | Status | Disiapkan Oleh | Action
  - Action per row: "Siapkan", "Konfirmasi Kirim" (when status = `prepared`) atau "Lihat Detail"
- Lock notice: "Quantities are locked and cannot be changed after approval"
- Alokasi auto-closes when all rows show `distributed`

---

## Reports Integration

Alokasi-generated distributions must appear in the Reports module with:
- `sumber_dana` traceable through the selected stock batch and `issued_sumber_dana` snapshot on each child distribution item
- `alokasi_id` linkable in distribution detail
- Distribution quantities count toward **Total Distribusi** in the filtered date range report
- The Alokasi itself is filterable as a separate report view (planned vs actual per facility)

---

## Permissions

Allocation is gated by Django permissions plus the Allocation module scope (`ModuleAccess`), and approval, rejection, and step-back also accept an active Allocation-specific Acting Kepala delegation. See `backend/apps/allocation/AGENTS.md` ("Permissions") and `backend/apps/users/access.py`. The per-child prepare and deliver actions are governed by the code paths in `backend/apps/allocation/views.py` and `services.py`; this document does not restate them.

At a high level: warehouse staff create and submit drafts, and Kepala Instalasi (or an authorized delegate) approves or rejects.

---

## Open Questions / Out of Scope for MVP

- Partial delivery per distribution (delivering some items today, rest later) — **out of scope MVP**, all-or-nothing per distribution
- Facility-side confirmation — **out of scope**, warehouse confirms only
- Alokasi amendment after approval — **not allowed**, rejection + new draft is the correction flow
- Stock reservation at approval time — **implemented**: approval reserves the selected batches for each child distribution
- Print layout for Surat Alokasi and Surat Distribusi — **to be designed**
- Kepala Instalasi approval dashboard — **to be designed**
