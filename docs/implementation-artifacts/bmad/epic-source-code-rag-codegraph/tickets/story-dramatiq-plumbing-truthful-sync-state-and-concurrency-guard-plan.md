---
title: 'Dramatiq Plumbing, Truthful Sync State and Concurrency Guard'
type: feature
ticket: '1'
created: '2026-12-13'
status: built
baseline_revision: 'e8b3bf7b07a656ce557c332f5227c5e5f246894b' # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 0
context:
  - apps/api/src/orcia_api/dependencies/core_and_lifespan.py
  - apps/api/src/orcia_api/routers/workspace_datasources.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_workspace_datasources_sync.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py
  - apps/worker/src/orcia_worker/broker.py
  - apps/worker/src/orcia_worker/codegraph_indexer.py
  - infra/docker/docker-compose.yml
  - infra/k8s/base/deployment-worker-indexing.yaml
  - .agent_check/tmp/scout_pack-story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-01, REQ-02, REQ-03, REQ-04` | `INV-1, INV-2, INV-6` | `OKR-1`

**Problem:** `apps/api` lacks Dramatiq `RedisBroker` setup, `worker-indexing` loads only `docling_indexer` on queue `indexing`, and `SOURCE_CODE` sync writes a 1-line `kb_chunks` stub while faking `SYNCED`/`READY` without concurrency control or worker dispatch.

**Approach:** Add a decoupled Dramatiq broker/enqueue helper in `apps/api`, unify `orcia_worker.indexing_worker` across Compose/K8s/roles, make `SOURCE_CODE` lifecycle mutations truthful with post-commit dispatch (plus broker-failure compensation and idempotent `DELETE` cleanup), and serialize concurrent syncs via same-connection `pg_try_advisory_lock`.

## Boundaries & Constraints

**Always:**
- `INV-1`: Preserve `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` DAG (`lint-imports`=0, 0 `orcia_worker` imports in `apps/api`, framework-free `orcia_core`), files `<=400` L.
- `INV-2`: Acquire/release `pg_try_advisory_lock` on one pinned PG18 connection (64-bit `datasource_id` key), withhold `SYNCED`/`READY` until worker finishes, enqueue strictly post-commit, and compensate to `SYNC_ERROR`/`ERROR` if enqueue fails.
- `INV-6`: Pass `L1a` unit (incl. API↔worker actor/queue parity), `L2` PG18/Redis `SharedIntegrationTopology`, `diff-cover >=80%`, `lint-imports`=0, `lint_spine.py`=0.
- Preserve non-`SOURCE_CODE` `422`/`503` blocking (`AD-24.6`/`AD-24.7`) and backward-compatible `workspace_datasources` OpenAPI contracts.

**Never:**
- Mount `gitnexus_graphs` on `apps/api`, import `orcia_worker`/`docling` from `apps/api`, or add deps outside `ARCHITECTURE-SPINE.md`.
- Reach into Story `2` (Git/AST/RRF indexing), Story `3` (URI auth), Story `4` (`codegraph_*` tools), or Story `5` (`POLLING_24H` sweep).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | API broker init | Prod (`REDIS_URL`) vs `ORCIA_ENV=test` | `RedisBroker` vs `StubBroker`; `"default"` & `"indexing"` declared; 0 `orcia_worker` imports | Enqueue declares `"indexing"`; broker closed on shutdown |
| REQ-02 | Worker entrypoint | `import orcia_worker.indexing_worker` | Registers `docling_indexer`, `codegraph_indexer`, `rag_reindexer`; manifests run `--queues default indexing` | Parity unit test locks API constants to worker registry |
| REQ-03 | `SOURCE_CODE` `POST`/`PATCH`/`sync` | Create, `uri`/`target_ref`/`codegraph_enabled` update, or sync | 0 stub `kb_chunks`; `codegraph_status='INDEXING'` (if enabled); `freshness_status!='SYNCED'`; 1 post-commit msg | Rollback/alias-only `PATCH` sends 0 msgs; broker failure sets `freshness_status='SYNC_ERROR'` + `codegraph_status='ERROR'` (logged `BROKER_DISPATCH_FAILED`) |
| REQ-03 | `SOURCE_CODE` `DELETE` | Delete datasource (with or without KB/edges/disk dir) | Cascades `kb_documents`/`kb_chunks`, deletes `code_graph_edges`, enqueues 1 post-commit purge msg | `404`/`409` sends 0 msgs; missing disk dir or purge-enqueue error never fails `DELETE` |
| REQ-04 | Concurrent sync | Two simultaneous `POST .../sync` on same datasource | Winner locks, commits, enqueues 1 msg, unlocks on same conn; contender mutates nothing, sends 0 msgs, returns `INDEXING` | Inner txn error rolls back before `finally` unlock; unlock error calls `conn.invalidate()` |
| INV-2 | Non-`SOURCE_CODE` sync | `DOCUMENT_KB` w/o embedding model or during reindex | Existing `422`/`503` preserved | 0 `codegraph_indexer` msgs |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard.md`.

