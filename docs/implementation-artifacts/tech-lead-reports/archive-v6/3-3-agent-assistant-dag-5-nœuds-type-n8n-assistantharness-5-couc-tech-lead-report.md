# Tech Lead Report — Story 3.3: Assistant Agent (n8n-Style 5-Node DAG), 5-Layer `AssistantHarness` & Conversational Workflow Composition

- **Story Key**: `3-3-agent-assistant-dag-5-nœuds-type-n8n-assistantharness-5-couc`
- **Resolved Action Item**: `DEC-CTX-01` (`ContextSourcePort` & `VectorStorePort` + `orcia.indexers` extension point)
- **Epic**: `Epic 3 — Durable Workflow Orchestration, Immutable Blackboard & Human/Agent Co-Design`
- **Status**: `done`
- **Date**: `2026-10-28`

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context & Business Problem
**Story 3.3** delivers the `orcia://system/workflows/assistant-agent` system workflow designed as a deterministic **5-node** directed graph (inspired by `n8n` / `Flowise`, `AD-15`, `AR-4`), along with its immutable **5-layer** prompt builder (`AssistantHarness`), semantic adaptation to the **Human Profile** (`EXECUTIVE`, `PM`, `ARCHITECT`, `SECOPS`, `FR-1`, `UX-DR12`), and the **Conversational Workflow Composer** (`FR-11`, `UX-DR15`, `UJ-10`). In accordance with **Amendment A2 (`AD-20`)** and action item **`DEC-CTX-01`**, the Assistant never reads local Markdown files and queries federated context exclusively through `ContextSourcePort` and `VectorStorePort`, with zero hardcoded SDLC vocabulary in `orcia-core`.

### 1.2 GitNexus Impact Analysis (`repo: "ORCIA"`)
- **Symbols analyzed via `gitnexus_context` & `gitnexus_impact`**:
  - `CockpitFeaturePanel` (`apps/web/src/features/cockpit/index.tsx`): called by `ModuleWorkspaceView` (`18` UI execution flows), controlled risk.
  - `buildCockpitWorkflowPreviewGraph` (`apps/web/src/features/cockpit/index.tsx`): enriched from 2 to **5 nodes** (`intent-router` $\rightarrow$ `query-planner` $\rightarrow$ `parallel-fan-out` $\rightarrow$ `critical-triage` $\rightarrow$ `profile-synthesizer`) and 4 edges.
  - `WorkflowOrchestrationSetupService` & `DurableOrchestrationEngine` (`packages/orcia-core/src/orcia_core/orchestration/`): reused by `AssistantAgentService.save_and_launch_workflow` to register and execute real steps via `orcia.step_executors`.

### 1.3 Refactoring Opportunities & Size Control (`< 400` lines)
- Split the Assistant implementation into 3 specialized modules under `packages/orcia-core/src/orcia_core/orchestration/`:
  - `assistant_harness.py` (`307` lines): deterministic assembler of the 5 prompt layers and Human Profile adaptation.
  - `assistant_composer.py` (`226` lines): `@xyflow/react` models (`XyFlowNodeSpec`, `XyFlowEdgeSpec`, `AssistantWorkflowProposal`) and blueprint resolution via `orcia.assistant_templates`.
  - `assistant_agent.py` (`374` lines): 5-node DAG execution engine, SSE streaming (`< 1.5 s`), and `save_and_launch_workflow` reusing `_run_llm_sync` from `step_executors.py`.
- No new technical debt identified; `DEC-CTX-01` is completely resolved.

---

## 2. Implementation Plan

### 2.1 Database & Alembic Migrations
- No new tables required: `save_and_launch_workflow` persists definitions, runs, step executions, and immutable snapshots through the existing `WorkflowOrchestrationSetupService` and `DurableOrchestrationEngine` infrastructure (`0001..0014`).

### 2.2 Hexagonal Core (`orcia_kernel`, `orcia_core`, `orcia_pack_sdlc`)
- **`packages/orcia-kernel/src/orcia_kernel/context_ports.py`**:
  - `ContextSourcePort` & `ContextSliceRecord`, `VectorStorePort` & `VectorSearchHitRecord`.
  - Dynamic `orcia.indexers` registry (`IndexerRegimeDescriptor`, `register_indexer_regime`, `get_registered_indexer_regime`, `list_registered_indexer_regimes`).
  - `orcia.assistant_templates` registry (`AssistantWorkflowTemplatePort`, `AssistantWorkflowBlueprint`).
