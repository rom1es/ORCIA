# Story 25.3 — Day 0 Cockpit Sobriety, RAM Demo Run Purge (`marc.lead@orcia.io`) & Removal of Empty Waiting Blocks

- **Date:** 2026-11-20
- **Story / Sprint Key:** `25-3-sobriete-cockpit-jour0-purge-run-demo-ram-et-retrait-blocs-attente` (`Epic 25`)
- **Capability(ies):** `CAP-005`, `CAP-023`, `CAP-060`, `CAP-100` — classification: `feature` / `ux` / `hygiene`
- **Author / Context:** Architect (`Winston`), UX Designer (`Sally`) & Tech Lead — Definitive purge of the in-memory demo run (`marc.lead@orcia.io` / `claims-engineering-delivery`), strict synchronization of `_runs_by_id` with PostgreSQL 18, removal of `DEFAULT_ARBITRATION_OPTIONS` and `DEFAULT_FALLBACK_WORKSPACE_ID` in Cockpit, strictly conditional rendering of Human-Led cards (`HumanLedAnchorCard` / `ArbitrationTieBreakCard`) solely for actions genuinely pending in PG18, and removal of the `Aucune décision en attente` banner and `Accès rapide à Mon Assistant` block (`AD-17`, `DESIGN.md`, `EXPERIENCE.md`).
- **Associated Commits:** *(implementation in progress)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Current Behavior:**
  1. `build_default_orchestration_setup_service()` in `packages/orcia-core/src/orcia_core/orchestration/seeds.py` instantiates a fictitious `WorkflowRunEntity` in RAM attributed to `marc.lead@orcia.io` on `orcia://workflows/claims-engineering-delivery` and `0192c4e0-0000-7000-8000-000000000201` (called at startup in `core_and_lifespan.py` and upon 1st admin creation in `bootstrap_accostage.py`).
  2. `hydrate_orchestration_runs_from_sql()` in `apps/api/src/orcia_api/routers/_orchestration_sql_hydration.py` appends PostgreSQL 18 rows into `svc._runs_by_id` without purging stale RAM entries after `pnpm db:reset` or SQL deletion.
  3. On the Frontend (`apps/web/src/features/cockpit/`), `cockpitGovernanceHelpers.ts`, `useCockpitGovernanceController.ts`, and `CockpitHumanLedGovernanceSection.tsx` embed hardcoded fictitious constants `DEFAULT_ARBITRATION_OPTIONS` (`"Option A — Taux Spot 15 min"`, `"Option B — Taux Bloqué 48h"`) and `DEFAULT_FALLBACK_WORKSPACE_ID`, systematically mount `<HumanLedAnchorCard>` and `<ArbitrationTieBreakCard>` as soon as any run is detected (even with no human action required or real arbitration in DB), and keep a dummy escalation button backed by `DEFAULT_ARBITRATION_OPTIONS`.
  4. On `@orcia/ui` (`CockpitOrientationCards.tsx` / `StreamlinedCockpitView.tsx`), the 0-decision state still displays the `Aucune décision en attente` banner (`zeroDecisionsBanner`) and the `Accès rapide à Mon Assistant` quick-prompt box (`quickAssistantBox`).
