"""Unit tests for S8 (`BL-11`): DBOS runner determinism and explicit actor provenance."""

from __future__ import annotations

import ast
import asyncio
import inspect
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from orcia_core.observability.logging import clear_trace_context
from orcia_core.orchestration import (
    build_default_orchestration_setup_service,
    register_default_step_executors,
)
from orcia_core.orchestration._internal import _dbos_workflow_defs as defs
from orcia_core.orchestration._internal.dbos_engine import DbosDurableWorkflowEngine
from orcia_core.permissions.models import UserIdentity
from orcia_core.testing.cassette_llm import DeterministicCassetteLLM
from orcia_worker import dbos_workflow_runner as runner

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER_PATH = REPO_ROOT / "apps/worker/src/orcia_worker/dbos_workflow_runner.py"
DEFS_PATH = (
    REPO_ROOT / "packages/orcia-core/src/orcia_core/orchestration/_internal/_dbos_workflow_defs.py"
)


@pytest.fixture(autouse=True)
def _clear_trace_context_after_test() -> Iterator[None]:
    """Ensure `execute_step_runner_job` trace bindings do not leak across unit tests."""
    try:
        yield
    finally:
        clear_trace_context()


def _explicit_actor(user_id: str = "0192c4e0-0000-7000-8000-000000000603") -> UserIdentity:
    return UserIdentity(
        id=user_id,
        email="alice.ops@example.test",
        display_name="Alice Operator",
        auth_mode="HYBRID",
        human_profile_archetype="TECH_LEAD",
        platform_role="TEAM_LEAD",
        primary_org_unit_id="0192c4e0-0000-7000-8000-000000000104",
    )


def test_runner_and_workflow_defs_static_determinism_hygiene() -> None:
    """Verify zero private engine mutation, default singleton, demo actor, or non-step DB I/O."""
    runner_src = RUNNER_PATH.read_text(encoding="utf-8")
    assert "build_default_orchestration_setup_service" not in runner_src
    assert "._uow" not in runner_src
    assert "._repository" not in runner_src
    assert "marc.lead@orcia.io" not in runner_src
    assert "TEAM_LEAD" not in runner_src

    defs_tree = ast.parse(DEFS_PATH.read_text(encoding="utf-8"))
    wf_node = next(
        node
        for node in defs_tree.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "_orcia_durable_run_workflow"
    )
    called_names: set[str] = set()
    for node in ast.walk(wf_node):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                called_names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                called_names.add(node.func.attr)

    forbidden_direct_calls = {
        "_require_bound_runtime",
        "get_run_status",
        "update_run_status",
        "get_run_execution_context_sql",
        "enqueue_outbox_event_sql",
    }
    assert called_names.isdisjoint(forbidden_direct_calls), (
        f"Direct DB calls found in workflow body: {called_names & forbidden_direct_calls}"
    )
    assert "_get_run_status_step" in called_names
    assert "_update_run_status_step" in called_names
    assert "_complete_run_and_emit_outbox_step" in called_names

    assert callable(inspect.unwrap(defs._get_run_status_step))
    assert callable(inspect.unwrap(defs._update_run_status_step))
    assert callable(inspect.unwrap(defs._complete_run_and_emit_outbox_step))


def test_single_engine_runtime_binding_and_contextvar_isolation() -> None:
    """Verify `bind_dbos_runtime` enforces a single active binding and cleans up cleanly."""
    saved_bindings = list(defs._RUNTIME_BINDINGS)
    saved_var = defs._BOUND_RUNTIME_VAR.get()
    defs._RUNTIME_BINDINGS.clear()
    defs._BOUND_RUNTIME_VAR.set(None)
    try:
        eng_a = DbosDurableWorkflowEngine(
            system_database_url="postgresql://localhost/a",
            application_database_url="postgresql+asyncpg://localhost/a",
        )
        eng_b = DbosDurableWorkflowEngine(
            system_database_url="postgresql://localhost/b",
            application_database_url="postgresql+asyncpg://localhost/b",
        )
        assert DbosDurableWorkflowEngine.get_bound_runtime() is None
        defs.bind_dbos_runtime(eng_a)
        assert DbosDurableWorkflowEngine.get_bound_runtime() is eng_a
        defs.bind_dbos_runtime(eng_b)
        assert [eng_b] == defs._RUNTIME_BINDINGS
        assert DbosDurableWorkflowEngine.get_bound_runtime() is eng_b
        defs.unbind_dbos_runtime(eng_b)
        assert DbosDurableWorkflowEngine.get_bound_runtime() is None
        assert defs.has_active_dbos_runtime_bindings() is False
        # Multiple manual entries in _RUNTIME_BINDINGS fail closed.
        defs._RUNTIME_BINDINGS.extend([eng_a, eng_b])
        with pytest.raises(RuntimeError, match="Multiple DBOS runtime bindings"):
            defs._require_bound_runtime()
    finally:
        defs._RUNTIME_BINDINGS.clear()
        defs._RUNTIME_BINDINGS.extend(saved_bindings)
        defs._BOUND_RUNTIME_VAR.set(saved_var)


