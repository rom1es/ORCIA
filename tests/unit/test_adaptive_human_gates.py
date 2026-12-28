"""Unit & API contract tests for Story 4.3: Adaptive Human Gates & Chunked Validation."""

from __future__ import annotations

import asyncio
import importlib
import importlib.util
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.requests import Request

from orcia_api.dependencies import get_bootstrap_service
from orcia_api.routers.orchestration_sql_wiring import (
    sync_arbitration_request_to_sql,
    sync_instantiated_run_to_sql,
    sync_step_execution_and_snapshot_to_sql,
)
from orcia_core.blackboard.models import StepExecutionEntity
from orcia_core.gates import (
    AdaptiveHumanGateService,
    HumanGateNotFoundError,
    RubberStampingGuardTriggeredError,
    UnapprovedChunksRemainingError,
    compute_sampling_bucket,
)
from orcia_core.orchestration import (
    ArbitrationOptionItem,
    HumanArbitrationRequestEntity,
    build_default_orchestration_setup_service,
    trigger_human_gate_for_waiting_step_async,
)
from orcia_core.permissions import build_default_auth_and_org_service
from orcia_kernel.ids import new_uuid7_str


def test_adaptive_human_gate_policies_auto_pass_and_exceptions() -> None:
    """Verify `risk_or_exception_based`, `mandatory_full`, and `sampling` policies (`AD-11`)."""
    service = AdaptiveHumanGateService()

    # 1. risk_or_exception_based auto-passes when all 5 conditions hold
    auto_eval = service.evaluate_human_gate(
        workspace_id="ws-1",
        run_id="run-1",
        step_execution_id="step-1",
        step_key="step-spec",
        policy="risk_or_exception_based",
        artifact_payload={
            "sections": [{"chunk_key": "s1", "title": "Intro", "content": "Conforme aux axiomes."}]
        },
        deterministic_status="PASS",
        agentic_score=0.91,
        ontology_conflicts=0,
        stale_warnings=0,
    )
    assert auto_eval.status == "PASS"
    assert auto_eval.auto_passed is True
    assert auto_eval.outbox_event_id is not None
    assert all(c.status == "APPROVED" for c in auto_eval.chunks)

    # 2. risk_or_exception_based requires human review if human_authored_required=True
    human_req_eval = service.evaluate_human_gate(
        workspace_id="ws-1",
        run_id="run-1",
        step_execution_id="step-2",
        step_key="step-anchor",
        policy="risk_or_exception_based",
        artifact_payload={
            "sections": [
                {
                    "chunk_key": "s1",
                    "title": "Ancre Humaine",
                    "content": "Décision d'architecture critique.",
                    "human_authored_required": True,
                }
            ]
        },
        deterministic_status="PASS",
        agentic_score=0.95,
        ontology_conflicts=0,
        stale_warnings=0,
    )
    assert human_req_eval.status == "PENDING_HUMAN_REVIEW"
    assert human_req_eval.auto_passed is False

    # 3. mandatory_full always requires human review even when score is 0.99
    mandatory_eval = service.evaluate_human_gate(
        workspace_id="ws-1",
        run_id="run-1",
        step_execution_id="step-3",
        step_key="step-mandatory",
        policy="mandatory_full",
        artifact_payload={"content": "## Section A\nTexte A\n## Section B\nTexte B"},
        deterministic_status="PASS",
        agentic_score=0.99,
    )
    assert mandatory_eval.status == "PENDING_HUMAN_REVIEW"
    assert len(mandatory_eval.chunks) == 2

    # 4. sampling policy uses deterministic bucket or explicit override
    bucket = compute_sampling_bucket("run-1", "step-4")
    assert 0 <= bucket < 100
    sampled_hit = service.evaluate_human_gate(
        workspace_id="ws-1",
        run_id="run-1",
        step_execution_id="step-4",
        step_key="step-sampled",
        policy="sampling",
        artifact_payload={"content": "Section unique"},
        sampling_override=True,
    )
    assert sampled_hit.status == "PENDING_HUMAN_REVIEW"


