---
title: 'Phase 3 Pack Plugin Manifest, MCP Apps and Admin UI'
type: feature
ticket: '5'
created: '2026-12-19'
status: done
baseline_revision: '77ca0b55b3e5d1ef72ad080723822dfbc06155da' # pragma: allowlist secret
plan_conv_id: 'ca165635-0628-435e-a85a-5dd88bafbe1d'
route: full
route_source: pinned
risk: high
review: quick
review_source: inline
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md
  - packages/orcia-core/src/orcia_core/packs/models.py
  - packages/orcia-core/src/orcia_core/packs/ports.py
  - packages/orcia-core/src/orcia_core/packs/import_service.py
  - packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py
  - packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py
  - apps/api/src/orcia_api/routers/packs.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-13`, `REQ-14`, `REQ-15`, `REQ-16` | `OKR-4` | `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`

**Problem:** Business Packs cannot yet declare `ASSISTANT_PLUGIN` (`orcia-plugin.json`) entities, store/serve per-asset Tier 2 Webview bundles from SeaweedFS CAS with SHA-256 verification, render CAS-pinned MCP App `ui://` resources in `<PluginWebviewFrame />`, or manage Tier 2 digest approvals inside existing `/admin` and Space views.

**Approach:** Extend `PackDraftEntityType` + `ApmPackCodec` + `PackCasStoragePort` (`cas/plugins/<sha256>`), add digest-verified `/plugin-assets/{asset_sha256}` and CAS-pinned MCP App `ui://` resolution/pinning endpoints, wire `audit_ledger` governance/security events (keeping UI telemetry in `structlog`/OTel), and surface Tier badges plus Approve/Revoke controls inside existing `/admin` and Space screens.

## Boundaries & Constraints

**Always:** `INV-1` (reuse `declarative_pack_bundles`, `PackCasStoragePort`, `workspace_pack_activations`, `platform_settings`, `audit_ledger`; zero parallel tables/auth/tabs), `INV-2` (zero `dangerouslySetInnerHTML`, opaque `sandbox="allow-scripts"`, zero-egress CSP without `navigate-to 'none'` or `'unsafe-eval'`), `INV-3` (`lint-imports = 0`, zero dynamic Python imports `AD-20`, files `<= 400` L), `INV-4` (preserve Phase 0 `PREREQ-26.1..6` gates), `INV-5` (`AD-17` `diff-cover >= 80%`, `lint_spine.py = 0`, `pnpm site:sync` + `pnpm site:check = 0`, real PG18/SeaweedFS integration + Playwright E2E).

**Never:** No parallel plugin tables or auth paths; no new top-level `/admin` or sidebar navigation tab (`AD-14` A3); no Node `.vsix` runtime or `vscode` API shim; no unpinned remote MCP App `ui://` execution; no routine Webview load or benign syntax-error writes to `audit_ledger`; no `@orcia/api-client` or network imports inside `packages/ui`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-13 | Pack manifest round-trip | `.zip` with `x-orcia.assistant_plugins` / `orcia-plugin.json` + static UI asset | Decodes `PackDraftEntityType.ASSISTANT_PLUGIN`, pins `asset_sha256`/`cas_object_key`, exports deterministically | `422 ERR_PACK_EXECUTABLE_HOOK_FORBIDDEN` on `.py`/dynamic import; `422 ERR_PACK_INVALID_ARCHIVE` on bad asset/hash |
| REQ-14 | Valid vs tampered CAS asset | `GET /api/v1/workspaces/{ws}/packs/{bid}/plugin-assets/{sha}` | Valid returns `200` + zero-egress CSP + `X-Orcia-SRI` + `Cache-Control: private, max-age=31536000, immutable` | Tampered CAS bytes -> `409 ERR_PLUGIN_INTEGRITY_MISMATCH` + `PLUGIN_INTEGRITY_MISMATCH` audit; unapproved -> `403` |
| REQ-15 | Pinned vs drifted MCP App `ui://` | Workspace resolves `ui://app/view` with pinned vs unpinned/drifted digest | Pinned returns CAS bytes + metadata rendered in `<PluginWebviewFrame />` | Unpinned or drifted -> `422 ERR_PLUGIN_DIGEST_UNPINNED` fail-closed |
| REQ-16 | Approval/security vs benign UI noise | SecOps approve/revoke digest + security violation vs benign Mermaid syntax error | Approve/revoke writes `PLUGIN_TIER2_APPROVED`/`REVOKED`; violation writes deduplicated `PLUGIN_SECURITY_VIOLATION` (`error_fingerprint_sha256`) | Benign render error emits `structlog`/OTel only (`0` `audit_ledger` rows) |
| INV-1 | Admin & Space UI placement | `/admin` (`packs`, `connectors`) & Space (`packs`, `sources`, `agents/mcp`) | Tier badges, SHA-256, scopes, Approve/Revoke rendered in existing screens only | Zero new top-level `/admin` tabs; Space writers/observers cannot approve digests |

