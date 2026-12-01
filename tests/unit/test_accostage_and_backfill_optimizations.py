"""Unit tests for Permission Broker fingerprint sync, RAG queries, E2E eviction & backfill."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

_WS_PAY_ID = "0192c4e0-0000-7000-8000-000000000201"


@pytest.mark.asyncio
async def test_permission_broker_fingerprint_sync_and_deleted_policy_pruning() -> None:
    from orcia_core.permissions import PermissionBrokerPolicy, PermissionBrokerService

    p1 = PermissionBrokerPolicy(
        id="01950000-0000-7000-8000-000000000011",
        policy_key="pol-1",
        uri_pattern="jira://sec/*",
        connector_scheme="jira",
        required_role="TEAM_LEAD",
        approver_team="sec",
        request_url_template="https://jira/1",
        sla_hours=24,
        procedure_markdown="Check role",
    )
    p2 = PermissionBrokerPolicy(
        id="01950000-0000-7000-8000-000000000012",
        policy_key="pol-2",
        uri_pattern="git://sec/*",
        connector_scheme="git",
        required_role="PLATFORM_ADMIN",
        approver_team="sec",
        request_url_template="https://git/2",
        sla_hours=24,
        procedure_markdown="Check admin",
    )
    svc = PermissionBrokerService(policies=(p1, p2), engine=None)
    fake_repo = SimpleNamespace(
        _policies_seeded=False,
        pg_tables_ready=AsyncMock(return_value=True),
        ensure_policies_seeded=AsyncMock(side_effect=[[p1, p2], [p1]]),
        compute_policies_fingerprint=AsyncMock(side_effect=[(10, 2), (10, 2), (20, 1), (20, 1)]),
    )
    svc._sql_repo = fake_repo  # type: ignore[assignment]

    first = await svc.list_policies_async()
    assert [p.policy_key for p in first] == ["pol-1", "pol-2"]
    fake_repo._policies_seeded = True

    second = await svc.list_policies_async()
    assert [p.policy_key for p in second] == ["pol-1", "pol-2"]
    assert fake_repo.ensure_policies_seeded.await_count == 1

    third = await svc.list_policies_async()
    assert [p.policy_key for p in third] == ["pol-1"]
    assert "pol-2" not in svc._policies
    assert fake_repo.ensure_policies_seeded.await_count == 2


class _BrokerStub:
    def __init__(self) -> None:
        self.calls = 0

    async def list_policies_async(self) -> list[Any]:
        self.calls += 1
        return []


class _EmptyMappingsResult:
    def all(self) -> list[Any]:
        return []


class _MappingsResultStub:
    def mappings(self) -> _EmptyMappingsResult:
        return _EmptyMappingsResult()


class _RagConnStub:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _MappingsResultStub:
        return _MappingsResultStub()


class _RagCtxStub:
    def __init__(self, conn: _RagConnStub) -> None:
        self._conn = conn

    async def __aenter__(self) -> _RagConnStub:
        return self._conn

    async def __aexit__(self, *_args: Any) -> bool:
        return False


class _RagPoolStub:
    def __init__(self) -> None:
        self.conn = _RagConnStub()
        self.connect_calls = 0

    def connect(self) -> _RagCtxStub:
        self.connect_calls += 1
        return _RagCtxStub(self.conn)


class _SessionFactoryStub:
    def __init__(self, bind: _RagPoolStub) -> None:
        self.kw = {"bind": bind}
        self.call_count = 0

    def __call__(self, *_args: Any, **_kwargs: Any) -> None:
        self.call_count += 1


@pytest.mark.asyncio
async def test_authorizer_hydrates_broker_via_fingerprint_and_rag_uses_engine_connect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.dependencies import _assistant_guards as guards_mod
    from orcia_core.rag._internal import sql_repository as rag_mod

    broker = _BrokerStub()
    req = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(permission_broker_service=broker))
    )

    async def _noop_sync(*_a: Any, **_kw: Any) -> None:
        return None

    monkeypatch.setattr(
        guards_mod, "get_auth_service", lambda _r: SimpleNamespace(evaluator=object())
    )
    monkeypatch.setattr(guards_mod, "sync_evaluator_topology_from_pg", _noop_sync)
    monkeypatch.setattr(rag_mod, "AsyncEngine", _RagPoolStub)
    user = SimpleNamespace(
        id="u-1", platform_role="ARCHITECT", roles=("ARCHITECT",), transverse_groups=()
    )

    await guards_mod.prepare_server_source_uri_authorizer(req, user, workspace_id=_WS_PAY_ID)  # type: ignore[arg-type]
    await guards_mod.prepare_server_source_uri_authorizer(req, user, workspace_id=_WS_PAY_ID)  # type: ignore[arg-type]
    assert broker.calls == 2

    rag_pool = _RagPoolStub()
    factory = _SessionFactoryStub(rag_pool)
    repo = rag_mod.SqlHybridRagRepository(factory)  # type: ignore[arg-type]
    assert (
        await repo.search_hybrid_rrf(
            workspace_id=_WS_PAY_ID, query_text="sepa", query_embedding=None
        )
        == ()
    )
    assert (
        await repo.search_hybrid_rrf(
            workspace_id=_WS_PAY_ID, query_text="sepa", query_embedding=(0.1, 0.2)
        )
        == ()
    )
    assert rag_pool.connect_calls == 2
    assert factory.call_count == 0

    assert (
        await repo.search_hybrid_rrf(
            workspace_id=_WS_PAY_ID,
            query_text="sepa",
            query_embedding=None,
            conn=rag_pool.conn,  # type: ignore[arg-type]
        )
        == ()
    )
    assert (
        await repo.search_hybrid_rrf(
            workspace_id=_WS_PAY_ID,
            query_text="sepa",
            query_embedding=(0.1, 0.2),
            conn=rag_pool.conn,  # type: ignore[arg-type]
        )
        == ()
    )
    assert rag_pool.connect_calls == 2


@pytest.mark.asyncio
async def test_cached_concept_embeddings_and_fingerprint_stmt_cache() -> None:
    from orcia_core.ontology import OntologyGovernanceService
    from orcia_core.ontology._internal import sql_ontology_context as ont_mod
    from orcia_core.ontology.context_ranker import rank_ontology_with_optional_embedding_async
    from orcia_core.ontology.models import OntologyConceptEntity

    ont_mod._FINGERPRINT_STMTS.clear()
    fp_conn = MagicMock()
    fp_row = MagicMock()
    fp_row.one.return_value = (1, 2, 3, 4, 5, 6, 7, 8)
    fp_conn.execute = AsyncMock(return_value=fp_row)
    assert await ont_mod.compute_ontology_pack_fingerprint_conn(
        fp_conn, r_ok=True, a_ok=True, wpa_ok=True, workspace_id=_WS_PAY_ID
    ) == (1, 2, 3, 4, 5, 6, 7, 8)
    assert (True, True, True) in ont_mod._FINGERPRINT_STMTS
    assert await ont_mod.compute_ontology_pack_fingerprint_conn(
        fp_conn, r_ok=False, a_ok=False, wpa_ok=False, workspace_id=_WS_PAY_ID
    ) == (1, 2, 3, 4, 5, 6, 7, 8)
    assert "COALESCE" in ont_mod._FINGERPRINT_STMTS[(True, True, True)].text

    concept = OntologyConceptEntity(
        id="c1",
        concept_key="c-settlement",
        canonical_term="Settlement",
        level="1_ENTERPRISE",
        scope_id="scope-global",
        definition_text="Rule",
        snapshot_branch_status="ACTIVE",
    )
    gov = OntologyGovernanceService(concepts=(concept,))
    embed_calls: list[list[str]] = []

    async def _embed(texts: list[str]) -> list[list[float]]:
        embed_calls.append(texts)
        return [[1.0, 0.0] for _ in texts]

    emb_port = SimpleNamespace(embed=_embed)
    snap = gov.resolve_snapshot(workspace_scope_id=_WS_PAY_ID)
    res = await rank_ontology_with_optional_embedding_async(
        gov,
        workspace_id=_WS_PAY_ID,
        query_text="settlement rule",
        active_hat="ARCHITECT",
        embedding_port=emb_port,  # type: ignore[arg-type]
        resolved_snapshot=snap,
        cached_concept_embeddings={"c-settlement": [1.0, 0.0]},
    )
    assert embed_calls == [["settlement rule"]]
    assert res.selected_concepts[0].concept.concept_key == "c-settlement"


@pytest.mark.asyncio
async def test_e2e_evict_memory_caches_clears_module_sets_and_lru(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.routers import e2e_test_hooks as e2e_mod
    from orcia_core.blackboard._internal import sql_blackboard_queries as bb_mod
    from orcia_core.ontology._internal import sql_ontology_context as ont_mod
    from orcia_core.ontology._internal import sql_ontology_mappers as map_mod
    from orcia_core.packs._internal import sql_pack_ontology_resolution as wpa_mod
    from orcia_core.testing import cassette_llm as cas_mod

    dummy_eng = MagicMock()
    ont_mod._READY_ONTOLOGY_ENGINES.add(dummy_eng)
    map_mod._TOPOLOGY_TABLES_READY_ENGINES.add(dummy_eng)
    wpa_mod._READY_WPA_ENGINES.add(dummy_eng)
    bb_mod._READY_BB_ENGINES.add(dummy_eng)
    cas_mod._cassette_vector_1024("seed")
    assert len(ont_mod._READY_ONTOLOGY_ENGINES) >= 1
    assert len(map_mod._TOPOLOGY_TABLES_READY_ENGINES) >= 1
    assert len(wpa_mod._READY_WPA_ENGINES) >= 1
    assert len(bb_mod._READY_BB_ENGINES) >= 1

    monkeypatch.setenv("ORCIA_ENV", "e2e")
    monkeypatch.setattr(e2e_mod, "initialize_app_services", lambda _app: None)
    state = SimpleNamespace(
        _ontology_turn_cache=object(),
        governed_assistant_tool_router=object(),
        assistant_thread_messages_repository=object(),
        assistant_tool_idempotency_store=object(),
    )
    req = SimpleNamespace(
        app=SimpleNamespace(state=state),
        state=SimpleNamespace(trace_id="trace-1"),
        url=SimpleNamespace(path="/api/v1/_e2e/evict-memory-caches"),
    )
    resp = await e2e_mod.evict_memory_caches(req)  # type: ignore[arg-type]
    assert resp.evicted is True
    assert "governed_assistant_tool_router" in resp.cleared_caches
    assert "assistant_thread_messages_repository" in resp.cleared_caches
    assert "assistant_tool_idempotency_store" in resp.cleared_caches
    assert len(ont_mod._READY_ONTOLOGY_ENGINES) == 0
    assert len(map_mod._TOPOLOGY_TABLES_READY_ENGINES) == 0
    assert len(wpa_mod._READY_WPA_ENGINES) == 0
    assert len(bb_mod._READY_BB_ENGINES) == 0
    assert cas_mod._cassette_vector_1024_cached.cache_info().currsize == 0


@pytest.mark.asyncio
async def test_backfill_07_returns_zero_report_when_no_demo_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib.util
    import sys
    from pathlib import Path

    script_path = (
        Path(__file__).resolve().parents[2]
        / "infra"
        / "scripts"
        / "maintenance"
        / "07_backfill_step_executions_and_blackboard_snapshots.py"
    )
    spec = importlib.util.spec_from_file_location("bf_07_unit_test", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["bf_07_unit_test"] = mod
    spec.loader.exec_module(mod)
    monkeypatch.setattr(
        mod, "build_default_orchestration_setup_service", lambda: SimpleNamespace(runs=())
    )
    rep = await mod.backfill_step_executions_and_blackboard_snapshots(
        MagicMock(), apply_changes=False
    )
    assert rep.step_executions_count == 0
    assert rep.blackboard_snapshots_count == 0
    assert rep.dry_run is True and rep.committed is False
