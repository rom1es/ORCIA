"""OpenAPI Pydantic v2 schemas for Story 5: plugin assets, MCP App pinning & security events."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PluginSecurityEventRequest(BaseModel):
    """Client-reported Webview/plugin event (`AD-26` Rule 7, `REQ-16`).

    Routine loads & benign render errors are logged strictly to `structlog`/OTel and
    NEVER written to `audit_ledger`.
    """

    event_kind: Literal["WEBVIEW_LOADED", "RENDER_ERROR", "SECURITY_VIOLATION"]
    plugin_id: str = Field(..., min_length=1, max_length=128)
    bundle_id: str | None = Field(default=None, max_length=128)
    asset_sha256: str | None = Field(default=None, max_length=71)
    detail: str = Field(default="", max_length=1024)
    tool_name: str | None = Field(default=None, max_length=128)
    violation_code: str | None = Field(default=None, max_length=128)


class PluginSecurityEventResponse(BaseModel):
    """Outcome of plugin telemetry/security event ingestion."""

    accepted: bool = True
    event_kind: str
    recorded_in_audit_ledger: bool
    deduplicated: bool = False
    error_fingerprint_sha256: str | None = None


class PinMcpAppRequest(BaseModel):
    """Admin/SecOps request to snapshot-pin an MCP App `ui://` resource into CAS (`REQ-15`)."""

    ui_uri: str = Field(..., min_length=6, max_length=512)
    snapshot_content: str = Field(..., min_length=1, max_length=512_000)
    mime_type: str = Field(default="text/html; charset=utf-8", max_length=128)
    allow_wasm: bool = False
    declared_tools: list[str] = Field(default_factory=list)
    actor_persona: str | None = Field(default=None, max_length=64)


class PinnedMcpAppResponse(BaseModel):
    """Snapshot-pinned MCP App descriptor persisted in `platform_settings` & CAS."""

    ui_uri: str
    asset_sha256: str
    cas_object_key: str
    mime_type: str
    sri: str
    allow_wasm: bool
    declared_tools: list[str] = Field(default_factory=list)
    pinned_by: str
    pinned_at_iso: str
    etag: str | None = None


class ResolveMcpAppRequest(BaseModel):
    """Workspace request to resolve a CAS-pinned MCP App `ui://` resource (`REQ-15`)."""

    ui_uri: str = Field(..., min_length=6, max_length=512)
    upstream_sha256: str | None = Field(default=None, max_length=71)


class ResolveMcpAppResponse(BaseModel):
    """Verified CAS-pinned MCP App payload ready for `<PluginWebviewFrame />`."""

    ui_uri: str
    asset_sha256: str
    cas_object_key: str
    mime_type: str
    sri: str
    allow_wasm: bool
    declared_tools: list[str] = Field(default_factory=list)
    content: str
    csp_header: str


class AdminMcpAppListResponse(BaseModel):
    """List of currently snapshot-pinned MCP App `ui://` resources."""

    items: list[PinnedMcpAppResponse] = Field(default_factory=list)
    approved_digests: list[str] = Field(default_factory=list)
    execute_approved_digests: list[str] = Field(default_factory=list)
    etag: str | None = None


__all__ = [
    "AdminMcpAppListResponse",
    "PinMcpAppRequest",
    "PinnedMcpAppResponse",
    "PluginSecurityEventRequest",
    "PluginSecurityEventResponse",
    "ResolveMcpAppRequest",
    "ResolveMcpAppResponse",
]
