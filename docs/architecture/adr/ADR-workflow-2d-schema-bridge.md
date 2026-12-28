# ADR — Bidirectional Schema Bridge & 2D Workflow Studio Architecture [ACCEPTED]

> Status: **ACCEPTED — Owner Sign-Off Granted** (Spike `S5.1`, Owner Sign-Off: Romain, 2026-12-25; unblocks `S5.2`–`S5.5`).

- **Binds:** `E05-REQ-01`..`E05-REQ-08`, `OKR-5`, `INV-1`..`INV-7`, `AD-2`, `AD-12`, `AD-15`, `AD-19`, `AD-22`
- **Prevents:** Lossy conversion between the 5-block V2 schema and the 2D canvas; copy-pasting monolithic `ORCIA-DS@42855a5` components (`WorkflowCanvas.tsx` 1,983 L, `WorkflowInspector.tsx` 1,269 L); breaking `WorkflowDefinitionV2` API compatibility; orphaned DBOS or reflexive runs on cancellation; silent erasure of Autonomy Contracts, Triggers, MCP permissions, skills, KB refs, or guardrails.
- **Reference Baseline:** `ORCIA` branch `feat/orcia-ds-ui-alignment` (`9a9a4f14`); read-only UI reference `../ORCIA-DS` at `42855a5c5e00c9351560c8d3a87e102b4f19fcdf`.

| Owner Sign-Off | Status | Date | Gate |
| --- | --- | --- | --- |
| Repository owner (Romain) | ACCEPTED | 2026-12-25 | Approved — `S5.2`–`S5.5` unblocked |

---

## 1. Lossless Bidirectional Mapping (`WorkflowDefinitionV2` <-> 2D `WorkflowCanvas`)

### 1.1 Canonical Source of Truth & Dual Modes

Backend `WorkflowDefinitionV2` (`packages/orcia-core/src/orcia_core/workflows/schemas_v2.py`, persisted in `workflow_definitions_v2.spec_jsonb`) and frontend `WorkflowDefinitionV2Item` (`apps/web/src/features/processes/processStudioV2Types.ts`, mapped via `studioLabelsAndMappers.ts`) remain the **sole SSOT**. A pure TypeScript adapter (`studio/canvas/workflowGraphAdapter.ts`) projects V2 <-> 2D (`WorkflowNode[]`, `WorkflowEdge[]`) using additive `canvas_graph` metadata (`WorkflowCanvasGraphSpec`) without dropping any field.

- **`deterministic_dbos` (Milestone-driven):** Projects `sub_steps[]`, `controls.deterministic[]` (`deterministic_gates[]`), `controls.non_deterministic[]` (`probabilistic_evaluations[]`), and checkpoint/human anchors into directed nodes and edges.
- **`non_deterministic` (Goal-driven / Reflexive):** Projects a root `` `Action IA` `` goal node carrying `reflexive_objective`, `allowed_delegate_agents`, `effort`, `agent_ref`, `skills_refs`, `knowledge_base_refs`, and `guardrails`, an optional `` `Zone d'essai` `` when controls exist, and a final `` `Action humaine` `` anchor node.
- **`external_delegated` mode:** Preserves `external_tool_label`, `external_completion_event`, and `guardrails` as top-level workflow metadata plus a read-only gate badge on the terminal checkpoint node.

### 1.2 Six-Brick-Kind Mapping Table

