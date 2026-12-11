"""Canonical Security Matrix: 3-Channel Secret & PII Redaction (`AD17-05`, `REQ-12`)."""

from __future__ import annotations

import json
import logging
from typing import Any

import pytest
from opentelemetry import trace as otel_trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace.status import Status, StatusCode

from orcia_core.agents._assistant_tool_audit import build_tool_sse_events
from orcia_core.audit_finops.outbox_subscriber import AuditLedgerOutboxSubscriber
from orcia_core.kernel.events import DomainEvent
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.kernel.secret_ports import SecretRef
from orcia_core.observability import (
    REDACTED_PII_PLACEHOLDER,
    REDACTED_PLACEHOLDER,
    RedactingSpanExporter,
    clear_trace_context,
    configure_logging,
    configure_tracing,
    get_logger,
    mask_secrets_processor,
    scrub_sensitive_dict,
    scrub_sensitive_text,
    shutdown_tracing,
)
from orcia_core.orchestration._presence_sse_broker import InMemorySseBrokerAdapter
from orcia_core.orchestration._redis_sse_broker import (
    RedisSseBrokerAdapter,
    serialize_sse_envelope,
)
from orcia_core.ports.assistant_tool_executor_port import AssistantToolExecutionRequest
from orcia_worker.outbox_relay import OutboxEventBus

pytestmark = [pytest.mark.security, pytest.mark.story("AD17-05")]

_CANARY_SECRETS: tuple[tuple[str, str], ...] = (
    ("bearer", "Bearer eyJ_canary_bearer_token_987654"),
    (
        "jwt",
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyMSJ9.sig_canary_987654",  # pragma: allowlist secret
    ),
    ("openai_sk", "sk-canary-openai-secret-987654"),  # pragma: allowlist secret
    ("github_pat", "ghp_CanaryGitHubPatSecret987654"),  # pragma: allowlist secret
    ("canary_secret", "CANARY_SECRET_redaction_check_42"),
    ("secret_ref", "SecretRef(vault://orcia/canary_key)"),
)

_CANARY_PII: tuple[tuple[str, str], ...] = (
    ("iban", "FR7630006000011234567890189"),
    ("nir", "1 85 05 75 123 456 78"),
    ("us_ssn", "123-45-6789"),
    ("card_visa", "4532 1234 5678 9010"),
    ("phone", "+33 6 12 34 56 78"),
    ("email", "canary.victim@example.org"),
    ("canary_pii", "CANARY_PII_victim_record_77"),
)


class _RecordingAuditSink:
    def __init__(self) -> None:
        self.entries: list[Any] = []

    async def record_entry(self, entry: Any) -> str:
        self.entries.append(entry)
        return f"aud-{len(self.entries)}"


@pytest.mark.parametrize(("kind", "raw_secret"), _CANARY_SECRETS)
def test_secret_canary_redacted_across_logs_otel_outbox_and_sse(
    capsys: pytest.CaptureFixture[str],
    kind: str,
    raw_secret: str,
) -> None:
    """Secrets never leak into JSON stdout logs, OTel spans, Outbox bus, or SSE payloads."""
    clear_trace_context()
    configure_logging(service="api", log_level="INFO")
    get_logger("orcia.security.canary").info(
        f"secret_probe_{kind} {raw_secret}",
        api_key=raw_secret,
        ref=SecretRef(uri="secret://orcia/canary_key"),
    )
    logging.getLogger("orcia.security.stdlib").warning("stdlib leak %s", raw_secret)
    out = capsys.readouterr().out
    assert raw_secret not in out
    assert REDACTED_PLACEHOLDER in out
    lines = [json.loads(ln) for ln in out.splitlines() if ln.strip()]
    assert len(lines) == 2

    mem_exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(RedactingSpanExporter(mem_exporter)))
    tracer = provider.get_tracer("orcia.security.otel")
    with tracer.start_as_current_span(f"span_{raw_secret}") as span:
        span.set_attribute("token", raw_secret)
        span.set_attribute("note", f"payload={raw_secret}")
        span.add_event(f"evt_{raw_secret}", {"authorization": raw_secret})
        span.set_status(Status(StatusCode.ERROR, f"err={raw_secret}"))
    provider.shutdown()
    exported = mem_exporter.get_finished_spans()
    assert len(exported) == 1
    serialized_span = exported[0].to_json()
    assert raw_secret not in serialized_span
    assert REDACTED_PLACEHOLDER in serialized_span

    bus = OutboxEventBus()
    evt = DomainEvent(
        event_id=new_uuid7_str(),
        event_type="StepCompleted",
        aggregate_type="step_execution",
        aggregate_id="0192c4e0-0000-7000-8000-000000009001",
        run_id="0192c4e0-0000-7000-8000-000000009002",
        workspace_id="0192c4e0-0000-7000-8000-000000000201",
        payload={
            "step_key": "sec_step",
            "step_status": "COMMITTED",
            "secret_note": raw_secret,
            "nested": {"bearer": raw_secret},
        },
        trace_id="00000000000000000000000000000000",
    )
    bus.publish_idempotent(evt)
    assert raw_secret not in json.dumps(bus.audit_finops_ledger[0].payload)
    assert raw_secret not in json.dumps(bus.sse_published_messages[0][1].payload)

    sse = RedisSseBrokerAdapter()
    env = sse.publish(
        workspace_id="0192c4e0-0000-7000-8000-000000000201",
        event_name="ToolLeakProbe",
        run_id="run-sec",
        step_execution_id="step-sec",
        payload={"authorization": raw_secret, "summary": f"raw={raw_secret}"},
    )
    raw_json = serialize_sse_envelope(env)
    assert raw_secret not in raw_json
    assert REDACTED_PLACEHOLDER in raw_json


