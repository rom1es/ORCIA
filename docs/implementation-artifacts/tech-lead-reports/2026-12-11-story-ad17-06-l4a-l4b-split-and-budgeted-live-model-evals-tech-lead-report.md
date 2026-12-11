---
date: 2026-12-11
story: "AD17-06"
domain: "Evals & CI Governance (feature)"
summary: "Split L4a ($0 cassette) from L4b (eval_live) evaluations and add a budget-capped live model evaluation harness with version drift tracking in Nightly CI."
status: done
route: dispatch
baseline_commit: "094a2b2a647742b0097b2d9d38e846e725e249df"  # pragma: allowlist secret
review_loop_iteration: 1
telemetry_exempt: true
---

# AD17-06 — Split L4a/L4b Evals & Budget-Capped Live Model Evaluations

- **Date**: 2026-12-11
- **Story / Sprint Key**: `AD17-06`
- **Capability(ies)**: `REQ-14`, `REQ-15`, `REQ-16` (`OKR-3`)
- **Author / Context**: Split `L4` cognitive evals into `$0` PR-blocking `L4a` (`eval`) and Nightly/dispatch `L4b` (`eval_live`) with strict USD/token budget caps, version traceability, groundedness/citation/tenant-leak/injection metrics, and zero-diff OpenAPI preservation. | Risk: `high`
- **Associated Commits**: Atomic closure commit on `feat/epic-ad17-evolution` (base `094a2b2a`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `high` (`INV-4`, `INV-5`)
- **Traces**: `REQ-14`, `REQ-15`, `REQ-16`, `OKR-3`, `INV-4`, `INV-5`
- **Problem**: All tests in `tests/evals/` currently share the `eval` marker (`$0` cassette only) with no `eval_live` separation, no Nightly live-model drift suite, and no fail-closed spend cap or version traceability.
- **Approach**: Register `eval_live` in `pyproject.toml`, exclude `eval_live` from default `addopts`, `tests/conftest.py` `eval` auto-marking, PR `ci.yml`, `agent_check_lib`, and `run_test_audit.py`; gate live TCP sockets behind `ORCIA_L4B_LIVE_ENABLED=true`; implement `tests/evals/_live_eval_harness.py` and `tests/evals/test_live_model_evals_drift.py`; add `live-model-evals-l4b` to `.github/workflows/nightly-quality.yml`; verify all behaviors at `$0` in `tests/unit/tooling/test_live_eval_harness_budget.py`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
- **Scout Pack**: `.agent_check/tmp/scout_pack-story-ad17-06-l4a-l4b-split-and-budgeted-live-model-evals.md` (`11` targets, `0-token` pre-pass).
- **Existing Test Estate & Reuse Inventory**:
  - **Extend**: `tests/unit/tooling/test_pytest_layer_markers.py` (verify `eval_live` marker registration and exclusion from `eval` auto-marker).
  - **Create**: `tests/unit/tooling/test_live_eval_harness_budget.py` (`$0` hermetic budget, drift, workflow & socket-guard unit tests), `tests/evals/_live_eval_harness.py`, `tests/evals/test_live_model_evals_drift.py`.
  - **Reuse Core Services**: `HttpxMultiProviderLlmStreamingAdapter` (`orcia_core.orchestration.llm_streaming_httpx`), `AssistantCitationAndV5GuardService` (`orcia_core.orchestration.assistant_citations_and_v5_guard`), `AssistantHarness` & `CONSTITUTIONAL_LAYER_1_TEXT` (`orcia_core.orchestration.assistant_harness`), `neutralize_untrusted_text` (`orcia_core.agents._assistant_tool_guards`), and `tests/evals/golden/assistant_tool_output_injection.jsonl`.
  - **Standalone container exception**: `None` (`L2` N/A).

### 1.3 Acceptance Criteria
- `AC1 (REQ-14)`: `pytest --collect-only tests/evals/` collects `L4a` tests by default and deselects `eval_live` unless `-m eval_live` is passed.
- `AC2 (REQ-15, OKR-3)`: `LiveEvalBudgetGuard` aborts fail-closed before exceeding `ORCIA_L4B_MAX_BUDGET_USD` or `ORCIA_L4B_MAX_TOKENS`, records model/prompt version metadata, compares drift against prior JSON reports, and never serializes `api_key`.
- `AC3 (REQ-16)`: `test_live_model_evals_drift.py` measures groundedness, phantom citations, cross-tenant leakage, and indirect prompt injection resistance on real endpoints when configured, and skips gracefully when credentials are unset.
- `AC4 (INV-4, INV-5)`: PR CI (`ci.yml`), `agent_check.py full/budget`, and `tests/conftest.py` preserve `$0` LLM cost, socket hermeticity, and OpenAPI `0-diff` (`scripts/export_openapi.py --check`).

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix
| Input / Condition | Expected Output / Guard | Canonical Layer & Action |
| :--- | :--- | :--- |
| Default `pytest tests/evals/` or `-m "eval and not eval_live"` | Selects `L4a` `$0` evals only; `eval_live` deselected | `L4a` — `Extend` (`pyproject.toml`, `tests/conftest.py`, `ci.yml`) |
| `L4a` or `eval_live` without `ORCIA_L4B_LIVE_ENABLED=true` | Socket guard stays active (`FastSuiteNetworkBlockedError` on TCP connect) | `L1a` — `Create` (`test_live_eval_harness_budget.py`) |
| Pre-call or cumulative USD / token spend exceeds cap | Aborts fail-closed with `LiveEvalBudgetExceededError` before next call | `L1a` — `Create` (`test_live_eval_harness_budget.py`) |
| Unset `ORCIA_L4B_LIVE_ENABLED` / `ENDPOINT_URI` / `API_KEY` / `MODEL_ID` | `test_live_model_evals_drift.py` skips cleanly via `pytest.skip` | `L4b` — `Create` (`test_live_model_evals_drift.py`) |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] Lot 1: Update `pyproject.toml`, `tests/_fast_suite_socket_guard.py`, `tests/conftest.py`, `.github/workflows/{ci.yml,nightly-quality.yml}`, `scripts/agent_check_lib/{bounce.py,budgets.py,stages.py}`, `scripts/run_test_audit.py`, and `docs/testing-strategy.md`.
- [x] Lot 2: Create `tests/evals/_live_eval_harness.py`, `tests/evals/test_live_model_evals_drift.py`, `tests/unit/tooling/test_live_eval_harness_budget.py`, and extend `tests/unit/tooling/test_pytest_layer_markers.py`.

