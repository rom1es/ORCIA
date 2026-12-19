"""Codec & validation helpers for `orcia-plugin.json` / `x-orcia.assistant_plugins` (`REQ-13`)."""

from __future__ import annotations

import json
import mimetypes
import posixpath
from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import ValidationError

from orcia_core.packs.assistant_plugin_models import (
    PackAssistantPluginSpec,
    PackPluginContributionsSpec,
    PackPluginUiAssetSpec,
    PluginRuntimeTier,
    build_plugin_asset_cas_key,
    compute_sha256_digest,
    compute_sri_sha256,
)
from orcia_core.packs.errors import PackExecutableHookForbiddenError, PackInvalidArchiveError

FORBIDDEN_PYTHON_KEYS: frozenset[str] = frozenset(
    {
        "python_module",
        "python_entrypoint",
        "entry_points",
        "importlib",
        "python_handler",
        "py_module",
        "python_script",
    }
)
ALLOWED_STATIC_UI_SUFFIXES: frozenset[str] = frozenset(
    {".js", ".mjs", ".css", ".html", ".svg", ".json", ".png", ".woff2"}
)
_HEX64_CHARS = frozenset("0123456789abcdef")
_MIME_OVERRIDES: dict[str, str] = {
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".svg": "image/svg+xml",
    ".json": "application/json; charset=utf-8",
    ".wasm": "application/wasm",
    ".png": "image/png",
    ".woff2": "font/woff2",
}


def _normalize_digest(raw: str | None) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = raw.strip().lower()
    if cleaned.startswith("sha256:"):
        cleaned = cleaned[7:].strip()
    if len(cleaned) != 64 or any(ch not in _HEX64_CHARS for ch in cleaned):
        return None
    return f"sha256:{cleaned}"


def _assert_no_python_imports(node: Any, *, source_path: str) -> None:
    if isinstance(node, Mapping):
        for key, value in node.items():
            key_norm = str(key).strip().lower()
            if key_norm in FORBIDDEN_PYTHON_KEYS:
                raise PackExecutableHookForbiddenError(
                    detail_override=(
                        f"Dynamic Python plugin key {key!r} is forbidden in {source_path!r} "
                        "(AD-20, AD-26)."
                    )
                )
            _assert_no_python_imports(value, source_path=source_path)
    elif isinstance(node, list):
        for item in node:
            _assert_no_python_imports(item, source_path=source_path)
    elif isinstance(node, str):
        lower = node.strip().lower()
        if lower.endswith((".py", ".pyw", ".pyc", ".pyo")) or "importlib." in lower:
            raise PackExecutableHookForbiddenError(
                detail_override=(
                    f"Dynamic Python reference {node!r} is forbidden in {source_path!r} "
                    "(AD-20, AD-26)."
                )
            )


