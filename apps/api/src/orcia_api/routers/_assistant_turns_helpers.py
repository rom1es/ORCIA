"""Cohesive turn planning & launch helpers extracted from `assistant_turns.py`."""

from __future__ import annotations

from fastapi import Request

import orcia_api.routers._assistant_context_assembly as _ctx_asm
from orcia_api.dependencies import get_assistant_thread_messages_repository
from orcia_api.routers._assistant_background_registry import (
    get_rate_limiter_from_request,
    get_tracked_turn_tasks_from_request,
    get_turn_registry_from_request,
)
from orcia_api.routers._assistant_usage_telemetry import (
    resolve_assistant_outbox_emitter,
    resolve_audit_ledger_sink,
)
from orcia_api.routers._assistant_workspace_context import prefetch_turn_inputs_and_endpoint
from orcia_api.routers.assistant_background_turns import start_background_assistant_turn
from orcia_api.routers.assistant_llm_bridge import resolve_request_locale
from orcia_api.routers.assistant_llm_prompts import (
    build_multi_turn_messages,
    detect_adaptive_thinking_steps_for_question,
    resolve_turn_tools_and_router_async,
)
from orcia_api.schemas.assistant import (
    AssistantTurnAcceptedResponse,
    AssistantTurnCreateRequest,
)
from orcia_core.orchestration import ManagedAgentRecord
from orcia_core.orchestration.assistant_context_budget import (
    resolve_effective_input_context_budget,
)
from orcia_core.orchestration.assistant_prompt_builder import (
    format_mentioned_agents_prompt_section,
    resolve_default_hat,
)
from orcia_core.orchestration.assistant_three_speed_models import AssistantSpeedMode
from orcia_core.orchestration.assistant_turn_engine import AssistantTurnEngine
from orcia_core.orchestration.redis_thread_lock import RedisThreadTurnLock
from orcia_core.permissions.models import UserIdentity
from orcia_core.ports.embedding import EmbeddingPort
from orcia_core.ports.llm_streaming_port import LlmEndpointConfig, LlmStreamingPort


