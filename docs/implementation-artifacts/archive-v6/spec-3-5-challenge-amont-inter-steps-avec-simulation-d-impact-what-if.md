# Implementation Specification — Story 3.5: Inter-Step Upstream Challenge with *What-If* Impact Simulation & Targeted Replay from Step $N$ (Including Intra-Sub-Workflow Replay)

- **Story Key**: `3-5-challenge-amont-inter-steps-avec-simulation-d-impact-what-if`
- **Epic**: `Epic 3` — Durable Orchestration, Immutable *Blackboard*, Assistant Agent & Human-AI Co-Execution
- **Status**: `done`
- **References**: `FR-7`, `FR-16`, `FR-30`, `AD-2`, `AD-7`, `AD-18`, `AD-19`, `UX-DR7`

---

## 1. Objective & Scope

1. **Inter-Step Upstream Challenge with *What-If* Impact Preview (`FR-7`, `AD-7`, `AD-19`, `UX-DR7`)**:
   - Allow a downstream contributor (`Antoine` Step 2, `Yanis` Step 3) to challenge a section or rule of an upstream artifact (`target_upstream_step_key`, `challenged_section_key`).
   - Compute via `ImpactSimulatorService` (traversal of the `input_uris` `orcia://` dependency graph across steps / `blackboard_snapshots` and `ontology_relations`) the `UpstreamChallengeImpactPreview` listing:
     - invalidated downstream *Steps* (`invalidated_downstream_step_keys`),
     - impacted artifact sections (`invalidated_artifact_sections`),
     - impacted ontology axioms and concepts (`invalidated_ontology_axiom_keys`),
     - preserved upstream *Steps* (`preserved_upstream_step_keys`, `0` re-consumed tokens).
   - Automatically translate technical impact into the human profile vocabulary of the upstream author (`PM_PO` / `BUSINESS_EXPERT` via `ProfileSemanticTranslator`) and publish `UpstreamChallengeSubmitted` to `domain_events_outbox`.
2. **Targeted Replay from Step $N$ & Intra-Sub-Workflow Replay (`FR-16`, `FR-30`, `AD-2`, `AD-18`)**:
   - Endpoint `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/replay` (and alias `/api/v1/runs/{run_id}/steps/{step_key}/replay`).
   - Strictly reuses the validated snapshot of step $N-1$ and the `SHA-256` versions pinned in `run-lock.json` (`upstream_steps_reexecuted_count == 0`, `upstream_tokens_consumed == 0`).
   - On intra-sub-workflow replay (`sub_workflow_step_key`), replays only step $k$ (and subsequent steps) of the child sub-workflow without recomputing steps $1..k-1$ of the child or steps $1..N-1$ of the parent workflow.
   - Marks old snapshots of steps $\ge N$ as `SUPERSEDED` without ever mutating or deleting any existing row in `blackboard_snapshots`, and creates a new `ACTIVE` branch.
3. **`@orcia/ui` Design System Component `UpstreamChallengeRewindModal` (`UX-DR7`)**:
   - Accessible modal (`role="dialog"`, `aria-modal="true"`, `Escape` to close) displaying the *What-If* preview, the ontological translation for the upstream profile, challenge submission, and the *Targeted Replay Step N* button.
