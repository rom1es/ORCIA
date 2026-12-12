# Story 3.1 — Workflow-as-Code YAML/JSON (`SUB_WORKFLOW <= 3` & Criticality), Multi-Audience Artifact Templates, `Intention -> Code` Discipline & Recursive `run-lock.json` Pinning

- **Date**: 2026-10-27
- **Story / Sprint Key**: `3-1-workflow-as-code-yaml-json-gabarits-d-artefact-multi-audienc` (`Epic 3`)
- **Author / Context**: Deterministic validation of *Workflow-as-Code* YAML/JSON manifests with exact line numbers (`FR-11`), criticality classification and execution regimes (`FR-29`, `AD-18`), cycle-free fractal nesting of sub-workflows up to `nesting_depth <= 3` (`FR-30`, `AD-18`), `Intention -> Code` discipline vs. `mode: brownfield_bootstrap` (`FR-13`), dual compiler for Multi-Audience Artifact Templates (`FR-12`), and recursive cryptographic `run-lock.json` pinning (`FR-15`, `AD-5`, `AD-14`).
- **Associated Commits**: `In progress (Story 3.1)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- In ORCIA, engineering and business processes now combine interactive steps (`INTERACTIVE_COACHING`), background executions (`BACKGROUND_FAST_PATH`), and autonomous contract-bound executions (`AUTONOMOUS_CONTRACT`), as well as composite `SUB_WORKFLOW` steps invocable up to a maximum depth of `3` (`AD-18`, `FR-29`, `FR-30`).
- Without strict static validation when registering a YAML/JSON manifest:
  1. A critical workflow (`HIGH_CRITICAL`) could be misconfigured into full autonomy without a human Gate (`ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE`).
  2. A software engineering workflow could modify code without a prior validated intention-declaration step (`ERR_INTENTION_BEFORE_CODE_REQUIRED`) or perform ad-hoc reverse documentation without declaring `mode: brownfield_bootstrap`.
  3. Nested sub-workflows could form a cycle (`A -> B -> A`) or exceed the maximum depth of `3` (`ERR_SUB_WORKFLOW_CYCLE_DETECTED`, `ERR_SUB_WORKFLOW_MAX_DEPTH_EXCEEDED`).
- Furthermore, instantiating a `Workflow Run` must immutably freeze in `run_lock_manifests` (`run-lock.json`) not only the sources (`git://`, `confluence://`, `jira://`, `db://`, `nexus://`) and the 4 override layers (`Base -> Team -> Workspace -> User`), but also the `kb_snapshot_hash` and the recursive tree of sub-workflows (`sub_workflow_locks`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `FourLayerOverrideMerger` (`packages/orcia-core/src/orcia_core/catalog/override_merger.py`): `risk: LOW`, `5` callers (`catalog/service.py`, `catalog/bmad_adapter.py`, `bootstrap/engine.py`).
  - `RunLockManifest` & `WorkflowDefinitionEntity` (`packages/orcia-core/src/orcia_core/catalog/models.py`): `risk: MEDIUM`, `11` dependent files. To preserve 100% backward compatibility with Epic 1 and Epic 2 tests, the new fields on `RunLockManifest` (`kb_snapshot_hash`, `sub_workflow_locks`) and `WorkflowDefinitionEntity` (`criticality`, `execution_regime`, `tie_break_policy`, `workflow_mode`) use backward-compatible default values.
  - `OntologyHierarchyResolver` (`packages/orcia-core/src/orcia_core/ontology/resolver.py`): `risk: LOW`, directly reused by the Multi-Audience Artifact Template compiler to type the formal JSON Schema from resolved concepts across the 4 Ontology levels (`AD-7`, `FR-12`).
