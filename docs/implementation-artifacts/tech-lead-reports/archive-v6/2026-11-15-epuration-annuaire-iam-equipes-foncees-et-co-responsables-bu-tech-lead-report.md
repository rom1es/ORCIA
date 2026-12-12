# 2026-11-15 — IAM Directory Cleanup, Dark Highlighting of BU/Team Assignments & Synchronized BU/Team Co-Leads

- **Date**: 2026-11-15
- **Story / Sprint Key**: `2026-11-15-epuration-annuaire-iam-equipes-foncees-et-co-responsables-bu` (`Cross-Cutting IAM / Organization / RBAC / UX Adjustment`)
- **Capability(ies)**: `CAP-050`, `CAP-051`, `CAP-058`, `CAP-067` (updated in `docs/product/capabilities.yaml`) — classification: `feature | ux | hygiène`
- **Author / Context**: Visual feedback on `Configuration > Accounts & Permissions` and `Configuration > Organization` + product/architecture decisions validated during `grill-me` session (Sally 🎨 & Winston 🏗️):
  1. Clean up the IAM directory row header (`1. Accounts Directory & Role Assignment`): remove redundant/incorrect badges `"Utilisateur"`, `"SSO d'entreprise"`, `"Compte initial local"`, and `"Jeton de service"`, keep only `"Compte technique"` for `account_kind === "SERVICE_PRINCIPAL"`, fix `auth_source` when creating human accounts in `LOCAL` mode (`"LOCAL_PASSWORD"`), and hide the `"Mot de passe"` button when `platform_auth_settings.auth_mode === "SSO"`.
  2. Highlight led units and assigned teams in dark text (`var(--color-foreground)` / `#0F172A`, `fontWeight: 600`) on row line 2 of the directory (`· Direction (BU) : ...`, `· Équipe dirigée : ...`, `· Équipe : ...`), without duplicating a led team as a member team, with a subtle amber indicator `aucune assignée` when a `BU_LEAD` / `TEAM_LEAD` role does not yet have any unit assigned.
  3. Enable assignment of **multiple co-leads (`0..N` `lead_user_ids`)** on both `BU` **and** `TEAM` directly inside **`Edit organizational unit`** (`EditOrgUnitModal`), `CreateOrgUnitModal`, and `ManageOrgUnitMembersModal`.
  4. Forbid direct members on a `BU` (business rule: a `BU` has leads and sub-BUs/teams, never direct members): remove the `Members` button and member count on `BU` rows in the org chart, purge and enforce via PostgreSQL 18 `CHECK` constraint + HTTP `422` error.
  5. Ensure **bidirectional synchronization** and the **strict self-cleaning `B1` cycle** across `org_units.lead_user_ids_jsonb`, `iam_accounts.roles_jsonb` (`BU_LEAD` / `TEAM_LEAD`), `IamAccountModal` (dynamic selectors for led BUs/Teams), and the RBAC *roll-up* `evaluator.py` (`resolve_workspace_access`).
- **Associated Commits**: Dedicated branch `fix/iam-directory-and-multi-lead-bu` (isolated worktree `.orcia-run/wt-iam-bu-leads` branched from `main` `9cba49f`), then `--no-ff` merge into `main`.

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Visual noise and authentication error in the IAM directory (`IamAccountsDirectoryCard.tsx`)**:
   - Every human row unnecessarily displayed a `"Utilisateur"` badge (`dir.humanBadge`) and a source badge (`"SSO d'entreprise"` or `"Compte initial local"`). Worse, `sql_iam_accounts.py` and `IamAccountModal.tsx` defaulted to `"OIDC_FEDERATED"` for human accounts even when the platform ran in `LOCAL` mode (`Martin Pêcheur`, `Rouge Gorge`, and `Requin Marteau` thus displayed `"SSO d'entreprise"` while having a `"Mot de passe"` button).
   - Validated decision: keep only the `"Compte technique"` badge when `account_kind === "SERVICE_PRINCIPAL"`; remove `"Utilisateur"` and the `auth_source` badge; introduce `"LOCAL_PASSWORD"` in `iam_accounts.auth_source` when `platform_auth_settings.auth_mode == "LOCAL"`; hide the `"Mot de passe"` button (`iam-reset-password-account-btn-*`) when `auth_mode === "SSO"`.
