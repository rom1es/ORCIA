---
document_type: BACKEND_TECHNICAL_SPECIFICATION
epic_id: EPIC-16
version: "2.1.0"
target_packages:
  - "packages/orcia-core/src/orcia_core/ports/"
  - "packages/orcia-core/src/orcia_core/agents/"
  - "packages/orcia-core/src/orcia_core/workflows/"
  - "packages/orcia-connectors/src/orcia_connectors/"
  - "apps/api/src/orcia_api/routers/"
  - "apps/api/src/orcia_api/schemas/"
---

# Backend Architecture (v2.1) — Hexagonal Isolation (`AD-19`/`AD-20`), True SSE Streaming & *Stateless Suspend/Resume*

## 1. Inviolable Hexagonal Contracts (`lint-imports` & `test_core_domain_isolation.py`)
1. **`orcia_core` never imports `orcia_connectors`** (`AD-20 Contract 4` in `pyproject.toml`).
   - `orcia_core/ports/surgical_explorer_port.py` defines `SurgicalExplorerPort` (Protocol) and agnostic domain DTOs (`SurgicalObservation`, `SurgicalLineSlice`).
   - `orcia_core/ports/bounded_workflow_port.py` defines `BoundedWorkflowLauncherPort` (Protocol) to invoke the milestone engine without importing `orcia_connectors.bounded_workflow_v2`.
   - `pyproject.toml` declares `agents` in `AD-19 Contract 2` (`bootstrap | orchestration | packs | agents`).
2. **Zero SDLC business keywords in `orcia_core`**: no terms `jira`, `confluence`, `git_branch`, `wsjf`, `rovo`, `copilot`, `safe`, `prd` in `orcia_core/agents/`, `orcia_core/workflows/`, or `orcia_core/ports/`.
3. **Alignment with existing Epic 14/15 types**:
   - Reuse of `EffortLevel` (`packages/orcia-core/src/orcia_core/workflows/schemas_v2.py`) mapped onto the **2 UI modes**:
     - `Standard` (`EffortLevel.DEFAULT` / `EffortLevel.LOW` / `EffortLevel.MEDIUM`) $\rightarrow$ `(4 turns, 8_000 tokens)`.
     - `Deep` (`EffortLevel.HIGH`) $\rightarrow$ `(25 turns, 48_000 tokens)`.
   - Reuse of `ClaimCheckStorageService.store_artifact()` (`packages/orcia-core/src/orcia_core/storage/claim_check.py`) and `GatePipelineExecutor.execute_pipeline()` (`packages/orcia-core/src/orcia_core/workflows/gates/pipeline.py`).

## 2. Domain Schemas (`packages/orcia-core/src/orcia_core/agents/reflexive_schemas.py`)
- `ProcessOrchestrationType(StrEnum)`:
  - `NON_DETERMINISTIC = "non_deterministic"` (*Goal-driven process (adaptive)*)
  - `DETERMINISTIC_DBOS = "deterministic_dbos"` (*Milestone-driven process (guaranteed steps)* — backward-compatible default on `WorkflowDefinitionV2`)
- `SurgicalPrimitiveName(StrEnum)`: `check_resource_state`, `outline_resource_structure`, `search_workspace_snippets`, `inspect_resource_lines` (`<= 250` lines per call).
- `TraceEventKind(StrEnum)`:
  - `GROUP_HEADER`, `THOUGHT_DELTA`, `THOUGHT_COMPLETED`, `CHECK_EXECUTED`, `FILE_ANALYZED`, `AGENT_DELEGATED`, `WRITE_PREVIEW_REQUESTED`, `ANSWER_TOKEN_DELTA`, `STATUS_WORKING`, `LOOP_COMPLETED`, `LOOP_CANCELLED`.
- `ReflexiveSessionSnapshot(BaseModel)`: lightweight serializable state (`execution_id`, `actor_slug`, `turn_index`, `cumulative_tokens`, `scratchpad`, `trace_events`, `pending_write_preview`, `status`, `expires_at_utc`) persisted during a `WAITING_WRITE_PREVIEW` pause or at completion to survive any `F5` refresh and server restart without holding a blocked ASGI coroutine in memory.

## 3. `READ_SOURCE` RBAC Security & Anti-Delegation-Loop Guard
- `SurgicalContextExplorer` (`packages/orcia-connectors/src/orcia_connectors/surgical.py`) and `GET /api/v1/sources/inspect-lines` validate:
  1. Absence of path traversal (`..`, arbitrary `file://` schemes outside authorized space/packs) and SSRF guardrails.
  2. The current user's `READ_SOURCE` permission via the *Permission Broker*: if denied, returns a governed descriptor `redacted_reason = "READ_SOURCE_REQUIRED"` (rendered as `🔒 Protected excerpt` in the UI, `0` content leakage).
- In `NON_DETERMINISTIC` mode with delegation (`allow_sub_agent_delegation=True`), `max_delegation_depth = 1`: a delegated sub-agent always runs with `allow_sub_agent_delegation=False` and shares the parent's `cumulative_tokens` counter.
