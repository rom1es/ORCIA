"""Focused unit tests for workspace prefetch, concept emb LRU, RAG conn & broker invalidation."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

_WS_ID = "0192c4e0-0000-7000-8000-000000000201"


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

    conn = MagicMock()
    ctx = MagicMock()
    ctx.__aenter__ = AsyncMock(return_value=conn)
    ctx.__aexit__ = AsyncMock(return_value=False)
    engine = MagicMock()
    engine.connect.return_value = ctx

    rec = SimpleNamespace(
        id="emb-uuid-1", protocol_mode="openai_compatible", endpoint_uri="http://x", model_name="m"
    )
    monkeypatch.setattr(mod, "check_rag_operational_on_conn", AsyncMock())
    monkeypatch.setattr(
        mod, "get_active_global_embedding_model_pg18", AsyncMock(return_value=(rec, None))
    )
    monkeypatch.setattr(mod, "is_cassette_llm_enabled", lambda: True)
    monkeypatch.setattr(mod, "get_or_create_async_http_client", lambda _r: MagicMock())

    req = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(
                reindex_manager=None,
                db_engine=engine,
                embedding_port=None,
                auth_service=SimpleNamespace(vault_cipher=MagicMock()),
            )
        ),
        state=SimpleNamespace(),
    )
    port = await mod.get_embedding_port(req)  # type: ignore[arg-type]
    assert isinstance(port, DeterministicCassetteEmbedding)
    assert req.state.active_embedding_model_id == "emb-uuid-1"
    assert engine.connect.call_count == 1

    # explicit_port fast path still runs check_rag_operational_on_conn
    sentinel = object()
    req.app.state.embedding_port = sentinel
    assert await mod.get_embedding_port(req) is sentinel  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_workspace_prefetch_and_broker_delete_invalidation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.routers import _assistant_workspace_context as ws_mod
    from orcia_api.routers import permission_broker as broker_router
    from orcia_core.permissions import PermissionBrokerPolicy, PermissionBrokerService
    from orcia_core.permissions._internal.sql_permission_broker import SqlPermissionBrokerRepository

    folder = SimpleNamespace(folder_id="f1", pinned_notes_markdown="Use IFRS 9", owner_id="u1")
    thread = SimpleNamespace(thread_id="t1", folder_id="f1")
    overview = SimpleNamespace(folders=[folder], threads=[thread])
    folders_svc = SimpleNamespace(get_workspace_overview_async=AsyncMock(return_value=overview))
    msg_repo = SimpleNamespace(
        list_messages_for_thread=AsyncMock(
            return_value=[SimpleNamespace(role="user", content="Hi")]
        )
    )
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
    assert folders_svc.get_workspace_overview_async.await_count == 1
    assert await ws_mod.resolve_folder_notes(req, payload, user=user) == "Use IFRS 9"  # type: ignore[arg-type]
    assert await ws_mod.resolve_turn_history(req, payload, user=user) == [
        {"role": "user", "content": "Hi"}
    ]  # type: ignore[arg-type]

    # SqlPermissionBrokerRepository.compute_policies_fingerprint & router DELETE invalidation
    fp_row = MagicMock()
    fp_row.one.return_value = (42, 3)
    fp_conn = MagicMock()
    fp_conn.execute = AsyncMock(return_value=fp_row)
    fp_ctx = MagicMock()
    fp_ctx.__aenter__ = AsyncMock(return_value=fp_conn)
    fp_ctx.__aexit__ = AsyncMock(return_value=False)
    fp_eng = MagicMock()
    fp_eng.connect.return_value = fp_ctx
    repo = SqlPermissionBrokerRepository(fp_eng)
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
    monkeypatch.setattr(
        broker_router,
        "prepare_entity_delete_guards",
        AsyncMock(
            return_value=(SimpleNamespace(id="u1", email="a@b.c"), MagicMock(), "t-1", AsyncMock())
        ),
    )
    monkeypatch.setattr(broker_router, "get_configured_db_engine", lambda _r: fp_eng)
    monkeypatch.setattr(
        broker_router, "build_policy_target_authorizer", lambda *_a, **_kw: AsyncMock()
    )
    monkeypatch.setattr(
        broker_router,
        "delete_entity_guarded_tx",
        AsyncMock(
            return_value=SimpleNamespace(
                entity_type="POLICY",
                deleted_id="pol-del",
                deleted_uuid=pol.id,
                unlinked_draft_packs=(),
            )
        ),
    )
    res_del = await broker_router.delete_permission_policy_endpoint(req_del, policy_id="pol-del")  # type: ignore[arg-type]
    assert res_del.deleted_id == "pol-del"
    assert "pol-del" not in broker_svc._policies
    assert broker_svc._policies_pg_fingerprint is None
    broker_svc.set_engine(None)
    assert broker_svc._policies_pg_fingerprint is None
