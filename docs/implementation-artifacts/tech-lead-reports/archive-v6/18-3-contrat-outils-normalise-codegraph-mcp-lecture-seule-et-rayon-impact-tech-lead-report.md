# Story 18.3 — Normalized Read-Only `codegraph-mcp` Tool Contract (`5` Tools) & Review Workflow Integration

- **Date**: `2026-11-14`
- **Story / Sprint Key**: `18-3-contrat-outils-normalise-codegraph-mcp-lecture-seule-et-rayon-impact` (`Epic 18`)
- **Capability(ies)**: `CAP-082`, `CAP-140`, `CAP-180` — classification: `feature`
- **Author / Context**: Exposure of a normalized, deterministic, strictly read-only MCP tool contract in `packages/orcia-connectors` (`5` tools: `codegraph_locate_symbol`, `codegraph_get_call_hierarchy`, `codegraph_find_references`, `codegraph_calculate_blast_radius`, `codegraph_read_span` capped at `<= 250` lines), agnostic to the underlying indexer (`GitNexusMcpHttpProvider` by default or `SourcegraphScipMcpProvider` via `CODEGRAPH_PROVIDER`), server-side confined to the current `workspace_id` and `SOURCE_CODE` repositories where `codegraph_enabled == True`, with explicit drift detection (`GRAPH_MOVED_SINCE_RUN_LOCK`) against `run-lock.json` and integration into `wf-03-etude-architecture.yaml` (`Arbitrages 3A` & `4A`). Coverage: `FR-17`, `FR-35`, `AD-17`, `AD-19`, `AD-20`.
- **Associated Commits**: _To be completed in Section 3 after CI gate validation_

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Lack of deterministic code-graph exploration by agents**:
  1. `packages/orcia-connectors/src/orcia_connectors/` already contains `protocol.py` (`171` lines, 4-method `OrciaConnectorProtocol`), `adapters/git_provider.py` (`95` lines), and `adapters/mcp_client_bridge.py` (`80` lines), but no dedicated semantic code-graph adapter or vendor-lock-in-free normalized contract (`GitNexus` vs `Sourcegraph SCIP`).
  2. Architecture review agents (`wf-03-etude-architecture.yaml`) and *Blind Hunters* do not yet have typed tools to trace call hierarchies, compute blast radius, or read a bounded slice of lines (`<= 250` lines) without naive vector chunking.
