"""Unit tests for request locale resolution, FR/EN prompt rules, and tool-loop localization."""

from __future__ import annotations

from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

from orcia_api.locales._router_locale_messages import get_router_copy, get_shell_scope_copy
from orcia_api.routers._assistant_prompt_sanitization import resolve_request_locale
from orcia_api.routers._assistant_turn_locale_messages import (
    build_budget_reached_prompt,
    build_synthesize_now_prompt,
    format_governed_tool_round_summary,
    format_zero_tokens_error_detail,
)
from orcia_api.routers._assistant_turn_producer import execute_turn_producer_task
from orcia_api.routers._assistant_turn_producer_tool_loop import run_streaming_tool_loop
from orcia_core.audit_finops._audit_finops_locales import get_audit_finops_locale_bundle
from orcia_core.audit_finops._outbox_locale_messages import build_localized_event_summary
from orcia_core.bootstrap._bootstrap_locales import (
    get_bootstrap_rag_seed_copy,
    get_otp_email_copy,
)
from orcia_core.catalog._contextual_help_locales import build_localized_assistant_prefill
from orcia_core.gates._gate_locales import get_gate_locale_bundle
from orcia_core.kernel.errors import get_localized_error_text, resolve_locale
from orcia_core.orchestration.assistant_prompt_locales import PROMPT_LOCALES
from orcia_core.ports.assistant_turn_stream_port import AssistantTurnRecord
from orcia_core.ports.llm_streaming_port import (
    LlmEndpointConfig,
    LlmStreamDelta,
    LlmStreamRequest,
)


def _make_request(accept_language: str | None) -> Any:
    headers = {"accept-language": accept_language} if accept_language is not None else {}
    return SimpleNamespace(headers=headers)


def test_resolve_request_locale_respects_primary_accept_language_tag() -> None:
    assert resolve_request_locale(_make_request("fr-FR,fr;q=0.9,en-US;q=0.8")) == "fr"
    assert resolve_request_locale(_make_request("en-US,en;q=0.9,fr;q=0.8")) == "en"
    assert resolve_request_locale(_make_request("es-ES,es;q=0.9,en;q=0.8")) == "es"
    assert resolve_request_locale(_make_request("fr-FR,fr;q=0.9"), explicit_locale="en") == "en"
    assert resolve_request_locale(None, None) == "fr"


def test_prompt_locales_fr_language_rule_defaults_to_french() -> None:
    fr_rule = PROMPT_LOCALES["fr"].language_rule
    assert "RÈGLE DE LANGUE IMPÉRATIVE" in fr_rule
    assert "français" in fr_rule
    assert "fichiers" in fr_rule and "artefacts" in fr_rule
    assert "CRITICAL LANGUAGE RULE" in PROMPT_LOCALES["en"].language_rule


def test_turn_locale_messages_fr_and_en() -> None:
    assert "Synthèse anticipée" in build_synthesize_now_prompt("fr")
    assert "Early synthesis requested" in build_synthesize_now_prompt("en")
    assert "Budget d'exécution atteint" in build_budget_reached_prompt("fr")
    assert "Execution budget reached" in build_budget_reached_prompt("en")
    assert "1 appel d'outil" in format_governed_tool_round_summary(1, "fr")
    assert "2 appels d'outils" not in format_governed_tool_round_summary(2, "fr")
    assert format_governed_tool_round_summary(2, "fr") == "2 appels d'outil gouvernés exécutés"
    assert format_governed_tool_round_summary(2, "en") == "Executed 2 governed tool call(s)"
    assert "n'a renvoyé aucun jeton" in format_zero_tokens_error_detail(
        "gemini-2.5-flash", "https://example.test", "fr"
    )
    assert "returned zero tokens" in format_zero_tokens_error_detail(
        "gemini-2.5-flash", "https://example.test", "en"
    )


