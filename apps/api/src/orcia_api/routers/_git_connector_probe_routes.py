"""Ed25519 SSH Deploy Key & Live Git Probe routes for Connectors and Datasources."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Body, Path, Query, Request

from orcia_api.dependencies import get_auth_service, get_or_create_shared_db_engine
from orcia_api.dependencies._core_providers import is_pg_runtime_active
from orcia_api.routers._workspace_datasources_helpers import (
    enforce_datasource_mutation_access,
    enforce_personal_workspace_isolation,
    trace_id_for_request,
)
from orcia_api.routers.auth import resolve_request_user
from orcia_api.schemas.enterprise_connectors import (
    GitProbeRequest,
    GitProbeResponse,
    SshDeployKeyResponse,
)
from orcia_connectors.git_probe import GitCommandRunner, probe_git_remote
from orcia_core.bootstrap import (
    generate_and_store_connector_ssh_key_on_postgres18,
    generate_and_store_datasource_ssh_key_on_postgres18,
    load_connector_probe_credentials_on_postgres18,
    load_datasource_probe_credentials_on_postgres18,
)
from orcia_core.permissions import (
    ADMIN_MODULE_ALLOWED_ROLES,
    can_manage_workspace_codegraph,
)
from orcia_core.permissions.enterprise_connectors import (
    EnterpriseConnectorsGovernanceService,
    validate_probe_target_matches_bound_uri,
)
from orcia_core.permissions.errors import (
    CodegraphWorkspaceLeadRequiredError,
    ObserverModeReadOnlyError,
    ResourceNotFoundError,
    ScopeAccessDeniedError,
)

connectors_git_probe_router = APIRouter()
datasources_git_probe_router = APIRouter()


def _enforce_admin_mutation(request: Request, *, persona_key: str | None = None) -> Any:
    access_mode_hdr = request.headers.get("x-orcia-access-mode", "").strip().upper()
    observer_hdr = request.headers.get("x-orcia-observer-mode", "").strip().lower()
    active_hat = request.headers.get("x-orcia-active-hat", "").strip().upper()
    if (
        access_mode_hdr == "READ_ONLY_OBSERVER"
        or observer_hdr in ("1", "true", "yes")
        or active_hat == "OBSERVER"
    ):
        raise ObserverModeReadOnlyError(instance=str(request.url.path))
    effective_persona = persona_key or request.headers.get("x-orcia-persona", "").strip() or None
    user = resolve_request_user(request, persona_key=effective_persona)
    if user.platform_role == "OBSERVER":
        raise ObserverModeReadOnlyError(instance=str(request.url.path))
    if active_hat and active_hat not in (*ADMIN_MODULE_ALLOWED_ROLES, "SECOPS"):
        raise ScopeAccessDeniedError(instance=str(request.url.path))
    if (
        user.platform_role not in ADMIN_MODULE_ALLOWED_ROLES
        and user.human_profile_archetype != "SECOPS"
    ):
        raise ScopeAccessDeniedError(instance=str(request.url.path))
    return user


def _enforce_datasource_ssh_key_access(request: Request, user: Any) -> None:
    """Verify lead/admin role from trusted user attributes; active-hat may only restrict."""
    roles: set[str] = set()
    if getattr(user, "platform_role", None):
        roles.add(str(user.platform_role).strip().upper())
    if getattr(user, "human_profile_archetype", None):
        roles.add(str(user.human_profile_archetype).strip().upper())
    if not can_manage_workspace_codegraph(roles):
        raise CodegraphWorkspaceLeadRequiredError(instance=str(request.url.path))
    active_hat = request.headers.get("x-orcia-active-hat", "").strip().upper()
    if active_hat and not can_manage_workspace_codegraph({active_hat}):
        raise CodegraphWorkspaceLeadRequiredError(instance=str(request.url.path))


def _get_in_memory_service(request: Request) -> EnterpriseConnectorsGovernanceService:
    svc: EnterpriseConnectorsGovernanceService | None = getattr(
        request.app.state, "enterprise_connectors_service", None
    )
    if svc is None:
        auth_svc = get_auth_service(request)
        svc = EnterpriseConnectorsGovernanceService(vault_cipher=auth_svc.vault_cipher)
        request.app.state.enterprise_connectors_service = svc
    return svc


@connectors_git_probe_router.post(
    "/settings/connectors/{connector_id}/ssh-key",
    response_model=SshDeployKeyResponse,
    summary="Generate and vault an Ed25519 SSH deploy key for an Enterprise Connector",
)
async def generate_connector_ssh_deploy_key(
    request: Request,
    connector_id: Annotated[str, Path()],
    persona: Annotated[str | None, Query(alias="persona")] = None,
) -> SshDeployKeyResponse:
    _enforce_admin_mutation(request, persona_key=persona)
    auth_svc = get_auth_service(request)
    if is_pg_runtime_active():
        engine = get_or_create_shared_db_engine(request)
        meta = await generate_and_store_connector_ssh_key_on_postgres18(
            engine,
            connector_id=connector_id,
            cipher=auth_svc.vault_cipher,
            instance=str(request.url.path),
        )
        return SshDeployKeyResponse(
            target_id=meta.target_id,
            ssh_public_key=meta.ssh_public_key,
            ssh_key_fingerprint=meta.ssh_key_fingerprint,
            updated_at_iso=meta.updated_at_iso,
            trace_id=trace_id_for_request(request),
        )

    svc = _get_in_memory_service(request)
    rec = svc.generate_connector_ssh_key(connector_id, instance=str(request.url.path))
    assert rec.ssh_public_key is not None and rec.ssh_key_fingerprint is not None
    return SshDeployKeyResponse(
        target_id=rec.id,
        ssh_public_key=rec.ssh_public_key,
        ssh_key_fingerprint=rec.ssh_key_fingerprint,
        updated_at_iso=rec.updated_at_iso,
        trace_id=trace_id_for_request(request),
    )


@connectors_git_probe_router.post(
    "/settings/connectors/{connector_id}/probe",
    response_model=GitProbeResponse,
    summary="Run a live Git reachability probe using connector credentials",
)
async def probe_enterprise_connector_git(
    request: Request,
    connector_id: Annotated[str, Path()],
    payload: Annotated[GitProbeRequest | None, Body()] = None,
    persona: Annotated[str | None, Query(alias="persona")] = None,
) -> GitProbeResponse:
    user = _enforce_admin_mutation(request, persona_key=persona)
    auth_svc = get_auth_service(request)
    uid = user.email or user.id
    path = str(request.url.path)

    pat_token: str | None = None
    ssh_pem: str | None = None
    default_uri: str
    if is_pg_runtime_active():
        engine = get_or_create_shared_db_engine(request)
        creds = await load_connector_probe_credentials_on_postgres18(
            engine,
            connector_id=connector_id,
            cipher=auth_svc.vault_cipher,
            user_id=uid,
            instance=path,
        )
        default_uri = creds.target_uri
        pat_token = creds.pat_token
        ssh_pem = creds.ssh_private_key_pem
    else:
        svc = _get_in_memory_service(request)
        rec, pat_token, ssh_pem = svc.resolve_connector_probe_secrets(
            connector_id, user_id=uid, instance=path
        )
        default_uri = rec.base_url

    target_uri = (payload.repository_uri or "").strip() if payload else ""
    effective_uri = target_uri or default_uri
    validate_probe_target_matches_bound_uri(effective_uri, default_uri, instance=path)
    runner: GitCommandRunner | None = getattr(request.app.state, "git_probe_runner", None)
    result = await probe_git_remote(
        effective_uri,
        pat_token=pat_token,
        ssh_private_key_pem=ssh_pem,
        target_ref=payload.target_ref if payload else None,
        instance=path,
        runner=runner,
    )
    return GitProbeResponse(
        reachable=result.reachable,
        status_code=result.status_code,
        head_sha=result.head_sha,
        latency_ms=result.latency_ms,
        remediation=result.remediation,
        normalized_uri=result.normalized_uri,
        trace_id=trace_id_for_request(request),
    )


@datasources_git_probe_router.post(
    "/{workspace_id}/datasources/{datasource_id}/ssh-key",
    response_model=SshDeployKeyResponse,
    summary="Generate and vault an Ed25519 SSH deploy key for a workspace datasource",
)
async def generate_datasource_ssh_deploy_key(
    request: Request,
    workspace_id: Annotated[str, Path()],
    datasource_id: Annotated[str, Path()],
    persona: Annotated[str | None, Query(alias="persona")] = None,
) -> SshDeployKeyResponse:
    user = enforce_datasource_mutation_access(request, persona_key=persona)
    await enforce_personal_workspace_isolation(request, user, workspace_id, require_write=True)
    _enforce_datasource_ssh_key_access(request, user)

    if not is_pg_runtime_active():
        raise ResourceNotFoundError(instance=str(request.url.path))
    auth_svc = get_auth_service(request)
    engine = get_or_create_shared_db_engine(request)
    meta = await generate_and_store_datasource_ssh_key_on_postgres18(
        engine,
        workspace_id=workspace_id,
        datasource_id=datasource_id,
        cipher=auth_svc.vault_cipher,
        instance=str(request.url.path),
    )
    return SshDeployKeyResponse(
        target_id=meta.target_id,
        ssh_public_key=meta.ssh_public_key,
        ssh_key_fingerprint=meta.ssh_key_fingerprint,
        updated_at_iso=meta.updated_at_iso,
        trace_id=trace_id_for_request(request),
    )


@datasources_git_probe_router.post(
    "/{workspace_id}/datasources/{datasource_id}/probe",
    response_model=GitProbeResponse,
    summary="Run a live Git reachability probe for a workspace datasource",
)
async def probe_workspace_datasource_git(
    request: Request,
    workspace_id: Annotated[str, Path()],
    datasource_id: Annotated[str, Path()],
    payload: Annotated[GitProbeRequest | None, Body()] = None,
    persona: Annotated[str | None, Query(alias="persona")] = None,
) -> GitProbeResponse:
    user = enforce_datasource_mutation_access(request, persona_key=persona)
    await enforce_personal_workspace_isolation(request, user, workspace_id, require_write=True)

    path = str(request.url.path)
    if not is_pg_runtime_active():
        raise ResourceNotFoundError(instance=path)
    auth_svc = get_auth_service(request)
    engine = get_or_create_shared_db_engine(request)
    creds = await load_datasource_probe_credentials_on_postgres18(
        engine,
        workspace_id=workspace_id,
        datasource_id=datasource_id,
        cipher=auth_svc.vault_cipher,
        user_id=user.email or user.id,
        instance=path,
    )
    target_uri = (payload.repository_uri or "").strip() if payload else ""
    effective_uri = target_uri or creds.target_uri
    validate_probe_target_matches_bound_uri(effective_uri, creds.target_uri, instance=path)
    runner: GitCommandRunner | None = getattr(request.app.state, "git_probe_runner", None)
    result = await probe_git_remote(
        effective_uri,
        pat_token=creds.pat_token,
        ssh_private_key_pem=creds.ssh_private_key_pem,
        target_ref=(payload.target_ref if payload and payload.target_ref else creds.target_ref),
        instance=path,
        runner=runner,
    )
    return GitProbeResponse(
        reachable=result.reachable,
        status_code=result.status_code,
        head_sha=result.head_sha,
        latency_ms=result.latency_ms,
        remediation=result.remediation,
        normalized_uri=result.normalized_uri,
        trace_id=trace_id_for_request(request),
    )