</frozen-after-approval>

## Code Map

Scout inventory: [scout_pack-story-phase3-pack-plugin-manifest-mcp-apps-and-admin-ui.md](../../../../../.agent_check/tmp/scout_pack-story-phase3-pack-plugin-manifest-mcp-apps-and-admin-ui.md)

- `packages/orcia-core/src/orcia_core/packs/models.py` (`278` L) + `errors.py` (`265` L) + `_error_catalog.py` -- Add `PackDraftEntityType.ASSISTANT_PLUGIN`, `PluginIntegrityMismatchError` (`409`), `PluginDigestUnpinnedError` (`422`); place new plugin Pydantic specs in `assistant_plugin_models.py`.
- `packages/orcia-core/src/orcia_core/packs/_internal/apm_codec.py` (`266` L) + `_pack_export_renderer.py` + `_pack_closure_analyzer.py` -- Wire new `_assistant_plugin_codec.py` for parse/validate/export & no-Python enforcement.
- `packages/orcia-core/src/orcia_core/packs/ports.py` (`87` L) + `_internal/seaweedfs_pack_cas.py` (`121` L) + `tests/unit/fakes/in_memory_pack_cas.py` (`40` L) -- Add `put_plugin_asset`/`get_plugin_asset`/`head_plugin_asset` (`cas/plugins/<sha256>`).
- `packages/orcia-core/src/orcia_core/packs/import_service.py` (`295` L) + `_internal/_sql_pack_import_tx.py` (`239` L) + `_sql_pack_publish_export.py` (`253` L) + `slot_guard.py` + `_sql_workspace_pack_views.py` -- Upload per-asset CAS blobs, enrich pack audit metadata, snapshot pinned plugin assets in `run_lock_manifests`.
- `packages/orcia-core/src/orcia_core/permissions/platform_settings.py` + `_tier2_allowlist.py` -- Reuse `GLOBAL/global/packs/tier2_plugin_approved_digests` (`If-Match`, `approved_digests`, optional `pinned_mcp_apps`).
- `packages/orcia-core/src/orcia_core/observability/fingerprint.py` -- Reuse `compute_error_fingerprint_sha256` for `PLUGIN_SECURITY_VIOLATION` deduplication.
- `apps/api/src/orcia_api/routers/_router_registry.py`, `settings_and_studio.py`, `_tier2_plugin_guards.py` (`300` L), `_workspace_packs_guards.py` (`247` L) -- Mount new `plugin_assets.py` and `mcp_app_resources.py` routers; emit `PLUGIN_TIER2_APPROVED`/`REVOKED` on allowlist patch.
- `packages/ui/src/components/PluginWebviewFrame.tsx` (`378` L) + `pluginWebviewProtocol.ts` (`339` L) -- Reuse as-is; add pure `plugins/McpAppWebviewCard.tsx` + `plugins/mcpAppMimePlugin.tsx` (zero network imports).
- `apps/web/src/routes/settings.tsx` (`212` L, tabs: `iam`, `authentication`, `models`, `packs`, `connectors` — do NOT add tab), `SettingsPacksSection.tsx` (`185` L), `features/settings/packs/PacksRegistryPage.tsx` (`143` L), `features/admin/connectors/AdminConnectorsMcpBenchSection.tsx` (`193` L), `routes/SpacePacksRouteView.tsx`, `routes/SpaceSecondaryRouteViews.tsx`, `features/catalog/index.tsx` (`278` L) -- Embed Tier badges & Approve/Revoke panels without exceeding `400` L.

## Tasks & Acceptance

