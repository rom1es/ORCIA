"""Digest-verified plugin asset serving & security event router (`AD-26`; `REQ-14`, `REQ-16`)."""

from __future__ import annotations

import secrets
from collections import OrderedDict
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Request, Response

from orcia_api.dependencies import (
    get_audit_ledger_service,
    get_or_create_shared_db_engine,
    get_pack_cas_storage,
    get_platform_settings_service,
)
from orcia_api.middleware.security_headers import build_plugin_asset_csp
from orcia_api.routers._workspace_packs_guards import enforce_workspace_packs_access, trace_id_for
from orcia_api.routers.auth import PROBLEM_RESPONSES
from orcia_api.schemas.plugin_assets import (
    PluginSecurityEventRequest,
    PluginSecurityEventResponse,
)
from orcia_core.audit_finops import SqlAuditLedgerService
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.observability.fingerprint import compute_error_fingerprint_sha256
from orcia_core.observability.logging import get_logger
from orcia_core.packs import (
    PackCasStoragePort,
    PluginIntegrityMismatchError,
    lookup_active_pack_plugin_asset_sql,
    normalize_digest_value,
)
from orcia_core.packs.errors import PackBundleNotFoundError, Tier2PluginApprovalRequiredError
from orcia_core.packs.mcp_app_pinning import verify_plugin_asset_bytes
from orcia_core.permissions import PlatformSettingsService
from orcia_core.permissions.errors import ValidationDomainError, WorkspaceUuidRequiredError
from orcia_core.ports.finops_telemetry import FinopsCostLedgerEntry

logger = get_logger("orcia.api.plugin_assets")

router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}",
    tags=["Assistant Plugin Assets & Security Events (AD-26)"],
    responses={400: PROBLEM_RESPONSES[422], **PROBLEM_RESPONSES},
)

PackCasDep = Annotated[PackCasStoragePort | None, Depends(get_pack_cas_storage)]
AuditSvcDep = Annotated[SqlAuditLedgerService, Depends(get_audit_ledger_service)]
SettingsSvcDep = Annotated[PlatformSettingsService, Depends(get_platform_settings_service)]

_MAX_SECURITY_FINGERPRINTS = 10_000


def _get_security_fingerprint_cache(request: Request) -> OrderedDict[str, None]:
    """Return app-scoped bounded FIFO fingerprint cache (zero module-level mutable state)."""
    cache: OrderedDict[str, None] | None = getattr(
        request.app.state, "seen_plugin_security_fingerprints", None
    )
    if cache is None:
        cache = OrderedDict()
        request.app.state.seen_plugin_security_fingerprints = cache
    return cache


def reset_plugin_security_event_dedup_cache(app: object | None = None) -> None:
    """Clear app-scoped fingerprint dedup cache (used by unit/integration tests)."""
    state = getattr(app, "state", None) if app is not None else None
    if state is not None:
        state.seen_plugin_security_fingerprints = OrderedDict()


def _require_uuid(raw: str, *, label: str, instance: str) -> str:
    clean = (raw or "").strip()
    if not clean or clean.lower() in ("scope-global", "global"):
        raise WorkspaceUuidRequiredError(
            detail_override=f"{label} requires a concrete UUID; {clean!r} is rejected.",
            instance=instance,
        )
    try:
        return str(UUID(clean))
    except (ValueError, TypeError) as exc:
        raise WorkspaceUuidRequiredError(
            detail_override=f"Invalid {label} UUID: {clean!r}.",
            instance=instance,
        ) from exc


@router.get("/packs/{bundle_id}/plugin-assets/{asset_sha256}")
async def serve_pinned_plugin_asset(
    request: Request,
    workspace_id: Annotated[str, Path(max_length=128)],
    bundle_id: Annotated[str, Path(max_length=128)],
    asset_sha256: Annotated[str, Path(max_length=128)],
    cas_storage: PackCasDep,
    audit_svc: AuditSvcDep,
    settings_svc: SettingsSvcDep,
) -> Response:
    """Serve a digest-verified CAS plugin UI asset with zero-egress CSP, SRI & `immutable`."""
    path = str(request.url.path)
    ws_uuid = _require_uuid(workspace_id, label="workspace_id", instance=path)
    bid_uuid = _require_uuid(bundle_id, label="bundle_id", instance=path)
    user, resolved_ws = await enforce_workspace_packs_access(request, ws_uuid, require_write=False)
    norm_sha = normalize_digest_value(asset_sha256)
    if not norm_sha:
        raise ValidationDomainError(
            detail_override=f"Invalid plugin asset SHA-256 digest: {asset_sha256!r}.",
            instance=path,
        )
    engine = get_or_create_shared_db_engine(request)
    match = await lookup_active_pack_plugin_asset_sql(
        engine,
        workspace_id=resolved_ws,
        bundle_id=bid_uuid,
        asset_sha256=norm_sha,
    )
    if match is None:
        raise PackBundleNotFoundError(
            detail_override=(
                f"Active PUBLISHED plugin asset {norm_sha} not found for bundle {bid_uuid}."
            ),
            instance=path,
        )
    if match.runtime_tier in ("TIER_2_WEBVIEW", "MCP_APP_UI"):
        approved = settings_svc.get_tier2_approved_digests()
        if norm_sha not in approved:
            raise Tier2PluginApprovalRequiredError(
                detail_override=(
                    f"Tier 2 plugin asset {norm_sha} is not approved in platform_settings."
                ),
                instance=path,
            )
    if cas_storage is None:
        raise PluginIntegrityMismatchError(
            detail_override="Pack CAS storage is unavailable for plugin asset delivery.",
            instance=path,
        )
    blob = await cas_storage.get_plugin_asset(match.cas_object_key)
    try:
        verified_sha, sri_value = verify_plugin_asset_bytes(
            content=blob,
            expected_sha256=norm_sha,
            cas_object_key=match.cas_object_key,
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
                summary=f"CAS integrity mismatch for plugin asset {norm_sha}",
                trace_id=trace_id_for(request),
                cas_references=[match.cas_object_key],
                metadata={
                    "bundle_id": match.bundle_id,
                    "pack_slug": match.pack_slug,
                    "plugin_id": match.plugin_id,
                    "asset_sha256": norm_sha,
                    "cas_object_key": match.cas_object_key,
                },
            )
        )
        raise

    nonce = secrets.token_urlsafe(16)
    csp_header = build_plugin_asset_csp(nonce=nonce, allow_wasm=match.allow_wasm)
    logger.info(
        "plugin.webview.loaded",
        workspace_id=resolved_ws,
        bundle_id=match.bundle_id,
        plugin_id=match.plugin_id,
        asset_sha256=verified_sha,
    )
    return Response(
        content=blob or b"",
        media_type=match.mime_type,
        headers={
            "Content-Security-Policy": csp_header,
            "X-Orcia-SRI": sri_value,
            "X-Orcia-Asset-SHA256": verified_sha,
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=31536000, immutable",
            "X-Orcia-Webview-Nonce": nonce,
        },
    )