@pytest.mark.asyncio
async def test_run_streaming_tool_loop_injects_localized_synthesize_now_prompt() -> None:
    seen_requests: list[LlmStreamRequest] = []

    class _MockLlmPort:
        async def stream_chat_sse(self, req: LlmStreamRequest) -> AsyncIterator[Any]:
            seen_requests.append(req)
            yield LlmStreamDelta(
                event="turn_completed",
                accumulated_text="Réponse finale.",
                thinking_text="",
                input_tokens=5,
                output_tokens=4,
            )

    registry = SimpleNamespace(
        is_synthesize_now_requested=AsyncMock(return_value=True),
        append_event=AsyncMock(),
    )
    ep = LlmEndpointConfig(
        provider="google",
        model_name="gemini-2.5-flash",
        endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
        auth_mode="api_key",
        supports_tools=True,
    )
    record = AssistantTurnRecord(
        turn_id="turn-fr-1",
        workspace_id="ws-1",
        user_id="user-1",
        status="RUNNING",
        user_prompt="Bonjour",
        assembled_system_prompt="System",
        trace_id="trace-1",
    )

    out = await run_streaming_tool_loop(
        active_port=_MockLlmPort(),  # type: ignore[arg-type]
        stream_ep=ep,
        initial_messages=[{"role": "user", "content": "Bonjour"}],
        tools=(),
        tool_catalog=(),
        tool_router=None,
        registry=registry,  # type: ignore[arg-type]
        record=record,
        user_email="u@example.test",
        user_display_name="User",
        locale="fr",
        t0=0.0,
    )
    assert out["streamed_text"] == "Réponse finale."
    assert len(seen_requests) == 1
    assert "Synthèse anticipée demandée" in seen_requests[0].messages[-1]["content"]


@pytest.mark.asyncio
async def test_execute_turn_producer_task_localizes_zero_tokens_error() -> None:
    appended_events: list[tuple[str, dict[str, Any]]] = []

    class _ZeroTokenLlmPort:
        async def stream_chat_sse(self, req: LlmStreamRequest) -> AsyncIterator[Any]:
            yield LlmStreamDelta(
                event="turn_completed",
                accumulated_text="",
                thinking_text="",
                input_tokens=2,
                output_tokens=0,
            )

    async def _append_event(_tid: str, *, event: str, data: dict[str, Any], **_kw: Any) -> None:
        appended_events.append((event, data))

    registry = SimpleNamespace(
        is_synthesize_now_requested=AsyncMock(return_value=False),
        is_stop_requested=AsyncMock(return_value=None),
        refresh_liveness=AsyncMock(),
        append_event=_append_event,
        update_turn=AsyncMock(),
        clear_liveness=AsyncMock(),
        set_stream_ttl=AsyncMock(),
    )
    rate_limiter = SimpleNamespace(release_concurrency_slot=AsyncMock())
    ep = LlmEndpointConfig(
        provider="google",
        model_name="gemini-2.5-flash",
        endpoint_uri="https://generativelanguage.googleapis.com/v1beta",
        auth_mode="api_key",
        supports_tools=False,
    )
    record = AssistantTurnRecord(
        turn_id="turn-zero-fr",
        workspace_id="ws-1",
        user_id="user-1",
        status="RUNNING",
        user_prompt="Bonjour",
        assembled_system_prompt="System",
        trace_id="trace-fr",
    )

    await execute_turn_producer_task(
        registry=registry,  # type: ignore[arg-type]
        rate_limiter=rate_limiter,  # type: ignore[arg-type]
        initial_record=record,
        lease_token="lease-1",
        liveness_ttl_s=15,
        t0=0.0,
        default_thinking="",
        fallback_response_text=None,
        ep=ep,
        http_client_getter=lambda: None,  # type: ignore[arg-type, return-value]
        messages_builder=lambda: [{"role": "user", "content": "Bonjour"}],
        tools_builder=list,
        conversation_history_count=0,
        folder_pinned_notes=None,
        llm_port=_ZeroTokenLlmPort(),  # type: ignore[arg-type]
        user_email="u@example.test",
        user_display_name="User",
        audit_ledger_sink=None,
        locale="fr",
        instance="/api/v1/assistant/turns",
    )
    err_evt = next(d for ev, d in appended_events if ev == "stream_error")
    assert "n'a renvoyé aucun jeton" in str(err_evt.get("detail") or err_evt.get("message") or "")


