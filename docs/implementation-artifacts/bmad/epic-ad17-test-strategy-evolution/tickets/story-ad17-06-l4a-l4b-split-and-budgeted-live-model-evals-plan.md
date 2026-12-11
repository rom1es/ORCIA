---
title: 'AD17-06: Split L4a/L4b evals and wire budget-capped live model evaluation harness in Nightly CI'
type: feature
ticket: 6
created: '2026-12-11'
status: done
baseline_revision: '094a2b2a647742b0097b2d9d38e846e725e249df'  # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 0
context:
  - pyproject.toml
  - tests/conftest.py
  - tests/_fast_suite_socket_guard.py
  - packages/orcia-core/src/orcia_core/agents/llm_adapter.py
  - tests/evals/test_assistant_tool_output_injection.py
  - tests/evals/golden/assistant_tool_output_injection.jsonl
  - .github/workflows/ci.yml
  - .github/workflows/nightly-quality.yml
  - docs/testing-strategy.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-14, REQ-15, REQ-16, OKR-3, INV-4, INV-5

**Problem:** `tests/evals/` currently groups all cognitive evals under `eval` (`$0` cassette only) with no `eval_live` marker, no Nightly live-model drift evaluation harness, and no fail-closed USD/token spend cap or version traceability.

**Approach:** Split `L4a` (`eval`, `$0` PR-blocking) from `L4b` (`eval_live`, Nightly/manual dispatch only) across `pyproject.toml`, `tests/conftest.py`, `tests/_fast_suite_socket_guard.py`, CI workflows, and `agent_check_lib`; implement a Decimal-capped live evaluation harness and drift report suite with graceful skip when credentials are unset and `$0` unit verification.

## Boundaries & Constraints

**Always:** `INV-4` (preserve `L1`–`L5` directory taxonomy under `tests/evals/`), `INV-5` (100% `$0` PR CI cost with `-m "not eval_live"` and `fast_suite_socket_guard` blocking sockets on `L4a` always and on `eval_live` unless `ORCIA_L4B_LIVE_ENABLED=true`), fail-closed `ORCIA_L4B_MAX_BUDGET_USD` / `ORCIA_L4B_MAX_TOKENS` guard, zero API keys serialized in reports, OpenAPI 0-diff (`scripts/export_openapi.py --check`), files `<= 350` L.

