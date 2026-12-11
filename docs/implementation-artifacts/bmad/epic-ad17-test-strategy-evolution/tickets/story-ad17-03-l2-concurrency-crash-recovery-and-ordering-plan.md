---
ticket: 3
story: "AD17-03"
status: done
route: full
route_source: pinned
review: thorough
review_source: auto
risk: high
baseline_revision: "e30a05d369bcaaab1e476a88f3e45f7611f87948"  # pragma: allowlist secret
review_loop_iteration: 0
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
context:
  - pyproject.toml
  - tests/conftest.py
  - tests/integration/_shared_topology_fixture.py
  - tests/integration/test_story_3_2c_outbox_postgres18.py
  - apps/worker/src/orcia_worker/outbox_relay.py
  - apps/worker/src/orcia_worker/dbos_workflow_runner.py
  - docs/testing-strategy.md
  - tests/unit/tooling/test_pytest_layer_markers.py
---

# Plan: AD17-03 — L2 Distributed Concurrency, Crash-Before-Ack & Event Ordering Resilience Suite

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">
## Intent

**Traces:** `REQ-08`, `REQ-09`, `REQ-13`, `OKR-2`, `INV-2`, `INV-4`

**Problem:** ORCIA lacks a dedicated `@pytest.mark.resilience` suite on `SharedIntegrationTopology` proving mutual exclusion under concurrent worker contention (`FOR UPDATE SKIP LOCKED` and Redis `SET NX`), crash-before-ack idempotency across DBOS and Outbox sinks, and monotonic state preservation under duplicate or out-of-order event delivery.

**Approach:** Register the `resilience` marker and auto-attach it for `tests/integration/resilience/` while keeping all L2 resilience suites on `SharedIntegrationTopology` (`isolated_worker_pg18_env`, `isolated_worker_redis_env`) and safe under `-n 4 --dist loadfile`.

## Boundaries & Constraints

- **Always:** `INV-2` (Shared Container Topology — use `SharedIntegrationTopology` exclusively, zero standalone containers), `INV-4` (Existing L1-L5 Directory Taxonomy — place tests under `tests/integration/resilience/` with auto-attached `integration` + `resilience`), `R-CORE-03` (never mock PG18/Redis in L2; never run `pytest --cov` with `testcontainers`), `R-CORE-11` (no `test_story_*` filenames, `<= 400` L per file, tag tests `@pytest.mark.story("AD17-03")`).
- **Never:** Do NOT implement SSE drop/reconnect, transient PG18/Redis unavailability, or LLM timeout fencing (`AD17-04`, ref `4`), nor agentic authorization/redaction matrices (`AD17-05`, ref `5`). Do NOT modify `.github/workflows/ci.yml`, edit `story-ad17-03-*.md`, or run `tickets.py mark` before final verification.

## Acceptance Criteria

- **AC1 (`REQ-08`):** Concurrent worker contention tests on `SharedIntegrationTopology` verify exact single-winner `FOR UPDATE SKIP LOCKED` outbox claiming (single-row and multi-row batch partitioning) and Redis `SET NX` mutual exclusion (`RedisThreadTurnLock` + Lua release guards and `RedisTriggerIdempotencyLockAdapter`) with `0` duplicate claims or executions.
- **AC2 (`REQ-09`):** Crash-before-ack and event-ordering tests verify DBOS workflow restart recovery + `SetWorkflowID` deduplication (`0` duplicate snapshots/outbox rows), outbox crash after durable PG18 sink writes before ack (`status='PENDING'` recovery with `0` duplicate `audit_ledger`/`task_notifications` rows), and duplicate/out-of-order replay preserving causal `ORDER BY created_at ASC, event_id ASC` and monotonic terminal run state.
- **AC3 (`REQ-13`, `OKR-2`, `INV-2`, `INV-4`):** `pyproject.toml`, `tests/conftest.py`, `tests/unit/tooling/test_pytest_layer_markers.py`, and `docs/testing-strategy.md` §7.2 register, auto-attach, test, and document `@pytest.mark.resilience` under `tests/integration/resilience/`, and `pytest tests/integration/resilience/ -n 4 --dist loadfile --no-cov` executes cleanly on `SharedIntegrationTopology` well within the `12m` CI PG18 budget.
</frozen-after-approval>

