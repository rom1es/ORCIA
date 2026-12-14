---
date: 2026-12-13
story: "story-periodic-polling-24h-git-change-sweep-in-trigger-dispatcher"
domain: "Worker / Source Code RAG (feature)"
summary: "Add a periodic `POLLING_24H` (`Sonde 24h`) sweep in `trigger-dispatcher` running `git ls-remote` and enqueueing `codegraph_indexer` only when remote `HEAD` differs from `codegraph_head_sha`."
status: built
route: dispatch
baseline_commit: "848ff86cfecbe8e13e28efc6392e46db8420cc00" # pragma: allowlist secret
review_loop_iteration: 1
---

# story-periodic-polling-24h-git-change-sweep-in-trigger-dispatcher — Periodic POLLING_24H Git Change Sweep in Trigger Dispatcher

- **Date**: 2026-12-13
- **Story / Sprint Key**: `story-periodic-polling-24h-git-change-sweep-in-trigger-dispatcher`
- **Capability(ies)**: `REQ-17`, `REQ-18`
- **Author / Context**: Add a periodic `POLLING_24H` (`Sonde 24h`) sweep in `trigger-dispatcher` running `git ls-remote` and enqueueing `codegraph_indexer` only when remote `HEAD` differs from `codegraph_head_sha`. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** `REQ-17, REQ-18` | `INV-1, INV-2, INV-6` | `OKR-5`

**Problem:** `POLLING_24H` (`Sonde 24h`) `SOURCE_CODE` datasources never refresh automatically after creation because `trigger-dispatcher` only runs LogSink, CRON, and Outbox cycles without probing Git remotes.

