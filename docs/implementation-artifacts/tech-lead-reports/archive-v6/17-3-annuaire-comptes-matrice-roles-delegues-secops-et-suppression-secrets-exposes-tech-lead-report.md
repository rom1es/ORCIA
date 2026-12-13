# Story 17.3 — Day-0 Accounts Directory, Simplified 6-Delegated-Roles Model (`PLATFORM_ADMIN`, `SECOPS`, `BU_LEAD`, `TEAM_LEAD`, `CONTRIBUTOR`, `OBSERVER`), Removal of `Lire / Voir les secrets` & `SECOPS` Isolation Drawer

- **Date**: `2026-11-11`
- **Story / Sprint Key**: `17-3-annuaire-comptes-matrice-roles-delegues-secops-et-suppression-secrets-exposes` (`Epic 17 — Configuration, Identities & Permissions (IAM), Multi-Level Org Chart & Shell Redesign`)
- **Capability(ies)**: `CAP-050` (*6-verb RBAC/ABAC permission model, 6-delegated-roles matrix & granular exceptions*), `CAP-051` (*IAM Accounts & Permissions screen: Day-0 Directory, Service Accounts, Anti-Lockout & SECOPS isolation drawer*) — classification: **`feature`**
- **Author / Context**: Full redesign of account and permission governance in `/settings` (`Comptes & Habilitations`), covering `FR-21`, `FR-22`, `FR-28`, `FR-31`, `AD-1`, `AD-6`, `AD-12`, `AD-17`, `AD-19`, `AD-21`, and `UX-DR1` (Direction C).
- **Associated Commits**: *(completed in Section 3)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Audit findings resolved by Story 17.3 (`cadrage-refonte-configuration-iam-et-shell.md` — Decisions #1, #2, #6, #7)**:
  1. **Missing Accounts Directory in `/settings`**: the initial administrator account created on Day 0 (`welcome-setup` / `platformAdmin`) did not appear in any administration screen, and it was impossible to inventory or administer human accounts (local / federated OIDC) and service accounts (`SERVICE_PRINCIPAL`), their official roles, and their attached teams.
  2. **Toxic label `Lire / Voir les secrets` & invisibility of native permissions**: the legacy screen equated the `read` verb with `Lire / Voir les secrets` in direct contradiction with `AD-6` / `AD-21` (secrets `100%` **Write-Only**, never readable in plaintext by any role) and hid the matrix of native permissions granted by each of the 6 official roles (`PLATFORM_ADMIN`, `SECOPS`, `BU_LEAD`, `TEAM_LEAD`, `CONTRIBUTOR`, `OBSERVER`).
  3. **Error-prone manual permissions form vulnerable to escalation**: the inline editor exposed a free-text `<input>` by default (`TEAM_LEAD`, `Chef1`), pre-selected `Plateforme entière` (`GLOBAL`), offered a `Tous` checkbox checking `grant` in one click, allowed checking `Exécuter` without `Consulter`, and placed the `+ Ajouter la règle` button in the middle of the form before the permission checkboxes.
- **Locked target behavior (`CA-17.3.1`, `CA-17.3.2`, `CA-17.3.3`)**:
  - **Section 1 — Accounts Directory** (`GET/POST/PATCH/DELETE /api/v1/settings/iam/accounts`) idempotently syncing from Day 0 the initial administrator with default combined roles `["PLATFORM_ADMIN", "SECOPS"]`, managing `HUMAN` and `SERVICE_PRINCIPAL` accounts via an RGAA modal with a closed 6-role selector, syncing team attachments (`org_units.member_user_ids_jsonb`), and deterministically enforcing the **Anti-Lockout** invariant (`HTTP 422 ERR_ADMIN_LOCKOUT_PREVENTED` if a modification or deletion would leave `0` `ACTIVE` accounts holding `PLATFORM_ADMIN`, while allowing `SECOPS` transfer to a third-party CISO account).
  - **Section 2 — Native 6-Delegated-Roles Matrix** (`GET /api/v1/settings/iam/role-matrix`) enriched with `BU_LEAD`, clearly displaying natural scope and permissions per resource family, with complete eradication of `Lire / Voir les secrets` across the entire repository in favor of **`Consulter les ressources`** and an `AD-21` isolation banner.
  - **Section 3 — Collapsed `Exceptions de Sécurité & Isolation (SECOPS)` Drawer** (`GET/POST/DELETE /api/v1/settings/iam/grants` with `resource_kind` and `effect` including `INHERITANCE_BLOCK`), collapsed by default, write-restricted to the `SECOPS` role, equipped exclusively with closed selectors, a restricted default scope (amber warning on `Plateforme entière`), auto-retention of `read` whenever an action verb is checked, no `Tous` checkbox, and a bottom-right submit button.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)**:
  - `HierarchicalRbacService` (`packages/orcia-core/src/orcia_core/permissions/hierarchical_rbac.py`): `impactedCount = 4`, risk `LOW` (`1` direct non-test caller: `apps/api/src/orcia_api/dependencies/orchestration_and_settings.py` $\rightarrow$ `settings_and_studio.py`). Adding `resource_kind: GrantResourceKind = "ALL"` and supporting `effect = "INHERITANCE_BLOCK"` remain `100%` backward-compatible with Epic 8 tests (`test_epic_8_settings_rbac_llm_studio_and_wizards.py`).
  - `SettingsIamOrganizationSection` (`apps/web/src/routes/SettingsIamOrganizationSection.tsx`): `impactedCount = 5`, risk `LOW` (`1` direct caller: `SettingsHubView` in `apps/web/src/routes/settings.tsx`, plus `i18n-and-shell.test.tsx`).
  - `delegate_rbac_grants` (`apps/api/src/orcia_api/routers/settings_and_studio.py`): static `impactedCount = 0`, verified by `grep` in `tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py`.
