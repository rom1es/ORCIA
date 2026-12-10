---
id: 4
type: story
title: "AD17-04: Build L2 SSE reconnection, transient PG18/Redis degradation, and LLM timeout resilience suite"
parent: epic-ad17-test-strategy-evolution
covers: [REQ-10, REQ-13]
okrs: [OKR-2]
invariants: [INV-2, INV-4, INV-5]
context:
  - tests/integration/_shared_topology_fixture.py
  - tests/integration/api/test_story_26_3_redis_multi_worker_turns_postgres18.py
  - tests/integration/api/test_story_26_10_multi_worker_sse_stop_recovery_postgres18.py
  - packages/orcia-core/src/orcia_core/agents/llm_adapter.py
  - .github/workflows/ci.yml
after: [3]
refined: true
hitl: false
risk: high
---

# AD17-04: Build L2 SSE reconnection, transient PG18/Redis degradation, and LLM timeout resilience suite

## Description

**Track:** Track 2 — Distributed Resilience & Agentic Security (`P0`). **Dependencies:** `AD17-03`.
Extend `tests/integration/resilience/` to verify real SSE client connection drops and cursor-resumed reconnection invariants, controlled fail-closed or degraded behavior when Redis or PG18 is transiently unavailable, and LLM call timeouts plus late-response cancellation/rejection without corrupting turn state.

## Target Files & Modules

- `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` (create: mid-stream HTTP/SSE client drop + `?after=cursor` reconnect asserting monotonic `seq`, zero lost/duplicated terminal frames)
- `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` (create: transient Redis outage / PG18 pool-connection error recovery + `DeterministicCassetteLLM` simulated timeout and late-response fencing)
- `tests/integration/conftest.py` (modify only if helper hook for deterministic fault injection on `SharedIntegrationTopology` worker DB/Redis is needed without mutating shared topology state)
- `.github/workflows/ci.yml` (modify only if `python-integration-pg18` timeout/summary needs explicit `resilience` timing visibility; keep `-n 4 --dist loadfile`)

## Requirements

- **REQ-10 — SSE Reconnect, Degradation & LLM Timeout:** WHEN SSE drops, PG18 or Redis transiently fails, or LLM calls time out, `resilience` tests shall verify compliant recovery.
- **REQ-13 (OKR-2) — Resilience Marker & CI Budget Guard:** WHEN `pytest -m resilience` runs on `SharedIntegrationTopology`, `.github/workflows/ci.yml` shall keep PG18 integration within `12` minutes.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Shared Container Topology), `INV-4` (Existing L1-L5 Directory Taxonomy), `INV-5` (Zero-Dollar PR LLM Cost).
- Must not change: Keep `SharedIntegrationTopology` intact; never mock PG18/Redis in `L2` (`R-CORE-03`); never mutate shared session containers destructively across parallel xdist workers; keep LLM timeout fault tests `$0` via cassette/in-process stub transport.

## Scoped AD-17 Test Layers

| Layer | Action | Target / Scope | Justification |
| --- | --- | --- | --- |
| `L1a — Python Unit` | `N/A` | — | Real ASGI streaming + PG18/Redis fault recovery belongs in `L2` |
| `L1b — TS / Vitest` | `N/A` | — | Client SSE backoff already covered in `request-sse.test.ts` |
| `L2 — PG18 / Redis / S3` | `Create` | `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py`, `test_transient_infra_degradation_and_llm_timeout_postgres18.py` | Real SSE stream drop, Redis/PG18 fault recovery, and LLM timeout fencing |
| `L3 — Contract & Conformance` | `N/A` | — | Verifies existing SSE & RFC 9457 contracts under fault |
| `L4a / L4b — Cognitive Evals` | `N/A` | — | Timeout fault uses `$0` cassette/stub, not quality eval |
| `Security / Red-Team` | `N/A` | — | Covered in `AD17-05` |
| `L5 — Playwright E2E` | `N/A` | — | Backend resilience focus |
| `Perf — Latency` | `N/A` | — | Covered in `AD17-07` |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-10 (SSE) | Abort SSE stream mid-turn and reconnect with last `seq` cursor | Monotonic continuation with `0` duplicate/missing chunks and terminal `done`/`error` | `test_sse_disconnect_and_reconnect_postgres18_redis.py` |
| REQ-10 (Infra/LLM) | Transient Redis/PG connection failure + LLM call exceeding deadline then resolving late | RFC 9457 / deterministic error emitted; late response fenced; clean subsequent recovery | `test_transient_infra_degradation_and_llm_timeout_postgres18.py` |
| REQ-13 | Run full `tests/integration -n 4 --dist loadfile --no-cov` | All `resilience` tests pass and suite stays `<= 12m` | `ci.yml` / local PG18 timing |

Verify: `.venv/bin/pytest tests/integration/resilience/ -m resilience --no-cov -q` passes and full `tests/integration -n 4 --dist loadfile --no-cov -m "not perf"` completes within `12` minutes.

**Definition of Done:**
- `.venv/bin/python scripts/agent_check.py static` and `scripts/agent_check.py full` exit `0`.
- `scripts/lint_tests.py` exits `0`.
- TLR `§3.3` records measured PG18 integration wall time (`<= 12m`).

## References

- parent — `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/epic-ad17-test-strategy-evolution.md`, section Requirements
- sse — `tests/integration/api/test_story_26_10_multi_worker_sse_stop_recovery_postgres18.py`
- llm — `packages/orcia-core/src/orcia_core/agents/llm_adapter.py`
