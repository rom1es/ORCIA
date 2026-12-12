---
epic_id: EPIC-09
title: "ORCIA Process Studio v2 — VSM Mapping, Deterministic Agentic Studio & Multi-Level Gates"
version: "2.0.0"
status: READY_FOR_BUILD
owner: "Product & Architecture Team"
target_pi: "PI-13"
dependencies:
  - EPIC-01 (IAM, Permission Broker & Federated Catalog)
  - EPIC-02 (Tripartite Ontology L1-L4)
  - EPIC-03 (DBOS Engine, 3.2f Executors, 3.4 Anchor Cards, 3.5 What-If Sandbox)
  - EPIC-08 (Settings Hub & <PermissionGuard />)
---

# 1. Vision & Structuring Trade-offs (Post-Adversarial Analysis)

To evolve ORCIA's **"My Processes"** screen without creating a rigid "BPM monolith" or violating architectural invariants (ADR-01 to ADR-10), **ORCIA Process Studio v2** relies on **6 fundamental trade-offs**:

1. **Separation between Value Stream Mapping (Macro-VSM) and Bounded Executable Workflows:**
   * The end-to-end view (such as the 11 steps and 4 phases of the *"From idea to production"* POC) is modeled as a governance and methodological alignment **Value Stream (`ValueStreamMap`)** (including purely human steps and physical rituals such as PIP).
   * Each tooled step in this chain points to a **Unit Bounded DBOS Workflow (`WorkflowDefinitionV2`)** (e.g., *Qualification & PRD Workflow*, *Architecture Study Workflow*, *US Breakdown Workflow*). Six months of SAFe lifecycle are never locked inside a single open SQL transaction.
2. **Zero "Orchestrator Agent" Reading Chat (Strict ADR-01 & ADR-02 Compliance):**
   * An LLM never drives the transition from one sub-step to another by parsing a text string (`STATUS : QUALIFIED`).
   * Multi-step sequences (e.g., *Qualification $\rightarrow$ PRD $\rightarrow$ Ticket Creation*) are orchestrated by a **Deterministic Sequence of DBOS Sub-Steps (`DeterministicSubStep`)** whose human validation locks are managed by the PostgreSQL state machine.
3. **UX Progressive Disclosure (No EXEMPLE / Control-M / POC Collision):**
   * **Macro Level (VSM Governance & Consultation):** Adopts the HTML POC ergonomics (`Today | With agents | Compare` toggle, diamond passage points, orange dashed return loops, 6-tab detail sheet, Presentation mode).
   * **Micro Level (Technical Design & Execution of a Workflow):** Adopts the streamlined **5-block BMC Control-M** layout (`Triggers`, `Steps & Agent Pipeline`, `Toolbox MCP`, `Gates Pipeline`, `Skills & Contract`) assisted by the **AI Copilot on the left** and the `Design Mode | Test Mode (What-If) | YAML` switch. The redundant `LAYERS` popup from EXEMPLE is removed.
4. **Strict Isolation `orcia-core` vs `orcia-pack-*`:**
   * `packages/orcia-core` is 100% domain-agnostic: no mention of `Jira`, `Git`, `PRD`, `WSJF`, `SAFe`, `Rovo`, or `Copilot` exists in its Pydantic schemas. All business typing goes through generic Federated Catalog URIs (`catalog://{connector}/{entity_type}`) and Pack references (`pack://{pack_id}/...`).
   * The complete seed of the *"Portal Core — From idea to production"* POC is housed exclusively in `packages/orcia-pack-sdlc`.
5. **Execution Mode Clarification (`NATIVE_ORCIA` vs `EXTERNAL_DELEGATED_GATE`):**
   * **`NATIVE_ORCIA`:** The agent executes on the ORCIA runtime (`apps/worker` + LiteLLM + MCP + Sandbox). ORCIA controls every sub-step, every token, and every tool call.
   * **`EXTERNAL_DELEGATED_GATE`:** The human works in a closed external tool (e.g., GitHub Copilot in the IDE or Rovo in Atlassian). ORCIA does not fabricate fake orchestration of the external chat: it provides the **Input Context Bundle** and acts as a **Control Airlock (`Gatekeeper`)** on the submitted deliverable (Git PR, Confluence page, Jira ticket) by executing its deterministic and adversarial Gates before the Human Passage Point.
