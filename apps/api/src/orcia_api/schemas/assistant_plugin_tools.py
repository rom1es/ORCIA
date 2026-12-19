"""DTO schemas for `POST /api/v1/workspaces/{ws}/assistant/turns/{turn}/plugin-tool-call`."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class PluginToolCallRequest(BaseModel):
    """Typed JSON-RPC-derived request body forwarded by `@orcia/ui <PluginWebviewFrame />`."""

    model_config = ConfigDict(extra="forbid")

    plugin_id: str = Field(..., min_length=1, max_length=128)
    pack_bundle_id: str = Field(..., min_length=1, max_length=128)
    tool_name: str = Field(..., min_length=1, max_length=160)
    arguments: dict[str, Any] = Field(default_factory=dict)
    tool_call_id: str | None = Field(default=None, min_length=1, max_length=128)
    asset_sha256: str | None = Field(default=None, min_length=1, max_length=128)


class PluginToolCallResponse(BaseModel):
    """Sanitized governed execution outcome returned to trusted host UI (`AD-26`)."""

    tool_call_id: str
    tool_name: str
    verdict: Literal[
        "EXECUTED",
        "DENIED",
        "APPROVAL_REQUIRED",
        "TIMED_OUT",
        "DEDUPLICATED",
        "ERROR",
    ]
    delimited_output: str
    raw_scrubbed_summary: str
    audit_event_type: Literal["ASSISTANT_TOOL_INVOKED", "ASSISTANT_TOOL_DENIED"]
    audit_ledger_id: str | None = None
    outbox_event_id: str | None = None
    deduplicated: bool = False
    latency_ms: float = 0.0
    pii_redacted_count: int = 0
    approval_proposal: dict[str, Any] | None = None
    origin: Literal["TIER2_WEBVIEW"] = "TIER2_WEBVIEW"
    plugin_id: str
    pack_bundle_id: str
    trace_id: str


__all__ = ["PluginToolCallRequest", "PluginToolCallResponse"]