def test_chunked_validation_and_anti_rubber_stamping_guard() -> None:
    """Verify chunk decisions (`APPROVE`, `CO_EDIT`, `CHALLENGE`) & <15s guard on >1,000 words."""
    service = AdaptiveHumanGateService()
    large_text_1 = " ".join(["architecture"] * 600)
    large_text_2 = " ".join(["securite"] * 600)

    record = service.evaluate_human_gate(
        workspace_id="ws-1",
        run_id="run-2",
        step_execution_id="step-large",
        step_key="step-arch",
        policy="mandatory_full",
        artifact_payload={
            "sections": [
                {"chunk_key": "sec-1", "title": "1. Architecture", "content": large_text_1},
                {"chunk_key": "sec-2", "title": "2. Sécurité", "content": large_text_2},
            ]
        },
    )
    assert record.total_word_count == 1200

    # Attempting to finalize while chunks are PENDING fails with UnapprovedChunksRemainingError
    with pytest.raises(UnapprovedChunksRemainingError):
        service.finalize_human_gate(
            record.id,
            reviewer_user_id="user-helene",
            review_duration_ms=20000,
        )

    # Approve chunk 1 and co-edit chunk 2 (creates SHA-256 signature)
    c1 = service.decide_chunk(record.id, "sec-1", action="APPROVE", reviewer_user_id="user-helene")
    assert c1.status == "APPROVED"

    c2 = service.decide_chunk(
        record.id,
        "sec-2",
        action="CO_EDIT",
        reviewer_user_id="user-helene",
        co_edited_content=large_text_2 + " amendé par Hélène",
    )
    assert c2.status == "CO_EDITED"
    assert c2.human_anchor_signature_id is not None
    assert c2.human_anchor_sha256 is not None

    # Still blocked until Block 4 (Retained Hypotheses) is inspected
    with pytest.raises(UnapprovedChunksRemainingError):
        service.finalize_human_gate(
            record.id,
            reviewer_user_id="user-helene",
            review_duration_ms=20000,
        )

    service.inspect_briefing_hypotheses(record.id, reviewer_user_id="user-helene")

    # Fast approval (< 15 000 ms on > 1 000 words) without explicit confirmation triggers guard
    with pytest.raises(RubberStampingGuardTriggeredError):
        service.finalize_human_gate(
            record.id,
            reviewer_user_id="user-helene",
            review_duration_ms=4200,
            explicit_hypotheses_confirmation=False,
        )

    # Confirming hypotheses explicitly allows finalization and records fast_approval_warning=True
    finalized = service.finalize_human_gate(
        record.id,
        reviewer_user_id="user-helene",
        review_duration_ms=4200,
        explicit_hypotheses_confirmation=True,
    )
    assert finalized.status == "PASS"
    assert finalized.fast_approval_warning is True
    assert finalized.outbox_event_id is not None

    with pytest.raises(HumanGateNotFoundError):
        service.get_evaluation("non-existent-gate")