**Execution:**
- [ ] `packages/orcia-core/src/orcia_core/packs/{assistant_plugin_models.py,models.py,errors.py,_error_catalog.py,_internal/_assistant_plugin_codec.py,_internal/apm_codec.py,_internal/_pack_export_renderer.py,_internal/_pack_closure_analyzer.py}` -- Implement `PackDraftEntityType.ASSISTANT_PLUGIN`, plugin manifest models, `409`/`422` domain errors, and `ApmPackCodec` round-trip with zero dynamic Python imports -- satisfies `REQ-13`, `INV-3`.
- [ ] `packages/orcia-core/src/orcia_core/packs/{ports.py,_internal/seaweedfs_pack_cas.py,import_service.py,slot_guard.py,_internal/_sql_pack_import_tx.py,_internal/_sql_pack_publish_export.py,_internal/_sql_workspace_pack_views.py,_internal/_sql_pack_plugin_lookup.py}` & `tests/unit/fakes/in_memory_pack_cas.py` -- Store/read `cas/plugins/<sha256>` via `PackCasStoragePort`, pin `asset_sha256` in `manifest_jsonb` + `run_lock_manifests`, enrich lifecycle `audit_ledger` metadata (`plugin_ids`, `plugin_tiers`, `asset_sha256_map`, `cas_object_key`) -- satisfies `REQ-14`, `REQ-16`, `INV-1`.
- [ ] `packages/orcia-core/src/orcia_core/permissions/_tier2_allowlist.py`, `packages/orcia-core/src/orcia_core/orchestration/mcp_app_pinning.py`, `apps/api/src/orcia_api/routers/{plugin_assets.py,mcp_app_resources.py,settings_and_studio.py,_router_registry.py}` & `apps/api/src/orcia_api/schemas/{packs.py,plugin_assets.py}` -- Add `GET .../plugin-assets/{asset_sha256}` (CSP, SRI, `immutable`, `409` tamper + audit), `POST /api/v1/admin/mcp-apps/pin` + `POST /api/v1/workspaces/{ws}/mcp-apps/resolve` (`422 ERR_PLUGIN_DIGEST_UNPINNED`), `POST .../plugin-security-events` (`error_fingerprint_sha256` dedup), and `PLUGIN_TIER2_APPROVED`/`REVOKED` audit logging on allowlist mutations -- satisfies `REQ-14`, `REQ-15`, `REQ-16`.
- [ ] `packages/api-client/` + `openapi.json` + Vitest OpenAPI mocks + `docs/` (`pnpm site:sync`) -- Regenerate OpenAPI schema, `@orcia/api-client` SDK, Vitest mock handlers, and synced route/capability catalog -- satisfies `INV-5`, `R-CORE-11`.
- [ ] `packages/ui/src/components/plugins/{McpAppWebviewCard.tsx,mcpAppMimePlugin.tsx}` & `packages/ui/src/index.ts` -- Render CAS-pinned MCP App `ui://` and typed MIME outputs inside `<PluginWebviewFrame />` with zero `dangerouslySetInnerHTML` and zero network calls -- satisfies `REQ-15`, `INV-2`.
- [ ] `apps/web/src/features/{settings/packs/Tier2PluginGovernancePanel.tsx,admin/connectors/AdminMcpAppPinningPanel.tsx,spaces/PluginRuntimeTierBadges.tsx,assistant/usePinnedMcpAppResource.ts}` + existing `/admin` (`SettingsPacksSection`, `AdminConnectorsMcpBenchSection`) & Space (`Packs`, `Sources`, `Agents/MCP Exposure`) views + i18n (`fr`/`en`) -- Surface Runtime Tier badges, pinned SHA-256, declared scopes, and SecOps/Admin Approve/Revoke (`If-Match`) controls with zero new top-level tabs -- satisfies `REQ-15`, `REQ-16`, `INV-1`.
- [ ] Tests (`L1a`, `L1b`, `L2` PG18+SeaweedFS, `Security`, `L5` Playwright E2E) -- Cover all I/O matrix cases, negative RBAC/tamper/drift checks, `audit_ledger` vs `structlog` separation, and UI controls -- satisfies `INV-5`.

