# Story 20.1 — "My Organization" Menu (`/organization`), `BU_LEAD` / `TEAM_LEAD` Delegation, Scoped IAM Invitation & Scope-Filtered Activity Log

- **Date**: 2026-11-17
- **Story / Sprint Key**: `20-1-menu-mon-organisation-delegation-bu-team-lead-invitation-iam-et-audit-scope` (`Epic 20`, resolves `IAM-ORG-DELEGATION-01`)
- **Capability(ies)**: `CAP-050`, `CAP-051`, `CAP-058`, `CAP-065`, `CAP-067` (updated in `docs/product/capabilities.yaml`) — classification: `feature | ux | security`
- **Author / Context**: Operational feedback on `Martin Pecheur` (`BU_LEAD`) and `pascal.lacdap@orcia.ia` (`TEAM_LEAD`): inability to manage their BU / sub-BUs / teams / co-leads / members (`Configuration` menu hidden and `/settings` locked read-only), lack of subtree check on `/api/v1/org-units`, absence of official `ONTOLOGY_LEAD` role on BUs, inability to invite a user into their BU subtree without global admin access, and exposure of `Plateforme entière` + leaks/masking on `/activity` (`audit_ledger`). Covers `FR-21`, `FR-25`, `FR-31`, `FR-32`, `AD-17`, `AD-19`, `AD-21`.
- **Associated Commits**: *(in implementation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Complete blockage of local governance (`BU_LEAD` & `TEAM_LEAD`) on Frontend**:
   - `ShellContainer.tsx:L256` hides the `configuration` entry for any non-`PLATFORM_ADMIN`, and `settingsRbacResolver.ts:L34, L70-L102` forces `SCOPED_LEAD_SETTINGS_TABS = []` and `isReadOnlyRestricted: true`.
   - No dedicated `Mon Organisation` menu entry exists under `Mes Espaces`; `SettingsHubView` (`apps/web/src/routes/settings.tsx`) hosts the `organization` tab but remains inaccessible to `BU_LEAD` and `TEAM_LEAD`.
2. **Backend confinement gaps (`/api/v1/org-units` & `/api/v1/settings/iam/accounts`)**:
   - `enforce_org_unit_mutation_access()` (`apps/api/src/orcia_api/routers/_org_units_helpers.py:L83-L102`) only checks membership in `ADMIN_MODULE_ALLOWED_ROLES` (`evaluator.py:L26-L28`) without checking that the target unit or `parent_id` falls within the user's managed subtree (`BU_LEAD`), nor restricting a `TEAM_LEAD` to editing only their own teams (name, co-leads, members).
   - `sql_local_auth.py:L49-L57` maps `BU_LEAD` to `BU_DIRECTOR`, but `hydrate_user_identity_from_pg` (`_auth_pg_helpers.py:L236-L271`) does not refresh `platform_role` during `/auth/me` requests.
   - Inviting a new human account by a `BU_LEAD` without access to the global `iam` tab or escalation risk (`PLATFORM_ADMIN`/`SECOPS`) does not exist yet.
3. **Absence of the 7th official role `ONTOLOGY_LEAD`**:
   - `role_matrix.py:L17-L24` and `users.platform_role` (`0002_story_1_2`) do not include `ONTOLOGY_LEAD` (nor `SECOPS`/`BU_LEAD` in the SQL `CHECK` of `users.platform_role`), and `org_units` does not yet carry `ontology_lead_user_ids_jsonb`.
4. **Unscoped Activity Log (`/activity` & `audit_ledger`)**:
   - On the UI, `buildActivityScopeOptions()` (`activityFormatters.ts:L101-L118`) systematically adds `Plateforme entière` (`scope-global`), preselected in `useShellContainerState.ts:L9`, for all users.
   - On the Backend, `enforce_audit_read_access()` (`_finops_auth_guards.py:L151-L221`) only grants global access to `PLATFORM_ADMIN` (not `SECOPS`), and `build_audit_ledger_where()` (`sql_audit_ledger_mappers.py:L159-L174`) filters only on `workspace_id`, ignoring `org_unit_id` (hiding workspace-less organizational events from `BU_LEAD`/`TEAM_LEAD`). Moreover, no `org_units` or `iam_accounts` mutation is currently written to `audit_ledger`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`, `direction: "upstream"`, `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `FourZoneDirectionCShell` (`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`): `impactedCount: 3`, `risk: LOW`, `epistemic: exact` (`InnerShellContainer`, `ShellContainer`, `RootLayoutComponent`).
  - `SettingsHubView` (`apps/web/src/routes/settings.tsx`): `impactedCount: 4`, `risk: LOW` (`router.tsx`, `settings.tsx`, `settingsAiModelsRoute.component`, `main.tsx`).
  - `enforce_org_unit_mutation_access` (`apps/api/src/orcia_api/routers/_org_units_helpers.py`): `impactedCount: 3`, `risk: HIGH` (`create_org_unit`, `patch_org_unit`, `delete_org_unit` in `org_units.py`).
  - `enforce_audit_read_access` (`apps/api/src/orcia_api/routers/_finops_auth_guards.py`): `impactedCount: 3`, `risk: LOW` (`list_audit_ledger_entries`, `get_run_provenance_summary`, `export_run_provenance_dossier` in `audit_ledger.py`).
- **Verified SQL Exploration & Constraints**:
  - Current single Alembic head: `20261117_1601`.
  - `audit_ledger` (`20261116_0601`): `event_type VARCHAR(64) NOT NULL` **with no `CHECK` constraint** (append-only `BEFORE UPDATE OR DELETE` trigger only); `org_unit_id UUID NULL` is already present but not indexed alone.
  - `users.platform_role` (`0002_story_1_2:L43-L53`): closed `CHECK` constraint to widen (`SECOPS`, `BU_LEAD`, `ONTOLOGY_LEAD`).
- **Refactoring Opportunities & Line-Count Control (`< 360` L per file)**:
  - Several target files exceed or approach `350` L: `iam_accounts.py` (369 L), `evaluator.py` (354 L), `hierarchical_rbac.py` (485 L, `DEBT-RBAC-SPLIT-01`), `_org_units_helpers.py` (378 L), `sql_org_units_queries.py` (383 L), `ShellContainer.tsx` (372 L), `ActivityLogExplorerView.tsx` (337 L), `IamAccountModal.tsx` (331 L).
  - Strict split applied from implementation:
    1. Isolate pure hierarchical delegation logic in `packages/orcia-core/src/orcia_core/permissions/org_delegation.py` (`< 240 L`, zero framework/SQL imports).
    2. Isolate SQL sync of `ONTOLOGY_LEAD` in `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_ontology_lead_sync.py` (`< 220 L`) instead of bloating `sql_org_iam_role_sync.py` (305 L) or `sql_org_units_queries.py` (383 L).
    3. Create dedicated sub-router `apps/api/src/orcia_api/routers/org_unit_invitations.py` (`< 220 L`) for `POST /api/v1/org-units/invite-user` and extract unit authorization/audit helpers into `_org_units_delegation_helpers.py` (`< 200 L`) to bring `_org_units_helpers.py` under `320 L`.
    4. Create `apps/web/src/routes/organization.tsx` and `apps/web/src/features/admin/organization/InviteOrganizationUserModal.tsx` (`< 220 L`), and update `IAM-ORG-DELEGATION-01` to `done` once verified.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/20261117_2001_story_20_1_ontology_leads_and_platform_roles.py`)
- `down_revision = "20261117_1601"` (raw SQL `op.execute(sa.text(...))`, zero ORM imports, reversible `upgrade()` and `downgrade()`):
  - Widen `CHECK` constraints of `users.platform_role` (as well as `workspace_memberships.role` and `workspace_invitations.assigned_role` if present) to add `'SECOPS'`, `'BU_LEAD'`, `'ONTOLOGY_LEAD'`.
  - Add `ontology_lead_user_ids_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb` on `org_units` with constraints `chk_org_units_ontology_leads_is_array` and `chk_org_units_ontology_leads_only_bu CHECK (unit_type = 'BU' OR ontology_lead_user_ids_jsonb = '[]'::jsonb)`.
  - Create partial index `ix_audit_ledger_org_unit_created_at ON audit_ledger (org_unit_id, created_at DESC) WHERE org_unit_id IS NOT NULL`.

### 2.2 Hexagonal Domain Core (`packages/orcia-core/`)
- `permissions/role_matrix.py`: added 7th official role `ONTOLOGY_LEAD` (`Référent Glossaire` / `"Glossary Lead"`), permissions matrix (`ontology_concepts` / `glossary_promotions` at `BU` scope).
- `permissions/models.py`, `permissions/org_hierarchy.py`, `permissions/iam_accounts.py`: extended `PlatformRole`, `ontology_lead_user_ids` fields (`OrgUnitNode`, `OrgUnitSummary`), and `ontology_led_bu_ids` (`IamAccountRecord`).
- `permissions/org_delegation.py` (new):
  - `compute_managed_org_scope(user, org_units)` and assertions `assert_can_create_org_unit`, `assert_can_update_org_unit`, `assert_can_delete_org_unit` (anti-self-eviction guard `422 ERR_ORG_UNIT_LAST_LEAD_REMOVAL_FORBIDDEN`, prohibition `403 ERR_ORG_UNIT_ROOT_DELETE_FORBIDDEN` on `BU_LEAD` root BU, strict `BU_LEAD` subtree confinement, edit-only on led teams for `TEAM_LEAD`).
  - `assert_can_invite_org_user(...)`: invitation solely by `PLATFORM_ADMIN` / `BU_LEAD` on a unit in the governed subtree and allowed roles (`TEAM_MEMBER`, `TEAM_LEAD`, `BU_LEAD`, `ONTOLOGY_LEAD`), `403 ERR_PRIVILEGE_ESCALATION_FORBIDDEN` rejection on `PLATFORM_ADMIN` / `SECOPS`.
- `permissions/errors.py` & `_error_catalog.py`: bilingual FR/EN RFC 9457 errors (`ERR_ORG_UNIT_SCOPE_FORBIDDEN`, `ERR_ORG_UNIT_ROOT_DELETE_FORBIDDEN`, `ERR_ORG_UNIT_LAST_LEAD_REMOVAL_FORBIDDEN`, `ERR_PRIVILEGE_ESCALATION_FORBIDDEN`).
- `bootstrap/_internal/sql_local_auth.py`, `sql_org_ontology_lead_sync.py`, `sql_org_units.py`, `sql_org_units_queries.py`, `sql_iam_accounts.py`: full `ONTOLOGY_LEAD` management and self-cleaning bidirectional B1 sync `org_units.ontology_lead_user_ids_jsonb ↔ iam_accounts.roles_jsonb`.
- `audit_finops/models.py`, `audit_finops/_internal/sql_audit_ledger_mappers.py`, `audit_finops/outbox_subscriber.py`: added `allowed_org_unit_ids` to `AuditLedgerFilterParams`, SQL clause `(workspace_id = ANY(:allowed_ws_ids) OR (workspace_id IS NULL AND org_unit_id = ANY(:allowed_ou_ids)))`, propagated `org_unit_id` in `map_domain_event_to_ledger_entry`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `routers/_auth_pg_helpers.py`: `hydrate_user_identity_from_pg` also rehydrates `platform_role=candidate.platform_role` (without `BU_DIRECTOR` vs `BU_LEAD` mismatch).
- `routers/org_units.py`, `_org_units_helpers.py`, `_org_units_delegation_helpers.py`: applied `org_delegation` on `GET` (annotating `can_edit`, `can_create_child`, `can_delete`, `can_manage_members`, `can_manage_ontology_leads`, `can_invite_users`), `POST`, `PATCH`, `DELETE`, and writing to `SqlAuditLedgerService` (`ORG_UNIT_CREATED`, `ORG_UNIT_UPDATED`, `ORG_UNIT_DELETED` with `org_unit_id`).
- `routers/org_unit_invitations.py`: new endpoint `POST /api/v1/org-units/invite-user` (`HUMAN` account creation + 12-char temporary password if `LOCAL` + atomic attachment to target unit + `auth_svc`/`evaluator` resync + `IAM_ACCOUNT_INVITED` log in `audit_ledger`).
- `routers/iam_accounts.py` & `_iam_accounts_passwords.py`: restricted `/api/v1/settings/iam/accounts*` to `PLATFORM_ADMIN` and `SECOPS` only (with anti-escalation preventing `SECOPS` from assigning `PLATFORM_ADMIN`), writing to `audit_ledger` (`IAM_ACCOUNT_CREATED/UPDATED/DELETED`), and propagating `ontology_led_bu_ids` on `schemas/iam_accounts.py`.
- `routers/_finops_auth_guards.py` (`enforce_audit_read_access`) & `routers/audit_ledger.py`: differentiated filtering (`PLATFORM_ADMIN`/`SECOPS` global, `BU_LEAD` BU subtree+teams+workspaces, `TEAM_LEAD` teams+workspaces, `CONTRIBUTOR`/`OBSERVER` member workspaces only).
- Regenerated `@orcia/api-client` SDK via `.venv/bin/python scripts/export_openapi.py` (`0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` & `apps/web/src/i18n/locales/`: added left menu entry `organization` (`Mon Organisation` / `"My Organization"`, `/organization`) right below `spaces` (`Mes Espaces`), visible to `PLATFORM_ADMIN`, `BU_LEAD`/`BU_DIRECTOR`, `TEAM_LEAD`.
- `apps/web/src/stores/settingsRbacResolver.ts` & `apps/web/src/routes/settings.tsx`: removed `"organization"` tab from `ALL_SETTINGS_TABS` (5 tabs: `iam`, `authentication`, `models`, `connectors`, `packs` with `iam` as default; clean redirect from `/settings?tab=organization` to `/organization`).
- `apps/web/src/routes/organization.tsx` & `apps/web/src/features/admin/organization/`: dedicated mount on `/organization`, driven by server capabilities `can_*`, added `Référents Glossaire` selector (`ontologyLeadUserIds`) on `BU` modals (`CreateOrgUnitModal`, `EditOrgUnitModal`) and icon/badge on `SettingsOrganizationUnitRow`, plus `+ Inviter un utilisateur` modal (`InviteOrganizationUserModal` → `TemporaryPasswordInvitationModal`).
- `apps/web/src/routes/activity.tsx`, `activityFormatters.ts`, `useShellContainerState.ts` & `ActivityLogFiltersBar.tsx`: complete removal of `Plateforme entière` (`scope-global` / `ALL`) for any non-`PLATFORM_ADMIN` and non-`SECOPS`, with automatic preselection of the first authorized scope and labels for the new `ORG_UNIT_*` / `IAM_ACCOUNT_*` `event_type` values.
- Adapted `story-17-1`, `story-17-2`, `story-17-3`, `i18n-and-shell`, and `e2e/support/orgAndWorkspace.ts`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`pytest` >= 90%) & Layer 1b (`Vitest`)**: exhaustive unit tests of `org_delegation`, `ONTOLOGY_LEAD` in `role_matrix`/`iam_accounts`, role-based `audit_ledger` filtering, `organization.tsx` + `InviteOrganizationUserModal` + `F5` survival (`unmount()` + `render()`), `/activity` filtering.
- **Layer 2 (`HTTP FastAPI ➔ PostgreSQL 18 SELECT` via `testcontainers`)**: reversibility of migration `20261117_2001`, full `Martin Pecheur` journey (`BU_LEAD`: creates sub-BU/team, adds co-lead & `ONTOLOGY_LEAD`, invites user, inspects audit without seeing other BU or deleting root BU), `pascal.lacdap@orcia.ia` (`TEAM_LEAD`: edits name/members/co-leads of their team, `403` rejection on create/delete), `CONTRIBUTOR` (`audit_ledger` bounded to their workspaces).
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`, `mypy --strict`, `ruff`) & Security Layer (`tests/security/`)**: anti-escalation (`PLATFORM_ADMIN`/`SECOPS`), lateral inter-BU confinement, `403 ERR_OBSERVER_MODE_READ_ONLY`.
- **Layer 5 (`Playwright E2E`)**: updated `support/orgAndWorkspace.ts` / `11-screens-smoke` toward `/organization`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/20261117_2001_story_20_1_ontology_leads_and_platform_roles.py` | Created | Reversible raw SQL migration (`down_revision = "20261117_1601"`): widened `CHECK` (`SECOPS`, `BU_LEAD`, `ONTOLOGY_LEAD`), `org_units.ontology_lead_user_ids_jsonb` + `BU` constraints, partial index `ix_audit_ledger_org_unit_created_at` (`249` L). |
| `packages/orcia-core/src/orcia_core/permissions/{org_delegation,org_delegation_scope,org_delegation_invitations}.py` | Created | Pure `AD-19` `BU_LEAD` / `TEAM_LEAD` subtree delegation domain, per-node capabilities computation (`can_*`), anti-eviction guard `422`, root BU deletion ban `403`, and scoped invitation check without escalation (`166`, `228`, `106` L). |
| `packages/orcia-core/src/orcia_core/permissions/{role_matrix,models,org_hierarchy,iam_accounts,evaluator,errors,_error_catalog}.py` | Modified | 7th official role `ONTOLOGY_LEAD`, `ontology_lead_user_ids` / `ontology_led_bu_ids` propagation, bilingual RFC 9457 errors, `BU_LEAD` / `BU_DIRECTOR` unification. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/{sql_org_ontology_lead_sync,sql_org_units,sql_org_units_queries,sql_iam_accounts,sql_local_auth}.py` | Created / Modified | Self-cleaning bidirectional B1 sync (`org_units.ontology_lead_user_ids_jsonb ↔ iam_accounts.roles_jsonb`) and multi-role hydration. |
| `packages/orcia-core/src/orcia_core/audit_finops/{models,outbox_subscriber,_internal/sql_audit_ledger_mappers}.py` | Modified | SQL `audit_ledger` filtering by `(allowed_workspace_ids, allowed_org_unit_ids, include_null_workspace)` and `org_unit_id` propagation. |
| `apps/api/src/orcia_api/routers/{org_unit_invitations,_org_units_delegation_helpers,_org_units_evaluator_ops,_org_units_audit,_org_units_helpers,org_units,iam_accounts,_iam_accounts_audit,_iam_accounts_routes_helpers,_iam_accounts_passwords,_auth_pg_helpers,_finops_auth_guards,audit_ledger}.py` | Created / Modified | `POST /api/v1/org-units/invite-user` endpoint (`293` L), `org_units` confinement + `can_*` booleans, `iam_accounts` lockdown (`PLATFORM_ADMIN`/`SECOPS`), `audit_ledger` writes with `org_unit_id`, fixed `hydrate_user_identity_from_pg` (`platform_role`), `enforce_audit_read_access` filtering (all files `< 300` L). |
| `packages/api-client/` | Regenerated | `0-diff` OpenAPI 3.1 contract and `inviteOrgUnitUser` wrapper in `catalogAndPermissions.ts`. |
| `packages/ui/` & `apps/web/` | Created / Modified | Left entry `Mon Organisation` (`/organization`) under `Mes Espaces`, 5-tab `/settings` (redirect `?tab=organization`), `InviteOrganizationUserModal` (`236` L), `Référents Glossaire` selector on BU, hiding of `Plateforme entière` / `ALL` on `/activity` outside `PLATFORM_ADMIN`/`SECOPS`. |
| `tests/{unit,security,integration}/...` & `apps/web/src/__tests__/story-20-1-*` | Created / Modified | Full coverage of `Martin Pecheur BU_LEAD`, `pascal.lacdap@orcia.ia TEAM_LEAD`, `ONTOLOGY_LEAD` scenarios, audit isolation, and `F5` survival. |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**: **96.93%** on Story 20.1 modules (`org_delegation` `99%`, `org_delegation_scope` `96%`, `org_delegation_invitations` `100%`, `role_matrix` `94%`, `sql_audit_ledger_mappers` `99%`; `31` targeted tests passed).
- **Static Quality & Architecture**:
  - `ruff check .` & `ruff format --check .`: `0` errors (`1077` formatted files).
  - `mypy --strict packages/orcia-core/src apps/api/src apps/worker/src`: `0` errors (`457` files).
  - `lint-imports`: `5` contracts kept, `0` violations (`540` files analyzed).
  - `lint_spine.py`: `"ok": true, "total_findings": 0`.
  - `export_openapi.py --check`: `0-diff`.
  - `pnpm site:check`: `64/64` live capabilities covered, `0` errors.

### 3.3 Validation Across the Test Pyramid (`AD-17`)
- **Layer 1a & 1b (`pytest` + `Vitest`)**: `tests/unit` & `tests/security` `100%` green; `pnpm turbo run lint typecheck test` `9/9` tasks green (`35` files / `146` `@orcia/web` tests including `story-20-1-mon-organisation-and-scoped-activity.test.tsx` with `F5` survival).
- **Layer 2 (`testcontainers` PostgreSQL 18)**: `4 passed` (`test_story_20_1_org_delegation_and_audit_postgres18.py`, `test_story_17_2`, `test_story_17_3`), including `alembic upgrade head -> downgrade 20261117_1601 -> upgrade head` and `HTTP ➔ SELECT PG18` checks.
- **Security Layer (`tests/security/test_story_20_1_delegation_and_audit_isolation.py`)**: `PLATFORM_ADMIN`/`SECOPS` anti-escalation, lateral inter-BU confinement, and `OBSERVER` `403` rejection.