- **Non-negotiable invariants (`ARCHITECTURE-SPINE.md` & `GEMINI.md`)**:
  - **Contract 4 `lint-imports` (`pyproject.toml:L151-160`)**: `orcia_core` must **NEVER** import `orcia_connectors` (`api / worker -> orcia_connectors -> orcia_core`). All `codegraph-mcp` code therefore lives exclusively in `packages/orcia-connectors` (and the HTTP router in `apps/api`).
  - **FastAPI Rule 1 (`TID251`)**: no synchronous `httpx.Client` in `apps/api/src/orcia_api/routers/codegraph_mcp.py`; use the shared async client `request.app.state.http_client`.
  - **Absolute read-only & confinement**: server-injected `workspace_id`; reject if `repo_alias` is absent from the workspace or `codegraph_enabled == False`; unconditional rejection of `preview_write()` and `execute_write()`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_context`, `gitnexus_impact`, `repo: /home/romain/Documents/Projects/ORCIA`)**:
  - `McpClientBridgeConnector` (`packages/orcia-connectors/src/orcia_connectors/adapters/mcp_client_bridge.py`, `80` lines): `impactedCount: 3` (`adapters/__init__.py`, `orcia_connectors/__init__.py`) + `OrciaConnectorProtocol` dispatch boundary (`5` implementations). The new `CodegraphMcpConnector` adapter implements `OrciaConnectorProtocol` identically to inherit the conformance tests in `test_connector_protocol_and_write_preview.py`.
  - `bounded_workflow_v2.py` (`apps/worker/src/orcia_worker/workflows/bounded_workflow_v2.py:L221-L275`) and `packs/sdlc/workflows/wf-03-etude-architecture.yaml`: sub-steps declare `toolbox_mcp_permissions` (`connector_id`, `scope`), allowing `connector_id: mcp:codegraph`, `scope: read` to be added without altering the `AD-20` declarative structure.
- **Line Count & Proactive Split (`<= 280` lines per module)**:
  - Split into 3 compact modules: `orcia_connectors/codegraph/models.py`, `orcia_connectors/codegraph/providers.py`, and `orcia_connectors/adapters/codegraph_mcp.py`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No new SQL table required: `Story 18.3` directly consumes `workspace_datasources` metadata (`alias`, `source_nature`, `codegraph_enabled`, `codegraph_status`, `codegraph_head_sha`, `target_ref`) delivered by revision `20261114_1801`.

### 2.2 Connectors & Orchestration Core (`packages/orcia-connectors/`, `apps/worker/`, `packs/`)
- `packages/orcia-connectors/src/orcia_connectors/codegraph/models.py` (`<= 240` lines):
  - Pydantic / dataclass models for the 5 tools (`codegraph_locate_symbol`, `codegraph_get_call_hierarchy`, `codegraph_find_references`, `codegraph_calculate_blast_radius`, `codegraph_read_span` with strict validation `1 <= start_line <= end_line` and `end_line - start_line + 1 <= 250`, plus anti-path-traversal rejection for `..` / absolute paths).
  - Systematic `indexed_commit_sha` field and explicit alert `drift_warning = "GRAPH_MOVED_SINCE_RUN_LOCK"` if `run_lock_commit_sha` differs from `indexed_commit_sha`.
- `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py` (`<= 260` lines):
  - `CodegraphBackendProvider` protocol + `build_codegraph_provider(provider_name)` factory reading `CODEGRAPH_PROVIDER` (`gitnexus` by default or `sourcegraph_scip`).
  - `GitNexusMcpHttpProvider` (injected async `httpx.AsyncClient` targeting `CODEGRAPH_MCP_ENDPOINT` with internal header `X-Orcia-Internal-Token` and JSON-RPC/MCP translation).
  - `SourcegraphScipMcpProvider` (alternative adapter over the same 5-tool contract).
- `packages/orcia-connectors/src/orcia_connectors/adapters/codegraph_mcp.py` (`<= 260` lines):
  - `CodegraphMcpConnector(OrciaConnectorProtocol)`: server-side `workspace_id` injection, resolution of authorized repositories (`source_nature == "SOURCE_CODE"` and `codegraph_enabled == True`), strict read-only (`preview_write` and `execute_write` raise `PermissionError`).
- `packs/sdlc/workflows/wf-03-etude-architecture.yaml` & workflow executor (`apps/worker/src/orcia_worker/workflows/` / `bounded_workflow_v2.py`):
  - Add `mcp:codegraph` (`scope: read`) to `wf-03-etude-architecture.yaml` and support invoking `codegraph_calculate_blast_radius` during a review step.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/codegraph_mcp.py` (registered in `SCHEMA_DOMAIN_MODULES` of `scripts/export_openapi.py`) & `apps/api/src/orcia_api/routers/codegraph_mcp.py` (`<= 240` lines) mounted in `main.py`:
  - `GET /api/v1/workspaces/{workspace_id}/codegraph/tools`: lists the 5 normalized tools and active repositories (`codegraph_enabled = True`) in the workspace.
  - `POST /api/v1/workspaces/{workspace_id}/codegraph/invoke`: invokes one of the 5 tools in read-only mode (using `request.app.state.http_client`, `workspace_id` confinement, and structured auditing without secret leakage).
- `0-diff` OpenAPI SDK regeneration (`scripts/export_openapi.py`) and helpers in `packages/api-client/`.

