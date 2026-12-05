---
title: 'ACTION_ITEM-33.2: Purge demo Reviews scaffolding and wire human reviews to real workflow runs'
type: feature
ticket: '6'
created: '2026-12-05'
status: built
baseline_revision: 'e060c76e5260bf7fd94c04a85f78a901527c568c' # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 0
context:
  - docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/agent-playbooks/layers/backend.md
  - docs/agent-playbooks/layers/frontend.md
  - docs/product/capabilities-index.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** CAP-032, AD-11, AD-14, AD-21, R-CORE-08, R-CORE-10

**Problem:** Visiting `/spaces/<workspaceId>/reviews` exposes a demo button (`gates-open-human-review-btn`) that persists synthetic `PAYBUILD-101` / `step-architecture-gate` / hardcoded `run_id` `0195f000-0000-7000-8000-000000000701` reviews in PG18, while `ensure_gate_parents()` silently fabricates fake `workflow_runs`/`step_executions` (leaking across spaces) and real orchestration/worker HITL pauses never trigger `AdaptiveHumanGateService`.

**Approach:** Purge all demo Reviews UI/i18n/seed scaffolding and hardcoded Jira `_SeededIssues` from runtime, enforce fail-closed PG18/API run-workspace integrity (`HTTP 404`/`HTTP 403`), wire real `WAITING_FOR_HUMAN_ANCHOR`/`WAITING_FOR_HUMAN_ARBITRATION` pauses in API orchestration and DBOS worker to `AdaptiveHumanGateService`, replace naive last-item UI selection with a `PENDING_HUMAN_REVIEW` queue keyed by `run_id`, and migrate canonical unit/security/Vitest/PG18/Playwright suites.

## Boundaries & Constraints

**Always:** Enforce `AD-11` (adaptive human gates, 4-block briefing, chunked approval, `<15s` guard), `AD-14` (space-centric `/spaces/<workspaceId>/reviews` scoping), `AD-19` (acyclic DAG: `orcia_core.orchestration` -> public `orcia_core.gates`, public module exports via `__init__.py`, zero `_internal` cross-domain imports), `AD-21` (strict cross-workspace isolation: `HTTP 403` on cross-workspace `run_id`, `HTTP 404` on unknown/non-UUID `run_id` or missing `step_execution_id`, zero silent parent creation), `R-CORE-08` (RFC 9457 `application/problem+json` with `trace_id`, `UUIDv7`, no blocking I/O), `R-CORE-10` (100% FR/EN typed i18n parity, Direction C tokens, zero jargon), and `AD-17` (`diff-cover >= 80%`, `lint_tests.py` = 0 including `[removed-assert]`, `SharedIntegrationTopology`).

**Never:** Never leave `gates-open-human-review-btn`, `gatesHumanReviewSeedPayloads.ts`, `PAYBUILD-101`/`PAYSEC-204` runtime seeds, or `ensure_gate_parents()` synthetic inserts (`orcia://system/workflows/gate-evaluation-parent`, `WAITING_FOR_HUMAN_GATE`) in production paths; never weaken assertions or pad tests (`*_cov.py`, mock-only); never hand-edit `packages/api-client/src/generated/`; never exceed `<= 12` files per worker lot; do not alter unrelated `CAP-033` Jira transition workflows or `OrciaDocumentationProcessCard.tsx`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|---------------|----------------------------|----------------|
| CAP-032 | Fresh space with 0 pending reviews | Navigate to `/spaces/:ws/reviews` with empty `evaluations` | `gates-empty-state-panel` renders; zero `gates-open-human-review-btn`; zero synthetic badges | No error expected |
| AD-11 | Real HITL step pause in API/worker | Step enters `WAITING_FOR_HUMAN_ANCHOR` or `WAITING_FOR_HUMAN_ARBITRATION` | Idempotent `PENDING_HUMAN_REVIEW` persisted in `gate_evaluations` from real `draft_artifact` (at most 1 active pending row per `(run_id, step_execution_id)`) | Skip cleanly if non-HITL status |
| AD-11 | Pending queue & Jira pairing | Workspace has Run A (`PENDING_HUMAN_REVIEW`) and Run B (`PASS`), plus staged Jira on Run A | UI selects Run A from `PENDING_HUMAN_REVIEW` queue keyed by `run_id`, hides `gates-empty-state-panel`, pairs Jira by `action.run_id === evaluation.run_id` | No cross-run Jira leak |
| AD-11 | Finalize last pending review + cold F5 | Approve chunks + finalize last pending review -> `PASS`, then reload | Pending queue is empty (`gates-empty-state-panel` visible); finalized `PASS`/`EXECUTED` status remains inspectable above it without leaking to other spaces | No error expected |
| AD-21 | Unknown or non-UUID `run_id` / missing `step_execution_id` | `POST /api/v1/gates/human/evaluate` with invalid/non-existent `run_id` or `step_execution_id` | Rejected before insert (both L1a & L2); zero synthetic rows in `workflow_runs`, `workflow_definitions`, or `step_executions` | `HTTP 404` RFC 9457 with `trace_id` |
| AD-21 | Cross-workspace `run_id` mismatch | `POST /api/v1/gates/{human,deterministic,agentic}/evaluate` with `run_id` owned by Workspace A and payload `workspace_id` = Workspace B | Rejected before sandbox/gate persistence; zero gate evaluation persisted | `HTTP 403 ScopeAccessDeniedError` RFC 9457 |
| AD-21 | Read-only observer on pending review | `READ_ONLY_OBSERVER` views `/spaces/:ws/reviews` with `PENDING_HUMAN_REVIEW` | Briefing & chunks render read-only/disabled; server rejects mutations | `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` |
| R-CORE-10 | Runtime Jira default & i18n parity | `MultiProjectJiraStagedActionService()` with default args; FR/EN gate dictionaries | `search_jql` returns `[]` (zero `PAYBUILD-101`/`PAYSEC-204`); FR/EN dicts pass 100% key parity with zero `seed*` keys | Validation error if blank query |

