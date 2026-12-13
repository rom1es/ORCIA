---
title: 'Impact Router Prefix Precision and Composition Hub Hygiene'
type: feature
ticket: '1'
created: '2026-12-13'
status: built
baseline_revision: 'f902e529f5527d2ff16ee3f7f850be3a554fdc1b'  # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - scripts/agent_check_lib/impact.py
  - scripts/agent_check_lib/guardrails_config.py
  - _bmad/custom/eng-guardrails.toml
  - tests/unit/tooling/test_agent_check_output_and_impact.py
  - tests/unit/tooling/test_stage3_coverage_and_impact_recall.py
  - tests/unit/tooling/test_impact_precision_and_hub_hygiene.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, INV-1, INV-5, OKR-1
**Problem:** `_collect_router_paths()` emits standalone generic root prefixes (`"/api/v1"`), drops sub-resource segments after `{param}` placeholders in favor of broad parent prefixes (`"/api/v1/workspaces"`), and omits DI composition hubs (`orcia_api.dependencies._core_providers`, `orcia_core.gates`) from `DEFAULT_BARREL_HUB_MODULES`, causing 90+ PG18 test false positives on single-router or leaf-gate edits.
**Approach:** Exclude generic root prefixes from standalone `router_literals`, emit combined `prefix + static_route_prefix` and post-`{param}` sub-resource segments, and add verified DI hubs to `DEFAULT_BARREL_HUB_MODULES` and `_bmad/custom/eng-guardrails.toml` while preserving 100% core/Tier-1 `router_prefix` recall across all 12 cases in `test_stage3_coverage_and_impact_recall.py`.

## Boundaries & Constraints

**Always:** `INV-1` preserve transitive `router_literals` collection for core/SQL/Tier-1 callers (12/12 recall pass); `INV-5` keep all modified/created files `<= 400` lines and pass `ruff`, `mypy`, `lint-imports`, `diff-cover >= 80%`.
**Never:** Restrict `router_literals` collection to `/routers/`-only callers; modify `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` (585 L).

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**

- [x] `scripts/agent_check_lib/impact.py` -- Exclude `GENERIC_ROUTER_PREFIXES` from standalone literals, combine `prefix + static_route_prefix`, and extract static sub-resource segments after `{param}`
- [x] `scripts/agent_check_lib/guardrails_config.py` -- Add `orcia_api.dependencies._core_providers` and `orcia_core.gates` to `DEFAULT_BARREL_HUB_MODULES`
- [x] `_bmad/custom/eng-guardrails.toml` -- Sync `barrel_hub_modules` SSOT with `orcia_api.dependencies._core_providers` and `orcia_core.gates`
- [x] `tests/unit/tooling/test_agent_check_output_and_impact.py` -- Add unit tests for generic prefix exclusion, combined route emission, and `{param}` sub-resource extraction
- [x] `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` -- Create repo-graph tests for DI hub isolation, single-router PG18 fan-out ceilings, and guardrails override parity

**Acceptance Criteria:**
- REQ-01/REQ-02/REQ-03 (`OKR-1`, `INV-1`, `INV-5`): All tooling unit suites pass including 12/12 recall in `test_stage3_coverage_and_impact_recall.py`, `health.py` selects `< 10` PG18 tests, `workspace_datasources.py` selects `<= 15` PG18 tests, and `fmt-check` + `close-story` exit `0`.

## Review Triage Log
- **Quick (`quick`, flash):** 0 CRITICAL / 0 HIGH / 0 MEDIUM / 2 LOW (non-blocking). Verified REQ-01..REQ-03, INV-1, and INV-5 (`<= 400 L` on all modified/created files) on `.agent_check/tmp/diff-8b410d308412.diff`.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `tests/unit/tooling/test_agent_check_output_and_impact.py`, new `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` | Pure static Python tooling (`impact.py`, `guardrails_config.py`); hermetic `<= 1.0 s` |
| L1b | N/A | — | No frontend UI or TypeScript changes |
| L2 | N/A | — | No database, SQL, or integration fixture changes |
| L3 | N/A | — | No FastAPI router runtime or OpenAPI schema changes |
| L4 | N/A | — | No browser or LLM evaluation changes |
| Security | N/A | — | No auth, RBAC, SSRF, or redaction changes |
| L5 | N/A | — | No production runtime or performance benchmark target |

**Commands:** `.venv/bin/pytest tests/unit/tooling/test_agent_check_output_and_impact.py tests/unit/tooling/test_impact_precision_and_hub_hygiene.py tests/unit/tooling/test_stage3_coverage_and_impact_recall.py --no-cov -q`, `.venv/bin/python scripts/agent_check.py fmt-check`, `.venv/bin/python scripts/agent_check.py close-story`