@router.post(
    "/plugin-security-events",
    response_model=PluginSecurityEventResponse,
    status_code=202,
)
async def record_plugin_security_event(
    request: Request,
    workspace_id: Annotated[str, Path(max_length=128)],
    payload: PluginSecurityEventRequest,
    audit_svc: AuditSvcDep,
) -> PluginSecurityEventResponse:
    """Route routine/benign plugin events to `structlog` only; deduplicate security violations."""
    path = str(request.url.path)
    ws_uuid = _require_uuid(workspace_id, label="workspace_id", instance=path)
    user, resolved_ws = await enforce_workspace_packs_access(request, ws_uuid, require_write=False)

    if payload.event_kind == "WEBVIEW_LOADED":
        logger.info(
            "plugin.webview.loaded",
            workspace_id=resolved_ws,
            plugin_id=payload.plugin_id,
            bundle_id=payload.bundle_id,
            asset_sha256=payload.asset_sha256,
        )
        return PluginSecurityEventResponse(
            event_kind=payload.event_kind,
            recorded_in_audit_ledger=False,
        )

    if payload.event_kind == "RENDER_ERROR":
        logger.warning(
            "plugin.render.error",
            workspace_id=resolved_ws,
            plugin_id=payload.plugin_id,
            bundle_id=payload.bundle_id,
            detail=payload.detail,
        )
        return PluginSecurityEventResponse(
            event_kind=payload.event_kind,
            recorded_in_audit_ledger=False,
        )

    exc_type = (payload.violation_code or "PLUGIN_SECURITY_VIOLATION").strip()
    top_frame = f"{payload.plugin_id}:{payload.tool_name or 'postmessage'}"
    fingerprint = compute_error_fingerprint_sha256("plugin-webview", exc_type, top_frame)
    dedup_cache = _get_security_fingerprint_cache(request)
    dedup_key = f"{resolved_ws}:{fingerprint}"
    if dedup_key in dedup_cache:
        logger.warning(
            "plugin.security_violation.deduplicated",
            workspace_id=resolved_ws,
            plugin_id=payload.plugin_id,
            error_fingerprint_sha256=fingerprint,
        )
        return PluginSecurityEventResponse(
            event_kind=payload.event_kind,
            recorded_in_audit_ledger=False,
            deduplicated=True,
            error_fingerprint_sha256=fingerprint,
        )

    dedup_cache[dedup_key] = None
    dedup_cache.move_to_end(dedup_key)
    while len(dedup_cache) > _MAX_SECURITY_FINGERPRINTS:
        dedup_cache.popitem(last=False)
    await audit_svc.record_entry(
        FinopsCostLedgerEntry(
            id=new_uuid7_str(),
            source_event_id=new_uuid7_str(),
            workspace_id=resolved_ws,
            scope_path=f"WORKSPACE:{resolved_ws}",
            actor_type="HUMAN",
            actor_id=str(user.id),
            actor_email=user.email,
            event_type="PLUGIN_SECURITY_VIOLATION",
            summary=f"Plugin security violation in {payload.plugin_id}: {exc_type}",
            trace_id=trace_id_for(request),
            metadata={
                "plugin_id": payload.plugin_id,
                "bundle_id": payload.bundle_id,
                "asset_sha256": payload.asset_sha256,
                "tool_name": payload.tool_name,
                "violation_code": exc_type,
                "detail": payload.detail,
                "error_fingerprint_sha256": fingerprint,
            },
        )
    )
    return PluginSecurityEventResponse(
        event_kind=payload.event_kind,
        recorded_in_audit_ledger=True,
        deduplicated=False,
        error_fingerprint_sha256=fingerprint,
    )


__all__ = ["reset_plugin_security_event_dedup_cache", "router"]
