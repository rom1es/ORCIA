# Epics 14 & 15 — Architectural Simplification of Packs/Connectors (`orcia-connectors` + Declarative `packs/`) & ORCIA Process Studio v2

- **Date**: 2026-11-08
- **Story / Sprint Key**: `epic-14` (`14-1`..`14-5` — ORCIA Process Studio v2, translating `specs/epic-09-process-studio`) & `epic-15` (`15-1`..`15-3` — Architectural Simplification of Packs & Connectors, translating `specs/epic-10-packs-simplification`)
- **Capability(ies)**: `CAP-054`, `CAP-055`, `CAP-056`, `CAP-083` (updated) + new capabilities `CAP-140` (`ORCIA Process Studio v2 — VSM Mapping, 5-Block Control-M Studio, 3x Auto-Heal Gates & 4-Action HITL Portal`) and `CAP-150` (`Unified Core/Connectors Architecture & 100% Declarative Packs`) — classification: `feature`
- **Author / Context**: Complete and ordered implementation of tasks `TASK-01` to `TASK-08` (`specs/epic-09-process-studio/03-antigravity-tasks-breakdown.md`), complying with the **7 Non-Negotiable Architectural Golden Rules** and the reference prototype `Workflow agentique 2 (1).html`.
- **Associated commits**: `pending`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Mapping into the Sprint numbering (`Epics 14 & 15`)**: Since Epics `9` and `10` are already occupied and completed in `docs/planning-artifacts/epics.md` and `docs/implementation-artifacts/sprint-status.yaml` (`Epic 9`: 4-Zone Direction C Shell, `Epic 10`: All-in-One My Assistant), the specifications `specs/epic-09-process-studio/` and `specs/epic-10-packs-simplification/` are integrated as **Epic 14 (ORCIA Process Studio v2)** and **Epic 15 (Architectural Simplification of Packs & Connectors)** in `epics.md`, `sprint-status.yaml`, and `capabilities.yaml`.
- **7 Non-Negotiable Architectural Golden Rules**:
  1. **Python Package Simplification (`packages/`)**: Only **2 backend Python packages** remain in `packages/`:
     - `packages/orcia-core`: absorbs `packages/orcia-kernel` into `orcia_core.kernel` (with a transitional compatibility alias of the `orcia_kernel` module pointing to `orcia_core.kernel`), manages DBOS, the Permission Broker, the 4 generic deterministic Gate runners, S3 Claim-Check storage (`ClaimCheckPointer`), and `DeclarativePackLoader`.
     - `packages/orcia-connectors`: consolidates all technical connectors (`atlassian_jira.py`, `atlassian_confluence.py`, `git_provider.py`, `sql_readonly.py`, `mcp_client_bridge.py`) behind the unified 4-method interface `OrciaConnectorProtocol` (`healthcheck`, `read`, `preview_write`, `execute_write`).
  2. **100% Declarative Packs (`packs/<domain>/`)**: Zero Python or React code inside a business Pack. Conversion of `packages/orcia-pack-sdlc` and `packages/orcia-pack-builder` into `packs/sdlc/` and `packs/orcia-docs/` (YAML + Markdown only), and permanent deletion of `packages/orcia-pack-sdlc/`, `packages/orcia-pack-builder/`, and `packages/orcia-kernel/`.
  3. **Zero Business Domain Leakage in `orcia-core`**: No keywords such as `jira`, `confluence`, `git`, `git_branch`, `prd`, `wsjf`, `rovo`, `copilot`, or `safe` in `packages/orcia-core` (verified by `tests/unit/core/test_core_domain_isolation.py`).
  4. **Separation of Value Stream (Macro-VSM) vs Bounded Unit Workflows**: The 11-step, 4-phase, 5-human-checkpoint, and 8-return-loop chain from the HTML POC (`Workflow agentique 2 (1).html`) is loaded from `packs/sdlc/workflows/vsm-portal-core-idea-to-prod.yaml` (`ValueStreamMapSpec`), and each tooled step points to a short, self-contained DBOS workflow (`wf-01-qualification-prd.yaml`, `wf-03-etude-architecture.yaml`, `wf-06-decoupe-us.yaml`, `wf-08-dev-external-gate.yaml`).
  5. **Zero "Orchestrator Agent" Reading the Chat (`ADR-01` & `ADR-02`)**: All transitions between sub-steps are driven by `DeterministicSubStepSpec` and DBOS signals (`DBOS.recv`).
  6. **Gates Pipeline (`ADR-06`)**: The 4 generic deterministic runners (`markdown_contract_runner`, `json_schema_runner`, `cli_sandbox_runner`, `catalog_invariant_runner`) always execute first with bounded auto-remediation (`max_self_heal_retries = 3`) before invoking probabilistic challenger/evaluator agents.
  7. **S3 Claim-Check & Cyclic Idempotency**: Any artifact or diff $> 4\text{ KB}$ is stored in SeaweedFS via `ClaimCheckPointer(s3_uri, sha256, byte_size)`. Every step idempotency key includes `:iter-{iteration}` (`f"{run_id}:{sub_step.id}:iter-{iteration}"`) to support return loops in `corrections` mode.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_impact`)**:
  - `OrciaDomainError` (`packages/orcia-kernel/src/orcia_kernel/errors.py`): `impactedCount = 62` (`55` direct callers in `Orchestration`, `4` in `Gates`, `risk: CRITICAL`).
  - `orcia_pack_sdlc` & `orcia_pack_builder`: `29` and `6` references in `apps/api/src/orcia_api/routers/pack_builder.py`, `jira_and_mcp.py`, `dependencies/core_and_lifespan.py`, and unit tests.
- **Regression-Free Migration Strategy (`orcia_kernel` $\rightarrow$ `orcia_core.kernel`)**:
  - Integrate `ids.py`, `enums.py`, `errors.py`, `events.py`, `ports.py`, `context_ports.py`, `connector_ports.py`, `secret_ports.py` into `packages/orcia-core/src/orcia_core/kernel/`.
  - Expose `orcia_kernel` from `packages/orcia-core/src/` (or alias `sys.modules["orcia_kernel"] = orcia_core.kernel` + update imports) while deleting `packages/orcia-kernel/` so that `packages/` only contains `orcia-core` and `orcia-connectors` on the Python side (alongside `ui` and `api-client` on the TypeScript side).
- **Purging Business Domain Leaks in `packages/orcia-core`**:
  - Clean up `permissions/seeds.py`, `permissions/__init__.py`, `permissions/errors.py`, `bootstrap/seeder.py`, `rag/`, `ontology/`, `orchestration/` to replace any mention of `jira`, `confluence`, `git`, `prd`, `wsjf`, `rovo`, `copilot`, `safe` with agnostic terms and schemas (`issue_tracker`, `knowledge_wiki`, `source_repo`, `work_item`, `priority_score`, `external_assistant`, `agile_framework`) or delegate them to `packages/orcia-connectors` and `packs/sdlc/`.

---

## 2. Implementation Plan (`TASK-01` to `TASK-08`)

### 2.1 Data Schema & Alembic Migrations (`TASK-02`)
- `infra/migrations/versions/0028_20261108_0910_declarative_packs_and_workflows_v2.py` (and alias `20261108_0910_declarative_packs_and_workflows_v2.py`):
  - Creation of tables `declarative_pack_bundles`, `vsm_definitions_v2`, `workflow_definitions_v2`, `workflow_runs_v2`, and `claim_check_artifacts` with `UUIDv7` primary keys, `SHA-256` digests, `iteration_index` counter, and full reversibility (`upgrade()` / `downgrade()`).

### 2.2 Hexagonal Business Core, Connectors, Declarative Packs & Workers (`TASK-01`, `TASK-02`, `TASK-03`, `TASK-04`, `TASK-05`)
- **`TASK-01` (`packages/orcia-connectors` & `orcia_core.kernel`)**:
  - `packages/orcia-connectors/pyproject.toml` & `src/orcia_connectors/protocol.py` (`OrciaConnectorProtocol`, `ConnectorHealthStatus`, `WritePreviewCard`, `SignedApprovalToken`, HMAC/SHA-256 verification from the *Permission Broker*).
  - Adapters in `packages/orcia-connectors/src/orcia_connectors/adapters/`: `atlassian_jira.py`, `atlassian_confluence.py`, `git_provider.py`, `sql_readonly.py`, `mcp_client_bridge.py` (+ Jira staging services migrated from `orcia-pack-sdlc`).
  - Merge of `orcia-kernel` into `packages/orcia-core/src/orcia_core/kernel/`.
  - Unit test: `tests/unit/connectors/test_connector_protocol_and_write_preview.py`.
- **`TASK-02` (`schemas_v2.py`, `claim_check.py`, `loader.py` & Core Isolation)**:
  - `packages/orcia-core/src/orcia_core/workflows/schemas_v2.py` (`ClaimCheckPointer`, `ValueStreamMapSpec`, `WorkflowDefinitionV2`, `DeterministicSubStepSpec`, `StepControlsPipeline`).
  - `packages/orcia-core/src/orcia_core/storage/claim_check.py` (`ClaimCheckStorageService` storing any artifact or diff $> 4\text{ KB}$ under `s3://orcia-artifacts/...` with `sha256` and `byte_size`).
  - `packages/orcia-core/src/orcia_core/packs/loader.py` (`DeclarativePackLoader` and `.zip` `PackExporter`).
  - Unit test: `tests/unit/core/test_core_domain_isolation.py`.
