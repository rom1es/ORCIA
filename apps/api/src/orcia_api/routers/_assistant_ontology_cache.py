"""Bounded LRU Caches for PG18 Ontology, Workspace Packs & Concept Embeddings (`Story 26.5`)."""

from __future__ import annotations

import hashlib
import weakref
from collections import OrderedDict
from typing import Any

from fastapi import Request

from orcia_core.ontology.impact_and_promotion import OntologyGovernanceService
from orcia_core.ontology.models import ResolvedOntologySnapshot
from orcia_core.ports.embedding import EmbeddingPort


def _lru_get[K, V](bucket: OrderedDict[K, V], key: K) -> V | None:
    val = bucket.get(key)
    if val is not None:
        bucket.move_to_end(key)
    return val


def _lru_set[K, V](bucket: OrderedDict[K, V], key: K, value: V, maxsize: int) -> None:
    bucket[key] = value
    bucket.move_to_end(key)
    while len(bucket) > maxsize:
        bucket.popitem(last=False)


def resolve_embedding_cache_key(
    request: Request, embedding_port: EmbeddingPort | None
) -> str | None:
    """Return deterministic cache key scoped to model mapping + provider + dim, or None."""
    if embedding_port is None:
        return None
    base_key = getattr(embedding_port, "cache_key", None)
    if not isinstance(base_key, str) or not base_key.strip():
        return None
    active_id = getattr(getattr(request, "state", None), "active_embedding_model_id", None)
    return f"{base_key}|active={active_id}" if active_id else base_key


