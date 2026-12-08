"""Unit tests for `GatewayReflexiveLlmAdapter`, `ReflexiveEventStreamBroker`, & Gate (`16.2`)."""

from __future__ import annotations

import asyncio
import json

import pytest

from orcia_connectors import (
    ConnectorReflexiveWriteGateAdapter,
    SurgicalContextExplorer,
    issue_broker_write_approval,
)
from orcia_core.agents import (
    GatewayReflexiveLlmAdapter,
    NonDeterministicReflexiveRuntime,
    ReflexiveEventStreamBroker,
    ReflexiveRuntimeConfig,
    SqlReflexiveSessionStore,
)
from orcia_core.agents.errors import PolicyDeniedError
from orcia_core.storage.claim_check import ClaimCheckStorageService
from orcia_core.testing.cassette_llm import CassetteEntry, DeterministicCassetteLLM


@pytest.mark.asyncio
async def test_gateway_reflexive_llm_adapter_cassette_and_write_gate_end_to_end() -> None:
    """Verify `GatewayReflexiveLlmAdapter` + `DeterministicCassetteLLM` + fallback Write Gate."""
    cassette = DeterministicCassetteLLM()
    adapter = GatewayReflexiveLlmAdapter(cassette)
    explorer = SurgicalContextExplorer()
    store = SqlReflexiveSessionStore(session_maker=None)
    broker = ReflexiveEventStreamBroker(redis_url=None)
    write_gate = ConnectorReflexiveWriteGateAdapter()
    claim_check = ClaimCheckStorageService()

    runtime = NonDeterministicReflexiveRuntime(
        llm_port=adapter,
        surgical_explorer=explorer,
        session_store=store,
        event_stream=broker,
        write_gate=write_gate,
        claim_check_storage=claim_check,
    )

    cfg = ReflexiveRuntimeConfig(
        effort_mode="approfondi",
        initial_resources=("docs/product/capabilities.yaml",),
        requested_write_preview={
            "connector_type": "mcp:unregistered",
            "action": "publish_note",
            "target_resource_uri": "catalog://docs/note-16-2",
            "action_summary": "Publier la note gouvernée",
            "payload": {"title": "Note 16.2"},
        },
    )
    exec_id, bg_task = runtime.start_background_execution(
        actor_slug="assistant-agent",
        objective="Documenter Story 16.2",
        config=cfg,
    )
    paused = await bg_task
    assert paused.execution_id == exec_id
    assert paused.status == "WAITING_WRITE_PREVIEW"
    assert paused.pending_write_preview is not None

    # Stream events while paused: terminates cleanly at `write_preview_requested`
    broker.sync_history_from_snapshot(
        exec_id,
        [ev.model_dump(mode="json") for ev in paused.trace_events],
    )
    paused_events = [ev async for ev in broker.subscribe_events(exec_id)]
    assert paused_events[-1]["kind"] == "write_preview_requested"

    # Mismatched preview_id must raise PolicyDeniedError
    approval = issue_broker_write_approval(
        preview=paused.pending_write_preview,
        approver_user_id="user-marc",
    )
    bad_approval = approval.model_copy(update={"preview_id": "wrong-preview-id"})
    with pytest.raises(PolicyDeniedError):
        await write_gate.execute_approved_write(
            preview=paused.pending_write_preview,
            approval=bad_approval,
        )

    # Valid approval resumes and completes with ClaimCheckPointer + full SSE stream
    completed = await runtime.resume_after_write_decision(
        exec_id,
        approved=True,
        approval=approval,
    )
    assert completed.status == "COMPLETED"
    assert len(write_gate.executed_writes) == 1
    assert completed.artifact_pointer is not None

    broker.sync_history_from_snapshot(
        exec_id,
        [ev.model_dump(mode="json") for ev in completed.trace_events],
    )
    all_events = [ev async for ev in broker.subscribe_events(exec_id)]
    assert all_events[-1]["kind"] == "loop_completed"