async def plan_and_launch_assistant_turn_async(
    *,
    payload: AssistantTurnCreateRequest,
    request: Request,
    user: UserIdentity,
    turn_engine: AssistantTurnEngine,
    embedding_port: EmbeddingPort | None,
    llm_port: LlmStreamingPort,
    pre_ws_uuid: str | None,
    mentioned_agents: tuple[ManagedAgentRecord, ...],
    effective_deep: bool,
    effective_speed: AssistantSpeedMode | None,
    resolved_speed: AssistantSpeedMode,
    live_ep: LlmEndpointConfig | None,
    thread_lock: RedisThreadTurnLock | None,
    thread_lock_token: str | None,
) -> AssistantTurnAcceptedResponse:
    """Assemble context, execute N2 planning, resolve tools, and launch the background turn."""
    active_hat = resolve_default_hat(explicit_hat=payload.hat, user=user)
    resolved_locale = resolve_request_locale(request, payload.locale)
    turn_ctx = await _ctx_asm.assemble_real_workspace_context_for_turn_async(
        request,
        workspace_id=payload.workspace_id,
        user_id=user.id,
        hat=active_hat,
        user_prompt=payload.user_prompt,
        user=user,
        embedding_port=embedding_port,
        locale=resolved_locale,
        pre_resolved_ws_uuid=pre_ws_uuid,
        concurrent_prefetch=lambda: prefetch_turn_inputs_and_endpoint(
            request, payload, user=user, live_ep=live_ep
        ),
    )
    history, resolved_notes, ep = turn_ctx.prefetch_result
    tier_eff = payload.requested_tier or (ep.tier if ep is not None else "medium")
    plan = await turn_engine.n2_plan_and_assemble_async(
        user,
        workspace_id=payload.workspace_id,
        user_prompt=payload.user_prompt,
        hat=active_hat,
        requested_speed=effective_speed or resolved_speed,
        deep_audit_pill_active=effective_deep,
        thinking_effort=payload.thinking_effort,
        requested_tier=tier_eff,
        endpoint=ep,
        ontology_concepts_summary=turn_ctx.ontology_summary,
        federated_evidence_summary=turn_ctx.federated_evidence_summary,
        response_tone=(
            payload.response_tone if payload.response_tone is not None else turn_ctx.response_tone
        ),
        response_format=(
            payload.response_format
            if payload.response_format is not None
            else turn_ctx.response_format
        ),
        personal_instructions=(
            payload.personal_instructions
            if payload.personal_instructions is not None
            else turn_ctx.personal_instructions
        ),
        workspace_instructions=(
            payload.workspace_instructions
            if payload.workspace_instructions is not None
            else turn_ctx.workspace_instructions
        ),
        folder_pinned_notes=resolved_notes,
        assembled_5_layers_prompt=turn_ctx.assembled_5_layers_prompt,
        base_assembly_latency_ms=turn_ctx.assembly_latency_ms,
        locale=resolved_locale,
        instance=str(request.url.path),
        has_evidence=turn_ctx.has_evidence,
        pack_key=turn_ctx.pack_key,
    )
    mentioned_block = format_mentioned_agents_prompt_section(
        mentioned_agents, locale=resolved_locale
    )
    effective_system_msg = (
        f"{plan.system_instructions}\n\n{mentioned_block}"
        if mentioned_block
        else plan.system_instructions
    )
    steps = detect_adaptive_thinking_steps_for_question(payload.user_prompt, locale=resolved_locale)
    default_thinking = " · ".join(f"{t}: {s}" for t, s in steps)
    trace_id = str(getattr(getattr(request, "state", None), "trace_id", "") or "")
    max_budget = resolve_effective_input_context_budget(ep)
    tools_schema, tool_catalog, tool_router = await resolve_turn_tools_and_router_async(
        request,
        speed_mode=plan.speed_mode,
        tools_enabled=plan.supports_tools,
        user=user,
        workspace_id=payload.workspace_id,
        active_hat=plan.active_hat,
        embedding_port=embedding_port,
    )
    turn_id = await start_background_assistant_turn(
        registry=get_turn_registry_from_request(request),
        rate_limiter=get_rate_limiter_from_request(request),
        task_set=get_tracked_turn_tasks_from_request(request),
        workspace_id=payload.workspace_id,
        user_id=user.id,
        user_prompt=payload.user_prompt,
        system_msg=effective_system_msg,
        default_thinking=default_thinking,
        fallback_response_text=None,
        ep=ep,
        llm_port=llm_port,
        http_client_getter=lambda: request.app.state.http_client,
        messages_builder=lambda: build_multi_turn_messages(
            system_msg=effective_system_msg,
            user_prompt=payload.user_prompt,
            conversation_history=history,
            max_tokens_budget=max_budget,
        ),
        tools_builder=lambda: list(tools_schema),
        conversation_history_count=len(history),
        folder_pinned_notes=resolved_notes,
        thinking_effort=payload.thinking_effort,
        user_email=user.email,
        user_display_name=user.display_name,
        model_tier=tier_eff,
        audit_ledger_sink=resolve_audit_ledger_sink(request),
        outbox_emitter=resolve_assistant_outbox_emitter(request),
        trace_id=trace_id,
        speed_mode=plan.speed_mode,
        locale=resolved_locale,
        instance=str(request.url.path),
        thread_id=payload.thread_id,
        parent_turn_id=payload.parent_turn_id,
        citation_map=turn_ctx.citation_map_dict,
        prompt_assembly_latency_ms=plan.assembly_latency_ms,
        thread_messages_repo=get_assistant_thread_messages_repository(request),
        tool_router=tool_router,
        tool_catalog=tool_catalog,
        user_identity=user,
        active_hat=plan.active_hat,
        turn_engine=turn_engine,
        base_evidence_table=turn_ctx.evidence_table,
        supports_tools=plan.supports_tools,
        thread_lock=thread_lock,
        thread_lock_token=thread_lock_token,
    )
    return AssistantTurnAcceptedResponse(
        turn_id=turn_id,
        workspace_id=payload.workspace_id,
        thread_id=payload.thread_id,
        parent_turn_id=payload.parent_turn_id,
        speed_mode=plan.speed_mode,
        status="RUNNING",
        stream_url=f"/api/v1/assistant/turns/{turn_id}/stream",
        trace_id=trace_id,
    )
