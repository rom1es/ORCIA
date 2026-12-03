# Tech Lead Report — Story 34.6c: Tier-1 Coverage & Mutation — LLM Safety, Streaming & Prompt Sanitization

## 1. Needs Analysis

- **Goal:** Raise executable branch coverage on the 5 target `llm_safety` modules (`assistant_llm_bridge.py`, `_assistant_llm_stream_bridge.py`, `_assistant_llm_tools_and_budget.py`, `_assistant_prompt_sanitization.py`, `assistant_three_speed_steps.py`) from 0.0%–60.0% to `>= 80.0%` branch coverage, achieve `>= 75%` module-targeted `mutmut` kill rate per module, audit all matched `llm_safety` modules, and promote `llm_safety` to hard-blocking Tier-1 enforcement in `scripts/agent_check_lib/coverage_gate.py` and `.github/workflows/ci.yml`.
- **Constraints:**
  - Strict lot scope: extend canonical domain tests (`tests/unit/test_story_29_3_assistant_prompt_sanitization.py`, `tests/unit/test_assistant_agnostic_async_llm_bridge.py`) without coverage-padding, `*_cov.py` files, `# pragma: no cover`, or `> 10` mocks per test.
  - Preserve `len(TIER1_WAVE1_HARDENED_MODULES) == 18` and keep `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` passing.
  - Clean all `mutants/`, `.coverage*`, and transient `mutmut` copy directories prior to completion.

## 2. Implementation Plan

- **Canonical Unit Extensions:**
  - `tests/unit/test_story_29_3_assistant_prompt_sanitization.py`: Add parametrized matrix for `sanitize_prompt_layer_markers` across all constitutional/layer delimiter tags, `resolve_request_locale` header vs explicit precedence, `detect_adaptive_thinking_steps_for_question` multi-locale intent routing, `resolve_active_pack_key_from_request` Studio/bundle fallback, `build_multi_turn_messages` role/name/budget filtering, and `build_workspace_tools_schema` / `build_workspace_tools_and_catalog_async` / `resolve_turn_tools_and_router_async` RBAC & skill-catalog wiring.
  - `tests/unit/test_assistant_agnostic_async_llm_bridge.py`: Add tests for `invoke_configured_llm_for_assistant_turn` (cassette/unconfigured endpoint, `None` outcome, fast/deep effort, and synchronous tool-call follow-up with provider/estimated/empty usage), `stream_configured_llm_for_assistant_turn` (cassette fallback vs live endpoint `max_tokens_budget` & `supports_tools` forwarding), `assistant_three_speed_steps` builders and SSE event iterator (`build_speed_1_turn_result`, `build_speed_2_turn_result`, `build_speed_3_turn_result`, `iter_three_speed_turn_sse_events`), and `assistant_llm_prompts` / `_assistant_context_assembly` sync & async facades + `ensure_active_chat_model_if_live`.
- **Module-Targeted `mutmut`:**
  - Configure `[tool.mutmut]` in `apps/api/pyproject.toml` for the 4 API target modules and run module-targeted `mutmut` against the 2 canonical test files; run module-targeted `mutmut` for `assistant_three_speed_steps.py` in `packages/orcia-core`.
- **Tier-1 Gate Promotion:**
  - Audit all 11 modules matched by `TIER1_DOMAIN_SPECS["llm_safety"]` (`>= 80.0%` branch or explicit ratchet floor if `< 80.0%`).
  - Add `orcia_core/orchestration/assistant_three_speed_steps.py` to `TIER1_DOMAIN_SPECS["llm_safety"]`, add `"llm_safety"` to `TIER1_DEFAULT_ENFORCED_DOMAINS` in `scripts/agent_check_lib/coverage_gate.py`, and add `--enforce-domain llm_safety` to `.github/workflows/ci.yml`.

## 3. Summary of Changes

