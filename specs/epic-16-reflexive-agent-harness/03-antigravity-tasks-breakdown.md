---
document_type: ANTIGRAVITY_IMPLEMENTATION_TASKS
epic_id: EPIC-16
version: "2.1.0"
execution_engine: "Antigravity / 1 Subagent per User Story + Tech Lead Report + E2E + Git Commit"
---

# Sequential Task Execution Plan per User Story — Epic 16 (`Story 16.1` to `Story 16.4`)

Each User Story is executed by **a dedicated subagent**, preceded by its **Tech Lead Report** (`docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`), validated across all **5 test layers including Playwright E2E tests**, and closed with an **atomic Git commit**.

---

## Story 16.1 (`TASK-16-01`): Hexagonal Ports & 4 Surgical Exploration Primitives + `/api/v1/sources/inspect-lines` Endpoint
- **Sprint Key**: `16-1-quatre-primitives-exploration-chirurgicale-et-ports-hexagonaux`
- **Deliverables**:
  1. `packages/orcia-core/src/orcia_core/ports/surgical_explorer_port.py` (`SurgicalExplorerPort`, `#Lstart-end` slice models capped at `250` lines, badges `M↓`, `Y`, `TS`, `PY`, `DOC`).
  2. `packages/orcia-connectors/src/orcia_connectors/surgical.py` (`SurgicalContextExplorer`: `check_resource_state`, `outline_resource_structure`, `search_workspace_snippets`, `inspect_resource_lines` with `READ_SOURCE` RBAC guard and Path Traversal protection).
  3. `apps/api/src/orcia_api/schemas/reflexive_execution.py` + `apps/api/src/orcia_api/routers/sources_surgical.py` (`GET /api/v1/sources/inspect-lines`, `READ_ONLY` rejection / `READ_SOURCE` governed masking) + `@orcia/api-client` regeneration (`0-diff`).
  4. Unit tests, PG18 integration, anti-*Confused Deputy* security, and Playwright E2E review/run + US `16.1` Git commit.

---

## Story 16.2 (`TASK-16-02` & `TASK-16-04`): `NonDeterministicReflexiveRuntime` Engine (Pure `asyncio`, Real-Time SSE & `WritePreviewCard` *Suspend/Resume*)
- **Sprint Key**: `16-2-moteur-reflexif-non-deterministe-asyncio-sse-et-suspend-resume`
- **Deliverables**:
  1. `packages/orcia-core/src/orcia_core/agents/reflexive_schemas.py` & `reflexive_runtime.py` + `pyproject.toml` update (`agents` in `import-linter`).
  2. 100% `asyncio` `Think -> Act -> Observe` loop (zero DBOS system tables touched), 2 modes `Standard` / `Deep` (`EffortLevel`), true SSE streaming (`thinking_delta`, `token_delta`, trace events), `max_delegation_depth = 1`, *Stateless Suspend/Resume* on `WritePreviewCard` surviving `F5` (24h TTL), and `ClaimCheckStorageService` + Outbox archival.
  3. `apps/api/src/orcia_api/routers/executions_trace.py`: `POST /api/v1/executions/reflexive`, `GET /api/v1/executions/{execution_id}`, `GET /api/v1/executions/{execution_id}/trace-stream` (real SSE), `POST /api/v1/executions/{execution_id}/synthesize-now`, `POST /api/v1/executions/{execution_id}/cancel`, `POST /api/v1/executions/{execution_id}/approve-write` + `@orcia/api-client` regeneration.
  4. Unit tests, PG18 + Redis + SeaweedFS integration, Playwright E2E review/run (`02-assistant-streaming-and-folders.spec.ts` + SSE flow) + US `16.2` Git commit.

---

## Story 16.3 (`TASK-16-03` & `TASK-16-06a`): Dual Process Mode ("Goal-driven" vs "Milestone-driven"), `ProcessExecutionDispatcher` & Packs
- **Sprint Key**: `16-3-double-mode-processus-objectif-vs-jalons-dispatcher-et-packs`
- **Deliverables**:
  1. Preliminary modular split of `WorkflowFiveBlocksCanvas.tsx` (`< 350` lines per file).
  2. `BoundedWorkflowLauncherPort` in `orcia_core/ports/`, backward-compatible enrichment of `WorkflowDefinitionV2` (`orchestration_type`, `reflexive_objective`, `allowed_delegate_agents`, `reflexive_config`), `ProcessExecutionDispatcher` (`orcia_core/workflows/dispatcher.py`) + encapsulation of `NonDeterministicReflexiveRuntime` inside `agent_executor` sub-steps of `bounded_workflow_v2.py`.
  3. Update `packs/orcia-docs/workflows/wf-generate-orcia-documentation.yaml` (`non_deterministic`) and `packs/sdlc/workflows/*.yaml` (switchable `deterministic_dbos`).
  4. Business selector in the 5-Block Workshop (`Goal-driven process (adaptive)` vs `Milestone-driven process (guaranteed steps)`, `fr.ts`/`en.ts` parity, zero technical terms) and badges on `ProcessesHubPage.tsx`.
  5. 5-layer tests + updated and executed `/processes` and Studio E2E + US `16.3` Git commit.

---

## Story 16.4 (`TASK-16-05` & `TASK-16-06b`): `@orcia/ui` Components `<AgentExecutionTrace />` & `<SourceLineInspectorDrawer />` and End-to-End Wiring
- **Sprint Key**: `16-4-trace-execution-ui-et-inspecteur-chirurgical-lignes-bout-en-bout`
- **Deliverables**:
  1. `packages/ui/src/components/AgentExecutionTrace.tsx` & `SourceLineInspectorDrawer.tsx` (`tokens.css`, `<OrciaIcon />`, `Escape`-closable Radix `Dialog`/`Sheet`, bilingual `fr`/`en`, `Synthesize now` button distinct from `■ Stop`, `🔒 Protected excerpt` state, anti-technical-jargon test).
  2. Unified deduplicated integration in `My Assistant` (`/assistant`, linked to `[S1]`), `My Agents` Test Bench (`/agents`), and `InteractiveRunDrawer.tsx` in `My Processes` (`/processes`).
  3. Finalization of `CAP-160` (`status: live`, `verification: runtime`), `pnpm site:sync && pnpm site:check`, dedicated E2E spec `apps/web/e2e/12-epic16-reflexive-trace-and-line-inspector.spec.ts` + full run of impacted E2E + US `16.4` Git commit.
