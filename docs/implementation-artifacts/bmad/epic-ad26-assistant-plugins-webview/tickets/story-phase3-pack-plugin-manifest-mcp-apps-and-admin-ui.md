---
id: 5
type: story
title: "Phase 3 Pack Plugin Manifest MCP Apps and Admin UI"
parent: "epic-ad26-assistant-plugins-webview"
covers: [REQ-13, REQ-14, REQ-15, REQ-16]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context:
  - docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md
  - packages/orcia-core/src/orcia_core/packs/models.py
  - packages/orcia-core/src/orcia_core/packs/ports.py
  - packages/orcia-core/src/orcia_core/packs/import_service.py
  - packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py
  - packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py
  - apps/api/src/orcia_api/routers/packs.py
after: [4]
refined: true
hitl: false
risk: high
---

# Phase 3 Pack Plugin Manifest MCP Apps and Admin UI

## Description

Completes `AD-26` by formalizing `orcia-plugin.json` as `PackDraftEntityType.ASSISTANT_PLUGIN` inside Business Packs (`CAP-150`), adding per-asset SeaweedFS CAS SHA-256 pinning and digest-verified serving, enabling CAS-pinned MCP App `ui://` rendering for VS Code/Claude/Cursor ecosystem interoperability, recording governance/security plugin events in `audit_ledger` (keeping routine telemetry in `structlog`/OTel), and integrating Tier badges plus digest approve/revoke controls into existing `/admin` and Space UI screens.

## Requirements

- **REQ-13 (OKR-4) — `PackDraftEntityType.ASSISTANT_PLUGIN` Manifest:** Extend `PackDraftEntityType` in `packs/models.py` and `ApmPackCodec` to parse, validate, and export `x-orcia.assistant_plugins` / `orcia-plugin.json` declarations (activation events, fence/inline/MIME contributions, `runtime_tier`, `declared_tools`, `promptCapabilities`) with zero dynamic Python imports (`AD-20`).
- **REQ-14 (OKR-4) — Per-Asset SeaweedFS CAS & Integrity Route:** Hash and store Tier 2 Webview assets under `cas/plugins/<sha256>` via `PackCasStoragePort`, pin `asset_sha256` inside immutable `PUBLISHED` `declarative_pack_bundles.manifest_jsonb` and `run_lock_manifests`, and serve via `GET /api/v1/workspaces/<ws_id>/packs/<bundle_id>/plugin-assets/<asset_sha256>` verifying `ScopeAccessGuard`, active pack status, `sha256(bytes) == asset_sha256` (`HTTP 409 ERR_PLUGIN_INTEGRITY_MISMATCH`), zero-egress CSP HTTP header, SRI, and `Cache-Control: immutable`.
- **REQ-15 (OKR-4) — CAS-Pinned MCP Apps (`ui://`):** Render MCP App `ui://` resources and typed MIME outputs inside `<PluginWebviewFrame />` only when snapshot-pinned in CAS/manifest (mandatory for `C2`/`C3` workspaces); unpinned or drifted upstream resources fail closed with `HTTP 422 ERR_PLUGIN_DIGEST_UNPINNED`.
- **REQ-16 (OKR-4) — Audit Events & Existing Admin/Space UI Integration:** Record enriched lifecycle events (`PACK_IMPORTED/PUBLISHED/ACTIVATED/DEACTIVATED`) plus `PLUGIN_TIER2_APPROVED`, `PLUGIN_TIER2_REVOKED`, `PLUGIN_INTEGRITY_MISMATCH`, and `PLUGIN_SECURITY_VIOLATION` (deduplicated via `error_fingerprint_sha256`) in `audit_ledger`; emit routine Webview loads and benign render errors strictly to `structlog`/OTel. Expose `Runtime Tier` badges, pinned SHA-256, declared scopes, and Approve/Revoke Digest actions exclusively inside existing `/admin` (`Global Packs`, `Connectors/MCP Bench`) and Space (`Packs`, `Sources`, `Agents/MCP Exposure`) views.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Zero parallel plugin tables, auth subsystems, or new top-level sidebar/admin tabs (`AD-14` A3).
- No dynamic Python imports inside Packs (`AD-20`) and no unpinned remote MCP App script execution (`AD-5`).
- Run OpenAPI regeneration if routes/DTOs change, and `pnpm site:sync` + `pnpm site:check` when adding routes/capabilities (`R-CORE-11`).

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-13 | Given a `.zip` pack containing `x-orcia.assistant_plugins` / `orcia-plugin.json`, when imported and exported, then manifest round-trips cleanly with zero dynamic Python imports | `PackDraftEntityType.ASSISTANT_PLUGIN` persisted in `declarative_pack_bundles` | `L1a` codec + `L2` PG18 round-trip test |
| REQ-14 | Given a pinned Tier 2 asset vs. a tampered CAS blob, when `GET .../plugin-assets/<asset_sha256>` is called, then valid returns `200` with CSP + `immutable` and tampered returns `409` + `PLUGIN_INTEGRITY_MISMATCH` | `200` on match; `409 ERR_PLUGIN_INTEGRITY_MISMATCH` + `audit_ledger` entry on tamper | `L2` `testcontainers` PG18 + SeaweedFS test |
| REQ-15 | Given an unpinned or drifted MCP App `ui://` resource, when requested, then execution fails closed with `422 ERR_PLUGIN_DIGEST_UNPINNED` | `422` denial; pinned `ui://` renders inside `<PluginWebviewFrame />` | `L2` integration + Playwright E2E test |
| REQ-16 | Given SecOps digest approve/revoke in `/admin` and benign Mermaid syntax error, when executed, then approval writes `audit_ledger` and syntax error emits only `structlog`/OTel | Zero benign UI noise in `audit_ledger`; no new top-level admin tabs | Playwright E2E + `audit_ledger` assertion |

Verify: AD-17 impacted layers: `core`, `api`, `api-client`, `web` (Playwright E2E), `docs` (`site:sync`/`site:check`). Run targeted `pytest` (`testcontainers`), Vitest, Playwright, and `diff-cover >= 80%`.

## References

- adr — `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md`, Rules 1, 2, 4, 7, 8
- packs — `packages/orcia-core/src/orcia_core/packs/import_service.py` & `workspace_packs_service.py`
- mcp — `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py`

## Notes

- Depends on Story 4 (`after = [4]`).
- Planned new files (intentionally omitted from `context:` until created): asset-serving router helper under `apps/api/src/orcia_api/routers/`, OpenAPI schema additions under `apps/api/src/orcia_api/schemas/`, and associated tests.
