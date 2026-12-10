---
id: 3
type: story
title: "AD17-03: Build L2 distributed concurrency, crash-before-ack, and event-ordering resilience suite"
parent: epic-ad17-test-strategy-evolution
covers: [REQ-08, REQ-09, REQ-13]
okrs: [OKR-2]
invariants: [INV-2, INV-4]
context:
  - pyproject.toml
  - tests/conftest.py
  - tests/integration/_shared_topology_fixture.py
  - tests/integration/test_story_3_2c_outbox_postgres18.py
  - apps/worker/src/orcia_worker/outbox_relay.py
  - apps/worker/src/orcia_worker/dbos_workflow_runner.py
after: [1]
refined: true
hitl: false
risk: high
---

# AD17-03: Build L2 distributed concurrency, crash-before-ack, and event-ordering resilience suite

## Description

**Track:** Track 2 — Distributed Resilience & Agentic Security (`P0`). **Dependencies:** `AD17-01`.
Register the `@pytest.mark.resilience` marker (auto-marked or scoped under `tests/integration/resilience/`) on `SharedIntegrationTopology` and build real-container verification for concurrent worker task claiming (`FOR UPDATE SKIP LOCKED` and Redis `SET NX`), worker crash after external side effects before acknowledgment (DBOS recovery & idempotency), and duplicate or out-of-order event delivery.

## Target Files & Modules

- `pyproject.toml` (modify: register `resilience` marker)
- `tests/conftest.py` (modify: auto-attach `integration` + `resilience` markers when path is under `tests/integration/resilience/`)
- `tests/integration/resilience/__init__.py` (create)
- `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py` (create: multi-worker/async-task race on `FOR UPDATE SKIP LOCKED` outbox/job claims and Redis `SET NX` turn locks)
- `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` (create: crash after side effect before ack via DBOS workflow ID idempotency, plus duplicate and out-of-order event replay)
- `tests/unit/tooling/test_pytest_layer_markers.py` (extend: verify `tests/integration/resilience/` auto-attaches `integration` and `resilience` markers)
- `docs/testing-strategy.md` (modify: document `resilience` marker in §7.2 table if needed)

## Requirements

- **REQ-08 — Concurrent Lock & Claim Mutual Exclusion:** WHEN concurrent workers contend on one job or lock, `resilience` tests shall verify `FOR UPDATE SKIP LOCKED` and Redis `SET NX` exclusivity.
- **REQ-09 — Crash-Before-Ack & Event Ordering:** WHEN a worker crashes after side effects or receives duplicate out-of-order events, `resilience` tests shall verify DBOS idempotency without duplication.
- **REQ-13 (OKR-2) — Resilience Marker & CI Budget Guard:** WHEN `pytest -m resilience` runs on `SharedIntegrationTopology`, `.github/workflows/ci.yml` shall keep PG18 integration within `12` minutes.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Shared Container Topology), `INV-4` (Existing L1-L5 Directory Taxonomy).
- Must not change: Reuse `SharedIntegrationTopology` (`tests/integration/conftest.py`) — zero new standalone container classes unless an isolated process kill requires it and is justified in TLR `§1.2`; never run `pytest --cov` with `testcontainers`.

## Scoped AD-17 Test Layers

| Layer | Action | Target / Scope | Justification |
| --- | --- | --- | --- |
| `L1a — Python Unit` | `Extend` | `tests/unit/tooling/test_pytest_layer_markers.py` | Verify `resilience` marker registration and auto-attachment |
| `L1b — TS / Vitest` | `N/A` | — | Backend distributed worker resilience only |
| `L2 — PG18 / Redis / S3` | `Create` | `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py`, `test_worker_crash_before_ack_and_ordering_postgres18.py` | Real PG18 `SKIP LOCKED`, Redis `SET NX`, DBOS recovery, and outbox ordering |
| `L3 — Contract & Conformance` | `N/A` | — | No API schema or connector port change |
| `L4a / L4b — Cognitive Evals` | `N/A` | — | No LLM eval change |
| `Security / Red-Team` | `N/A` | — | Covered in `AD17-05` |
| `L5 — Playwright E2E` | `N/A` | — | Backend worker resilience only |
| `Perf — Latency` | `N/A` | — | Covered in `AD17-07` |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-08 | `N` concurrent workers claiming 1 outbox row / 1 Redis turn lock | Exactly `1` claim wins; `0` double executions in PG18/Redis state | `test_concurrent_claim_and_locks_postgres18_redis.py` |
| REQ-09 | Crash injected after side effect before ack + duplicate/out-of-order replay | DBOS resumes cleanly; side effect recorded exactly once; state monotonic | `test_worker_crash_before_ack_and_ordering_postgres18.py` |
| REQ-13 | Run `pytest tests/integration -m resilience --no-cov` + `tests/unit/tooling/test_pytest_layer_markers.py` | All tests pass on `SharedIntegrationTopology` without standalone container bloat | CLI + TLR runtime measurement |

Verify: `.venv/bin/pytest tests/integration/resilience/ -m resilience --no-cov -q` and `.venv/bin/pytest tests/unit/tooling/test_pytest_layer_markers.py --no-cov -q` pass with `0` duplicate claims or side effects.

**Definition of Done:**
- `.venv/bin/python scripts/agent_check.py static` exits `0`.
- `.venv/bin/coverage run --parallel-mode --branch -m pytest tests/integration/resilience/ --no-cov -q` + `diff-cover >= 80%` passes.
- `scripts/lint_tests.py` exits `0` (no `test_story_*` filenames, `<= 400` lines per file).

## References

- parent — `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/epic-ad17-test-strategy-evolution.md`, section Requirements
- topology — `tests/integration/_shared_topology_fixture.py`, `SharedIntegrationTopology`
- worker — `apps/worker/src/orcia_worker/outbox_relay.py`, `apps/worker/src/orcia_worker/dbos_workflow_runner.py`
