---
id: 7
type: story
title: "OPT-12: Complete 5 Story 4 unit/security and 1 PG18 consolidations with mutmut proof and auto-apply layer markers"
parent: epic-test-estate-optimization
covers: [REQ-19, REQ-20, REQ-21]
okrs: [OKR-5]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-6]
context:
  - tests/conftest.py
  - tests/security/test_ssrf_policy_matrix.py
  - tests/integration/test_e2e_reset_day0_postgres18_and_redis.py
  - tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py
  - scripts/run_mutmut_gate.py
  - scripts/lint_tests_ratchet.json
  - docs/product/capabilities.yaml
after: [5, 6]
refined: true
hitl: false
risk: high
---

# OPT-12: Complete 5 Story 4 unit/security and 1 PG18 consolidations with mutmut proof and auto-apply layer markers

## Description

Consolidate the remaining `5` Story 4 unit/security duplicate clusters and `1` PG18 overlap under fail-closed `scripts/run_mutmut_gate.py` verification (`0` new surviving mutants), update `docs/product/capabilities.yaml` if any file retires, and automatically apply directory-based pytest layer markers in `tests/conftest.py`.

## Requirements

- **REQ-19 — Story 4 Consolidation with Zero New Mutants:** WHEN consolidating the `5` unit/security clusters and `1` PG18 overlap, `scripts/run_mutmut_gate.py` shall prove zero new surviving mutants.
- **REQ-20 — Directory-Based Pytest Layer Markers:** WHEN pytest collects tests under `tests/`, `tests/conftest.py` shall attach `unit`, `security`, `contract`, `eval`, and `integration` markers automatically.
- **REQ-21 (OKR-5) — Capabilities Registry Sync on Retired Files:** IF any test file cited by `docs/product/capabilities.yaml` retires during consolidation, THEN `pnpm site:sync && pnpm site:check` shall update and pass.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Hermetic L1a), `INV-2` (Safe Integration Coverage), `INV-3` (Fail-Closed Mutation Proof), `INV-4` (Strict Test Hygiene), `INV-5` (Real PG18 Catalog Verification), `INV-6` (`<= 12` modified files per lot).
- Must not change: Preserve all distinct OpenAPI/AST architectural gates, security decision-table matrices, and clean `< 100ms` unit tests (`docs/testing-strategy.md` §5.2).

## Target Files & CI Changes

- **Target Files (`Step 1 & Step 2 Audit`, execute in bounded `<= 12`-file lots with TLR §1.2 `Consolidate/Delete` Architect approval & §3.2 `mutmut` proof):**
  1. **Cluster 1 — SSRF LLM mirror:** `tests/unit/test_assistant_agnostic_async_llm_bridge.py` (`L81–96`, 13 direct SSRF asserts), `tests/unit/test_story_26_1_guards_and_ssrf_policy.py` (`L153`) -> canonical `tests/security/test_ssrf_policy_matrix.py` (keep at most 1 thin wiring check per entry point).
  2. **Cluster 2 — Webhook HMAC 3×:** `tests/security/test_epic_18_sources_and_codegraph_security.py` (`L95`), `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` (`L19`), `tests/unit/test_story_7_2_triggers_and_self_trigger_guard.py` (`L113`) -> single canonical matrix.
  3. **Cluster 3 — Zero-embedding / empty corpus 4×:** `tests/unit/test_story_19_6_rag_blocking_and_embedding_model.py`, `tests/unit/test_story_25_5_assistant_without_embedding_and_datasource_guard.py`, `tests/unit/test_story_19_7_rag_reindexing_and_blocking.py`, `tests/unit/test_story_25_4_ai_model_delete_and_reindex_empty.py`.
  4. **Cluster 4 — Clean prompt / draft 4×:** `tests/unit/test_story_30_2_assistant_conversational_prompt.py`, `tests/unit/test_story_30_5_agents_lifecycle_and_mcp.py`, `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py`, `tests/security/test_story_30_6_prompt_leak_and_draft_redteam.py`.
  5. **Cluster 5 — Core pack loaders 3×:** `tests/unit/packs/test_declarative_packs_loading.py`, `tests/unit/packs/test_soft_pack_activation_and_preflight.py`, `tests/unit/packs/test_story_31_3_flat_loaders_and_parser_edges.py`.
  6. **Cluster 6 — PG18 Day-0 / Jira overlap:** `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py` & `tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py`.
  7. **Directory Layer Markers & Governance:** `tests/conftest.py` (`pytest_collection_modifyitems` attaching `unit`/`security`/`contract`/`eval`/`integration` by path), `tests/unit/tooling/` (collection test for `-m unit`, `-m security`, `-m contract`, `-m eval`, `-m integration`), `scripts/lint_tests_ratchet.json` (`mutmut_verified_consolidations`), `docs/product/capabilities.yaml` + `pnpm site:sync` (if any file retires).
