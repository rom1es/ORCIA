---
epic_id: EPIC-11
title: "Non-Deterministic Reflexive Orchestration (Assistant, Agents & Dynamic Processes) vs Deterministic Orchestration (DBOS Processes)"
version: "2.0.0"
status: READY_FOR_BUILD
owner: "Core Platform & AI Runtime Team"
target_pi: "PI-13"
dependencies:
  - EPIC-01 (Permission Broker & Federated Catalog)
  - EPIC-03 (DBOS Engine for Deterministic Processes, Write-Preview 3.4, Gates 3.5)
  - EPIC-09 (ORCIA Process Studio v2)
  - EPIC-10 (packages/orcia-connectors & Declarative Packs packs/<domain>/)
---

# 1. Product Requirements Document (PRD) — Duality of Non-Deterministic (Antigravity) and Deterministic (DBOS) Orchestration

## 1.1. Guiding Principle: Which Engine Orchestrates What in ORCIA?
It is essential not to overuse **DBOS** where intelligence must remain fluid, emergent, and exploratory. ORCIA's architecture therefore relies on **two complementary orchestration engines** depending on the object being handled:

| ORCIA Functional Block | Orchestration Mode | Execution Engine (`packages/orcia-core`) | Rationale & Behavior |
| :--- | :--- | :--- | :--- |
| **1. My Assistant** | **100% Non-Deterministic** | `ReflexiveAsyncRuntime` *(Without DBOS)* | The assistant dynamically breaks down the question on the fly (`Think -> Act -> Observe`), explores files in `#L1-200` slices, and replies via ultra-fast SSE streaming without creating SQL DBOS transactions for every thought. |
| **2. LLM Agents** | **100% Non-Deterministic** | `ReflexiveAsyncRuntime` *(Without DBOS)* | An agent is autonomous in its internal reasoning: it dynamically chooses which read tools, *Skills*, or checks (`Check ...`) to chain until it produces its deliverable. |
| **3. My Processes (Mode A: Dynamic / Agentic)** | **Non-Deterministic** | `ReflexiveProcessPlanner` *(Without DBOS)* | Goal-driven process (like ORCIA's express screen or a complex task delegated to Antigravity): the reflexive planner dynamically breaks down and adapts the list of steps and agents to mobilize in real time. |
| **4. My Processes (Mode B: Governed / State Machine)** | **Deterministic** | `DBOS Durable Engine` *(PostgreSQL)* | Formal enterprise process with a fixed step graph, designed to span multiple days/weeks with durable SQL checkpoints, human committees, SLAs, and strict return loops. *(Per ADR-02 Principle 7, when a DBOS step calls an Agent, the agent executes internally via the non-deterministic `ReflexiveAsyncRuntime`).* |

---

## 1.2. Operation of the Non-Deterministic Engine (`ReflexiveAsyncRuntime` — Antigravity Style)
For **My Assistant**, **Agents**, and **Non-Deterministic Processes**, ORCIA runs a lightweight in-memory async loop (`asyncio` + *append-only* session log + **Redis SSE** streaming) that reproduces **Antigravity**'s exact mechanism:

1. **Dynamic Breakdown & Re-planning at Every Turn (`Think`):**
   * Faced with a request (e.g., *"go for both items in a dedicated git branch"*), the non-deterministic orchestrator follows no pre-programmed rail.
   * It emits a brief thought (`Thought for 13s ›`), states a phase intent (`Checking git worktrees and running dev servers`), and dynamically decides the next micro-action.
2. **Environment Introspection & Surgical Reading (`Act & Observe`):**
   * The agent invokes the 4 surgical primitives from `packages/orcia-connectors` on its own:
     * `check_resource_state` $\rightarrow$ `Check git status and current branch ›`
     * `outline_resource_structure` $\rightarrow$ Outline of Markdown headings, YAML keys, or code AST.
     * `search_workspace_snippets` $\rightarrow$ Hybrid `pgvector` + regex search.
     * `inspect_resource_lines` $\rightarrow$ `Analyzed capabilities.yaml #L1-200` then `#L200-561`.
3. **Governance Preserved Even in Non-Deterministic Mode:**
   * Although not orchestrated by DBOS, `ReflexiveAsyncRuntime` systematically enforces the **Permission Broker** (RBAC/MCP scope checks), the **Write-Preview Gate** (mandatory human validation prior to any external write), the **turn/token ceiling** tied to the effort level (`Fast`, `Balanced`, `Deep`), and optional **Gates** execution on the final deliverable.

---

# 2. User Story Breakdown (Spec-Kit / SAFe / INVEST Format)

## Story 11.1: The 4 Surgical Exploration Primitives in `packages/orcia-connectors`
* **As** an Assistant, Agent, or Non-Deterministic Process,
* **I want** to query any connector in the Federated Catalog via 4 surgical read primitives (`check_state`, `outline_structure`, `search_snippets`, `inspect_lines`),
* **So that** I can actively explore repositories, documents, and tickets in line slices (`#L1-200`) without saturating my LLM context window.
* **Acceptance Criteria (Given / When / Then):**
  * **CA-11.1.1 (Line-Range Reading `#Lstart-end`):**
    * *Given* a resource accessible via a connector (`git`, `confluence`, `jira`, `workspace_docs`),
    * *When* the runtime invokes `inspect_resource_lines(resource_uri, start_line=1, end_line=200)`,
    * *Then* it receives only numbered lines $1$ through $200$ and a standardized badge `Analyzed {badge} {filename} #L1-200` (capped at $250$ lines max per call).
  * **CA-11.1.2 (State Introspection & Outline):**
    * *Given* a need for preliminary verification,
    * *When* the runtime invokes `check_resource_state` or `outline_resource_structure`,
    * *Then* it receives the real-time state (`Check ... ›`) or the table of contents with line numbers in under $150\text{ ms}$.

---

## Story 11.2: `ReflexiveAsyncRuntime` Engine (Without DBOS) for the Assistant and Agents
* **As a** Platform Architect,
* **I want** to execute the Assistant and Agents on a non-deterministic async runtime (`ReflexiveAsyncRuntime`) independent of DBOS,
* **So that** I guarantee maximum real-time responsiveness (zero SQL transaction latency per thought) while enforcing cognitive effort bounds and the *Write-Preview Gate*.
* **Acceptance Criteria:**
  * **CA-11.2.1 (100% Async Execution Without DBOS Overhead):**
    * *Given* a question asked in **My Assistant** or a direct call to an **Agent**,
    * *When* the `Think -> Act -> Observe` loop executes,
    * *Then* it runs in memory via `asyncio`, streams each micro-step over Redis SSE in $< 30\text{ ms}$, and writes zero rows to DBOS step system tables. Once the loop finishes, the full trace and deliverable are archived in a single operation via `ClaimCheckPointer` (SeaweedFS S3).
  * **CA-11.2.2 (Free Chaining on Reads, Write-Preview Gate on Writes):**
    * *Given* the non-deterministic loop of the assistant or an agent,
    * *When* the chosen action is a read (`read_only: true`), *Then* it chains immediately;
    * *When* the chosen action is an external write (`preview_write`), *Then* the loop pauses its `asyncio.Event` / session token awaiting human confirmation on the `WritePreviewCard`.

---

## Story 11.3: Dual Orchestration Mode in "My Processes" (Non-Deterministic Process vs Deterministic DBOS Process)
* **As a** Process Designer (`workflows:write`),
* **I want** to choose when creating or editing a Process its orchestration mode: **Non-Deterministic (Agentic Dynamic Planning)** or **Deterministic (Durable DBOS State Machine)**,
* **So that** I can use the flexible dynamic mode for exploratory/fast processes and reserve DBOS for strict enterprise processes with high compliance stakes and long waits.
* **Acceptance Criteria:**
  * **CA-11.3.1 (Non-Deterministic Process Mode — `NON_DETERMINISTIC_AGENTIC`):**
    * *Given* a process configured in `Non-Deterministic` mode (with a goal, a team of authorized agents/skills, and an output template),
    * *When* the user launches it,
    * *Then* `ReflexiveProcessPlanner` dynamically breaks the problem into steps on the fly, mobilizes the required agents and tools based on its discoveries, and submits the final deliverable to Gates and human validation without going through a fixed DBOS graph.
  * **CA-11.3.2 (Deterministic Process Mode — `DETERMINISTIC_DBOS`):**
    * *Given* a process configured in `Deterministic (DBOS)` mode,
    * *When* the user launches it,
    * *Then* DBOS strictly orchestrates the step/sub-step sequence, durable SQL checkpoints, and return loops. Inside an agentic DBOS step, the invoked agent runs its own non-deterministic loop via `ReflexiveAsyncRuntime` (ADR-02 Principle 7).

---

## Story 11.4: `<AgentExecutionTrace />` UI Component & Surgical Line Inspector (`#L1-200`)
* **As a** User of **My Assistant**, **My Agents**, or **My Processes**,
* **I want** to view Antigravity's collapsible trace in real time (`Checking ... ⌄`, `Thought for 13s ›`, `Check ... ›`, `Analyzed capabilities.yaml #L200-561`, `Working`) and open the file at the exact lines in one click,
* **So that** I can track the dynamic progress of non-deterministic orchestration and verify every inspected source.
* **Acceptance Criteria:**
  * **CA-11.4.1:** Real-time SSE display of collapsible thoughts, state checks, and analyzed files with an `[⏹️ Stop & Answer now]` button.
  * **CA-11.4.2:** Clicking `#L200-561` opens the `<SourceLineInspectorDrawer />` pane positioned and highlighted on lines $200$ to $561$.
