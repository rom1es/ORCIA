# Tech Lead Report — Story 24.1: PostgreSQL 18 Persistence of Jira Staged Actions, MCP Proposals & VSM v2 Workflow

- **Story:** `24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2` (Epic 24 — Wave 0 `P0/P1`)
- **Date:** 2026-11-20
- **Status:** Done (`done`)
- **Master Plan:** [`sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md)
- **Remediated References:** `REM24-01`, `REM24-02` | E2E Failures `06 #15`, `19#2 #47`, `20#1 #48` | Finding `UX23-01` (`P0`) | Diagnostics `ARCH24-01`, `ARCH24-02`, `ARCH24-12`
- **Capability(ies) (`capabilities.yaml`):** `CAP-020`, `CAP-021`, `CAP-024`, `CAP-030`, `CAP-031`, `CAP-032`, `CAP-033`, `CAP-140` (`8` Desktop `failed_e2e` capabilities)
- **Classification:** `feature` (PG18 persistence & Composition Root wiring)

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context & Acceptance Criteria
The `Story 23.7` campaign revealed that three critical Desktop flows fail (`06 #15`, `19#2 #47`, `20#1 #48`) because business data is kept in Python memory (instance dictionaries or lazy router singletons):
1. **Jira Staged Actions (`06 #15` / `ARCH24-01`):** `MultiProjectJiraStagedActionService` manages actions in volatile memory, and `jira_and_mcp.py` resolves the service via lazy helpers (`_get_jira_service` / `_get_mcp_service`) outside the Composition Root. A restart or multi-worker request loses state and breaks the `Outbox` / `audit_ledger` link.
2. **MCP Proposals & Governance (`19#2 #47` / `ARCH24-01`):** `GovernedMcpServerService` keeps `_draft_proposals` in RAM; cold reload from PostgreSQL 18 after `F5` is not guaranteed.
3. **11-Step VSM v2 Studio (`20#1 #48` / `ARCH24-02`):** the PG18 table `vsm_definitions_v2` (`id, vsm_id, slug, pack_id, title, spec_jsonb, updated_at`) and `SqlWorkflowDefinitionsV2Store` already exist, but the Composition Root enables a non-strict mode (`strict_sql=False`) and `_workflows_helpers.py` hosts `get_vsm_store()` / `get_runs_store()`. As a result, the canonical 11-step workflow and pack definitions are not served from PG18 (`UX23-01`).

**Acceptance Criteria:** zero mutable business dictionaries in RAM across these 3 flows, Alembic `Expand` migration for `jira_staged_actions` and MCP state, registration of new mutable tables in `_first_boot_reset_guards.py`, strict injection via `apps/api/src/orcia_api/dependencies/`, idempotent seeding of VSM v2 definitions, and `reloadColdFromPg` test validating `06 #15`, `19#2 #47`, and `20#1 #48`.

### 1.2 GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
- `MultiProjectJiraStagedActionService` (`packages/orcia-connectors/src/orcia_connectors/jira_actions.py:180-459`): `impactedCount: 261`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 242`, `d=2: 19`, `processes_affected: 32`, `modules_affected: 20`).
- `GovernedMcpServerService` (`packages/orcia-core/src/orcia_core/orchestration/mcp_server.py:87-296`): `impactedCount: 261`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 242`, `d=2: 19`, `processes_affected: 32`, `modules_affected: 20`).
- `SqlWorkflowDefinitionsV2Store` (`packages/orcia-core/src/orcia_core/workflows/_internal/sql_workflows_v2.py:23-134`): `impactedCount: 261`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 242`, `d=2: 19`, `processes_affected: 32`, `modules_affected: 20`).
- API Impact (`gitnexus api_impact`):
  - `apps/api/src/orcia_api/routers/jira_and_mcp.py` (`283` L, `7` HTTP routes).
  - `apps/api/src/orcia_api/routers/workflows.py` (`307` L, `9` HTTP routes) + `apps/api/src/orcia_api/routers/_workflows_helpers.py` (`135` L).
  - `apps/api/src/orcia_api/dependencies/reflexive_execution.py` (`149` L) & `apps/api/src/orcia_api/routers/e2e_test_hooks.py` (`116` L — verify absence of residual test shortcuts).

### 1.3 Refactoring Opportunities & Size Control (`< 350` L)
- **Mandatory split of `jira_actions.py` (`459` L > `400` L threshold):** extract the SQL repository `SqlJiraStagedActionsRepository` into a dedicated module under `packages/orcia-connectors/src/orcia_connectors/_internal/sql_jira_staged_actions.py` (`< 250` L) and isolate business models/ports to bring `jira_actions.py` under `< 300` L.
- **Mandatory split of `GatesAdaptiveHumanReviewSection.tsx` (`378` L > `350` L):** extract the Jira staged actions panel and HITL drawer into dedicated subcomponents under `apps/web/src/features/gates/` (`< 250` L each).
- **Outbox & UUIDv7 factorization:** reuse the `domain_events_outbox` contract (`orcia_kernel.events`) and `uuid_utils.uuid7()` for every mutation in `jira_staged_actions` and `GovernedMcpServerService`, without reinventing a local event bus.

---

## 2. Implementation Plan

### 2.1 Data Layer & Alembic / PostgreSQL 18 Migrations
1. Check the current Alembic `head` in `infra/migrations/versions/` (post-`20261117_*`) and create an immutable `Expand` revision in raw SQL (`op.execute(sa.text(...))`, zero ORM imports) adding:
   - Table `jira_staged_actions` (`id UUID PRIMARY KEY`, `run_id`, `workspace_id`, `project_key`, `issue_key`, `action_type`, `status`, `payload_jsonb`, `staged_by`, `approved_by`, `created_at`, `updated_at`, indexes on `workspace_id` / `run_id` / `status`).
   - PG18 persistence for MCP proposals (`mcp_governed_proposals` or extension of existing governed table per current schema inspection) to eliminate `_draft_proposals` in RAM.
2. Verify existing revision `20261108_0910_declarative_packs_and_workflows_v2.py` (`vsm_definitions_v2`: `id, vsm_id, slug, pack_id, title, spec_jsonb, updated_at`) and add indexes/constraints if needed.
3. Add every new mutable table to `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `infra/scripts/maintenance/_first_boot_reset_guards.py` so `pnpm db:reset` remains strictly consistent at Day 0.