- **`TASK-03` (`packs/sdlc/`, `packs/orcia-docs/` & Removal of Legacy Packages)**:
  - `packs/sdlc/`: `pack.yaml`, `glossary.yaml`, `agents/*.md`, `skills/*.md`, `gates/*.{yaml,md}`, `workflows/vsm-portal-core-idea-to-prod.yaml` (faithful to `Workflow agentique 2 (1).html`), `wf-01-qualification-prd.yaml`, `wf-03-etude-architecture.yaml`, `wf-06-decoupe-us.yaml`, `wf-08-dev-external-gate.yaml`.
  - `packs/orcia-docs/`: `pack.yaml`, `glossary.yaml`, `agents/redacteur-documentation-orcia.md`, `skills/*.md`, `gates/*.yaml`, `workflows/*.yaml`.
  - Permanent deletion of `packages/orcia-pack-sdlc/`, `packages/orcia-pack-builder/`, and `packages/orcia-kernel/`.
  - Unit test: `tests/unit/packs/test_declarative_packs_loading.py`.
- **`TASK-04` (4 Generic Deterministic Runners & `GatePipelineExecutor`)**:
  - `packages/orcia-core/src/orcia_core/workflows/gates/runners.py` (`markdown_contract_runner`, `json_schema_runner`, `cli_sandbox_runner`, `catalog_invariant_runner`) and `pipeline.py` (`GatePipelineExecutor` with Fail-Fast, Auto-Heal bounded to `max_self_heal_retries = 3`, then invoking probabilistic Hunters only if `100 % NOMINAL`).
  - Unit test: `tests/unit/core/test_generic_gate_runners_and_auto_heal.py`.
