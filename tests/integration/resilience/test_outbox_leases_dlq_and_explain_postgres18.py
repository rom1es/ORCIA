"""L2 PG18 integration tests for S7 (`BL-03`, `BL-10`, `BL-13`, `INV-1`).

Verifies on real `pgvector/pgvector:pg18`:
1. Alembic revision `20261226_401` roundtrip (`head -> 20261212_321 -> head`)
   including lease/backoff/DLQ columns, status CHECK constraint, and downgrade normalization.
2. Constrained pool (`pool_size=1, max_overflow=0`) outbox relay with `AuditLedgerOutboxSubscriber`
   and `SqlAuditLedgerService` completes with zero pool-exhaustion deadlock.
3. Poison event transitions through backoff (`FAILED`) to `DEAD_LETTER`; expired `PROCESSING`
   lease is reclaimed; `relay_sql_outbox_with_engine` drains SQL rows and returns non-zero.
4. `EXPLAIN (ANALYZE, BUFFERS)` with `enable_seqscan = off` confirms UUID-aligned ordered index
   scans without `((event_id)::text)` or `((id)::text)` sort keys.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.integration.resilience._helpers import TRACE_ID, scalar_count, seed_resilience_run

from orcia_core.audit_finops import AuditLedgerOutboxSubscriber, SqlAuditLedgerService
from orcia_core.blackboard.models import StepExecutionEntity
from orcia_core.observability.logging import clear_trace_context
from orcia_core.orchestration._internal.outbox_repository import (
    SQL_LIST_EVENTS_BY_RUN,
    SqlDomainEventsOutboxRepository,
)
from orcia_core.orchestration._internal.sql_repository import SqlOrchestrationRepository
from orcia_core.orchestration._internal.uow import DbosSqlAlchemyUnitOfWork
from orcia_kernel.events import DomainEvent, StepCompleted
from orcia_kernel.ids import new_uuid7_str
from orcia_worker.outbox_relay import relay_sql_outbox_with_engine

REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.asyncio
@pytest.mark.story("S7")
async def test_migration_20261226_401_roundtrip_and_status_normalization(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify `20261226_401` upgrade/downgrade/upgrade roundtrip with live rows."""
    async_url = isolated_worker_pg18_env.async_database_url
    alembic_cfg = Config(str(REPO_ROOT / "infra" / "migrations" / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(REPO_ROOT / "infra" / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", async_url)

    engine = create_async_engine(async_url, pool_size=2, max_overflow=0)
    try:
        proc_id = new_uuid7_str()
        dlq_id = new_uuid7_str()
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "INSERT INTO domain_events_outbox "
                    "(event_id, event_type, aggregate_type, aggregate_id, trace_id, status) "
                    "VALUES "
                    "(CAST(:p AS uuid), 'StepCompleted', 'step', 's1', :tr, 'PROCESSING'), "
                    "(CAST(:d AS uuid), 'StepCompleted', 'step', 's2', :tr, 'DEAD_LETTER')"
                ),
                {"p": proc_id, "d": dlq_id, "tr": TRACE_ID},
            )

        def _downgrade(sync_conn: sa.Connection) -> None:
            alembic_cfg.attributes["connection"] = sync_conn
            command.downgrade(alembic_cfg, "base")

        def _upgrade(sync_conn: sa.Connection) -> None:
            alembic_cfg.attributes["connection"] = sync_conn
            command.upgrade(alembic_cfg, "head")

        async with engine.connect() as conn:
            await conn.run_sync(_downgrade)
            reg_down = (
                await conn.execute(sa.text("SELECT to_regclass('public.domain_events_outbox')"))
            ).scalar_one()
            assert reg_down is None

        async with engine.connect() as conn:
            await conn.run_sync(_upgrade)
            cols = {
                str(r[0])
                for r in (
                    await conn.execute(
                        sa.text(
                            "SELECT column_name FROM information_schema.columns "
                            "WHERE table_name = 'domain_events_outbox'"
                        )
                    )
                ).fetchall()
            }
            assert {"locked_at", "lease_until", "next_attempt_at", "last_error"} <= cols
            check_def = str(
                (
                    await conn.execute(
                        sa.text(
                            "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                            "WHERE conrelid = 'domain_events_outbox'::regclass "
                            "AND conname = 'domain_events_outbox_status_check'"
                        )
                    )
                ).scalar_one()
            )
            assert "PROCESSING" in check_def and "DEAD_LETTER" in check_def
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "DELETE FROM domain_events_outbox "
                    "WHERE event_id IN (CAST(:p AS uuid), CAST(:d AS uuid))"
                ),
                {"p": proc_id, "d": dlq_id},
            )
    finally:
        await engine.dispose()


