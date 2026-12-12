---
document_type: BACKEND_TECHNICAL_SPECIFICATION
epic_id: EPIC-09
version: "2.0.0"
target_packages:
  - "packages/orcia-core/src/orcia_core/workflows/"
  - "packages/orcia-pack-sdlc/src/orcia_pack_sdlc/seeds/"
  - "apps/api/src/orcia_api/routers/workflows.py"
  - "apps/worker/src/orcia_worker/executors/"
---

# Backend Architecture & Data Models (v2 Hardened)

This specification incorporates the 6 architectural trade-offs:
1. **Zero SDLC leakage in `packages/orcia-core`**: all Core schemas are 100% domain-agnostic.
2. **Separation of `ValueStreamMapSpec` (Macro Mapping) vs `WorkflowDefinitionV2` (Unit DBOS Workflow)**.
3. **Replacement of the LLM orchestrator with `DeterministicSubStep`** driven by DBOS.
4. **Explicit support for `ExecutionMode.NATIVE_ORCIA` and `ExecutionMode.EXTERNAL_DELEGATED_GATE`**.
5. **Strict enforcement of `ClaimCheckPointer` (SeaweedFS S3)** to forbid any payload $> 4\text{ KB}$ in PostgreSQL.
6. **Idempotency keys indexed by `(run_id, node_id, iteration_index)`** to support return loops without cache collisions.

---

## 1. Claim-Check Pointer & Agnostic Schemas (`packages/orcia-core/src/orcia_core/workflows/schemas_v2.py`)