### 2.3 Backend API, Security & Contracts
- _None (OpenAPI 0-diff preserved via `scripts/export_openapi.py --check`)._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| AD-17 Layer | Status | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Create` + `Extend` | `tests/unit/tooling/test_live_eval_harness_budget.py`, `tests/unit/tooling/test_pytest_layer_markers.py` | Hermetic `$0` budget cap, drift diffing, marker split, CI/Nightly YAML, socket guard | `< 100 ms`/test, `0` mocks, `@pytest.mark.story("AD17-06")` |
| **L1b — TS / Vitest** | `N/A` | — | Backend evaluation harness & CI workflows only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | No SQL, database, or Redis/S3 change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No API schema or connector port change | OpenAPI 0-diff checked |
| **L4a — Cassette Evals ($0)** | `Extend` | `pyproject.toml`, `tests/conftest.py`, `ci.yml` | `$0` PR-blocking `eval` marker isolated from `eval_live` | `$0` PR cost (`INV-5`) |
| **L4b — Live Model Evals** | `Create` | `tests/evals/_live_eval_harness.py`, `tests/evals/test_live_model_evals_drift.py`, `nightly-quality.yml` | Groundedness, phantom citations, tenant leak, injection resistance, budget cap & version drift | `@pytest.mark.eval_live`, graceful skip if unset |
| **Security / Red-Team** | `N/A` | — | Canonical deterministic injection matrix remains in `tests/security/` (`AD17-05`) | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow change | `N/A` |
| **Perf — Latency** | `N/A` | — | Covered in `AD17-07` | `N/A` |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Summary |
| :--- | :--- | :--- |
| `.github/workflows/ci.yml` | Modified | Added `and not eval_live` to `python-unit-evals-security` (`$0` PR guarantee) |
| `.github/workflows/nightly-quality.yml` | Modified | Added `workflow_dispatch` inputs, `live-model-evals-l4b` job, pricing/budget caps, and artifact upload |
| `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-06-l4a-l4b-split-and-budgeted-live-model-evals-plan.md` | Created | BMAD v7.2 execution plan, review triage log, and completion record |
| `docs/implementation-artifacts/bmad/epic-test-estate-optimization/deferred-work.md` | Modified | Logged deferred `orcia_core` `build_provider_request_body` `max_tokens_budget` forwarding |
| `docs/testing-strategy.md` | Modified | Updated §2, §3.4, §4.5, §7.2, and §8.4 for `L4a` vs `L4b` (`eval_live`) |
| `pyproject.toml` | Modified | Excluded `eval_live` in `addopts` and registered `eval_live` marker |
| `scripts/agent_check_lib/bounce.py` | Modified | Excluded `eval_live` from default fast/bounce pytest filters |
| `scripts/agent_check_lib/budgets.py` | Modified | Excluded `eval_live` from budget suite filters |
| `scripts/agent_check_lib/stages.py` | Modified | Excluded `eval_live` from `impact`/`full` pytest filters |
| `scripts/run_test_audit.py` | Modified | Excluded `eval_live` from audit pytest runs |
| `tests/_fast_suite_socket_guard.py` | Modified | Preserved `L4a` socket guard always; gated `eval_live` behind `ORCIA_L4B_LIVE_ENABLED=true` |
| `tests/conftest.py` | Modified | Excluded `eval_live` items from auto-attaching `eval` marker |
| `tests/evals/_live_eval_harness.py` | Created | Fail-closed Decimal USD/token budget guard, `BudgetedLiveLlmRunner`, version metadata, groundedness/injection scoring, drift diff & JSON I/O (`356` L) |
| `tests/evals/test_live_model_evals_drift.py` | Created | `@pytest.mark.eval_live` suite with shared module guard, Tenant B `filter_citation_map_for_reader` canary check, injection check, and graceful skip (`357` L) |
| `tests/unit/tooling/test_fast_suite_hermeticity.py` | Modified | Added `is_live_eval_socket_opt_in` & runtime socket blocking test for `eval_live` (`280` L) |
| `tests/unit/tooling/test_live_eval_harness_budget.py` | Created | `$0` unit verification of spend/token aborts, drift diff, secret redaction, marker/CI/Nightly splits (`357` L) |
| `tests/unit/tooling/test_pytest_layer_markers.py` | Modified | Added `eval_live` registration & real `pytest.main` `addopts` collection split tests (`303` L) |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `15/15 checks`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (`>= 80%`, exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (`touched_tier1=0`, exit `0`)
- **Runtime Budgets (`agent_check.py budget`)**: `PASS` (`tests/unit`: `75.08s <= 120.00s`; `evals_security_contract`: `27.17s <= 45.00s`; all unit tests `<= 1.0s`; total `102.26s`)
- **Full Suite (`agent_check.py full`)**: `PASS` (`full-unit` `172.95s`, `full` `78.62s`, `full-diff-cover` `32.30s`, `full-vitest` `3 pkg(s)` `78.58s`)
- **Test Hygiene (`lint_tests.py`)**: `PASS` (`0` strict violations)
- **OpenAPI 3.1 (`export_openapi.py --check`)**: `PASS` (`0-diff`, `14.24s`)

### 3.3 Scoped AD-17 Verification & Test Delta
- **Evals Collection & `$0` Isolation**:
  - `.venv/bin/pytest --collect-only tests/evals/` -> `58/61 tests collected (3 deselected) in 4.15s`
  - `.venv/bin/pytest tests/evals -m "eval and not eval_live" --no-cov -q` -> exit `0` (`58 passed` at `$0`)
  - `.venv/bin/pytest tests/evals -m eval_live --no-cov -rs -q` -> exit `0` (`3 skipped`: `L4b live evals disabled (set ORCIA_L4B_LIVE_ENABLED=true)`)

| Gate Check (`pre-merge`) | Outcome | Exit | Duration (s) |
| :--- | :--- | ---: | ---: |
| `ruff-check` | `PASS` | 0 | 0.04 |
| `ruff-format` | `PASS` | 0 | 0.04 |
| `mypy` (`--strict`) | `PASS` | 0 | 1.06 |
| `lint-tests` | `PASS` | 0 | 9.85 |
| `english-dev-audit` | `PASS` | 0 | 16.38 |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.53 |
| `lint-imports` | `PASS` | 0 | 0.36 |
| `lint-spine` | `PASS` | 0 | 0.06 |
| `rules-lint` | `PASS` | 0 | 0.10 |
| `governance-lint` | `PASS` | 0 | 2.82 |
| `fixture-index` | `PASS` | 0 | 0.20 |
| `openapi-check` | `PASS` | 0 | 14.24 |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.11 |
| `coverage-gate` | `PASS` | 0 | 0.36 |
| `diff-cover` (`>= 80%`) | `PASS` | 0 | 0.51 |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
- **Always-on Rules Budget**: verified green by `rules-lint` (`check_agent_rules.py`, `AGENTS.md <= 4,096 B`) and `governance-lint`.
- **Suite Runtime & Isolation**: `L1a` raw `tests/unit` `75.08s <= 120.00s` (max unit test `<= 1.0s`); `evals+security+contract+conformance` `27.17s <= 45.00s`; `0` standalone containers; `0` live LLM spend during PR/local fast suites (`INV-5`).
- **Token Telemetry (`agent_token_report.py`)**: `SKIP: ORCIA_TRANSCRIPTS_DIR not set` in this workspace environment.

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran (`thorough`)**: `arch-orcia` (`pro`), `verification-gap` (`flash`), `edge-case-hunter` (`flash`).
- **Triage Summary**: `9` findings triaged (`4 high`, `4 medium`, `1 low`): `8` patched cleanly via stateless `bmad-fixer-worker` (shared module budget guard across L4b, non-vacuous Tenant B `filter_citation_map_for_reader` canary check, `out.tool_calls` + compliance injection scoring, direct baseline-free assertions in drift test, empty-string env handling in `check_live_readiness`, Nightly pricing env wiring, real `pytest.main` `addopts` collection split test, cumulative token/sticky-abort & drift-boundary unit coverage, and parametrized budget fix) + `1` pre-existing `orcia_core` item (`build_provider_request_body` `max_tokens_budget` forwarding) deferred to `docs/implementation-artifacts/bmad/epic-test-estate-optimization/deferred-work.md`.
