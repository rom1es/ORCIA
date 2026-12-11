---
title: "AD17-04: Build L2 SSE reconnection, transient PG18/Redis degradation, and LLM timeout resilience suite"
type: feature
ticket: 4
story: "AD17-04"
created: "2026-12-11"
status: done
baseline_revision: "304b7ab5bc6f3067b947675729e3bcf0438e82c8"  # pragma: allowlist secret
route: full
route_source: pinned
review: thorough
review_source: auto
risk: high
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 0
context:
  - tests/integration/_shared_topology_fixture.py
  - tests/integration/api/test_story_26_3_redis_multi_worker_turns_postgres18.py
  - tests/integration/api/test_story_26_10_multi_worker_sse_stop_recovery_postgres18.py
  - packages/orcia-core/src/orcia_core/agents/llm_adapter.py
  - .github/workflows/ci.yml
---

# Plan: AD17-04 — L2 SSE Drop/Reconnect, Transient PG18/Redis Degradation & LLM Timeout Resilience

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-10`, `REQ-13`, `OKR-2`, `INV-2`, `INV-4`, `INV-5`

**Problem:** ORCIA's `L2` `resilience` suite covers worker contention and crash-before-ack (`AD17-03`), but lacks dedicated fault-injection tests proving mid-stream SSE client drop/cursor-resumption invariants, transient Redis/PG18 outage fail-closed or degraded behavior and recovery, and LLM timeout plus late-response fencing without corrupting turn state.

**Approach:** Extend `tests/integration/resilience/` on `SharedIntegrationTopology` with an in-process toggleable TCP proxy (`ToggleableTcpProxy`) for worker-isolated Redis/PG18 transient outages and `$0` loopback HTTP SSE / `DeterministicCassetteLlmStreamingAdapter` slow-response stubs, keeping all suites safe under `-n 4 --dist loadfile` and within the `12m` CI PG18 budget.

## Boundaries & Constraints

**Always:** `INV-2` (Shared Container Topology — use `SharedIntegrationTopology` exclusively, zero standalone containers), `INV-4` (Existing L1-L5 Directory Taxonomy — place tests under `tests/integration/resilience/` with auto-attached `integration` + `resilience`), `INV-5` (Zero-Dollar PR LLM Cost — `$0` loopback/cassette stubs only), `R-CORE-03` (never mock PG18/Redis in L2; never run `pytest --cov` with `testcontainers`), `R-CORE-11` (`<= 400` L/file, tag tests `@pytest.mark.story("AD17-04")`).

**Never:** Do NOT implement agentic authorization/redaction matrices (`AD17-05`, already done), `L4a/L4b` eval splits (`AD17-06`, ref `6`), or `@pytest.mark.perf` SLOs (`AD17-07`, ref `7`). Do NOT mutate shared containers destructively across xdist workers, edit `story-ad17-04-*.md`, or run `tickets.py mark` before final verification.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|---------------|----------------------------|----------------|
| REQ-10 | Mid-stream SSE drop & `?after=cursor` / `Last-Event-ID` reconnect | Abort live stream mid-turn; reconnect on peer worker with last `seq` cursor | Monotonic `seq`, `0` lost/duplicate frames, exact parity with cold `0-0` replay, terminal `turn_completed`/`stream_error`, lock released | `0` duplicate terminal frames |
| REQ-10 | Transient Redis outage (`proxy.cut()`) and recovery (`proxy.restore()`) | Cut TCP proxy to worker Redis mid-session | `RedisThreadTurnLock` fails closed; `POST /turns` returns HTTP `500` RFC 9457; `/health` & `/ready` stay `200`; `ReflexiveEventStreamBroker` degrades in-memory; clean recovery post-restore | Structured `application/problem+json` + `trace_id` |
| REQ-10 | Transient PG18 outage (`proxy.cut()`) and recovery (`proxy.restore()`) | Cut TCP proxy to worker PG18 Unix socket mid-session | `SqlReflexiveSessionRepository(strict_sql=True)` raises, `strict_sql=False` falls back in-memory; PG18 route emits RFC 9457 (`500`/`503`); `/health` & `/ready` stay `200`; pooled recovery post-restore | Structured RFC 9457 + `0` partial writes |
| REQ-10 / INV-5 | LLM idle timeout / slow-stream cancel + late response | `$0` loopback SSE stalls past `ORCIA_LLM_STREAM_IDLE_TIMEOUT_S`, then sends late token; slow cassette cancelled | Terminal `stream_error` (`ERR_UPSTREAM_TIMEOUT`, `504`) / `STOPPED`; late poison frames fenced (`0` post-terminal frames); follow-up turn succeeds | `ERR_UPSTREAM_TIMEOUT` / `STOPPED`, lock freed |
| REQ-13 / INV-2 | Parallel `-n 4 --dist loadfile` & full PG18 CI runtime | Full `tests/integration -n 4 --dist loadfile --no-cov -m "not perf"` | All `resilience` tests pass and full PG18 suite finishes `<= 12m` | Fails budget check if `> 12m` |

</frozen-after-approval>

## Code Map

- `tests/integration/resilience/_helpers.py` -- Extend with `parse_sse_frames`, `ToggleableTcpProxy`, and `bootstrap_assistant_workspace` (`<= 250` L); preserve all AD17-03 exports
- `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` -- Create L2 mid-stream SSE drop + `?after=cursor` / `Last-Event-ID` reconnect tests (`<= 350` L)
- `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` -- Create L2 transient Redis/PG18 outage + `$0` LLM timeout & late-response fencing tests (`<= 380` L)

## Tasks & Acceptance

**Execution:**
- [x] `tests/integration/resilience/_helpers.py` -- Add `parse_sse_frames`, `ToggleableTcpProxy`, and `bootstrap_assistant_workspace` -- Reusable SSE parsing, worker-safe fault injection, and workspace seeding
- [x] `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` -- Implement mid-stream SSE drop + cursor/Last-Event-ID reconnect and terminal error/recovery tests -- Verify monotonic `seq`, zero lost/duplicated frames, and lock cleanup
- [x] `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` -- Implement transient Redis/PG18 outage + recovery and `$0` LLM timeout + late-response fencing tests -- Verify fail-closed/graceful degradation, RFC 9457 payloads, fencing, and recovery
- [x] `docs/implementation-artifacts/tech-lead-reports/` -- Author TLR §1–§2 pre-edit and §3 at closure, sync site catalog -- Satisfy `R-CORE-11` and `REQ-13` runtime proof

**Acceptance Criteria:**
- REQ-10: WHEN an SSE stream aborts mid-turn and reconnects with `?after=` or `Last-Event-ID`, the system shall resume strictly monotonically with zero lost or duplicated frames and release locks on completion/error.
- REQ-10: WHEN Redis or PG18 transiently fails via `ToggleableTcpProxy`, the system shall fail closed or degrade per contract with RFC 9457 error responses while keeping `/health` and `/ready` `200 OK`, and recover cleanly once restored.
- REQ-10 / INV-5: WHEN a `$0` LLM stream exceeds its timeout or is cancelled and resolves late, the system shall emit `ERR_UPSTREAM_TIMEOUT`/`STOPPED`, fence late tokens from Redis/PG18 state, and complete a subsequent healthy turn.
- REQ-13 / INV-2: WHEN `pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf"` executes on `SharedIntegrationTopology`, all `resilience` tests shall pass and total PG18 integration wall time shall remain `<= 12` minutes.

