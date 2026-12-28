"""Transactional Outbox Relay (`OutboxRelayPort`) for Dramatiq and DBOS.

Unifies SQL-backed outbox relay logic with `PROCESSING` lease claiming, bounded LRU
deduplication, optional bounded in-memory queues (disabled when backed by PG18), and
single-pass payload scrubbing before subscriber dispatch.
"""

from __future__ import annotations

import asyncio
import os
from collections import OrderedDict, deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any

import dramatiq
from dbos import DBOS

from orcia_core.audit_finops import AuditLedgerOutboxSubscriber, SqlAuditLedgerService
from orcia_core.observability.logging import (
    bind_trace_context,
    ensure_logging_configured,
    get_logger,
    scrub_sensitive_dict,
)
from orcia_core.orchestration import (
    DbosSqlAlchemyUnitOfWork,
    SqlDomainEventsOutboxRepository,
    UnifiedNotificationAndClaimService,
)
from orcia_core.orchestration._internal.outbox_repository import (
    DEFAULT_BACKOFF_BASE_SECONDS,
    DEFAULT_LEASE_SECONDS,
    DEFAULT_MAX_ATTEMPTS,
)
from orcia_core.orchestration.presence_and_sse import SseBroadcastPort
from orcia_core.ports.finops_telemetry import AuditLedgerSinkPort
from orcia_kernel.events import DomainEvent
from orcia_kernel.ports import OutboxRelayPort

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncEngine

logger = get_logger("orcia.worker.outbox_relay")

SyncSubscriberHandler = Callable[[DomainEvent], None]

DEFAULT_MAX_DELIVERED_KEYS = 4096
DEFAULT_MAX_IN_MEMORY_QUEUE = 1024


def _mark_lru_key(cache: OrderedDict[Any, None], key: Any, max_size: int) -> None:
    if max_size <= 0:
        return
    cache[key] = None
    cache.move_to_end(key)
    while len(cache) > max_size:
        cache.popitem(last=False)


def _scrub_event_once(event: DomainEvent) -> DomainEvent:
    return replace(event, payload=scrub_sensitive_dict(dict(event.payload)))