- **Exploration & Key Figures (Database / Containers / Benchmark)**:
  - Alembic revisions `0001` through `0009` are in place. The `workflow_definitions` table was created in `0003_story_1_3`: revision `0010_story_3_1` extends it (`ALTER TABLE workflow_definitions ADD COLUMN ...`) with `criticality`, `execution_regime`, `tie_break_policy`, and `workflow_mode`, and creates the 3 new tables `workflow_triggers`, `workflow_runs` (with constraints `CHECK (nesting_depth >= 0 AND nesting_depth <= 3)` and `UNIQUE (trigger_id, trigger_idempotency_key)`), and `run_lock_manifests`.
- **Refactoring & Emerging Technical Debt Mitigation Opportunities**:
  - Direct reuse of `FourLayerOverrideMerger`, `FederatedUriResolver` (`cas/<sha256>`), and `OntologyHierarchyResolver` with zero duplication.
  - Strict modular split of `packages/orcia-core/src/orcia_core/orchestration/` into 4 specialized files (`< 300 lines` each): `models.py`, `yaml_validator.py`, `template_compiler.py`, `run_lock_service.py`.
  - Extraction of the `WorkflowStudioSection.tsx` UI component into `@orcia/ui` to keep `CatalogExplorerPanel.tsx` under 350 lines.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- `infra/migrations/versions/0010_story_3_1_workflow_runs_triggers_and_run_lock.py`:
  - Extension of `workflow_definitions`: addition of columns `criticality` (`LOW_NON_CRITICAL | STANDARD | HIGH_CRITICAL`), `execution_regime` (`INTERACTIVE_COACHING | BACKGROUND_FAST_PATH | AUTONOMOUS_CONTRACT`), `tie_break_policy` (`ONTOLOGY_AXIOM_FIRST | DEFER_AND_CONTINUE_WITH_ASSUMPTION | PAUSE_AND_ESCALATE`), and `workflow_mode` (`standard | brownfield_bootstrap`).
  - Creation of `workflow_triggers` (`UUIDv7` PK, `trigger_type`, `cron_expr`, `webhook_secret_vault_ref`, `event_filter_jsonb`, `cooldown_window_seconds`, `service_principal_id`, `max_runs_per_hour`, `max_daily_cost_usd`, `max_consecutive_failures`, `post_hoc_sampling_rate`, `contract_signature_id`, `status`).
  - Creation of `workflow_runs` (`UUIDv7` PK, `parent_run_id`, `parent_step_execution_id`, `root_run_id`, `nesting_depth CHECK (nesting_depth >= 0 AND nesting_depth <= 3)`, `execution_regime`, `criticality`, `trigger_id`, `trigger_idempotency_key`, `UNIQUE (trigger_id, trigger_idempotency_key)`).
  - Creation of `run_lock_manifests` (`run_id` PK/FK to `workflow_runs(id)`, `manifest_jsonb`, `overrides_sha256`, `kb_snapshot_hash`, `manifest_sha256`, `locked_at`).
  - Full reversibility verified via `downgrade()` and `upgrade()` on PostgreSQL 18 (`testcontainers`).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- `packages/orcia-core/src/orcia_core/orchestration/models.py`:
  - Immutable `@dataclass(frozen=True, slots=True)` models: `WorkflowStepSpec`, `WorkflowAsCodeDefinition`, `WorkflowValidationFinding`, `WorkflowValidationReport`, `ArtifactTemplateSectionSpec`, `ArtifactTemplateDefinition`, `CompiledArtifactTemplate`, `SubWorkflowLockEntry`, `WorkflowRunEntity`.
