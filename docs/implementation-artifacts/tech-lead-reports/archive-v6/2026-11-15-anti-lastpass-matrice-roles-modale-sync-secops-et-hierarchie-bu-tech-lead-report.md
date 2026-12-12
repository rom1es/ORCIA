# 2026-11-15 — LastPass Blocking on Combobox/Modals, "6-Role Matrix" Modal, SecOps Role Sync (`iam_accounts` ↔ Session/RBAC) & Unit Visual Hierarchy (`BU Core` / `StatusBadge`)

- **Date**: 2026-11-15
- **Story / Sprint Key**: `2026-11-15-anti-lastpass-matrice-roles-modale-sync-secops-et-hierarchie-bu` (`Cross-Cutting IAM / UX / RBAC Security Adjustment`)
- **Capability(ies)**: `CAP-050`, `CAP-051`, `CAP-058` — classification: `ux | hygiene | feature`
- **Author / Context**: User feedback + validated UX arbitrations (Sally 🎨 & Winston 📐) following real usage of `Settings > Organization` and `Settings > Accounts & Permissions`:
  1. Prevent LastPass and password manager extensions from triggering on user/lead/collaborator search fields and Organization/IAM modals.
  2. Declutter `Accounts & Permissions` by converting the static documentary block "Official 6-Role Platform Matrix" into an **on-demand help modal** (`View the 6-role matrix` from the directory and the account assignment modal, validated Choice A1), leaving only 2 operational blocks on the page.
  3. Fix the read-only lock on `Exceptions & Scope Isolation (SecOps)` when a user holds the `SECOPS` role in `iam_accounts` (`Romain Esnault`: `['PLATFORM_ADMIN', 'SECOPS']` in DB, but session/RBAC restricted to `PLATFORM_ADMIN`).
  4. Re-prioritize the organizational unit row (`Organization Structure`) by emphasizing the name (`BU Core`) rather than its type (`Division / BU`) and lead via a pastel `cobalt` `StatusBadge` and a `neutral` lead badge (validated Choice A2).
- **Associated Commits**: *Currently under local implementation*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Point 1 — LastPass menu on member / lead search**:
   - On `OrciaKnownUserCombobox` (`Create an organizational unit`, `Unit members`), despite `autoComplete="off"` and `data-lpignore="true"`, LastPass on `localhost` displays its saved credentials list (`tom1@gmail.com`, `resnault`).
   - Observed technical causes: `<input type="text">` without an explicit `name` attribute, placeholders containing trigger words `"Identifiant"`, `"e-mail"` and the example `claire.martin@entreprise.fr`, plus Shadow DOM injection (`data-lastpass-infield`, `data-lastpass-root`) not targeted by the legacy CSS rule `tokens.css:L946-L955`.
2. **Point 2 — Documentary block "2. Official 6-Role Matrix" (validated Choice A1)**:
   - `IamNativeRoleMatrixCard` is 100% static/documentary (no mutations or inputs) yet pushes the operational `Exceptions & Scope Isolation (SecOps)` section all the way to the bottom of the page.
   - Chosen solution: move it into an on-demand accessible modal (`IamRoleMatrixReferenceModal`), triggered from a secondary button in the header of `1. Accounts Directory` and directly inside `IamAccountModal`, so that the page keeps only `1. Accounts Directory & Role Assignment` and `2. Exceptions & Scope Isolation (Advanced — SecOps)`.