@dataclass
class OutboxEventBus:
    """Idempotent in-process domain event bus with single scrubbing and bounded memory."""

    _subscribers: dict[str, list[tuple[str, SyncSubscriberHandler]]] = field(default_factory=dict)
    _delivered_keys: OrderedDict[tuple[str, str], None] = field(default_factory=OrderedDict)
    max_delivered_keys: int = DEFAULT_MAX_DELIVERED_KEYS
    max_in_memory_queue: int = DEFAULT_MAX_IN_MEMORY_QUEUE
    record_in_memory_queues: bool = True
    audit_finops_ledger: deque[DomainEvent] = field(init=False)
    ontology_extraction_queue: deque[DomainEvent] = field(init=False)
    notifications_queue: deque[DomainEvent] = field(init=False)
    workflow_published_queue: deque[DomainEvent] = field(init=False)
    sse_published_messages: deque[tuple[str, DomainEvent]] = field(init=False)
    audit_sink: AuditLedgerSinkPort | None = None
    audit_subscriber: AuditLedgerOutboxSubscriber | None = None
    notification_service: UnifiedNotificationAndClaimService | None = None
    sse_broker: SseBroadcastPort | None = None
    on_workflow_published: Callable[[DomainEvent], Awaitable[Any] | Any] | None = None

    def __post_init__(self) -> None:
        cap = max(0, self.max_in_memory_queue)
        self.audit_finops_ledger = deque(maxlen=cap)
        self.ontology_extraction_queue = deque(maxlen=cap)
        self.notifications_queue = deque(maxlen=cap)
        self.workflow_published_queue = deque(maxlen=cap)
        self.sse_published_messages = deque(maxlen=cap)
        if self.audit_sink is not None and self.audit_subscriber is None:
            self.audit_subscriber = AuditLedgerOutboxSubscriber(self.audit_sink)
        self.subscribe("*", "audit_finops", self._on_audit_finops)
        self.subscribe("ArtifactProduced", "ontology", self._on_ontology_l4)
        self.subscribe("WorkflowPublished", "triggers_outbox", self._on_triggers_outbox)
        self.subscribe("*", "notifications", self._on_notifications)
        self.subscribe("*", "sse", self._on_sse_broadcast)

    def subscribe(
        self,
        event_type: str,
        subscriber_name: str,
        handler: SyncSubscriberHandler,
    ) -> None:
        """Register an idempotent subscriber for `event_type` (or `'*'` for all events)."""
        self._subscribers.setdefault(event_type, []).append((subscriber_name, handler))

    def _publish_scrubbed(self, event: DomainEvent) -> int:
        bind_trace_context(event.trace_id, workspace_id=event.workspace_id, run_id=event.run_id)
        handlers = list(self._subscribers.get(event.event_type, [])) + list(
            self._subscribers.get("*", [])
        )
        delivered = 0
        for sub_name, handler in handlers:
            dedup_key = (sub_name, event.event_id)
            if dedup_key in self._delivered_keys:
                continue
            handler(event)
            _mark_lru_key(self._delivered_keys, dedup_key, self.max_delivered_keys)
            delivered += 1
        return delivered

    def publish_idempotent(self, event: DomainEvent) -> int:
        """Scrub `event` once and deliver to matching subscribers without duplicate keys."""
        scrubbed = _scrub_event_once(event)
        return self._publish_scrubbed(scrubbed)

    async def publish_idempotent_async(self, event: DomainEvent) -> None:
        """Scrub `event` once and dispatch to sync and async outbox subscribers."""
        scrubbed = _scrub_event_once(event)
        self._publish_scrubbed(scrubbed)
        if self.audit_subscriber is not None:
            key = ("async:audit_subscriber", scrubbed.event_id)
            if key not in self._delivered_keys:
                await self.audit_subscriber.on_domain_event(scrubbed)
                _mark_lru_key(self._delivered_keys, key, self.max_delivered_keys)
        if self.notification_service is not None:
            key = ("async:notification_service", scrubbed.event_id)
            if key not in self._delivered_keys:
                await self.notification_service.consume_outbox_event_async(scrubbed)
                _mark_lru_key(self._delivered_keys, key, self.max_delivered_keys)
        if scrubbed.event_type == "WorkflowPublished" and self.on_workflow_published is not None:
            key = ("async:workflow_published", scrubbed.event_id)
            if key not in self._delivered_keys:
                res = self.on_workflow_published(scrubbed)
                if asyncio.iscoroutine(res):
                    await res
                _mark_lru_key(self._delivered_keys, key, self.max_delivered_keys)

    def _on_audit_finops(self, event: DomainEvent) -> None:
        if self.record_in_memory_queues:
            self.audit_finops_ledger.append(event)

    def _on_ontology_l4(self, event: DomainEvent) -> None:
        if self.record_in_memory_queues:
            self.ontology_extraction_queue.append(event)

    def _on_triggers_outbox(self, event: DomainEvent) -> None:
        if self.record_in_memory_queues:
            self.workflow_published_queue.append(event)

    def _on_notifications(self, event: DomainEvent) -> None:
        if self.record_in_memory_queues:
            self.notifications_queue.append(event)

    def _on_sse_broadcast(self, event: DomainEvent) -> None:
        if self.record_in_memory_queues:
            ws_id = event.workspace_id or "global"
            topic = f"channel:workspace:{ws_id}:{event.event_type}"
            self.sse_published_messages.append((topic, event))


def create_outbox_event_bus(
    engine: AsyncEngine | None = None,
    *,
    sse_broker: SseBroadcastPort | None = None,
    record_in_memory_queues: bool | None = None,
) -> OutboxEventBus:
    """Construct an `OutboxEventBus` wired to PG18 sinks with bounded queues."""
    sink = SqlAuditLedgerService(engine=engine) if engine is not None else None
    notif_svc = (
        UnifiedNotificationAndClaimService(sse_broker=sse_broker, engine=engine)
        if engine is not None
        else None
    )
    retain_queues = (engine is None) if record_in_memory_queues is None else record_in_memory_queues
    return OutboxEventBus(
        audit_sink=sink,
        notification_service=notif_svc,
        sse_broker=sse_broker,
        record_in_memory_queues=retain_queues,
    )


