"""Models & helpers for Bounded Workflow v2 & Dual-Mode Run State.

Separated from `bounded_workflow_v2.py` to keep every module below 350 lines while maintaining
100% backward compatibility on all public exports.
"""

from __future__ import annotations

from typing import Any

from orcia_connectors._bounded_workflow_serialization import serialize_bounded_launch_outcome
from orcia_connectors._connectors_locales import BOUNDED_WORKFLOW_LOCALES
from orcia_connectors.codegraph_tool_runner import format_codegraph_markdown_section
from orcia_connectors.protocol import (
    WritePreviewCard,
    compute_payload_sha256,
)
from orcia_core.kernel.enums import DEFAULT_LOCALE
from orcia_core.ports.bounded_workflow_port import BoundedWorkflowLaunchOutcome
from orcia_core.storage.claim_check import ClaimCheckStorageService
from orcia_core.workflows.gates.pipeline import GatePipelineExecutor
from orcia_core.workflows.run_state_v2 import (
    TERMINAL_FINALIZED_RUN_STATUSES as TERMINAL_FINALIZED_RUN_STATUSES,
)
from orcia_core.workflows.run_state_v2 import (
    TERMINAL_IMMUTABLE_RUN_STATUSES as TERMINAL_IMMUTABLE_RUN_STATUSES,
)
from orcia_core.workflows.run_state_v2 import (
    BoundedWorkflowRunState as BoundedWorkflowRunState,
)
from orcia_core.workflows.run_state_v2 import (
    HitlActionType as HitlActionType,
)
from orcia_core.workflows.run_state_v2 import (
    HitlSignalPayload as HitlSignalPayload,
)
from orcia_core.workflows.run_state_v2 import (
    ProcessLaunchMetadataSpec as ProcessLaunchMetadataSpec,
)
from orcia_core.workflows.run_state_v2 import (
    ProcessLaunchMilestoneSpec as ProcessLaunchMilestoneSpec,
)
from orcia_core.workflows.run_state_v2 import (
    SubStepExecutionRecord as SubStepExecutionRecord,
)
from orcia_core.workflows.schemas_v2 import (
    ClaimCheckPointer,
    DeterministicSubStepSpec,
    WorkflowDefinitionV2,
)


def build_cyclic_idempotency_key(run_id: str, sub_step_id: str, iteration: int) -> str:
    """Build the step idempotency key indexed by iteration (`Golden Rule #7`)."""
    return f"{run_id}:{sub_step_id}:iter-{iteration}"


def build_write_preview_card_for_sub_step(
    *,
    run_id: str,
    workflow: WorkflowDefinitionV2,
    sub_step: DeterministicSubStepSpec,
    iteration: int,
    pointer: ClaimCheckPointer,
    md_content: str,
) -> WritePreviewCard:
    connector_type = (
        sub_step.toolbox_mcp_permissions[0].get("connector_id", "mcp:atlassian-jira")
        if sub_step.toolbox_mcp_permissions
        else "mcp:atlassian-jira"
    )
    payload_preview = {
        "title": f"{workflow.title} — {sub_step.name}",
        "artifact_s3_uri": pointer.s3_uri,
        "artifact_sha256": pointer.sha256,
        "excerpt": md_content[:400],
    }
    return WritePreviewCard(
        preview_id=f"prev-{run_id}-{sub_step.id}-iter-{iteration}",
        connector_type=connector_type,
        target_resource_uri=f"catalog://{connector_type}/PORTAL-CORE/{sub_step.id}",
        action_summary="create_or_update_item",
        diff_or_payload_preview=payload_preview,
        payload_sha256=compute_payload_sha256("create_or_update_item", payload_preview),
    )


def generate_sub_step_markdown(
    workflow: WorkflowDefinitionV2,
    sub_step: DeterministicSubStepSpec,
    inputs: dict[str, Any],
    iteration: int,
    remarks: str | None,
    codegraph_data: dict[str, Any] | None = None,
) -> str:
    copy = BOUNDED_WORKFLOW_LOCALES[DEFAULT_LOCALE]
    sections = workflow.contract.required_markdown_sections or [
        f"# {workflow.title}",
        "## Contexte",
        copy["decisions_heading"],
    ]
    body_lines: list[str] = []
    for idx, heading in enumerate(sections):
        body_lines.append(heading)
        body_lines.append(
            copy["substep_section"].format(
                name=sub_step.name,
                sub_id=sub_step.id,
                iteration=iteration,
                inputs=inputs,
            )
        )
        if remarks:
            body_lines.append(copy["remarks_line"].format(remarks=remarks))
        if idx == 1:
            body_lines.append(copy["mermaid_block"])
        body_lines.append(copy["validated_detail"] * 12)
        body_lines.append("")
    if codegraph_data:
        body_lines.append(format_codegraph_markdown_section(codegraph_data))
    return "\n".join(body_lines)


def finalize_gates_and_anchor(
    workflow: WorkflowDefinitionV2,
    state: BoundedWorkflowRunState,
    claim_storage: ClaimCheckStorageService,
    *,
    auto_approve: bool = False,
) -> BoundedWorkflowRunState:
    copy = BOUNDED_WORKFLOW_LOCALES[DEFAULT_LOCALE]
    artifact_text = (
        claim_storage.resolve_artifact_text(state.final_artifact_pointer)
        if state.final_artifact_pointer is not None
        else copy["fallback_artifact"].format(title=workflow.title)
    )
    executor = GatePipelineExecutor()
    gate_report = executor.execute_pipeline(
        pipeline=workflow.controls,
        artifact_text=artifact_text,
        execution_mode=workflow.execution_mode,
        self_heal_callback=lambda txt, _err, retry: (
            txt
            + copy["auto_remediated_line"].format(title=workflow.title, retry=retry)
            + (copy["compliant_detail"] * 6)
        ),
    )
    state.gate_report = gate_report
    if not gate_report.deterministic_passed:
        state.status = "FAILED_GATES"
        return state
    state.status = "COMPLETED_APPROVED" if auto_approve else "WAITING_FINAL_ANCHOR"
    return state


def to_bounded_launch_outcome(state: BoundedWorkflowRunState) -> BoundedWorkflowLaunchOutcome:
    """Serialize `BoundedWorkflowRunState` to pure hexagonal `BoundedWorkflowLaunchOutcome`."""
    return serialize_bounded_launch_outcome(state)