## Implementation Notes

- **Shared Topology (`INV-2`)**: All `5` new `AD17-04` resilience tests execute exclusively on `SharedIntegrationTopology` (`isolated_worker_pg18_env`, `isolated_worker_redis_env`) with `0` standalone containers and `0` PG18/Redis mocks. Transient Redis and PG18 outages use the in-process loopback `ToggleableTcpProxy` (`tests/integration/resilience/_helpers.py`) so sibling xdist workers under `-n 4 --dist loadfile` remain completely isolated.
- **Live TCP SSE Drop (`REQ-10`)**: `httpx.ASGITransport` buffers streaming ASGI responses until completion, so `run_uvicorn_test_server` (`_NoSignalUvicornServer`) serves `app1`/`app2` on ephemeral `127.0.0.1:0` sockets for genuine mid-stream TCP abort and `?after=` / `Last-Event-ID` reconnection.
- **Zero-Dollar LLM (`INV-5`)**: Loopback HTTP SSE stub (`ORCIA_LLM_ALLOWED_PRIVATE_HOSTS=127.0.0.1`) and `SlowCassetteStreamingAdapter(DeterministicCassetteLlmStreamingAdapter)` keep PR LLM cost at `$0`.
- **Measured Runtime (`REQ-13`)**: `.venv/bin/pytest tests/integration/resilience/ -m resilience -n 4 --dist loadfile --no-cov -q` passed (`11/11`, `0` skips); full `.venv/bin/pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` passed `160/160` in `~3m 52s` (`232s`, well within the `12m` CI PG18 integration budget).

