# Story 34.3b2 — `mutmut`-Verified Inter-Story Duplicates Part 2 (Clean Prompt/Drafts, AI Discovery, Cognitive & Sanitizer)

## 1. Needs Analysis

Story 34.3b2 eliminates inter-story test redundancy across three overlapping test clusters without losing fault-detection or mutation-killing power (`AD-17`, `lint_tests.py`):

1. **Clean Prompt & Draft-Agent (`30.2` / `30.5` / `30.6`)**:
   - `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` already runs FR/EN golden evals over `resolve_assembled_turn_context_and_instructions_async`, `AssistantPromptBuilder.assemble_prompt`, and `AssistantCitationAndV5GuardService.verify_and_sanitize_citations`.
   - `tests/unit/test_story_30_2_assistant_conversational_prompt.py` duplicates both `AssistantPromptBuilder.assemble_prompt` forbidden-token checks and empty-`EvidenceTable` citation scrubbing (already covered in `30.6` golden evals and `30.6` redteam `AssistantTurnEngine.n6_verify_citations_async`).
   - `tests/unit/test_story_30_5_agents_lifecycle_and_mcp.py` duplicates the bilingual FR/EN DRAFT-agent `PATCH .../governance` (`mcp_exposed=True`) and `POST /api/v1/assistant/turns` (`@mention`) 422 checks already canonically enforced in `tests/security/test_story_30_6_prompt_leak_and_draft_redteam.py`.
2. **AI Model Discovery (`19.2`)**:
   - `tests/unit/test_story_19_2_ai_models_discovery.py` repeats identical error-mapping test boilerplate across 6 separate tests (`404`, `401/403`, `ConnectTimeout`, Gemini errors, Anthropic errors, OpenAI/Ollama errors).
   - `tests/unit/test_story_19_2_ai_models_discover_endpoint.py` has 4 separate RFC 9457 error endpoint tests (`ssrf`, `401`, `404`, `502` timeout) that can be collapsed into a single `@pytest.mark.parametrize` matrix.
3. **Cognitive Governance & Remote Usage Sanitizer (`6.3` / `6.4`)**:
   - `tests/evals/test_story_6_3_cognitive_governance_evals.py` and `tests/unit/test_story_6_3_cognitive_governance_and_drift.py` overlap on `HIGH_CRITICAL` anchor recommendations and uncovered drift index checks, and repeat SQL-patch boilerplate.
   - `tests/unit/test_story_6_4_remote_usage_sanitizer.py` repeats 5 explicit negative/NaN/infinity `cost_amount` and negative `input_tokens` cases in `@pytest.mark.parametrize` that are already exhaustively covered by Hypothesis property tests in the same file.

## 2. Implementation Plan

1. **Baseline Verification**: Run `mutmut` on `apps/api/src/orcia_api/routers/_assistant_prompt_sanitization.py` scoped to the `30.2`/`30.5`/`30.6` test files, and measure baseline test runtime and `scripts/lint_tests.py`.
2. **Scoped Consolidation**:
   - Keep `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` golden evals intact.
   - Trim duplicated `AssistantPromptBuilder.assemble_prompt` and empty-`EvidenceTable` scrubbing from `test_story_30_2_assistant_conversational_prompt.py` while keeping unique live-prompt single-injection/active-pack, locale labels, conditional evidence guard, non-empty citation verification, and Tab 3 governance preview assertions.
   - Keep `tests/security/test_story_30_6_prompt_leak_and_draft_redteam.py` as the single canonical bilingual DRAFT-agent refusal + N6 red-team matrix (ensuring `"DRAFT"` detail assertion parity) and remove the duplicated DRAFT-block `mcp_exposed`/assistant checks from `test_story_30_5_agents_lifecycle_and_mcp.py` while keeping workflow/reflexive/substep/promotion coverage.
   - Collapse `19.2` provider error tests in `test_story_19_2_ai_models_discovery.py` and the 4 RFC 9457 error endpoint tests in `test_story_19_2_ai_models_discover_endpoint.py` into `@pytest.mark.parametrize` matrices.
   - Deduplicate `6.3` eval vs unit overlaps and factor repeated SQL patch setup; remove Hypothesis-covered explicit cases from `test_story_6_4_remote_usage_sanitizer.py`.