6. **Claim-Check Pattern (SeaweedFS S3) & Cyclic DBOS Idempotency:**
   * No massive content (Markdown deliverable, code, Diff) transits through DBOS/PostgreSQL state tables (strict ceiling $< 64\text{ KB}$). Every artifact is stored in **SeaweedFS (S3)** and referenced by an immutable `ClaimCheckPointer(s3_uri, sha256, byte_size)`.
   * Every DBOS step idempotency key includes the iteration counter `(run_id, step_id, iteration_index)` to enable **return loops (`REJECT_AND_LOOP`)** in `corrections` mode without colliding with the previous iteration's cache.

---

# 2. User Story Breakdown (INVEST / SAFe Format)

## Story 9.1: Agnostic `orcia-core` Model (VSM + Bounded Workflows + Claim-Check) & `orcia-pack-sdlc` Seed
* **As a** Platform Architect,
* **I want** to separate in `orcia-core` the Value Stream schema (`ValueStreamMapSpec`) and the Executable Workflow schema (`WorkflowDefinitionV2`) using S3 `ClaimCheckPointer` references and generic `catalog://` URIs, while providing the *"Portal Core"* seed in `orcia-pack-sdlc`,
* **So that** I guarantee a $5/5$ Core/Pack decoupling score and prevent PostgreSQL bloat.
* **Acceptance Criteria:**
  * **CA-9.1.1 (Zero SDLC Leakage in Core):** No SDLC business keyword (`jira`, `git`, `prd`, `wsjf`, `rovo`, `copilot`) appears in `packages/orcia-core`. An automated architecture test (`test_core_domain_isolation.py`) verifies this on every build.
  * **CA-9.1.2 (Immutability & Draft Fork):** Any modification to a `PUBLISHED` workflow creates a `vX.Y.Z-draft` branch without impacting active DBOS runs.
  * **CA-9.1.3 (Mandatory Claim-Check):** Any step deliverable or diff larger than $4\text{ KB}$ is automatically persisted in SeaweedFS with its SHA-256 digest computed before recording the DBOS checkpoint.

## Story 9.2: Value Stream Mapping View (Macro-VSM) & 3-State Comparison
* **As a** Product Owner, Architect, or Auditor (`workflows:read`),
* **I want** to navigate the horizontal value stream map (4 phases, 11 steps, 5 diamond passage points, and orange dashed return loops) with the `Today | With agents | Compare` toggle and `Present` mode,
* **So that** I can steer business transformation, inspect the 6 tabs of each step, and launch or jump to the executable workflow attached to a step.
* **Acceptance Criteria:**
  * **CA-9.2.1 (3-State Read Switch):** Smooth toggle between the current manual state, the agentic target, and the side-by-side comparison proving that *"the step changes producer, never decision-maker"*.
  * **CA-9.2.2 (Collision-Free SVG Return Loops):** Dynamic rendering of primary return loops (orange dashes) and secondary loops (dotted) below the cards, with hover highlighting on the passage diamond.
  * **CA-9.2.3 (VSM $\rightarrow$ Executable Workflow Bridge):** On each tooled step card, a button opens its Workflow in the **5-Block Studio** (if `workflows:write`) or launches/tracks a unit run (if `workflows:trigger`).