- **`TASK-05` (`run_bounded_workflow_v2` DBOS & FastAPI Routes `workflows.py` / `packs.py`)**:
  - `apps/worker/src/orcia_worker/workflows/bounded_workflow_v2.py` (`run_bounded_workflow_v2` with keys `f"{run_id}:{sub_step.id}:iter-{iteration}"`, modes `NATIVE_ORCIA` and `EXTERNAL_DELEGATED_GATE`, HITL signals `APPROVE`, `AMEND_DIFF`, `REJECT_RETRY_SUBSTEP`, `REJECT_AND_LOOP`, `SUSPEND_SLA`).
  - Integration test: `tests/integration/api/test_dbos_return_loops_and_claim_check.py`.

### 2.3 Backend API Layer, Security & Contracts (`TASK-05`)
- `apps/api/src/orcia_api/routers/packs.py` & `apps/api/src/orcia_api/routers/workflows.py`:
  - `GET /api/v1/packs`, `POST /api/v1/packs/export/{workspace_id}`
  - `GET /api/v1/vsm`, `GET /api/v1/workflows/v2`, `PUT /api/v1/workflows/v2/{id}`, `POST /api/v1/workflows/v2/{id}/what-if`, `POST /api/v1/workflows/v2/{id}/runs`, `POST /api/v1/runs/{run_id}/hitl-signal`.