3. **Mutation & Ratchet Verification**: Re-run targeted `mutmut` on `_assistant_prompt_sanitization.py`, confirm 0 additional surviving mutants, update `scripts/lint_tests_ratchet.json` (`mutmut_verified_consolidations`), run `ruff check`, `pytest`, and `scripts/lint_tests.py`, and clean transient `mutants/` and `.coverage*` artifacts.

## 3. Summary of Changes

- **Modified Files**:
  - `tests/unit/test_story_30_2_assistant_conversational_prompt.py`: removed duplicated `AssistantPromptBuilder.assemble_prompt` forbidden-token check and empty-`EvidenceTable` citation scrub (covered by `30.6` golden evals and `30.6` red-team `AssistantTurnEngine.n6_verify_citations_async`), keeping live-prompt single-injection/active-pack, profile locales, conditional evidence guard, non-empty citation verification, and Tab 3 governance preview.
  - `tests/unit/test_story_30_5_agents_lifecycle_and_mcp.py`: removed duplicated FR/EN `PATCH .../governance` (`mcp_exposed=True`) and `POST /api/v1/assistant/turns` (`@mention`) DRAFT-agent 422 assertions, retaining workflow/reflexive/sub-step guards and Test Bench promotion.
  - `tests/security/test_story_30_6_prompt_leak_and_draft_redteam.py`: preserved as single canonical bilingual DRAFT-agent refusal + N6 red-team matrix, adding explicit `"DRAFT" in mcp_body["detail"]` assertion parity.
  - `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py`: kept intact as canonical `$0` clean-prompt golden evals.
  - `tests/unit/test_story_19_2_ai_models_discovery.py`: collapsed 6 provider error tests (`404`, `401/403`, timeouts, Gemini, Anthropic, OpenAI/Ollama) into one 15-case `@pytest.mark.parametrize` matrix (`test_discover_provider_error_mapping`).
  - `tests/unit/test_story_19_2_ai_models_discover_endpoint.py`: collapsed the 4 RFC 9457 error endpoint tests (`422` SSRF, `401` auth, `404` unsupported, `502` timeout) into one `@pytest.mark.parametrize` matrix (`test_discover_models_error_rfc9457`).
  - `tests/evals/test_story_6_3_cognitive_governance_evals.py`: factored `_patch_cognitive_sql` helper, parametrized rubber-stamping and waiver-differentiation evals, and removed `test_eval_critical_workflow_demands_anchoring_reinforcement` (covered by `test_story_6_3_cognitive_governance_and_drift.py`).
  - `tests/unit/test_story_6_3_cognitive_governance_and_drift.py`: factored `_patch_cognitive_sql`, parametrized framing ratio and quick-pass rate checks, and removed redundant `test_architecture_deviation_and_reversibility_index`.
  - `tests/unit/test_story_6_4_remote_usage_sanitizer.py`: removed 5 explicit negative/NaN/infinite `cost_amount` and negative `input_tokens` parametrize cases already covered by Hypothesis property tests.
  - `scripts/lint_tests_ratchet.json`: added `mutmut_verified_consolidations` entries for the 6 consolidated test files with net assertion line reductions.
- **Verification & Metrics**:
  - Targeted `mutmut` on `apps/api/src/orcia_api/routers/_assistant_prompt_sanitization.py` (using `30.2`, `30.5`, `30.6` golden, `30.6` red-team): `93/93` mutants (`43` killed, `50` survived, `0` suspicious, `0` additional surviving mutants vs baseline).
  - `.venv/bin/pytest` across all 9 target files: `75 passed` (`-q --tb=short --no-cov`).
  - `.venv/bin/ruff check` on all target `.py` files: `All checks passed!`.
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations` (`test_loc`: `169882 -> 169699`, `consolidations=6`).
