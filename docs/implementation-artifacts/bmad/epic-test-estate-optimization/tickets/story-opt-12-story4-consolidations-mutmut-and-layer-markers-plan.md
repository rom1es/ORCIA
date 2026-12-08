---
title: 'OPT-12: Complete 5 Story 4 unit/security and 1 PG18 consolidations with mutmut proof and auto-apply layer markers'
type: refactor
ticket: '7'
created: '2026-12-08'
status: done
baseline_revision: '2a30c6b6746b37927b0d1db1c5011f17cdc8f839'  # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 0
context:
  - tests/conftest.py
  - tests/security/test_ssrf_policy_matrix.py
  - tests/integration/test_e2e_reset_day0_postgres18_and_redis.py
  - tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py
  - scripts/run_mutmut_gate.py
  - scripts/agent_check_lib/mutmut_gate.py
  - scripts/lint_tests_ratchet.json
  - scripts/test_budgets.json
  - docs/product/capabilities.yaml
  - docs/implementation-artifacts/bmad/epic-test-estate-optimization/deferred-work.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-19, REQ-20, REQ-21, INV-1, INV-2, INV-3, INV-4, INV-5, INV-6, OKR-5

**Problem:** Six Story 4 duplicate test clusters (5 unit/security + 1 PG18) plus 3 deferred OPT-11 `>400` L files inflate maintenance and file size (`>400` L `R-CORE-11`), while pytest layer markers (`unit`, `security`, `contract`, `eval`, `integration`) are not auto-attached by directory in `tests/conftest.py`.

**Approach:** Add directory-based pytest layer markers with a `--collect-only` guard in `tests/conftest.py`, extend `scripts/agent_check_lib/mutmut_gate.py` with ephemeral custom-target survivor diffing, consolidate all 6 clusters and split the 3 deferred OPT-11 `>400` L files across 6 bounded `INV-6` lots (`<= 12` files/lot), and sync `capabilities.yaml` plus `pnpm site:sync`.

## Boundaries & Constraints

**Always:**
- `INV-1`, `INV-2` (`coverage run --parallel-mode --branch -m pytest --no-cov`), `INV-3` (fail-closed `scripts/run_mutmut_gate.py`: `suspicious == 0`, `killed + survived > 0`, `0` new surviving mutants), `INV-4` (`scripts/lint_tests.py` zero silent assertion drops), `INV-5` (real PG18 catalog/row checks), `INV-6` (`<= 12` modified files per lot), `R-CORE-11` (`<= 400` L on newly created/split files; zero new `test_story_*` filenames).
- Preserve 100% of distinct assertions and behavioral coverage across all consolidations and splits.
- Confirm in Lot 1 that all 5 layer markers (`unit`, `security`, `contract`, `eval`, `integration`) are registered in `pyproject.toml` under `--strict-markers`.
- Capture the pre-edit `--write-survivors` `mutmut` baseline *before* editing each cluster in Lots 2–4, then compare `--baseline-survivors` post-edit.
- Verify `scripts/test_budgets.json` `slow_unit_test_allowlist` contains `0` stale IDs (`0/20` current entries overlap retired/renamed/split targets) and update it in the relevant lot if any entry is affected.

