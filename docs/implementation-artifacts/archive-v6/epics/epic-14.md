## Epic 14: ORCIA Process Studio v2 — Value Stream Mapping (`ValueStreamMapSpec`), 5-Block Deterministic Agentic Studio (`Control-M`), Multi-Level Auto-Heal (3x) Gates & 4-Action HITL Portal (`specs/epic-09-process-studio/`)

Deploy **ORCIA Process Studio v2** by separating the **Value Stream Map (`ValueStreamMapSpec`)** (macro governance view in 4 phases, 11 steps, 5 human checkpoints, and 8 return loops extracted from `Workflow agentique 2.html`) from **Bounded Unitary DBOS Workflows (`WorkflowDefinitionV2`)** (`wf-01-qualification-prd`, `wf-03-etude-architecture`, `wf-06-decoupe-us`, `wf-08-dev-external-gate`), with zero "Orchestrator Agent" reading chat (`DeterministicSubStepSpec` + `DBOS.recv`), support for `NATIVE_ORCIA` and `EXTERNAL_DELEGATED_GATE` modes, S3 storage `ClaimCheckPointer` (`> 4 KB`), cyclic idempotency `:iter-{iteration}`, and a 5-block Control-M-style Studio assisted by a Co-pilot.

### Story 14.1: Agnostic `orcia-core` Model (VSM + Bounded Workflows + S3 Claim-Check) & Declarative Seed `packs/sdlc/`
- **CA-14.1.1 (Zero SDLC leakage in Core)**: No SDLC business keywords (`jira`, `confluence`, `git`, `prd`, `wsjf`, `rovo`, `copilot`, `safe`) in `packages/orcia-core` (`tests/unit/core/test_core_domain_isolation.py`).
- **CA-14.1.2 (Immutability & Draft Fork)**: Any modification to a `PUBLISHED` workflow creates a `vX.Y.Z-draft` branch without impacting active DBOS executions.
- **CA-14.1.3 (Mandatory Claim-Check)**: Any step deliverable or diff `> 4 KB` is persisted in SeaweedFS with a `SHA-256` fingerprint (`ClaimCheckPointer`).

### Story 14.2: Value Stream Map View (Macro-VSM) & 3-State Comparison (`/processes/vsm/$vsmId`)
- **CA-14.2.1 (3-State View Switcher)**: Seamless toggle between `Today | With Agents | Compare`.
- **CA-14.2.2 (Collision-Free SVG Return Loops)**: Dynamic rendering of primary and secondary loops (`ReturnLoopsSvgOverlay.tsx`), 6-tab detail sheet modal (`StepDetailSheet.tsx`), `P1..P3` opportunities, and `Present` mode.
- **CA-14.2.3 (VSM ➔ Executable Workflow Bridge)**: Direct opening of the Workflow in the 5-Block Studio or unitary execution launch/tracking.

### Story 14.3: Workflow Design Studio (5 Control-M Blocks + Left Co-pilot + DBOS Sub-Steps `/processes/studio/$workflowId`)
- **CA-14.3.1 (Co-pilot & Catalog Suggestions)**: `StudioCopilotSidebar.tsx` suggesting `MCP Toolboxes`, `Skills`, and `Gates` from the active Pack with `[+]` attachment.
- **CA-14.3.2 (DBOS Deterministic Sub-Step Sequence)**: Chaining of $N$ sub-steps separated by DBOS milestones (`requires_human_checkpoint`) and per-step bypass (`enabled: false` $\rightarrow$ `SKIPPED`).
- **CA-14.3.3 (`NATIVE_ORCIA` vs `EXTERNAL_DELEGATED_GATE` Modes)**: Configuration of native ORCIA mode or external delegated gate (IDE Copilot / Rovo / Webhook).

### Story 14.4: Ordered Gate Pipeline (4 Generic Auto-Heal 3x Deterministic Runners ➔ Probabilistic) & What-If Mode Test
- **CA-14.4.1 (Inviolable Order & Auto-Heal)**: Execution of the 4 generic runners (`markdown_contract_runner`, `json_schema_runner`, `cli_sandbox_runner`, `catalog_invariant_runner`) with self-remediation bounded to `max_self_heal_retries = 3`.
- **CA-14.4.2 (Conditional Probabilistic Gates)**: Execution of adversarial Hunters only if 100% of deterministic Gates are `NOMINAL`.
- **CA-14.4.3 (What-If Sandbox Execution)**: Isolated simulation without external `execute_write` returning `ImpactAssessmentResult`.

### Story 14.5: The 5 Human Interaction (HITL) Mechanisms & Iterative Retry Loops (`InteractiveRunDrawer.tsx`)
- **CA-14.5.1 (Mandatory Write-Preview Gate)**: Interception of any external write via `preview_write()` (`WritePreviewCard`) and requirement for a `SignedApprovalToken` from the *Permission Broker* before `execute_write()`.
- **CA-14.5.2 (4-Action Sovereign Arbitration on S3 Diff)**: `APPROVE` (Accept & Sign), `AMEND_DIFF` (Directly amend the S3 Diff), `REJECT_AND_LOOP` (Reject & Choose the return loop), `SUSPEND_SLA` (Suspend SLA).
- **CA-14.5.3 (Iteration Increment on Return Loop)**: Idempotency key `f"{run_id}:{sub_step.id}:iter-{iteration}"` and reinjection of remarks in `corrections` mode.