```python
from enum import StrEnum
from typing import Any, Literal
from pydantic import BaseModel, Field


class WorkflowLifecycleStatus(StrEnum):
    DRAFT = "draft"
    VALIDATED_WHAT_IF = "validated_what_if"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class ExecutionMode(StrEnum):
    NATIVE_ORCIA = "native_orcia"  # Executed by apps/worker + LiteLLM + ORCIA Sandbox
    EXTERNAL_DELEGATED_GATE = (
        "external_delegated"  # Executed outside ORCIA (IDE/SaaS); ORCIA = Context MCP + Gatekeeper
    )


class EffortLevel(StrEnum):
    DEFAULT = "default"
    LOW = "low"  # Fast
    MEDIUM = "medium"  # Balanced
    HIGH = "high"  # Deep


class ControlMaturityStatus(StrEnum):
    IN_PLACE = "place"  # In place (blocking)
    TO_ADD = "ajouter"  # To add (non-blocking warning)
    HYPOTHESIS = "hypothese"  # Hypothesis to validate


class GateExecutionStrategy(StrEnum):
    FAIL_FAST = "fail_fast"  # Immediate stop on 1st KO (ADR-06)
    AGGREGATED_AUDIT = "aggregated_audit"  # Runs all and aggregates the impact matrix


class ClaimCheckPointer(BaseModel):
    """Immutable reference to a heavy artifact stored in SeaweedFS (S3) — ADR-02 / ADR-10."""

    s3_uri: str = Field(..., pattern=r"^s3://orcia-artifacts/.+$")
    sha256: str = Field(..., min_length=64, max_length=64)
    byte_size: int = Field(..., ge=0)
    mime_type: str = "text/markdown"


class ContractParameter(BaseModel):
    """Generic input parameter. Uses catalog_entity_type to check existence in the graph without SDLC coupling."""

    name: str = Field(..., pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$")
    label: str
    scalar_type: Literal["string", "integer", "boolean", "enum", "catalog_ref"] = "string"
    catalog_entity_uri_pattern: str | None = Field(
        default=None,
        description="E.g.: catalog://issue_tracker/work_item/{key} or catalog://hr_system/employee/{id}",
    )
    default_value: str | None = None
    required: bool = True


class WorkflowContract(BaseModel):
    parameters: list[ContractParameter] = Field(default_factory=list)
    required_markdown_sections: list[str] = Field(default_factory=list)
    output_schema_uri: str | None = Field(
        default=None, description="E.g.: pack://sdlc/schemas/architecture-study-v1.json"
    )


class DeterministicControlSpec(BaseModel):
    id: str
    name: str
    short_label: str
    status: ControlMaturityStatus = ControlMaturityStatus.IN_PLACE
    runner_plugin_id: str = Field(
        ..., description="Runner ID in the Pack Registry or Core Sandbox"
    )
    verifies_description: str
    on_ko_behavior: str
    max_self_heal_retries: int = Field(default=3, ge=0, le=5)
    config: dict[str, Any] = Field(default_factory=dict)


class NonDeterministicControlSpec(BaseModel):
    id: str
    name: str
    short_label: str
    status: ControlMaturityStatus = ControlMaturityStatus.IN_PLACE
    evaluator_type: Literal["adversarial_agent", "custom_agent_evaluator", "self_check"]
    agent_ref: str = Field(..., description="Agent reference in the Pack Registry")
    model_override: str | None = Field(
        default=None, description="Recommended: distinct model family from the producer"
    )
    risk_threshold: float = Field(default=0.70, ge=0.0, le=1.0)
    verifies_description: str
    hypothesis_note: str | None = None
    on_ko_behavior: str


class StepControlsPipeline(BaseModel):
    delegated_to_step_num: str | None = None
    delegation_note: str | None = None
    strategy: GateExecutionStrategy = GateExecutionStrategy.FAIL_FAST
    sandbox_dry_run: bool = True
    deterministic: list[DeterministicControlSpec] = Field(default_factory=list)
    non_deterministic: list[NonDeterministicControlSpec] = Field(default_factory=list)


class DeterministicSubStepSpec(BaseModel):
    """Sub-step orchestrated by DBOS (replaces the Orchestrator Agent reading chat anti-pattern)."""

    id: str
    name: str
    short_label: str
    enabled: bool = True  # False => SKIPPED by DBOS
    step_executor_type: Literal["agent_executor", "program_executor"] = "agent_executor"
    trigger_condition_label: str
    role_description: str
    instruction_prompt_or_ref: str
    toolbox_mcp_permissions: list[dict[str, str]] = Field(default_factory=list)
    skill_refs: list[str] = Field(default_factory=list)
    output_description: str
    # Transition lock managed by the DBOS state machine
    requires_human_checkpoint: bool = True
    checkpoint_label: str = Field(..., description="E.g.: Qualification Validation")
    approver_rbac_role: str = Field(default="workspace:member")
    write_preview_required: bool = Field(
        default=False,
        description="If True, Permission Broker blocks any MCP write until human preview validation",
    )


class WorkflowDefinitionV2(BaseModel):
    """Unit bounded executable workflow under DBOS (attachable to a VSM step)."""

    id: str
    slug: str
    title: str
    version: str = "1.0.0"
    status: WorkflowLifecycleStatus = WorkflowLifecycleStatus.DRAFT
    pack_id: str
    execution_mode: ExecutionMode = ExecutionMode.NATIVE_ORCIA
    external_tool_label: str | None = Field(
        default=None,
        description="Informational if EXTERNAL_DELEGATED_GATE (e.g.: IDE / external SaaS)",
    )
    external_completion_event: str | None = Field(
        default=None,
        description="Outbox event triggering the Gates airlock on external tool output",
    )
    model_override: str = "team_default"
    effort: EffortLevel = EffortLevel.DEFAULT
    global_system_prompt_or_ref: str | None = None
    guardrails: list[str] = Field(default_factory=list)
    knowledge_feedback_target_agent: str | None = None
    contract: WorkflowContract = Field(default_factory=WorkflowContract)
    sub_steps: list[DeterministicSubStepSpec] = Field(default_factory=list)
    controls: StepControlsPipeline = Field(default_factory=StepControlsPipeline)
```

---

## 2. Macro-VSM Value Stream Schema (`ValueStreamMapSpec`)

This second schema models the end-to-end mapping (the 4 phases, 11 steps, 5 passage points, and return loops from the POC) and binds each tooled step to its unit `workflow_definition_id`:

