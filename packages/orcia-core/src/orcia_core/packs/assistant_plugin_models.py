"""Pure domain models for declarative Assistant Plugins inside Business Packs (`AD-26`, `REQ-13`).

Zero framework or database driver imports (`fastapi`, `sqlalchemy`, `dbos`, `redis`).
"""

from __future__ import annotations

import base64
import hashlib
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class PluginRuntimeTier(StrEnum):
    """Execution tier for an Assistant Plugin (`AD-26` Rule 3)."""

    TIER_1_REACT = "TIER_1_REACT"
    TIER_2_WEBVIEW = "TIER_2_WEBVIEW"
    MCP_APP_UI = "MCP_APP_UI"


def compute_sha256_digest(data: bytes) -> str:
    """Return canonical lowercase `sha256:<64-hex>` digest."""
    return f"sha256:{hashlib.sha256(data).hexdigest()}"


def compute_sri_sha256(data: bytes) -> str:
    """Return Subresource Integrity attribute value `sha256-<base64>`."""
    digest_bytes = hashlib.sha256(data).digest()
    return f"sha256-{base64.b64encode(digest_bytes).decode('ascii')}"


def build_plugin_asset_cas_key(asset_sha256: str) -> str:
    """Return deterministic SeaweedFS CAS key `cas/plugins/<64-hex>` (`AD-26` Rule 2)."""
    cleaned = asset_sha256.strip().lower()
    if cleaned.startswith("sha256:"):
        cleaned = cleaned[7:].strip()
    if len(cleaned) != 64 or any(c not in "0123456789abcdef" for c in cleaned):
        raise ValueError(f"Invalid SHA-256 digest for plugin asset CAS key: {asset_sha256!r}")
    return f"cas/plugins/{cleaned}"


class PackPluginUiAssetSpec(BaseModel):
    """Static UI asset pinned by SHA-256 inside a declarative pack (`AD-26` Rule 2)."""

    path: str = Field(..., min_length=1, max_length=512)
    asset_sha256: str = Field(..., min_length=64, max_length=71)
    cas_object_key: str = ""
    mime_type: str = "application/octet-stream"
    sri: str = ""
    byte_size: int = Field(default=0, ge=0)


class PackPluginContributionsSpec(BaseModel):
    """Declarative UI & prompt contribution points inspired by VS Code (`AD-26` Rules 1, 6, 8)."""

    fences: list[str] = Field(default_factory=list)
    inline_syntax: list[str] = Field(default_factory=list)
    mime_types: list[str] = Field(default_factory=list)
    prompt_capabilities: str = Field(default="", max_length=800)


class PackAssistantPluginSpec(BaseModel):
    """Canonical `orcia-plugin.json` / `x-orcia.assistant_plugins[*]` declaration (`REQ-13`)."""

    plugin_id: str = Field(..., min_length=1, max_length=128)
    name: str = Field(..., min_length=1, max_length=255)
    version: str = Field(..., min_length=1, max_length=64)
    description: str = ""
    runtime_tier: PluginRuntimeTier = PluginRuntimeTier.TIER_1_REACT
    activation_events: list[str] = Field(default_factory=list)
    contributes: PackPluginContributionsSpec = Field(default_factory=PackPluginContributionsSpec)
    declared_tools: list[str] = Field(default_factory=list)
    declared_permissions: list[str] = Field(default_factory=lambda: ["read"])
    allow_wasm: bool = False
    ui_uri: str | None = None
    ui_assets: list[PackPluginUiAssetSpec] = Field(default_factory=list)
    raw_manifest: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_tier2(self) -> bool:
        """Return `True` when this plugin executes inside a sandboxed Tier 2 Webview."""
        return self.runtime_tier in (
            PluginRuntimeTier.TIER_2_WEBVIEW,
            PluginRuntimeTier.MCP_APP_UI,
        ) or bool(self.ui_uri and self.ui_uri.strip().lower().startswith("ui://"))


__all__ = [
    "PackAssistantPluginSpec",
    "PackPluginContributionsSpec",
    "PackPluginUiAssetSpec",
    "PluginRuntimeTier",
    "build_plugin_asset_cas_key",
    "compute_sha256_digest",
    "compute_sri_sha256",
]
