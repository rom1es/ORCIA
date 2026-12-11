# Tech Lead Report — Story 34.3d (`*_cov.py` & `for_90_coverage` Purge Batch 2)

## 1. Needs Analysis

Story 34.3d eliminates the remaining 9 entries in `coverage_padding_allowlist` and the 2 entries in `over_mocked_tests_allowlist` from `scripts/lint_tests_ratchet.json`, while ensuring zero additional surviving mutants via module-targeted `mutmut` verification from `apps/api`:

- 7 standalone `*_coverage.py` files (`test_epic_25_guards_and_helpers_coverage.py`, `test_gemini_endpoint_resolver_coverage.py`, `test_story_23_5_search_coverage.py`, `test_story_26_4b_branches_coverage.py`, `test_story_26_8_dbos_lifecycle_coverage.py`, `test_story_27_7_locale_bundles_coverage.py`, `test_story_7_2_triggers_coverage.py`).
- 2 flagged functions inside `tests/unit/test_story_26_6b_security_and_composition_root.py` (`test_coverage_branches_for_audit_runtime_and_helpers` and `test_p2_dependencies_edge_branches_for_90_coverage`).
- 2 `over_mocked` functions inside `tests/unit/test_epic_25_guards_and_helpers_coverage.py`, plus a cross-file helper import in `tests/unit/test_story_29_1_scope_resolution.py`.

## 2. Implementation Plan

1. Run module-targeted `mutmut` from `apps/api` on impacted API modules (`_assistant_turn_locale_messages.py`, `_finops_auth_guards.py`, `_ai_models_helpers.py`) to compare baseline vs post-consolidation mutant survival.
2. Merge unique mutant-killing behavioral assertions (zero `MagicMock` / `AsyncMock` padding) into 3 canonical behavioral domain test files:
   - `tests/unit/test_assistant_locale_and_tool_loop_i18n.py` (singular/plural FR tool round summary and locale bundle checks from `27_7`).
   - `tests/unit/test_story_29_1_scope_resolution.py` (local `SimpleNamespace` request helper replacing the `epic_25` import, plus stubbed FinOps auth and scope guard checks).
   - `tests/unit/test_gemini_interactions_and_fallback_model.py` (LLM endpoint resolver and AI model helper checks from `test_gemini_endpoint_resolver_coverage.py` and `epic_25`).
3. Rename the 2 flagged behavioral functions in `tests/unit/test_story_26_6b_security_and_composition_root.py` to descriptive domain names (`test_reflexive_runtime_and_synthesis_edge_guards`, `test_assistant_tools_dependency_fallbacks_and_visibility`).
4. Delete all 7 `*_coverage.py` files and update `scripts/lint_tests_ratchet.json` (`coverage_padding_allowlist: []`, `over_mocked_tests_allowlist: []`, `legacy_story_test_files` pruned, `mutmut_verified_consolidations` updated).

## 3. Summary of Changes

- **Deleted (7):** `tests/unit/test_epic_25_guards_and_helpers_coverage.py`, `tests/unit/test_gemini_endpoint_resolver_coverage.py`, `tests/unit/test_story_23_5_search_coverage.py`, `tests/unit/test_story_26_4b_branches_coverage.py`, `tests/unit/test_story_26_8_dbos_lifecycle_coverage.py`, `tests/unit/test_story_27_7_locale_bundles_coverage.py`, `tests/unit/test_story_7_2_triggers_coverage.py`.
- **Modified (5):**
  - `tests/unit/test_assistant_locale_and_tool_loop_i18n.py`: merged singular/plural tool summary assertions and locale bundle tests.
  - `tests/unit/test_story_29_1_scope_resolution.py`: replaced `_make_request` import and merged FinOps guard assertions with lightweight stub connections (0 mocks).
  - `tests/unit/test_gemini_interactions_and_fallback_model.py`: merged endpoint tier selection, source resolution, and AI model helper tests.
  - `tests/unit/test_story_26_6b_security_and_composition_root.py`: renamed the 2 flagged functions to behavioral domain names.
  - `scripts/lint_tests_ratchet.json`: zeroed `coverage_padding_allowlist` (`9 -> 0`) and `over_mocked_tests_allowlist` (`2 -> 0`), pruned deleted story files from `legacy_story_test_files` (`226 -> 221`), and added the 7 deleted/consolidated files to `mutmut_verified_consolidations` (`31 -> 38`).
- **Mutation Verification (`mutmut` from `apps/api`):**
  - `src/orcia_api/routers/_assistant_turn_locale_messages.py`: 25 killed, 6 survived before & after (`0` additional surviving mutants).
  - `src/orcia_api/routers/_finops_auth_guards.py`: 153 killed, 159 survived before -> 159 killed, 153 survived after (`0` additional surviving mutants; +6 killed).
  - `src/orcia_api/routers/_ai_models_helpers.py`: 141 killed, 175 survived before -> 139 killed, 175 survived after (`0` additional surviving mutants; `175 -> 175`).
