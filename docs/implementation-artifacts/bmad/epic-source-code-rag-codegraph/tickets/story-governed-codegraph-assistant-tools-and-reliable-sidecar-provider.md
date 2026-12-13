---
id: 4
type: story
title: "Governed CodeGraph Assistant Tools and Reliable Sidecar Provider"
parent: "epic-source-code-rag-codegraph"
covers: [REQ-13, REQ-14, REQ-15, REQ-16]
okrs: [OKR-4]
invariants: [INV-1, INV-4, INV-5, INV-6]
context:
  - packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py
  - packages/orcia-connectors/src/orcia_connectors/adapters/codegraph_mcp.py
  - packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_catalog.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_execution.py
  - packages/orcia-core/src/orcia_core/agents/governed_tool_router.py
  - apps/api/src/orcia_api/dependencies/assistant_tools.py
  - apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py
after: [2, 3]
refined: true
hitl: false
risk: high
---

# Governed CodeGraph Assistant Tools and Reliable Sidecar Provider

## Description

Fixes token env var mismatch and removes fabricated fallback responses in `GitNexusMcpHttpProvider`, adds an explicit `PgAstFallbackCodegraphProvider` backed by PG18 `kb_chunks` and `code_graph_edges` when `CODEGRAPH_PROVIDER=pg_ast`, and exposes the 5 read-only `codegraph_*` tools inside `GovernedAssistantToolRouter` for `READY` repositories in `SPEED_2` and `SPEED_3`.

## Requirements

- **REQ-13 (OKR-4) — Honest GitNexus Sidecar Provider:** `GitNexusMcpHttpProvider` shall read `ORCIA_CODEGRAPH_INTERNAL_TOKEN` (fallback `CODEGRAPH_INTERNAL_TOKEN`), report `ok=False` when unreachable, and return explicit unavailability instead of fake `read_span` text.
- **REQ-14 (OKR-4) — Explicit PG18 AST CodeGraph Provider:** WHEN `CODEGRAPH_PROVIDER=pg_ast` is configured, `PgAstFallbackCodegraphProvider` shall answer read-only symbol, reference, and call-graph queries from PG18 `kb_chunks` and `code_graph_edges`.
- **REQ-15 (OKR-4) — Governed CodeGraph Tool Catalog Registration:** WHEN a user runs `SPEED_2` or `SPEED_3` in a workspace with `READY` `SOURCE_CODE` repos, `GovernedAssistantToolRouter` shall expose the 5 `codegraph_*` tools.
- **REQ-16 (OKR-4) — Confined CodeGraph Tool Governance:** WHEN any `codegraph_*` tool runs, `GovernedAssistantToolRouter` shall enforce `workspace_id`, `verify_repo_access`, `audit_ledger`, and `<untrusted_tool_output>`, while keeping `SPEED_1_FAST` tool-free.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Architecture DAG & `<= 400 L` files), `INV-4` (Zero `gitnexus_graphs` mount on `apps/api`), `INV-5` (Reliable Sidecar & `GovernedAssistantToolRouter` per `AD-25`), `INV-6` (`AD-17` Quality Gates)
- Architecture guardrails: `codegraph_*` tools are strictly read-only (`read_only=True`, `required_permission="read"`); `codegraph_read_span` enforces anti-traversal and `MAX_SPAN_LINES` (`250`); `SPEED_1_FAST` never receives tool schemas (`AD-25`).
- Must not change: `/api/v1/workspaces/{workspace_id}/codegraph/*` router authorization contract (`codegraph_mcp.py`), `SurgicalContextExplorer` local root confinement (`packs`, `docs`, `specs`), or `ConnectorReflexiveWriteGateAdapter` ban in `ASSISTANT` profile.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-13 | Given `ORCIA_CODEGRAPH_INTERNAL_TOKEN` is set and `gitnexus-mcp` returns connection error, when `provider_healthcheck` or `read_span` runs, then response is honest | Sends `X-Orcia-Internal-Token` matching env var; returns `ok=False` and `status="unavailable"` with zero synthetic `// file_path` text | `L1a` httpx MockTransport unit test |
| REQ-14 | Given `CODEGRAPH_PROVIDER=pg_ast` and PG18 contains `AST_SYMBOL` chunks plus `code_graph_edges`, when `locate_symbol`/`find_references`/`get_call_hierarchy`/`read_span` run, then real rows return | Queries bounded strictly by `workspace_id` and `datasource_id`/`repo_alias`; anti-traversal enforced on `file_path` | `L1a` + `L2` PG18 provider integration test |
| REQ-15 | Given workspace has `SOURCE_CODE` repos in `READY` vs `INDEXING`/`ERROR`/`DISABLED`/`PAUSED_*`, when Speed 2/3 builds tool catalog, then only `READY` aliases appear | All 5 `codegraph_*` tools present with `repo_alias` enum for `READY` repos; omitted when `0` repos are `READY` | `L1a` catalog builder unit tests |
| REQ-16 | Given a Speed 2/3 turn invokes `codegraph_locate_symbol` vs Speed 1 turn, when `GovernedAssistantToolRouter` executes, then governance and auditing apply | Speed 1 gets `[]` tools; Speed 2/3 enforces `verify_repo_access`, records `ASSISTANT_TOOL_INVOKED` in `audit_ledger`, and wraps output | `L1a` router + `L2` PG18 Speed 2/3 tests |

Verify: In `Approfondir` (`SPEED_2_AGENT_TOOLS`) on a workspace with a `READY` repository, the LLM receives the 5 `codegraph_*` tools scoped to that repo's alias, executes them through `GovernedAssistantToolRouter` with full `audit_ledger` provenance, and receives explicit error payloads if the sidecar is unavailable.

## References

- parent — `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/epic-source-code-rag-codegraph.md`, section Requirements
- providers — `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py`, `GitNexusMcpHttpProvider` & `build_codegraph_provider`
- connector — `packages/orcia-connectors/src/orcia_connectors/adapters/codegraph_mcp.py`, `CodegraphMcpConnector` & `TOOL_DEFINITIONS`
- tool-port — `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py`, `AssistantToolCatalogContext`
- tool-catalog — `packages/orcia-core/src/orcia_core/agents/_assistant_tool_catalog.py`, `build_authorized_tool_catalog`
- tool-router — `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py`, `GovernedAssistantToolRouter`
- api-deps — `apps/api/src/orcia_api/dependencies/assistant_tools.py`, `build_assistant_tool_catalog_context_async` & `get_governed_assistant_tool_router`

## Notes

- High-risk security check: Verify `verify_repo_access` rejects `repo_alias` values belonging to other workspaces, non-`SOURCE_CODE` datasources, or `codegraph_status != 'READY'`, and verify `codegraph_read_span` rejects `..` and absolute paths.
- Architectural note: Keep `PgAstFallbackCodegraphProvider` inside `packages/orcia-connectors/src/orcia_connectors/codegraph/` (`<= 300 L`) so `orcia_core` remains free of SQL codegraph queries or Git-specific coupling (`AD-19`, `AD-20`).
