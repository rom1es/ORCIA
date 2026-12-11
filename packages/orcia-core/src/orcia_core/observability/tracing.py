"""OpenTelemetry OTLP distributed tracing & runtime instrumentation (`AD-23`, `Story 7.0b`).

Strictly emits traces only (`TracerProvider` + `OTLPSpanExporter`). Never instantiates
`LoggerProvider` or `OTLPLogExporter` — 100 % of logs flow exclusively via `stdout` JSON.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping, Sequence
from typing import Any, cast

from opentelemetry import trace as otel_trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import Event, ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
    SpanExporter,
    SpanExportResult,
)
from opentelemetry.trace import Link
from opentelemetry.trace.status import Status

from orcia_core.observability._internal.ecs_formatter import (
    resolve_environment,
    resolve_version,
    scrub_sensitive_dict,
    scrub_sensitive_text,
)
from orcia_core.observability._internal.url_guard import validate_safe_log_sink_url
from orcia_core.observability.logging import get_logger

logger = get_logger("orcia.observability.tracing")

_GLOBAL_TRACER_PROVIDER: TracerProvider | None = None
_HTTPX_INSTRUMENTED: bool = False


class RedactingSpanExporter(SpanExporter):
    """Wrap an OpenTelemetry `SpanExporter`, scrubbing secrets & PII from spans before export."""

    def __init__(self, wrapped: SpanExporter) -> None:
        self._wrapped = wrapped

    @staticmethod
    def _scrub_attrs(attrs: Mapping[str, Any] | None) -> dict[str, Any]:
        if not attrs:
            return {}
        return scrub_sensitive_dict({str(k): v for k, v in attrs.items()})

    def _clone_scrubbed_span(self, span: ReadableSpan) -> ReadableSpan:
        scrubbed_events = [
            Event(
                name=scrub_sensitive_text(ev.name),
                attributes=self._scrub_attrs(ev.attributes),
                timestamp=ev.timestamp,
            )
            for ev in span.events
        ]
        raw_desc = span.status.description
        scrubbed_status = Status(
            span.status.status_code,
            scrub_sensitive_text(raw_desc) if raw_desc is not None else None,
        )
        scrubbed_links = [
            Link(context=lk.context, attributes=self._scrub_attrs(lk.attributes))
            for lk in span.links
        ]
        return ReadableSpan(
            name=scrub_sensitive_text(span.name),
            context=span.context,
            parent=span.parent,
            resource=span.resource,
            attributes=self._scrub_attrs(span.attributes),
            events=scrubbed_events,
            links=scrubbed_links,
            kind=span.kind,
            status=scrubbed_status,
            start_time=span.start_time,
            end_time=span.end_time,
            instrumentation_scope=span.instrumentation_scope,
        )

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        """Clone spans with scrubbed names, attributes, events, and status, then delegate."""
        return self._wrapped.export([self._clone_scrubbed_span(span) for span in spans])

    def shutdown(self) -> None:
        """Forward shutdown to the wrapped `SpanExporter`."""
        self._wrapped.shutdown()

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        """Forward force_flush to the wrapped `SpanExporter`."""
        return self._wrapped.force_flush(timeout_millis)


def _resolve_otlp_traces_url(endpoint: str) -> str:
    normalized = validate_safe_log_sink_url(endpoint)
    if normalized.endswith("/v1/traces"):
        return normalized
    return f"{normalized}/v1/traces"


def configure_tracing(
    service_name: str,
    otlp_endpoint: str | None = None,
    exporter_mode: str | None = None,
    *,
    headers: dict[str, str] | None = None,
    set_global: bool = True,
) -> TracerProvider | None:
    """Configure OpenTelemetry `TracerProvider` for OTLP HTTP, console, or disabled (`none`)."""
    global _GLOBAL_TRACER_PROVIDER

    raw_mode = (
        (exporter_mode if exporter_mode is not None else os.environ.get("OTEL_TRACES_EXPORTER", ""))
        .strip()
        .lower()
    )
    raw_endpoint = (
        otlp_endpoint
        if otlp_endpoint is not None
        else os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    ).strip()

    if raw_mode == "none":
        return None
    if not raw_mode:
        if not raw_endpoint:
            return None
        raw_mode = "otlp"

    resource = Resource.create(
        {
            "service.name": service_name,
            "service.version": resolve_version(),
            "deployment.environment.name": resolve_environment(),
        }
    )
    provider = TracerProvider(resource=resource)

    if raw_mode == "otlp":
        if not raw_endpoint:
            return None
        traces_url = _resolve_otlp_traces_url(raw_endpoint)
        exporter = RedactingSpanExporter(OTLPSpanExporter(endpoint=traces_url, headers=headers))
        provider.add_span_processor(BatchSpanProcessor(exporter))
    elif raw_mode == "console":
        provider.add_span_processor(
            SimpleSpanProcessor(RedactingSpanExporter(ConsoleSpanExporter(out=sys.stdout)))
        )
    else:
        logger.warning("otel_traces_exporter_unsupported", exporter_mode=raw_mode)
        return None

    if set_global:
        if _GLOBAL_TRACER_PROVIDER is None:
            otel_trace.set_tracer_provider(provider)
            _GLOBAL_TRACER_PROVIDER = provider
        else:
            return _GLOBAL_TRACER_PROVIDER
    return provider


def instrument_runtime(
    app: Any = None,
    engine: Any = None,
    *,
    instrument_httpx: bool = True,
) -> dict[str, bool]:
    """Idempotently instrument FastAPI, SQLAlchemy, and HTTPX with OpenTelemetry."""
    global _HTTPX_INSTRUMENTED
    instrumented = {"fastapi": False, "sqlalchemy": False, "httpx": False}

    if app is not None:
        app_state = getattr(app, "state", None)
        already = bool(getattr(app_state, "_otel_fastapi_instrumented", False))
        if not already:
            FastAPIInstrumentor.instrument_app(app)
            if app_state is not None:
                app_state._otel_fastapi_instrumented = True
        instrumented["fastapi"] = True

    if engine is not None:
        sync_engine = getattr(engine, "sync_engine", engine)
        info = getattr(sync_engine, "info", None)
        already_sa = isinstance(info, dict) and bool(info.get("_otel_sa_instrumented"))
        if not already_sa:
            cast(Any, SQLAlchemyInstrumentor)().instrument(engine=sync_engine)
            if isinstance(info, dict):
                info["_otel_sa_instrumented"] = True
        instrumented["sqlalchemy"] = True

    if instrument_httpx:
        if not _HTTPX_INSTRUMENTED:
            cast(Any, HTTPXClientInstrumentor)().instrument()
            _HTTPX_INSTRUMENTED = True
        instrumented["httpx"] = True

    return instrumented


def shutdown_tracing(provider: TracerProvider | None = None) -> None:
    """Flush and shut down the given or global OpenTelemetry `TracerProvider` cleanly."""
    global _GLOBAL_TRACER_PROVIDER
    target = provider or _GLOBAL_TRACER_PROVIDER
    if target is None:
        return
    try:
        target.shutdown()
    except Exception as exc:
        logger.warning(
            "otel_tracer_shutdown_failed",
            error_type=type(exc).__name__,
            detail=str(exc),
        )
    finally:
        if target is _GLOBAL_TRACER_PROVIDER:
            _GLOBAL_TRACER_PROVIDER = None


__all__ = [
    "RedactingSpanExporter",
    "configure_tracing",
    "instrument_runtime",
    "shutdown_tracing",
]
