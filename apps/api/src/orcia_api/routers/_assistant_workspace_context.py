"""Context & response helpers extracted from `assistant_workspace.py` (`<= 350 L`)."""

from __future__ import annotations

import asyncio
import re
from typing import Any

from fastapi import Request

from orcia_api.dependencies import (
    get_assistant_folders_and_sharing_service,
    get_assistant_thread_messages_repository,
)
from orcia_api.routers._assistant_usage_telemetry import (
    persist_assistant_turn_ledger_entry,
    resolve_audit_ledger_sink,
    resolve_usage_with_fallback,
)
from orcia_api.routers.assistant_background_turns import ActiveBackgroundTurnState
from orcia_api.schemas.assistant import (
    ActiveBackgroundTurnStatusResponse,
    AssistantTurnCreateRequest,
)
from orcia_core.kernel.errors import OrciaDomainError
from orcia_core.observability.logging import get_logger
from orcia_core.orchestration._assistant_folders_helpers import enforce_folder_turn_access
from orcia_core.orchestration.assistant_three_speed_models import AssistantSpeedMode
from orcia_core.permissions.models import UserIdentity

logger = get_logger("orcia.assistant.llm")
_SPEED2_MENTION_OR_SLASH_RE = re.compile(r"(?:^|\s)(?:@[a-zA-Z0-9_-]{2,}|/[a-zA-Z0-9_-]{2,})")


def resolve_effective_speed(
    payload: AssistantTurnCreateRequest,
) -> tuple[bool, AssistantSpeedMode | None, AssistantSpeedMode]:
    """Determine effective deep audit flag, requested speed, and resolved runtime speed."""
    effective_deep_audit = payload.deep_audit_pill_active or payload.thinking_effort == "deep"
    effective_speed: AssistantSpeedMode | None = payload.requested_speed or (
        "SPEED_3_DEEP_AUDIT"
        if effective_deep_audit
        else "SPEED_2_AGENT_TOOLS"
        if payload.thinking_effort == "balanced"
        else None
    )
    resolved_for_llm: AssistantSpeedMode = effective_speed or (
        "SPEED_2_AGENT_TOOLS"
        if _SPEED2_MENTION_OR_SLASH_RE.search(payload.user_prompt or "")
        else "SPEED_1_FAST"
    )
    return effective_deep_audit, effective_speed, resolved_for_llm


def _resolve_inline_notes(payload: AssistantTurnCreateRequest) -> str | None:
    raw = payload.folder_pinned_notes
    return raw.strip() if raw and raw.strip() else None


