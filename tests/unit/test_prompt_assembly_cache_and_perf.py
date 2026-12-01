"""Unit tests for prompt assembly caching, LRU bounds, WeakSet engines & R6 timing."""

from __future__ import annotations

import asyncio
import math
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

_WS_PAY_ID = "0192c4e0-0000-7000-8000-000000000201"


def test_cassette_vector_1024_caching_and_nonfinite_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import orcia_core.testing.cassette_llm as cassette_mod

    cassette_mod._cassette_vector_1024_cached.cache_clear()
    v1 = cassette_mod._cassette_vector_1024("settlement threshold rule")
    v2 = cassette_mod._cassette_vector_1024("settlement threshold rule")
    assert len(v1) == 1024
    assert v1 == v2
    assert v1 is not v2
    assert cassette_mod._cassette_vector_1024_cached.cache_info().hits >= 1

    cassette_mod._cassette_vector_1024_cached.cache_clear()
    monkeypatch.setattr(
        cassette_mod.struct,
        "unpack",
        lambda _fmt, _buf: (math.nan, 3.0, 4.0) + (0.0,) * 1021,
    )
    v_nan = cassette_mod._cassette_vector_1024("nan-fallback")
    assert v_nan[0] == 0.0
    assert v_nan[1] == pytest.approx(0.6, abs=1e-6)
    assert v_nan[2] == pytest.approx(0.8, abs=1e-6)


def test_cosine_similarity_and_halfvec_formatting() -> None:
    from orcia_core.ontology.context_ranker import _cosine_similarity
    from orcia_core.rag._internal.sql_hybrid_search_helpers import format_halfvec_literal

    assert _cosine_similarity([], []) == 0.0
    assert _cosine_similarity([1.0, 0.0], [1.0]) == 0.0
    assert _cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0
    assert _cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0
    assert _cosine_similarity([3.0, 4.0], [3.0, 4.0]) == pytest.approx(1.0)
    assert format_halfvec_literal((0.5, -0.25), dim=4) == "[0.500000,-0.250000,0.000000,0.000000]"


def test_ontology_turn_lru_bounds_and_embedding_model_cache_keys() -> None:
    import httpx

    from orcia_api.routers._assistant_ontology_cache import (
        OntologyTurnLruCache,
        resolve_embedding_cache_key,
    )
    from orcia_core.ontology import OntologyGovernanceService
    from orcia_core.rag.adapters.embedding_httpx import (
        HttpxGeminiNativeEmbeddingAdapter,
        HttpxOpenAiCompatibleEmbeddingAdapter,
    )
    from orcia_core.testing.cassette_llm import DeterministicCassetteEmbedding

    lru = OntologyTurnLruCache(max_global=2, max_workspaces=2, max_snapshots=2, max_concept_embs=2)
    eng = SimpleNamespace()
    tok = lru.engine_token(eng)
    assert lru.engine_token(eng) == tok
    assert lru.engine_token(object()) > 0

    for i in range(3):
        lru.set_global(tok, (i,), OntologyGovernanceService())
        lru.set_prios(tok, f"ws-{i}", (i,), {"p": i})
        lru.set_snapshot(tok, f"ws-{i}", (i,), (i,), ("s",), SimpleNamespace())  # type: ignore[arg-type]
        lru.set_concept_emb("k", f"c-{i}", f"h-{i}", [float(i)])
    assert len(lru.global_ont) == 2 and (tok, (0,)) not in lru.global_ont
    assert len(lru.prios) == 2 and (tok, "ws-0", (0,)) not in lru.prios
    assert len(lru.snapshots) == 2
    assert len(lru.concept_embs) == 2 and ("k", "c-0", "h-0") not in lru.concept_embs

    req_a = SimpleNamespace(state=SimpleNamespace(active_embedding_model_id="mod-1"))
    req_b = SimpleNamespace(state=SimpleNamespace(active_embedding_model_id="mod-2"))
    emb_c1 = DeterministicCassetteEmbedding(mapping_id="mod-1")
    emb_c2 = DeterministicCassetteEmbedding(mapping_id="mod-2")
    assert emb_c1.cache_key != emb_c2.cache_key
    assert resolve_embedding_cache_key(req_a, emb_c1) != resolve_embedding_cache_key(req_b, emb_c2)  # type: ignore[arg-type]
    assert resolve_embedding_cache_key(req_a, SimpleNamespace(embed=None)) is None  # type: ignore[arg-type]

    client = httpx.AsyncClient()
    oa = HttpxOpenAiCompatibleEmbeddingAdapter(
        http_client=client, endpoint_uri="http://localhost:11434", model_name="m1", mapping_id="id1"
    )
    gem = HttpxGeminiNativeEmbeddingAdapter(
        http_client=client, endpoint_uri="https://gem.test", model_name="m2", mapping_id="id2"
    )
    assert oa.cache_key.startswith("openai_compatible:id1:")
    assert gem.cache_key.startswith("gemini_native:id2:")


