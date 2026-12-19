"""Canonical Unified Assistant Turn Router (`/api/v1/assistant/turns*`, `AD-25`, `Story 26.7`)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse

import orcia_api.routers._assistant_turn_consumer as _turn_consumer
from orcia_api.dependencies import (
    get_assistant_turn_engine,
    get_llm_streaming_port,
    get_optional_embedding_port,
)
from orcia_api.dependencies._assistant_guards import enforce_assistant_workspace_guard
from orcia_api.routers._agents_lifecycle_guards import enforce_active_agents_for_assistant_prompt
from orcia_api.routers._assistant_background_registry import (
    get_thread_turn_lock_from_request,
    get_turn_registry_from_request,
    turn_record_to_background_state,
)
from orcia_api.routers._assistant_thread_messages_routes import thread_messages_router
from orcia_api.routers._assistant_turn_controls_routes import (
    controls_router,
    require_owned_assistant_turn,
)
from orcia_api.routers._assistant_turns_helpers import plan_and_launch_assistant_turn_async
from orcia_api.routers._assistant_workspace_context import (
    resolve_effective_speed,
    to_active_turn_response,
)
from orcia_api.routers._pack_readiness_preflight import enforce_pack_slot_readiness_preflight
from orcia_api.routers.assistant_llm_bridge import (
    ensure_active_chat_model_if_live,
    resolve_request_locale,
)
from orcia_api.routers.assistant_workspace_folders import router as folders_router
from orcia_api.routers.assistant_workspace_governance import router as governance_router
from orcia_api.routers.auth import PROBLEM_RESPONSES, resolve_request_user
from orcia_api.schemas.assistant import (
    AssistantActiveTurnsListResponse,
    AssistantTurnAcceptedResponse,
    AssistantTurnCreateRequest,
)
from orcia_core.orchestration.assistant_turn_engine import AssistantTurnEngine
from orcia_core.permissions.models import UserIdentity
from orcia_core.ports.embedding import EmbeddingPort
from orcia_core.ports.llm_streaming_port import LlmStreamingPort

router = APIRouter(
    prefix="/api/v1/assistant", tags=["assistant-turns"], responses=PROBLEM_RESPONSES
)  # noqa: E501

CurrentUserDep = Annotated[UserIdentity, Depends(resolve_request_user)]
TurnEngineDep = Annotated[AssistantTurnEngine, Depends(get_assistant_turn_engine)]
LlmStreamingPortDep = Annotated[LlmStreamingPort, Depends(get_llm_streaming_port)]


@router.post("/turns", status_code=202, response_model=AssistantTurnAcceptedResponse)
async def create_assistant_turn_endpoint(
    payload: AssistantTurnCreateRequest,
    request: Request,
    user: CurrentUserDep,
    turn_engine: TurnEngineDep,
    _embedding_port: Annotated[EmbeddingPort | None, Depends(get_optional_embedding_port)],
    llm_port: LlmStreamingPortDep,
) -> AssistantTurnAcceptedResponse:
    """Converged N1-N6 turn entry point (`Speed 1` & `Speed 2/3`) returning `202` + `turn_id`."""
    ws_access = await enforce_assistant_workspace_guard(
        request, user, payload.workspace_id, require_write=True
    )
    pre_ws_uuid = (
        ws_access.workspace.id if ws_access and getattr(ws_access, "workspace", None) else None
    )
    ws_slug = (
        ws_access.workspace.slug
        if ws_access and getattr(ws_access, "workspace", None)
        else payload.workspace_id
    )
    mentioned_agents = await enforce_active_agents_for_assistant_prompt(
        request,
        payload.user_prompt,
        workspace_id=pre_ws_uuid or payload.workspace_id,
        ws_slug=ws_slug,
        user=user,
    )
    await enforce_pack_slot_readiness_preflight(
        request, workspace_id=payload.workspace_id, prompt_text=payload.user_prompt
    )
    effective_deep, effective_speed, resolved_speed = resolve_effective_speed(payload)
    live_ep = await ensure_active_chat_model_if_live(
        request,
        requested_tier=payload.requested_tier,
        workspace_id=payload.workspace_id,
        speed_mode=resolved_speed,
    )
    thread_lock = get_thread_turn_lock_from_request(request) if payload.thread_id else None
    thread_lock_token: str | None = None
    if thread_lock is not None and payload.thread_id:
        _, thread_lock_token = await thread_lock.acquire_async(
            thread_id=payload.thread_id, user_id=user.id, ttl_seconds=300
        )
    try:
        return await plan_and_launch_assistant_turn_async(
            payload=payload,
            request=request,
            user=user,
            turn_engine=turn_engine,
            embedding_port=_embedding_port,
            llm_port=llm_port,
            pre_ws_uuid=pre_ws_uuid,
            mentioned_agents=mentioned_agents,
            effective_deep=effective_deep,
            effective_speed=effective_speed,
            resolved_speed=resolved_speed,
            live_ep=live_ep,
            thread_lock=thread_lock,
            thread_lock_token=thread_lock_token,
        )
    except Exception:
        if thread_lock is not None and payload.thread_id and thread_lock_token:
            await thread_lock.release_async(
                thread_id=payload.thread_id, user_id=user.id, token=thread_lock_token
            )
        raise


@router.get("/turns/active", response_model=AssistantActiveTurnsListResponse)
async def list_active_assistant_turns_endpoint(
    workspace_id: str,
    request: Request,
    user: CurrentUserDep,
) -> AssistantActiveTurnsListResponse:
    """List active or recent turns for `(workspace_id, user_id)` from Redis."""
    await enforce_assistant_workspace_guard(request, user, workspace_id, require_write=False)
    reg = get_turn_registry_from_request(request)
    records = await reg.list_active_turns(workspace_id, user.id)
    return AssistantActiveTurnsListResponse(
        workspace_id=workspace_id,
        turns=[to_active_turn_response(turn_record_to_background_state(r)) for r in records],
    )


@router.get("/turns/{turn_id}/stream", responses=_turn_consumer.SSE_STREAM_RESPONSES)
async def stream_assistant_turn_endpoint(
    turn_id: str,
    request: Request,
    user: CurrentUserDep,
    after: str | None = Query(default=None),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
) -> StreamingResponse:
    """Replay and live-tail Redis Streams entries strictly after `after` cursor."""
    reg, rec = await require_owned_assistant_turn(turn_id, request, user, require_write=False)
    cursor = (after or last_event_id or "0-0").strip() or "0-0"
    trace_id = str(getattr(getattr(request, "state", None), "trace_id", "") or rec.trace_id)
    locale = resolve_request_locale(request, None)

    async def _sse() -> AsyncIterator[str]:
        async for evt in _turn_consumer.stream_assistant_turn_events(
            reg,
            turn_id=turn_id,
            after_cursor=cursor,
            trace_id=trace_id,
            instance=str(request.url.path),
            locale=locale,
        ):
            data_json = json.dumps(evt["data"], ensure_ascii=False)
            yield f"id: {evt.get('cursor') or ''}\nevent: {evt['event']}\ndata: {data_json}\n\n"

    return StreamingResponse(_sse(), media_type="text/event-stream")


router.include_router(controls_router)
router.include_router(thread_messages_router)
router.include_router(governance_router)
router.include_router(folders_router)