</frozen-after-approval>

## Code Map

- `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_parents.py` -- L18-282: replace runtime `ensure_gate_parents` (L65-195) with fail-closed `resolve_existing_gate_parents` (strict UUID parse on `run_id`/`step_execution_id`, `404`/`403`); keep `coerce_gate_uuid`, `resolve_gate_user_id`, `ensure_chunk_anchor_signature`.
- `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_human_queries.py` -- L111: switch `save_human_evaluation_sql` to `resolve_existing_gate_parents`.
- `packages/orcia-core/src/orcia_core/gates/_internal/sql_gate_repository.py` -- L49: switch `save_gate_evaluation` to `resolve_existing_gate_parents`.
- `packages/orcia-core/src/orcia_core/gates/deterministic.py` -- L331-336: guard failure-path `save_gate_evaluation` so `ResourceNotFoundError`/`ScopeAccessDeniedError` never masks `DeterministicGateFailedError`/`PatternDriftDetectedError`.
- `apps/api/src/orcia_api/routers/_route_security_guards.py` -- L143-159: add `require_existing: bool = False` to `enforce_run_workspace_consistency` (`404` missing run, `403` cross-workspace).
- `apps/api/src/orcia_api/routers/human_gates.py` -- L35-162: enforce `enforce_workspace_write_access` + `enforce_run_workspace_consistency(..., require_existing=True)` + `step_executions` existence check across PG18 & L1a blackboard.
- `apps/api/src/orcia_api/routers/gates.py` -- L57-76, L257-283: add `enforce_run_workspace_consistency(..., require_existing=False)` before sandbox/LLM execution.
- `packages/orcia-core/src/orcia_core/orchestration/human_gate_bridge.py` -- (new public module, <150 L) idempotent `trigger_human_gate_for_waiting_step_async` importing public `AdaptiveHumanGateService` from `orcia_core.gates`, deduplicating active `PENDING_HUMAN_REVIEW` per `(run_id, step_execution_id)`.
- `packages/orcia-core/src/orcia_core/orchestration/_lazy_exports.py` & `__init__.py` -- export `trigger_human_gate_for_waiting_step_async` via public `orcia_core.orchestration` facade.
- `packages/orcia-core/src/orcia_core/orchestration/_internal/_dbos_workflow_defs.py` -- L121-146, L232-239: invoke HITL bridge on `_prepare_human_anchor_wait_step` and `pause_for_arbitration_after_step`.
- `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py` -- L80-150: invoke HITL bridge in `sync_instantiated_run_to_sql` & `sync_step_execution_and_snapshot_to_sql` (independent of `uow is None` early-return, using `get_bootstrap_service(request).gate_service.human_service`).
- `apps/worker/src/orcia_worker/dbos_workflow_runner.py` -- L161-228: invoke HITL bridge backed by `SqlGateEvaluationRepository(uow.engine)` with explicit `trigger_status="WAITING_FOR_HUMAN_ARBITRATION"` on `pause_on_step_key`.
- `packages/orcia-connectors/src/orcia_connectors/jira_actions.py` & `_jira_sync_mixin.py` -- purge hardcoded `_SeededIssues` (`PAYBUILD-101`, `PAYSEC-204`), rename to `_seeded_issues` defaulting to `[]`.
- `apps/web/src/features/gates/*` & `apps/web/src/i18n/locales/feature_cockpit_gates_labels{,_fr,_en}.ts` -- delete `gatesHumanReviewSeedPayloads.ts`, remove `gates-open-human-review-btn` and `seed*` keys, add `PENDING_HUMAN_REVIEW` queue keyed by `run_id` + strict `run_id` Jira pairing, gate `gates-empty-state-panel` on `!hasPendingReviews` while keeping completed review inspectable on `F5`. Do NOT modify `OrciaDocumentationProcessCard.tsx`, `orciaDocProcessTemplates.ts`, or `packages/api-client/src/generated/`.

## Tasks & Acceptance

