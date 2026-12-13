# 2026-11-18 — Epic 20 Architecture Review (`VALIDATE`) Fixes

- **Date**: 2026-11-18
- **Story / Sprint Key**: `2026-11-18-epic-20-validate-fixes` (`Epic 20` / `VALIDATE Fixes`)
- **Capability(ies)**: `CAP-010`, `CAP-030`, `CAP-034`, `CAP-036`, `CAP-202` — classification: `hygiene` / `feature`
- **Author / Context**: Complete resolution of the 10 findings (`3 BLOCKING`, `4 MAJOR`, `3 MINOR`) from the final architecture review (`VALIDATE`) on Epic 20 (`Stories 20.1, 20.2, 20.3, 20.4`), including strict L1–L4 ontological isolation (`AD-7`, `AD-19`), IAM/Audit security (`AD-6`, `AD-21`), `<= 350` L file-size splitting, and `@orcia/ui` i18n compliance.
- **Associated Commits**: *implementation in progress*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
The final architecture review (`VALIDATE`) on Epic 20 identified **10 gaps** across three severity levels:
1. **`BLOCKING-1` (`Story 20.2`)**: unscoped `concept_key` (global `slugifyGlossaryConceptKey` by term) + `SQL_FIND_CONCEPT_FOR_UPSERT` able to match and overwrite/downgrade an existing concept from another level/scope (`1_ENTERPRISE` or another BU) instead of raising `HTTP 409 ERR_ONTOLOGY_CONFLICT`.
2. **`BLOCKING-2` (`Story 20.2`)**: possible arbitrary injection of `target_scope_id` at promotion creation (`resolve_next_promotion_target` trusted `explicit_target_scope_id`), unfiltered/unauthenticated `GET /api/v1/ontology-rag/state`, and `POST /api/v1/ontology-rag/ontology/promote` (`promote_concept`) checking only role without confining `target_scope_id` to the governed scope.
3. **`BLOCKING-3` (`Story 20.1`)**: `GET /api/v1/settings/iam/accounts` accessible to any authenticated user instead of being restricted to `PLATFORM_ADMIN` / `SECOPS` (`403` for `BU_LEAD`, `TEAM_LEAD`, `CONTRIBUTOR`, `OBSERVER`).
4. **`MAJOR-4` (`Story 20.2`)**: fail-open `can_read_ontology_item` (`ws is None -> True`) at `4_WORKSPACE`/`3_WORKSPACE` level, and erroneous write of `workspace_id` into `audit_ledger.org_unit_id` by `record_ontology_audit_event_pg`.
5. **`MAJOR-5` (`Story 20.2`)**: domain facade bypasses (`evaluator._memberships  # noqa: SLF001` and direct `orcia_core.ontology._internal.*` imports in API routers).
6. **`MAJOR-6` (`Story 20.1`)**: `_finops_auth_guards.py` used `elif org_scope.direct_led_team_ids:`, excluding externally led teams when a user is also `BU_LEAD` of another BU (replaced with the union `governed_bu_ids | direct_led_team_ids`).
7. **`MAJOR-7` (`Story 20.1 / 20.2`)**: file sizes `> 400` L on `SettingsOrganizationUnitsBlock.tsx` (`476` L) and `OntologyAndKbExplorerPanel.tsx` (`410` L), and missing `SECOPS` UI access to `Settings > Accounts & Permissions` (`/settings?tab=iam`).
8. **`MINOR-8` (`Story 20.2 / 20.3`)**: `WorkspaceGlossaryAndOntologyTab.tsx` guessed `scopeId` from `orgUnits` instead of using backend `writableScopes`; hardcoded `isFr ? ... : ...` ternaries in `@orcia/ui` (`UserSettingsProfileAndPassthroughTabs.tsx`, `UserSettingsPassthroughTab.tsx`); fake `setPassthroughTested(true)` fallback in `UserSettingsModalDialog.tsx`.
9. **`MINOR-9` (`Story 20.2`)**: dummy static IDs (`scope-bu-digital`, `scope-subteam-checkout`, `scope-team-core`, `ws-solution-paiement`) in `_ontology_promotions_handlers.py`.
10. **`MINOR-10` (`Story 20.4`)**: only considering `unit_type == "BU"` instead of `("BU", "TRIBE")` in `_sql_user_profile_orgs.py`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **Impacted Symbols**:
  - Backend: `SQL_FIND_CONCEPT_FOR_UPSERT`, `upsert_concept_pg`, `record_ontology_audit_event_pg`, `can_read_ontology_item`, `resolve_next_promotion_target`, `OntologyGovernanceService.promote_concept`, `get_ontology_and_rag_state`, `promote_ontology_proposal`, `list_iam_accounts`, `enforce_audit_read_access`, `MatrixPermissionEvaluator`, `load_user_identity_and_orgs`.
  - Frontend: `ontologyApiBridge.ts`, `OntologyFeaturePanel`, `WorkspaceGlossaryAndOntologyTab.tsx`, `settingsRbacResolver.ts`, `ShellContainer.tsx`, `SettingsOrganizationUnitsBlock.tsx`, `OntologyAndKbExplorerPanel.tsx`, `UserSettingsProfileAndPassthroughTabs.tsx`, `UserSettingsPassthroughTab.tsx`, `UserSettingsModalDialog.tsx`, `shell_and_search_labels.ts`.