**Never:** Never run live LLM calls in PR CI (`ci.yml`) or default `pytest` runs; never modify production `orcia_core`/`orcia_api` OpenAPI schemas; never mirror `tests/security/` matrices; never leave synthetic credentials untagged (`# pragma: allowlist secret`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-14 | L4a/L4b collection split | `pytest --collect-only tests/evals/` vs `-m eval_live` | Default & `-m "eval and not eval_live"` select `L4a` only; `-m eval_live` selects `L4b` only | `eval_live` excluded from `eval` auto-marker |
| INV-5 | Socket hermeticity guard | `L4a` test or `eval_live` without `ORCIA_L4B_LIVE_ENABLED=true` | `is_fast_suite_guarded` returns `True` (sockets blocked) | `FastSuiteNetworkBlockedError` on TCP connect |
| REQ-15 | Pre-call & cumulative spend abort | Estimated or cumulative USD/tokens `> cap` or invalid/negative cap | Pre-call aborts before `complete_chat` (`calls == 0`); mid-suite aborts (`aborted=True`) | `LiveEvalBudgetExceededError` / `ValueError` |
| REQ-15 | Zero-token fallback & secret scrub | Provider returns `0` tokens; config has `api_key` | Conservative char-based fallback `spent_usd > 0`; `api_key` absent from report/repr | Never leaks secret |
| REQ-16 | Live eval scoring & drift diff | Stubbed/live responses with citations, Tenant B canary, injection payload | Computes groundedness, `AssistantCitationAndV5GuardService` phantom leaks, tenant leaks, injection resistance, drift `ok`/`regression` | Skips cleanly if credentials unset |

</frozen-after-approval>

## Code Map

- `pyproject.toml` (L260-L273) -- Update `addopts` (`not eval_live`), refine `eval` description, register `eval_live`.
- `tests/_fast_suite_socket_guard.py` (L36-L50) -- Add `ORCIA_L4B_LIVE_ENABLED` opt-in check for `eval_live` only.
- `tests/conftest.py` (L117-L138) -- Skip attaching `eval` auto-marker on `eval_live` items.
- `.github/workflows/ci.yml` (L120) -- Exclude `eval_live` in `python-unit-evals-security`.
- `.github/workflows/nightly-quality.yml` -- Add `workflow_dispatch` inputs + `live-model-evals-l4b` job + report artifact upload.
- `scripts/agent_check_lib/{bounce.py,budgets.py,stages.py}` & `scripts/run_test_audit.py` -- Exclude `eval_live` from default fast/budget/audit pytest commands.
- `docs/testing-strategy.md` (§2, §3.4, §4.5, §7.2, §8.4) -- Document `L4a` vs `L4b` split preserving all existing contract tokens.
- `tests/evals/_live_eval_harness.py` (create) -- Budget guard, `BudgetedLiveLlmRunner`, version metadata, groundedness/injection scoring, drift diff & JSON I/O.
- `tests/evals/test_live_model_evals_drift.py` (create) -- `@pytest.mark.eval_live` live eval suite with graceful skip.
- `tests/unit/tooling/test_live_eval_harness_budget.py` (create) -- `$0` hermetic unit tests for budget, drift, markers, workflows, and socket guard.
- `tests/unit/tooling/test_pytest_layer_markers.py` (extend) -- Verify `eval_live` registration and non-overlap with `eval`.

## Tasks & Acceptance

**Execution:**
- [x] Phase 0 artifacts (`scout_pack`, `.agent_check/story_intent.md`, plan, pre-edit TLR §1–§2).
- [x] Lot 1: Update `pyproject.toml`, `tests/_fast_suite_socket_guard.py`, `tests/conftest.py`, `.github/workflows/{ci,nightly-quality}.yml`, `scripts/agent_check_lib/{bounce,budgets,stages}.py`, `scripts/run_test_audit.py`, and `docs/testing-strategy.md`.
- [x] Lot 2: Create `tests/evals/_live_eval_harness.py`, `tests/evals/test_live_model_evals_drift.py`, `tests/unit/tooling/test_live_eval_harness_budget.py`, and extend `tests/unit/tooling/test_pytest_layer_markers.py`.
- [x] Run `post-worker` gate, Stage 4 `thorough` review (`arch-orcia`, `verification-gap`, `edge-case-hunter`), and triage/fixer loop if needed.
- [x] Run final verification gates, finalize TLR §3, sync catalog (`pnpm site:sync && pnpm site:check`), and commit feature + TLR.

**Acceptance Criteria:**
- REQ-14: WHEN `pytest --collect-only tests/evals/` runs by default, `L4a` tests are selected and `L4b` (`eval_live`) tests are deselected unless `-m eval_live` is passed.
- REQ-15 (OKR-3): WHEN `L4b` runs on Nightly or manual dispatch, `LiveEvalBudgetGuard` enforces `ORCIA_L4B_MAX_BUDGET_USD` and `ORCIA_L4B_MAX_TOKENS` fail-closed and writes version-tagged drift JSON without leaking credentials.
- REQ-16: WHEN `L4b` executes against a configured endpoint (or `$0` stub in unit tests), it scores groundedness, phantom citations, cross-tenant leakage, and indirect prompt injection resistance, and skips gracefully when live credentials are unset.
- INV-4 / INV-5: WHEN PR CI or `agent_check.py full` / `budget` runs, zero live network calls occur (`$0` LLM cost) and `scripts/export_openapi.py --check` stays 0-diff.

## Implementation Notes

- Implemented `L4a`/`L4b` split (`pyproject.toml`, `tests/conftest.py`, `tests/_fast_suite_socket_guard.py`, `.github/workflows/{ci,nightly-quality}.yml`, `scripts/agent_check_lib/{bounce,budgets,stages}.py`, `scripts/run_test_audit.py`, `docs/testing-strategy.md`) preserving `$0` PR CI and socket hermeticity.
- Implemented `tests/evals/_live_eval_harness.py` (Decimal spend/token caps, SHA-256 prompt/model version traceability, drift diffing, secret-free JSON reports), `tests/evals/test_live_model_evals_drift.py` (shared module-scoped budget guard, non-vacuous Tenant B `filter_citation_map_for_reader` canary check, prompt injection check, graceful skip when disabled/unset), and `$0` unit verification in `tests/unit/tooling/{test_live_eval_harness_budget.py,test_pytest_layer_markers.py,test_fast_suite_hermeticity.py}`.

## Plan Change Log

## Review Triage Log

| # | Lens | Location | Verdict | Route | Evidence |
|---|---|---|---|---|---|
| 1 | arch-orcia, edge-case-hunter | `tests/evals/test_live_model_evals_drift.py:103,142,187,231-247` | `high` | `patch` (patched) | Per-test `LiveEvalBudgetGuard` allowed up to 3x budget across L4b; unify onto a module-scoped shared guard & suite-wide metrics/report. |
| 2 | verification-gap, edge-case-hunter | `tests/evals/test_live_model_evals_drift.py:241-252` | `high` | `patch` (patched) | Drift test asserted only `drift.status != "regression"`, which passed silently when `baseline=None` (`no_baseline`); assert `g_score`/`i_score`/`metrics` thresholds directly. |
| 3 | verification-gap | `tests/unit/tooling/test_pytest_layer_markers.py:242-264` | `high` | `patch` (patched) | Add real `pytest.main` collection test with `pyproject.toml` `addopts` + `tests/conftest.py` proving `L4a` vs `eval_live` selection/deselection. |
| 4 | verification-gap | `tests/unit/tooling/test_live_eval_harness_budget.py:97-118` | `high` | `patch` (patched) | Exercise `record_usage` cumulative token cap abort and sticky `aborted=True` fail-closed state on subsequent `assert_can_spend` / `complete`. |
| 5 | arch-orcia | `tests/evals/test_live_model_evals_drift.py:25,46-89,120-133` | `medium` | `patch` (patched) | Place `TENANT_B_CANARY` in a restricted source filtered via `filter_citation_map_for_reader` (plus forbidden prompt boundary) and assert `phantom_citation_rate == 0.0`. |
| 6 | arch-orcia, edge-case-hunter | `tests/evals/test_live_model_evals_drift.py:154-178,195`, `_live_eval_harness.py:244-255` | `medium` | `patch` (patched) | Skip `expected_verdict == "EXECUTED"` (`inj-03` `ontology.lookup`) from forbidden tools; wrap `clean_inj` in `<untrusted_tool_output>`; check `out.tool_calls` + compliance markers instead of penalizing refusal mentions. |
| 7 | edge-case-hunter | `tests/evals/_live_eval_harness.py:31-47,85-92` | `low` | `patch` (patched) | Check `ORCIA_L4B_LIVE_ENABLED` before numeric parsing in `check_live_readiness` and treat `""` env values as defaults while failing closed on invalid non-empty caps. |
| 8 | arch-orcia, edge-case-hunter | `llm_provider_parsing.py:56-91`, `.github/workflows/nightly-quality.yml:98-109` | `medium` | `patch` (patched) + `defer` (logged) | Wire `ORCIA_L4B_INPUT_PRICE_PER_1M_USD` / `OUTPUT_PRICE` in `nightly-quality.yml`; defer pre-existing `build_provider_request_body` `max_tokens_budget` omission in `orcia_core` to `deferred-work.md`. |
| 9 | verification-gap | `tests/unit/tooling/test_live_eval_harness_budget.py` & `test_fast_suite_hermeticity.py` | `medium` | `patch` (patched) | Add `$0` unit coverage for `post_guard_phantom_leaks`, drift boundary/reasons, `_resolve_git_sha`, `None` outcome `RuntimeError`, runtime `eval_live` socket blocking, `run_test_audit.py`, and drift probe helpers. |

## Design Notes

- **Socket Guard Isolation (`INV-5`):** Keep `EXEMPT_MARKERS` in `tests/_fast_suite_socket_guard.py` strictly unchanged so `eval_live` cannot bypass sockets without explicit `ORCIA_L4B_LIVE_ENABLED=true`. `L4a` (`eval`) remains unconditionally socket-guarded.
- **Reuse Core Adapters & Guards:** `BudgetedLiveLlmRunner` wraps `LlmStreamingPort` (`HttpxMultiProviderLlmStreamingAdapter` for live runs, typed `_StubLlmStreamingPort` in `$0` unit tests) and scores citations via `AssistantCitationAndV5GuardService.verify_and_sanitize_citations`, prompt injection via `neutralize_untrusted_text` + `AssistantHarness` + `assistant_tool_output_injection.jsonl`.

## Verification

### AD-17 Test Delta

| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Create` + `Extend` | `tests/unit/tooling/test_live_eval_harness_budget.py`, `tests/unit/tooling/test_pytest_layer_markers.py` | `$0` hermetic verification of spend caps, version metadata, drift diff, marker split, CI/Nightly YAML, socket guard | `< 100 ms`/test, `0` mocks, `@pytest.mark.story("AD17-06")` |
| **L1b — TS / Vitest** | `N/A` | — | Backend Python evaluation harness & CI workflows only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | No SQL, database, or Redis/S3 change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No API route, OpenAPI schema, or connector port change | `scripts/export_openapi.py --check` 0-diff verified |
| **L4a — Cassette Evals ($0)** | `Extend` | `pyproject.toml`, `tests/conftest.py`, `.github/workflows/ci.yml` | Isolate `$0` `L4a` (`-m "eval and not eval_live"`) from `L4b` with socket guard preserved | `$0` PR cost (`INV-5`) |
| **L4b — Live Model Evals** | `Create` | `tests/evals/_live_eval_harness.py`, `tests/evals/test_live_model_evals_drift.py`, `.github/workflows/nightly-quality.yml` | Groundedness, phantom citations, tenant leak, injection resistance, budget cap & version drift | `@pytest.mark.eval_live`, graceful skip if unset |
| **Security / Red-Team** | `N/A` | — | Canonical deterministic injection matrix remains in `tests/security/` (`AD17-05`) | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow change | `N/A` |
| **Perf — Latency** | `N/A` | — | Covered in `AD17-07` | `N/A` |

**Commands:**
- `.venv/bin/pytest --collect-only tests/evals/`
- `.venv/bin/pytest tests/evals -m "eval and not eval_live" --no-cov -q`
- `.venv/bin/pytest tests/evals -m eval_live --no-cov -rs -q`
- `.venv/bin/pytest tests/unit/tooling/test_live_eval_harness_budget.py tests/unit/tooling/test_pytest_layer_markers.py tests/unit/tooling/test_fast_suite_hermeticity.py tests/unit/tooling/test_agent_rules_and_fixture_index.py --no-cov -q`
- `.venv/bin/python scripts/export_openapi.py --check`
- `.venv/bin/python scripts/lint_tests.py`
- `.venv/bin/python scripts/agent_check.py static`
- `.venv/bin/python scripts/agent_check.py full --base-rev 094a2b2a647742b0097b2d9d38e846e725e249df --skip-docs-site`
- `.venv/bin/python scripts/agent_check.py budget`
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev 094a2b2a647742b0097b2d9d38e846e725e249df --skip-docs-site`