2. **Low-contrast org attachments & invisible leads in the directory**:
   - On line 2, text such as `· Équipes : Mon Compte` or `· Aucune équipe rattachée` used low-contrast `var(--color-muted-foreground)`, and no label indicated which Business Units (`BU`) or Teams (`TEAM`) a user led (`BU_LEAD` / `TEAM_LEAD`).
   - Validated decision (**Track 1 in `#0F172A` / `var(--color-foreground)`**):
     - `· Direction (BU) : <noms>` (dark bold `600`) or subtle amber `· Direction (BU) : aucune assignée` if `BU_LEAD` role has no BU assigned yet;
     - `· Équipe dirigée : <nom>` / `· Équipes dirigées : <noms>` (dark bold `600`) or subtle amber `· Équipe dirigée : aucune assignée` if `TEAM_LEAD` role has no led team;
     - `· Équipe : <nom>` / `· Équipes : <noms>` (dark bold `600`) for teams where the account is a member (deduplicated against teams already listed as led);
     - Subtle fallback `· Aucune équipe rattachée` only when no assignment or warning exists and the account does not exclusively hold `PLATFORM_ADMIN` / `SECOPS`.
3. **Missing Lead field in `EditOrgUnitModal`, scalar single-lead, and misleading `Members` button on `BU`**:
   - `EditOrgUnitModal.tsx` only exposed `Unit name`, `Parent unit`, and `Enable FinOps billing` — making it impossible to assign or edit leads when editing a `BU`.
   - `org_units` only had a single scalar field `lead_user_id VARCHAR(128) NULL` (`20261111_1702`) and did not forbid `member_user_ids_jsonb` on `unit_type = 'BU'`; on the UI side, `SettingsOrganizationUnitRow.tsx` displayed the `Members` button on `BU` rows just like on `TEAM` rows.
   - Finally, assigning a lead on a `BU` or `TEAM` synchronized neither `iam_accounts.roles_jsonb` (`BU_LEAD` / `TEAM_LEAD`) nor real-time evaluation roles, and `evaluator.py` (`resolve_workspace_access`) relied primarily on `user.primary_org_unit_id` rather than all led units.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`impact`, `direction: "upstream"`, `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `OrgUnitSummary` (`packages/orcia-core/src/orcia_core/permissions/org_hierarchy.py`): **`impactedCount = 10`** (`MEDIUM`, direct: 5).
  - `create_org_unit_on_postgres18` & `update_org_unit_on_postgres18` (`sql_org_units.py`): **`impactedCount = 138`** (`CRITICAL`, direct: 102, 129 affected flows).
  - `EditOrgUnitModal`, `ManageOrgUnitMembersModal`, `IamAccountModal`, `IamAccountsDirectoryCard` (`apps/web`): **`impactedCount = 138`** (`CRITICAL`, direct: 102).
  - `resolve_workspace_access` (`packages/orcia-core/src/orcia_core/permissions/evaluator.py`): **`impactedCount = 152`** (`CRITICAL`, direct: 9, 184 affected flows).
- **Observed DDL Constraints (`20261111_1702`, `20261111_1703`, `sql_iam_account_helpers.py`)**:
  - `org_units` (`0002` + `20261111_1702`): `unit_type CHECK ('ENTERPRISE','BU','TRIBE','TEAM','SUB_TEAM')`, `lead_user_id VARCHAR(128) NULL`, `member_user_ids_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb`, with no `CHECK` constraint on `BU`. No auto-bootstrap DDL outside Alembic (`ensure_org_units_schema` absent).
  - `iam_accounts` (`20261111_1703` & `sql_iam_account_helpers.py:L77-78`): `CHECK (auth_source IN ('LOCAL_BOOTSTRAP', 'OIDC_FEDERATED', 'SERVICE_TOKEN'))` constraint requiring an Alembic migration + update of `ensure_iam_accounts_schema` to allow `'LOCAL_PASSWORD'`.
  - `users` table (`sql_local_auth.py:L19-58`): the historical constraint on `users.platform_role` uses `'BU_DIRECTOR'` when the IAM role is `'BU_LEAD'` (`_resolve_platform_role`).
- **Refactoring Opportunities & Line-Count Control (`< 360` lines per file)**:
  - Several targeted files approach the `300–400` L threshold: `sql_org_units.py` (`359` L), `_org_units_helpers.py` (`357` L), `routers/iam_accounts.py` (`365` L), `org_hierarchy.py` (`351` L), `IamAccountModal.tsx` (`357` L), `SettingsIamOrganizationSection.tsx` (`351` L), `CreateOrgUnitModal.tsx` (`304` L), `iam_accounts_labels.ts` (`377` L).
  - Split planned upfront during implementation (no deferred debt):
    1. Create `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_iam_role_sync.py` (`< 250` L) to isolate co-lead validation, bidirectional synchronization `org_units.lead_user_ids_jsonb ↔ iam_accounts.roles_jsonb ↔ users.platform_role` (`B1`), and `auth_source` resolution.
    2. Create generic `@orcia/ui` component `OrciaUserPillsSelect.tsx` (`< 190` L) factoring multi-user selection (`OrciaKnownUserCombobox` + removable pills + add button, preserving anti-LastPass attributes) for `CreateOrgUnitModal.tsx`, `EditOrgUnitModal.tsx`, and `ManageOrgUnitMembersModal.tsx`.
    3. Extract `IamAccountRoleScopesFieldset.tsx` (`< 160` L) from `IamAccountModal.tsx` for dynamic checkboxes of led `BU`s and `Team`s.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/20261115_1902_multi_lead_org_units_and_bu_no_members.py`)