- **Refactoring & Splitting**:
  - Extracted `useOrgUnitsBlockActions.ts` out of `SettingsOrganizationUnitsBlock.tsx` (`476` L $\rightarrow$ `< 250` L).
  - Extracted `OntologyTripartiteAndStaleSection.tsx` out of `OntologyAndKbExplorerPanel.tsx` (`410` L $\rightarrow$ `< 290` L).
  - Introduced `OntologyScopeConflictError(OntologyConflictError)` (`http_status = 409`, `error_code = "ERR_ONTOLOGY_CONFLICT"`) to preserve `422` compatibility on immutable axioms while guaranteeing `HTTP 409 Conflict` on cross-scope collisions.
  - Exposed PG18 ontology adapters cleanly through the `orcia_core.ontology` facade (`__all__`) and added public method `MatrixPermissionEvaluator.list_memberships()`.

---

## 2. Implementation Plan

### 2.1 Database Schema & Alembic Migrations (`infra/migrations/versions/`)
- No new migration required: tables `ontology_concepts`, `ontology_promotion_proposals`, `audit_ledger`, `iam_accounts`, and `org_units` already have the necessary columns; the fixes address query semantics (`COALESCE(scope_id, '')`, `workspace_id` vs `org_unit_id` in `audit_ledger`) and `TRIBE` support.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/ontology/errors.py`: add `OntologyScopeConflictError(OntologyConflictError)` (`http_status=409`, `error_code="ERR_ONTOLOGY_CONFLICT"`).
- `packages/orcia-core/src/orcia_core/ontology/_internal/sql_ontology_queries.py` & `sql_ontology_repository.py`: select `(id, concept_key, level, scope_id)`, idempotency on `(LOWER(canonical_term), level, COALESCE(scope_id, ''))`, `409` rejection on cross-scope collision, and strict `workspace_id` / `org_unit_id` separation in `record_ontology_audit_event_pg`.
- `packages/orcia-core/src/orcia_core/ontology/permissions.py`: fail-closed (`ws is None -> False`) + inherited read on `ws.owner_org_unit_id` / ancestor BU in `can_read_ontology_item`, and strict canonical resolution + `403` rejection if `explicit_target_scope_id != canonical_scope_id` in `resolve_next_promotion_target`.
- `packages/orcia-core/src/orcia_core/ontology/impact_and_promotion.py`: scope confinement on `OntologyGovernanceService.promote_concept` and `upsert_concept`, plus public `save_proposal` method.
- `packages/orcia-core/src/orcia_core/ontology/__init__.py`: public facade exposure of PG18 repository and topology loader.
- `packages/orcia-core/src/orcia_core/permissions/evaluator.py`: add `list_memberships()`.
- `packages/orcia-core/src/orcia_core/audit_finops/_internal/_sql_user_profile_orgs.py`: include `unit_type in ("BU", "TRIBE")`.

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/errors/registry.py`: register `OntologyScopeConflictError` (`409`).
- `apps/api/src/orcia_api/routers/iam_accounts.py` & `_iam_accounts_passwords.py`: `PLATFORM_ADMIN` / `SECOPS` guard on `GET /api/v1/settings/iam/accounts`.
- `apps/api/src/orcia_api/routers/_finops_auth_guards.py`: union `governed_bu_ids | direct_led_team_ids` and associated workspaces.
- `apps/api/src/orcia_api/routers/ontology_and_rag.py`, `_ontology_promotions_handlers.py`, `_ontology_promotions_helpers.py`: remove `_internal.*` imports and `_memberships` access, authenticate + filter reads on `GET /ontology-rag/state`, confine `POST /ontology-rag/ontology/promote`, dynamic `OntologyHierarchyResolver`, and exact `workspace_id`/`org_unit_id` auditing.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `apps/web/src/components/ontologyApiBridge.ts`, `apps/web/src/features/ontology/index.tsx`, `apps/web/src/features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx`: generate `slugifyScopedConceptKey(term, level, scopeId)` (`<= 120` chars) and use backend-returned `writableScopes`.
- `apps/web/src/stores/settingsRbacResolver.ts`, `authSessionStore.ts`, `ShellContainer.tsx`, `shellPresets.ts`: `SECOPS` access to `Settings > Accounts & Permissions` (`visibleTabs: ["iam"]`, `canMutate: true`).
- File-size split for `SettingsOrganizationUnitsBlock.tsx` (`useOrgUnitsBlockActions.ts`) and `OntologyAndKbExplorerPanel.tsx` (`OntologyTripartiteAndStaleSection.tsx`) under `320` L.
- `packages/ui/src/primitives/UserAccountDropdownTypes.ts`, `UserSettingsProfileAndPassthroughTabs.tsx`, `UserSettingsPassthroughTab.tsx`, `UserSettingsModalDialog.tsx`, `apps/web/src/i18n/locales/shell_and_search_labels.ts`: remove hardcoded `isFr ? ... : ...` ternaries via `labels` props, and remove the fake `setPassthroughTested(true)` fallback.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a & 1b**: added/updated Python unit tests (`test_story_20_1_org_delegation_and_audit_scope.py`, `test_story_20_2_ontology_permissions_and_promotions.py`, `test_story_20_4_profile_streaks_and_assistant_usage.py`, `test_story_17_3_iam_accounts_and_role_matrix.py`, `test_story_3_2a_modular_monolith_kernel.py`) and TS Vitest (`story-17-1-settings-5-tabs-and-rbac.test.tsx`, `platform-auth-modes-2fa-and-settings-f5.test.tsx`, `story-20-2-glossaire-ontology-and-promotions.test.tsx`, `i18n-and-shell.test.tsx`, `vitestOntologyMockHandlers.ts`).
- **Layer 2 (`testcontainers` PG18)**: validation of all 6 PG18 integration suites + SQL assertion on `audit_ledger.workspace_id` / `org_unit_id` and `409 Conflict` collision blocking on `ontology_concepts`.
- **Layer 3**: `export_openapi.py --check`, `lint-imports`, `lint_spine.py`.
- **Security Layer**: isolation tests for `409` cross-scope overwrite, `403` `target_scope_id` injection, `403` `GET /settings/iam/accounts` for non-admin/SecOps, `403` cross-BU `promote`, and `GET /ontology-rag/state` filtering.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Table of Created / Modified Files

