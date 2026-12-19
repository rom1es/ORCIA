---
title: 'E2E Coverage for Source Code RAG URI Authorization and Governed CodeGraph'
type: feature
ticket: '5'
created: '2026-12-19'
status: done
plan_conv_id: '54b11bbc-cc53-46e9-b8d0-354a4d32b847'
baseline_revision: '27c8a1a017166d409d15278ec9aedfb7ae0cd0fc'  # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 1
context:
  - apps/web/e2e/33-source-code-rag-uri-auth-and-codegraph.spec.ts
  - apps/web/e2e/support/localGitRepoFixture.ts
  - apps/web/e2e/support/localLlmCassetteServer.ts
  - infra/scripts/e2e/e2e_stack_config.py
  - infra/scripts/e2e/run_codegraph_indexer.py
  - packages/orcia-core/src/orcia_core/testing/_cassette_tool_cassettes.py
  - packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py
  - apps/api/src/orcia_api/routers/workspace_datasources.py
  - apps/api/src/orcia_api/routers/codegraph_mcp.py
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-10 (REQ-10a..d), OKR-2, OKR-3, INV-1, INV-2, INV-3, INV-4

**Problem:** `CAP-330` (Source Code RAG indexing, workspace URI authorization, and governed CodeGraph sidecar) is tracked as `verification: docs` with `e2e_remediation_ref: epic-e2e-uj-governance-remediation/story-5` and lacks a dedicated deterministic `$0` Playwright E2E spec verifying cross-workspace URI auth, local doc+AST indexing sync state, and governed CodeGraph/RAG Assistant citations across cold F5 reload.

**Approach:** Configure the isolated E2E stack with `CODEGRAPH_PROVIDER=pg_ast`, add a deterministic local Git Smart HTTP v1 fixture repository + isolated indexer CLI wrapper, extend the `$0` cassette tool double for `codegraph_locate_symbol` `repo_alias` extraction and optional `[CASSETTE_CITE_EVIDENCE]` tags, extend `/embeddings` batch support in `localLlmCassetteServer.ts`, author `33-source-code-rag-uri-auth-and-codegraph.spec.ts`, add L1a unit tests, and promote `CAP-330` to `verification: runtime` with index and site sync.

## Boundaries & Constraints

**Always:** `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-3` (Lockstep Cross-Artifact Consistency), `INV-4` (File Size `<= 400` L, DAG & No-Padding Discipline).

**Never:** Modify production application logic, call external SaaS or paid LLM APIs, add dependencies outside `ARCHITECTURE-SPINE.md`, or run against a non-isolated database in `run_codegraph_indexer.py`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-10a | Cross-workspace URI authorization | Workspace B contributor targets Workspace A datasource/codegraph/assistant | HTTP `403` on wsA endpoints, `404` on wsB invoke with wsA alias, zero wsA URIs in wsB citations; wsA succeeds with `provider: pg_ast` | Explicit `allowedApiStatuses` in E2E watcher |
| REQ-10b | Local fixture Git doc+AST indexing | Attach fixture repo on `/spaces/$wsA/sources`, sync & run `run_codegraph_indexer.py` | Initial `INDEXING` then `SYNCED`/`READY` with matching `head_sha`, `kb_documents`, `DOC_PARENT_CHILD` + `AST_SYMBOL` chunks (`embedding IS NOT NULL`), `code_graph_edges`; survives cold F5 | Fail-closed isolated DB guard in CLI |
| REQ-10c | Governed CodeGraph Assistant tool + citations | Speed 2 prompt with `[CASSETTE_TOOL_LOOP] [CASSETTE_TOOL_NAME:codegraph_locate_symbol] [CASSETTE_CITE_EVIDENCE]` | Tool trace visible, `[S1]`/`[G1]` verified without `[UNVERIFIED]`, `O1` tool output, `audit_ledger` `ASSISTANT_TOOL_INVOKED`, survives cold F5 | Zero phantom tags stripped |
| REQ-10d | Promote `CAP-330` & parity | Link spec `33` in `CAP-180`, `CAP-260`, `CAP-330`; set `CAP-330` `runtime`, drop `e2e_remediation_ref` | `capabilities-index.md`, `pnpm site:sync`, `pnpm site:check`, `uj_e2e_coverage.py`, `gate --profile pre-merge` exit `0` | Verified via CLI gates |

