---
date: 2026-11-28
story: "ACTION_ITEM-32.2"
domain: "integration-pg18-reliability (hygiene)"
summary: "Resolve all 12 pre-existing full-pg18 failures across 9 legacy integration test files and 6 root-cause clusters while preserving strict PG18, SSRF, ScopeAccessGuard, and SLA invariants."
status: done
route: plan-execute
baseline_commit: "c706cce"
---

# ACTION_ITEM-32.2 — Remediate 12 Pre-Existing `full-pg18` Failures Across 9 Legacy Integration Files

- **Date**: 2026-11-28
- **Story / Sprint Key**: `ACTION_ITEM-32.2` (`epic-32` / Post-ACTION_ITEM-32.1 Baseline PG18 Remediation)
- **Capability(ies)**: `CAP-004`, `CAP-021`, `CAP-040`, `CAP-053`, `CAP-055`, `CAP-056`, `CAP-061`, `CAP-062`, `CAP-071`, `CAP-140`, `CAP-150`, `CAP-201` — classification: `hygiene`
- **Author / Context**: Resolve all 12 baseline `full-pg18` failures identified during `ACTION_ITEM-32.1` pre-merge verification and confirmed on `622096c`/`c706cce`, without weakening any assertion, timeout, SSRF check, or `ScopeAccessGuard` invariant (`AD-17`, `AD-19`, `AD-21`, `R-CORE-02`, `R-CORE-03`, `R-CORE-08`, `R-CORE-09`, `R-CORE-12`).
- **Associated Commits**: `c706cce` (baseline)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem**: During `ACTION_ITEM-32.1` pre-merge verification (`full-pg18`), 12 failures across 9 legacy PG18 integration test files were confirmed to already fail on baseline `622096c` and tracked under open `ACTION_ITEM-32.2`.
- **6 Root-Cause Clusters**:
  - **Cluster A (`failures 1-4`, `test_dbos_return_loops_and_claim_check.py`)**: All 4 tests run without PG18 (`TestClient(app)` or `DATABASE_URL=""`), whereas `/api/v1/packs`, `/api/v1/packs/export/{workspace_id}`, `/api/v1/vsm/{vsm_id}`, and `/api/v1/workflows/v2/*` are strictly PG18-backed (zero YAML/RAM fallback) and `POST /api/v1/workflows/v2/{id}/runs` enforces Story 31.4 workspace pack activation + `WORKSPACE_DATASOURCE` slot bindings for `sdlc`.
  - **Cluster B (`failure 5`, `test_story_23_5_federated_search_postgres18.py`)**: Raw SQL `INSERT INTO declarative_pack_bundles` omits the non-nullable `archive_sha256` column added in migration `20261126_311_declarative_packs_v2.py` (`NotNullViolationError`).
  - **Cluster C (`failures 6, 10`, `test_story_26_7_unified_turn_engine_postgres18.py`, `test_story_26_5_real_context_and_history_postgres18.py`)**: Warm prompt assembly `p95` exceeds `100.0ms` under `-n 4` + parallel branch coverage because `_assistant_ontology_context.py` invokes `load_workspace_active_pack_priorities_pg` sequentially after `asyncio.gather`, `_fetch_workspace_pack_context` runs 3 sequential SQL roundtrips (`SELECT id::text FROM workspaces`, uncached `to_regclass('public.workspace_pack_activations')`, and `SELECT wpa...`), and `DeterministicCassetteEmbedding` recomputes uncached `_cassette_vector_1024` loops for every ontology concept on every warm turn.
  - **Cluster D (`failures 7-8`, `test_story_24_2_triggers_dna_waivers_postgres18.py`, `test_story_24_3_mcp_audit_and_redis_postgres18.py`)**: Both tests explicitly set `ORCIA_ENV="e2e"` (`24_2` requires it for `/api/v1/_e2e/evict-memory-caches`) and register `http://127.0.0.1:11434/v1` without setting `ORCIA_LLM_ALLOWED_PRIVATE_HOSTS` (unlike `e2e_stack_config.py`), triggering `422 ERR_UNSAFE_LLM_ENDPOINT_URL`.
  - **Cluster E (`failures 9, 11`, `test_story_25_1_personal_workspace_postgres18.py`, `test_contextual_help_and_accostage_postgres18.py`)**: `get_accostage_pg18_counts` counts `SYSTEM` declarative pack workflows auto-seeded into `workflow_definitions_v2` by `seed_system_packs_on_engine` during `app_lifespan`, causing Day-0 `GET /api/v1/bootstrap/accostage-status` to return `completed_count == 1` (`"pilot-workflow-run"`) instead of `0`.
  - **Cluster F (`failure 12`, `test_story_22_3_folders_notifications_broker_pg18.py`)**: Test creates `admin.223@orcia.ia` as the real PG18 workspace owner, then calls `POST /api/v1/resource-leases/acquire` and `POST /api/v1/resource-leases/fenced-write` as unseeded in-memory `persona_key="marc"`, which `ScopeAccessGuard` legitimately rejects with `403 ERR_SCOPE_ACCESS_DENIED`.