```python
class ReturnLoopSpec(BaseModel):
    target_step_num: str
    is_primary: bool = False
    when_condition: str
    remarks_carried: str | None = None
    behavior_actuel: str | None = None
    behavior_ia: str | None = None
    reentry_mode: str = "corrections"
    target_sub_step_id: str | None = None


class VsmStepNodeSpec(BaseModel):
    node_type: Literal["step"] = "step"
    num: str
    phase_id: str
    title: str
    badge_label: str | None = None
    opportunity_codes: list[str] = Field(default_factory=list)
    # Link to the bounded executable Workflow (None if 100% manual step such as 05, 07, 11)
    linked_workflow_id: str | None = None
    input_actuel: str
    input_ia: str
    output_actuel: str
    output_ia: str
    output_ia_short: str | None = None
    actor_actuel: str
    actor_ia: str
    actor_ia_short: str | None = None
    human_co_author: str | None = None
    tools_actuel: list[str] = Field(default_factory=list)
    tools_ia: list[str] = Field(default_factory=list)
    validation_actuel: str
    validation_ia: str
    validation_ia_short: str | None = None
    humans_actuel: list[dict[str, str]] = Field(default_factory=list)
    humans_ia: list[dict[str, str]] = Field(default_factory=list)
    interactions_note: str | None = None
    interactions_actuel: list[dict[str, str]] = Field(default_factory=list)
    interactions_ia: list[dict[str, str]] = Field(default_factory=list)
    detail_markdown: str = ""


class VsmPassageNodeSpec(BaseModel):
    node_type: Literal["passage"] = "passage"
    id: str
    phase_id: str
    short_title: str
    title: str
    description: str
    approver_rbac_roles: list[str] = Field(default_factory=list)
    sla_timeout_hours: int = 72
    human_mandatory_rationale: str
    ai_assistable_scope: str
    delegable_long_term: str
    note: str | None = None
    return_loops: list[ReturnLoopSpec] = Field(default_factory=list)


class ValueStreamMapSpec(BaseModel):
    id: str
    slug: str
    title: str
    subtitle: str
    source_note: str
    guiding_principle: str
    pack_id: str
    phases: list[dict[str, str]]
    opportunities: dict[str, dict[str, str]] = Field(default_factory=dict)
    nodes: list[VsmStepNodeSpec | VsmPassageNodeSpec]
```

---

## 3. Durable DBOS Orchestration with S3 Claim-Check & Iteration Counter (`apps/worker`)

```python
@DBOS.workflow()
def run_bounded_workflow_v2(
    run_id: str,
    workflow_def: WorkflowDefinitionV2,
    inputs: dict[str, Any],
    initial_iteration: int = 0,
    reentry_remarks: str | None = None,
    start_sub_step_id: str | None = None,
) -> ClaimCheckPointer:
    """Executes a unit bounded workflow under DBOS strictly following ADR-01, ADR-02, ADR-04, and ADR-06."""
    validate_contract_inputs_step(run_id, workflow_def.contract, inputs)

    iteration = initial_iteration
    current_artifact_ptr: ClaimCheckPointer | None = None
    sub_steps = [s for s in workflow_def.sub_steps if s.enabled]

    idx = 0
    if start_sub_step_id:
        idx = next((i for i, s in enumerate(sub_steps) if s.id == start_sub_step_id), 0)

    while idx < len(sub_steps):
        sub_step = sub_steps[idx]
        # Idempotency key including iteration to avoid cache collision during a return loop
        step_execution_key = f"{run_id}:{sub_step.id}:iter-{iteration}"

        if workflow_def.execution_mode == ExecutionMode.NATIVE_ORCIA:
            current_artifact_ptr = execute_native_sub_step_with_claim_check(
                idempotency_key=step_execution_key,
                sub_step=sub_step,
                inputs=inputs,
                previous_ptr=current_artifact_ptr,
                reentry_remarks=reentry_remarks,
            )
        else:
            # EXTERNAL_DELEGATED_GATE mode: publishes MCP context and awaits external deliverable (PR / Doc)
            prepare_external_context_bundle_step(
                step_execution_key, sub_step, inputs, current_artifact_ptr
            )
            ext_event = DBOS.recv(
                topic=f"external_artifact:{run_id}:{sub_step.id}", timeout_seconds=604800
            )
            current_artifact_ptr = ClaimCheckPointer.model_validate(ext_event["artifact_pointer"])

        # Inter-sub-step human validation milestone (managed by DBOS, never by the LLM prompt)
        if sub_step.requires_human_checkpoint:
            signal = DBOS.recv(
                topic=f"sub_step_checkpoint:{run_id}:{sub_step.id}", timeout_seconds=259200
            )
            if signal["action"] == "AMEND_DIFF":
                # Human amendment has already been written to SeaweedFS by the API with a new SHA-256
                current_artifact_ptr = ClaimCheckPointer.model_validate(signal["amended_pointer"])
                idx += 1
            elif signal["action"] == "REJECT_RETRY_SUBSTEP":
                iteration += 1
                reentry_remarks = signal["remarks"]
                continue  # Re-executes the current sub-step with a new step_execution_key
            elif signal["action"] == "APPROVE":
                reentry_remarks = None
                idx += 1
        else:
            idx += 1

    # Final Gates pipeline on the produced artifact (Deterministic Auto-Heal 3x -> Non-Deterministic)
    gate_report_ptr, requires_anchor = run_gates_pipeline_with_self_heal(
        run_id=run_id,
        iteration=iteration,
        workflow_def=workflow_def,
        artifact_ptr=current_artifact_ptr,
    )

    if requires_anchor:
        anchor_decision = DBOS.recv(topic=f"anchor_card:{run_id}", timeout_seconds=259200)
        if anchor_decision["action"] == "AMEND_DIFF":
            current_artifact_ptr = ClaimCheckPointer.model_validate(
                anchor_decision["amended_pointer"]
            )
        elif anchor_decision["action"] == "REJECT_AND_LOOP":
            iteration += 1
            reentry_remarks = anchor_decision["remarks"]
            target_sub = anchor_decision.get("target_sub_step_id") or sub_steps[0].id
            return run_bounded_workflow_v2(
                run_id=run_id,
                workflow_def=workflow_def,
                inputs=inputs,
                initial_iteration=iteration,
                reentry_remarks=reentry_remarks,
                start_sub_step_id=target_sub,
            )

    return current_artifact_ptr
```