## Plan Change Log

## Review Triage Log

Pass 1 (`thorough`: `arch-orcia`, `edge-case-hunter`, `verification-gap`): `1` high, `2` medium, `1` low, `0` false, `0` maybe-false.

| ID | Lens | Verdict | Route | Target File(s) | Evidence & Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `EDGE-01` | `edge-case-hunter` | `high` | `patch` | `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` | Verified: `ORCIA_LLM_STREAM_IDLE_TIMEOUT_S="0.5"` can race with `c1.post` + `seg1` `poll_block_ms=250` under xdist CPU load before `gate_seg_b.set()`. Patch: raise `ORCIA_LLM_STREAM_IDLE_TIMEOUT_S` to `"1.5"` and `gate_stall.wait(timeout=4.0)`. |
| `EDGE-02` | `edge-case-hunter` | `medium` | `patch` | `tests/integration/resilience/_helpers.py` | Verified: `ToggleableTcpProxy.cut()` used `writer.close()` instead of `writer.transport.abort()`, and `_handle_client` tasks were untracked in `aclose()`. Patch: track `_client_tasks`, abort transports in `cut()`, and cancel/await remaining tasks in `aclose()`. |
| `VG-01` | `verification-gap` | `medium` | `patch` | `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py`, `tests/integration/resilience/_helpers.py` | Verified: `late_future.set_result` ran after `execute_turn_producer_task` had already exited without inspecting `xrange(cas_turn_id)`. Patch: replace `late_future` with a live `DeterministicCassetteLlmStreamingAdapter` slow-gate wrapper (`super().stream_chat_events`), cancel/stop mid-wait, release `late_gate.set()`, and assert `xrange(cas_turn_id)` ends with `turn_stopped` and `0` `DETERMINISTIC_ACK`/`turn_completed` frames. |
| `VG-02` | `verification-gap` | `low` | `patch` | `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` | Verified: `stitched` in mid-stream drop test relied on `cold_frames` parity without asserting `stitched_seqs == sorted(set(stitched_seqs))`. Patch: assert `stitched_seqs == sorted(set(stitched_seqs))` explicitly. |
| `ARCH-1` | `arch-orcia` | `false` | `reject` | — | `arch-orcia` returned `[]` (`INV-2`, `INV-4`, `INV-5`, `R-CORE-03`, `R-CORE-11` verified clean). |

## Verification

### AD-17 Test Delta

| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `N/A` | — | Real ASGI SSE streaming + PG18/Redis fault recovery belongs in `L2` | `N/A` |
| **L1b — TS / Vitest** | `N/A` | — | Client SSE backoff already covered in `request-sse.test.ts` | `N/A` |
| **L2 — PG18 / Redis / S3** | `Create` | `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py`, `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` | Real SSE drop/reconnect, transient Redis/PG18 outage + recovery, and `$0` LLM timeout fencing | `SharedIntegrationTopology` only, `-n 4 --dist loadfile` safe, `--no-cov` direct / `agent_check.py` combined cov, `<= 400` L/file |
| **L3 — Contract & Conformance** | `N/A` | — | Verifies existing SSE & RFC 9457 contracts under fault | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | Timeout fault uses `$0` loopback/cassette stub, not quality eval | `N/A` |
| **Security / Red-Team** | `N/A` | — | Covered in `AD17-05` | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | Backend resilience focus | `N/A` |
| **Perf — Latency** | `N/A` | — | Covered in `AD17-07` | `N/A` |

**Commands:**
- `.venv/bin/pytest tests/integration/resilience/ -m resilience --no-cov -q` -- expected: all pass
- `.venv/bin/pytest tests/integration/resilience/ -n 4 --dist loadfile --no-cov -q --durations=0` -- expected: all pass in parallel
- `.venv/bin/python scripts/lint_tests.py` -- expected: exit 0
- `.venv/bin/python scripts/agent_check.py static` -- expected: exit 0
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --story-id AD17-04` -- expected: exit 0
- `time .venv/bin/pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` -- expected: pass in `<= 12m`
- `.venv/bin/python scripts/agent_check.py full --base-rev 304b7ab5bc6f3067b947675729e3bcf0438e82c8 --skip-docs-site` -- expected: exit 0
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev 304b7ab5bc6f3067b947675729e3bcf0438e82c8 --skip-docs-site` -- expected: exit 0
- `pnpm site:sync` and `.venv/bin/python scripts/check_implementation_docs.py` and `pnpm site:check` -- expected: exit 0
