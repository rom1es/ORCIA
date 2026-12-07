"""Unit tests for Story 31.4 workspace pack activation, slots & run-lock endpoints."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.unit.fakes.test_app_helpers import use_cassette_llm

from orcia_core.packs import (
    EffectiveSlotBindingView,
    MissingDatasourceSlot,
    PackSlotSpec,
    PackSlotTargetKind,
    PackSlotUnboundError,
    SlotBindingInput,
    WorkspacePackView,
)
from orcia_core.permissions.models import (
    OrgUnitNode,
    WorkspaceEntity,
    WorkspaceMembershipEntity,
)
from orcia_core.workflows.schemas_v2 import WorkflowDefinitionV2

WS_ID = "0195f000-0000-7000-8000-000000000301"
RUN_ID = "run-0195f000-0000-7000-8000-000000000999"


def _make_isolated_app(monkeypatch: pytest.MonkeyPatch, app: FastAPI) -> Any:
    for k in ("DATABASE_URL", "ORCIA_ENABLE_PG_SESSION_MAKER"):
        monkeypatch.delenv(k, raising=False)
    for k, v in (
        ("ORCIA_ENV_FILE", "/nonexistent/.env"),
        ("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1"),
        ("ORCIA_USE_CASSETTE_LLM", "true"),
        ("ORCIA_ENV", "local"),
    ):
        monkeypatch.setenv(k, v)
    use_cassette_llm(app)
    auth_svc = app.state.auth_service
    ev = auth_svc.evaluator
    org_id = "0192c4e0-0000-7000-8000-000000000001"
    ev.upsert_org_unit(OrgUnitNode(id=org_id, slug="root", name="R", unit_type="ENTERPRISE"))
    ev.upsert_workspace(
        WorkspaceEntity(
            id=WS_ID,
            slug="ws-314-unit",
            name="WS 314 Unit",
            owner_org_unit_id=org_id,
            visibility_mode="STANDARD",
        )
    )
    uids = {auth_svc.resolve_user().id, auth_svc.resolve_user(persona_key="karim").id}
    for idx, uid in enumerate(uids):
        ev.upsert_membership(
            WorkspaceMembershipEntity(
                id=f"mem-314-{idx}",
                workspace_id=WS_ID,
                user_id=uid,
                role="TEAM_LEAD",
                access_mode="CONTRIBUTOR_ACTION_REQUIRED",
            )
        )
    return app


class _StubWorkspacePacksService:
    def __init__(self, *, fail_missing_slot: bool = False) -> None:
        self.fail_missing_slot = fail_missing_slot
        self.bound_calls: list[tuple[str, str, list[SlotBindingInput]]] = []
        self.reordered: list[str] = []

    def has_engine(self) -> bool:
        return True

    def _miss(self) -> tuple[list[str], list[MissingDatasourceSlot]]:
        if not self.fail_missing_slot:
            return [], []
        return ["git-repo"], [MissingDatasourceSlot("git-repo", "git", True, "git-repo")]

    async def list_workspace_packs(self, _ws: str, **_kw: Any) -> list[WorkspacePackView]:
        miss, miss_ds = self._miss()
        return [
            WorkspacePackView.model_construct(
                bundle_id="0195f000-0000-7000-8000-000000000801",
                pack_id="orcia-pack-sdlc",
                slug="sdlc",
                name="SDLC Pack",
                version="2.4.0",
                bundle_kind="SYSTEM",
                scope_type="GLOBAL",
                scope_id="global",
                status="PUBLISHED",
                archive_sha256="a" * 64,
                is_active=True,
                priority_order=1,
                declared_slots=[PackSlotSpec(slot_key="git-repo", scheme="git", required=True)],
                slot_bindings=[],
                missing_slots=miss,
                missing_datasource_slots=miss_ds,
                readiness_ok=not self.fail_missing_slot,
            )
        ]

    async def activate_pack(
        self, *, workspace_id: str, pack_slug: str, allow_unbound: bool = True, **_kw: Any
    ) -> dict[str, Any]:
        if self.fail_missing_slot and not allow_unbound:
            raise PackSlotUnboundError(pack_slug=pack_slug, missing_slots=["git-repo"])
        miss, miss_ds = self._miss()
        return {
            "activation_id": "act-1",
            "workspace_id": workspace_id,
            "pack_bundle_id": "b-1",
            "pack_slug": pack_slug,
            "version": "2.4.0",
            "priority_order": 1,
            "is_active": True,
            "activated_at_iso": "2026-11-26T12:00:00Z",
            "readiness_ok": not miss,
            "missing_slots": miss,
            "missing_datasource_slots": miss_ds,
        }

    async def deactivate_pack(
        self, *, workspace_id: str, pack_slug: str, **_kw: Any
    ) -> dict[str, Any]:
        return {
            "workspace_id": workspace_id,
            "pack_bundle_id": "b-1",
            "pack_slug": pack_slug,
            "is_active": False,
        }

    async def reorder_packs(
        self, *, ordered_pack_slugs: Sequence[str], **_kw: Any
    ) -> list[dict[str, Any]]:
        self.reordered = list(ordered_pack_slugs)
        return [
            {"pack_slug": s, "pack_bundle_id": f"b-{i}", "priority_order": i}
            for i, s in enumerate(ordered_pack_slugs, 1)
        ]

    async def bind_pack_slots(
        self, *, workspace_id: str, pack_slug: str, bindings: Sequence[SlotBindingInput], **_kw: Any
    ) -> list[EffectiveSlotBindingView]:
        self.bound_calls.append((workspace_id, pack_slug, list(bindings)))
        ds_k = PackSlotTargetKind.WORKSPACE_DATASOURCE
        return [
            EffectiveSlotBindingView(
                id="bind-1",
                workspace_id=workspace_id,
                pack_bundle_id="b-1",
                pack_slug=pack_slug,
                slot_key=b.slot_key,
                target_kind=b.target_kind,
                target_id=b.target_id,
                bound_datasource_id=b.target_id if b.target_kind == ds_k else None,
                connector_scheme=b.connector_scheme or "git",
                is_effective_bound=b.target_kind != PackSlotTargetKind.UNBOUND,
            )
            for b in bindings
        ]

    async def enforce_run_start_readiness(self, **_kw: Any) -> list[Any]:
        if self.fail_missing_slot:
            raise PackSlotUnboundError(pack_slug="sdlc", missing_slots=["git-repo"])
        return []

    async def get_run_lock(self, *, run_id: str) -> dict[str, Any] | None:
        if run_id != RUN_ID:
            return None
        p = {
            "pack_bundle_id": "b-1",
            "pack_slug": "sdlc",
            "version": "2.4.0",
            "archive_sha256": "a" * 64,
            "priority_order": 1,
        }
        return {
            "run_id": RUN_ID,
            "workspace_id": WS_ID,
            "pinned_packs": [p],
            "manifest_sha256": "c" * 64,
        }


def test_workspace_packs_router_happy_paths_422_and_observer_guards(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Verify GET/activate/deactivate/reorder/slots/run-lock routes & RFC 9457 guards."""
    app = _make_isolated_app(monkeypatch, seeded_test_app)
    stub = _StubWorkspacePacksService(fail_missing_slot=True)
    app.state.workspace_packs_service = stub
    client = TestClient(app)

    base = f"/api/v1/workspaces/{WS_ID}/packs"
    # Observer blocked on all mutations
    slot_body = {"bindings": [{"slot_key": "git-repo", "target_kind": "INTERNAL"}]}
    for method, url, payload in (
        ("post", f"{base}/sdlc/activate", {}),
        ("delete", f"{base}/sdlc/deactivate", None),
        ("put", f"{base}/reorder", {"ordered_pack_slugs": ["sdlc"]}),
        ("put", f"{base}/sdlc/slots", slot_body),
    ):
        hdrs = {"x-orcia-access-mode": "READ_ONLY_OBSERVER"}
        resp = getattr(client, method)(
            url, headers=hdrs, **({"json": payload} if payload is not None else {})
        )
        assert resp.status_code == 403
        assert resp.json()["error_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

    # Unknown workspace -> 404
    missing_ws = client.get("/api/v1/workspaces/0195f000-0000-7000-8000-00000000ffff/packs")
    assert missing_ws.status_code == 404

    # List shows missing_slots and missing_datasource_slots
    list_resp = client.get(base)
    assert list_resp.status_code == 200
    assert list_resp.json()["packs"][0]["missing_slots"] == ["git-repo"]
    assert list_resp.json()["packs"][0]["missing_datasource_slots"][0]["slot_id"] == "git-repo"

    # Soft activation (default allow_unbound=True) -> 200 + missing_datasource_slots
    act_soft = client.post(f"{base}/sdlc/activate")
    assert act_soft.status_code == 200
    assert act_soft.json()["is_active"] is True
    assert act_soft.json()["readiness_ok"] is False
    assert act_soft.json()["missing_datasource_slots"][0]["connector_scheme"] == "git"

    # Strict activation (allow_unbound=False) -> 422 ERR_PACK_SLOT_UNBOUND
    act_err = client.post(
        f"{base}/sdlc/activate", headers={"Accept-Language": "fr"}, json={"allow_unbound": False}
    )
    assert act_err.status_code == 422
    assert act_err.json()["error_code"] == "ERR_PACK_SLOT_UNBOUND"
    assert "git-repo" in act_err.json()["detail"]

    # Bind slot -> activate -> reorder -> deactivate -> get run lock
    ds_entry = {"slot_key": "git-repo", "target_kind": "WORKSPACE_DATASOURCE", "target_id": "d1"}
    bind_resp = client.put(f"{base}/sdlc/slots", json={"bindings": [ds_entry]})
    assert bind_resp.status_code == 200
    assert bind_resp.json()["slot_bindings"][0]["is_effective_bound"] is True

    stub.fail_missing_slot = False
    act_ok = client.post(f"{base}/sdlc/activate", json={})
    assert act_ok.status_code == 200 and act_ok.json()["priority_order"] == 1
    reord = client.put(f"{base}/reorder", json={"ordered_pack_slugs": ["orcia-docs", "sdlc"]})
    assert [p["pack_slug"] for p in reord.json()["packs"]] == ["orcia-docs", "sdlc"]
    deact = client.delete(f"{base}/sdlc/deactivate")
    assert deact.status_code == 200 and deact.json()["is_active"] is False
    lock_resp = client.get(f"/api/v1/runs/{RUN_ID}/lock")
    assert lock_resp.status_code == 200
    assert lock_resp.json()["pinned_packs"][0]["pack_slug"] == "sdlc"
    missing_lock_url = "/api/v1/runs/run-0195f000-0000-7000-8000-000000000000/lock"
    assert client.get(missing_lock_url).status_code == 404


def test_workflow_v2_run_start_fails_closed_before_dispatch(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Workflow-v2 run start must reject 422 ERR_PACK_SLOT_UNBOUND before calling dispatcher."""
    app = _make_isolated_app(monkeypatch, seeded_test_app)
    monkeypatch.setattr(
        "orcia_api.routers._workflows_pack_lock_helpers.is_pg_runtime_active", lambda _r: True
    )
    app.state.workspace_packs_service = _StubWorkspacePacksService(fail_missing_slot=True)
    wf = WorkflowDefinitionV2(
        id="wf-314-test", slug="wf-314-test", title="WF 31.4 Test", pack_id="orcia-pack-sdlc"
    )
    spy = type("_Spy", (), {"called": False})()

    async def _list_wf() -> list[WorkflowDefinitionV2]:
        return [wf]

    async def _fail_dispatch(*_a: Any, **_kw: Any) -> Any:
        spy.called = True
        raise AssertionError("dispatcher must not be called")

    app.state.workflows_v2_sql_store = type(
        "_WfStore", (), {"list_persisted_workflows": staticmethod(_list_wf)}
    )()
    app.state.process_execution_dispatcher = type(
        "_Disp", (), {"dispatch": staticmethod(_fail_dispatch)}
    )()
    resp = TestClient(app).post(
        "/api/v1/workflows/v2/wf-314-test/runs",
        json={"workspace_id": WS_ID, "inputs": {"objective": "Ship"}},
    )
    assert resp.status_code == 422
    assert resp.json()["error_code"] == "ERR_PACK_SLOT_UNBOUND"
    assert "git-repo" in resp.json()["detail"]
    assert spy.called is False