- `apps/api/src/orcia_api/dependencies/_dramatiq_broker.py` *(new, `<=120` L)* -- `CODEGRAPH_INDEXER_ACTOR_NAME`, `CODEGRAPH_INDEXER_QUEUE_NAME`, `DEFAULT_INDEXING_QUEUES`, `configure_api_dramatiq_broker`, `enqueue_codegraph_indexer_message`, `close_api_dramatiq_broker`.
- `apps/api/src/orcia_api/dependencies/{core_and_lifespan.py,_lifespan_infra.py}` + `apps/api/pyproject.toml` -- lifespan init/close + `"dramatiq[redis]>=1.17.0"`.
- `apps/worker/src/orcia_worker/indexing_worker.py` *(new, `<=60` L)* + `codegraph_indexer.py` -- registers 3 actors (`register_indexing_actors`); harden `purge_confined_graph_dir` against missing/TOCTOU dirs and skip DB update when `ds_ctx is None`.
- `infra/docker/docker-compose.yml`, `infra/k8s/base/deployment-worker-indexing.yaml`, `packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py`, `pyproject.toml` -- `--queues default indexing` + Contract 5 forbidding `orcia_worker.indexing_worker` in API/orchestration.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/{sql_workspace_datasources_mutations.py,_sql_workspace_datasources_sync.py}` -- truthful `INDEXING`, `mark_datasource_dispatch_failed_on_postgres18`, idempotent `DELETE` `code_graph_edges` cleanup, 64-bit `compute_datasource_sync_lock_key`, same-connection `pg_try_advisory_lock`.
- `apps/api/src/orcia_api/routers/workspace_datasources.py` -- drop `SOURCE_CODE` stub; post-commit enqueue with `SYNC_ERROR`/`ERROR` fallback (`POST`/`PATCH`/`sync`) and best-effort purge (`DELETE`).
- `tests/integration/api/test_story_18_1_workspace_sources_postgres18.py` & `test_story_24_2_triggers_dna_waivers_postgres18.py` -- align obsolete `SYNCED`/stub assertions.

## Tasks & Acceptance

**Execution:**
- [x] `apps/api/src/orcia_api/dependencies/{_dramatiq_broker.py,core_and_lifespan.py,_lifespan_infra.py}` + `apps/api/pyproject.toml` -- broker lifespan, exported actor/queue constants, enqueue helper -- `REQ-01`, `INV-1`.
- [x] `apps/worker/src/orcia_worker/{indexing_worker.py,codegraph_indexer.py}` + `docker-compose.yml` + `deployment-worker-indexing.yaml` + `tier2_sandbox.py` + `pyproject.toml` -- unified entrypoint & idempotent `purge_confined_graph_dir` -- `REQ-02`, `REQ-03`, `INV-1`.
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/{_sql_workspace_datasources_sync.py,sql_workspace_datasources_mutations.py}` -- pinned-connection `pg_try_advisory_lock`, truthful states, dispatch-failure compensation, idempotent `DELETE` -- `REQ-03`, `REQ-04`, `INV-2`.
- [x] `apps/api/src/orcia_api/routers/workspace_datasources.py` -- remove stub, post-commit dispatch & broker-error fallback -- `REQ-03`, `REQ-04`.
- [x] `tests/unit/test_dramatiq_plumbing_and_indexing_worker.py` + `tests/integration/api/test_workspace_datasource_sync_dramatiq_postgres18.py` + `tests/integration/api/test_workspace_datasource_advisory_lock_postgres18.py` + `test_story_18_1_*` + `test_story_17_4_*` + `test_story_24_2_*` -- implement `AD-17` matrix -- `INV-6`, `OKR-1`.

**Acceptance Criteria:**
- OKR-1: `SOURCE_CODE` lifecycle mutations record 0 premature `SYNCED`/`READY` states, 0 stub chunks, 0 `apps/api -> orcia_worker` imports, 0 stuck `INDEXING` rows on broker outage, and 1 post-commit `"indexing"` message per non-contended trigger.

## Implementation Notes

## Plan Change Log

## Review Triage Log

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

## Design Notes

