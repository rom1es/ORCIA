"""L1a + Security tests for AD-26 Phase 3 plugin manifest codec, CAS & SRI (`REQ-13`, `REQ-14`)."""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import zipfile

import pytest
import yaml  # type: ignore[import-untyped]
from tests.unit.fakes.in_memory_pack_cas import InMemoryPackCasStorage

from orcia_core.packs import (
    ApmPackCodec,
    PackDraftEntityType,
    PackExecutableHookForbiddenError,
    PackInvalidArchiveError,
    PluginIntegrityMismatchError,
    PluginRuntimeTier,
    build_plugin_asset_cas_key,
    compute_sha256_digest,
    compute_sri_sha256,
)
from orcia_core.packs._internal._sql_pack_plugin_lookup import (
    extract_pinned_plugin_assets_from_manifest,
    extract_plugin_audit_metadata_from_specs,
)
from orcia_core.packs.mcp_app_pinning import verify_plugin_asset_bytes


def _make_zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, blob in sorted(files.items()):
            zf.writestr(rel, blob)
    return buf.getvalue()


def test_assistant_plugin_manifest_roundtrip_via_x_orcia_and_orcia_plugin_json() -> None:
    ui_js = b"export const render = (el) => { el.textContent = 'ok'; };\n"
    ui_sha = compute_sha256_digest(ui_js)
    apm = {
        "name": "Acme Visual Pack",
        "version": "1.2.0",
        "description": "Plugin pack",
        "x-orcia": {
            "id": "orcia-pack-acme-visual",
            "slug": "acme-visual",
            "bundle_kind": "IMPORTED",
            "scope_type": "BU",
            "scope_id": "bu-eng",
            "assistant_plugins": [
                {
                    "plugin_id": "acme.chart",
                    "name": "Acme Chart",
                    "version": "1.2.0",
                    "runtime_tier": "TIER_2_WEBVIEW",
                    "activationEvents": ["onFence:acme-chart"],
                    "contributes": {
                        "fences": ["acme-chart"],
                        "inlineSyntax": [],
                        "mimeTypes": ["application/vnd.acme.chart+json"],
                        "promptCapabilities": "Emit ```acme-chart``` blocks for KPI charts.",
                    },
                    "declared_tools": ["read_kpi"],
                    "declared_permissions": ["read"],
                    "ui_assets": [
                        {
                            "path": "ui/chart.js",
                            "asset_sha256": ui_sha,
                            "mime_type": "text/javascript; charset=utf-8",
                        }
                    ],
                }
            ],
        },
    }
    plugin_json = {
        "plugin_id": "acme.math",
        "name": "Acme Math",
        "version": "1.0.0",
        "runtime_tier": "TIER_1_REACT",
        "contributes": {"inlineSyntax": ["$...$"]},
    }
    zip_bytes = _make_zip(
        {
            "apm.yml": yaml.safe_dump(apm, sort_keys=True).encode("utf-8"),
            "orcia-plugin.json": json.dumps(plugin_json, sort_keys=True).encode("utf-8"),
            "ui/chart.js": ui_js,
        }
    )

    codec = ApmPackCodec()
    bundle = codec.decode_zip_bytes(zip_bytes)

    assert PackDraftEntityType.ASSISTANT_PLUGIN.value == "ASSISTANT_PLUGIN"
    assert len(bundle.assistant_plugins) == 2
    chart = next(p for p in bundle.assistant_plugins if p.plugin_id == "acme.chart")
    assert chart.runtime_tier == PluginRuntimeTier.TIER_2_WEBVIEW
    assert chart.is_tier2 is True
    assert chart.declared_tools == ["read_kpi"]
    assert len(chart.ui_assets) == 1
    assert chart.ui_assets[0].asset_sha256 == ui_sha
    assert chart.ui_assets[0].cas_object_key == build_plugin_asset_cas_key(ui_sha)
    assert chart.ui_assets[0].sri == compute_sri_sha256(ui_js)

    # Round-trip deterministically
    reencoded = codec.encode_zip_bytes(bundle)
    redecoded = codec.decode_zip_bytes(reencoded)
    assert redecoded.archive_sha256 == bundle.archive_sha256
    assert [p.plugin_id for p in redecoded.assistant_plugins] == ["acme.chart", "acme.math"]

    audit_meta = extract_plugin_audit_metadata_from_specs(bundle.assistant_plugins)
    assert audit_meta["plugin_ids"] == ["acme.chart", "acme.math"]
    assert audit_meta["plugin_tiers"]["acme.chart"] == "TIER_2_WEBVIEW"
    assert audit_meta["cas_object_key"] == build_plugin_asset_cas_key(ui_sha)

    pinned = extract_pinned_plugin_assets_from_manifest(
        {"assistant_plugins": [chart.model_dump(mode="json")]}
    )
    assert len(pinned) == 1
    assert pinned[0]["asset_sha256"] == ui_sha