### 2.2 Hexagonal Core (`orcia-kernel` / `orcia-core` / `orcia-connectors`) & Workers
1. Replace the in-memory storage of `MultiProjectJiraStagedActionService` with an injected port + transactional `SqlJiraStagedActionsRepository` writing to `jira_staged_actions` and emitting Outbox events (`StepCompleted` / `HumanArbitrationRequested`) into `domain_events_outbox`.
2. Replace `_draft_proposals` in `GovernedMcpServerService` (`mcp_server.py:87-296`) with an async PG18 adapter (zero `InMemory*` fallback in production; `InMemory*` reserved for `tests/unit/fakes/`).
3. Restore `SqlWorkflowDefinitionsV2Store` (`sql_workflows_v2.py:23-134`) with `strict_sql=True` outside DB-less unit tests, and provide an idempotent seeder (`INSERT ... ON CONFLICT DO UPDATE`) for the canonical 11-step VSM workflow and pack VSMs.
4. Maintain `lint-imports` (`0` violations): no `fastapi`/`sqlalchemy` dependencies in domain/ports layers.

### 2.3 FastAPI Backend (`apps/api`) & OpenAPI Contract (`packages/api-client`)
1. Remove lazy helpers `_get_jira_service` and `_get_mcp_service` from `apps/api/src/orcia_api/routers/jira_and_mcp.py`; wire services in the Composition Root (`app.state` + `apps/api/src/orcia_api/dependencies/` via `Depends(...)`).
2. Move `get_vsm_store()` and `get_runs_store()` from `apps/api/src/orcia_api/routers/_workflows_helpers.py` to `apps/api/src/orcia_api/dependencies/`; check `reflexive_execution.py` and `workflows.py` (`9` routes) to guarantee strict PG18 injection.
3. Verify Pydantic v2 schemas (`apps/api/src/orcia_api/schemas/`) and regenerate `packages/api-client/src/generated/` (`0-diff` gate) if any payload fields change.

### 2.4 Vite + TanStack Router SPA & Design System (`@orcia/ui` / `apps/web`)
1. Guarantee in `apps/web/src/features/gates/` (`GatesAdaptiveHumanReviewSection.tsx` split `< 300` L) and the VSM studio (`20-process-studio`) `GET` rehydration after creation/approval/transition, with loading states and RFC 9457 alert display (`[role="alert"]`) on errors `>= 400`.
2. Verify that the 11-step VSM workflow and MCP proposals survive `F5` reload (`UX23-01`, zero phantom state) and comply with `fr`/`en` i18n.

