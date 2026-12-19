"""Pure domain resolver for CAS-pinned MCP App `ui://` resources (`AD-26` Rules 2, 8; `REQ-15`).

Zero framework or database driver imports.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from orcia_core.packs.assistant_plugin_models import (
    build_plugin_asset_cas_key,
    compute_sha256_digest,
    compute_sri_sha256,
)
from orcia_core.packs.errors import PluginDigestUnpinnedError, PluginIntegrityMismatchError


def _norm_digest(raw: str | None) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = raw.strip().lower()
    if cleaned.startswith("sha256:"):
        cleaned = cleaned[7:].strip()
    if len(cleaned) != 64 or any(c not in "0123456789abcdef" for c in cleaned):
        return None
    return f"sha256:{cleaned}"


@dataclass(frozen=True, slots=True)
class PinnedMcpAppSnapshot:
    """Verified CAS-pinned MCP App `ui://` snapshot descriptor."""

    ui_uri: str
    asset_sha256: str
    cas_object_key: str
    mime_type: str
    sri: str
    allow_wasm: bool
    declared_tools: tuple[str, ...]


def resolve_pinned_mcp_app_descriptor(
    *,
    ui_uri: str,
    pinned_mcp_apps: Mapping[str, Mapping[str, Any]],
    approved_digests: frozenset[str],
    upstream_sha256: str | None = None,
    instance: str | None = None,
) -> PinnedMcpAppSnapshot:
    """Fail-closed (`422 ERR_PLUGIN_DIGEST_UNPINNED`) unless `ui://` is pinned & undrifted."""
    clean_uri = (ui_uri or "").strip()
    if not clean_uri.lower().startswith("ui://"):
        raise PluginDigestUnpinnedError(
            detail_override=f"MCP App resource URI must start with 'ui://': {clean_uri!r}.",
            instance=instance,
        )
    entry = pinned_mcp_apps.get(clean_uri)
    if entry is None:
        raise PluginDigestUnpinnedError(
            detail_override=(
                f"MCP App resource {clean_uri!r} is not snapshot-pinned in CAS/platform_settings."
            ),
            instance=instance,
        )
    pinned_sha = _norm_digest(str(entry.get("asset_sha256") or ""))
    if pinned_sha is None:
        raise PluginDigestUnpinnedError(
            detail_override=f"MCP App resource {clean_uri!r} has an invalid pinned SHA-256 digest.",
            instance=instance,
        )
    if pinned_sha not in approved_digests:
        raise PluginDigestUnpinnedError(
            detail_override=(
                f"MCP App resource {clean_uri!r} digest {pinned_sha} is not in approved_digests."
            ),
            instance=instance,
        )
    if upstream_sha256 is not None and upstream_sha256.strip():
        norm_upstream = _norm_digest(upstream_sha256)
        if norm_upstream is None or norm_upstream != pinned_sha:
            raise PluginDigestUnpinnedError(
                detail_override=(
                    f"MCP App resource {clean_uri!r} drifted upstream: "
                    f"pinned {pinned_sha}, upstream {upstream_sha256!r}."
                ),
                instance=instance,
            )
    cas_key = str(entry.get("cas_object_key") or build_plugin_asset_cas_key(pinned_sha))
    declared_raw = entry.get("declared_tools") or []
    declared = tuple(str(t).strip() for t in declared_raw if str(t).strip())
    return PinnedMcpAppSnapshot(
        ui_uri=clean_uri,
        asset_sha256=pinned_sha,
        cas_object_key=cas_key,
        mime_type=str(entry.get("mime_type") or "text/html; charset=utf-8"),
        sri=str(entry.get("sri") or ""),
        allow_wasm=bool(entry.get("allow_wasm", False)),
        declared_tools=declared,
    )


def verify_plugin_asset_bytes(
    *,
    content: bytes | None,
    expected_sha256: str,
    cas_object_key: str,
    instance: str | None = None,
) -> tuple[str, str]:
    """Recompute SHA-256 on CAS bytes; raise `409 ERR_PLUGIN_INTEGRITY_MISMATCH` on tamper."""
    norm_expected = _norm_digest(expected_sha256)
    if content is None:
        raise PluginIntegrityMismatchError(
            detail_override=f"Pinned CAS object {cas_object_key!r} is missing from storage.",
            instance=instance,
        )
    computed = compute_sha256_digest(content)
    if norm_expected is None or computed != norm_expected:
        raise PluginIntegrityMismatchError(
            detail_override=(
                f"CAS blob integrity mismatch for {cas_object_key!r}: "
                f"expected {expected_sha256}, computed {computed}."
            ),
            instance=instance,
        )
    return computed, compute_sri_sha256(content)


def build_pinned_mcp_app_record(
    *,
    ui_uri: str,
    content: bytes,
    mime_type: str,
    allow_wasm: bool,
    declared_tools: list[str],
    pinned_by: str,
    pinned_at_iso: str,
) -> dict[str, Any]:
    """Create canonical `pinned_mcp_apps` entry & return its metadata."""
    hex64 = hashlib.sha256(content).hexdigest()
    asset_sha256 = f"sha256:{hex64}"
    return {
        "ui_uri": ui_uri.strip(),
        "asset_sha256": asset_sha256,
        "cas_object_key": f"cas/plugins/{hex64}",
        "mime_type": mime_type.strip() or "text/html; charset=utf-8",
        "sri": compute_sri_sha256(content),
        "allow_wasm": bool(allow_wasm),
        "declared_tools": [t.strip() for t in declared_tools if t.strip()],
        "pinned_by": pinned_by,
        "pinned_at_iso": pinned_at_iso,
    }


__all__ = [
    "PinnedMcpAppSnapshot",
    "build_pinned_mcp_app_record",
    "resolve_pinned_mcp_app_descriptor",
    "verify_plugin_asset_bytes",
]
