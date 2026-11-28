"""PG18 relational loaders for ontology relations, axioms & governance snapshot (`Story 26.5`)."""

from __future__ import annotations

import contextlib
import weakref
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from orcia_core.ontology._internal.sql_ontology_mappers import (
    clear_topology_readiness_caches,
    row_to_axiom,
    row_to_concept,
    row_to_relation,
)
from orcia_core.ontology._internal.sql_ontology_queries import (
    SQL_LIST_ACTIVE_CONCEPTS,
    SQL_LIST_AXIOMS,
    SQL_LIST_RELATIONS,
)
from orcia_core.ontology.impact_and_promotion import OntologyGovernanceService
from orcia_core.ontology.models import OntologyAxiomEntity, OntologyRelationEntity

_READY_ONTOLOGY_ENGINES: weakref.WeakSet[Any] = weakref.WeakSet()
_FINGERPRINT_STMTS: dict[tuple[bool, bool, bool], sa.TextClause] = {}


def clear_ontology_readiness_caches() -> None:
    """Clear ontology and topology table-readiness WeakSets for E2E cache eviction."""
    _READY_ONTOLOGY_ENGINES.clear()
    clear_topology_readiness_caches()


async def ensure_ontology_tables_ready(engine: AsyncEngine) -> tuple[bool, bool, bool]:
    """Return `(concepts_ready, relations_ready, axioms_ready)` cached per engine."""
    with contextlib.suppress(TypeError):
        if engine in _READY_ONTOLOGY_ENGINES:
            return True, True, True
    async with engine.connect() as conn:
        row = (
            await conn.execute(
                sa.text(
                    "SELECT to_regclass('public.ontology_concepts'), "
                    "to_regclass('public.ontology_relations'), "
                    "to_regclass('public.ontology_axioms')"
                )
            )
        ).one()
    c_ok, r_ok, a_ok = row[0] is not None, row[1] is not None, row[2] is not None
    if c_ok and r_ok and a_ok:
        with contextlib.suppress(TypeError):
            _READY_ONTOLOGY_ENGINES.add(engine)
    return c_ok, r_ok, a_ok


_ensure_ontology_tables_ready = ensure_ontology_tables_ready


async def _query_rows(engine: AsyncEngine, stmt: Any) -> list[Any]:
    async with engine.connect() as conn:
        return list(await conn.execute(stmt))


async def list_relations_pg(engine: AsyncEngine) -> list[OntologyRelationEntity]:
    """Return all ontology relations persisted in PostgreSQL 18."""
    _, r_ok, _ = await _ensure_ontology_tables_ready(engine)
    if not r_ok:
        return []
    rows = await _query_rows(engine, SQL_LIST_RELATIONS)
    return [row_to_relation(r) for r in rows]


async def list_axioms_pg(engine: AsyncEngine) -> list[OntologyAxiomEntity]:
    """Return all ontology axioms persisted in PostgreSQL 18."""
    _, _, a_ok = await _ensure_ontology_tables_ready(engine)
    if not a_ok:
        return []
    rows = await _query_rows(engine, SQL_LIST_AXIOMS)
    return [row_to_axiom(r) for r in rows]


async def load_ontology_governance_service_conn(
    conn: AsyncConnection,
    *,
    r_ok: bool = True,
    a_ok: bool = True,
) -> OntologyGovernanceService:
    """Hydrate `OntologyGovernanceService` using an already-open PG18 `AsyncConnection`."""
    c_rows = list(await conn.execute(SQL_LIST_ACTIVE_CONCEPTS))
    if not c_rows:
        return OntologyGovernanceService()
    r_rows = list(await conn.execute(SQL_LIST_RELATIONS)) if r_ok else []
    a_rows = list(await conn.execute(SQL_LIST_AXIOMS)) if a_ok else []
    concepts = tuple(row_to_concept(r) for r in c_rows)
    relations = tuple(row_to_relation(r) for r in r_rows)
    axioms = tuple(row_to_axiom(r) for r in a_rows)
    return OntologyGovernanceService(concepts=concepts, relations=relations, axioms=axioms)


async def load_ontology_governance_service_pg(engine: AsyncEngine) -> OntologyGovernanceService:
    """Hydrate `OntologyGovernanceService` from PG18 tables on a single pooled connection."""
    c_ok, r_ok, a_ok = await ensure_ontology_tables_ready(engine)
    if not c_ok:
        return OntologyGovernanceService()
    async with engine.connect() as conn:
        return await load_ontology_governance_service_conn(conn, r_ok=r_ok, a_ok=a_ok)


