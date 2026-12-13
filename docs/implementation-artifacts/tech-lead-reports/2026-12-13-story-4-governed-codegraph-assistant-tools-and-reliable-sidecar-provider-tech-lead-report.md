---
date: 2026-12-13
story: "4"
domain: "General (feature)"
summary: "Fix `ORCIA_CODEGRAPH_INTERNAL_TOKEN` and remove fabricated outputs in `GitNexusMcpHttpProvider`, add `PgAstFallbackCodegraphProvider`, and wire the 5 read-only `codegraph_*` tools into `GovernedAssis…"
status: done
route: dispatch
baseline_commit: "5a2fa26a9bb3fd5b1ad14c56aeecfd00111cb7ad" # pragma: allowlist secret
review_loop_iteration: 0
---

# 4 — Governed CodeGraph Assistant Tools and Reliable Sidecar Provider

- **Date**: 2026-12-13
- **Story / Sprint Key**: `4`
- **Capability(ies)**: `REQ-13`, `REQ-14`, `REQ-15`, `REQ-16`
- **Author / Context**: Fix `ORCIA_CODEGRAPH_INTERNAL_TOKEN` and remove fabricated outputs in `GitNexusMcpHttpProvider`, add `PgAstFallbackCodegraphProvider`, and wire the 5 read-only `codegraph_*` tools into `GovernedAssistantToolRouter` for `READY` repos in `SPEED_2`/`SPEED_3`. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-13, REQ-14, REQ-15, REQ-16` | `INV-1, INV-4, INV-5, INV-6` | `OKR-4`
**Problem:** `GitNexusMcpHttpProvider` reads the wrong token env var and fabricates `ok=True`/`// file_path` on failure; no `pg_ast` provider exists; the 5 `codegraph_*` tools are unwired from `GovernedAssistantToolRouter`.
**Approach:** Make `GitNexusMcpHttpProvider` honest/token-aligned, add `PgAstFallbackCodegraphProvider` (`<= 300 L`) on PG18 `kb_chunks`/`code_graph_edges`, and wire governed read-only `codegraph_*` tools in `SPEED_2`/`SPEED_3` for `READY` repos.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1` DAG (`lint-imports`=0, zero SQL/Git in `orcia_core`, zero new deps, prod `<= 400 L`, `pg_ast_provider.py <= 300 L`); `INV-4` zero `gitnexus_graphs` mount on `apps/api`, server `workspace_id`, `verify_repo_access`, `READY` check, anti-traversal & `<= 250` L span; `INV-5` `SPEED_1_FAST` tool-free (`AD-25`), `codegraph_*` `read_only=True`/`required_permission="read"`, `audit_ledger` & `<untrusted_tool_output>`; `INV-6` Single Canonical Layer, `L1a`+Security+`L2` PG18, `diff-cover>=80%`, Tier-1 `>=80%`, `mutmut>=75%`, `thorough` review.
**Never:** Edit `codegraph_mcp.py` (adapter/router), `SurgicalContextExplorer`, `ConnectorReflexiveWriteGateAdapter`, `build_tool_execution_callbacks` 4-tuple, or Story 5 (`POLLING_24H`).

### 1.3 Acceptance Criteria
- REQ-13: WHEN sidecar fails with `ORCIA_CODEGRAPH_INTERNAL_TOKEN` (or `CODEGRAPH_INTERNAL_TOKEN`), provider sends it, returns `ok=False`/`status="unavailable"`, zero `// file_path`.
- REQ-14: WHEN `CODEGRAPH_PROVIDER=pg_ast`, provider returns real PG18 rows scoped to `(workspace_id, datasource_id/repo_alias)` and rejects traversal.
- REQ-15: WHEN Speed 2/3 builds catalog, all 5 `codegraph_*` tools appear with `READY` `SOURCE_CODE` enum only (omitted if 0 `READY`).
- REQ-16/OKR-4: Speed 1 gets `[]`; Speed 2/3 enforces server `workspace_id`, `verify_repo_access`+`READY`, `audit_ledger`, `<untrusted_tool_output>`.

