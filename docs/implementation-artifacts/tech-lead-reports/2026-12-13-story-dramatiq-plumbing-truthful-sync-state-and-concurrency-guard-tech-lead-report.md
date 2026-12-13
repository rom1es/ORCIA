---
date: 2026-12-13
story: "story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard"
domain: "Source Code RAG & Codegraph (feature)"
summary: "Initialize Dramatiq RedisBroker in `apps/api`, expose unified `orcia_worker.indexing_worker` across Compose and Kubernetes, remove fake synchronous `READY` flips and 1-line stubs, and enqueue post-co…"
status: built
route: dispatch
baseline_commit: "e8b3bf7b07a656ce557c332f5227c5e5f246894b" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard — Dramatiq Plumbing, Truthful Sync State and Concurrency Guard

- **Date**: 2026-12-13
- **Story / Sprint Key**: `story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`
- **Author / Context**: Initialize Dramatiq RedisBroker in `apps/api`, expose unified `orcia_worker.indexing_worker` across Compose and Kubernetes, remove fake synchronous `READY` flips and 1-line stubs, and enqueue post-commit under `pg_try_advisory_lock`. | Risk: Tier-1 (`high`)
- **Associated Commits**: `a81185cb`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-01, REQ-02, REQ-03, REQ-04` | `INV-1, INV-2, INV-6` | `OKR-1`

**Problem:** `apps/api` lacks Dramatiq `RedisBroker` setup, `worker-indexing` loads only `docling_indexer` on queue `indexing`, and `SOURCE_CODE` sync writes a 1-line `kb_chunks` stub while faking `SYNCED`/`READY` without concurrency control or worker dispatch.

**Approach:** Add a decoupled Dramatiq broker/enqueue helper in `apps/api`, unify `orcia_worker.indexing_worker` across Compose/K8s/roles, make `SOURCE_CODE` lifecycle mutations truthful with post-commit dispatch (plus broker-failure compensation and idempotent `DELETE` cleanup), and serialize concurrent syncs via same-connection `pg_try_advisory_lock`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-13T14:13:37Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard.md`
- **Story ID**: `story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard`
- **Targets**: `8` | **Query tokens**: `and, concurrency, dramatiq, guard, plumbing, req, state, sync, truthful`
- **Scope Ceiling**: `8/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` (`264` L, bounded-read required (>200 L)): 5 symbol(s)
- `apps/api/src/orcia_api/routers/workspace_datasources.py` (`265` L, bounded-read required (>200 L)): 5 symbol(s)
- `apps/worker/src/orcia_worker/broker.py` (`108` L, compact): 7 symbol(s)
- `apps/worker/src/orcia_worker/codegraph_indexer.py` (`369` L, bounded-read required (>200 L)): 7 symbol(s)
- `infra/docker/docker-compose.yml` (`280` L, bounded-read required (>200 L)): *(no top-level exported symbols)*
- `infra/k8s/base/deployment-worker-indexing.yaml` (`54` L, compact): *(no top-level exported symbols)*
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_workspace_datasources_sync.py` (`209` L, bounded-read required (>200 L)): 3 symbol(s)
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py` (`293` L, bounded-read required (>200 L)): 4 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py:61-75` | `def _resolve_default_llm_gateway` |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py:78-89` | `def should_seed_test_personas_in_memory` |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py:92-113` | `def _init_redis_and_sse` |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py:116-246` | `def initialize_app_services` |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py:250-264` | `async def app_lifespan` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:62-81` | `async def list_workspace_datasources` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:90-127` | `async def create_workspace_datasource` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:135-174` | `async def update_workspace_datasource` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:182-205` | `async def delete_workspace_datasource` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:213-262` | `async def trigger_workspace_datasource_sync` |
| `apps/worker/src/orcia_worker/broker.py:35-40` | `class PingExecutionResult` |
| `apps/worker/src/orcia_worker/broker.py:43-60` | `class ProcessedPingRegistry` |
| `apps/worker/src/orcia_worker/broker.py:49-56` | `ProcessedPingRegistry.mark_if_new` |
| `apps/worker/src/orcia_worker/broker.py:58-60` | `ProcessedPingRegistry.clear` |
| `apps/worker/src/orcia_worker/broker.py:66-74` | `def configure_broker` |
| `apps/worker/src/orcia_worker/broker.py:81-101` | `def execute_system_ping` |
| `apps/worker/src/orcia_worker/broker.py:105-108` | `def system_ping_actor` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:60-68` | `class CodegraphIndexExecutionResult` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:71-93` | `def resolve_confined_graph_dir` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:96-110` | `def purge_confined_graph_dir` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:113-143` | `async def _resolve_git_credentials` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:146-318` | `async def execute_codegraph_index_job_async` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:321-344` | `def execute_codegraph_index_job` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:348-369` | `def codegraph_indexer_actor` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_workspace_datasources_sync.py:28-46` | `async def has_active_global_embedding_model_on_conn` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_workspace_datasources_sync.py:49-62` | `async def assert_active_global_embedding_model_for_rag_source` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_workspace_datasources_sync.py:65-202` | `async def trigger_workspace_datasource_sync_on_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py:44-148` | `async def create_workspace_datasource_on_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py:151-157` | `def _parse_wid_ds_uuids` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py:160-255` | `async def update_workspace_datasource_on_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py:258-285` | `async def delete_workspace_datasource_on_postgres18` |

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api, reverse_import:orcia_api.routers.autonomous_supervision)*
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via reverse_import:tests.unit.fakes.test_app_helpers, router_prefix:apps/api/src/orcia_api/routers/_auth_session_routes.py)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via reverse_import:orcia_api, reverse_import:orcia_api.dependencies.pack_import_deps)*
- `tests/security/test_story_7_4_observer_and_rbac_guards.py` [legacy-story-file] *(via reverse_import:orcia_api, reverse_import:orcia_api.routers.autonomous_supervision)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L92, `test_can_manage_workspace_codegraph_matrix`:L209, `test_codegraph_read_span_anti_path_traversal`:L242, `test_codegraph_read_span_bounds_validation`:L259 (+3)] *(via reverse_import:orcia_api.routers.datasource_webhooks, reverse_import:orcia_worker)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via reverse_import:tests.security._routes_hardening_cases, reverse_import:tests.security._routes_hardening_fixtures)*
- `tests/security/test_story_22_1_security_guards.py` [legacy-story-file] *(via reverse_import:tests.unit.fakes.test_app_helpers, router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py)*
- `tests/security/test_story_22_2_security_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.core_and_lifespan, reverse_import:orcia_api.routers.autonomy_contracts)*
- *(+20 more)*
##### Unit (`tests/unit/`)
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, reverse_import:orcia_api)*
- `tests/unit/test_assistant_llm_resolver_and_rag_guards.py` [canonical] *(via reverse_import:orcia_api.dependencies._rag_availability_guards, reverse_import:orcia_api.dependencies.orchestration_and_settings)*
- `tests/unit/test_assistant_workspace_guards_and_sanitization.py` [canonical] *(via reverse_import:orcia_api.dependencies._assistant_guards, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/unit/test_epic_10_story_10_3_citations_and_v5_guard.py` [canonical] *(via reverse_import:tests.unit.fakes.test_app_helpers, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/unit/test_story_26_2_prompt_builder_and_ast_guards.py` [legacy-story-file] *(via reverse_import:orcia_api, reverse_import:tests.unit.fakes.test_app_helpers)*
- `tests/unit/test_story_26_3_turn_reliability_and_async_loop.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies._lifespan_infra, reverse_import:orcia_api.routers._assistant_turn_producer)*
- `tests/unit/test_story_29_2_workspace_patch_and_sync.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies._topology_sync, reverse_import:orcia_api.routers._workspace_patch_helpers)*
- `tests/unit/test_story_7_2_triggers_and_self_trigger_guard.py` [legacy-story-file] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.roles)*
- *(+165 more)*
##### Contract & Evals
- `tests/contract/test_openapi_contract.py` [canonical] *(via reverse_import:scripts.export_openapi, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via reverse_import:tests.unit.fakes.test_app_helpers, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_25_5_assistant_chat_only_and_rag_guard_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_api, reverse_import:orcia_api.main)*
- `tests/integration/api/test_story_30_3_pending_runs_and_live_guard_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:orcia_api, reverse_import:orcia_api.main)*
- `tests/integration/test_soft_pack_activation_and_slot_guard_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api, reverse_import:orcia_api.main)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via reverse_import:orcia_api, reverse_import:orcia_api.main)*
- `tests/integration/api/test_dbos_return_loops_and_claim_check.py` [canonical; shared-topology] *(via reverse_import:orcia_api, reverse_import:orcia_api.main)*
- `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api, reverse_import:orcia_api.dependencies.core_and_lifespan)*
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api, reverse_import:orcia_api.dependencies.core_and_lifespan)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_api, reverse_import:orcia_api.main)*
- *(+86 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/src/__tests__/scope-switcher-and-org-sync.test.tsx` *(query-match)*
- `apps/web/src/__tests__/space-pack-scoping-and-empty-state.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-19-1-ai-models-empty-fields-and-placeholders-guard.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-33-1-space-route-guard-and-shims.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/story-29-1-finops-pills-and-error-guard.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-061` | Progressive Day-0 onboarding (1/6) and safeguards | feature | live | runtime | UJ-13 | 2 |
| `CAP-066` | Showcase site (/showcase) and standalone static site (auto-sync) | feature | live | runtime | UJ-20 | 1 |
| `CAP-076` | Provider-agnostic async LLM refactoring and real SSE streaming; Gemin… | feature | live | runtime | UJ-17 | 1 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 1 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-006` | Modular monolith, async SQLAlchemy persistence, Outbox bus, Vite/TanS… | foundation | live | runtime | — | 0 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/orgUnitsScopeHelpers.ts` | Vitest setup/mock helper module. | `computeOrgSubtreeAndAncestors`, `countAttachedWorkspacesForUnit`, `getAllMockKnownOrgUsers`, `hydrateMockOrgUnitsFromSetup`, `isMockUserKnown`, `resolveMockOrgActor`, `syncSetupOrgUnitsFromMock` |
| `apps/web/src/__tests__/setup/vitestEpic31MockState.ts` | Vitest setup/mock helper module. | `DEFAULT_SDLC_SLOTS`, `EPIC31_TRACE_ID`, `MockEpic31DraftPack`, `MockWsPackState`, `checkAndUnlinkDraftMembership`, `epic31MockStore`, `getEpic31WsState`, `isEpic31Observer`, `resetVitestEpic31PackState`, `seedMockDraftPackForEntity` |
| `tests/conftest.py` | Global pytest configuration defaulting `ORCIA_ENV` to `"test"` and shared read-only app. | `_enforce_fast_suite_module_env_hermeticity [@fixture(module)]`, `_enforce_fast_suite_socket_hermeticity [@fixture]`, `_isolate_seeded_test_app_state [@fixture]`, `pytest_collection_finish()`, `pytest_collection_modifyitems()`, `seeded_test_app [@fixture(session)]`, `shared_openapi_schema [@fixture(session)]`, `shared_readonly_fastapi_app [@fixture(session)]` |
| `tests/unit/fakes/fake_connector_quota_guard.py` | In-memory fake `ConnectorQuotaGuardPort` strictly confined to unit tests (`AD-19`). | `FakeConnectorQuotaGuard`, `FakeQuotaState` |
| `tests/unit/fakes/test_app_helpers.py` | Canonical shared unit-test app, lifespan, and cached repo AST/file index helpers. | `RepoSourceIndex`, `create_seeded_test_app()`, `ensure_seeded_test_app()`, `get_repo_source_index()`, `reset_seeded_test_app_state()`, `run_with_lifespan()`, `use_cassette_llm()` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |

