"""Centralized anti-IDOR, scope, run, observer-mode, and auth guards (`ACTION_ITEM-32.1`)."""

from __future__ import annotations

from uuid import UUID

from fastapi import Request

from orcia_api.dependencies import get_auth_service, get_orchestration_service
from orcia_api.routers._finops_auth_guards import enforce_observer_headers_guard
from orcia_api.routers._finops_scope_guards import (
    resolve_run_workspace_server_side,
    sync_evaluator_topology_from_pg,
)
from orcia_api.routers._orchestration_sql_hydration import (
    hydrate_run_from_sql_if_missing,
    resolve_optional_sql_orchestration_repo,
)
from orcia_api.routers.auth import resolve_request_user
from orcia_core.permissions.errors import (
    ObserverModeReadOnlyError,
    ResourceNotFoundError,
    ScopeAccessDeniedError,
)
from orcia_core.permissions.models import UserIdentity, WorkspaceAccessSummary, WorkspaceEntity

_OBSERVER_ROLES: frozenset[str] = frozenset({"OBSERVER", "READ_ONLY_OBSERVER", "BU_DIRECTOR"})


def _parse_optional_uuid(value: str | None) -> UUID | None:
    if not value or not value.strip():
        return None
    try:
        return UUID(value.strip())
    except (ValueError, TypeError, AttributeError):
        return None


def _is_valid_uuid(value: str | None) -> bool:
    return _parse_optional_uuid(value) is not None


def _same_identifier(candidate: str, expected_str: str, expected_uuid: UUID | None) -> bool:
    if expected_uuid is not None:
        return _parse_optional_uuid(candidate) == expected_uuid
    return candidate.strip() == expected_str


def _is_private_workspace_forbidden(ws: WorkspaceEntity, user: UserIdentity) -> bool:
    return ws.ui_visibility_mode == "PRIVATE_USER" and (
        ws.personal_owner_user_id is None or str(ws.personal_owner_user_id) != str(user.id)
    )


def enforce_observer_mode_guard(request: Request, user: UserIdentity) -> None:
    """Reject `READ_ONLY_OBSERVER`, `OBSERVER`, and `BU_DIRECTOR` callers (`403`)."""
    enforce_observer_headers_guard(request, user)
    archetype = str(getattr(user, "human_profile_archetype", "") or "").strip().upper()
    role_set = {
        str(user.platform_role).strip().upper(),
        *(str(r).strip().upper() for r in user.roles),
        *(({archetype}) if archetype else ()),
    }
    if role_set & _OBSERVER_ROLES:
        raise ObserverModeReadOnlyError(instance=str(request.url.path))


def authorize_settings_admin_connector_access(request: Request, user: UserIdentity) -> None:
    """Enforce observer guard and `PLATFORM_ADMIN` / `SECOPS` RBAC on connector test bench."""
    enforce_observer_mode_guard(request, user)
    role_set = {
        str(user.platform_role).strip().upper(),
        *(str(r).strip().upper() for r in user.roles),
    }
    if not (role_set & {"PLATFORM_ADMIN", "SECOPS"}):
        raise ScopeAccessDeniedError(instance=str(request.url.path))


async def enforce_workspace_read_access(
    request: Request,
    user: UserIdentity,
    workspace_id: str,
) -> WorkspaceAccessSummary:
    """Sync PG18 topology and enforce read-level `ScopeAccessGuard` on `workspace_id`."""
    path = str(request.url.path)
    auth_svc = get_auth_service(request)
    await sync_evaluator_topology_from_pg(request, auth_svc)
    ws = auth_svc.evaluator.get_workspace(workspace_id)
    if ws is None:
        raise ResourceNotFoundError(instance=path)
    if _is_private_workspace_forbidden(ws, user):
        raise ScopeAccessDeniedError(instance=path)
    access = auth_svc.evaluator.resolve_workspace_access(user, ws.id)
    if access is None:
        raise ScopeAccessDeniedError(instance=path)
    return access


async def enforce_workspace_write_access(
    request: Request,
    user: UserIdentity,
    workspace_id: str,
) -> WorkspaceAccessSummary:
    """Enforce observer rejection, PG18 topology sync, and mutation `ScopeAccessGuard`."""
    path = str(request.url.path)
    enforce_observer_mode_guard(request, user)
    auth_svc = get_auth_service(request)
    await sync_evaluator_topology_from_pg(request, auth_svc)
    ws = auth_svc.evaluator.get_workspace(workspace_id)
    if ws is None:
        raise ResourceNotFoundError(instance=path)
    if _is_private_workspace_forbidden(ws, user):
        raise ScopeAccessDeniedError(instance=path)
    return auth_svc.evaluator.enforce_scope_mutation_guard(user, ws.id, instance=path)