**Execution (4-Lot Sequential Plan, <= 12 files per worker invocation):**

### Lot 1a — PG18 Parent Integrity & API Security Guards (8 files)
- [x] `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_parents.py` -- Replace runtime `ensure_gate_parents()` synthetic creation with fail-closed `resolve_existing_gate_parents()` validating UUID syntax on `run_id`/`step_execution_id`, raising `ResourceNotFoundError` (`404`) when workspace/run/step is missing and `ScopeAccessDeniedError` (`403`) on cross-workspace mismatch.
- [x] `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_human_queries.py` -- Switch `save_human_evaluation_sql` to `resolve_existing_gate_parents`.
- [x] `packages/orcia-core/src/orcia_core/gates/_internal/sql_gate_repository.py` -- Switch `save_gate_evaluation` to `resolve_existing_gate_parents`.
- [x] `packages/orcia-core/src/orcia_core/gates/deterministic.py` -- Guard L331-336 failure persistence so `ResourceNotFoundError`/`ScopeAccessDeniedError` never masks `DeterministicGateFailedError`/`PatternDriftDetectedError`.
- [x] `apps/api/src/orcia_api/routers/_route_security_guards.py` -- Add `require_existing: bool = False` to `enforce_run_workspace_consistency` (`404` when missing, `403` on cross-workspace mismatch).
- [x] `apps/api/src/orcia_api/routers/human_gates.py` -- Enforce `enforce_workspace_write_access`, `enforce_run_workspace_consistency(..., require_existing=True)`, and `step_executions` existence check for `(run_id, step_execution_id)` across PG18 & L1a blackboard memory.
- [x] `apps/api/src/orcia_api/routers/gates.py` -- Enforce `enforce_run_workspace_consistency(..., require_existing=False)` in `evaluate_deterministic_gate_endpoint` and `evaluate_agentic_gate_endpoint`.
- [x] `tests/integration/test_story_22_1_workspaces_permissions_pg18.py` -- Instantiate a real workflow run + `step_execution_id` for `ws_uuid` before posting to `/api/v1/gates/deterministic/evaluate` in PG18 (replacing synthetic `0195f000-...-9001` / `9002`, preserving all assertions).

### Lot 1b — Real Orchestration/Worker HITL Bridge, Connectors & Backend Tests (12 files)
- [x] `packages/orcia-core/src/orcia_core/orchestration/human_gate_bridge.py` -- Create public module implementing idempotent `trigger_human_gate_for_waiting_step_async` importing public `AdaptiveHumanGateService` / `SqlGateEvaluationRepository` from `orcia_core.gates`, deduplicating active `PENDING_HUMAN_REVIEW` per `(run_id, step_execution_id)`.
- [x] `packages/orcia-core/src/orcia_core/orchestration/_lazy_exports.py` -- Export `trigger_human_gate_for_waiting_step_async` from `orcia_core.orchestration.human_gate_bridge`.
- [x] `packages/orcia-core/src/orcia_core/orchestration/__init__.py` -- Add `TYPE_CHECKING` export for `trigger_human_gate_for_waiting_step_async` (`AD-19` Rule 2).
- [x] `packages/orcia-core/src/orcia_core/orchestration/_internal/_dbos_workflow_defs.py` -- Wire `trigger_human_gate_for_waiting_step_async` on `_prepare_human_anchor_wait_step` (`WAITING_FOR_HUMAN_ANCHOR`) and `pause_for_arbitration_after_step` (`WAITING_FOR_HUMAN_ARBITRATION`).
- [x] `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py` -- Invoke `trigger_human_gate_for_waiting_step_async` in `sync_instantiated_run_to_sql` & `sync_step_execution_and_snapshot_to_sql` independently of `uow is None` early-return, using `get_bootstrap_service(request).gate_service.human_service`.
- [x] `apps/worker/src/orcia_worker/dbos_workflow_runner.py` -- In `execute_durable_sql_workflow` (`pause_on_step_key == sk`), invoke bridge with explicit `trigger_status="WAITING_FOR_HUMAN_ARBITRATION"` backed by `SqlGateEvaluationRepository(uow.engine)`.
- [x] `packages/orcia-connectors/src/orcia_connectors/jira_actions.py` -- Remove hardcoded `_SeededIssues` (`PAYBUILD-101`, `PAYSEC-204`); accept optional `seeded_issues: list[dict[str, Any]] | None = None` defaulting to `[]`.
- [x] `packages/orcia-connectors/src/orcia_connectors/_jira_sync_mixin.py` -- Rename `_SeededIssues` -> `_seeded_issues` cleanly across mixin.
- [x] `tests/unit/test_story_4_3_adaptive_human_gates.py` -- Instantiate real workflow run in API test, add `404`/`403` run-workspace checks and real HITL bridge trigger assertions (net assertions >= baseline).
- [x] `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py` -- Assert runtime default `search_jql` returns `[]` and inject test-local `seeded_issues` for JQL coverage (net assertions >= baseline).
- [x] `tests/security/test_orchestration_and_gates_security_guards.py` -- Replace L91 hardcoded `step_execution_id` with real step from `r_inst` and add `AD-21` cross-workspace `403` + unknown `run_id` `404` checks to canonical matrix.
- [x] `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py` -- Migrate Step 7b to `404` unknown `run_id` + `403` cross-workspace `run_id`, assert zero `orcia://system/workflows/gate-evaluation-parent` rows, verify real `WAITING_FOR_HUMAN_ARBITRATION` -> PG18 `gate_evaluations`, and match Phase 2 row by `human_eval_id`.

