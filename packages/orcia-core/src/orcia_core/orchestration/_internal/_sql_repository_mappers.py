"""Row mappers for `SqlOrchestrationRepository` (`step_executions` & `blackboard_snapshots`)."""

from __future__ import annotations

import json
from typing import Any, cast

from orcia_core.blackboard.models import (
    BlackboardSnapshotEntity,
    SnapshotBranchStatus,
    StepExecutionEntity,
    StepExecutionStatus,
    StepMemlogEntry,
    WorkflowExecutionRegime,
    WorkflowStepType,
)


def _decode_memlogs(raw_memlog: Any) -> tuple[StepMemlogEntry, ...]:
    memlog_list = json.loads(raw_memlog) if isinstance(raw_memlog, str) else list(raw_memlog or [])
    return tuple(
        StepMemlogEntry(
            entry_id=str(m["entry_id"]),
            step_key=str(m["step_key"]),
            marker_type=m["marker_type"],
            summary=str(m["summary"]),
            details=str(m["details"]),
            source_uris=tuple(str(u) for u in m.get("source_uris", [])),
        )
        for m in memlog_list
    )


def row_to_step_entity(row: dict[str, Any]) -> StepExecutionEntity:
    """Convert a SQL mapping row into a `StepExecutionEntity`."""
    raw_draft = row["draft_artifact_jsonb"]
    draft = json.loads(raw_draft) if isinstance(raw_draft, str) else dict(raw_draft or {})
    raw_uris = row["hydrated_input_uris_jsonb"]
    uris_list = json.loads(raw_uris) if isinstance(raw_uris, str) else list(raw_uris or [])
    return StepExecutionEntity(
        id=str(row["id"]),
        step_execution_key=str(row["step_execution_key"]),
        run_id=str(row["run_id"]),
        step_key=str(row["step_key"]),
        step_index=int(row["step_index"]),
        step_type=cast(WorkflowStepType, str(row["step_type"])),
        execution_mode=cast(WorkflowExecutionRegime, str(row["execution_mode"])),
        status=cast(StepExecutionStatus, str(row["status"])),
        attempt_count=int(row["attempt_count"]),
        max_agent_retries=int(row["max_agent_retries"]),
        draft_artifact=draft,
        draft_cas_key=str(row["draft_cas_key"]) if row["draft_cas_key"] else None,
        step_memlog=_decode_memlogs(row["step_memlog_jsonb"]),
        hydrated_input_uris=tuple(str(u) for u in uris_list),
        child_run_id=str(row["child_run_id"]) if row["child_run_id"] else None,
        committed_snapshot_id=(
            str(row["committed_snapshot_id"]) if row["committed_snapshot_id"] else None
        ),
        cost_usd=float(row["cost_usd"]),
    )


def row_to_snapshot_entity(
    row: dict[str, Any], effective_status: SnapshotBranchStatus
) -> BlackboardSnapshotEntity:
    """Convert a SQL mapping row (supporting aliased `*_text` UUID cols) into a snapshot entity."""
    raw_payload = row["artifact_payload_jsonb"]
    payload = json.loads(raw_payload) if isinstance(raw_payload, str) else dict(raw_payload or {})
    raw_sup = row["superseded_snapshot_ids_jsonb"]
    sup_list = json.loads(raw_sup) if isinstance(raw_sup, str) else list(raw_sup or [])
    snap_id = row.get("id_text") if "id_text" in row else row["id"]
    run_id = row.get("run_id_text") if "run_id_text" in row else row["run_id"]
    step_exec_id = (
        row.get("step_execution_id_text")
        if "step_execution_id_text" in row
        else row["step_execution_id"]
    )
    parent_id = (
        row.get("parent_snapshot_id_text")
        if "parent_snapshot_id_text" in row
        else row["parent_snapshot_id"]
    )
    return BlackboardSnapshotEntity(
        id=str(snap_id),
        snapshot_key=str(row["snapshot_key"]),
        run_id=str(run_id),
        step_execution_id=str(step_exec_id),
        parent_snapshot_id=str(parent_id) if parent_id else None,
        step_key=str(row["step_key"]),
        branch_status=effective_status,
        artifact_payload=payload,
        artifact_cas_key=str(row["artifact_cas_key"]),
        artifact_sha256=str(row["artifact_sha256"]).strip(),
        memlog_summary=_decode_memlogs(row["memlog_summary_jsonb"]),
        superseded_snapshot_ids=tuple(str(s) for s in sup_list),
    )


__all__ = ["row_to_snapshot_entity", "row_to_step_entity"]
