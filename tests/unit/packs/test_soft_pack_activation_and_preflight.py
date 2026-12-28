"""Unit tests for soft pack activation, structured missing slots, and preflight dedup."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
from starlette.requests import Request

from orcia_api.routers._pack_readiness_preflight import enforce_pack_slot_readiness_preflight
from orcia_api.routers._workspace_packs_guards import (
    serialize_missing_datasource_slots,
    serialize_workspace_pack,
)
from orcia_core.packs import (
    EffectiveSlotBindingView,
    MissingDatasourceSlot,
    PackActivationInvalidError,
    PackSlotSpec,
    PackSlotTargetKind,
    PackSlotUnboundError,
    PinnedPackManifestEntry,
    WorkspacePacksService,
    WorkspacePackView,
    build_missing_datasource_slots,
)
from orcia_core.packs._internal._sql_workspace_pack_slot_eval import (
    evaluate_active_packs_for_run,
    row_matches_pack_target,
)
from orcia_core.packs._internal._sql_workspace_pack_views import (
    load_active_workspace_packs_for_run_conn,
)


def _slot(key: str, *, scheme: str = "git", required: bool = True, fr: str = "") -> PackSlotSpec:
    return PackSlotSpec(
        slot_key=key,
        scheme=scheme,
        required=required,
        description_fr=fr,
    )


def test_build_missing_datasource_slots_and_serializers() -> None:
    """Verify deterministic metadata mapping, undeclared fallback, and API serialization."""
    declared = [
        _slot("repo-fr", scheme="git", fr="Dépôt Git"),
        PackSlotSpec.model_construct(
            slot_key="crm-en", scheme="", connector_kind="crm", required=True, description_en="CRM"
        ),
        _slot("bare-slot", scheme="db", required=False),
    ]
    items = build_missing_datasource_slots(
        declared, ["repo-fr", "crm-en", "bare-slot", "undeclared-x"]
    )
    assert all(isinstance(i, MissingDatasourceSlot) for i in items)
    assert [(i.slot_id, i.connector_scheme, i.required, i.label) for i in items] == [
        ("repo-fr", "git", True, "Dépôt Git"),
        ("crm-en", "crm", True, "CRM"),
        ("bare-slot", "db", False, "bare-slot"),
        ("undeclared-x", "", True, "undeclared-x"),
    ]

    dict_serialized = serialize_missing_datasource_slots(
        [{"slot_id": "s1", "connector_scheme": "git", "required": True, "label": "Repo"}]
    )
    assert dict_serialized[0].slot_id == "s1"

    view = WorkspacePackView(
        bundle_id="b-1",
        pack_id="orcia-pack-a",
        slug="alpha",
        name="Alpha",
        version="1.0.0",
        bundle_kind="IMPORTED",
        scope_type="WORKSPACE",
        scope_id="ws-1",
        status="PUBLISHED",
        archive_sha256="a" * 64,
        is_active=True,
        priority_order=1,
        declared_slots=[declared[0]],
        missing_slots=["repo-fr"],
        missing_datasource_slots=[items[0]],
        readiness_ok=False,
    )
    resp = serialize_workspace_pack(view)
    assert resp.readiness_ok is False
    assert resp.missing_slots == ["repo-fr"]
    assert len(resp.missing_datasource_slots) == 1
    assert resp.missing_datasource_slots[0].label == "Dépôt Git"


@pytest.mark.asyncio
async def test_preflight_merges_multi_pack_entries_and_keeps_plain_chat_unblocked() -> None:
    """Preflight deduplicates pinned packs across refs and avoids blocking plain chat."""
    calls: list[str | None] = []
    entry_a = PinnedPackManifestEntry(
        pack_bundle_id="b-a",
        pack_slug="alpha",
        version="1.0.0",
        archive_sha256="a" * 64,
        priority_order=1,
    )
    entry_b = PinnedPackManifestEntry(
        pack_bundle_id="b-b",
        pack_slug="beta",
        version="1.0.0",
        archive_sha256="b" * 64,
        priority_order=2,
    )

    class _PacksSvc:
        def has_engine(self) -> bool:
            return True

        async def enforce_run_start_readiness(
            self, *, workspace_id: str | None, workflow_pack_id: str | None = None, **_kw: Any
        ) -> list[PinnedPackManifestEntry]:
            assert workspace_id == "ws-1"
            calls.append(workflow_pack_id)
            if workflow_pack_id == "alpha":
                return [entry_a]
            if workflow_pack_id == "beta":
                return [entry_a, entry_b]
            return []

    req = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/assistant/turns",
            "headers": [],
            "app": SimpleNamespace(
                state=SimpleNamespace(
                    workspace_packs_service=_PacksSvc(),
                    agents_and_skills_service=SimpleNamespace(agents=(), skills=()),
                )
            ),
        }
    )

    merged = await enforce_pack_slot_readiness_preflight(
        req, workspace_id="ws-1", prompt_text="Ask @alpha/writer and @beta/reviewer"
    )
    assert calls == ["alpha", "beta"]
    assert [e.pack_slug for e in merged] == ["alpha", "beta"]

    calls.clear()
    plain = await enforce_pack_slot_readiness_preflight(
        req, workspace_id="ws-1", prompt_text="Summarize today notes"
    )
    assert calls == [None]
    assert plain == []


def test_evaluate_active_packs_excludes_non_targeted_unbound_and_fails_targeted() -> None:
    """Unbound active packs are excluded unless targeted by slug, pack_id, or bundle_id."""

    def _row(bid: str, pid: str, slug: str, skey: str, sch: str, prio: int) -> dict[str, Any]:
        return {
            "pack_bundle_id": bid,
            "pack_id": pid,
            "slug": slug,
            "version": "1.0.0",
            "archive_sha256": "a" * 64,
            "priority_order": prio,
            "declared_slots_jsonb": [{"slot_key": skey, "scheme": sch, "required": True}],
        }

    rows = [
        _row(
            "0195f000-0000-7000-8000-000000000011",
            "orcia-pack-unbound",
            "unbound-pack",
            "crm",
            "crm",
            1,
        ),
        _row(
            "0195f000-0000-7000-8000-000000000012",
            "orcia-pack-ready",
            "ready-pack",
            "repo",
            "git",
            2,
        ),
    ]
    bindings = {
        "ready-pack": {
            "repo": EffectiveSlotBindingView(
                workspace_id="ws-1",
                pack_slug="ready-pack",
                slot_key="repo",
                target_kind=PackSlotTargetKind.WORKSPACE_DATASOURCE,
                target_id="ds-1",
                bound_datasource_id="ds-1",
                connector_scheme="git",
                is_effective_bound=True,
                target_uri="git://org/repo",
            )
        }
    }

    pinned_none = evaluate_active_packs_for_run(rows, bindings, workflow_pack_id=None)
    assert [p.pack_slug for p in pinned_none] == ["ready-pack"]

    pinned_ready = evaluate_active_packs_for_run(rows, bindings, workflow_pack_id="ready-pack")
    assert [p.pack_slug for p in pinned_ready] == ["ready-pack"]

    for target_ref in (
        "unbound-pack",
        "orcia-pack-unbound",
        "0195f000-0000-7000-8000-000000000011",
    ):
        assert row_matches_pack_target(rows[0], target_ref.lower()) is True
        with pytest.raises(PackSlotUnboundError) as exc_info:
            evaluate_active_packs_for_run(rows, bindings, workflow_pack_id=target_ref)
        assert exc_info.value.pack_slug == "unbound-pack"
        assert exc_info.value.missing_slots == ("crm",)


@pytest.mark.asyncio
async def test_inactive_targeted_pack_still_fails_and_service_forwards_allow_unbound(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Targeting an inactive pack keeps 422 contract; service forwards `allow_unbound`."""

    class _Res:
        def __init__(self, row: Any = None, rows: list[Any] | None = None) -> None:
            self._row, self._rows = row, rows or []
            self.first = lambda: self._row
            self.all = lambda: self._rows
            self.mappings = lambda: self

        def __iter__(self) -> Any:
            return iter(self._rows)

    class _FakeConn:
        def __init__(
            self, slots: list[dict[str, Any]] | None, rows: list[Any] | None = None
        ) -> None:
            self.slots, self.rows, self.step = slots, rows or [], 0

        async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
            self.step += 1
            if self.step == 1 and self.slots is not None:
                return _Res(
                    row={
                        "id": "b-i",
                        "pack_id": "p-i",
                        "slug": "inact",
                        "declared_slots_jsonb": self.slots,
                    }
                )
            if self.step == 1 or (self.step == 2 and self.slots is not None):
                return _Res(row=("ws-uuid-1",))
            return _Res(rows=self.rows if self.step == 2 else [])

    for slots, exc_cls in (
        ([{"slot_key": "crm", "scheme": "crm", "required": True}], PackSlotUnboundError),
        ([], PackActivationInvalidError),
    ):
        with pytest.raises(exc_cls):
            await load_active_workspace_packs_for_run_conn(
                _FakeConn(slots),
                workspace_id="ws-uuid-1",
                workflow_pack_id="inact",  # type: ignore[arg-type]
            )

    row_u = {
        "pack_bundle_id": "b-1",
        "pack_id": "p-1",
        "slug": "u",
        "version": "1.0.0",
        "archive_sha256": "a" * 64,
        "priority_order": 1,
        "declared_slots_jsonb": [{"slot_key": "crm", "scheme": "crm", "required": True}],
    }
    plain_conn: Any = _FakeConn(None, rows=[row_u])
    assert (
        await load_active_workspace_packs_for_run_conn(plain_conn, workspace_id="ws-uuid-1") == []
    )

    spy = AsyncMock(return_value={"is_active": True})
    monkeypatch.setattr("orcia_core.packs.workspace_packs_service.activate_workspace_pack_sql", spy)
    svc = WorkspacePacksService(engine=object())  # type: ignore[arg-type]
    await svc.activate_pack(
        workspace_id="ws-1", pack_slug="alpha", actor_id="u-1", allow_unbound=False
    )
    assert spy.await_args is not None
    assert spy.await_args.kwargs["allow_unbound"] is False
