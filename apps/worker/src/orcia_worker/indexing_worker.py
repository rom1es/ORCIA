"""Unified Dramatiq entrypoint for `worker-indexing` (`REQ-02`, `AD-19`).

Imports `orcia_worker.broker` first so Redis/Stub broker configuration is active
before registering `docling_indexer`, `codegraph_indexer`, and `rag_reindexer`.
"""

from __future__ import annotations

import dramatiq

import orcia_worker.broker  # noqa: F401
from orcia_worker.codegraph_indexer import codegraph_indexer_actor
from orcia_worker.docling_indexer import docling_indexer_actor
from orcia_worker.rag_reindexer import rag_reindex_actor

INDEXING_WORKER_QUEUES: tuple[str, ...] = ("default", "indexing")
INDEXING_WORKER_ACTORS: tuple[str, ...] = (
    "docling_indexer",
    "codegraph_indexer",
    "rag_reindexer",
)

_ACTORS = (
    docling_indexer_actor,
    codegraph_indexer_actor,
    rag_reindex_actor,
)


def register_indexing_actors(broker: dramatiq.Broker | None = None) -> tuple[str, ...]:
    """Declare indexing queues and register all indexing actors on `broker`."""
    target = broker if broker is not None else dramatiq.get_broker()
    for queue_name in INDEXING_WORKER_QUEUES:
        target.declare_queue(queue_name)
    for actor in _ACTORS:
        target.declare_actor(actor)
    return tuple(actor.actor_name for actor in _ACTORS)


register_indexing_actors()

__all__ = [
    "INDEXING_WORKER_ACTORS",
    "INDEXING_WORKER_QUEUES",
    "codegraph_indexer_actor",
    "docling_indexer_actor",
    "rag_reindex_actor",
    "register_indexing_actors",
]