---


---
document_type: BACKEND_TECHNICAL_SPECIFICATION
epic_id: EPIC-09_AND_EPIC-10
version: "3.0.0"
target_packages:
  - "packages/orcia-core/src/orcia_core/"
  - "packages/orcia-connectors/src/orcia_connectors/"
  - "packs/sdlc/"
  - "packs/orcia-docs/"
  - "apps/api/src/orcia_api/routers/"
  - "apps/worker/src/orcia_worker/"
---

# Unified Backend Architecture (v3) — Core, Connectors & Declarative Packs

This specification consolidates the trade-offs of **Epics 9 and 10** around a simplified 3-pillar architecture:
1. **`packages/orcia-core`**: Durable DBOS execution engine, `ClaimCheckPointer` storage (SeaweedFS S3), *Permission Broker*, the **4 generic deterministic Gate runners**, and the **`DeclarativePackLoader`**.
2. **`packages/orcia-connectors`**: Single library for all IS connectors and MCP clients (Jira, Confluence, Git, SQL) adhering to the strict 4-method contract (`healthcheck`, `read`, `preview_write`, `execute_write`).
3. **`packs/<domain>/`**: **100% declarative business bundles (YAML + Markdown, zero Python/React code)** located at the monorepo root (`packs/sdlc/`, `packs/orcia-docs/`), permanently replacing `packages/orcia-pack-sdlc` and `packages/orcia-pack-builder`.

---

## 1. Unified Connector Contract (`packages/orcia-connectors/src/orcia_connectors/protocol.py`)

All enterprise connectors reside in `packages/orcia-connectors` and implement this single protocol governed by the *Permission Broker*:

```python
from typing import Any, Protocol, runtime_checkable
from pydantic import BaseModel, Field


class ConnectorHealthStatus(BaseModel):
    connector_type: str = Field(..., description="E.g.: mcp:atlassian-jira, mcp:git-provider")
    ok: bool
    latency_ms: int
    error_message: str | None = None


class WritePreviewCard(BaseModel):
    """Preview card returned prior to any external write (Write-Preview Gate)."""
    preview_id: str
    connector_type: str
    target_resource_uri: str
    action_summary: str
    diff_or_payload_preview: dict[str, Any]
     payload_sha256: str


class SignedApprovalToken(BaseModel):
    """Token issued by the Permission Broker after human validation of the WritePreviewCard."""
    preview_id: str
    approver_user_id: str
    approved_at_utc: str
    payload_sha256: str
    broker_signature: str


@runtime_checkable
class OrciaConnectorProtocol(Protocol):
    connector_type: str

    async def healthcheck(self) -> ConnectorHealthStatus:
        """Verifies network connectivity, mTLS certificates, and token validity."""
        ...

    async def read(self, resource_uri: str, query: dict[str, Any] | None = None) -> dict[str, Any]:
        """Read-only access (ticket, page, Git file, JQL/CQL/SQL query)."""
        ...

    async def preview_write(self, action: str, payload: dict[str, Any]) -> WritePreviewCard:
        """Simulates and prepares the write without modifying the external tool."""
        ...

    async def execute_write(
        self, approval_token: SignedApprovalToken, action: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Executes the external write only if the Permission Broker signature matches the SHA-256."""
        ...
```