### 2.4 User Interface & Experience (`TASK-06`, `TASK-07`, `TASK-08`)
- **`TASK-06`**: `apps/web/src/features/settings/packs/PacksRegistryPage.tsx` (`/settings/packs`) & `apps/web/src/features/processes/ProcessesHubPage.tsx` (`/processes`).
- **`TASK-07`**: `apps/web/src/features/processes/vsm/ValueStreamMapView.tsx`, `ReturnLoopsSvgOverlay.tsx`, `StepDetailSheet.tsx` (`/processes/vsm/$vsmId`), faithfully reproducing `Workflow agentique 2 (1).html` (mode switcher `Aujourd'hui | Avec les agents | Comparer`, 4 phases, 11 steps, 5 gateway diamonds, 8 collision-free SVG return loops, 6-tab detail sheet, `P1..P3` opportunities drawer, `Présenter` mode).
- **`TASK-08`**: `apps/web/src/features/processes/studio/StudioCopilotSidebar.tsx`, `WorkflowFiveBlocksCanvas.tsx` (`/processes/studio/$workflowId`) & `apps/web/src/features/processes/execution/InteractiveRunDrawer.tsx` (4-action sovereign HITL Portal + `WritePreviewCard`).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit)**:
  - `tests/unit/connectors/test_connector_protocol_and_write_preview.py`
  - `tests/unit/core/test_core_domain_isolation.py`
  - `tests/unit/packs/test_declarative_packs_loading.py`
  - `tests/unit/core/test_generic_gate_runners_and_auto_heal.py`
- **Layer 1b (TS Unit/Component `Vitest`)**:
  - Tests for `PacksRegistryPage`, `ProcessesHubPage`, `ValueStreamMapView`, `WorkflowFiveBlocksCanvas`, `InteractiveRunDrawer`.
- **Layer 2 (Vertical Integration)**:
  - `tests/integration/api/test_dbos_return_loops_and_claim_check.py`.
- **Layer 3 (Contracts & Architecture)**:
  - `lint-imports`, `ruff check`, `mypy`, `pnpm lint`, `pnpm typecheck`, `pnpm site:check`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created, Modified & Deleted Files