- **SQL Exploration & Identified PostgreSQL 18 Constraints**:
  - In `0022_epic_8_settings_rbac_llm_tiers_and_wizards.py`, `role_permission_grants.effect` was typed as `VARCHAR(16)` with `CHECK (effect IN ('ALLOW', 'DENY'))`, whereas `'INHERITANCE_BLOCK'` is `17` characters long. Migration `20261111_1703` cleanly widens `effect` to `VARCHAR(32)`, extends the `CHECK` constraint to `('ALLOW', 'DENY', 'INHERITANCE_BLOCK')`, adds `resource_kind VARCHAR(32) NOT NULL DEFAULT 'ALL'`, and updates the uniqueness constraint in a fully reversible manner in `downgrade()`.
  - In `apps/api/src/orcia_api/errors/registry.py`, `AdminLockoutPreventedError` (`422`) and `GrantEscalationForbiddenError` (`403`) were not yet explicitly listed in `DOMAIN_ERROR_CLASSES`; they are added alongside `InvalidIamRoleError` (`422 ERR_IAM_INVALID_ROLE`) and `DuplicateIamPrincipalError` (`409 ERR_IAM_DUPLICATE_PRINCIPAL`).
- **Refactoring Opportunities & Line-Count Debt Resolution (`<= 350–400` lines)**:
  - **Split `hierarchical_rbac.py` (`469` lines $\rightarrow$ `< 340` lines)**: extract RBAC types and `DEFAULT_ROLE_PERMISSION_MATRIX` into `packages/orcia-core/src/orcia_core/permissions/role_matrix.py` (`< 240` lines) and directory / anti-lockout invariants into `packages/orcia-core/src/orcia_core/permissions/iam_accounts.py` (`< 260` lines), `100%` pure Python (zero SQL/framework imports).
  - **Split `settings_and_studio.py` (`531` lines $\rightarrow$ `< 350` lines)**: extract durable Studio & Wizards routes to `apps/api/src/orcia_api/routers/studio_and_wizards.py` (`< 160` lines) and create dedicated router `apps/api/src/orcia_api/routers/iam_accounts.py` (`< 300` lines) + dedicated schemas `apps/api/src/orcia_api/schemas/iam_accounts.py` (`< 160` lines).
  - **Split `admin_and_studio_labels.ts` (`497` lines $\rightarrow$ `< 320` lines)**: extract `organizationTab` and `iamTab` dictionaries into dedicated typed submodules under `apps/web/src/i18n/locales/`.
  - **Split Frontend `apps/web/src/features/admin/iam/`**: 5 targeted modules `< 320` lines (`iamApiBridge.ts`, `IamAccountsDirectoryCard.tsx`, `IamAccountModal.tsx`, `IamNativeRoleMatrixCard.tsx`, `IamSecopsExceptionsDrawer.tsx`) orchestrated by `SettingsIamOrganizationSection.tsx` (`< 220` lines).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- `infra/migrations/versions/20261111_1703_story_17_3_iam_accounts_and_grant_resource_kind.py` (`revision = "20261111_1703"`, `down_revision = "20261111_1702"`, raw SQL `op.execute(sa.text(...))`, zero ORM imports):
  - Create `iam_accounts` table: primary key `id UUID` (`UUIDv7`), `principal_id VARCHAR(128) UNIQUE NOT NULL`, `display_name VARCHAR(160) NOT NULL`, `email VARCHAR(255) NULL`, `account_kind VARCHAR(32) NOT NULL CHECK (account_kind IN ('HUMAN', 'SERVICE_PRINCIPAL'))`, `auth_source VARCHAR(32) NOT NULL CHECK (auth_source IN ('LOCAL_BOOTSTRAP', 'OIDC_FEDERATED', 'SERVICE_TOKEN'))`, `roles_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb`, `team_ids_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb`, `status VARCHAR(32) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'INVITED', 'DISABLED'))`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, and index `idx_iam_accounts_kind_status`.
  - Reversible evolution of `role_permission_grants`: add `resource_kind VARCHAR(32) NOT NULL DEFAULT 'ALL' CHECK (resource_kind IN ('ALL', 'WORKFLOW', 'AGENT', 'DATASOURCE', 'CONNECTOR'))`, widen `effect` to `VARCHAR(32)` accepting `'INHERITANCE_BLOCK'`, update uniqueness constraint `(subject_type, subject_id, scope_path, resource_kind, verb, effect)`, and restore exact state in `downgrade()`.

