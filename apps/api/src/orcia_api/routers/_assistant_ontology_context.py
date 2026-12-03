"""PG18 Ontology Scope Resolution & Query-Aware Ranking for Assistant Turns (`Story 26.5`)."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncConnection

from orcia_api.dependencies._assistant_guards import resolve_assistant_workspace_uuid
from orcia_api.dependencies._core_providers import (
    get_configured_db_engine,
    get_ontology_and_rag_services,
)
from orcia_api.routers._assistant_ontology_cache import (
    OntologyTurnLruCache,
    get_or_create_ontology_turn_cache,
    resolve_embedding_cache_key,
)
from orcia_api.routers._assistant_ontology_cache import (
    resolve_concept_embeddings_cached as _resolve_concept_embeddings_cached,
)
from orcia_api.routers._ontology_promotions_helpers import (
    load_ontology_topology,
    resolve_dynamic_ontology_scopes,
)
from orcia_api.routers.ontology_rag_helpers import build_sql_rag_repo_from_request
from orcia_core.observability.logging import get_logger
from orcia_core.ontology import (
    OntologyGovernanceService,
    compute_ontology_pack_fingerprint_conn,
    ensure_ontology_tables_ready,
    load_ontology_governance_service_conn,
)
from orcia_core.ontology.context_ranker import (
    RankedOntologyConcept,
    build_websearch_or_query,
    format_ranked_ontology_summary,
    rank_ontology_with_optional_embedding_async,
)
from orcia_core.packs import ensure_wpa_table_ready, load_workspace_active_pack_priorities_conn
from orcia_core.ports.embedding import EmbeddingPort
from orcia_core.rag.errors import NoActiveEmbeddingModelError, RagReindexInProgressError

logger = get_logger("orcia.assistant.context")
_ONTOLOGY_WATERMARK_TTL_SECONDS = 30.0
_RankedOntologyResult = tuple[
    tuple[RankedOntologyConcept, ...],
    tuple[Any, ...],
    tuple[dict[str, Any], ...],
    tuple[dict[str, Any], ...],
    str | None,
]


def _current_ontology_epoch() -> int:
    fn_globals = getattr(ensure_ontology_tables_ready, "__globals__", None)
    raw = fn_globals.get("_ONTOLOGY_WATERMARK_EPOCH", 1) if isinstance(fn_globals, dict) else 1
    return raw if isinstance(raw, int) else 1


async def _identity_ws(ws_uuid: str) -> str:
    return ws_uuid


async def resolve_ranked_pg18_ontology_for_turn(
    request: Request,
    *,
    workspace_id: str,
    user_prompt: str,
    hat: str,
    embedding_port: EmbeddingPort | None = None,
    resolved_ws_uuid: str | None = None,
    conn: AsyncConnection | None = None,
    use_watermark_cache: bool = False,
) -> _RankedOntologyResult:
    """Load PG18 ontology & topology concurrently, resolve scopes, and rank concepts."""
    engine = get_configured_db_engine(request)
    ont_svc: OntologyGovernanceService | None = None
    pg_ontology_loaded = False
    ent_scope, dom_scope, ws_scope = "scope-global", "", workspace_id
    team_chain: tuple[str, ...] = ()
    active_pack_priorities: dict[str, int] = {}
    turn_cache: OntologyTurnLruCache | None = None
    eng_tok, target_ws = 0, workspace_id
    global_fp: tuple[int, ...] = ()
    wpa_fp: tuple[int, ...] = ()

    if engine is not None:
        try:
            ws_task = (
                resolve_assistant_workspace_uuid(request, workspace_id)
                if resolved_ws_uuid is None
                else _identity_ws(resolved_ws_uuid)
            )
            (
                (c_ok, r_ok, a_ok),
                wpa_ok,
                (_, org_units, workspaces),
                resolved_ws_uuid,
            ) = await asyncio.gather(
                ensure_ontology_tables_ready(engine),
                ensure_wpa_table_ready(engine),
                load_ontology_topology(request, fixture=False),
                ws_task,
            )
            ws_key = resolved_ws_uuid or workspace_id
            target_ws = ws_key if ws_key != "GLOBAL" else workspace_id
            if c_ok:
                turn_cache = get_or_create_ontology_turn_cache(request)
                eng_tok = turn_cache.engine_token(engine)
                epoch = _current_ontology_epoch()
                wm_entry = (
                    turn_cache.get_watermark(eng_tok, target_ws) if use_watermark_cache else None
                )
                wm_hit = False
                if (
                    wm_entry is not None
                    and wm_entry[0] == epoch
                    and (time.monotonic() - wm_entry[1]) < _ONTOLOGY_WATERMARK_TTL_SECONDS
                ):
                    cached_global_fp, cached_wpa_fp = wm_entry[2], wm_entry[3]
                    cached_svc = turn_cache.get_global(eng_tok, cached_global_fp)
                    cached_prios = turn_cache.get_prios(eng_tok, target_ws, cached_wpa_fp)
                    if cached_svc is not None and (
                        not cached_svc.concepts or not wpa_ok or cached_prios is not None
                    ):
                        global_fp, wpa_fp = cached_global_fp, cached_wpa_fp
                        ont_svc = cached_svc
                        active_pack_priorities = cached_prios or {}
                        wm_hit = True
                        logger.debug(
                            "assistant_ontology_watermark_cache_hit",
                            workspace_id=target_ws,
                            epoch=epoch,
                        )

                async def _load_or_hit_cache(active_conn: AsyncConnection) -> None:
                    nonlocal ont_svc, active_pack_priorities, global_fp, wpa_fp
                    fp = await compute_ontology_pack_fingerprint_conn(
                        active_conn, r_ok=r_ok, a_ok=a_ok, wpa_ok=wpa_ok, workspace_id=target_ws
                    )
                    global_fp, wpa_fp = fp[:6], fp[6:]
                    assert turn_cache is not None
                    ont_svc = turn_cache.get_global(eng_tok, global_fp)
                    if ont_svc is None:
                        ont_svc = await load_ontology_governance_service_conn(
                            active_conn, r_ok=r_ok, a_ok=a_ok
                        )
                        turn_cache.set_global(eng_tok, global_fp, ont_svc)
                    cached_prios = turn_cache.get_prios(eng_tok, target_ws, wpa_fp)
                    if cached_prios is not None:
                        active_pack_priorities = cached_prios
                    elif ont_svc.concepts and wpa_ok:
                        (
                            active_pack_priorities,
                            _,
                        ) = await load_workspace_active_pack_priorities_conn(active_conn, target_ws)
                        turn_cache.set_prios(eng_tok, target_ws, wpa_fp, active_pack_priorities)
                    turn_cache.set_watermark(
                        eng_tok, target_ws, epoch, time.monotonic(), global_fp, wpa_fp
                    )

                if not wm_hit:
                    if conn is not None:
                        await _load_or_hit_cache(conn)
                    else:
                        async with engine.connect() as local_conn:
                            await _load_or_hit_cache(local_conn)
                pg_ontology_loaded = True
            else:
                ont_svc = OntologyGovernanceService()
            ent_scope, dom_scope, team_chain, ws_scope, _ = resolve_dynamic_ontology_scopes(
                "3_WORKSPACE", target_ws, org_units, workspaces
            )
            ws_scope = ws_scope or target_ws
        except Exception as exc:
            logger.warning("assistant_pg18_ontology_load_fallback", error_type=type(exc).__name__)
            ont_svc, turn_cache = None, None

    if not pg_ontology_loaded or ont_svc is None:
        fallback_gov, _, _ = get_ontology_and_rag_services(request)
        if ont_svc is None or fallback_gov.concepts:
            ont_svc, turn_cache = fallback_gov, None

    if not ont_svc.concepts:
        return (), (), (), (), None

    emb_key = resolve_embedding_cache_key(request, embedding_port)
    candidates = (ws_scope, workspace_id) if ws_scope != workspace_id else (ws_scope,)
    for scope_candidate in candidates:
        resolved_snap = None
        cached_concept_embs = None
        if turn_cache is not None:
            snap_key = (scope_candidate, ent_scope, dom_scope, team_chain)
            resolved_snap = turn_cache.get_snapshot(eng_tok, target_ws, global_fp, wpa_fp, snap_key)
            if resolved_snap is None:
                resolved_snap = ont_svc.resolve_snapshot(
                    enterprise_scope_id=ent_scope,
                    domain_scope_id=dom_scope,
                    team_chain_scope_ids=team_chain,
                    workspace_scope_id=scope_candidate,
                    active_pack_priorities=active_pack_priorities or None,
                )
                turn_cache.set_snapshot(
                    eng_tok, target_ws, global_fp, wpa_fp, snap_key, resolved_snap
                )
            if embedding_port is not None and emb_key is not None:
                cached_concept_embs = await _resolve_concept_embeddings_cached(
                    turn_cache, emb_key, embedding_port, resolved_snap
                )
        ranked = await rank_ontology_with_optional_embedding_async(
            ont_svc,
            workspace_id=scope_candidate,
            query_text=user_prompt,
            active_hat=hat,
            embedding_port=embedding_port,
            enterprise_scope_id=ent_scope,
            domain_scope_id=dom_scope,
            team_chain_scope_ids=team_chain,
            active_pack_priorities=active_pack_priorities or None,
            resolved_snapshot=resolved_snap,
            cached_concept_embeddings=cached_concept_embs,
        )
        if ranked.selected_concepts:
            break
    concepts_dicts, axioms_dicts, summary = format_ranked_ontology_summary(ranked)
    return ranked.selected_concepts, ranked.applicable_axioms, concepts_dicts, axioms_dicts, summary


async def fetch_ontology_and_rag_for_turn(
    request: Request,
    *,
    workspace_id: str,
    ws_uuid: str,
    user_prompt: str,
    hat: str,
    embedding_port: EmbeddingPort | None,
    shared_conn: AsyncConnection | None,
    use_watermark_cache: bool = False,
) -> tuple[tuple[Any, ...], tuple[Any, ...], float]:
    """Run PG18 ontology ranking and hybrid RAG search over a shared connection."""
    t1 = time.perf_counter()
    try:
        res: tuple[Any, ...] = await resolve_ranked_pg18_ontology_for_turn(
            request,
            workspace_id=workspace_id,
            user_prompt=user_prompt,
            hat=hat,
            embedding_port=embedding_port,
            resolved_ws_uuid=ws_uuid,
            conn=shared_conn,
            use_watermark_cache=use_watermark_cache,
        )
    except Exception as exc:
        logger.warning(
            "assistant_ontology_l1_l4_resolution_fallback", error_type=type(exc).__name__
        )
        res = ((), (), (), (), None)
    ont_elapsed = round((time.perf_counter() - t1) * 1000.0, 3)

    t2 = time.perf_counter()
    ranked_concepts = res[0]
    rag_hits_local: tuple[Any, ...] = ()
    sql_rag_repo = build_sql_rag_repo_from_request(request)
    expanded_terms = [rc.concept.canonical_term for rc in ranked_concepts]
    expanded_query = f"{user_prompt} {' '.join(expanded_terms)}".strip()
    rag_websearch_query = build_websearch_or_query(user_prompt, expanded_terms)
    active_model_id = getattr(getattr(request, "state", None), "active_embedding_model_id", None)
    if sql_rag_repo is not None and rag_websearch_query:
        query_emb: tuple[float, ...] | None = None
        if embedding_port is not None:
            try:
                query_emb = tuple(await embedding_port.embed_query(expanded_query))
            except (NoActiveEmbeddingModelError, RagReindexInProgressError):
                query_emb = None
        try:
            rag_hits_local = await sql_rag_repo.search_hybrid_rrf(
                workspace_id=ws_uuid,
                query_text=rag_websearch_query,
                query_embedding=query_emb,
                embedding_model_id=str(active_model_id) if active_model_id else None,
                limit=5,
                conn=shared_conn,
            )
        except Exception as exc:
            logger.warning("assistant_pg18_rag_search_fallback", error_type=type(exc).__name__)
    rag_elapsed = round((time.perf_counter() - t2) * 1000.0, 3)
    return (*res, ont_elapsed), rag_hits_local, rag_elapsed