@pytest.mark.parametrize(
    "bad_manifest",
    [
        {"plugin_id": "bad.py", "python_module": "os.system"},
        {"plugin_id": "bad.ep", "entry_points": "orcia.evil"},
        {"plugin_id": "bad.ref", "description": "uses importlib.import_module"},
        {"plugin_id": "bad.file", "description": "run evil.py"},
    ],
)
def test_plugin_codec_rejects_dynamic_python_imports(bad_manifest: dict[str, object]) -> None:
    apm = {
        "name": "Bad Pack",
        "version": "1.0.0",
        "x-orcia": {"slug": "bad-pack", "scope_type": "BU", "scope_id": "bu-1"},
    }
    zip_bytes = _make_zip(
        {
            "apm.yml": yaml.safe_dump(apm).encode("utf-8"),
            "orcia-plugin.json": json.dumps(bad_manifest).encode("utf-8"),
        }
    )
    with pytest.raises(PackExecutableHookForbiddenError):
        ApmPackCodec().decode_zip_bytes(zip_bytes)


def test_plugin_codec_blocks_undeclared_js_and_hash_mismatch_and_wasm_without_flag() -> None:
    apm = {
        "name": "Js Pack",
        "version": "1.0.0",
        "x-orcia": {"slug": "js-pack", "scope_type": "BU", "scope_id": "bu-1"},
    }
    # Undeclared .js MUST remain blocked
    undeclared_zip = _make_zip(
        {
            "apm.yml": yaml.safe_dump(apm).encode("utf-8"),
            "ui/rogue.js": b"alert(1);",
        }
    )
    with pytest.raises(PackExecutableHookForbiddenError):
        ApmPackCodec().decode_zip_bytes(undeclared_zip)

    # Declared asset with wrong SHA-256 MUST fail closed
    apm_bad_sha = {
        "name": "Bad Sha Pack",
        "version": "1.0.0",
        "x-orcia": {
            "slug": "bad-sha",
            "scope_type": "BU",
            "scope_id": "bu-1",
            "assistant_plugins": [
                {
                    "plugin_id": "acme.bad",
                    "runtime_tier": "TIER_2_WEBVIEW",
                    "ui_assets": [
                        {"path": "ui/app.js", "asset_sha256": f"sha256:{'0' * 64}"},
                    ],
                }
            ],
        },
    }
    bad_sha_zip = _make_zip(
        {
            "apm.yml": yaml.safe_dump(apm_bad_sha).encode("utf-8"),
            "ui/app.js": b"console.log('hi');",
        }
    )
    with pytest.raises(PackInvalidArchiveError):
        ApmPackCodec().decode_zip_bytes(bad_sha_zip)

    # WASM without allow_wasm=True MUST fail closed
    wasm_bytes = b"\x00asm\x01\x00\x00\x00"
    apm_wasm_denied = {
        "name": "Wasm Denied",
        "version": "1.0.0",
        "x-orcia": {
            "slug": "wasm-denied",
            "scope_type": "BU",
            "scope_id": "bu-1",
            "assistant_plugins": [
                {
                    "plugin_id": "acme.wasm",
                    "runtime_tier": "TIER_2_WEBVIEW",
                    "allow_wasm": False,
                    "ui_assets": [{"path": "ui/mod.wasm"}],
                }
            ],
        },
    }
    with pytest.raises(PackExecutableHookForbiddenError):
        ApmPackCodec().decode_zip_bytes(
            _make_zip(
                {
                    "apm.yml": yaml.safe_dump(apm_wasm_denied).encode("utf-8"),
                    "ui/mod.wasm": wasm_bytes,
                }
            )
        )

    # WASM WITH allow_wasm=True passes
    apm_wasm_ok = {
        "name": "Wasm OK",
        "version": "1.0.0",
        "x-orcia": {
            "slug": "wasm-ok",
            "scope_type": "BU",
            "scope_id": "bu-1",
            "assistant_plugins": [
                {
                    "plugin_id": "acme.wasm",
                    "runtime_tier": "TIER_2_WEBVIEW",
                    "allow_wasm": True,
                    "ui_assets": [{"path": "ui/mod.wasm"}],
                }
            ],
        },
    }
    ok_bundle = ApmPackCodec().decode_zip_bytes(
        _make_zip(
            {
                "apm.yml": yaml.safe_dump(apm_wasm_ok).encode("utf-8"),
                "ui/mod.wasm": wasm_bytes,
            }
        )
    )
    assert ok_bundle.assistant_plugins[0].allow_wasm is True


def test_in_memory_pack_cas_plugin_assets_and_integrity_verification() -> None:
    cas = InMemoryPackCasStorage()
    payload = b"const safe = true;"
    digest = compute_sha256_digest(payload)

    async def _run() -> str:
        key = await cas.put_plugin_asset(
            asset_sha256=digest, content=payload, content_type="text/javascript"
        )
        assert await cas.head_plugin_asset(key) is True
        fetched = await cas.get_plugin_asset(key)
        assert fetched == payload
        return key

    cas_key = asyncio.run(_run())
    assert cas_key == f"cas/plugins/{hashlib.sha256(payload).hexdigest()}"

    verified_sha, sri = verify_plugin_asset_bytes(
        content=payload, expected_sha256=digest, cas_object_key=cas_key
    )
    assert verified_sha == digest
    assert sri.startswith("sha256-")

    with pytest.raises(PluginIntegrityMismatchError):
        verify_plugin_asset_bytes(
            content=b"tampered!", expected_sha256=digest, cas_object_key=cas_key
        )