def _normalize_asset_path(raw_path: str, *, source_path: str) -> str:
    cleaned = raw_path.strip().replace("\\", "/").lstrip("/")
    if not cleaned or "\x00" in cleaned:
        raise PackInvalidArchiveError(
            detail_override=f"Empty or invalid ui_asset path in {source_path!r}."
        )
    parts = [p for p in cleaned.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        raise PackInvalidArchiveError(
            detail_override=f"Path traversal forbidden in ui_asset path {raw_path!r}."
        )
    norm = posixpath.normpath("/".join(parts))
    if any(p.lower() in ("scripts", "hooks") for p in norm.split("/")[:-1]):
        raise PackExecutableHookForbiddenError(
            detail_override=f"UI asset under scripts/ or hooks/ is forbidden: {norm!r}."
        )
    return norm


def _guess_mime_type(rel_path: str, explicit: str | None) -> str:
    if explicit and explicit.strip():
        return explicit.strip()
    lower = rel_path.lower()
    for ext, mime in _MIME_OVERRIDES.items():
        if lower.endswith(ext):
            return mime
    guessed, _ = mimetypes.guess_type(rel_path)
    return guessed or "application/octet-stream"


def _parse_contributions(raw: Mapping[str, Any]) -> PackPluginContributionsSpec:
    contrib_raw = raw.get("contributes")
    if isinstance(contrib_raw, Mapping):
        prompt_cap = contrib_raw.get("promptCapabilities") or contrib_raw.get("prompt_capabilities")
        return PackPluginContributionsSpec(
            fences=[str(x) for x in (contrib_raw.get("fences") or [])],
            inline_syntax=[
                str(x)
                for x in (contrib_raw.get("inlineSyntax") or contrib_raw.get("inline_syntax") or [])
            ],
            mime_types=[
                str(x)
                for x in (contrib_raw.get("mimeTypes") or contrib_raw.get("mime_types") or [])
            ],
            prompt_capabilities=str(prompt_cap or "")[:800],
        )
    prompt_cap = raw.get("promptCapabilities") or raw.get("prompt_capabilities") or ""
    return PackPluginContributionsSpec(prompt_capabilities=str(prompt_cap)[:800])


def _extract_raw_plugin_entries(obj: Any, *, source_path: str) -> list[Mapping[str, Any]]:
    if not isinstance(obj, Mapping):
        raise PackInvalidArchiveError(
            detail_override=f"Plugin manifest {source_path!r} must be a mapping."
        )
    entries: list[Mapping[str, Any]] = []
    if isinstance(obj.get("assistant_plugins"), list):
        entries.extend(item for item in obj["assistant_plugins"] if isinstance(item, Mapping))
    elif "plugin_id" in obj or "id" in obj or "runtime_tier" in obj or "ui_assets" in obj:
        entries.append(obj)
    return entries


def extract_declared_plugin_asset_allowlist(
    raw_manifests: Sequence[tuple[str, Mapping[str, Any]]],
) -> tuple[frozenset[str], frozenset[str]]:
    """Pre-scan parsed manifests to discover declared static UI assets & WASM-allowed paths."""
    allowed_paths: set[str] = set()
    wasm_allowed_paths: set[str] = set()
    for source_path, mapping in raw_manifests:
        _assert_no_python_imports(mapping, source_path=source_path)
        entries: list[Mapping[str, Any]] = []
        x_orcia = mapping.get("x-orcia")
        if isinstance(x_orcia, Mapping) and isinstance(x_orcia.get("assistant_plugins"), list):
            entries.extend(
                item for item in x_orcia["assistant_plugins"] if isinstance(item, Mapping)
            )
        if source_path.lower().endswith("orcia-plugin.json"):
            entries.extend(_extract_raw_plugin_entries(mapping, source_path=source_path))
        for entry in entries:
            allow_wasm = bool(entry.get("allow_wasm", False))
            ui_assets = entry.get("ui_assets")
            if not isinstance(ui_assets, list):
                continue
            for asset in ui_assets:
                if not isinstance(asset, Mapping):
                    continue
                raw_path = asset.get("path") or asset.get("asset_path")
                if not isinstance(raw_path, str) or not raw_path.strip():
                    continue
                norm = _normalize_asset_path(raw_path, source_path=source_path)
                lower = norm.lower()
                if any(lower.endswith(ext) for ext in ALLOWED_STATIC_UI_SUFFIXES):
                    allowed_paths.add(norm)
                elif lower.endswith(".wasm") and allow_wasm:
                    allowed_paths.add(norm)
                    wasm_allowed_paths.add(norm)
    return frozenset(allowed_paths), frozenset(wasm_allowed_paths)


def parse_assistant_plugin_entry(
    raw: Mapping[str, Any],
    *,
    files: Mapping[str, bytes],
    source_path: str,
    default_version: str = "1.0.0",
) -> PackAssistantPluginSpec:
    """Validate one plugin entry, check zero dynamic Python, and hash/verify `ui_assets`."""
    _assert_no_python_imports(raw, source_path=source_path)
    plugin_id = str(raw.get("plugin_id") or raw.get("id") or "").strip()
    if not plugin_id:
        raise PackInvalidArchiveError(
            detail_override=f"Assistant plugin in {source_path!r} requires plugin_id."
        )
    name = str(raw.get("name") or plugin_id).strip()
    version = str(raw.get("version") or default_version).strip()
    raw_tier = str(
        raw.get("runtime_tier") or raw.get("tier") or raw.get("plugin_tier") or "TIER_1_REACT"
    ).strip()
    try:
        runtime_tier = PluginRuntimeTier(raw_tier.upper())
    except ValueError as exc:
        raise PackInvalidArchiveError(
            detail_override=f"Unsupported runtime_tier {raw_tier!r} in {source_path!r}."
        ) from exc

    allow_wasm = bool(raw.get("allow_wasm", False))
    ui_assets_specs: list[PackPluginUiAssetSpec] = []
    raw_assets = raw.get("ui_assets") or []
    if not isinstance(raw_assets, list):
        raise PackInvalidArchiveError(
            detail_override=f"ui_assets in plugin {plugin_id!r} must be a list."
        )
    for asset in raw_assets:
        if not isinstance(asset, Mapping):
            raise PackInvalidArchiveError(
                detail_override=f"ui_assets entry in plugin {plugin_id!r} must be a mapping."
            )
        raw_path = str(asset.get("path") or asset.get("asset_path") or "").strip()
        rel_path = _normalize_asset_path(raw_path, source_path=source_path)
        lower_path = rel_path.lower()
        is_wasm = lower_path.endswith(".wasm")
        if is_wasm and not allow_wasm:
            raise PackExecutableHookForbiddenError(
                detail_override=(
                    f"WASM asset {rel_path!r} requires explicit allow_wasm=true in {plugin_id!r}."
                )
            )
        if not is_wasm and not any(lower_path.endswith(ext) for ext in ALLOWED_STATIC_UI_SUFFIXES):
            raise PackExecutableHookForbiddenError(
                detail_override=f"Unsupported or forbidden UI asset suffix: {rel_path!r}."
            )
        blob = files.get(rel_path)
        if blob is None:
            raise PackInvalidArchiveError(
                detail_override=(
                    f"Declared UI asset {rel_path!r} for plugin {plugin_id!r} is missing."
                )
            )
        actual_sha = compute_sha256_digest(blob)
        claimed_raw = asset.get("asset_sha256") or asset.get("sha256") or asset.get("digest")
        if claimed_raw is not None:
            claimed_norm = _normalize_digest(str(claimed_raw))
            if claimed_norm is None or claimed_norm != actual_sha:
                raise PackInvalidArchiveError(
                    detail_override=(
                        f"UI asset {rel_path!r} SHA-256 mismatch: "
                        f"claimed {claimed_raw!r}, computed {actual_sha}."
                    )
                )
        ui_assets_specs.append(
            PackPluginUiAssetSpec(
                path=rel_path,
                asset_sha256=actual_sha,
                cas_object_key=build_plugin_asset_cas_key(actual_sha),
                mime_type=_guess_mime_type(
                    rel_path,
                    str(asset.get("mime_type")) if asset.get("mime_type") else None,
                ),
                sri=compute_sri_sha256(blob),
                byte_size=len(blob),
            )
        )

    perms_raw = raw.get("declared_permissions")
    perms = [str(p).strip().lower() for p in perms_raw] if isinstance(perms_raw, list) else ["read"]
    tools_raw = raw.get("declared_tools")
    tools = [str(t).strip() for t in tools_raw] if isinstance(tools_raw, list) else []
    act_raw = raw.get("activationEvents") or raw.get("activation_events")
    activations = [str(a).strip() for a in act_raw] if isinstance(act_raw, list) else []

    try:
        return PackAssistantPluginSpec(
            plugin_id=plugin_id,
            name=name,
            version=version,
            description=str(raw.get("description") or ""),
            runtime_tier=runtime_tier,
            activation_events=activations,
            contributes=_parse_contributions(raw),
            declared_tools=tools,
            declared_permissions=perms or ["read"],
            allow_wasm=allow_wasm,
            ui_uri=str(raw["ui_uri"]).strip() if raw.get("ui_uri") else None,
            ui_assets=ui_assets_specs,
            raw_manifest=dict(raw),
        )
    except ValidationError as exc:
        raise PackInvalidArchiveError(
            detail_override=f"Invalid assistant plugin manifest {source_path!r}: {exc}"
        ) from exc


def parse_assistant_plugins_from_files(
    *,
    x_orcia: Mapping[str, Any],
    files: Mapping[str, bytes],
    default_version: str,
) -> list[PackAssistantPluginSpec]:
    """Parse assistant plugins declared via `x-orcia.assistant_plugins` & `orcia-plugin.json`."""
    specs: list[PackAssistantPluginSpec] = []
    seen_ids: set[str] = set()

    raw_x_plugins = x_orcia.get("assistant_plugins")
    if raw_x_plugins is not None:
        if not isinstance(raw_x_plugins, list):
            raise PackInvalidArchiveError(
                detail_override="x-orcia.assistant_plugins in apm.yml must be a list."
            )
        for item in raw_x_plugins:
            if not isinstance(item, Mapping):
                raise PackInvalidArchiveError(
                    detail_override="Each entry in x-orcia.assistant_plugins must be a mapping."
                )
            spec = parse_assistant_plugin_entry(
                item, files=files, source_path="apm.yml", default_version=default_version
            )
            if spec.plugin_id not in seen_ids:
                seen_ids.add(spec.plugin_id)
                specs.append(spec)

    for rel_path in sorted(files.keys()):
        basename = posixpath.basename(rel_path).lower()
        if basename != "orcia-plugin.json":
            continue
        try:
            parsed = json.loads(files[rel_path].decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise PackInvalidArchiveError(
                detail_override=f"Malformed JSON in {rel_path!r}: {exc}"
            ) from exc
        _assert_no_python_imports(parsed, source_path=rel_path)
        for entry in _extract_raw_plugin_entries(parsed, source_path=rel_path):
            spec = parse_assistant_plugin_entry(
                entry, files=files, source_path=rel_path, default_version=default_version
            )
            if spec.plugin_id in seen_ids:
                continue
            seen_ids.add(spec.plugin_id)
            specs.append(spec)

    return specs


def serialize_plugin_for_manifest_json(spec: PackAssistantPluginSpec) -> dict[str, Any]:
    """Serialize plugin metadata for `declarative_pack_bundles.manifest_jsonb`."""
    return {
        "plugin_id": spec.plugin_id,
        "name": spec.name,
        "version": spec.version,
        "description": spec.description,
        "runtime_tier": spec.runtime_tier.value,
        "activation_events": list(spec.activation_events),
        "contributes": spec.contributes.model_dump(mode="json"),
        "declared_tools": list(spec.declared_tools),
        "declared_permissions": list(spec.declared_permissions),
        "allow_wasm": spec.allow_wasm,
        "ui_uri": spec.ui_uri,
        "ui_assets": [asset.model_dump(mode="json") for asset in spec.ui_assets],
    }


__all__ = [
    "ALLOWED_STATIC_UI_SUFFIXES",
    "FORBIDDEN_PYTHON_KEYS",
    "extract_declared_plugin_asset_allowlist",
    "parse_assistant_plugin_entry",
    "parse_assistant_plugins_from_files",
    "serialize_plugin_for_manifest_json",
]
