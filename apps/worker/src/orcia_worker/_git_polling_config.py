"""Env resolvers, Dramatiq broker helpers, and summary model for `POLLING_24H` sweep."""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Any

import dramatiq
from dramatiq.brokers.redis import RedisBroker
from dramatiq.brokers.stub import StubBroker

from orcia_core.config import resolve_redis_url

CODEGRAPH_INDEXER_ACTOR_NAME = "codegraph_indexer"
CODEGRAPH_INDEXER_QUEUE_NAME = "indexing"


def _env_float(name: str, default: float, low: float, high: float | None = None) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        parsed = float(raw)
    except ValueError:
        return default
    if not math.isfinite(parsed):
        return default
    val = max(low, parsed)
    return min(high, val) if high is not None else val


def resolve_polling_24h_cadence_seconds() -> float:
    """Resolve `ORCIA_POLLING_24H_CADENCE_SECONDS` (default 86400s, clamped 1s..365d)."""
    return _env_float("ORCIA_POLLING_24H_CADENCE_SECONDS", 86400.0, 1.0, 31_536_000.0)


def resolve_polling_24h_sweep_tick_seconds() -> float:
    """Resolve `ORCIA_POLLING_24H_SWEEP_TICK_SECONDS` (default 60s, clamped 1s..365d)."""
    return _env_float("ORCIA_POLLING_24H_SWEEP_TICK_SECONDS", 60.0, 1.0, 31_536_000.0)


def resolve_polling_24h_batch_limit() -> int:
    """Resolve `ORCIA_POLLING_24H_BATCH_LIMIT` (default 50, clamped 1..500)."""
    return int(_env_float("ORCIA_POLLING_24H_BATCH_LIMIT", 50.0, 1.0, 500.0))


def resolve_polling_24h_probe_timeout_seconds() -> float:
    """Resolve `ORCIA_POLLING_24H_PROBE_TIMEOUT_SECONDS` (default 10s, clamped 1..60s)."""
    return _env_float("ORCIA_POLLING_24H_PROBE_TIMEOUT_SECONDS", 10.0, 1.0, 60.0)


def build_trigger_dispatcher_dramatiq_broker(
    *, redis_url: str | None = None, use_stub: bool | None = None
) -> dramatiq.Broker:
    """Build an owned Dramatiq broker (`StubBroker` in tests, `RedisBroker` in runtime)."""
    if use_stub is None:
        ov = os.environ.get("ORCIA_WORKER_STUB_BROKER", "").strip()
        if ov in ("0", "1"):
            use_stub = ov == "1"
        elif os.environ.get("ORCIA_FORCE_REAL_RUNTIME", "").strip() == "1":
            use_stub = False
        else:
            use_stub = os.environ.get("ORCIA_ENV", "").strip().lower() == "test"
    url = redis_url or resolve_redis_url()
    broker: dramatiq.Broker = StubBroker() if use_stub else RedisBroker(url=url)  # type: ignore[no-untyped-call]
    broker.declare_queue(CODEGRAPH_INDEXER_QUEUE_NAME)
    return broker


def enqueue_codegraph_indexer_on_broker(
    *, workspace_id: str, datasource_id: str, trace_id: str, broker: dramatiq.Broker | None = None
) -> Any:
    """Enqueue `codegraph_indexer` onto `'indexing'` without importing `codegraph_indexer`."""
    target = broker if broker is not None else dramatiq.get_broker()
    declared = getattr(target, "queues", None)
    if declared is None or CODEGRAPH_INDEXER_QUEUE_NAME not in declared:
        target.declare_queue(CODEGRAPH_INDEXER_QUEUE_NAME)
    msg: dramatiq.Message[Any] = dramatiq.Message(
        queue_name=CODEGRAPH_INDEXER_QUEUE_NAME,
        actor_name=CODEGRAPH_INDEXER_ACTOR_NAME,
        args=(workspace_id, datasource_id, trace_id),
        kwargs={},
        options={},
    )
    return target.enqueue(msg)


@dataclass(frozen=True, slots=True)
class Polling24hSweepSummary:
    """Bounded summary of one `POLLING_24H` Git change sweep."""

    scanned: int = 0
    probed: int = 0
    unchanged: int = 0
    enqueued: int = 0
    skipped_locked: int = 0
    skipped_ineligible: int = 0
    auth_paused: int = 0
    errors: int = 0


__all__ = [
    "CODEGRAPH_INDEXER_ACTOR_NAME",
    "CODEGRAPH_INDEXER_QUEUE_NAME",
    "Polling24hSweepSummary",
    "build_trigger_dispatcher_dramatiq_broker",
    "enqueue_codegraph_indexer_on_broker",
    "resolve_polling_24h_batch_limit",
    "resolve_polling_24h_cadence_seconds",
    "resolve_polling_24h_probe_timeout_seconds",
    "resolve_polling_24h_sweep_tick_seconds",
]