### Lot 2a — Frontend UI Purge, Pending Queue & Bilingual i18n (8 files)
- [x] `apps/web/src/features/gates/gatesHumanReviewSeedPayloads.ts` -- Delete module entirely.
- [x] `apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx` -- Remove `gates-open-human-review-btn`, `onOpenHumanReview`, and `canOpenReview`; render `gates-pending-review-queue` switcher when `pendingQueue.length > 0`.
- [x] `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts` -- Remove `handleOpenHumanReview` and seed import; build `PENDING_HUMAN_REVIEW` queue keyed by `run_id`, strict `run_id` Jira pairing, `selectedRunId`, and `hasPendingReviews` (retaining completed real-run inspection across `F5` when queue is empty).
- [x] `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` -- Wire queue props and `onPendingCountChange` callback.
- [x] `apps/web/src/features/gates/index.tsx` -- Gate `gates-empty-state-panel` strictly on `!hasPendingReviews` while keeping `GatesAdaptiveHumanReviewSection` mounted above it for cold `F5` auditability of finalized real-run reviews.
- [x] `apps/web/src/i18n/locales/feature_cockpit_gates_labels.ts` -- Remove `prepareReviewBtn`, `openReviewSuccess`, `openReviewErrorFallback`, and `seed*` fields; add bilingual queue selector label.
- [x] `apps/web/src/i18n/locales/feature_cockpit_gates_labels_fr.ts` -- Sync FR removal + queue label (100% parity).
- [x] `apps/web/src/i18n/locales/feature_cockpit_gates_labels_en.ts` -- Sync EN removal + queue label (100% parity).

### Lot 2b — L1b Vitest & L5 Playwright E2E Migrations (7 files)
- [x] `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` -- Migrate to pending-queue hydration, `run_id` Jira pairing, workspace-switch race guard on `handleInspectHypotheses`/`handleFinalizeGate`, and `gates-empty-state-panel` gating (net assertions >= baseline).
- [x] `apps/web/src/__tests__/use-gates-adaptive-human-review-hydration.test.tsx` -- Migrate `handleOpenHumanReview` / `canOpenReview` tests to `pendingQueue`, `selectedRunId`, `hasPendingReviews`, and strict `run_id` Jira pairing (net assertions >= baseline).
- [x] `apps/web/src/__tests__/orchestration-rewind-modal-and-gates-view.test.tsx` -- Migrate `/spaces/:ws/reviews` assertions (`gates-empty-state-panel` visible, `gates-open-human-review-btn` null) and hydrate real `PENDING_HUMAN_REVIEW` for HTTP 422 `[role="alert"]` via `inspect-hypotheses-btn` (net assertions >= baseline).
- [x] `apps/web/src/__tests__/shell-assistant-agents-and-processes.test.tsx` -- Replace `gates-open-human-review-btn` check with `gates-empty-state-panel` present and `gates-open-human-review-btn` null (net assertions >= baseline).
- [x] `apps/web/src/__tests__/story-33-2a-space-core-views-and-waivers.test.tsx` -- Hydrate `PENDING_HUMAN_REVIEW` for `READ_ONLY_OBSERVER` and assert `inspect-hypotheses-btn` / `finalize-human-gate-btn` disabled + `gates-open-human-review-btn` null (net assertions >= baseline).
- [x] `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` -- Instantiate real workflow run, retrieve real `step_execution_id` from blackboard, seed real-run `evaluate` (>1,000 words) + `jira/actions/stage` via API, verify zero `gates-open-human-review-btn` and hidden `gates-empty-state-panel`, complete Block 4 + chunks + `<15s` guard + `PASS` + `EXECUTED` + cold `F5` + personal workspace isolation.
- [x] `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` -- Replace hardcoded `runId`/`stepExecId` in Test 2 with real instantiated workflow run + real `step_execution_id` from blackboard, run deterministic + agentic + human gate evaluations + staged Jira on that real run, finalize to `PASS`, cold reload, and assert PG18 `gate_evaluations` (=3) & `chunk_approvals` (=2).

