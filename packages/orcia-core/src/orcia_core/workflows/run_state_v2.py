"""Pure hexagonal run-state and HITL DTOs for Bounded Workflows v2 (`REQ-15`, `AD-19`).

Shared by `orcia_core`, `orcia_connectors`, and `orcia_api` without importing `orcia_connectors`
or `orcia_core.agents` (keeps `lint-imports` Contracts 1, 2, and 4 clean).
"""

from __future__ import annotations

from datetime import date
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator, model_validator

from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.ports.reflexive_runtime_ports import AgentTraceEvent
from orcia_core.workflows.gates.pipeline import GatePipelineExecutionReport
from orcia_core.workflows.schemas_v2 import (
    ClaimCheckPointer,
    ExecutionMode,
    ProcessOrchestrationType,
    WorkflowCanvasGraphSpec,
)

TERMINAL_IMMUTABLE_RUN_STATUSES: frozenset[str] = frozenset({"CANCELLED"})
TERMINAL_FINALIZED_RUN_STATUSES: frozenset[str] = frozenset({"COMPLETED_APPROVED", "FAILED_GATES"})


class ProcessLaunchMilestoneSpec(BaseModel):
    """Per-step target due date captured when launching a workflow v2 run (`S5.4`)."""

    node_id: str = Field(..., min_length=1, max_length=128)
    step_title: str = Field(default="", max_length=200)
    due_date: str = Field(..., min_length=4, max_length=32)


class ProcessLaunchMetadataSpec(BaseModel):
    """Structured launch metadata stored alongside `BoundedWorkflowRunState` (`ADR §2.2`)."""

    instance_title: str | None = Field(default=None, max_length=200)
    context: str = Field(default="", max_length=2000)
    ticket_url: str | None = Field(default=None, max_length=1000)
    documentation_url: str | None = Field(default=None, max_length=1000)
    target_end_date: str = Field(..., min_length=4, max_length=32)
    step_milestones: list[ProcessLaunchMilestoneSpec] = Field(default_factory=list, max_length=50)

    @field_validator("ticket_url", "documentation_url")
    @classmethod
    def _validate_http_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        parsed = urlparse(cleaned)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("URL must use http or https scheme with a valid host")
        return cleaned

    @model_validator(mode="after")
    def _validate_milestone_dates(self) -> ProcessLaunchMetadataSpec:
        target_str = self.target_end_date.strip()
        target_dt = date.fromisoformat(target_str)
        self.target_end_date = target_str
        for ms in self.step_milestones:
            ms_str = ms.due_date.strip()
            ms_dt = date.fromisoformat(ms_str)
            ms.due_date = ms_str
            if ms_dt > target_dt:
                raise ValueError(
                    "ERR_MILESTONE_AFTER_TARGET_DATE: "
                    "milestone due_date cannot exceed target_end_date"
                )
        return self


HitlActionType = Literal[
    "APPROVE",
    "AMEND_DIFF",
    "REJECT_RETRY_SUBSTEP",
    "REJECT_AND_LOOP",
    "SUSPEND_SLA",
]


class WritePreviewCard(BaseModel):
    """Preview card returned before any external write (`Write-Preview Gate`, CA-9.5.1)."""

    preview_id: str = Field(default_factory=new_uuid7_str)
    connector_type: str
    target_resource_uri: str
    action_summary: str
    diff_or_payload_preview: dict[str, Any]
    payload_sha256: str = Field(..., min_length=64, max_length=64)


class SignedApprovalToken(BaseModel):
    """Token data issued by the Permission Broker after human validation of a `WritePreviewCard`."""

    preview_id: str
    approver_user_id: str
    approved_at_utc: str
    payload_sha256: str = Field(..., min_length=64, max_length=64)
    broker_signature: str = Field(..., min_length=16)


class HitlSignalPayload(BaseModel):
    """Signal payload delivered via `POST /api/v1/runs/{run_id}/hitl-signal`."""

    action: HitlActionType
    actor_id: str = "u-claire-po"
    actor_role: str = "sdlc:po"
    sub_step_id: str | None = None
    amended_markdown: str | None = None
    target_step_num: str | None = None
    target_sub_step_id: str | None = None
    correction_remarks: str | None = None
    signed_approval_token: SignedApprovalToken | None = None
    external_event_payload: dict[str, Any] | None = None


class SubStepExecutionRecord(BaseModel):
    """Persisted record of a single bounded sub-step (Principle 7: pointer + exec ID only)."""

    sub_step_id: str
    sub_step_name: str
    iteration: int
    idempotency_key: str
    status: Literal[
        "WAITING_CHECKPOINT",
        "WAITING_WRITE_PREVIEW",
        "WAITING_EXTERNAL_EVENT",
        "COMPLETED",
        "SKIPPED",
        "CANCELLED",
    ]
    artifact_pointer: ClaimCheckPointer | None = None
    reflexive_execution_id: str | None = None
    write_preview_card: WritePreviewCard | None = None
    human_actor_id: str | None = None
    correction_remarks_applied: str | None = None
    codegraph_impact: dict[str, Any] | None = None


