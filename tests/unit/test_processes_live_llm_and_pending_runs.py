"""Unit tests for Story 30.3 (`UX30-06`, `UX30-07`): live LLM guard & pending runs."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock, patch

import httpx
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from orcia_api.dependencies.core_and_lifespan import (
    _init_redis_and_sse,
    _resolve_default_llm_gateway,
    should_seed_test_personas_in_memory,
)
from orcia_api.dependencies.reflexive_execution import (
    _resolve_reflexive_session_maker,
    get_assistant_reflexive_runtime_service,
    get_vsm_v2_sql_store,
    get_workflows_v2_runs_sql_store,
    get_workflows_v2_sql_store,
)
from orcia_api.routers._workflows_pending_runs import (
    load_or_rehydrate_run_state,
    resolve_workflow_run_workspace_id,
)
from orcia_core.agents import GatewayReflexiveLlmAdapter
from orcia_core.agents.errors import ProcessModelNotConfiguredError
from orcia_core.ports.llm_port import (
    LlmCompletionResponse,
    LlmGatewayPort,
    LlmPromptRequest,
    compute_prompt_sha256,
)
from orcia_core.ports.reflexive_runtime_ports import ReflexiveTurnInput
from orcia_core.testing.cassette_llm import DeterministicCassetteLLM
from orcia_core.workflows import SqlWorkflowV2RunsStore


@dataclass
class _StubNonCassetteGateway(LlmGatewayPort):
    """Test double simulating a live non-cassette LLM gateway without fallback_cassette."""

    response_content: str
    is_cassette_adapter: bool = False

    async def complete(self, request: LlmPromptRequest) -> LlmCompletionResponse:
        return LlmCompletionResponse(
            content=self.response_content,
            model_family=request.model_family,
            model_id=request.model_id,
            prompt_sha256=compute_prompt_sha256(request),
            input_tokens=15,
            output_tokens=20,
            estimated_cost_usd=0.001,
            scenario_tag="LIVE_STUB",
        )


def _sample_turn(
    *,
    initial_resources: tuple[str, ...] = (),
    locale: str = "fr",
) -> ReflexiveTurnInput:
    return ReflexiveTurnInput(
        execution_id="exec-303-unit",
        actor_slug="redacteur-documentation-orcia",
        objective="Produire la note de synthèse",
        turn_index=1,
        max_turns=10,
        force_final=False,
        allow_sub_agent_delegation=False,
        available_delegate_agents=[],
        initial_resources=list(initial_resources),
        scratchpad=[],
        locale=locale,
    )


@pytest.mark.asyncio
async def test_gateway_reflexive_adapter_raises_when_no_gateway_or_empty_live_response() -> None:
    """Non-cassette mode never falls back to deterministic cassettes or capabilities.yaml."""
    no_gw_adapter = GatewayReflexiveLlmAdapter(None)
    with pytest.raises(ProcessModelNotConfiguredError) as exc_info:
        await no_gw_adapter.decide_next_turn(_sample_turn())
    assert (
        exc_info.value.error_code == "ERR_NO_ACTIVE_CHAT_MODEL_DETAIL"
        and exc_info.value.http_status == 422
    )
    with pytest.raises(ProcessModelNotConfiguredError):
        await GatewayReflexiveLlmAdapter(
            _StubNonCassetteGateway(response_content="   ")
        ).decide_next_turn(_sample_turn())


@pytest.mark.asyncio
async def test_gateway_reflexive_adapter_preserves_newlines_and_no_capabilities_fallback() -> None:
    """Keep newlines in live JSON/text; skip capabilities.yaml in cassette mode."""
    live_json = json.dumps(
        {
            "thought_text": "Ligne 1\nLigne 2",
            "action_kind": "final_answer",
            "final_markdown": "# Titre\n\n    indented()\n",
        },
        ensure_ascii=False,
    )
    live_adapter = GatewayReflexiveLlmAdapter(_StubNonCassetteGateway(response_content=live_json))
    decision = await live_adapter.decide_next_turn(_sample_turn())
    assert (
        decision.action_kind == "final_answer"
        and decision.final_markdown == "# Titre\n\n    indented()\n"
    )
    chunks = [chunk async for chunk in live_adapter.stream_turn_deltas(_sample_turn(), decision)]
    assert (
        "".join(c.thinking_delta for c in chunks) == "Ligne 1\nLigne 2"
        and "".join(c.answer_delta for c in chunks) == "# Titre\n\n    indented()\n"
    )
    cassette_decision = await GatewayReflexiveLlmAdapter(
        DeterministicCassetteLLM()
    ).decide_next_turn(_sample_turn(initial_resources=()))
    assert (
        cassette_decision.action_kind == "final_answer"
        and "capabilities.yaml" not in cassette_decision.final_markdown
        and not cassette_decision.resource_uri
    )


@pytest.mark.asyncio
async def test_sql_workflow_v2_runs_store_memory_filters_and_normalizes_statuses() -> None:
    """Memory-mode `SqlWorkflowV2RunsStore` filters pending vs completed and normalizes statuses."""
    store = SqlWorkflowV2RunsStore(session_maker=None)
    assert await store.list_pending_and_active_runs(workspace_ids=None) == []

    await store.upsert_run(
        run_id="run-pending-1",
        workspace_id="0195f000-0000-7000-8000-000000000101",
        workflow_id="wf-01-qualification-prd",
        workflow_slug="wf-01-qualification-prd",
        workflow_title="Qualification PRD",
        actor_slug="orchestrateur-produit",
        status="WAITING_FINAL_ANCHOR",
        reflexive_execution_id=None,
        state_payload={"run_id": "run-pending-1", "status": "WAITING_FINAL_ANCHOR"},
    )
    await store.upsert_run(
        run_id="run-completed-1",
        workspace_id="0195f000-0000-7000-8000-000000000101",
        workflow_id="wf-01-qualification-prd",
        workflow_slug="wf-01-qualification-prd",
        workflow_title="Qualification PRD",
        actor_slug="orchestrateur-produit",
        status="COMPLETED_APPROVED",
        reflexive_execution_id=None,
        state_payload={"run_id": "run-completed-1", "status": "COMPLETED_APPROVED"},
    )

    pending_only = await store.list_pending_and_active_runs(
        workspace_ids=("0195f000-0000-7000-8000-000000000101",),
        include_completed=False,
    )
    assert [r["run_id"] for r in pending_only] == ["run-pending-1"]
    assert pending_only[0]["is_pending"] is True

    with_completed = await store.list_pending_and_active_runs(
        workspace_ids=("0195f000-0000-7000-8000-000000000101",),
        include_completed=True,
    )
    assert [r["run_id"] for r in with_completed] == ["run-completed-1", "run-pending-1"]
    assert with_completed[0]["status"] == "COMPLETED"
    assert with_completed[0]["is_pending"] is False


def test_processes_live_mode_rejects_missing_llm_with_bilingual_rfc9457_and_empty_runs(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Reject `POST .../runs` with 422 when live mode has no configured LLM."""
    monkeypatch.delenv("ORCIA_USE_CASSETTE_LLM", raising=False)
    monkeypatch.delenv("ORCIA_LLM_GATEWAY", raising=False)
    monkeypatch.setenv("ORCIA_ENV_FILE", "/nonexistent/.env")
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")

    with TestClient(seeded_test_app) as client:
        empty_runs = client.get(
            "/api/v1/workflows/v2/runs",
            params={"workspace_id": "scope-global"},
        )
        assert empty_runs.status_code == 200
        assert empty_runs.json()["items"] == []
        assert empty_runs.json()["pending_count"] == 0

        fr_err = client.post(
            "/api/v1/workflows/v2/wf-01-qualification-prd/runs",
            headers={"Accept-Language": "fr"},
            json={"inputs": {"objective": "Qualification"}},
        )
        assert fr_err.status_code == 422
        assert fr_err.headers["content-type"].startswith("application/problem+json")
        fr_body = fr_err.json()
        assert fr_body["error_code"] == "ERR_NO_ACTIVE_CHAT_MODEL_DETAIL"
        assert "modèle" in fr_body["detail"].lower()

        en_err = client.post(
            "/api/v1/workflows/v2/wf-01-qualification-prd/runs",
            headers={"Accept-Language": "en"},
            json={"inputs": {"objective": "Qualification"}},
        )
        assert en_err.status_code == 422
        en_body = en_err.json()
        assert en_body["error_code"] == "ERR_NO_ACTIVE_CHAT_MODEL_DETAIL"
        assert "model" in en_body["detail"].lower()


