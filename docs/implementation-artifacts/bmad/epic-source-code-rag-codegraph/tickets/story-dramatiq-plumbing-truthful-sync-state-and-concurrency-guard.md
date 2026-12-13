---
id: 1
type: story
title: "Dramatiq Plumbing, Truthful Sync State and Concurrency Guard"
parent: "epic-source-code-rag-codegraph"
covers: [REQ-01, REQ-02, REQ-03, REQ-04]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-6]
context:
  - apps/api/src/orcia_api/dependencies/core_and_lifespan.py
  - apps/api/src/orcia_api/routers/workspace_datasources.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_workspace_datasources_sync.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py
  - apps/worker/src/orcia_worker/broker.py
  - apps/worker/src/orcia_worker/codegraph_indexer.py
  - infra/docker/docker-compose.yml
  - infra/k8s/base/deployment-worker-indexing.yaml
after: []
refined: true
hitl: false
risk: high
---

# Dramatiq Plumbing, Truthful Sync State and Concurrency Guard

## Description

Wires Dramatiq `RedisBroker` in `apps/api` without violating the `AD-19` sibling-app DAG boundary, introduces a unified `orcia_worker.indexing_worker` entrypoint across Docker Compose and Kubernetes, replaces fake synchronous `SYNCED`/`READY` and 1-line stub behavior with truthful `INDEXING` transitions, and serializes concurrent datasource syncs via PostgreSQL `pg_try_advisory_lock` with strictly post-commit enqueuing.

## Requirements

- **REQ-01 (OKR-1) — API Dramatiq RedisBroker Lifespan:** WHEN `apps/api` starts, the lifespan setup shall configure `RedisBroker` (`StubBroker` in test mode) without importing `orcia_worker`.
- **REQ-02 (OKR-1) — Unified Worker Indexing Entrypoint:** WHEN `worker-indexing` boots in Compose or Kubernetes, `orcia_worker.indexing_worker` shall register `docling_indexer`, `codegraph_indexer`, and `rag_reindexer` on queues `default` and `indexing`.
- **REQ-03 (OKR-1) — Truthful Lifecycle Sync & Post-Commit Enqueue:** WHEN `POST`, relevant `PATCH`, or `POST .../sync` runs on `SOURCE_CODE`, the API shall omit stub chunks, set `INDEXING`, and enqueue post-commit.
- **REQ-04 (OKR-1) — Advisory Lock Sync Serialization:** IF concurrent sync calls target one datasource, THEN PostgreSQL `pg_try_advisory_lock` shall serialize execution without duplicate Dramatiq enqueues.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Architecture DAG `AD-19` / `AD-20` & `<= 400 L` files), `INV-2` (Truthful Source Health & Advisory Concurrency), `INV-6` (`AD-17` Quality Gates)
- Architecture guardrails: `orcia_api` enqueues Dramatiq messages by actor name and queue (`"indexing"`) without importing `orcia_worker`; `orcia_core` remains SDLC-agnostic and framework-free; zero `gitnexus_graphs` mount on `apps/api`.
- Must not change: Non-`SOURCE_CODE` blocking behavior (`HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` / `HTTP 503 ERR_RAG_REINDEX_IN_PROGRESS` per `AD-24.6` and `AD-24.7`), or existing OpenAPI contracts for `workspace_datasources` responses unless strictly backward-compatible.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | Given `apps/api` lifespan starts in prod or `ORCIA_ENV=test`, when broker helper inspects `dramatiq.get_broker()`, then `RedisBroker` or `StubBroker` is active | Message enqueue sends to queue `"indexing"` with zero `orcia_worker` imports (`lint-imports` = 0) | `L1a` unit test + `lint-imports` |
| REQ-02 | Given `orcia_worker.indexing_worker` is imported by Dramatiq CLI, when registered actors are inspected, then `docling_indexer`, `codegraph_indexer`, and `rag_reindexer` exist | Compose and K8s `worker-indexing` manifests target `orcia_worker.indexing_worker --queues default indexing` | `L1a` worker actor registry test |
| REQ-03 | Given a `SOURCE_CODE` datasource is created, updated (`uri`/`target_ref`/`codegraph_enabled`), or synced, when API commits, then `kb_chunks` has zero 1-line stubs and `codegraph_status='INDEXING'` | Post-commit Dramatiq message is enqueued once; `DELETE` cascades KB/edges and enqueues disk purge | `L1a` router unit + `L2` PG18/Redis integration |
| REQ-04 | Given two concurrent `POST .../sync` requests target the same datasource, when `pg_try_advisory_lock` contends, then only one enqueue succeeds | Second request returns safe non-duplicating `INDEXING` state or deterministic busy conflict without double dispatch | `L2` PG18 concurrency integration test |

Verify: Creating or syncing a `SOURCE_CODE` datasource leaves zero 1-line stub rows in `kb_chunks`, sets truthful `INDEXING` state in PG18, and dispatches one Dramatiq `codegraph_indexer` message on queue `indexing` after commit.

## References

- parent — `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/epic-source-code-rag-codegraph.md`, section Requirements
- api-lifespan — `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`, lifespan & Redis wiring
- api-router — `apps/api/src/orcia_api/routers/workspace_datasources.py`, `create_workspace_datasource` & `trigger_workspace_datasource_sync`
- core-sync — `packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_workspace_datasources_sync.py`, `trigger_workspace_datasource_sync_on_postgres18`
- core-mutations — `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py`, `create/update/delete_workspace_datasource_on_postgres18`
- infra — `infra/docker/docker-compose.yml` & `infra/k8s/base/deployment-worker-indexing.yaml`, `worker-indexing` command

## Notes

- High-risk check: Verify via `L2` PG18 integration test that a rolled-back DB transaction never leaves an orphaned message on the Redis/Stub broker, and that `pg_try_advisory_lock` uses a collision-safe 64-bit hash key scoped to `datasource_id` and releases cleanly.
- File size guardrail: Split any new Dramatiq enqueue helper into a dedicated module under `apps/api/src/orcia_api/dependencies/` if `core_and_lifespan.py` approaches 400 lines.