**Acceptance Criteria:**
- CAP-032: WHEN a user opens `/spaces/<workspaceId>/reviews` with zero `PENDING_HUMAN_REVIEW` evaluations, the system shall render `gates-empty-state-panel`, omit `gates-open-human-review-btn`, and perform zero demo evaluation mutations.
- AD-11: WHEN a real workflow step enters `WAITING_FOR_HUMAN_ANCHOR` or `WAITING_FOR_HUMAN_ARBITRATION` in API orchestration or the DBOS worker, the system shall idempotently persist one `PENDING_HUMAN_REVIEW` record in `gate_evaluations` from the step `draft_artifact`.
- AD-11: WHEN one or more `PENDING_HUMAN_REVIEW` evaluations exist in a workspace, the Reviews screen shall present the pending queue keyed by `run_id`, pair staged Jira actions strictly on `action.run_id === evaluation.run_id`, and hide `gates-empty-state-panel`.
- AD-21: WHEN `/api/v1/gates/human/evaluate` or `SqlGateEvaluationRepository` receives an unknown/non-UUID `run_id` or missing `step_execution_id`, the system shall return HTTP 404 RFC 9457 without fabricating `workflow_runs`, `workflow_definitions`, or `step_executions`.
- AD-21: WHEN `/api/v1/gates/{human,deterministic,agentic}/evaluate` receives a `run_id` belonging to a different `workspace_id`, the system shall return HTTP 403 RFC 9457 (`ScopeAccessDeniedError`) and persist zero gate evaluations.
- R-CORE-10: WHEN `MultiProjectJiraStagedActionService()` runs with default runtime configuration, `search_jql` shall return zero hardcoded `PAYBUILD-101` or `PAYSEC-204` issues, and FR/EN gate i18n dictionaries shall pass strict key parity with zero `seed*` keys.

## Implementation Notes

- **Lot 1a (8/8 files complete):** Replaced `ensure_gate_parents` with fail-closed `resolve_existing_gate_parents`, guarded `deterministic.py` failure persistence, enforced `AD-21` `404`/`403` + `step_executions` check in `human_gates.py` / `gates.py` / `_route_security_guards.py`, and migrated `tests/integration/test_story_22_1_workspaces_permissions_pg18.py` (passed against PG18 `SharedIntegrationTopology`). `lint-imports` passed (`5 kept, 0 broken`); `export_openapi.py --check` passed (`0-diff`).
- **Lot 1b (12/12 files complete):** Added public `orcia_core.orchestration.human_gate_bridge` exported via `__init__.py` & `_lazy_exports.py`, wired into `orchestration_sql_wiring.py` (L1a + L2), `_dbos_workflow_defs.py`, and `dbos_workflow_runner.py` (with `execution_identity_mode="passthrough"` fix for PG18 check constraint); purged `_SeededIssues` from `jira_actions.py` & `_jira_sync_mixin.py`; migrated `test_story_4_3_adaptive_human_gates.py`, `test_story_4_4_jira_staged_actions_and_mcp.py`, `test_orchestration_and_gates_security_guards.py`, and `test_orchestration_anchors_challenges_gates_postgres18.py`.
- **Lot 2a (8/8 files complete):** Deleted `gatesHumanReviewSeedPayloads.ts`, removed `gates-open-human-review-btn` and `seed*` FR/EN keys, implemented `PENDING_HUMAN_REVIEW` queue (`gates-pending-review-queue`) keyed by `run_id` with strict `run_id` Jira pairing, gated `gates-empty-state-panel` on `!hasPendingReviews`, and verified `i18n-dictionary-parity-and-jargon-audit.test.ts` + `story-24-1-gates-jira-and-vsm-v2-hydration.test.tsx` + `pnpm --filter @orcia/web run lint`.
- **Lot 2b (7/7 files complete):** Migrated 5 Vitest files + 2 desktop Playwright E2E specs (`06-*`, `19-*`) to real instantiated workflow runs; verified `tsc --noEmit`, `lint`, `lint_tests.py` (`0` violations), 8 Vitest suites (25 tests), `agent_check.py impact`, and `playwright test` (`3 passed (35.2s)`).

## Plan Change Log

## Review Triage Log

### Pass 1 (`thorough`: `edge-case-hunter`, `verification-gap`, `arch-orcia`)
- **Counts:** `0` high, `15` medium, `6` low, `3` false, `0` maybe-false (note: `high`/`medium` re-graded against verified code per `step-04-review.md`).