@pytest.mark.asyncio
async def test_dependencies_and_pending_runs_edge_branches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cover gateway resolver modes, store upgrades, workspace ID normalization, & rehydration."""
    monkeypatch.delenv("ORCIA_USE_CASSETTE_LLM", raising=False)
    monkeypatch.setenv("ORCIA_LLM_GATEWAY", "cassette")
    assert getattr(_resolve_default_llm_gateway(), "is_cassette_adapter", False) is True

    monkeypatch.setenv("ORCIA_LLM_GATEWAY", "litellm_plugin")
    gw_plugin = _resolve_default_llm_gateway()
    assert gw_plugin is not None

    monkeypatch.setenv("ORCIA_FORCE_REAL_RUNTIME", "1")
    assert should_seed_test_personas_in_memory() is False
    monkeypatch.delenv("ORCIA_FORCE_REAL_RUNTIME", raising=False)
    monkeypatch.setenv("ORCIA_ENV", "e2e")
    assert should_seed_test_personas_in_memory() is False
    monkeypatch.setenv("ORCIA_ENV", "local")
    monkeypatch.setenv("ORCIA_SEED_TEST_PERSONAS", "1")
    assert should_seed_test_personas_in_memory() is True

    app = FastAPI()
    app.state.sse_broker = MagicMock()
    app.state.redis_client = object()
    _init_redis_and_sse(app)
    app.state.sse_broker.set_redis_client.assert_called_once()

    fake_req = SimpleNamespace(
        app=app,
        headers={"X-Orcia-Workspace-Id": "scope-ws-0195f000-0000-7000-8000-000000000111"},
    )
    assert (
        resolve_workflow_run_workspace_id(None, fake_req)  # type: ignore[arg-type]
        == "0195f000-0000-7000-8000-000000000111"
    )
    assert (
        resolve_workflow_run_workspace_id("scope-global", fake_req)  # type: ignore[arg-type]
        is None
    )

    # Store upgrades from session_maker=None -> non-None
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    fake_engine = object()
    with patch(
        "orcia_api.dependencies.reflexive_execution.get_or_create_shared_db_engine",
        return_value=fake_engine,
    ):
        req_obj: Request = SimpleNamespace(app=app)  # type: ignore[assignment]
        app.state.workflows_v2_sql_store = MagicMock(_session_maker=None)
        app.state.vsm_v2_sql_store = MagicMock(_session_maker=None)
        app.state.workflows_v2_runs_sql_store = MagicMock(_session_maker=None)
        assert get_workflows_v2_sql_store(req_obj)._strict_sql is True
        assert get_vsm_v2_sql_store(req_obj)._strict_sql is True
        assert get_workflows_v2_runs_sql_store(req_obj)._strict_sql is True
        assert _resolve_reflexive_session_maker(req_obj) is app.state.reflexive_session_maker

        app.state.llm_gateway = _resolve_default_llm_gateway()
        app.state.surgical_explorer_service = MagicMock()
        rt1 = get_assistant_reflexive_runtime_service(req_obj)
        rt2 = get_assistant_reflexive_runtime_service(req_obj)
        assert rt1 is rt2

    sql_runs = SqlWorkflowV2RunsStore(session_maker=None)
    await sql_runs.upsert_run(
        run_id="run-rehyd-1",
        workspace_id="0195f000-0000-7000-8000-000000000111",
        workflow_id="wf-01",
        workflow_slug="wf-01",
        workflow_title="WF 01",
        actor_slug="assistant",
        status="WAITING_FINAL_ANCHOR",
        reflexive_execution_id=None,
        state_payload={
            "run_id": "run-rehyd-1",
            "workflow_id": "wf-01",
            "workflow_slug": "wf-01",
            "workflow_version": "1.0.0",
            "execution_mode": "native_orcia",
            "status": "WAITING_FINAL_ANCHOR",
            "workspace_id": "0195f000-0000-7000-8000-000000000111",
        },
    )
    mem_runs: dict[str, Any] = {}
    restored, ws_id = await load_or_rehydrate_run_state(mem_runs, sql_runs, "run-rehyd-1")
    assert restored is not None and ws_id == "0195f000-0000-7000-8000-000000000111"

    @asynccontextmanager
    async def _broken_session_ctx() -> Any:
        raise RuntimeError("pg down")
        yield

    strict_store = SqlWorkflowV2RunsStore(
        session_maker=cast(Any, _broken_session_ctx), strict_sql=True
    )
    with pytest.raises(RuntimeError, match="pg down"):
        await strict_store.upsert_run(
            run_id="r-fail",
            workspace_id=None,
            workflow_id="wf",
            workflow_slug="wf",
            workflow_title="WF",
            actor_slug="a",
            status="RUNNING",
            reflexive_execution_id=None,
            state_payload={},
        )
    with pytest.raises(RuntimeError, match="pg down"):
        await strict_store.get_run("r-fail")


@pytest.mark.asyncio
async def test_workflows_v2_runs_activity_window_24h_and_7d_filter(
    seeded_test_app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `GET /api/v1/workflows/v2/runs` filters server-side by `window=24h|7d`."""
    from datetime import UTC, datetime, timedelta

    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    store = SqlWorkflowV2RunsStore(session_maker=None)
    now = datetime.now(UTC)

    app = seeded_test_app
    ws_id = app.state.auth_service.evaluator.workspaces[0].id
    for run_id, age, status in (
        ("run-recent-2h", timedelta(hours=2), "COMPLETED"),
        ("run-mid-3d", timedelta(days=3), "WAITING_FINAL_ANCHOR"),
        ("run-old-10d", timedelta(days=10), "COMPLETED"),
    ):
        await store.upsert_run(
            run_id=run_id,
            workspace_id=ws_id,
            workflow_id="wf-01",
            workflow_slug="wf-01",
            workflow_title=f"Title {run_id}",
            actor_slug="assistant",
            status=status,
            reflexive_execution_id=None,
            state_payload={"run_id": run_id, "status": status},
        )
        iso = (now - age).isoformat()
        store._memory_fallback[run_id]["created_at_iso"] = iso
        store._memory_fallback[run_id]["updated_at_iso"] = iso

    rows_24h = await store.list_pending_and_active_runs(
        workspace_ids=(ws_id,), include_completed=True, window="24h"
    )
    assert [r["run_id"] for r in rows_24h] == ["run-recent-2h"]
    rows_7d = await store.list_pending_and_active_runs(
        workspace_ids=(ws_id,), include_completed=True, window="7d"
    )
    assert [r["run_id"] for r in rows_7d] == ["run-mid-3d", "run-recent-2h"]

    app.state.workflows_v2_runs_sql_store = store
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        resp_24h = await client.get(
            "/api/v1/workflows/v2/runs",
            params={"workspace_id": "scope-global", "include_completed": "true", "window": "24h"},
        )
        assert resp_24h.status_code == 200 and resp_24h.json()["window"] == "24h"
        assert [item["run_id"] for item in resp_24h.json()["items"]] == ["run-recent-2h"]
        resp_7d = await client.get(
            "/api/v1/workflows/v2/runs",
            params={"workspace_id": "scope-global", "include_completed": "true", "window": "7d"},
        )
        assert resp_7d.status_code == 200 and [
            item["run_id"] for item in resp_7d.json()["items"]
        ] == ["run-mid-3d", "run-recent-2h"]
        assert (
            await client.get("/api/v1/workflows/v2/runs", params={"window": "30d"})
        ).status_code == 422


