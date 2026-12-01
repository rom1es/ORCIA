"""Focused unit tests for workspace prefetch, concept emb LRU, RAG conn & broker invalidation."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

_WS_ID = "0192c4e0-0000-7000-8000-000000000201"


class _OneRowResult:
    def __init__(self, row: tuple[Any, ...]) -> None:
        self._row = row

    def one(self) -> tuple[Any, ...]:
        return self._row


class _ConnStub:
    def __init__(self, one_row: tuple[Any, ...] = (0, 0)) -> None:
        self._one_row = one_row

    async def execute(self, *_args: Any, **_kwargs: Any) -> _OneRowResult:
        return _OneRowResult(self._one_row)


class _ConnCtxStub:
    def __init__(self, conn: _ConnStub) -> None:
        self._conn = conn

    async def __aenter__(self) -> _ConnStub:
        return self._conn

    async def __aexit__(self, *_args: Any) -> bool:
        return False


class _DbPoolStub:
    def __init__(self, one_row: tuple[Any, ...] = (0, 0)) -> None:
        self._conn = _ConnStub(one_row)
        self.connect_calls = 0

    def connect(self) -> _ConnCtxStub:
        self.connect_calls += 1
        return _ConnCtxStub(self._conn)


@pytest.mark.asyncio
async def test_resolve_concept_embeddings_cached_hits_and_misses() -> None:
    from orcia_api.routers._assistant_ontology_cache import OntologyTurnLruCache
    from orcia_api.routers._assistant_ontology_context import _resolve_concept_embeddings_cached
    from orcia_core.ontology import OntologyGovernanceService
    from orcia_core.ontology.models import OntologyConceptEntity
    from orcia_core.testing.cassette_llm import DeterministicCassetteEmbedding

    concept = OntologyConceptEntity(
        id="c1",
        concept_key="c-settlement",
        canonical_term="Settlement",
        level="1_ENTERPRISE",
        scope_id="scope-global",
        definition_text="Payment finality rule",
        snapshot_branch_status="ACTIVE",
    )
    snap = OntologyGovernanceService(concepts=(concept,)).resolve_snapshot(
        workspace_scope_id=_WS_ID
    )
    cache = OntologyTurnLruCache()
    port = DeterministicCassetteEmbedding(mapping_id="emb-1")

    first = await _resolve_concept_embeddings_cached(cache, port.cache_key, port, snap)
    assert first is not None and "c-settlement" in first
    second = await _resolve_concept_embeddings_cached(cache, port.cache_key, port, snap)
    assert second == first


@pytest.mark.asyncio
async def test_get_embedding_port_single_pg18_conn_checkout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.dependencies import _rag_availability_guards as mod
    from orcia_core.testing.cassette_llm import DeterministicCassetteEmbedding

    pool = _DbPoolStub()
    rec = SimpleNamespace(
        id="emb-uuid-1", protocol_mode="openai_compatible", endpoint_uri="http://x", model_name="m"
    )

    async def _noop_check(*_a: Any, **_kw: Any) -> None:
        return None

    async def _active_model(*_a: Any, **_kw: Any) -> tuple[Any, None]:
        return (rec, None)

    monkeypatch.setattr(mod, "check_rag_operational_on_conn", _noop_check)
    monkeypatch.setattr(mod, "get_active_global_embedding_model_pg18", _active_model)
    monkeypatch.setattr(mod, "is_cassette_llm_enabled", lambda: True)
    monkeypatch.setattr(mod, "get_or_create_async_http_client", lambda _r: object())

    req = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(
                reindex_manager=None,
                db_engine=pool,
                embedding_port=None,
                auth_service=SimpleNamespace(vault_cipher=object()),
            )
        ),
        state=SimpleNamespace(),
    )
    port = await mod.get_embedding_port(req)  # type: ignore[arg-type]
    assert isinstance(port, DeterministicCassetteEmbedding)
    assert req.state.active_embedding_model_id == "emb-uuid-1"
    assert pool.connect_calls == 1

    # explicit_port fast path still runs check_rag_operational_on_conn
    sentinel = object()
    req.app.state.embedding_port = sentinel
    assert await mod.get_embedding_port(req) is sentinel  # type: ignore[arg-type]


class _FoldersSvcStub:
    def __init__(self, overview: Any) -> None:
        self._overview = overview
        self.calls = 0

    async def get_workspace_overview_async(self, *_a: Any, **_kw: Any) -> Any:
        self.calls += 1
        return self._overview


class _MsgRepoStub:
    def __init__(self, msgs: list[Any]) -> None:
        self._msgs = msgs

    async def list_messages_for_thread(self, *_a: Any, **_kw: Any) -> list[Any]:
        return list(self._msgs)


@pytest.mark.asyncio
async def test_workspace_prefetch_fetches_overview_and_messages_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.routers import _assistant_workspace_context as ws_mod

    folder = SimpleNamespace(folder_id="f1", pinned_notes_markdown="Use IFRS 9", owner_id="u1")
    thread = SimpleNamespace(thread_id="t1", folder_id="f1")
    overview = SimpleNamespace(folders=[folder], threads=[thread])
    folders_svc = _FoldersSvcStub(overview)
    msg_repo = _MsgRepoStub([SimpleNamespace(role="user", content="Hi")])
    monkeypatch.setattr(ws_mod, "get_assistant_folders_and_sharing_service", lambda _r: folders_svc)
    monkeypatch.setattr(ws_mod, "get_assistant_thread_messages_repository", lambda _r: msg_repo)
    monkeypatch.setattr(ws_mod, "enforce_folder_turn_access", lambda _f, _u: None)

    req = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()))
    payload = SimpleNamespace(
        workspace_id=_WS_ID,
        thread_id="t1",
        folder_id="f1",
        conversation_history=[],
        folder_pinned_notes=None,
        requested_tier=None,
        model_copy=lambda update: SimpleNamespace(**{**payload.__dict__, **update}),
    )
    user = SimpleNamespace(id="u1")
    hist, notes, ep = await ws_mod.prefetch_turn_inputs_and_endpoint(
        req,
        payload,
        user=user,
        live_ep="ep-live",  # type: ignore[arg-type]
    )
    assert hist == [{"role": "user", "content": "Hi"}] and notes == "Use IFRS 9" and ep == "ep-live"
    assert folders_svc.calls == 1
    assert await ws_mod.resolve_folder_notes(req, payload, user=user) == "Use IFRS 9"  # type: ignore[arg-type]
    assert await ws_mod.resolve_turn_history(req, payload, user=user) == [
        {"role": "user", "content": "Hi"}
    ]  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_broker_fingerprint_and_delete_invalidation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.routers import permission_broker as broker_router
    from orcia_core.permissions import PermissionBrokerPolicy, PermissionBrokerService
    from orcia_core.permissions._internal.sql_permission_broker import SqlPermissionBrokerRepository

    fp_pool = _DbPoolStub(one_row=(42, 3))
    repo = SqlPermissionBrokerRepository(fp_pool)  # type: ignore[arg-type]
    assert await repo.compute_policies_fingerprint() == (42, 3)

    pol = PermissionBrokerPolicy(
        id="01950000-0000-7000-8000-000000000099",
        policy_key="pol-del",
        uri_pattern="git://x/*",
        connector_scheme="git",
        required_role="TEAM_LEAD",
        approver_team="sec",
        request_url_template="https://git/x",
        sla_hours=12,
        procedure_markdown="Check",
    )
    broker_svc = PermissionBrokerService(policies=(pol,), engine=None)
    broker_svc._policies_pg_fingerprint = (42, 3)
    req_del = SimpleNamespace(
        url=SimpleNamespace(path="/api/v1/permissions/broker/policies/pol-del"),
        app=SimpleNamespace(state=SimpleNamespace(permission_broker_service=broker_svc)),
        state=SimpleNamespace(trace_id="t-1"),
    )

    async def _noop_async(*_a: Any, **_kw: Any) -> None:
        return None

    async def _prep_guards(*_a: Any, **_kw: Any) -> tuple[Any, ...]:
        return (SimpleNamespace(id="u1", email="a@b.c"), object(), "t-1", _noop_async)

    async def _delete_tx(*_a: Any, **_kw: Any) -> SimpleNamespace:
        return SimpleNamespace(
            entity_type="POLICY",
            deleted_id="pol-del",
            deleted_uuid=pol.id,
            unlinked_draft_packs=(),
        )

    monkeypatch.setattr(broker_router, "prepare_entity_delete_guards", _prep_guards)
    monkeypatch.setattr(broker_router, "get_configured_db_engine", lambda _r: fp_pool)
    monkeypatch.setattr(
        broker_router, "build_policy_target_authorizer", lambda *_a, **_kw: _noop_async
    )
    monkeypatch.setattr(broker_router, "delete_entity_guarded_tx", _delete_tx)
    res_del = await broker_router.delete_permission_policy_endpoint(req_del, policy_id="pol-del")  # type: ignore[arg-type]
    assert res_del.deleted_id == "pol-del"
    assert "pol-del" not in broker_svc._policies
    assert broker_svc._policies_pg_fingerprint is None
    broker_svc.set_engine(None)
    assert broker_svc._policies_pg_fingerprint is None