@pytest.mark.parametrize(("kind", "raw_pii"), _CANARY_PII)
@pytest.mark.asyncio
async def test_pii_canary_redacted_across_logs_otel_outbox_and_sse_preserving_actor_email(
    capsys: pytest.CaptureFixture[str],
    kind: str,
    raw_pii: str,
) -> None:
    """PII never leaks across logs, OTel spans, Outbox, or SSE while `actor_email` is preserved."""
    clear_trace_context()
    configure_logging(service="api", log_level="INFO")
    get_logger("orcia.security.pii").info(
        f"pii_probe_{kind} {raw_pii}",
        user_email=raw_pii,
        iban=raw_pii,
    )
    logging.getLogger("orcia.security.pii.stdlib").info("contact %s", raw_pii)
    out = capsys.readouterr().out
    assert raw_pii not in out
    assert REDACTED_PII_PLACEHOLDER in out

    mem_exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(RedactingSpanExporter(mem_exporter)))
    tracer = provider.get_tracer("orcia.security.otel.pii")
    with tracer.start_as_current_span("pii_span") as span:
        span.set_attribute("user_email", raw_pii)
        span.set_attribute("detail", f"customer={raw_pii}")
        span.add_event("pii_event", {"phone": raw_pii})
        span.set_status(Status(StatusCode.ERROR, f"failed_for={raw_pii}"))
    provider.shutdown()
    serialized_span = mem_exporter.get_finished_spans()[0].to_json()
    assert raw_pii not in serialized_span
    assert REDACTED_PII_PLACEHOLDER in serialized_span

    sink = _RecordingAuditSink()
    bus = OutboxEventBus(audit_sink=sink)
    actor_mail = "auditor.alice@orcia.local"
    evt = DomainEvent(
        event_id=new_uuid7_str(),
        event_type="StepCompleted",
        aggregate_type="step_execution",
        aggregate_id="0192c4e0-0000-7000-8000-000000009003",
        run_id="0192c4e0-0000-7000-8000-000000009004",
        workspace_id="0192c4e0-0000-7000-8000-000000000201",
        payload={
            "step_key": "audit_step",
            "step_status": "COMMITTED",
            "actor_email": actor_mail,
            "customer_note": f"pii={raw_pii}",
            "phone": raw_pii,
        },
        trace_id="00000000000000000000000000000000",
    )
    await bus.publish_idempotent_async(evt)
    assert raw_pii not in json.dumps(bus.audit_finops_ledger[0].payload)
    assert len(sink.entries) == 1
    assert sink.entries[0].actor_email == actor_mail
    assert raw_pii not in json.dumps(sink.entries[0].metadata)

    # Also verify direct AuditLedgerOutboxSubscriber preserves actor_email without secret bypass
    sub = AuditLedgerOutboxSubscriber(sink=sink)
    await sub.on_domain_event(evt)
    assert sink.entries[-1].actor_email == actor_mail

    sse = RedisSseBrokerAdapter()
    env = sse.publish(
        workspace_id="0192c4e0-0000-7000-8000-000000000201",
        event_name="PiiProbe",
        run_id="run-pii",
        step_execution_id="step-pii",
        payload={"email": raw_pii, "summary": f"data={raw_pii}"},
    )
    assert raw_pii not in serialize_sse_envelope(env)

    tool_events = build_tool_sse_events(
        request=AssistantToolExecutionRequest(
            turn_id="t-pii",
            iteration=0,
            tool_call_id="tc-pii",
            tool_name="skill_si_push",
            arguments={"note": raw_pii},
            workspace_id="0192c4e0-0000-7000-8000-000000000201",
            user_id="u-1",
        ),
        verdict="APPROVAL_REQUIRED",
        summary=f"Tool saw {raw_pii}",
        latency_ms=5.0,
        approval_proposal={"target_uri": f"jira://PAY/{raw_pii}", "customer_email": raw_pii},
        evidence_refs=(f"orcia://doc/{raw_pii}",),
    )
    tool_blob = json.dumps([ev.data for ev in tool_events])
    assert raw_pii not in tool_blob
    assert REDACTED_PII_PLACEHOLDER in tool_blob