| 2D Brick Kind (`WorkflowBrickKind`) | Output Ports | V2 Entity Binding | Field-Level Round-Trip Mapping |
| --- | --- | --- | --- |
| `` `Action fixe` `` | `out`, `error` | `DeterministicSubStepSpec` (`step_executor_type = "program_executor"`) | `title` <-> `name`; `summary` <-> `role_description`; `sourceSystem` / `operationSummary` / `extractedFields` <-> `instruction_prompt_or_ref` / `output_description` + `toolbox_mcp_permissions` (`mcp_tools_allowed`). |
| `` `Action IA` `` | `out`, `error` | `DeterministicSubStepSpec` (`step_executor_type = "agent_executor"`) or root reflexive goal node | `aiObjective` <-> `instruction_prompt_or_ref` (or `reflexive_objective`); `autonomyLevel` (`` `Prudent` `` / `` `Équilibré` `` / `` `Créatif` ``) <-> `effort` (`low` / `medium` / `high`; `default` maps to `` `Équilibré` ``). Preserves `agent_ref`, `skill_refs`, `mcp_tools_allowed`, `write_preview_required`, `knowledge_base_refs`, `guardrails`. |
| `` `Règle fixe` `` | `pass`, `fail` | `DeterministicControlSpec` (`controls.deterministic[]` / `deterministic_gates[]`) | Preserves `id`, `name`, `runner_plugin_id` (`markdown_contract_runner`, `json_schema_runner`, `cli_sandbox_runner`, `catalog_invariant_runner`), `blocking` / `on_ko_behavior`, `max_self_heal_retries`. DS rule fields (`ruleMode`, `conditionText`, `thresholdEur`, `checklistRules`, `forbiddenWords`) persist inside `config["ui_rule"]`. |
| `` `Jugement IA` `` | `pass`, `fail` | `NonDeterministicControlSpec` (`controls.non_deterministic[]` / `probabilistic_evaluations[]`) | Preserves `id`, `name`, `agent_ref`, `verifies_description` / `rubric_ref`, `blocking` / `on_ko_behavior`, `evaluator_type`, `model_override`, `risk_threshold`. DS labels (`judgeInstruction`, `criteria`, `positiveOutcome`, `negativeOutcome`) persist in `canvas_graph.nodes[].config` synced with `verifies_description`. |
| `` `Action humaine` `` | `out`, `error` | Checkpoint projection (`requires_human_checkpoint = true` via `sourceSubStepId`) or standalone final Human Anchor | Preserves `checkpoint_label` / `checkpoint_question`, `approver_rbac_role`, `human_authored_required`, `write_preview_required`; standalone anchor persists `humanQueue`, `priority`, `slaLabel` in `canvas_graph.nodes[].config`. |
| `` `Zone d'essai` `` | `loop_valid`, `loop_limit` | Bounded self-healing loop container (`controls.strategy` + `canvas_graph.loop_containers[]`) | `maxAttempts` strictly `1..10`; `strategy` (`` `Arrêt rapide` `` <-> `FAIL_FAST`, `` `Agrégation` `` <-> `AGGREGATED_AUDIT`); `rememberPreviousRejections: bool`. Groups inner items (`` `Action IA` ``, `` `Action fixe` ``, `` `Règle fixe` ``, `` `Jugement IA` ``) referencing real `sub_steps`/`controls` IDs. Sub-optimal order (`` `Jugement IA` `` before `` `Règle fixe` ``) triggers a non-blocking UI warning (`hasSuboptimalOrderInLoop`). |

> **Governance note (existing mapper hardening in `S5.3`):** `studioLabelsAndMappers.ts` currently spreads `uiWf.skills_refs` across every sub-step and derives `triggers` / `contract.exit_criteria` from seed fallbacks. When `S5.3` updates the mapper, per-sub-step `skill_refs`, `step_executor_type`, `human_authored_required`, `knowledge_base_refs`, and `guardrails` MUST round-trip verbatim without seed fallback overrides.

### 1.3 Out-of-Band Governance Entities (Autonomy Contract & Triggers)

- **`AutonomyContractModal`** (`/api/v1/workspaces/{ws_id}/workflows/{wf_id}/autonomy-contract`) and **`WorkflowTriggersModal`** (`/api/v1/workspaces/{ws_id}/workflows/{wf_id}/triggers`, 5 trigger types + circuit breakers) persist in dedicated PG18 tables via `useWorkflowAutonomyContract` and `useWorkflowTriggers`.
- They are **never** flattened into `WorkflowNode[]` or overwritten when saving the 2D canvas.
- Editing a `PUBLISHED` workflow invokes existing `fork_workflow_as_draft()`, isolating canvas `(x, y)` and graph changes onto `<major>.<minor+1>.0-draft` so the signed `PUBLISHED` `workflow_sha256` remains intact.

