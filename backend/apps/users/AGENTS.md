# users AGENTS.md

App-specific guidance for accounts, roles, module scopes, Acting Kepala authority, and user audit behavior.

## Permissions And Roles

- Puskesmas initial-opening review/posting allows superusers or role `GUDANG` with LPLPO module scope `OPERATE` or higher, across active facilities and with a different preparer/verifier. This explicit checkpoint exception grants no other Puskesmas mutations. Other roles cannot gain it from scope, report permissions or delegation alone.
- Active `KEPALA` users with LPLPO scope `VIEW` or higher may inspect SUBMITTED/REJECTED/POSTED opening documents across active Puskesmas through can_inspect_openings. This is read-only oversight, with no draft/cancelled access, mutation authority or general report/facility bypass. The bell includes informational submitted-opening notices without granting review actions. Existing scope values/defaults are unchanged.
- Puskesmas Stock Opname uses separate `OpnameAuthority` grants per facility and action. Assigned `GUDANG` reviewers may close a complete count with open discrepancies. Adjustment approval, posted-receipt correction and reopening require the corresponding grant plus LPLPO module scope `OPERATE` or higher and a different requester and approver.

- `apps.users.User` is the configured auth model.
- Role changes through the user edit form re-baseline module scopes on the server. With scope-management rights (superuser or Users module `MANAGE`), a role change whose posted scopes all still equal the previous stored/effective scopes (the client did not re-baseline) is saved with the new role's defaults; any deviation is treated as the admin's explicit choice and saved as posted. Without scope-management rights, a role change saves the new role's defaults, the same bound as user creation without those rights; unchanged roles never touch scopes. Re-baselining only ever applies `ROLE_DEFAULT_SCOPES` and never exceeds what the actor could grant explicitly. `static/js/user-form.js` keeps pre-selecting the same defaults client-side.
- `ModuleAccess` supplements Django permissions. Scopes are `NONE`, `VIEW`, `OPERATE`, `APPROVE`, and `MANAGE`; default role scopes live in `apps.users.access`.
- Navigation loads explicit module scopes in batches and applies role defaults for missing rows. An explicit NONE still overrides the role default. Navigation and authorization checks share the per-instance scope cache; decisions taken after a row lock must reload the actor.
- Elevated module scope alone does not turn a user into an approver where the owning workflow also requires role `ADMIN` / `KEPALA`.
- `AUDITOR` keeps read-only scopes for directly authorized pages. Its sidebar is report-only, and its dashboard must not link into operational menu pages.
- User-management denials raise `PermissionDenied` and use centralized error rendering.

## Module-Scope Cache And Group Sync

- `get_user_module_scope` loads every explicit `ModuleAccess` row of a user with one query and keeps the `{module: scope}` map on that `User` instance (`_module_scope_cache`). Results, role-default fallbacks and denial rules are identical to the former per-call query; only the number of queries changed. `request.user` therefore pays one query per request however many scope checks the context processors, decorators and views perform.
- Freshly fetched `User` instances carry no cache. Authority paths (`lock_authority_user_state`, `resolve_approval_authority(for_update=True)`, `AuthorityDelegationCreateForm.save`, Puskesmas `locked_actor`) must keep reloading the actor from the database after locking; never pass a request-scoped instance into a post-lock decision.
- Code that writes `ModuleAccess` rows and then re-reads scopes on a user instance already used for scope checks must call `invalidate_module_scope_cache(user)`. `ensure_default_module_access`, `_save_role_default_module_scopes` and the create/update forms already do. `ModuleAccess` save/delete signals clear the cache of every live instance of that user in the current thread, and `User.refresh_from_db()` clears its own; `QuerySet.update()` cannot signal, so reload the user in that case.
- `sync_user_group` (role group, `is_staff`, default `ModuleAccess` seeding) runs on create, on full saves and whenever `update_fields` names `role`, `is_superuser` or `is_staff`. Saves restricted to other fields, notably the `last_login` update on every login, skip it.
- `/users/acting-authority/` is paginated at 25 delegations per page with the model's `-starts_at, module, pk` ordering; `can_revoke` and status badges are computed for the visible page only.

## Acting Kepala