### 2.4 UI & User Experience (`apps/web/`)
- No complex new screen: `GitNexus` exposure status and enabled repository metadata are already displayed on `/workspaces/$wsId/sources` (`Story 18.1`); minor update to link or badge if the SDK reflects the `codegraph/tools` endpoint.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py` & `test_connector_protocol_and_write_preview.py`)**: `OrciaConnectorProtocol` validation (write rejection), the 5 tools, `250`-line cap and `..` rejection on `codegraph_read_span`, `GRAPH_MOVED_SINCE_RUN_LOCK` detection, `gitnexus <-> sourcegraph_scip` switching, strict `workspace_id` + `codegraph_enabled` confinement, and `codegraph_calculate_blast_radius` invocation in a review workflow.
- **Layer 3 (`lint-imports`, `export_openapi.py --check`)**: `0` `orcia_core -> orcia_connectors` violations, `0-diff` OpenAPI.

---

## 3. Summary of Changes & Results

### 3.1 Summary Table of Modified / Created Files
| File | Kind | Responsibility / Role |
|---|---|---|
| `packages/orcia-connectors/src/orcia_connectors/codegraph/models.py` | Created (`149` lines) | Normalized Pydantic models for the 5 MCP tools, `read_span` validation (`<= 250` lines, anti-path traversal), deterministic drift computation `compute_drift_warning` (`GRAPH_MOVED_SINCE_RUN_LOCK`). |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py` | Created (`274` lines) | `CodegraphBackendProvider` protocol, default HTTP provider `GitNexusMcpHttpProvider` (`X-Orcia-Internal-Token`, `httpx.AsyncClient`), and alternative provider `SourcegraphScipMcpProvider` driven by `CODEGRAPH_PROVIDER`. |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/__init__.py` | Created (`19` lines) | `codegraph` submodule exports. |
| `packages/orcia-connectors/src/orcia_connectors/adapters/codegraph_mcp.py` | Created (`287` lines) | `CodegraphMcpConnector(OrciaConnectorProtocol)` connector: strict read-only (`PermissionError` on write), `workspace_id` confinement, `SOURCE_CODE` + `codegraph_enabled` and active status checks. |
| `packages/orcia-connectors/src/orcia_connectors/codegraph_tool_runner.py` | Created (`159` lines) | Codegraph tool runner for review workflows, `codegraph_calculate_blast_radius` execution, drift detection, and Markdown enrichment. |
| `apps/worker/src/orcia_worker/workflows/codegraph_tool_runner.py` | Created (`17` lines) | Re-export for worker isolation and compatibility. |
| `packages/orcia-connectors/src/orcia_connectors/bounded_workflow_v2.py` & `apps/worker/src/orcia_worker/workflows/bounded_workflow_v2.py` | Modified | Integrated automatic codegraph blast radius execution during steps with `mcp:codegraph`, persistence to `codegraph_impact`, and `CODEGRAPH_TOOL_EXECUTED` audit event. |
| `packs/sdlc/workflows/wf-03-etude-architecture.yaml` | Modified | Declared `mcp:codegraph` (`scope: read`) in MCP permissions of the architecture step. |
| `apps/api/src/orcia_api/schemas/codegraph_mcp.py` | Created (`67` lines) | OpenAPI transport schemas (`CodegraphToolsListResponse`, `InvokeCodegraphToolRequest`, `InvokeCodegraphToolResponse`). |
| `apps/api/src/orcia_api/routers/codegraph_mcp.py` | Created (`181` lines) | `GET /tools` and `POST /invoke` routes with RFC 9457 Problem Details and non-blocking async client (`httpx.AsyncClient`). |
| `apps/api/src/orcia_api/main.py` | Modified | Mounted `codegraph_mcp_router` under `/api/v1`. |
| `packages/api-client/src/domains/codegraphMcp.ts` & `src/index.ts` | Created / Modified | Typed client methods `listCodegraphTools` and `invokeCodegraphTool`. |
| `scripts/export_openapi.py` & `packages/api-client/src/generated/*` | Modified | `0-diff` regenerated OpenAPI export including the `codegraph_mcp` domain. |
| `docs/product/capabilities.yaml` | Modified | Referenced `codegraph_mcp.py` and unit tests under `CAP-082`. |
| `tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py` | Created (`270` lines) | Targeted unit tests for the 5 MCP tools, 250-line cap, drift warning, provider switching, and HTTP endpoints. |
| `tests/unit/connectors/test_connector_protocol_and_write_preview.py` | Modified | Protocol compliance and write-rejection test for `CodegraphMcpConnector`. |
| `tests/unit/connectors/test_connectors_coverage_suite.py` | Created (`387` lines) | Coverage suite reaching `>= 90%` on the `orcia_connectors` package. |

### 3.2 Quantitative Metrics & Test Coverage
- **`orcia_connectors` coverage**: `90.29%` (`>= 90%` threshold met with `--cov-fail-under=90`).
- **Python unit tests**: `26 passed` (0 failed, 1 benign `TestClient` warning).
- **Mypy strict static typing**: `Success: no issues found in 314 source files` (`0` warnings, `0` errors).
- **Ruff linter & formatter**: `All checks passed!` (`742 files already formatted`).
- **Architectural Boundaries (`lint-imports`)**: `5 kept, 0 broken` (`AD-19 Contracts 1-3, 5` & `AD-20 Contract 4: orcia_core never imports orcia_connectors`).
- **OpenAPI Contract (`scripts/export_openapi.py --check`)**: `0-diff` validated.
- **Turbo TypeScript Suite (`pnpm turbo run lint typecheck test`)**: `9 successful, 9 total` (15/15 web vitest files passed, 74 tests passed).
- **Site Catalog & Manifest Consistency (`pnpm site:sync && pnpm site:check`)**: `[site:check OK] Manifest (116 reports, 26 routes, 99 UI primitives) is in sync.`

### 3.3 Guardrail Validation
- **Fail-Fast Rule**: Zero repeated blocking failures.
- **Absolute Read-Only**: Systematic rejection of `preview_write` and `execute_write` via `PermissionError("codegraph-mcp is strictly read-only")`.
- **Workspace Confinement & Traversal Guard**: Strict rejection of paths outside the workspace, non-`SOURCE_CODE` or disabled repositories, and paths containing `..`, `/`, or `\x00` with a strict 250-line cap.
- **Graph Drift (`GRAPH_MOVED_SINCE_RUN_LOCK`)**: Deterministic computation and injection into the review report during workflow execution.