def test_step_runner_actor_provenance_fail_closed_and_resolver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify missing/mismatched actors and missing orchestration_service fail closed."""
    register_default_step_executors(llm_gateway=DeterministicCassetteLLM())
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "1")
    svc = build_default_orchestration_setup_service()
    actor = _explicit_actor()
    run_id = svc.instantiate_workflow_run(
        actor,
        workflow_uri="orcia://workflows/claims-engineering-delivery",
        workspace_id="0192c4e0-0000-7000-8000-000000000201",
    ).id
    trace_id = "0123456789abcdef0123456789abcdef"

    with pytest.raises(ValueError, match="orchestration_service is required"):
        runner.execute_step_runner_job(
            run_id=run_id, step_key="frame-architecture-intent", trace_id=trace_id, actor=actor
        )
    with pytest.raises(ValueError, match="Explicit caller actor provenance"):
        runner.execute_step_runner_job(
            run_id=run_id,
            step_key="frame-architecture-intent",
            trace_id=trace_id,
            orchestration_service=svc,
        )
    with pytest.raises(ValueError, match="actor_resolver is required"):
        runner.execute_step_runner_job(
            run_id=run_id,
            step_key="frame-architecture-intent",
            trace_id=trace_id,
            actor_user_id=actor.id,
            orchestration_service=svc,
        )
    with pytest.raises(ValueError, match="does not match"):
        runner.execute_step_runner_job(
            run_id=run_id,
            step_key="frame-architecture-intent",
            trace_id=trace_id,
            actor=actor,
            actor_user_id="0192c4e0-0000-7000-8000-000000009999",
            orchestration_service=svc,
        )
    with pytest.raises(ValueError, match="resolved actor id"):
        runner.execute_step_runner_job(
            run_id=run_id,
            step_key="frame-architecture-intent",
            trace_id=trace_id,
            actor_user_id=actor.id,
            actor_resolver=lambda _uid: _explicit_actor("0192c4e0-0000-7000-8000-000000009999"),
            orchestration_service=svc,
        )

    res = runner.execute_step_runner_job(
        run_id=run_id,
        step_key="frame-architecture-intent",
        trace_id=trace_id,
        actor_user_id=actor.id,
        actor_resolver=lambda uid: actor if uid == actor.id else _explicit_actor("mismatch"),
        orchestration_service=svc,
    )
    assert res.already_committed is False
    assert res.actor_user_id == actor.id


@pytest.mark.asyncio
async def test_step_runner_concurrent_dedup_sync_and_async(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify per-(run_id, step_key) lock prevents TOCTOU duplicate execution."""
    register_default_step_executors(llm_gateway=DeterministicCassetteLLM())
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "1")
    svc = build_default_orchestration_setup_service()
    actor = _explicit_actor()
    trace_id = "0123456789abcdef0123456789abcdef"

    run_async = svc.instantiate_workflow_run(
        actor,
        workflow_uri="orcia://workflows/claims-engineering-delivery",
        workspace_id="0192c4e0-0000-7000-8000-000000000201",
    ).id
    async_results = await asyncio.gather(
        runner.execute_step_runner_job_async(
            run_id=run_async,
            step_key="frame-architecture-intent",
            trace_id=trace_id,
            actor=actor,
            orchestration_service=svc,
        ),
        runner.execute_step_runner_job_async(
            run_id=run_async,
            step_key="frame-architecture-intent",
            trace_id=trace_id,
            actor=actor,
            orchestration_service=svc,
        ),
    )
    assert sorted(r.already_committed for r in async_results) == [False, True]
    assert async_results[0].snapshot_id == async_results[1].snapshot_id
    assert all(r.actor_user_id == actor.id for r in async_results)

    run_sync = svc.instantiate_workflow_run(
        actor,
        workflow_uri="orcia://workflows/claims-engineering-delivery",
        workspace_id="0192c4e0-0000-7000-8000-000000000201",
    ).id
    with ThreadPoolExecutor(max_workers=2) as pool:
        futs = [
            pool.submit(
                runner.execute_step_runner_job,
                run_id=run_sync,
                step_key="frame-architecture-intent",
                trace_id=trace_id,
                actor=actor,
                orchestration_service=svc,
            )
            for _ in range(2)
        ]
        sync_results = [f.result(timeout=10.0) for f in futs]
    assert sorted(r.already_committed for r in sync_results) == [False, True]
    assert sync_results[0].snapshot_id == sync_results[1].snapshot_id


def test_dispatch_durable_step_requires_actor_and_bound_runtime() -> None:
    """Verify `dispatch_durable_step` fails closed without actor or bound runtime."""
    runner.unbind_step_runner_runtime()
    with pytest.raises(ValueError, match="Explicit caller actor_user_id"):
        runner.dispatch_durable_step(
            run_id="r1",
            step_key="s1",
            trace_id="0" * 32,
            actor_user_id="   ",
        )
    with pytest.raises(RuntimeError, match="step runner runtime is not bound"):
        runner._require_step_runner_runtime()


@pytest.mark.asyncio
async def test_execute_durable_sql_workflow_routes_via_start_durable_run() -> None:
    """Verify `execute_durable_sql_workflow` rejects blank actor and routes via public API."""
    with pytest.raises(ValueError, match="initiated_by_user_id is required"):
        await runner.execute_durable_sql_workflow(
            None,  # type: ignore[arg-type]
            run_id="0192c4e0-0000-7000-8000-000000000901",
            run_key="rk-blank",
            workspace_id="0192c4e0-0000-7000-8000-000000000201",
            workflow_def_id="0192c4e0-0000-7000-8000-000000000301",
            initiated_by_user_id="  ",
        )

    runner_tree = ast.parse(RUNNER_PATH.read_text(encoding="utf-8"))
    fn_node = next(
        node
        for node in runner_tree.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "execute_durable_sql_workflow"
    )
    called_attrs = {
        node.func.attr
        for node in ast.walk(fn_node)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert "start_durable_run" in called_attrs
    assert "persist_step_and_commit_snapshot" not in called_attrs
    assert "trigger_human_gate_for_waiting_step_async" not in called_attrs