| Layer | File | Action | Line Count / Notes |
| --- | --- | --- | --- |
| **Core Ontology** | `packages/orcia-core/src/orcia_core/ontology/errors.py` | Modified | Added `OntologyScopeConflictError` (`HTTP 409`, `ERR_ONTOLOGY_CONFLICT`) |
| **Core Ontology** | `packages/orcia-core/src/orcia_core/ontology/_internal/sql_ontology_queries.py` | Modified | `SQL_FIND_CONCEPT_FOR_UPSERT` (`COALESCE(scope_id, '')`) & `resolve_ontology_audit_scope_uuids` |
| **Core Ontology** | `packages/orcia-core/src/orcia_core/ontology/_internal/sql_ontology_repository.py` | Modified | `343` L; cross-scope collision -> `409`, strict `workspace_id`/`org_unit_id` audit |
| **Core Ontology** | `packages/orcia-core/src/orcia_core/ontology/permissions.py` | Modified | `346` L; fail-closed `4_WORKSPACE` (`ws is None -> False`), canonical resolution + `403` `target_scope_id` rejection |
| **Core Ontology** | `packages/orcia-core/src/orcia_core/ontology/impact_and_promotion.py` | Modified | Scope confinement on `promote_concept`, `upsert_concept` (`409`), public `save_proposal` method |
| **Core Ontology** | `packages/orcia-core/src/orcia_core/ontology/__init__.py` | Modified | Public facade for PG18 repository & topology (removed `_internal` imports from API) |
| **Core Permissions** | `packages/orcia-core/src/orcia_core/permissions/evaluator.py` | Modified | Added `MatrixPermissionEvaluator.list_memberships()` |
| **Core Profile** | `packages/orcia-core/src/orcia_core/audit_finops/_internal/_sql_user_profile_orgs.py` | Modified | Support for `unit_type IN ("BU", "TRIBE")` |
| **API Errors** | `apps/api/src/orcia_api/errors/registry.py` | Modified | Registered `OntologyScopeConflictError` (`409`) |
| **API IAM** | `apps/api/src/orcia_api/routers/_iam_accounts_passwords.py` & `iam_accounts.py` | Modified | `PLATFORM_ADMIN` / `SECOPS` guard on `GET /api/v1/settings/iam/accounts` |
| **API Audit** | `apps/api/src/orcia_api/routers/_finops_auth_guards.py` | Modified | Union `governed_bu_ids \| direct_led_team_ids` + associated workspaces |
| **API Ontology** | `apps/api/src/orcia_api/routers/ontology_and_rag.py`, `_ontology_promotions_handlers.py`, `_ontology_promotions_helpers.py` | Modified | Auth + filtering on `GET /ontology-rag/state`, confinement on `POST /ontology/promote`, dynamic hierarchy, `349` L max, 0 `_internal` / `_memberships` |
| **UI `@orcia/ui`** | `packages/ui/src/shell/OntologyAndKbExplorerPanel.tsx` & `OntologyTripartiteAndStaleSection.tsx` | Modified / Created | Split `309` L / `138` L |
| **UI `@orcia/ui`** | `packages/ui/src/primitives/UserAccountDropdownTypes.ts`, `UserSettingsProfileAndPassthroughTabs.tsx`, `UserSettingsPassthroughTab.tsx`, `UserSettingsModalDialog.tsx` | Modified | `i18n` labels via props (0 `isFr` ternaries), removed fake `setPassthroughTested(true)` |
| **Frontend `@orcia/web`** | `apps/web/src/components/ontologyApiBridge.ts`, `features/ontology/index.tsx`, `features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx` | Modified | `slugifyScopedConceptKey(term, level, scopeId)` (`<= 120` chars), `342` L, backend `writableScopes` |
| **Frontend `@orcia/web`** | `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` & `useOrgUnitsBlockActions.ts` | Modified / Created | Split `214` L / `327` L |
| **Frontend `@orcia/web`** | `apps/web/src/stores/settingsRbacResolver.ts`, `authSessionStore.ts`, `components/ShellContainer.tsx`, `components/shellPresets.ts`, `i18n/locales/shell_and_search_labels.ts` | Modified | `SECOPS` access to `Settings > Accounts & Permissions` + FR/EN Passthrough labels |
| **Backend / E2E** | `packages/orcia-core/src/orcia_core/testing/{cassette_llm.py,__init__.py}`, `apps/api/src/orcia_api/dependencies/portal_and_assistant.py` | Modified | `DeterministicCassetteEmbedding(EmbeddingPort)` (`ORCIA_USE_CASSETTE_LLM=true`) after `ERR_NO_ACTIVE_EMBEDDING_MODEL` guard |
| **Backend** | `apps/api/src/orcia_api/routers/{_bootstrap_evaluator_sync.py,bootstrap_accostage.py}` | Created / Modified | Sync `platformSetupStore` (`org_units`, `workspaces`) to `auth_svc.evaluator` + reset `orchestration_service` during `create_welcome_setup_first_admin` |
| **Frontend `@orcia/web`** | `apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx` | Modified | Filter cockpit runs on `effectiveWorkspaceId` |
| **Tests** | `tests/unit/test_story_{17_3,20_1,20_2,20_4}_*.py`, `tests/security/test_story_{20_1,20_2}_*.py`, `tests/integration/api/test_story_20_2_ontology_promotions_postgres18.py`, `apps/web/src/__tests__/*`, `packages/ui/src/__tests__/userSettingsLabelsFixture.ts`, `apps/web/e2e/support/embeddingModel.ts`, `apps/web/e2e/{02,03,06,10,shell}*.spec.ts` | Modified / Created | Non-regression coverage, security coverage of all 10 findings & Epic 19/20 Playwright E2E alignment |