class BoundedWorkflowRunState(BaseModel):
    """Unified run state exposed by `/api/v1/workflows/v2/{id}/runs` and `/api/v1/runs/{id}`."""

    run_id: str
    workspace_id: str | None = Field(
        default=None,
        description="Owning workspace UUID for Space-scoped deep-link hydration.",
    )
    workflow_id: str
    workflow_slug: str
    workflow_version: str
    orchestration_type: ProcessOrchestrationType = ProcessOrchestrationType.DETERMINISTIC_DBOS
    execution_mode: ExecutionMode
    iteration: int = 1
    reentry_mode: Literal["initial", "corrections"] = "initial"
    status: Literal[
        "RUNNING",
        "WAITING_SUBSTEP_HITL",
        "WAITING_EXTERNAL_GATE",
        "WAITING_FINAL_ANCHOR",
        "COMPLETED_APPROVED",
        "RETURN_LOOP_TRIGGERED",
        "SLA_SUSPENDED",
        "FAILED_GATES",
        "CANCELLED",
    ] = "RUNNING"
    current_sub_step_index: int = 0
    inputs: dict[str, Any] = Field(default_factory=dict)
    launch_metadata: ProcessLaunchMetadataSpec | None = None
    workflow_snapshot: WorkflowCanvasGraphSpec | None = None
    cancelled_at_iso: str | None = None
    cancelled_by_actor_id: str | None = None
    cancellation_reason: str | None = None
    mcp_context_bundle: dict[str, Any] | None = None
    sub_step_records: list[SubStepExecutionRecord] = Field(default_factory=list)
    gate_report: GatePipelineExecutionReport | None = None
    final_artifact_pointer: ClaimCheckPointer | None = None
    reflexive_execution_id: str | None = None
    trace_events: list[AgentTraceEvent] = Field(default_factory=list)
    return_loop_target_step_num: str | None = None
    return_loop_remarks: str | None = None
    audit_trail: list[dict[str, Any]] = Field(default_factory=list)

    @classmethod
    def from_unified_result(cls, result: Any) -> BoundedWorkflowRunState:
        """Convert a `UnifiedProcessRunResult`-compatible object into `BoundedWorkflowRunState`."""
        sub_records: list[SubStepExecutionRecord] = []
        for dto in result.sub_step_records:
            ptr = (
                ClaimCheckPointer.model_validate(dto.artifact_pointer_payload)
                if dto.artifact_pointer_payload is not None
                else None
            )
            wp = (
                WritePreviewCard.model_validate(dto.write_preview_payload)
                if dto.write_preview_payload is not None
                else None
            )
            sub_records.append(
                SubStepExecutionRecord(
                    sub_step_id=dto.sub_step_id,
                    sub_step_name=dto.sub_step_name,
                    iteration=dto.iteration,
                    idempotency_key=dto.idempotency_key,
                    status=dto.status,
                    artifact_pointer=ptr,
                    reflexive_execution_id=dto.reflexive_execution_id,
                    write_preview_card=wp,
                    human_actor_id=dto.human_actor_id,
                    correction_remarks_applied=dto.correction_remarks_applied,
                    codegraph_impact=dto.codegraph_impact,
                )
            )
        return cls(
            run_id=result.run_id,
            workflow_id=result.workflow_id,
            workflow_slug=result.workflow_slug,
            workflow_version=result.workflow_version,
            orchestration_type=result.orchestration_type,
            execution_mode=result.execution_mode,
            iteration=result.iteration,
            reentry_mode=result.reentry_mode,
            status=result.status,
            current_sub_step_index=result.current_sub_step_index,
            inputs=result.inputs,
            mcp_context_bundle=result.mcp_context_bundle,
            sub_step_records=sub_records,
            gate_report=result.gate_report,
            final_artifact_pointer=result.final_artifact_pointer,
            reflexive_execution_id=result.reflexive_execution_id,
            trace_events=result.trace_events,
            return_loop_target_step_num=result.return_loop_target_step_num,
            return_loop_remarks=result.return_loop_remarks,
            audit_trail=result.audit_trail,
        )


__all__ = [
    "TERMINAL_FINALIZED_RUN_STATUSES",
    "TERMINAL_IMMUTABLE_RUN_STATUSES",
    "BoundedWorkflowRunState",
    "HitlActionType",
    "HitlSignalPayload",
    "ProcessLaunchMetadataSpec",
    "ProcessLaunchMilestoneSpec",
    "SignedApprovalToken",
    "SubStepExecutionRecord",
    "WritePreviewCard",
]