### 2.2 Hexagonal Core (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/permissions/iam_accounts.py`:
  - Closed set `VALID_IAM_ROLES = ("PLATFORM_ADMIN", "SECOPS", "BU_LEAD", "TEAM_LEAD", "CONTRIBUTOR", "OBSERVER")`, immutable entity `IamAccountRecord`, strict validation `validate_iam_roles` (`422 ERR_IAM_INVALID_ROLE`), deterministic guard `assert_anti_lockout_on_accounts` (`422 ERR_ADMIN_LOCKOUT_PREVENTED` whenever the count of `ACTIVE` accounts holding `PLATFORM_ADMIN` would drop to `0`), and domain service `IamAccountsGovernanceService`.
- `packages/orcia-core/src/orcia_core/permissions/role_matrix.py` & `hierarchical_rbac.py`:
  - `DEFAULT_ROLE_PERMISSION_MATRIX` covering all **6 official roles** (including `BU_LEAD`) with `natural_scope`, `native_verbs`, `resource_permissions` (`workflows`, `agents`, `datasources`, `connectors`, `org_units`, `iam_exceptions`), and `secret_visibility = "WRITE_ONLY_NEVER_READABLE"`.
  - Support in `RolePermissionGrant` and `HierarchicalRbacService` for `resource_kind` (`ALL | WORKFLOW | AGENT | DATASOURCE | CONNECTOR`) and `effect = "INHERITANCE_BLOCK"` (automatically setting `inheritance_block = True`).
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_iam_accounts.py` (exported by `orcia_core.bootstrap`):
  - Idempotent Day-0 synchronization of the initial administrator (`users` / `platform_setup_state_v1` / fallback `admin@orcia.local`) with initial combined roles `["PLATFORM_ADMIN", "SECOPS"]`, transactional PostgreSQL 18 CRUD on `iam_accounts` syncing `org_units.member_user_ids_jsonb` for `team_ids`, and PostgreSQL 18 persistence of `role_permission_grants` exceptions.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/iam_accounts.py` & `schemas/settings_and_studio.py`:
  - Pydantic v2 schemas `IamAccountResponse`, `IamAccountsListResponse`, `IamAccountCreateRequest`, `IamAccountPatchRequest`, `IamAccountDeleteResponse`, `RoleMatrixEntryResponse`, `RoleMatrixResponse`, and backward-compatible extension of `DelegateGrantRequest` / `RolePermissionGrantResponse` (`resource_kind`, `effect` with `INHERITANCE_BLOCK`).