### 3.2 Metrics & Verification Gates (`AD-17`)

- **File Sizes (`wc -l`)**: `SettingsOrganizationUnitsBlock.tsx` (`214`), `useOrgUnitsBlockActions.ts` (`327`), `OntologyAndKbExplorerPanel.tsx` (`309`), `OntologyTripartiteAndStaleSection.tsx` (`138`), `permissions.py` (`346`), `sql_ontology_repository.py` (`343`), `_ontology_promotions_handlers.py` (`349`), `WorkspaceGlossaryAndOntologyTab.tsx` (`342`), `_bootstrap_evaluator_sync.py` (`126`).
- **Local PostgreSQL Migrations**:
  - `.venv/bin/alembic -c infra/migrations/alembic.ini upgrade head`: `exit 0` (`20261117_1601 -> 20261117_2001 -> 20261117_2002 -> 20261117_2003`).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff format --check .`: `1112 files already formatted` (`exit 0`).
  - `.venv/bin/ruff check .`: `All checks passed!` (`exit 0`).
  - `.venv/bin/mypy --strict packages/orcia-core/src apps/api/src apps/worker/src`: `Success: no issues found in 478 source files` (`exit 0`).
  - `.venv/bin/lint-imports`: `Contracts: 5 kept, 0 broken` (`exit 0`).
  - `.venv/bin/python scripts/export_openapi.py --check`: `exit 0` (`0-diff`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: `ok: true, total_findings: 0` (`exit 0`).
- **Full Pytest Suite & Coverage (`AD-17` Layers 1–5 + Security)**:
  - `.venv/bin/pytest --cov=packages/orcia-core --cov-report=term-missing --cov-fail-under=90 tests/unit tests/security tests/conformance tests/evals tests/integration`: **`816 passed` (`exit 0`, 0 failed, 0 skipped), overall `packages/orcia-core` coverage = `91.48%`** (`impact_and_promotion.py` `100%`, `sql_user_profile_stats.py` `97%`, `_sql_user_profile_orgs.py` `100%`, `sql_org_ontology_lead_sync.py` `100%`, `sql_ontology_repository.py` `98%`, `sql_ontology_queries.py` `100%`, `ontology/permissions.py` `96%`, `permissions/evaluator.py` `96%`, `user_profile_service.py` `100%`).
- **PostgreSQL 18 Integration Tests (`testcontainers` targeted Epic 20 / 17)**:
  - `.venv/bin/pytest -q tests/integration/api/test_story_20_*.py tests/integration/api/test_story_17_{2,3}_*.py`: **`7 passed` (`exit 0`)**.
- **TypeScript Suite (`pnpm turbo run lint typecheck test --force --concurrency=2`)**:
  - `Tasks: 9 successful, 9 total` (`@orcia/api-client`: `2 files / 13 tests passed`; `@orcia/ui`: `26 files / 110 tests passed`; `@orcia/web`: `38 files / 153 tests passed`).
- **GitNexus**:
  - `npx gitnexus analyze`: `34,313 nodes | 64,419 edges | 572 clusters | 1490 flows`.
  - `gitnexus_detect_changes` (full epic 20 vs base): `changed_count: 746, affected_count: 250, changed_files: 141, risk_level: critical`.

### 3.3 Full Pyramid Validation & Test Procedure (`AD-17` — Layer 5 E2E)

- **Layer 5 — Bi-Server Playwright Browser E2E Tests (`pnpm e2e`, isolated `apps/web/e2e/` stack with FastAPI + Vite + PostgreSQL 18 + Redis + SeaweedFS)**:
  - Executed command: `pnpm e2e` (`playwright test --config=apps/web/e2e/playwright.config.ts`).
  - Final result: **`44 passed, 18 skipped, 0 failed` (`62` cases across `desktop-cockpit` and `mobile-companion`, duration `5.3m`, `exit 0`)** — the `18` `skipped` cases correspond to the `mobile-companion` project on specs explicitly restricted to `desktop-cockpit` via `test.skip(isMobileViewport, ...)` already in place before Epic 20.
  - Adjustments made to align E2E with Epic 19.6 / Epic 20 without relaxing any assertions:
    - `apps/web/e2e/support/embeddingModel.ts` + `02-assistant-streaming-and-folders.spec.ts` & `10-command-palette-search.spec.ts`: configured an active `GLOBAL` embedding model before querying `/assistant` and `/api/v1/search`, paired with backend `DeterministicCassetteEmbedding` under `ORCIA_USE_CASSETTE_LLM=true`.
    - `03-human-led-anchor-and-arbitration.spec.ts` & `06-gates-review-and-anti-rubber-stamping.spec.ts`: created a real BU + Workspace via `createOrgAndWorkspaceViaUi` (instead of using seed `0201` in observer mode) + `platformSetupStore` $\rightarrow$ `auth_svc.evaluator` synchronization and filtering of cockpit runs on `effectiveWorkspaceId`.
    - `shell.spec.ts` (`mobile-companion`): accounted for collapsed mobile sidebar icons (`aria-label` when `viewportWidth < 768`).