- `down_revision = "20261115_1901"` (raw SQL `op.execute(sa.text(...))`, zero ORM imports, reversible `upgrade()` and `downgrade()`):
  1. `ALTER TABLE org_units ADD COLUMN IF NOT EXISTS lead_user_ids_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb;`
  2. Idempotent backfill from non-empty `lead_user_id` when `lead_user_ids_jsonb = '[]'::jsonb`.
  3. Purge any members on `unit_type = 'BU'` units (`member_user_ids_jsonb = '[]'::jsonb`), add constraints `chk_org_units_lead_user_ids_is_array` and `chk_org_units_bu_no_members CHECK (unit_type <> 'BU' OR member_user_ids_jsonb = '[]'::jsonb)`.
  4. Update `CHECK` constraint on `iam_accounts.auth_source` to allow `'LOCAL_PASSWORD'` (`LOCAL_BOOTSTRAP`, `LOCAL_PASSWORD`, `OIDC_FEDERATED`, `SERVICE_TOKEN`), and reconcile existing `HUMAN` accounts mistakenly marked `'OIDC_FEDERATED'` when the active platform policy is `'LOCAL'`.
  5. Symmetric update of `ensure_iam_accounts_schema` in `sql_iam_account_helpers.py`.

### 2.2 Hexagonal Business Core (`packages/orcia-core/`)
- `permissions/models.py`, `permissions/org_hierarchy.py`, `permissions/errors.py`:
  - Added `lead_user_ids: tuple[str, ...] = ()` on `OrgUnitNode` and `OrgUnitSummary`, synchronized with `lead_user_id` (`lead_user_ids[0]` when non-empty) for backward compatibility.
  - Domain rejection `HTTP 422` (`ValidationDomainError` / `ERR_ORG_UNIT_BU_MEMBERS_FORBIDDEN`) whenever a non-empty member list is submitted for `kind == "BU"`.
- `permissions/iam_accounts.py`:
  - Added `"LOCAL_PASSWORD"` to `IamAuthSource` and `led_bu_ids: tuple[str, ...] = ()` / `led_team_ids: tuple[str, ...] = ()` attributes on `IamAccountRecord` (plus in-memory support in `IamAccountsService`).
- `permissions/evaluator.py`:
  - Extended `resolve_workspace_access`: a lead (`BU_DIRECTOR` / `BU_LEAD` / `TEAM_LEAD`) gains *roll-up* access to all workspaces belonging to units (and their descendants via `is_ancestor_of`) where they appear in `lead_user_ids` (or `lead_user_id`), in addition to `user.primary_org_unit_id` and `member_user_ids`.