@pytest.mark.asyncio
async def test_gateway_reflexive_llm_adapter_parses_explicit_json_completion() -> None:
    """Verify `GatewayReflexiveLlmAdapter` parses JSON `ReflexiveTurnDecision` & keeps `\\n`."""
    json_payload = json.dumps(
        {
            "thought_text": "Analyse directe JSON.\nSeconde ligne.",
            "action_kind": "final_answer",
            "final_markdown": "## Réponse JSON\n\n    code_indente()\n",
        },
        ensure_ascii=False,
    )
    cassette = DeterministicCassetteLLM(
        entries={
            "json-agent": CassetteEntry(
                content=json_payload,
                input_tokens=40,
                output_tokens=60,
            )
        }
    )
    adapter = GatewayReflexiveLlmAdapter(cassette)
    runtime = NonDeterministicReflexiveRuntime(
        llm_port=adapter,
        surgical_explorer=SurgicalContextExplorer(),
        session_store=SqlReflexiveSessionStore(session_maker=None),
        event_stream=ReflexiveEventStreamBroker(redis_url=None),
        claim_check_storage=ClaimCheckStorageService(),
    )
    snap = await runtime.run_execution(
        actor_slug="json-agent",
        objective="Produire une réponse JSON directe",
        config=ReflexiveRuntimeConfig(),
    )
    assert snap.status == "COMPLETED"
    assert snap.tokens_used == 100
    assert "    code_indente()\n" in snap.final_markdown


@pytest.mark.asyncio
async def test_reflexive_event_stream_broker_live_dedup_and_multi_subscriber() -> None:
    """Verify `ReflexiveEventStreamBroker` live fan-out, dedup, non-last pause, and cleanup."""
    broker = ReflexiveEventStreamBroker(redis_url="   ")
    assert broker._redis_url is None
    assert await broker._load_redis_history("exec-empty") == []
    await broker._publish_to_redis("exec-empty", {"kind": "status_working"})

    # Snapshot sync ignores empty or shorter histories and preserves non-last pause events
    exec_buffered = "exec-buffered"
    broker.sync_history_from_snapshot(exec_buffered, [])
    assert exec_buffered not in broker._history_by_execution
    broker.sync_history_from_snapshot(
        exec_buffered,
        [
            {"kind": "write_preview_requested", "write_preview_id": "p-1"},
            {"event_id": "buf-2", "kind": "answer_token_delta", "delta_text": "Suite"},
            {"event_id": "buf-3", "kind": "loop_completed"},
        ],
    )
    broker.sync_history_from_snapshot(exec_buffered, [{"kind": "status_working"}])
    buffered_out = [ev async for ev in broker.subscribe_events(exec_buffered)]
    assert [ev["kind"] for ev in buffered_out] == [
        "write_preview_requested",
        "answer_token_delta",
        "loop_completed",
    ]

    # Live multi-subscriber fan-out with deduplication, no-id payload, and incremental cleanup
    exec_live = "exec-live"
    mutable_ev = {"event_id": "dup-1", "kind": "status_working"}
    await broker.publish_event(exec_live, mutable_ev)
    mutable_ev["kind"] = "mutated"
    assert broker._history_by_execution[exec_live][0]["kind"] == "status_working"

    sub1 = broker.subscribe_events(exec_live)
    sub2 = broker.subscribe_events(exec_live)
    first_1 = await anext(sub1)
    first_2 = await anext(sub2)
    assert first_1["event_id"] == "dup-1" and first_2["event_id"] == "dup-1"
    assert len(broker._subscribers[exec_live]) == 2

    # Duplicate event_id must be skipped by live loop, followed by un-ID'd delta and cancel
    await broker.publish_event(exec_live, {"event_id": "dup-1", "kind": "status_working"})
    await broker.publish_event(exec_live, {"kind": "thought_delta", "delta_text": "Step"})
    await broker.publish_event(exec_live, {"event_id": "end-1", "kind": "loop_cancelled"})

    sub1_rest = [ev async for ev in sub1]
    assert [ev["kind"] for ev in sub1_rest] == ["thought_delta", "loop_cancelled"]
    # sub2 is still active until drained
    assert len(broker._subscribers[exec_live]) == 1

    sub2_rest = [ev async for ev in sub2]
    assert [ev["kind"] for ev in sub2_rest] == ["thought_delta", "loop_cancelled"]
    assert exec_live not in broker._subscribers


@pytest.mark.asyncio
async def test_reflexive_event_stream_broker_timeout_breaks_and_cleans_subscribers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `TimeoutError` in live wait exits cleanly and removes subscriber queue."""
    broker = ReflexiveEventStreamBroker(redis_url=None)

    async def _timeout_wait_for(coro: object, timeout: float) -> object:
        close = getattr(coro, "close", None)
        if callable(close):
            close()
        raise TimeoutError

    monkeypatch.setattr(asyncio, "wait_for", _timeout_wait_for)
    events = [ev async for ev in broker.subscribe_events("exec-timeout")]
    assert events == []
    assert "exec-timeout" not in broker._subscribers