### 1.4 Poka-Yoke Anti-Cycle & `loop_limit` Rules

1. **Strict DAG outside `` `Zone d'essai` ``:** On edge connect and on publish, DFS reachability (`wouldCreateCycle(edges, sourceId, targetId)`) rejects self-loops and back-edges. Server-side validation enforces the same rule on `publish=true` (`HTTP 422 ERR_WORKFLOW_GRAPH_CYCLE_DETECTED`).
2. **Mandatory `loop_limit` exit port:** Publish is blocked client-side (`validateCanvasForPublish`) and server-side (`HTTP 422 ERR_WORKFLOW_LOOP_LIMIT_UNWIRED`) if any `` `Zone d'essai` `` node lacks an outgoing edge from `loop_limit` or has `maxAttempts < 1` or `maxAttempts > 10`.
3. **Single outgoing edge per `(sourceId, sourcePort)`:** Wiring a new edge from an already-connected port atomically replaces the prior edge from that `(sourceId, sourcePort)`.
4. **Bezier edge rendering & port anchors:** All edges render as cubic Bezier SVG paths between `WorkflowPortAnchor` coordinates (promoted to `@orcia/ui` in `S5.2`). Unknown `canvas_graph` coordinates on legacy workflows fall back deterministically to `autoLayoutGraph()`.

### 1.5 Round-Trip Proof & Edge-Case Checklist

```json
{
  "input_v2": {
    "id": "wf-01-qualification-prd",
    "version": "1.2.0-draft",
    "orchestration_type": "deterministic_dbos",
    "agent_ref": "pack://sdlc/agents/orchestrateur-produit.md",
    "skills_refs": ["prd-qualify"],
    "knowledge_base_refs": ["kb://product-specs"],
    "guardrails": ["no-direct-si-write"],
    "sub_steps": [
      { "id": "s1", "name": "Draft PRD", "mcp_tools_allowed": ["tracker (read)"], "requires_human_checkpoint": true, "write_preview_required": false, "enabled": true },
      { "id": "s2", "name": "Normalize fields", "mcp_tools_allowed": [], "requires_human_checkpoint": false, "write_preview_required": false, "enabled": true }
    ],
    "controls": {
      "deterministic_gates": [{ "id": "dg1", "name": "Sections check", "runner": "markdown_contract_runner", "config": {}, "blocking": true, "max_self_heal_retries": 2 }],
      "probabilistic_evaluations": [{ "id": "pg1", "name": "Risk critique", "agent_ref": "pack://sdlc/agents/critique.md", "rubric_ref": "rubric://risk", "blocking": true, "trigger_condition": "after_deterministic_pass" }]
    }
  },
  "canvas_projection": {
    "nodes": [
      { "id": "n-loop-1", "kind": "Zone d'essai", "x": 120, "y": 140, "loopData": { "maxAttempts": 3, "strategy": "Arrêt rapide", "rememberPreviousRejections": true, "items": ["s1", "dg1", "pg1"] } },
      { "id": "n-s2", "kind": "Action fixe", "x": 540, "y": 140, "sourceSubStepId": "s2" },
      { "id": "n-chk-s1", "kind": "Action humaine", "x": 540, "y": 320, "sourceSubStepId": "s1" }
    ],
    "edges": [
      { "id": "e1", "sourceId": "n-loop-1", "sourcePort": "loop_valid", "targetId": "n-s2" },
      { "id": "e2", "sourceId": "n-loop-1", "sourcePort": "loop_limit", "targetId": "n-chk-s1" }
    ]
  },
  "after_drag_and_reverse_map": "x=180,y=160 persisted in canvas_graph; sub_steps[s1,s2], dg1, pg1, skills_refs, knowledge_base_refs, mcp_tools_allowed, guardrails, triggers, and Autonomy Contract remain byte-identical."
}
```

