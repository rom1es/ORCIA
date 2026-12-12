# Epic 3 Context: "Human-Led" Cockpit, Adaptive Assistant Agent, Durable Orchestration Engine & Fractal Sub-Workflows (`SUB_WORKFLOW <= 3`)

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Enable users to define and execute governed business and engineering processes via Workflow-as-Code (YAML/JSON) and multi-audience artifact templates, interact with the Concierge Agent (`assistant-agent`) in Zone 2 of the Split-Screen Cockpit in Maieutic Coaching mode, Background Task Mode, or Autonomous Execution under Contract (`AUTONOMOUS_CONTRACT`), and drive durable executions (`Workflow Run` and fractal sub-workflows `SUB_WORKFLOW <= 3`) backed by an immutable `run-lock.json` manifest and a versioned Blackboard with mandatory human anchors, arbitration synthesis, source teleportation, and transactional replay (*Fork*).

## Stories

- Story 3.1: Workflow-as-Code YAML/JSON (`SUB_WORKFLOW <= 3` & Criticality), Multi-Audience Artifact Templates, `Intention -> Code` Discipline & Recursive `run-lock.json` Pinning
- Story 3.2: Adaptive Assistant Agent (`assistant-agent`), Dynamic Intent Routing, Background Task Mode & Default Arbitration (`tie_break_policy`)
- Story 3.3: Mandatory Human Anchors (`human_authored_required`), Arbitration Synthesis, Cognitive Chunking & *Rubber-Stamping* Detector
- Story 3.4: Durable DAG Execution Engine (`SUB_WORKFLOW <= 3`), Isolated Versioned Blackboard, Crash Recovery & Circuit Breakers
- Story 3.5: Split-Screen Cockpit (Zones 1, 2 & 3), Source Teleportation (`< 1 s`), Transactional Replay (*Fork*) & Autonomous Execution Badge (`UX-DR17`)

## Requirements & Constraints

- **Workflow-as-Code Validation (`FR-11`, `FR-13`, `FR-29`, `FR-30`)**: Deterministic YAML/JSON syntax validation reporting exact line number and error code. Rejection of any `criticality: HIGH_CRITICAL` workflow combined with `execution_regime: AUTONOMOUS_CONTRACT` (`ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE`). Mandatory `Intention -> Code` discipline in nominal mode (`ERR_INTENTION_BEFORE_CODE_REQUIRED`), unless explicitly declared `mode: brownfield_bootstrap`. Cycle detection and maximum nesting depth `nesting_depth <= 3` on `SUB_WORKFLOW` steps (`ERR_SUB_WORKFLOW_CYCLE_DETECTED`, `ERR_SUB_WORKFLOW_MAX_DEPTH_EXCEEDED`).
- **Multi-Audience Artifact Templates (`FR-12`)**: Dual compilation of a single definition into a human documentary view (structured Markdown with variable interpolation, mandatory sections, `human_authored_required` markers, and cognitive chunking bounds) and a formal JSON/YAML schema typed against the 4-level Ontology for downstream agentic steps.
- **Immutable & Recursive `run-lock.json` Pinning (`FR-15`, `FR-30`)**: Upon instantiating a `Workflow Run`, pinning all artifact versions (`db://`, `git://`, `nexus://`, `confluence://`, `jira://`), the 4 override layers (`Base -> Team -> Workspace -> User`), the `kb_snapshot_hash`, and nested `sub_workflow_locks` manifests into a `manifest_sha256`-signed immutable manifest.
- **Human Sovereignty & Cognitive Governance (`FR-3..7`)**: `HTTP 422 ERR_HUMAN_ANCHOR_MISSING` lock on any `human_authored_required: true` section not authored/signed by a human; suspension to `WAITING_FOR_HUMAN_ARBITRATION` or application of `tie_break_policy` in autonomous regime; cognitive chunking (`500–800 words` max per pane); *Rubber-Stamping* detection (insufficient `dwell_time_ms`).
- **Durable Execution & Circuit Breakers (`FR-16`)**: Idempotent recovery after worker crash with no state loss or duplicate entries in `blackboard_snapshots` or `audit_ledger`; detection of semantic deadlock, repeated failure loops, and token/cost budget overrun (`PAUSED_CIRCUIT_BREAKER`).

## Technical Decisions

- **Pure Hexagonal Core (`packages/orcia-core`)**: Zero imports of `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, or `litellm` in `domain/` and `ports/`.
- **PostgreSQL 18 Tables (`UUIDv7`)**: `workflow_definitions`, `workflow_triggers`, `workflow_runs` (`CHECK (nesting_depth >= 0 AND nesting_depth <= 3)`, `UNIQUE (trigger_id, trigger_idempotency_key)`), `run_lock_manifests`, `blackboard_snapshots` (*Append-Only*), `step_executions` (`draft_artifact_jsonb`, `step_memlog_jsonb`), `human_anchor_signatures`.
- **Security & API Contracts**: `RunAccessGuard` / `ScopeAccessGuard` guards rejecting `READ_ONLY_OBSERVER` with `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` on any mutation; **RFC 9457 Problem Details** error envelopes with OpenTelemetry `trace_id`; `0-diff` generation of the `@orcia/api-client` SDK.

## UX & Interaction Patterns

- **Direction C — Adaptive Editorial Command**: Semantic CSS tokens in `@orcia/ui` (`packages/ui/src/styles/tokens.css`), zero hardcoded hex values in components.
- **Semantic Color Exclusivity**: Violet `#6D28D9` (`human-led-violet`) is strictly reserved for `HumanLedAnchorCard` (`human_authored_required: true`). Autonomous runs and steps exclusively use Cyan/Cobalt `#0284C7` (`AutonomousExecutionBadge`, `UX-DR17`).
- **Default French Localization (`fr`)**: Typed i18n dictionaries (`apps/web/src/i18n/locales/{fr,en}.ts`), WCAG 2.2 AA accessibility (Color + Icon + Explicit Label).

## Cross-Story Dependencies

- **Story 3.1** establishes the SQL schemas (`workflow_definitions`, `workflow_triggers`, `workflow_runs`, `run_lock_manifests`), the Workflow-as-Code DAG validator, the multi-audience template compiler, and the `run-lock.json` pinning service used by **Stories 3.2, 3.3, 3.4, and 3.5** as well as **Epic 7**.