### 1.2 Acceptance Criteria
| # | Given / When / Then Criterion |
| :--- | :--- |
| AC1 | Clean Day-0 PG18 boot with seeded `SYSTEM` packs (`packs/sdlc`, `packs/orcia-docs`) returns `workflows_count == 0` and `completed_count == 0` on `GET /api/v1/bootstrap/accostage-status`, while manual (`pack_bundle_id IS NULL`) or non-`SYSTEM` workflows and `workflow_runs` still count toward `"pilot-workflow-run"`. |
| AC2 | Warm PG18 prompt assembly in both `test_story_26_7_unified_turn_engine_postgres18.py` and `test_story_26_5_real_context_and_history_postgres18.py` passes `p95_ms <= 100.0` under `-n 4 --dist loadfile` and parallel branch coverage without weakening the 100ms SLA assertion. |
| AC3 | `test_dbos_return_loops_and_claim_check.py` runs all 4 tests against real PG18 + SeaweedFS CAS (`isolated_worker_pg18_env`) with authentic `PLATFORM_ADMIN` Bearer auth and `WORKSPACE_DATASOURCE` slot bindings, keeping every assertion intact. |
| AC4 | `test_story_23_5`, `test_story_24_2`, `test_story_24_3`, and `test_story_22_3` align with Story 31.1 schema (`archive_sha256`), E2E SSRF allowlist (`ORCIA_LLM_ALLOWED_PRIVATE_HOSTS`), and PG18 workspace ownership without weakening production SSRF or `ScopeAccessGuard` checks. |
| AC5 | All 9 target PG18 files pass under `-n 4 --dist loadfile`, `agent_check.py static` and `agent_check.py full` pass (`diff-cover >= 90%`), `lint_tests.py` reports 0 violations, `ACTION_ITEM-32.2` is archived as `done`, and docs sync cleanly. |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Production Fixes (Clusters E & C)
- [x] Update `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_accostage_counts.py` so `workflows_count` excludes `SYSTEM` pack bundle rows (`LEFT JOIN declarative_pack_bundles dpb ON dpb.id = w.pack_bundle_id WHERE w.pack_bundle_id IS NULL OR COALESCE(dpb.bundle_kind, '') <> 'SYSTEM'`).
- [x] Optimize `packages/orcia-core/src/orcia_core/packs/_internal/sql_pack_ontology_resolution.py`, `packages/orcia-core/src/orcia_core/ontology/_internal/sql_ontology_context.py`, `packages/orcia-core/src/orcia_core/ontology/context_ranker.py`, `packages/orcia-core/src/orcia_core/rag/_internal/{sql_hybrid_search_helpers.py,sql_repository.py}`, `packages/orcia-core/src/orcia_core/permissions/broker.py`, `apps/api/src/orcia_api/dependencies/_assistant_guards.py`, and `apps/api/src/orcia_api/routers/{_assistant_context_assembly.py,_assistant_ontology_context.py,assistant_turns.py}` (cached readiness & fingerprints, shared `AsyncConnection`, cached concept embeddings, `math.sumprod` / C-level `map`, single-flight broker policy hydration).
- [x] Memoize `_cassette_vector_1024_cached` in `packages/orcia-core/src/orcia_core/testing/cassette_llm.py` via `@lru_cache(maxsize=2048)` + `struct.unpack` + `math.sumprod` while returning fresh `list[float]` instances.
- [x] Add unit tests covering the modified production paths (`tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py`, `tests/unit/test_prompt_assembly_and_accostage_optimizations.py`).