**Edge-case checklist (verified by `S5.3` Vitest round-trip matrix):**
- [ ] `deterministic_dbos` with 0..N sub-steps and 0..N gates/evaluations round-trips cleanly.
- [ ] `non_deterministic` preserves `reflexive_objective`, `allowed_delegate_agents`, and `effort`.
- [ ] `external_delegated` preserves `external_tool_label` and `external_completion_event`.
- [ ] Missing `canvas_graph` triggers deterministic `autoLayoutGraph()` without mutating V2 fields until user saves.
- [ ] `` `Zone d'essai` `` rejects `maxAttempts` outside `1..10` and blocks publish if `loop_limit` is unwired.
- [ ] Per-sub-step `mcp_tools_allowed`, `skill_refs`, `write_preview_required`, `human_authored_required`, `knowledge_base_refs`, and `guardrails` survive round-trip verbatim.
- [ ] Out-of-band Autonomy Contract and Triggers are unaffected by canvas saves and draft forks.

---

## 2. Persistence Strategy (`(x, y)` Coordinates & `LaunchProcessModal` Metadata)

### 2.1 2D Layout Coordinates & Topology (`canvas_graph`)

| Option | Storage | API V2 Compatibility | Migration Cost | Draft Fork & Run Freeze | Verdict |
| --- | --- | --- | --- | --- | --- |
| **Option A** | Additive optional `canvas_graph: WorkflowCanvasGraphSpec \| None = None` inside `workflow_definitions_v2.spec_jsonb` | 100% backward-compatible (omitted or `null` on legacy payloads) | **Zero** Alembic migration | Atomic via existing `fork_workflow_as_draft()`; frozen inside run snapshot | **[ADOPTED]** |
| Option B | New PG18 table `workflow_canvas_layouts` + separate `/layout` endpoints | Requires extra round-trips & dual sync | New Alembic migration | High risk of orphaned rows or layout/spec skew on draft fork | [REJECTED] |
| Option C | Client-only `localStorage` | Unchanged | Zero | Lost across browsers/users; cannot freeze `vN` layout for run replay | [REJECTED] |

```python
class WorkflowCanvasGraphSpec(BaseModel):
    schema_version: Literal[1] = 1
    nodes: list[WorkflowCanvasNodeSpec] = Field(default_factory=list)
    edges: list[WorkflowCanvasEdgeSpec] = Field(default_factory=list)
    loop_containers: list[WorkflowCanvasLoopSpec] = Field(default_factory=list)
```

### 2.2 `LaunchProcessModal` Metadata & Frozen Snapshot

| Option | Storage | API V2 Compatibility | Validation & Isolation | Live Edit Support | Verdict |
| --- | --- | --- | --- | --- | --- |
| **Option A** | Additive optional `launch_metadata: ProcessLaunchMetadataSpec \| None = None` + `workflow_snapshot: WorkflowCanvasGraphSpec \| None = None` on `StartWorkflowV2RunRequest` / `BoundedWorkflowRunState` (`workflow_v2_runs.state_jsonb`) + summary fields on `ProcessPendingRunItemResponse` | 100% backward-compatible (`None` default); LLM `inputs` stay clean | Strict Pydantic checks (`http`/`https` URL allowlist, `milestone.due_date <= target_end_date` -> `422 ERR_MILESTONE_AFTER_TARGET_DATE`, length caps) | Dedicated `PATCH /api/v1/runs/{run_id}/metadata` (`S5.5`) | **[ADOPTED]** |
| Option B | Store fields inside unstructured `StartWorkflowV2RunRequest.inputs` | Unchanged | Pollutes LLM prompt inputs & `sanitize_workflow_inputs_for_slots()`; untyped | Weak; risks mutating run inputs | [REJECTED] |
| Option C | Add PG18 columns to `workflow_v2_runs` / `workflow_runs` | Needs migration + dual read/write | Strong SQL indexing | Easy, but premature for Epic 5 | [DEFERRED] |

**Additive summary fields on `ProcessPendingRunItemResponse`:** `instance_title: str | None = None`, `target_end_date: str | None = None`, `workflow_version: str = ""`, `completed_steps_count: int = 0`, `total_steps_count: int = 0`. These feed dense hub tables (`En cours` / `Terminés`) and progress bars directly without N+1 run detail fetches.

