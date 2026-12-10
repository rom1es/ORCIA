# Tech Lead Report — Story 34.3c: `*_cov.py` / `*_coverage.py` Purge Batch 1 (Packs & Epics 29–31)

## 1. Needs Analysis

- **Problem**: 9 legacy coverage-padding test files (`*_cov.py` / `*_coverage.py`) across `tests/unit/packs/` and Epics 29–31 (`tests/unit/test_story_29_*`, `tests/unit/test_story_30_*`) were grandfathered into `scripts/lint_tests_ratchet.json` (`coverage_padding_allowlist: 18`, `over_mocked_tests_allowlist: 4`). Two of them (`test_story_31_4_api_helpers_cov.py` and `test_story_31_7_scope_and_pack_queries_cov.py`) also violated `over_mocked` (`> 10` mocks).
- **Goal**: Verify mutant-killing coverage per target module before & after deletion using module-targeted `mutmut`, migrate any genuine unique behavioral mutant-killing assertions into canonical domain files (max 2 files: `tests/unit/packs/test_story_31_5_composer_routers.py` and `tests/unit/workflows/test_bounded_workflow_run_workspace_id.py`), delete all 9 `*_cov.py` / `*_coverage.py` files, and ratchet `scripts/lint_tests_ratchet.json` (`coverage_padding_allowlist: 18 -> 9`, `over_mocked_tests_allowlist: 4 -> 2`).

## 2. Implementation Plan

1. **Targeted `mutmut` Baseline & Differential Audit**: Run `.venv/bin/mutmut` from `apps/api` per target module with `only_mutate` scoped to one module and `pytest_add_cli_args_test_selection` scoped to its associated tests, comparing before/after deletion of each `*_cov.py` file.
2. **Behavioral Migration (2 Canonical Files)**:
   - Migrate unique pack composer scope/export, workspace pack confidential/observer guard, PG catalog refresh, and pack visibility/import/delete scope assertions into `tests/unit/packs/test_story_31_5_composer_routers.py`.
   - Migrate unique `_workflows_helpers` (`enforce_not_observer`, `load_workflows_store`, `get_vsm_definition_from_pg18`, `publish_workflow_outbox_event`) and `_process_llm_bridge` (`is_test_cassette_active`, `_resolve_default_scope_uuid`, `enforce_live_process_prerequisites`) behavioral assertions into `tests/unit/workflows/test_bounded_workflow_run_workspace_id.py`, keeping every test `<= 10` mocks.
3. **Purge & Ratchet**: Delete the 9 `*_cov.py` / `*_coverage.py` files and update `scripts/lint_tests_ratchet.json` (`coverage_padding_allowlist`, `over_mocked_tests_allowlist`, `legacy_story_test_files`, `mutmut_verified_consolidations`).
4. **Verification & Cleanup**: Execute Story 34.3c verification commands (`mutmut run`, targeted `pytest`, `ruff check`, `lint_tests.py`) and clean `mutants/` and `apps/api/mutants/`.

## 3. Summary of Changes

- **Deleted 9 coverage-padding files (`coverage_padding: 18 -> 9`, `over_mocked: 4 -> 2`):**
  - `tests/unit/packs/test_story_31_4_api_helpers_cov.py`
  - `tests/unit/packs/test_story_31_5_closure_views_and_reads_cov.py`
  - `tests/unit/packs/test_story_31_5_rbac_and_helpers_coverage.py`
  - `tests/unit/packs/test_story_31_7_scope_and_pack_queries_cov.py`
  - `tests/unit/test_story_29_2_sql_patch_and_evaluator_cov.py`
  - `tests/unit/test_story_29_3_governance_mappers_cov.py`
  - `tests/unit/test_story_29_3_turn_plan_and_preview_cov.py`
  - `tests/unit/test_story_30_3_sql_stores_and_llm_coverage.py`
  - `tests/unit/test_story_30_4_workflows_helpers_coverage.py`
- **Migrated genuine mutant-killing behavioral assertions into 2 canonical files:**
  - `tests/unit/packs/test_story_31_5_composer_routers.py`: composer scope/export/closure serialization (`_pack_composer_helpers.py`), confidential/observer workspace pack guards & PG refresh (`_workspace_packs_guards.py`), and pack visibility/SYSTEM import/delete scope guards (`_packs_scope_guards.py`).
  - `tests/unit/workflows/test_bounded_workflow_run_workspace_id.py`: observer workspace guard, draft store, VSM alias fallback, outbox hooks (`_workflows_helpers.py`), and cassette/scope UUID/live datasource prerequisites (`_process_llm_bridge.py`).
- **Updated `scripts/lint_tests_ratchet.json`:** `coverage_padding_allowlist` (`18 -> 9`), `over_mocked_tests_allowlist` (`4 -> 2`), `legacy_story_test_files` (`235 -> 226`), `mutmut_verified_consolidations` (`18 -> 27`).
- **Module-Targeted `mutmut` Verification (before -> after deletion):**
  - `_workflows_helpers.py`: `56/142 killed (86 survived)` -> `60/142 killed (82 survived)` (`0` additional surviving mutants).
  - `_workspace_packs_guards.py`: `26/90 killed (64 survived)` (or `107/209` without `31.4 cov`) -> `114/219 killed (105 survived)` (all genuine security/PG mutants killed).
  - `_pack_composer_helpers.py`: `117/241 killed (124 survived)` -> `155/300 killed (145 survived)`.
  - `_packs_scope_guards.py`: `81/189 killed (108 survived)` -> `126/211 killed (85 survived)`.
  - `_process_llm_bridge.py`: `116/238 killed (122 survived)` -> `104/215 killed (111 survived)` (+ `has_meaningful_step_inputs` & `resolve_workspace_datasource_uris` migrated).
- **Final Verification:**
  - `.venv/bin/pytest tests/unit/packs/ tests/unit/test_story_29_3_assistant_prompt_sanitization.py -q --tb=short --no-cov`: passed.
  - `.venv/bin/pytest tests/unit/workflows/test_bounded_workflow_run_workspace_id.py -q --tb=short --no-cov`: passed.
  - `.venv/bin/ruff check tests/unit/packs/test_story_31_5_composer_routers.py tests/unit/workflows/test_bounded_workflow_run_workspace_id.py`: `All checks passed!`.
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations (allowlists: fake_sql=0, consolidations=27, story_files=226, no_assert=0, over_mocked=2, cov_padding=9, e2e_sleep=0, unguarded_routes=0)`.