## Story 9.3: Workflow Design Studio (5 Control-M Blocks + Left Copilot + DBOS Sub-Steps)
* **As a** Process Designer (`workflows:write`),
* **I want** to design a unit workflow via a conversational Copilot on the left and a structured 5-block canvas (`Triggers & Contract`, `Deterministic Sub-Steps Pipeline`, `Toolbox MCP`, `Gates Pipeline`, `Skills & Knowledge`),
* **So that** I can visually configure chains of native or delegated agents without ever writing routing logic inside a prompt.
* **Acceptance Criteria:**
  * **CA-9.3.1 (Copilot & Catalog Suggestions):** The left chat dynamically suggests `Toolboxes MCP`, `Skills`, and `Gates` from the active Pack; clicking `[+]` attaches them to the selected block.
  * **CA-9.3.2 (Deterministic DBOS Sub-Step Sequence):** The central block chains $N$ sub-steps (e.g., `1. Qualification` $\rightarrow$ `2. PRD Drafting` $\rightarrow$ `3. Ticket Creation`) separated by **DBOS State Locks** (diamond requiring explicit human validation or circle `auto: true`), with a per-step bypass toggle (`enabled: false` $\rightarrow$ `SKIPPED`).
  * **CA-9.3.3 (`NATIVE_ORCIA` vs `EXTERNAL_DELEGATED_GATE` Modes):** Each step lets the user choose whether the agent runs inside ORCIA (selecting LLM Model and Effort Level `Fast / Balanced / Deep`) or is delegated to an external tool with an ORCIA control airlock on output.

## Story 9.4: Ordered Gates Pipeline (Deterministic Auto-Heal 3x $\rightarrow$ Probabilistic) & What-If Test Mode
* **As a** Tech Lead / Quality Lead,
* **I want** to stack in strict order deterministic Gates (executed in sandbox with bounded auto-remediation up to 3 attempts) followed by non-deterministic Gates (adversarial Hunters or custom evaluators), and test them in `Test Mode (What-If Sandbox)`,
* **So that** non-compliant deliverables are blocked immediately at zero token cost before calling a reviewer agent or a human (ADR-06).
* **Acceptance Criteria:**
  * **CA-9.4.1 (Inviolable Order & Auto-Heal):** The engine runs 100% of `DeterministicControlSpec` first. On failure in `NATIVE_ORCIA` mode, `stderr` output is fed back to the producer agent up to `max_self_heal_retries` (default: $3$) before halting the flow.
  * **CA-9.4.2 (Gated Probabilistic Checks):** Adversarial agents (*Blind Hunter*, *Edge Case Hunter*, *Challenger*) are invoked only if all deterministic Gates succeed.
  * **CA-9.4.3 (What-If Sandbox Execution):** The `Test Mode` button runs the workflow inside an isolated transaction with zero external `write` calls and displays the `ImpactAssessmentResult` matrix.

## Story 9.5: The 5 Human Interaction (HITL) Mechanisms & Iterative Rework Loops
* **As a** Business Actor (PO, PM, Architect, Dev, QA, CISO),
* **I want** interaction interfaces tailored to each point in the workflow (Structured Questionnaire, Option Selection, DBOS Sub-Step Milestone, Mandatory Pre-Write MCP Preview, and 4-Action Anchor Card Arbitration with rejection routing),
* **So that** I remain the sole decision-maker and accountable author of deliverables.
* **Acceptance Criteria:**
  * **CA-9.5.1 (Mandatory Write-Preview Gate):** Every mutating MCP tool call (`create_item`, `update_document`, `open_pr`) is intercepted by the *Permission Broker* and paused awaiting human confirmation on a preview.
  * **CA-9.5.2 (4-Action Sovereign Arbitration on S3 Diff):** On an Anchor Card or Passage Point, the referee who claimed the card (`Claim`) can: `1. Accept & Sign`, `2. Directly Amend the Diff` (generates a new S3 version without re-running AI), `3. Reject & Pick Return Loop`, or `4. Suspend SLA`.
  * **CA-9.5.3 (Iteration Increment on Return Loop):** On a rejection routing back to an upstream step or sub-step, DBOS increments `iteration_index` ($i \leftarrow i + 1$) and injects the referee's remarks to the agent in `corrections` mode.