**Acceptance Criteria:**
- REQ-13: WHEN a `.zip` pack with `x-orcia.assistant_plugins` or `orcia-plugin.json` is imported and exported, the system shall persist `PackDraftEntityType.ASSISTANT_PLUGIN` metadata in `declarative_pack_bundles`, round-trip deterministically, and reject any dynamic Python import (`422`).
- REQ-14: WHEN `GET /api/v1/workspaces/{ws}/packs/{bid}/plugin-assets/{sha}` is requested for an active `PUBLISHED` approved asset, the system shall return `200` with zero-egress CSP, `X-Orcia-SRI`, and `Cache-Control: immutable`, AND WHEN CAS bytes diverge from `{sha}`, fail closed with `409 ERR_PLUGIN_INTEGRITY_MISMATCH` and record `PLUGIN_INTEGRITY_MISMATCH` in `audit_ledger`.
- REQ-15: WHEN an unpinned or drifted MCP App `ui://` resource is requested, the system shall fail closed with `422 ERR_PLUGIN_DIGEST_UNPINNED`, AND WHEN pinned in CAS/manifest, render inside `<PluginWebviewFrame />`.
- REQ-16: WHEN SecOps/Admin approves or revokes a Tier 2 digest in existing `/admin` (`Global Packs` or `Connectors/MCP Bench`), the system shall write `PLUGIN_TIER2_APPROVED`/`PLUGIN_TIER2_REVOKED` to `audit_ledger` without adding top-level tabs, AND WHEN benign render errors or routine Webview loads occur, emit only `structlog`/OTel with zero `audit_ledger` rows.

## Implementation Notes

- Placed `mcp_app_pinning.py` under `packages/orcia-core/src/orcia_core/packs/mcp_app_pinning.py` (instead of `orchestration/`) to uphold `AD-19` Contract 2 (`lint-imports`: 5 kept, 0 broken).
- Router registry lives at `apps/api/src/orcia_api/_router_registry.py`; registered `plugin_assets_router` and `mcp_app_resources_router`.
- Reused `platform_settings` key `GLOBAL/global/packs/tier2_plugin_approved_digests` (`If-Match` strict, `ensure_tier2_plugin_allowlist_setting()`) without inflating `platform_settings.py` (`406` L).
- Added `packages/api-client/src/domains/pluginAssets.ts` including `patchTier2PluginAllowlist` targeting `PATCH /api/v1/settings/entries`.
- Embedded `Tier2PluginGovernancePanel`, `AdminMcpAppPinningPanel`, and `PluginRuntimeTierBadges` strictly inside existing `/admin` (`packs`, `connectors`) and Space (`Packs`, `Sources`, `Agents/MCP Exposure`) screens; `VALID_SETTINGS_TABS` remains `["iam", "authentication", "models", "packs", "connectors"]`.
- Passed all `@orcia/web` static AST audits (anti-jargon, i18n zero-exemption AST, CSS token isolation, anti-LastPass input attributes, zero-silent-catches).

## Plan Change Log

## Review Triage Log

- Quick flash review lens (`fce3aaca-1785-449a-b87a-6ccb44cecb52`) on `diff-77ca0b55b3e5.diff` surfaced 6 findings; all 6 fixed:
  1. Preserved `execute_approved_digests` (+ `pinned_mcp_apps`) in `AdminMcpAppListResponse`, `patchTier2PluginAllowlist`, `Tier2PluginGovernancePanel`, and server-side `_settings_ingestion_helpers.py`.
  2. Made `revoke_pinned_mcp_app` no-op when URI is absent and skip discarding shared digests still referenced by other pinned MCP Apps.
  3. Restricted `GET /api/v1/admin/mcp-apps` to `PLATFORM_ADMIN`/`SECOPS`.
  4. Validated `If-Match` (`428`/`412` `SettingsVersionConflictError`) before writing to SeaweedFS CAS in `pin_mcp_app_snapshot`.
  5. Bounded `_SEEN_SECURITY_FINGERPRINTS` with `OrderedDict` (max 10,000 FIFO eviction).
  6. Rejected binary `application/wasm` in `resolve_pinned_mcp_app` UTF-8 response and fixed `useCallback` dependencies in `Tier2PluginGovernancePanel` and `AdminMcpAppPinningPanel`.

## Design Notes