| Source | Finding | Verdict | Route | Evidence |
|--------|---------|---------|-------|----------|
| `arch-orcia` #1a, `edge-case` #8 | `gates.py` runs Tier-1/5-lens DAG with `require_existing=False` before PG18 `404` | `medium` | `patch` | `gates.py:70-79,276-284` calls `require_existing=False`; checking `require_existing=True` + `_enforce_step_execution_exists` when PG18 `sql_repo` is active prevents pre-persistence execution. |
| `arch-orcia` #1b | `deterministic.py:338` suppresses `ScopeAccessDeniedError` / `ResourceNotFoundError` when `raise_on_failure=True` | `medium` | `patch` | `deterministic.py:338` masks `404`/`403` into `422` if parent missing; only suppress `ResourceNotFoundError` when `self._repository` is absent or validate parent pre-execution. |
| `arch-orcia` #1c | `gates.py:67,273` uses `enforce_observer_headers_guard` instead of `enforce_workspace_write_access` | `medium` | `patch` | `evaluator.py:167-201` does not block `READ_ONLY_OBSERVER` in `roles`/`archetype` or `BU_DIRECTOR` without headers; `enforce_workspace_write_access` closes this. |
| `arch-orcia` #2a, `verification-gap` #2, `edge-case` Del | `sync_arbitration_request_to_sql` skips `trigger_human_gate_for_waiting_step_async` | `medium` | `patch` | `orchestration_sql_wiring.py:214-240` sets `WAITING_FOR_HUMAN_ARBITRATION` via `/arbitration` without triggering `AdaptiveHumanGateService`. |
| `arch-orcia` #2b, `edge-case` Del | `blackboard_and_engine.py:139-158` raises `422 HumanAnchorRequiredError` without triggering bridge | `false` | `reject` | `enforce_step_anchor_if_required` is a synchronous `422` pre-execution rejection on `/steps/execute`, not an async process pause (`launch_durable_run_async` handles anchor pauses). |
| `arch-orcia` #2c | `assistant_process_launcher.py:247-272` in-memory fallback lacks bridge trigger | `low` | `defer` | In-memory fallback lacks `human_service` DI port; adding constructor surface is outside story diff scope (`deferred-work.md`). |
| `arch-orcia` #3a, `edge-case` #5 | `_dbos_workflow_defs.py:244-258` runs SQL/bridge outside `@DBOS.step()` | `medium` | `patch` | Non-step DB/bridge calls inside `@DBOS.workflow()` break `AD-2` deterministic replay and risk aborting `signal_run_state_reached`. |
| `arch-orcia` #3b, `edge-case` #4 | `human_gate_bridge.py:52-59` dedup checks only `PENDING_HUMAN_REVIEW` (re-creates after `PASS`) + TOCTOU | `medium` | `patch` (dedup) / `defer` (DDL) | Checking `record.status in ("PENDING_HUMAN_REVIEW", "PASS")` prevents replay duplication (`patch`); PG18 partial unique index migration deferred (`deferred-work.md`). |
| `arch-orcia` #3c | `human_gate_bridge.py:61-69` misses worker/arbitration draft keys (`artifact`, `llm_output`, `arbitration_context_summary`) | `medium` | `patch` | `_human_models.py:128` only extracts `sections`/`content`/`summary`; normalizing fallback keys in `human_gate_bridge.py` ensures real content renders. |
| `arch-orcia` #4a, `edge-case` #10 | `human_gates.py:160-191` passes raw slug/padded `workspace_id`/`run_id` into service | `medium` | `patch` | `access.workspace.id` gives canonical UUID; normalizing `workspace_id`, `run_id.strip()`, `step_execution_id.strip()` aligns L1a/PG18 list filtering. |
| `arch-orcia` #4b, `edge-case` #9 | `human_gates.py:54-63` compares UUID strings case-sensitively | `medium` | `patch` | `s.id == cleaned_step` rejects uppercase/32-hex valid UUIDs in PG18 mode; compare `UUID(...)` objects instead. |
| `arch-orcia` #5a, `verification-gap` Other #1 | `AtlassianJiraConnector._issues` retains `PAYBUILD-101` | `low` | `defer` | `AtlassianJiraConnector` is outside `MultiProjectJiraStagedActionService` (`jira_actions.py`) AC scope (`deferred-work.md`). |
| `arch-orcia` #5b, `edge-case` #11 | `useGatesAdaptiveHumanReview.ts:124-132` overwrites multi-step pending evals on same `run_id` | `medium` | `patch` | `byRunId.set(item.run_id, item)` hides earlier pending steps on the same run; retain all pending items in `pendingQueue`. |
| `verification-gap` #1 | Direct `SqlGateEvaluationRepository` & PG18 deterministic/agentic `404`/`403` paths untested | `medium` | `patch` | Pre-verified gap: add PG18 assertions on `gate_repository.save_*` and `/gates/{deterministic,agentic}/evaluate` in `test_orchestration_anchors_challenges_gates_postgres18.py`. |
| `verification-gap` #3 | `_dbos_workflow_defs.py` & API `HUMAN_TASK` `steps/execute` lack PG18 `gate_evaluations` assertions | `medium` | `patch` | Pre-verified gap: add PG18 `gate_evaluations` `PENDING_HUMAN_REVIEW` assertions in `test_orchestration_anchors_challenges_gates_postgres18.py`. |
| `verification-gap` #4 | `gates-pending-review-queue` `<select>` `change` interaction untested at component level | `medium` | `patch` | Pre-verified gap: add multi-run `fireEvent.change` test on `gates-pending-review-queue` in `gates-human-review-mutations-and-panel.test.tsx`. |
| `verification-gap` Other #2 | `i18n-dictionary-parity-and-jargon-audit.test.ts` relies on TS types rather than runtime `seed*` assertion | `false` | `reject` | `FeatureCockpitGatesDictionary` + `tsc --noEmit` already enforce absence of `seed*` keys at compile time. |
| `edge-case` #1 | `human_gate_bridge.py:22-24` omits `WAITING_FOR_HUMAN_GATE` from `HITL_WAITING_STATUSES` | `low` | `patch` | `WAITING_FOR_HUMAN_GATE` is a valid `StepExecutionStatus`; trivial 1-token addition. |
| `edge-case` #2 | `human_gate_bridge.py:44` truthy whitespace `trigger_status` bypasses `step_exec.status` | `low` | `patch` | `(trigger_status or "").strip() or (step_exec.status or "").strip()` cleanly fixes fallback. |
| `edge-case` #3 | `human_gate_bridge.py:48-51` creates throwaway local service if both `human_service` and `db_engine` are `None` | `low` | `patch` | Guarding with `ValueError` prevents silent no-op discard when misconfigured. |
| `edge-case` #6 | `orchestration_sql_wiring.py:89-131,143-195` calls PG18 bridge even if `uow is None` | `low` | `patch` | Guarding when `not sql_persisted and getattr(human_service, "_repository", None) is not None` prevents spurious `404`. |
| `edge-case` #7 | `orchestration_sql_wiring.py:125-131` omits `trace_id` on `sync_instantiated_run_to_sql` bridge call | `low` | `patch` | Passing `trace_id` preserves `AD-12`/`AD-23` correlation. |
| `edge-case` #12 | `useGatesAdaptiveHumanReview.ts:157-166` ignores `step_execution_id` when pairing Jira actions | `medium` | `patch` | Preferring `(run_id, step_execution_id)` match with `run_id` fallback prevents cross-step Jira commits on multi-step runs. |
| `edge-case` #13 | `useGatesAdaptiveHumanReview.ts` / `GatesAdaptiveHumanReviewSection.tsx` challenge modal switches `runId` after `CHALLENGE` (`FAIL`) | `medium` | `patch` | Capturing `challengedRunId` keeps the opened challenge modal bound to the challenged run. |
| `edge-case` #14 | `useGatesAdaptiveHumanReview.ts:271-291` jumps away from finalized `PASS` + failed Jira when another run is pending | `medium` | `patch` | Pinning `pinnedEvaluationId` on finalization preserves error context until cleared or re-selected. |
| `edge-case` #15 | `GatesAdaptiveHumanReviewSection.tsx:123-143` omits `key={evaluation.id}` on `ChunkValidationCard`/`GatesChallengeModalSection` | `medium` | `patch` | `ChunkValidationCard.tsx:85-90` holds local `useState`; `key={evaluation.id}` prevents stale state across evaluation switches. |
| `edge-case` #16 | `GatesAdaptiveHumanReviewSection.tsx:101-135` leaves finalized `PASS`/`FAIL` evaluations editable by contributors | `medium` | `patch` | Passing `readOnly={isReadOnlyObserver || evaluation.status !== "PENDING_HUMAN_REVIEW"}` locks finalized reviews. |
| `edge-case` #17 | `gates-empty-state-panel` flashes transiently while `loadPersistedState` is in flight | `low` | `reject` | Cosmetic loading flash only; hiding `gates-empty-state-panel` pre-fetch breaks synchronous render tests (`shell-assistant-agents-and-processes.test.tsx:87`). |
| `edge-case` #18 | `_jira_sync_mixin.py:55-61` accesses `issue["project_key"]` / `issue["status"]` directly | `low` | `patch` | Defensive `.get()` prevents `KeyError`/`AttributeError` on partial test-injected dicts. |

