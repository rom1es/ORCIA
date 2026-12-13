---
document_type: ANTIGRAVITY_IMPLEMENTATION_TASKS
epic_id: EPIC-09_AND_EPIC-10
version: "3.0.0"
execution_engine: "Antigravity / bmad-build"
---

# Unified Task Execution Plan for Antigravity (v3)

This plan merges **package simplification (Epic 10)** and **Process Studio v2 (Epic 9)** into **8 ordered atomic tasks (`TASK-01` to `TASK-08`)** to prevent any throwaway work.

---

## TASK-01: Create `packages/orcia-connectors` & Merge `orcia-kernel` into `orcia-core`
* **Target:** `packages/orcia-connectors/`, `packages/orcia-core/`
* **Actions:**
  1. Create package `packages/orcia-connectors` (`pyproject.toml`, `src/orcia_connectors/protocol.py`) defining `OrciaConnectorProtocol` with the 4 mandatory methods: `healthcheck()`, `read()`, `preview_write()`, `execute_write()`.
  2. Move all technical connectors into `packages/orcia-connectors/src/orcia_connectors/adapters/`: `atlassian_jira.py`, `atlassian_confluence.py`, `git_provider.py`, `sql_readonly.py`, and `mcp_client_bridge.py`.
  3. Integrate the contents of `packages/orcia-kernel` into `packages/orcia-core/src/orcia_core/kernel/` and update imports so only 2 Python packages remain under `packages/`: `orcia-core` and `orcia-connectors`.
* **Mandatory tests:**
  * `tests/unit/connectors/test_connector_protocol_and_write_preview.py`: Verifies that no `execute_write()` call passes without a valid `SignedApprovalToken` from the *Permission Broker*.

---

## TASK-02: `DeclarativePackLoader`, S3 Claim-Check Storage & VSM/Workflow v2 Schemas in `orcia-core`
* **Target:** `packages/orcia-core/src/orcia_core/packs/`, `packages/orcia-core/src/orcia_core/workflows/`, `infra/migrations/`
* **Actions:**
  1. Create `packages/orcia-core/src/orcia_core/workflows/schemas_v2.py` containing `ClaimCheckPointer`, `ValueStreamMapSpec`, and `WorkflowDefinitionV2` (100% agnostic of the SDLC domain).
  2. Create `packages/orcia-core/src/orcia_core/storage/claim_check.py` to persist any deliverable or diff $> 4\text{ KB}$ in **SeaweedFS (S3)** with `SHA-256` digest.
  3. Create `packages/orcia-core/src/orcia_core/packs/loader.py` (`DeclarativePackLoader` and `PackExporter`) capable of hot-loading `packs/<domain>/` directories and exporting a workspace as a Pack `.zip` archive.
  4. Create Alembic migration `20261108_0910_declarative_packs_and_workflows_v2.py`.
* **Mandatory tests:**
  * `tests/unit/core/test_core_domain_isolation.py`: Verifies via AST/regex analysis that no file in `packages/orcia-core` contains the words `jira`, `confluence`, `git_branch`, `wsjf`, `rovo`, `copilot`, or `safe`.

---

## TASK-03: Create Declarative Packs `packs/sdlc/` and `packs/orcia-docs/` & Remove Legacy Packages
* **Target:** `packs/sdlc/`, `packs/orcia-docs/`, removal of `packages/orcia-pack-sdlc/` and `packages/orcia-pack-builder/`
* **Actions:**
  1. Create the declarative directory `packs/sdlc/` containing:
     * `pack.yaml` (declaring `required_connectors: ["mcp:atlassian-jira", "mcp:atlassian-confluence", "mcp:git-provider"]`).
     * `glossary.yaml` (business terms and ontological entities).
     * `agents/` (`orchestrateur-produit.md`, `crl-etude-archi.md`, `agent-us.md`, `crl-socle-generateur.md`).
     * `skills/` (`qualification-besoin.md`, `redaction-prd-wsjf.md`, `decoupe-us-invest.md`, `diagrammes-mermaid.md`).
     * `gates/` (`det-prd-fields.yaml`, `det-de-14-points.yaml`, `det-invest-dor.yaml`, `hunter-prd-challenger.md`, `hunter-archi-contradicteur.md`, `hunter-us-controller.md`).
     * `workflows/`:
       * `vsm-portal-core-idea-to-prod.yaml` (the complete Value Stream of 11 steps, 4 phases, 5 human passage points, 8 return loops, and opportunities `P1`, `P2`, `P3` extracted from `Workflow agentique 2.html`).
       * `wf-01-qualification-prd.yaml` (3 deterministic DBOS sub-steps).
       * `wf-03-etude-architecture.yaml` (4 deterministic DBOS sub-steps).
       * `wf-06-decoupe-us.yaml` (5 deterministic DBOS sub-steps).
       * `wf-08-dev-external-gate.yaml` (in `EXTERNAL_DELEGATED_GATE` mode).
  2. Create the declarative directory `packs/orcia-docs/` (replacing `orcia-pack-builder` for documentation generation with `@Redacteur-Documentation-Orcia`).
  3. Permanently delete `packages/orcia-pack-sdlc/`, `packages/orcia-pack-builder/`, and `packages/orcia-kernel/`, and update the root `pyproject.toml`.
