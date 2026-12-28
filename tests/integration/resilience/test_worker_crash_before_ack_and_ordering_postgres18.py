"""L2 crash-before-ack & event-ordering resilience tests on real PG18 (`REQ-09`, `REQ-13`).

Verifies on `SharedIntegrationTopology`:
1. DBOS crash after step side effect before ack (`engine.shutdown()`), restart recovery,
   `SetWorkflowID` deduplication, and post-completion duplicate trigger replay (`0` duplicates).
2. Outbox crash after durable PG18 side effects (`audit_ledger`, `task_notifications`) before
   `PUBLISHED` ack, followed by cold worker recovery with zero duplicates.
3. Duplicate enqueue (`ON CONFLICT DO NOTHING`), out-of-order insertion vs causal relay ordering
   (`ORDER BY created_at ASC, event_id ASC`), and cold-worker late replay preserving terminal state.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.integration.resilience._helpers import (
    TRACE_ID,
    fetch_outbox_states,
    group_counts,
    scalar_count,
    seed_resilience_run,
)

from orcia_core.audit_finops import SqlAuditLedgerService
from orcia_core.observability.logging import bind_trace_context, clear_trace_context
from orcia_core.orchestration import (
    UnifiedNotificationAndClaimService,
    register_default_step_executors,
)
from orcia_core.orchestration._internal._dbos_workflow_defs import (
    clear_run_state_waiter,
    register_run_state_waiter,
)
from orcia_core.orchestration._internal.dbos_engine import DbosDurableWorkflowEngine
from orcia_core.orchestration._internal.outbox_repository import SqlDomainEventsOutboxRepository
from orcia_core.orchestration._internal.sql_repository import SqlOrchestrationRepository
from orcia_core.orchestration._internal.uow import DbosSqlAlchemyUnitOfWork
from orcia_core.testing.cassette_llm import DeterministicCassetteLLM
from orcia_kernel.events import (
    ArtifactProduced,
    DomainEvent,
    HumanArbitrationRequested,
    RunTerminated,
    StepCompleted,
)
from orcia_kernel.ids import new_uuid7_str
from orcia_worker.outbox_relay import DramatiqOutboxRelay, OutboxEventBus


@pytest.mark.asyncio
@pytest.mark.story("AD17-03")
async def test_dbos_crash_after_side_effect_before_ack_resumes_idempotently_without_duplication(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify DBOS crash recovery + `SetWorkflowID` prevents duplicate snapshots and outbox rows."""
    system_url = isolated_worker_pg18_env.dbos_system_database_url
    async_url = isolated_worker_pg18_env.async_database_url
    bind_trace_context(TRACE_ID)
    register_default_step_executors(llm_gateway=DeterministicCassetteLLM())

    setup_engine = create_async_engine(async_url, pool_size=4, max_overflow=2)
    run_id = ""
    engine_1: DbosDurableWorkflowEngine | None = None
    engine_2: DbosDurableWorkflowEngine | None = None
    try:
        _, _, run_id = await seed_resilience_run(
            async_url,
            setup_engine,
            slug_suffix=f"dbos-{new_uuid7_str()[-6:]}",
            trigger_idempotency_key="idem-dbos-res",
        )
        trigger_key, idem_key = f"trg-crash-{run_id[-6:]}", f"idem-crash-{run_id[-6:]}"
        steps = ("step-1-side-effect", "step-2-finalize")
        run_kwargs = {
            "trigger_id": trigger_key,
            "idempotency_key": idem_key,
            "run_id": run_id,
            "steps": steps,
            "pause_for_arbitration_after_step": "step-1-side-effect",
            "emit_outbox_events": True,
            "trace_id": TRACE_ID,
            "timeout_seconds": 30.0,
        }

        engine_1 = DbosDurableWorkflowEngine(
            system_database_url=system_url,
            application_database_url=async_url,
            app_name="orcia-resilience-crash",
        )
        await engine_1.launch()
        waiter = register_run_state_waiter(run_id)
        handle = await engine_1.start_durable_run(**run_kwargs)  # type: ignore[arg-type]
        await asyncio.wait_for(waiter.wait(), timeout=15.0)
        assert await engine_1.repository.get_run_status(run_id) == "WAITING_FOR_HUMAN_ARBITRATION"

        pre_crash_snaps = await engine_1.repository.list_snapshots(run_id)
        assert len(pre_crash_snaps) == 1 and pre_crash_snaps[0].step_key == "step-1-side-effect"
        pre_crash_snap_id = pre_crash_snaps[0].id

        # Simulate worker crash after step-1 durable side effects before workflow completion/ack
        await engine_1.shutdown()
        engine_1 = None

        # Restart fresh engine and replay identical SetWorkflowID trigger before resuming
        engine_2 = DbosDurableWorkflowEngine(
            system_database_url=system_url,
            application_database_url=async_url,
            app_name="orcia-resilience-crash",
        )
        await engine_2.launch()
        handle_dup = await engine_2.start_durable_run(**run_kwargs)  # type: ignore[arg-type]
        assert handle_dup.workflow_id == handle.workflow_id

        await engine_2.send_human_arbitration(
            workflow_id=handle.workflow_id, decision="APPROVE_RECOVERY"
        )
        summary = await asyncio.wait_for(handle_dup.get_result(), timeout=15.0)
        assert summary.final_status == "COMPLETED"
        assert summary.arbitration_decision == "APPROVE_RECOVERY"
        assert summary.committed_snapshot_ids[0] == pre_crash_snap_id
        assert len(summary.committed_snapshot_ids) == 2

        # Replay completed workflow concurrently N=3 times with identical SetWorkflowID
        replay_handles = await asyncio.gather(
            *(engine_2.start_durable_run(**run_kwargs) for _ in range(3))  # type: ignore[arg-type]
        )
        replay_summaries = await asyncio.gather(
            *(asyncio.wait_for(h.get_result(), timeout=15.0) for h in replay_handles)
        )
        assert all(s.final_status == "COMPLETED" for s in replay_summaries)
        assert all(
            s.committed_snapshot_ids == summary.committed_snapshot_ids for s in replay_summaries
        )

        snap_counts = await group_counts(
            setup_engine,
            "SELECT step_key, COUNT(*) FROM blackboard_snapshots "
            "WHERE run_id = CAST(:rid AS uuid) GROUP BY step_key",
            rid=run_id,
        )
        outbox_counts = await group_counts(
            setup_engine,
            "SELECT event_type, COUNT(*) FROM domain_events_outbox "
            "WHERE run_id = CAST(:rid AS uuid) GROUP BY event_type",
            rid=run_id,
        )
        assert snap_counts == {"step-1-side-effect": 1, "step-2-finalize": 1}
        assert outbox_counts == {"StepCompleted": 2, "ArtifactProduced": 2, "RunTerminated": 1}
        assert await engine_2.repository.get_run_status(run_id) == "COMPLETED"

        # Terminal KILL_SWITCH_STOPPED run cannot revert to RUNNING or COMPLETED on replay
        _, _, killed_run_id = await seed_resilience_run(
            async_url,
            setup_engine,
            slug_suffix=f"kill-{new_uuid7_str()[-6:]}",
            status="KILL_SWITCH_STOPPED",
        )
        kill_handle = await engine_2.start_durable_run(
            trigger_id=f"trg-kill-{killed_run_id[-6:]}",
            idempotency_key=f"idem-kill-{killed_run_id[-6:]}",
            run_id=killed_run_id,
            steps=steps,
            trace_id=TRACE_ID,
            timeout_seconds=15.0,
        )
        kill_summary = await asyncio.wait_for(kill_handle.get_result(), timeout=15.0)
        assert kill_summary.final_status == "KILL_SWITCH_STOPPED"
        assert kill_summary.committed_snapshot_ids == ()
        assert await engine_2.repository.get_run_status(killed_run_id) == "KILL_SWITCH_STOPPED"
    finally:
        if run_id:
            clear_run_state_waiter(run_id)
        if engine_1 is not None:
            await engine_1.shutdown()
        if engine_2 is not None:
            await engine_2.shutdown()
        await setup_engine.dispose()
        clear_trace_context()


