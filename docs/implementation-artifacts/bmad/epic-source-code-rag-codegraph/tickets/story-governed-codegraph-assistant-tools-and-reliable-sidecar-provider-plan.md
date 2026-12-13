---
title: 'Governed CodeGraph Assistant Tools and Reliable Sidecar Provider'
type: feature
ticket: '4'
created: '2026-12-13'
status: done
plan_conv_id: 'fe217f2f-9d03-408c-812a-99574b0ff331'
baseline_revision: '5a2fa26a9bb3fd5b1ad14c56aeecfd00111cb7ad' # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 0
context:
  - packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py
  - packages/orcia-connectors/src/orcia_connectors/adapters/codegraph_mcp.py
  - packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_catalog.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_execution.py
  - packages/orcia-core/src/orcia_core/agents/governed_tool_router.py
  - apps/api/src/orcia_api/dependencies/assistant_tools.py
  - apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py
  - .agent_check/tmp/scout_pack-story-governed-codegraph-assistant-tools-and-reliable-sidecar-provider.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-13, REQ-14, REQ-15, REQ-16` | `INV-1, INV-4, INV-5, INV-6` | `OKR-4`
**Problem:** `GitNexusMcpHttpProvider` reads the wrong token env var and fabricates `ok=True`/`// file_path` on failure; no `pg_ast` provider exists; the 5 `codegraph_*` tools are unwired from `GovernedAssistantToolRouter`.
**Approach:** Make `GitNexusMcpHttpProvider` honest/token-aligned, add `PgAstFallbackCodegraphProvider` (`<= 300 L`) on PG18 `kb_chunks`/`code_graph_edges`, and wire governed read-only `codegraph_*` tools in `SPEED_2`/`SPEED_3` for `READY` repos.

## Boundaries & Constraints

