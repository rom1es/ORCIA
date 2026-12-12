---
title: 'Story 3.1: Workflow-as-Code YAML/JSON (SUB_WORKFLOW <= 3 & Criticality), Multi-Audience Artifact Templates, Intention -> Code Discipline & Recursive run-lock.json Pinning'
type: 'feature'
created: '2026-10-27'
status: 'done'
route: 'dispatch'
baseline_commit: '420a17130283c63f6f0e10a67b866fda43b5b7c7' # pragma: allowlist secret
review_loop_iteration: 0
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/docs/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Without strict declarative validation with exact line numbers, without a guard forbidding `HIGH_CRITICAL + AUTONOMOUS_CONTRACT` or bypassing `Intention -> Code`, without dual compilation of artifact templates (Human Markdown + Ontology-typed JSON Schema), and without recursive `run-lock.json` pinning (`sub_workflow_locks` up to `nesting_depth <= 3`), *Workflow Runs* can guarantee neither 10-day cryptographic reproducibility nor the safety of nested sub-workflows.

**Approach:** Create Alembic revision `0010_story_3_1_workflow_runs_triggers_and_run_lock.py` (columns `criticality`, `execution_regime`, `tie_break_policy`, `workflow_mode` on `workflow_definitions`, and tables `workflow_triggers`, `workflow_runs`, `run_lock_manifests`), implement the YAML/JSON parser/validator (`yaml_loader.py`, `yaml_validator.py`), dual multi-audience template compiler (`template_compiler.py`), and recursive `run-lock.json` pinning and *Workflow Run* instantiation service (`run_lock_service.py`, `seeds.py`) in `packages/orcia-core/orchestration/`, expose REST routes `/api/v1/orchestration/*` protected by `ScopeAccessGuard`, regenerate `@orcia/api-client`, and add the Workflow-as-Code & `run-lock.json` studio in `@orcia/ui` and `apps/web`.

## Boundaries & Constraints

**Always:**
- Report the exact line number (`line >= 1`) and the violated rule code on any YAML/JSON validation error (`FR-11`).
- Reject `criticality: HIGH_CRITICAL` combined with `execution_regime: AUTONOMOUS_CONTRACT` with `HTTP 422 ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE` (`FR-29`, `AD-18`).
- Reject any code-writing/modification step (`writes_code: true`) not preceded upstream in the DAG by an intention/specification declaration step (`declares_intention: true`) in `standard` mode with `HTTP 422 ERR_INTENTION_BEFORE_CODE_REQUIRED` (`FR-13`), and reject reverse-documentation workflows (`Code -> Doc`) without `mode: brownfield_bootstrap`.
- Statically detect any `SUB_WORKFLOW` call cycle (`HTTP 422 ERR_SUB_WORKFLOW_CYCLE_DETECTED`) and any depth `nesting_depth > 3` (`HTTP 422 ERR_SUB_WORKFLOW_MAX_DEPTH_EXCEEDED`, `FR-30`, `AD-18`).
- Pin in `run-lock.json` the tuples `(alias, scheme, uri, resolved_version, sha256, cas_key)`, the 4-layer overrides, the `kb_snapshot_hash`, and the recursive `sub_workflow_locks` tree.