### 2.5 Verification Strategy & 5 Test Layers (`AD-17`)
- **Layer 1 (Unit >= 90%):** domain tests for `MultiProjectJiraStagedActionService`, `GovernedMcpServerService`, `VSM v2` (`pytest --cov-fail-under=90` + `lint-imports`).
- **Layer 2 (Real PG18 `testcontainers` Integration):** HTTP $\rightarrow$ PG18 tests on real Composition Root `create_app()` (without `dependency_overrides` or manual `app.state`) with `SELECT` verification on `jira_staged_actions`, MCP table, and `vsm_definitions_v2`, plus cold read after cache eviction.
- **Layer 3 (React Components):** zero dead-button / zero silent-catch audit and `GatesAdaptiveHumanReviewSection` split with real `RouterProvider`.
- **Layer 4 (Targeted Playwright E2E):** no-retry execution of `06-gates-and-human-review.spec.ts` (`#15`), `19-orchestration-blackboard-and-mcp.spec.ts` (`#47`), and `20-process-studio-and-triggers.spec.ts` (`20#1 #48`), with `F5` reload and `pnpm db:reset` verification.
- **Layer 5 (Static & Security):** `ruff`, `mypy --strict`, `pnpm turbo run lint typecheck test`, `alembic upgrade/downgrade`, `pnpm site:check`.

---

## 3. Summary of Changes & Results

> **Status:** Done (`done`) — `AD-17` 5-layer validation passed across Story 24.1 scope (`06 #15`, `19#2 #47`, `20#1 #48` `PASS` without retry on real PostgreSQL 18 + Redis 7.4), GitNexus re-indexing (`npx gitnexus analyze` + `detect_changes`), and `pnpm site:sync` completed. *(Note: scenario `20#2` related to the `tid[:8]` UUIDv7 collision in `_triggers_lifecycle_ops.py:46-47` falls explicitly within the scope of `Story 24.2`.)*