def test_api_human_gates_endpoints_and_alembic_0018(seeded_test_app: FastAPI) -> None:
    """Verify FastAPI Human Gate endpoints, observer guard (`HTTP 403`), and migration 0018."""
    app = seeded_test_app
    client = TestClient(app)
    ws_id = "0192c4e0-0000-7000-8000-000000000201"
    other_ws_id = "0192c4e0-0000-7000-8000-000000000202"
    words_600 = " ".join(["validation"] * 600)

    inst_resp = client.post(
        "/api/v1/orchestration/runs/instantiate?persona_key=marc",
        json={
            "workflow_uri": "orcia://workflows/claims-engineering-delivery",
            "workspace_id": ws_id,
        },
    )
    assert inst_resp.status_code == 200, inst_resp.text
    run_id = inst_resp.json()["run"]["id"]
    bb_resp = client.get(f"/api/v1/orchestration/runs/{run_id}/blackboard?persona_key=marc")
    assert bb_resp.status_code == 200, bb_resp.text
    step_execution_id = bb_resp.json()["step_executions"][0]["id"]
    step_key = bb_resp.json()["step_executions"][0]["step_key"]

    unknown_run_resp = client.post(
        "/api/v1/gates/human/evaluate?persona_key=marc",
        json={
            "workspace_id": ws_id,
            "run_id": "run-api-4-3",
            "step_execution_id": "step-api-4-3",
            "step_key": step_key,
            "policy": "mandatory_full",
            "artifact_payload": {"summary": "unknown run"},
        },
    )
    assert unknown_run_resp.status_code == 404
    assert unknown_run_resp.json()["error_code"] == "ERR_RESOURCE_NOT_FOUND"

    missing_step_resp = client.post(
        "/api/v1/gates/human/evaluate?persona_key=marc",
        json={
            "workspace_id": ws_id,
            "run_id": run_id,
            "step_execution_id": new_uuid7_str(),
            "step_key": step_key,
            "policy": "mandatory_full",
            "artifact_payload": {"summary": "missing step"},
        },
    )
    assert missing_step_resp.status_code == 404

    cross_ws_resp = client.post(
        "/api/v1/gates/human/evaluate?persona_key=marc",
        json={
            "workspace_id": other_ws_id,
            "run_id": run_id,
            "step_execution_id": step_execution_id,
            "step_key": step_key,
            "policy": "mandatory_full",
            "artifact_payload": {"summary": "cross workspace"},
        },
    )
    assert cross_ws_resp.status_code == 403
    assert cross_ws_resp.json()["error_code"] == "ERR_SCOPE_ACCESS_DENIED"

    eval_resp = client.post(
        "/api/v1/gates/human/evaluate?persona_key=marc",
        json={
            "workspace_id": ws_id,
            "run_id": run_id,
            "step_execution_id": step_execution_id,
            "step_key": step_key,
            "policy": "mandatory_full",
            "artifact_payload": {
                "sections": [
                    {"chunk_key": "c1", "title": "Section 1", "content": words_600},
                    {"chunk_key": "c2", "title": "Section 2", "content": words_600},
                ]
            },
        },
    )
    assert eval_resp.status_code == 200, eval_resp.text
    gate_id = eval_resp.json()["evaluation"]["id"]

    # Unapproved chunks -> HTTP 422 ERR_UNAPPROVED_CHUNKS_REMAINING
    unapproved_resp = client.post(
        f"/api/v1/gates/human/{gate_id}/finalize?persona_key=marc",
        json={"review_duration_ms": 20000},
    )
    assert unapproved_resp.status_code == 422
    assert unapproved_resp.json()["error_code"] == "ERR_UNAPPROVED_CHUNKS_REMAINING"

    # Decide chunks & inspect hypotheses
    assert (
        client.post(
            f"/api/v1/gates/human/{gate_id}/chunks/c1/decide?persona_key=marc",
            json={"action": "APPROVE"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/gates/human/{gate_id}/chunks/c2/decide?persona_key=marc",
            json={"action": "CO_EDIT", "co_edited_content": words_600 + " signé"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/gates/human/{gate_id}/inspect-hypotheses?persona_key=marc"
        ).status_code
        == 200
    )

    # < 15s on > 1,000 words without confirmation -> 422 ERR_RUBBER_STAMPING_GUARD_TRIGGERED
    guard_resp = client.post(
        f"/api/v1/gates/human/{gate_id}/finalize?persona_key=marc",
        json={"review_duration_ms": 5000, "explicit_hypotheses_confirmation": False},
    )
    assert guard_resp.status_code == 422
    assert guard_resp.json()["error_code"] == "ERR_RUBBER_STAMPING_GUARD_TRIGGERED"

    # With explicit confirmation -> HTTP 200 PASS + fast_approval_warning=True
    pass_resp = client.post(
        f"/api/v1/gates/human/{gate_id}/finalize?persona_key=marc",
        json={"review_duration_ms": 5000, "explicit_hypotheses_confirmation": True},
    )
    assert pass_resp.status_code == 200
    assert pass_resp.json()["evaluation"]["status"] == "PASS"
    assert pass_resp.json()["evaluation"]["fast_approval_warning"] is True

    list_resp = client.get(f"/api/v1/gates/human/evaluations?workspace_id={ws_id}&persona_key=marc")
    assert list_resp.status_code == 200
    assert len(list_resp.json()["evaluations"]) >= 1
    assert list_resp.json()["evaluations"][-1]["id"] == gate_id

    # READ_ONLY_OBSERVER blocked with HTTP 403 ERR_OBSERVER_MODE_READ_ONLY
    obs_resp = client.post(
        f"/api/v1/gates/human/{gate_id}/finalize?persona_key=claire",
        json={"review_duration_ms": 20000, "explicit_hypotheses_confirmation": True},
    )
    assert obs_resp.status_code == 403
    assert obs_resp.json()["error_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

    # Verify squashed Alembic baseline migration 0001_initial_schema.py upgrade() and downgrade()
    mig_path = Path("infra/migrations/versions/0001_initial_schema.py")
    spec = importlib.util.spec_from_file_location("mig_0001_initial", mig_path)
    assert spec is not None and spec.loader is not None
    mig_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig_mod)

    baseline_pkg: Any = importlib.import_module("baseline")

    assert mig_mod.revision == "0001_initial_schema"
    assert mig_mod.down_revision is None
    mock_op = MagicMock()
    orig_op = baseline_pkg.op
    baseline_pkg.op = mock_op
    try:
        mig_mod.upgrade()
        upgrade_sql = "\n".join(str(call[0][0]) for call in mock_op.execute.call_args_list)
        assert "CREATE TABLE public.chunk_approvals" in upgrade_sql
        mock_op.reset_mock()
        mig_mod.downgrade()
        downgrade_sql = "\n".join(str(call[0][0]) for call in mock_op.execute.call_args_list)
        assert "DROP TABLE IF EXISTS public.chunk_approvals" in downgrade_sql
    finally:
        baseline_pkg.op = orig_op


def test_hitl_bridge_triggers_idempotently_and_independently_of_uow() -> None:
    """Verify `trigger_human_gate_for_waiting_step_async` and SQL wiring when `uow is None`."""
    ws_id = "0192c4e0-0000-7000-8000-000000000201"
    run_id = new_uuid7_str()
    step_anchor_id = new_uuid7_str()
    step_arb_id = new_uuid7_str()
    human_service = AdaptiveHumanGateService()

    pending_step = StepExecutionEntity(
        id=new_uuid7_str(),
        step_execution_key=f"sek-{run_id[-6:]}-pending",
        run_id=run_id,
        step_key="step-pending",
        step_index=0,
        step_type="AGENT",
        execution_mode="INTERACTIVE_COACHING",
        status="PENDING",
    )
    skipped = asyncio.run(
        trigger_human_gate_for_waiting_step_async(
            workspace_id=ws_id,
            run_id=run_id,
            step_exec=pending_step,
            human_service=human_service,
        )
    )
    assert skipped is None
    assert human_service.list_evaluations(workspace_id=ws_id) == []

    anchor_step = StepExecutionEntity(
        id=step_anchor_id,
        step_execution_key=f"sek-{run_id[-6:]}-anchor",
        run_id=run_id,
        step_key="frame-architecture-intent",
        step_index=0,
        step_type="AGENT",
        execution_mode="INTERACTIVE_COACHING",
        status="WAITING_FOR_HUMAN_ANCHOR",
        draft_artifact={"summary": "Real step draft waiting for anchor"},
    )
    first_rec = asyncio.run(
        trigger_human_gate_for_waiting_step_async(
            workspace_id=ws_id,
            run_id=run_id,
            step_exec=anchor_step,
            human_service=human_service,
        )
    )
    second_rec = asyncio.run(
        trigger_human_gate_for_waiting_step_async(
            workspace_id=ws_id,
            run_id=run_id,
            step_exec=anchor_step,
            human_service=human_service,
        )
    )
    assert first_rec is not None
    assert second_rec is not None
    assert first_rec.id == second_rec.id
    assert first_rec.status == "PENDING_HUMAN_REVIEW"
    assert len(human_service.list_evaluations(workspace_id=ws_id)) == 1

    # API SQL wiring invokes the HITL bridge even when `uow is None`
    app = FastAPI()
    req = Request({"type": "http", "path": "/api/v1/orchestration/runs", "app": app, "headers": []})
    marc = build_default_auth_and_org_service().resolve_user(persona_key="marc")
    orch_svc = build_default_orchestration_setup_service()
    run = orch_svc.instantiate_workflow_run(
        marc,
        workflow_uri="orcia://workflows/claims-engineering-delivery",
        workspace_id=ws_id,
    )
    anchor_step_uow = StepExecutionEntity(
        id=new_uuid7_str(),
        step_execution_key=f"sek-{run.id[-6:]}-anchor",
        run_id=run.id,
        step_key="frame-architecture-intent",
        step_index=0,
        step_type="AGENT",
        execution_mode="INTERACTIVE_COACHING",
        status="WAITING_FOR_HUMAN_ANCHOR",
        draft_artifact={"summary": "Real step draft waiting for anchor"},
    )
    arb_step = StepExecutionEntity(
        id=step_arb_id,
        step_execution_key=f"sek-{run.id[-6:]}-arb",
        run_id=run.id,
        step_key="step-arbitration",
        step_index=1,
        step_type="AGENT",
        execution_mode="INTERACTIVE_COACHING",
        status="WAITING_FOR_HUMAN_ARBITRATION",
        draft_artifact={"content": "## Arbitration\nReal draft content for human gate."},
    )
    asyncio.run(
        sync_instantiated_run_to_sql(req, run, initial_steps=(anchor_step_uow, pending_step))
    )
    asyncio.run(
        sync_step_execution_and_snapshot_to_sql(
            req,
            run=run,
            step_exec=arb_step,
            snapshot=None,
            trace_id="0" * 32,
        )
    )
    wired_evals = [
        e
        for e in get_bootstrap_service(req).gate_service.human_service.list_evaluations(
            workspace_id=ws_id
        )
        if e.run_id == run.id
    ]
    assert len(wired_evals) == 2
    assert {e.step_execution_id for e in wired_evals} == {anchor_step_uow.id, step_arb_id}
    assert all(e.status == "PENDING_HUMAN_REVIEW" for e in wired_evals)

    # Rejects (None, None) for human_service and db_engine
    with pytest.raises(ValueError, match="human_service or db_engine is required"):
        asyncio.run(
            trigger_human_gate_for_waiting_step_async(
                workspace_id=ws_id,
                run_id=run_id,
                step_exec=anchor_step,
            )
        )

    # Whitespace-only trigger_status falls back to step_exec.status (WAITING_FOR_HUMAN_GATE)
    gate_wait_step = StepExecutionEntity(
        id=new_uuid7_str(),
        step_execution_key=f"sek-{run_id[-6:]}-gate",
        run_id=run_id,
        step_key="step-gate-wait",
        step_index=2,
        step_type="AGENT",
        execution_mode="INTERACTIVE_COACHING",
        status="WAITING_FOR_HUMAN_GATE",
        draft_artifact={"artifact": "Normalized artifact payload for human review"},
    )
    fallback_rec = asyncio.run(
        trigger_human_gate_for_waiting_step_async(
            workspace_id=ws_id,
            run_id=run_id,
            step_exec=gate_wait_step,
            human_service=human_service,
            trigger_status="   ",
        )
    )
    assert fallback_rec is not None
    assert fallback_rec.status == "PENDING_HUMAN_REVIEW"
    assert "Normalized artifact payload" in fallback_rec.chunks[0].content_markdown

    # Deduplicates DBOS replay even after gate has already transitioned to PASS
    human_service.inspect_briefing_hypotheses(fallback_rec.id, reviewer_user_id="marc")
    human_service.decide_chunk(
        fallback_rec.id,
        fallback_rec.chunks[0].chunk_key,
        action="APPROVE",
        reviewer_user_id="marc",
    )
    passed_rec = human_service.finalize_human_gate(
        fallback_rec.id,
        reviewer_user_id="marc",
        review_duration_ms=20000,
    )
    assert passed_rec.status == "PASS"
    replayed_rec = asyncio.run(
        trigger_human_gate_for_waiting_step_async(
            workspace_id=ws_id,
            run_id=run_id,
            step_exec=gate_wait_step,
            human_service=human_service,
        )
    )
    assert replayed_rec is not None
    assert replayed_rec.id == passed_rec.id
    assert replayed_rec.status == "PASS"

    # sync_arbitration_request_to_sql triggers PENDING_HUMAN_REVIEW with arbitration_context_summary
    arb_req_step = StepExecutionEntity(
        id=new_uuid7_str(),
        step_execution_key=f"sek-{run.id[-6:]}-arb-req",
        run_id=run.id,
        step_key="step-arb-req",
        step_index=2,
        step_type="AGENT",
        execution_mode="INTERACTIVE_COACHING",
        status="WAITING_FOR_HUMAN_ARBITRATION",
        draft_artifact={"arbitration_context_summary": "Arbitration between 15m and 48h"},
    )
    arb_entity = HumanArbitrationRequestEntity(
        id=new_uuid7_str(),
        arbitration_key=f"arb-{run.id[-6:]}",
        workspace_id=ws_id,
        run_id=run.id,
        step_execution_id=arb_req_step.id,
        step_key=arb_req_step.step_key,
        tie_break_policy="PAUSE_AND_ESCALATE",
        status="PENDING",
        question_title="Window choice",
        context_summary="Arbitration between 15m and 48h",
        options_matrix=(
            ArbitrationOptionItem(
                option_key="OPT_A",
                title="15m",
                pros=("Compliant",),
                cons=("Tight",),
                si_impact="Low",
                finops_impact="0.01 USD",
                recommended=True,
            ),
        ),
    )
    asyncio.run(
        sync_arbitration_request_to_sql(
            req,
            run=run,
            arb=arb_entity,
            step_exec=arb_req_step,
            trace_id="0" * 32,
        )
    )
    arb_evals = [
        e
        for e in get_bootstrap_service(req).gate_service.human_service.list_evaluations(
            workspace_id=ws_id
        )
        if e.run_id == run.id and e.step_execution_id == arb_req_step.id
    ]
    assert len(arb_evals) == 1
    assert arb_evals[0].status == "PENDING_HUMAN_REVIEW"
    assert "Arbitration between 15m and 48h" in arb_evals[0].chunks[0].content_markdown
