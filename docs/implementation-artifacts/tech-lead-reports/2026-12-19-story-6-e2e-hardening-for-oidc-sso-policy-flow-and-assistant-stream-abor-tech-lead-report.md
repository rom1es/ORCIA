---
date: 2026-12-19
story: "6"
domain: "General (feature)"
summary: "Extend `14-auth-2fa-account-and-profile.spec.ts` with a deterministic local loopback OIDC SSO stub flow (`CAP-001`/`UJ-13`), and extend `02-assistant-streaming-and-folders.spec.ts` plus `localLlmCass…"
status: done
route: dispatch
baseline_commit: "6f5a7a64" # pragma: allowlist secret
review_loop_iteration: 0
---

# 6 — E2E Hardening for OIDC SSO Policy Flow and Assistant Stream Abort

- **Date**: 2026-12-19
- **Story / Sprint Key**: `6`
- **Capability(ies)**: `REQ-11`, `REQ-12`
- **Author / Context**: Extend `14-auth-2fa-account-and-profile.spec.ts` with a deterministic local loopback OIDC SSO stub flow (`CAP-001`/`UJ-13`), and extend `02-assistant-streaming-and-folders.spec.ts` plus `localLlmCassetteServer.ts` with a slow-stream SSE Stop/Abort button test verifying Lock V5 release (`CAP-075`/`UJ-17`). | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-11, REQ-12 (REQ-12a, REQ-12b), OKR-4, INV-1, INV-4

**Problem:** Existing `runtime` capabilities `CAP-001` (`UJ-13`) and `CAP-075` (`UJ-17`) lack E2E coverage for (1) full OIDC SSO policy switch, local-login lockout, callback session issuance, and safe switch-back to `LOCAL` against a local loopback IdP stub, and (2) mid-stream SSE Stop/Abort persistence with Lock V5 release. In addition, `_assistant_turn_producer.py` dropped partial streamed text when `asyncio.CancelledError` fired inside `run_streaming_tool_loop(...)`, because `streamed_text` was only returned on normal loop exit.

**Approach:**
1. Propagate live loop progress (`streamed_text`, `thinking_text`, `emitted_tokens`, `obs_in`, `obs_out`, `saw_usage`) from `run_streaming_tool_loop` via an optional `progress` dict so `execute_turn_producer_task` restores partial reply state on `asyncio.CancelledError` before flushing `assistant_thread_messages` and releasing Lock V5 — keeping both producer modules strictly `<= 300` lines.
2. Add deterministic `[CASSETTE_SLOW_STREAM]` mode to `DeterministicCassetteLlmStreamingAdapter` and `slowStreamBaseUrl` to `localLlmCassetteServer.ts`.
3. Add a deterministic loopback OIDC provider stub (`localOidcStubServer.ts`) and extend spec `14` (`REQ-11`) and spec `02` (`REQ-12`).
4. Register `assistant_thread_messages` and `domain_events_outbox` for spec `02` in `tests/unit/test_e2e_sql_coverage_audit.py`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

