---
title: 'Story 3.2: Durable Orchestration Engine, Immutable Blackboard Checkpoints, Sub-Workflow Isolation (SUB_WORKFLOW), JIT Hydration & Tri-Modal Execution'
type: 'feature'
created: '2026-10-27'
status: 'done'
route: 'dispatch'
baseline_commit: '420a17130283c63f6f0e10a67b866fda43b5b7c7' # pragma: allowlist secret
review_loop_iteration: 1
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/docs/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Without strict separation between step drafts (`step_executions.draft_artifact_jsonb` / `step_memlog_jsonb`) and validated immutable snapshots (`blackboard_snapshots` protected by an append-only PostgreSQL trigger), without Just-In-Time hydration (`JitStepHydrator`) filtering out future step instructions and undeclared artifacts, without lexical isolation of sub-workflow Blackboards (`SUB_WORKFLOW <= 3`) sharing the `root_run_id` budget, and without non-blocking background execution (`BACKGROUND_FAST_PATH` with `[ASSUMPTION]`, `[BUG_CODE_SUSPECTED]`, `[DOC_OBSOLETE_SUSPECTED]` markers), long or nested workflows can neither survive restarts nor avoid context pollution.

**Approach:** Create Alembic migration `0011_story_3_2_step_executions_and_blackboard_snapshots.py` (`step_executions` and `blackboard_snapshots` tables with PostgreSQL trigger `BEFORE UPDATE OR DELETE RAISE EXCEPTION`), implement `packages/orcia-core/blackboard/` (`models.py`, `store.py`) and `packages/orcia-core/orchestration/engine.py` (`JitStepHydrator`, `DurableOrchestrationEngine`), add the idempotent Dramatiq actor `step_runner_actor` in `apps/worker/src/orcia_worker/step_runner.py`, extend `/api/v1/orchestration/*` and `@orcia/api-client`, create maintenance script `07_backfill_step_executions_and_blackboard_snapshots.py`, and enrich the Orchestration Studio in `@orcia/ui` and `apps/web`.

## Boundaries & Constraints

**Always:**
- Strictly separate mutable drafts (`step_executions.draft_artifact_jsonb` and `step_memlog_jsonb` during `EXECUTING_AGENT` / `EVALUATING_GATES`) from validated checkpoints (`blackboard_snapshots`, created only upon transitioning to `COMMITTED`, `AD-2`, `AR-3`).
- Protect `blackboard_snapshots` with a PostgreSQL `BEFORE UPDATE OR DELETE RAISE EXCEPTION` trigger (`NFR-SEC-3`).
- Inject via `JitStepHydrator` (`AD-13`) only the directive of step $k$ and upstream artifacts explicitly declared in `input_mapping` (`0` instructions from steps $k+1..N$, `0` undeclared artifacts).
- Lexically isolate each child `SUB_WORKFLOW` Blackboard (`parent_run_id`, `parent_step_execution_id`, `root_run_id`, `nesting_depth <= 3`), share the `budget_max_usd` ceiling on `root_run_id`, and copy back to the parent only the keys declared in `output_mapping` (`FR-30`, `AD-18`).
- In `BACKGROUND_FAST_PATH` mode (`UJ-10`), log `[ASSUMPTION]`, `[BUG_CODE_SUSPECTED]`, and `[DOC_OBSOLETE_SUSPECTED]` in `step_memlog_jsonb` without blocking the worker mid-run (`AD-13`).
- Guarantee idempotency of the Dramatiq `step_runner` actor on retry.