async def resolve_optional_run_workspace(request: Request, run_id: str) -> str | None:
    """Resolve `run_id -> workspace_id` server-side from PG18 or hydrated engine memory."""
    cleaned_run = (run_id or "").strip()
    run_uuid = _parse_optional_uuid(cleaned_run)
    if run_uuid is not None:
        pg_ws = await resolve_run_workspace_server_side(request, str(run_uuid))
        if pg_ws is not None:
            return pg_ws
    orch_svc = get_orchestration_service(request)
    mem_run = next(
        (r for r in orch_svc.runs if _same_identifier(r.id, cleaned_run, run_uuid)), None
    )
    if mem_run is not None:
        return str(mem_run.workspace_id)
    if run_uuid is not None and getattr(request.app.state, "db_engine", None) is not None:
        await hydrate_run_from_sql_if_missing(request, orch_svc, str(run_uuid))
        hydrated_run = next(
            (r for r in orch_svc.runs if _same_identifier(r.id, cleaned_run, run_uuid)), None
        )
        if hydrated_run is not None:
            return str(hydrated_run.workspace_id)
    return None


async def enforce_run_access(
    request: Request,
    user: UserIdentity,
    run_id: str,
    *,
    require_write: bool = False,
) -> str:
    """Resolve `run_id -> workspace_id` server-side and enforce read or write `ScopeAccessGuard`."""
    if require_write:
        enforce_observer_mode_guard(request, user)
    ws_id = await resolve_optional_run_workspace(request, run_id)
    if ws_id is None:
        raise ResourceNotFoundError(instance=str(request.url.path))
    if require_write:
        await enforce_workspace_write_access(request, user, ws_id)
    else:
        await enforce_workspace_read_access(request, user, ws_id)
    return ws_id


async def enforce_run_workspace_consistency(
    request: Request,
    *,
    run_id: str,
    expected_workspace_id: str,
    require_existing: bool = False,
) -> None:
    """Reject cross-workspace `run_id` mismatches (`403`) and missing runs if required (`404`)."""
    resolved_ws_id = await resolve_optional_run_workspace(request, run_id)
    if resolved_ws_id is None:
        if require_existing:
            raise ResourceNotFoundError(instance=str(request.url.path))
        return
    auth_svc = get_auth_service(request)
    await sync_evaluator_topology_from_pg(request, auth_svc)
    exp_ws = auth_svc.evaluator.get_workspace(expected_workspace_id)
    canonical_expected = exp_ws.id if exp_ws is not None else expected_workspace_id
    if str(resolved_ws_id) != str(canonical_expected):
        raise ScopeAccessDeniedError(instance=str(request.url.path))


async def enforce_step_execution_exists(
    request: Request,
    *,
    run_id: str,
    step_execution_id: str,
) -> None:
    """Verify `(run_id, step_execution_id)` exists in PG18 or L1a blackboard memory (`404`)."""
    path = str(request.url.path)
    cleaned_run = (run_id or "").strip()
    cleaned_step = (step_execution_id or "").strip()
    if not cleaned_run or not cleaned_step:
        raise ResourceNotFoundError(instance=path)
    run_uuid = _parse_optional_uuid(cleaned_run)
    step_uuid = _parse_optional_uuid(cleaned_step)
    sql_repo = resolve_optional_sql_orchestration_repo(request)
    if sql_repo is not None:
        if run_uuid is None or step_uuid is None:
            raise ResourceNotFoundError(instance=path)
        sql_steps = await sql_repo.list_step_executions(str(run_uuid))
        if any(
            _same_identifier(s.id, cleaned_step, step_uuid)
            and _same_identifier(s.run_id, cleaned_run, run_uuid)
            for s in sql_steps
        ):
            return
        raise ResourceNotFoundError(instance=path)
    orch_svc = get_orchestration_service(request)
    lookup_run = str(run_uuid) if run_uuid is not None else cleaned_run
    mem_steps = orch_svc.engine.blackboard.list_step_executions(lookup_run)
    if any(
        _same_identifier(s.id, cleaned_step, step_uuid)
        and _same_identifier(s.run_id, cleaned_run, run_uuid)
        for s in mem_steps
    ):
        return
    raise ResourceNotFoundError(instance=path)


async def resolve_authorized_workspace_ids(
    request: Request,
    user: UserIdentity,
    requested_workspace_id: str | None = None,
) -> set[str]:
    """Return authorized workspace IDs; fail closed if explicit scope is denied/missing."""
    auth_svc = get_auth_service(request)
    await sync_evaluator_topology_from_pg(request, auth_svc)
    if requested_workspace_id is not None:
        access = await enforce_workspace_read_access(request, user, requested_workspace_id)
        return {access.workspace.id}
    return {
        access.workspace.id
        for access in auth_svc.evaluator.resolve_accessible_workspaces(user)
        if not _is_private_workspace_forbidden(access.workspace, user)
    }


def authorize_authenticated_help_access(request: Request) -> UserIdentity:
    """Enforce authenticated identity on contextual help resolution (`401`/`403`)."""
    user = resolve_request_user(request)
    if not getattr(user, "id", None):
        raise ScopeAccessDeniedError(instance=str(request.url.path))
    return user
