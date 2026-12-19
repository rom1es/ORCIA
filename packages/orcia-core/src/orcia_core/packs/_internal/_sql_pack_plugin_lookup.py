"""Active `PUBLISHED` pack plugin lookup for Tier 2 `plugin-tool-call` (`AD-26`)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from orcia_core.packs._internal._sql_workspace_pack_queries import (
    resolve_bundle_for_workspace_conn,
    resolve_workspace_identity_conn,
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


__all__ = [
    "ActivePackPluginSpec",
    "inspect_pack_for_activation_sql",
    "resolve_active_published_pack_plugin_sql",
]