3. **Point 3 — SecOps lock despite assignment in the directory**:
   - Direct local PostgreSQL check (`users` + `iam_accounts`): `Romain Esnault` has `users.platform_role = 'PLATFORM_ADMIN'` and `iam_accounts.roles_jsonb = ['PLATFORM_ADMIN', 'SECOPS']`.
   - Triple desynchronization detected:
     1. *IAM write vs backend session cache*: `PATCH /api/v1/settings/iam/accounts/{id}` (`iam_accounts.py` -> `sql_iam_accounts.py`) updates `iam_accounts.roles_jsonb` without resynchronizing `UserIdentity` in in-memory `AuthAndOrganizationService`.
     2. *SQL Join & RBAC Engine*: `load_local_auth_candidate_from_postgres18` / `load_auth_candidate_by_id_from_postgres18` (`sql_local_auth.py`) only join on `LOWER(i.email) = LOWER(u.email)` (missing `principal_id`) and **above all**, on the RBAC engine side `HierarchicalRbacService.delegate_grant` (`hierarchical_rbac.py:L268-L272`), `delegator_roles` only inspects `delegator.platform_role` and `delegator.human_profile_archetype`, ignoring `delegator.roles` (`iam_accounts.roles_jsonb`)!
     3. *Frontend*: `SettingsIamOrganizationSection.tsx` only checks `useAuthSessionStore` (`roles` / `activeHat`) and does not re-run `hydrateSession({ force: true })` after editing the directory.
4. **Point 4 — `Division / BU` type overpowering the `BU Core` name (validated Choice A2)**:
   - In `SettingsOrganizationUnitRow.tsx`, the `Division / BU` (`org-unit-kind-badge-*`) and `Lead: ...` (`org-unit-lead-badge-*`) badges use `StatusBadge` with `tone="cobalt"`. Yet in `StatusBadge.tsx:L20-L24`, `cobalt` is the only solid primary blue `#2563EB` background tone (identical to the `+ New unit` CTA), visually overshadowing `<strong>BU Core</strong>`.

### 1.2 Exploration, GitNexus Impact Analysis, Factoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`, `repo: "/home/romain/Documents/Projects/ORCIA"`, `direction: "upstream"`)**:
  - `OrciaKnownUserCombobox` (`packages/ui/src/primitives/OrciaKnownUserCombobox.tsx`): `542` impacted symbols (`379` direct `d=1`, `143` processes, `20` modules — `CRITICAL` risk). Audit confirmed in `story-17-2-org-hierarchy-and-modals.test.tsx`: all tests target `getByTestId(...)`, none use `getByRole('combobox')`, so switching to `type="search"` is non-breaking.
  - `rehydrate_user_from_pg_by_id` (`apps/api/src/orcia_api/routers/_auth_pg_helpers.py`): `322` impacted symbols (`176` direct — `CRITICAL` risk). Factored a dedicated helper `sync_auth_service_user_by_email_from_pg` without altering the contract of existing callers.
  - `StatusBadge` (`packages/ui/src/primitives/StatusBadge.tsx`) and `IamNativeRoleMatrixCard` (`apps/web/src/features/admin/iam/IamNativeRoleMatrixCard.tsx`): purely visual change / move into a reusable modal component; zero broken CSS assertions in `story-17-2` or `story-17-3`.