---

## 3. Backend DBOS Run-Cancellation Contract (`CancelProcessModal`)

- **Endpoint:** `POST /api/v1/runs/{run_id}/cancel` (additive route in `apps/api/src/orcia_api/routers/workflows.py`, handler in `_workflows_pending_runs.py`). Existing autonomous trigger `emergency_stop` (`KILL_SWITCH_STOPPED`) remains completely untouched (`INV-4`).
- **Request DTO (`CancelWorkflowV2RunRequest`):**
  - `confirmation_token: Literal["ANNULER", "CANCEL"] = "ANNULER"` (UI disables confirm button until user types localized exact word `` `ANNULER` `` in FR or `CANCEL` in EN).
  - `reason: str | None = Field(default=None, max_length=500)`.
- **Response DTO:** `WorkflowV2RunResponse` (`HTTP 200 OK`) with `run.status == "CANCELLED"`, `cancelled_at_iso: str | None`, `cancelled_by_actor_id: str | None`, `cancellation_reason: str | None`, and appended `RUN_CANCELLED` audit entry.

### 3.1 State Machine & RFC 9457 Error Matrix

| Current Run State / Condition | HTTP Status | Problem Code | Behavior |
| --- | --- | --- | --- |
| `RUNNING`, `WAITING_SUBSTEP_HITL`, `WAITING_EXTERNAL_GATE`, `WAITING_FINAL_ANCHOR`, `RETURN_LOOP_TRIGGERED`, `SLA_SUSPENDED` | `200 OK` | — | Transitions atomically to `CANCELLED`; pending `SubStepExecutionRecord` items (`WAITING_*`) become `CANCELLED`. |
| Already `CANCELLED` | `200 OK` | — | Idempotent no-op; emits **zero** duplicate outbox/audit records. |
| `COMPLETED_APPROVED`, `FAILED_GATES` | `409 Conflict` | `ERR_RUN_ALREADY_TERMINAL` | Rejects cancellation of finalized runs. |
| Subsequent `POST .../hitl-signal` or `PATCH .../metadata` on `CANCELLED` run | `409 Conflict` | `ERR_RUN_CANCELLED_IMMUTABLE` | Cancelled runs are strictly read-only. |
| Invalid `confirmation_token` | `422 Unprocessable` | `ERR_CANCEL_CONFIRMATION_REQUIRED` | Rejects unconfirmed API calls. |
| Unknown `run_id` | `404 Not Found` | `ERR_RUN_NOT_FOUND` | Standard RFC 9457 response. |
| Wrong workspace / `READ_ONLY_OBSERVER` | `403 Forbidden` | `ERR_OBSERVER_MODE_READ_ONLY` / `ScopeAccessGuard` | Standard authz denial. |

### 3.2 Atomic Cancellation Sequence

```mermaid
sequenceDiagram
    autonumber
    participant UI as CancelProcessModal
    participant API as FastAPI /api/v1/runs/{id}/cancel
    participant Guard as ScopeAccessGuard + Observer
    participant DBOS as DbosDurableWorkflowEngine
    participant RX as ReflexiveSession Store
    participant PG as PG18 + Outbox + Audit

    UI->>API: POST /cancel {confirmation_token, reason}
    API->>Guard: Rehydrate user, check workspace & observer role
    API->>PG: load_or_rehydrate_run_state(run_id)
    alt Run already CANCELLED
        API-->>UI: 200 OK (idempotent current state)
    else Run is terminal (COMPLETED_APPROVED / FAILED_GATES)
        API-->>UI: 409 ERR_RUN_ALREADY_TERMINAL
    else Run is cancellable
        opt deterministic_dbos with active DBOS id
            API->>DBOS: await DBOS.cancel_workflow_async(wf_id, cancel_children=True)
        end
        opt reflexive_execution_id present
            API->>RX: Mark session CANCELLED (cooperative abort)
        end
        API->>PG: Persist workflow_v2_runs + sync workflow_runs.status = CANCELLED
        API->>PG: Emit WorkflowRunCancelled outbox + WORKFLOW_RUN_CANCELLED audit
        API-->>UI: 200 OK WorkflowV2RunResponse (status=CANCELLED)
    end
```