**Never:**
- Never touch `OPT-13` (Tier-1 coverage ratchets, `docs/testing-strategy.md`), production code or `<pkg>/pyproject.toml` under `apps/` or `packages/`, split pre-existing `tests/unit/test_assistant_agnostic_async_llm_bridge.py` (`1460 L`), chain commands with `&&`, use `pytest --cov` with `testcontainers`, or run `git commit` without explicit user instruction.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-19, INV-3 | Cluster consolidation `mutmut` proof | Pre-edit `--write-survivors` JSON vs post-edit `--baseline-survivors` on exercised modules | `suspicious == 0`, `killed + survived > 0`, `after - before == set()` | Fail closed (`rc=1`) if any new survivor or `suspicious > 0` |
| REQ-20 | Directory-based pytest layer markers | `.venv/bin/pytest --strict-markers --collect-only -q -m <marker>` for 5 layers | Exact directory suites selected (`contract` includes `tests/conformance/`); `collectonly` skips `ensure_seeded_test_app()` | Fail on unregistered marker or 0-item exit `5` |
| REQ-21, OKR-5 | Capabilities & lint sync | Retired/renamed test paths in `capabilities.yaml` & `scripts/lint_tests_ratchet.json` | `test_capabilities_registry.py`, `scripts/lint_tests.py`, and `pnpm site:sync && pnpm site:check` exit `0` | Fail if any declared path is missing or out of sync |
| INV-4, OKR-5 | Budget allowlist integrity | `scripts/test_budgets.json` vs live unit tests after renames/splits | `0` stale `slow_unit_test_allowlist` IDs; `agent_check.py budget` exits `0` | Update allowlist in-lot if any entry ID changes |
| INV-5, R-CORE-11 | Cluster 6 & OPT-11 PG18 splits | `test_e2e_reset_day0_*`, `24_1`, `26_7`, `26_4a`, `test_shared_test_infra.py` | Split/compacted files all `<= 360 L` preserving all PG18 catalog/row/Redis/DBOS checks | Fail if any PG18 test regresses or file stays `> 400 L` |

</frozen-after-approval>

## Code Map

- `pyproject.toml:261-266` -- Already registers `unit`, `integration`, `security`, `contract`, `eval` markers; verify via `--strict-markers` in Lot 1.
- `tests/conftest.py` (111 L) -- Add `@pytest.hookimpl(tryfirst=True) pytest_collection_modifyitems` directory marker mapping; guard `pytest_collection_finish` with `not session.config.option.collectonly`.
- `scripts/agent_check_lib/mutmut_gate.py` (213 L) & `scripts/run_mutmut_gate.py` -- Add optional `--only-mutate`, `--test-path`, `--write-survivors`, `--baseline-survivors` running inside ephemeral `.agent_check/tmp/mutmut-*` (cleaned in `finally:`) without touching `<pkg>/pyproject.toml`.
- `scripts/test_budgets.json` -- Live check confirmed `0/20` `slow_unit_test_allowlist` entries overlap OPT-12 retired/split targets; re-verify `0` stale IDs after edits.
- `scripts/lint_tests_lib/diff_and_routes.py:161-166` -- Matches deleted-file assertions per parent directory; Lot 5 cross-dir `api/` -> `db/` Alembic moves require `mutmut_verified_consolidations` entries in `scripts/lint_tests_ratchet.json`.
- `tests/integration/db/test_alembic_migrations_assistant_pg18.py` -- Combines `26_4a` & `26_7` Alembic reversibility tests (~225 L) and opts into `scripts/agent_check_lib/impact.py:242` migration selection.
- **Cluster targets:**
  - C1 (SSRF): `test_assistant_agnostic_async_llm_bridge.py` (L81–96) + `test_story_26_1_guards_and_ssrf_policy.py` (retire) -> `tests/security/test_ssrf_policy_matrix.py` (~298 L) + `tests/unit/test_assistant_workspace_guards_and_sanitization.py` (~155 L). `mutmut`: `ssrf_guard.py`, `ssrf_policy.py`, `assistant_llm_bridge.py`.
  - C2 (Webhook HMAC): remove `test_factorized_webhook_hmac_sha256_constant_time` (L113–121) in `test_story_7_2_triggers_and_self_trigger_guard.py` (~332 L); keep `test_epic_18_sources_and_codegraph_security.py` (340 L) & `test_story_7_2_webhook_hmac_and_self_trigger.py` (137 L). `mutmut`: `webhook_security.py`.
  - C3 (Zero-embedding 4x): retire `test_story_{19_6,19_7,25_4,25_5}_*.py` -> `test_rag_zero_embedding_and_assistant_decoupling.py` (~335 L), `test_rag_reindexing_and_blocking.py` (~356 L), `test_ai_model_delete_guards_and_mutations.py` (~340 L, fixes 427 L), `test_assistant_llm_resolver_and_rag_guards.py` (~298 L). `mutmut`: `hybrid_rag_service.py`, `indexer_and_rrf.py`, `two_speed_search.py`, `reindex.py`, `sql_reindex_jobs.py`, `_sql_ai_model_delete_guards.py`, `_rag_availability_guards.py`, `assistant_llm_resolver.py`.
  - C4 (Clean prompt/draft 4x): deduplicate core `FORBIDDEN_RAW_TOKENS` in `test_story_30_2_assistant_conversational_prompt.py` (~195 L); merge `test_story_30_6_prompt_leak_and_draft_redteam.py` (retire) into `test_story_26_10_assistant_security_redteam.py` (~365 L); keep `30_5` (291 L) & `30_6` golden (146 L). `mutmut`: `assistant_citations_and_v5_guard.py`, `assistant_prompt_builder.py`, `assistant_llm_prompts.py`, `_assistant_prompt_sanitization.py`.
  - C5 (Pack loaders 3x): fold 4 parser edges into `test_story_31_3_namespacing_and_flat_ontology.py` (~277 L); merge `test_story_31_3_flat_loaders_and_parser_edges.py` (retire) SQL flat-loaders into `test_declarative_packs_loading.py` (~305 L); keep `test_soft_pack_activation_and_preflight.py` (295 L). `mutmut`: `packs/loader.py`, `packs/namespacing.py`, `_sql_pack_flat_loaders.py`.
  - C6 (PG18 Day-0/Jira): add `load_reset_db_first_boot_module()` in `tests/integration/_shared_pg18_seeds_fixture.py` (~215 L); compact `test_e2e_reset_day0_postgres18_and_redis.py` (459 -> ~360 L); deduplicate boilerplate in `test_story_24_1_jira_mcp_vsm_postgres18.py` (~355 L). `mutmut`: `mcp_server.py`, `jira_and_mcp.py`.