- **Connection affinity (`pg_try_advisory_lock`):** Hold ONE checked-out `AsyncConnection` via `async with engine.connect() as conn:` for the full lifecycle (never returned to pool mid-operation): acquire `SELECT pg_try_advisory_lock(:k)` + `await conn.commit()`, mutate inside `async with conn.begin():`, run post-commit enqueue (and compensation if enqueue fails) on `conn`, then in `finally:` run `SELECT pg_advisory_unlock(:k)` + `await conn.commit()` with `except Exception: await conn.invalidate()` so a broken connection can never return to the pool holding a session lock. Key: signed 64-bit `blake2b(f"orcia:datasource_sync:{ds_id}", digest_size=8)`.
- **Post-commit enqueue failure fallback:** PG18 CHECK constraints permit `freshness_status='SYNC_ERROR'` and `codegraph_status='ERROR'` (not `'FAILED'`). On broker exception after commit (`POST`/`PATCH`/`sync`), log `reason="BROKER_DISPATCH_FAILED"`, run compensating `UPDATE` to `freshness_status='SYNC_ERROR'` and `codegraph_status='ERROR'` (if enabled), and return the updated record (never stuck in `INDEXING`). On `DELETE`, log warning and succeed (DB already deleted).
- **Queue declaration & parity:** Declare `"default"` and `"indexing"` (pure in-memory; avoids `StubBroker` `QueueNotFound`). Never call `broker.get_actor(...)` in `apps/api`. Export constants in `_dramatiq_broker.py` and verify parity against `orcia_worker.indexing_worker` in `L1a`.
- **Idempotent `DELETE`:** `kb_documents`/`kb_chunks` cascade via FK; `code_graph_edges` deleted by `(workspace_id, uri)` (0-row safe); `purge_confined_graph_dir` catches `FileNotFoundError` and handles missing dirs/files cleanly; `execute_codegraph_index_job_async` skips DB update when `ds_ctx is None`.
- **Backward compatibility:** Preserve `evaluate_codegraph_governance_health` default fallback and `create/update_workspace_datasource_on_postgres18` AST signatures.

## Verification

### AD-17 Test Delta

| Layer | Status | Target Files | Scope & Assertions |
| :--- | :--- | :--- | :--- |
| `L1a` Unit | `Create` | `tests/unit/test_dramatiq_plumbing_and_indexing_worker.py`; `tests/unit/infra/test_story_18_4_docker_compose_gitnexus_isolation.py` | `RedisBroker`/`StubBroker` selection & shutdown close, `"indexing"` enqueue, 0 `orcia_worker` imports in API, **API↔worker actor/queue parity**, Compose/K8s/role `--queues default indexing` & no `gitnexus_graphs` on `api`, 64-bit lock key, `purge_confined_graph_dir` missing-dir/TOCTOU idempotency, router stub omission & broker-failure fallback. |
| `L1b` Contract | `N/A` | `—` | No new HTTP routes, OpenAPI schema changes, or SSE payload changes (`openapi-check` verified). |
| `L2` Integration (`SharedIntegrationTopology` PG18/Redis) | `Create` | `tests/integration/api/test_workspace_datasource_sync_dramatiq_postgres18.py`; `tests/integration/api/test_workspace_datasource_advisory_lock_postgres18.py`; `test_story_18_1_*`; `test_story_17_4_*`; `test_story_24_2_*` | Real PG18+Redis: 0 stub `kb_chunks`, truthful `INDEXING`, 1 post-commit msg, 0 msgs on rollback/alias-PATCH/DOC-DELETE/404; broker-down `POST`/`PATCH`/`sync` transitions to `SYNC_ERROR`/`ERROR`; idempotent `DELETE` cascades KB/`code_graph_edges` (sibling URI safe) + purge msg; same-connection `pg_try_advisory_lock` contention & clean unlock (`pg_locks` = 0); non-`SOURCE_CODE` `422`/`503` preserved. |
| `L3` Component / UI | `N/A` | `—` | Backend plumbing & PG18/Dramatiq lifecycle only; zero React/frontend edits. |
| `L4` Eval / LLM | `N/A` | `—` | No LLM prompts, agents, or retrieval ranking changed (`L4a` cassette unchanged). |
| `Security` | `N/A` | `—` | Existing RBAC/tenant/SSRF/path-confinement guards preserved and covered by `tests/security/` suite; no new auth/permission boundaries. |
| `L5` E2E | `N/A` | `—` | Covered at API + PG18 + Redis boundary via `L2`; Playwright E2E out of Story 1 scope (`Stories 2-5`). |

**Commands:**
- `.venv/bin/pytest tests/unit/test_dramatiq_plumbing_and_indexing_worker.py tests/unit/infra/test_story_18_4_docker_compose_gitnexus_isolation.py tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py --no-cov -q` -- pass.
- `.venv/bin/pytest tests/integration/api/test_workspace_datasource_sync_dramatiq_postgres18.py tests/integration/api/test_workspace_datasource_advisory_lock_postgres18.py tests/integration/api/test_story_18_1_workspace_sources_postgres18.py tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py --no-cov -q` -- pass.
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --story-id story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard` -- PASS.