def hash_concept_embedding_text(text: str) -> str:
    """Return stable SHA-256 prefix for concept text change detection."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


class OntologyTurnLruCache:
    """Bounded per-app LRU caches scoped by engine instance, tenant, fingerprint, & model."""

    def __init__(
        self,
        *,
        max_global: int = 4,
        max_workspaces: int = 256,
        max_snapshots: int = 256,
        max_concept_embs: int = 4096,
    ) -> None:
        self._max_global = max_global
        self._max_workspaces = max_workspaces
        self._max_snapshots = max_snapshots
        self._max_concept_embs = max_concept_embs
        self._engine_tokens: weakref.WeakKeyDictionary[Any, int] = weakref.WeakKeyDictionary()
        self._next_engine_token = 1
        self.global_ont: OrderedDict[tuple[int, tuple[int, ...]], OntologyGovernanceService] = (
            OrderedDict()
        )
        self.prios: OrderedDict[tuple[int, str, tuple[int, ...]], dict[str, int]] = OrderedDict()
        self.snapshots: OrderedDict[
            tuple[int, str, tuple[int, ...], tuple[int, ...], tuple[Any, ...]],
            ResolvedOntologySnapshot,
        ] = OrderedDict()
        self.concept_embs: OrderedDict[tuple[str, str, str], list[float]] = OrderedDict()
        self.watermarks: dict[
            tuple[int, str], tuple[int, float, tuple[int, ...], tuple[int, ...]]
        ] = {}

    def engine_token(self, engine: Any) -> int:
        """Return monotonic token tied to weakref identity so GC address reuse never collides."""
        try:
            tok = self._engine_tokens.get(engine)
            if tok is None:
                tok = self._next_engine_token
                self._next_engine_token += 1
                self._engine_tokens[engine] = tok
            return tok
        except TypeError:
            return id(engine)

    def get_global(
        self, eng_tok: int, global_fp: tuple[int, ...]
    ) -> OntologyGovernanceService | None:
        return _lru_get(self.global_ont, (eng_tok, global_fp))

    def set_global(
        self, eng_tok: int, global_fp: tuple[int, ...], svc: OntologyGovernanceService
    ) -> None:
        _lru_set(self.global_ont, (eng_tok, global_fp), svc, self._max_global)

    def get_prios(
        self, eng_tok: int, target_ws: str, wpa_fp: tuple[int, ...]
    ) -> dict[str, int] | None:
        return _lru_get(self.prios, (eng_tok, target_ws, wpa_fp))

    def set_prios(
        self, eng_tok: int, target_ws: str, wpa_fp: tuple[int, ...], prios: dict[str, int]
    ) -> None:
        _lru_set(self.prios, (eng_tok, target_ws, wpa_fp), prios, self._max_workspaces)

    def get_snapshot(
        self,
        eng_tok: int,
        target_ws: str,
        global_fp: tuple[int, ...],
        wpa_fp: tuple[int, ...],
        snap_key: tuple[Any, ...],
    ) -> ResolvedOntologySnapshot | None:
        return _lru_get(self.snapshots, (eng_tok, target_ws, global_fp, wpa_fp, snap_key))

    def set_snapshot(
        self,
        eng_tok: int,
        target_ws: str,
        global_fp: tuple[int, ...],
        wpa_fp: tuple[int, ...],
        snap_key: tuple[Any, ...],
        snapshot: ResolvedOntologySnapshot,
    ) -> None:
        _lru_set(
            self.snapshots,
            (eng_tok, target_ws, global_fp, wpa_fp, snap_key),
            snapshot,
            self._max_snapshots,
        )

    def get_concept_emb(self, emb_key: str, concept_key: str, text_hash: str) -> list[float] | None:
        return _lru_get(self.concept_embs, (emb_key, concept_key, text_hash))

    def set_concept_emb(
        self, emb_key: str, concept_key: str, text_hash: str, vector: list[float]
    ) -> None:
        _lru_set(
            self.concept_embs, (emb_key, concept_key, text_hash), vector, self._max_concept_embs
        )

    def get_watermark(
        self, eng_tok: int, target_ws: str
    ) -> tuple[int, float, tuple[int, ...], tuple[int, ...]] | None:
        return self.watermarks.get((eng_tok, target_ws))

    def set_watermark(
        self,
        eng_tok: int,
        target_ws: str,
        epoch: int,
        recorded_at: float,
        global_fp: tuple[int, ...],
        wpa_fp: tuple[int, ...],
    ) -> None:
        self.watermarks[(eng_tok, target_ws)] = (epoch, recorded_at, global_fp, wpa_fp)


def get_or_create_ontology_turn_cache(request: Request) -> OntologyTurnLruCache:
    """Return bounded `OntologyTurnLruCache` attached to `request.app.state`."""
    cache = getattr(request.app.state, "_ontology_turn_cache", None)
    if not isinstance(cache, OntologyTurnLruCache):
        cache = OntologyTurnLruCache()
        request.app.state._ontology_turn_cache = cache
    return cache


async def resolve_concept_embeddings_cached(
    cache: OntologyTurnLruCache,
    emb_key: str,
    embedding_port: EmbeddingPort,
    resolved_snap: Any,
) -> dict[str, list[float]] | None:
    """Return cached or freshly embedded vectors for active snapshot concepts."""
    active_concepts = [
        c for c in resolved_snap.concepts_by_term.values() if c.snapshot_branch_status == "ACTIVE"
    ]
    if not active_concepts:
        return None
    out: dict[str, list[float]] = {}
    misses: list[tuple[Any, str, str]] = []
    for concept in active_concepts:
        text = f"{concept.canonical_term} {' '.join(concept.synonyms)} {concept.definition_text}"
        text_hash = hash_concept_embedding_text(text)
        vec = cache.get_concept_emb(emb_key, concept.concept_key, text_hash)
        if vec is not None:
            out[concept.concept_key] = vec
        else:
            misses.append((concept, text, text_hash))
    if misses:
        vecs = await embedding_port.embed([item[1] for item in misses])
        if len(vecs) != len(misses):
            return None
        for (concept, _text, text_hash), vec in zip(misses, vecs, strict=True):
            vec_list = list(vec)
            cache.set_concept_emb(emb_key, concept.concept_key, text_hash, vec_list)
            out[concept.concept_key] = vec_list
    return out