- **OPT-11 Deferred Splits (`<= 350 L`):** `test_shared_test_infra.py` (keep Tests 1–9 ~155 L + `test_pg18_template_cloning_infra.py` ~155 L + `test_shared_topology_services_and_alembic_db_infra.py` ~285 L); retire `26_7` (534 L) & `26_4a` (407 L) -> `_assistant_turn_engine_pg18_helpers.py` (~95 L), `test_assistant_unified_turn_engine_and_mcp_postgres18.py` (~215 L), `test_assistant_prompt_assembly_perf_postgres18.py` (~125 L), `test_multi_worker_redis_locks_outbox_hub_postgres18.py` (~320 L), `tests/integration/db/test_alembic_migrations_assistant_pg18.py` (~225 L).

## Tasks & Acceptance

**Execution (`INV-6` <= 12 files/lot):**
- [x] **Lot 1 (`8` files):** Add auto layer markers + `collectonly` guard in `tests/conftest.py`; verify all 5 markers registered in `pyproject.toml` with `--strict-markers` in new `tests/unit/tooling/test_pytest_layer_markers.py`; add ephemeral `--only-mutate`/`--test-path`/`--write-survivors`/`--baseline-survivors` to `scripts/agent_check_lib/mutmut_gate.py` + `tests/unit/tooling/test_mutmut_gate.py`; split `tests/unit/tooling/test_shared_test_infra.py` into 3 files (`<= 285 L`); regenerate `tests/README.md`.
- [x] **Lot 2 (`9` files):** Capture pre-edit `--write-survivors` baselines *before* editing Clusters 1, 2 & 5; consolidate Cluster 1 (`test_ssrf_policy_matrix.py`, `test_assistant_agnostic_async_llm_bridge.py`, retire `test_story_26_1_guards_and_ssrf_policy.py`, create `test_assistant_workspace_guards_and_sanitization.py`), Cluster 2 (`test_story_7_2_triggers_and_self_trigger_guard.py`), and Cluster 5 (`test_declarative_packs_loading.py`, `test_story_31_3_namespacing_and_flat_ontology.py`, retire `test_story_31_3_flat_loaders_and_parser_edges.py`); update `scripts/lint_tests_ratchet.json`; prove `0` new survivors with `--baseline-survivors`.
- [x] **Lot 3 (`10` files):** Capture pre-edit `--write-survivors` baselines *before* editing Cluster 3; retire `test_story_{19_6,19_7,25_4,25_5}_*.py` into the 4 subdomain unit files (`<= 360 L`); update `scripts/lint_tests_ratchet.json` & `docs/product/capabilities.yaml`; verify `scripts/test_budgets.json` `0` stale IDs; prove `0` new survivors with `--baseline-survivors`.
- [x] **Lot 4 (`8` files):** Capture pre-edit `--write-survivors` baselines *before* editing Clusters 4 & 6; deduplicate `test_story_30_2_assistant_conversational_prompt.py`; merge `test_story_30_6_prompt_leak_and_draft_redteam.py` (retire) into `test_story_26_10_assistant_security_redteam.py`; compact Cluster 6 via `_shared_pg18_seeds_fixture.py`, `test_e2e_reset_day0_postgres18_and_redis.py` (`<= 360 L`), `test_story_24_1_jira_mcp_vsm_postgres18.py`; update `scripts/lint_tests_ratchet.json` & `tests/README.md`; prove `0` new survivors (`mcp_server.py`, `jira_and_mcp.py`, prompt modules).
- [x] **Lot 5 (`10` files):** Split `test_story_26_7_unified_turn_engine_postgres18.py` & `test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` into `_assistant_turn_engine_pg18_helpers.py`, `test_assistant_unified_turn_engine_and_mcp_postgres18.py`, `test_assistant_prompt_assembly_perf_postgres18.py`, `test_multi_worker_redis_locks_outbox_hub_postgres18.py`, and `tests/integration/db/test_alembic_migrations_assistant_pg18.py` (`<= 320 L`); update `scripts/lint_tests_ratchet.json`, `docs/product/capabilities.yaml`, and `tests/README.md`; run PG18 `--no-cov` suite.
- [x] **Lot 6 (`7` files):** Run `pnpm site:sync` + `pnpm site:check`, verify `scripts/test_budgets.json` + `agent_check.py budget`, remove transient `.agent_check/tmp/mutmut-*` / survivor JSON files, clear resolved `OPT-11` entries from `deferred-work.md`, populate TLR §3.1–§3.2 (`mutmut` tables + `thorough` review triage), update plan status (`done`) and `tickets.py` status, and run `agent_check.py static` + `gate --profile post-worker`.

