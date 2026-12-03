"""PG18 topology synchronization helper for `auth_svc.evaluator` (`Story 26.6b`)."""

from __future__ import annotations

import contextlib
import json
import time
import weakref
from collections.abc import Mapping
from typing import Any, cast

import sqlalchemy as sa
from fastapi import Request

from orcia_api.dependencies._core_providers import get_configured_db_engine, is_pg_runtime_active
from orcia_core.kernel.errors import TransientInfraError
from orcia_core.observability.logging import get_logger
from orcia_core.permissions.models import (
    AccessMode,
    OrgUnitNode,
    OrgUnitType,
    PlatformRole,
    WorkspaceEntity,
    WorkspaceMembershipEntity,
    WorkspaceVisibilityMode,
)
from orcia_core.permissions.service import AuthAndOrganizationService

logger = get_logger("orcia.api.dependencies.topology_sync")
_TOPOLOGY_SYNC_TTL_SECONDS = 30.0
_TOPOLOGY_SYNC_META_ATTR = "_orcia_topology_sync_meta"

_ORG_UNITS_BASE_COLS = (
    "id, slug, name, unit_type, parent_id, "
    "lead_user_id, lead_user_ids_jsonb, member_user_ids_jsonb, "
    "ontology_lead_user_ids_jsonb"
)
_SQL_ORG_UNITS_ALL_SCOPED = sa.text(
    f"SELECT {_ORG_UNITS_BASE_COLS} FROM org_units "
    "WHERE unit_type IN ('ENTERPRISE', 'BU', 'TRIBE', 'TEAM', 'SUB_TEAM');"
)
_SQL_ORG_UNITS_BY_WORKSPACE = sa.text(
    f"WITH RECURSIVE scoped_ous AS ("
    f"SELECT {_ORG_UNITS_BASE_COLS} FROM org_units "
    "WHERE unit_type = 'ENTERPRISE' OR id IN ("
    "SELECT owner_org_unit_id FROM workspaces "
    "WHERE id::text = :ws_scope OR LOWER(slug) = LOWER(:ws_scope)"
    ") "
    "UNION "
    "SELECT p.id, p.slug, p.name, p.unit_type, p.parent_id, "
    "p.lead_user_id, p.lead_user_ids_jsonb, p.member_user_ids_jsonb, "
    "p.ontology_lead_user_ids_jsonb "
    "FROM org_units p JOIN scoped_ous s ON s.parent_id = p.id"
    f") SELECT {_ORG_UNITS_BASE_COLS} FROM scoped_ous;"
)
_SQL_WORKSPACES_ALL_SCOPED = sa.text(
    "SELECT id, slug, name, owner_org_unit_id, visibility_mode, settings_jsonb "
    "FROM workspaces "
    "WHERE visibility_mode IN ('STANDARD', 'CONFIDENTIAL_RESTRICTED') "
    "ORDER BY CASE WHEN COALESCE(settings_jsonb->>'ui_visibility_mode', "
    "'STANDARD') = 'PRIVATE_USER' THEN 1 ELSE 0 END, "
    "created_at ASC, slug ASC;"
)
_SQL_WORKSPACES_BY_SCOPE = sa.text(
    "SELECT id, slug, name, owner_org_unit_id, visibility_mode, settings_jsonb "
    "FROM workspaces "
    "WHERE id::text = :ws_scope OR LOWER(slug) = LOWER(:ws_scope) "
    "ORDER BY CASE WHEN COALESCE(settings_jsonb->>'ui_visibility_mode', "
    "'STANDARD') = 'PRIVATE_USER' THEN 1 ELSE 0 END, "
    "created_at ASC, slug ASC;"
)
_SQL_MEMBERSHIPS_ALL_SCOPED = sa.text(
    "SELECT id, workspace_id, user_id, invited_org_unit_id, role, access_mode "
    "FROM workspace_memberships WHERE workspace_id IS NOT NULL;"
)
_SQL_MEMBERSHIPS_BY_WORKSPACE = sa.text(
    "SELECT id, workspace_id, user_id, invited_org_unit_id, role, access_mode "
    "FROM workspace_memberships "
    "WHERE workspace_id IN ("
    "SELECT id FROM workspaces WHERE id::text = :ws_scope OR LOWER(slug) = LOWER(:ws_scope)"
    ");"
)


def _resolve_workspace_scope(request: Request, workspace_id: str | None) -> str | None:
    if isinstance(workspace_id, str) and workspace_id.strip():
        return workspace_id.strip()
    req_state = getattr(request, "state", None)
    state_ws = getattr(req_state, "_orcia_scope_workspace_id", None)
    if isinstance(state_ws, str) and state_ws.strip():
        return state_ws.strip()
    for attr in ("path_params", "query_params"):
        with contextlib.suppress(KeyError, AttributeError):
            params = getattr(request, attr, None)
            if isinstance(params, Mapping):
                raw = params.get("workspace_id")
                if isinstance(raw, str) and raw.strip():
                    return raw.strip()
    return None