- **`packages/orcia-core/src/orcia_core/rag/context_adapters.py`**:
  - `HybridRagVectorStoreAdapter` and `CatalogAndBlackboardContextSourceAdapter`.
- **`packages/orcia-core/src/orcia_core/orchestration/{assistant_harness,assistant_composer,assistant_agent}.py`**:
  - 5-node DAG, 5-layer `AssistantHarness` (with constitutional `HUMAN_ANCHOR_WRITE_REFUSAL` on `human_authored_required: true`), and real `save_and_launch_workflow` execution.
- **`packages/orcia-pack-sdlc/src/orcia_pack_sdlc/formats_and_indexers.py`**:
  - Registration of `CODE_AST_GRAPH`, `JIRA_HYBRID`, `TRIPARTITE_GRAPH` in `orcia.indexers` and `SdlcDocVsCodeAuditAssistantTemplate` template (`UJ-10`).

### 2.3 FastAPI Backend & OpenAPI 3.1 SDK
- **`apps/api/src/orcia_api/schemas/assistant.py`** & **`apps/api/src/orcia_api/routers/assistant.py`**:
  - `POST /api/v1/assistant/chat`, `POST /api/v1/assistant/chat/stream` (`text/event-stream`), and `POST /api/v1/assistant/workflows/save-and-launch` (rejecting `READ_ONLY_OBSERVER` with `403 ERR_OBSERVER_MODE_READ_ONLY`).
- Zero-drift (`0-diff`) regeneration of the `@orcia/api-client` SDK via `scripts/export_openapi.py`.

### 2.4 Vite + TanStack Router SPA Interface (`Direction C`)
- **`apps/web/src/features/cockpit/index.tsx`**: full 5-node `@xyflow/react` graph of the `assistant-agent` workflow.

---

## 3. Summary of Changes & Results

### 3.1 Created or Modified Files
| File | Action | Role |
| --- | --- | --- |
| `packages/orcia-kernel/src/orcia_kernel/context_ports.py` | Created | `ContextSourcePort`, `VectorStorePort`, `orcia.indexers`, and `orcia.assistant_templates` registries (`DEC-CTX-01`) |
| `packages/orcia-core/src/orcia_core/rag/context_adapters.py` | Created | Concrete `HybridRagVectorStoreAdapter` and `CatalogAndBlackboardContextSourceAdapter` adapters |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_harness.py` | Created | Immutable 5-layer builder and Human Profile adaptation (`AD-15`, `FR-1`, `FR-4`) |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_composer.py` | Created | `@xyflow/react` + YAML composer with zero SDLC vocabulary (`FR-11`, `UX-DR15`, `AD-20`) |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_agent.py` | Created | 5-node DAG execution service, SSE streaming (`< 1.5 s`), and `save_and_launch_workflow` |
| `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/formats_and_indexers.py` | Modified | Registration of SDLC indexers and `SdlcDocVsCodeAuditAssistantTemplate` (`UJ-10`) |
| `apps/api/src/orcia_api/schemas/assistant.py` | Created | Pydantic v2 HTTP transport schemas for the Assistant |
| `apps/api/src/orcia_api/routers/assistant.py` | Created | REST and SSE `/api/v1/assistant/*` endpoints |
| `apps/web/src/features/cockpit/index.tsx` | Modified | 5-node `@xyflow/react` graph for the `assistant-agent` workflow |
| `tests/unit/test_story_3_3_assistant_agent_5_nodes_and_context_ports.py` | Created | Complete unit, API/SSE conformance, and `core-without-sdlc` test suite |

### 3.2 Metrics & 5-Layer Test Validation (`AD-17`)
- **Overall unit coverage**: **`92.07%`** (`>= 90%` required; `assistant_harness.py: 100%`, `context_adapters.py: 100%`, `formats_and_indexers.py: 100%`, `assistant_agent.py: 96%`, `assistant_composer.py: 95%`).
- **Modular boundaries (`AD-19` & `AD-20`)**: `.venv/bin/lint-imports` $\rightarrow$ **`4 kept, 0 broken`**; `0` SDLC terms in `assistant_harness.py`, `assistant_agent.py`, and `assistant_composer.py`.
- **Python & TypeScript static quality**: `ruff check`, `ruff format --check`, `mypy --strict` (`137` files, `0` errors), and `pnpm turbo run lint typecheck test` (`9/9` tasks green).
- **First SSE token latency (`NFR-PERF-1`)**: `< 5 ms` measured in tests (`<< 1500 ms` required).