---

## 2. The 4 Generic Deterministic Runners (`packages/orcia-core/src/orcia_core/workflows/gates/runners.py`)

To keep Packs 100% declarative (YAML + Markdown), `orcia-core` provides **4 generic deterministic runners** configurable in YAML from any `packs/<domain>/gates/*.yaml` file:

| Runner ID (`runner_plugin_id`) | Role & Sandbox Checks Performed | Expected YAML Parameters (`config`) |
| :--- | :--- | :--- |
| **`markdown_contract_runner`** | Verifies the presence of required Markdown sections, min/max length per section/field, syntactic validity of Mermaid blocks, and absence of forbidden markers or PII. | `required_headings: list[str]`, `min_chars_per_section: int`, `require_mermaid_blocks: bool`, `forbid_patterns: list[str]` |
| **`json_schema_runner`** | Validates structured output of a step or tool against a Pack JSON Schema / OpenAPI schema. | `schema_path: str`, `strict_additional_properties: bool` |
| **`cli_sandbox_runner`** | Runs an isolated network-free deterministic command inside `infra/sandbox` (`ruff`, `spectral`, `pytest`, `oas-diff`). | `command: list[str]`, `expected_exit_code: int`, `timeout_seconds: int` |
| **`catalog_invariant_runner`** | Verifies in PostgreSQL that all URIs cited by the agent (`catalog://...`) actually exist and comply with C0–C2 classification. | `allowed_classifications: list[str]`, `require_existing_entities: bool` |

---

## 3. Declarative Pack Loader (`packages/orcia-core/src/orcia_core/packs/loader.py`)

