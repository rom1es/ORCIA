"""Tier 2 Plugin Digest Allowlist helpers for `platform_settings` (`AD-26`, `PREREQ-26.4`)."""

from __future__ import annotations

import re
from typing import Any, Literal

from orcia_core.permissions.errors import ValidationDomainError

TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL: Literal["GLOBAL"] = "GLOBAL"
TIER2_PLUGIN_ALLOWLIST_SCOPE_ID: str = "global"
TIER2_PLUGIN_ALLOWLIST_CATEGORY: Literal["packs"] = "packs"
TIER2_PLUGIN_ALLOWLIST_KEY: str = "tier2_plugin_approved_digests"
TIER2_PLUGIN_APPROVER_ROLES: frozenset[str] = frozenset({"PLATFORM_ADMIN", "SECOPS"})
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)


def normalize_sha256_digest(raw: str | None) -> str | None:
    """Normalize a 64-hex or `sha256:<64-hex>` digest to lowercase `sha256:<64-hex>`."""
    if not isinstance(raw, str):
        return None
    cleaned = raw.strip().lower()
    if cleaned.startswith("sha256:"):
        cleaned = cleaned[7:].strip()
    if not _HEX64_RE.match(cleaned):
        return None
    return f"sha256:{cleaned}"


def is_tier2_allowlist_key(scope_level: str, scope_id: str, category: str, key: str) -> bool:
    """Return True when coordinates target the GLOBAL Tier 2 plugin approved digests setting."""
    return (
        scope_level == TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL
        and scope_id == TIER2_PLUGIN_ALLOWLIST_SCOPE_ID
        and category == TIER2_PLUGIN_ALLOWLIST_CATEGORY
        and key == TIER2_PLUGIN_ALLOWLIST_KEY
    )


def _normalize_digest_list(
    raw_digests: Any, *, field_name: str, instance: str | None = None
) -> list[str]:
    if not isinstance(raw_digests, list):
        raise ValidationDomainError(
            detail_override=f"{field_name} must be a list of SHA-256 digests.",
            instance=instance,
        )
    normalized: list[str] = []
    seen: set[str] = set()
    for item in raw_digests:
        norm = normalize_sha256_digest(item) if isinstance(item, str) else None
        if norm is None:
            raise ValidationDomainError(
                detail_override=f"Invalid SHA-256 digest in {field_name}: {item!r}.",
                instance=instance,
            )
        if norm not in seen:
            seen.add(norm)
            normalized.append(norm)
    return sorted(normalized)


def _normalize_pinned_mcp_apps(
    raw_map: Any, *, instance: str | None = None
) -> dict[str, dict[str, Any]]:
    if not isinstance(raw_map, dict):
        raise ValidationDomainError(
            detail_override="pinned_mcp_apps must be a mapping of ui:// URI to snapshot metadata.",
            instance=instance,
        )
    normalized: dict[str, dict[str, Any]] = {}
    for raw_uri, meta in raw_map.items():
        if not isinstance(raw_uri, str) or not raw_uri.strip().lower().startswith("ui://"):
            raise ValidationDomainError(
                detail_override=f"Invalid MCP App URI key (must start with ui://): {raw_uri!r}.",
                instance=instance,
            )
        if not isinstance(meta, dict):
            raise ValidationDomainError(
                detail_override=f"Snapshot metadata for {raw_uri!r} must be an object.",
                instance=instance,
            )
        norm_sha = normalize_sha256_digest(str(meta.get("asset_sha256") or ""))
        if norm_sha is None:
            raise ValidationDomainError(
                detail_override=f"Invalid asset_sha256 for pinned MCP App {raw_uri!r}.",
                instance=instance,
            )
        hex64 = norm_sha[7:]
        normalized[raw_uri.strip()] = {
            "ui_uri": raw_uri.strip(),
            "asset_sha256": norm_sha,
            "cas_object_key": str(meta.get("cas_object_key") or f"cas/plugins/{hex64}"),
            "mime_type": str(meta.get("mime_type") or "text/html; charset=utf-8"),
            "sri": str(meta.get("sri") or ""),
            "allow_wasm": bool(meta.get("allow_wasm", False)),
            "declared_tools": [str(t).strip() for t in (meta.get("declared_tools") or [])],
            "pinned_by": str(meta.get("pinned_by") or "system"),
            "pinned_at_iso": str(meta.get("pinned_at_iso") or ""),
        }
    return normalized


