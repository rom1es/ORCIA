---
date: 2026-12-10
story: "3"
domain: "General (feature)"
summary: "Register the resilience pytest marker on L2 SharedIntegrationTopology and implement real multi-worker PG18/Redis contention (FOR UPDATE SKIP LOCKED, SET NX), crash-after-side-effect-before-ack DBOS i…"
status: done
route: dispatch
baseline_commit: "e30a05d369bcaaab1e476a88f3e45f7611f87948" # pragma: allowlist secret
review_loop_iteration: 0
---

# 3 — AD17-03: Build L2 distributed concurrency, crash-before-ack, and event-ordering resilience suite

- **Date**: 2026-12-10
- **Story / Sprint Key**: `3`
- **Capability(ies)**: `REQ-08`, `REQ-09`, `REQ-13`
- **Author / Context**: Register the resilience pytest marker on L2 SharedIntegrationTopology and implement real multi-worker PG18/Redis contention (FOR UPDATE SKIP LOCKED, SET NX), crash-after-side-effect-before-ack DBOS idempotency, and out-of-order/duplicate event delivery verification. | Risk: Tier-1 (`high`)
- **Associated Commits**: `412a987f`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-08`, `REQ-09`, `REQ-13`, `OKR-2`, `INV-2`, `INV-4`

**Problem:** ORCIA lacks a dedicated `@pytest.mark.resilience` suite on `SharedIntegrationTopology` proving mutual exclusion under concurrent worker contention (`FOR UPDATE SKIP LOCKED` and Redis `SET NX`), crash-before-ack idempotency across DBOS and Outbox sinks, and monotonic state preservation under duplicate or out-of-order event delivery.

**Approach:** Register the `resilience` marker and auto-attach it for `tests/integration/resilience/` while keeping all L2 resilience suites on `SharedIntegrationTopology` (`isolated_worker_pg18_env`, `isolated_worker_redis_env`) and safe under `-n 4 --dist loadfile`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

- **Always:** `INV-2` (Shared Container Topology — use `SharedIntegrationTopology` exclusively, zero standalone containers), `INV-4` (Existing L1-L5 Directory Taxonomy — place tests under `tests/integration/resilience/` with auto-attached `integration` + `resilience`), `R-CORE-03` (never mock PG18/Redis in L2; never run `pytest --cov` with `testcontainers`), `R-CORE-11` (no `test_story_*` filenames, `<= 400` L per file, tag tests `@pytest.mark.story("AD17-03")`).
- **Never:** Do NOT implement SSE drop/reconnect, transient PG18/Redis unavailability, or LLM timeout fencing (`AD17-04`, ref `4`), nor agentic authorization/redaction matrices (`AD17-05`, ref `5`). Do NOT modify `.github/workflows/ci.yml`, edit `story-ad17-03-*.md`, or run `tickets.py mark` before final verification.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: .venv/bin/pytest tests/integration -m resilience -k 'concurrency or crash_before_ack or event_order' --no-cov -q passes against SharedIntegrationTopology with zero duplicate side effects.

### 1.4 I/O, Edge Cases & Design Notes
_No I/O matrix recorded in plan._
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- _None._

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend` | `tests/unit/tooling/test_pytest_layer_markers.py` | Verifies `resilience` registration under `--strict-markers` and dual `integration` + `resilience` auto-attachment | `< 100 ms` target (`<= 1.0 s`), `0` mocks, `@pytest.mark.story("AD17-03")` |
| **L1b — TS / Vitest** | `N/A` | — | Backend distributed worker resilience scope only | `N/A` |
| **L2 — PG18 / Redis / S3** | `Create` | `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py`, `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` | Real PG18 `FOR UPDATE SKIP LOCKED`, Redis `SET NX EX` + Lua release, DBOS crash recovery & `SetWorkflowID`, crash-before-ack outbox recovery, and out-of-order replay | `SharedIntegrationTopology` only, `-n 4 --dist loadfile` safe, `--no-cov` direct / `agent_check.py` combined cov, `<= 400` L/file |
| **L3 — Contract & Conformance** | `N/A` | — | No API route, OpenAPI schema, or connector port change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No LLM eval or prompt change | `N/A` |
| **Security / Red-Team** | `N/A` | — | Covered in `AD17-05` | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | Backend worker resilience only | `N/A` |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-03-l2-concurrency-crash-recovery-and-ordering-plan.md` | Created | `+116 / -0` |
| `docs/testing-strategy.md` | Modified | `+2 / -1` |
| `pyproject.toml` | Modified | `+1 / -0` |
| `tests/conftest.py` | Modified | `+7 / -0` |
| `tests/integration/resilience/__init__.py` | Created | `+1 / -0` |
| `tests/integration/resilience/_helpers.py` | Created | `+93 / -0` |
| `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py` | Created | `+246 / -0` |
| `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` | Created | `+387 / -0` |
| `tests/unit/tooling/test_pytest_layer_markers.py` | Modified | `+51 / -1` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `N/A (not run)`
- **Tier-1 Branch Coverage (`coverage-gate`)**: `N/A (not run)`
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+4` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
tests/conftest.py                                  |   7 +
 tests/integration/resilience/__init__.py           |   1 +
 tests/integration/resilience/_helpers.py           |  93 +++++
 ..._concurrent_claim_and_locks_postgres18_redis.py | 246 +++++++++++++
 ...ker_crash_before_ack_and_ordering_postgres18.py | 387 +++++++++++++++++++++
 tests/unit/tooling/test_pytest_layer_markers.py    |  52 ++-
 6 files changed, 785 insertions(+), 1 deletion(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.85 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connec…` |
| `lint-tests` | `PASS` | 0 | 9.88 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.61 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_an…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.72 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_a…` |
| `lint-imports` | `PASS` | 0 | 0.61 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_spine.py --workspace docs/planning-a…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.10 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 16.89 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `9,971,913` / `2,711,028` |
| Weighted Cost / Pro Share | `2,731,432.65` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `86.7%` / `2.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `36bba7ee-2c95-44e2-82a7-300736acc96a, 9f08d4dd-89f7-44d4-9386-7d074d17e247` |
| Always-On Rule Bytes | `AGENTS.md=3873 B`, `always-on=3884 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 52 | 8,141,973 | 88.1% | 32,870 | 1,813,962.20 | 66.4% |
| `gemini-4-hydrogen-tiered-high` | 9 | 264,058 | 79.6% | 6,648 | 101,382.70 | 3.7% |
| `gemini-4-neon-high` | 18 | 1,565,882 | 80.5% | 28,232 | 816,087.75 | 29.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 17 | 2,520,443 |
| `other_tool` | 5 | 653,915 |
| `poll_task` | 1 | 164,918 |
| `read_docs` | 2 | 161,280 |
| `read_src` | 14 | 1,223,490 |
| `read_test` | 5 | 507,087 |
| `run_test_or_check` | 13 | 1,909,259 |
| `shell_explore` | 16 | 1,957,406 |
| `write_docs` | 2 | 343,140 |
| `write_src` | 2 | 236,293 |
| `write_test` | 2 | 294,682 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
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