| Task | Created / Modified / Deleted Files | Role & Responsibility |
| :--- | :--- | :--- |
| **`TASK-01`** | `packages/orcia-connectors/pyproject.toml`, `src/orcia_connectors/protocol.py`, `src/orcia_connectors/adapters/{atlassian_jira,atlassian_confluence,git_provider,sql_readonly,mcp_client_bridge}.py`, `packages/orcia-core/src/orcia_core/kernel/*` | Unified `orcia-connectors` package (4-method `OrciaConnectorProtocol` + `WritePreviewCard` / `SignedApprovalToken`) and merge of `orcia-kernel` into `orcia_core.kernel`. |
| **`TASK-02`** | `packages/orcia-core/src/orcia_core/workflows/schemas_v2.py`, `storage/claim_check.py`, `packs/loader.py`, `infra/migrations/versions/20261108_0910_declarative_packs_and_workflows_v2.py` | Agnostic `ValueStreamMapSpec` & `WorkflowDefinitionV2` schemas, S3 Claim-Check storage (`> 4 KB`), and `DeclarativePackLoader` + `.zip` `PackExporter`. |
| **`TASK-03`** | `packs/sdlc/**`, `packs/orcia-docs/**`, permanent deletion of `packages/orcia-pack-sdlc/`, `packages/orcia-pack-builder/`, `packages/orcia-kernel/` | 100% declarative conversion (YAML + Markdown) of the SDLC Pack (11 VSM steps + 4 bounded DBOS workflows extracted from `Workflow agentique 2 (1).html`) and ORCIA Documentation Pack. |
| **`TASK-04`** | `packages/orcia-core/src/orcia_core/workflows/gates/{runners.py,pipeline.py,__init__.py}` | 4 generic deterministic runners (`markdown_contract_runner`, `json_schema_runner`, `cli_sandbox_runner`, `catalog_invariant_runner`) + Fail-Fast / Auto-Heal pipeline (`max 3` retries) prior to challenger agents. |
| **`TASK-05`** | `apps/worker/src/orcia_worker/workflows/bounded_workflow_v2.py`, `apps/api/src/orcia_api/schemas/process_studio_v2.py`, `apps/api/src/orcia_api/routers/{packs.py,workflows.py}` | Bounded DBOS execution (`:iter-{iteration}`, `NATIVE_ORCIA` & `EXTERNAL_DELEGATED_GATE`), *What-If* simulation (`0` external writes), 4-action HITL signals, and FastAPI routes. |
| **`TASK-06`** | `apps/web/src/features/settings/packs/PacksRegistryPage.tsx`, `apps/web/src/features/processes/ProcessesHubPage.tsx` | Declarative Packs registry (`/settings/packs`, MCP connector health + `.zip` export) and Processes Hub (`/processes`, separating Macro-VSM from DBOS unit workflows). |
| **`TASK-07`** | `apps/web/src/features/processes/vsm/{ValueStreamMapView.tsx,ReturnLoopsSvgOverlay.tsx,StepDetailSheet.tsx}` | Interactive 11-step VSM mapping (`/processes/vsm/$vsmId`), 3-mode switcher (`Aujourd'hui | Avec les agents | Comparer`), 12 collision-free SVG return loops, 6-tab detail sheet, `P1..P3` opportunities drawer, and `Présenter` mode. |
| **`TASK-08`** | `apps/web/src/features/processes/studio/{WorkflowFiveBlocksCanvas.tsx,StudioCopilotSidebar.tsx}`, `apps/web/src/features/processes/execution/InteractiveRunDrawer.tsx` | 5-Block Control-M Studio (`/processes/studio/$workflowId`), `-draft` auto-fork surviving `F5`, Copilot `[+]`, and 4-sovereign-action HITL arbitration drawer over S3 Diff. |

### 3.2 Validation of the 7 Golden Rules & Test Pyramid (`AD-17`)
- **`TASK-01`**: `pytest tests/unit/connectors/test_connector_protocol_and_write_preview.py` $\rightarrow$ **`3 passed`**.
- **`TASK-02`**: `pytest tests/unit/core/test_core_domain_isolation.py` $\rightarrow$ **`4 passed`** (`0` SDLC business keyword in `orcia-core`).
- **`TASK-03`**: `pytest tests/unit/packs/test_declarative_packs_loading.py` $\rightarrow$ **`3 passed`** (`0` `.py`/`.ts`/`.tsx` files in `packs/`, only `orcia-core` and `orcia-connectors` on the Python side inside `packages/`).
- **`TASK-04`**: `pytest tests/unit/core/test_generic_gate_runners_and_auto_heal.py` $\rightarrow$ **`3 passed`**.
- **`TASK-05`**: `pytest tests/integration/api/test_dbos_return_loops_and_claim_check.py` $\rightarrow$ **`4 passed`**.
- **`TASK-06` to `TASK-08`**: `vitest run src/__tests__/epics-14-15-process-studio-v2-and-declarative-packs.test.tsx` $\rightarrow$ **`3 passed`** + `design-system-look-and-feel-isolation.test.tsx` (**`4 passed`**) + `zero-dead-buttons-and-silent-catches-audit.test.tsx` (**`7 passed`**).
- **Quality & Typing**: `.venv/bin/ruff check` (**`All checks passed!`**), `pnpm lint` (**`3/3 passed`**), `pnpm typecheck` (**`3/3 passed`**).
