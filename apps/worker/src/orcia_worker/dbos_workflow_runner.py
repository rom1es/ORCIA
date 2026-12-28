"""DBOS Transact Durable Step & Workflow Runner (`AD-2`, `C4`).

Provides deterministic DBOS Transact durable execution (`@DBOS.workflow()`, `@DBOS.step()`,
`SetWorkflowID`) with explicit caller actor provenance, locked idempotent step checks, and
public `DbosDurableWorkflowEngine.start_durable_run()` routing.
"""

from __future__ import annotations

import asyncio
import os
import threading
import weakref
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass

from dbos import DBOS, SetWorkflowID

from orcia_core.observability.logging import (
    TraceContext,
    bind_trace_context,
    ensure_logging_configured,
    get_logger,
)
from orcia_core.orchestration import (
    DbosDurableWorkflowEngine,
    DbosSqlAlchemyUnitOfWork,
    DurableWorkflowRunSummary,
    WorkflowOrchestrationSetupService,
)
from orcia_core.orchestration.dbos_engine_ports import (
    clear_run_state_waiter,
    register_run_state_waiter,
)
from orcia_core.permissions.models import UserIdentity

logger = get_logger("orcia.worker.dbos_workflow_runner")
ActorResolver = Callable[[str], UserIdentity]


@dataclass(frozen=True, slots=True)
class StepRunnerExecutionResult:
    """Result of an idempotent durable step runner execution."""

    run_id: str
    step_key: str
    snapshot_id: str | None
    already_committed: bool
    trace_id: str
    actor_user_id: str = ""


@dataclass(frozen=True, slots=True)
class _BoundStepRunnerRuntime:
    orchestration_service: WorkflowOrchestrationSetupService
    actor_resolver: ActorResolver


_STEP_RUNNER_RUNTIME: _BoundStepRunnerRuntime | None = None
_SYNC_LOCKS_GUARD = threading.Lock()
_SYNC_STEP_LOCKS: dict[tuple[str, str], tuple[threading.Lock, int]] = {}
_ASYNC_STEP_LOCKS: weakref.WeakKeyDictionary[
    asyncio.AbstractEventLoop, dict[tuple[str, str], tuple[asyncio.Lock, int]]
] = weakref.WeakKeyDictionary()


def bind_step_runner_runtime(
    *, orchestration_service: WorkflowOrchestrationSetupService, actor_resolver: ActorResolver
) -> None:
    """Explicitly bind worker orchestration service and actor resolver for DBOS step dispatch."""
    global _STEP_RUNNER_RUNTIME
    _STEP_RUNNER_RUNTIME = _BoundStepRunnerRuntime(orchestration_service, actor_resolver)


def unbind_step_runner_runtime() -> None:
    """Clear the bound worker step runner runtime."""
    global _STEP_RUNNER_RUNTIME
    _STEP_RUNNER_RUNTIME = None


def _require_step_runner_runtime() -> _BoundStepRunnerRuntime:
    if _STEP_RUNNER_RUNTIME is None:
        raise RuntimeError(
            "DBOS step runner runtime is not bound; call bind_step_runner_runtime() first."
        )
    return _STEP_RUNNER_RUNTIME


@contextmanager
def _sync_step_lock(run_id: str, step_key: str) -> Iterator[None]:
    key = (run_id, step_key)
    with _SYNC_LOCKS_GUARD:
        lock, refs = _SYNC_STEP_LOCKS.get(key, (threading.Lock(), 0))
        _SYNC_STEP_LOCKS[key] = (lock, refs + 1)
    try:
        with lock:
            yield
    finally:
        with _SYNC_LOCKS_GUARD:
            cur_lock, cur_refs = _SYNC_STEP_LOCKS[key]
            if cur_refs <= 1:
                _SYNC_STEP_LOCKS.pop(key, None)
            else:
                _SYNC_STEP_LOCKS[key] = (cur_lock, cur_refs - 1)


@asynccontextmanager
async def _async_step_lock(run_id: str, step_key: str) -> AsyncIterator[None]:
    bucket = _ASYNC_STEP_LOCKS.setdefault(asyncio.get_running_loop(), {})
    key = (run_id, step_key)
    lock, refs = bucket.get(key, (asyncio.Lock(), 0))
    bucket[key] = (lock, refs + 1)
    try:
        async with lock:
            yield
    finally:
        cur_lock, cur_refs = bucket[key]
        if cur_refs <= 1:
            bucket.pop(key, None)
        else:
            bucket[key] = (cur_lock, cur_refs - 1)