**Acceptance Criteria:**
- REQ-19: WHEN consolidating the 5 unit/security clusters and 1 PG18 overlap, `scripts/run_mutmut_gate.py` shall prove `suspicious == 0`, `killed + survived > 0`, and `0` new surviving mutants against pre-edit baselines.
- REQ-20: WHEN pytest collects `tests/` with `--strict-markers`, `tests/conftest.py` shall auto-attach `unit`, `security`, `contract`, `eval`, and `integration` by directory without triggering `ensure_seeded_test_app()` on `--collect-only`.
- REQ-21 (OKR-5): WHEN retired or split test paths update `docs/product/capabilities.yaml` and `scripts/lint_tests_ratchet.json`, `pnpm site:sync && pnpm site:check`, `scripts/lint_tests.py`, and `scripts/agent_check.py budget` shall exit `0` with `0` stale `test_budgets.json` IDs.

## Implementation Notes

- Executed across Lots 1–6 (`<= 12` files per lot). Split ephemeral `mutmut` workspace staging and survivor report I/O into `scripts/agent_check_lib/_mutmut_ephemeral.py` (`190 L`) to keep `mutmut_gate.py` (`326 L`) under `400 L`.
- Pruned `scripts/lint_tests_ratchet.json` `mutmut_verified_consolidations` down to the exact `10` uncommitted entries required by `check_removed_assertions` (while `no git commit` is active) and updated `tests/unit/tooling/test_lint_tests_ratchet.py` (`404 L`) + `deferred-work.md` for post-merge `OPT-13` cleanup back to `[]`.
- Fixed 13 pre-existing/merged `mypy --strict` issues across 5 consolidated test files via a stateless fixer (`657c9f87`), and resolved `thorough` review findings via stateless fixers (`36f61f75`, `9ee7db20`).

