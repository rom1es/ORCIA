---
story_key: 3-3-agent-assistant-dag-5-nœuds-type-n8n-assistantharness-5-couc # <!-- markdown-english-ignore -->
status: done
epic: epic-3
decisions:
  - AD-15
  - AD-20
  - AR-4
  - DEC-CTX-01
---

# Specification — Story 3.3: Assistant Agent (5-Node n8n-Style DAG), 5-Layer `AssistantHarness` & Conversational Workflow Composition

## 1. Objective & Scope
Implement the system workflow `orcia://system/workflows/assistant-agent` as a deterministic **5-node** directed graph (`AD-15`, `AR-4`), the immutable **5-layer `AssistantHarness`** prompt builder, generic context and indexing ports **`DEC-CTX-01`** (`ContextSourcePort`, `VectorStorePort`, `orcia.indexers`), and the conversational workflow composer (`@xyflow/react` + YAML + 1-click real execution via `orcia.step_executors`).

## 2. Architecture & Delivered Components
- **Kernel (`packages/orcia-kernel/src/orcia_kernel/context_ports.py`)**:
  - `ContextSourcePort` & `ContextSliceRecord` (`JSON_PAYLOAD | CAS_OBJECT | KB_DOCUMENT | BLACKBOARD_SNAPSHOT | CATALOG_ITEM | PERMISSION_POLICY`).
  - `VectorStorePort` & `VectorSearchHitRecord` (`halfvec(1024)` + BM25 RRF).
  - Dynamic registry `orcia.indexers` (`IndexerRegimeDescriptor`, `register_indexer_regime`, `get_registered_indexer_regime`, `list_registered_indexer_regimes`).
  - Workflow blueprint registry `orcia.assistant_templates` (`AssistantWorkflowTemplatePort`, `AssistantWorkflowBlueprint`).
- **Domain (`packages/orcia-core/src/orcia_core/orchestration/`)**:
  - `assistant_harness.py`: deterministic assembly of the 5 layers (`1_CONSTITUTIONAL_IMMUTABLE`, `2_ONTOLOGY_AND_AXIOMS_L1_L4`, `3_HUMAN_PROFILE_ADAPTATION`, `4_FEDERATED_CONTEXT_FANOUT`, `5_CONVERSATIONAL_INTENT_AND_COMPOSER`), strict constitutional refusal (`FR-4`), and multi-profile semantic adaptation (`EXECUTIVE`, `PM`, `ARCHITECT`, `SECOPS`).
  - `assistant_composer.py`: conversational generation and modification of `@xyflow/react` v12 graphs (`XyFlowNodeSpec`, `XyFlowEdgeSpec`) and `Workflow-as-Code` YAML manifests, with zero SDLC vocabulary in `orcia-core` (`AD-20`).
  - `assistant_agent.py`: execution of the 5-node DAG (`1_INTENT_ROUTER` $\rightarrow$ `2_QUERY_PLANNER_AND_ONTOLOGY_EXPANSION` $\rightarrow$ `3_PARALLEL_FAN_OUT` $\rightarrow$ `4_CRITICAL_TRIAGE_AND_AXIOM_VERIFICATION` $\rightarrow$ `5_PROFILE_ADAPTIVE_SYNTHESIZER`), SSE streaming (`< 1.5 s`, `NFR-PERF-1`), and `save_and_launch_workflow`.
- **SDLC Pack (`packages/orcia-pack-sdlc/src/orcia_pack_sdlc/formats_and_indexers.py`)**:
  - Registration of `CODE_AST_GRAPH`, `JIRA_HYBRID`, and `TRIPARTITE_GRAPH` regimes in `orcia.indexers`.
  - `SdlcDocVsCodeAuditAssistantTemplate` blueprint for Arthur's journey (`UJ-10`).
- **API & Frontend (`apps/api/src/orcia_api/routers/assistant.py`, `apps/web/src/features/cockpit/index.tsx`)**:
  - `POST /api/v1/assistant/chat`, `POST /api/v1/assistant/chat/stream` (SSE), and `POST /api/v1/assistant/workflows/save-and-launch`.