- **Files Modified / Created:**
  - `tests/unit/test_story_29_3_assistant_prompt_sanitization.py`: Extended with domain-named tests covering `sanitize_prompt_layer_markers`, `resolve_request_locale`, `detect_adaptive_thinking_steps_for_question`, `resolve_active_pack_key_from_request`, `build_multi_turn_messages`, `build_workspace_tools_schema`, `build_workspace_tools_and_catalog_async`, and `resolve_turn_tools_and_router_async`.
  - `tests/unit/test_assistant_agnostic_async_llm_bridge.py`: Extended with tests covering `invoke_configured_llm_for_assistant_turn`, `stream_configured_llm_for_assistant_turn`, `build_speed_1_turn_result`, `build_speed_2_turn_result`, `build_speed_3_turn_result`, `iter_three_speed_turn_sse_events`, `assistant_llm_prompts` / `_assistant_context_assembly` facades, and `ensure_active_chat_model_if_live`.
  - `apps/api/pyproject.toml`: Updated `[tool.mutmut]` (`also_copy = []`, `only_mutate` scoped to the 4 API target modules, `pytest_add_cli_args_test_selection` targeting the 2 canonical unit test files).
  - `scripts/agent_check_lib/coverage_gate.py`: Added `orcia_core/orchestration/assistant_three_speed_steps.py` to `TIER1_DOMAIN_SPECS["llm_safety"]` and added `"llm_safety"` to `TIER1_DEFAULT_ENFORCED_DOMAINS`; preserved `len(TIER1_WAVE1_HARDENED_MODULES) == 18`.
  - `.github/workflows/ci.yml`: Added `--enforce-domain llm_safety` to the CI `coverage_gate` invocation.
  - `docs/implementation-artifacts/tech-lead-reports/2026-12-03-story-34-6c-llm-safety-tier1-coverage-tech-lead-report.md`: Story 34.6c Tech Lead Report.

- **Measured Coverage & Mutation Metrics (Post-Hardening):**
  - `assistant_llm_bridge.py`: `100%` combined (`67 stmts, 0 miss, 10 branch, 0 brpart`); `mutmut` `192/247 killed (77.7%)`.
  - `_assistant_llm_stream_bridge.py`: `100%` combined (`25 stmts, 0 miss, 2 branch, 0 brpart`); `mutmut` `142/185 killed (76.8%)`.
  - `_assistant_llm_tools_and_budget.py`: `98%` combined (`58 stmts, 0 miss, 28 branch, 2 brpart`); `mutmut` `219/277 killed (79.1%)`.
  - `_assistant_prompt_sanitization.py`: `98%` combined (`43 stmts, 0 miss, 20 branch, 1 brpart`); `mutmut` `135/152 killed (88.8%)`.
  - `assistant_three_speed_steps.py`: `100%` combined (`20 stmts, 0 miss, 2 branch, 0 brpart`); `mutmut` `372/489 killed (76.1%)`.
  - Full `llm_safety` domain audit (`11` matched modules, `.coverage.llm.xml`): `llm_safety [ENFORCE] PASS: modules=11, mean_branch=96.5%, min_branch=83.3% (orcia_api/routers/_assistant_context_assembly.py), below_floor=0, below_target=0` — no non-target `llm_safety` module falls below `80.0%` branch coverage, so no `"pending-hardening"` entries were required in `TIER1_MODULE_RATCHET_FLOORS`.

- **Verification Results:**
  - Combined targeted suite (`tests/unit/test_story_29_3_assistant_prompt_sanitization.py`, `tests/unit/test_assistant_agnostic_async_llm_bridge.py`, `tests/security/test_story_26_1_assistant_security_hardening.py`): `45 passed`.
  - `.venv/bin/python -m scripts.agent_check_lib.coverage_gate --xml .coverage.llm.xml --mode enforce --enforce-domain llm_safety`: `exit 0` (`llm_safety [ENFORCE] PASS`).
  - `.venv/bin/mypy --strict scripts/agent_check_lib/coverage_gate.py`: `Success: no issues found in 1 source file`.
  - `.venv/bin/pytest tests/unit/tooling/test_stage3_coverage_and_impact_recall.py --no-cov -q --tb=short`: `4 passed`.
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`.
  - `.venv/bin/ruff check` & `.venv/bin/ruff format --check` on touched `.py` files: passed; all `mutants/` and `.coverage*` artifacts cleaned.