## Design Notes

1. **Fail-Closed Parent Integrity (`AD-21`):** `ensure_gate_parents()` is replaced in runtime by `resolve_existing_gate_parents()`, which validates UUID format strictly for `run_id`/`step_execution_id` and verifies PG18 `workspaces`, `workflow_runs.workspace_id == ws_uuid`, and `step_executions.run_id == run_uuid`. Missing entities raise `ResourceNotFoundError` (`404`); cross-workspace mismatches raise `ScopeAccessDeniedError` (`403`). `deterministic.py:331-336` guards failure persistence against `ResourceNotFoundError`/`ScopeAccessDeniedError` so sandbox errors are never masked.
2. **Idempotent Public HITL Gate Bridge (`AD-19`):** `packages/orcia-core/src/orcia_core/orchestration/human_gate_bridge.py` (exported via `orcia_core.orchestration.__init__.py` and `_lazy_exports.py`) imports only public `orcia_core.gates` symbols and deduplicates active `PENDING_HUMAN_REVIEW` per `(run_id, step_execution_id)`. It runs post-SQL-sync in API (`orchestration_sql_wiring.py`, also active when `uow is None` via `get_bootstrap_service(request).gate_service.human_service`) and in DBOS worker (`dbos_workflow_runner.py` with explicit pause status + `_dbos_workflow_defs.py`).
3. **Queue Precedence & `F5` Auditability:** `useGatesAdaptiveHumanReview` filters `pendingQueue = evaluations.filter(e => e.status === "PENDING_HUMAN_REVIEW")`. When `pendingQueue.length > 0`, `hasPendingReviews` is `true` (`gates-empty-state-panel` hidden); when empty, `hasPendingReviews` is `false` (`gates-empty-state-panel` visible) while `GatesAdaptiveHumanReviewSection` remains mounted above it so completed real-run reviews stay inspectable after `F5`. `stagedJira` always pairs strictly on `action.run_id === evaluation.run_id`.
4. **Zero Schema Drift & Assertion Preservation:** Zero FastAPI Pydantic schema removals (`openapi.json` stays 0-diff). Migrated Vitest/Pytest suites maintain net assertions `>= baseline` (`lint_tests.py [removed-assert] = 0`).