## Plan Change Log

- **Post-Lot 3 (`test_lint_tests_ratchet.py`):** Because OPT-12 remains uncommitted (`no git commit`), `mutmut_verified_consolidations` holds the exact `10` files required by `check_removed_assertions`; `test_lint_tests_ratchet.py` was updated to assert exact count `== 10` and `"tests/security/test_api_security_baseline.py" not in consolidations`, with post-merge clearing to `[]` deferred to `OPT-13` in `deferred-work.md`.
- **Post-Review (`test_pytest_layer_markers.py` budget):** Switched real `pytest.main --collect-only` integration with `tests.conftest` hooks to an isolated `tmp_path` mini-repo (`0.18s–0.30s` per test) to avoid `tests/integration/conftest.py` import overhead exceeding the `1.0s` unit budget.

## Review Triage Log

| Lens | Location | Verdict & Evidence | Route / Action |
| :--- | :--- | :--- | :--- |
| `edge-case-hunter` | `scripts/agent_check_lib/_mutmut_ephemeral.py:56-57` | `low` — empty or nonexistent `--test-path` passed to `stage_ephemeral_workspace` was not rejected (`""` resolved to `repo_root`). | `patch` — validated `tp.strip()` and `(repo_root / tp).exists()` + unit test in `test_mutmut_gate.py`. |
| `edge-case-hunter` | `scripts/agent_check_lib/_mutmut_ephemeral.py:44-68` | `low` — `--only-mutate` without `--test-path` (or vice versa) on packages without `[tool.mutmut]` left scope empty. | `patch` — fail closed when `not resolved_only_mutate or not test_selection` + unit test in `test_mutmut_gate.py`. |
| `edge-case-hunter` | `tests/unit/test_story_30_2_assistant_conversational_prompt.py:26-114` | `false` — `ws_rule` affects Layer 4 (`[LAYER_4_WORKSPACE_INSTRUCTIONS]`, still asserted in `30_2`), not the 6 Layer 1/3/provenance tokens enforced in `30_6` golden; `mutmut` proved `0` new survivors. | Rejected (safe as designed). |
| `verification-gap` | `tests/unit/tooling/test_pytest_layer_markers.py:29-122` | `medium` — `REQ-20` `--collect-only` and `tryfirst=True` marker hooks were only tested with `--noconftest` and synthetic stubs. | `patch` — added real `pytest.main --collect-only` mini-repo test importing `tests.conftest` hooks across all 5 layers + `rc == 5` filter check. |
| `arch-orcia` | `scripts/lint_tests_ratchet.json:232-243`, `test_lint_tests_ratchet.py:165-171,328-333` | `low` — `10` active/retired files remain in `mutmut_verified_consolidations` until merge. | `defer` — tracked in `deferred-work.md` for `OPT-13` post-merge cleanup (`[]`). |
| `arch-orcia` | `tests/unit/test_story_30_2_assistant_conversational_prompt.py:26-40` | `low` — running `-m unit` without `-m eval` relies on `test_story_30_6_assistant_clean_prompt_golden.py` for the 6 core markers (`mutmut` `0` new survivors). | Rejected (minor trade-off accepted per approved plan; full fast suite runs `unit + security + evals`). |
| `arch-orcia` | `scripts/agent_check_lib/_mutmut_ephemeral.py`, `mutmut_gate.py` | `low` — `load_baseline_survivors()` ignored `package` and `only_mutate` metadata in baseline JSON. | `patch` — added `expected_package` / `expected_only_mutate` validation in `load_baseline_survivors()` + unit test. |