- **Public SDK invariant (`AD-2` Rule 3):** `DbosDurableWorkflowEngine.cancel_workflow(workflow_id)` calls only public `await DBOS.cancel_workflow_async(workflow_id, cancel_children=True)` (zero private `dbos._*` calls) and tolerates locally absent/parked workflow IDs after logging a structured warning.
- **Hub tab placement:** `_sql_workflow_v2_pending_query.py` excludes `CANCELLED` from `PENDING_ACTION_STATUSES` so cancelled runs immediately disappear from `` `En cours` `` and appear in `` `Terminés` ``. `run_lock_manifests` is never mutated.

---

## 4. Modular Decomposition for `S5.2`–`S5.5` (`<= 400` L/file, `<= 15` files/story)

No monolithic `ORCIA-DS` file (`WorkflowCanvas.tsx` 1,983 L, `WorkflowInspector.tsx` 1,269 L, `WorkflowStudioView.tsx` 1,515 L, `ProcessesView.tsx` 1,047 L, `ProcessExecutionDetailView.tsx` 970 L) may be copy-pasted (`INV-1`, `INV-5`).

### 4.1 Monolith-to-Module Split Map

| `ORCIA-DS@42855a5` Source (Lines) | Production ORCIA Target Modules | Target Lines Each |
| --- | --- | --- |
| `WorkflowPortAnchor.tsx` (101 L) | `packages/ui/src/primitives/WorkflowPortAnchor.tsx` | ~110 L |
| `WorkflowStudioView.tsx` (1,515 L) | `studio/ProcessStudioCatalogPage.tsx` (`S5.2`) + `studio/WorkflowFiveBlocksCanvas.tsx` bridge (`S5.3`) | ~280 L / <=360 L |
| `WorkflowCanvas.tsx` (1,983 L) | `studio/canvas/workflowGraphAdapter.ts` (pure mapping, layout, anti-cycle, publish guard) + `useWorkflowCanvasInteraction.ts` (pan/zoom, drag, port connect, keyboard) + `WorkflowCanvasEdgeLayer.tsx` (Bezier SVG paths & live preview) + `WorkflowCanvasNodeCard.tsx` (6 brick kinds + `` `Zone d'essai` `` inner stack) + `WorkflowCanvas.tsx` (shell, palette, `readOnly` mode reused by `S5.5`) | ~340 / ~280 / ~220 / ~340 / ~290 L |
| `WorkflowInspector.tsx` (1,269 L) | `studio/canvas/WorkflowInspectorConfigForms.tsx` (per-kind business forms + error policy) + `studio/canvas/WorkflowInspector.tsx` (selection router, `` `Zone d'essai` `` header, outgoing port editor) | ~350 / ~270 L |
| `WorkflowHistoryView.tsx` (243 L) | `studio/canvas/WorkflowHistoryView.tsx` | ~240 L |
| `ProcessesView.tsx` (1,047 L) | `ProcessesHubPage.tsx` + `ProcessesRunsTableView.tsx` + `ProcessCatalogTableView.tsx` + `LaunchProcessModal.tsx` (`OrciaIcon` only) + `CancelProcessModal.tsx` | <=350 / ~260 / ~220 / ~330 / ~130 L |
| `ProcessExecutionDetailView.tsx` (970 L) | `execution/ProcessRunExecutionHeader.tsx` + `execution/ProcessRunLaunchMetadataCard.tsx` + `execution/ProcessRunGraphMonitorPane.tsx` (reuses `WorkflowCanvas` in `readOnly` mode) integrated into `ProcessRunFocusReviewPage.tsx` | ~220 / ~210 / ~290 / <=350 L |

### 4.2 Per-Story File Budget (Strictly `<= 15` Files per Story)