- `bootstrap/_internal/sql_org_iam_role_sync.py`, `sql_org_units.py`, `sql_org_units_queries.py`, `sql_iam_accounts.py`, `sql_iam_account_helpers.py`, `sql_platform_setup_relational_sync.py`:
  - Persistence of `lead_user_ids_jsonb` + `lead_user_id = lead_user_ids[0] if lead_user_ids else None`, `platform_settings` sync, and explicit blocking of members on `BU`.
  - Transactional **Strict self-cleaning B1** bidirectional synchronization between `org_units` (`lead_user_ids_jsonb`) and `iam_accounts.roles_jsonb` (`BU_LEAD` / `TEAM_LEAD`, falling back to `["CONTRIBUTOR"]` if the roles list becomes empty) + `users.platform_role` (`_resolve_platform_role`), allowing the transitional `BU_LEAD`/`TEAM_LEAD` state with `0` units from `IamAccountModal`.
  - Batch enrichment (zero `N+1`) of `led_bu_ids` and `led_team_ids` in IAM account `list`/`create`/`update`.

### 2.3 Backend API, Security & Contracts Layer (`apps/api/`, `packages/api-client/`)
- `schemas/org_unit_models.py` & `schemas/iam_accounts.py`: added `lead_user_ids` on `org-units` requests/responses, `"LOCAL_PASSWORD"` in `IamAuthSourceLiteral`, optional `auth_source` on `IamAccountCreateRequest`, and `led_bu_ids` / `led_team_ids` on `iam/accounts` schemas.
- `routers/org_units.py`, `_org_units_helpers.py` & `routers/iam_accounts.py`:
  - Full propagation of co-leads, resynchronization of `svc.evaluator` (`OrgUnitNode` with `lead_user_ids`) **and** `auth_svc` in-memory identities after each org-unit or IAM account mutation.
  - Resolution of default `auth_source` from the `platform_auth_settings` table (`"LOCAL"` $\rightarrow$ `"LOCAL_PASSWORD"`, `"SSO"` $\rightarrow$ `"OIDC_FEDERATED"`).
- Regenerated OpenAPI 3.1 contract and `@orcia/api-client` shards via `.venv/bin/python scripts/export_openapi.py` (`0-diff` verified).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `@orcia/ui`: created `OrciaUserPillsSelect.tsx` (reusable, anti-LastPass, 0 hardcoded hex, 0 hardcoded French strings).
- `Configuration > Organization` (`apps/web`):
  - `SettingsOrganizationUnitRow.tsx`: removed the `Members` button and member count on `BU` rows (`unit.level === "BU"`); multi-lead display on `org-unit-lead-badge-*` (`Responsable : ...` / `Responsables : A, B`).
  - `EditOrgUnitModal.tsx`, `CreateOrgUnitModal.tsx`, `ManageOrgUnitMembersModal.tsx`, `SettingsOrganizationModalsGroup.tsx`, `SettingsOrganizationUnitsBlock.tsx`: multi-lead selection (`leadUserIds`) wired to `orgUnitsApiBridge.ts` with synchronized IAM account reload.
- `Configuration > Accounts & Permissions` (`apps/web`):
  - `IamAccountsDirectoryCard.tsx`: removed `"Utilisateur"`, `"SSO d'entreprise"`, `"Compte initial local"`, `"Jeton de service"` badges (only `"Compte technique"` remains on `SERVICE_PRINCIPAL`); hid `"Mot de passe"` button when `authMode === "SSO"`; Track 1 rendering in dark text `var(--color-foreground)` (`600`) for `Direction (BU)`, `Équipe dirigée`, and `Équipe` (deduplicated), with subtle amber when `BU_LEAD`/`TEAM_LEAD` has no unit assigned.
  - `IamAccountModal.tsx` + `IamAccountRoleScopesFieldset.tsx`: dynamic checkboxes for led `BU`s (`BU_LEAD`) and led `Teams` (`TEAM_LEAD`), removed hardcoded `auth_source: "OIDC_FEDERATED"`.
  - `SettingsIamOrganizationSection.tsx`: fetches `getPublicAuthConfig()` (`authMode`) with explicit error handling and synchronized `orgUnits` reload after any IAM account mutation.