</frozen-after-approval>

## Code Map

- Scout pack: `.agent_check/tmp/scout_pack-story-e2e-coverage-for-source-code-rag-uri-authorization-and-governed-codegraph.md`
- `infra/scripts/e2e/e2e_stack_config.py` — add default `CODEGRAPH_PROVIDER=pg_ast` in `build_api_env()`.
- `infra/scripts/e2e/run_codegraph_indexer.py` — new isolated E2E CLI invoking `execute_codegraph_index_job_async`.
- `packages/orcia-core/src/orcia_core/testing/_cassette_tool_cassettes.py` — extract `repo_alias` enum for `codegraph_locate_symbol`, strip markers, append `[S1] [G1]` on `[CASSETTE_CITE_EVIDENCE]`.
- `apps/web/e2e/support/localLlmCassetteServer.ts` — support batched `input: string[]` in `/embeddings`.
- `apps/web/e2e/support/localGitRepoFixture.ts` — new `$0` local Git Smart HTTP v1 fixture repo + indexer helper.
- `apps/web/e2e/33-source-code-rag-uri-auth-and-codegraph.spec.ts` — new E2E spec covering `REQ-10a..c` (`<= 400` L).
- `tests/unit/test_e2e_stack_config.py` & `tests/unit/test_story_26_6a_edge_cases_and_cassettes.py` — L1a unit coverage.
- `docs/product/capabilities.yaml`, `docs/product/capabilities-index.md` — promote `CAP-330`, link spec `33` on `CAP-180`/`CAP-260`/`CAP-330`.

## Tasks & Acceptance

**Execution:**
- [x] `infra/scripts/e2e/e2e_stack_config.py` -- default `CODEGRAPH_PROVIDER=pg_ast` -- enable PG18 AST CodeGraph in isolated E2E stack.
- [x] `infra/scripts/e2e/run_codegraph_indexer.py` -- add isolated CLI wrapper -- execute real doc+AST indexing on `orcia_e2e`.
- [x] `packages/orcia-core/src/orcia_core/testing/_cassette_tool_cassettes.py` -- support `codegraph_locate_symbol` `repo_alias` and `[CASSETTE_CITE_EVIDENCE]` -- enable deterministic `$0` tool loop + inline `[S1]`/`[G1]` citations.
- [x] `apps/web/e2e/support/localLlmCassetteServer.ts` -- batch `/embeddings` response -- satisfy `HttpxOpenAiCompatibleEmbeddingAdapter` batch calls.
- [x] `apps/web/e2e/support/localGitRepoFixture.ts` -- serve local Git repo via Smart HTTP v1 + async indexer runner + isolated wsB setup helper -- enable real shallow clone/index in E2E.
- [x] `apps/web/src/features/inbox/assistantTurnSseProcessor.ts` -- preserve structured `citation_map` SSE payload when `turn_completed` emits tag-keyed dict -- user-approved fix for live-SSE bug discovered by spec `33`.
- [x] `apps/web/e2e/33-source-code-rag-uri-auth-and-codegraph.spec.ts` -- cover `REQ-10a..c` -- deterministic PG18 + cold F5 E2E proof.
- [x] `tests/unit/test_e2e_stack_config.py`, `tests/unit/test_story_26_6a_edge_cases_and_cassettes.py`, `apps/web/src/__tests__/story-26-9-inbox-server-history-citations-and-deepen.test.tsx` -- extend L1a/L1b tests -- verify harness guard, cassette behavior, and SSE precedence fix.
- [x] `docs/product/capabilities.yaml` -- promote `CAP-330` & link spec `33` on `CAP-180`/`CAP-260`/`CAP-330` -- sync index and showcase site.

