"""Pre-Stream Workspace Scope, Observer Mode & Server-Side READ_SOURCE Guards (`Story 26.1`)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from fastapi import Request

from orcia_api.dependencies._core_providers import (
    get_auth_service,
    get_configured_db_engine,
    get_permission_broker_service,
)
from orcia_api.dependencies._source_uri_canonicalizer import (
    canonicalize_source_uri,
    is_confidential_uri,
    matching_workspace_datasource_uris,
)
from orcia_api.dependencies._topology_sync import sync_evaluator_topology_from_pg
from orcia_core.bootstrap import list_workspace_datasources_from_postgres18
from orcia_core.kernel.errors import OrciaDomainError
from orcia_core.observability.logging import get_logger
from orcia_core.orchestration.errors import ObserverModeReadOnlyError, ScopeAccessDeniedError
from orcia_core.permissions.evaluator import _user_leads_node
from orcia_core.permissions.models import UserIdentity, WorkspaceAccessSummary

logger = get_logger("orcia.api.dependencies.assistant_guards")


def _is_observer_user(user: UserIdentity) -> bool:
    role = str(getattr(user, "platform_role", "") or "").strip().upper()
    roles = {str(r).strip().upper() for r in getattr(user, "roles", ())}
    return role in ("OBSERVER", "READ_ONLY_OBSERVER", "BU_DIRECTOR") or bool(
        roles & {"OBSERVER", "READ_ONLY_OBSERVER"}
    )


def _is_observer_request(request: Request, user: UserIdentity) -> bool:
    headers = getattr(request, "headers", None)
    raw_hdr = ""
    if headers is not None:
        raw_hdr = headers.get("x-orcia-access-mode") or headers.get("X-Orcia-Access-Mode") or ""
        if not raw_hdr and hasattr(headers, "items"):
            for key, val in headers.items():
                if str(key).lower() == "x-orcia-access-mode":
                    raw_hdr = str(val)
                    break
    return str(raw_hdr).strip().upper() == "READ_ONLY_OBSERVER" or _is_observer_user(user)


def require_not_observer_write(request: Request, user: UserIdentity) -> None:
    """Reject read-only observers pre-lookup (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`)."""
    if _is_observer_request(request, user):
        raise ObserverModeReadOnlyError(instance=str(request.url.path))


def _user_leads_org_or_ancestors(evaluator: Any, user: UserIdentity, org_unit_id: str) -> bool:
    node = evaluator.get_org_unit(org_unit_id)
    if node is None:
        return False
    if _user_leads_node(user, node) or (
        user.primary_org_unit_id == node.id and user.platform_role in ("TEAM_LEAD", "BU_LEAD")
    ):
        return True
    for anc_id in evaluator.get_ancestor_org_unit_ids(node.id):
        anc = evaluator.get_org_unit(anc_id)
        if anc is not None and (
            _user_leads_node(user, anc)
            or (
                user.primary_org_unit_id == anc.id
                and user.platform_role in ("TEAM_LEAD", "BU_LEAD")
            )
        ):
            return True
    return False


async def enforce_assistant_workspace_guard(
    request: Request,
    user: UserIdentity,
    scope_id: str,
    *,
    require_write: bool = True,
    require_manage: bool = False,
    scope_level: str = "WORKSPACE",
) -> WorkspaceAccessSummary | None:
    """Enforce pre-stream observer, leadership, and scope access via MatrixPermissionEvaluator."""
    instance = str(request.url.path)
    if (require_write or require_manage) and _is_observer_request(request, user):
        raise ObserverModeReadOnlyError(instance=instance)

    auth_svc = get_auth_service(request)
    await sync_evaluator_topology_from_pg(request, auth_svc)
    evaluator = auth_svc.evaluator

    clean_scope = (scope_id or "").strip()
    if not clean_scope:
        raise ScopeAccessDeniedError(
            detail_override="Workspace or scope identifier is required.", instance=instance
        )

    is_admin = user.platform_role == "PLATFORM_ADMIN" or "PLATFORM_ADMIN" in user.roles
    norm_level = (scope_level or "WORKSPACE").strip().upper()
    if norm_level == "TEAM":
        org_node = evaluator.get_org_unit(clean_scope)
        if org_node is None or not (
            is_admin or _user_leads_org_or_ancestors(evaluator, user, org_node.id)
        ):
            raise ScopeAccessDeniedError(instance=instance)
        return None

    if norm_level == "GLOBAL":
        if clean_scope != "scope-global":
            raise ScopeAccessDeniedError(instance=instance)
        if (require_write or require_manage) and not is_admin:
            raise ScopeAccessDeniedError(instance=instance)
        is_partner_external = (
            user.human_profile_archetype == "PARTNER_EXTERNAL" or "PARTNER_EXTERNAL" in user.roles
        )
        if is_partner_external:
            raise ScopeAccessDeniedError(instance=instance)
        return None

    access = evaluator.resolve_workspace_access(user, clean_scope)
    if access is None:
        raise ScopeAccessDeniedError(instance=instance)
    if (require_write or require_manage) and access.access_mode == "READ_ONLY_OBSERVER":
        raise ObserverModeReadOnlyError(instance=instance)
    if require_manage and not (
        is_admin
        or _user_leads_org_or_ancestors(evaluator, user, access.workspace.owner_org_unit_id)
    ):
        raise ScopeAccessDeniedError(
            detail_override="Workspace or ancestor leadership required for governance changes.",
            instance=instance,
        )
    return access


async def can_user_manage_workspace_governance(
    request: Request,
    user: UserIdentity,
    workspace_id: str,
) -> bool:
    """Return True when `user` is allowed to manage Mode A/B governance on `workspace_id`."""
    try:
        await enforce_assistant_workspace_guard(
            request,
            user,
            workspace_id,
            require_write=True,
            require_manage=True,
            scope_level="GLOBAL" if workspace_id == "scope-global" else "WORKSPACE",
        )
        return True
    except OrciaDomainError:
        return False


async def resolve_assistant_workspace_uuid(
    request: Request,
    workspace_id: str | None,
) -> str:
    """Resolve workspace slug or UUID to canonical workspace UUID (`GLOBAL` fallback)."""
    clean = (workspace_id or "").strip()
    if not clean or clean == "scope-global":
        return "GLOBAL"
    auth_svc = getattr(request.app.state, "auth_service", None)
    if auth_svc is None:
        return clean
    ws = auth_svc.evaluator.get_workspace(clean)
    if ws is None:
        await sync_evaluator_topology_from_pg(request, auth_svc)
        ws = auth_svc.evaluator.get_workspace(clean)
    return ws.id if ws is not None else clean


def filter_allowed_source_uris_with_evaluator(
    evaluator: Any,
    broker: Any,
    user: UserIdentity,
    *,
    workspace_id: str,
    candidate_uris: tuple[str, ...],
    workspace_datasource_uris: tuple[str, ...] = (),
    is_observer: bool = False,
) -> frozenset[str]:
    """Synchronously evaluate `READ_SOURCE` & `CONFIDENTIAL_RESTRICTED` per URI (`AD-21`)."""
    if not candidate_uris:
        return frozenset()
    ws = evaluator.get_workspace(workspace_id)
    resolved_ws_id = ws.id if ws is not None else workspace_id
    ws_access = evaluator.resolve_workspace_access(user, ws.id) if ws is not None else None
    if ws is not None and ws_access is None:
        return frozenset()

    effective_ds_uris = (
        workspace_datasource_uris if (ws is not None and ws_access is not None) else ()
    )
    effective_observer = (
        bool(is_observer)
        or _is_observer_user(user)
        or (ws_access is not None and ws_access.access_mode == "READ_ONLY_OBSERVER")
    )

    allowed: set[str] = set()
    user_roles = {user.platform_role, *user.roles, *user.transverse_groups}
    for uri in candidate_uris:
        if is_confidential_uri(uri):
            continue
        canonical_uri = canonicalize_source_uri(uri)
        is_blackboard = canonical_uri is not None and (
            canonical_uri.startswith(f"orcia://blackboard/{resolved_ws_id}/")
            or canonical_uri.startswith(f"orcia://blackboard/{workspace_id}/")
        )
        matching_bases = (
            matching_workspace_datasource_uris(uri, effective_ds_uris)
            if (effective_ds_uris and canonical_uri is not None)
            else ()
        )
        slash_variants = tuple(f"{b}/" for b in (canonical_uri, *matching_bases) if b)
        acl_keys = tuple(
            dict.fromkeys(u for u in (uri, canonical_uri, *matching_bases, *slash_variants) if u)
        )
        matched_acls: dict[str, Any] = {}
        for key in acl_keys:
            acl = evaluator.get_catalog_acl_by_uri(key)
            if acl is not None:
                matched_acls.setdefault(str(acl.resource_id), acl)
        if matched_acls:
            if effective_observer and not is_blackboard:
                continue
            acl_allowed = True
            for acl in matched_acls.values():
                try:
                    eff, _ = evaluator.evaluate_catalog_resource(
                        user,
                        acl.resource_id,
                        workspace_id=resolved_ws_id,
                        require_read_source=True,
                    )
                    if not eff.can_read_source:
                        acl_allowed = False
                        break
                except OrciaDomainError:
                    acl_allowed = False
                    break
            if acl_allowed:
                allowed.add(uri)
            continue

        if is_blackboard:
            allowed.add(uri)
            continue
        if effective_observer:
            continue
        if matching_bases:
            allowed.add(uri)
            continue

        if broker is not None:
            try:
                policy = broker.resolve_matching_policy(uri)
                has_cred = broker.has_passthrough_credential(user.id, policy.connector_scheme, uri)
                if policy.required_role in user_roles or has_cred:
                    allowed.add(uri)
            except OrciaDomainError:
                pass

    return frozenset(allowed)


async def _load_active_workspace_datasource_uris(
    request: Request,
    *,
    resolved_workspace_id: str,
) -> tuple[str, ...]:
    engine = get_configured_db_engine(request)
    if engine is None:
        return ()
    try:
        records = await list_workspace_datasources_from_postgres18(
            engine, workspace_id=resolved_workspace_id
        )
    except Exception as exc:
        logger.warning(
            "assistant_workspace_datasource_uri_load_failed",
            workspace_id=resolved_workspace_id,
            error_type=type(exc).__name__,
        )
        return ()
    target_ws = resolved_workspace_id.lower()
    seen: dict[str, None] = {}
    for rec in records:
        clean_uri = rec.uri.strip()
        if (
            clean_uri
            and rec.workspace_id.lower() == target_ws
            and rec.sync_status != "PAUSED_REFERENT_RENEWAL_REQUIRED"
        ):
            seen.setdefault(clean_uri, None)
    return tuple(seen.keys())


async def prepare_server_source_uri_authorizer(
    request: Request,
    user: UserIdentity,
    *,
    workspace_id: str,
) -> Callable[[tuple[str, ...]], frozenset[str]]:
    """Sync PG18 topology once and return a sync URI authorizer closure for Node 3."""
    auth_svc = get_auth_service(request)
    await sync_evaluator_topology_from_pg(request, auth_svc)
    evaluator = auth_svc.evaluator
    broker = getattr(request.app.state, "permission_broker_service", None)
    if broker is None:
        try:
            broker = get_permission_broker_service(request)
        except RuntimeError:
            broker = None
    get_ws = getattr(evaluator, "get_workspace", None)
    ws = get_ws(workspace_id) if callable(get_ws) else None
    resolved_ws_id = str(ws.id) if ws is not None else workspace_id

    async def _hydrate_broker() -> None:
        if broker is not None and hasattr(broker, "list_policies_async"):
            await broker.list_policies_async()

    async def _load_ds() -> tuple[str, ...]:
        if ws is None:
            return ()
        return await _load_active_workspace_datasource_uris(
            request, resolved_workspace_id=resolved_ws_id
        )

    _, workspace_ds_uris = await asyncio.gather(_hydrate_broker(), _load_ds())
    is_observer = _is_observer_request(request, user)
    return lambda uris: filter_allowed_source_uris_with_evaluator(
        evaluator,
        broker,
        user,
        workspace_id=workspace_id,
        candidate_uris=uris,
        workspace_datasource_uris=workspace_ds_uris,
        is_observer=is_observer,
    )


async def resolve_server_allowed_source_uris(
    request: Request,
    user: UserIdentity,
    *,
    workspace_id: str,
    candidate_uris: tuple[str, ...],
) -> frozenset[str]:
    """Compute server-side `READ_SOURCE` allowlist via Catalog ACLs and Permission Broker."""
    if not candidate_uris:
        return frozenset()
    authorizer = await prepare_server_source_uri_authorizer(
        request, user, workspace_id=workspace_id
    )
    return authorizer(candidate_uris)


__all__ = [
    "can_user_manage_workspace_governance",
    "enforce_assistant_workspace_guard",
    "filter_allowed_source_uris_with_evaluator",
    "prepare_server_source_uri_authorizer",
    "require_not_observer_write",
    "resolve_assistant_workspace_uuid",
    "resolve_server_allowed_source_uris",
]