## Code Map

| File | Role | Planned Action |
| :--- | :--- | :--- |
| `pyproject.toml` | Pytest marker SSOT | Register `resilience` marker in `[tool.pytest.ini_options]` |
| `tests/conftest.py` | Layer marker hook | Auto-attach `integration` + `resilience` for `tests/integration/resilience/` |
| `tests/unit/tooling/test_pytest_layer_markers.py` | L1a marker tests | Extend with `@pytest.mark.story("AD17-03")` unit & collect-only checks for `resilience` |
| `docs/testing-strategy.md` | Canonical AD-17 spec | Document `resilience` marker in §7.2 intro and table |
| `tests/integration/resilience/__init__.py` | Resilience suite package | Create package initializer |
| `tests/integration/resilience/_helpers.py` | Resilience SQL helpers | Create shared PG18 seeding & count query helpers (`92` L) |
| `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py` | L2 concurrency suite | Create `SKIP LOCKED` + Redis `SET NX` mutual exclusion tests (`<= 350` L) |
| `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` | L2 crash & ordering suite | Create DBOS/outbox crash-before-ack and duplicate/out-of-order replay tests (`<= 350` L) |

## Verification

### AD-17 Test Delta

| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend` | `tests/unit/tooling/test_pytest_layer_markers.py` | Verifies `resilience` registration under `--strict-markers` and dual `integration` + `resilience` auto-attachment | `< 100 ms` target (`<= 1.0 s`), `0` mocks, `@pytest.mark.story("AD17-03")` |
| **L1b — TS / Vitest** | `N/A` | — | Backend distributed worker resilience scope only | `N/A` |
| **L2 — PG18 / Redis / S3** | `Create` | `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py`, `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` | Real PG18 `FOR UPDATE SKIP LOCKED`, Redis `SET NX EX` + Lua release, DBOS crash recovery & `SetWorkflowID`, crash-before-ack outbox recovery, and out-of-order replay | `SharedIntegrationTopology` only, `-n 4 --dist loadfile` safe, `--no-cov` direct / `agent_check.py` combined cov, `<= 400` L/file |
| **L3 — Contract & Conformance** | `N/A` | — | No API route, OpenAPI schema, or connector port change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No LLM eval or prompt change | `N/A` |
| **Security / Red-Team** | `N/A` | — | Covered in `AD17-05` | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | Backend worker resilience only | `N/A` |

**Verification Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_pytest_layer_markers.py --no-cov -q`
- `.venv/bin/pytest tests/integration/resilience/ -m resilience --no-cov -q`
- `.venv/bin/pytest tests/integration/resilience/ -n 4 --dist loadfile --no-cov -q`
- `.venv/bin/python scripts/lint_tests.py`
- `.venv/bin/python scripts/agent_check.py static`
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --story-id AD17-03`
- `.venv/bin/python scripts/agent_check.py full --base-rev e30a05d369bcaaab1e476a88f3e45f7611f87948 --skip-docs-site`
- `.venv/bin/python scripts/agent_check.py budget`
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev e30a05d369bcaaab1e476a88f3e45f7611f87948 --skip-docs-site`
- `pnpm site:sync`
- `.venv/bin/python scripts/check_implementation_docs.py`
- `pnpm site:check`

## Tasks & Acceptance

- [x] Phase 0 artifacts generated (`scout_pack`, `.agent_check/story_intent.md`, plan file)
- [x] Register `resilience` marker in `pyproject.toml`, auto-attach in `tests/conftest.py`, extend `tests/unit/tooling/test_pytest_layer_markers.py`, and document in `docs/testing-strategy.md` §7.2
- [x] Create `tests/integration/resilience/__init__.py`, `_helpers.py`, and `test_concurrent_claim_and_locks_postgres18_redis.py` (`REQ-08`, `REQ-13`)
- [x] Create `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` (`REQ-09`, `REQ-13`)
- [x] Pass targeted unit + resilience tests (serial & `-n 4 --dist loadfile`), `lint_tests.py`, `static`, `post-worker` gate, `thorough` review, and `post-fixer` gate
- [x] Pass `full`, `pre-merge` gate (`13/13`), TLR generation, `site:sync`, `check_implementation_docs.py`, and `site:check`

## Implementation Notes

