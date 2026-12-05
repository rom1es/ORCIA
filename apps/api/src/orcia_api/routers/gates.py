"""FastAPI Router for Deterministic Gates, Pattern Drift & Bootstrap Skills (`Story 4.1`)."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Query, Request

from orcia_api.dependencies import get_bootstrap_service
from orcia_api.routers._finops_auth_guards import enforce_observer_headers_guard
from orcia_api.routers._finops_scope_guards import sync_evaluator_topology_from_pg
from orcia_api.routers._gates_helpers import (
    build_agentic_gate_input,
    build_deterministic_gate_input,
    build_init_existing_project_response,
    list_filtered_gate_evaluations,
    serialize_gate_catalog_item,
    serialize_gate_evaluation,
)
from orcia_api.routers._orchestration_sql_hydration import (
    resolve_optional_sql_orchestration_repo,
)
from orcia_api.routers._route_security_guards import (
    enforce_run_workspace_consistency,
    enforce_step_execution_exists,
    enforce_workspace_write_access,
)
from orcia_api.routers.auth import PROBLEM_RESPONSES, resolve_request_user
from orcia_api.schemas.bootstrap import SystemBootstrapRunItem
from orcia_api.schemas.gates import (
    AgenticGateEvaluateRequest,
    AgenticGateEvaluateResponse,
    DeploymentRoleSchemaItem,
    DeploymentRolesListResponse,
    DeterministicGateEvaluateRequest,
    DeterministicGateEvaluateResponse,
    GateEvaluationsListResponse,
    InitExistingProjectRequest,
    InitExistingProjectResponse,
    InitSkillRequest,
    InitSkillResponse,
    Tier2TddVerifyRequest,
    Tier2TddVerifyResponse,
)
from orcia_core.bootstrap import InitExistingProjectInput, InitSkillInput
from orcia_core.gates.tier2_sandbox import (
    TddRemediationCheckInput,
    list_deployment_role_specs,
)
from orcia_core.observability.logging import get_current_trace_id
from orcia_core.permissions.models import UserIdentity

router = APIRouter(tags=["gates"])


def _trace(request: Request) -> str:
    return str(getattr(request.state, "trace_id", None) or get_current_trace_id())


async def _enforce_gate_eval_guards(
    request: Request,
    user: UserIdentity,
    *,
    workspace_id: str,
    run_id: str,
    step_execution_id: str,
) -> tuple[str, str, str]:
    access = await enforce_workspace_write_access(request, user, workspace_id)
    canonical_ws_id = access.workspace.id
    cleaned_run = run_id.strip()
    cleaned_step = step_execution_id.strip()
    pg_active = resolve_optional_sql_orchestration_repo(request) is not None
    await enforce_run_workspace_consistency(
        request,
        run_id=cleaned_run,
        expected_workspace_id=canonical_ws_id,
        require_existing=pg_active,
    )
    if pg_active:
        await enforce_step_execution_exists(
            request,
            run_id=cleaned_run,
            step_execution_id=cleaned_step,
        )
    return canonical_ws_id, cleaned_run, cleaned_step


@router.post(
    "/api/v1/gates/deterministic/evaluate",
    response_model=DeterministicGateEvaluateResponse,
    summary="Evaluate a Deterministic Gate in the out-of-process Tier 1 Sandbox (`AD-9`, `FR-17`)",
    responses=PROBLEM_RESPONSES,
)
async def evaluate_deterministic_gate_endpoint(
    payload: DeterministicGateEvaluateRequest,
    request: Request,
    persona_key: str | None = Query(default=None, min_length=1, max_length=64),
) -> DeterministicGateEvaluateResponse:
    user = resolve_request_user(request, persona_key=persona_key)
    bootstrap_svc = get_bootstrap_service(request)
    canonical_ws_id, cleaned_run, cleaned_step = await _enforce_gate_eval_guards(
        request,
        user,
        workspace_id=payload.workspace_id,
        run_id=payload.run_id,
        step_execution_id=payload.step_execution_id,
    )
    normalized_payload = payload.model_copy(
        update={
            "workspace_id": canonical_ws_id,
            "run_id": cleaned_run,
            "step_execution_id": cleaned_step,
        }
    )
    gate_eval = await bootstrap_svc.gate_service.evaluate_deterministic_gate_async(
        build_deterministic_gate_input(normalized_payload),
        raise_on_failure=payload.raise_on_failure,
    )
    return DeterministicGateEvaluateResponse(
        evaluation=serialize_gate_evaluation(gate_eval),
        trace_id=_trace(request),
    )


@router.get(
    "/api/v1/gates/evaluations",
    response_model=GateEvaluationsListResponse,
    summary="List Deterministic, Agentic & Human Gate evaluations (`AD-9..11`)",
    responses=PROBLEM_RESPONSES,
)
async def list_gate_evaluations_endpoint(
    request: Request,
    run_id: str | None = Query(default=None, min_length=1, max_length=128),
    persona_key: str | None = Query(default=None, min_length=1, max_length=64),
) -> GateEvaluationsListResponse:
    user = resolve_request_user(request, persona_key=persona_key)
    bootstrap_svc = get_bootstrap_service(request)
    return await list_filtered_gate_evaluations(
        request,
        user,
        bootstrap_svc=bootstrap_svc,
        run_id=run_id,
        trace_id=_trace(request),
    )


@router.post(
    "/api/v1/bootstrap/init-existing-project",
    response_model=InitExistingProjectResponse,
    summary="Execute governed `orcia://system/bootstrap/init-existing-project` (`FR-28`, `AD-16`)",
    responses=PROBLEM_RESPONSES,
)
async def execute_init_existing_project_endpoint(
    payload: InitExistingProjectRequest,
    request: Request,
    persona_key: str | None = Query(default=None, min_length=1, max_length=64),
) -> InitExistingProjectResponse:
    user = resolve_request_user(request, persona_key=persona_key)
    bootstrap_svc = get_bootstrap_service(request)
    outcome = bootstrap_svc.execute_init_existing_project(
        user,
        InitExistingProjectInput(
            workspace_id=payload.workspace_id,
            repository_uri=payload.repository_uri,
            detected_dependencies=tuple(payload.detected_dependencies),
            architecture_paradigm=payload.architecture_paradigm,
            human_anchor_justification=payload.human_anchor_justification,
            human_anchor_signature=payload.human_anchor_signature,
            spine_version=payload.spine_version,
        ),
        instance=str(request.url.path),
    )
    return build_init_existing_project_response(outcome, trace_id=_trace(request))


@router.post(
    "/api/v1/bootstrap/init-skill",
    response_model=InitSkillResponse,
    summary=(
        "Execute governed `orcia://system/bootstrap/init-skill` with Tier 1 Sandbox certification"
    ),
    responses=PROBLEM_RESPONSES,
)
async def execute_init_skill_endpoint(
    payload: InitSkillRequest,
    request: Request,
    persona_key: str | None = Query(default=None, min_length=1, max_length=64),
) -> InitSkillResponse:
    user = resolve_request_user(request, persona_key=persona_key)
    bootstrap_svc = get_bootstrap_service(request)
    outcome = bootstrap_svc.execute_init_skill(
        user,
        InitSkillInput(
            workspace_id=payload.workspace_id,
            skill_key=payload.skill_key,
            skill_uri=payload.skill_uri,
            title=payload.title,
            description=payload.description,
            version=payload.version,
            test_payload=dict(payload.test_payload),
            required_sections=tuple(payload.required_sections),
            timeout_ms=payload.timeout_ms,
            max_memory_mb=payload.max_memory_mb,
            visibility_scope=payload.visibility_scope,
            simulate_timeout_sleep_ms=payload.simulate_timeout_sleep_ms,
            simulate_network_escape=payload.simulate_network_escape,
            simulate_fs_escape_path=payload.simulate_fs_escape_path,
            simulate_memory_alloc_mb=payload.simulate_memory_alloc_mb,
        ),
        instance=str(request.url.path),
    )
    return InitSkillResponse(
        run=SystemBootstrapRunItem(**asdict(outcome.run)),
        catalog_item=serialize_gate_catalog_item(outcome.catalog_item),
        gate_evaluation=serialize_gate_evaluation(outcome.gate_evaluation),
        trace_id=_trace(request),
    )


@router.post(
    "/api/v1/gates/sandbox/tier2/tdd-verify",
    response_model=Tier2TddVerifyResponse,
    summary="Execute a closed-loop TDD `Red -> Green` check in Tier 2 Sandbox (`Story 4.1a`)",
    responses=PROBLEM_RESPONSES,
)
async def verify_tier2_tdd_endpoint(
    payload: Tier2TddVerifyRequest,
    request: Request,
    persona_key: str | None = Query(default=None, min_length=1, max_length=64),
) -> Tier2TddVerifyResponse:
    user = resolve_request_user(request, persona_key=persona_key)
    enforce_observer_headers_guard(request, user)
    bootstrap_svc = get_bootstrap_service(request)
    await sync_evaluator_topology_from_pg(request, bootstrap_svc.auth_service)
    bootstrap_svc.auth_service.evaluator.enforce_scope_mutation_guard(
        user, payload.workspace_id, instance=str(request.url.path)
    )
    res = bootstrap_svc.gate_service.verify_tdd_red_green(
        TddRemediationCheckInput(
            workspace_id=payload.workspace_id,
            run_id=payload.run_id,
            step_key=payload.step_key,
            buggy_files=dict(payload.buggy_files),
            patched_files=dict(payload.patched_files),
            test_files=dict(payload.test_files),
            tools=tuple(payload.tools),
            cas_readonly_dir=payload.cas_readonly_dir,
            timeout_ms=payload.timeout_ms,
            max_memory_mb=payload.max_memory_mb,
        ),
        raise_on_failure=payload.raise_on_failure,
    )
    return Tier2TddVerifyResponse(
        passed=res.passed,
        red_reproduced=res.red_reproduced,
        red_exit_code=res.red_exit_code,
        red_stdout=res.red_stdout,
        green_verified=res.green_verified,
        green_tool_runs=list(res.green_tool_runs),
        container_cli_args=list(res.container_cli_args),
        duration_ms=res.duration_ms,
        trace_id=_trace(request),
    )


@router.get(
    "/api/v1/gates/sandbox/deployment-roles",
    response_model=DeploymentRolesListResponse,
    summary="List the 5 operational deployment roles isolating Docling (`Story 4.1a`, `M9`)",
    responses=PROBLEM_RESPONSES,
)
async def list_deployment_roles_endpoint(
    request: Request,
    persona_key: str | None = Query(default=None, min_length=1, max_length=64),
) -> DeploymentRolesListResponse:
    resolve_request_user(request, persona_key=persona_key)
    roles = list_deployment_role_specs()
    return DeploymentRolesListResponse(
        roles=[
            DeploymentRoleSchemaItem(
                role=r.role,
                description=r.description,
                entrypoint_command=list(r.entrypoint_command),
                required_extras=list(r.required_extras),
                loads_docling=r.loads_docling,
                forbidden_modules_in_process=list(r.forbidden_modules_in_process),
                supported_sandbox_tiers=list(r.supported_sandbox_tiers),
            )
            for r in roles
        ],
        trace_id=_trace(request),
    )


@router.post(
    "/api/v1/gates/agentic/evaluate",
    response_model=AgenticGateEvaluateResponse,
    summary=(
        "Evaluate an Agentic Gate via the 5-Lens DAG with Model Orthogonality & PII Scrubbing"
    ),
    responses=PROBLEM_RESPONSES,
)
async def evaluate_agentic_gate_endpoint(
    payload: AgenticGateEvaluateRequest,
    request: Request,
    persona_key: str | None = Query(default=None, min_length=1, max_length=64),
) -> AgenticGateEvaluateResponse:
    user = resolve_request_user(request, persona_key=persona_key)
    bootstrap_svc = get_bootstrap_service(request)
    canonical_ws_id, cleaned_run, cleaned_step = await _enforce_gate_eval_guards(
        request,
        user,
        workspace_id=payload.workspace_id,
        run_id=payload.run_id,
        step_execution_id=payload.step_execution_id,
    )
    normalized_payload = payload.model_copy(
        update={
            "workspace_id": canonical_ws_id,
            "run_id": cleaned_run,
            "step_execution_id": cleaned_step,
        }
    )
    res = await bootstrap_svc.gate_service.evaluate_agentic_gate_async(
        build_agentic_gate_input(normalized_payload)
    )
    return AgenticGateEvaluateResponse(
        evaluation=serialize_gate_evaluation(res.evaluation),
        routed_model_family=res.routed_model_family,
        routed_model_id=res.routed_model_id,
        routed_to_local_sovereign_model=res.routed_to_local_sovereign_model,
        cot_items_purged=res.cot_items_purged,
        pii_tokens_redacted=res.pii_tokens_redacted,
        rehydrated_summary=res.rehydrated_summary,
        lens_results=[f.to_dict() for f in res.lens_results],
        briefing_4blocks=res.briefing_4blocks.to_dict(),
        trace_id=_trace(request),
    )
