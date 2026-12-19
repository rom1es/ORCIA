"""CAS-pinned MCP App `ui://` admin pinning & resolve router (`AD-26` Rules 2, 8; `REQ-15`)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Path, Query, Request, Response

from orcia_api.dependencies import (
    get_audit_ledger_service,
    get_pack_cas_storage,
    get_platform_settings_service,
)
from orcia_api.middleware.security_headers import build_plugin_asset_csp
from orcia_api.routers._workspace_packs_guards import enforce_workspace_packs_access, trace_id_for
from orcia_api.routers.auth import PROBLEM_RESPONSES, resolve_request_user
from orcia_api.schemas.plugin_assets import (
    AdminMcpAppListResponse,
    PinMcpAppRequest,
    PinnedMcpAppResponse,
    ResolveMcpAppRequest,
    ResolveMcpAppResponse,
)
from orcia_core.audit_finops import SqlAuditLedgerService
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.packs import (
    PackCasStoragePort,
    PluginDigestUnpinnedError,
    PluginIntegrityMismatchError,
)
from orcia_core.packs.mcp_app_pinning import (
    build_pinned_mcp_app_record,
    resolve_pinned_mcp_app_descriptor,
    verify_plugin_asset_bytes,
)
from orcia_core.permissions import (
    TIER2_PLUGIN_ALLOWLIST_CATEGORY,
    TIER2_PLUGIN_ALLOWLIST_KEY,
    TIER2_PLUGIN_ALLOWLIST_SCOPE_ID,
    TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL,
    TIER2_PLUGIN_APPROVER_ROLES,
    PlatformSettingsService,
    UserIdentity,
    extract_approved_digests,
    extract_execute_approved_digests,
    extract_pinned_mcp_apps,
)
from orcia_core.permissions.errors import (
    ObserverModeReadOnlyError,
    PreconditionRequiredError,
    ScopeAccessDeniedError,
    SettingsVersionConflictError,
    ValidationDomainError,
    WorkspaceUuidRequiredError,
)
from orcia_core.ports.finops_telemetry import FinopsCostLedgerEntry

router = APIRouter(
    prefix="/api/v1",
    tags=["CAS-Pinned MCP Apps (AD-26)"],
    responses={400: PROBLEM_RESPONSES[422], **PROBLEM_RESPONSES},
)

PackCasDep = Annotated[PackCasStoragePort | None, Depends(get_pack_cas_storage)]
AuditSvcDep = Annotated[SqlAuditLedgerService, Depends(get_audit_ledger_service)]
SettingsSvcDep = Annotated[PlatformSettingsService, Depends(get_platform_settings_service)]


def _require_approver(user: UserIdentity, *, instance: str) -> None:
    if user.platform_role in ("OBSERVER", "READ_ONLY_OBSERVER"):
        raise ObserverModeReadOnlyError(instance=instance)
    if user.platform_role not in TIER2_PLUGIN_APPROVER_ROLES and not (
        TIER2_PLUGIN_APPROVER_ROLES.intersection(user.roles)
    ):
        raise ScopeAccessDeniedError(
            detail_override="Only PLATFORM_ADMIN or SECOPS may pin or revoke MCP App resources.",
            instance=instance,
        )


def _require_ws_uuid(raw: str, *, instance: str) -> str:
    clean = (raw or "").strip()
    if not clean or clean.lower() in ("scope-global", "global"):
        raise WorkspaceUuidRequiredError(
            detail_override=(
                f"MCP App resolution requires a concrete workspace UUID; got {clean!r}."
            ),
            instance=instance,
        )
    try:
        return str(UUID(clean))
    except (ValueError, TypeError) as exc:
        raise WorkspaceUuidRequiredError(
            detail_override=f"Invalid workspace UUID: {clean!r}.",
            instance=instance,
        ) from exc


@router.get("/admin/mcp-apps", response_model=AdminMcpAppListResponse)
async def list_pinned_mcp_apps(
    request: Request,
    settings_svc: SettingsSvcDep,
) -> AdminMcpAppListResponse:
    """List snapshot-pinned MCP App `ui://` resources and approved digests."""
    actor = resolve_request_user(request)
    if actor.platform_role not in TIER2_PLUGIN_APPROVER_ROLES and not (
        TIER2_PLUGIN_APPROVER_ROLES.intersection(actor.roles)
    ):
        raise ScopeAccessDeniedError(
            detail_override="Only PLATFORM_ADMIN or SECOPS may inspect MCP App allowlists.",
            instance=str(request.url.path),
        )
    rec = settings_svc.ensure_tier2_plugin_allowlist_setting()
    pinned_map = extract_pinned_mcp_apps(rec.value_jsonb)
    items = [
        PinnedMcpAppResponse(
            ui_uri=str(meta.get("ui_uri") or uri),
            asset_sha256=str(meta.get("asset_sha256") or ""),
            cas_object_key=str(meta.get("cas_object_key") or ""),
            mime_type=str(meta.get("mime_type") or "text/html; charset=utf-8"),
            sri=str(meta.get("sri") or ""),
            allow_wasm=bool(meta.get("allow_wasm", False)),
            declared_tools=[str(t) for t in (meta.get("declared_tools") or [])],
            pinned_by=str(meta.get("pinned_by") or "system"),
            pinned_at_iso=str(meta.get("pinned_at_iso") or ""),
            etag=rec.etag,
        )
        for uri, meta in sorted(pinned_map.items())
    ]
    return AdminMcpAppListResponse(
        items=items,
        approved_digests=sorted(extract_approved_digests(rec.value_jsonb)),
        execute_approved_digests=sorted(extract_execute_approved_digests(rec.value_jsonb)),
        etag=rec.etag,
    )


@router.post("/admin/mcp-apps/pin", response_model=PinnedMcpAppResponse)
async def pin_mcp_app_snapshot(
    request: Request,
    response: Response,
    payload: PinMcpAppRequest,
    cas_storage: PackCasDep,
    audit_svc: AuditSvcDep,
    settings_svc: SettingsSvcDep,
    if_match: Annotated[str | None, Header(alias="If-Match")] = None,
) -> PinnedMcpAppResponse:
    """Hash snapshot, persist to CAS, update `platform_settings` (`If-Match`), and audit."""
    path = str(request.url.path)
    actor = resolve_request_user(request, persona_key=payload.actor_persona)
    _require_approver(actor, instance=path)
    clean_uri = payload.ui_uri.strip()
    if not clean_uri.lower().startswith("ui://"):
        raise PluginDigestUnpinnedError(
            detail_override=f"MCP App URI must start with 'ui://': {clean_uri!r}.",
            instance=path,
        )
    content_bytes = payload.snapshot_content.encode("utf-8")
    entry = build_pinned_mcp_app_record(
        ui_uri=clean_uri,
        content=content_bytes,
        mime_type=payload.mime_type,
        allow_wasm=payload.allow_wasm,
        declared_tools=payload.declared_tools,
        pinned_by=str(actor.id),
        pinned_at_iso=datetime.now(UTC).isoformat(),
    )
    current = settings_svc.ensure_tier2_plugin_allowlist_setting()
    if not if_match or not if_match.strip():
        raise PreconditionRequiredError(
            detail_override="If-Match header is required to pin an MCP App snapshot.",
            instance=path,
        )
    if if_match.strip() != current.etag:
        raise SettingsVersionConflictError(
            detail_override=f"Stale ETag for MCP App allowlist: expected {current.etag}.",
            instance=path,
        )
    if cas_storage is None:
        raise PluginIntegrityMismatchError(
            detail_override="Pack CAS storage is unavailable for MCP App snapshot pinning.",
            instance=path,
        )
    await cas_storage.put_plugin_asset(
        asset_sha256=entry["asset_sha256"],
        content=content_bytes,
        content_type=entry["mime_type"],
    )
    approved = set(extract_approved_digests(current.value_jsonb))
    approved.add(entry["asset_sha256"])
    exec_approved = sorted(extract_execute_approved_digests(current.value_jsonb))
    pinned_map = extract_pinned_mcp_apps(current.value_jsonb)
    pinned_map[clean_uri] = entry
    updated = settings_svc.patch_setting(
        actor,
        scope_level=TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL,
        scope_id=TIER2_PLUGIN_ALLOWLIST_SCOPE_ID,
        category=TIER2_PLUGIN_ALLOWLIST_CATEGORY,
        key=TIER2_PLUGIN_ALLOWLIST_KEY,
        value_jsonb={
            "approved_digests": sorted(approved),
            "execute_approved_digests": exec_approved,
            "pinned_mcp_apps": pinned_map,
        },
        if_match=if_match,
        instance=path,
    )
    response.headers["ETag"] = updated.etag
    await audit_svc.record_entry(
        FinopsCostLedgerEntry(
            id=new_uuid7_str(),
            source_event_id=new_uuid7_str(),
            scope_path="GLOBAL:global",
            actor_type="HUMAN",
            actor_id=str(actor.id),
            actor_email=actor.email,
            event_type="PLUGIN_TIER2_APPROVED",
            summary=f"Pinned MCP App {clean_uri} ({entry['asset_sha256']})",
            trace_id=trace_id_for(request),
            cas_references=[entry["cas_object_key"]],
            metadata={
                "ui_uri": clean_uri,
                "asset_sha256": entry["asset_sha256"],
                "cas_object_key": entry["cas_object_key"],
                "declared_tools": entry["declared_tools"],
            },
        )
    )
    return PinnedMcpAppResponse(**entry, etag=updated.etag)


@router.delete("/admin/mcp-apps/pin")
async def revoke_pinned_mcp_app(
    request: Request,
    response: Response,
    audit_svc: AuditSvcDep,
    settings_svc: SettingsSvcDep,
    ui_uri: Annotated[str, Query(min_length=6, max_length=512)],
    if_match: Annotated[str | None, Header(alias="If-Match")] = None,
) -> dict[str, object]:
    """Revoke a pinned MCP App `ui://` resource and its digest (`PLUGIN_TIER2_REVOKED`)."""
    path = str(request.url.path)
    actor = resolve_request_user(request)
    _require_approver(actor, instance=path)
    clean_uri = ui_uri.strip()
    current = settings_svc.ensure_tier2_plugin_allowlist_setting()
    pinned_map = extract_pinned_mcp_apps(current.value_jsonb)
    removed = pinned_map.pop(clean_uri, None)
    if removed is None:
        return {"ui_uri": clean_uri, "revoked": False, "etag": current.etag}
    approved = set(extract_approved_digests(current.value_jsonb))
    revoked_sha: str | None = None
    if isinstance(removed, dict) and removed.get("asset_sha256"):
        candidate_sha = str(removed["asset_sha256"])
        still_referenced = any(
            isinstance(meta, dict) and str(meta.get("asset_sha256") or "") == candidate_sha
            for meta in pinned_map.values()
        )
        if not still_referenced:
            revoked_sha = candidate_sha
            approved.discard(candidate_sha)
    updated = settings_svc.patch_setting(
        actor,
        scope_level=TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL,
        scope_id=TIER2_PLUGIN_ALLOWLIST_SCOPE_ID,
        category=TIER2_PLUGIN_ALLOWLIST_CATEGORY,
        key=TIER2_PLUGIN_ALLOWLIST_KEY,
        value_jsonb={
            "approved_digests": sorted(approved),
            "execute_approved_digests": sorted(
                extract_execute_approved_digests(current.value_jsonb)
            ),
            "pinned_mcp_apps": pinned_map,
        },
        if_match=if_match,
        instance=path,
    )
    response.headers["ETag"] = updated.etag
    await audit_svc.record_entry(
        FinopsCostLedgerEntry(
            id=new_uuid7_str(),
            source_event_id=new_uuid7_str(),
            scope_path="GLOBAL:global",
            actor_type="HUMAN",
            actor_id=str(actor.id),
            actor_email=actor.email,
            event_type="PLUGIN_TIER2_REVOKED",
            summary=f"Revoked pinned MCP App {clean_uri}",
            trace_id=trace_id_for(request),
            metadata={"ui_uri": clean_uri, "revoked_digest": revoked_sha},
        )
    )
    return {"ui_uri": clean_uri, "revoked": removed is not None, "etag": updated.etag}


@router.post(
    "/workspaces/{workspace_id}/mcp-apps/resolve",
    response_model=ResolveMcpAppResponse,
)
async def resolve_pinned_mcp_app(
    request: Request,
    workspace_id: Annotated[str, Path(max_length=128)],
    payload: ResolveMcpAppRequest,
    cas_storage: PackCasDep,
    audit_svc: AuditSvcDep,
    settings_svc: SettingsSvcDep,
) -> ResolveMcpAppResponse:
    """Resolve a CAS-pinned MCP App `ui://` resource; fail closed `422` if unpinned or drifted."""
    path = str(request.url.path)
    ws_uuid = _require_ws_uuid(workspace_id, instance=path)
    user, resolved_ws = await enforce_workspace_packs_access(request, ws_uuid, require_write=False)
    rec = settings_svc.ensure_tier2_plugin_allowlist_setting()
    snap = resolve_pinned_mcp_app_descriptor(
        ui_uri=payload.ui_uri,
        pinned_mcp_apps=extract_pinned_mcp_apps(rec.value_jsonb),
        approved_digests=extract_approved_digests(rec.value_jsonb),
        upstream_sha256=payload.upstream_sha256,
        instance=path,
    )
    if cas_storage is None:
        raise PluginIntegrityMismatchError(
            detail_override="Pack CAS storage is unavailable for MCP App resolution.",
            instance=path,
        )
    blob = await cas_storage.get_plugin_asset(snap.cas_object_key)
    try:
        verified_sha, sri_value = verify_plugin_asset_bytes(
            content=blob,
            expected_sha256=snap.asset_sha256,
            cas_object_key=snap.cas_object_key,
            instance=path,
        )
    except PluginIntegrityMismatchError:
        await audit_svc.record_entry(
            FinopsCostLedgerEntry(
                id=new_uuid7_str(),
                source_event_id=new_uuid7_str(),
                workspace_id=resolved_ws,
                scope_path=f"WORKSPACE:{resolved_ws}",
                actor_type="HUMAN",
                actor_id=str(user.id),
                actor_email=user.email,
                event_type="PLUGIN_INTEGRITY_MISMATCH",
                summary=f"MCP App CAS integrity mismatch for {snap.ui_uri}",
                trace_id=trace_id_for(request),
                cas_references=[snap.cas_object_key],
                metadata={
                    "ui_uri": snap.ui_uri,
                    "asset_sha256": snap.asset_sha256,
                    "cas_object_key": snap.cas_object_key,
                },
            )
        )
        raise
    if snap.mime_type.lower().startswith("application/wasm"):
        raise ValidationDomainError(
            detail_override=(
                f"Binary MCP App asset {snap.ui_uri!r} ({snap.mime_type}) must be fetched "
                "via the binary /plugin-assets/ endpoint."
            ),
            instance=path,
        )
    return ResolveMcpAppResponse(
        ui_uri=snap.ui_uri,
        asset_sha256=verified_sha,
        cas_object_key=snap.cas_object_key,
        mime_type=snap.mime_type,
        sri=sri_value,
        allow_wasm=snap.allow_wasm,
        declared_tools=list(snap.declared_tools),
        content=(blob or b"").decode("utf-8", errors="strict"),
        csp_header=build_plugin_asset_csp(allow_wasm=snap.allow_wasm),
    )


__all__ = ["router"]