```python
from pathlib import Path
import hashlib
import yaml
from pydantic import BaseModel, Field
from orcia_core.workflows.schemas_v2 import ValueStreamMapSpec, WorkflowDefinitionV2


class RequiredConnectorSpec(BaseModel):
    connector_type: str = Field(..., description="E.g.: mcp:atlassian-jira")
    required_scopes: list[str] = Field(default_factory=lambda: ["read"])
    used_for: str


class QuickActionSpec(BaseModel):
    id: str
    label: str
    target_workflow_slug: str
    icon: str = "play"


class DeclarativePackManifest(BaseModel):
    """Schema for packs/<pack_id>/pack.yaml (100% declarative)."""

    id: str
    slug: str
    name: str
    version: str
    description: str
    rbac_namespace: str = Field(..., description="E.g.: sdlc, hr, finance, docs")
    required_connectors: list[RequiredConnectorSpec] = Field(default_factory=list)
    quick_actions: list[QuickActionSpec] = Field(default_factory=list)


class LoadedPackBundle(BaseModel):
    manifest: DeclarativePackManifest
    bundle_sha256: str
    glossary: dict[str, Any]
    agents_markdown: dict[str, str]
    skills_markdown: dict[str, str]
    gates_specs: dict[str, Any]
    vsm_specs: list[ValueStreamMapSpec]
    workflows: list[WorkflowDefinitionV2]


class DeclarativePackLoader:
    """Hot-loads `packs/<domain>/` directories without any dynamic Python imports."""

    def __init__(self, packs_root_dir: Path) -> None:
        self.packs_root_dir = packs_root_dir

    def load_all_packs(self) -> dict[str, LoadedPackBundle]:
        bundles: dict[str, LoadedPackBundle] = {}
        for pack_dir in sorted(self.packs_root_dir.iterdir()):
            manifest_path = pack_dir / "pack.yaml"
            if pack_dir.is_dir() and manifest_path.exists():
                bundle = self.load_single_pack(pack_dir)
                bundles[bundle.manifest.id] = bundle
        return bundles

    def load_single_pack(self, pack_dir: Path) -> LoadedPackBundle:
        manifest_raw = yaml.safe_load((pack_dir / "pack.yaml").read_text(encoding="utf-8"))
        manifest = DeclarativePackManifest.model_validate(manifest_raw)

        hasher = hashlib.sha256()
        for file_path in sorted(pack_dir.rglob("*")):
            if file_path.is_file():
                hasher.update(file_path.read_bytes())

        glossary = {}
        if (pack_dir / "glossary.yaml").exists():
            glossary = (
                yaml.safe_load((pack_dir / "glossary.yaml").read_text(encoding="utf-8")) or {}
            )

        agents_md = (
            {
                p.stem: p.read_text(encoding="utf-8")
                for p in sorted((pack_dir / "agents").glob("*.md"))
            }
            if (pack_dir / "agents").exists()
            else {}
        )

        skills_md = (
            {
                p.stem: p.read_text(encoding="utf-8")
                for p in sorted((pack_dir / "skills").glob("*.md"))
            }
            if (pack_dir / "skills").exists()
            else {}
        )

        gates_specs = (
            {
                p.stem: yaml.safe_load(p.read_text(encoding="utf-8"))
                if p.suffix == ".yaml"
                else p.read_text(encoding="utf-8")
                for p in sorted((pack_dir / "gates").glob("*"))
            }
            if (pack_dir / "gates").exists()
            else {}
        )

        vsm_specs: list[ValueStreamMapSpec] = []
        workflows: list[WorkflowDefinitionV2] = []
        if (pack_dir / "workflows").exists():
            for wf_file in sorted((pack_dir / "workflows").glob("*.yaml")):
                data = yaml.safe_load(wf_file.read_text(encoding="utf-8"))
                if wf_file.name.startswith("vsm-"):
                    vsm_specs.append(ValueStreamMapSpec.model_validate(data))
                else:
                    workflows.append(WorkflowDefinitionV2.model_validate(data))

        return LoadedPackBundle(
            manifest=manifest,
            bundle_sha256=hasher.hexdigest(),
            glossary=glossary,
            agents_markdown=agents_md,
            skills_markdown=skills_md,
            gates_specs=gates_specs,
            vsm_specs=vsm_specs,
            workflows=workflows,
        )
```

---

## 4. FastAPI Routes Table (`apps/api/src/orcia_api/routers/workflows.py` & `packs.py`)

| Method & Route | RBAC Permission | Description |
| :--- | :--- | :--- |
| `GET /api/v1/packs` | `workspace:read` | Lists Declarative Packs loaded from `packs/`, their `bundle_sha256`, and the `healthcheck()` status of their `required_connectors` via `orcia-connectors`. |
| `POST /api/v1/packs/export/{workspace_id}` | `admin:packs:manage` | Exports the Agents, Skills, Gates, and Workflows of the current space as a declarative `.zip` archive (`pack.yaml` + directories). |
| `GET /api/v1/vsm` | `workflows:read` | Lists the Value Stream Maps (`ValueStreamMapSpec`) of the active Pack. |
| `GET /api/v1/workflows/v2` | `workflows:read` | Lists unit executable Workflows (`WorkflowDefinitionV2`) with their sub-step and Gate counts. |
| `PUT /api/v1/workflows/v2/{id}` | `workflows:write` | Saves a draft (or automatically creates a `vX.Y.Z-draft` fork if the source workflow is `PUBLISHED`). |
| `POST /api/v1/workflows/v2/{id}/what-if` | `workflows:write` | Runs the workflow in the ephemeral Sandbox (zero `execute_write` on `orcia-connectors`) and returns the `ImpactAssessmentResult` matrix. |
| `POST /api/v1/workflows/v2/{id}/runs` | `workflows:trigger` | Starts a durable DBOS execution (`run_bounded_workflow_v2`) with `ClaimCheckPointer` storage in SeaweedFS. |
| `POST /api/v1/runs/{run_id}/hitl-signal` | Step role | Sends one of the human signals: questionnaire response, option choice, `WritePreviewCard` validation, or one of the 4 sovereign Anchor Card actions (`APPROVE`, `AMEND_DIFF`, `REJECT_AND_LOOP`, `SUSPEND_SLA`). |