@pytest.mark.asyncio
async def test_load_workspace_active_pack_priorities_single_query_and_cache() -> None:
    from orcia_core.packs._internal import sql_pack_ontology_resolution as mod

    mod._READY_WPA_ENGINES.clear()

    def _make_engine(reg_value: str | None, rows: list[tuple[Any, ...]]) -> Any:
        conn = MagicMock()

        async def _exec(stmt: Any, params: dict[str, Any] | None = None) -> MagicMock:
            _ = params
            res = MagicMock()
            if "to_regclass" in str(stmt):
                res.scalar.return_value = reg_value
            else:
                res.fetchall.return_value = rows
            return res

        conn.execute = AsyncMock(side_effect=_exec)
        ctx = MagicMock()
        ctx.__aenter__ = AsyncMock(return_value=conn)
        ctx.__aexit__ = AsyncMock(return_value=False)
        eng = MagicMock()
        eng.connect.return_value = ctx
        return eng, conn

    missing_eng, missing_conn = _make_engine(None, [])
    assert await mod.load_workspace_active_pack_priorities_pg(missing_eng, _WS_PAY_ID) == ({}, ())
    assert missing_conn.execute.await_count == 1

    ready_eng, ready_conn = _make_engine(
        "workspace_pack_activations",
        [("01950000-0000-7000-8000-000000000001", "sdlc", 1)],
    )
    prios1, slugs1 = await mod.load_workspace_active_pack_priorities_pg(ready_eng, _WS_PAY_ID)
    prios2, slugs2 = await mod.load_workspace_active_pack_priorities_pg(ready_eng, _WS_PAY_ID)
    assert prios1 == {"sdlc": 1} and slugs1 == ("sdlc",)
    assert prios2 == {"sdlc": 1} and slugs2 == ("sdlc",)
    assert ready_conn.execute.await_count == 3


class _SeqRowsResult:
    def __init__(self, rows: tuple[Any, ...] = (), one_val: Any = None) -> None:
        self._rows = rows
        self._one = one_val

    def one(self) -> Any:
        return self._one

    def __iter__(self) -> Any:
        return iter(self._rows)


class _ConnStub:
    def __init__(self, results: list[_SeqRowsResult] | None = None) -> None:
        self._results = list(results or [])
        self.execute_calls = 0

    async def execute(self, *_args: Any, **_kwargs: Any) -> _SeqRowsResult:
        self.execute_calls += 1
        return self._results.pop(0) if self._results else _SeqRowsResult()


class _ConnCtxStub:
    def __init__(self, conn: _ConnStub) -> None:
        self._conn = conn

    async def __aenter__(self) -> _ConnStub:
        return self._conn

    async def __aexit__(self, *_args: Any) -> bool:
        return False


class _DbPoolStub:
    def __init__(self, conn: _ConnStub | None = None) -> None:
        self._conn = conn or _ConnStub()
        self.connect_calls = 0

    def connect(self) -> _ConnCtxStub:
        self.connect_calls += 1
        return _ConnCtxStub(self._conn)


def _install_ontology_ctx_stubs(
    monkeypatch: pytest.MonkeyPatch,
    ctx_mod: Any,
    shared_pool: _DbPoolStub,
    prio_calls: list[str],
    load_gov_calls: list[int],
    resolve_calls: list[int],
) -> None:
    from orcia_core.ontology import OntologyGovernanceService
    from orcia_core.ontology.models import OntologyConceptEntity

    concept = OntologyConceptEntity(
        id="c1",
        concept_key="c-1",
        canonical_term="Settlement",
        level="1_ENTERPRISE",
        scope_id="scope-global",
        definition_text="Rule",
        snapshot_branch_status="ACTIVE",
    )
    dummy_svc = OntologyGovernanceService(concepts=(concept,))

    def _resolve_snapshot(**_kwargs: Any) -> Any:
        resolve_calls[0] += 1
        return SimpleNamespace(concepts_by_term={})

    dummy_svc.resolve_snapshot = _resolve_snapshot  # type: ignore[method-assign]
    fps = iter(
        [
            (1, 1, 0, 0, 0, 0, 1, 1),
            (1, 1, 0, 0, 0, 0, 1, 1),
            (1, 1, 0, 0, 0, 0, 2, 1),
            (2, 1, 0, 0, 0, 0, 2, 1),
        ]
    )

    async def _ready_tables(*_a: Any, **_kw: Any) -> tuple[bool, bool, bool]:
        return (True, True, True)

    async def _ready_wpa(*_a: Any, **_kw: Any) -> bool:
        return True

    async def _topology(*_a: Any, **_kw: Any) -> tuple[None, tuple[Any, ...], tuple[Any, ...]]:
        return (None, (), ())

    async def _next_fp(*_a: Any, **_kw: Any) -> tuple[int, ...]:
        return next(fps)

    async def _load_gov(*_a: Any, **_kw: Any) -> OntologyGovernanceService:
        load_gov_calls[0] += 1
        return dummy_svc

    async def _prios(_conn: Any, ws: str) -> tuple[dict[str, int], tuple[str, ...]]:
        prio_calls.append(ws)
        return {"sdlc": 1}, ("sdlc",)

    async def _rank(*_a: Any, **_kw: Any) -> Any:
        return SimpleNamespace(selected_concepts=(), applicable_axioms=())

    monkeypatch.setattr(ctx_mod, "get_configured_db_engine", lambda _req: shared_pool)
    monkeypatch.setattr(ctx_mod, "ensure_ontology_tables_ready", _ready_tables)
    monkeypatch.setattr(ctx_mod, "ensure_wpa_table_ready", _ready_wpa)
    monkeypatch.setattr(ctx_mod, "load_ontology_topology", _topology)
    monkeypatch.setattr(ctx_mod, "compute_ontology_pack_fingerprint_conn", _next_fp)
    monkeypatch.setattr(ctx_mod, "load_ontology_governance_service_conn", _load_gov)
    monkeypatch.setattr(ctx_mod, "load_workspace_active_pack_priorities_conn", _prios)
    monkeypatch.setattr(ctx_mod, "rank_ontology_with_optional_embedding_async", _rank)
    monkeypatch.setattr(ctx_mod, "format_ranked_ontology_summary", lambda _r: ((), (), None))


