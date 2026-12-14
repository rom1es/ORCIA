---
title: 'Periodic POLLING_24H Git Change Sweep in Trigger Dispatcher'
type: feature
ticket: '5'
created: '2026-12-14'
status: built
plan_conv_id: 'b4065e8a-b534-403e-871a-8e49ff1dcfdc'
baseline_revision: '848ff86cfecbe8e13e28efc6392e46db8420cc00' # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran:
  - arch-orcia
  - edge-case-hunter
  - verification-gap
review_loop_iteration: 1
context:
  - apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py
  - apps/worker/src/orcia_worker/roles.py
  - packages/orcia-connectors/src/orcia_connectors/git_transport.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py
  - .agent_check/tmp/scout_pack-story-periodic-polling-24h-git-change-sweep-in-trigger-dispatcher.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-17, REQ-18` | `INV-1, INV-2, INV-6` | `OKR-5`

**Problem:** `POLLING_24H` (`Sonde 24h`) `SOURCE_CODE` datasources never refresh automatically after creation because `trigger-dispatcher` only runs LogSink, CRON, and Outbox cycles without probing Git remotes.

**Approach:** Add a PG18-backed, advisory-locked `POLLING_24H` remote `HEAD` sweep using existing SSRF-validated `probe_git_remote` (`git ls-remote`, `$0` LLM, no clone) and wire it on a configurable cadence into `trigger_dispatcher_daemon.py` to update `last_probe_at` when unchanged or enqueue `codegraph_indexer` on `"indexing"` post-commit when remote `HEAD` changes.

## Boundaries & Constraints

**Always:**
- `INV-1`: Preserve `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` DAG (`lint-imports`=0; zero `orcia_connectors` in `orcia_core`; zero `docling`/`indexing_worker` in `trigger_dispatcher_daemon`), production files `<= 400 L`.
- `INV-2`: Serialize per datasource with pinned-connection `pg_try_advisory_lock(compute_datasource_sync_lock_key(ds_id))`, re-verify eligibility post-lock (no open DB txn across network `ls-remote`), atomically claim `codegraph_status='INDEXING'` before post-commit enqueue, and compensate via `mark_datasource_dispatch_failed_on_postgres18` on broker error.
- `INV-6`: Pass `L1a` unit (`>=80%` `diff-cover` + Tier-1 `trigger_dispatcher_daemon.py` `>=80%` branches), `L2` PG18/Redis `SharedIntegrationTopology`, `lint-imports`=0, `lint_spine.py`=0, and `T-D3` `thorough` review.
- Enforce SSRF/bound-URI validation (`validate_and_normalize_repo_uri`), ephemeral `0600` SSH/PAT resolution with secret scrubbing (`AD-23`), `$0` LLM cost, and fail-closed per-datasource error isolation.

**Never:**
- Alter existing LogSink, CRON, or Outbox dispatch loops in `trigger_dispatcher_daemon.py` or `roles.py`, or mount `gitnexus_graphs` on `apps/api`.
- Add deps outside `ARCHITECTURE-SPINE.md`, exceed `400 L` in `sql_datasource_freshness.py` (397 L), or invoke any LLM/clone on unchanged sweeps.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-17 | Unchanged remote `HEAD` | Due `POLLING_24H` `SOURCE_CODE` (`codegraph_enabled=TRUE`, `READY`/`SYNCED`), remote `HEAD == codegraph_head_sha` (case-insensitive) | `last_probe_at` updated, `freshness_status` stays `SYNCED`, `0` clones, `0` Dramatiq msgs, `$0` LLM | No error expected |
| REQ-17 | Empty remote repo | Due `POLLING_24H`, `probe.reachable=True`, `head_sha=None` | `last_probe_at` updated, `0` Dramatiq msgs | No error expected |
| REQ-18 | Changed remote `HEAD` (or `NULL` stored SHA) | Due `POLLING_24H`, remote `HEAD != codegraph_head_sha` | Atomic `UPDATE` sets `codegraph_status='INDEXING'` + `last_probe_at=now`; post-commit enqueues `1` `codegraph_indexer` msg on `"indexing"` | Broker failure logs `BROKER_DISPATCH_FAILED` and compensates to `SYNC_ERROR`/`ERROR` |
| INV-2 | Exclusions & not-due | `WEBHOOK_PUSH`, `PAUSED_REFERENT_RENEWAL_REQUIRED`, `DISABLED`/`codegraph_enabled=FALSE`, `INDEXING`, `DOCUMENT_KB`, or `last_probe_at > due_before` | Excluded by SQL query + post-lock recheck; `0` probes, `0` enqueues | No error expected |
| INV-2 | Advisory lock contention | Concurrent sweep or manual `POST .../sync` holds `compute_datasource_sync_lock_key(ds_id)` | `pg_try_advisory_lock` returns `False`; skipped (`skipped_locked+=1`), `0` probes, `0` enqueues | Unlock errors call `conn.invalidate()` in `BaseException`-safe `finally` |
| REQ-17 | Auth missing or `AUTH_FAILED` | Missing/expired PAT or SSH key, or `ls-remote` returns `AUTH_FAILED` | Marks `codegraph_status='PAUSED_REFERENT_RENEWAL_REQUIRED'`, `freshness_status='SYNC_ERROR'`, `last_probe_at=now`; `0` enqueues | Secrets scrubbed; batch continues |
| INV-1 | SSRF/invalid URI or transient probe error | Blocked/host-drift URI, or `TIMEOUT`/`UNREACHABLE`/`NOT_FOUND` | `last_probe_at=now`, `0` enqueues (SSRF/invalid URI also sets `SYNC_ERROR`/`ERROR`); batch continues | Fail-closed scrubbed log warning |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-periodic-polling-24h-git-change-sweep-in-trigger-dispatcher.md`.

- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_polling_sweep.py` *(new, `<=190` L)* -- `PollingSweepCandidate`, `list_due_polling_24h_datasources_pg18`, `get_polling_24h_candidate_on_conn`, `mark_polling_probe_unchanged_on_conn`, `claim_polling_24h_reindex_on_conn`, `mark_polling_probe_auth_paused_on_conn`, `mark_polling_probe_error_on_conn`.
- `apps/worker/src/orcia_worker/_git_polling_config.py` *(new, `<=115` L)* -- env cadence/tick/batch/timeout resolvers (with `math.isfinite` & 365d upper bound), `Polling24hSweepSummary`, `build_trigger_dispatcher_dramatiq_broker`, and `enqueue_codegraph_indexer_on_broker` (`queue="indexing"`, `actor="codegraph_indexer"`).
- `apps/worker/src/orcia_worker/_git_polling_sweep.py` *(new, `<=260` L)* -- `run_polling_24h_git_sweep_async` reusing `probe_git_remote`, `validate_and_normalize_repo_uri`, `compute_datasource_sync_lock_key`, `mark_datasource_dispatch_failed_on_postgres18`, `resolve_codegraph_indexer_token`, and `resolve_codegraph_ssh_private_key`, re-exporting `_git_polling_config` symbols.
- `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py` *(202 L -> `<=270` L; Tier-1)* -- extend `TriggerDispatcherCycleSummary` (defaulted `polling_24h_probed=0`, `polling_24h_enqueued=0`), invoke `run_polling_24h_git_sweep_async` in `run_trigger_dispatcher_cycle` (fail-closed, `hasattr(engine, "connect")` guard for test sentinels), add owned Dramatiq broker lifecycle + tick throttle + `resolve_worker_vault_cipher()` in `serve_trigger_dispatcher_daemon`.
- Untouched reused modules: `apps/worker/src/orcia_worker/roles.py` (delegates to `serve_trigger_dispatcher_daemon`), `packages/orcia-connectors/src/orcia_connectors/git_probe.py`, `packages/orcia-connectors/src/orcia_connectors/git_transport.py`, `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` (397 L).

## Tasks & Acceptance

**Execution:**
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_polling_sweep.py` -- create PG18 due-candidate query, post-lock recheck, and atomic unchanged/claim/auth-paused/error updates -- `REQ-17`, `REQ-18`, `INV-1`, `INV-2`.
- [x] `apps/worker/src/orcia_worker/_git_polling_sweep.py` -- implement SHA-gated `POLLING_24H` sweep with pinned-connection `pg_try_advisory_lock`, SSRF/auth resolution, `probe_git_remote`, post-commit `"indexing"` enqueue, and broker-failure compensation -- `REQ-17`, `REQ-18`, `INV-1`, `INV-2`.
- [x] `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py` -- wire throttled sweep & Dramatiq broker lifecycle into `run_trigger_dispatcher_cycle` and `serve_trigger_dispatcher_daemon` without altering existing LogSink/CRON/Outbox loops -- `REQ-17`, `REQ-18`, `INV-1`.
- [x] `tests/unit/test_polling_24h_git_sweep.py` + `tests/unit/test_core_worker_daemon_and_claim_check.py` + `tests/integration/api/test_polling_24h_git_sweep_postgres18.py` -- implement `AD-17` unit & PG18/Redis integration matrix -- `INV-6`, `OKR-5`.