- **File size control (< 350–400 L per file)**:
  - `IamAccountsDirectoryCard.tsx` (`221` L), `SettingsIamOrganizationSection.tsx` (`331` L), `IamAccountModal.tsx` (`336` L), `SettingsOrganizationUnitRow.tsx` (`214` L), `_auth_pg_helpers.py` (`335` L), `iam_accounts.py` (`354` L), `sql_local_auth.py` (`298` L).
  - The 6-role reference modal is isolated into a new dedicated component (`IamRoleMatrixReferenceModal.tsx`, `< 120` L) rather than bloating `SettingsIamOrganizationSection.tsx` beyond `360` lines.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No Alembic migration required: the columns `users.platform_role` and `iam_accounts.roles_jsonb` / `principal_id` / `email` already exist (`20261111_1703`).

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_local_auth.py`:
  - Widen the SQL join toward `iam_accounts` to match `LOWER(i.email) = LOWER(u.email) OR LOWER(i.principal_id) = LOWER(u.email)` (via subquery / strict priority to 1 active row) so alignment is guaranteed even if the IAM email or principal differs slightly.
- `packages/orcia-core/src/orcia_core/permissions/hierarchical_rbac.py`:
  - Factor a pure internal helper `_effective_identity_roles(user: UserIdentity) -> tuple[str, ...]` combining `user.platform_role`, `*user.roles`, and `"SECOPS"` if `user.human_profile_archetype == "SECOPS"`, then use it in `resolve_effective_verbs` and `delegate_grant` so that a user granted `SECOPS` (or any other official role) in `iam_accounts.roles_jsonb` actually holds the verbs and right to edit SecOps exceptions on the API side.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` & `apps/api/src/orcia_api/routers/iam_accounts.py`:
  - Add `sync_auth_service_user_by_email_from_pg` (reusing `load_local_auth_candidate_from_postgres18` + `user_identity_from_candidate` + `auth_svc.register_user`) and call it after `POST`/`PATCH`/`DELETE /api/v1/settings/iam/accounts` to instantly synchronize roles in RAM and in `/api/v1/auth/session` / `/refresh` / `resolve_request_user`.
  - In `_auth_session_routes.py`, ensure `hydrate_user_identity_from_pg` re-registers the hydrated identity in `svc` on `/session` and `/refresh`.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- **Anti-LastPass**:
  - `packages/ui/src/styles/tokens.css`: normalize `input[type="search"]` and extend anti-extension selectors (`[data-lastpass-infield]`, `[data-lastpass-root]`, `[id^="__lpform_"]`, `com-1password-button`).
  - `OrciaKnownUserCombobox.tsx`, `OrciaSearchableSelect.tsx`, `DesignSystemControls.tsx` (`OrciaInput`), `CreateOrgUnitModal.tsx`, `ManageOrgUnitMembersModal.tsx`, `IamAccountModal.tsx`: switch comboboxes to `type="search"` with neutral filtering `name`, harden attributes (`autoComplete`, `data-lpignore`, `data-1p-ignore`, `data-bwignore`, `data-protonpass-ignore`, `data-form-type="other"`), and remove login words/patterns (`Identifiant`, `e-mail`, `@`) from search placeholders in `organization_modals_labels.ts` (`FR` & `EN`).
- **6-Role Matrix Modal (Choice A1)**:
  - Create `apps/web/src/features/admin/iam/IamRoleMatrixReferenceModal.tsx` (`z-[60]`, isolated `Escape`, backdrop/button close).
  - Remove inline rendering of `IamNativeRoleMatrixCard` in `SettingsIamOrganizationSection.tsx`, renumber exceptions to `2. Exceptions & Scope Isolation (Advanced — SecOps)` in `iam_accounts_labels.ts`, and wire the `View the 6-role matrix` button in `IamAccountsDirectoryCard.tsx` and `IamAccountModal.tsx`.
- **SecOps UI Unlock**:
  - In `apps/web/src/stores/authSessionStore.ts` (`hydrateSession({ force?: boolean })`) and `SettingsIamOrganizationSection.tsx`, force `hydrateSession({ force: true })` after IAM directory mutations and derive `currentAccountRoles` from `ACTIVE` accounts matching the logged-in user.
- **Unit Visual Hierarchy (Choice A2)**:
  - `packages/ui/src/styles/tokens.css` & `packages/ui/src/primitives/StatusBadge.tsx`: switch `cobalt` to pastel (`--color-badge-cobalt-bg` / `-fg` / `-border`, light & dark).
  - `apps/web/src/routes/SettingsOrganizationUnitRow.tsx`: enlarge/emphasize the name (`text-base font-semibold`, `data-testid="org-unit-name-{id}"`) and switch `org-unit-lead-badge-{id}` to `tone="neutral"`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`pytest`) & 1b (`Vitest`)**:
  - `@orcia/ui` tests: `OrciaKnownUserCombobox` / `OrciaSearchableSelect` anti-LastPass attributes (`type="search"`, neutral `name`) and pastel `StatusBadge` tokens (`cobalt`).
  - `@orcia/web` tests (`story-17-3-iam-accounts-matrix-and-secops-drawer.test.tsx`, `story-17-2-org-hierarchy-and-modals.test.tsx`, `i18n-and-shell.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`): opening/closing the Matrix modal from the directory AND from `IamAccountModal`, immediate unlocking of `2. SecOps Exceptions & Isolation` after adding the `SECOPS` role + `F5` survival, `org-unit-name-*` emphasis, and login-pattern-free placeholders.
  - Python unit & PG18 `testcontainers` tests (`test_story_17_3_iam_accounts_and_role_matrix.py`, `test_story_17_3_iam_accounts_and_secops_postgres18.py`): `iam_accounts` $\rightarrow$ `UserIdentity.roles` $\rightarrow$ `/auth/session` sync + `POST /settings/iam/grants` delegation with `SECOPS` role originating from `iam_accounts`.