- `apps/api/src/orcia_api/routers/iam_accounts.py` & `settings_and_studio.py`:
  - Endpoints `GET/POST/PATCH/DELETE /api/v1/settings/iam/accounts`, `GET /api/v1/settings/iam/role-matrix`, and `GET/POST/DELETE /api/v1/settings/iam/grants`.
  - `READ_ONLY_OBSERVER` guards (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`), RBAC access control (`403 ERR_SCOPE_ACCESS_DENIED`), RFC 9457 Problem Details envelopes (`422 ERR_ADMIN_LOCKOUT_PREVENTED`, `422 ERR_IAM_INVALID_ROLE`, `409 ERR_IAM_DUPLICATE_PRINCIPAL`).
- `packages/api-client/`:
  - `0-diff` regeneration via `.venv/bin/python scripts/export_openapi.py` and typed methods exposed in `packages/api-client/src/domains/catalogAndPermissions.ts`.

### 2.4 UI & User Experience (`apps/web/`)
- Complete eradication of `Lire / Voir les secrets` / `Read / View secrets` in `apps/web` (`admin_and_studio_labels.ts`, `iam_accounts_labels.ts`, `SettingsIamOrganizationSection.tsx`, `contextualHelpCatalog.ts`) in favor of `Consulter les ressources` / `Read & view resources` and the `AD-21` isolation banner.
- Creation under `apps/web/src/features/admin/iam/` of the 5 Direction C modules (`iamApiBridge.ts`, `IamAccountsDirectoryCard.tsx`, `IamAccountModal.tsx`, `IamNativeRoleMatrixCard.tsx`, `IamSecopsExceptionsDrawer.tsx`) exclusively using `tokens.css` CSS tokens (zero hex colors, zero `#6D28D9` violet), `@orcia/ui` components (`OrciaDialog`, `OrciaAlertBanner`, `StatusBadge`), anti-LastPass attributes, and `GET` rehydration on mount guaranteeing `F5` survival.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a (Python Unit Tests)**: `tests/unit/test_story_17_3_iam_accounts_and_role_matrix.py` + non-regression `test_permissions_and_auth.py` (including `test_hexagonal_purity_permissions_package`) and `test_epic_8_settings_rbac_llm_studio_and_wizards.py`.
- **Layer 1b (Vitest UI Component/Integration Tests)**: `apps/web/src/__tests__/story-17-3-iam-accounts-matrix-and-secops-drawer.test.tsx` + update of `i18n-and-shell.test.tsx` and passing `zero-dead-buttons-and-silent-catches-audit.test.tsx` & `design-system-look-and-feel-isolation.test.tsx`.
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18` `testcontainers`)**: `tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py` (Alembic `upgrade -> downgrade -> upgrade` cycle, direct SQL `SELECT` on `iam_accounts`, `org_units`, and `role_permission_grants`, anti-lockout `422`, observer `403` rejection).
- **Layer 3 (`0-diff` OpenAPI 3.1 Contracts & `lint-imports`)**: `scripts/export_openapi.py --check`, `tests/contract/test_openapi_contract.py`, `.venv/bin/lint-imports`, `lint_spine.py`.
- **Security Layer**: verification of `422 ERR_ADMIN_LOCKOUT_PREVENTED` anti-lockout, `403 ERR_OBSERVER_MODE_READ_ONLY` rejection, non-`SECOPS` lock on the exceptions drawer, and zero exposed secrets (`WRITE_ONLY_NEVER_READABLE`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Inventory of Created / Modified Files (All `< 400` lines)

| Layer | File | Action | Role & Guardrails |
| :--- | :--- | :--- | :--- |
| **Alembic (`SQL`)** | `infra/migrations/versions/20261111_1703_story_17_3_iam_accounts_and_grant_resource_kind.py` | Created | `iam_accounts` table (`UUIDv7`, `roles_jsonb`, `team_ids_jsonb`, `HUMAN \| SERVICE_PRINCIPAL`), `role_permission_grants` extension (`resource_kind`, `effect='INHERITANCE_BLOCK'`, composite unique index), reversible `upgrade`/`downgrade`. |
| **Domain (`orcia-core`)** | `packages/orcia-core/src/orcia_core/permissions/errors.py` | Modified | Added `InvalidIamRoleError` (`422 ERR_IAM_INVALID_ROLE`) and `DuplicateIamPrincipalError` (`409 ERR_IAM_DUPLICATE_PRINCIPAL`). |
| **Domain (`orcia-core`)** | `packages/orcia-core/src/orcia_core/permissions/role_matrix.py` | Created (`242` lines) | Closed set of **6 official roles** (`PLATFORM_ADMIN`, `SECOPS`, `BU_LEAD`, `TEAM_LEAD`, `CONTRIBUTOR`, `OBSERVER`), `DEFAULT_ROLE_PERMISSION_MATRIX` with `secret_visibility = "WRITE_ONLY_NEVER_READABLE"`, `RolePermissionGrant` (`resource_kind`). |
| **Domain (`orcia-core`)** | `packages/orcia-core/src/orcia_core/permissions/iam_accounts.py` | Created (`342` lines) | `IamAccountsGovernanceService`, validation of the 6 roles, Day-0 sync (`["PLATFORM_ADMIN", "SECOPS"]`), and deterministic anti-lockout invariant (`assert_anti_lockout_on_accounts` -> `422 ERR_ADMIN_LOCKOUT_PREVENTED`). |
| **Domain (`orcia-core`)** | `packages/orcia-core/src/orcia_core/permissions/hierarchical_rbac.py` | Modified | Support for `resource_kind` (`ALL \| WORKFLOW \| AGENT \| DATASOURCE \| CONNECTOR`) and `effect="INHERITANCE_BLOCK"` in RBAC inheritance evaluation. |
| **SQL 18 Persistence** | `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_iam_account_helpers.py` | Created (`221` lines) | Idempotent DDL, row mapping, Day-0 candidate resolution (`users` / `platform_settings`), `org_units.member_user_ids_jsonb` sync. |
| **SQL 18 Persistence** | `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_iam_accounts.py` | Created (`301` lines) | Transactional PostgreSQL 18 CRUD (`SELECT ... FOR UPDATE` anti-lockout) on `iam_accounts`. |
| **SQL 18 Persistence** | `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_iam_grants.py` | Created (`280` lines) | Idempotent PostgreSQL 18 persistence (`ON CONFLICT`) and deletion of `role_permission_grants` with `resource_kind` and `INHERITANCE_BLOCK`. |
| **FastAPI API** | `apps/api/src/orcia_api/schemas/iam_accounts.py` & `schemas/settings_and_studio.py` | Created / Modified | Pydantic v2 contracts (`IamAccountResponse`, `RoleMatrixResponse`, `DelegateGrantRequest` with `resource_kind` and `INHERITANCE_BLOCK`). |
| **FastAPI API** | `apps/api/src/orcia_api/routers/iam_accounts.py`, `_settings_helpers.py`, `settings_and_studio.py`, `studio_and_wizards.py` | Created / Split | `GET/POST/PATCH/DELETE /api/v1/settings/iam/accounts`, `GET /api/v1/settings/iam/role-matrix`, `GET/POST/DELETE /api/v1/settings/iam/grants` endpoints + split under `< 400` lines. |
| **FastAPI API** | `apps/api/src/orcia_api/errors/registry.py`, `dependencies/`, `main.py` | Modified | RFC 9457 registration (`422` / `409`), wiring `IamAccountsGovernanceService` in the Composition Root. |
| **OpenAPI 3.1 SDK** | `scripts/export_openapi.py`, `packages/api-client/src/generated/iam_accounts.ts`, `domains/catalogAndPermissions.ts` | Modified / Generated | `iam_accounts` OpenAPI shard (`0-diff`), typed client methods (`listIamAccounts`, `createIamAccount`, `updateIamAccount`, `deleteIamAccount`, `getIamRoleMatrix`, `listIamGrants`, `deleteIamGrant`). |
| **Direction C SPA** | `apps/web/src/features/admin/iam/{iamApiBridge.ts,IamAccountsDirectoryCard.tsx,IamAccountModal.tsx,IamNativeRoleMatrixCard.tsx,IamSecopsExceptionForm.tsx,IamSecopsExceptionsDrawer.tsx}` | Created (`190–340` lines) | `/settings?tab=iam` 3-panel hub: Accounts Directory + `OrciaDialog` modal (anti-LastPass), read-only Native 6-Role Matrix + `AD-21` banner, and collapsed SecOps exceptions drawer (`ALLOW` / `DENY` / `INHERITANCE_BLOCK`). |
| **SPA Routes & i18n** | `apps/web/src/routes/{SettingsIamOrganizationSection.tsx,SettingsIamGrantsList.tsx,settings.tsx}`, `i18n/locales/*.ts`, `contextualHelpCatalog.ts`, `platformSetupStore.tsx` | Modified / Created | Complete eradication of `"Lire / Voir les secrets"` / `"Read / View secrets"` (`0` occurrences in production), full FR/EN parity, `GET` rehydration on mount (`F5` survival). |
| **Registry & Sprint** | `docs/product/capabilities.yaml`, `docs/implementation-artifacts/sprint-status.yaml` | Modified | Updated `CAP-050`, `CAP-051`, `CAP-055`, `CAP-057`; `17-3-...` set to `done` and `17-4-...` to `ready-for-dev`. |
| **Tests (`AD-17`)** | `tests/unit/test_story_17_3_iam_accounts_and_role_matrix.py`, `tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py`, `apps/web/src/__tests__/{vitestIamMockHandlers.ts,story-17-3-iam-accounts-matrix-and-secops-drawer.test.tsx,i18n-and-shell.test.tsx}` | Created / Modified | Full coverage across all 5 `AD-17` layers and security. |

### 3.2 Quality Metrics, Coverage (`>= 90%`) & 5-Layer Validation (`AD-17`)

- **Python Static Quality & Architecture**:
  - `ruff format --check .`: `678 files already formatted` (`0` diffs).
  - `ruff check .`: `All checks passed!` (`0` errors, including `TID251` and `E501`).
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 279 source files`.
  - `lint-imports`: `Contracts: 5 kept, 0 broken` (`314` files, `1848` dependencies, zero cycles, `orcia_core.permissions` hexagonal purity respected).
  - `lint_spine.py`: `ok: true, total_findings: 0`.
- **Layer 1a & Layer 2 (Pytest Unit + Architectural Audit + PostgreSQL 18 `testcontainers`)**:
  - `26 passed` (`test_story_17_3_iam_accounts_and_role_matrix.py`, `test_epic_8_settings_rbac_llm_studio_and_wizards.py`, `test_permissions_and_auth.py`, `test_codebase_architectural_anti_patterns_audit.py`, `test_story_17_3_iam_accounts_and_secops_postgres18.py` with Alembic `20261111_1703` `upgrade -> downgrade -> upgrade` cycle and direct SQL `SELECT` queries on `iam_accounts`, `org_units`, and `role_permission_grants`).
  - **Measured coverage** (`--cov-fail-under=90`): **`91.96%`** overall (`iam_accounts.py`: `100%`, `sql_iam_accounts.py`: `95%`, `role_matrix.py`: `94%`, `sql_iam_grants.py`: `86%`, `sql_iam_account_helpers.py`: `82%`).
- **Layer 3 (`0-diff` OpenAPI 3.1 Contracts & Schemathesis Fuzzing)**:
  - `scripts/export_openapi.py --check`: `0-diff`.
  - `pytest tests/contract/test_openapi_contract.py`: `2 passed` (`100%`).
- **Layer 1b & TypeScript Frontend Guardrails (`pnpm turbo run lint typecheck test`)**:
  - `Tasks: 9 successful, 9 total` (`@orcia/ui`, `@orcia/api-client`, `@orcia/web` `lint` + `typecheck` + `test`).
  - `@orcia/web:test`: **`12/12` suites passed (`63/63` tests)** including `story-17-3-iam-accounts-matrix-and-secops-drawer.test.tsx` (`3/3`, `F5` survival `unmount -> render`, `SECOPS` separation, `422` anti-lockout, SecOps drawer), `i18n-and-shell.test.tsx` (`26/26`), `design-system-look-and-feel-isolation.test.tsx`, and `zero-dead-buttons-and-silent-catches-audit.test.tsx`.
- **Security & `AD-21` Zero-Exposed-Secrets Policy**:
  - `0` occurrences of `"Lire / Voir les secrets"` or `"Read / View secrets"` in production code across `apps/web` and `packages/ui`.
  - `secret_visibility_policy == "WRITE_ONLY_NEVER_READABLE"` enforced end-to-end.