@pytest.mark.asyncio
async def test_s54_launch_metadata_validation_and_cancel_contract(
    seeded_test_app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify launch metadata, summary fields, cancel RFC 9457 matrix & HITL immutability."""
    from pydantic import ValidationError

    from orcia_connectors.bounded_workflow_models import (
        ProcessLaunchMetadataSpec,
        ProcessLaunchMilestoneSpec,
    )
    from orcia_core.workflows._internal._sql_workflow_v2_pending_query import (
        PENDING_ACTION_STATUSES,
    )

    assert "CANCELLED" not in PENDING_ACTION_STATUSES
    with pytest.raises(ValidationError, match="ERR_MILESTONE_AFTER_TARGET_DATE"):
        ProcessLaunchMetadataSpec(
            target_end_date="2026-12-10",
            step_milestones=[ProcessLaunchMilestoneSpec(node_id="s1", due_date="2026-12-15")],
        )
    with pytest.raises(ValidationError):
        ProcessLaunchMetadataSpec(target_end_date="2026-12-10", ticket_url="javascript:alert(1)")
    meta = ProcessLaunchMetadataSpec(
        instance_title="PRD Alpha",
        target_end_date="2026-12-20",
        ticket_url="https://jira.example/1",
    )
    assert meta.ticket_url == "https://jira.example/1"

    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    store = SqlWorkflowV2RunsStore(session_maker=None)
    ws_id = seeded_test_app.state.auth_service.evaluator.workspaces[0].id
    for rid, st, state_extra in (
        (
            "run-cancel-1",
            "WAITING_SUBSTEP_HITL",
            {
                "workflow_version": "2.0.0",
                "launch_metadata": meta.model_dump(),
                "sub_step_records": [
                    {
                        "sub_step_id": "s1",
                        "sub_step_name": "S1",
                        "iteration": 1,
                        "idempotency_key": "k1",
                        "status": "COMPLETED",
                    },
                    {
                        "sub_step_id": "s2",
                        "sub_step_name": "S2",
                        "iteration": 1,
                        "idempotency_key": "k2",
                        "status": "WAITING_CHECKPOINT",
                    },
                ],
            },
        ),
        ("run-done-1", "COMPLETED_APPROVED", {"workflow_version": "1.0.0"}),
    ):
        await store.upsert_run(
            run_id=rid,
            workspace_id=ws_id,
            workflow_id="wf-01",
            workflow_slug="wf-01",
            workflow_title="WF 01",
            actor_slug="assistant",
            status=st,
            reflexive_execution_id=None,
            state_payload={
                "run_id": rid,
                "workflow_id": "wf-01",
                "workflow_slug": "wf-01",
                "execution_mode": "native_orcia",
                "status": st,
                "workspace_id": ws_id,
                **state_extra,
            },
        )
    seeded_test_app.state.workflows_v2_runs_sql_store = store
    listed = await store.list_pending_and_active_runs(
        workspace_ids=(ws_id,), include_completed=False
    )
    assert (
        listed[0]["instance_title"] == "PRD Alpha"
        and listed[0]["completed_steps_count"] == 1
        and listed[0]["total_steps_count"] == 2
    )

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=seeded_test_app), base_url="http://testserver"
    ) as client:
        empty_tok = await client.post("/api/v1/runs/run-cancel-1/cancel", json={})
        assert (
            empty_tok.status_code == 422
            and empty_tok.json()["error_code"] == "ERR_CANCEL_CONFIRMATION_REQUIRED"
        )
        bad_tok = await client.post(
            "/api/v1/runs/run-cancel-1/cancel", json={"confirmation_token": "NOPE"}
        )
        assert (
            bad_tok.status_code == 422
            and bad_tok.json()["error_code"] == "ERR_CANCEL_CONFIRMATION_REQUIRED"
        )
        missing = await client.post(
            "/api/v1/runs/run-missing/cancel", json={"confirmation_token": "CANCEL"}
        )
        assert missing.status_code == 404 and missing.json()["error_code"] == "ERR_RUN_NOT_FOUND"
        term = await client.post(
            "/api/v1/runs/run-done-1/cancel", json={"confirmation_token": "ANNULER"}
        )
        assert term.status_code == 409 and term.json()["error_code"] == "ERR_RUN_ALREADY_TERMINAL"
        ok1 = await client.post(
            "/api/v1/runs/run-cancel-1/cancel",
            json={"confirmation_token": "ANNULER", "reason": "Scope changed"},
        )
        assert ok1.status_code == 200 and ok1.json()["run"]["status"] == "CANCELLED"
        assert ok1.json()["run"]["sub_step_records"][1]["status"] == "CANCELLED"
        assert (
            len([a for a in ok1.json()["run"]["audit_trail"] if a["event"] == "RUN_CANCELLED"]) == 1
        )
        ok2 = await client.post(
            "/api/v1/runs/run-cancel-1/cancel", json={"confirmation_token": "CANCEL"}
        )
        assert (
            ok2.status_code == 200
            and len([a for a in ok2.json()["run"]["audit_trail"] if a["event"] == "RUN_CANCELLED"])
            == 1
        )
        hitl = await client.post(
            "/api/v1/runs/run-cancel-1/hitl-signal", json={"action": "APPROVE"}
        )
        assert (
            hitl.status_code == 409 and hitl.json()["error_code"] == "ERR_RUN_CANCELLED_IMMUTABLE"
        )
    assert (
        await store.list_pending_and_active_runs(workspace_ids=(ws_id,), include_completed=False)
        == []
    )