- Temporary authority uses `AuthorityDelegation`; never change `User.role` to model an acting appointment.
- Only superusers, `ADMIN`, and `KEPALA` manage delegations under `/users/acting-authority/`.
- Delegates must be active `ADMIN_UMUM` or `GUDANG` users with existing access to the delegated module.
- `ADMIN_UMUM` and `GUDANG` may have an optional active Puskesmas facility link for Puskesmas/LPLPO delegation. Other facility types are not valid delegate links. `PUSKESMAS` still requires a Puskesmas facility but is never an eligible delegate.
- The create form rejects a `starts_at` earlier than now minus a 5-minute tolerance (`START_BACKDATE_TOLERANCE`), so delegations cannot be back-dated; there is no edit form, only create and revoke.
- Delegations are module-specific and either finite with timezone-aware bounds or open-ended (`ends_at=NULL`, `Sampai dicabut`). Non-revoked delegations cannot overlap for one module.
- Creation locks and reloads the grantor, delegate, and their relevant module-access rows; facility-bound creation then locks the linked facility and revalidates it as an active Puskesmas before inserting any delegation rows.
- Revocation locks and reloads the actor plus relevant module access before locking the delegation, then rechecks both module authority and the current end time. A finite delegation at or past `ends_at` remains naturally `Berakhir` and must not receive revocation actor/time/reason metadata.
- The delegation create form uses the locally vendored Flatpickr 4.6.13 assets to guarantee Indonesian, 24-hour `DD/MM/YYYY HH:mm` controls while preserving the Django `YYYY-MM-DDTHH:mm` submission format; keep its no-JavaScript native `datetime-local` fallback valid.
- The delegation create and revoke pages use the Tailwind desktop base. Keep the create form's stable `div_id_*` field wrapper IDs, radio/checkbox names, and Flatpickr hooks; `authority-delegation-form.js` uses them to hide/disable the end field for open-ended duration. The revoke form retains its CSRF-protected reason field and destructive POST action.
- Delegation supplements, rather than replaces, the permanent Kepala.
- Approval workflows lock and reload the actor plus relevant module access before resolving permanent authority. Facility-bound delegations then lock/recheck the linked active Puskesmas facility before candidate delegations, and recheck eligibility and current time before locking the workflow row.
- Transactional authority decisions expose that locked actor; workflow checkpoint fields and delegated audit snapshots must use it. Facility-bound workflows must also use it for their post-lock object-scope check.
- Exercised authority creates append-only `AuthorityExercise` actor/title/grant snapshots so historical output continues to identify the real actor as `Plh. Kepala Instalasi` after expiry, revocation, or profile changes.
- Any workflow target referenced by `AuthorityExercise` is protected from instance, queryset/bulk, and cascading hard deletion so the generic audit reference cannot be orphaned.
- Render a delegated signature only when its `AuthorityExercise` actor and timestamp match the workflow object's current checkpoint actor and timestamp. Historical exercises remain append-only but must not override a later permanent or delegated action after step-back and reprocessing.
- Delegation never grants settings access, user management, Django Admin, facility bypass, or unrelated module access.

## Mutation Throttling And Audit

- CSV creation lives on `/users/import/` in the main application, with template at `/users/import/template/`. Both require add-user authorization. Preview/confirm/cancel POSTs use `user_mutation_ratelimit`.
- Import accepts only new users and role-default scopes; never import ADMIN, direct permissions, staff/superuser flags or arbitrary module scopes. See SYSTEM_MODEL.md and seed/README.md for the exact CSV contract.
- `UserImportBatch` is private, actor-bound, single-use staging with a 15-minute expiry and hashed passwords only. Never expose hashes in templates, logs, Admin or auditlog. Schedule `cleanup_user_imports` every 15 minutes; completion/cancellation removes staging immediately.
- `UserCreationLock` serializes import confirmation and ordinary create-form saves. Keep duplicate revalidation and per-user save/signals inside this transaction. CLI/Admin and account edits do not participate; do not claim global case-insensitive database uniqueness.
- Password validation runs after ModelForm populates the user, so similarity validators receive user context. Imported initial passwords do not force a first-login change.

- `@user_mutation_ratelimit` covers user create, update, toggle-active, delete, delegation creation, and delegation revocation.
- Password-reset and password-change flows use their dedicated settings-backed limits.
- `django-auditlog` records database-backed create/update/delete history for selected critical models; its current UI is the `LogEntry` Django Admin at `/admin/`, not a custom IMS sidebar page.
- Auditlog is signal-driven and does not automatically cover `bulk_create`, `bulk_update`, or `QuerySet.update()`. Critical bulk paths need explicit workflow logs or tests where row-level history is required.
- Password and access audit events go to the `security` logger through `apps.core.audit_logging` (never new tables): `admin_password_reset` is emitted after a successful admin reset in `user_reset_password` (actor, target; never the password), and `user_access_change` comes from `m2m_changed` receivers in `apps/users/signals.py` for `User.groups` and `User.user_permissions` (only effective changes, actor from the django-auditlog request context). The role-to-group sync logs its net change once with `source=role_sync`. `ModuleAccess` scope changes are already recorded by django-auditlog.
- User bulk activate/deactivate intentionally locks rows and calls per-row `save(update_fields=["is_active"])` so each status change emits an audit entry.


### Puskesmas report authorization (#313)

The read-only `puskesmas_reports` module is independent of central REPORTS.
PUSKESMAS defaults to VIEW; ADMIN, KEPALA, ADMIN_UMUM, GUDANG, and AUDITOR default
to NONE. NONE explicitly denies access; higher scopes provide only read access.
Without staff capabilities, a reader needs an active Puskesmas facility link and
is forced to it, including for Excel exports and forged facility parameters.

To authorize internal staff, set `Laporan Puskesmas` to VIEW in user module access,
then explicitly assign `users.select_puskesmas_report_facility` through Django
Admin user/group permissions. Also assign `users.aggregate_puskesmas_reports`
only when all-facility aggregation is authorized. Aggregation requires both
permissions; these capabilities cannot widen role PUSKESMAS access. AUDITOR
remains read-only and sees the report submenu without operational navigation.
Selection-only staff default to the first active Puskesmas; invalid selections
denied with 403 never widen to all facilities. Superusers retain full scope.

Deployment: run `python manage.py migrate` to register both custom permissions
and the new module choice. No account/group permission backfill is performed.
Existing accounts without a new module row use role defaults immediately;
new/save provisioning seeds that row. Existing explicit module rows are preserved.
Optional `python manage.py sync_module_access` materializes missing rows without
`--overwrite`; do not reset customized scopes. Existing generic Reports grants
are retained but do not authorize these facility reports. Review staff grants
individually; no staff cross-facility grants are automatic.