* **Mandatory tests:**
  * `tests/unit/packs/test_declarative_packs_loading.py`: Verifies that `DeclarativePackLoader` loads `packs/sdlc/` and `packs/orcia-docs/` without error and validates 100% of Pydantic schemas.

---

## TASK-04: The 4 Generic Deterministic Gate Runners & Fail-Fast / Auto-Heal (3x) Pipeline
* **Target:** `packages/orcia-core/src/orcia_core/workflows/gates/`
* **Actions:**
  1. Implement the 4 generic runners in `orcia-core` (`markdown_contract_runner`, `json_schema_runner`, `cli_sandbox_runner`, `catalog_invariant_runner`).
  2. Implement `GatePipelineExecutor` enforcing prior inviolability (ADR-06): execute deterministic checks first, bounded auto-remediation loop (`max_self_heal_retries = 3`), then execute probabilistic checks (*Hunters*) only if deterministic checks are 100% `NOMINAL`.
* **Mandatory tests:** `tests/unit/core/test_generic_gate_runners_and_auto_heal.py`.

---

## TASK-05: DBOS Worker (`run_bounded_workflow_v2`), External Airlock Mode & FastAPI Routes
* **Target:** `apps/worker/src/orcia_worker/workflows/`, `apps/api/src/orcia_api/routers/`
* **Actions:**
  1. Implement the durable workflow `run_bounded_workflow_v2` using iteration-indexed idempotency keys `f"{run_id}:{sub_step.id}:iter-{iteration}"`.
  2. Handle both execution modes: `NATIVE_ORCIA` and `EXTERNAL_DELEGATED_GATE` (expose the MCP context bundle + await the external event to trigger the Gates airlock).
  3. Expose REST/SSE routes in `apps/api/src/orcia_api/routers/workflows.py` and `packs.py` (including `required_connectors` healthcheck and workspace export as Pack `.zip`).
* **Mandatory tests:** `tests/integration/api/test_dbos_return_loops_and_claim_check.py`.

---

## TASK-06: Frontend — Simplified `/settings/packs` Screen & "My Processes" Hub (`ProcessesHubPage`)
* **Target:** `apps/web/src/features/settings/packs/`, `apps/web/src/features/processes/`
* **Actions:**
  1. Create `PacksRegistryPage.tsx` (`/settings/packs`) displaying declarative Packs loaded from `packs/`, their object counts, real-time status of their required connectors (`orcia-connectors`), and the `📦 Export workspace as Pack` button.
  2. Create `ProcessesHubPage.tsx` (`/processes`) highlighting the **active Value Stream (Macro-VSM)** at the top and the grid of **Unit Executable Workflows** below.

---

## TASK-07: Frontend — Interactive Value Stream Map (`ValueStreamMapView`)
* **Target:** `apps/web/src/features/processes/vsm/`
* **Actions:**
  1. Create `ValueStreamMapView.tsx` faithfully reproducing the HTML POC experience: `Today | With agents | Compare` toggle, `01..04` phase strip, step cards, human passage diamonds, dynamic collision-free orange dashed SVG return loops (`ReturnLoopsSvgOverlay.tsx`), 6-tab modal sheet (`StepDetailSheet.tsx`), `P1..P3` opportunities drawer, and keyboard-navigable `Present` mode.

---

## TASK-08: Frontend — 5-Block Workflow Studio (Control-M), Copilot & 4-Action HITL Portal
* **Target:** `apps/web/src/features/processes/studio/`, `apps/web/src/features/processes/execution/`
* **Actions:**
  1. Create `StudioCopilotSidebar.tsx` (left design chat + clickable `[+]` suggestions for `Toolboxes MCP` from `orcia-connectors`, and `Skills` / `Gates` from `packs/<domain>/`).
  2. Create `WorkflowFiveBlocksCanvas.tsx` (the 5 connected Control-M-style blocks: `1. Triggers & Contract`, `2. Deterministic DBOS Sub-Step Sequence` with milestone diamonds and `Native ORCIA / External Airlock` toggle, `3. Toolbox MCP`, `4. Skills & Base`, `5. Gates Pipeline`).
  3. Create `InteractiveRunDrawer.tsx` for interactive execution, `WritePreviewCard` validation, and **Anchor Card** arbitration on S3 Diff with the 4 sovereign actions (`Accept`, `Amend Diff`, `Reject & Pick Return Loop`, `Suspend SLA`).
