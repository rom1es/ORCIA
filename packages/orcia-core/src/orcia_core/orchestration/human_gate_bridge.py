"""Idempotent bridge connecting orchestration/worker HITL pauses to `AdaptiveHumanGateService`."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from orcia_core.blackboard.models import StepExecutionEntity
from orcia_core.gates import (
    AdaptiveHumanGateService,
    HumanGateEvaluationRecord,
    HumanGatePolicy,
    SqlGateEvaluationRepository,
)
from orcia_core.observability.logging import get_logger
from orcia_kernel.enums import DEFAULT_LOCALE

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncEngine

logger = get_logger("orcia.core.orchestration.human_gate_bridge")

HITL_WAITING_STATUSES: frozenset[str] = frozenset(
    {"WAITING_FOR_HUMAN_ANCHOR", "WAITING_FOR_HUMAN_ARBITRATION", "WAITING_FOR_HUMAN_GATE"}
)

_FALLBACK_TEXT_KEYS: tuple[str, ...] = (
    "artifact",
    "llm_output",
    "adr",
    "report",
    "arbitration_context_summary",
)


def _normalize_draft_artifact(draft_artifact: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize worker/arbitration draft payloads so chunk extraction reads real step content."""
    payload: dict[str, Any] = dict(draft_artifact or {})
    if any(bool(payload.get(key)) for key in ("sections", "content", "summary")):
        return payload
    for key in _FALLBACK_TEXT_KEYS:
        raw_val = payload.get(key)
        if isinstance(raw_val, str) and raw_val.strip():
            payload["content"] = raw_val
            payload["summary"] = raw_val
            return payload
        if isinstance(raw_val, dict) and raw_val:
            text = str(raw_val.get("content") or raw_val.get("summary") or raw_val)
            if text.strip():
                payload["content"] = text
                payload["summary"] = text
                return payload
    return payload


async def trigger_human_gate_for_waiting_step_async(
    *,
    workspace_id: str,
    run_id: str,
    step_exec: StepExecutionEntity,
    human_service: AdaptiveHumanGateService | None = None,
    db_engine: AsyncEngine | None = None,
    trigger_status: str | None = None,
    policy: HumanGatePolicy = "mandatory_full",
    trace_id: str | None = None,
    locale: str = DEFAULT_LOCALE,
) -> HumanGateEvaluationRecord | None:
    """Persist one active `PENDING_HUMAN_REVIEW` gate evaluation for a HITL-paused step (`AD-11`).

    Skips cleanly when neither `trigger_status` nor `step_exec.status` is a HITL waiting state,
    and deduplicates `PENDING_HUMAN_REVIEW` / `PASS` evaluations per `(run_id, step_execution_id)`.
    """
    if human_service is None and db_engine is None:
        raise ValueError("human_service or db_engine is required")

    effective_status = (trigger_status or "").strip() or (step_exec.status or "").strip()
    if effective_status not in HITL_WAITING_STATUSES:
        return None

    service = human_service
    if service is None:
        assert db_engine is not None
        service = AdaptiveHumanGateService(repository=SqlGateEvaluationRepository(db_engine))

    existing = await service.list_evaluations_async(workspace_id=workspace_id)
    for record in existing:
        if (
            record.run_id == run_id
            and record.step_execution_id == step_exec.id
            and record.status in ("PENDING_HUMAN_REVIEW", "PASS")
        ):
            return record

    artifact_payload = _normalize_draft_artifact(step_exec.draft_artifact)
    record = await service.evaluate_human_gate_async(
        workspace_id=workspace_id,
        run_id=run_id,
        step_execution_id=step_exec.id,
        step_key=step_exec.step_key,
        policy=policy,
        artifact_payload=artifact_payload,
        trace_id=trace_id,
        locale=locale,
    )
    logger.info(
        "orchestration.human_gate_bridge.triggered",
        workspace_id=workspace_id,
        run_id=run_id,
        step_execution_id=step_exec.id,
        step_key=step_exec.step_key,
        trigger_status=effective_status,
        gate_evaluation_id=record.id,
    )
    return record


__all__ = [
    "HITL_WAITING_STATUSES",
    "trigger_human_gate_for_waiting_step_async",
]
