"""OpenAPI 3.1 HTTP Transport Schemas for Declarative Packs & Process Studio v2.

All `*Request` and `*Response` schemas reside exclusively in `apps/api/src/orcia_api/schemas/`.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from orcia_connectors.protocol import ConnectorHealthStatus
from orcia_core.packs.loader import QuickActionSpec, RequiredConnectorSpec
from orcia_core.packs.models import PackSlotSpec
from orcia_core.workflows.run_state_v2 import (
    BoundedWorkflowRunState,
    HitlSignalPayload,
    ProcessLaunchMetadataSpec,
)
from orcia_core.workflows.schemas_v2 import (
    ImpactAssessmentResult,
    ValueStreamMapSpec,
    WorkflowCanvasGraphSpec,
    WorkflowDefinitionV2,
)


class ConnectorRequirementHealthItemResponse(BaseModel):
    connector_type: str
    required_scopes: list[str]
    used_for: str
    health: ConnectorHealthStatus


class DeclarativePackSummaryResponse(BaseModel):
    id: str
    bundle_id: str = ""
    slug: str
    name: str
    version: str
    description: str
    rbac_namespace: str
    bundle_sha256: str
    archive_sha256: str = ""
    bundle_kind: str = "SYSTEM"
    scope_type: str = "GLOBAL"
    scope_id: str = "global"
    status: str = "PUBLISHED"
    cas_object_key: str | None = None
    agents_count: int
    skills_count: int
    gates_count: int
    vsm_count: int
    workflows_count: int
    agents_slugs: list[str] = Field(default_factory=list)
    skills_slugs: list[str] = Field(default_factory=list)
    gates_slugs: list[str] = Field(default_factory=list)
    declared_slots: list[PackSlotSpec] = Field(default_factory=list)
    required_connectors: list[RequiredConnectorSpec] = Field(default_factory=list)
    connector_health: list[ConnectorRequirementHealthItemResponse] = Field(default_factory=list)
    quick_actions: list[QuickActionSpec] = Field(default_factory=list)


class DeclarativePacksListResponse(BaseModel):
    packs: list[DeclarativePackSummaryResponse]


class PacksConnectorHealthResponse(BaseModel):
    """Live connector healthcheck summary across all declarative packs."""

    connectors: list[ConnectorRequirementHealthItemResponse]
    healthy_count: int
    total_count: int
    all_healthy: bool
    checked_at_iso: str


class VsmListResponse(BaseModel):
    items: list[ValueStreamMapSpec]


class WorkflowsV2ListResponse(BaseModel):
    items: list[WorkflowDefinitionV2]


class SaveWorkflowV2Request(BaseModel):
    workflow: WorkflowDefinitionV2
    publish: bool = False


class SaveWorkflowV2Response(BaseModel):
    workflow: WorkflowDefinitionV2
    forked_as_draft: bool


class WhatIfSimulationRequest(BaseModel):
    sample_inputs: dict[str, Any] = Field(default_factory=dict)
    sample_artifact_markdown: str | None = None


classWhatIfSimulationResponse = ImpactAssessmentResult


class StartWorkflowV2RunRequest(BaseModel):
    inputs: dict[str, Any] = Field(default_factory=dict)
    iteration: int = 1
    reentry_mode: str = "initial"
    correction_remarks: str | None = None
    auto_approve_checkpoints: bool = False
    workspace_id: str | None = None
    initial_resources: list[str] = Field(default_factory=list)
    launch_metadata: ProcessLaunchMetadataSpec | None = None
    workflow_snapshot: WorkflowCanvasGraphSpec | None = None


class CancelWorkflowV2RunRequest(BaseModel):
    """Cancellation payload requiring explicit localized confirmation token (`ADR §3`)."""

    confirmation_token: str | None = Field(default=None, max_length=32)
    reason: str | None = Field(default=None, max_length=500)


class WorkflowV2RunResponse(BaseModel):
    run: BoundedWorkflowRunState


class ProcessPendingRunItemResponse(BaseModel):
    run_id: str
    workspace_id: str | None = None
    workflow_id: str
    workflow_slug: str
    workflow_title: str
    actor_slug: str
    status: str
    raw_status: str
    is_pending: bool
    reflexive_execution_id: str | None = None
    source: str
    created_at_iso: str = ""
    updated_at_iso: str = ""
    instance_title: str | None = None
    target_end_date: str | None = None
    workflow_version: str = ""
    completed_steps_count: int = 0
    total_steps_count: int = 0


class ProcessPendingRunsListResponse(BaseModel):
    items: list[ProcessPendingRunItemResponse]
    pending_count: int
    total_count: int
    window: Literal["24h", "7d"] | None = None
    trace_id: str


class HitlSignalRequest(HitlSignalPayload):
    pass


__all__ = [
    "CancelWorkflowV2RunRequest",
    "ConnectorRequirementHealthItemResponse",
    "DeclarativePackSummaryResponse",
    "DeclarativePacksListResponse",
    "HitlSignalRequest",
    "PacksConnectorHealthResponse",
    "ProcessPendingRunItemResponse",
    "ProcessPendingRunsListResponse",
    "SaveWorkflowV2Request",
    "SaveWorkflowV2Response",
    "StartWorkflowV2RunRequest",
    "VsmListResponse",
    "WhatIfSimulationRequest",
    "WorkflowV2RunResponse",
    "WorkflowsV2ListResponse",
]