- **Zero Parallel Storage (`INV-1`):** Reuse `GLOBAL/global/packs/tier2_plugin_approved_digests` (`platform_settings`, `If-Match` + `SettingsChanged` outbox) extending its `value_jsonb` with optional `pinned_mcp_apps` map alongside `approved_digests` and `execute_approved_digests`.
- **File-Size Cap (`<= 400` L):** Existing routers/views (`apm_codec.py` 266 L, `workspace_packs.py` 255 L, `PluginWebviewFrame.tsx` 378 L) are near ceiling; isolate new Story 5 logic in dedicated modules (`_assistant_plugin_codec.py`, `plugin_assets.py`, `mcp_app_resources.py`, `McpAppWebviewCard.tsx`, `Tier2PluginGovernancePanel.tsx`, `AdminMcpAppPinningPanel.tsx`).
- **CSP Reuse (`INV-2`):** Build `/plugin-assets/*` zero-egress CSP via a shared helper in `apps/api/src/orcia_api/middleware/security_headers.py` (omitting `navigate-to 'none'` and `'unsafe-eval'`; allowing `wasm-unsafe-eval` only if `allow_wasm=True`), overriding middleware `setdefault`.
- **E2E Capability Parity & Audit Registration:** Give `apps/web/e2e/35-ad26-phase3-admin-digests-and-mcp-apps.spec.ts` a valid line-1 `/** @uj ... | @cap ... */` header with strict 1:1 parity in `docs/product/capabilities.yaml`, run `.venv/bin/python scripts/generate_capabilities_index.py`, `pnpm site:sync`, and `pnpm site:check`, and register the spec in `tests/unit/test_e2e_sql_coverage_audit.py`.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Rationale / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | Create | `tests/unit/packs/test_ad26_phase3_plugin_manifest_and_cas.py`, `tests/unit/test_ad26_phase3_mcp_apps_and_audit.py` | Verifies `REQ-13` codec/no-Python, `REQ-14` CAS hash & SRI, `REQ-15` `ui://` pin/drift `422`, `REQ-16` audit dedup vs `structlog`. |
| L1b | Create | `packages/ui/src/__tests__/mcp-app-webview-card.test.tsx`, `apps/web/src/__tests__/ad26-phase3-admin-and-space-plugins.test.tsx` | Verifies `<McpAppWebviewCard />` zero-egress/no-`dangerouslySetInnerHTML`, `/admin` Approve/Revoke (`If-Match`), Space Tier badges, zero new top-level tabs. |
| L2 | Create | `tests/integration/api/test_ad26_phase3_plugin_assets_and_mcp_apps_postgres18.py` (`SharedIntegrationTopology` PG18 + SeaweedFS) | Proves real PG18 `declarative_pack_bundles`/`run_lock_manifests`/`audit_ledger` + SeaweedFS `cas/plugins/<sha256>` `200` vs `409` tamper + `422` unpinned `ui://`. |
| L3 | Extend | `tests/contract/test_openapi_contract.py` | Verifies OpenAPI 3.1 contract parity for new `/plugin-assets/*` and `/mcp-apps/*` routes. |
| L4 | N/A | N/A | No live LLM invocation changed in Story 5. |
| Security | Extend | `tests/unit/packs/test_ad26_phase3_plugin_manifest_and_cas.py`, `tests/integration/api/test_ad26_phase3_plugin_assets_and_mcp_apps_postgres18.py` | Negative matrix: dynamic `.py` import block, `409` tamper, `422` unpinned/drifted `ui://`, non-admin approve `403`, observer read-only, `error_fingerprint_sha256` dedup. |
| L5 | Create | `apps/web/e2e/35-ad26-phase3-admin-digests-and-mcp-apps.spec.ts` | Proves `/admin` SecOps digest approve/revoke -> `audit_ledger`, pinned `ui://` rendering in `<PluginWebviewFrame />`, benign Mermaid syntax error producing `0` `audit_ledger` rows, and unchanged top-level `/admin` tabs. |

**Commands:**
- `.venv/bin/lint-imports` -- expected: `0` violations
- `.venv/bin/pytest tests/unit/packs/test_ad26_phase3_plugin_manifest_and_cas.py tests/unit/test_ad26_phase3_mcp_apps_and_audit.py tests/contract/test_openapi_contract.py tests/unit/test_e2e_sql_coverage_audit.py` -- expected: all green
- `.venv/bin/pytest tests/integration/api/test_ad26_phase3_plugin_assets_and_mcp_apps_postgres18.py` -- expected: real PG18 + SeaweedFS green
- `pnpm --filter @orcia/ui test` & `pnpm --filter @orcia/web test` -- expected: all green
- `.venv/bin/python scripts/generate_capabilities_index.py` & `pnpm site:sync` & `pnpm site:check` -- expected: exit `0`
- `pnpm --filter @orcia/web exec playwright test e2e/35-ad26-phase3-admin-digests-and-mcp-apps.spec.ts --project=desktop-cockpit` -- expected: all green
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id story-phase3-pack-plugin-manifest-mcp-apps-and-admin-ui` -- expected: gate pass & `diff-cover >= 80%`