_OUTBOX_EVENT_CASES: list[tuple[str, dict[str, object]]] = [
    ("AdminConnectionTested", {"target_type": "llm", "target_id": "m1", "test_status": "OK"}),
    ("ADMIN_CONNECTION_TEST", {"target_type": "git", "target_id": "g1", "test_status": "FAIL"}),
    ("StepCompleted", {"step_key": "spec", "step_status": "COMMITTED"}),
    ("GateEvaluated", {"gate_key": "arch", "decision": "APPROVED"}),
    ("ArtifactProduced", {"artifact_id": "a1", "artifact_type": "markdown"}),
    ("RunTerminated", {"final_status": "COMPLETED"}),
    ("SettingsChanged", {"category": "auth", "key": "mode", "scope_level": "PLATFORM"}),
    ("BudgetCircuitTripped", {"trip_reason": "limit"}),
    ("BudgetCircuitTripped", {}),
    ("BudgetOverrideApproved", {"override_amount_usd": 25.0}),
    ("RemoteUsageAnomalyCapped", {"connector_id": "jira-1"}),
    ("ConnectorCircuitTripped", {"connector_id": "git-1", "reason": "timeout"}),
    ("AutonomousContractSigned", {"workflow_id": "wf-1", "service_principal_id": "sp-1"}),
    ("AutonomousContractRevoked", {"workflow_id": "wf-1"}),
    ("AutonomousEscalated", {"workflow_id": "wf-1", "reason": "low confidence"}),
    ("TriggerFired", {"trigger_id": "tr-1", "trigger_type": "cron"}),
    ("SelfTriggerBlocked", {"trigger_id": "tr-1", "reason": "loop"}),
    ("TriggerCircuitOpened", {"trigger_id": "tr-1", "reason": "errors"}),
    ("WorkflowPublished", {"workflow_id": "wf-1", "version": 3}),
    ("PostHocSampleSelected", {"workflow_id": "wf-1"}),
    ("KillSwitchActivated", {"workflow_id": "wf-1", "reason": "manual"}),
    ("KillSwitchActivated", {"workflow_id": "wf-1"}),
    ("AutonomousArtifactRolledBack", {"workflow_id": "wf-1", "restored_version": 2}),
    ("UnknownCustomEvent", {}),
]


@pytest.mark.parametrize(("event_type", "payload"), _OUTBOX_EVENT_CASES)
def test_outbox_locale_messages_all_events_fr_and_en(
    event_type: str, payload: dict[str, object]
) -> None:
    """Every Outbox event type renders distinct FR and EN audit summaries."""
    fr_summary = build_localized_event_summary(event_type, payload, locale="fr")
    en_summary = build_localized_event_summary(event_type, payload, locale="en")
    assert fr_summary and en_summary
    assert fr_summary != en_summary


def test_kernel_error_catalog_resolution_edge_cases() -> None:
    """Cover Accept-Language q-weight parsing, fallback, overrides, and safe formatting."""
    assert resolve_locale(None) == "fr"
    assert resolve_locale("") == "fr"
    assert resolve_locale(" , ; ") == "fr"
    assert resolve_locale("de-DE;q=0.9, en-US;q=bad, fr-FR;q=0.8") == "fr"
    assert resolve_locale("en-US;q=0, fr-FR;q=0.5") == "fr"
    assert resolve_locale("en-US;q=1.5, de;q=0.9") == "fr"
    assert resolve_locale("de-DE, es-ES") == "fr"
    assert resolve_locale("fr-FR;q=0.7, en-GB;q=0.9") == "en"

    fallback = get_localized_error_text("ERR_DOES_NOT_EXIST_999", "en")
    assert fallback.title == "Internal platform error"

    overridden = get_localized_error_text(
        "ERR_VALIDATION_FAILED", "fr", detail_override="Custom detail"
    )
    assert overridden.detail == "Custom detail"

    preserved = get_localized_error_text(
        "ERR_MODEL_ORTHOGONALITY_VIOLATION_DETAIL",
        "en",
        detail_code="ERR_MODEL_ORTHOGONALITY_VIOLATION_DETAIL",
        detail_params={"evaluator_model_family": "anthropic"},
    )
    assert "anthropic" in preserved.detail
    assert "{executor_model_family}" in preserved.detail


def test_bootstrap_catalog_gates_finops_and_router_locale_bundles() -> None:
    """Cover remaining FR/EN locale bundle helpers for bootstrap, help, gates, finops, router."""
    subj_fr, body_fr = get_otp_email_copy("fr", otp_code="123456", ttl_minutes=10)
    subj_en, body_en = get_otp_email_copy("en", otp_code="123456", ttl_minutes=10)
    assert subj_fr != subj_en and "123456" in body_fr and "123456" in body_en

    assert (
        get_bootstrap_rag_seed_copy("fr").jira_title != get_bootstrap_rag_seed_copy("en").jira_title
    )
    assert build_localized_assistant_prefill("/inbox", "Inbox", "fr") != (
        build_localized_assistant_prefill("/inbox", "Inbox", "en")
    )
    assert get_gate_locale_bundle("fr").lens3_pass != get_gate_locale_bundle("en").lens3_pass
    assert (
        get_audit_finops_locale_bundle("fr").prov_aligned
        != get_audit_finops_locale_bundle("en").prov_aligned
    )
    assert get_router_copy("fr").pack_builder_title != get_router_copy("en").pack_builder_title
    assert get_shell_scope_copy("fr")["scope_bu"] != get_shell_scope_copy("en")["scope_bu"]