- `packages/orcia-core/src/orcia_core/orchestration/yaml_validator.py`:
  - Instrumented YAML/JSON parser (`yaml.SafeLoader` with exact line-number tracking per key/item) and DAG validator checking:
    1. Field syntax and types (`steps`, `step_type`, `criticality`, `execution_regime`, `tie_break_policy`, `max_agent_retries`).
    2. Prohibition of `criticality == "HIGH_CRITICAL"` with `execution_regime == "AUTONOMOUS_CONTRACT"` (`CriticalWorkflowRequiresHumanGateError`, `ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE`).
    3. `Intention -> Code` discipline (`FR-13`): any step with `writes_code=True` must have a DAG ancestor with `declares_intention=True` in `standard` mode (`IntentionBeforeCodeRequiredError`, `ERR_INTENTION_BEFORE_CODE_REQUIRED`), and any step with `reverse_doc_from_code=True` requires `mode: brownfield_bootstrap`.
    4. Cycle detection in the step DAG as well as in the `SUB_WORKFLOW` call graph (`SubWorkflowCycleDetectedError`, `ERR_SUB_WORKFLOW_CYCLE_DETECTED`) and enforcement of `nesting_depth <= 3` (`SubWorkflowMaxDepthExceededError`, `ERR_SUB_WORKFLOW_MAX_DEPTH_EXCEEDED`).
- `packages/orcia-core/src/orcia_core/orchestration/template_compiler.py`:
  - `MultiAudienceTemplateCompiler` simultaneously compiling:
    1. The Markdown document view for the human Canvas (deterministic `{{ variable }}` interpolation, `human_authored_required` section markers, and cognitive chunking $\le 800$ words).
    2. The formal JSON Schema contract (Draft 2020-12) enriched with `expected_schema` schemas and active Ontology concept definitions (`ResolvedOntologySnapshot`).