### 3.1 Created & Modified Files
| File / Component | Action Performed | Status |
|---|---|---|
| `infra/migrations/versions/20261120_2401_story_24_1_jira_staged_actions_and_mcp_proposals_pg18.py` | Created PG18 `Expand` Alembic revision (`jira_staged_actions`, `mcp_governed_proposals`, index `ix_vsm_definitions_v2_pack_id`) | `Done` |
| `infra/scripts/maintenance/_first_boot_reset_guards.py`, `09_reset_db_first_boot.py`, `infra/scripts/e2e/reset_day0.py` | Added `jira_staged_actions` and `mcp_governed_proposals` to `ORDERED_MUTABLE_TABLES_TO_CLEAR` + `vsm_definitions_v2` re-seeding | `Done` |
| `packages/orcia-connectors/src/orcia_connectors/{jira_actions.py,_jira_models.py,_jira_validation.py,_jira_sync_mixin.py,_internal/sql_jira_staged_actions.py,_internal/_sql_jira_mappers.py}` | Transactional PG18 persistence (`jira_staged_actions` + `domain_events_outbox`) & split `< 220` L (`jira_actions.py` `202` L) | `Done` |
| `packages/orcia-core/src/orcia_core/orchestration/{mcp_server.py,_mcp_tools_helpers.py,_internal/sql_mcp_proposals.py}` | Removed RAM `_draft_proposals`, added `McpProposalRepositoryPort` & `SqlMcpProposalsRepository` (`mcp_governed_proposals`) | `Done` |
| `packages/orcia-core/src/orcia_core/workflows/{__init__.py,_internal/sql_vsm_v2.py,_internal/sql_workflows_v2.py}` | `SqlVsmDefinitionsV2Store` + `upsert_vsm_definitions_v2_sql` & `strict_sql=True` guard | `Done` |
| `apps/api/src/orcia_api/dependencies/{__init__.py,core_and_lifespan.py,jira_and_mcp.py,reflexive_execution.py}` | `Depends` providers (`get_jira_staged_action_service`, `get_mcp_server_service`, `get_vsm_v2_sql_store`, `get_workflow_v2_runs_store`), `vsm_definitions_v2` lifespan seed | `Done` |
| `apps/api/src/orcia_api/routers/{jira_and_mcp.py,workflows.py,_workflows_helpers.py,packs.py,e2e_test_hooks.py}` | Removed lazy singletons (`_get_jira_service`, `_get_mcp_service`, `get_vsm_store`, `get_runs_store`), aligned E2E eviction | `Done` |
| `apps/api/src/orcia_api/{main.py,routers/_auth_pg_helpers.py,routers/_auth_token_issuer.py}` | JWT rehydration retry in `bearer_auth_rehydration_middleware` during concurrent `auth_service` eviction | `Done` |
| `packages/api-client/{openapi.json,src/domains/workflowsV2.ts,src/index.ts}` | Typed client `listValueStreamMaps()` & `getValueStreamMap(vsmId)` (`0-diff` OpenAPI) | `Done` |
| `apps/web/src/features/gates/{GatesAdaptiveHumanReviewSection.tsx,GatesAdaptiveReviewHeaderCard.tsx,useGatesAdaptiveHumanReview.ts}` | Split `< 250` L (`GatesAdaptiveHumanReviewSection.tsx` `119` L), `GET` rehydration & `[role="alert"]` | `Done` |
| `apps/web/src/features/processes/{ProcessesHubPage.tsx,ProcessesValueStreamOverviewCard.tsx,vsm/ValueStreamMapView.tsx,vsm/mapApiVsmToUiSpec.ts,execution/useInteractiveProcessRunController.ts,execution/InteractiveRunDrawer.tsx,execution/InteractiveRunDeliverableAndHitlPanels.tsx,execution/interactiveRunFormatters.ts}` | `GET /api/v1/vsm/{id}` hydration, `vsm-error-banner` `[role="alert"]`, `isStartingRun` guard until `POST .../runs` + `sendWorkflowV2HitlSignal` resolves | `Done` |
| `tests/unit/test_story_24_1_jira_mcp_vsm_persistence.py`, `tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py`, `apps/web/src/__tests__/story-24-1-gates-jira-and-vsm-v2-hydration.test.tsx`, `apps/web/src/__tests__/epics-14-15-process-studio-v2-and-declarative-packs.test.tsx`, `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | `AD-17` 5-layer suite (Layers 1a, 1b, 2 PG18+Redis + `hitl-signal` handler) | `Done` |

### 3.2 `AD-17` (5 Layers) & GitNexus Verification Summary
- **Layer 1a (Python Unit & Audits):**
  - `tests/unit/test_story_24_1_jira_mcp_vsm_persistence.py`: **`6 passed`** (`strict_sql=True` fail-closed, Jira transitions + Outbox, MCP `blackboard.propose_draft`/`blackboard.read`, `SqlVsmDefinitionsV2Store`, JWT rehydration retry, mappers & DI).
  - `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py`: **`4 passed`** (including `test_alembic_0019_expand_backfill_and_0020_contract_on_postgres`).
  - `tests/unit/test_zero_orphan_sql_adapters_audit.py`, `test_codebase_architectural_anti_patterns_audit.py`, `test_first_boot_reset_guards.py`, `test_epic23_to_epic24_traceability.py`: **`PASS`**.
- **Layer 1b (React Vitest Components without `isJsdom`):**
  - `pnpm turbo run lint typecheck test`: **`9 successful, 9 total`** (`@orcia/web`: **`56` files / `222` tests passed**, including `story-24-1-gates-jira-and-vsm-v2-hydration.test.tsx` (`4/4`) and `epics-14-15-process-studio-v2-and-declarative-packs.test.tsx` (`3/3`) with real `RouterProvider`).
- **Layer 2 (`testcontainers` PG18 + Redis 7.4 Integration on `create_app()`):**
  - `tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py`: **`2 passed`** (Alembic round-trip `20261120_2401` → `20261117_2003` → `head`, real HTTP flows Jira Staged + `domain_events_outbox` / MCP `mcp_governed_proposals` / VSM `vsm_definitions_v2`, `evict-memory-caches` eviction, cold read on 2nd `create_app()` instance, and `09_reset_db_first_boot.py` execution).
  - Story 24.1 targeted combined coverage (`unit` `21 passed` + `integration PG18` `3 passed`, `coverage combine`): **`90%`** (`736` stmts, `218` branches — `jira_and_mcp.py` DI `100%`, `jira_actions.py` `100%`, `_mcp_tools_helpers.py` `100%`, `_sql_jira_mappers.py` `96%`, `sql_mcp_proposals.py` `94%`, `mcp_server.py` `93%`, `sql_workflows_v2.py` `93%`, router `jira_and_mcp.py` `93%`).
- **Layer 3 (Static, Contracts & Governance):**
  - `.venv/bin/ruff check .` (`All checks passed!`), `.venv/bin/ruff format --check .`, `.venv/bin/lint-imports` (`Contracts: 5 kept, 0 broken.`), `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core packages/orcia-connectors apps/api apps/worker` (`Success: no issues found`), `.venv/bin/python scripts/export_openapi.py --check` (`0-diff`), `.venv/bin/python scripts/check_implementation_docs.py`, `lint_spine.py`, `pnpm site:sync && pnpm site:check`.
- **Layer 5 (Real Playwright E2E `--project=desktop-cockpit --retries=0`):**
  - `e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` (`06 #15`), `e2e/19-orchestration-whatif-replay-and-gates.spec.ts` (`19#1` & `19#2 #47`), and `e2e/20-process-studio-v2-finops-and-log-sink.spec.ts` (`20#1 #48`, verifying `vsm_definitions_v2 >= 1` and `reflexive_execution_sessions >= 1`): **`4 passed (2.0m)`**.
- **GitNexus:** `npx gitnexus analyze` (`1351` files indexed) & `gitnexus_detect_changes` (`repo: "/home/romain/Documents/Projects/ORCIA"`, `scope: "all"`) → `changed_count: 14`, `changed_files: 37`, `affected_count: 1476`, `risk_level: "critical"`.