- **Ticket `verify`**: Unit and API Speed 2/3 tests confirm honest sidecar failures, `pg_ast` fallback queries, `READY`-gated `codegraph_*` catalog exposure, `audit_ledger` recording, and tool-free `SPEED_1_FAST`.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output | Error Handling |
|---|---|---|---|---|
| REQ-13 | Token & sidecar err | `ORCIA_CODEGRAPH_INTERNAL_TOKEN` (fallback `CODEGRAPH_INTERNAL_TOKEN`); `ConnectError`/500/RPC err | Matching `X-Orcia-Internal-Token`; `ok=False`, `status="unavailable"`, `content=""`, `total_lines=0`; token scrubbed | No unhandled HTTP error or synthetic `// file_path`/scores |
| REQ-14 | `pg_ast` queries | `CODEGRAPH_PROVIDER=pg_ast`; PG18 `SOURCE_CODE` + `AST_SYMBOL` + `code_graph_edges` | Real symbol/ref/call/blast/span rows scoped by `(workspace_id, datasource_id/repo_alias)` | `..`/`%2e%2e`/`\x00`/abs/`>250` L -> `ValueError`; missing -> `unavailable` |
| REQ-15 | Dynamic catalog | `READY` vs `INDEXING`/`ERROR`/`DISABLED`/`PAUSED_*`/`DOCUMENT_KB` | Speed 2/3 exposes 5 `codegraph_*` tools (`READY` `repo_alias` enum); 0 `READY` omits all 5 | DB errors fail closed (`()`) |
| REQ-16 | Governed exec | Speed 1 vs Speed 2/3 (`READY`, cross-WS/non-`READY`, traversal, unavailable) | Speed 1 `[]`; Speed 2/3 runs `verify_repo_access`+`READY`, `<untrusted_tool_output>`, `audit_ledger` | `PermissionError`->`DENIED`; `ValueError`->`ERROR`; `unavailable` skips idem |

- Enforce `codegraph_status == 'READY'` in `_assistant_tools_codegraph.py` after `verify_repo_access` so `codegraph_mcp.py` stays untouched.
- Pass plain `ready_codegraph_repo_aliases: tuple[str, ...]` to `orcia_core`; keep SQL in `orcia_connectors` (`AD-19`/`AD-20`).
- Wire `build_codegraph_tool_runner` directly in `get_governed_assistant_tool_router` (keep `build_tool_execution_callbacks` 4-tuple).
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `packages/orcia-connectors/src/orcia_connectors/codegraph/{models.py,providers.py,__init__.py}` -- honest `status`/`error`, token env/scrub, `pg_ast` factory -- `REQ-13, REQ-14`.
- [x] `packages/orcia-connectors/src/orcia_connectors/codegraph/pg_ast_provider.py` -- PG18 AST provider (`<=300 L`, tenant/repo scoped, anti-traversal, escaped `ILIKE`) -- `REQ-14, INV-1`.
- [x] `packages/orcia-core/src/orcia_core/{ports/assistant_tool_executor_port.py,agents/{_assistant_codegraph_catalog.py,_assistant_tool_catalog.py}}` -- `codegraph_read` & 5 descriptors -- `REQ-15`.
- [x] `packages/orcia-core/src/orcia_core/agents/{_assistant_tool_execution.py,governed_tool_router.py}` -- dispatch, `DENIED` mapping, `unavailable` non-cache -- `REQ-16`.
- [x] `tests/` (AD-17 Delta) -- `L1a`, Security, PG18 `L2` -- `INV-6, OKR-4`.