**Acceptance Criteria:**
- OKR-5: `trigger-dispatcher` refreshes due `POLLING_24H` repos at `$0` LLM cost with `0` clones on unchanged SHAs, `1` post-commit `"indexing"` message per SHA change, `0` duplicate enqueues under advisory lock, and `>=80%` branch coverage on `trigger_dispatcher_daemon.py`.

## Implementation Notes

- **Verification Point 1 (PG18 Advisory Lock vs. Network `git ls-remote`):** `_sweep_one` in `apps/worker/src/orcia_worker/_git_polling_sweep.py` acquires session-level `pg_try_advisory_lock(compute_datasource_sync_lock_key(ds_id))` + `commit()` on one pinned `AsyncConnection`, re-verifies eligibility in a short `conn.begin()` block, keeps `conn.in_transaction() == False` across URI validation, credential decryption, and `probe_git_remote`, performs the state update/claim in a short `conn.begin()` block, enqueues post-commit (compensating via `mark_datasource_dispatch_failed_on_postgres18(..., conn=conn)` on broker failure), and always releases `pg_advisory_unlock` on the same pinned `conn` in a `BaseException`-safe `finally` block (`conn.invalidate()` on unlock errors).
- **Verification Point 2 (`codegraph_enabled = TRUE` Filter):** Verified against Story 2 (`_git_repo_runtime.py` clears `codegraph_head_sha = NULL` when `codegraph_enabled = False`), Story 5 ticket SSOT, and the frozen intent/plan: `sql_polling_sweep.py` filters `ds.source_nature = 'SOURCE_CODE' AND ds.sync_mode = 'POLLING_24H' AND ds.codegraph_enabled = TRUE AND ds.codegraph_status NOT IN ('DISABLED', 'INDEXING', 'PAUSED_REFERENT_RENEWAL_REQUIRED')` across list, post-lock recheck, unchanged-touch, and atomic claim queries.
- **File Budgets & Helper Split:** Extracted env/broker/summary helpers into `apps/worker/src/orcia_worker/_git_polling_config.py` (114 L) and re-exported them from `_git_polling_sweep.py` (255 L <= 260 L); `sql_polling_sweep.py` is 185 L (<= 190 L) and `trigger_dispatcher_daemon.py` is 261 L (<= 270 L). Untouched reused files (`roles.py`, `git_probe.py`, `git_transport.py`, `sql_datasource_freshness.py`) remain unmodified.

## Plan Change Log

- Extracted `apps/worker/src/orcia_worker/_git_polling_config.py` (114 L) from `_git_polling_sweep.py` during execution to keep `_git_polling_sweep.py` at 255 L (within the 260 L budget) while preserving all public re-exports and `lint-imports` = 0.

## Review Triage Log

- **arch-orcia (`pro`):** 0 Critical/High/Medium; 3 Low notes (`codegraph_enabled=TRUE` cross-story note kept per frozen plan; `cast(DatasourceWebhookContext, fresh)` safe with untouched `_git_repo_runtime.py`; stripped secret variants applied in `_git_polling_sweep.py`).
- **edge-case-hunter (`flash`, blind):** 1 finding (`_git_polling_config.py` `nan`/`inf`/huge `cadence_seconds` or `sweep_tick` causing `OverflowError` in `timedelta` or `nan` clamping) -> fixed with `math.isfinite` guard and `31_536_000.0` (365d) upper bound + unit tests.
- **verification-gap (`flash`):** 4 findings -> all 4 fixed: (1) PG18 `ex-cg-false` seeded with `codegraph_status='READY'` (`codegraph_enabled=False`) to prove SQL exclusion directly; (2) PG18 `AUTH_FAILED` test added asserting `PAUSED_REFERENT_RENEWAL_REQUIRED`/`SYNC_ERROR`/`last_probe_at` and subsequent exclusion; (3) `_probe` in unit tests now asserts received `pat_token` and `ssh_private_key_pem`; (4) daemon unit tests now assert `polling_broker` and `polling_vault_cipher` forwarding.

## Design Notes

