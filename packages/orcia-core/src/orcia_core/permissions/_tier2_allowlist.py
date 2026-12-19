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


def normalize_tier2_allowlist_value(
    value_jsonb: dict[str, Any], *, instance: str | None = None
) -> dict[str, Any]:
    """Validate and canonicalize `approved_digests` and optional `execute_approved_digests`."""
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


__all__ = [
    "TIER2_PLUGIN_ALLOWLIST_CATEGORY",
    "TIER2_PLUGIN_ALLOWLIST_COMPOSITE_KEY",
    "TIER2_PLUGIN_ALLOWLIST_KEY",
    "TIER2_PLUGIN_ALLOWLIST_SCOPE_ID",
    "TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL",
    "TIER2_PLUGIN_APPROVER_ROLES",
    "extract_approved_digests",
    "extract_execute_approved_digests",
    "is_tier2_allowlist_key",
    "normalize_sha256_digest",
    "normalize_tier2_allowlist_value",
]