- `packages/orcia-core/src/orcia_core/orchestration/run_lock_service.py`:
  - `WorkflowOrchestrationSetupService` orchestrating validated manifest registration, template compilation, and `Workflow Run` instantiation with recursive resolution of `sub_workflow_locks`, `kb_snapshot_hash` computation, and persistence of the immutable `RunLockManifest`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/orchestration.py`:
  - `GET /api/v1/orchestration/state`: consolidated state of declarative workflows, multi-audience templates, and pinned runs.
  - `POST /api/v1/orchestration/workflows/validate`: validation of a YAML/JSON manifest with a detailed line-by-line report.
  - `POST /api/v1/orchestration/workflows/register`: registration of a validated workflow (`ScopeAccessGuard` rejecting `OBSERVER` with `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`).
  - `POST /api/v1/orchestration/templates/compile`: dual compilation of a multi-audience artifact template.
  - `POST /api/v1/orchestration/runs/instantiate`: instantiation of a `Workflow Run` and generation of recursive `run-lock.json`.
- `packages/api-client/`:
  - Regeneration of the OpenAPI 3.1 TypeScript SDK (`0-diff` verified).

### 2.4 User Interface & Experience (`apps/web/`)
- `packages/ui/src/shell/WorkflowStudioSection.tsx` & `packages/ui/src/shell/CatalogExplorerPanel.tsx`:
  - Addition of the Workflow-as-Code Studio section (`workflow-studio-section`), the Multi-Audience Template preview (`multi-audience-template-preview`: Human Markdown View / Agent JSON Schema View toggle), and the recursive `sub_workflow_locks` tree in the `run-lock.json` inspector, using Direction C CSS tokens (`tokens.css`) and `fr`/`en` i18n dictionaries exclusively.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary of Created and Modified Files

| File | Action | Role & Responsibility | Lines |
|---|---|---|---|
| `infra/migrations/versions/0010_story_3_1_workflow_runs_triggers_and_run_lock.py` | Created | Alembic migration (`0010_story_3_1`) adding `AD-18` columns to `workflow_definitions` and creating `workflow_triggers`, `workflow_runs`, and `run_lock_manifests`. | 183 |
| `packages/orcia-core/src/orcia_core/domain/exceptions.py` | Modified | Addition of RFC 9457 exceptions `CriticalWorkflowRequiresHumanGateError`, `IntentionBeforeCodeRequiredError`, `SubWorkflowMaxDepthExceededError`, `SubWorkflowCycleDetectedError`. | 298 |
| `packages/orcia-core/src/orcia_core/orchestration/models.py` | Created | Immutable orchestration domain models (`WorkflowAsCodeDefinition`, `SubWorkflowLockEntry`, `RecursiveRunLockManifest`, `WorkflowRunEntity`). | 296 |
| `packages/orcia-core/src/orcia_core/orchestration/yaml_loader.py` | Created | YAML/JSON loader preserving exact line numbers (`_LineTrackingLoader`) and step parser (`parse_single_step_spec`). | 237 |
| `packages/orcia-core/src/orcia_core/orchestration/yaml_validator.py` | Created | DAG validator (`WorkflowAsCodeValidator`) checking `HIGH_CRITICAL + AUTONOMOUS_CONTRACT`, `Intention -> Code`, and cycle-free `SUB_WORKFLOW <= 3`. | 452 |
| `packages/orcia-core/src/orcia_core/orchestration/template_compiler.py` | Created | Dual compiler (`MultiAudienceTemplateCompiler`) for Human Markdown + Ontology-typed JSON Schema Draft 2020-12. | 246 |
| `packages/orcia-core/src/orcia_core/orchestration/run_lock_service.py` | Created | Orchestration service (`WorkflowOrchestrationSetupService`) and recursive `run-lock.json` pinning. | 417 |
| `packages/orcia-core/src/orcia_core/orchestration/seeds.py` | Created | Canonical YAML manifests (depth 0, 1, and 2) and `build_default_orchestration_setup_service()` factory. | 201 |
| `packages/orcia-core/src/orcia_core/schemas/orchestration.py` | Created | Pydantic v2 OpenAPI 3.1 schemas for YAML validation, template compilation, and Run instantiation. | 212 |
| `apps/api/src/orcia_api/routers/orchestration.py` | Created | FastAPI `/api/v1/orchestration/*` router protected by `ScopeAccessGuard`. | 346 |
| `infra/scripts/maintenance/06_backfill_workflow_orchestration_and_locks.py` | Created | Idempotent maintenance script (`--dry-run` / `--apply`) for workflows, triggers, and recursive `run-lock.json`. | 253 |
| `packages/ui/src/shell/WorkflowStudioSection.tsx` | Created | Direction C UI component for Workflow-as-Code Studio, Multi-Audience Template, and `sub_workflow_locks`. | 231 |
| `packages/ui/src/__tests__/workflow-studio.test.tsx` | Created | Vitest unit tests for the `WorkflowStudioSection` component. | 87 |
| `tests/unit/test_workflow_as_code_and_run_lock.py` | Created | Unit and property-based (`hypothesis`) tests for Story 3.1. | 341 |
| `tests/integration/test_real_containers.py` | Modified | Real PostgreSQL 18 validation of migration `0010_story_3_1` and script `06_backfill_workflow_orchestration_and_locks.py`. | 348 |

### 3.2 Quality Metrics & 5-Layer Validation (`AD-17`)
- **Unit & property-based test coverage (`packages/orcia-core`)**: **`96.06 %`** (required threshold $\ge 90\%$, `50 passed` across the full suite including `testcontainers`).
- **Python static quality**: `.venv/bin/ruff check .` (`0 errors`), `.venv/bin/ruff format --check .` (`195 files formatted`), `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker` (`Success: no issues found in 79 source files`).
- **OpenAPI 3.1 Contract & TypeScript SDK**: `.venv/bin/python scripts/export_openapi.py --check` (`0-diff`).
- **TypeScript / UI Quality (`pnpm turbo run lint typecheck test`)**: `9/9 tasks successful` (`13 passed` in `@orcia/ui`, `6 passed` in `@orcia/api-client`, `6 passed` in `@orcia/web`).
- **Architecture Spine Lint**: `lint_spine.py` $\rightarrow$ `ok: true, total_findings: 0`.
- **Pre-commit graph analysis (`gitnexus_detect_changes`)**: `changed_files: 24`, `changed_count: 134`, `affected_count: 5`, `risk_level: medium` — all affected callers are covered and passing.