- **CI Workflow Changes:** None.

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Consolidate/Delete + Extend | Consolidated unit files + `tests/unit/tooling/` marker collection test | Proves `0` new mutants via `run_mutmut_gate.py` & marker taxonomy works |
| **L1b — TS / Vitest** | N/A | — | N/A: Python unit/security/integration consolidation only |
| **L2 — PG18 / Redis / S3** | Consolidate/Delete | `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py` / `24_1` (`--no-cov`) | Verifies merged Day-0 reset/Jira PG18 assertions pass |
| **L3 — Contract & Conformance** | N/A | — | N/A: only marker auto-attachment on `tests/contract/` verified via `--collect-only -m contract` |
| **L4 — Cognitive Evals ($0)** | Extend | `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` | Preserves golden clean-prompt coverage during Cluster 4 consolidation |
| **Security / Red-Team** | Consolidate/Delete | `tests/security/test_ssrf_policy_matrix.py`, `test_epic_18_*`, `test_story_7_2_*`, `test_story_30_6_*` | Canonical security matrices preserved with `0` new mutants |
| **L5 — Playwright E2E** | N/A | — | N/A: no E2E spec modified |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-19 | Baseline vs post-consolidation `.venv/bin/python scripts/run_mutmut_gate.py --package <pkg>` on target modules | `suspicious == 0`, `killed + survived > 0`, `0` new surviving mutants recorded in TLR §3.2 & `lint_tests_ratchet.json` | `scripts/run_mutmut_gate.py` |
| REQ-20 | `.venv/bin/pytest --collect-only -q -m <marker>` for `unit`, `security`, `contract`, `eval`, `integration` | Each marker collects the exact corresponding directory suite (`0` zero-item collections) | `pytest --collect-only` + tooling test |
| REQ-21 (OKR-5) | `pnpm site:sync && pnpm site:check` + `.venv/bin/python scripts/lint_tests.py` | Exit `0` with zero missing `capabilities.yaml` test references and zero lint violations | `pnpm site:check` & `scripts/lint_tests.py` |

Verify: Record pre/post `run_mutmut_gate.py` scores (`0` new survivors, `0` suspicious), run `pytest --collect-only` for all 5 layer markers, and run `scripts/lint_tests.py` + `pnpm site:check`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-test-estate-optimization/epic-test-estate-optimization.md`, section Requirements
- strategy — `docs/testing-strategy.md`, sections 3.3, 5.1 & 7.2 (`Canonical Pytest Marker Taxonomy`)
- audit (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step2-optimization-audit.md`, section 3 (`OPT-12`)

## Notes

- Risk `high`: `Consolidate/Delete` requires `thorough` review (`arch-orcia` + `edge-case-hunter` + `verification-gap`), pre-edit TLR §1.2 `Consolidate/Delete` Architect approval, and fail-closed `mutmut` proof in TLR §3.2. Execute in `<= 12`-file lots (`Lot 1`: Clusters 1–3; `Lot 2`: Clusters 4–6 + `tests/conftest.py` markers + `capabilities.yaml`).
- OPT-11 deferred: pre-existing >400 L test files (test_story_26_7_unified_turn_engine_postgres18.py 534 L, test_shared_test_infra.py 539 L, test_story_26_4a_redis_locks_outbox_ddl_postgres18.py 407 L) need subdomain split for R-CORE-11.
