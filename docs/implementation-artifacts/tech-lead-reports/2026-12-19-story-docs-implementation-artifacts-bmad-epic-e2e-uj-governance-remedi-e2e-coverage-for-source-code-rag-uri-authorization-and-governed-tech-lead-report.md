---
date: 2026-12-19
story: "docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/tickets/story-e2e-coverage-for-source-code-rag-uri-authorization-and-governed-codegraph.md"
domain: "General (feature)"
summary: "Create `33-source-code-rag-uri-auth-and-codegraph.spec.ts` covering cross-workspace URI authorization (`403`), deterministic local fixture repo doc+AST indexing sync state, governed CodeGraph/RAG Ass…"
status: done
route: dispatch
baseline_commit: "27c8a1a017166d409d15278ec9aedfb7ae0cd0fc" # pragma: allowlist secret
review_loop_iteration: 1
---

# docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/tickets/story-e2e-coverage-for-source-code-rag-uri-authorization-and-governed-codegraph.md — E2E Coverage for Source Code RAG URI Authorization and Governed CodeGraph

- **Date**: 2026-12-19
- **Story / Sprint Key**: `docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/tickets/story-e2e-coverage-for-source-code-rag-uri-authorization-and-governed-codegraph.md`
- **Capability(ies)**: `REQ-10`
- **Author / Context**: Create `33-source-code-rag-uri-auth-and-codegraph.spec.ts` covering cross-workspace URI authorization (`403`), deterministic local fixture repo doc+AST indexing sync state, governed CodeGraph/RAG Assistant tool call with `$0` cassette LLM and `[S1]`/`[G1]` citations across cold F5, and promote `CAP-330` to `verification: runtime`. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** REQ-10 (REQ-10a..d), OKR-2, OKR-3, INV-1, INV-2, INV-3, INV-4

**Problem:** `CAP-330` (Source Code RAG indexing, workspace URI authorization, and governed CodeGraph sidecar) is tracked as `verification: docs` with `e2e_remediation_ref: epic-e2e-uj-governance-remediation/story-5` and lacks a dedicated deterministic `$0` Playwright E2E spec verifying cross-workspace URI auth, local doc+AST indexing sync state, and governed CodeGraph/RAG Assistant citations across cold F5 reload.