async def _extract_thread_history(
    request: Request,
    payload: AssistantTurnCreateRequest,
    *,
    user: UserIdentity | None,
    folders_svc: Any,
    overview: Any,
    history: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    try:
        folders_by_id = {f.folder_id: f for f in overview.folders}
        target_thread = {t.thread_id: t for t in overview.threads}.get(
            payload.thread_id or ""
        ) or getattr(folders_svc, "_threads", {}).get(payload.thread_id)
        if target_thread is not None and target_thread.folder_id:
            folder = folders_by_id.get(target_thread.folder_id) or getattr(
                folders_svc, "_folders", {}
            ).get(target_thread.folder_id)
            if user is not None and folder is not None:
                enforce_folder_turn_access(folder, user)
        persisted = await get_assistant_thread_messages_repository(
            request
        ).list_messages_for_thread(
            workspace_id=payload.workspace_id, thread_id=payload.thread_id or ""
        )
        history.extend(
            {"role": m.role, "content": m.content} for m in persisted if m.content.strip()
        )
    except OrciaDomainError:
        raise
    except Exception as exc:
        logger.warning(
            "assistant_thread_history_resolution_fallback", error_type=type(exc).__name__
        )
    return history


def _extract_folder_notes(
    payload: AssistantTurnCreateRequest,
    *,
    user: UserIdentity | None,
    folders_svc: Any,
    overview: Any,
) -> str | None:
    inline = _resolve_inline_notes(payload)
    try:
        folder = next(
            (f for f in overview.folders if f.folder_id == payload.folder_id), None
        ) or getattr(folders_svc, "_folders", {}).get(payload.folder_id)
        if folder is not None:
            if user is not None:
                enforce_folder_turn_access(folder, user)
            if inline is not None:
                return inline
            pinned = str(folder.pinned_notes_markdown or "").strip()
            if pinned:
                return pinned
    except OrciaDomainError:
        raise
    except Exception as exc:
        logger.warning("assistant_folder_notes_resolution_fallback", error_type=type(exc).__name__)
    return inline


async def resolve_turn_history_and_folder_notes(
    request: Request,
    payload: AssistantTurnCreateRequest,
    *,
    user: UserIdentity | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    """Resolve thread history and pinned folder notes with at most one overview query."""
    history: list[dict[str, Any]] = [
        {"role": m.role, "content": m.content, "name": m.name, "tool_call_id": m.tool_call_id}
        for m in payload.conversation_history
    ]
    need_history = bool(payload.thread_id and not history)
    need_notes = bool(payload.folder_id)
    inline = _resolve_inline_notes(payload)
    if not need_history and not need_notes:
        return history, inline
    folders_svc = get_assistant_folders_and_sharing_service(request)
    try:
        overview = await folders_svc.get_workspace_overview_async(workspace_id=payload.workspace_id)
    except OrciaDomainError:
        raise
    except Exception as exc:
        logger.warning(
            "assistant_folder_overview_resolution_fallback", error_type=type(exc).__name__
        )
        return history, inline
    if need_history:
        await _extract_thread_history(
            request, payload, user=user, folders_svc=folders_svc, overview=overview, history=history
        )
    notes = (
        _extract_folder_notes(payload, user=user, folders_svc=folders_svc, overview=overview)
        if need_notes
        else inline
    )
    return history, notes


async def prefetch_turn_inputs_and_endpoint(
    request: Request,
    payload: AssistantTurnCreateRequest,
    *,
    user: UserIdentity,
    live_ep: Any,
) -> tuple[list[dict[str, Any]], str | None, Any]:
    """Concurrently resolve history, folder notes, and LLM endpoint inside turn assembly."""
    if live_ep is not None:
        h, n = await resolve_turn_history_and_folder_notes(request, payload, user=user)
        return h, n, live_ep
    from orcia_api.routers.assistant_llm_resolver import resolve_configured_llm_endpoint

    (h, n), resolved_ep = await asyncio.gather(
        resolve_turn_history_and_folder_notes(request, payload, user=user),
        resolve_configured_llm_endpoint(
            request, requested_tier=payload.requested_tier, workspace_id=payload.workspace_id
        ),
    )
    return h, n, resolved_ep


async def resolve_turn_history(
    request: Request,
    payload: AssistantTurnCreateRequest,
    *,
    user: UserIdentity | None = None,
) -> list[dict[str, Any]]:
    """Build multi-turn conversation history from PG18 `assistant_thread_messages` with ACLs."""
    history, _ = await resolve_turn_history_and_folder_notes(
        request,
        payload.model_copy(update={"folder_id": None})
        if hasattr(payload, "model_copy")
        else payload,
        user=user,
    )
    return history


async def resolve_folder_notes(
    request: Request,
    payload: AssistantTurnCreateRequest,
    *,
    user: UserIdentity | None = None,
) -> str | None:
    """Resolve pinned folder notes after enforcing `enforce_folder_turn_access` ACLs."""
    _, notes = await resolve_turn_history_and_folder_notes(
        request,
        payload.model_copy(update={"thread_id": None})
        if hasattr(payload, "model_copy")
        else payload,
        user=user,
    )
    return notes


def to_active_turn_response(
    state: ActiveBackgroundTurnState,
) -> ActiveBackgroundTurnStatusResponse:
    """Serialize `ActiveBackgroundTurnState` to API response schema."""
    return ActiveBackgroundTurnStatusResponse(
        workspace_id=state.workspace_id,
        turn_id=state.turn_id,
        status=state.status,
        user_prompt=state.user_prompt,
        thinking_text=state.thinking_text,
        streamed_text=state.streamed_text,
        assembled_system_prompt=state.assembled_system_prompt,
        started_at_ms=state.started_at_ms,
        elapsed_ms=state.elapsed_ms,
        error_message=state.error_message,
    )


async def record_non_stream_turn_telemetry(
    request: Request,
    *,
    user: UserIdentity,
    payload: AssistantTurnCreateRequest,
    turn: Any,
    live_outcome: Any | None,
    assembled_sys_prompt: str,
    history_count: int,
    resolved_notes: str | None,
) -> None:
    """Record structured prompt telemetry and `ASSISTANT_TURN_COMPLETED` audit ledger entry."""
    logger.info(
        "assistant.non_stream_turn_telemetry",
        turn_id=turn.turn_id,
        workspace_id=turn.workspace_id,
        conversation_history_count=history_count,
        has_folder_notes=bool(resolved_notes),
    )
    in_tok, out_tok, u_src = (
        (live_outcome.input_tokens, live_outcome.output_tokens, live_outcome.usage_source)
        if live_outcome is not None
        and (live_outcome.input_tokens > 0 or live_outcome.output_tokens > 0)
        else resolve_usage_with_fallback(
            prompt_text=f"{assembled_sys_prompt}\n{payload.user_prompt}",
            reply_text=turn.response_text,
        )
    )
    await persist_assistant_turn_ledger_entry(
        audit_ledger_sink=resolve_audit_ledger_sink(request),
        user_id=user.id,
        user_email=user.email,
        user_display_name=user.display_name,
        workspace_id=turn.workspace_id,
        turn_id=turn.turn_id,
        model_id=(
            live_outcome.model_id if live_outcome and live_outcome.model_id else "assistant-router"
        ),
        inference_tier=live_outcome.inference_tier if live_outcome else payload.requested_tier,
        effort=live_outcome.effort if live_outcome else payload.thinking_effort,
        input_tokens=in_tok,
        output_tokens=out_tok,
        latency_ms=live_outcome.latency_ms if live_outcome else turn.ttft_ms,
        usage_source=u_src,
        trace_id=getattr(getattr(request, "state", None), "trace_id", None),
        speed_mode=turn.speed_mode,
        invoked_targets=(
            live_outcome.invoked_tool_names if live_outcome else tuple(turn.invoked_targets)
        ),
    )