async def compute_ontology_pack_fingerprint_conn(
    conn: AsyncConnection,
    *,
    r_ok: bool,
    a_ok: bool,
    wpa_ok: bool,
    workspace_id: str,
) -> tuple[int, int, int, int, int, int, int, int]:
    """Compute a single-roundtrip PG18 content fingerprint across ontology + workspace packs."""
    key = (r_ok, a_ok, wpa_ok)
    stmt = _FINGERPRINT_STMTS.get(key)
    if stmt is None:
        rel_sub = (
            "(SELECT COALESCE(bit_xor(hashtextextended("
            "r.id::text || '|' || COALESCE(r.relation_key, '') || '|' || "
            "COALESCE(r.source_concept_id::text, '') || '|' || "
            "COALESCE(r.target_concept_id::text, '') || '|' || "
            "COALESCE(r.relation_type, '') || '|' || COALESCE(r.cardinality, '') || '|' || "
            "COALESCE(r.pack_bundle_id::text, ''), 0)), 0)::bigint AS r_hash, "
            "COUNT(*)::bigint AS r_cnt FROM ontology_relations r) r"
            if r_ok
            else "(SELECT 0::bigint AS r_hash, 0::bigint AS r_cnt) r"
        )
        ax_sub = (
            "(SELECT COALESCE(bit_xor(hashtextextended("
            "a.id::text || '|' || COALESCE(a.axiom_key, '') || '|' || "
            "COALESCE(a.concept_id::text, '') || '|' || COALESCE(a.level, '') || '|' || "
            "COALESCE(a.scope_id, '') || '|' || COALESCE(a.rule_expression, '') || '|' || "
            "COALESCE(a.immutable::text, '') || '|' || "
            "COALESCE(a.pack_bundle_id::text, ''), 0)), 0)::bigint AS a_hash, "
            "COUNT(*)::bigint AS a_cnt FROM ontology_axioms a) a"
            if a_ok
            else "(SELECT 0::bigint AS a_hash, 0::bigint AS a_cnt) a"
        )
        wpa_sub = (
            "(SELECT COALESCE(bit_xor(hashtextextended("
            "wpa.id::text || '|' || COALESCE(wpa.pack_bundle_id::text, '') || '|' || "
            "COALESCE(dpb.slug, '') || '|' || COALESCE(dpb.bundle_kind, '') || '|' || "
            "COALESCE(wpa.priority_order::text, ''), 0)), 0)::bigint AS w_hash, "
            "COUNT(*)::bigint AS w_cnt "
            "FROM workspace_pack_activations wpa "
            "JOIN declarative_pack_bundles dpb ON dpb.id = wpa.pack_bundle_id "
            "LEFT JOIN workspaces w ON w.id = wpa.workspace_id "
            "WHERE wpa.is_active = TRUE "
            "  AND (wpa.workspace_id::text = :ws OR LOWER(w.slug) = LOWER(:ws))) w"
            if wpa_ok
            else "(SELECT 0::bigint AS w_hash, 0::bigint AS w_cnt) w"
        )
        stmt = sa.text(
            "SELECT c.c_hash, c.c_cnt, r.r_hash, r.r_cnt, a.a_hash, a.a_cnt, w.w_hash, w.w_cnt "
            "FROM ("
            "SELECT COALESCE(bit_xor(hashtextextended("
            "c.id::text || '|' || COALESCE(c.concept_key, '') || '|' || "
            "COALESCE(c.canonical_term, '') || '|' || COALESCE(c.level, '') || '|' || "
            "COALESCE(c.scope_id, '') || '|' || COALESCE(c.parent_concept_id::text, '') || '|' || "
            "COALESCE(c.definition_text, '') || '|' || "
            "COALESCE(c.synonyms_jsonb::text, '') || '|' || "
            "COALESCE(c.banned_terms_jsonb::text, '') || '|' || "
            "COALESCE(c.profile_translations_jsonb::text, '') || '|' || "
            "COALESCE(c.expected_schema_jsonb::text, '') || '|' || "
            "COALESCE(c.introduced_in_snapshot_id, '') || '|' || "
            "COALESCE(c.snapshot_branch_status, '') || '|' || "
            "COALESCE(c.pack_bundle_id::text, '') || '|' || "
            "COALESCE(dpb.slug, '') || '|' || COALESCE(dpb.bundle_kind, ''), 0)), 0)::bigint "
            "AS c_hash, COUNT(*)::bigint AS c_cnt "
            "FROM ontology_concepts c "
            "LEFT JOIN declarative_pack_bundles dpb ON dpb.id = c.pack_bundle_id "
            "WHERE c.snapshot_branch_status = 'ACTIVE'"
            f") c, {rel_sub}, {ax_sub}, {wpa_sub}"
        )
        _FINGERPRINT_STMTS[key] = stmt
    row = (await conn.execute(stmt, {"ws": workspace_id.strip()})).one()
    return tuple(int(v) for v in row[:8])  # type: ignore[return-value]


__all__ = [
    "clear_ontology_readiness_caches",
    "compute_ontology_pack_fingerprint_conn",
    "ensure_ontology_tables_ready",
    "list_axioms_pg",
    "list_relations_pg",
    "load_ontology_governance_service_conn",
    "load_ontology_governance_service_pg",
]