def _prepare_step_runner(
    *,
    trace_id: str,
    actor: UserIdentity | None,
    actor_user_id: str | None,
    actor_resolver: ActorResolver | None,
    orchestration_service: WorkflowOrchestrationSetupService | None,
) -> tuple[WorkflowOrchestrationSetupService, UserIdentity, TraceContext]:
    if orchestration_service is None:
        raise ValueError("orchestration_service is required for step runner execution.")
    cleaned_id = actor_user_id.strip() if actor_user_id is not None else ""
    if actor is not None:
        if cleaned_id and cleaned_id != actor.id:
            raise ValueError("actor_user_id does not match actor.id.")
        resolved = actor
    elif not cleaned_id:
        raise ValueError("Explicit caller actor provenance (actor or actor_user_id) is required.")
    elif actor_resolver is None:
        raise ValueError(
            "actor UserIdentity or actor_resolver is required when passing actor_user_id."
        )
    else:
        resolved = actor_resolver(cleaned_id)
        if resolved.id != cleaned_id:
            raise ValueError("resolved actor id does not match requested actor_user_id.")
    return orchestration_service, resolved, bind_trace_context(trace_id)


def execute_step_runner_job(
    *,
    run_id: str,
    step_key: str,
    trace_id: str,
    actor: UserIdentity | None = None,
    actor_user_id: str | None = None,
    actor_resolver: ActorResolver | None = None,
    commit_immediately: bool = True,
    simulated_divergence: str | None = None,
    orchestration_service: WorkflowOrchestrationSetupService | None = None,
) -> StepRunnerExecutionResult:
    """Execute idempotent step runner job without duplicating `blackboard_snapshots` rows."""
    svc, resolved_actor, ctx = _prepare_step_runner(
        trace_id=trace_id,
        actor=actor,
        actor_user_id=actor_user_id,
        actor_resolver=actor_resolver,
        orchestration_service=orchestration_service,
    )
    with _sync_step_lock(run_id, step_key):
        existing_snap = svc.engine.blackboard.get_active_step_snapshot(run_id, step_key)
        if existing_snap is not None and commit_immediately:
            logger.info(
                "worker.dbos_runner.idempotent_skip",
                run_id=run_id,
                step_key=step_key,
                snapshot_id=existing_snap.id,
                actor_user_id=resolved_actor.id,
                trace_id=ctx.trace_id,
            )
            return StepRunnerExecutionResult(
                run_id, step_key, existing_snap.id, True, ctx.trace_id, resolved_actor.id
            )
        _, snap = svc.engine.execute_step(
            resolved_actor,
            run_id=run_id,
            step_key=step_key,
            commit_immediately=commit_immediately,
            simulated_divergence=simulated_divergence,
        )
        snap_id = snap.id if snap is not None else None
        logger.info(
            "worker.dbos_runner.executed",
            run_id=run_id,
            step_key=step_key,
            snapshot_id=snap_id,
            already_committed=False,
            actor_user_id=resolved_actor.id,
            trace_id=ctx.trace_id,
        )
        return StepRunnerExecutionResult(
            run_id, step_key, snap_id, False, ctx.trace_id, resolved_actor.id
        )


async def execute_step_runner_job_async(
    *,
    run_id: str,
    step_key: str,
    trace_id: str,
    actor: UserIdentity | None = None,
    actor_user_id: str | None = None,
    actor_resolver: ActorResolver | None = None,
    commit_immediately: bool = True,
    simulated_divergence: str | None = None,
    orchestration_service: WorkflowOrchestrationSetupService | None = None,
) -> StepRunnerExecutionResult:
    """Async durable step runner job without blocking an active asyncio event loop."""
    svc, resolved_actor, ctx = _prepare_step_runner(
        trace_id=trace_id,
        actor=actor,
        actor_user_id=actor_user_id,
        actor_resolver=actor_resolver,
        orchestration_service=orchestration_service,
    )
    async with _async_step_lock(run_id, step_key):
        existing_snap = await asyncio.to_thread(
            svc.engine.blackboard.get_active_step_snapshot, run_id, step_key
        )
        if existing_snap is not None and commit_immediately:
            return StepRunnerExecutionResult(
                run_id, step_key, existing_snap.id, True, ctx.trace_id, resolved_actor.id
            )
        _, snap = await svc.engine.execute_step_async(
            resolved_actor,
            run_id=run_id,
            step_key=step_key,
            commit_immediately=commit_immediately,
            simulated_divergence=simulated_divergence,
        )
        return StepRunnerExecutionResult(
            run_id,
            step_key,
            snap.id if snap is not None else None,
            False,
            ctx.trace_id,
            resolved_actor.id,
        )


