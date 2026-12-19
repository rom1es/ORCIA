"""Governed Tier 2 Webview `plugin-tool-call` Bridge Router (`AD-26`, `PREREQ-26.5`)."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Request

from orcia_api.dependencies import (
    build_assistant_tool_catalog_context_async,
    get_auth_service,
    get_governed_assistant_tool_router,
    get_platform_settings_service,
    get_workspace_packs_service,
)
from orcia_api.routers._finops_auth_guards import enforce_observer_headers_guard
from orcia_api.routers._finops_scope_guards import sync_evaluator_topology_from_pg
from orcia_api.routers._workspace_packs_guards import trace_id_for
from orcia_api.routers.auth import PROBLEM_RESPONSES
from orcia_api.schemas.assistant_plugin_tools import (
    PluginToolCallRequest,
    PluginToolCallResponse,
)
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.packs import WorkspacePacksService
from orcia_core.packs.errors import Tier2PluginApprovalRequiredError
from orcia_core.permissions import PlatformSettingsService, UserIdentity, normalize_sha256_digest
from orcia_core.permissions.errors import (
    AuthenticationRequiredError,
    ObserverModeReadOnlyError,
    ResourceNotFoundError,
    ScopeAccessDeniedError,
    ValidationDomainError,
    WorkspaceUuidRequiredError,
)
from orcia_core.ports.assistant_tool_executor_port import (
    AssistantToolExecutionRequest,
    AssistantToolExecutionResult,
    AssistantToolExecutorPort,
)

ACCESS_COOKIE_NAME: str = "orcia_access_token"
_PLUGIN_RESPONSES = {
    400: PROBLEM_RESPONSES[422],
    **PROBLEM_RESPONSES,
}

router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/assistant/turns/{turn_id}",
    tags=["Assistant Plugin Tool Bridge (AD-26)"],
    responses=_PLUGIN_RESPONSES,
)

WorkspacePacksSvcDep = Annotated[WorkspacePacksService, Depends(get_workspace_packs_service)]
ToolRouterDep = Annotated[AssistantToolExecutorPort, Depends(get_governed_assistant_tool_router)]
SettingsSvcDep = Annotated[PlatformSettingsService, Depends(get_platform_settings_service)]


def _rehydrate_strict_user(request: Request) -> UserIdentity:
    """Rehydrate `UserIdentity` strictly from Bearer header or `HttpOnly` access cookie."""
    path = str(request.url.path)
    raw_auth = (request.headers.get("Authorization") or "").strip()
    if not raw_auth:
        cookie_tok = (request.cookies.get(ACCESS_COOKIE_NAME) or "").strip()
        if cookie_tok:
            raw_auth = f"Bearer {cookie_tok}"
    if not raw_auth:
        raise AuthenticationRequiredError(instance=path)
    auth_svc = get_auth_service(request)
    try:
        return auth_svc.resolve_user(persona_key=None, bearer_token=raw_auth)
    except ResourceNotFoundError:
        cached_user: UserIdentity | None = getattr(request.state, "resolved_bearer_user", None)
        if cached_user is not None:
            auth_svc.register_user(cached_user)
            return auth_svc.resolve_user(persona_key=None, bearer_token=raw_auth)
        raise


def _validate_concrete_workspace_uuid(workspace_id: str, *, instance: str) -> str:
    """Explicitly reject empty, `'scope-global'`, `'global'`, or non-UUID workspace IDs."""
    raw = (workspace_id or "").strip()
    if not raw or raw.lower() in ("scope-global", "global"):
        raise WorkspaceUuidRequiredError(
            detail_override=(
                "TIER2_WEBVIEW plugin-tool-call requires a concrete workspace UUID; "
                f"{raw!r} is rejected."
            ),
            instance=instance,
        )
    try:
        return str(UUID(raw))
    except (ValueError, TypeError) as exc:
        raise WorkspaceUuidRequiredError(
            detail_override=f"Invalid workspace UUID for plugin-tool-call: {raw!r}.",
            instance=instance,
        ) from exc


def _extract_denial_reason_code(result: AssistantToolExecutionResult) -> str:
    for ev in result.sse_events:
        if ev.event == "tool_result":
            code = str(ev.data.get("reason_code") or "").strip()
            if code:
                return code
    return "ERR_SCOPE_ACCESS_DENIED"


def _compute_delegated_permissions(
    *,
    user_permissions: frozenset[str],
    declared_permissions: frozenset[str],
    asset_sha256: str | None,
    settings_svc: PlatformSettingsService,
) -> frozenset[str]:
    """Compute `user_perms ∩ plugin_perms` capped at `{'read'}` unless server-approved."""
    allowed_ceiling = {"read"}
    if asset_sha256:
        norm_sha = normalize_sha256_digest(asset_sha256)
        if (
            norm_sha is not None
            and norm_sha in settings_svc.get_tier2_approved_digests()
            and norm_sha in settings_svc.get_tier2_execute_approved_digests()
        ):
            allowed_ceiling.add("execute")
    eff_plugin_perms = {p.strip().lower() for p in declared_permissions if p.strip()}
    capped_plugin_perms = eff_plugin_perms & allowed_ceiling
    eff_user_perms = {p.strip().lower() for p in user_permissions if p.strip()}
    return frozenset(eff_user_perms & capped_plugin_perms)


def _to_response(
    result: AssistantToolExecutionResult,
    *,
    plugin_id: str,
    pack_bundle_id: str,
    trace_id: str,
) -> PluginToolCallResponse:
    return PluginToolCallResponse(
        tool_call_id=result.tool_call_id,
        tool_name=result.tool_name,
        verdict=result.verdict,
        delimited_output=result.delimited_output,
        raw_scrubbed_summary=result.raw_scrubbed_summary,
        audit_event_type=result.audit_event_type,
        audit_ledger_id=result.audit_ledger_id,
        outbox_event_id=result.outbox_event_id,
        deduplicated=result.deduplicated,
        latency_ms=result.latency_ms,
        pii_redacted_count=result.pii_redacted_count,
        approval_proposal=result.approval_proposal,
        origin="TIER2_WEBVIEW",
        plugin_id=plugin_id,
        pack_bundle_id=pack_bundle_id,
        trace_id=trace_id,
    )


@router.post("/plugin-tool-call", response_model=PluginToolCallResponse)
async def invoke_plugin_tool_call(
    workspace_id: Annotated[str, Path(min_length=1, max_length=128)],
    turn_id: Annotated[str, Path(min_length=1, max_length=128)],
    payload: PluginToolCallRequest,
    request: Request,
    packs_svc: WorkspacePacksSvcDep,
    tool_router: ToolRouterDep,
    settings_svc: SettingsSvcDep,
) -> PluginToolCallResponse:
    """Execute a governed Tier 2 Webview `orcia.callTool` request through Steps A–E (`AD-26`)."""
    path = str(request.url.path)
    user = _rehydrate_strict_user(request)
    ws_uuid = _validate_concrete_workspace_uuid(workspace_id, instance=path)
    clean_turn_id = turn_id.strip()
    if not clean_turn_id:
        raise ValidationDomainError(
            detail_override="turn_id must not be empty or whitespace.", instance=path
        )
    trace_id = trace_id_for(request)
    call_id = (payload.tool_call_id or "").strip() or new_uuid7_str()

    enforce_observer_headers_guard(request, user)
    if (
        user.platform_role in ("OBSERVER", "READ_ONLY_OBSERVER", "BU_DIRECTOR")
        or "OBSERVER" in user.roles
        or "READ_ONLY_OBSERVER" in user.roles
    ):
        raise ObserverModeReadOnlyError(instance=path)

    auth_svc = get_auth_service(request)
    await sync_evaluator_topology_from_pg(request, auth_svc)
    ws = auth_svc.evaluator.get_workspace(ws_uuid)
    if ws is None:
        await sync_evaluator_topology_from_pg(request, auth_svc, force=True)
        ws = auth_svc.evaluator.get_workspace(ws_uuid)
    if ws is None:
        raise ResourceNotFoundError(
            detail_override=f"Workspace {workspace_id!r} not found.", instance=path
        )
    if ws.ui_visibility_mode == "PRIVATE_USER" and (
        ws.personal_owner_user_id is None or str(ws.personal_owner_user_id) != str(user.id)
    ):
        raise ResourceNotFoundError(instance=path)
    access = auth_svc.evaluator.resolve_workspace_access(user, ws.id)
    if access is None:
        if ws.visibility_mode == "CONFIDENTIAL_RESTRICTED":
            raise ResourceNotFoundError(instance=path)
        raise ScopeAccessDeniedError(instance=path)
    if access.access_mode == "READ_ONLY_OBSERVER":
        raise ObserverModeReadOnlyError(instance=path)

    plugin_spec = await packs_svc.resolve_active_published_pack_plugin(
        workspace_id=ws.id,
        pack_bundle_id=payload.pack_bundle_id,
        plugin_id=payload.plugin_id,
    )

    async def _audit_denial(verified_sha: str | None) -> None:
        denied_req = AssistantToolExecutionRequest(
            turn_id=clean_turn_id,
            iteration=0,
            tool_call_id=call_id,
            tool_name=payload.tool_name,
            arguments=dict(payload.arguments),
            workspace_id=ws.id,
            user_id=user.id,
            user_email=user.email,
            user_display_name=user.display_name,
            user_role=user.platform_role,
            user_roles=tuple(user.roles),
            active_hat=user.human_profile_archetype or "ARCHITECT",
            trace_id=trace_id,
            execution_identity="passthrough",
            delegated_permissions=frozenset(),
            user_identity=user,
            origin="TIER2_WEBVIEW",
            plugin_id=payload.plugin_id,
            pack_bundle_id=payload.pack_bundle_id,
            asset_sha256=verified_sha,
        )
        await tool_router.execute_tool_call(denied_req, catalog=())

    if plugin_spec is None or payload.tool_name not in plugin_spec.declared_tools:
        await _audit_denial(plugin_spec.asset_sha256 if plugin_spec is not None else None)
        raise ScopeAccessDeniedError(
            detail_override=(
                f"Tool {payload.tool_name!r} is not declared by an active PUBLISHED pack "
                f"plugin {payload.plugin_id!r}."
            ),
            instance=path,
        )

    eff_asset_sha = plugin_spec.asset_sha256
    if payload.asset_sha256 is not None:
        claimed_norm = normalize_sha256_digest(payload.asset_sha256)
        spec_norm = normalize_sha256_digest(eff_asset_sha)
        if claimed_norm is None or spec_norm is None or claimed_norm != spec_norm:
            await _audit_denial(eff_asset_sha)
            raise ScopeAccessDeniedError(
                detail_override="Claimed plugin asset_sha256 does not match published bundle.",
                instance=path,
            )

    norm_verified_sha = normalize_sha256_digest(eff_asset_sha)
    if (
        norm_verified_sha is None
        or norm_verified_sha not in settings_svc.get_tier2_approved_digests()
    ):
        await _audit_denial(eff_asset_sha)
        raise Tier2PluginApprovalRequiredError(
            detail_override="Tier 2 plugin digest is missing or revoked in platform_settings.",
            instance=path,
        )

    ctx = await build_assistant_tool_catalog_context_async(
        request,
        user=user,
        workspace_id=ws.id,
        active_hat=user.human_profile_archetype or "ARCHITECT",
    )
    full_catalog = tool_router.build_authorized_catalog(ctx)
    intersected = tuple(d for d in full_catalog if d.tool_name in plugin_spec.declared_tools)
    delegated = _compute_delegated_permissions(
        user_permissions=ctx.user_permissions,
        declared_permissions=plugin_spec.declared_permissions,
        asset_sha256=eff_asset_sha,
        settings_svc=settings_svc,
    )
    exec_req = AssistantToolExecutionRequest(
        turn_id=clean_turn_id,
        iteration=0,
        tool_call_id=call_id,
        tool_name=payload.tool_name,
        arguments=dict(payload.arguments),
        workspace_id=ws.id,
        user_id=user.id,
        user_email=user.email,
        user_display_name=user.display_name,
        user_role=user.platform_role,
        user_roles=tuple(user.roles),
        active_hat=user.human_profile_archetype or "ARCHITECT",
        trace_id=trace_id,
        execution_identity="passthrough",
        delegated_permissions=delegated,
        user_identity=user,
        origin="TIER2_WEBVIEW",
        plugin_id=plugin_spec.plugin_id,
        pack_bundle_id=plugin_spec.pack_bundle_id,
        asset_sha256=eff_asset_sha,
    )
    result = await tool_router.execute_tool_call(exec_req, catalog=intersected)
    if result.verdict == "DENIED":
        reason = _extract_denial_reason_code(result)
        if reason == "ERR_OBSERVER_MODE_READ_ONLY":
            raise ObserverModeReadOnlyError(instance=path)
        raise ScopeAccessDeniedError(
            detail_override=f"Plugin tool call denied ({reason}).",
            instance=path,
        )
    return _to_response(
        result,
        plugin_id=plugin_spec.plugin_id,
        pack_bundle_id=plugin_spec.pack_bundle_id,
        trace_id=trace_id,
    )


__all__ = ["ACCESS_COOKIE_NAME", "router"]
