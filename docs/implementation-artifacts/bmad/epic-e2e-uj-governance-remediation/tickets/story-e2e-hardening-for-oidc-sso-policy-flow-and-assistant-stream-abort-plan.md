---
title: 'E2E Hardening for OIDC SSO Policy Flow and Assistant Stream Abort'
type: feature
ticket: '6'
created: '2026-12-19'
status: done
baseline_revision: '6f5a7a64'
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
context:
  - apps/api/src/orcia_api/routers/_assistant_turn_producer.py
  - apps/api/src/orcia_api/routers/_assistant_turn_producer_tool_loop.py
  - packages/orcia-core/src/orcia_core/testing/cassette_llm.py
  - apps/web/e2e/support/localLlmCassetteServer.ts
  - apps/web/e2e/support/localOidcStubServer.ts
  - apps/web/e2e/02-assistant-streaming-and-folders.spec.ts
  - apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts
  - tests/unit/test_assistant_turn_abort_partial_persistence.py
  - tests/unit/test_e2e_sql_coverage_audit.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-11, REQ-12 (REQ-12a, REQ-12b), OKR-4, INV-1, INV-4

**Problem:** Existing `runtime` capabilities `CAP-001` (`UJ-13`) and `CAP-075` (`UJ-17`) lack E2E coverage for (1) full OIDC SSO policy switch, local-login lockout, callback session issuance, and safe switch-back to `LOCAL` against a local loopback IdP stub, and (2) mid-stream SSE Stop/Abort persistence with Lock V5 release. In addition, `_assistant_turn_producer.py` dropped partial streamed text when `asyncio.CancelledError` fired inside `run_streaming_tool_loop(...)`, because `streamed_text` was only returned on normal loop exit.

**Approach:**
1. Propagate live loop progress (`streamed_text`, `thinking_text`, `emitted_tokens`, `obs_in`, `obs_out`, `saw_usage`) from `run_streaming_tool_loop` via an optional `progress` dict so `execute_turn_producer_task` restores partial reply state on `asyncio.CancelledError` before flushing `assistant_thread_messages` and releasing Lock V5 — keeping both producer modules strictly `<= 300` lines.
2. Add deterministic `[CASSETTE_SLOW_STREAM]` mode to `DeterministicCassetteLlmStreamingAdapter` and `slowStreamBaseUrl` to `localLlmCassetteServer.ts`.
3. Add a deterministic loopback OIDC provider stub (`localOidcStubServer.ts`) and extend spec `14` (`REQ-11`) and spec `02` (`REQ-12`).
4. Register `assistant_thread_messages` and `domain_events_outbox` for spec `02` in `tests/unit/test_e2e_sql_coverage_audit.py`.

## Boundaries & Constraints

- **Always:** `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-4` (File Size `<= 400` L; `_assistant_turn_producer.py` and `_assistant_turn_producer_tool_loop.py` strictly `<= 300` L).
- **Never:** External IdP calls, live LLM traffic, raw `page.request.*` outside `typedApiRequest.ts`, committing or starting Story 7 before user review.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / Condition | Expected Output / Behavior |
| --- | --- | --- | --- |
| REQ-11 | OIDC SSO policy & callback flow | Switch auth policy to `SSO` pointing to `127.0.0.1` OIDC stub, logout, attempt local login, click SSO button, switch back to `LOCAL` | `POST /api/v1/auth/login` rejected `403` (`ERR_LOCAL_AUTH_DISABLED`), local form hidden, OIDC callback links `users.oidc_subject` & issues session, switch-back to `LOCAL` persists across cold F5 |
| REQ-12a | Mid-stream SSE Stop/Abort | Send `[CASSETTE_SLOW_STREAM]` prompt, wait for `SLOW_CHUNK_01`, click Stop | Stream halts promptly, `assistant-generation-stopped-badge` shown, `SLOW_CHUNK_20` absent, PG18 `assistant_thread_messages` stores partial `SLOW_CHUNK_01`, `domain_events_outbox` stores `AssistantTurnStopped` |
| REQ-12b | Lock V5 release & post-F5 recovery | Send follow-up turn immediately and after cold F5 | No `409` Lock V5 deadlock; partial reply (`SLOW_CHUNK_01`) and follow-up reply (`DETERMINISTIC_ACK:`) rehydrate across cold F5; post-F5 turn persists cleanly |