- **Layer 3 (`lint-imports`, `mypy`, `ruff`, `lint_spine.py`) & Layer 5 (`Playwright E2E`)**:
  - Run `e2e/07-spaces-org-and-workspace-persistence.spec.ts` and `e2e/11-screens-smoke-without-server-errors.spec.ts` on isolated ephemeral stack (`3101`/`8100`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Inventory of Created & Modified Files

| Layer | File | Type | Role / Details | Size |
| :--- | :--- | :--- | :--- | :--- |
| **Core (`orcia-core`)** | `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_local_auth.py` | Modified | `LEFT JOIN LATERAL` join `users ↔ iam_accounts` (`email` / `principal_id`) and `iam_roles_jsonb` deduplication when `status` is `ACTIVE` | `318` L |
| **Core (`orcia-core`)** | `packages/orcia-core/src/orcia_core/permissions/hierarchical_rbac.py` | Modified | Extraction of pure helper `_effective_identity_roles(user)` and wiring into `resolve_effective_verbs` & `delegate_grant` (`DEBT-RBAC-SPLIT-01` opened) | `485` L |
| **API (`apps/api`)** | `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` | Modified | Added `resolve_app_db_engine(request)`, `sync_auth_service_user_by_email_from_pg(...)`, and RAM resynchronization `auth_svc.register_user` in `hydrate_user_identity_from_pg` | `377` L |
| **API (`apps/api`)** | `apps/api/src/orcia_api/routers/_auth_session_routes.py` | Modified | Re-registration of hydrated identity in RAM during `_rotate_refresh_and_hydrate` (`/refresh`) | `238` L |
| **API (`apps/api`)** | `apps/api/src/orcia_api/routers/iam_accounts.py` | Modified | Call to `await sync_auth_service_user_by_email_from_pg` after `POST /accounts`, `PATCH /accounts/{id}`, and `DELETE /accounts/{id}` | `365` L |
| **Design System (`@orcia/ui`)** | `packages/ui/src/styles/tokens.css` | Modified | Light/dark pastel `--color-badge-cobalt-{bg,fg,border}` tokens, `input[type="search"]` normalization, `.text-base`, `.orcia-ds-btn-sm`, extension selector hiding (`[data-lpignore="true"]`, `[id^="__lpform_"]`, `com-1password-button`) | — |
| **Design System (`@orcia/ui`)** | `packages/ui/src/primitives/StatusBadge.tsx` | Modified | `cobalt` tone migrated to semantic pastel CSS variables (`0` hardcoded hex/rgba colors) | `78` L |
| **Design System (`@orcia/ui`)** | `packages/ui/src/primitives/OrciaKnownUserCombobox.tsx` | Modified | Switched to `type="search"`, `name="orcia_directory_filter_q"`, and anti-autofill attributes (`data-lpignore`, `data-1p-ignore`, `data-bwignore`, `data-protonpass-ignore`, `data-form-type="other"`) | `307` L |
| **Design System (`@orcia/ui`)** | `packages/ui/src/primitives/OrciaSearchableSelect.tsx` | Modified | Switched to `type="search"`, `name="orcia_select_filter_q"`, and uniform anti-autofill attributes | `286` L |
| **Design System (`@orcia/ui`)** | `packages/ui/src/primitives/DesignSystemControls.tsx` | Modified | Added `size="sm"` on `OrciaButton` (`.orcia-ds-btn-sm`) and non-login anti-autofill defaults on `OrciaInput` (excluding `LOGIN_AUTOCOMPLETE_TOKENS` allowlist) | `362` L |
| **Frontend (`apps/web`)** | `apps/web/src/i18n/locales/organization_modals_labels.ts` | Modified | Neutral anti-LastPass FR/EN labels/placeholders (`leadPlaceholder`, `addMemberPlaceholder`) | `235` L |
| **Frontend (`apps/web`)** | `apps/web/src/i18n/locales/iam_accounts_labels.ts` | Modified | `openRoleMatrixCta` / `closeRoleMatrixCta` labels, removal of `"2. "` prefix from the matrix, and renumbering of `secopsDrawer` to `2. Exceptions & Scope Isolation (Advanced — SecOps)` | `377` L |
| **Frontend (`apps/web`)** | `apps/web/src/features/admin/iam/IamRoleMatrixReferenceModal.tsx` | **Created** | Accessible reference modal (`role="dialog"`, `z-[60]`, isolated `Escape`, `data-testid="iam-role-matrix-modal"`) wrapping the 6-role matrix | `96` L |
| **Frontend (`apps/web`)** | `apps/web/src/features/admin/iam/IamAccountsDirectoryCard.tsx` | Modified | Secondary `iam-open-role-matrix-modal-btn` button wired to `onOpenRoleMatrix` (required prop) | `234` L |
| **Frontend (`apps/web`)** | `apps/web/src/features/admin/iam/IamAccountModal.tsx` | Modified | `iam-modal-open-role-matrix-btn` link/button to the modal matrix + neutral `name` (`iam_member_full_name`, `iam_member_directory_ref`) and anti-autofill attributes | `357` L |
| **Frontend (`apps/web`)** | `apps/web/src/features/admin/organization/CreateOrgUnitModal.tsx` | Modified | Neutral attributes (`org_unit_title`, `org_unit_short_code`) and extension blocking | `304` L |
| **Frontend (`apps/web`)** | `apps/web/src/features/admin/organization/EditOrgUnitModal.tsx` | Modified | Neutral attributes and extension blocking on unit editing | `187` L |
| **Frontend (`apps/web`)** | `apps/web/src/features/admin/organization/OrgUnitInlineCreateMemberModal.tsx` | Modified | Neutral attributes and extension blocking on inline member creation | `167` L |
| **Frontend (`apps/web`)** | `apps/web/src/routes/SettingsOrganizationUnitRow.tsx` | Modified | Typographic emphasis on name (`<strong data-testid="org-unit-name-..." className="text-base font-semibold tracking-tight">`), lead badge switched to `tone="neutral"`, type badge kept as pastel `tone="cobalt"` | `220` L |
| **Frontend (`apps/web`)** | `apps/web/src/routes/SettingsIamOrganizationSection.tsx` | Modified | Removed inline `IamNativeRoleMatrixCard` card, mounted `IamRoleMatrixReferenceModal`, and added `hydrateSession({ force: true })` resynchronization after IAM mutation | `351` L |
| **Frontend (`apps/web`)** | `apps/web/src/stores/authSessionStore.ts` | Modified | `hydrateSession({ force?: boolean })` option without resetting `isHydrating: true` on authenticated session + active IAM roles resolution (`currentAccountRoles`) | `308` L |
| **Tests (Backend)** | `tests/unit/test_story_17_3_iam_accounts_and_role_matrix.py` | Modified | Unit test `test_story_17_3_secops_delegation_authorized_via_iam_roles` | `444` L |
| **Tests (Backend PG18)** | `tests/integration/api/_story_17_3_fixtures.py` | **Created** | Extraction of shared PostgreSQL 18 `testcontainers` fixtures for Story 17.3 | `115` L |
| **Tests (Backend PG18)** | `tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py` | Modified | Vertical PG18 test `test_iam_admin_secops_elevation_vertical_postgres18` (`HTTP -> SQL -> RAM -> delegate_grant`) | `393` L |
| **Tests (Frontend & Mocks)** | `packages/ui/src/__tests__/status-badge-and-anti-lastpass-inputs.test.tsx`, `apps/web/src/__tests__/vitest.setup.ts`, `apps/web/src/__tests__/vitestIamMockHandlers.ts`, `story-17-3-iam-accounts-matrix-and-secops-drawer.test.tsx`, `story-17-2-org-hierarchy-and-modals.test.tsx`, `i18n-and-shell.test.tsx` | Created / Modified | Direction C pastel cobalt coverage, anti-LastPass attributes, matrix modal open/close, and session mock synchronized with `getVitestIamAccounts()` | `71` L (UI test) |
| **Governance & Docs** | `docs/implementation-artifacts/sprint-status.yaml`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Registered `DEBT-RBAC-SPLIT-01`, updated `CAP-050` / `CAP-051` / `CAP-058`, and indexed the report | — |

### 3.2 Technical Governance, Debt & GitNexus Analysis
- **File Sizes & Arbitration**: 19/20 modified application files respect the `< 380` line threshold; `hierarchical_rbac.py` grew from `450` L to `485` L (+35 L). Per validated arbitration, the change remains surgical and dedicated ticket **`DEBT-RBAC-SPLIT-01`** (`P2`, `epic-8`) was opened in [sprint-status.yaml](file:///home/romain/Documents/Projects/ORCIA/docs/implementation-artifacts/sprint-status.yaml).
- **GitNexus Indexing & Impact (`npx gitnexus analyze` + `gitnexus_detect_changes`)**:
  - Graph re-indexed (`Repository indexed successfully (43.8s)`): **`25,474` nodes**, **`44,411` edges**, **`389` clusters**, **`1,293` flows**.
  - `unstaged` scope on `/home/romain/Documents/Projects/ORCIA`: `changed_count: 85` symbols, `affected_count: 31` impacted flows, `changed_files: 30`, `risk_level: "critical"` (including the critical Auth/IAM/RBAC chain).

### 3.3 Automated Checks (5 `AD-17` Layers & Quality Gates)
- **Python Quality & Architecture**:
  - `.venv/bin/ruff format --check packages apps tests`: **PASS** (`451 files already formatted`).
  - `.venv/bin/ruff check packages apps tests`: **PASS** (`All checks passed!`).
  - `.venv/bin/lint-imports`: **PASS** (`Contracts: 5 kept, 0 broken`).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **PASS** (`Success: no issues found in 341 source files`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **PASS** (`{"ok": true, "total_findings": 0}`).
  - `.venv/bin/pytest tests/unit/test_codebase_architectural_anti_patterns_audit.py -q`: **PASS** (`4 passed`).
- **Unit, PG18 Integration & Backend Security Tests**:
  - `.venv/bin/pytest tests/unit/test_story_17_3_iam_accounts_and_role_matrix.py tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py tests/unit/test_auth_pg_rehydration_after_reload.py tests/security/test_api_security_baseline.py tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py tests/integration/api/test_auth_pg_rehydration_postgres18.py -q`: **PASS** (`50 passed in 37.13s`).
- **Frontend (`@orcia/ui` & `apps/web`) & Playwright E2E**:
  - `pnpm --filter @orcia/ui test`: **PASS** (`23/23` suites, `97/97` tests).
  - `pnpm --filter @orcia/web exec playwright test e2e/07-spaces-org-and-workspace-persistence.spec.ts e2e/11-screens-smoke-without-server-errors.spec.ts --reporter=list`: **PASS** (`3 passed, 3 skipped (51.0s)` — 3 desktop cases skipped on the `mobile-companion` project).
  - `pnpm turbo run lint typecheck test` & live catalog synchronization (`scripts/check_implementation_docs.py`, `pnpm site:sync`, `pnpm site:check`): executed after final update of documents and manifest.