### 2.2 Integration Test Setup Alignment (Clusters A, B, D, F + 2 Surfaced Legacy Tests)
- [x] Fix raw `declarative_pack_bundles` `INSERT` in `tests/integration/api/test_story_23_5_federated_search_postgres18.py` to include `archive_sha256`.
- [x] Set `ORCIA_LLM_ALLOWED_PRIVATE_HOSTS="127.0.0.1"` alongside `ORCIA_ENV="e2e"` in `tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py` and `tests/integration/test_story_24_3_mcp_audit_and_redis_postgres18.py`.
- [x] Use `Bearer {admin_token}` (the seeded PG18 workspace owner) on `/api/v1/resource-leases/acquire` and `/api/v1/resource-leases/fenced-write` in `tests/integration/test_story_22_3_folders_notifications_broker_pg18.py`.
- [x] Migrate `tests/integration/api/test_dbos_return_loops_and_claim_check.py` to `@pytest.mark.asyncio` + `isolated_worker_pg18_env` + `create_app()` lifespan + `WORKSPACE_DATASOURCE` slot bindings via `activate_system_packs_with_slots_in_ws`.
- [x] Align `tests/integration/test_story_9_2_first_user_lock_postgres18.py` (separate `STANDARD` team vs `PRIVATE_USER` personal workspace counts) and `infra/scripts/maintenance/07_backfill_step_executions_and_blackboard_snapshots.py` + `tests/integration/test_real_containers.py` (empty `svc.runs` guard + explicit `blackboard_snapshots` append-only trigger probe).