**Never:**
- Never import `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, or `litellm` in `packages/orcia-core/domain` or `packages/orcia-core/ports`.
- Never allow a mutation in `READ_ONLY_OBSERVER` mode (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Nominal DAG validation with `SUB_WORKFLOW <= 3` | Valid YAML manifest (`nesting_depth <= 3`, intention before code) | Returns `valid=True`, resolved DAG, and computed max depth | N/A |
| `HIGH_CRITICAL` workflow under `AUTONOMOUS_CONTRACT` regime | `criticality: HIGH_CRITICAL` + `execution_regime: AUTONOMOUS_CONTRACT` | Immediate rejection with exact line | `HTTP 422 ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE` |
| Code writing without upstream intention in `standard` mode | Step `writes_code: true` without `declares_intention: true` ancestor | Immediate rejection with exact line of offending step | `HTTP 422 ERR_INTENTION_BEFORE_CODE_REQUIRED` |
| Cycle or depth `> 3` in `SUB_WORKFLOW` | `WF-A -> WF-B -> WF-A` or chain `depth = 4` | Static rejection before instantiation | `HTTP 422 ERR_SUB_WORKFLOW_CYCLE_DETECTED` / `ERR_SUB_WORKFLOW_MAX_DEPTH_EXCEEDED` |
| Multi-Audience Template Compilation | Template definition with Jinja/Mustache variables, human anchors, and Ontology concepts | Interpolated/chunked Markdown view + Ontology-typed JSON Schema Draft 2020-12 | `HTTP 422 ERR_VALIDATION_FAILED` if unknown ontology concept |
| `Workflow Run` instantiation & recursive `run-lock.json` | `workflow_uri`, `workspace_id`, `nesting_depth <= 3` | Creates `WorkflowRunEntity` + immutable `RunLockManifest` with `sub_workflow_locks` and `kb_snapshot_hash` | `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` if `OBSERVER` |

</frozen-after-approval>

## Code Map

- `infra/migrations/versions/0010_story_3_1_workflow_runs_triggers_and_run_lock.py` -- Alembic revision adding `AD-18` columns to `workflow_definitions` and creating `workflow_triggers`, `workflow_runs`, and `run_lock_manifests`.
- `packages/orcia-core/src/orcia_core/domain/exceptions.py` -- New RFC 9457 error codes (`ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE`, `ERR_INTENTION_BEFORE_CODE_REQUIRED`, `ERR_SUB_WORKFLOW_MAX_DEPTH_EXCEEDED`, `ERR_SUB_WORKFLOW_CYCLE_DETECTED`).
- `packages/orcia-core/src/orcia_core/orchestration/models.py` -- Pure domain entities for orchestration, DAG validator, multi-audience templates, and recursive `sub_workflow_locks`.
- `packages/orcia-core/src/orcia_core/orchestration/yaml_loader.py` & `yaml_validator.py` -- YAML/JSON parser preserving line numbers and DAG validator (`Intention -> Code`, `HIGH_CRITICAL`, cycle-free `SUB_WORKFLOW <= 3`).
- `packages/orcia-core/src/orcia_core/orchestration/template_compiler.py` -- Dual compiler for artifact templates (Human Markdown + Ontology-typed JSON Schema).
- `packages/orcia-core/src/orcia_core/orchestration/run_lock_service.py` & `seeds.py` -- Story 3.1 orchestration service recursively pinning `run-lock.json` (`sub_workflow_locks`, `kb_snapshot_hash`, 4 override layers) and instantiating `Workflow Runs`.
- `packages/orcia-core/src/orcia_core/schemas/orchestration.py` -- Pydantic v2 OpenAPI 3.1 schemas.
- `apps/api/src/orcia_api/routers/orchestration.py` -- FastAPI router `/api/v1/orchestration/*`.
- `infra/scripts/maintenance/06_backfill_workflow_orchestration_and_locks.py` -- Maintenance script `--dry-run` / `--apply` for Epic 3 (Story 3.1).
- `packages/ui/src/shell/WorkflowStudioSection.tsx` & `packages/ui/src/shell/CatalogExplorerPanel.tsx` -- Workflow-as-Code, multi-audience template, and recursive `run-lock.json` inspector in `@orcia/ui`.

## Tasks & Acceptance

**Execution:**
- [x] `infra/migrations/versions/0010_story_3_1_workflow_runs_triggers_and_run_lock.py` -- Create the Alembic migration (pure SQL upgrade/downgrade) for `workflow_definitions`, `workflow_triggers`, `workflow_runs`, and `run_lock_manifests`.
- [x] `packages/orcia-core/src/orcia_core/domain/exceptions.py` -- Add exceptions `CriticalWorkflowRequiresHumanGateError`, `IntentionBeforeCodeRequiredError`, `SubWorkflowMaxDepthExceededError`, and `SubWorkflowCycleDetectedError`.
- [x] `packages/orcia-core/src/orcia_core/orchestration/` -- Implement `models.py`, `yaml_loader.py`, `yaml_validator.py`, `template_compiler.py`, `run_lock_service.py`, `seeds.py`, and `__init__.py`.
- [x] `packages/orcia-core/src/orcia_core/schemas/orchestration.py` & `apps/api/src/orcia_api/routers/orchestration.py` -- Expose REST endpoints for YAML validation, template compilation, and Run instantiation with recursive `run-lock.json`, then regenerate `packages/api-client`.
- [x] `infra/scripts/maintenance/06_backfill_workflow_orchestration_and_locks.py` -- Implement idempotent backfill script `--dry-run` / `--apply`.
- [x] `packages/ui/src/shell/WorkflowStudioSection.tsx` & `apps/web/src/` -- Expose Workflow-as-Code, multi-audience templates, and `sub_workflow_locks` inspector with `fr`/`en` translations.
- [x] `tests/unit/test_workflow_as_code_and_run_lock.py` & `tests/integration/test_real_containers.py` -- Cover the I/O matrix in unit tests + `hypothesis` ($\ge 90\%$) and `testcontainers` PostgreSQL 18 integration tests.

**Acceptance Criteria:**
- Given an invalid YAML manifest or one violating `HIGH_CRITICAL + AUTONOMOUS_CONTRACT`, `Intention -> Code`, or `SUB_WORKFLOW <= 3`, when the validator runs, then it raises the expected RFC 9457 error with the exact line number.
- Given a valid Workflow with nested sub-workflows, when a Run is instantiated, then `run-lock.json` deterministically freezes all sources, the 4 override layers, `kb_snapshot_hash`, and the `sub_workflow_locks` tree.

## Implementation Notes

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `.venv/bin/ruff check . && .venv/bin/ruff format --check .` -- expected: `0 errors`
- `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker` -- expected: `Success: no issues found`
- `.venv/bin/pytest --cov=packages/orcia-core --cov-fail-under=90` -- expected: `passed, coverage >= 90%`
- `pnpm turbo run lint typecheck test` -- expected: `0 errors`
