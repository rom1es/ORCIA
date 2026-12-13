---
date: 2026-12-13
story: "1"
domain: "General (feature)"
summary: "Exclude generic root prefixes (`/`, `/api`, `/api/v1`, `/api/v2`) from standalone `router_literals`, extract static sub-resource segments after `{param}` placeholders, and add verified DI composition…"
status: built
route: dispatch
baseline_commit: "f902e529f5527d2ff16ee3f7f850be3a554fdc1b" # pragma: allowlist secret
review_loop_iteration: 0
---

# 1 — Impact Router Prefix Precision and Composition Hub Hygiene

- **Date**: 2026-12-13
- **Story / Sprint Key**: `1`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`
- **Author / Context**: Exclude generic root prefixes (`/`, `/api`, `/api/v1`, `/api/v2`) from standalone `router_literals`, extract static sub-resource segments after `{param}` placeholders, and add verified DI composition hubs (`orcia_api.dependencies._core_providers`, `orcia_core.gates`) while preserving 100% of core and Tier-1 PG18 recall. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** REQ-01, REQ-02, REQ-03, INV-1, INV-5, OKR-1
**Problem:** `_collect_router_paths()` emits standalone generic root prefixes (`"/api/v1"`), drops sub-resource segments after `{param}` placeholders in favor of broad parent prefixes (`"/api/v1/workspaces"`), and omits DI composition hubs (`orcia_api.dependencies._core_providers`, `orcia_core.gates`) from `DEFAULT_BARREL_HUB_MODULES`, causing 90+ PG18 test false positives on single-router or leaf-gate edits.
**Approach:** Exclude generic root prefixes from standalone `router_literals`, emit combined `prefix + static_route_prefix` and post-`{param}` sub-resource segments, and add verified DI hubs to `DEFAULT_BARREL_HUB_MODULES` and `_bmad/custom/eng-guardrails.toml` while preserving 100% core/Tier-1 `router_prefix` recall across all 12 cases in `test_stage3_coverage_and_impact_recall.py`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1` preserve transitive `router_literals` collection for core/SQL/Tier-1 callers (12/12 recall pass); `INV-5` keep all modified/created files `<= 400` lines and pass `ruff`, `mypy`, `lint-imports`, `diff-cover >= 80%`.
**Never:** Restrict `router_literals` collection to `/routers/`-only callers; modify `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` (585 L).

### 1.3 Acceptance Criteria
- REQ-01/REQ-02/REQ-03 (`OKR-1`, `INV-1`, `INV-5`): All tooling unit suites pass including 12/12 recall in `test_stage3_coverage_and_impact_recall.py`, `health.py` selects `< 10` PG18 tests, `workspace_datasources.py` selects `<= 15` PG18 tests, and `fmt-check` + `close-story` exit `0`.

- **Ticket `verify`**: Unit tests in `test_agent_check_output_and_impact.py` and `test_stage3_coverage_and_impact_recall.py` confirm reduced `/api/v1` and `{param}` fan-out while all 12 existing core/Tier-1 recall cases pass.

### 1.4 I/O, Edge Cases & Design Notes
_No I/O matrix recorded in plan._
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/impact.py` -- Exclude `GENERIC_ROUTER_PREFIXES` from standalone literals, combine `prefix + static_route_prefix`, and extract static sub-resource segments after `{param}`
- [x] `scripts/agent_check_lib/guardrails_config.py` -- Add `orcia_api.dependencies._core_providers` and `orcia_core.gates` to `DEFAULT_BARREL_HUB_MODULES`
- [x] `_bmad/custom/eng-guardrails.toml` -- Sync `barrel_hub_modules` SSOT with `orcia_api.dependencies._core_providers` and `orcia_core.gates`
- [x] `tests/unit/tooling/test_agent_check_output_and_impact.py` -- Add unit tests for generic prefix exclusion, combined route emission, and `{param}` sub-resource extraction
- [x] `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` -- Create repo-graph tests for DI hub isolation, single-router PG18 fan-out ceilings, and guardrails override parity

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `tests/unit/tooling/test_agent_check_output_and_impact.py`, new `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` | Pure static Python tooling (`impact.py`, `guardrails_config.py`); hermetic `<= 1.0 s` |
| L1b | N/A | — | No frontend UI or TypeScript changes |
| L2 | N/A | — | No database, SQL, or integration fixture changes |
| L3 | N/A | — | No FastAPI router runtime or OpenAPI schema changes |
| L4 | N/A | — | No browser or LLM evaluation changes |
| Security | N/A | — | No auth, RBAC, SSRF, or redaction changes |
| L5 | N/A | — | No production runtime or performance benchmark target |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.81 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/mypy --strict apps/api apps/worker packages/…` |
| `lint-tests` | `PASS` | 0 | 9.72 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.59 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python -m pytest tests/unit/test_i18n_backen…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.51 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python -m pytest tests/unit/test_integration…` |
| `lint-imports` | `PASS` | 0 | 0.65 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/lint_spine.py --workspace doc…` |
| `rules-lint` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.05 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/generate_test_fixture_index.p…` |
| `openapi-check` | `PASS` | 0 | 13.24 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.19 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/generate_vitest_openapi_mocks…` |
| `coverage-gate` | `PASS` | 0 | 0.44 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/agent_check_lib/coverage_gate…` |
| `diff-cover` | `PASS` | 0 | 0.64 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python -m diff_cover.diff_cover_tool /home/r…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `9,025,065` / `1,733,400` |
| Weighted Cost / Pro Share | `2,095,910.55` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.6%` / `0.0%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `461c8762-0789-4e93-a4aa-7795fbd66191, dd79f981-fb8c-4750-b666-39e1e63d0966` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 37 | 5,038,657 | 93.7% | 23,314 | 885,021.80 | 42.2% |
| `gemini-4-hydrogen-tiered-high` | 10 | 374,994 | 84.8% | 10,990 | 132,869.20 | 6.3% |
| `gemini-4-neon-high` | 33 | 3,611,414 | 94.5% | 44,869 | 1,078,019.55 | 51.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 12 | 1,467,066 |
| `other_tool` | 9 | 1,264,122 |
| `read_docs` | 1 | 110,043 |
| `read_src` | 11 | 970,937 |
| `read_test` | 8 | 541,395 |
| `run_test_or_check` | 7 | 784,067 |
| `shell_explore` | 25 | 2,965,296 |
| `write_docs` | 3 | 392,475 |
| `write_src` | 1 | 121,726 |
| `write_test` | 3 | 407,938 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Quick (`quick`, flash):** 0 CRITICAL / 0 HIGH / 0 MEDIUM / 2 LOW (non-blocking). Verified REQ-01..REQ-03, INV-1, and INV-5 (`<= 400 L` on all modified/created files) on `.agent_check/tmp/diff-8b410d308412.diff`.
