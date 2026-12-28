"""Serialization and SeaweedFS helpers extracted from `catalog.py` (`<= 300` LOC hygiene)."""

from __future__ import annotations

from fastapi import Request

from orcia_api.schemas.catalog import (
    CatalogItemResponse,
    EvaluationLensItem,
    WorkflowDefinitionResponseItem,
    WorkflowStepItem,
)
from orcia_core.catalog import (
    CatalogItemEntity,
    SeaweedFsObjectStorageAdapter,
    SeaweedFsS3HttpBackend,
    WorkflowDefinitionEntity,
)
from orcia_core.permissions import EffectiveResourcePermissions


def get_optional_seaweedfs_adapter(request: Request) -> SeaweedFsObjectStorageAdapter | None:
    """Return `SeaweedFsObjectStorageAdapter` when configured on `app.state`."""
    adapter: SeaweedFsObjectStorageAdapter | None = getattr(
        request.app.state, "seaweedfs_storage_adapter", None
    )
    if adapter is not None:
        return adapter
    s3_endpoint: str | None = getattr(request.app.state, "seaweedfs_endpoint_url", None)
    if s3_endpoint:
        backend = SeaweedFsS3HttpBackend(endpoint_url=s3_endpoint)
        adapter = SeaweedFsObjectStorageAdapter(backend=backend)
        request.app.state.seaweedfs_storage_adapter = adapter
        return adapter
    return None


def serialize_catalog_item(
    item: CatalogItemEntity, effective: EffectiveResourcePermissions
) -> CatalogItemResponse:
    """Serialize `CatalogItemEntity` with computed permissions."""
    return CatalogItemResponse(
        id=item.id,
        resource_id=item.resource_id,
        uri=item.uri,
        scheme=item.scheme,
        title=item.title,
        description=item.description,
        resource_type=item.resource_type,
        source_format=item.source_format,
        version=item.version,
        sha256=item.sha256,
        sha256_short=item.sha256_short,
        cas_key=item.cas_key,
        visibility_scope=effective.visibility_scope,
        granted_permissions=list(effective.granted_permissions),
        source_masked=effective.source_masked,
    )


def serialize_workflow_def(wf: WorkflowDefinitionEntity) -> WorkflowDefinitionResponseItem:
    """Serialize `WorkflowDefinitionEntity` into OpenAPI DTO."""
    return WorkflowDefinitionResponseItem(
        id=wf.id,
        workspace_id=wf.workspace_id,
        uri=wf.uri,
        title=wf.title,
        description=wf.description,
        version=wf.version,
        source_format=wf.source_format,
        adaptive_gate_policy=wf.adaptive_gate_policy,
        scalars=dict(wf.scalars),
        datasources=list(wf.datasources),
        rules=list(wf.rules),
        facts=list(wf.facts),
        lenses=[
            EvaluationLensItem(code=lens.code, weight=lens.weight, threshold=lens.threshold)
            for lens in wf.lenses
        ],
        steps=[
            WorkflowStepItem(
                step_key=s.step_key,
                title=s.title,
                instructions=s.instructions,
                human_authored_required=s.human_authored_required,
            )
            for s in wf.steps
        ],
        sha256=wf.sha256,
    )