| Story | Count | Planned Touched / Created Files |
| --- | --- | --- |
| **S5.2** | **14** | `packages/ui/src/primitives/WorkflowPortAnchor.tsx`, `packages/ui/src/index.ts`, `packages/ui/src/primitives/WorkflowPortAnchor.test.tsx`, `scripts/export_aistudio_starter.mjs`, `scripts/aistudio_starter_lib/starterApp.mjs`, `scripts/aistudio_starter_lib/designDoc.mjs` (`--ds-only --dry-run` only), `apps/web/src/features/processes/studio/ProcessStudioCatalogPage.tsx`, `ProcessStudioCatalogPage.test.tsx`, `apps/web/src/routes/SpaceRoutesTree.tsx`, `apps/web/src/router.tsx`, `docs/product/capabilities.yaml`, `apps/web/src/i18n/locales/process_studio_2d_labels.ts` (shared FR/EN Epic 5 copy), `packages/orcia-core/src/orcia_core/workflows/schemas_v2.py` (additive `WorkflowCanvasGraphSpec`), `tests/unit/workflows/test_workflow_v2_canvas_schema.py`. |
| **S5.3** | **13** | `apps/web/src/features/processes/processStudioV2Types.ts`, `studio/studioLabelsAndMappers.ts`, `studio/WorkflowStudioHeaderBar.tsx`, `studio/WorkflowFiveBlocksCanvas.tsx`, `studio/canvas/workflowGraphAdapter.ts`, `studio/canvas/useWorkflowCanvasInteraction.ts`, `studio/canvas/WorkflowCanvasEdgeLayer.tsx`, `studio/canvas/WorkflowCanvasNodeCard.tsx`, `studio/canvas/WorkflowCanvas.tsx`, `studio/canvas/WorkflowInspectorConfigForms.tsx`, `studio/canvas/WorkflowInspector.tsx`, `studio/canvas/WorkflowHistoryView.tsx`, `studio/canvas/workflowCanvasBridge.test.tsx`. |
| **S5.4** | **15** | `packages/orcia-connectors/src/orcia_connectors/bounded_workflow_models.py`, `packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_engine.py`, `packages/orcia-core/src/orcia_core/workflows/_internal/_sql_workflow_v2_pending_query.py`, `apps/api/src/orcia_api/schemas/process_studio_v2.py`, `apps/api/src/orcia_api/routers/_workflows_pending_runs.py`, `apps/api/src/orcia_api/routers/workflows.py`, `tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py`, `packages/api-client/src/index.ts`, `apps/web/src/features/processes/ProcessesHubPage.tsx`, `useProcessesHubData.ts`, `ProcessesRunsTableView.tsx`, `ProcessCatalogTableView.tsx`, `LaunchProcessModal.tsx`, `CancelProcessModal.tsx`, `ProcessesHubPage.test.tsx`. |
| **S5.5** | **10** | `apps/api/src/orcia_api/routers/_workflows_run_metadata.py` (`PATCH /api/v1/runs/{run_id}/metadata`), `apps/api/src/orcia_api/routers/workflows.py`, `packages/api-client/src/index.ts`, `apps/web/src/features/processes/execution/ProcessRunExecutionHeader.tsx`, `ProcessRunLaunchMetadataCard.tsx`, `ProcessRunGraphMonitorPane.tsx`, `ProcessRunFocusReviewPage.tsx`, `useInteractiveProcessRunController.ts`, backend metadata unit test, frontend hybrid review unit test. |

---

## 5. Verification Gates Across Epic 5

- **Baseline before `S5.2`:** Playwright specs `11, 12, 19, 29, 30` verified green (`INV-7`), plus owner sign-off on this ADR (`E05-REQ-01`).
- **Every story `S5.2`–`S5.5`:** Zero `lucide-react`, zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, bilingual FR/EN keys in `process_studio_2d_labels.ts`, every touched file `<= 400` L, `<= 15` files/story, `agent_check.py close-story`.
- **Epic 5 exit (`S5.5`):** `pnpm site:sync && pnpm site:check`, `agent_check.py gate --profile pre-merge`, Playwright specs `11, 12, 19, 29, 30`, merge to `main`, then post-merge `--ds-only` sync to `../ORCIA-DS` (`INV-6`).
