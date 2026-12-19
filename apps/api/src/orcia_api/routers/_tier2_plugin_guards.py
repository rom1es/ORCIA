"""Tier 2 Webview / MCP App RBAC & Digest Allowlist Guards (`AD-26`, `PREREQ-26.4`)."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from collections.abc import Mapping, Sequence
from typing import Any

import yaml  # type: ignore[import-untyped]
from fastapi import Request

from orcia_api.dependencies import get_platform_settings_service
from orcia_core.packs.errors import PackInvalidArchiveError, Tier2PluginApprovalRequiredError
from orcia_core.permissions import (
    TIER2_PLUGIN_APPROVER_ROLES,
    UserIdentity,
    normalize_sha256_digest,
)

_TIER2_PLUGIN_TIERS: frozenset[str] = frozenset({"TIER_2_WEBVIEW", "MCP_APP_UI"})
_MAX_INSPECT_ENTRY_BYTES = 2 * 1024 * 1024
_ALLOWED_TIER2_SCOPES: frozenset[str] = frozenset({"GLOBAL", "BU"})
_ROOT_PLUGIN_KEYS: frozenset[str] = frozenset(
    {
        "tier",
        "plugin_tier",
        "runtime_tier",
        "ui_tier",
        "kind",
        "type",
        "ui_uri",
        "resource_uri",
        "entrypoint",
        "uri",
        "ui_assets",
        "declared_tools",
    }
)
_DIGEST_KEYS: tuple[str, ...] = ("asset_sha256", "sha256", "digest")
_ASSET_PATH_KEYS: tuple[str, ...] = ("asset_path", "path")
_MISSING_DIGEST_SENTINEL = ""


def _is_tier2_approver(user: UserIdentity) -> bool:
    return user.platform_role in TIER2_PLUGIN_APPROVER_ROLES or bool(
        TIER2_PLUGIN_APPROVER_ROLES.intersection(user.roles)
    )


def _extract_item_digest(item: Mapping[str, Any]) -> str | None:
    for key in _DIGEST_KEYS:
        raw = item.get(key)
        norm = normalize_sha256_digest(raw) if isinstance(raw, str) else None
        if norm is not None:
            return norm
    return None


def _record_entry_digests(
    entry: Mapping[str, Any],
    *,
    fallback_sha: str | None,
    digests: list[str],
    asset_path_digests: list[tuple[str, str]],
) -> None:
    entry_found = False
    entry_dig = _extract_item_digest(entry)
    if entry_dig is not None:
        digests.append(entry_dig)
        entry_found = True
        for pkey in _ASSET_PATH_KEYS:
            pval = entry.get(pkey)
            if isinstance(pval, str) and pval.strip():
                asset_path_digests.append((pval.strip().lstrip("/"), entry_dig))
    ui_assets = entry.get("ui_assets")
    if isinstance(ui_assets, list):
        for asset in ui_assets:
            if not isinstance(asset, Mapping):
                digests.append(_MISSING_DIGEST_SENTINEL)
                continue
            asset_dig = _extract_item_digest(asset)
            if asset_dig is None:
                digests.append(fallback_sha if fallback_sha else _MISSING_DIGEST_SENTINEL)
            else:
                digests.append(asset_dig)
                entry_found = True
                for pkey in _ASSET_PATH_KEYS:
                    pval = asset.get(pkey)
                    if isinstance(pval, str) and pval.strip():
                        asset_path_digests.append((pval.strip().lstrip("/"), asset_dig))
    if not entry_found:
        digests.append(fallback_sha if fallback_sha else _MISSING_DIGEST_SENTINEL)


def _entry_is_tier2(entry: Any) -> bool:
    if not isinstance(entry, Mapping):
        return False
    for key in ("tier", "plugin_tier", "runtime_tier", "ui_tier", "kind", "type"):
        val = entry.get(key)
        if isinstance(val, str) and val.strip().upper() in _TIER2_PLUGIN_TIERS:
            return True
    for uri_key in ("ui_uri", "resource_uri", "entrypoint", "uri"):
        val = entry.get(uri_key)
        if isinstance(val, str) and val.strip().lower().startswith("ui://"):
            return True
    ui_assets = entry.get("ui_assets")
    return bool(isinstance(ui_assets, list) and ui_assets)


def _collect_plugin_entries(obj: Any, *, source: str) -> list[Mapping[str, Any]]:
    entries: list[Mapping[str, Any]] = []
    if not isinstance(obj, Mapping):
        return entries
    x_orcia = obj.get("x-orcia")
    if isinstance(x_orcia, Mapping) and "assistant_plugins" in x_orcia:
        ap = x_orcia.get("assistant_plugins")
        if ap is not None and not isinstance(ap, list):
            raise PackInvalidArchiveError(
                detail_override=f"x-orcia.assistant_plugins in {source} must be a list."
            )
        if isinstance(ap, list):
            entries.extend(item for item in ap if isinstance(item, Mapping))
    if "assistant_plugins" in obj:
        ap_root = obj.get("assistant_plugins")
        if ap_root is not None and not isinstance(ap_root, list):
            raise PackInvalidArchiveError(
                detail_override=f"assistant_plugins in {source} must be a list."
            )
        if isinstance(ap_root, list):
            entries.extend(item for item in ap_root if isinstance(item, Mapping))
    if any(k in obj for k in _ROOT_PLUGIN_KEYS):
        entries.append(obj)
    return entries


def extract_tier2_ui_assets_from_manifest(
    manifest_obj: Mapping[str, Any] | str | None,
    *,
    archive_sha256: str | None = None,
) -> tuple[bool, tuple[str, ...]]:
    """Detect Tier 2 UI assets (`TIER_2_WEBVIEW`, `MCP_APP_UI`, `ui://`) and collect SHA-256s."""
    parsed: Any = manifest_obj
    if isinstance(manifest_obj, str) and manifest_obj.strip():
        try:
            parsed = json.loads(manifest_obj)
        except ValueError as exc:
            raise PackInvalidArchiveError(
                detail_override=f"Malformed plugin manifest JSON: {exc}"
            ) from exc
    if not isinstance(parsed, Mapping):
        return False, ()
    fallback_sha = normalize_sha256_digest(archive_sha256) if archive_sha256 else None
    entries = _collect_plugin_entries(parsed, source="manifest")
    has_tier2 = False
    digests: list[str] = []
    asset_paths: list[tuple[str, str]] = []
    for entry in entries:
        if _entry_is_tier2(entry):
            has_tier2 = True
            _record_entry_digests(
                entry,
                fallback_sha=fallback_sha,
                digests=digests,
                asset_path_digests=asset_paths,
            )
    return has_tier2, tuple(dict.fromkeys(digests))


def _read_bounded_zip_entry(zf: zipfile.ZipFile, info: zipfile.ZipInfo) -> bytes:
    with zf.open(info) as fh:
        data = fh.read(_MAX_INSPECT_ENTRY_BYTES + 1)
    if len(data) > _MAX_INSPECT_ENTRY_BYTES:
        raise PackInvalidArchiveError(
            detail_override=(
                f"Manifest/asset entry {info.filename!r} exceeds {_MAX_INSPECT_ENTRY_BYTES} bytes."
            )
        )
    return data


def extract_tier2_ui_assets_from_zip(zip_bytes: bytes) -> tuple[bool, tuple[str, ...]]:
    """Inspect a pack `.zip` archive (fail-closed bounded read) for Tier 2 manifests & digests."""
    if not zip_bytes:
        return False, ()
    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
    except (zipfile.BadZipFile, OSError):
        return False, ()
    has_tier2 = False
    digests: list[str] = []
    asset_path_digests: list[tuple[str, str]] = []
    archive_digest = f"sha256:{hashlib.sha256(zip_bytes).hexdigest()}"
    with zf:
        by_norm_path: dict[str, zipfile.ZipInfo] = {}
        for info in zf.infolist():
            if info.is_dir():
                continue
            norm_path = info.filename.replace("\\", "/").lstrip("/")
            by_norm_path[norm_path] = info
            basename = norm_path.lower().rsplit("/", 1)[-1]
            if basename not in ("apm.yml", "pack.yaml", "orcia-plugin.json"):
                continue
            raw = _read_bounded_zip_entry(zf, info)
            try:
                text = raw.decode("utf-8")
                parsed = json.loads(text) if basename.endswith(".json") else yaml.safe_load(text)
            except (UnicodeDecodeError, ValueError, yaml.YAMLError) as exc:
                raise PackInvalidArchiveError(
                    detail_override=f"Malformed manifest {info.filename!r}: {exc}"
                ) from exc
            if not isinstance(parsed, Mapping):
                raise PackInvalidArchiveError(
                    detail_override=f"Manifest {info.filename!r} must be a mapping."
                )
            for entry in _collect_plugin_entries(parsed, source=info.filename):
                if _entry_is_tier2(entry):
                    has_tier2 = True
                    _record_entry_digests(
                        entry,
                        fallback_sha=archive_digest,
                        digests=digests,
                        asset_path_digests=asset_path_digests,
                    )
        for rel_path, claimed_sha in asset_path_digests:
            asset_info = by_norm_path.get(rel_path)
            if asset_info is not None:
                actual_bytes = _read_bounded_zip_entry(zf, asset_info)
                actual_sha = f"sha256:{hashlib.sha256(actual_bytes).hexdigest()}"
                if actual_sha != claimed_sha:
                    raise Tier2PluginApprovalRequiredError(
                        detail_override=(
                            f"Tier 2 asset {rel_path!r} digest mismatch: "
                            f"claimed {claimed_sha}, got {actual_sha}."
                        )
                    )
    return has_tier2, tuple(dict.fromkeys(digests))


def enforce_tier2_approval_gate(
    request: Request,
    *,
    user: UserIdentity,
    has_tier2_assets: bool,
    digests: Sequence[str],
    scope_type: str | None = None,
    require_scope_check: bool = True,
    instance: str | None = None,
) -> None:
    """Fail-closed (`403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED`) unless role, scope & digest pass."""
    if not has_tier2_assets:
        return
    if not _is_tier2_approver(user):
        raise Tier2PluginApprovalRequiredError(
            detail_override=(
                "Tier 2 UI assets require PLATFORM_ADMIN or SECOPS role for import/activation."
            ),
            instance=instance,
        )
    if require_scope_check:
        norm_scope = (scope_type or "").strip().upper()
        if norm_scope not in _ALLOWED_TIER2_SCOPES:
            raise Tier2PluginApprovalRequiredError(
                detail_override=(
                    f"Tier 2 UI assets must be scoped to GLOBAL or BU, got {norm_scope!r}."
                ),
                instance=instance,
            )
    if not digests:
        raise Tier2PluginApprovalRequiredError(
            detail_override="Tier 2 UI assets require an explicit approved SHA-256 digest.",
            instance=instance,
        )
    normalized_digests: list[str] = []
    for raw in digests:
        norm = normalize_sha256_digest(raw)
        if norm is None:
            raise Tier2PluginApprovalRequiredError(
                detail_override="Every Tier 2 UI asset requires a valid approved SHA-256 digest.",
                instance=instance,
            )
        normalized_digests.append(norm)
    settings_svc = get_platform_settings_service(request)
    approved = settings_svc.get_tier2_approved_digests()
    unapproved = [d for d in normalized_digests if d not in approved]
    if unapproved:
        raise Tier2PluginApprovalRequiredError(
            detail_override=(
                f"Tier 2 plugin digest(s) not approved in platform_settings: {unapproved}."
            ),
            instance=instance,
        )


__all__ = [
    "enforce_tier2_approval_gate",
    "extract_tier2_ui_assets_from_manifest",
    "extract_tier2_ui_assets_from_zip",
]
