"""Active `PUBLISHED` pack plugin lookup, asset resolution & audit metadata (`AD-26`)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from orcia_core.packs._internal._sql_workspace_pack_queries import (
    resolve_bundle_for_workspace_conn,
    resolve_workspace_identity_conn,
)
from orcia_core.packs.assistant_plugin_models import (
    PackAssistantPluginSpec,
    build_plugin_asset_cas_key,
)


@dataclass(frozen=True, slots=True)
class ActivePackPluginSpec:
    """Resolved plugin contract from an active `PUBLISHED` pack in a workspace."""

    plugin_id: str
    pack_bundle_id: str
    pack_slug: str
    asset_sha256: str | None
    declared_tools: frozenset[str]
    declared_permissions: frozenset[str]
    secops_execute_approved: bool = False


@dataclass(frozen=True, slots=True)
class ActivePackPluginAssetMatch:
    """Resolved pinned UI asset from an active `PUBLISHED` bundle in a workspace."""

    bundle_id: str
    pack_slug: str
    plugin_id: str
    runtime_tier: str
    asset_path: str
    asset_sha256: str
    cas_object_key: str
    mime_type: str
    sri: str
    allow_wasm: bool


def _decode_manifest(raw: object) -> dict[str, Any]:
    if isinstance(raw, Mapping):
        return dict(raw)
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            return dict(parsed) if isinstance(parsed, Mapping) else {}
        except ValueError:
            return {}
    return {}


def normalize_digest_value(raw: str | None) -> str:
    """Normalize a digest to lowercase `sha256:<64-hex>` (or empty string if invalid)."""
    if not raw or not isinstance(raw, str):
        return ""
    cleaned = raw.strip().lower()
    if cleaned.startswith("sha256:"):
        cleaned = cleaned[7:].strip()
    if len(cleaned) != 64 or any(c not in "0123456789abcdef" for c in cleaned):
        return ""
    return f"sha256:{cleaned}"


def _iter_plugin_entries(manifest: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    entries: list[Mapping[str, Any]] = []
    x_orcia = manifest.get("x-orcia")
    if isinstance(x_orcia, Mapping):
        ap = x_orcia.get("assistant_plugins")
        if isinstance(ap, list):
            entries.extend(item for item in ap if isinstance(item, Mapping))
    ap_root = manifest.get("assistant_plugins")
    if isinstance(ap_root, list):
        entries.extend(item for item in ap_root if isinstance(item, Mapping))
    return entries


def _extract_plugin_spec_from_manifest(
    *,
    manifest_raw: object,
    pack_bundle_id: str,
    pack_slug: str,
    archive_sha256: str | None,
    plugin_id: str,
) -> ActivePackPluginSpec | None:
    manifest = _decode_manifest(manifest_raw)
    target = plugin_id.strip()
    for entry in _iter_plugin_entries(manifest):
        entry_id = str(entry.get("id") or entry.get("plugin_id") or "").strip()
        if entry_id != target:
            continue
        raw_tools = entry.get("declared_tools") or ()
        declared_tools = frozenset(
            str(t).strip()
            for t in (raw_tools if isinstance(raw_tools, list) else ())
            if str(t).strip()
        )
        raw_perms_val = entry.get("declared_permissions")
        if raw_perms_val is None:
            raw_perms: list[Any] | tuple[Any, ...] = ["read"]
        elif isinstance(raw_perms_val, (list, tuple)):
            raw_perms = raw_perms_val
        else:
            raw_perms = []
        declared_perms = frozenset(str(p).strip().lower() for p in raw_perms if str(p).strip())
        raw_sha = entry.get("asset_sha256") or entry.get("sha256") or archive_sha256
        asset_sha = str(raw_sha).strip() if isinstance(raw_sha, str) and raw_sha.strip() else None
        return ActivePackPluginSpec(
            plugin_id=target,
            pack_bundle_id=pack_bundle_id,
            pack_slug=pack_slug,
            asset_sha256=asset_sha,
            declared_tools=declared_tools,
            declared_permissions=declared_perms,
            secops_execute_approved=bool(entry.get("secops_execute_approved") is True),
        )
    return None


def extract_plugin_audit_metadata(manifest_jsonb: Any) -> dict[str, Any]:
    """Extract `plugin_ids`, `plugin_tiers`, `asset_sha256_map`, and `cas_object_key` for audit."""
    manifest = _decode_manifest(manifest_jsonb)
    raw_plugins = _iter_plugin_entries(manifest)
    if not raw_plugins:
        return {}
    plugin_ids: list[str] = []
    plugin_tiers: dict[str, str] = {}
    asset_sha256_map: dict[str, str] = {}
    cas_keys: list[str] = []
    for entry in raw_plugins:
        pid = str(entry.get("plugin_id") or entry.get("id") or "").strip()
        if not pid:
            continue
        plugin_ids.append(pid)
        plugin_tiers[pid] = str(entry.get("runtime_tier") or "TIER_1_REACT").strip().upper()
        for asset in entry.get("ui_assets") or []:
            if not isinstance(asset, Mapping):
                continue
            sha = normalize_digest_value(str(asset.get("asset_sha256") or ""))
            path = str(asset.get("path") or "").strip()
            ckey = str(asset.get("cas_object_key") or "").strip()
            if sha:
                asset_sha256_map[f"{pid}:{path}" if path else pid] = sha
                cas_keys.append(ckey or build_plugin_asset_cas_key(sha))
    out: dict[str, Any] = {
        "plugin_ids": sorted(dict.fromkeys(plugin_ids)),
        "plugin_tiers": plugin_tiers,
        "asset_sha256_map": asset_sha256_map,
    }
    if cas_keys:
        out["cas_object_key"] = cas_keys[0]
        out["plugin_cas_object_keys"] = sorted(dict.fromkeys(cas_keys))
    return out


def extract_plugin_audit_metadata_from_specs(
    plugins: list[PackAssistantPluginSpec],
) -> dict[str, Any]:
    """Build enriched audit metadata dict from parsed `PackAssistantPluginSpec` list."""
    if not plugins:
        return {}
    return extract_plugin_audit_metadata(
        {
            "assistant_plugins": [
                {
                    "plugin_id": p.plugin_id,
                    "runtime_tier": p.runtime_tier.value,
                    "ui_assets": [a.model_dump(mode="json") for a in p.ui_assets],
                }
                for p in plugins
            ]
        }
    )


def extract_pinned_plugin_assets_from_manifest(manifest_jsonb: Any) -> list[dict[str, str]]:
    """Return pinned plugin asset descriptors for `run_lock_manifests.manifest_jsonb`."""
    manifest = _decode_manifest(manifest_jsonb)
    pinned: list[dict[str, str]] = []
    for entry in _iter_plugin_entries(manifest):
        pid = str(entry.get("plugin_id") or entry.get("id") or "").strip()
        tier = str(entry.get("runtime_tier") or "TIER_1_REACT").strip().upper()
        for asset in entry.get("ui_assets") or []:
            if not isinstance(asset, Mapping):
                continue
            sha = normalize_digest_value(str(asset.get("asset_sha256") or ""))
            if not sha:
                continue
            pinned.append(
                {
                    "plugin_id": pid,
                    "runtime_tier": tier,
                    "path": str(asset.get("path") or ""),
                    "asset_sha256": sha,
                    "cas_object_key": str(
                        asset.get("cas_object_key") or build_plugin_asset_cas_key(sha)
                    ),
                }
            )
    return pinned


async def inspect_pack_for_activation_sql(
    engine: AsyncEngine,
    workspace_id: str,
    pack_slug: str,
    *,
    bundle_id: str | None = None,
    version: str | None = None,
    instance: str | None = None,
) -> dict[str, Any]:
    """Resolve candidate pack bundle metadata (including `manifest_jsonb`) before activation."""
    async with engine.connect() as conn:
        ws_uuid, ws_ou_id = await resolve_workspace_identity_conn(
            conn, workspace_id, instance=instance
        )
        return await resolve_bundle_for_workspace_conn(
            conn,
            ws_uuid=ws_uuid,
            ws_org_unit_id=ws_ou_id,
            pack_slug=pack_slug,
            bundle_id=bundle_id,
            version=version,
            instance=instance,
        )


async def resolve_active_published_pack_plugin_sql(
    engine: AsyncEngine,
    *,
    workspace_id: str,
    pack_bundle_id: str,
    plugin_id: str,
) -> ActivePackPluginSpec | None:
    """Resolve `plugin_id` from an active `PUBLISHED` pack bound to `workspace_id`."""
    async with engine.connect() as conn:
        row = (
            (
                await conn.execute(
                    sa.text(
                        """
                    SELECT dpb.id::text AS bundle_id,
                           dpb.slug AS pack_slug,
                           dpb.archive_sha256,
                           dpb.manifest_jsonb
                    FROM workspace_pack_activations wpa
                    JOIN declarative_pack_bundles dpb ON dpb.id = wpa.pack_bundle_id
                    WHERE wpa.workspace_id = CAST(:ws AS uuid)
                      AND wpa.is_active = TRUE
                      AND dpb.status = 'PUBLISHED'
                      AND dpb.scope_type IN ('GLOBAL', 'BU')
                      AND (dpb.id::text = :bid OR dpb.pack_id = :bid)
                    ORDER BY wpa.priority_order ASC NULLS LAST, dpb.updated_at DESC
                    LIMIT 1
                    """
                    ),
                    {"ws": workspace_id.strip(), "bid": pack_bundle_id.strip()},
                )
            )
            .mappings()
            .first()
        )
    if row is None:
        return None
    return _extract_plugin_spec_from_manifest(
        manifest_raw=row["manifest_jsonb"],
        pack_bundle_id=str(row["bundle_id"]),
        pack_slug=str(row["pack_slug"]),
        archive_sha256=str(row["archive_sha256"]) if row["archive_sha256"] else None,
        plugin_id=plugin_id,
    )


async def lookup_active_pack_plugin_asset_conn(
    conn: AsyncConnection,
    *,
    workspace_id: str,
    bundle_id: str,
    asset_sha256: str,
) -> ActivePackPluginAssetMatch | None:
    """Resolve an active `PUBLISHED` pack bundle's pinned UI asset for a workspace."""
    norm_sha = normalize_digest_value(asset_sha256)
    if not norm_sha:
        return None
    row = (
        (
            await conn.execute(
                sa.text(
                    """
                    SELECT dpb.id::text AS bundle_id, dpb.slug, dpb.manifest_jsonb
                    FROM workspace_pack_activations wpa
                    JOIN declarative_pack_bundles dpb ON dpb.id = wpa.pack_bundle_id
                    WHERE wpa.workspace_id = CAST(:ws AS uuid)
                      AND wpa.is_active = TRUE
                      AND dpb.id = CAST(:bid AS uuid)
                      AND dpb.status = 'PUBLISHED'
                    LIMIT 1
                    """
                ),
                {"ws": workspace_id, "bid": bundle_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        return None
    manifest = _decode_manifest(row["manifest_jsonb"])
    for plugin in _iter_plugin_entries(manifest):
        pid = str(plugin.get("plugin_id") or plugin.get("id") or "").strip()
        tier = str(plugin.get("runtime_tier") or "TIER_1_REACT").strip().upper()
        allow_wasm = bool(plugin.get("allow_wasm", False))
        for asset in plugin.get("ui_assets") or []:
            if not isinstance(asset, Mapping):
                continue
            cand_sha = normalize_digest_value(str(asset.get("asset_sha256") or ""))
            if cand_sha != norm_sha:
                continue
            return ActivePackPluginAssetMatch(
                bundle_id=str(row["bundle_id"]),
                pack_slug=str(row["slug"]),
                plugin_id=pid,
                runtime_tier=tier,
                asset_path=str(asset.get("path") or ""),
                asset_sha256=norm_sha,
                cas_object_key=str(
                    asset.get("cas_object_key") or build_plugin_asset_cas_key(norm_sha)
                ),
                mime_type=str(asset.get("mime_type") or "application/octet-stream"),
                sri=str(asset.get("sri") or ""),
                allow_wasm=allow_wasm,
            )
    return None


async def lookup_active_pack_plugin_asset_sql(
    engine: AsyncEngine,
    *,
    workspace_id: str,
    bundle_id: str,
    asset_sha256: str,
) -> ActivePackPluginAssetMatch | None:
    """Async engine wrapper for `lookup_active_pack_plugin_asset_conn`."""
    async with engine.connect() as conn:
        return await lookup_active_pack_plugin_asset_conn(
            conn,
            workspace_id=workspace_id,
            bundle_id=bundle_id,
            asset_sha256=asset_sha256,
        )


__all__ = [
    "ActivePackPluginAssetMatch",
    "ActivePackPluginSpec",
    "extract_pinned_plugin_assets_from_manifest",
    "extract_plugin_audit_metadata",
    "extract_plugin_audit_metadata_from_specs",
    "inspect_pack_for_activation_sql",
    "lookup_active_pack_plugin_asset_conn",
    "lookup_active_pack_plugin_asset_sql",
    "normalize_digest_value",
    "resolve_active_published_pack_plugin_sql",
]