## Verification

**Commands:**
- `.venv/bin/lint-imports` -- expected: exit 0 (`AD-19` 0 violations).
- `.venv/bin/python scripts/export_openapi.py --check` -- expected: exit 0 (`0`-diff OpenAPI schema).
- `.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` -- expected: exit 0 (`0`-diff Vitest mocks).
- `.venv/bin/python -m pytest --no-cov -q tests/unit/test_story_4_3_adaptive_human_gates.py tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py tests/unit/test_orchestration_governance_gates_and_kill_switch_guard.py tests/security/test_orchestration_and_gates_security_guards.py` -- expected: 100% pass.
- `.venv/bin/python -m pytest --no-cov -q tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py` -- expected: 100% pass against `SharedIntegrationTopology`.
- `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run src/__tests__/gates-human-review-mutations-and-panel.test.tsx src/__tests__/use-gates-adaptive-human-review-hydration.test.tsx src/__tests__/orchestration-rewind-modal-and-gates-view.test.tsx src/__tests__/shell-assistant-agents-and-processes.test.tsx src/__tests__/story-33-2a-space-core-views-and-waivers.test.tsx src/__tests__/story-24-1-gates-jira-and-vsm-v2-hydration.test.tsx src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts` -- expected: 100% pass.
- `pnpm --filter @orcia/web exec tsc --noEmit` -- expected: exit 0.
- `pnpm --filter @orcia/web exec playwright test e2e/06-gates-review-and-anti-rubber-stamping.spec.ts e2e/19-orchestration-whatif-replay-and-gates.spec.ts --project=desktop-cockpit` -- expected: 100% pass.
- `.venv/bin/python scripts/agent_check.py full` -- expected: exit 0 and `.agent_check/coverage.xml` generated.
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` -- expected: exit 0 (`diff-cover >= 80%`, `lint_tests.py = 0`).
- `.venv/bin/python scripts/agent_check.py budget` -- expected: exit 0.

### AD-17 Test Delta

| Layer | Action | Targets | Justification / Invariant |
|-------|--------|---------|---------------------------|
| L1a Unit (Python) | Extend | `tests/unit/test_story_4_3_adaptive_human_gates.py`, `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py` | `AD-11`, `AD-21`, `R-CORE-10`: real workflow run instantiation, `404`/`403` parent guards, HITL bridge trigger, empty runtime Jira default. |
| L1b Frontend Unit (Vitest) | Extend | `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx`, `use-gates-adaptive-human-review-hydration.test.tsx`, `orchestration-rewind-modal-and-gates-view.test.tsx`, `shell-assistant-agents-and-processes.test.tsx`, `story-33-2a-space-core-views-and-waivers.test.tsx` | `CAP-032`, `AD-11`, `R-CORE-10`: `PENDING_HUMAN_REVIEW` queue keyed by `run_id`, `run_id` Jira pairing, empty-state gating, demo CTA removal (`0` `removed-assert`). |
| L2 Integration (PG18 + Redis) | Extend | `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py`, `tests/integration/test_story_22_1_workspaces_permissions_pg18.py` | `AD-11`, `AD-21`: real `WAITING_FOR_HUMAN_ARBITRATION`/`ANCHOR` -> PG18 `gate_evaluations`, `404`/`403` rejection, zero synthetic parent rows on `SharedIntegrationTopology`. |
| L3 Contract / OpenAPI | N/A | `scripts/export_openapi.py --check`, `scripts/generate_vitest_openapi_mocks.py --check` | No OpenAPI schema changes; verified `0`-diff OpenAPI schema and 302 Vitest mocks. |
| L4 Evals / Fuzz / Perf | N/A | None | No LLM prompt/agentic rubric or hotpath latency changes; existing evals/contract suites verified clean. |
| Security | Extend | `tests/security/test_orchestration_and_gates_security_guards.py` | `AD-21`, `AD-17` Single Canonical Layer: real `step_execution_id`, cross-workspace `403`, unknown `run_id` `404`, `READ_ONLY_OBSERVER` `403`. |
| L5 Playwright E2E | Extend | `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts`, `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` | `CAP-032`, `AD-11`, `AD-14`: `desktop-cockpit` E2E migrated to real instantiated workflow runs with zero demo CTA and PG18 persistence assertions. |