class SqlOutboxRelay(OutboxRelayPort):
    """Unified SQL-backed `OutboxRelayPort` implementation for Dramatiq and DBOS."""

    def __init__(
        self,
        event_bus: OutboxEventBus | None = None,
        *,
        engine: AsyncEngine | None = None,
        lease_seconds: int = DEFAULT_LEASE_SECONDS,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        backoff_base_seconds: int = DEFAULT_BACKOFF_BASE_SECONDS,
        max_pending_buffer: int = DEFAULT_MAX_IN_MEMORY_QUEUE,
        max_published_ids: int = DEFAULT_MAX_DELIVERED_KEYS,
    ) -> None:
        self.event_bus = event_bus or create_outbox_event_bus(engine)
        self._lease_seconds = lease_seconds
        self._max_attempts = max_attempts
        self._backoff_base_seconds = backoff_base_seconds
        self._max_pending_buffer = max(0, max_pending_buffer)
        self._max_published_ids = max(0, max_published_ids)
        self._pending: OrderedDict[str, DomainEvent] = OrderedDict()
        self._published_ids: OrderedDict[str, None] = OrderedDict()

    def enqueue_in_transaction(self, event: DomainEvent) -> None:
        if event.event_id in self._published_ids or event.event_id in self._pending:
            return
        if self._max_pending_buffer <= 0:
            return
        self._pending[event.event_id] = event
        while len(self._pending) > self._max_pending_buffer:
            self._pending.popitem(last=False)

    def relay_pending_batch(self, *, batch_size: int = 100) -> int:
        count = 0
        limit = max(0, batch_size)
        while count < limit and self._pending:
            eid, evt = self._pending.popitem(last=False)
            self.event_bus.publish_idempotent(evt)
            _mark_lru_key(self._published_ids, eid, self._max_published_ids)
            count += 1
        return count

    async def relay_sql_pending_batch(
        self,
        uow: DbosSqlAlchemyUnitOfWork,
        *,
        batch_size: int = 50,
    ) -> int:
        """Claim leased rows in a short TX, dispatch outside TX, and finalize per `event_id`."""
        if self.event_bus.audit_subscriber is None and getattr(uow, "engine", None) is not None:
            sink = SqlAuditLedgerService(engine=uow.engine)
            self.event_bus.audit_sink = sink
            self.event_bus.audit_subscriber = AuditLedgerOutboxSubscriber(sink)
        repo = SqlDomainEventsOutboxRepository(uow)
        return await repo.claim_and_relay_pending_batch(
            batch_size=batch_size,
            subscriber_fn=self.event_bus.publish_idempotent_async,
            lease_seconds=self._lease_seconds,
            max_attempts=self._max_attempts,
            backoff_base_seconds=self._backoff_base_seconds,
        )


DramatiqOutboxRelay = SqlOutboxRelay
DbosOutboxRelay = SqlOutboxRelay


async def relay_sql_outbox_with_engine(engine: AsyncEngine, *, batch_size: int = 50) -> int:
    """Relay one SQL Outbox batch into PG18 sinks using an existing `AsyncEngine`."""
    uow = DbosSqlAlchemyUnitOfWork.from_engine(engine)
    relay = SqlOutboxRelay(engine=engine)
    return await relay.relay_sql_pending_batch(uow, batch_size=batch_size)


def _run_sql_outbox_relay_batch(batch_size: int) -> int:
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool

    from orcia_core.config import resolve_database_url

    async def _run() -> int:
        engine = create_async_engine(resolve_database_url(), poolclass=NullPool)
        try:
            return await relay_sql_outbox_with_engine(engine, batch_size=batch_size)
        finally:
            await engine.dispose()

    return asyncio.run(_run())


@dramatiq.actor(actor_name="sql_outbox_relay", max_retries=3)
def sql_outbox_relay_actor(batch_size: int = 50) -> int:
    """Dramatiq actor relaying leased `domain_events_outbox` rows into PG18 sinks."""
    ensure_logging_configured(service=os.environ.get("ORCIA_WORKER_ROLE", "worker"))
    return _run_sql_outbox_relay_batch(batch_size)


@dramatiq.actor(actor_name="outbox_relay", max_retries=3)
def outbox_relay_actor(batch_size: int = 100) -> int:
    """Idempotent Dramatiq actor draining leased SQL `domain_events_outbox` batches."""
    ensure_logging_configured(service=os.environ.get("ORCIA_WORKER_ROLE", "worker"))
    return _run_sql_outbox_relay_batch(batch_size)


@DBOS.step()
def _dbos_outbox_relay_step(batch_size: int) -> int:
    return _run_sql_outbox_relay_batch(batch_size)


@DBOS.workflow()
def dbos_outbox_relay_workflow(batch_size: int = 100) -> int:
    """Idempotent DBOS workflow draining leased SQL `domain_events_outbox` batches."""
    ensure_logging_configured(service=os.environ.get("ORCIA_WORKER_ROLE", "worker"))
    return _dbos_outbox_relay_step(batch_size)


__all__ = [
    "DbosOutboxRelay",
    "DramatiqOutboxRelay",
    "OutboxEventBus",
    "SqlOutboxRelay",
    "create_outbox_event_bus",
    "dbos_outbox_relay_workflow",
    "outbox_relay_actor",
    "relay_sql_outbox_with_engine",
    "sql_outbox_relay_actor",
]