@pytest.mark.asyncio
async def test_load_ontology_governance_service_pg_single_conn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_core.ontology._internal import sql_ontology_context as ont_mod
    from orcia_core.ontology.models import OntologyConceptEntity

    ont_mod._READY_ONTOLOGY_ENGINES.clear()
    conn = _ConnStub(
        [
            _SeqRowsResult(one_val=("ontology_concepts", "ontology_relations", "ontology_axioms")),
            _SeqRowsResult(),
        ]
    )
    eng = _DbPoolStub(conn)
    svc = await ont_mod.load_ontology_governance_service_pg(eng)  # type: ignore[arg-type]
    assert svc.concepts == ()
    assert conn.execute_calls == 2

    ont_mod._READY_ONTOLOGY_ENGINES.clear()
    conn_missing = _ConnStub([_SeqRowsResult(one_val=(None, None, None))])
    eng_missing = _DbPoolStub(conn_missing)
    assert (
        await ont_mod.load_ontology_governance_service_pg(eng_missing)  # type: ignore[arg-type]
    ).concepts == ()

    conn_pop = _ConnStub(
        [_SeqRowsResult(rows=(("c1",),)), _SeqRowsResult(), _SeqRowsResult()]
    )
    concept = OntologyConceptEntity(
        id="c1",
        concept_key="c-1",
        canonical_term="Settlement",
        level="1_ENTERPRISE",
        scope_id="scope-global",
        definition_text="Rule",
        snapshot_branch_status="ACTIVE",
    )
    monkeypatch.setattr(ont_mod, "row_to_concept", lambda _r: concept)
    svc_pop = await ont_mod.load_ontology_governance_service_conn(
        conn_pop,  # type: ignore[arg-type]
        r_ok=True,
        a_ok=True,
    )
    assert len(svc_pop.concepts) == 1
    assert conn_pop.execute_calls == 3


@pytest.mark.asyncio
async def test_resolve_ranked_pg18_ontology_shared_context_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.routers import _assistant_ontology_context as ctx_mod

    shared_pool = _DbPoolStub()
    prio_calls: list[str] = []
    load_gov_calls = [0]
    resolve_calls = [0]
    _install_ontology_ctx_stubs(
        monkeypatch, ctx_mod, shared_pool, prio_calls, load_gov_calls, resolve_calls
    )

    req = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()))
    for _ in range(4):
        res = await ctx_mod.resolve_ranked_pg18_ontology_for_turn(
            req,  # type: ignore[arg-type]
            workspace_id="ws-slug",
            user_prompt="check",
            hat="ARCHITECT",
            resolved_ws_uuid=_WS_PAY_ID,
        )
        assert res == ((), (), (), (), None)
    assert load_gov_calls[0] == 2
    assert prio_calls == [_WS_PAY_ID, _WS_PAY_ID]
    assert resolve_calls[0] == 6
    assert shared_pool.connect_calls == 4


@pytest.mark.asyncio
async def test_assemble_context_runs_concurrent_prefetch_inside_latency_measurement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.routers import _assistant_context_assembly as asm_mod

    monkeypatch.setattr(asm_mod, "get_configured_db_engine", lambda _req: None)
    monkeypatch.setattr(
        asm_mod,
        "fetch_ontology_and_rag_for_turn",
        AsyncMock(return_value=(((), (), (), (), None, 0.1), (), 0.1)),
    )
    monkeypatch.setattr(
        asm_mod, "prepare_server_source_uri_authorizer", AsyncMock(return_value=None)
    )

    async def _slow_prefetch() -> tuple[str, ...]:
        await asyncio.sleep(0.015)
        return ("prefetched",)

    req = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()), state=SimpleNamespace())
    ctx = await asm_mod.assemble_real_workspace_context_for_turn_async(
        req,  # type: ignore[arg-type]
        workspace_id=_WS_PAY_ID,
        user_id="u-1",
        hat="ARCHITECT",
        pre_resolved_ws_uuid=_WS_PAY_ID,
        concurrent_prefetch=_slow_prefetch,
    )
    assert ctx.prefetch_result == ("prefetched",)
    assert ctx.assembly_latency_ms >= 14.0