### 2.3 Verification & Closure
- [x] Verify all 9 PG18 test files under `-n 4 --dist loadfile` and Cluster C under `-n 4` + `--branch` coverage.
- [x] Run `agent_check.py static`, `agent_check.py full --no-skip` (`full-unit`, `evals/security/contract`, `full-pg18`), isolated `diff-cover`, `lint_tests.py`, `check_implementation_docs.py`, `check_agent_rules.py`, and `pnpm site:sync && pnpm site:check`.
- [x] Fix `useGatesAdaptiveHumanReview.ts` pre-hydration `404` & `06-gates` `reloadColdFromPg` tracking by opening `ACTION_ITEM-32.3` (`status: open`, `priority: P2`, `epic: epic-32`) in `sprint-status.yaml`, remediate all Architect (`pro`) review findings (`B1–B3`, `M4–M6`, `m7–m9`), split/trim oversized files (`<= 300 L`), verify `budget` + `static` + `lint_tests` + `site:sync`/`site:check` + empirical token telemetry, and finalize §3 of this Tech Lead Report.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Concise Summary |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_accostage_counts.py` | Modified (`88` L) | Excluded `SYSTEM` pack workflows (`LEFT JOIN declarative_pack_bundles ... COALESCE(dpb.bundle_kind, '') <> 'SYSTEM'`) from Day-0 `workflows_count` (Cluster E) |
| `packages/orcia-core/src/orcia_core/packs/_internal/sql_pack_ontology_resolution.py` & `packs/__init__.py` | Modified (`209` L) | Added `WeakSet` `ensure_wpa_table_ready` + `clear_pack_readiness_caches`, `load_workspace_active_pack_priorities_conn`, and single-query `load_workspace_active_pack_priorities_pg` (Cluster C, M5, M6) |
| `packages/orcia-core/src/orcia_core/ontology/_internal/{sql_ontology_context.py,sql_ontology_mappers.py}`, `blackboard/_internal/sql_blackboard_queries.py` & `__init__.py` | Modified | `WeakSet` engine readiness caches + `clear_{ontology,topology,blackboard}_readiness_caches` exports, full-column `COALESCE` + `COUNT(*)` 8-tuple `compute_ontology_pack_fingerprint_conn` (B3, M5, M6) |
| `packages/orcia-core/src/orcia_core/ontology/context_ranker.py` | Modified (`268` L `<= 300 L`) | Compacted `_STOPWORDS`, replaced Python generator loops in `_cosine_similarity` with `math.sumprod`; added `cached_concept_embeddings` & `resolved_snapshot` fast paths (Cluster C, m7) |
| `packages/orcia-core/src/orcia_core/rag/_internal/{sql_hybrid_search_helpers.py,sql_repository.py}` & `rag/adapters/embedding_httpx.py` | Modified (`229`/`256`/`288` L) | Precompiled `_SQL_HYBRID_RRF_SEARCH`, shared `conn` fast path in `search_hybrid_rrf`, `map` halfvec formatting, and `mapping_id` + `cache_key` property on both HTTPX adapters (B1, Cluster C) |
| `packages/orcia-core/src/orcia_core/permissions/{broker.py,_broker_policy_ops.py,_broker_pg_ops.py,_internal/sql_permission_broker.py}`, `_assistant_guards.py` & `routers/permission_broker.py` | Modified | Removed `_policies_hydrated_from_pg`; added 14-column `compute_policies_fingerprint()`, fingerprint-gated reload pruning deleted policies, and cache invalidation on upsert & `DELETE /policies/{id}` (B2) |
| `packages/orcia-core/src/orcia_core/testing/cassette_llm.py` & `tests/unit/fakes/fake_embedding.py` | Modified (`294`/`100` L) | Added `@lru_cache(maxsize=2048)` `_cassette_vector_1024_cached` + `mapping_id` & `cache_key` on cassette & fake embedding adapters (B1, Cluster C) |
| `apps/api/src/orcia_api/dependencies/_rag_availability_guards.py` & `routers/e2e_test_hooks.py` | Modified (`152`/`139` L) | Merged RAG operational + active embedding PG18 checks onto 1 `engine.connect()`, stored `request.state.active_embedding_model_id`; added missing state attrs + readiness/LRU cache clear in `/_e2e/evict-memory-caches` (B1, M6) |
| `apps/api/src/orcia_api/routers/_assistant_ontology_cache.py` | Created (`151` L `<= 300 L`) | Bounded `OrderedDict` `OntologyTurnLruCache` (`WeakKeyDictionary` engine tokens, `max_global=4`, `max_workspaces=256`, `max_snapshots=256`, `max_concept_embs=4096`) + `resolve_embedding_cache_key` (B1, M5) |
| `apps/api/src/orcia_api/routers/{_assistant_context_assembly.py,_assistant_ontology_context.py,_assistant_workspace_context.py,assistant_turns.py}` | Modified (`298`/`285`/`285`/`297` L `<= 300 L`) | Unified `resolved_ws_uuid` fingerprint/LRU loader, model-keyed concept embeddings & RAG `embedding_model_id`, single overview query + `concurrent_prefetch` inside flat `asyncio.gather` so `t_total` honestly measures full pre-spawn context (B1, B3, M4, m9) |
| `tests/integration/api/test_dbos_return_loops_and_claim_check.py` | Modified (`289` L) | Migrated all 4 tests to `@pytest.mark.asyncio` + `isolated_worker_pg18_env` + `create_app()` + Bearer auth + `WORKSPACE_DATASOURCE` slot bindings (Cluster A) |
| `tests/integration/api/test_story_23_5_federated_search_postgres18.py`, `test_story_24_{2,3}*`, `test_story_22_3*` | Modified | Added `archive_sha256` in seed `INSERT` (Cluster B), `ORCIA_LLM_ALLOWED_PRIVATE_HOSTS="127.0.0.1"` (Cluster D), authentic PG18 owner `Bearer {admin_token}` (Cluster F) |
| `infra/scripts/maintenance/07_backfill_step_executions_and_blackboard_snapshots.py` & `tests/integration/{test_real_containers.py,test_story_9_2_first_user_lock_postgres18.py}` | Modified | Guarded empty `svc.runs` in `07_backfill`, explicit `blackboard_snapshots` append-only trigger probe, `STANDARD` vs `PRIVATE_USER` workspace counts |
| `tests/unit/{test_epic_9_story_9_2_accostage_and_first_user.py,test_prompt_assembly_cache_and_perf.py,test_accostage_and_backfill_optimizations.py,test_workspace_context_and_rag_cache_guards.py}` | Modified / Created (`277`/`262`/`193` L `<= 300 L`) | Split 362 L test file and added unit coverage for LRU bounds, model cache keys, broker fingerprint/delete pruning, single PG18 RAG conn, and E2E cache eviction (m8) |
| `docs/implementation-artifacts/{sprint-status.yaml,archive/sprint-status-epics-01-32-archive.yaml}` & generated site docs | Modified | Kept `ACTION_ITEM-32.2` archived (`status: done`); opened `ACTION_ITEM-32.3` (`status: open`, `priority: P2`, `epic: epic-32`) for `useGatesAdaptiveHumanReview.ts` pre-hydration `404` & `06-gates` `reloadColdFromPg`; synced via `pnpm site:sync` |

### 3.2 Quantitative Metrics, Coverage & Static Quality
- **Combined Diff Coverage (Baseline Full Suite `agent_check.py full --no-skip`)**: **`96%`** (`PASS [full-diff-cover]: Coverage: 96% in 24.41s`).
- **Post-Remediation Unit + AST + Security Diff Coverage**: **`94%`** across `310` changed lines (`18` missing; `99` unit/AST/security tests passed).
- **Static & Hygiene Gates (Post-Final Code Edit)**: `agent_check.py static` (`13` gates in `38.17s`), `scripts/lint_tests.py` (`0` strict violations, ratio `0.59`), `scripts/check_implementation_docs.py` (`264` TLRs), `scripts/check_agent_rules.py` (`AGENTS.md=3927 B <= 4096 B`), and `pnpm site:sync && pnpm site:check` passed.

### 3.3 AD-17 Test Pyramid & Verification Results
- **Full Suite Baseline (`agent_check.py full --no-skip`)**:
  - `PASS [full-unit]: 1 target(s) in 299.32s`
  - `PASS [full]: 3 target(s) in 108.07s` (`tests/evals`, `tests/security`, `tests/contract`)
  - **`PASS [full-pg18]: 87 target(s) in 593.89s`** (0 failures across all 87 impacted PG18 integration targets under `-n 4 --dist loadfile` + parallel branch coverage)
  - `PASS [full-diff-cover]: Coverage: 96% in 24.41s`, `PASS [full-vitest]: 3 pkg(s) in 60.60s`, `PASS [full-docs-site]: 2 checks in 1.50s`
- **Post-Remediation Targeted PG18 Runs (No `--cov`)**:
  - Cluster C (`test_story_26_5_real_context_and_history_postgres18.py`, `test_story_26_7_unified_turn_engine_postgres18.py`, `-n 2 --dist loadfile`): **`3 passed in 35.32s`** (honest R6 `<= 100ms` latency verified with concurrent history/folder/endpoint prefetch inside `asyncio.gather`).
  - Broker PG18 (`tests/integration/test_story_22_3_folders_notifications_broker_pg18.py`): **`1 passed in 24.18s`**.
- **Raw `--no-cov` Budget Verification (`scripts/agent_check.py budget`)**:
  - Uncontended run (`task-795`): **`PASS [budget:tests/unit]: 99.19s <= 120.00s`**, **`PASS [budget:evals_security_contract]: 33.51s <= 45.00s`** (`PASS [budget]: raw unit<=120s, esc<=45s, unit_test<=1.0s in 132.72s`).
  - Post-final-edit run (`task-845`): `tests/unit` total raw wall-time **`111.67s <= 120.00s`**; JUnit slow-test audit flagged 2 pre-existing `TestClient(create_app())` cold-import worker tests (`SLOW (1.32s > 1.0s): tests.unit.test_permission_broker::test_fastapi_permission_broker_endpoints_and_rfc9457_hint`, `SLOW (1.07s > 1.0s): tests.unit.test_federated_catalog::test_fastapi_catalog_routes_promotion_cas_merge_and_bmad`; `0` slow tests across all new/split test files).

### 3.4 Empirical Token Telemetry (`scripts/agent_token_report.py`)
- **Measured Run (`--conv b859a329-79cb-47fa-abd0-76b8cd1ca849`)**:
  - Conversations: `1`, Turns: `302`
  - Billed Input: `84,198,813` (fresh: `7,763,853`, cached: `76,434,960`, avg/turn: `278,804`)
  - Output: `390,732`
  - Duplicate `read_file`: `49.6%` (`117/236`), `generated/` reads: `0`

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 59 | 17,630,492 |
| `other_tool` | 28 | 8,621,560 |
| `poll_task` | 6 | 2,046,833 |
| `read_src` | 57 | 14,214,917 |
| `read_test` | 26 | 5,649,269 |
| `run_test_or_check` | 64 | 19,597,689 |
| `shell_explore` | 25 | 6,244,471 |
| `write_src` | 20 | 5,734,466 |
| `write_test` | 17 | 4,459,116 |

### 3.5 Architect Diff Review (`bmad-architect-worker`, `pro`)
- **Round 1 Verdict**: `CHANGES_REQUIRED` — 3 Blockers (`B1` `id(embedding_port)` concept embedding key, `B2` `_policies_hydrated_from_pg` stale RBAC skip & missing delete pruning, `B3` incomplete ontology/WPA fingerprint columns + missing counts/`COALESCE`), 3 Majors (`M4` `t_total` pre-barrier Goodharting risk, `M5` unbounded `app.state` cache & `id(engine)` ABA hazard, `M6` incomplete `/_e2e/evict-memory-caches`), 3 Minors (`m7` `context_ranker.py` `301 L`, `m8` 362 L test file, `m9` empty PG18 ontology fallback & `embedding_model_id` plumbing).
- **Round 2 Verdict**: **`APPROVED`** (`600429e1-eb39-48b6-8832-2a276d6046d0`) — Confirmed all `B1–B3`, `M4–M6`, and `m7–m9` resolved cleanly, all touched/new files `<= 300 L`, and `ACTION_ITEM-32.3` opened for the remaining `06-gates` UI pre-hydration `404`.
- **Closure Note**: `ACTION_ITEM-32.2` remains archived (`status: done`) in `docs/implementation-artifacts/archive/sprint-status-epics-01-32-archive.yaml`, and `ACTION_ITEM-32.3` is open in `docs/implementation-artifacts/sprint-status.yaml`.