</frozen-after-approval>

## Code Map

- `apps/api/src/orcia_api/routers/_assistant_turn_producer_tool_loop.py` (`298` L) — live `progress` dict updates during SSE streaming loop & approval proposals.
- `apps/api/src/orcia_api/routers/_assistant_turn_producer.py` (`299` L) — cancel `watcher` early on `CancelledError`, restore `loop_progress`, clear after normal loop exit, deduplicate `_fail_stream`, remove redundant duplicate failure warning log.
- `packages/orcia-core/src/orcia_core/testing/cassette_llm.py` (`341` L) — `[CASSETTE_SLOW_STREAM]` + `[CASSETTE_SLOW_STREAM_MS:<n>]` slow-chunk streaming mode (`slow_acc` avoids shadowing).
- `apps/web/e2e/support/localLlmCassetteServer.ts` (`208` L) — `slowStreamBaseUrl` OpenAI-compatible SSE endpoint with `res.on("close")` timer cleanup and `closeAllConnections?.()`.
- `apps/web/e2e/support/localOidcStubServer.ts` (`204` L) — loopback OIDC stub (`.well-known/openid-configuration`, `/authorize`, `/token` with single-use code + `redirect_uri` check, `/userinfo`, `closeAllConnections?.()`).
- `apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts` (`389` L) — `REQ-11` OIDC SSO policy & callback E2E test.
- `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` (`244` L) — `REQ-12` SSE Stop/Abort + Lock V5 release + cold F5 E2E test.
- `tests/unit/test_assistant_turn_abort_partial_persistence.py` (`177` L) — L1a unit coverage for partial-text persistence, Lock V5 release, slow cassette cancellation, and 300-line caps.
- `tests/unit/test_e2e_sql_coverage_audit.py` (`320` L) — register `assistant_thread_messages` and `domain_events_outbox` for spec `02`.

## Tasks & Acceptance

- [x] `apps/api/src/orcia_api/routers/_assistant_turn_producer*.py` — restore partial streamed text on `CancelledError` within strict `<= 300` L cap (`296` L, `298` L).
- [x] `packages/orcia-core/src/orcia_core/testing/cassette_llm.py` & `localLlmCassetteServer.ts` — add deterministic slow-chunk SSE mode.
- [x] `tests/unit/test_assistant_turn_abort_partial_persistence.py` — L1a tests for abort persistence, Lock V5 release, slow cassette, and line caps.
- [x] `apps/web/e2e/support/localOidcStubServer.ts` & `14-auth-2fa-account-and-profile.spec.ts` — `REQ-11` OIDC SSO policy flow E2E.
- [x] `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` — `REQ-12` slow-stream Stop/Abort & Lock V5 release E2E.
- [x] `tests/unit/test_e2e_sql_coverage_audit.py` — register newly queried PG18 tables for spec `02`.
- [x] Run unit tests, Vitest locks, web build, Playwright specs `02` & `14`, quick review lens on `stage-diff`, and `agent_check.py gate --profile pre-merge` (pending final pre-merge run after review fixes).

## Review Triage Log

- **Pass 1 (`quick`, `flash`) — addressed `medium` + surgical `low` findings:**
  - `medium` (fixed): Cancelled `watcher` at the start of `except asyncio.CancelledError:` in `_assistant_turn_producer.py` so a second watchdog wake-up cannot interrupt `handle_turn_cancelled` mid-cleanup.
  - `low` (fixed): Updated `prog` on `approval_outcomes` in `_assistant_turn_producer_tool_loop.py` and cleared `loop_progress` after normal `run_streaming_tool_loop` return in `_assistant_turn_producer.py`.
  - `low` (fixed): Switched `/slow-stream/` disconnect listener in `localLlmCassetteServer.ts` to `res.on("close", cleanup)`, added `redirect_uri` validation in `localOidcStubServer.ts` `/token`, and added `server.closeAllConnections?.()` in both `close()` methods.
  - `low` (deferred): Reordering Lock V5 release out of `_flush_once` in `_assistant_turn_producer.py`, Round 2+ token estimation reset, and adding `attachErrorAlertProbe` to spec `14` test #4 are optional follow-up hardenings beyond Story 6 scope.
  - `false` / verified clean: Strict `<= 300` L producer caps (`299` L, `298` L), `<= 400` L spec caps (`244` L, `389` L), loopback-only OIDC stub, `$0` hermetic cassette mode, zero raw `page.request.*`, SQL coverage audit complete.