## Design Notes

- **Auto Layer Markers:** Map path prefixes (`tests/unit/`, `tests/security/`, `tests/contract/` & `tests/conformance/`, `tests/evals/`, `tests/integration/`) using `@pytest.hookimpl(tryfirst=True)` in `tests/conftest.py` so marker expressions (`-m unit`, `-m "not perf"`, etc.) compose cleanly; guard `pytest_collection_finish` with `if session.config.option.collectonly: return`.
- **Ephemeral `mutmut` Harness:** Stage an isolated temporary `[tool.mutmut]` `pyproject.toml` copy under `.agent_check/tmp/mutmut-*` when `--only-mutate` / `--test-path` are supplied so `apps/*` and `packages/*` remain untouched, cleaning the temp dir and `mutants/` in `finally:`.
- **Cross-Directory Move Ratchet:** Because `scripts/lint_tests_lib/diff_and_routes.py:161-166` pairs deleted-file assertion counts within the same parent directory, Lot 5's `api/` -> `db/` Alembic migration moves use `mutmut_verified_consolidations` in `scripts/lint_tests_ratchet.json` after verifying 100% assertion preservation.

## Verification

### AD-17 Test Delta

| Layer | Action | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a Unit (Python) | Consolidate/Delete + Extend | Clusters 1–3, 4–5 unit files + `test_pytest_layer_markers.py`, `test_mutmut_gate.py`, split `test_shared_test_infra` | `INV-1`, `INV-3` (`0` new mutants), `INV-4`, `R-CORE-11` |
| L1b TS / Vitest | N/A | — | Python test consolidation & markers only |
| L2 PG18 / Redis / S3 | Consolidate/Delete + Split | `test_e2e_reset_day0_*`, `24_1`, Lot 5 split PG18 files (`--no-cov`) | `INV-2`, `INV-5`, `R-CORE-11` (`<= 360 L`) |
| L3 Contract & Conformance | Verify Collection | `pytest --strict-markers --collect-only -q -m contract` | Verifies `tests/contract/` + `tests/conformance/` mapping |
| L4 Cognitive Evals (`$0`) | Extend / Verify | `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` + `-m eval` | Preserves golden clean-prompt evals (`$0`) |
| Security / Red-Team | Consolidate/Delete | `test_ssrf_policy_matrix.py`, `test_epic_18_*`, `test_story_7_2_*`, `test_story_26_10_assistant_security_redteam.py` | Preserves canonical security matrices (`0` new mutants) |
| L5 Playwright E2E | N/A | — | No E2E spec modified |

**Commands:**
- `.venv/bin/pytest --strict-markers --collect-only -q -m <unit|security|contract|eval|integration>` -- expected: exact directory suites, exit `0`.
- `.venv/bin/python scripts/run_mutmut_gate.py --package <pkg> --only-mutate <mod> --test-path <tests> --baseline-survivors <json>` -- expected: `PASS`, `0` new survivors, `0` suspicious.
- `.venv/bin/pytest tests/unit tests/security tests/evals --no-cov -n auto --dist loadfile -q` -- expected: `0` failures.
- `.venv/bin/pytest tests/integration/test_e2e_reset_day0_postgres18_and_redis.py tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py tests/integration/api/test_multi_worker_redis_locks_outbox_hub_postgres18.py tests/integration/db/test_alembic_migrations_assistant_pg18.py --no-cov -q` -- expected: `0` failures.
- `.venv/bin/python scripts/lint_tests.py`, `.venv/bin/python scripts/generate_test_fixture_index.py --check`, `.venv/bin/python scripts/agent_check.py budget`, `.venv/bin/python scripts/agent_check.py static`, `.venv/bin/python scripts/agent_check.py gate --profile post-worker`, `pnpm site:sync`, `pnpm site:check` -- expected: all exit `0`.