**Approach:** Add a PG18-backed, advisory-locked `POLLING_24H` remote `HEAD` sweep using existing SSRF-validated `probe_git_remote` (`git ls-remote`, `$0` LLM, no clone) and wire it on a configurable cadence into `trigger_dispatcher_daemon.py` to update `last_probe_at` when unchanged or enqueue `codegraph_indexer` on `"indexing"` post-commit when remote `HEAD` changes.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-13T23:07:13Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-periodic-polling-24h-git-change-sweep-in-trigger-dispatcher.md`
- **Story ID**: `story-periodic-polling-24h-git-change-sweep-in-trigger-dispatcher`
- **Targets**: `4` | **Query tokens**: `24h, change, dispatcher, git, periodic, polling, req, sweep, trigger`
- **Scope Ceiling**: `4/15` files
- **Risk Tier Hint**: `Tier-1 (branches>=80%, mutmut>=75%)`
- **Tier-1 Files**: `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py`

#### 1. Target Symbols & Line Ranges
- `apps/worker/src/orcia_worker/roles.py` (`112` L, compact): 2 symbol(s)
- `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py` (`202` L, bounded-read required (>200 L)): 3 symbol(s)
- `packages/orcia-connectors/src/orcia_connectors/git_transport.py` (`302` L, bounded-read required (>200 L)): 8 symbol(s)
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` (`397` L, bounded-read required (>200 L)): 6 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/worker/src/orcia_worker/roles.py:27-41` | `async def _serve_signal_loop` |
| `apps/worker/src/orcia_worker/roles.py:44-97` | `def main` |
| `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py:47-52` | `class TriggerDispatcherCycleSummary` |
| `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py:55-88` | `async def run_trigger_dispatcher_cycle` |
| `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py:91-195` | `async def serve_trigger_dispatcher_daemon` |
| `packages/orcia-connectors/src/orcia_connectors/git_transport.py:33-47` | `class GitTransportError` |
| `packages/orcia-connectors/src/orcia_connectors/git_transport.py:50-65` | `class GitTransportAuthError` |
| `packages/orcia-connectors/src/orcia_connectors/git_transport.py:69-76` | `class GitShallowSyncResult` |
| `packages/orcia-connectors/src/orcia_connectors/git_transport.py:79-99` | `def _validate_target_ref` |
| `packages/orcia-connectors/src/orcia_connectors/git_transport.py:102-128` | `def _build_git_env` |
| `packages/orcia-connectors/src/orcia_connectors/git_transport.py:131-176` | `def _build_sync_argv` |
| `packages/orcia-connectors/src/orcia_connectors/git_transport.py:179-188` | `def _parse_head_sha` |
| `packages/orcia-connectors/src/orcia_connectors/git_transport.py:191-302` | `async def sync_git_repository_shallow` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:29-51` | `class DatasourceWebhookContext` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:54-121` | `async def get_datasource_webhook_context_from_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:124-210` | `async def record_webhook_delivery_and_outbox` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:213-259` | `async def update_datasource_freshness_state` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:262-347` | `async def resolve_codegraph_indexer_token` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:350-397` | `async def resolve_codegraph_ssh_private_key` |

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` [legacy-story-file] *(via query-match)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L107, `test_can_manage_workspace_codegraph_matrix`:L224, `test_codegraph_read_span_anti_path_traversal`:L261, `test_codegraph_read_span_bounds_validation`:L278 (+3)] *(via reverse_import:orcia_connectors.git_transport, reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness)*
- `tests/security/test_secret_pii_telemetry_redaction_matrix.py` [canonical; parametrize: `test_secret_canary_redacted_across_logs_otel_outbox_and_sse`:L77, `test_pii_canary_redacted_across_logs_otel_outbox_and_sse_preserving_actor_email`:L148] *(via reverse_import:orcia_worker)*
##### Unit (`tests/unit/`)
- `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py` [canonical; parametrize: `test_shallow_clone_public_https_argv_env_and_sha`:L71] *(via reverse_import:orcia_connectors.git_transport, reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness)*
- `tests/unit/test_git_repo_rag_indexer_and_rrf_hygiene.py` [canonical; parametrize: `test_actor_engine_cipher_embedding_resolution_and_finally_cleanup`:L91] *(via reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness, reverse_import:orcia_worker)*
- `tests/unit/test_story_7_2_triggers_and_self_trigger_guard.py` [legacy-story-file] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.roles)*
- `tests/unit/connectors/test_git_deploy_key_and_probe.py` [canonical] *(via query-match)*
- `tests/unit/core/test_process_orchestration_dispatcher.py` [canonical] *(via query-match)*
- `tests/unit/infra/test_story_18_4_docker_compose_gitnexus_isolation.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit)*
- `tests/unit/test_change_password_current_check_and_pg_hydration.py` [canonical] *(via query-match)*
- `tests/unit/test_story_24_2_triggers_dna_pg18.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_core_worker_daemon_and_claim_check.py` [canonical] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.trigger_dispatcher_daemon)*
- `tests/unit/test_dramatiq_plumbing_and_indexing_worker.py` [canonical] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.codegraph_indexer)*
- `tests/unit/test_durable_orchestration_and_blackboard.py` [canonical] *(via reverse_import:orcia_worker)*
- `tests/unit/test_epic_7_review_fixes.py` [canonical] *(via reverse_import:orcia_worker)*
- `tests/unit/test_epics_1_7_vertical_wiring.py` [canonical] *(via reverse_import:orcia_worker)*
- `tests/unit/test_hybrid_rag_and_tripartite.py` [canonical] *(via reverse_import:orcia_worker)*
- `tests/unit/test_orcia_core_and_api.py` [canonical] *(via reverse_import:orcia_worker)*
- `tests/unit/test_rag_reindexer_vault_cipher_and_http_closure.py` [canonical] *(via reverse_import:orcia_worker)*
- `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py` [legacy-story-file] *(via reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness, reverse_import:orcia_worker)*
- `tests/unit/test_story_22_3_folders_notifications_and_broker.py` [legacy-story-file] *(via reverse_import:orcia_worker)*
- `tests/unit/test_story_3_2b_persistence_dbos_otel.py` [legacy-story-file] *(via reverse_import:orcia_worker)*
- *(+5 more)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_git_repo_indexing_pruning_and_rrf_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_worker, reverse_import:orcia_worker._git_repo_runtime)*
- `tests/integration/api/test_story_7_2_triggers_concurrency_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
- `tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
- `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness, reverse_import:orcia_worker)*
- `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_worker)*
- `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_worker)*
- `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_worker)*
- `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_worker)*
- `tests/integration/test_story_3_2c_outbox_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_worker)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/src/__tests__/story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-7-2-studio-triggers-modal-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-guided-git-sources-onboarding-and-unified-health.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/story-24-2-five-tabs-and-triggers-modal.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-054` | Connector Hub (Git, Jira, Confluence, SMTP_MAIL) and secret management | feature | live | runtime | UJ-15 | 1 |
| `CAP-201` | Autonomous execution under contract, idempotent event triggers, and p… | feature | live | runtime | UJ-11, UJ-12 | 2 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |
| `apps/web/src/__tests__/setup/openApiRequestValidator.ts` | Vitest setup/mock helper module. | `validateRequestAgainstOpenApi` |

**Always:**
- `INV-1`: Preserve `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` DAG (`lint-imports`=0; zero `orcia_connectors` in `orcia_core`; zero `docling`/`indexing_worker` in `trigger_dispatcher_daemon`), production files `<= 400 L`.
- `INV-2`: Serialize per datasource with pinned-connection `pg_try_advisory_lock(compute_datasource_sync_lock_key(ds_id))`, re-verify eligibility post-lock (no open DB txn across network `ls-remote`), atomically claim `codegraph_status='INDEXING'` before post-commit enqueue, and compensate via `mark_datasource_dispatch_failed_on_postgres18` on broker error.
- `INV-6`: Pass `L1a` unit (`>=80%` `diff-cover` + Tier-1 `trigger_dispatcher_daemon.py` `>=80%` branches), `L2` PG18/Redis `SharedIntegrationTopology`, `lint-imports`=0, `lint_spine.py`=0, and `T-D3` `thorough` review.
- Enforce SSRF/bound-URI validation (`validate_and_normalize_repo_uri`), ephemeral `0600` SSH/PAT resolution with secret scrubbing (`AD-23`), `$0` LLM cost, and fail-closed per-datasource error isolation.

**Never:**
- Alter existing LogSink, CRON, or Outbox dispatch loops in `trigger_dispatcher_daemon.py` or `roles.py`, or mount `gitnexus_graphs` on `apps/api`.
- Add deps outside `ARCHITECTURE-SPINE.md`, exceed `400 L` in `sql_datasource_freshness.py` (397 L), or invoke any LLM/clone on unchanged sweeps.

### 1.3 Acceptance Criteria
- OKR-5: `trigger-dispatcher` refreshes due `POLLING_24H` repos at `$0` LLM cost with `0` clones on unchanged SHAs, `1` post-commit `"indexing"` message per SHA change, `0` duplicate enqueues under advisory lock, and `>=80%` branch coverage on `trigger_dispatcher_daemon.py`.

- **Ticket `verify`**: Worker unit and PG18/Redis integration tests confirm `last_probe_at` updates with zero clone/enqueue on matching SHA and `indexing` queue dispatch on SHA change.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-17 | Unchanged remote `HEAD` | Due `POLLING_24H` `SOURCE_CODE` (`codegraph_enabled=TRUE`, `READY`/`SYNCED`), remote `HEAD == codegraph_head_sha` (case-insensitive) | `last_probe_at` updated, `freshness_status` stays `SYNCED`, `0` clones, `0` Dramatiq msgs, `$0` LLM | No error expected |
| REQ-17 | Empty remote repo | Due `POLLING_24H`, `probe.reachable=True`, `head_sha=None` | `last_probe_at` updated, `0` Dramatiq msgs | No error expected |
| REQ-18 | Changed remote `HEAD` (or `NULL` stored SHA) | Due `POLLING_24H`, remote `HEAD != codegraph_head_sha` | Atomic `UPDATE` sets `codegraph_status='INDEXING'` + `last_probe_at=now`; post-commit enqueues `1` `codegraph_indexer` msg on `"indexing"` | Broker failure logs `BROKER_DISPATCH_FAILED` and compensates to `SYNC_ERROR`/`ERROR` |
| INV-2 | Exclusions & not-due | `WEBHOOK_PUSH`, `PAUSED_REFERENT_RENEWAL_REQUIRED`, `DISABLED`/`codegraph_enabled=FALSE`, `INDEXING`, `DOCUMENT_KB`, or `last_probe_at > due_before` | Excluded by SQL query + post-lock recheck; `0` probes, `0` enqueues | No error expected |
| INV-2 | Advisory lock contention | Concurrent sweep or manual `POST .../sync` holds `compute_datasource_sync_lock_key(ds_id)` | `pg_try_advisory_lock` returns `False`; skipped (`skipped_locked+=1`), `0` probes, `0` enqueues | Unlock errors call `conn.invalidate()` in `BaseException`-safe `finally` |
| REQ-17 | Auth missing or `AUTH_FAILED` | Missing/expired PAT or SSH key, or `ls-remote` returns `AUTH_FAILED` | Marks `codegraph_status='PAUSED_REFERENT_RENEWAL_REQUIRED'`, `freshness_status='SYNC_ERROR'`, `last_probe_at=now`; `0` enqueues | Secrets scrubbed; batch continues |
| INV-1 | SSRF/invalid URI or transient probe error | Blocked/host-drift URI, or `TIMEOUT`/`UNREACHABLE`/`NOT_FOUND` | `last_probe_at=now`, `0` enqueues (SSRF/invalid URI also sets `SYNC_ERROR`/`ERROR`); batch continues | Fail-closed scrubbed log warning |

- **Locking without holding DB txns across network I/O:** Acquire session `SELECT pg_try_advisory_lock(:k)` + `commit()` on one pinned `AsyncConnection` (shared 64-bit `compute_datasource_sync_lock_key` so manual sync and sweep mutually exclude); re-verify row eligibility and commit; run `probe_git_remote` with no open transaction; run atomic conditional `UPDATE` inside `async with conn.begin():`; enqueue post-commit; unlock in `BaseException`-safe `finally` (`conn.invalidate()` on unlock error).
- **Env configuration:** `ORCIA_POLLING_24H_CADENCE_SECONDS` (default `86400.0`, min `1.0`), `ORCIA_POLLING_24H_SWEEP_TICK_SECONDS` (default `60.0`, min `1.0`), `ORCIA_POLLING_24H_BATCH_LIMIT` (default `50`, `1..500`), `ORCIA_POLLING_24H_PROBE_TIMEOUT_SECONDS` (default `10.0`, `1.0..60.0`).
- **Broker & sentinel safety:** Default `TriggerDispatcherCycleSummary` new fields to `0`; guard `hasattr(engine, "connect")` for unit tests passing `object()` sentinel; use `StubBroker` under `ORCIA_ENV=test` unless `ORCIA_WORKER_STUB_BROKER=0` / `ORCIA_FORCE_REAL_RUNTIME=1` so `L1a` remains socket-hermetic.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_polling_sweep.py` -- create PG18 due-candidate query, post-lock recheck, and atomic unchanged/claim/auth-paused/error updates -- `REQ-17`, `REQ-18`, `INV-1`, `INV-2`.
- [x] `apps/worker/src/orcia_worker/_git_polling_sweep.py` -- implement SHA-gated `POLLING_24H` sweep with pinned-connection `pg_try_advisory_lock`, SSRF/auth resolution, `probe_git_remote`, post-commit `"indexing"` enqueue, and broker-failure compensation -- `REQ-17`, `REQ-18`, `INV-1`, `INV-2`.
- [x] `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py` -- wire throttled sweep & Dramatiq broker lifecycle into `run_trigger_dispatcher_cycle` and `serve_trigger_dispatcher_daemon` without altering existing LogSink/CRON/Outbox loops -- `REQ-17`, `REQ-18`, `INV-1`.
- [x] `tests/unit/test_polling_24h_git_sweep.py` + `tests/unit/test_core_worker_daemon_and_claim_check.py` + `tests/integration/api/test_polling_24h_git_sweep_postgres18.py` -- implement `AD-17` unit & PG18/Redis integration matrix -- `INV-6`, `OKR-5`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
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

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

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
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.69 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 6.90 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 12.14 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.22 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.32 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 1.94 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 8.68 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |
| `coverage-gate` | `PASS` | 0 | 0.28 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/agent_check_lib/coverage_gate.…` |
| `diff-cover` | `PASS` | 0 | 0.36 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m diff_cover.diff_cover_tool /home/ro…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `34,036,182` / `12,292,213` |
| Weighted Cost / Pro Share | `8,008,397.25` units / `19.0%` |
| Cache Hit / Duplicate `read_file` Rate | `94.1%` / `3.3%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `77d8d283-ce77-4297-8de4-a7a029c575bc, 8e0a35db-a2c7-40bd-8076-9b3290d1c154, 9b716c15-356b-4dec-8f36-ccfcf782b75a, b4065e8a-b534-403e-871a-8…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 97 | 26,236,267 | 95.7% | 159,558 | 4,275,481.00 | 53.4% |
| `gemini-4-hydrogen-tiered-high` | 27 | 1,953,619 | 88.2% | 48,793 | 598,447.40 | 7.5% |
| `gemini-4-hydrogen-tiered-xhigh` | 18 | 1,909,505 | 90.9% | 39,593 | 1,519,347.00 | 19.0% |
| `gemini-4-neon-high` | 38 | 3,936,791 | 87.6% | 60,978 | 1,615,121.85 | 20.2% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 22 | 6,381,616 |
| `other_tool` | 12 | 2,876,824 |
| `read_docs` | 2 | 41,504 |
| `read_src` | 62 | 7,134,053 |
| `read_test` | 18 | 2,383,997 |
| `run_test_or_check` | 31 | 8,095,580 |
| `shell_explore` | 17 | 3,649,566 |
| `write_docs` | 1 | 349,556 |
| `write_src` | 8 | 1,310,850 |
| `write_test` | 7 | 1,812,636 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
- Extracted `apps/worker/src/orcia_worker/_git_polling_config.py` (114 L) from `_git_polling_sweep.py` during execution to keep `_git_polling_sweep.py` at 255 L (within the 260 L budget) while preserving all public re-exports and `lint-imports` = 0.
- **Review Triage Log**:
- **arch-orcia (`pro`):** 0 Critical/High/Medium; 3 Low notes (`codegraph_enabled=TRUE` cross-story note kept per frozen plan; `cast(DatasourceWebhookContext, fresh)` safe with untouched `_git_repo_runtime.py`; stripped secret variants applied in `_git_polling_sweep.py`).
- **edge-case-hunter (`flash`, blind):** 1 finding (`_git_polling_config.py` `nan`/`inf`/huge `cadence_seconds` or `sweep_tick` causing `OverflowError` in `timedelta` or `nan` clamping) -> fixed with `math.isfinite` guard and `31_536_000.0` (365d) upper bound + unit tests.
- **verification-gap (`flash`):** 4 findings -> all 4 fixed: (1) PG18 `ex-cg-false` seeded with `codegraph_status='READY'` (`codegraph_enabled=False`) to prove SQL exclusion directly; (2) PG18 `AUTH_FAILED` test added asserting `PAUSED_REFERENT_RENEWAL_REQUIRED`/`SYNC_ERROR`/`last_probe_at` and subsequent exclusion; (3) `_probe` in unit tests now asserts received `pat_token` and `ssh_private_key_pem`; (4) daemon unit tests now assert `polling_broker` and `polling_vault_cipher` forwarding.
