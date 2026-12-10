# Tech Lead Report — Story 34.3b1: `mutmut`-Verified Inter-Story Duplicates Part 1

## 1. Needs Analysis

Story 34.3b1 eliminates verified inter-story test redundancies across three domains while holding `mutmut` mutation scores `>=` baseline and reducing the `over_mocked_tests_allowlist` ratchet by `1`:

1. **`org_units` RBAC overlap (`20.1` + `25.2`):**
   - `tests/security/test_story_20_1_delegation_and_audit_isolation.py` and `tests/unit/test_story_25_2_org_units_read_access.py` duplicate non-delegated read-only `/api/v1/org-units` + `403` mutation checks alongside `org_units` invite/cross-BU isolation tests.
   - Consolidate all `org_units` RBAC assertions into canonical `tests/security/test_org_units_rbac.py` while keeping IAM account RBAC assertions in `test_story_20_1_delegation_and_audit_isolation.py` and deleting redundant `test_story_25_2_org_units_read_access.py`.
2. **APM Hooks & Archive Security overlap (`31.1` + `31.7`):**
   - `tests/unit/packs/test_story_31_1_security_and_starlark_dos.py` tests zip-slip/symlink/executable-hook/YAML-hook rejection directly on `ApmPackCodec.decode_zip_bytes`, duplicating `tests/security/test_story_31_7_packs_red_team_security.py` (which exercises `ApmPackCodec().decode_zip_bytes` through `POST /api/v1/packs/import`).
   - Merge all unique zip-slip (`agents/../../etc/passwd`, `C:\temp\evil.yaml`), extension/magic-byte (`.js`, `.wasm`, `.rb`, `.php`, `#!`, `\x7fELF`, `.apm/hooks/*`, `hooks/*`), and forbidden YAML hook key (`hooks`, `lifecycle_hooks`, `pre_install`, `post_install`, `scripts`, `shell`, `exec`) vectors into `test_story_31_7_packs_red_team_security.py`, keeping unique Starlark/YAML-bomb/entry-limit/error-catalog tests in `test_story_31_1_security_and_starlark_dos.py`.
3. **Zero-Embedding, Empty-Corpus & `over_mocked` (`19.6` + `25.5` + `19.7` + `25.4`):**
   - Merge `test_story_25_5`'s `RagReindexInProgressError` + folder/thread/SSE assertions into canonical `test_story_19_6_rag_blocking_and_embedding_model.py`, removing the duplicate route test from `test_story_25_5_assistant_without_embedding_and_datasource_guard.py`.
   - Merge `test_story_25_4`'s `indexed_chunks_count == 0` / `indexed_documents_count == 0` `/reindex-status` assertions into canonical `test_story_19_7_rag_reindexing_and_blocking.py`.
   - Refactor `test_rag_reindex_failed_check_and_exception_recovery` in `test_story_25_4_ai_model_delete_and_reindex_empty.py` from `12` mocks to `<= 4` mocks (using `FakeDeterministicEmbeddingAdapter` and `SimpleNamespace`) so it drops out of `over_mocked_tests_allowlist`.

## 2. Implementation Plan

1. **Baseline Verification & Mutation Capture:** Run targeted `pytest`, `lint_tests.py`, and module-scoped `mutmut` on `_org_units_helpers.py`, `_packs_scope_guards.py` / `_apm_security_guards.py`, and `rag/reindex.py` before edits.
2. **Consolidation Edits:**
   - Create `tests/security/test_org_units_rbac.py`; trim `org_units` tests from `test_story_20_1_delegation_and_audit_isolation.py`; remove `tests/unit/test_story_25_2_org_units_read_access.py`.
   - Extend `tests/security/test_story_31_7_packs_red_team_security.py`; trim duplicate archive/hook tests from `tests/unit/packs/test_story_31_1_security_and_starlark_dos.py`.
   - Extend `tests/unit/test_story_19_6_rag_blocking_and_embedding_model.py` and `tests/unit/test_story_19_7_rag_reindexing_and_blocking.py`; trim duplicates from `test_story_25_5` and `test_story_25_4`; de-mock `test_rag_reindex_failed_check_and_exception_recovery` in `test_story_25_4`.
3. **Ratchet & Post-Edit Verification:**
   - Update `scripts/lint_tests_ratchet.json` (`mutmut_verified_consolidations`, `legacy_story_test_files`, `over_mocked_tests_allowlist` `-1`).
   - Re-run module-targeted `mutmut` to verify `0` additional surviving mutants, clean `mutants/`, run `ruff check`, Story `34.3b1` verification `pytest`, and `scripts/lint_tests.py`.

## 3. Summary of Changes

- **`org_units` RBAC Consolidation:**
  - Created `tests/security/test_org_units_rbac.py` combining privilege-escalation, cross-BU/TEAM_LEAD isolation, non-delegated read-only (`contrib`, `observer`, `onto`, `secops`, `nadia`, `rssi`), and `READ_ONLY_OBSERVER` header assertions.
  - Trimmed the 3 duplicated `org_units` tests from `tests/security/test_story_20_1_delegation_and_audit_isolation.py` (preserving its IAM accounts isolation suite) and deleted redundant `tests/unit/test_story_25_2_org_units_read_access.py`.
- **APM Hooks & Archive Security Consolidation:**
  - Merged all zip-slip (`../evil.md`, `agents/../../etc/passwd`, `/etc/passwd`, `C:\temp\evil.yaml`), symlink, extension/magic-byte (11 vectors), and forbidden YAML hook key (7 vectors) checks into `tests/security/test_story_31_7_packs_red_team_security.py`.
  - Removed the 3 duplicated archive/hook tests from `tests/unit/packs/test_story_31_1_security_and_starlark_dos.py`.
- **Zero-Embedding, Empty-Corpus & `over_mocked` Resolution:**
  - Extended `tests/unit/test_story_19_6_rag_blocking_and_embedding_model.py` with `RagReindexInProgressError` + folder/thread/SSE assertions and removed the duplicate route test from `tests/unit/test_story_25_5_assistant_without_embedding_and_datasource_guard.py`.
  - Extended `tests/unit/test_story_19_7_rag_reindexing_and_blocking.py` with `indexed_chunks_count == 0` / `indexed_documents_count == 0` `/reindex-status` assertions and removed `test_reindex_status_endpoint_exposes_zero_counts_on_empty_corpus` from `tests/unit/test_story_25_4_ai_model_delete_and_reindex_empty.py`.
  - Refactored `test_rag_reindex_failed_check_and_exception_recovery` in `tests/unit/test_story_25_4_ai_model_delete_and_reindex_empty.py` from `12` mocks to `4` mocks using `SimpleNamespace` and `FakeDeterministicEmbeddingAdapter`.
- **Ratchet & `mutmut` Verification:**
  - `_org_units_helpers.py` + `_org_units_delegation_helpers.py`: `172 killed / 206 survived` -> `172 killed / 206 survived` (`0` new survivors).
  - `_packs_scope_guards.py`: `61 killed / 49 survived` -> `61 killed / 49 survived` (`0` new survivors).
  - `_apm_security_guards.py`: `88 killed / 54 survived` -> `88 killed / 54 survived` (`0` new survivors).
  - `orcia_core/rag/reindex.py`: `17 killed / 45 survived` -> `17 killed / 45 survived` (`0` new survivors).
  - Updated `scripts/lint_tests_ratchet.json`: `over_mocked` `5 -> 4`, `story_files` `236 -> 235`, `consolidations` `0 -> 5`, `test_loc` `169882 -> 169811`.