## Verification

- `tests/unit/test_assistant_turn_abort_partial_persistence.py` + 26.x audits + SQL coverage audit + UJ parity gate: `34 passed` (coverage XML exported to `.agent_check/tmp/coverage-story6.xml`).
- Web Vitest E2E locks (`e2e-openapi-helper-audit.test.ts`, `e2e-testids-sync-audit.test.ts`): `2 passed`.
- `pnpm --filter @orcia/web build`: exit `0` (`8.62s`).
- Playwright `desktop-cockpit`:
  - `e2e/02-assistant-streaming-and-folders.spec.ts`: `3 passed` (incl. `REQ-12` SSE Stop/Abort, partial-text persistence, `AssistantTurnStopped` outbox, Lock V5 follow-up, cold F5 rehydration, post-F5 follow-up).
  - `e2e/14-auth-2fa-account-and-profile.spec.ts`: `4 passed` (`1.1m`, incl. `REQ-11` `403 ERR_LOCAL_AUTH_DISABLED`, full loopback OIDC redirect/callback, `users.oidc_subject`, switch-back to `LOCAL` across cold F5).
- `pnpm site:sync`: exit `0` (`70/70` caps verified, `21/21` UJs, `67/67` E2E).
- `agent_check.py gate --profile pre-merge --base-rev 6f5a7a64 --coverage-xml .agent_check/tmp/coverage-story6.xml`: `PASS [gate:pre-merge]: 17/17 checks` (`48s`).
- Final post-review Playwright `desktop-cockpit` re-run (`e2e/02-assistant-streaming-and-folders.spec.ts` + `e2e/14-auth-2fa-account-and-profile.spec.ts`): `7 passed (1.5m)` confirming `watcher.cancel()`, `redirect_uri` validation, and `closeAllConnections?.()`.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Create | `tests/unit/test_assistant_turn_abort_partial_persistence.py`, `tests/unit/test_e2e_sql_coverage_audit.py` | Covers partial-text persistence & Lock V5 release on `CancelledError` (`_assistant_turn_producer*.py`), slow cassette mode (`cassette_llm.py`), 300-line producer caps, and spec `02` PG18 table audit registration. |
| **L1b — TS/Vitest** | N/A | — | No frontend runtime source code changed; existing Vitest E2E locks (`e2e-openapi-helper-audit.test.ts`, `e2e-testids-sync-audit.test.ts`) ran green (`2 passed`). |
| **L2 — PG18/Redis/S3** | N/A | — | Partial-text persistence, `AssistantTurnStopped` outbox, Lock V5 release, and `users.oidc_subject` persistence are verified end-to-end against real ephemeral PG18 + Redis in L5 specs `02` and `14`. |
| **L3 — Contract** | N/A | — | No OpenAPI schema, DTO, or external connector contract changes; loopback OIDC stub conforms to existing `/api/v1/auth/oidc/*` contract. |
| **L4 — Evals ($0)** | N/A | — | Existing golden evals remain unchanged; `[CASSETTE_SLOW_STREAM]` is opt-in test-only deterministic streaming mode (`$0`). |
| **Security/Red-Team** | N/A | — | Loopback-only OIDC stub (`127.0.0.1`) with single-use auth code and `redirect_uri` validation; `403 ERR_LOCAL_AUTH_DISABLED` lockout verified in spec `14` without relaxing production auth/RBAC guards. |
| **L5 — Playwright E2E** | Extend | `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts`, `apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts`, `apps/web/e2e/support/localOidcStubServer.ts`, `apps/web/e2e/support/localLlmCassetteServer.ts` | Covers `REQ-11` (OIDC SSO policy switch, `403` local lockout, loopback callback session, switch-back to `LOCAL` across cold F5) and `REQ-12` (mid-stream SSE Stop/Abort, partial-text PG18 persistence, Lock V5 release, post-F5 recovery); post-review run `7 passed (1.5m)`. |