**Always:** `INV-1` DAG (`lint-imports`=0, zero SQL/Git in `orcia_core`, zero new deps, prod `<= 400 L`, `pg_ast_provider.py <= 300 L`); `INV-4` zero `gitnexus_graphs` mount on `apps/api`, server `workspace_id`, `verify_repo_access`, `READY` check, anti-traversal & `<= 250` L span; `INV-5` `SPEED_1_FAST` tool-free (`AD-25`), `codegraph_*` `read_only=True`/`required_permission="read"`, `audit_ledger` & `<untrusted_tool_output>`; `INV-6` Single Canonical Layer, `L1a`+Security+`L2` PG18, `diff-cover>=80%`, Tier-1 `>=80%`, `mutmut>=75%`, `thorough` review.
**Never:** Edit `codegraph_mcp.py` (adapter/router), `SurgicalContextExplorer`, `ConnectorReflexiveWriteGateAdapter`, `build_tool_execution_callbacks` 4-tuple, or Story 5 (`POLLING_24H`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output | Error Handling |
|---|---|---|---|---|
| REQ-13 | Token & sidecar err | `ORCIA_CODEGRAPH_INTERNAL_TOKEN` (fallback `CODEGRAPH_INTERNAL_TOKEN`); `ConnectError`/500/RPC err | Matching `X-Orcia-Internal-Token`; `ok=False`, `status="unavailable"`, `content=""`, `total_lines=0`; token scrubbed | No unhandled HTTP error or synthetic `// file_path`/scores |
| REQ-14 | `pg_ast` queries | `CODEGRAPH_PROVIDER=pg_ast`; PG18 `SOURCE_CODE` + `AST_SYMBOL` + `code_graph_edges` | Real symbol/ref/call/blast/span rows scoped by `(workspace_id, datasource_id/repo_alias)` | `..`/`%2e%2e`/`\x00`/abs/`>250` L -> `ValueError`; missing -> `unavailable` |
| REQ-15 | Dynamic catalog | `READY` vs `INDEXING`/`ERROR`/`DISABLED`/`PAUSED_*`/`DOCUMENT_KB` | Speed 2/3 exposes 5 `codegraph_*` tools (`READY` `repo_alias` enum); 0 `READY` omits all 5 | DB errors fail closed (`()`) |
| REQ-16 | Governed exec | Speed 1 vs Speed 2/3 (`READY`, cross-WS/non-`READY`, traversal, unavailable) | Speed 1 `[]`; Speed 2/3 runs `verify_repo_access`+`READY`, `<untrusted_tool_output>`, `audit_ledger` | `PermissionError`->`DENIED`; `ValueError`->`ERROR`; `unavailable` skips idem |

</frozen-after-approval>

## Code Map
Scout pack: `.agent_check/tmp/scout_pack-story-governed-codegraph-assistant-tools-and-reliable-sidecar-provider.md`.
- `packages/orcia-connectors/src/orcia_connectors/codegraph/{models.py,providers.py,pg_ast_provider.py,__init__.py}` -- optional `status`/`error` on 5 models; token env/scrub & honest failures; new `PgAstFallbackCodegraphProvider` (`<=300 L`, PG18 `kb_chunks`/`code_graph_edges`) + `pg_ast` factory.
- `packages/orcia-core/src/orcia_core/{ports/assistant_tool_executor_port.py,agents/{_assistant_codegraph_catalog.py,_assistant_tool_catalog.py}}` -- `"codegraph_read"`, `ready_codegraph_repo_aliases`, new `~115 L` 5-tool descriptor helper.
- `packages/orcia-core/src/orcia_core/agents/{_assistant_tool_execution.py,governed_tool_router.py}` *(Tier-1)* -- `codegraph_tool_runner_fn`, `PermissionError`->`DENIED`, skip idem on `unavailable`.
- `apps/api/src/orcia_api/dependencies/{_assistant_tools_codegraph.py,assistant_tools.py}` -- new `~110 L` helper for `READY` aliases & `verify_repo_access`+`READY` runner; wired in `assistant_tools.py`.

## Tasks & Acceptance
**Execution:**
- [x] `packages/orcia-connectors/src/orcia_connectors/codegraph/{models.py,providers.py,__init__.py}` -- honest `status`/`error`, token env/scrub, `pg_ast` factory -- `REQ-13, REQ-14`.
- [x] `packages/orcia-connectors/src/orcia_connectors/codegraph/pg_ast_provider.py` -- PG18 AST provider (`<=300 L`, tenant/repo scoped, anti-traversal, escaped `ILIKE`) -- `REQ-14, INV-1`.
- [x] `packages/orcia-core/src/orcia_core/{ports/assistant_tool_executor_port.py,agents/{_assistant_codegraph_catalog.py,_assistant_tool_catalog.py}}` -- `codegraph_read` & 5 descriptors -- `REQ-15`.
- [x] `packages/orcia-core/src/orcia_core/agents/{_assistant_tool_execution.py,governed_tool_router.py}` -- dispatch, `DENIED` mapping, `unavailable` non-cache -- `REQ-16`.
- [x] `apps/api/src/orcia_api/dependencies/{_assistant_tools_codegraph.py,assistant_tools.py}` -- `READY` aliases & runner wiring -- `REQ-15, REQ-16`.
- [x] `tests/` (AD-17 Delta) -- `L1a`, Security, PG18 `L2` -- `INV-6, OKR-4`.

**Acceptance Criteria:**
- REQ-13: WHEN sidecar fails with `ORCIA_CODEGRAPH_INTERNAL_TOKEN` (or `CODEGRAPH_INTERNAL_TOKEN`), provider sends it, returns `ok=False`/`status="unavailable"`, zero `// file_path`.
- REQ-14: WHEN `CODEGRAPH_PROVIDER=pg_ast`, provider returns real PG18 rows scoped to `(workspace_id, datasource_id/repo_alias)` and rejects traversal.
- REQ-15: WHEN Speed 2/3 builds catalog, all 5 `codegraph_*` tools appear with `READY` `SOURCE_CODE` enum only (omitted if 0 `READY`).
- REQ-16/OKR-4: Speed 1 gets `[]`; Speed 2/3 enforces server `workspace_id`, `verify_repo_access`+`READY`, `audit_ledger`, `<untrusted_tool_output>`.

## Implementation Notes
- Split PG18 AST SQL/scope helpers into `_pg_ast_helpers.py` (`104 L`) and `_pg_ast_sql.py` (`359 L`) so `pg_ast_provider.py` stays `181 L <= 300 L` and every production file remains `<= 400 L`.
- Enforced URI-level `READ_SOURCE`, `CONFIDENTIAL_RESTRICTED`, and `OBSERVER` checks inside `_assistant_tools_codegraph.py` via `filter_allowed_source_uris_with_evaluator`, plus `codegraph_enabled`/`READY` enforcement and `codegraph_read_span` anti-traversal/bounds validation.
- All `thorough` review lenses (`arch-orcia`, `edge-case-hunter`, `verification-gap`) triaged and patched; `mutmut` batch passed at `82.97%` (`orcia-core` `80.29%`, `orcia-connectors` `86.48%`, `0` suspicious).

## Plan Change Log

## Review Triage Log
- **[arch-orcia #1] (`high` -> `patch`):** `_assistant_tools_codegraph.py` did not evaluate URI-level `READ_SOURCE` / `CONFIDENTIAL_RESTRICTED` / `OBSERVER` on `matched.uri` or strip client `target_uri`. Verified & patched via `filter_allowed_source_uris_with_evaluator` + stripping URI keys in `safe_args` + security test.
- **[arch-orcia #2, edge-case-hunter #6] (`high` -> `patch`):** `query_read_span` concatenated overlapping `ClassDef` + method `AST_SYMBOL` chunks (and `PARENT` + `CHILD` chunks), duplicating lines. Verified & patched in `_pg_ast_sql.py` (`PARENT` preference + `seen_classes` deduplication) + PG18 test.
- **[arch-orcia #3, edge-case-hunter #1, #2] (`medium` -> `patch`):** `_extract_rpc_result` missed `result.get("error")` without `isError`/`ok=False`, and `calculate_blast_radius` risked `TypeError`/`ValidationError` on `None` score or unknown `risk_level`. Verified & patched in `providers.py` + `test_codegraph_providers.py`.
- **[edge-case-hunter #3, #4] (`medium` -> `patch`):** `validate_read_span_params` only decoded twice (`%25252e%25252e` bypassed) and allowed `float` line numbers. Verified & patched in `models.py` (iterative `unquote` up to 5 hops + strict `int` check) + tests.
- **[arch-orcia #4, edge-case-hunter #5] (`medium` -> `patch`):** `resolve_repo_scope` omitted `codegraph_enabled`/`DISABLED`/`PAUSED`, empty query/symbol ran `ILIKE '%%'`, `find_references` put `CALLS` symbol names in `file_path`, and raw DB exceptions leaked in `.error`. Verified & patched in `_pg_ast_helpers.py`, `_pg_ast_sql.py`, `pg_ast_provider.py`.
- **[edge-case-hunter #7] (`low` -> `patch`):** `execute_with_timeout` `PermissionError` always emitted `ERR_CODEGRAPH_ACCESS_DENIED` regardless of tool category. Verified & patched in `_assistant_tool_execution.py`.
- **[arch-orcia #5] (`low` -> `patch` / `rejected-low`):** Re-exported `CodegraphToolRunnerCallback` via `orcia_core.agents` (`__init__.py`) to remove private import in `_assistant_tools_codegraph.py`; redundant PG18 datasource lookup in `PgAstFallbackCodegraphProvider` rejected as low-impact to keep `CodegraphBackendProvider` protocol clean.
- **[verification-gap #1..#4] (`medium` -> `patch`):** Added missing tests for `resolve_ready_codegraph_repo_aliases` (`engine=None`, DB error, `ERROR`/`DISABLED`/`PAUSED_REFERENT_RENEWAL_REQUIRED`/`codegraph_enabled=False`), PG18 missing-file `read_span`, `callees` direction in `get_call_hierarchy`, and composition-root `codegraph_read_span` `start_line=True`/`%2e%2e`/`end_line=251`.

## Design Notes
- Enforce `codegraph_status == 'READY'` in `_assistant_tools_codegraph.py` after `verify_repo_access` so `codegraph_mcp.py` stays untouched.
- Pass plain `ready_codegraph_repo_aliases: tuple[str, ...]` to `orcia_core`; keep SQL in `orcia_connectors` (`AD-19`/`AD-20`).
- Wire `build_codegraph_tool_runner` directly in `get_governed_assistant_tool_router` (keep `build_tool_execution_callbacks` 4-tuple).

## Verification
### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
|---|---|---|---|
| `L1a` | `Create` | `tests/unit/connectors/test_codegraph_providers.py`, `tests/unit/test_story_26_6b_governed_tool_router_and_catalog.py` | Hermetic `< 1.0 s` coverage for `REQ-13..16`, `mutmut >= 75%` (`INV-6`) |
| `L1b` | `N/A` | — | No OpenAPI or client contract changes |
| `L2` | `Create` | `tests/integration/api/test_codegraph_assistant_tools_postgres18.py` | Real PG18 `SharedIntegrationTopology` (`pg_ast` SQL, Speed 1/2/3, `audit_ledger`, `REQ-14..16`) |
| `L3` | `N/A` | — | No frontend UI/component changes |
| `L4` | `N/A` | — | No prompt/LLM template changes (`$0` LLM) |
| `Security` | `Extend` | `tests/security/test_epic_18_sources_and_codegraph_security.py` | Single Canonical Layer: cross-WS/non-`READY`, traversal, `SPEED_1_FAST`, `READ_SOURCE`/observer, canary scrub (`INV-4`, `INV-5`) |
| `L5` | `N/A` | — | No E2E UI journey changes |

**Commands:**
- `.venv/bin/pytest tests/unit/connectors/test_codegraph_providers.py tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py tests/unit/connectors/test_connectors_coverage_suite.py tests/unit/test_story_26_6b_governed_tool_router_and_catalog.py tests/security/test_epic_18_sources_and_codegraph_security.py --no-cov -q`
- `.venv/bin/pytest tests/integration/api/test_codegraph_assistant_tools_postgres18.py --no-cov -q`
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id story-governed-codegraph-assistant-tools-and-reliable-sidecar-provider`
- `.venv/bin/python scripts/run_mutmut_gate.py --batch <manifest.json> --story-id story-governed-codegraph-assistant-tools-and-reliable-sidecar-provider`
