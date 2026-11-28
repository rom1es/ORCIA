"""Helpers extracted from `gates.py` (`<= 300` LOC hygiene + scope-filtered evaluation listing)."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import Request

from orcia_api.routers._route_security_guards import (
    enforce_workspace_read_access,
    resolve_authorized_workspace_ids,
    resolve_optional_run_workspace,
)
from orcia_api.schemas.bootstrap import SystemBootstrapRunItem
from orcia_api.schemas.catalog import CatalogItemResponse
from orcia_api.schemas.gates import (
    AgenticGateEvaluateRequest,
    DeterministicGateEvaluateRequest,
    GateEvaluationSchemaItem,
    GateEvaluationsListResponse,
    InitExistingProjectResponse,
    PatternDriftFindingSchemaItem,
    WorkspaceSpineBaselineSchemaItem,
)
from orcia_core.bootstrap import InitExistingProjectOutcome, SystemBootstrapWorkflowService
from orcia_core.catalog.models import CatalogItemEntity
from orcia_core.gates.agentic import AgenticGateInput
from orcia_core.gates.models import (
    DeterministicGateInput,
    GateEvaluationEntity,
    OntologyAxiomCheckRule,
)
from orcia_core.permissions.errors import ScopeAccessDeniedError
from orcia_core.permissions.models import UserIdentity


def serialize_gate_evaluation(entity: GateEvaluationEntity) -> GateEvaluationSchemaItem:
    """Serialize `GateEvaluationEntity` into OpenAPI response DTO."""
    return GateEvaluationSchemaItem(
        id=entity.id,
        workspace_id=entity.workspace_id,
        run_id=entity.run_id,
        step_execution_id=entity.step_execution_id,
        step_key=entity.step_key,
        gate_type=entity.gate_type,
        sandbox_tier=entity.sandbox_tier,
        status=entity.status,
        score=entity.score,
        schema_validation_passed=entity.schema_validation_passed,
        ontology_axioms_passed=entity.ontology_axioms_passed,
        pattern_drift_passed=entity.pattern_drift_passed,
        pattern_drift_findings=[
            PatternDriftFindingSchemaItem(
                rule_id=f.rule_id,
                forbidden_symbol=f.forbidden_symbol,
                severity=f.severity,
                message=f.message,
            )
            for f in entity.pattern_drift_findings
        ],
        missing_sections=list(entity.missing_sections),
        violated_axioms=list(entity.violated_axioms),
        duration_ms=entity.duration_ms,
        outbox_event_id=entity.outbox_event_id,
        evaluated_at=entity.evaluated_at,
        sandbox_exit_code=entity.sandbox_exit_code,
        sandbox_stderr=entity.sandbox_stderr,
    )


def serialize_gate_catalog_item(item: CatalogItemEntity) -> CatalogItemResponse:
    """Serialize bootstrap `CatalogItemEntity` created by `init-skill` / `init-existing-project`."""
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
        visibility_scope=item.visibility_scope,
        granted_permissions=["DISCOVER", "EXECUTE", "READ_SOURCE", "EDIT", "ADMIN"],
        source_masked=False,
    )


def build_deterministic_gate_input(
    payload: DeterministicGateEvaluateRequest,
) -> DeterministicGateInput:
    """Convert `DeterministicGateEvaluateRequest` into domain `DeterministicGateInput`."""
    return DeterministicGateInput(
        workspace_id=payload.workspace_id,
        run_id=payload.run_id,
        step_execution_id=payload.step_execution_id,
        step_key=payload.step_key,
        artifact_payload=dict(payload.artifact_payload),
        required_sections=tuple(payload.required_sections),
        ontology_axioms=tuple(
            OntologyAxiomCheckRule(
                axiom_key=ax.axiom_key,
                forbidden_term=ax.forbidden_term,
                required_term=ax.required_term,
            )
            for ax in payload.ontology_axioms
        ),
        allowed_dependencies=(
            tuple(payload.allowed_dependencies)
            if payload.allowed_dependencies is not None
            else None
        ),
        timeout_ms=payload.timeout_ms,
        max_memory_mb=payload.max_memory_mb,
        simulate_timeout_sleep_ms=payload.simulate_timeout_sleep_ms,
        simulate_network_escape=payload.simulate_network_escape,
        simulate_fs_escape_path=payload.simulate_fs_escape_path,
        simulate_tmp_overflow_mb=payload.simulate_tmp_overflow_mb,
        simulate_memory_alloc_mb=payload.simulate_memory_alloc_mb,
    )


def build_agentic_gate_input(payload: AgenticGateEvaluateRequest) -> AgenticGateInput:
    """Convert `AgenticGateEvaluateRequest` into domain `AgenticGateInput`."""
    return AgenticGateInput(
        workspace_id=payload.workspace_id,
        run_id=payload.run_id,
        step_execution_id=payload.step_execution_id,
        step_key=payload.step_key,
        executor_model_family=payload.executor_model_family,
        evaluator_model_family=payload.evaluator_model_family,
        evaluator_model_id=payload.evaluator_model_id,
        data_classification=payload.data_classification,
        anonymize_pii_reversible=payload.anonymize_pii_reversible,
        custom_pii_entities=tuple(payload.custom_pii_entities),
        candidate_artifact=dict(payload.candidate_artifact),
        step1_prd_invariants=tuple(payload.step1_prd_invariants),
        step2_arch_invariants=tuple(payload.step2_arch_invariants),
        ontology_facts=dict(payload.ontology_facts),
        pinned_kb_facts=dict(payload.pinned_kb_facts),
        step_memlog_markers=tuple(dict(m) for m in payload.step_memlog_markers),
        fact_confidence_threshold=payload.fact_confidence_threshold,
        pass_score_threshold=payload.pass_score_threshold,
    )


def build_init_existing_project_response(
    outcome: InitExistingProjectOutcome,
    *,
    trace_id: str,
) -> InitExistingProjectResponse:
    """Serialize `InitExistingProjectOutcome` into OpenAPI response."""
    bl = outcome.spine_baseline
    return InitExistingProjectResponse(
        run=SystemBootstrapRunItem(**asdict(outcome.run)),
        spine_baseline=WorkspaceSpineBaselineSchemaItem(
            workspace_id=bl.workspace_id,
            spine_version=bl.spine_version,
            status=bl.status,
            allowed_dependencies=list(bl.allowed_dependencies),
            spine_markdown=bl.spine_markdown,
            content_sha256=bl.content_sha256,
            signed_by_user_id=bl.signed_by_user_id,
            human_anchor_signature=bl.human_anchor_signature,
        ),
        catalog_item=serialize_gate_catalog_item(outcome.catalog_item),
        trace_id=trace_id,
    )


async def list_filtered_gate_evaluations(
    request: Request,
    user: UserIdentity,
    *,
    bootstrap_svc: SystemBootstrapWorkflowService,
    run_id: str | None,
    trace_id: str,
) -> GateEvaluationsListResponse:
    """List gate evaluations confined to workspaces authorized for `user`."""
    authorized_ws = await resolve_authorized_workspace_ids(request, user)
    if run_id is not None:
        resolved_ws = await resolve_optional_run_workspace(request, run_id)
        if resolved_ws is not None:
            await enforce_workspace_read_access(request, user, resolved_ws)
    evals = await bootstrap_svc.gate_service.list_evaluations_async(run_id=run_id)
    filtered = [e for e in evals if e.workspace_id in authorized_ws]
    if run_id is not None and evals and not filtered:
        raise ScopeAccessDeniedError(instance=str(request.url.path))
    return GateEvaluationsListResponse(
        evaluations=[serialize_gate_evaluation(e) for e in filtered],
        trace_id=trace_id,
    )
