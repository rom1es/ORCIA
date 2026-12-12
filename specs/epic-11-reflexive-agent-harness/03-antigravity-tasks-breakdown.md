---
document_type: ANTIGRAVITY_IMPLEMENTATION_TASKS
epic_id: EPIC-11
version: "2.0.0"
execution_engine: "Antigravity / bmad-build"
---

# Task Execution Plan for Antigravity — Epic 11 v2 (`TASK-11-01` to `TASK-11-06`)

This plan implements the **non-deterministic (without DBOS)** reflexive engine for **My Assistant**, **Agents**, and **Non-Deterministic Processes**, while connecting it cleanly to **Deterministic Processes (DBOS)**.

---

## TASK-11-01: Implement the 4 Surgical Exploration Primitives in `packages/orcia-connectors`
* **Target:** `packages/orcia-connectors/src/orcia_connectors/surgical.py`
* **Actions:**
  1. Create `SurgicalContextExplorer` implementing the 4 read-only primitives (`check_resource_state`, `outline_resource_structure`, `search_workspace_snippets`, `inspect_resource_lines` capped at $250$ lines max with `#L1-200` numbering and badge `M↓`, `Y`, `TS`, `PY`, `DOC`).
  2. Systematically verify the `ScopedExecutionToken` with the *Permission Broker*.
* **Mandatory tests:** `tests/unit/connectors/test_surgical_context_explorer.py`.

---

## TASK-11-02: `NonDeterministicReflexiveRuntime` Engine (pure `asyncio`, without DBOS) in `packages/orcia-core`
* **Target:** `packages/orcia-core/src/orcia_core/agents/reflexive_schemas.py`, `packages/orcia-core/src/orcia_core/agents/reflexive_runtime.py`
* **Actions:**
  1. Create `ProcessOrchestrationType` (`NON_DETERMINISTIC` vs `DETERMINISTIC_DBOS`), `ReflexiveRuntimeConfig`, `AgentTraceEvent`, and `ReflexiveTurnDecision`.
  2. Implement `NonDeterministicReflexiveRuntime.execute_reflexive_loop()` in **pure `asyncio` (zero `@DBOS.workflow` or `@DBOS.step` decorators)** to orchestrate non-deterministically:
     * **My Assistant** (`allow_sub_agent_delegation=False`).
     * **LLM Agents** (`allow_sub_agent_delegation=False`).
     * **Non-Deterministic Processes** (`allow_sub_agent_delegation=True`, allowing the planner to dynamically delegate sub-objectives to Pack agents).
  3. Integrate `WritePreviewCard` interception via async Redis signaling and single final archival in SeaweedFS (`ClaimCheckPointer`).
* **Mandatory tests:**
  * `tests/unit/core/test_non_deterministic_reflexive_runtime.py`: Verifies that the `Think -> Check -> Analyzed #L1-200 -> Final Answer` loop runs without touching DBOS system tables and enforces the *Write-Preview Gate*.

---

## TASK-11-03: `ProcessExecutionDispatcher` Router (Non-Deterministic Process vs Deterministic DBOS Process)
* **Target:** `packages/orcia-core/src/orcia_core/workflows/dispatcher.py`, `packages/orcia-core/src/orcia_core/workflows/schemas_v2.py`
* **Actions:**
  1. Add field `orchestration_type: ProcessOrchestrationType = ProcessOrchestrationType.NON_DETERMINISTIC` (or `DETERMINISTIC_DBOS`) to `WorkflowDefinitionV2`.
  2. Implement `ProcessExecutionDispatcher`:
     * If `NON_DETERMINISTIC`: launches `NonDeterministicReflexiveRuntime` then runs `GatePipelineExecutor` on the produced deliverable.
     * If `DETERMINISTIC_DBOS`: launches the durable DBOS workflow (`run_bounded_workflow_v2`). When a DBOS step is of type `AGENT_EXECUTOR`, the DBOS step invokes `NonDeterministicReflexiveRuntime` internally and persists only the step's final `ClaimCheckPointer` in PostgreSQL.
* **Mandatory tests:**
  * `tests/unit/core/test_process_orchestration_dispatcher.py`: Verifies execution of a process in `NON_DETERMINISTIC` mode (without DBOS) and a process in `DETERMINISTIC_DBOS` mode (with DBOS).

---

## TASK-11-04: Redis SSE Streaming of Trace Events & Line Inspection Route (`apps/api`)
* **Target:** `apps/api/src/orcia_api/routers/executions_trace.py`, `apps/api/src/orcia_api/routers/sources.py`
* **Actions:**
  1. Create SSE endpoint `GET /api/v1/executions/{execution_id}/trace-stream` streaming `AgentTraceEvent` live (`Thought`, `Check`, `Analyzed #L1-200`, `Delegated to @Agent`, `Working`).
  2. Create `POST /api/v1/executions/{execution_id}/early-stop` and `GET /api/v1/sources/inspect-lines?uri=...&start=...&end=...`.
  3. Regenerate TypeScript client `packages/api-client`.
* **Mandatory tests:** `tests/integration/api/test_trace_sse_and_line_inspector.py`.

---

## TASK-11-05: `<AgentExecutionTrace />` UI Component & `<SourceLineInspectorDrawer />` Drawer (`packages/ui` & `apps/web`)
* **Target:** `packages/ui/src/components/agent-execution-trace.tsx`, `apps/web/src/features/sources/SourceLineInspectorDrawer.tsx`
* **Actions:**
  1. Create `<AgentExecutionTrace />` reproducing Antigravity's visual style (`Checking ... ⌄`, collapsible `Thought for Xs ›`, `Check ... ›`, clickable `Analyzed <Badge> <file> #L1-200`, `Delegated to @Agent ⌄`, `◌ Working...`).
  2. Create `<SourceLineInspectorDrawer />` opening and highlighting the exact clicked `#Lstart-end` lines.

---

## TASK-11-06: Orchestration Mode Selector in "My Processes" & Integration in "My Assistant" / "My Agents"
* **Target:** `apps/web/src/features/processes/`, `apps/web/src/features/assistant/`, `apps/web/src/features/agents/`, `packs/`
* **Actions:**
  1. In process creation/editing (`My Processes`), add the top-of-form selector: **`⚡ Non-Deterministic Process (Dynamic / Agentic — Without DBOS)`** vs **`🛡️ Deterministic Process (Durable State Machine — DBOS)`**.
  2. Integrate `<AgentExecutionTrace />` and `<SourceLineInspectorDrawer />` in **My Assistant**, the **Agent Test Bench**, and execution tracking for **Processes** (both non-deterministic and deterministic).
  3. Configure the documentation generation process in `packs/orcia-docs/` in `NON_DETERMINISTIC` mode and SAFe lifecycle processes in `packs/sdlc/` with explicit mode selection.