- **Expected Behavior:**
  1. Zero demo `WorkflowRunEntity` injected into RAM at startup or 1st admin bootstrap (`0` runs by default).
  2. Authoritative synchronization of `svc._runs_by_id` against PostgreSQL 18 `workflow_runs` in `hydrate_orchestration_runs_from_sql` (immediate removal of any run absent from PG18).
  3. Explicit exposure of pending arbitrations (`pending_arbitrations`) and anchor signatures (`human_anchors`) persisted in PG18 on `GET /api/v1/orchestration/runs/{run_id}/blackboard` to eliminate all static UI fallbacks.
  4. Complete removal of `DEFAULT_ARBITRATION_OPTIONS`, `DEFAULT_FALLBACK_WORKSPACE_ID`, and `DEFAULT_WORKFLOW_URI` in `apps/web/src/features/cockpit/`. Mount `CockpitHumanLedGovernanceSection` only when an active real run in PG18 within the current scope actually requires an unsigned human anchor (`human_authored_required`) or a real `WAITING_FOR_HUMAN_ARBITRATION` / `PENDING` arbitration (with its real options), and automatically hide upon DB resolution.
  5. Permanent removal of the `Aucune décision en attente` / `"No pending decisions"` banner and `Accès rapide à Mon Assistant` / `"Quick access to My Assistant"` box in `CockpitOrientationCards.tsx` / `StreamlinedCockpitView.tsx`, keeping only the 3 clean shortcut tiles (`Mon Assistant`, `Mes Processus`, `Mes Espaces`) and `<= 3` blocks on screen.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_context` & `gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA` + exhaustive `git grep` verification):**
  - GitNexus index refreshed via `npx gitnexus analyze` (`42,315` nodes, `231,692` edges, `717` clusters, `1,483` flows).
  - `build_default_orchestration_setup_service` (`packages/orcia-core/src/orcia_core/orchestration/seeds.py`): called by `apps/api/src/orcia_api/dependencies/core_and_lifespan.py:250`, `apps/api/src/orcia_api/routers/bootstrap_accostage.py:248`, `apps/worker/src/orcia_worker/dbos_workflow_runner.py:57`, and in unit/eval suites (`test_durable_orchestration_and_blackboard.py`, `test_story_3_2b_persistence_dbos_otel.py`, `test_workflow_as_code_and_run_lock.py`, `test_orchestration_governance_gates_and_kill_switch_guard.py`, `test_story_3_3_assistant_agent_5_nodes_and_context_ports.py`, `test_assistant_and_ontology_evals.py`).
  - `hydrate_orchestration_runs_from_sql` (`apps/api/src/orcia_api/routers/_orchestration_sql_hydration.py`): called by `apps/api/src/orcia_api/routers/orchestration.py:215` (`GET /api/v1/orchestration/state`) and re-exported by `orchestration_sql_wiring.py:322`.
  - `CockpitOrientationCards` (`packages/ui/src/primitives/CockpitOrientationCards.tsx`): called only by `StreamlinedCockpitView` (`packages/ui/src/primitives/StreamlinedCockpitView.tsx:112`). `StreamlinedCockpitView` is consumed by `CockpitFeaturePanel` (`apps/web/src/features/cockpit/index.tsx:235`).
  - `CockpitHumanLedGovernanceSection` (`apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx`): mounted exclusively by `CockpitFeaturePanel` (`apps/web/src/features/cockpit/index.tsx:276`).
  - Verified `packages/orcia-core/src/orcia_core/permissions/_default_service.py`: `marc.lead@orcia.io` is only injected under `if seed_reference_personas:`, which is `False` in real runtime and `ORCIA_ENV=e2e` via `should_seed_test_personas_in_memory()`.
  - Verified `"Contexte actif"` badge: already purged from production UI components during `Story 25.2` (confirmed by `git grep`).
- **Refactoring Opportunities & Nascent Technical Debt Remediation:**
  - `apps/api/src/orcia_api/routers/blackboard_and_engine.py` reaches `399` lines (`< 350` lines threshold): clean split by extracting arbitration / resume / quick-audit routes into `_blackboard_arbitration_routes.py` included on `router` to keep every file `< 250` lines while preserving `100%` of routes and OpenAPI contracts.
  - Centralized SQL reading of arbitrations/anchors in `_orchestration_sql_hydration.py` (`read_sql_run_governance_if_available`) rather than duplicating queries across routers.
  - `StreamlinedCockpitLabels` (`packages/ui/src/primitives/StreamlinedCockpitView.tsx`): made the 4 removed display fields optional (`zeroDecisionsBanner?`, `quickAssistantTitle?`, `quickAssistantPlaceholder?`, `quickAssistantCta?`) to clean up `shell_and_search_labels.ts` without breaking `tsc --noEmit` on `@orcia/ui` tests before QA updates them.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- No Alembic migration required: `workflow_runs`, `step_executions`, `human_anchor_signatures` (`0015`), `human_arbitration_requests` (`0015`), and `blackboard_snapshots` tables already exist in PostgreSQL 18.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/orchestration/seeds.py`:
  - Remove the fictitious instantiation of `lead_user` (`marc.lead@orcia.io`) and the `svc.instantiate_workflow_run(..., workflow_uri="orcia://workflows/claims-engineering-delivery", workspace_id="0192c4e0-0000-7000-8000-000000000201")` call in `build_default_orchestration_setup_service()`.
  - The service now starts with `0` runs by default (`svc.runs == ()`).

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/bootstrap_accostage.py`:
  - Verify `create_welcome_setup_first_admin()` (`L248`) resets `app.state.orchestration_service` via `build_default_orchestration_setup_service(...)` to `0` runs without any demo reinjection.
- `apps/api/src/orcia_api/routers/_orchestration_sql_hydration.py`:
  - In `hydrate_orchestration_runs_from_sql()`, when PG18 is connected (`resolve_optional_dbos_uow(request)` is not `None` and `list_workflow_runs_with_locks_sql(uow)` succeeds), synchronize `svc._runs_by_id` and `svc._idempotency_index` exactly with PG18 rows by purging any `run_id` absent from `sql_runs`.
  - Add `read_sql_run_governance_if_available(request, svc, run_id)` returning `(pending_arbitrations, human_anchors)` from PG18 (`list_human_arbitrations_sql` / `list_human_anchor_signatures_sql`) with fallback to the in-memory service only outside PG18.
- `apps/api/src/orcia_api/schemas/blackboard.py` & `apps/api/src/orcia_api/routers/blackboard_and_engine.py` (+ `_blackboard_arbitration_routes.py`):
  - Enrich `RunBlackboardStateResponse` with `pending_arbitrations: list[HumanArbitrationRequestSchemaItem]` and `human_anchors: list[HumanAnchorSignatureSchemaItem]` (default `[]`) and populate these fields in `GET /api/v1/orchestration/runs/{run_id}/blackboard`.
  - Extract arbitration, resume, and quick-audit routes into `_blackboard_arbitration_routes.py` to keep all files `< 350` lines.
- `packages/api-client/`:
  - Regenerate `openapi.json`, `src/generated/schema.ts`, and TS shards via `.venv/bin/python scripts/export_openapi.py` and verify `--check` (`0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/primitives/CockpitOrientationCards.tsx` & `packages/ui/src/primitives/StreamlinedCockpitView.tsx`:
  - Permanently remove the `cockpit-zero-decisions-banner` (`Aucune décision en attente` / `"No pending decisions"`) banner and `cockpit-quick-assistant-box` (`Accès rapide à Mon Assistant` / `"Quick access to My Assistant"`) block.
  - Keep only the 3 clean shortcut tiles (`Mon Assistant`, `Mes Processus`, `Mes Espaces`) respecting `disabledMenuKeys` and `onNavigateModule`.
- `apps/web/src/i18n/locales/shell_and_search_labels.ts`:
  - Remove the 4 strings `zeroDecisionsBanner`, `quickAssistantTitle`, `quickAssistantPlaceholder`, `quickAssistantCta` (FR and EN).
- `apps/web/src/features/cockpit/cockpitGovernanceHelpers.ts`:
  - Completely remove `DEFAULT_ARBITRATION_OPTIONS`, `DEFAULT_FALLBACK_WORKSPACE_ID`, `DEFAULT_WORKFLOW_URI`, and hardcoded titles in `formatOptionTitle`.
  - Add a pure state-analysis function `derivePendingGovernanceFromBlackboard(blackboard, workflow)` that determines:
    - whether there is an unsigned `human_authored_required: true` step (`pendingAnchorStepKey`, `pendingAnchorSectionKey`, `pendingAnchorTitle`),
    - whether there is a pending arbitration request (`status === "PENDING"` in `pending_arbitrations`, or a `WAITING_FOR_HUMAN_ARBITRATION` step carrying a real `options_matrix` with `>= 2` options),
    - returning `hasPendingAction = Boolean(pendingAnchor || pendingArbitration)`.
- `apps/web/src/features/cockpit/useCockpitGovernanceController.ts` & `CockpitHumanLedGovernanceSection.tsx` & `apps/web/src/features/cockpit/index.tsx`:
  - Remove `handleRequestArbitration` / `ensureServerRun` / dummy button `cockpit-request-arbitration-btn`.
  - In `CockpitFeaturePanel` (`index.tsx`), query `GET /api/v1/orchestration/state` (strictly filtered to active non-terminal runs in the current scope) then `GET /api/v1/orchestration/runs/{id}/blackboard` to determine whether a real pending human action exists (`pendingGovernanceRunId`).
  - Mount `<CockpitHumanLedGovernanceSection>` only when `pendingGovernanceRunId !== null`.
  - Inside `CockpitHumanLedGovernanceSection`, display `<HumanLedAnchorCard>` only if a required anchor is pending, display `<ArbitrationTieBreakCard>` (with real API options, zero fictitious fallback) only if a `PENDING` arbitration is awaiting resolution, and return `null` as soon as everything is resolved in PG18.
  - After signing an anchor (`signHumanAnchor`) or resolving an arbitration (`resolveHumanArbitration`), immediately rehydrate from PG18 and notify the parent (`onGovernanceStateChanged`) to hide the resolved card (or the entire section if nothing remains pending).

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Handled by independent QA subagent)
- **Layer 1a (Python Unit `tests/unit/`):**
  - `tests/unit/test_durable_orchestration_and_blackboard.py` (`L53, L104, L170, L200`) and `tests/unit/test_story_3_2b_persistence_dbos_otel.py` (`L335`) must explicitly instantiate a run in tests instead of assuming pre-populated `svc.runs[0]`.
- **Layer 1b (Frontend TS `Vitest`):**
  - `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` (`L207-L210`) and `packages/ui/src/__tests__/story-23-5-sobriety-and-login-brand.test.tsx` (`L217-L221`) to be adapted after removing `cockpit-zero-decisions-banner` and `cockpit-quick-assistant-box`.
  - `apps/web/src/__tests__/story-23-5-sobriety-and-citations-wiring.test.tsx` (`L120-L138`) to be adapted to the new conditional mounting criteria for pending human actions.
- **Layer 2 (Vertical Integration `HTTP ➔ PG18`) & Layer 3 (OpenAPI `0-diff` Contracts):**
  - Verification of `scripts/export_openapi.py --check` (`0-diff`) and integration tests for `hydrate_orchestration_runs_from_sql` / `get_run_blackboard_state`.
- **Layer 5 (Playwright E2E `apps/web/e2e/`):**
  - `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` (`L126`: removed `cockpit-request-arbitration-btn` and card disappearance after resolution) and `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` (`L49-L64`) to be aligned by the QA subagent.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files

| File | Role / Nature of Change |
| :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/seeds.py` | Purged RAM demo run (`marc.lead@orcia.io` / `claims-engineering-delivery`) in `build_default_orchestration_setup_service()` (`svc.runs == ()`). |
| `apps/api/src/orcia_api/routers/_orchestration_sql_hydration.py` | Authoritative synchronization of `svc._runs_by_id` and `_idempotency_index` against PostgreSQL 18 (purging runs absent from PG18) + `read_sql_run_governance_if_available()`. |
| `apps/api/src/orcia_api/schemas/blackboard.py` | Added `pending_arbitrations` and `human_anchors` to `RunBlackboardStateResponse`. |
| `apps/api/src/orcia_api/routers/blackboard_and_engine.py` | Populated `pending_arbitrations` & `human_anchors` on `GET /api/v1/orchestration/runs/{run_id}/blackboard` + `< 250`-line split via `_blackboard_arbitration_routes.py`. |
| `apps/api/src/orcia_api/routers/_blackboard_arbitration_routes.py` | Extracted sub-router for arbitration, resume, and quick-audit routes (`222` lines). |
| `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py` | Re-exported `read_sql_run_governance_if_available`. |
| `packages/api-client/openapi.json` & `src/generated/schema.ts` | Regenerated OpenAPI 3.1 SDK (`0-diff`). |
| `packages/ui/src/primitives/CockpitOrientationCards.tsx` | Permanently removed `cockpit-zero-decisions-banner` and `cockpit-quick-assistant-box`; retained the 3 clean tiles (`Mon Assistant`, `Mes Processus`, `Mes Espaces`). |
| `packages/ui/src/primitives/StreamlinedCockpitView.tsx` | Removed the 4 deprecated fields from `StreamlinedCockpitLabels` and `onOpenAssistant` from `StreamlinedCockpitViewProps`. |
| `apps/web/src/i18n/locales/shell_and_search_labels.ts` | Removed `zeroDecisionsBanner`, `quickAssistantTitle`, `quickAssistantPlaceholder`, `quickAssistantCta` strings (FR/EN). |
| `apps/web/src/features/cockpit/cockpitGovernanceHelpers.ts` | Removed `DEFAULT_ARBITRATION_OPTIONS`, `DEFAULT_FALLBACK_WORKSPACE_ID`, and `DEFAULT_WORKFLOW_URI`; added `derivePendingGovernanceFromBlackboard()`. |
| `apps/web/src/features/cockpit/useCockpitGovernanceController.ts` & `CockpitHumanLedGovernanceSection.tsx` & `index.tsx` | Strictly conditional mounting of Human-Led cards (`HumanLedAnchorCard` / `ArbitrationTieBreakCard`) on real pending PG18 actions, hiding upon resolution, and conditional attachment of `CockpitUpstreamChallengePanel` on runs with signed anchors or staleness alerts. |
| `tests/unit/test_durable_orchestration_and_blackboard.py`, `test_story_3_2b_persistence_dbos_otel.py`, `test_workflow_as_code_and_run_lock.py`, `test_story_25_3_cockpit_zero_demo_run.py` | Aligned on `0` runs at startup and Story 25.3 unit coverage (`svc.runs == ()`, RAM purge, `pending_arbitrations`/`human_anchors`). |
| `tests/integration/api/test_story_25_3_orchestration_zero_demo_postgres18.py` | Vertical integration `create_app()` PG18 + Redis (`testcontainers`, without `dependency_overrides`), `403 ERR_OBSERVER_MODE_READ_ONLY` security check, PG18 `SELECT`, and RAM purge after SQL deletion. |
| `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx`, `story-23-5-sobriety-and-login-brand.test.tsx` | Adapted `@orcia/ui` Vitest suite after removing waiting blocks. |
| `apps/web/src/__tests__/setup/mockBackendState.ts`, `orchestrationRunsMockHandlers.ts`, `orchestration-rewind-modal-and-gates-view.test.tsx`, `story-23-5-sobriety-and-citations-wiring.test.tsx`, `story-25-3-cockpit-empty-vs-real-pending.test.tsx`, `anti-jargon-and-secrets-ui-audit.test.ts` | Realigned OpenAPI Vitest harness and real `<RouterProvider>` Story 25.3 suite (`0` empty waiting blocks, selective mounting on real pending anchor/arbitration, disappearance after resolution). |
| `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts`, `19-orchestration-whatif-replay-and-gates.spec.ts`, `21-assistant-citations-v5-audit-help-showcase.spec.ts` | E2E validation of Day 0 sobriety, real PG18 anchor/arbitration and disappearance after `F5`, What-If challenge, and Zone 4. |
| `docs/product/capabilities.yaml`, `docs/implementation-artifacts/sprint-status.yaml` | Registered `_blackboard_arbitration_routes.py` under `CAP-023` and marked `25-3` as `done`. |

