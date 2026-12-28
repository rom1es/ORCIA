"""Unit tests for Story 31.5 FastAPI `/api/v1/packs/composer` & DBAPIError (`<= 260 L`)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import DBAPIError
from uuid_utils import uuid7

from orcia_api.middleware.trace_and_error import register_exception_handlers
from orcia_api.routers.pack_composer import router as pack_composer_router
from orcia_api.routers.packs import router as packs_router
from orcia_core.packs import (
    PackDraftDetail,
    PackDraftEntityType,
    PackDraftMemberView,
    PackExportResult,
)
from orcia_core.permissions import build_default_auth_and_org_service
from orcia_core.permissions.models import (
    OrgUnitNode,
    WorkspaceEntity,
    WorkspaceMembershipEntity,
)


@pytest.mark.asyncio
async def test_pack_composer_router_and_dbapi_error_handlers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `/api/v1/packs/composer`, `/api/v1/packs/{id}/export`, 403 guards & DBAPIError."""
    monkeypatch.setenv("ORCIA_ENV_FILE", "/nonexistent/.env")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("ORCIA_ENABLE_PG_SESSION_MAKER", raising=False)
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    monkeypatch.setenv("ORCIA_ENV", "local")
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(pack_composer_router)
    app.include_router(packs_router)
    app.state.auth_service = build_default_auth_and_org_service(
        allow_persona_impersonation=True,
        seed_reference_personas=True,
    )
    ws_id = "0195f000-0000-7000-8000-000000000301"
    org_id = "0192c4e0-0000-7000-8000-000000000001"
    auth_svc = app.state.auth_service
    default_user = auth_svc.resolve_user()
    ev = auth_svc.evaluator
    ev.upsert_org_unit(OrgUnitNode(id=org_id, slug="root", name="R", unit_type="ENTERPRISE"))
    ev.upsert_workspace(
        WorkspaceEntity(
            id=ws_id,
            slug="ws-315-unit",
            name="WS 315 Unit",
            owner_org_unit_id=org_id,
            visibility_mode="STANDARD",
        )
    )
    ev.upsert_membership(
        WorkspaceMembershipEntity(
            id="mem-315-0",
            workspace_id=ws_id,
            user_id=default_user.id,
            role="TEAM_LEAD",
            access_mode="CONTRIBUTOR_ACTION_REQUIRED",
        )
    )
    bid = str(uuid7())
    sample_detail = PackDraftDetail(
        bundle_id=bid,
        pack_id="orcia-pack-comp",
        slug="comp",
        name="Comp Pack",
        version="0.1.0",
        scope_type="WORKSPACE",
        scope_id=ws_id,
        members=[
            PackDraftMemberView(
                id=str(uuid7()),
                draft_bundle_id=bid,
                entity_type=PackDraftEntityType.AGENT,
                entity_id="ag-1",
                entity_slug="ag-1",
                catalog_item_id=str(uuid7()),
            )
        ],
    )

    class _StubComposerSvc:
        async def create_draft(self, **_kw: Any) -> PackDraftDetail:
            return sample_detail

        async def list_drafts(self, **_kw: Any) -> list[PackDraftDetail]:
            return [sample_detail]

        async def get_draft(self, *_a: Any, **_kw: Any) -> PackDraftDetail:
            return sample_detail

        async def update_draft(self, *_a: Any, **_kw: Any) -> PackDraftDetail:
            return sample_detail

        async def set_members(self, *_a: Any, **_kw: Any) -> PackDraftDetail:
            return sample_detail

        async def delete_draft(self, *_a: Any, **_kw: Any) -> dict[str, str]:
            return {"bundle_id": bid, "slug": "comp", "version": "0.1.0"}

        async def publish_draft(self, *_a: Any, **_kw: Any) -> PackDraftDetail:
            return sample_detail.model_copy(update={"status": "PUBLISHED"})

        async def export_bundle(self, *_a: Any, **_kw: Any) -> PackExportResult:
            return PackExportResult(
                bundle_id=bid,
                slug="comp",
                version="0.1.0",
                archive_sha256="b" * 64,
                lockfile_bundle_sha256="c" * 64,
                zip_bytes=b"PK\x05\x06" + b"\x00" * 18,
            )

    app.state.pack_composer_service = _StubComposerSvc()

    @app.get("/_test/dbapi/{pgcode}")
    async def _raise_dbapi(pgcode: str) -> None:
        orig = SimpleNamespace(pgcode=pgcode)
        if pgcode == "23503":
            msg = "violates foreign key constraint on pack_draft_memberships"
        elif pgcode == "23503_fk":
            orig = SimpleNamespace(pgcode="23503")
            msg = "violates foreign key constraint on step_executions"
        elif pgcode == "23505_pack":
            orig = SimpleNamespace(pgcode="23505")
            msg = "duplicate key value violates unique constraint on declarative_pack_bundles"
        else:
            msg = "err"
        raise DBAPIError(msg, None, orig)  # type: ignore[arg-type]

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r_create = await client.post(
            "/api/v1/packs/composer",
            json={"slug": "comp", "name": "Comp", "scope_type": "WORKSPACE", "scope_id": ws_id},
        )
        assert r_create.status_code == 201
        assert (
            await client.get(f"/api/v1/packs/composer?scope_type=WORKSPACE&scope_id={ws_id}")
        ).status_code == 200
        assert (await client.get(f"/api/v1/packs/composer/{bid}")).status_code == 200
        assert (
            await client.patch(f"/api/v1/packs/composer/{bid}", json={"name": "New"})
        ).status_code == 200
        assert (
            await client.put(
                f"/api/v1/packs/composer/{bid}/members",
                json={"members": [{"entity_type": "AGENT", "entity_id": "ag-1"}]},
            )
        ).status_code == 200
        assert (await client.post(f"/api/v1/packs/composer/{bid}/publish")).json()[
            "status"
        ] == "PUBLISHED"
        exp_comp = await client.post(f"/api/v1/packs/composer/{bid}/export")
        assert exp_comp.status_code == 200
        exp = await client.post(f"/api/v1/packs/{bid}/export")
        assert exp.status_code == 200
        assert exp.headers["x-orcia-archive-sha256"] == "b" * 64
        assert (await client.delete(f"/api/v1/packs/composer/{bid}")).json()["deleted"] is True

        r_obs = await client.post(
            "/api/v1/packs/composer",
            headers={"x-orcia-access-mode": "READ_ONLY_OBSERVER"},
            json={"slug": "comp", "name": "Comp", "scope_type": "WORKSPACE", "scope_id": ws_id},
        )
        assert r_obs.status_code == 403
        assert r_obs.json()["error_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

        assert (await client.get("/_test/dbapi/23503")).json()[
            "error_code"
        ] == "ERR_ENTITY_REFERENCED_BY_PACK_DRAFT"
        assert (await client.get("/_test/dbapi/23503_fk")).json()[
            "error_code"
        ] == "ERR_FOREIGN_KEY_CONSTRAINT_CONFLICT"
        assert (await client.get("/_test/dbapi/23505")).json()[
            "error_code"
        ] == "ERR_UNIQUE_CONSTRAINT_CONFLICT"
        assert (await client.get("/_test/dbapi/23505_pack")).json()[
            "error_code"
        ] == "ERR_PACK_VERSION_CONFLICT"
        assert (await client.get("/_test/dbapi/23514")).status_code == 422
        assert (await client.get("/_test/dbapi/99999")).status_code == 500


@pytest.mark.asyncio
async def test_composer_scopes_export_and_closure_serialization(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Verify composer scope resolution, GLOBAL/BU guards, closure serialization & export RBAC."""
    from starlette.requests import Request as StarletteRequest
    from tests.unit.fakes.test_app_helpers import use_cassette_llm

    from orcia_api.routers._pack_composer_helpers import (
        compute_caller_composer_scopes,
        enforce_composer_scope_access,
        execute_export_pack_zip_handler,
        serialize_closure_report,
    )
    from orcia_core.packs import (
        ClosureMissingDependency,
        PackClosureReport,
        PackScopeEscalationForbiddenError,
        ProseLintWarning,
    )
    from orcia_core.permissions.errors import ObserverModeReadOnlyError, ScopeAccessDeniedError

    for k in ("DATABASE_URL", "ORCIA_ENABLE_PG_SESSION_MAKER"):
        monkeypatch.delenv(k, raising=False)
    for k, v in (
        ("ORCIA_ENV_FILE", "/nonexistent/.env"),
        ("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1"),
        ("ORCIA_USE_CASSETTE_LLM", "true"),
        ("ORCIA_ENV", "local"),
    ):
        monkeypatch.setenv(k, v)
    app = seeded_test_app
    use_cassette_llm(app)
    org_root, org_bu = (
        "0192c4e0-0000-7000-8000-000000000001",
        "0192c4e0-0000-7000-8000-000000000099",
    )
    ws_priv, ws_pub = "0195f000-0000-7000-8000-000000000388", "0195f000-0000-7000-8000-000000000389"
    auth_svc = app.state.auth_service
    marc, claire = (
        auth_svc.resolve_user(persona_key="marc"),
        auth_svc.resolve_user(persona_key="claire"),
    )
    ev = auth_svc.evaluator
    ev.upsert_org_unit(OrgUnitNode(id=org_root, slug="root", name="Root", unit_type="ENTERPRISE"))
    ev.upsert_org_unit(
        OrgUnitNode(
            id=org_bu,
            slug="bu",
            name="BU",
            unit_type="BU",
            parent_id=org_root,
            lead_user_id=marc.id,
        )
    )
    ev.upsert_workspace(
        WorkspaceEntity(
            id=ws_priv,
            slug="priv",
            name="Priv",
            owner_org_unit_id=org_root,
            ui_visibility_mode="PRIVATE_USER",
            personal_owner_user_id="other",
        )
    )
    ev.upsert_workspace(
        WorkspaceEntity(
            id=ws_pub, slug="pub", name="Pub", owner_org_unit_id=org_bu, visibility_mode="STANDARD"
        )
    )
    ev.upsert_membership(
        WorkspaceMembershipEntity(
            id="m-k-priv",
            workspace_id=ws_priv,
            user_id=marc.id,
            role="TEAM_LEAD",
            access_mode="CONTRIBUTOR_ACTION_REQUIRED",
        )
    )
    ev.upsert_membership(
        WorkspaceMembershipEntity(
            id="m-c-pub",
            workspace_id=ws_pub,
            user_id=claire.id,
            role="OBSERVER",
            access_mode="READ_ONLY_OBSERVER",
        )
    )
    rep = PackClosureReport(
        complete=False,
        missing_dependencies=[
            ClosureMissingDependency(
                entity_type="SKILL",
                entity_id="s1",
                reason="MISSING",
                referenced_by="WORKFLOW_V2:wf",
            )
        ],
        non_active_dependencies=[
            ClosureMissingDependency(
                entity_type="AGENT", entity_id="a1", reason="DRAFT", referenced_by="WORKFLOW_V2:wf"
            )
        ],
        prose_lint_warnings=[
            ProseLintWarning(
                entity_type="AGENT", entity_slug="a1", token="@b", message="Qualify handle"
            )
        ],
        auto_included_count=1,
    )
    assert serialize_closure_report(None) is None
    ser_rep = serialize_closure_report(rep)
    assert (
        ser_rep is not None
        and ser_rep.auto_included_count == 1
        and len(ser_rep.missing_dependencies) == 1
    )

    def _req(persona: str) -> StarletteRequest:
        return StarletteRequest(
            {
                "type": "http",
                "app": app,
                "method": "GET",
                "path": "/api/v1/packs/composer",
                "query_string": f"persona_key={persona}".encode(),
                "headers": [],
            }
        )

    r_marc, r_claire = _req("marc"), _req("claire")
    _, is_admin, allowed_ws, allowed_orgs = await compute_caller_composer_scopes(
        r_marc, persona_key="marc"
    )
    assert not is_admin and ws_priv not in allowed_ws and org_bu in allowed_orgs
    with pytest.raises(ObserverModeReadOnlyError):
        await enforce_composer_scope_access(
            r_claire, scope_type="BU", scope_id=org_bu, require_write=True, persona_key="claire"
        )
    with pytest.raises(PackScopeEscalationForbiddenError):
        await enforce_composer_scope_access(
            r_marc, scope_type="GLOBAL", scope_id="global", require_write=True, persona_key="marc"
        )
    assert (
        await enforce_composer_scope_access(
            r_claire,
            scope_type="GLOBAL",
            scope_id="global",
            require_write=False,
            persona_key="claire",
        )
    )[0].id == claire.id
    await enforce_composer_scope_access(
        r_marc, scope_type="BU", scope_id=org_bu, require_write=True, persona_key="marc"
    )
    with pytest.raises(ScopeAccessDeniedError):
        await enforce_composer_scope_access(
            r_claire,
            scope_type="BU",
            scope_id="0192c4e0-0000-7000-8000-000000000777",
            require_write=False,
            persona_key="claire",
        )
    with pytest.raises(ScopeAccessDeniedError):
        await enforce_composer_scope_access(
            r_marc, scope_type="BU", scope_id=org_root, require_write=True, persona_key="marc"
        )

    class _StubExportSvc:
        def __init__(self, stype: str, sid: str) -> None:
            self._st, self._sid = stype, sid

        async def get_draft(self, bid: str, **_kw: Any) -> PackDraftDetail:
            return PackDraftDetail(
                bundle_id=bid,
                pack_id="orcia-pack-g",
                slug="g",
                name="G",
                version="1.0.0",
                bundle_kind="SYSTEM" if self._st == "GLOBAL" else "CUSTOM",
                scope_type=self._st,
                scope_id=self._sid,
                status="PUBLISHED" if self._st == "GLOBAL" else "DRAFT",
            )

        async def export_bundle(self, bid: str, **_kw: Any) -> PackExportResult:
            return PackExportResult(
                bundle_id=bid,
                slug="g",
                version="1.0.0",
                archive_sha256="a" * 64,
                lockfile_bundle_sha256="b" * 64,
                zip_bytes=b"PK",
            )

    resp_obs = await execute_export_pack_zip_handler(
        "b1",
        request=r_claire,
        svc=_StubExportSvc("GLOBAL", "global"),  # type: ignore[arg-type]
        persona_key="claire",
    )
    assert resp_obs.status_code == 200
    with pytest.raises(ObserverModeReadOnlyError):
        await execute_export_pack_zip_handler(
            "b2",
            request=r_claire,
            svc=_StubExportSvc("WORKSPACE", ws_pub),  # type: ignore[arg-type]
            auto_include_dependencies=True,
            persona_key="claire",
        )


@pytest.mark.asyncio
async def test_workspace_packs_guards_confidential_observer_and_pg_refresh(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify confidential/observer workspace pack guards and PG catalog refresh toggle."""
    from unittest.mock import AsyncMock

    from starlette.requests import Request as StarletteRequest

    from orcia_api.routers import _workspace_packs_guards as ws_guards
    from orcia_core.permissions.errors import (
        ObserverModeReadOnlyError,
        ResourceNotFoundError,
        ScopeAccessDeniedError,
    )
    from orcia_core.permissions.models import UserIdentity

    ws_id = "0195f000-0000-7000-8000-000000000701"
    user = UserIdentity(
        id="u-alice",
        email="alice@orcia.test",
        display_name="Alice",
        auth_mode="LOCAL",
        human_profile_archetype="ARCHITECT",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id="team-1",
    )
    req = StarletteRequest(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/workspaces/ws/packs",
            "headers": [],
            "app": SimpleNamespace(state=SimpleNamespace()),
        }
    )
    ev: Any = SimpleNamespace(
        get_workspace=lambda _w: None, resolve_workspace_access=lambda _u, _w: None
    )
    monkeypatch.setattr(ws_guards, "resolve_request_user", lambda _r, persona_key=None: user)
    monkeypatch.setattr(ws_guards, "get_auth_service", lambda _r: SimpleNamespace(evaluator=ev))
    monkeypatch.setattr(ws_guards, "sync_evaluator_topology_from_pg", AsyncMock())
    with pytest.raises(ResourceNotFoundError):
        await ws_guards.enforce_workspace_packs_access(req, ws_id, require_write=False)

    ev.get_workspace = lambda _w: WorkspaceEntity(
        id=ws_id,
        slug="conf",
        name="Conf",
        owner_org_unit_id="ou-other",
        visibility_mode="CONFIDENTIAL_RESTRICTED",
    )
    with pytest.raises(ResourceNotFoundError):
        await ws_guards.enforce_workspace_packs_access(req, ws_id, require_write=False)

    ev.get_workspace = lambda _w: WorkspaceEntity(
        id=ws_id, slug="std", name="Std", owner_org_unit_id="ou-other", visibility_mode="STANDARD"
    )
    with pytest.raises(ScopeAccessDeniedError):
        await ws_guards.enforce_workspace_packs_access(req, ws_id, require_write=False)

    ev.resolve_workspace_access = lambda _u, _w: SimpleNamespace(access_mode="READ_ONLY_OBSERVER")
    with pytest.raises(ObserverModeReadOnlyError):
        await ws_guards.enforce_workspace_packs_access(req, ws_id, require_write=True)

    sync_spy = AsyncMock()
    monkeypatch.setattr(ws_guards, "is_pg_runtime_active", lambda _r: False)
    monkeypatch.setattr(ws_guards, "get_agents_and_skills_service", lambda _r: object())
    monkeypatch.setattr(ws_guards, "sync_from_postgres18_if_enabled", sync_spy)
    await ws_guards.refresh_workspace_catalog_consistency(req, ws_id)
    assert sync_spy.await_count == 0
    monkeypatch.setattr(ws_guards, "is_pg_runtime_active", lambda _r: True)
    await ws_guards.refresh_workspace_catalog_consistency(req, ws_id)
    sync_spy.assert_awaited_once()


@pytest.mark.asyncio
async def test_packs_scope_visibility_import_system_and_delete_guards(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify pack visibility filtering, SYSTEM import rejection & delete scope guards."""
    import io
    import zipfile

    import yaml  # type: ignore[import-untyped]
    from starlette.requests import Request as StarletteRequest

    from orcia_api.routers import _packs_scope_guards as scope_guards
    from orcia_core.packs import PackBundleNotFoundError, PackScopeEscalationForbiddenError
    from orcia_core.permissions.models import UserIdentity

    user = UserIdentity(
        id="u-alice",
        email="alice@orcia.test",
        display_name="Alice",
        auth_mode="LOCAL",
        human_profile_archetype="ARCHITECT",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id="team-1",
    )
    req = StarletteRequest(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/packs",
            "headers": [],
            "app": SimpleNamespace(state=SimpleNamespace()),
        }
    )
    ev: Any = SimpleNamespace(
        get_workspace=lambda wid: (
            SimpleNamespace(id=wid, owner_org_unit_id="team-sub") if wid == "ws-child" else None
        ),
        get_descendant_org_unit_ids=lambda oid: {"team-sub"} if oid == "bu-parent" else set(),
    )

    async def _scopes(
        _req: Any, **_kw: Any
    ) -> tuple[UserIdentity, bool, frozenset[str], frozenset[str]]:
        return (user, False, frozenset({"ws-child"}), frozenset({"team-1"}))

    monkeypatch.setattr(scope_guards, "compute_caller_composer_scopes", _scopes)
    monkeypatch.setattr(scope_guards, "get_auth_service", lambda _r: SimpleNamespace(evaluator=ev))
    rows = [
        {
            "slug": "priv-ok",
            "bundle_kind": "CUSTOM",
            "scope_type": "PRIVATE_USER",
            "scope_id": "u-alice",
        },
        {
            "slug": "priv-no",
            "bundle_kind": "CUSTOM",
            "scope_type": "PRIVATE_USER",
            "scope_id": "u-bob",
        },
        {"slug": "bu-desc", "bundle_kind": "CUSTOM", "scope_type": "BU", "scope_id": "bu-parent"},
        {"slug": "bu-no", "bundle_kind": "CUSTOM", "scope_type": "BU", "scope_id": "bu-other"},
        {
            "slug": "ws-ok",
            "bundle_kind": "CUSTOM",
            "scope_type": "WORKSPACE",
            "scope_id": "ws-child",
        },
    ]
    visible = await scope_guards.filter_visible_pack_rows(req, rows)  # type: ignore[arg-type]
    assert [r["slug"] for r in visible] == [
        "priv-ok",
        "bu-desc",
        "ws-ok",
    ]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "apm.yml",
            yaml.safe_dump(
                {
                    "name": "sys",
                    "version": "1.0.0",
                    "x-orcia": {
                        "slug": "sys",
                        "bundle_kind": "SYSTEM",
                        "scope_type": "WORKSPACE",
                        "scope_id": "ws-1",
                    },
                }
            ),
        )
    monkeypatch.setattr(scope_guards, "enforce_pack_mutation_guard", lambda *_a, **_kw: user)
    with pytest.raises(PackScopeEscalationForbiddenError):
        await scope_guards.resolve_and_authorize_import_scope(
            req, zip_bytes=buf.getvalue(), req_scope_type=None, req_scope_id=None
        )

    class _ImportStub:
        def __init__(self, eng: object | None, bundle: dict[str, object] | None) -> None:
            self._engine, self._bundle = eng, bundle

        async def get_bundle(self, _bid: str) -> dict[str, object] | None:
            return self._bundle

    with pytest.raises(PackBundleNotFoundError):
        await scope_guards.enforce_pack_bundle_delete_guard(
            req,
            bundle_id="m",
            import_svc=_ImportStub(object(), None),  # type: ignore[arg-type]
        )
    assert (
        await scope_guards.enforce_pack_bundle_delete_guard(
            req,
            bundle_id="m",
            import_svc=_ImportStub(None, None),  # type: ignore[arg-type]
        )
        == user
    )

    async def _allow_scope(*_a: Any, **_kw: Any) -> tuple[UserIdentity, str]:
        return (user, "ws-1")

    monkeypatch.setattr(scope_guards, "enforce_composer_scope_access", _allow_scope)
    assert (
        await scope_guards.enforce_pack_bundle_delete_guard(
            req,
            bundle_id="c",
            import_svc=_ImportStub(  # type: ignore[arg-type]
                object(), {"bundle_kind": "CUSTOM", "scope_type": "WORKSPACE", "scope_id": "ws-1"}
            ),
        )
        == user
    )