def normalize_tier2_allowlist_value(
    value_jsonb: dict[str, Any], *, instance: str | None = None
) -> dict[str, Any]:
    """Validate and canonicalize approved digests, execute digests, and `pinned_mcp_apps`."""
    updated = dict(value_jsonb)
    updated["approved_digests"] = _normalize_digest_list(
        value_jsonb.get("approved_digests"), field_name="approved_digests", instance=instance
    )
    if (
        "execute_approved_digests" in value_jsonb
        and value_jsonb["execute_approved_digests"] is not None
    ):
        updated["execute_approved_digests"] = _normalize_digest_list(
            value_jsonb.get("execute_approved_digests"),
            field_name="execute_approved_digests",
            instance=instance,
        )
    if "pinned_mcp_apps" in value_jsonb and value_jsonb["pinned_mcp_apps"] is not None:
        updated["pinned_mcp_apps"] = _normalize_pinned_mcp_apps(
            value_jsonb.get("pinned_mcp_apps"), instance=instance
        )
    return updated


TIER2_PLUGIN_ALLOWLIST_COMPOSITE_KEY: tuple[str, str, str, str] = (
    TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL,
    TIER2_PLUGIN_ALLOWLIST_SCOPE_ID,
    TIER2_PLUGIN_ALLOWLIST_CATEGORY,
    TIER2_PLUGIN_ALLOWLIST_KEY,
)


def _extract_digest_field(value_jsonb: dict[str, Any] | None, field: str) -> frozenset[str]:
    if not isinstance(value_jsonb, dict):
        return frozenset()
    raw_list = value_jsonb.get(field)
    if not isinstance(raw_list, list):
        return frozenset()
    digests = (normalize_sha256_digest(item) for item in raw_list if isinstance(item, str))
    return frozenset(d for d in digests if d is not None)


def extract_approved_digests(value_jsonb: dict[str, Any] | None) -> frozenset[str]:
    """Return normalized approved SHA-256 digests from a setting payload (fail-closed empty)."""
    return _extract_digest_field(value_jsonb, "approved_digests")


def extract_execute_approved_digests(value_jsonb: dict[str, Any] | None) -> frozenset[str]:
    """Return normalized SecOps execute-approved SHA-256 digests (fail-closed empty)."""
    return _extract_digest_field(value_jsonb, "execute_approved_digests")


def extract_pinned_mcp_apps(value_jsonb: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Return normalized `pinned_mcp_apps` map from allowlist setting (fail-closed empty)."""
    if not isinstance(value_jsonb, dict):
        return {}
    raw_map = value_jsonb.get("pinned_mcp_apps")
    if not isinstance(raw_map, dict):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for uri, meta in raw_map.items():
        if isinstance(uri, str) and isinstance(meta, dict):
            result[uri.strip()] = dict(meta)
    return result


__all__ = [
    "TIER2_PLUGIN_ALLOWLIST_CATEGORY",
    "TIER2_PLUGIN_ALLOWLIST_COMPOSITE_KEY",
    "TIER2_PLUGIN_ALLOWLIST_KEY",
    "TIER2_PLUGIN_ALLOWLIST_SCOPE_ID",
    "TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL",
    "TIER2_PLUGIN_APPROVER_ROLES",
    "extract_approved_digests",
    "extract_execute_approved_digests",
    "extract_pinned_mcp_apps",
    "is_tier2_allowlist_key",
    "normalize_sha256_digest",
    "normalize_tier2_allowlist_value",
]