async def execute_durable_sql_workflow(
    uow: DbosSqlAlchemyUnitOfWork,
    *,
    run_id: str,
    run_key: str,
    workspace_id: str,
    workflow_def_id: str,
    initiated_by_user_id: str,
    step_keys: tuple[str, ...] = ("step-1", "step-2"),
    pause_on_step_key: str | None = None,
    system_database_url: str | None = None,
    application_database_url: str | None = None,
    trigger_id: str = "worker.durable_sql",
    idempotency_key: str | None = None,
    timeout_seconds: float = 30.0,
    durable_engine: DbosDurableWorkflowEngine | None = None,
) -> DurableWorkflowRunSummary:
    """Execute a durable PostgreSQL 18 + DBOS workflow via `engine.start_durable_run()`."""
    actor_uid = initiated_by_user_id.strip()
    if not actor_uid:
        raise ValueError("initiated_by_user_id is required for durable SQL workflow execution.")

    from orcia_core.orchestration import SqlOrchestrationRepository

    sql_repo = SqlOrchestrationRepository(uow)
    await sql_repo.upsert_workflow_run(
        run_id=run_id,
        run_key=run_key,
        workspace_id=workspace_id,
        workflow_def_id=workflow_def_id,
        parent_run_id=None,
        parent_step_execution_id=None,
        root_run_id=run_id,
        nesting_depth=0,
        execution_regime="INTERACTIVE_COACHING",
        criticality="STANDARD",
        trigger_id=None,
        trigger_idempotency_key=run_key,
        status="RUNNING",
        initiated_by_user_id=actor_uid,
        execution_identity_mode="passthrough",
        budget_max_usd=10.0,
    )

    owns_engine = False
    engine = durable_engine or DbosDurableWorkflowEngine.get_bound_runtime()
    if engine is None:
        app_url = application_database_url or uow.engine.url.render_as_string(hide_password=False)
        sys_url = system_database_url or app_url.replace("+asyncpg", "", 1)
        engine = DbosDurableWorkflowEngine(
            system_database_url=sys_url, application_database_url=app_url
        )
        await engine.launch(existing_engine=uow.engine)
        owns_engine = True

    waiter = register_run_state_waiter(run_id) if pause_on_step_key is not None else None
    try:
        handle = await engine.start_durable_run(
            trigger_id=trigger_id,
            idempotency_key=idempotency_key or run_key,
            run_id=run_id,
            steps=step_keys,
            pause_for_arbitration_after_step=pause_on_step_key,
            timeout_seconds=timeout_seconds,
        )
        if pause_on_step_key is None:
            return await asyncio.wait_for(handle.get_result(), timeout=timeout_seconds)
        assert waiter is not None
        await asyncio.wait_for(waiter.wait(), timeout=timeout_seconds)
        snaps = await sql_repo.list_snapshots(run_id)
        committed_ids = tuple(s.id for s in snaps if s.branch_status == "ACTIVE")
        status = await sql_repo.get_run_status(run_id) or "WAITING_FOR_HUMAN_ARBITRATION"
        return DurableWorkflowRunSummary(
            workflow_id=handle.workflow_id,
            run_id=run_id,
            final_status=status,
            committed_snapshot_ids=committed_ids,
        )
    finally:
        if waiter is not None:
            clear_run_state_waiter(run_id)
        if owns_engine:
            await engine.shutdown(dispose_engine=False)


@DBOS.step()
def _dbos_step_execution(
    run_id: str, step_key: str, trace_id: str, actor_user_id: str, commit_immediately: bool
) -> StepRunnerExecutionResult:
    runtime = _require_step_runner_runtime()
    return execute_step_runner_job(
        run_id=run_id,
        step_key=step_key,
        trace_id=trace_id,
        actor_user_id=actor_user_id,
        actor_resolver=runtime.actor_resolver,
        commit_immediately=commit_immediately,
        orchestration_service=runtime.orchestration_service,
    )


@DBOS.workflow()
def dbos_step_runner_workflow(
    run_id: str,
    step_key: str,
    trace_id: str,
    actor_user_id: str,
    commit_immediately: bool = True,
) -> StepRunnerExecutionResult:
    """Durable DBOS workflow executing a single step with checkpointing (`AD-2`, `C4`)."""
    ensure_logging_configured(service=os.environ.get("ORCIA_WORKER_ROLE", "worker"))
    return _dbos_step_execution(run_id, step_key, trace_id, actor_user_id, commit_immediately)


def dispatch_durable_step(
    *,
    run_id: str,
    step_key: str,
    trace_id: str,
    actor_user_id: str,
    commit_immediately: bool = True,
) -> StepRunnerExecutionResult:
    """Dispatch a step execution deduplicated via `SetWorkflowID` with explicit caller actor."""
    cleaned_actor_id = actor_user_id.strip()
    if not cleaned_actor_id:
        raise ValueError("Explicit caller actor_user_id is required for dispatch_durable_step.")
    with SetWorkflowID(f"step_runner:{run_id}:{step_key}"):
        return dbos_step_runner_workflow(
            run_id=run_id,
            step_key=step_key,
            trace_id=trace_id,
            actor_user_id=cleaned_actor_id,
            commit_immediately=commit_immediately,
        )


__all__ = [
    "ActorResolver",
    "StepRunnerExecutionResult",
    "bind_step_runner_runtime",
    "dbos_step_runner_workflow",
    "dispatch_durable_step",
    "execute_durable_sql_workflow",
    "execute_step_runner_job",
    "execute_step_runner_job_async",
    "unbind_step_runner_runtime",
]
