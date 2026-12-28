"""L2 concurrency & mutual exclusion resilience tests on real PG18 + Redis 7.4 (`REQ-08`, `REQ-13`).

Verifies on `SharedIntegrationTopology`:
1. `SqlDomainEventsOutboxRepository.claim_and_relay_pending_batch` (`FOR UPDATE SKIP LOCKED`)
   under barrier-synchronized multi-worker contention (single-row & multi-row batch partitioning).
2. `RedisThreadTurnLock` (`SET NX EX` + Lua owner-token release) under concurrent peer contention.
3. `RedisTriggerIdempotencyLockAdapter` (`SET NX EX`) single-winner exclusion under contention.
"""

from __future__ import annotations

import asyncio

import pytest
import redis.asyncio as aioredis
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.integration.resilience._helpers import (
    TRACE_ID,
    scalar_count,
    seed_resilience_run,
)

from orcia_core.audit_finops import AuditLedgerOutboxSubscriber, SqlAuditLedgerService
from orcia_core.observability.logging import clear_trace_context
from orcia_core.orchestration._internal.outbox_repository import SqlDomainEventsOutboxRepository
from orcia_core.orchestration._internal.uow import DbosSqlAlchemyUnitOfWork
from orcia_core.orchestration._triggers_runtime_ports import RedisTriggerIdempotencyLockAdapter
from orcia_core.orchestration.errors import ThreadTurnLockHeldError
from orcia_core.orchestration.redis_thread_lock import RedisThreadTurnLock
from orcia_kernel.events import DomainEvent, StepCompleted
from orcia_kernel.ids import new_uuid7_str