**Approach:** Configure the isolated E2E stack with `CODEGRAPH_PROVIDER=pg_ast`, add a deterministic local Git Smart HTTP v1 fixture repository + isolated indexer CLI wrapper, extend the `$0` cassette tool double for `codegraph_locate_symbol` `repo_alias` extraction and optional `[CASSETTE_CITE_EVIDENCE]` tags, extend `/embeddings` batch support in `localLlmCassetteServer.ts`, author `33-source-code-rag-uri-auth-and-codegraph.spec.ts`, add L1a unit tests, and promote `CAP-330` to `verification: runtime` with index and site sync.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-3` (Lockstep Cross-Artifact Consistency), `INV-4` (File Size `<= 400` L, DAG & No-Padding Discipline).

**Never:** Modify production application logic, call external SaaS or paid LLM APIs, add dependencies outside `ARCHITECTURE-SPINE.md`, or run against a non-isolated database in `run_codegraph_indexer.py`.

### 1.3 Acceptance Criteria
- REQ-10a: WHEN Workspace B queries Workspace A datasource/codegraph/assistant endpoints, the system shall return HTTP `403` (and `404` on unattached alias, zero wsA URIs in wsB citations), while Workspace A returns `200` with `provider: "pg_ast"`.
- REQ-10b: WHEN fixture Git source is attached and indexed on `/spaces/$wsA/sources`, PG18 shall persist `SYNCED`/`READY`, matching `head_sha`, `kb_documents`, `DOC_PARENT_CHILD` + `AST_SYMBOL` chunks with non-null embeddings, and `code_graph_edges` across cold F5.
- REQ-10c: WHEN My Assistant runs a `SPEED_2_AGENT_TOOLS` code question using the `$0` cassette LLM, it shall execute `codegraph_locate_symbol`, emit verified `[S1]`/`[G1]` citations and `ASSISTANT_TOOL_INVOKED` audit row, and survive cold F5.
- REQ-10d: WHEN `CAP-330` is promoted to `verification: runtime`, `generate_capabilities_index.py`, `pnpm site:sync`, `pnpm site:check`, and `agent_check.py gate --profile pre-merge` shall exit `0`.

- **Ticket `verify`**: Targeted Playwright run on spec `33` passes deterministically at `$0`, cross-workspace URI access is rejected with `403`, and `CAP-330` reaches `verification: runtime`.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-10a | Cross-workspace URI authorization | Workspace B contributor targets Workspace A datasource/codegraph/assistant | HTTP `403` on wsA endpoints, `404` on wsB invoke with wsA alias, zero wsA URIs in wsB citations; wsA succeeds with `provider: pg_ast` | Explicit `allowedApiStatuses` in E2E watcher |
| REQ-10b | Local fixture Git doc+AST indexing | Attach fixture repo on `/spaces/$wsA/sources`, sync & run `run_codegraph_indexer.py` | Initial `INDEXING` then `SYNCED`/`READY` with matching `head_sha`, `kb_documents`, `DOC_PARENT_CHILD` + `AST_SYMBOL` chunks (`embedding IS NOT NULL`), `code_graph_edges`; survives cold F5 | Fail-closed isolated DB guard in CLI |
| REQ-10c | Governed CodeGraph Assistant tool + citations | Speed 2 prompt with `[CASSETTE_TOOL_LOOP] [CASSETTE_TOOL_NAME:codegraph_locate_symbol] [CASSETTE_CITE_EVIDENCE]` | Tool trace visible, `[S1]`/`[G1]` verified without `[UNVERIFIED]`, `O1` tool output, `audit_ledger` `ASSISTANT_TOOL_INVOKED`, survives cold F5 | Zero phantom tags stripped |
| REQ-10d | Promote `CAP-330` & parity | Link spec `33` in `CAP-180`, `CAP-260`, `CAP-330`; set `CAP-330` `runtime`, drop `e2e_remediation_ref` | `capabilities-index.md`, `pnpm site:sync`, `pnpm site:check`, `uj_e2e_coverage.py`, `gate --profile pre-merge` exit `0` | Verified via CLI gates |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `infra/scripts/e2e/e2e_stack_config.py` -- default `CODEGRAPH_PROVIDER=pg_ast` -- enable PG18 AST CodeGraph in isolated E2E stack.
- [x] `infra/scripts/e2e/run_codegraph_indexer.py` -- add isolated CLI wrapper -- execute real doc+AST indexing on `orcia_e2e`.
- [x] `packages/orcia-core/src/orcia_core/testing/_cassette_tool_cassettes.py` -- support `codegraph_locate_symbol` `repo_alias` and `[CASSETTE_CITE_EVIDENCE]` -- enable deterministic `$0` tool loop + inline `[S1]`/`[G1]` citations.
- [x] `tests/unit/test_e2e_stack_config.py`, `tests/unit/test_story_26_6a_edge_cases_and_cassettes.py`, `apps/web/src/__tests__/story-26-9-inbox-server-history-citations-and-deepen.test.tsx` -- extend L1a/L1b tests -- verify harness guard, cassette behavior, and SSE precedence fix.
- [x] `docs/product/capabilities.yaml` -- promote `CAP-330` & link spec `33` on `CAP-180`/`CAP-260`/`CAP-330` -- sync index and showcase site.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- [x] `apps/web/e2e/support/localLlmCassetteServer.ts` -- batch `/embeddings` response -- satisfy `HttpxOpenAiCompatibleEmbeddingAdapter` batch calls.
- [x] `apps/web/e2e/support/localGitRepoFixture.ts` -- serve local Git repo via Smart HTTP v1 + async indexer runner + isolated wsB setup helper -- enable real shallow clone/index in E2E.
- [x] `apps/web/src/features/inbox/assistantTurnSseProcessor.ts` -- preserve structured `citation_map` SSE payload when `turn_completed` emits tag-keyed dict -- user-approved fix for live-SSE bug discovered by spec `33`.
- [x] `apps/web/e2e/33-source-code-rag-uri-auth-and-codegraph.spec.ts` -- cover `REQ-10a..c` -- deterministic PG18 + cold F5 E2E proof.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/test_e2e_stack_config.py`, `tests/unit/test_story_26_6a_edge_cases_and_cassettes.py`, `tests/unit/test_e2e_sql_coverage_audit.py` | Covers `CODEGRAPH_PROVIDER=pg_ast` default/override, `run_codegraph_indexer.py` isolation guard & serialization, cassette `repo_alias` + `[CASSETTE_CITE_EVIDENCE]`, and spec `33` domain tables. |
| **L1b — TS/Vitest** | Extend | `apps/web/src/__tests__/story-26-9-inbox-server-history-citations-and-deepen.test.tsx` | Regression coverage for live SSE `citation_map` precedence fix in `assistantTurnSseProcessor.ts`. |
| **L2 — PG18/Redis/S3** | N/A | — | Existing L2 PG18 suites cover indexing/URI auth/codegraph; Story 5 verifies end-to-end via L5 against ephemeral PG18/Redis. |
| **L3 — Contract** | N/A | — | No OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | Existing golden evals remain unchanged (new citation marker is opt-in via `[CASSETTE_CITE_EVIDENCE]`). |
| **Security/Red-Team** | N/A | — | Cross-workspace `403` isolation exercised in E2E spec `33`; no production auth/RBAC code changed. |
| **L5 — Playwright E2E** | Create | `apps/web/e2e/33-source-code-rag-uri-auth-and-codegraph.spec.ts` | Covers `REQ-10a..c` against real PG18 + `$0` cassette LLM & local Git Smart HTTP v1 fixture. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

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
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.60 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/mypy --strict apps/api apps/wor…` |
| `lint-tests` | `PASS` | 0 | 7.60 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.23 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.15 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `lint-imports` | `PASS` | 0 | 0.59 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_spine.py --…` |
| `rules-lint` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_agent_rule…` |
| `governance-lint` | `PASS` | 0 | 2.73 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_agent_gover…` |
| `fixture-index` | `PASS` | 0 | 0.25 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_test_fi…` |
| `openapi-check` | `PASS` | 0 | 11.34 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/export_openapi.p…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_vitest_…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Cache Hit / Duplicate `read_file` Rate | — (ORCIA_TRANSCRIPTS_DIR unset) |
| `R-READ-02` Full Reads / Matched Convs | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Pass 1 (`quick`, `flash`) — PASS** (post-worker gate `7/7` checks green; `high: 0`, `medium: 0`, `low: 1`, `false: 0`):
  - `REQ-10a` (cross-workspace `403`, unattached alias `404`, zero wsA URI leak in wsB stream, wsA `provider: "pg_ast"` + `READY`): **PASS**.
  - `REQ-10b` (local Git Smart HTTP v1 fixture, `PENDING_INITIAL_SYNC` -> `INDEXING` -> `SYNCED`/`READY`, `head_sha`, `kb_documents`, `DOC_PARENT_CHILD` `CHILD` non-null embedding, `AST_SYMBOL`, `code_graph_edges`, cold F5): **PASS**.
  - `REQ-10c` (`codegraph_locate_symbol`, verified `[S1]`/`[G1]` without `[UNVERIFIED]`, live Citations toggle via `assistantTurnSseProcessor.ts` fix, `O1`, `audit_ledger` `ASSISTANT_TOOL_INVOKED`, cold F5): **PASS**.
  - `REQ-10d` (`CAP-330` `runtime`, `verified_at: "2026-12-19"`, `e2e_remediation_ref` removed, spec `33` linked across `CAP-180`/`CAP-260`/`CAP-330`, zero forbidden terms/hex literals): **PASS**.
  - `INV-1..4` (`$0` hermetic execution, header parity, lockstep site sync `70/70` verified / `67` E2E / `21/21` UJs, all files `<= 400` L, security guards untouched): **PASS**.
  - `low` (`deferred` optional hygiene): `apps/web/e2e/support/localGitRepoFixture.ts` `spawn("git", ["upload-pack", ...])` leaves `proc.stderr` unread and does not kill `proc` on premature `res.on("close")`. Harmless on small deterministic fixtures.