- **Locking without holding DB txns across network I/O:** Acquire session `SELECT pg_try_advisory_lock(:k)` + `commit()` on one pinned `AsyncConnection` (shared 64-bit `compute_datasource_sync_lock_key` so manual sync and sweep mutually exclude); re-verify row eligibility and commit; run `probe_git_remote` with no open transaction; run atomic conditional `UPDATE` inside `async with conn.begin():`; enqueue post-commit; unlock in `BaseException`-safe `finally` (`conn.invalidate()` on unlock error).
- **Env configuration:** `ORCIA_POLLING_24H_CADENCE_SECONDS` (default `86400.0`, min `1.0`), `ORCIA_POLLING_24H_SWEEP_TICK_SECONDS` (default `60.0`, min `1.0`), `ORCIA_POLLING_24H_BATCH_LIMIT` (default `50`, `1..500`), `ORCIA_POLLING_24H_PROBE_TIMEOUT_SECONDS` (default `10.0`, `1.0..60.0`).
- **Broker & sentinel safety:** Default `TriggerDispatcherCycleSummary` new fields to `0`; guard `hasattr(engine, "connect")` for unit tests passing `object()` sentinel; use `StubBroker` under `ORCIA_ENV=test` unless `ORCIA_WORKER_STUB_BROKER=0` / `ORCIA_FORCE_REAL_RUNTIME=1` so `L1a` remains socket-hermetic.

## Verification

### AD-17 Test Delta

| Layer | Status | Target Files | Scope & Assertions |
| :--- | :--- | :--- | :--- |
| `L1a` Unit (Sweep) | `Create` | `tests/unit/test_polling_24h_git_sweep.py` | Full I/O matrix (unchanged/changed/NULL/empty SHA, case-insensitivity, lock skip, exclusions, SSRF/host-drift fail-closed, SSH/PAT resolution & forwarding + canary scrubbing, `AUTH_FAILED`->`PAUSED_REFERENT_RENEWAL_REQUIRED`, timeout/unreachable isolation, broker-failure compensation, `$0` LLM, finite/bounded env parsing, actor/queue parity with `orcia_worker.indexing_worker`). |
| `L1a` Unit (Daemon) | `Extend` | `tests/unit/test_core_worker_daemon_and_claim_check.py` | `trigger_dispatcher_daemon.py` Tier-1 branches (`>=80%`, achieved `99%`), sentinel guard, fail-closed sweep error isolation, `polling_broker` / `polling_vault_cipher` forwarding, owned broker close, and `sweep_tick` throttling. |
| `L1b` Contract | `N/A` | `—` | No HTTP routes, OpenAPI schema, or SSE payload changes. |
| `L2` Integration (`SharedIntegrationTopology` PG18/Redis) | `Create` | `tests/integration/api/test_polling_24h_git_sweep_postgres18.py` | Real PG18 + Redis + bare Git repo: unchanged sweep updates `last_probe_at` (`SYNCED`, `0` Redis msgs, no clone); new commit push triggers `codegraph_status='INDEXING'` + `1` `"indexing"` msg + `0` dupes on immediate re-sweep; `WEBHOOK_PUSH`/`PAUSED_REFERENT_RENEWAL_REQUIRED`/`DISABLED`/`codegraph_enabled=FALSE` (with `READY`)/`INDEXING`/`DOCUMENT_KB`/not-due exclusions; concurrent `pg_advisory_lock` skip + clean `pg_locks=0`; broker-down `SYNC_ERROR`/`ERROR` compensation; `AUTH_FAILED` pause & subsequent exclusion. |
| `L3` Component / UI | `N/A` | `—` | Worker daemon & PG18 persistence only; zero frontend edits. |
| `L4a` / `L4b` LLM / Perf | `N/A` | `—` | Deterministic `$0` LLM `git ls-remote` sweep; no LLM calls. |
| `Security` | `N/A` | `—` | Single Canonical Layer: SSRF, host-drift, and secret-scrubbing (`AD-23`) assertions verified in `tests/unit/test_polling_24h_git_sweep.py` without `tests/security/` duplication. |
| `L5` E2E | `N/A` | `—` | Worker background sweep & PG18 persistence only; zero user-facing HTTP or Playwright UI surface changes. |

**Commands:**
- `.venv/bin/pytest tests/unit/test_polling_24h_git_sweep.py tests/unit/test_core_worker_daemon_and_claim_check.py --no-cov -q` -- expected: all pass (`<1s` each).
- `.venv/bin/pytest tests/integration/api/test_polling_24h_git_sweep_postgres18.py --no-cov -q` -- expected: all PG18/Redis sweep tests pass.
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id story-periodic-polling-24h-git-change-sweep-in-trigger-dispatcher` -- expected: `passed=true`, `lint-imports=0`, `diff-cover>=80%`, Tier-1 `trigger_dispatcher_daemon.py>=80%`.
