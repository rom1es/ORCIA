"""Transactional Outbox SQLAlchemy 2.1 Repository (`domain_events_outbox`).

Implements engine-independent transactional Outbox persistence with split claim/dispatch
leasing (`PROCESSING` + `lease_until`), exponential retry backoff, `DEAD_LETTER` routing,
and UUID-aligned `ORDER BY` clauses for ordered PG18 index scans.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from typing import Any, cast
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from orcia_core.observability.logging import get_logger, scrub_sensitive_text
from orcia_core.orchestration._internal.uow import DbosSqlAlchemyUnitOfWork
from orcia_kernel.enums import OutboxEventStatus
from orcia_kernel.events import DomainEvent

logger = get_logger("orcia.core.orchestration.outbox")

AsyncSubscriberCallback = Callable[[DomainEvent], Awaitable[None]]

DEFAULT_LEASE_SECONDS = 60
DEFAULT_MAX_ATTEMPTS = 5
DEFAULT_BACKOFF_BASE_SECONDS = 5
MAX_BACKOFF_SECONDS = 300
MAX_ERROR_LENGTH = 1024

SQL_CLAIM_PENDING_BATCH = sa.text(
    """
    WITH claimed AS (
        SELECT domain_events_outbox.event_id
        FROM domain_events_outbox
        WHERE status IN ('PENDING', 'FAILED', 'PROCESSING')
          AND (
              (status IN ('PENDING', 'FAILED') AND next_attempt_at <= NOW())
              OR (status = 'PROCESSING' AND lease_until <= NOW())
          )
        ORDER BY created_at ASC, domain_events_outbox.event_id ASC
        LIMIT :batch_size
        FOR UPDATE SKIP LOCKED
    )
    UPDATE domain_events_outbox AS target
    SET status = 'PROCESSING',
        locked_at = NOW(),
        lease_until = NOW() + make_interval(secs => :lease_seconds)
    FROM claimed
    WHERE target.event_id = claimed.event_id
    RETURNING
        target.event_id::text AS event_id_text,
        target.event_type,
        target.aggregate_type,
        target.aggregate_id,
        target.run_id::text AS run_id_text,
        target.workspace_id::text AS workspace_id_text,
        target.payload_jsonb,
        target.trace_id,
        target.status,
        target.attempts,
        target.created_at;
    """
)

SQL_MARK_EVENT_PUBLISHED = sa.text(
    """
    UPDATE domain_events_outbox
    SET status = 'PUBLISHED',
        attempts = attempts + 1,
        published_at = NOW(),
        locked_at = NULL,
        lease_until = NULL,
        last_error = NULL
    WHERE event_id = CAST(:event_id AS uuid);
    """
)

SQL_MARK_EVENT_FAILED = sa.text(
    """
    UPDATE domain_events_outbox
    SET status = :status,
        attempts = attempts + 1,
        locked_at = NULL,
        lease_until = NULL,
        next_attempt_at = NOW() + make_interval(secs => :backoff_seconds),
        last_error = :last_error
    WHERE event_id = CAST(:event_id AS uuid);
    """
)

SQL_LIST_EVENTS_BY_RUN = sa.text(
    """
    SELECT
        event_id::text AS event_id_text,
        event_type,
        aggregate_type,
        aggregate_id,
        run_id::text AS run_id_text,
        workspace_id::text AS workspace_id_text,
        payload_jsonb,
        trace_id,
        status,
        attempts
    FROM domain_events_outbox
    WHERE run_id = CAST(:run_id AS uuid)
    ORDER BY created_at ASC, domain_events_outbox.event_id ASC;
    """
)


def compute_retry_backoff_seconds(
    attempt_number: int,
    *,
    base_seconds: int = DEFAULT_BACKOFF_BASE_SECONDS,
    max_seconds: int = MAX_BACKOFF_SECONDS,
) -> int:
    """Compute bounded exponential retry backoff in seconds for `attempt_number >= 1`."""
    safe_attempt = max(1, attempt_number)
    safe_base = max(0, base_seconds)
    return min(max_seconds, safe_base * int(2 ** (safe_attempt - 1)))


def _event_sort_key(row: dict[str, Any]) -> tuple[Any, str]:
    raw_eid = str(row.get("event_id_text") or row["event_id"])
    try:
        eid_key = UUID(raw_eid).hex
    except ValueError:
        eid_key = raw_eid
    return (row.get("created_at"), eid_key)


class SqlDomainEventsOutboxRepository:
    """Async SQLAlchemy 2.1 (`asyncpg`) repository for `domain_events_outbox` (`C3`)."""

    def __init__(self, uow: DbosSqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    @staticmethod
    async def insert_event_in_session(session: AsyncSession, event: DomainEvent) -> None:
        """Insert a `DomainEvent` inside an active `AsyncSession` transaction (`0` duplicates)."""
        await session.execute(
            sa.text(
                """
                INSERT INTO domain_events_outbox (
                    event_id, event_type, aggregate_type, aggregate_id,
                    run_id, workspace_id, payload_jsonb, trace_id, status, attempts
                ) VALUES (
                    CAST(:event_id AS uuid), :event_type, :aggregate_type, :aggregate_id,
                    CAST(:run_id AS uuid), CAST(:workspace_id AS uuid),
                    CAST(:payload_jsonb AS jsonb), :trace_id, :status, :attempts
                )
                ON CONFLICT (event_id) DO NOTHING;
                """
            ),
            {
                "event_id": event.event_id,
                "event_type": event.event_type,
                "aggregate_type": event.aggregate_type,
                "aggregate_id": event.aggregate_id,
                "run_id": event.run_id,
                "workspace_id": event.workspace_id,
                "payload_jsonb": json.dumps(event.payload, sort_keys=True),
                "trace_id": event.trace_id,
                "status": event.status,
                "attempts": event.attempts,
            },
        )

    async def enqueue_event(self, event: DomainEvent) -> None:
        """Persist a `DomainEvent` in `domain_events_outbox` inside a Unit of Work transaction."""
        async with self._uow.session_scope() as session:
            await self.insert_event_in_session(session, event)

    async def claim_pending_batch(
        self,
        *,
        batch_size: int = 50,
        lease_seconds: int = DEFAULT_LEASE_SECONDS,
    ) -> tuple[DomainEvent, ...]:
        """Claim due or lease-expired outbox rows as `PROCESSING` and commit immediately."""
        if batch_size <= 0:
            return ()
        async with self._uow.session_scope() as session:
            rows = (
                (
                    await session.execute(
                        SQL_CLAIM_PENDING_BATCH,
                        {"batch_size": batch_size, "lease_seconds": max(1, lease_seconds)},
                    )
                )
                .mappings()
                .all()
            )
        row_dicts = [dict(r) for r in rows]
        if row_dicts and all(r.get("created_at") is not None for r in row_dicts):
            row_dicts.sort(key=_event_sort_key)
        return tuple(self._row_to_domain_event(r) for r in row_dicts)

    async def mark_event_published(self, event_id: str) -> None:
        """Finalize a claimed outbox row as `PUBLISHED` by `event_id`."""
        async with self._uow.session_scope() as session:
            await session.execute(SQL_MARK_EVENT_PUBLISHED, {"event_id": event_id})

    async def mark_event_failed(
        self,
        event_id: str,
        *,
        error: str,
        current_attempts: int,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        backoff_base_seconds: int = DEFAULT_BACKOFF_BASE_SECONDS,
    ) -> OutboxEventStatus:
        """Transition a failed outbox row to `FAILED` (with backoff) or `DEAD_LETTER`."""
        next_attempts = current_attempts + 1
        if next_attempts >= max(1, max_attempts):
            next_status: OutboxEventStatus = "DEAD_LETTER"
            backoff_seconds = 0
        else:
            next_status = "FAILED"
            backoff_seconds = compute_retry_backoff_seconds(
                next_attempts, base_seconds=backoff_base_seconds
            )
        sanitized_error = scrub_sensitive_text(error)[:MAX_ERROR_LENGTH]
        async with self._uow.session_scope() as session:
            await session.execute(
                SQL_MARK_EVENT_FAILED,
                {
                    "event_id": event_id,
                    "status": next_status,
                    "backoff_seconds": backoff_seconds,
                    "last_error": sanitized_error,
                },
            )
        return next_status

    async def claim_and_relay_pending_batch(
        self,
        *,
        batch_size: int = 100,
        subscriber_fn: AsyncSubscriberCallback | None = None,
        lease_seconds: int = DEFAULT_LEASE_SECONDS,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        backoff_base_seconds: int = DEFAULT_BACKOFF_BASE_SECONDS,
        raise_on_error: bool = False,
    ) -> int:
        """Claim `PROCESSING` leases, dispatch outside any DB TX, and finalize per `event_id`."""
        claimed = await self.claim_pending_batch(
            batch_size=batch_size,
            lease_seconds=lease_seconds,
        )
        relayed_count = 0
        first_error: Exception | None = None
        for event in claimed:
            try:
                if subscriber_fn is not None:
                    await subscriber_fn(event)
            except Exception as exc:
                next_status = await self.mark_event_failed(
                    event.event_id,
                    error=f"{type(exc).__name__}: {exc}",
                    current_attempts=event.attempts,
                    max_attempts=max_attempts,
                    backoff_base_seconds=backoff_base_seconds,
                )
                logger.warning(
                    "outbox.relay.event_failed",
                    event_id=event.event_id,
                    event_type=event.event_type,
                    status=next_status,
                    attempt=event.attempts + 1,
                    error_type=type(exc).__name__,
                )
                if first_error is None:
                    first_error = exc
                continue
            await self.mark_event_published(event.event_id)
            relayed_count += 1
        if raise_on_error and first_error is not None:
            raise first_error
        return relayed_count

    async def list_events_by_run(self, run_id: str) -> tuple[DomainEvent, ...]:
        """List all outbox events for `run_id` ordered by `created_at ASC, event_id ASC`."""
        async with self._uow.session_scope() as session:
            rows = (
                (await session.execute(SQL_LIST_EVENTS_BY_RUN, {"run_id": run_id})).mappings().all()
            )
            return tuple(self._row_to_domain_event(dict(r)) for r in rows)

    @staticmethod
    def _row_to_domain_event(row: dict[str, Any]) -> DomainEvent:
        raw_payload = row["payload_jsonb"]
        payload = (
            json.loads(raw_payload) if isinstance(raw_payload, str) else dict(raw_payload or {})
        )
        raw_event_id = row.get("event_id_text")
        event_id = str(raw_event_id) if raw_event_id is not None else str(row["event_id"])
        raw_run_id = row.get("run_id_text") if "run_id_text" in row else row.get("run_id")
        raw_ws_id = (
            row.get("workspace_id_text") if "workspace_id_text" in row else row.get("workspace_id")
        )
        return DomainEvent(
            event_id=event_id,
            event_type=str(row["event_type"]),
            aggregate_type=str(row["aggregate_type"]),
            aggregate_id=str(row["aggregate_id"]),
            run_id=str(raw_run_id) if raw_run_id else None,
            workspace_id=str(raw_ws_id) if raw_ws_id else None,
            payload=payload,
            trace_id=str(row["trace_id"]),
            status=cast(OutboxEventStatus, str(row["status"])),
            attempts=int(row["attempts"]),
        )


__all__ = [
    "AsyncSubscriberCallback",
    "DEFAULT_BACKOFF_BASE_SECONDS",
    "DEFAULT_LEASE_SECONDS",
    "DEFAULT_MAX_ATTEMPTS",
    "MAX_BACKOFF_SECONDS",
    "SqlDomainEventsOutboxRepository",
    "compute_retry_backoff_seconds",
]