@pytest.mark.asyncio
@pytest.mark.story("AD17-03")
async def test_outbox_crash_after_durable_side_effect_before_ack_recovers_with_zero_duplicates(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify outbox crash after durable PG18 sink writes before ack recovers without duplicates."""
    async_url = isolated_worker_pg18_env.async_database_url
    engine = create_async_engine(async_url, pool_size=4, max_overflow=2)
    try:
        ws_id, _admin_id, run_id = await seed_resilience_run(
            async_url, engine, slug_suffix=f"ack-{new_uuid7_str()[-6:]}", status="RUNNING"
        )
        uow = DbosSqlAlchemyUnitOfWork.from_engine(engine)
        outbox_repo = SqlDomainEventsOutboxRepository(uow)

        evt_step = StepCompleted.create(
            step_execution_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            step_key="step-side-effect",
            cost_usd=0.35,
            trace_id=TRACE_ID,
        )
        evt_arb = HumanArbitrationRequested.create(
            arbitration_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            step_key="step-arbitration-gate",
            options_count=2,
            trace_id=TRACE_ID,
        )
        await outbox_repo.enqueue_event(evt_step)
        await outbox_repo.enqueue_event(evt_arb)

        crashing_bus = OutboxEventBus(
            audit_sink=SqlAuditLedgerService(engine=engine),
            notification_service=UnifiedNotificationAndClaimService(engine=engine),
        )

        async def _commit_side_effect_then_crash(evt: DomainEvent) -> None:
            await crashing_bus.publish_idempotent_async(evt)
            if evt.event_id == evt_arb.event_id:
                raise RuntimeError("simulated worker crash before outbox ack")

        with pytest.raises(RuntimeError, match="simulated worker crash before outbox ack"):
            await outbox_repo.claim_and_relay_pending_batch(
                batch_size=10,
                subscriber_fn=_commit_side_effect_then_crash,
                raise_on_error=True,
            )

        # Split claim/dispatch: evt_step stays PUBLISHED while evt_arb is FAILED for retry
        assert await fetch_outbox_states(engine, run_id) == [("PUBLISHED", 1), ("FAILED", 1)]
        audit_sql = "SELECT COUNT(*) FROM audit_ledger WHERE source_event_id = CAST(:eid AS uuid)"
        notif_sql = (
            "SELECT COUNT(*) FROM task_notifications WHERE source_event_id = CAST(:eid AS uuid)"
        )
        assert await scalar_count(engine, audit_sql, eid=evt_step.event_id) == 1
        assert await scalar_count(engine, notif_sql, eid=evt_arb.event_id) == 1

        # Advance backoff window and cold-worker relays only the failed evt_arb with 0 duplicates
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "UPDATE domain_events_outbox SET next_attempt_at = NOW() "
                    "WHERE event_id = CAST(:eid AS uuid)"
                ),
                {"eid": evt_arb.event_id},
            )
        cold_relay = DramatiqOutboxRelay(engine=engine)
        assert await cold_relay.relay_sql_pending_batch(uow, batch_size=10) == 1
        assert await fetch_outbox_states(engine, run_id) == [("PUBLISHED", 1), ("PUBLISHED", 2)]
        assert await scalar_count(engine, audit_sql, eid=evt_step.event_id) == 1
        assert await scalar_count(engine, notif_sql, eid=evt_arb.event_id) == 1
    finally:
        await engine.dispose()
        clear_trace_context()


@pytest.mark.asyncio
@pytest.mark.story("AD17-03")
async def test_outbox_duplicate_and_out_of_order_event_replay_preserves_monotonic_state(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify duplicate enqueue, causal relay order, and cold-worker late out-of-order replay."""
    async_url = isolated_worker_pg18_env.async_database_url
    engine = create_async_engine(async_url, pool_size=4, max_overflow=2)
    try:
        ws_id, _admin_id, run_id = await seed_resilience_run(
            async_url, engine, slug_suffix=f"order-{new_uuid7_str()[-6:]}", status="RUNNING"
        )
        uow = DbosSqlAlchemyUnitOfWork.from_engine(engine)
        outbox_repo = SqlDomainEventsOutboxRepository(uow)
        orch_repo = SqlOrchestrationRepository(uow)

        evt_step = StepCompleted.create(
            step_execution_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            step_key="step-1",
            cost_usd=0.20,
            trace_id=TRACE_ID,
        )
        evt_art = ArtifactProduced.create(
            snapshot_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            artifact_cas_key="cas/sha256/resilience",
            artifact_sha256="c" * 64,
            trace_id=TRACE_ID,
        )
        evt_step2 = StepCompleted.create(
            step_execution_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            step_key="step-2",
            cost_usd=0.10,
            trace_id=TRACE_ID,
        )
        evt_term = RunTerminated.create(
            run_id=run_id,
            workspace_id=ws_id,
            final_status="COMPLETED",
            total_cost_usd=0.30,
            trace_id=TRACE_ID,
        )

        # 1. Duplicate enqueue + reverse arrival order + identical timestamp tiebreak
        for evt in (evt_step, evt_step, evt_term, evt_step2, evt_art):
            await outbox_repo.enqueue_event(evt)

        t0 = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
        t_tie = t0 + timedelta(seconds=1)
        async with engine.begin() as conn:
            for eid, ts in (
                (evt_step.event_id, t0),
                (evt_art.event_id, t_tie),
                (evt_step2.event_id, t_tie),
                (evt_term.event_id, t0 + timedelta(seconds=2)),
            ):
                await conn.execute(
                    sa.text(
                        "UPDATE domain_events_outbox SET created_at = :ts "
                        "WHERE event_id = CAST(:eid AS uuid)"
                    ),
                    {"eid": eid, "ts": ts},
                )

        delivered_ids: list[str] = []
        bus = OutboxEventBus(
            audit_sink=SqlAuditLedgerService(engine=engine),
            notification_service=UnifiedNotificationAndClaimService(engine=engine),
        )

        async def _record_and_deliver(evt: DomainEvent) -> None:
            delivered_ids.append(evt.event_id)
            await bus.publish_idempotent_async(evt)

        relayed = await outbox_repo.claim_and_relay_pending_batch(
            batch_size=10, subscriber_fn=_record_and_deliver
        )
        assert relayed == 4
        expected_order = [
            evt_step.event_id,
            *sorted([evt_art.event_id, evt_step2.event_id]),
            evt_term.event_id,
        ]
        assert delivered_ids == expected_order
        assert [e.event_id for e in await outbox_repo.list_events_by_run(run_id)] == expected_order

        # 2. Late out-of-order replay on a cold worker after run reached terminal COMPLETED state
        await orch_repo.update_run_status(run_id, "COMPLETED")
        evt_arb = HumanArbitrationRequested.create(
            arbitration_id=new_uuid7_str(),
            run_id=run_id,
            workspace_id=ws_id,
            step_key="step-late-arb",
            options_count=2,
            trace_id=TRACE_ID,
        )
        await outbox_repo.enqueue_event(evt_arb)
        relayed_arb = await outbox_repo.claim_and_relay_pending_batch(
            batch_size=10, subscriber_fn=bus.publish_idempotent_async
        )
        assert relayed_arb == 1

        cold_bus = OutboxEventBus(
            audit_sink=SqlAuditLedgerService(engine=engine),
            notification_service=UnifiedNotificationAndClaimService(engine=engine),
        )
        for late_evt in (evt_arb, evt_step, evt_term):
            await cold_bus.publish_idempotent_async(late_evt)
        cold_relay = DramatiqOutboxRelay(engine=engine)
        assert await cold_relay.relay_sql_pending_batch(uow, batch_size=10) == 0
        assert await fetch_outbox_states(engine, run_id) == [("PUBLISHED", 1)] * 5

        ledger_counts = await group_counts(
            engine,
            "SELECT source_event_id::text, COUNT(*) FROM audit_ledger "
            "WHERE run_id = CAST(:rid AS uuid) GROUP BY source_event_id",
            rid=run_id,
        )
        expected_eids = (evt_step.event_id, evt_art.event_id, evt_step2.event_id, evt_term.event_id)
        assert ledger_counts == {eid: 1 for eid in expected_eids}
        notif_sql = (
            "SELECT COUNT(*) FROM task_notifications WHERE source_event_id = CAST(:eid AS uuid)"
        )
        assert await scalar_count(engine, notif_sql, eid=evt_arb.event_id) == 1
        assert await orch_repo.get_run_status(run_id) == "COMPLETED"
    finally:
        await engine.dispose()
        clear_trace_context()