@pytest.mark.asyncio
@pytest.mark.story("AD17-03")
async def test_concurrent_outbox_workers_skip_locked_single_row_and_batch_exclusivity(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify `FOR UPDATE SKIP LOCKED` claims each outbox row once under concurrent contention."""
    async_url = isolated_worker_pg18_env.async_database_url
    engine = create_async_engine(async_url, pool_size=10, max_overflow=4)
    try:
        ws_id, _admin_id, run_id = await seed_resilience_run(
            async_url, engine, slug_suffix=f"skip-{new_uuid7_str()[-6:]}", status="RUNNING"
        )
        uow = DbosSqlAlchemyUnitOfWork.from_engine(engine)
        outbox_repo = SqlDomainEventsOutboxRepository(uow)
        audit_sub = AuditLedgerOutboxSubscriber(SqlAuditLedgerService(engine=engine))

        # 1. Single-row contention across N=6 simultaneous workers
        single_evt = StepCompleted.create(
            step_execution_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            step_key="step-single-claim",
            cost_usd=0.10,
            trace_id=TRACE_ID,
        )
        await outbox_repo.enqueue_event(single_evt)

        delivered_single: list[str] = []
        single_barrier = asyncio.Barrier(6)

        async def _single_worker() -> int:
            async def _sub(evt: DomainEvent) -> None:
                await asyncio.sleep(0.05)
                await audit_sub.on_domain_event(evt)
                delivered_single.append(evt.event_id)

            await single_barrier.wait()
            return await outbox_repo.claim_and_relay_pending_batch(batch_size=1, subscriber_fn=_sub)

        single_counts = await asyncio.gather(*(_single_worker() for _ in range(6)))
        assert sorted(single_counts) == [0, 0, 0, 0, 0, 1]
        assert delivered_single == [single_evt.event_id]

        async with engine.connect() as conn:
            outbox_row = (
                await conn.execute(
                    sa.text(
                        "SELECT status, attempts FROM domain_events_outbox "
                        "WHERE event_id = CAST(:eid AS uuid)"
                    ),
                    {"eid": single_evt.event_id},
                )
            ).one()
        assert outbox_row == ("PUBLISHED", 1)
        assert (
            await scalar_count(
                engine,
                "SELECT COUNT(*) FROM audit_ledger WHERE source_event_id = CAST(:eid AS uuid)",
                eid=single_evt.event_id,
            )
            == 1
        )

        # 2. Multi-row batch partitioning across 4 simultaneous workers (M=12 rows, batch_size=4)
        batch_events = [
            StepCompleted.create(
                step_execution_id=new_uuid7_str(),
                run_id=run_id,
                workspace_id=ws_id,
                step_key=f"step-batch-{idx:02d}",
                cost_usd=0.05,
                trace_id=TRACE_ID,
            )
            for idx in range(12)
        ]
        for evt in batch_events:
            await outbox_repo.enqueue_event(evt)

        delivered_batch: list[str] = []
        batch_barrier = asyncio.Barrier(4)

        async def _batch_worker() -> int:
            async def _sub(evt: DomainEvent) -> None:
                await asyncio.sleep(0.03)
                await audit_sub.on_domain_event(evt)
                delivered_batch.append(evt.event_id)

            await batch_barrier.wait()
            return await outbox_repo.claim_and_relay_pending_batch(batch_size=4, subscriber_fn=_sub)

        batch_counts = await asyncio.gather(*(_batch_worker() for _ in range(4)))
        assert sum(batch_counts) == 12
        assert max(batch_counts) <= 4
        assert sum(1 for c in batch_counts if c > 0) >= 3
        assert len(delivered_batch) == 12
        assert set(delivered_batch) == {e.event_id for e in batch_events}

        assert (
            await scalar_count(
                engine,
                "SELECT COUNT(*) FROM domain_events_outbox "
                "WHERE run_id = CAST(:rid AS uuid) AND status = 'PUBLISHED' AND attempts = 1",
                rid=run_id,
            )
            == 13
        )
        assert (
            await scalar_count(
                engine,
                "SELECT COUNT(*) FROM domain_events_outbox "
                "WHERE run_id = CAST(:rid AS uuid) AND status = 'PENDING'",
                rid=run_id,
            )
            == 0
        )
    finally:
        await engine.dispose()
        clear_trace_context()


@pytest.mark.asyncio
@pytest.mark.story("AD17-03")
async def test_concurrent_redis_thread_turn_lock_set_nx_mutual_exclusion_and_lua_release(
    isolated_worker_redis_env: str,
) -> None:
    """Verify `RedisThreadTurnLock` `SET NX EX` allows 1 winner and enforces Lua token release."""
    client = aioredis.from_url(isolated_worker_redis_env, decode_responses=True)
    try:
        lock = RedisThreadTurnLock(redis_client=client)
        thread_id = f"thread-{new_uuid7_str()}"
        contenders = [f"user-{idx:02d}" for idx in range(8)]
        barrier = asyncio.Barrier(len(contenders))

        async def _contend(user_id: str) -> tuple[str, tuple[str, str]]:
            await barrier.wait()
            return user_id, await lock.acquire_async(
                thread_id=thread_id, user_id=user_id, ttl_seconds=60
            )

        outcomes = await asyncio.gather(
            *(_contend(uid) for uid in contenders), return_exceptions=True
        )
        winners = [item for item in outcomes if not isinstance(item, BaseException)]
        errors = [item for item in outcomes if isinstance(item, ThreadTurnLockHeldError)]
        assert len(winners) == 1
        assert len(errors) == 7
        assert all(err.detail_code == "ERR_THREAD_TURN_LOCK_HELD" for err in errors)

        winner_uid, (lock_key, winner_token) = winners[0]
        assert lock_key == RedisThreadTurnLock.build_key(thread_id)
        assert await client.get(lock_key) == f"{winner_uid}:{winner_token}"
        assert await client.ttl(lock_key) > 0

        # Non-owner and mismatched-token releases must be rejected atomically by Lua script
        peer_uid = next(uid for uid in contenders if uid != winner_uid)
        assert await lock.release_async(thread_id=thread_id, user_id=peer_uid) is False
        assert (
            await lock.release_async(thread_id=thread_id, user_id=winner_uid, token="wrong-token")
            is False
        )
        assert await client.get(lock_key) == f"{winner_uid}:{winner_token}"
        assert (
            await lock.release_async(thread_id=thread_id, user_id=winner_uid, token=winner_token)
            is True
        )
        assert await client.get(lock_key) is None

        # After owner release, peer can cleanly acquire the thread turn lock
        peer_key, peer_token = await lock.acquire_async(
            thread_id=thread_id, user_id=peer_uid, ttl_seconds=60
        )
        assert peer_key == lock_key
        assert await client.get(lock_key) == f"{peer_uid}:{peer_token}"
    finally:
        await client.aclose()


@pytest.mark.asyncio
@pytest.mark.story("AD17-03")
async def test_concurrent_redis_trigger_idempotency_lock_set_nx_single_winner(
    isolated_worker_redis_env: str,
) -> None:
    """Verify `RedisTriggerIdempotencyLockAdapter` `SET NX EX` grants exactly 1 acquisition."""
    client = aioredis.from_url(isolated_worker_redis_env, decode_responses=True)
    try:
        adapter = RedisTriggerIdempotencyLockAdapter(redis_client=client)
        trigger_id = f"trg-{new_uuid7_str()[-8:]}"
        idem_key = f"evt-{new_uuid7_str()[-8:]}"
        barrier = asyncio.Barrier(8)

        async def _try_once() -> bool:
            await barrier.wait()
            return await adapter.try_acquire(
                trigger_id=trigger_id, idempotency_key=idem_key, ttl_seconds=60
            )

        results = await asyncio.gather(*(_try_once() for _ in range(8)))
        assert results.count(True) == 1
        assert results.count(False) == 7

        redis_key = RedisTriggerIdempotencyLockAdapter.build_key(trigger_id, idem_key)
        assert await client.get(redis_key) == "1"
        assert await client.ttl(redis_key) > 0
        assert (
            await adapter.try_acquire(
                trigger_id=trigger_id, idempotency_key=f"{idem_key}-next", ttl_seconds=60
            )
            is True
        )
    finally:
        await client.aclose()