- **Always:** `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-4` (File Size `<= 400` L; `_assistant_turn_producer.py` and `_assistant_turn_producer_tool_loop.py` strictly `<= 300` L).
- **Never:** External IdP calls, live LLM traffic, raw `page.request.*` outside `typedApiRequest.ts`, committing or starting Story 7 before user review.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Targeted Playwright runs on specs `02` and `14` pass with zero external network calls, OIDC exclusive-mode lockout verified, and mid-stream SSE abort plus follow-up turn verified across cold F5.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / Condition | Expected Output / Behavior |
| --- | --- | --- | --- |
| REQ-11 | OIDC SSO policy & callback flow | Switch auth policy to `SSO` pointing to `127.0.0.1` OIDC stub, logout, attempt local login, click SSO button, switch back to `LOCAL` | `POST /api/v1/auth/login` rejected `403` (`ERR_LOCAL_AUTH_DISABLED`), local form hidden, OIDC callback links `users.oidc_subject` & issues session, switch-back to `LOCAL` persists across cold F5 |
| REQ-12a | Mid-stream SSE Stop/Abort | Send `[CASSETTE_SLOW_STREAM]` prompt, wait for `SLOW_CHUNK_01`, click Stop | Stream halts promptly, `assistant-generation-stopped-badge` shown, `SLOW_CHUNK_20` absent, PG18 `assistant_thread_messages` stores partial `SLOW_CHUNK_01`, `domain_events_outbox` stores `AssistantTurnStopped` |
| REQ-12b | Lock V5 release & post-F5 recovery | Send follow-up turn immediately and after cold F5 | No `409` Lock V5 deadlock; partial reply (`SLOW_CHUNK_01`) and follow-up reply (`DETERMINISTIC_ACK:`) rehydrate across cold F5; post-F5 turn persists cleanly |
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
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Create | `tests/unit/test_assistant_turn_abort_partial_persistence.py`, `tests/unit/test_e2e_sql_coverage_audit.py` | Covers partial-text persistence & Lock V5 release on `CancelledError` (`_assistant_turn_producer*.py`), slow cassette mode (`cassette_llm.py`), 300-line producer caps, and spec `02` PG18 table audit registration. |
| **L1b — TS/Vitest** | N/A | — | No frontend runtime source code changed; existing Vitest E2E locks (`e2e-openapi-helper-audit.test.ts`, `e2e-testids-sync-audit.test.ts`) ran green (`2 passed`). |
| **L2 — PG18/Redis/S3** | N/A | — | Partial-text persistence, `AssistantTurnStopped` outbox, Lock V5 release, and `users.oidc_subject` persistence are verified end-to-end against real ephemeral PG18 + Redis in L5 specs `02` and `14`. |
| **L3 — Contract** | N/A | — | No OpenAPI schema, DTO, or external connector contract changes; loopback OIDC stub conforms to existing `/api/v1/auth/oidc/*` contract. |
| **L4 — Evals ($0)** | N/A | — | Existing golden evals remain unchanged; `[CASSETTE_SLOW_STREAM]` is opt-in test-only deterministic streaming mode (`$0`). |
| **Security/Red-Team** | N/A | — | Loopback-only OIDC stub (`127.0.0.1`) with single-use auth code and `redirect_uri` validation; `403 ERR_LOCAL_AUTH_DISABLED` lockout verified in spec `14` without relaxing production auth/RBAC guards. |
| **L5 — Playwright E2E** | Extend | `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts`, `apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts`, `apps/web/e2e/support/localOidcStubServer.ts`, `apps/web/e2e/support/localLlmCassetteServer.ts` | Covers `REQ-11` (OIDC SSO policy switch, `403` local lockout, loopback callback session, switch-back to `LOCAL` across cold F5) and `REQ-12` (mid-stream SSE Stop/Abort, partial-text PG18 persistence, Lock V5 release, post-F5 recovery); post-review run `7 passed (1.5m)`. |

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
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `PASS` (exit `0`)

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 1.37 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/mypy --strict apps/api apps/wor…` |
| `lint-tests` | `PASS` | 0 | 9.75 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.08 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.26 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `site-check` | `PASS` | 0 | 2.17 | `/home/romain/.nvm/versions/node/v25.9.0/bin/pnpm site:check` |
| `lint-imports` | `PASS` | 0 | 0.39 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_spine.py --…` |
| `rules-lint` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_agent_rule…` |
| `governance-lint` | `PASS` | 0 | 2.24 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_agent_gover…` |
| `fixture-index` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_test_fi…` |
| `implementation-docs` | `PASS` | 0 | 0.30 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_implementa…` |
| `openapi-check` | `PASS` | 0 | 9.51 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/export_openapi.p…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_vitest_…` |
| `coverage-gate` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/agent_check_lib/…` |
| `diff-cover` | `PASS` | 0 | 0.32 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m diff_cover.diff_cover…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Cache Hit / Duplicate `read_file` Rate | — (ORCIA_TRANSCRIPTS_DIR unset) |
| `R-READ-02` Full Reads / Matched Convs | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Pass 1 (`quick`, `flash`) — addressed `medium` + surgical `low` findings:**
  - `medium` (fixed): Cancelled `watcher` at the start of `except asyncio.CancelledError:` in `_assistant_turn_producer.py` so a second watchdog wake-up cannot interrupt `handle_turn_cancelled` mid-cleanup.
  - `low` (fixed): Updated `prog` on `approval_outcomes` in `_assistant_turn_producer_tool_loop.py` and cleared `loop_progress` after normal `run_streaming_tool_loop` return in `_assistant_turn_producer.py`.
  - `low` (fixed): Switched `/slow-stream/` disconnect listener in `localLlmCassetteServer.ts` to `res.on("close", cleanup)`, added `redirect_uri` validation in `localOidcStubServer.ts` `/token`, and added `server.closeAllConnections?.()` in both `close()` methods.
  - `low` (deferred): Reordering Lock V5 release out of `_flush_once` in `_assistant_turn_producer.py`, Round 2+ token estimation reset, and adding `attachErrorAlertProbe` to spec `14` test #4 are optional follow-up hardenings beyond Story 6 scope.
  - `false` / verified clean: Strict `<= 300` L producer caps (`299` L, `298` L), `<= 400` L spec caps (`244` L, `389` L), loopback-only OIDC stub, `$0` hermetic cassette mode, zero raw `page.request.*`, SQL coverage audit complete.
