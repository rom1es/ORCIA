"""PATCH `/api/v1/runs/{run_id}/metadata` handler (`ADR §2.2`, `§4.2`, Story `S5.5`)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from urllib.parse import urlparse

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from orcia_api.routers._finops_scope_guards import resolve_finops_read_scope
from orcia_api.routers._workflows_helpers import enforce_not_observer, load_workflows_store
from orcia_api.routers._workflows_pending_runs import _run_problem_response
from orcia_api.routers._workflows_run_state_helpers import (
    load_or_rehydrate_run_state,
    persist_workflow_v2_run_state,
    remember_run_workspace,
)
from orcia_api.schemas.process_studio_v2 import WorkflowV2RunResponse
from orcia_core.workflows import SqlWorkflowDefinitionsV2Store, SqlWorkflowV2RunsStore
from orcia_core.workflows.run_state_v2 import (
    TERMINAL_IMMUTABLE_RUN_STATUSES,
    BoundedWorkflowRunState,
    ProcessLaunchMetadataSpec,
)

_ALLOWED_METADATA_KEYS = frozenset(
    {
        "instance_title",
        "context",
        "ticket_url",
        "documentation_url",
        "target_end_date",
        "step_milestones",
    }
)


def _is_valid_http_url(raw: str | None) -> bool:
    if raw is None:
        return True
    cleaned = raw.strip()
    if not cleaned:
        return True
    parsed = urlparse(cleaned)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _parse_iso_date(raw: Any) -> date | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def _validate_merged_metadata(
    request: Request,
    merged: dict[str, Any],
) -> tuple[ProcessLaunchMetadataSpec | None, JSONResponse | None]:
    for url_key in ("ticket_url", "documentation_url"):
        val = merged.get(url_key)
        if val is not None and not isinstance(val, str):
            return None, _run_problem_response(
                request,
                422,
                "ERR_INVALID_METADATA_URL",
                "Invalid metadata URL",
                f"Field '{url_key}' must be an http or https URL string.",
            )
        if not _is_valid_http_url(val):
            return None, _run_problem_response(
                request,
                422,
                "ERR_INVALID_METADATA_URL",
                "Invalid metadata URL",
                f"Field '{url_key}' must use http or https scheme with a valid host.",
            )

    target_dt = _parse_iso_date(merged.get("target_end_date"))
    if target_dt is None:
        return None, _run_problem_response(
            request,
            422,
            "ERR_INVALID_LAUNCH_METADATA",
            "Invalid launch metadata",
            "Field 'target_end_date' must be a valid ISO date (YYYY-MM-DD).",
        )

    raw_milestones = merged.get("step_milestones")
    if raw_milestones is not None:
        if not isinstance(raw_milestones, list):
            return None, _run_problem_response(
                request,
                422,
                "ERR_INVALID_LAUNCH_METADATA",
                "Invalid launch metadata",
                "Field 'step_milestones' must be a list.",
            )
        for idx, ms in enumerate(raw_milestones):
            if not isinstance(ms, dict):
                return None, _run_problem_response(
                    request,
                    422,
                    "ERR_INVALID_LAUNCH_METADATA",
                    "Invalid launch metadata",
                    f"Milestone at index {idx} must be an object.",
                )
            ms_dt = _parse_iso_date(ms.get("due_date"))
            if ms_dt is None:
                return None, _run_problem_response(
                    request,
                    422,
                    "ERR_INVALID_LAUNCH_METADATA",
                    "Invalid launch metadata",
                    f"Milestone at index {idx} requires a valid ISO 'due_date'.",
                )
            if ms_dt > target_dt:
                return None, _run_problem_response(
                    request,
                    422,
                    "ERR_MILESTONE_AFTER_TARGET_DATE",
                    "Milestone exceeds target end date",
                    "Milestone due_date cannot exceed target_end_date.",
                )

    try:
        validated = ProcessLaunchMetadataSpec.model_validate(merged)
    except ValidationError as exc:
        err_msg = str(exc)
        if "ERR_MILESTONE_AFTER_TARGET_DATE" in err_msg:
            return None, _run_problem_response(
                request,
                422,
                "ERR_MILESTONE_AFTER_TARGET_DATE",
                "Milestone exceeds target end date",
                "Milestone due_date cannot exceed target_end_date.",
            )
        return None, _run_problem_response(
            request,
            422,
            "ERR_INVALID_LAUNCH_METADATA",
            "Invalid launch metadata",
            err_msg,
        )
    return validated, None


async def execute_update_run_metadata_handler(
    run_id: str,
    payload: dict[str, Any],
    request: Request,
    sql_store: SqlWorkflowDefinitionsV2Store,
    sql_runs_store: SqlWorkflowV2RunsStore,
    runs_store: dict[str, BoundedWorkflowRunState],
    *,
    persona_key: str | None = None,
) -> WorkflowV2RunResponse:
    """Update structured launch metadata on an active run with RFC 9457 guards."""
    run_state, stored_ws_id = await load_or_rehydrate_run_state(runs_store, sql_runs_store, run_id)
    actor = enforce_not_observer(request, persona_key=persona_key, workspace_id=stored_ws_id)
    if run_state is None:
        return _run_problem_response(  # type: ignore[return-value]
            request, 404, "ERR_RUN_NOT_FOUND", "Run not found", f"Run '{run_id}' not found."
        )
    if stored_ws_id:
        await resolve_finops_read_scope(request, actor, "WORKSPACE", stored_ws_id)
        enforce_not_observer(request, persona_key=persona_key, workspace_id=stored_ws_id)
    if run_state.status in TERMINAL_IMMUTABLE_RUN_STATUSES:
        return _run_problem_response(  # type: ignore[return-value]
            request,
            409,
            "ERR_RUN_CANCELLED_IMMUTABLE",
            "Run cancelled and immutable",
            f"Run '{run_id}' is cancelled and its metadata cannot be modified.",
        )

    existing_meta = (
        run_state.launch_metadata.model_dump(mode="json")
        if run_state.launch_metadata is not None
        else {}
    )
    patch = {k: v for k, v in payload.items() if k in _ALLOWED_METADATA_KEYS}
    merged = {**existing_meta, **patch}

    validated, problem = _validate_merged_metadata(request, merged)
    if problem is not None or validated is None:
        return problem  # type: ignore[return-value]

    updated_at = datetime.now(UTC).isoformat()
    updated_state = run_state.model_copy(deep=True)
    updated_state.launch_metadata = validated
    updated_state.audit_trail.append(
        {
            "event": "RUN_METADATA_UPDATED",
            "actor_id": actor.id,
            "at_iso": updated_at,
            "updated_fields": sorted(patch.keys()),
        }
    )

    eff_ws_id = stored_ws_id or updated_state.workspace_id
    wf_store = await load_workflows_store(request, sql_store)
    wf = wf_store.get(updated_state.workflow_id) or wf_store.get(updated_state.workflow_slug)
    if wf is not None:
        await persist_workflow_v2_run_state(
            sql_runs_store, run_state=updated_state, workflow=wf, workspace_id=eff_ws_id
        )
    else:
        await sql_runs_store.upsert_run(
            run_id=run_id,
            workspace_id=eff_ws_id,
            workflow_id=updated_state.workflow_id,
            workflow_slug=updated_state.workflow_slug,
            workflow_title=updated_state.workflow_slug,
            actor_slug="assistant",
            status=updated_state.status,
            reflexive_execution_id=updated_state.reflexive_execution_id,
            state_payload=updated_state.model_dump(mode="json"),
        )
    runs_store[run_id] = updated_state
    remember_run_workspace(runs_store, run_id, eff_ws_id)
    return WorkflowV2RunResponse(run=updated_state)


__all__ = ["execute_update_run_metadata_handler"]
