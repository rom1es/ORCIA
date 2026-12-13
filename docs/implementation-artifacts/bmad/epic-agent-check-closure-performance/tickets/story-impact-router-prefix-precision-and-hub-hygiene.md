---
id: 1
type: story
title: "Impact Router Prefix Precision and Composition Hub Hygiene"
parent: "epic-agent-check-closure-performance"
covers: [REQ-01, REQ-02, REQ-03]
okrs: [OKR-1]
invariants: [INV-1, INV-5]
context:
  - scripts/agent_check_lib/impact.py
  - scripts/agent_check_lib/guardrails_config.py
  - tests/unit/tooling/test_agent_check_output_and_impact.py
  - tests/unit/tooling/test_stage3_coverage_and_impact_recall.py
after: []
refined: true
hitl: false
risk: high
---

# Impact Router Prefix Precision and Composition Hub Hygiene

## Description

Eliminates false-positive PG18 and unit test fan-out in `scripts/agent_check_lib/impact.py` without compromising transitive core-to-HTTP recall. Currently, `_collect_router_paths()` emits `"/api/v1"` from 11 public routers (matching `91/113` PG18 tests via substring search), splits decorator paths on `{` so routes like `/{workspace_id}/datasources` fall back to the broad `"/api/v1/workspaces"` router prefix (`40/113` tests instead of `11/113` for `"/datasources"`), and allows edits in leaf modules such as `tier2_sandbox.py` to propagate across `orcia_core.gates` and `orcia_api.dependencies._core_providers` into 22 routers (`99` PG18 tests).

## Requirements

- **REQ-01 (OKR-1) — Specific Router Literal & Sub-Resource Extraction:** `_collect_router_paths()` in `scripts/agent_check_lib/impact.py` shall exclude generic root prefixes (`{"/", "/api", "/api/v1", "/api/v2"}`) from standalone `router_literals`, emit combined `prefix + static_route_prefix` literals when `APIRouter(prefix=...)` is generic, and extract static sub-resource path segments after `{param}` placeholders (e.g., `"/datasources"` under `"/api/v1/workspaces"`) rather than only truncating before `{`.
- **REQ-02 (OKR-1) — Composition & DI Hub Filtering:** `DEFAULT_BARREL_HUB_MODULES` in `scripts/agent_check_lib/guardrails_config.py` shall add verified DI and package-reexport hubs (`orcia_api.dependencies._core_providers` and `orcia_core.gates`) so touching a single leaf module does not transitively pull unrelated routers via provider registries.
- **REQ-03 (OKR-1) — Recall Preservation & Fan-Out Ceiling Guard:** `select_impacted_targets()` shall continue passing all 12 recall cases in `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` while single `/api/v1` router edits remain bounded to domain-matching tests.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Zero Core/Tier-1 Recall Regression), `INV-5` (`AD-17` Quality Gates & `<= 400 L` files).
- Forbidden shortcut: Never restrict `router_literals` collection to `current` inside `/routers/` — core SQL/orchestration and Tier-1 modules (`_sql_workflow_v2_pending_query.py`, `agents_and_skills_manager.py`, `governed_tool_router.py`) rely on transitive `router_prefix` matching to reach HTTP PG18 integration tests.
- Must keep `impact.py` and `guardrails_config.py` `<= 400` lines and preserve custom `barrel_hub_modules` override support from `_bmad/custom/`.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | Given a router with `APIRouter(prefix="/api/v1")` and `@router.get("/health")`, when `_collect_router_paths()` runs, then `"/api/v1"` is omitted and `"/api/v1/health"` / `"/health"` are emitted | Unrelated `/api/v1/other` integration tests are not selected | `L1a` unit test in `test_agent_check_output_and_impact.py` |
| REQ-01 | Given `workspace_datasources.py` with `prefix="/api/v1/workspaces"` and `/{workspace_id}/datasources`, when `_collect_router_paths()` runs, then `"/datasources"` is extracted without broad `/workspaces`-only false positives | Unrelated `/workspaces/{id}/packs` tests are excluded | `L1a` unit test in `test_agent_check_output_and_impact.py` |
| REQ-02 | Given `orcia_core.gates.tier2_sandbox` is touched, when BFS runs with updated `DEFAULT_BARREL_HUB_MODULES`, then traversal stops at `orcia_core.gates` / `orcia_api.dependencies._core_providers` | Direct gate consumers are selected without 22-router `/api/v1` fan-out | `L1a` unit test in `test_stage3_coverage_and_impact_recall.py` |
| REQ-03 | Given all 12 Epic 30-31 and Tier-1 recall cases plus a single `health.py` edit, when `select_impacted_targets()` runs against repo graph, then all 12 recall assertions pass and `health.py` selects `< 10` PG18 tests | 12/12 recall pass + low single-router fan-out | `L1a` regression & ceiling test in `test_stage3_coverage_and_impact_recall.py` |

Verify: All tooling unit tests pass with `100%` recall on `test_stage3_coverage_and_impact_recall.py`, single-router `/api/v1` edits no longer match 90+ PG18 files, and `diff-cover >= 80%` passes.

## References

- epic — `docs/implementation-artifacts/bmad/epic-agent-check-closure-performance/epic-agent-check-closure-performance.md`, Requirements `REQ-01..REQ-03`
- impact — `scripts/agent_check_lib/impact.py`, `_collect_router_paths` & `select_impacted_targets`
- hubs — `scripts/agent_check_lib/guardrails_config.py`, `DEFAULT_BARREL_HUB_MODULES`
- recall-tests — `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`, Epic 30-31 & Tier-1 recall matrix

## Notes

- Empirical baseline on `ORCIA-source-code-rag`: `workspace_datasources.py` matched 40 PG18 tests (`"/api/v1/workspaces"`) vs 11 tests containing `"/datasources"`; `health.py` matched 91 PG18 tests solely due to `"/api/v1"`.