def _engine_matches_meta(meta: object, engine: Any) -> bool:
    if not isinstance(meta, tuple) or len(meta) != 3:
        return False
    eng_ref, eng_id, synced_at = meta
    if not isinstance(eng_id, int) or not isinstance(synced_at, float):
        return False
    if (time.monotonic() - synced_at) >= _TOPOLOGY_SYNC_TTL_SECONDS:
        return False
    if eng_ref is not None:
        return eng_ref() is engine
    return eng_id == id(engine)


def _record_sync_meta(auth_svc: AuthAndOrganizationService, engine: Any) -> None:
    eng_ref: weakref.ReferenceType[Any] | None = None
    with contextlib.suppress(TypeError):
        eng_ref = weakref.ref(engine)
    with contextlib.suppress(AttributeError, TypeError):
        setattr(auth_svc, _TOPOLOGY_SYNC_META_ATTR, (eng_ref, id(engine), time.monotonic()))


async def sync_evaluator_topology_from_pg(
    request: Request,
    auth_svc: AuthAndOrganizationService,
    *,
    force: bool = False,
    workspace_id: str | None = None,
) -> None:
    """Ensure `auth_svc.evaluator` reflects `org_units`, `workspaces`, and memberships in PG18."""
    req_state = getattr(request, "state", None)
    if not force and getattr(req_state, "_orcia_topology_synced", False):
        return
    engine = get_configured_db_engine(request)
    if engine is None:
        return
    ws_scope = _resolve_workspace_scope(request, workspace_id)
    if (
        not force
        and _engine_matches_meta(getattr(auth_svc, _TOPOLOGY_SYNC_META_ATTR, None), engine)
        and (ws_scope is None or auth_svc.evaluator.get_workspace(ws_scope) is not None)
    ):
        if req_state is not None:
            req_state._orcia_topology_synced = True
        logger.debug("topology_sync_fast_path_skipped", scoped_workspace=ws_scope)
        return
    from orcia_api.dependencies.core_and_lifespan import should_seed_test_personas_in_memory

    authoritative_pg_only = not should_seed_test_personas_in_memory()
    scoped_mode = ws_scope is not None and not force
    try:
        async with engine.connect() as conn:
            if scoped_mode:
                assert ws_scope is not None
                ou_rows = (
                    (await conn.execute(_SQL_ORG_UNITS_BY_WORKSPACE, {"ws_scope": ws_scope}))
                    .mappings()
                    .all()
                )
            else:
                ou_rows = (await conn.execute(_SQL_ORG_UNITS_ALL_SCOPED)).mappings().all()
            pg_org_units: list[OrgUnitNode] = []
            for r in ou_rows:
                ou_id = str(r["id"])
                raw_leads = r.get("lead_user_ids_jsonb") or []
                if isinstance(raw_leads, str):
                    raw_leads = json.loads(raw_leads)
                raw_members = r.get("member_user_ids_jsonb") or []
                if isinstance(raw_members, str):
                    raw_members = json.loads(raw_members)
                raw_onto_leads = r.get("ontology_lead_user_ids_jsonb") or []
                if isinstance(raw_onto_leads, str):
                    raw_onto_leads = json.loads(raw_onto_leads)
                node = OrgUnitNode(
                    id=ou_id,
                    slug=str(r["slug"]),
                    name=str(r["name"]),
                    unit_type=cast(OrgUnitType, str(r["unit_type"])),
                    parent_id=str(r["parent_id"]) if r["parent_id"] else None,
                    lead_user_id=str(r["lead_user_id"]) if r["lead_user_id"] else None,
                    lead_user_ids=tuple(str(x) for x in raw_leads),
                    member_user_ids=tuple(str(x) for x in raw_members),
                    ontology_lead_user_ids=tuple(str(x) for x in raw_onto_leads),
                )
                pg_org_units.append(node)
                if scoped_mode or not authoritative_pg_only:
                    auth_svc.evaluator.upsert_org_unit(node)
            if authoritative_pg_only and not scoped_mode:
                auth_svc.evaluator.replace_org_units(tuple(pg_org_units))

            if scoped_mode:
                assert ws_scope is not None
                ws_rows = (
                    (await conn.execute(_SQL_WORKSPACES_BY_SCOPE, {"ws_scope": ws_scope}))
                    .mappings()
                    .all()
                )
            else:
                ws_rows = (await conn.execute(_SQL_WORKSPACES_ALL_SCOPED)).mappings().all()
            pg_workspaces: list[WorkspaceEntity] = []
            for w in ws_rows:
                ws_id = str(w["id"])
                raw_st = w.get("settings_jsonb")
                st_dict: dict[str, object] = {}
                if isinstance(raw_st, dict):
                    st_dict = raw_st
                elif isinstance(raw_st, str):
                    try:
                        decoded = json.loads(raw_st)
                        if isinstance(decoded, dict):
                            st_dict = decoded
                    except ValueError:
                        st_dict = {}
                ui_vis = (
                    str(st_dict["ui_visibility_mode"]).strip()
                    if st_dict.get("ui_visibility_mode")
                    else None
                )
                personal_owner = (
                    str(st_dict["personal_owner_user_id"]).strip()
                    if st_dict.get("personal_owner_user_id")
                    else None
                )
                raw_phase = str(st_dict.get("lifecycle_phase") or "BUILD").strip().upper()
                lifecycle_phase = (
                    raw_phase if raw_phase in ("BUILD", "RUN", "MIGRATION") else "BUILD"
                )
                db_vis = cast(WorkspaceVisibilityMode, str(w["visibility_mode"]))
                existing = auth_svc.evaluator.get_workspace(ws_id)
                ws_entity = WorkspaceEntity(
                    id=ws_id,
                    slug=str(w["slug"]),
                    name=str(w["name"]),
                    owner_org_unit_id=str(w["owner_org_unit_id"]),
                    visibility_mode=db_vis,
                    datasources=existing.datasources if existing else (),
                    personal_owner_user_id=personal_owner,
                    ui_visibility_mode=ui_vis,
                    lifecycle_phase=lifecycle_phase,
                )
                pg_workspaces.append(ws_entity)
                if (scoped_mode or not authoritative_pg_only) and (
                    existing is None
                    or existing.owner_org_unit_id != str(w["owner_org_unit_id"])
                    or existing.name != str(w["name"])
                    or existing.visibility_mode != db_vis
                    or existing.personal_owner_user_id != personal_owner
                    or existing.ui_visibility_mode != ui_vis
                    or existing.lifecycle_phase != lifecycle_phase
                ):
                    auth_svc.evaluator.upsert_workspace(ws_entity)
            if authoritative_pg_only and not scoped_mode:
                auth_svc.evaluator.replace_workspaces(tuple(pg_workspaces))

            if scoped_mode:
                assert ws_scope is not None
                mem_rows = (
                    (await conn.execute(_SQL_MEMBERSHIPS_BY_WORKSPACE, {"ws_scope": ws_scope}))
                    .mappings()
                    .all()
                )
            else:
                mem_rows = (await conn.execute(_SQL_MEMBERSHIPS_ALL_SCOPED)).mappings().all()
            pg_memberships: list[WorkspaceMembershipEntity] = []
            for m in mem_rows:
                mem_entity = WorkspaceMembershipEntity(
                    id=str(m["id"]),
                    workspace_id=str(m["workspace_id"]),
                    role=cast(PlatformRole, str(m["role"])),
                    access_mode=cast(AccessMode, str(m["access_mode"])),
                    user_id=str(m["user_id"]) if m["user_id"] else None,
                    invited_org_unit_id=(
                        str(m["invited_org_unit_id"]) if m["invited_org_unit_id"] else None
                    ),
                )
                pg_memberships.append(mem_entity)
                if scoped_mode or not authoritative_pg_only:
                    auth_svc.evaluator.upsert_membership(mem_entity)
            if authoritative_pg_only and not scoped_mode:
                auth_svc.evaluator.replace_memberships(tuple(pg_memberships))
        if not scoped_mode:
            _record_sync_meta(auth_svc, engine)
        if req_state is not None:
            req_state._orcia_topology_synced = True
        logger.debug(
            "topology_sync_completed",
            scoped_mode=scoped_mode,
            scoped_workspace=ws_scope,
            org_units=len(pg_org_units),
            workspaces=len(pg_workspaces),
            memberships=len(pg_memberships),
        )
    except Exception as exc:
        logger.error(
            "finops_sync_evaluator_topology_failed",
            error_type=type(exc).__name__,
            detail=str(exc),
            authoritative_pg_only=authoritative_pg_only,
        )
        if authoritative_pg_only or is_pg_runtime_active():
            path = str(getattr(getattr(request, "url", None), "path", "/"))
            raise TransientInfraError(
                detail_code="ERR_ORG_PG_UNAVAILABLE_TOPOLOGY",
                instance=path,
            ) from exc
        return


__all__ = ["sync_evaluator_topology_from_pg"]