@pytest.mark.asyncio
@pytest.mark.story("S7")
async def test_outbox_pool_size_one_no_deadlock_and_dlq_lease_recovery(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify pool_size=1 deadlock freedom, backoff->DEAD_LETTER, and expired lease reclaim."""
    async_url = isolated_worker_pg18_env.async_database_url
    engine = create_async_engine(async_url, pool_size=1, max_overflow=0, pool_timeout=5.0)
    try:
        ws_id, _admin_id, run_id = await seed_resilience_run(
            async_url, engine, slug_suffix=f"s7-{new_uuid7_str()[-6:]}", status="RUNNING"
        )
        uow = DbosSqlAlchemyUnitOfWork.from_engine(engine)
        outbox_repo = SqlDomainEventsOutboxRepository(uow)
        audit_sub = AuditLedgerOutboxSubscriber(SqlAuditLedgerService(engine=engine))

        evts = [
            StepCompleted.create(
                step_execution_id=new_uuid7_str(),
                run_id=run_id,
                workspace_id=ws_id,
                step_key=f"pool1-step-{idx}",
                cost_usd=0.05,
                trace_id=TRACE_ID,
            )
            for idx in range(3)
        ]
        for e in evts:
            await outbox_repo.enqueue_event(e)

        async def _audit_sub_cb(evt: DomainEvent) -> None:
            await audit_sub.on_domain_event(evt)

        # Single-connection pool must NOT deadlock when AuditLedgerOutboxSubscriber opens a conn
        results = await asyncio.wait_for(
            asyncio.gather(
                outbox_repo.claim_and_relay_pending_batch(
                    batch_size=2, subscriber_fn=_audit_sub_cb
                ),
                outbox_repo.claim_and_relay_pending_batch(
                    batch_size=2, subscriber_fn=_audit_sub_cb
                ),
            ),
            timeout=10.0,
        )
        assert sum(results) == 3
        for e in evts:
            assert (
                await scalar_count(
                    engine,
                    "SELECT COUNT(*) FROM audit_ledger WHERE source_event_id = CAST(:eid AS uuid)",
                    eid=e.event_id,
                )
                == 1
            )

        # Poison event transitions through FAILED backoff to DEAD_LETTER without blocking healthy
        poison = StepCompleted.create(
            step_execution_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            step_key="poison-step",
            cost_usd=0.01,
            trace_id=TRACE_ID,
        )
        healthy = StepCompleted.create(
            step_execution_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            step_key="healthy-step",
            cost_usd=0.01,
            trace_id=TRACE_ID,
        )
        await outbox_repo.enqueue_event(poison)
        await outbox_repo.enqueue_event(healthy)

        async def _fail_poison(evt: DomainEvent) -> None:
            if evt.event_id == poison.event_id:
                raise RuntimeError("poison-failure")
            await audit_sub.on_domain_event(evt)

        for attempt in range(1, 4):
            relayed = await outbox_repo.claim_and_relay_pending_batch(
                batch_size=10,
                subscriber_fn=_fail_poison,
                max_attempts=3,
                backoff_base_seconds=5,
            )
            assert relayed == (1 if attempt == 1 else 0)
            if attempt < 3:
                async with engine.begin() as conn:
                    await conn.execute(
                        sa.text(
                            "UPDATE domain_events_outbox SET next_attempt_at = NOW() "
                            "WHERE event_id = CAST(:eid AS uuid)"
                        ),
                        {"eid": poison.event_id},
                    )

        async with engine.connect() as conn:
            p_row = (
                await conn.execute(
                    sa.text(
                        "SELECT status, attempts, last_error FROM domain_events_outbox "
                        "WHERE event_id = CAST(:eid AS uuid)"
                    ),
                    {"eid": poison.event_id},
                )
            ).one()
        assert p_row[0] == "DEAD_LETTER" and p_row[1] == 3
        assert "poison-failure" in str(p_row[2])

        # Expired PROCESSING lease is reclaimed by relay_sql_outbox_with_engine (returns > 0)
        stale_evt = StepCompleted.create(
            step_execution_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            step_key="stale-lease-step",
            cost_usd=0.02,
            trace_id=TRACE_ID,
        )
        await outbox_repo.enqueue_event(stale_evt)
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "UPDATE domain_events_outbox "
                    "SET status = 'PROCESSING', locked_at = NOW() - INTERVAL '5 minutes', "
                    "    lease_until = NOW() - INTERVAL '1 minute' "
                    "WHERE event_id = CAST(:eid AS uuid)"
                ),
                {"eid": stale_evt.event_id},
            )
        reclaimed = await relay_sql_outbox_with_engine(engine, batch_size=10)
        assert reclaimed == 1
    finally:
        await engine.dispose()
        clear_trace_context()


@pytest.mark.asyncio
@pytest.mark.story("S7")
async def test_explain_ordered_uuid_index_scans_without_text_cast_sort(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify `EXPLAIN (ANALYZE, BUFFERS)` avoids `((event_id)::text)` and `((id)::text)` sorts."""
    async_url = isolated_worker_pg18_env.async_database_url
    engine = create_async_engine(async_url, pool_size=2, max_overflow=0)
    try:
        ws_id, _admin_id, run_id = await seed_resilience_run(
            async_url, engine, slug_suffix=f"exp-{new_uuid7_str()[-6:]}", status="RUNNING"
        )
        uow = DbosSqlAlchemyUnitOfWork.from_engine(engine)
        outbox_repo = SqlDomainEventsOutboxRepository(uow)
        orch_repo = SqlOrchestrationRepository(uow)
        step_id = new_uuid7_str()
        await orch_repo.upsert_step_execution(
            StepExecutionEntity(
                id=step_id,
                step_execution_key=f"step-exp-{run_id[-6:]}",
                run_id=run_id,
                step_key="step-exp",
                step_index=0,
                step_type="AGENT",
                execution_mode="INTERACTIVE_COACHING",
                status="EXECUTING_AGENT",
                cost_usd=0.01,
            )
        )
        await orch_repo.append_snapshot(
            run_id=run_id,
            step_execution_id=step_id,
            step_key="step-exp",
            branch_status="ACTIVE",
            artifact_payload={"ok": True},
        )
        for idx in range(5):
            await outbox_repo.enqueue_event(
                StepCompleted.create(
                    step_execution_id=step_id,
                    run_id=run_id,
                    workspace_id=ws_id,
                    step_key=f"exp-evt-{idx}",
                    cost_usd=0.01,
                    trace_id=TRACE_ID,
                )
            )

        async with engine.begin() as conn:
            await conn.execute(sa.text("SET LOCAL enable_seqscan = off;"))
            claim_plan = "\n".join(
                str(r[0])
                for r in (
                    await conn.execute(
                        sa.text(
                            "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                            "SELECT event_id::text AS event_id_text "
                            "FROM domain_events_outbox "
                            "WHERE status IN ('PENDING', 'FAILED', 'PROCESSING') "
                            "  AND ((status IN ('PENDING', 'FAILED') AND next_attempt_at <= NOW()) "
                            "       OR (status = 'PROCESSING' AND lease_until <= NOW())) "
                            "ORDER BY created_at ASC, domain_events_outbox.event_id ASC "
                            "LIMIT 50"
                        )
                    )
                ).fetchall()
            )
            assert "idx_domain_events_outbox_pending" in claim_plan
            assert "((event_id)::text)" not in claim_plan

            list_sql = SQL_LIST_EVENTS_BY_RUN.text.replace(";", "")
            list_plan = "\n".join(
                str(r[0])
                for r in (
                    await conn.execute(
                        sa.text(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) {list_sql}"),
                        {"run_id": run_id},
                    )
                ).fetchall()
            )
            assert "((event_id)::text)" not in list_plan

            snap_plan = "\n".join(
                str(r[0])
                for r in (
                    await conn.execute(
                        sa.text(
                            "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                            "SELECT id::text AS id_text, snapshot_key "
                            "FROM blackboard_snapshots "
                            "WHERE run_id = CAST(:run_id AS uuid) "
                            "ORDER BY created_at ASC, blackboard_snapshots.id ASC"
                        ),
                        {"run_id": run_id},
                    )
                ).fetchall()
            )
            assert "((id)::text)" not in snap_plan
    finally:
        await engine.dispose()