**Always:**
- `INV-1`: Preserve `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` DAG (`lint-imports`=0, 0 `orcia_worker` imports in `apps/api`, framework-free `orcia_core`), files `<=400` L.
- `INV-2`: Acquire/release `pg_try_advisory_lock` on one pinned PG18 connection (64-bit `datasource_id` key), withhold `SYNCED`/`READY` until worker finishes, enqueue strictly post-commit, and compensate to `SYNC_ERROR`/`ERROR` if enqueue fails.
- `INV-6`: Pass `L1a` unit (incl. API↔worker actor/queue parity), `L2` PG18/Redis `SharedIntegrationTopology`, `diff-cover >=80%`, `lint-imports`=0, `lint_spine.py`=0.
- Preserve non-`SOURCE_CODE` `422`/`503` blocking (`AD-24.6`/`AD-24.7`) and backward-compatible `workspace_datasources` OpenAPI contracts.

**Never:**
- Mount `gitnexus_graphs` on `apps/api`, import `orcia_worker`/`docling` from `apps/api`, or add deps outside `ARCHITECTURE-SPINE.md`.
- Reach into Story `2` (Git/AST/RRF indexing), Story `3` (URI auth), Story `4` (`codegraph_*` tools), or Story `5` (`POLLING_24H` sweep).