### 2.3 Backend API, Security & Contracts
- [x] `apps/api/src/orcia_api/dependencies/{_assistant_tools_codegraph.py,assistant_tools.py}` -- `READY` aliases & runner wiring -- `REQ-15, REQ-16`.

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification / Invariant |
|---|---|---|---|
| `L1a` | `Create` | `tests/unit/connectors/test_codegraph_providers.py`, `tests/unit/test_story_26_6b_governed_tool_router_and_catalog.py` | Hermetic `< 1.0 s` coverage for `REQ-13..16`, `mutmut >= 75%` (`INV-6`) |
| `L1b` | `N/A` | — | No OpenAPI or client contract changes |
| `L2` | `Create` | `tests/integration/api/test_codegraph_assistant_tools_postgres18.py` | Real PG18 `SharedIntegrationTopology` (`pg_ast` SQL, Speed 1/2/3, `audit_ledger`, `REQ-14..16`) |
| `L3` | `N/A` | — | No frontend UI/component changes |
| `L4` | `N/A` | — | No prompt/LLM template changes (`$0` LLM) |
| `Security` | `Extend` | `tests/security/test_epic_18_sources_and_codegraph_security.py` | Single Canonical Layer: cross-WS/non-`READY`, traversal, `SPEED_1_FAST`, `READ_SOURCE`/observer, canary scrub (`INV-4`, `INV-5`) |
| `L5` | `N/A` | — | No E2E UI journey changes |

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
| `mypy` | `PASS` | 0 | 0.74 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 7.49 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.11 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.97 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.38 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.53 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.80 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |
| `coverage-gate` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/agent_check_lib/coverage_gate.…` |
| `diff-cover` | `PASS` | 0 | 0.55 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m diff_cover.diff_cover_tool /home/ro…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `61,905,448` / `21,443,952` |
| Weighted Cost / Pro Share | `12,622,296.00` units / `16.3%` |
| Cache Hit / Duplicate `read_file` Rate | `95.4%` / `6.1%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `437637dc-988d-48a7-a22f-631ca72f0415, 8e940e9e-cb2b-42d3-afcd-63379212da45, 990652a6-6b3e-4dbb-b388-637f2100c356, d6920213-49b1-42a2-8744-f…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 143 | 45,842,143 | 96.5% | 168,333 | 6,708,846.70 | 53.1% |
| `gemini-4-hydrogen-tiered-high` | 26 | 2,286,312 | 87.7% | 59,648 | 720,505.70 | 5.7% |
| `gemini-4-hydrogen-tiered-xhigh` | 24 | 3,288,558 | 93.2% | 39,334 | 2,061,069.60 | 16.3% |
| `gemini-4-neon-high` | 56 | 10,488,435 | 93.1% | 97,605 | 3,131,874.00 | 24.8% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 31 | 10,485,811 |
| `other_tool` | 20 | 5,675,220 |
| `read_docs` | 4 | 481,743 |
| `read_src` | 82 | 13,164,363 |
| `read_test` | 24 | 5,611,696 |
| `run_test_or_check` | 35 | 11,138,288 |
| `shell_explore` | 22 | 6,354,292 |
| `write_docs` | 4 | 1,695,823 |
| `write_src` | 13 | 2,604,244 |
| `write_test` | 14 | 4,693,968 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **[arch-orcia #1] (`high` -> `patch`):** `_assistant_tools_codegraph.py` did not evaluate URI-level `READ_SOURCE` / `CONFIDENTIAL_RESTRICTED` / `OBSERVER` on `matched.uri` or strip client `target_uri`. Verified & patched via `filter_allowed_source_uris_with_evaluator` + stripping URI keys in `safe_args` + security test.
- **[arch-orcia #2, edge-case-hunter #6] (`high` -> `patch`):** `query_read_span` concatenated overlapping `ClassDef` + method `AST_SYMBOL` chunks (and `PARENT` + `CHILD` chunks), duplicating lines. Verified & patched in `_pg_ast_sql.py` (`PARENT` preference + `seen_classes` deduplication) + PG18 test.
- **[arch-orcia #3, edge-case-hunter #1, #2] (`medium` -> `patch`):** `_extract_rpc_result` missed `result.get("error")` without `isError`/`ok=False`, and `calculate_blast_radius` risked `TypeError`/`ValidationError` on `None` score or unknown `risk_level`. Verified & patched in `providers.py` + `test_codegraph_providers.py`.
- **[edge-case-hunter #3, #4] (`medium` -> `patch`):** `validate_read_span_params` only decoded twice (`%25252e%25252e` bypassed) and allowed `float` line numbers. Verified & patched in `models.py` (iterative `unquote` up to 5 hops + strict `int` check) + tests.
- **[arch-orcia #4, edge-case-hunter #5] (`medium` -> `patch`):** `resolve_repo_scope` omitted `codegraph_enabled`/`DISABLED`/`PAUSED`, empty query/symbol ran `ILIKE '%%'`, `find_references` put `CALLS` symbol names in `file_path`, and raw DB exceptions leaked in `.error`. Verified & patched in `_pg_ast_helpers.py`, `_pg_ast_sql.py`, `pg_ast_provider.py`.
- **[edge-case-hunter #7] (`low` -> `patch`):** `execute_with_timeout` `PermissionError` always emitted `ERR_CODEGRAPH_ACCESS_DENIED` regardless of tool category. Verified & patched in `_assistant_tool_execution.py`.
- **[arch-orcia #5] (`low` -> `patch` / `rejected-low`):** Re-exported `CodegraphToolRunnerCallback` via `orcia_core.agents` (`__init__.py`) to remove private import in `_assistant_tools_codegraph.py`; redundant PG18 datasource lookup in `PgAstFallbackCodegraphProvider` rejected as low-impact to keep `CodegraphBackendProvider` protocol clean.
- **[verification-gap #1..#4] (`medium` -> `patch`):** Added missing tests for `resolve_ready_codegraph_repo_aliases` (`engine=None`, DB error, `ERROR`/`DISABLED`/`PAUSED_REFERENT_RENEWAL_REQUIRED`/`codegraph_enabled=False`), PG18 missing-file `read_span`, `callees` direction in `get_call_hierarchy`, and composition-root `codegraph_read_span` `start_line=True`/`%2e%2e`/`end_line=251`.