**Acceptance Criteria:**
- REQ-10a: WHEN Workspace B queries Workspace A datasource/codegraph/assistant endpoints, the system shall return HTTP `403` (and `404` on unattached alias, zero wsA URIs in wsB citations), while Workspace A returns `200` with `provider: "pg_ast"`.
- REQ-10b: WHEN fixture Git source is attached and indexed on `/spaces/$wsA/sources`, PG18 shall persist `SYNCED`/`READY`, matching `head_sha`, `kb_documents`, `DOC_PARENT_CHILD` + `AST_SYMBOL` chunks with non-null embeddings, and `code_graph_edges` across cold F5.
- REQ-10c: WHEN My Assistant runs a `SPEED_2_AGENT_TOOLS` code question using the `$0` cassette LLM, it shall execute `codegraph_locate_symbol`, emit verified `[S1]`/`[G1]` citations and `ASSISTANT_TOOL_INVOKED` audit row, and survive cold F5.
- REQ-10d: WHEN `CAP-330` is promoted to `verification: runtime`, `generate_capabilities_index.py`, `pnpm site:sync`, `pnpm site:check`, and `agent_check.py gate --profile pre-merge` shall exit `0`.

## Implementation Notes

- Kept frontend loopback SSRF guard (`gitSourceOnboardingHelpers.ts`) intact; spec `33` attaches the `127.0.0.1` fixture repo via `POST /api/v1/workspaces/{wsA}/datasources`, then verifies and syncs it via `/spaces/$wsA/sources` (`PENDING_INITIAL_SYNC` -> `INDEXING` -> `SYNCED`/`READY` after real `run_codegraph_indexer.py` execution).
- Switched `runCodegraphIndexerOnE2eStack` in `localGitRepoFixture.ts` from `execFileSync` to async `spawn` (parsing last non-empty JSON line) to avoid blocking the Node.js event loop serving the loopback Git HTTP fixture and cassette `/embeddings` server.
- Fixed cassette inline marker in `_cassette_tool_cassettes.py` (`" — evidence [S1] [G1] verified."`) so `sanitizeAssistantDisplayReply` does not strip trailing `[S1] [G1]` tags.
- **User-approved minimal bugfix discovered by spec `33`:** `apps/web/src/features/inbox/assistantTurnSseProcessor.ts:188` previously overwrote the structured `citation_map` SSE payload (`{sources, glossary_items, tool_outputs}`) with `turn_completed.citation_map` (a tag-keyed dict `{S1, G1, O1}` from `_assistant_turn_finalizer.py:114`), hiding the Sources/Citations toggle button on live Assistant turns until cold F5 reload. Fixed precedence to preserve `latestCitationMap` unless `completedMap` itself has structured arrays, with Vitest regression coverage in `story-26-9-inbox-server-history-citations-and-deepen.test.tsx`.

## Plan Change Log

## Review Triage Log

- **Pass 1 (`quick`, `flash`) — PASS** (post-worker gate `7/7` checks green; `high: 0`, `medium: 0`, `low: 1`, `false: 0`):
  - `REQ-10a` (cross-workspace `403`, unattached alias `404`, zero wsA URI leak in wsB stream, wsA `provider: "pg_ast"` + `READY`): **PASS**.
  - `REQ-10b` (local Git Smart HTTP v1 fixture, `PENDING_INITIAL_SYNC` -> `INDEXING` -> `SYNCED`/`READY`, `head_sha`, `kb_documents`, `DOC_PARENT_CHILD` `CHILD` non-null embedding, `AST_SYMBOL`, `code_graph_edges`, cold F5): **PASS**.
  - `REQ-10c` (`codegraph_locate_symbol`, verified `[S1]`/`[G1]` without `[UNVERIFIED]`, live Citations toggle via `assistantTurnSseProcessor.ts` fix, `O1`, `audit_ledger` `ASSISTANT_TOOL_INVOKED`, cold F5): **PASS**.
  - `REQ-10d` (`CAP-330` `runtime`, `verified_at: "2026-12-19"`, `e2e_remediation_ref` removed, spec `33` linked across `CAP-180`/`CAP-260`/`CAP-330`, zero forbidden terms/hex literals): **PASS**.
  - `INV-1..4` (`$0` hermetic execution, header parity, lockstep site sync `70/70` verified / `67` E2E / `21/21` UJs, all files `<= 400` L, security guards untouched): **PASS**.
  - `low` (`deferred` optional hygiene): `apps/web/e2e/support/localGitRepoFixture.ts` `spawn("git", ["upload-pack", ...])` leaves `proc.stderr` unread and does not kill `proc` on premature `res.on("close")`. Harmless on small deterministic fixtures.

