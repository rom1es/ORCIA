"""Decoupled Dramatiq broker configuration and message dispatch for `apps/api` (`REQ-01`).

Preserves the `AD-19` sibling-app boundary: `apps/api` never imports `orcia_worker`
and dispatches messages strictly by queue and actor name.
"""

from __future__ import annotations

import os
from contextlib import suppress
from typing import TYPE_CHECKING, Any

import dramatiq
from dramatiq.brokers.redis import RedisBroker
from dramatiq.brokers.stub import StubBroker

from orcia_core.config import resolve_redis_url

if TYPE_CHECKING:
    from fastapi import FastAPI

CODEGRAPH_INDEXER_ACTOR_NAME = "codegraph_indexer"
CODEGRAPH_INDEXER_QUEUE_NAME = "indexing"
DEFAULT_INDEXING_QUEUES: tuple[str, ...] = ("default", "indexing")


def _should_use_stub_broker(use_stub: bool | None) -> bool:
    if use_stub is not None:
        return use_stub
    override = os.environ.get("ORCIA_API_STUB_BROKER", "").strip()
    if override == "0":
        return False
    if override == "1":
        return True
    if os.environ.get("ORCIA_FORCE_REAL_RUNTIME", "").strip() == "1":
        return False
    return os.environ.get("ORCIA_ENV", "").strip().lower() == "test"


def configure_api_dramatiq_broker(
    app: FastAPI | None = None,
    *,
    redis_url: str | None = None,
    use_stub: bool | None = None,
) -> dramatiq.Broker:
    """Configure and attach the active Dramatiq broker (`RedisBroker` or `StubBroker`)."""
    if _should_use_stub_broker(use_stub):
        broker: dramatiq.Broker = StubBroker()
    else:
        resolved_url = redis_url or resolve_redis_url()
        broker = RedisBroker(url=resolved_url)  # type: ignore[no-untyped-call]

    for queue_name in DEFAULT_INDEXING_QUEUES:
        broker.declare_queue(queue_name)

    dramatiq.set_broker(broker)
    if app is not None:
        app.state.dramatiq_broker = broker
    return broker


def enqueue_codegraph_indexer_message(
    *,
    workspace_id: str,
    datasource_id: str,
    trace_id: str,
    storage_root: str | None = None,
    broker: dramatiq.Broker | None = None,
) -> Any:
    """Enqueue a `codegraph_indexer` message on queue `'indexing'` without importing worker code."""
    target = broker if broker is not None else dramatiq.get_broker()
    declared = getattr(target, "queues", None)
    if declared is None or CODEGRAPH_INDEXER_QUEUE_NAME not in declared:
        target.declare_queue(CODEGRAPH_INDEXER_QUEUE_NAME)

    kwargs: dict[str, Any] = {"storage_root": storage_root} if storage_root is not None else {}
    message: dramatiq.Message[Any] = dramatiq.Message(
        queue_name=CODEGRAPH_INDEXER_QUEUE_NAME,
        actor_name=CODEGRAPH_INDEXER_ACTOR_NAME,
        args=(workspace_id, datasource_id, trace_id),
        kwargs=kwargs,
        options={},
    )
    return target.enqueue(message)


def close_api_dramatiq_broker(app: FastAPI) -> None:
    """Close and detach `app.state.dramatiq_broker` on FastAPI shutdown."""
    broker = getattr(app.state, "dramatiq_broker", None)
    if broker is not None:
        with suppress(Exception):
            broker.close()
        app.state.dramatiq_broker = None


__all__ = [
    "CODEGRAPH_INDEXER_ACTOR_NAME",
    "CODEGRAPH_INDEXER_QUEUE_NAME",
    "DEFAULT_INDEXING_QUEUES",
    "close_api_dramatiq_broker",
    "configure_api_dramatiq_broker",
    "enqueue_codegraph_indexer_message",
]
