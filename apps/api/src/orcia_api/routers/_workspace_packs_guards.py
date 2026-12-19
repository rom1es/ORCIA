"""Scope & observer RBAC guards + serializers for `/api/v1/workspaces/{id}/packs` (`Story 31.4`)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Literal

from fastapi import Request

from orcia_api.dependencies import (
    get_agents_and_skills_service,
    get_auth_service,
)
from orcia_api.dependencies._core_providers import is_pg_runtime_active
from orcia_api.routers._agents_and_skills_helpers import sync_from_postgres18_if_enabled
from orcia_api.routers._finops_auth_guards import enforce_observer_headers_guard
from orcia_api.routers._finops_scope_guards import sync_evaluator_topology_from_pg
from orcia_api.routers._tier2_plugin_guards import (
    enforce_tier2_approval_gate,
    extract_tier2_ui_assets_from_manifest,
)
from orcia_api.routers.auth import resolve_request_user
from orcia_api.schemas._workspace_packs import (
    MissingDatasourceSlotItem,
    WorkspacePackItemResponse,
    WorkspacePackSlotBindingItemResponse,
)
from orcia_core.observability.logging import get_current_trace_id
from orcia_core.packs.slot_guard import (
    EffectiveSlotBindingView,
    MissingDatasourceSlot,
    WorkspacePackView,
)
from orcia_core.permissions.errors import (
    ObserverModeReadOnlyError,
    ResourceNotFoundError,
    ScopeAccessDeniedError,
)
from orcia_core.permissions.models import UserIdentity

TargetKindLiteral = Literal["UNBOUND", "WORKSPACE_DATASOURCE", "ENTERPRISE_CONNECTOR", "INTERNAL"]


def trace_id_for(request: Request) -> str:
    """Resolve active OpenTelemetry `trace_id`."""
    return str(getattr(request.state, "trace_id", None) or get_current_trace_id())


async def enforce_workspace_packs_access(
    request: Request,
    workspace_id: str,
    *,
    require_write: bool,
    persona_key: str | None = None,
) -> tuple[UserIdentity, str]:
    """Enforce `ScopeAccessGuard` and `READ_ONLY_OBSERVER` checks on a workspace."""
    path = str(request.url.path)
    user = resolve_request_user(request, persona_key=persona_key)
    if require_write:
        enforce_observer_headers_guard(request, user)
        if (
            user.platform_role in ("OBSERVER", "READ_ONLY_OBSERVER", "BU_DIRECTOR")
            or "OBSERVER" in user.roles
            or "READ_ONLY_OBSERVER" in user.roles
        ):
            raise ObserverModeReadOnlyError(instance=path)

    auth_svc = get_auth_service(request)
    await sync_evaluator_topology_from_pg(request, auth_svc)
    cleaned_ws = workspace_id.strip().removeprefix("scope-ws-").strip()
    ws = auth_svc.evaluator.get_workspace(cleaned_ws)
    if ws is None:
        await sync_evaluator_topology_from_pg(request, auth_svc, force=True)
        ws = auth_svc.evaluator.get_workspace(cleaned_ws)
    if ws is None:
        raise ResourceNotFoundError(
            detail_override=f"Workspace {workspace_id!r} not found.",
            instance=path,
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
    if require_write and access.access_mode == "READ_ONLY_OBSERVER":
        raise ObserverModeReadOnlyError(instance=path)
    return user, ws.id


async def enforce_tier2_pack_activation_guard(
    request: Request,
    *,
    user: UserIdentity,
    svc: Any,
    workspace_id: str,
    pack_slug: str,
    bundle_id: str | None = None,
    version: str | None = None,
    manifest_override: Mapping[str, Any] | str | None = None,
    scope_type_override: str | None = None,
    archive_sha256_override: str | None = None,
) -> None:
    """Block activation of Tier 2 UI packs without approver role, scope & allowlisted digest."""
    path = str(request.url.path)
    bundle_row: dict[str, Any] | None = None
    inspect_fn = getattr(svc, "inspect_pack_for_activation", None)
    if manifest_override is None and callable(inspect_fn):
        bundle_row = await inspect_fn(
            workspace_id,
            pack_slug,
            bundle_id=bundle_id,
            version=version,
            instance=path,
        )
    if bundle_row is None and manifest_override is None and callable(inspect_fn):
        has_engine_fn = getattr(svc, "has_engine", None)
        if callable(has_engine_fn) and has_engine_fn():
            enforce_tier2_approval_gate(
                request,
                user=user,
                has_tier2_assets=True,
                digests=(),
                scope_type=scope_type_override,
                require_scope_check=True,
                instance=path,
            )
    manifest_raw = manifest_override
    archive_sha = archive_sha256_override
    scope_type = scope_type_override
    if bundle_row is not None:
        manifest_raw = bundle_row.get("manifest_jsonb")
        archive_sha = str(bundle_row.get("archive_sha256") or "") or None
        scope_type = str(bundle_row.get("scope_type") or "") or None
    has_tier2, digests = extract_tier2_ui_assets_from_manifest(
        manifest_raw, archive_sha256=archive_sha
    )
    enforce_tier2_approval_gate(
        request,
        user=user,
        has_tier2_assets=has_tier2,
        digests=digests,
        scope_type=scope_type,
        require_scope_check=True,
        instance=path,
    )


async def refresh_workspace_catalog_consistency(request: Request, workspace_id: str) -> None:
    """Refresh read-through PG18 agents/skills state for `workspace_id` after pack mutation."""
    if not is_pg_runtime_active(request):
        return
    svc = get_agents_and_skills_service(request)
    await sync_from_postgres18_if_enabled(request, svc, workspace_id=workspace_id)


def serialize_slot_binding(
    view: EffectiveSlotBindingView,
) -> WorkspacePackSlotBindingItemResponse:
    """Serialize `EffectiveSlotBindingView` into OpenAPI response model."""
    return WorkspacePackSlotBindingItemResponse(
        id=view.id,
        workspace_id=view.workspace_id,
        pack_bundle_id=view.pack_bundle_id,
        pack_slug=view.pack_slug,
        slot_key=view.slot_key,
        target_kind=view.target_kind.value,
        target_id=view.target_id,
        bound_datasource_id=view.bound_datasource_id,
        bound_connector_id=view.bound_connector_id,
        connector_scheme=view.connector_scheme,
        bound_by=view.bound_by,
        bound_at_iso=view.bound_at_iso,
        is_effective_bound=view.is_effective_bound,
        target_uri=view.target_uri,
        target_display_name=view.target_display_name,
        target_enabled=view.target_enabled,
    )


def serialize_missing_datasource_slots(
    slots: Sequence[MissingDatasourceSlot | Mapping[str, Any]],
) -> list[MissingDatasourceSlotItem]:
    """Serialize domain `MissingDatasourceSlot` entries into OpenAPI response items."""
    items: list[MissingDatasourceSlotItem] = []
    for slot in slots:
        if isinstance(slot, Mapping):
            items.append(
                MissingDatasourceSlotItem(
                    slot_id=str(slot.get("slot_id") or ""),
                    connector_scheme=str(slot.get("connector_scheme") or ""),
                    required=bool(slot.get("required", True)),
                    label=str(slot.get("label") or ""),
                )
            )
        else:
            items.append(
                MissingDatasourceSlotItem(
                    slot_id=slot.slot_id,
                    connector_scheme=slot.connector_scheme,
                    required=slot.required,
                    label=slot.label,
                )
            )
    return items


def serialize_workspace_pack(view: WorkspacePackView) -> WorkspacePackItemResponse:
    """Serialize `WorkspacePackView` into OpenAPI response model."""
    return WorkspacePackItemResponse(
        bundle_id=view.bundle_id,
        pack_id=view.pack_id,
        slug=view.slug,
        name=view.name,
        version=view.version,
        bundle_kind=view.bundle_kind,
        scope_type=view.scope_type,
        scope_id=view.scope_id,
        status=view.status,
        archive_sha256=view.archive_sha256,
        cas_object_key=view.cas_object_key,
        description=view.description,
        author=view.author,
        is_active=view.is_active,
        priority_order=view.priority_order,
        activated_at_iso=view.activated_at_iso,
        activated_by=view.activated_by,
        declared_slots=list(view.declared_slots),
        slot_bindings=[serialize_slot_binding(b) for b in view.slot_bindings],
        missing_slots=list(view.missing_slots),
        missing_datasource_slots=serialize_missing_datasource_slots(view.missing_datasource_slots),
        readiness_ok=view.readiness_ok,
    )


__all__ = [
    "enforce_tier2_pack_activation_guard",
    "enforce_workspace_packs_access",
    "refresh_workspace_catalog_consistency",
    "serialize_missing_datasource_slots",
    "serialize_slot_binding",
    "serialize_workspace_pack",
    "trace_id_for",
]
