---
epic_id: EPIC-16
title: "Reflexive Orchestration (My Assistant, My Agents & Goal-Driven Processes) and Integration with Milestone-Driven Processes"
version: "2.1.0"
status: IN_PROGRESS
owner: "Core Platform & AI Runtime Team"
target_pi: "PI-16"
replaces_draft_spec: "specs/epic-11-reflexive-agent-harness/ (renumbered to EPIC-16 following EPIC-11..15 allocation)"
dependencies:
  - EPIC-01 (Permission Broker & Federated Catalog)
  - EPIC-03 (PostgreSQL Durable Engine, Write-Preview 3.4, Gates 3.5)
  - EPIC-10 & EPIC-12 (My Assistant 2 modes Standard/Deep, 4-Zone Shell Direction C, Zero Technical Jargon)
  - EPIC-14 (ORCIA Process Studio v2 — 5 Control-M Blocks, S3 Claim-Check, Auto-Heal 3x Gates)
  - EPIC-15 (packages/orcia-connectors & Declarative Packs packs/<domain>/)
---

# 1. Product Requirements Document (PRD) — Duality of Reflexive and Milestone-Driven Orchestration (`EPIC-16`, `CAP-160`)

## 1.1. Guiding Principle: Which Engine Orchestrates What in ORCIA?
ORCIA's architecture relies on **two complementary orchestration engines** strictly isolated behind hexagonal ports (`AD-19`, `AD-20`) and presented to users in **100% business language (zero technical terms in UI or help)**:

| ORCIA Functional Block | User Label (`en` / `fr` i18n) | Execution Engine (`packages/orcia-core`) | Rationale & Behavior |
| :--- | :--- | :--- | :--- |
| **1. My Assistant** | *(Transparent — no engine banner)* | `NonDeterministicReflexiveRuntime` *(pure asyncio + SSE, without DBOS)* | The assistant dynamically breaks down the question (`Think -> Act -> Observe`), explores files in `#L1-200` slices, and replies in true SSE streaming (`thinking_delta` + `token_delta`) across **2 unique modes**: `Standard` and `Deep`. |
| **2. My Agents** | *(Transparent)* | `NonDeterministicReflexiveRuntime` *(pure asyncio + SSE, without DBOS)* | An agent dynamically selects which surgical read tools, *Skills*, or checks to chain until it produces its deliverable. |
| **3. My Processes (Mode A)** | **Goal-driven process (adaptive)** | `NonDeterministicReflexiveRuntime` (`allow_sub_agent_delegation=True`) + `GatePipelineExecutor` | You define the expected outcome, output contract, and mobilizable agents; search chaining adapts to discovered elements, then the deliverable passes through Gates and human validation. |
| **4. My Processes (Mode B)** | **Milestone-driven process (guaranteed steps)** | `run_bounded_workflow_v2` *(DBOS Durable Engine on PostgreSQL 18)* | You define the exact order of steps, expected human validations, and rework loops across the entire case lifecycle. When a sub-step invokes an Agent (`agent_executor`), it executes its reflexive loop internally and returns its final `ClaimCheckPointer`. |

---

## 1.2. Locked Architectural & UX Decisions (Winston × Sally Adversarial Review)
1. **Zero Technical Jargon in UI and Help**: No technical term (`DBOS`, `asyncio`, `SQL`, `Redis`, `SSE`, `Claim-Check`, `deterministic`, `non-deterministic`) appears in the interface, badges, or `ⓘ` tooltips.
2. **Two Unique Cognitive Effort Modes**: Strict unification on **`Standard`** (`EffortLevel.LOW` / `DEFAULT`: short ceiling `4` turns / `8,000` tokens, compact trace) and **`Deep`** (`EffortLevel.HIGH`: ceiling `25` turns / `48,000` tokens, full surgical trace).
3. **Clean Separation of Interruption Actions**:
   - **`■ Stop`** button: immediate cancellation of execution (`0` additional tokens consumed).
   - **`Synthesize now`** action in the footer of the active trace: sets `force_final = True` so the agent stops exploring and immediately drafts its response from already-read elements.
4. **`WritePreviewCard` Pause with *Stateless Suspend/Resume* Surviving `F5`**: When an external write is requested outside DBOS, the runtime saves a lightweight `ReflexiveSessionSnapshot` (JSONB/Redis, `24h` TTL), frees the ASGI coroutine, and resumes cleanly on the next turn upon human validation of the `SignedApprovalToken`.
5. **Anti-*Confused Deputy* Security (`READ_SOURCE`) & Hexagonal Isolation**:
   - `orcia_core` never imports `orcia_connectors` (`SurgicalExplorerPort` & `BoundedWorkflowLauncherPort` in `orcia_core/ports/`).
   - Every `#Lstart-end` line inspection verifies that the URI belongs to the Space and that the caller holds `READ_SOURCE` permission (otherwise governed state `🔒 Protected excerpt`).
   - Inter-agent delegation is bounded at `max_delegation_depth = 1` on the parent process's shared token budget.

---

# 2. User Story Breakdown (`Story 16.1` to `Story 16.4`)

## Story 16.1: Hexagonal Ports & The 4 Surgical Exploration Primitives (`packages/orcia-connectors` & `/api/v1/sources/inspect-lines`)
* **As** an Assistant, Agent, or Goal-driven Process,
* **I want** to query authorized Space sources via 4 surgical read primitives (`check_resource_state`, `outline_resource_structure`, `search_workspace_snippets`, `inspect_resource_lines`) behind a pure hexagonal port `SurgicalExplorerPort`,
* **So that** I can explore repositories, documents, and registries in line slices (`#L1-200`, max `250` lines) without saturating the context window or violating `READ_SOURCE` or `lint-imports`.

## Story 16.2: `NonDeterministicReflexiveRuntime` Engine (Pure `asyncio`, True SSE Streaming & `WritePreviewCard` *Suspend/Resume* Surviving `F5`)
* **As a** Platform Architect,
* **I want** to execute the Assistant, Agents, and Goal-driven Processes on `NonDeterministicReflexiveRuntime` (without DBOS, with true SSE streaming, 2 modes `Standard`/`Deep`, separate `Stop` vs `Synthesize now` buttons, and *Suspend/Resume* on `WritePreviewCard`),
* **So that** I guarantee immediate real-time responsiveness while preserving `F5` survival, write governance, and `ClaimCheckPointer` archival.

## Story 16.3: Dual Process Mode ("Goal-driven" vs "Milestone-driven"), `ProcessExecutionDispatcher` & Declarative Packs
* **As a** Process Designer (`workflows:write`),
* **I want** to switch in the 5-Block Workshop (`My Processes`) between **Goal-driven process (adaptive)** and **Milestone-driven process (guaranteed steps)** without losing my draft configuration,
* **So that** I can tailor the steering mode to the case nature (`packs/orcia-docs/` defaulting to goal-driven; `packs/sdlc/` defaulting to milestone-driven and switchable).

## Story 16.4: `@orcia/ui` Components `<AgentExecutionTrace />` & `<SourceLineInspectorDrawer />` and End-to-End Wiring (`My Assistant`, `My Agents`, `My Processes`)
* **As an** ORCIA User,
* **I want** to follow the localized collapsible trace live (`fr`/`en`, zero technical jargon) and inspect exact `#Lstart-end` lines in one click inside `<SourceLineInspectorDrawer />` (linked to `[S1]` pills),
* **So that** I can instantly verify every source consulted from `My Assistant`, `My Agents`, and `My Processes`.
