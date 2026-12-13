---
id: 5
type: story
title: "Periodic POLLING_24H Git Change Sweep in Trigger Dispatcher"
parent: "epic-source-code-rag-codegraph"
covers: [REQ-17, REQ-18]
okrs: [OKR-5]
invariants: [INV-1, INV-2, INV-6]
context:
  - apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py
  - apps/worker/src/orcia_worker/roles.py
  - packages/orcia-connectors/src/orcia_connectors/git_transport.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py
after: [1, 2]
refined: true
hitl: false
risk: medium
---

# Periodic POLLING_24H Git Change Sweep in Trigger Dispatcher

## Description

Adds a periodic `POLLING_24H` (`Sonde 24h`) sweep loop inside `trigger-dispatcher` that probes remote `HEAD` SHAs via `git ls-remote` (`$0` LLM, no clone when unchanged) and enqueues `codegraph_indexer` onto the `indexing` queue only when a repository's `HEAD` commit changes.

## Requirements

- **REQ-17 (OKR-5) — Non-Cloning `POLLING_24H` Remote Probe:** WHEN `trigger-dispatcher` sweeps `POLLING_24H` (`Sonde 24h`) sources and remote `HEAD` equals `codegraph_head_sha`, it shall update `last_probe_at` without cloning.
- **REQ-18 (OKR-5) — SHA-Change Enqueue in `POLLING_24H` Sweep:** WHEN `git ls-remote` reports a changed `HEAD` SHA for a `POLLING_24H` datasource, `trigger-dispatcher` shall enqueue `codegraph_indexer` on `indexing`.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Architecture DAG & `<= 400 L` files), `INV-2` (Truthful Source Health & Advisory Concurrency), `INV-6` (`AD-17` Quality Gates)
- Architecture guardrails: Probe uses existing SSRF-validated URI checks and ephemeral `0600` SSH/PAT resolution without logging secrets (`AD-23`); `$0` LLM cost on unchanged sweeps; skips `PAUSED_REFERENT_RENEWAL_REQUIRED` and `WEBHOOK_PUSH` datasources.
- Must not change: Existing trigger/webhook dispatch loops in `trigger_dispatcher_daemon.py` or `roles.py`, and must not mount `gitnexus_graphs` on `apps/api`.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-17 | Given a `SOURCE_CODE` datasource with `sync_mode='POLLING_24H'` due for probe and matching remote `HEAD`, when sweep runs, then no clone occurs | `last_probe_at` updates in PG18, `0` Dramatiq messages enqueued, and `freshness_status` stays `SYNCED` | `L1a` unit + `L2` PG18 sweep test |
| REQ-18 | Given a `POLLING_24H` datasource whose bare remote advanced to a new commit SHA, when sweep runs, then indexing dispatches | `codegraph_status` transitions to `INDEXING` and one `codegraph_indexer` message lands on queue `indexing` | `L2` PG18/Redis integration test |

Verify: Running the `POLLING_24H` sweep against an unchanged bare Git repository updates `last_probe_at` without cloning or enqueueing, and pushing a new commit triggers one `codegraph_indexer` enqueue on the next due sweep.

## References

- parent — `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/epic-source-code-rag-codegraph.md`, section Requirements
- daemon — `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py`, trigger dispatcher loop
- roles — `apps/worker/src/orcia_worker/roles.py`, `trigger-dispatcher` role runner
- git-transport — `packages/orcia-connectors/src/orcia_connectors/git_transport.py`, remote `ls-remote` & credential helpers
- freshness — `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py`, `update_datasource_freshness_state`

## Notes

- Design note: Bound the sweep interval via env configuration (default 24h cadence / configurable poll tick) and guard duplicate sweeps with `last_probe_at` + advisory lock or atomic conditional `UPDATE ... WHERE codegraph_status != 'INDEXING'`.