### 3.2 Metrics, Coverage & `AD-17` 5-Layer Validation

| Check | Scope | Exact Result |
| :--- | :--- | :--- |
| **Python Static Analysis** | `.venv/bin/ruff check .`, `ruff format --check .` (`1332` files), `mypy --strict` (`578` files), `lint-imports` (`621` files), `export_openapi.py --check`, `lint_spine.py` | **0 errors** (`5/5` `AD-19`/`AD-20` contracts KEPT, OpenAPI 3.1 `0-diff`, `0` spine findings) |
| **Layer 1a — Python Unit & Coverage** | `.venv/bin/pytest tests/unit tests/security tests/evals -ra` | **`1044 passed`** (0 failed); Story 25.3 targeted coverage (`seeds.py` `93%`, `blackboard_and_engine.py` `100%`, `schemas/blackboard.py` `100%`, `_orchestration_sql_hydration.py` `87%`, `_blackboard_arbitration_routes.py` `86%`): **`94.07%`** ($\ge 90\%$ PASS) |
| **Layer 2 & Security — Real PG18 (`testcontainers`)** | `tests/integration/api/test_story_25_3_orchestration_zero_demo_postgres18.py` on `create_app()` without `dependency_overrides` | **PASS** (`runs == []` Day 0, PG18 cold restart, `SELECT` `human_anchor_signatures` & `human_arbitration_requests`, post-`DELETE` RAM purge, `403 ERR_OBSERVER_MODE_READ_ONLY` rejection) |
| **Layer 1b — Frontend TS (`Turborepo` / `Vitest`)** | `pnpm turbo run lint typecheck test` (`@orcia/api-client`, `@orcia/ui`, `@orcia/web`) | **`9/9` green tasks** (`3/3` files `@orcia/api-client`, `34/34` files / `136/136` tests `@orcia/ui`, `64/64` files / `251/251` tests `@orcia/web`) |
| **Layer 5 — Playwright E2E (`desktop-cockpit`)** | `shell.spec.ts`, `00-stack-smoke.spec.ts`, `01-day0-boot-and-f5-persistence.spec.ts`, `03-human-led-anchor-and-arbitration.spec.ts`, `19-orchestration-whatif-replay-and-gates.spec.ts`, `21-assistant-citations-v5-audit-help-showcase.spec.ts` | **`15 passed, 0 failed`** (ephemeral PG18 + Redis stack `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-story-25-3`) |
| **GitNexus (post-index `detect_changes`)** | `npx gitnexus analyze` (`42,412` nodes, `239,031` edges) + `detect_changes(scope: "all")` | `13` modified symbols detected, `0` residual references to `DEFAULT_ARBITRATION_OPTIONS` / `Taux Spot 15 min` / `Taux Bloqué 48h` / `cockpit-zero-decisions-banner` / `cockpit-quick-assistant-box` / demo run `marc.lead@orcia.io` in `packages/` and `apps/` (excluding `tests/`). |
| **Product Catalog & Docs** | `sync_site_catalog.py --check` & `check_implementation_docs.py` | **0 errors** |