### 1.3 Acceptance Criteria
- OKR-1: `SOURCE_CODE` lifecycle mutations record 0 premature `SYNCED`/`READY` states, 0 stub chunks, 0 `apps/api -> orcia_worker` imports, 0 stuck `INDEXING` rows on broker outage, and 1 post-commit `"indexing"` message per non-contended trigger.

- **Ticket `verify`**: API and worker tests confirm `RedisBroker` setup without `orcia_worker` imports, actor registration, atomic `INDEXING` state with post-commit enqueue, and advisory-lock concurrency.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | API broker init | Prod (`REDIS_URL`) vs `ORCIA_ENV=test` | `RedisBroker` vs `StubBroker`; `"default"` & `"indexing"` declared; 0 `orcia_worker` imports | Enqueue declares `"indexing"`; broker closed on shutdown |
| REQ-02 | Worker entrypoint | `import orcia_worker.indexing_worker` | Registers `docling_indexer`, `codegraph_indexer`, `rag_reindexer`; manifests run `--queues default indexing` | Parity unit test locks API constants to worker registry |
| REQ-03 | `SOURCE_CODE` `POST`/`PATCH`/`sync` | Create, `uri`/`target_ref`/`codegraph_enabled` update, or sync | 0 stub `kb_chunks`; `codegraph_status='INDEXING'` (if enabled); `freshness_status!='SYNCED'`; 1 post-commit msg | Rollback/alias-only `PATCH` sends 0 msgs; broker failure sets `freshness_status='SYNC_ERROR'` + `codegraph_status='ERROR'` (logged `BROKER_DISPATCH_FAILED`) |
| REQ-03 | `SOURCE_CODE` `DELETE` | Delete datasource (with or without KB/edges/disk dir) | Cascades `kb_documents`/`kb_chunks`, deletes `code_graph_edges`, enqueues 1 post-commit purge msg | `404`/`409` sends 0 msgs; missing disk dir or purge-enqueue error never fails `DELETE` |
| REQ-04 | Concurrent sync | Two simultaneous `POST .../sync` on same datasource | Winner locks, commits, enqueues 1 msg, unlocks on same conn; contender mutates nothing, sends 0 msgs, returns `INDEXING` | Inner txn error rolls back before `finally` unlock; unlock error calls `conn.invalidate()` |
| INV-2 | Non-`SOURCE_CODE` sync | `DOCUMENT_KB` w/o embedding model or during reindex | Existing `422`/`503` preserved | 0 `codegraph_indexer` msgs |