## Verification

**Commands:**
- `.venv/bin/pytest tests/unit/test_e2e_stack_config.py tests/unit/test_story_26_6a_edge_cases_and_cassettes.py tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py tests/unit/test_site_catalog_sync.py -q` -- exit `0` (`47 passed`).
- `.venv/bin/pytest tests/unit/test_story_26_6a_edge_cases_and_cassettes.py -q` (post-typing fix) -- exit `0` (`5 passed`).
- `pnpm --filter @orcia/web exec vitest run src/__tests__/story-26-9-inbox-server-history-citations-and-deepen.test.tsx` -- exit `0` (`4 passed`).
- `pnpm --filter @orcia/web build` -- exit `0` (`✓ built in 7.76s`).
- `ORCIA_E2E_SKIP_BUILD=1 pnpm --filter @orcia/web exec playwright test e2e/33-source-code-rag-uri-auth-and-codegraph.spec.ts --project=desktop-cockpit` -- exit `0` (`1 passed (43.7s)`, `0` unexpected page/API errors).
- `.venv/bin/python scripts/generate_capabilities_index.py` -- exit `0`.
- `pnpm site:sync` -- exit `0` (`70/70` caps verified, `21/21` UJs, `67/67` E2E covered).
- `pnpm site:check` -- exit `0` (`355 reports, 25 routes, 142 UI primitives`).
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id story-e2e-coverage-for-source-code-rag-uri-authorization-and-governed-codegraph` -- exit `0` (`PASS [gate:post-worker]: 7/7 checks`).
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev 27c8a1a017166d409d15278ec9aedfb7ae0cd0fc --coverage-xml .agent_check/tmp/coverage-story5.xml` -- exit `0` (`PASS [gate:pre-merge]: 17/17 checks`).
- `.venv/bin/pytest tests/unit/test_e2e_sql_coverage_audit.py -q` -- exit `0` (`2 passed` after registering spec `33` in `SPEC_ALLOWED_DOMAIN_TABLES`).
- Note on `close-story` step 4/11 (`budget`, log `.agent_check/logs/budget-tests_unit-20261219T105613Z.log`): caught missing spec `33` in `test_e2e_sql_coverage_audit.py` (fixed and verified `2 passed`); remaining two failures are unrelated to Story 5 (`tests/unit/tooling/test_agent_rules_and_fixture_index.py:317` pre-existing on `main`, and parallel xdist teardown `KeyError: 'declarative_pack_bundles'` in `tests/unit/test_story_30_2_assistant_conversational_prompt.py::test_story_30_2_governance_preview_endpoint_stays_dedicated_for_tab_3`). Untouched as out-of-scope.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/test_e2e_stack_config.py`, `tests/unit/test_story_26_6a_edge_cases_and_cassettes.py`, `tests/unit/test_e2e_sql_coverage_audit.py` | Covers `CODEGRAPH_PROVIDER=pg_ast` default/override, `run_codegraph_indexer.py` isolation guard & serialization, cassette `repo_alias` + `[CASSETTE_CITE_EVIDENCE]`, and spec `33` domain tables. |
| **L1b — TS/Vitest** | Extend | `apps/web/src/__tests__/story-26-9-inbox-server-history-citations-and-deepen.test.tsx` | Regression coverage for live SSE `citation_map` precedence fix in `assistantTurnSseProcessor.ts`. |
| **L2 — PG18/Redis/S3** | N/A | — | Existing L2 PG18 suites cover indexing/URI auth/codegraph; Story 5 verifies end-to-end via L5 against ephemeral PG18/Redis. |
| **L3 — Contract** | N/A | — | No OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | Existing golden evals remain unchanged (new citation marker is opt-in via `[CASSETTE_CITE_EVIDENCE]`). |
| **Security/Red-Team** | N/A | — | Cross-workspace `403` isolation exercised in E2E spec `33`; no production auth/RBAC code changed. |
| **L5 — Playwright E2E** | Create | `apps/web/e2e/33-source-code-rag-uri-auth-and-codegraph.spec.ts` | Covers `REQ-10a..c` against real PG18 + `$0` cassette LLM & local Git Smart HTTP v1 fixture. |