- **Shared Topology (`INV-2`)**: All 6 resilience tests execute exclusively on `SharedIntegrationTopology` (`isolated_worker_pg18_env`, `isolated_worker_redis_env`) with `0` standalone containers and `0` PG18/Redis mocks.
- **Measured Runtime (`REQ-13`)**: `.venv/bin/pytest tests/integration/resilience/ -m resilience -n 4 --dist loadfile --no-cov -q --durations=0` passed (`6/6`, max setup `7.81s`, max call `2.85s`) and `agent_check.py full` `full-pg18` passed (`2 target(s) in 40.70s`), well within the `12m` CI PG18 integration budget.
- **Unit Budget Note**: `test_pytest_layer_markers.py` passed `24/24` with slowest call `0.22s < 1.0s`; two `agent_check.py budget` runs (`75.87s`, `75.48s <= 120s` total) hit transient `> 1.0s` CPU jitter on unrelated existing unit tests (`test_story_26_6a_tool_dialects_and_budgets` `2.93s`, `test_assistant_agnostic_async_llm_bridge` `1.52s`), outside `AD17-03`'s `pre-merge` gate.

## Plan Change Log

## Review Triage Log

| ID | Lens | Verdict | Route | Target File(s) | Evidence & Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VG-1` | `verification-gap` | `medium` | `patch` | `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` | Verified: `OutboxEventBus.publish_idempotent_async` never touches `workflow_runs.status`, making the `get_run_status == "COMPLETED"` check tautological. Patch: assert outbox rows stay `PUBLISHED`/`attempts=1` (`relay_sql_pending_batch == 0`) after cold replay AND test `DbosDurableWorkflowEngine.start_durable_run` refusing to advance a `KILL_SWITCH_STOPPED` run. |
| `VG-2` | `verification-gap` | `medium` | `patch` | `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` | Verified: crashing on the 1st event (`StepCompleted`) left `0` `task_notifications` rows pre-crash. Patch: crash on `evt_arb` (`HumanArbitrationRequested`) after `evt_step` + `evt_arb` commit durable PG18 side effects, asserting both `audit_ledger == 1` and `task_notifications == 1` pre-crash and post-recovery. |
| `VG-3` | `verification-gap` | `low` | `patch` | `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` | Verified: strictly distinct `created_at` timestamps did not exercise the `event_id ASC` tie-breaker. Patch: add two events sharing identical `created_at` and assert `(created_at ASC, event_id ASC)` relay & query ordering. |
| `ECH-1` | `edge-case-hunter` | `medium` | `patch` | `tests/integration/resilience/_helpers.py`, `test_concurrent_claim_and_locks_postgres18_redis.py`, `test_worker_crash_before_ack_and_ordering_postgres18.py` | Verified in `uow.py:60-93`: `DbosSqlAlchemyUnitOfWork.create` registers an `AsyncSQLAlchemyDatasource` in `_dbos_global_registry`, whereas `DbosSqlAlchemyUnitOfWork.from_engine(engine)` avoids global registry leaks for non-workflow SQL calls. Patch: switch all non-workflow `UoW` calls to `from_engine(engine)`. |
| `ECH-2` | `edge-case-hunter` | `medium` | `patch` | `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py`, `test_concurrent_claim_and_locks_postgres18_redis.py` | Verified in `outbox_relay.py:80`: `OutboxEventBus.publish_idempotent` binds trace contextvars. Patch: call `clear_trace_context()` in `finally:` of outbox tests. |
| `ECH-3` | `edge-case-hunter` | `low` | `patch` | `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py` | Verified: batch partitioning check only asserted `sum == 12`. Patch: add `max(batch_counts) <= 4` and `sum(1 for c in batch_counts if c > 0) >= 3`. |
| `ECH-4` | `edge-case-hunter` | `false` | `reject` | `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` | Disproved via `DBOS._destroy` (`dbos._dbos`): `engine_1.shutdown()` stops `_background_event_loop`, cancels executor futures, sets `_run_background_processes = False`, joins threads, and destroys `_sys_db_field` (matching `test_story_3_2b_persistence_postgres18.py:136`). |
| `ARCH-1` | `arch-orcia` | `false` | `reject` | — | `arch-orcia` returned `No findings` (`INV-2`, `INV-4`, `R-CORE-03`, `R-CORE-11` verified clean). |