- **Connection affinity (`pg_try_advisory_lock`):** Hold ONE checked-out `AsyncConnection` via `async with engine.connect() as conn:` for the full lifecycle (never returned to pool mid-operation): acquire `SELECT pg_try_advisory_lock(:k)` + `await conn.commit()`, mutate inside `async with conn.begin():`, run post-commit enqueue (and compensation if enqueue fails) on `conn`, then in `finally:` run `SELECT pg_advisory_unlock(:k)` + `await conn.commit()` with `except Exception: await conn.invalidate()` so a broken connection can never return to the pool holding a session lock. Key: signed 64-bit `blake2b(f"orcia:datasource_sync:{ds_id}", digest_size=8)`.
- **Post-commit enqueue failure fallback:** PG18 CHECK constraints permit `freshness_status='SYNC_ERROR'` and `codegraph_status='ERROR'` (not `'FAILED'`). On broker exception after commit (`POST`/`PATCH`/`sync`), log `reason="BROKER_DISPATCH_FAILED"`, run compensating `UPDATE` to `freshness_status='SYNC_ERROR'` and `codegraph_status='ERROR'` (if enabled), and return the updated record (never stuck in `INDEXING`). On `DELETE`, log warning and succeed (DB already deleted).
- **Queue declaration & parity:** Declare `"default"` and `"indexing"` (pure in-memory; avoids `StubBroker` `QueueNotFound`). Never call `broker.get_actor(...)` in `apps/api`. Export constants in `_dramatiq_broker.py` and verify parity against `orcia_worker.indexing_worker` in `L1a`.
- **Idempotent `DELETE`:** `kb_documents`/`kb_chunks` cascade via FK; `code_graph_edges` deleted by `(workspace_id, uri)` (0-row safe); `purge_confined_graph_dir` catches `FileNotFoundError` and handles missing dirs/files cleanly; `execute_codegraph_index_job_async` skips DB update when `ds_ctx is None`.
- **Backward compatibility:** Preserve `evaluate_codegraph_governance_health` default fallback and `create/update_workspace_datasource_on_postgres18` AST signatures.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `apps/worker/src/orcia_worker/{indexing_worker.py,codegraph_indexer.py}` + `docker-compose.yml` + `deployment-worker-indexing.yaml` + `tier2_sandbox.py` + `pyproject.toml` -- unified entrypoint & idempotent `purge_confined_graph_dir` -- `REQ-02`, `REQ-03`, `INV-1`.
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/{_sql_workspace_datasources_sync.py,sql_workspace_datasources_mutations.py}` -- pinned-connection `pg_try_advisory_lock`, truthful states, dispatch-failure compensation, idempotent `DELETE` -- `REQ-03`, `REQ-04`, `INV-2`.
- [x] `tests/unit/test_dramatiq_plumbing_and_indexing_worker.py` + `tests/integration/api/test_workspace_datasource_sync_dramatiq_postgres18.py` + `tests/integration/api/test_workspace_datasource_advisory_lock_postgres18.py` + `test_story_18_1_*` + `test_story_17_4_*` + `test_story_24_2_*` -- implement `AD-17` matrix -- `INV-6`, `OKR-1`.

### 2.3 Backend API, Security & Contracts
- [x] `apps/api/src/orcia_api/dependencies/{_dramatiq_broker.py,core_and_lifespan.py,_lifespan_infra.py}` + `apps/api/pyproject.toml` -- broker lifespan, exported actor/queue constants, enqueue helper -- `REQ-01`, `INV-1`.
- [x] `apps/api/src/orcia_api/routers/workspace_datasources.py` -- remove stub, post-commit dispatch & broker-error fallback -- `REQ-03`, `REQ-04`.

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target Files | Scope & Assertions |
| :--- | :--- | :--- | :--- |
| `L1a` Unit | `Create` | `tests/unit/test_dramatiq_plumbing_and_indexing_worker.py`; `tests/unit/infra/test_story_18_4_docker_compose_gitnexus_isolation.py` | `RedisBroker`/`StubBroker` selection & shutdown close, `"indexing"` enqueue, 0 `orcia_worker` imports in API, **API↔worker actor/queue parity**, Compose/K8s/role `--queues default indexing` & no `gitnexus_graphs` on `api`, 64-bit lock key, `purge_confined_graph_dir` missing-dir/TOCTOU idempotency, router stub omission & broker-failure fallback. |
| `L1b` Contract | `N/A` | `—` | No new HTTP routes, OpenAPI schema changes, or SSE payload changes (`openapi-check` verified). |
| `L2` Integration (`SharedIntegrationTopology` PG18/Redis) | `Create` | `tests/integration/api/test_workspace_datasource_sync_dramatiq_postgres18.py`; `tests/integration/api/test_workspace_datasource_advisory_lock_postgres18.py`; `test_story_18_1_*`; `test_story_17_4_*`; `test_story_24_2_*` | Real PG18+Redis: 0 stub `kb_chunks`, truthful `INDEXING`, 1 post-commit msg, 0 msgs on rollback/alias-PATCH/DOC-DELETE/404; broker-down `POST`/`PATCH`/`sync` transitions to `SYNC_ERROR`/`ERROR`; idempotent `DELETE` cascades KB/`code_graph_edges` (sibling URI safe) + purge msg; same-connection `pg_try_advisory_lock` contention & clean unlock (`pg_locks` = 0); non-`SOURCE_CODE` `422`/`503` preserved. |
| `L3` Component / UI | `N/A` | `—` | Backend plumbing & PG18/Dramatiq lifecycle only; zero React/frontend edits. |
| `L4` Eval / LLM | `N/A` | `—` | No LLM prompts, agents, or retrieval ranking changed (`L4a` cassette unchanged). |
| `Security` | `N/A` | `—` | Existing RBAC/tenant/SSRF/path-confinement guards preserved and covered by `tests/security/` suite; no new auth/permission boundaries. |
| `L5` E2E | `N/A` | `—` | Covered at API + PG18 + Redis boundary via `L2`; Playwright E2E out of Story 1 scope (`Stories 2-5`). |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/api/pyproject.toml` | Modified | `+1 / -0` |
| `apps/api/src/orcia_api/dependencies/_dramatiq_broker.py` | Created | `+103 / -0` |
| `apps/api/src/orcia_api/dependencies/_lifespan_infra.py` | Modified | `+2 / -0` |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` | Modified | `+3 / -0` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py` | Modified | `+82 / -16` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py` | Modified | `+20 / -10` |
| `apps/worker/src/orcia_worker/indexing_worker.py` | Created | `+49 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/.memlog.md` | Created | `+12 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/epic-source-code-rag-codegraph.md` | Created | `+115 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard-plan.md` | Created | `+128 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard.md` | Created | `+66 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-governed-codegraph-assistant-tools-and-reliable-sidecar-provider.md` | Created | `+67 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-periodic-polling-24h-git-change-sweep-in-trigger-dispatcher.md` | Created | `+56 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-real-git-repository-doc-and-ast-indexing-with-rrf-hygiene.md` | Created | `+66 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-workspace-datasource-uri-authorization-and-rag-parity.md` | Created | `+59 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/tickets.toml` | Created | `+117 / -0` |
| `infra/docker/docker-compose.yml` | Modified | `+1 / -1` |
| `infra/k8s/base/deployment-worker-indexing.yaml` | Modified | `+1 / -1` |
| `packages/orcia-core/src/orcia_core/bootstrap/__init__.py` | Modified | `+6 / -0` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_workspace_datasources_sync.py` | Modified | `+294 / -111` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources.py` | Modified | `+6 / -0` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py` | Modified | `+88 / -11` |
| `packages/orcia-core/src/orcia_core/bootstrap/_lazy_exports.py` | Modified | `+2 / -0` |
| `packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py` | Modified | `+17 / -5` |
| `pyproject.toml` | Modified | `+1 / -0` |
| `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` | Modified | `+2 / -2` |
| `tests/integration/api/test_story_18_1_workspace_sources_postgres18.py` | Modified | `+19 / -15` |
| `tests/integration/api/test_workspace_datasource_advisory_lock_postgres18.py` | Created | `+200 / -0` |
| `tests/integration/api/test_workspace_datasource_sync_dramatiq_postgres18.py` | Created | `+411 / -0` |
| `tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py` | Modified | `+14 / -13` |
| `tests/unit/infra/test_story_18_4_docker_compose_gitnexus_isolation.py` | Modified | `+13 / -1` |
| `tests/unit/test_dramatiq_plumbing_and_indexing_worker.py` | Created | `+388 / -0` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+3` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
...tors_passthrough_and_rag_referent_postgres18.py |   4 +-
 ...test_story_18_1_workspace_sources_postgres18.py |  34 +-
 ...orkspace_datasource_advisory_lock_postgres18.py | 200 ++++++++++
 ...orkspace_datasource_sync_dramatiq_postgres18.py | 411 +++++++++++++++++++++
 ...t_story_24_2_triggers_dna_waivers_postgres18.py |  27 +-
 ...story_18_4_docker_compose_gitnexus_isolation.py |  14 +-
 .../test_dramatiq_plumbing_and_indexing_worker.py  | 388 +++++++++++++++++++
 7 files changed, 1047 insertions(+), 31 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.47 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 7.72 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.08 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.14 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.33 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.08 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.34 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 9.81 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |
| `coverage-gate` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/agent_check_lib/coverage_gate.…` |
| `diff-cover` | `PASS` | 0 | 0.50 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m diff_cover.diff_cover_tool /home/ro…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `45,978,316` / `14,543,179` |
| Weighted Cost / Pro Share | `9,866,801.65` units / `16.3%` |
| Cache Hit / Duplicate `read_file` Rate | `94.2%` / `6.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `10bd6168-ec3a-4f10-8bcf-aa3516696aaa, 81679a9a-0a15-460b-abb7-04f42bc2efb8, a01fadac-ed7c-40c2-9563-9bf4355167a3, d061926d-fbb2-49c0-800d-d…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 118 | 35,152,006 | 96.1% | 132,262 | 5,266,112.00 | 53.4% |
| `gemini-4-hydrogen-tiered-high` | 34 | 3,481,803 | 91.3% | 54,956 | 841,164.20 | 8.5% |
| `gemini-4-hydrogen-tiered-xhigh` | 18 | 2,286,639 | 91.5% | 33,315 | 1,608,132.60 | 16.3% |
| `gemini-4-neon-high` | 29 | 5,057,868 | 83.6% | 45,216 | 2,151,392.85 | 21.8% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 23 | 6,526,403 |
| `other_tool` | 13 | 3,545,930 |
| `poll_task` | 1 | 386,379 |
| `read_docs` | 2 | 154,249 |
| `read_src` | 67 | 11,648,231 |
| `read_test` | 26 | 5,154,976 |
| `run_test_or_check` | 24 | 6,904,236 |
| `shell_explore` | 21 | 6,222,102 |
| `write_docs` | 4 | 1,523,063 |
| `write_src` | 8 | 1,428,780 |
| `write_test` | 10 | 2,483,967 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **VG-1 (`medium` -> `patch`):** Added real-PG18 `POST` and `PATCH` broker-outage assertions (`SYNC_ERROR`/`ERROR`) in `test_workspace_datasource_sync_dramatiq_postgres18.py`, exercising `mark_datasource_dispatch_failed_on_postgres18(..., conn=None)`.
- **VG-2 (`medium` -> `patch`):** Added `L1a` test invoking `await shutdown_app_resources(fake_app, None)` and verifying `broker.close()` + `app.state.dramatiq_broker is None` in `test_dramatiq_plumbing_and_indexing_worker.py`.
- **VG-3 (`medium` -> `patch`):** Added L2 assertions that `DELETE` on `DOCUMENT_KB` and `DELETE` returning `404` enqueue `0` Dramatiq messages in `test_workspace_datasource_sync_dramatiq_postgres18.py`.
- **A-1 + E-1 + E-2 (`medium` -> `patch`):** In `_sql_workspace_datasources_sync.py`, preserved `PAUSED_REFERENT_RENEWAL_REQUIRED` on `SOURCE_CODE` contention, blocked non-`SOURCE_CODE` contenders on `pg_advisory_lock` so `422`/`503` guards always run, and wrapped the entire lock lifecycle in `BaseException`-safe `try ... finally`.
- **A-2 (`medium` -> `patch`):** In `sql_workspace_datasources_mutations.py`, restricted initial `codegraph_status='INDEXING'` on `POST` to `codegraph_enabled and resolved_nature == 'SOURCE_CODE'`.
- **E-3 + E-4 + E-5 (`low` -> `patch`):** Preserved `PAUSED_REFERENT_RENEWAL_REQUIRED` in `mark_datasource_dispatch_failed_on_postgres18` and `update_workspace_datasource_on_postgres18`, and disabled codegraph + triggered purge when `PATCH` changes `source_nature` away from `SOURCE_CODE`.
- **A-3 + E-7 (`medium` -> `patch`):** Guarded `DELETE FROM code_graph_edges` in `delete_workspace_datasource_on_postgres18` with `NOT EXISTS (SELECT 1 FROM workspace_datasources ... WHERE uri = :uri)` to protect sibling datasources sharing a URI.
- **A-4 (`low` -> `patch`):** Split `test_advisory_lock_contention_and_clean_unlock_on_error_pg18` into `test_workspace_datasource_advisory_lock_postgres18.py` so every touched new/test file stays `<=400` L (`R-CORE-11`).
- **E-6 (`low` -> rejected):** Concurrent `PATCH` + `sync` race during simultaneous broker outage is low-likelihood and outside `REQ-04` (`POST .../sync` serialization scope).
- **Post-review discovery (`medium` -> `patch`):** Updated `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py:334,380` from premature `"READY"` to truthful `"INDEXING"` on `SOURCE_CODE` creation/token renewal.