def test_redaction_edge_cases_links_inmemory_sse_and_console_tracing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Cover non-string actor_email, double scrub, OTel links, InMemory SSE, and console tracing."""
    agent_uri = "orcia://agents/system-architect@1.0.0"
    assert scrub_sensitive_text(agent_uri) == agent_uri
    assert scrub_sensitive_text("ts=1701012345678") == "ts=1701012345678"
    assert REDACTED_PII_PLACEHOLDER in scrub_sensitive_text("NO93 8601 1117 947 / 2 85 05 2A 123 456 78")  # noqa: E501  # fmt: skip
    scrubbed = scrub_sensitive_dict(
        {
            "agent_uri": agent_uri,
            "actor_email": "alice@orcia.local",
            "user_email": "alice@orcia.local",
            "user.email": "bob@orcia.local",
            "phoneNumber": "ext-1234",
        }
    )
    assert scrubbed["actor_email"] == "alice@orcia.local" and scrubbed["agent_uri"] == agent_uri
    assert scrubbed["user.email"] == REDACTED_PII_PLACEHOLDER
    assert scrubbed["phoneNumber"] == REDACTED_PII_PLACEHOLDER

    double = scrub_sensitive_dict(scrub_sensitive_dict({"phone": "sk-canary-openai-secret-987654"}))
    assert double["phone"] == REDACTED_PLACEHOLDER
    proc_dict = mask_secrets_processor(
        None, "info", {"actor_email": {"token": "sk-canary-nested"}, "event": "ok"}
    )
    assert proc_dict["actor_email"] == {"token": REDACTED_PLACEHOLDER}

    mem_sse = InMemorySseBrokerAdapter().publish(
        workspace_id="ws-1", event_name="E", run_id="r", step_execution_id="s",
        payload={"api_key": "sk-canary-mem", "email": "mem@example.org"},  # pragma: allowlist secret  # noqa: E501
    )  # fmt: skip
    assert mem_sse.payload == {"api_key": REDACTED_PLACEHOLDER, "email": REDACTED_PII_PLACEHOLDER}

    exp = InMemorySpanExporter()
    redactor = RedactingSpanExporter(exp)
    prov = TracerProvider()
    prov.add_span_processor(SimpleSpanProcessor(redactor))
    tr = prov.get_tracer("orcia.link")
    with tr.start_as_current_span("parent") as psp:
        lnk = otel_trace.Link(
            psp.get_span_context(), {"token": "CANARY_SECRET_lnk", "email": "lnk@example.org"}
        )
        with tr.start_as_current_span("child", links=[lnk]):
            pass
    assert redactor.force_flush() is True and len(exp.get_finished_spans()) == 2
    child_json = exp.get_finished_spans()[0].to_json()
    assert "CANARY_SECRET_lnk" not in child_json and "lnk@example.org" not in child_json
    prov.shutdown()

    cprov = configure_tracing("orcia-sec-test", exporter_mode="console", set_global=False)
    assert cprov is not None
    with cprov.get_tracer("orcia.console").start_as_current_span("sp") as csp:
        csp.set_attribute("token", "CANARY_SECRET_console_99")
        csp.set_attribute("user.email", "canary.console@example.org")
    shutdown_tracing(cprov)
    cout = capsys.readouterr().out
    assert "CANARY_SECRET_console_99" not in cout and "canary.console@example.org" not in cout
    assert REDACTED_PLACEHOLDER in cout and REDACTED_PII_PLACEHOLDER in cout