**Never:**
- Never update or delete a row in `blackboard_snapshots`.
- Never import `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, or `litellm` in `packages/orcia-core/domain` or `packages/orcia-core/ports`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| JIT hydration of step $k$ (`JitStepHydrator`) | 3-step workflow, executing step 2 declaring `input_mapping` on step 1 | Context contains only step 2 directive and step 1 validated artifact (`0` info from step 3) | `ResourceNotFoundError` if required upstream snapshot is missing |
| Draft vs Snapshot separation (`COMMITTED`) | Step in `EXECUTING_AGENT` then `COMMITTED` | Draft written to `step_executions.draft_artifact_jsonb`; `blackboard_snapshots` only receives a row at `COMMITTED` | PG18 trigger blocks any `UPDATE`/`DELETE` on `blackboard_snapshots` |
| Bounded feedback loop (`max_agent_retries`) | Verification failure with feedback | Increments `attempt_count` up to `max_agent_retries`, then transitions to `WAITING_FOR_HUMAN_ARBITRATION` / `FAILED` | Rejected if `attempt_count > max_agent_retries` |
| Isolated `SUB_WORKFLOW` execution (`nesting_depth <= 3`) | `SUB_WORKFLOW` step with `input_mapping` and `output_mapping` | Creates isolated child `workflow_run`, shares `root_run_id` budget, propagates only `output_mapping` back to parent | `ValidationDomainError` if `root_run_id` budget exceeded |
| `BACKGROUND_FAST_PATH` execution (`UJ-10`) | Doc vs Code divergence detected during audit | Appends `[ASSUMPTION]`, `[BUG_CODE_SUSPECTED]`, `[DOC_OBSOLETE_SUSPECTED]` to `step_memlog` without blocking the Run, emits completion SSE event | N/A |

</frozen-after-approval>

## Code Map

- `infra/migrations/versions/0011_story_3_2_step_executions_and_blackboard_snapshots.py` -- Alembic migration creating `step_executions`, `blackboard_snapshots`, and trigger `trg_blackboard_snapshots_append_only`.
- `packages/orcia-core/src/orcia_core/blackboard/models.py` & `store.py` -- Pure entities and append-only Blackboard store with lexical isolation by `run_id`.
- `packages/orcia-core/src/orcia_core/orchestration/engine.py` -- `JitStepHydrator` (`AD-13`) and `DurableOrchestrationEngine` (`AD-2`, `AD-12`, `AD-18`).
- `apps/worker/src/orcia_worker/step_runner.py` -- Idempotent Dramatiq actor `step_runner_actor`.
- `packages/orcia-core/src/orcia_core/schemas/blackboard.py` & `apps/api/src/orcia_api/routers/blackboard_and_engine.py` -- REST routes `/api/v1/orchestration/runs/steps/hydrate`, `/execute`, and `/fast-path-audit`.
- `infra/scripts/maintenance/07_backfill_step_executions_and_blackboard_snapshots.py` -- Idempotent maintenance script (`--dry-run` / `--apply`).
- `packages/ui/src/shell/WorkflowStudioSection.tsx` & `apps/web/src/i18n/locales/{fr,en}.ts` -- Visualization of Blackboard checkpoints, JIT hydration, and `BACKGROUND_FAST_PATH` markers.

## Tasks & Acceptance

**Execution:**
- [x] `infra/migrations/versions/0011_story_3_2_step_executions_and_blackboard_snapshots.py` -- Create the Alembic migration with the PostgreSQL append-only trigger on `blackboard_snapshots`.
- [x] `packages/orcia-core/src/orcia_core/blackboard/` -- Implement `models.py`, `store.py`, and `__init__.py`.
- [x] `packages/orcia-core/src/orcia_core/orchestration/engine.py` -- Implement `JitStepHydrator` and `DurableOrchestrationEngine` (supporting `INTERACTIVE_COACHING`, `BACKGROUND_FAST_PATH`, `AUTONOMOUS_CONTRACT`, and isolated `SUB_WORKFLOW`).
- [x] `apps/worker/src/orcia_worker/step_runner.py` -- Implement idempotent Dramatiq actor `step_runner_actor`.
- [x] `packages/orcia-core/src/orcia_core/schemas/blackboard.py` & `apps/api/src/orcia_api/routers/blackboard_and_engine.py` -- Expose JIT hydration, step execution, and `BACKGROUND_FAST_PATH` audit endpoints, then regenerate `@orcia/api-client`.
- [x] `infra/scripts/maintenance/07_backfill_step_executions_and_blackboard_snapshots.py` -- Create idempotent maintenance script (`--dry-run` / `--apply`).
- [x] `packages/ui/src/shell/WorkflowStudioSection.tsx` & `apps/web/src/i18n/locales/{fr,en}.ts` -- Add Append-Only Blackboard inspector, JIT Hydrator, and `BACKGROUND_FAST_PATH` markers.
- [x] `tests/unit/test_durable_orchestration_and_blackboard.py` & `tests/integration/test_real_containers.py` -- Cover Story 3.2 at $\ge 90\%$ with `DeterministicCassetteLLM` and `testcontainers` PostgreSQL 18 (verifying SQL rejection of any `UPDATE`/`DELETE` on `blackboard_snapshots`).

**Acceptance Criteria:**
- Given a running step, when `JitStepHydrator` prepares the context, then only step $k$'s directive and its declared `orcia://` inputs are injected, and the deliverable remains in `draft_artifact_jsonb` until `COMMITTED`.
- Given a `SUB_WORKFLOW` sub-workflow, when it executes, then its Blackboard is isolated from the parent, shares the `root_run_id` budget, and propagates only `output_mapping` back.
- Given a Run in `BACKGROUND_FAST_PATH` mode, when a Doc vs Code divergence appears, then `[ASSUMPTION]`, `[BUG_CODE_SUSPECTED]`, or `[DOC_OBSOLETE_SUSPECTED]` markers are logged in `step_memlog_jsonb` without blocking the worker.

## Verification

**Commands:**
- `.venv/bin/ruff check . && .venv/bin/ruff format --check .` -- expected: `0 errors`
- `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker` -- expected: `Success: no issues found`
- `.venv/bin/pytest --cov=packages/orcia-core --cov-fail-under=90` -- expected: `passed, coverage >= 90%`
- `pnpm turbo run lint typecheck test` -- expected: `0 errors`