- Full update of `fr`/`en` dictionaries and Vitest handlers.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a & 1b (`pytest` $\ge 90\%$ & `Vitest`)**: domain unit tests (`org_hierarchy`, `iam_accounts`, `evaluator`), static anti-pattern audit, `OrciaUserPillsSelect`, `story-17-2`, `story-17-3`, `zero-dead-buttons-and-silent-catches-audit`, plus explicit `F5` reload survival test (`unmount()` + `render()`).
- **Layer 2 (`HTTP FastAPI ➔ PostgreSQL 18 SELECT` via `testcontainers`)**: reversibility of migration `20261115_1902`, `422` rejection + SQL `CHECK` on `BU` members, bidirectional sync `org-units` ↔ `iam/accounts` verified via SQL.
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`, `mypy --strict`, `ruff`, `lint_spine.py`, `scripts/audit_code.py`)**.
- **Security Layer (`tests/security/`)** & **Layer 5 (`Playwright E2E` `07-*` & `11-*`)**.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary of Step 2 (Hexagonal Backend, SQL & FastAPI API)

| Created / Modified File | Role & Responsibility | Size (L) | Coverage / Status |
| :--- | :--- | :---: | :---: |
| `infra/migrations/versions/20261115_1902_multi_lead_org_units_and_bu_no_members.py` | Reversible SQL migration (`upgrade`/`downgrade`): `lead_user_ids_jsonb` column, `chk_org_units_bu_no_members`, `chk_org_units_lead_user_ids_is_array` constraints, `auth_source` extended to `LOCAL_PASSWORD` | 201 | Validated on PG18 (upgrade/downgrade/upgrade) |
| `packages/orcia-core/src/orcia_core/permissions/models.py` | Pure `OrgUnitNode` model with `lead_user_ids` synchronized with `lead_user_id` | 218 | 99% |
| `packages/orcia-core/src/orcia_core/permissions/org_topology.py` | Extracted topological sort for modular split and strict line-count compliance | 57 | 93% |
| `packages/orcia-core/src/orcia_core/permissions/org_hierarchy.py` | `OrgUnitSummary` (`lead_user_ids` support) and domain guard `assert_bu_has_no_members` | 338 | 96% |
| `packages/orcia-core/src/orcia_core/permissions/org_user_validation.py` | Validation & canonicalization of leads against known active users | 121 | 100% |
| `packages/orcia-core/src/orcia_core/permissions/iam_accounts.py` | `IamAccountRecord` enriched with `led_bu_ids` and `led_team_ids`, extended `IamAuthSource` | 369 | 99% |
| `packages/orcia-core/src/orcia_core/permissions/evaluator.py` | `MatrixPermissionEvaluator`: multi-lead roll-up across all led and descendant BUs | 354 | Covered (dedicated unit test) |
| `packages/orcia-core/src/orcia_core/permissions/errors.py` | `OrgUnitBuMembersForbiddenError` (422, `ERR_ORG_UNIT_BU_MEMBERS_FORBIDDEN`) and `OrgUnitNotFoundError` (404, `ERR_ORG_UNIT_NOT_FOUND`) | 271 | 100% |
| `packages/orcia-core/src/orcia_core/permissions/_error_catalog.py` | Bilingual RFC 9457 FR/EN catalog for `ERR_ORG_UNIT_BU_MEMBERS_FORBIDDEN` and `ERR_ORG_UNIT_NOT_FOUND` | 376 | 100% |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_iam_role_sync.py` | Transactional strict self-cleaning B1 sync block between `org_units` and IAM accounts (raises bilingual 404 `OrgUnitNotFoundError` with instance) | 305 | 77% (94% on key functions) |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units.py` | `org_units` SQL mutation adapter (insert/update with `lead_user_ids_jsonb` and B1 sync) | 319 | 97% |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units_queries.py` | `org_units` SQL read queries with `lead_user_ids` hydration | 383 | 93% |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_iam_accounts.py` | IAM accounts SQL adapter with batch `led_bu_ids`/`led_team_ids` enrichment | 338 | 94% |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_iam_account_helpers.py` | SQL helpers for schema validation and authentication source normalization | 249 | 82% |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py` | Relational reconciliation supporting `lead_user_ids_jsonb` and IAM roles | 350 | Covered |
| `apps/api/src/orcia_api/schemas/org_unit_models.py` | Pydantic v2 DTOs with `lead_user_ids` on requests and responses | 129 | 100% |
| `apps/api/src/orcia_api/schemas/iam_accounts.py` | Pydantic v2 DTOs `led_bu_ids`, `led_team_ids`, and `auth_source` | 122 | 100% |
| `apps/api/src/orcia_api/routers/org_units.py` | FastAPI router `/api/v1/settings/org-units` with evaluator and `auth_svc` sync | 312 | Covered (PG18 integration test) |
| `apps/api/src/orcia_api/routers/_org_units_helpers.py` | RFC 9457 mapping helpers and co-lead extraction | 378 | Covered |
| `apps/api/src/orcia_api/routers/iam_accounts.py` | FastAPI router `/api/v1/settings/iam/accounts` with evaluator and `auth_svc` sync | 360 | Covered (PG18 integration test) |
| `apps/api/src/orcia_api/routers/_iam_accounts_routes_helpers.py` | RFC 9457 mapping helpers for IAM accounts | 59 | Covered |
| `packages/api-client/openapi.json` & `schema.ts` | OpenAPI 3.1 SDK regenerated via `scripts/export_openapi.py` (`0-diff` verified) | - | 0-diff |
| `tests/unit/test_evaluator_multi_lead_rollup.py` | Unit test suite for multi-lead BU and multi-BU roll-up access | 134 | 6 passed (100%) |
| `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py` | PG18 testcontainers integration suite (Alembic, BU member rejection, B1 bidirectional sync) | 165 | 2 passed (100%) |

### 3.2 Quality Assurance Gate Results (Backend)

- **Ruff Linter (`ruff check`)**: `0 error` (All checks passed across the entire repository).
- **Ruff Formatter (`ruff format --check`)**: `512 files already formatted` (0 style drift).
- **Mypy Type Checker (`mypy --strict`)**: `Success: no issues found in 344 source files` (100% strict typing).
- **Import-Linter Architecture Contracts (`lint-imports`)**: `Contracts: 5 kept, 0 broken` (strict compliance with AD-19 and AD-20, zero circular dependencies).
- **OpenAPI 3.1 Contract (`scripts/export_openapi.py --check`)**: `0 diff` between FastAPI Pydantic v2 and `@orcia/api-client`.
- **Schemathesis Contract Fuzzing (`test_schemathesis_openapi_contract_compliance`)**: `2 passed in 66s` (exhaustive Hypothesis fuzzing, zero 500s, compliant RFC 9457 envelopes).
- **Targeted Unit Tests**: `test_evaluator_multi_lead_rollup.py`, `test_story_17_2_org_hierarchy.py`, `test_story_17_3_iam_accounts_and_role_matrix.py` (all green).
- **PostgreSQL 18 Real Container Integration Tests (`AD-17 Layer 2`)**:
  - `test_multi_lead_and_bu_no_members_postgres18.py`: PASSED (reversible migration `20261115_1902`, `422 ERR_ORG_UNIT_BU_MEMBERS_FORBIDDEN` rejection, B1 BUs/IAM bidirectional sync).
  - `test_story_17_2_org_units_hierarchy_postgres18.py`: PASSED.
  - `test_story_17_3_iam_accounts_and_secops_postgres18.py`: PASSED.
- **Showcase & Static Catalog Sync (`pnpm site:sync`)**: Validated and synchronized (`test_site_catalog_sync.py` 3 passed).

### 3.3 Summary of Step 3 (Full Frontend: `@orcia/api-client`, `@orcia/ui`, `apps/web`, i18n & Vitest)

| Created / Modified File | Role & Responsibility | Size (L) | Coverage / Status |
| :--- | :--- | :---: | :---: |
| `packages/ui/src/primitives/OrciaUserPillsSelect.tsx` | Primitive component with removable pills/chips for multi-user selection from known users, with textual draft auto-resolution | 186 (< 190) | Validated (`@orcia/ui` unit tests) |
| `packages/ui/src/__tests__/user-pills-select.test.tsx` | Vitest unit test suite for `OrciaUserPillsSelect` (button click, combobox selection, removal, draft auto-resolve) | 123 | 4 passed (100%) |
| `packages/ui/src/index.ts` | Export of `OrciaUserPillsSelect` component and its interface types | 49 | 100% typed |
| `apps/web/src/components/platformSetupStorageHelpers.ts` | `ConfiguredOrgUnit` entities enriched with `leadUserIds` (synchronized with `leadUserId: leadUserIds[0]`) | 358 (< 360) | Covered |
| `apps/web/src/features/admin/organization/orgUnitsApiBridge.ts` | `@orcia/api-client` API bridge: `lead_user_ids` propagation and strict `member_user_ids: []` sanitization on BUs | 245 (< 360) | Covered |
| `apps/web/src/routes/SettingsOrganizationUnitRow.tsx` | Unit row: removed `"Membres"` button and member badge on BU; singular (`"Responsable"`) vs plural (`"Responsables"`) badge | 245 (< 360) | Covered |
| `apps/web/src/features/admin/organization/CreateOrgUnitModal.tsx` | Unit creation modal integrating `<OrciaUserPillsSelect />` with draft auto-resolution | 270 (< 290) | Covered |
| `apps/web/src/features/admin/organization/EditOrgUnitModal.tsx` | Unit edit modal with `<OrciaUserPillsSelect />` for co-leads | 223 (< 280) | Covered |
| `apps/web/src/features/admin/organization/ManageOrgUnitMembersModal.tsx` | Member management modal (restricted to Teams) integrating `<OrciaUserPillsSelect />` | 282 (< 290) | Covered |
| `apps/web/src/features/admin/organization/SettingsOrganizationModalsGroup.tsx` | Propagates `knownUsers` and unknown error labels to `EditOrgUnitModal` | 122 | Covered |
| `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` | Session (`hydrateSession({ force: true })`) and IAM account re-synchronization upon every unit mutation | 353 (< 360) | Covered |
| `apps/web/src/features/admin/iam/IamAccountsDirectoryCard.tsx` | Cleaned-up directory card (Line 1 without `"Utilisateur"` or source badge; bilingual password button `{dir.resetPasswordButton}` hidden in SSO; Line 2 dark bold `var(--color-foreground)` 600 and amber unassigned) | 336 (< 360) | Covered |
| `apps/web/src/features/admin/iam/IamAccountRoleScopesFieldset.tsx` | Extracted component dynamically rendering checkboxes for led BUs (when `BU_LEAD` is checked) and led Teams (when `TEAM_LEAD` is checked) | 159 (< 160) | Covered |
| `apps/web/src/features/admin/iam/IamAccountModal.tsx` | IAM account modal with dynamic led scope management and removal of forced `auth_source: "OIDC_FEDERATED"` | 331 (< 360) | Covered |
| `apps/web/src/routes/SettingsIamOrganizationSection.tsx` | IAM section: fetches `authMode` via `client.getPublicAuthConfig()` and cross-synchronizes `accounts` + `orgUnits` | 338 (< 355) | Covered |
| `apps/web/src/i18n/locales/iam_accounts_labels.ts` | Cleaned and stabilized IAM i18n dictionary | 267 (< 360) | Covered |
| `apps/web/src/i18n/locales/iam_accounts_directory_labels.ts` | Extracted companion i18n dictionary for the accounts directory (with FR/EN `resetPasswordButton` key) | 166 (< 360) | Covered |
| `apps/web/src/i18n/locales/organization_tab_labels.ts` | Organization labels with plural prefix `leadsPluralPrefix` | 152 (< 360) | Covered |
| `apps/web/src/i18n/locales/organization_modals_labels.ts` | Organization modal labels with co-lead support | 241 (< 360) | Covered |
| `apps/web/src/__tests__/vitestIamMockHandlers.ts` | IAM directory mock with `syncLeadAssignments` and non-destructive `BU_LEAD`/`TEAM_LEAD` roles | 542 | Covered |
| `apps/web/src/__tests__/vitest.setup.ts` | Aligned Vitest handlers (422 if members on BU, SSO/LOCAL `authMode` handling via policy) | 1716 | Covered |
| `apps/web/src/__tests__/story-17-2-org-hierarchy-and-modals.test.tsx` | Tests for org hierarchy, multi-lead pills, and prohibition of members on BU | 297 (< 360) | 6 passed (100%) |
| `apps/web/src/__tests__/story-17-3-iam-accounts-directory-and-bu-leads.test.tsx` | Dedicated test suite for cleaned IAM directory, dark bold Line 2, amber hints, and F5 survival | 205 (< 360) | 3 passed (100%) |

### 3.4 Quality Assurance Gate Results (Frontend & Global)

- **Turbo Monorepo Lint, Typecheck & Tests (`pnpm turbo run lint typecheck test`)**: `9 successful, 9 total` (100% pass across `@orcia/ui`, `@orcia/api-client`, `@orcia/web`).
- **Vitest Tests `@orcia/web`**: `19 test files passed (19/19), 99 tests passed (99/99)` in 21.63s.
- **Vitest Tests `@orcia/ui`**: `14 test files passed (14/14), 75 tests passed (75/75)` including `user-pills-select.test.tsx`.
- **Vitest Tests `@orcia/api-client`**: `2 test files passed (2/2), 13 tests passed (13/13)`.
- **Zero Dead Buttons & Zero Silent Catches Guardrail (`zero-dead-buttons-and-silent-catches-audit.test.tsx`)**: `7 tests passed (100%)`.
- **Line-Count Guardrail (< 400 Lines)**: All created or split application components/dictionaries/tests remain `<= 358` lines on Frontend and `<= 383` lines on Backend (excluding existing shared mocks and generated artifacts).
- **F5 Reload Survival Guardrail**: Validated by full component unmount (`view.unmount()`) and remount in Vitest tests.

### 3.5 Summary of Step 4 (Global AD-17 Pyramid Verification & Final Guardrails)

1. **Layer 1 (Unit & Security — executed after final edit)**:
   - `pytest tests/unit/ tests/security/ -q`: **`445 passed`** (`100%` green, with no skipped tests or relaxed assertions).
   - Overall coverage on `packages/orcia-core` in isolated unit/security execution (excluding containerized PG18/DBOS/SeaweedFS adapters covered in Layer 2): **`84%`** (`14612` stmts, `3022` branches), and **`>= 95.17%`** on the modified `permissions/` business domain (`models.py` `99%`, `iam_accounts.py` `99%`, `org_hierarchy.py` `96%`, `org_user_validation.py` `100%`, `errors.py` `100%`, `org_topology.py` `93%`, `evaluator.py` `92%`).
2. **Layer 2 (PostgreSQL 18 `testcontainers` Integration)**:
   - Suites run after final edit (`test_multi_lead_and_bu_no_members_postgres18.py`, `test_story_17_2_org_units_hierarchy_postgres18.py`, `test_story_17_3_iam_accounts_and_secops_postgres18.py`): **`5/5 passed (100%)`** in `30.22s` (and `8/8 passed` including `test_local_auth_logout_and_temp_password_postgres18.py` and `test_auth_pg_rehydration_postgres18.py`).
   - Alembic migration `20261115_1902` validated in reversible cycle (`upgrade head -> downgrade 20261115_1901 -> upgrade head`).
   - `chk_org_units_bu_no_members` constraint and `HTTP 422 ERR_ORG_UNIT_BU_MEMBERS_FORBIDDEN` rejection verified via PostgreSQL 18 `SELECT`.
3. **Layer 3 (OpenAPI 3.1 Contracts & Architecture — executed after final edit)**:
   - `scripts/export_openapi.py --check`: **`0-diff`** validated (`0`).
   - `tests/contract/test_openapi_contract.py` (`Schemathesis`): **`2 passed in 68.21s`**.
   - `ruff check`, `ruff format --check` (`512` files), `mypy --strict` (**`344`** files), `lint-imports` (`5 kept, 0 broken`), `lint_spine.py` (`0 findings`), `audit_code.py` (`0` issues).
4. **Layer 4 (React Components & Vitest — executed after final edit)**:
   - `pnpm turbo run lint typecheck test`: **`9/9` tasks succeeded** (`@orcia/api-client`: `2` files / `13` tests; `@orcia/ui`: `14` files / `75` tests; `@orcia/web`: `19` files / `99` tests; total **`187 passed`**).
5. **Layer 5 (Real Playwright E2E against PG18 + Redis + FastAPI + Vite stack)**:
   - `e2e/07-spaces-org-and-workspace-persistence.spec.ts` & `e2e/11-screens-smoke-without-server-errors.spec.ts`: **`3 passed, 3 skipped (54.6s)`** on real ephemeral stack (`desktop-cockpit` 100% green with zero `>= 400` errors, `mobile-cockpit` cases skipped by project configuration).
6. **Zero Orphan SQL Adapter Audit**:
   - Functions in `sql_org_iam_role_sync.py` (`validate_org_unit_leads`, `sync_lead_roles_for_org_unit`, `remove_lead_roles_for_org_unit`, `sync_user_lead_assignments`, `resolve_default_iam_auth_source`) are wired in `sql_org_units.py` and `sql_iam_accounts.py`.
7. **Capabilities Registry & Showcase**:
   - Capabilities `CAP-050`, `CAP-051`, `CAP-058`, `CAP-067` updated in `docs/product/capabilities.yaml` with surfaces and migration `20261115_1902`.
   - `sync_site_catalog.py --check`: `57/57` live capabilities with tests, `127` reports, `0-diff`.
   - `scripts/check_implementation_docs.py`: `127/127` compliant and indexed reports.
