---
date: 2026-12-08
story: "7"
domain: "Test Consolidation, Mutation Proof & Pytest Layer Markers (refactor)"
summary: "Consolidate 5 Story 4 unit/security and 1 PG18 duplicate clusters with fail-closed mutmut proof, split 3 deferred OPT-11 >400 L files, sync capabilities.yaml, and auto-apply pytest layer markers."
status: done
route: full
baseline_commit: "2a30c6b6746b37927b0d1db1c5011f17cdc8f839" # pragma: allowlist secret
review_loop_iteration: 0
---

# 7 (`OPT-12`) — Complete 5 Story 4 unit/security and 1 PG18 consolidations with mutmut proof and auto-apply layer markers

- **Date**: 2026-12-08
- **Story / Sprint Key**: `7` (`OPT-12`, `epic-test-estate-optimization`)
- **Capability(ies)**: `CAP-022`, `CAP-071`, `CAP-073`, `CAP-260` (plus Cluster 3 retired paths in `docs/product/capabilities.yaml`)
- **Author / Context**: Eliminate 6 Story 4 overlapping test clusters under fail-closed `run_mutmut_gate.py` proof (`0` new survivors), split 3 deferred OPT-11 `>400` L files, sync `capabilities.yaml`, and auto-attach directory-based pytest layer markers in `tests/conftest.py`. | Risk: `high`
- **Associated Commits**: Uncommitted working tree (baseline `2a30c6b6746b37927b0d1db1c5011f17cdc8f839`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `high` (`Consolidate/Delete` across 6 unit/security/PG18 overlap clusters, root `tests/conftest.py` collection hooks, `docs/product/capabilities.yaml`, and 3 deferred `>400` L file splits; requires `thorough` review and fail-closed `mutmut` proof).
**Traces:** REQ-19, REQ-20, REQ-21, INV-1, INV-2, INV-3, INV-4, INV-5, INV-6, OKR-5

**Problem:** Six Story 4 duplicate test clusters (5 unit/security + 1 PG18) and 3 deferred OPT-11 `>400` L files inflate suite maintenance and violate `R-CORE-11` (`<= 400` L), while pytest layer markers (`unit`, `security`, `contract`, `eval`, `integration`) are not auto-attached by directory in `tests/conftest.py`.

**Approach:** Add directory-based pytest layer markers with a `--collect-only` guard in `tests/conftest.py`, extend `scripts/agent_check_lib/mutmut_gate.py` with ephemeral custom-target survivor diffing, consolidate all 6 clusters and split the 3 deferred OPT-11 `>400` L files across 6 bounded `INV-6` lots (`<= 12` files/lot), and sync `capabilities.yaml` plus `pnpm site:sync`.

### 1.2 Exploration, Pre-Edit `Consolidate/Delete` Inventory & Technical Debt
#### Live-Tree Baseline Checks (Pre-Edit)
- **Pytest Markers (`pyproject.toml:261-266`):** All 5 layer markers (`unit`, `integration`, `security`, `contract`, `eval`) are registered; currently `--collect-only -m contract` and `-m eval` exit `5` (`0` items), `-m unit` collects `4`, `-m security` collects `91`, and `-m integration` collects `1`.
- **`scripts/test_budgets.json` Stale-ID Audit:** `0/20` entries in `slow_unit_test_allowlist` reference any retired, renamed, or split OPT-12 target (`test_shared_test_infra.py` has `0` entries); re-verify `0` stale IDs after edits and update in-lot if affected.
- **`Consolidate/Delete` Cluster Inventory:**
  1. **Cluster 1 — SSRF LLM mirror:** Remove duplicated 13-assert `test_pillar_8_ssrf_guard_blocks_cloud_metadata_and_allows_enterprise_local` (`L81–96`) from `tests/unit/test_assistant_agnostic_async_llm_bridge.py` (`1460 -> ~1442 L`; pre-existing length out of split scope), fold its 4 URL variants + `assistant_llm_bridge.is_safe_llm_endpoint_url` re-export check and 2 SSRF tests from `tests/unit/test_story_26_1_guards_and_ssrf_policy.py` (`276 L`) into `tests/security/test_ssrf_policy_matrix.py` (`199 -> ~298 L`), move the 2 non-SSRF tests into `tests/unit/test_assistant_workspace_guards_and_sanitization.py` (`~155 L`), and **retire** `test_story_26_1_guards_and_ssrf_policy.py`.
  2. **Cluster 2 — Webhook HMAC 3×:** Remove duplicate `test_factorized_webhook_hmac_sha256_constant_time` (`L113–121`) from `tests/unit/test_story_7_2_triggers_and_self_trigger_guard.py` (`342 -> ~332 L`); preserve distinct `test_epic_18_sources_and_codegraph_security.py` (`340 L`) and `test_story_7_2_webhook_hmac_and_self_trigger.py` (`137 L`).
  3. **Cluster 3 — Zero-embedding / empty corpus 4×:** Retire `test_story_{19_6,19_7,25_4,25_5}_*.py` (`299`, `300`, `427`, `335` L) into 4 subdomain files `<= 360 L` (`test_rag_zero_embedding_and_assistant_decoupling.py` ~335 L, `test_rag_reindexing_and_blocking.py` ~356 L, `test_ai_model_delete_guards_and_mutations.py` ~340 L, `test_assistant_llm_resolver_and_rag_guards.py` ~298 L) and update `docs/product/capabilities.yaml`.
  4. **Cluster 4 — Clean prompt / draft 4×:** Deduplicate overlapping core `FORBIDDEN_RAW_TOKENS` checks in `test_story_30_2_assistant_conversational_prompt.py` (`209 -> ~195 L`), merge `test_story_30_6_prompt_leak_and_draft_redteam.py` (`101 L`, retire) into `tests/security/test_story_26_10_assistant_security_redteam.py` (`282 -> ~365 L`), and keep `30_5` (`291 L`) and `30_6` golden (`146 L`).
  5. **Cluster 5 — Core pack loaders 3×:** Fold 4 unique parser edges from `test_story_31_3_flat_loaders_and_parser_edges.py` (`254 L`, retire) into `test_story_31_3_namespacing_and_flat_ontology.py` (`267 -> ~277 L`), merge SQL flat-loaders + agent namespacing into `test_declarative_packs_loading.py` (`113 -> ~305 L`), and keep `test_soft_pack_activation_and_preflight.py` (`295 L`).
  6. **Cluster 6 — PG18 Day-0 / Jira overlap:** Add shared `load_reset_db_first_boot_module()` in `tests/integration/_shared_pg18_seeds_fixture.py` (`199 -> ~215 L`), compact `test_e2e_reset_day0_postgres18_and_redis.py` (`459 -> ~360 L`), and deduplicate boilerplate in `test_story_24_1_jira_mcp_vsm_postgres18.py` (`385 -> ~355 L`).
- **Deferred OPT-11 `>400` L Splits (`deferred-work.md`):**
  - `tests/unit/tooling/test_shared_test_infra.py` (`563 L`) → keep Tests 1–9 (`~155 L`), split into `test_pg18_template_cloning_infra.py` (`~155 L`) and `test_shared_topology_services_and_alembic_db_infra.py` (`~285 L`).
  - `test_story_26_7_unified_turn_engine_postgres18.py` (`534 L`) & `test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` (`407 L`) → retire both into `_assistant_turn_engine_pg18_helpers.py` (`~95 L`), `test_assistant_unified_turn_engine_and_mcp_postgres18.py` (`~215 L`), `test_assistant_prompt_assembly_perf_postgres18.py` (`~125 L`), `test_multi_worker_redis_locks_outbox_hub_postgres18.py` (`~320 L`), and `tests/integration/db/test_alembic_migrations_assistant_pg18.py` (`~225 L`).

**Always:** `INV-1..INV-6`, `R-CORE-11` (`<= 400` L on newly created/split files; zero new `test_story_*` filenames), 100% assertion preservation, Lot 1 `--strict-markers` confirmation on `pyproject.toml`, pre-edit `--write-survivors` baselines before editing Lots 2–4, and `scripts/test_budgets.json` `0` stale IDs.

**Never:** Touch `OPT-13`, `apps/`, `packages/`, `<pkg>/pyproject.toml`, split `test_assistant_agnostic_async_llm_bridge.py`, chain `&&`, use `pytest --cov` with `testcontainers`, or run `git commit`.

### 1.3 Acceptance Criteria
- REQ-19: WHEN consolidating the 5 unit/security clusters and 1 PG18 overlap, `scripts/run_mutmut_gate.py` shall prove `suspicious == 0`, `killed + survived > 0`, and `0` new surviving mutants against pre-edit baselines.
- REQ-20: WHEN pytest collects `tests/` with `--strict-markers`, `tests/conftest.py` shall auto-attach `unit`, `security`, `contract`, `eval`, and `integration` by directory without triggering `ensure_seeded_test_app()` on `--collect-only`.
- REQ-21 (OKR-5): WHEN retired or split test paths update `docs/product/capabilities.yaml` and `scripts/lint_tests_ratchet.json`, `pnpm site:sync && pnpm site:check`, `scripts/lint_tests.py`, and `scripts/agent_check.py budget` shall exit `0` with `0` stale `test_budgets.json` IDs.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-19, INV-3 | Cluster `mutmut` proof | Pre-edit `--write-survivors` vs post-edit `--baseline-survivors` | `suspicious == 0`, `killed + survived > 0`, `after - before == set()` | Fail closed (`rc=1`) on new survivors |
| REQ-20 | Layer marker collection | `pytest --strict-markers --collect-only -q -m <marker>` | Exact directory suite (`contract` includes `tests/conformance/`); `collectonly` skips `ensure_seeded_test_app()` | Fail on unregistered marker or exit `5` |
| REQ-21, OKR-5 | Capabilities & ratchet sync | Retired/split paths in `capabilities.yaml` & `lint_tests_ratchet.json` | `test_capabilities_registry.py`, `lint_tests.py`, `pnpm site:sync && pnpm site:check` exit `0` | Fail on missing path or sync drift |
| INV-4, OKR-5 | Budget allowlist | `scripts/test_budgets.json` vs live unit tests | `0` stale IDs; `agent_check.py budget` exits `0` | Update allowlist in-lot if affected |
| INV-5, R-CORE-11 | Cluster 6 & OPT-11 splits | `e2e_reset`, `24_1`, `26_7`, `26_4a`, `test_shared_test_infra` | All split/compacted files `<= 360 L` preserving PG18 assertions | Fail on PG18 regression or `> 400 L` |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Lot 1 — Layer Markers, Ephemeral `mutmut` Harness & `test_shared_test_infra.py` Split (`8` files)
- [x] `tests/conftest.py` -- Auto-attach `unit`, `security`, `contract` (`contract/` + `conformance/`), `eval`, `integration` via `@pytest.hookimpl(tryfirst=True) pytest_collection_modifyitems`; guard `pytest_collection_finish` with `not session.config.option.collectonly`.
- [x] `tests/unit/tooling/test_pytest_layer_markers.py` -- Confirm all 5 markers are registered in `pyproject.toml` via `--strict-markers` and assert directory selection + `collectonly` non-boot.
- [x] `scripts/agent_check_lib/mutmut_gate.py` -- Add `--only-mutate`, `--test-path`, `--write-survivors`, and `--baseline-survivors` executing inside ephemeral `.agent_check/tmp/mutmut-*` cleaned in `finally:`.
- [x] `tests/unit/tooling/test_mutmut_gate.py` -- Unit-test custom-target workspace generation, baseline survivor diffing, and fail-closed new-survivor rejection.
- [x] `tests/unit/tooling/test_shared_test_infra.py` -- Keep Tests 1–9 (`~155 L`) and split Tests 10–16 into `test_pg18_template_cloning_infra.py` (`~155 L`) & `test_shared_topology_services_and_alembic_db_infra.py` (`~285 L`).
- [x] `tests/README.md` -- Regenerate via `.venv/bin/python scripts/generate_test_fixture_index.py`.

### 2.2 Lot 2 — Clusters 1, 2 & 5 Consolidation (`9` files)
- [x] Capture pre-edit `--write-survivors` `mutmut` baselines *before* editing Clusters 1, 2, or 5.
- [x] Cluster 1: `tests/security/test_ssrf_policy_matrix.py`, `tests/unit/test_assistant_agnostic_async_llm_bridge.py`, retire `tests/unit/test_story_26_1_guards_and_ssrf_policy.py`, create `tests/unit/test_assistant_workspace_guards_and_sanitization.py`.
- [x] Cluster 2: remove duplicate `test_factorized_webhook_hmac_sha256_constant_time` (`L113–121`) from `tests/unit/test_story_7_2_triggers_and_self_trigger_guard.py`.
- [x] Cluster 5: fold 4 parser edges into `tests/unit/packs/test_story_31_3_namespacing_and_flat_ontology.py`, merge SQL flat-loaders into `tests/unit/packs/test_declarative_packs_loading.py`, retire `tests/unit/packs/test_story_31_3_flat_loaders_and_parser_edges.py`.
- [x] Update `scripts/lint_tests_ratchet.json` and run post-edit `--baseline-survivors` (`0` new survivors).

### 2.3 Lot 3 — Cluster 3 Zero-Embedding Consolidation (`10` files)
- [x] Capture pre-edit `--write-survivors` `mutmut` baselines *before* editing Cluster 3.
- [x] Retire `test_story_{19_6,19_7,25_4,25_5}_*.py` into `test_rag_zero_embedding_and_assistant_decoupling.py`, `test_rag_reindexing_and_blocking.py`, `test_ai_model_delete_guards_and_mutations.py`, and `test_assistant_llm_resolver_and_rag_guards.py` (`<= 360 L`).
- [x] Update `scripts/lint_tests_ratchet.json`, `docs/product/capabilities.yaml`, verify `scripts/test_budgets.json` `0` stale IDs, and prove `0` new survivors via `--baseline-survivors`.

### 2.4 Lot 4 — Clusters 4 & 6 Consolidation (`8` files)
- [x] Capture pre-edit `--write-survivors` `mutmut` baselines *before* editing Clusters 4 & 6.
- [x] Cluster 4: deduplicate `tests/unit/test_story_30_2_assistant_conversational_prompt.py`; merge `tests/security/test_story_30_6_prompt_leak_and_draft_redteam.py` (retire) into `tests/security/test_story_26_10_assistant_security_redteam.py`.
- [x] Cluster 6: add `load_reset_db_first_boot_module()` to `tests/integration/_shared_pg18_seeds_fixture.py`; compact `test_e2e_reset_day0_postgres18_and_redis.py` (`<= 360 L`) & `test_story_24_1_jira_mcp_vsm_postgres18.py`.
- [x] Update `scripts/lint_tests_ratchet.json`, regenerate `tests/README.md`, and prove `0` new survivors via `--baseline-survivors`.

### 2.5 Lot 5 — Deferred OPT-11 PG18 `>400` L Splits (`10` files)
- [x] Retire `tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py` & `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` into `_assistant_turn_engine_pg18_helpers.py`, `test_assistant_unified_turn_engine_and_mcp_postgres18.py`, `test_assistant_prompt_assembly_perf_postgres18.py`, `test_multi_worker_redis_locks_outbox_hub_postgres18.py`, and `tests/integration/db/test_alembic_migrations_assistant_pg18.py`.
- [x] Update `scripts/lint_tests_ratchet.json` (`mutmut_verified_consolidations` + `legacy_story_test_files`), `docs/product/capabilities.yaml` (`CAP-022`, `CAP-071`, `CAP-073`, `CAP-260`), regenerate `tests/README.md`, and run all 4 PG18 files `--no-cov`.

### 2.6 Lot 6 — Site Sync, Thorough Review & Story Closure (`7` files)
- [x] Run `pnpm site:sync` + `pnpm site:check`, verify `scripts/test_budgets.json` + `agent_check.py budget`, remove transient `.agent_check/tmp/mutmut-*` / survivor JSON files, clear resolved OPT-11 items in `deferred-work.md`, populate TLR §3.1–§3.2 (`mutmut` table + `thorough` review triage), update plan/ticket status (`done`), and pass `agent_check.py static` + `gate --profile post-worker`.

---

## 3. Summary of Changes & Verification (Post-Implementation)

### 3.1 Delivered Consolidations, Splits & Tooling Changes (Lots 1–6)
- **Lot 1 — Layer Markers, Ephemeral `mutmut` Harness & `test_shared_test_infra.py` Split:**
  - `tests/conftest.py` (`140 L`): added `@pytest.hookimpl(tryfirst=True) pytest_collection_modifyitems` mapping `unit`, `security`, `contract` (`contract/` + `conformance/`), `eval`, `integration` by directory, and guarded `pytest_collection_finish` with `if session.config.option.collectonly: return`.
  - `tests/unit/tooling/test_pytest_layer_markers.py` (`189 L`, new): verifies `--strict-markers` registration in `pyproject.toml`, real `pytest.main --collect-only` directory filtering with `tests.conftest` hooks active (`<= 0.30s` per case), and `ensure_seeded_test_app()` non-boot.
  - `scripts/agent_check_lib/mutmut_gate.py` (`326 L`) & `scripts/agent_check_lib/_mutmut_ephemeral.py` (`190 L`, new): added repeatable `--only-mutate`, `--test-path`, `--write-survivors`, and `--baseline-survivors` running inside `.agent_check/tmp/mutmut-*` (cleaned in `finally:`) with fail-closed scope/metadata validation.
  - `tests/unit/tooling/test_mutmut_gate.py` (`397 L`): added ephemeral workspace, survivor JSON, baseline diff, invalid path/scope, and metadata mismatch unit tests.
  - Split `tests/unit/tooling/test_shared_test_infra.py` (`563 -> 151 L`) into `test_pg18_template_cloning_infra.py` (`153 L`) and `test_shared_topology_services_and_alembic_db_infra.py` (`278 L`).
- **Lot 2 — Clusters 1, 2 & 5:**
  - **Cluster 1 (SSRF LLM):** removed duplicated 13-assert SSRF test from `tests/unit/test_assistant_agnostic_async_llm_bridge.py` (`1441 L`); folded URL variants, `assistant_llm_bridge.is_safe_llm_endpoint_url` check, and 2 SSRF tests into `tests/security/test_ssrf_policy_matrix.py` (`321 L`); moved 2 workspace/sanitization tests to `tests/unit/test_assistant_workspace_guards_and_sanitization.py` (`177 L`); retired `tests/unit/test_story_26_1_guards_and_ssrf_policy.py`.
  - **Cluster 2 (Webhook HMAC):** removed duplicate `test_factorized_webhook_hmac_sha256_constant_time` from `tests/unit/test_story_7_2_triggers_and_self_trigger_guard.py` (`329 L`).
  - **Cluster 5 (Pack loaders):** folded 4 parser edges into `tests/unit/packs/test_story_31_3_namespacing_and_flat_ontology.py` (`310 L`), merged flat-loader/agent-namespacing tests into `tests/unit/packs/test_declarative_packs_loading.py` (`311 L`), retired `tests/unit/packs/test_story_31_3_flat_loaders_and_parser_edges.py`.
- **Lot 3 — Cluster 3 (Zero-Embedding 4×):**
  - Retired `test_story_{19_6_rag_blocking_and_embedding_model,19_7_rag_reindexing_and_blocking,25_4_ai_model_delete_and_reindex_empty,25_5_assistant_without_embedding_and_datasource_guard}.py` into `tests/unit/test_rag_zero_embedding_and_assistant_decoupling.py` (`337 L`), `tests/unit/test_rag_reindexing_and_blocking.py` (`351 L`), `tests/unit/test_ai_model_delete_guards_and_mutations.py` (`313 L`), and `tests/unit/test_assistant_llm_resolver_and_rag_guards.py` (`264 L`).
- **Lot 4 — Clusters 4 & 6:**
  - **Cluster 4 (Prompt / Draft):** deduplicated 6 overlapping `FORBIDDEN_RAW_TOKENS` checks in `tests/unit/test_story_30_2_assistant_conversational_prompt.py` (`205 L`); merged `tests/security/test_story_30_6_prompt_leak_and_draft_redteam.py` (retired) into `tests/security/test_story_26_10_assistant_security_redteam.py` (`376 L`).
  - **Cluster 6 (PG18 Day-0 / Jira):** added `load_script_module()` + `load_reset_db_first_boot_module()` in `tests/integration/_shared_pg18_seeds_fixture.py` (`224 L`); compacted `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py` (`459 -> 354 L`) and `tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py` (`385 -> 344 L`).
- **Lot 5 — Deferred OPT-11 PG18 Splits:**
  - Retired `test_story_26_7_unified_turn_engine_postgres18.py` (`534 L`) and `test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` (`407 L`) into `tests/integration/api/_assistant_turn_engine_pg18_helpers.py` (`145 L`), `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` (`196 L`), `tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py` (`108 L`), `tests/integration/api/test_multi_worker_redis_locks_outbox_hub_postgres18.py` (`318 L`), and `tests/integration/db/test_alembic_migrations_assistant_pg18.py` (`195 L`).
- **Lot 6 — Governance, Ratchet & Catalog Sync:**
  - Updated `docs/product/capabilities.yaml` for all retired/split paths; regenerated `tests/README.md`; pruned `scripts/lint_tests_ratchet.json` (`legacy_story_test_files`: `221 -> 212`; `mutmut_verified_consolidations`: exact `10` uncommitted entries required by `check_removed_assertions`); updated `tests/unit/tooling/test_lint_tests_ratchet.py` (`404 L`) for the pre-merge `10`-entry count; cleared resolved OPT-11 item in `deferred-work.md` and recorded post-merge `OPT-13` cleanup note.

### 3.2 Verification Evidence (`mutmut`, Layer Markers, Gates & Thorough Review Triage)

#### Mutation Proof (`scripts/run_mutmut_gate.py`)
| Cluster / Target | Package & Modules | Pre-Edit (`killed/survived/suspicious`) | Post-Edit (`killed/survived/suspicious`) | Score | New Survivors |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **C1-core** | `packages/orcia-core`: `ssrf_guard.py`, `ssrf_policy.py` | `190 / 182 / 0` | `190 / 182 / 0` | `51.1%` | `0` (`PASS`) |
| **C1-api** | `apps/api`: `assistant_llm_bridge.py` | `192 / 55 / 0` | `192 / 55 / 0` | `77.7%` | `0` (`PASS`) |
| **C2-core** | `packages/orcia-core`: `webhook_security.py` | `40 / 2 / 0` | `40 / 2 / 0` | `95.2%` | `0` (`PASS`) |
| **C5-core** | `packages/orcia-core`: `loader.py`, `namespacing.py`, `_sql_pack_flat_loaders.py` | `395 / 303 / 0` | `395 / 303 / 0` | `56.6%` | `0` (`PASS`) |
| **C3-core** | `packages/orcia-core`: `hybrid_rag_service.py`, `indexer_and_rrf.py`, `two_speed_search.py`, `reindex.py`, `sql_reindex_jobs.py`, `_sql_ai_model_delete_guards.py` | `301 / 337 / 0` | `301 / 337 / 0` | `47.2%` | `0` (`PASS`) |
| **C3-api** | `apps/api`: `_rag_availability_guards.py`, `assistant_llm_resolver.py` | `156 / 118 / 0` | `156 / 118 / 0` | `56.9%` | `0` (`PASS`) |
| **C4-core** | `packages/orcia-core`: `assistant_citations_and_v5_guard.py`, `assistant_prompt_builder.py` | `128 / 129 / 0` | `128 / 129 / 0` | `49.8%` | `0` (`PASS`) |
| **C4-api** | `apps/api`: `assistant_llm_prompts.py`, `_assistant_prompt_sanitization.py` | `73 / 125 / 0` | `73 / 125 / 0` | `36.9%` | `0` (`PASS`) |
| **C6-core** | `packages/orcia-core`: `mcp_server.py` | `195 / 86 / 0` | `195 / 86 / 0` | `69.4%` | `0` (`PASS`) |
| **C6-api** | `apps/api`: `jira_and_mcp.py` | `4 / 5 / 0` | `4 / 5 / 0` | `44.4%` | `0` (`PASS`) |

#### Layer Marker Collection (`--strict-markers --collect-only`)
- `-m unit`: `240` files, `1601` items (`exit 0`)
- `-m security`: `30` files, `259` items (`exit 0`)
- `-m contract`: `3` files, `9` items (`exit 0`, covers `tests/contract/` + `tests/conformance/`)
- `-m eval`: `8` files, `58` items (`exit 0`)
- `-m integration`: `99` files, `138` items (`exit 0`)

#### Full Suite & Gate Verdicts (Post-Final Edit)
- `.venv/bin/pytest tests/unit tests/security tests/evals --no-cov -n auto --dist loadfile -q`: `PASS` (`exit 0`, `100%`)
- `.venv/bin/pytest tests/integration/test_e2e_reset_day0_postgres18_and_redis.py tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py tests/integration/api/test_multi_worker_redis_locks_outbox_hub_postgres18.py tests/integration/db/test_alembic_migrations_assistant_pg18.py --no-cov -m "" -q`: `PASS` (`8 passed`, `exit 0`)
- `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations` (`consolidations=10`, `story_files=212`, `test_loc=179648`, `prod_loc=285019`, `ratio=0.63`)
- `.venv/bin/python scripts/generate_test_fixture_index.py --check`: `PASS [fixture-index]: tests/README.md is up to date`
- `.venv/bin/python scripts/agent_check.py budget`: `PASS [budget]: raw unit<=120s (70.91s), esc<=45s (26.34s), unit_test<=1.0s in 97.26s` (`0` stale `test_budgets.json` IDs)
- `.venv/bin/python scripts/agent_check.py static`: `PASS [static]: 15 gates in 48.16s`
- `.venv/bin/python scripts/agent_check.py gate --profile post-fixer`: `PASS [gate:post-fixer]: 7/7 checks` (`ruff-check`, `ruff-format`, `mypy --strict`, `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`, `site-check`)
- `pnpm site:sync && pnpm site:check` (run separately): `PASS` (`66/66` live capabilities, `63/63` E2E, `20/20` UJ)

#### Thorough Review Triage (`edge-case-hunter`, `verification-gap`, `arch-orcia`)
- **Critical / High:** `0`
- **Medium:** `1` (`verification-gap`: `REQ-20` real-`conftest` `--collect-only` testing) -> **Patched** in `tests/unit/tooling/test_pytest_layer_markers.py` (isolated `tmp_path` mini-repo importing real `tests.conftest` hooks, `0.18s–0.30s` per test).
- **Low:** `6` total (`edge-case-hunter` empty/nonexistent `--test-path` and incomplete scope -> **Patched** in `_mutmut_ephemeral.py`; `arch-orcia` baseline `package`/`only_mutate` metadata check -> **Patched** in `_mutmut_ephemeral.py` + `mutmut_gate.py`; Cluster 4 unit-vs-eval marker trade-off -> **Verified safe / rejected** as 6 tokens are enforced in `test_story_30_6_assistant_clean_prompt_golden.py` and `mutmut` showed `0` new survivors; `arch-orcia` pre-merge `mutmut_verified_consolidations` ratchet deferral -> **Deferred** in `deferred-work.md` for `OPT-13` post-merge cleanup).
