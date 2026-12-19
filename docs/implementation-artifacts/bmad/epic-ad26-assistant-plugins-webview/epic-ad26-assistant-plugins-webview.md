---
type: epic
title: "AD-26 Governed Assistant Plugins & Zero-Egress Webview"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
sources:
  - docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md
  - docs/architecture/ARCHITECTURE-SPINE.md
  - infra/docker/nginx.conf
  - apps/api/src/orcia_api/main.py
  - packages/orcia-core/src/orcia_core/agents/governed_tool_router.py
  - packages/orcia-core/src/orcia_core/gates/pii_scrubber.py
  - packages/orcia-core/src/orcia_core/packs/models.py
  - packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py
  - packages/ui/src/components/FormattedMarkdownContent.tsx
companions: []
after: []
refined: true
risk: high
---

# AD-26 Governed Assistant Plugins & Zero-Egress Webview

## Description

Delivers ORCIA's governed, VS Code-inspired Assistant plugin system anchored in `AD-26`, extending existing Business Packs (`CAP-150`), `GovernedAssistantToolRouter` (`AD-25`), `PiiReversibleScrubber` (`AD-10`), `platform_settings` (`AD-21`), and append-only `audit_ledger` (`AD-12`) with zero parallel security, audit, or administration stacks. Establishes six mandatory Phase 0 governance prerequisites (`PREREQ-26.1` .. `PREREQ-26.6`) as a hard blocking gate before any Tier 2 Webview or MCP App plugin ships, extracts commit `e1a36a34`'s LaTeX MathML into a Tier 1 `MarkdownPluginRegistry`, builds `<PluginWebviewFrame />` with a lazy Mermaid pilot, and unifies plugin manifests (`PackDraftEntityType.ASSISTANT_PLUGIN`) with CAS SHA-256 pinning and MCP App `ui://` support.

## Outcome

Assistant responses render rich interactive content (MathML, Mermaid diagrams, future pinned MCP Apps) safely under zero-egress browser sandboxing (`connect-src 'none'`, opaque-origin iframe) and strict server-side authorization (`passthrough`, concrete workspace UUID, `user ∩ plugin` delegation ceiling, `C2`/`C3` PII pseudonymization), managed exclusively inside existing `/admin` and Space pack/MCP screens.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Phase 0 Governance Foundations (`PREREQ-26.1` .. `PREREQ-26.6`) | Zero HTTP CSP headers; no `PiiScrubberPort`; permissive Tier 2 pack import/activation; no `plugin-tool-call` route; divergent 5-layer prompt definitions | All 6 prerequisites implemented and verified in unit/integration tests | `lint-imports = 0`; `403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED` enforced; `C2`/`C3` PII pseudonymized; SHA-256 runtime/preview parity | Automated negative security matrix covers CSP, `"scope-global"` rejection, escalation blocking, and `audit_ledger` metadata | `pytest` + `lint-imports` + Playwright header checks (`AD-17`) | `1, 2` |
| OKR-2 | Tier 1 `MarkdownPluginRegistry` & MathML Extraction | Closed `FormattedMarkdownContent.tsx` (`349` L) with inline LaTeX coupling | `MarkdownPluginRegistry` (`FencedBlockPlugin`, `InlineSyntaxPlugin`, `isStreaming`) created; MathML extracted | `FormattedMarkdownContent.tsx <= 250` L; `0` `dangerouslySetInnerHTML`; streaming-safe fallback | Existing `formatted-markdown-math.test.tsx` + new registry tests pass with zero regression | Vitest (`@orcia/ui`) | `3` |
| OKR-3 | Tier 2 Zero-Egress Webview Host & Mermaid Pilot | Raw Mermaid code blocks only; no sandboxed renderer | `<PluginWebviewFrame />` (`sandbox="allow-scripts"`, zero-egress CSP, `5s`/`256KB` cap) + lazy `mermaid` plugin | Preview/Source, Zoom, host-proxied Copy/Export SVG, syntax fallback, Layer 2/4 prompt snippet, optional validator tool | `mermaid` pinned in `ARCHITECTURE-SPINE.md` `## Stack`; Playwright verifies opaque origin & zero network egress | Vitest + Playwright E2E + `lint_spine.py` | `4` |
| OKR-4 | Unified Pack Plugin Entity, CAS-Pinned MCP Apps & Admin UI | No `ASSISTANT_PLUGIN` entity, per-asset CAS route, or SecOps digest approval UI | `PackDraftEntityType.ASSISTANT_PLUGIN` (`orcia-plugin.json`), `cas/plugins/<sha256>` serving, `409`/`422` integrity gates | CAS-pinned MCP App `ui://` rendering; `audit_ledger` lifecycle/security events only (`structlog`/OTel for UI noise) | Existing `/admin` (`Global Packs`, `Connectors/MCP Bench`) & Space screens expose Tier badges & approve/revoke digest | Integration (`testcontainers` PG18/SeaweedFS) + Playwright E2E | `5` |

## Invariants

- **INV-1 — Zero Parallel Security, Audit, or Catalog Stack:** Reuse `declarative_pack_bundles`, `PackCasStoragePort`, `workspace_pack_activations`, `platform_settings`, `GovernedAssistantToolRouter`, `PermissionBrokerService`, `PiiReversibleScrubber`, `audit_ledger`, and `domain_events_outbox`. Never introduce a parallel plugin table, auth path, or admin menu.
- **INV-2 — Zero `dangerouslySetInnerHTML` & Browser Zero-Egress:** Tier 1 `@orcia/ui` plugins preserve zero `dangerouslySetInnerHTML` and `.orcia-ds-*` tokens (`AD-22`). Tier 2 Webviews use `<iframe sandbox="allow-scripts" referrerpolicy="no-referrer">` without `allow-same-origin`/`allow-popups`/`allow-forms`/`allow-top-navigation` and enforcing CSP without `navigate-to 'none'`, blocking `connect-src 'none'`.
- **INV-3 — Hexagonal DAG & File Size Cap:** Preserve `AD-19` `lint-imports` (`0` violations; bridge `PiiReversibleScrubber` via `PiiScrubberPort`), zero dynamic Python imports in Packs (`AD-20`), and keep every modified/created file `<= 400` lines (`R-CORE-11`).
- **INV-4 — Hard Phase 0 Gate Before Tier 2:** Stories `4` and `5` (`after = [1, 2, 3]` and `[4]`) shall not merge or ship until all six `PREREQ-26.1` .. `PREREQ-26.6` checks pass.
- **INV-5 — AD-17 Quality Gates & Verification:** Enforce `diff-cover >= 80%`, `lint_spine.py = 0` findings, `pnpm site:check = 0` when touching spine/routes/caps, and socket-hermetic `L1a` unit tests alongside real PG18/Redis/SeaweedFS integration tests where impacted.

## Requirements

- **REQ-01 (OKR-1) — `PREREQ-26.1` HTTP CSP & Security Headers:** Emit enforcing CSP, `X-Frame-Options`, `X-Content-Type-Options`, and `Permissions-Policy` headers in `infra/docker/nginx.conf` and `apps/api/src/orcia_api/main.py` (baseline hardening for SPA and future `/plugin-assets/*`).
- **REQ-02 (OKR-1) — `PREREQ-26.2` Hexagonal `PiiScrubberPort`:** Define `PiiScrubberPort` in `packages/orcia-core/src/orcia_core/ports/` and inject `PiiReversibleScrubber` at the Composition Root (`apps/api/src/orcia_api/dependencies/assistant_tools.py`) preserving `AD-19` `lint-imports = 0`.
- **REQ-03 (OKR-1) — `PREREQ-26.3` Assistant Tool/Webview PII Scrubbing:** Wire `PiiScrubberPort` into `_assistant_tool_sanitization.py` and `governed_tool_router.py` alongside `scrub_connector_secrets` / `scrub_sensitive_text`, emitting `pii_redacted_count` in `audit_ledger` metadata and pseudonymizing `C2`/`C3` payloads.
- **REQ-04 (OKR-1) — `PREREQ-26.4` Tier 2 Pack RBAC & Allowlist Gate:** Block non-`PLATFORM_ADMIN`/`SECOPS` upload/activation of Tier 2 UI assets (`403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED`) in `_packs_scope_guards.py` and `_workspace_packs_guards.py`, backed by `platform_settings` approved-digest allowlist (`If-Match` + `SettingsChanged` outbox).
- **REQ-05 (OKR-1) — `PREREQ-26.5` Governed `plugin-tool-call` Endpoint:** Add `POST /api/v1/workspaces/<ws_id>/assistant/turns/<turn_id>/plugin-tool-call` enforcing concrete workspace UUID (rejecting `"scope-global"` before `_assistant_tool_guards.py:135`), `passthrough`, active `PUBLISHED` pack membership, `delegated_permissions = user ∩ plugin`, and `GovernedAssistantToolRouter` Steps A–E.
- **REQ-06 (OKR-1) — `PREREQ-26.6` 5-Layer Prompt Parity:** Align layer IDs and immutability flags between `assistant_prompt_builder.py` and `assistant_prompt_preview.py`, placing sanitized, length-capped (`<= 800`/plugin, `<= 2,400` total) `<plugin_formatting_capabilities>` below sealed Layer 1 and Ontology axioms with deterministic SHA-256 parity.
- **REQ-07 (OKR-2) — `MarkdownPluginRegistry` Core:** Create `MarkdownPluginRegistry` supporting `FencedBlockPlugin` and `InlineSyntaxPlugin` contracts in `@orcia/ui`.
- **REQ-08 (OKR-2) — Streaming-Aware Render Contract:** Propagate `isStreaming?: boolean` from `AssistantActiveStreamContent.tsx` through `FormattedMarkdownContent.tsx` to plugin renderers so incomplete SSE fences render safe raw previews.
- **REQ-09 (OKR-2) — MathML Extraction (Tier 1 Plugin):** Extract commit `e1a36a34`'s LaTeX MathML renderer into the first built-in Tier 1 plugin, shrinking `FormattedMarkdownContent.tsx` to `<= 250` lines with zero `dangerouslySetInnerHTML`.
- **REQ-10 (OKR-3) — `<PluginWebviewFrame />` Zero-Egress Host:** Implement `<PluginWebviewFrame />` with opaque-origin `sandbox="allow-scripts"`, zero-egress CSP (no `navigate-to 'none'`), typed `postMessage` JSON-RPC bridge (`event.source` + manifest allowlist), `5,000 ms` watchdog, and `256 KB` payload cap.
- **REQ-11 (OKR-3) — Mermaid Dependency Pin & Lazy UI Plugin:** Pin `mermaid` in `ARCHITECTURE-SPINE.md` `## Stack` (`R-CORE-06`) and deliver a lazy-loaded Mermaid plugin (`securityLevel: "strict"`) with Preview/Source toggle, Zoom/Fullscreen, host-proxied Copy/Export SVG, and streaming/error fallback.
- **REQ-12 (OKR-3) — Mermaid Prompt Capability & Validator Tool:** Register Mermaid's Layer 2/4 `<plugin_formatting_capabilities>` snippet and an optional read-only syntax validation tool in `_assistant_tool_catalog.py`.
- **REQ-13 (OKR-4) — `PackDraftEntityType.ASSISTANT_PLUGIN` Manifest:** Add `ASSISTANT_PLUGIN` (`x-orcia.assistant_plugins` / `orcia-plugin.json`) to `packs/models.py` and `ApmPackCodec` with zero dynamic Python imports.
- **REQ-14 (OKR-4) — Per-Asset SeaweedFS CAS & Integrity Route:** Store Tier 2 assets under `cas/plugins/<sha256>` pinned in `PUBLISHED` `manifest_jsonb` and `run_lock_manifests`, served via `GET /api/v1/workspaces/<ws_id>/packs/<bundle_id>/plugin-assets/<asset_sha256>` (`409 ERR_PLUGIN_INTEGRITY_MISMATCH`, SRI, `Cache-Control: immutable`).
- **REQ-15 (OKR-4) — CAS-Pinned MCP Apps (`ui://`):** Render MCP App `ui://` resources inside `<PluginWebviewFrame />` only after SecOps/Admin digest pinning (`422 ERR_PLUGIN_DIGEST_UNPINNED` on unpinned/drifted upstream assets).
- **REQ-16 (OKR-4) — Audit Events & Existing Admin/Space UI Integration:** Record `PLUGIN_TIER2_APPROVED/REVOKED`, `PLUGIN_INTEGRITY_MISMATCH`, and `PLUGIN_SECURITY_VIOLATION` in `audit_ledger` (routine loads/render errors to `structlog`/OTel) and expose Tier badges + approve/revoke digest controls inside existing `/admin` and Space screens.

## Story Coverage Matrix

| Story | Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Phase 0a — HTTP CSP Headers & `PiiScrubberPort` Wiring | `REQ-01, REQ-02, REQ-03` | `INV-1, INV-3, INV-4, INV-5` | `OKR-1` |
| **S2** | Phase 0b — Tier 2 RBAC, `plugin-tool-call` Bridge & Prompt Parity | `REQ-04, REQ-05, REQ-06` | `INV-1, INV-3, INV-4, INV-5` | `OKR-1` |
| **S3** | Phase 1 — Tier 1 `MarkdownPluginRegistry` & MathML Extraction | `REQ-07, REQ-08, REQ-09` | `INV-2, INV-3, INV-5` | `OKR-2` |
| **S4** | Phase 2 — Zero-Egress Webview Host & Mermaid Pilot | `REQ-10, REQ-11, REQ-12` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-3` |
| **S5** | Phase 3 — Unified Pack Plugin Manifest, MCP Apps & Admin UI | `REQ-13, REQ-14, REQ-15, REQ-16` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-4` |

## Done when

- Stories `1` and `2` close all six `PREREQ-26.1` .. `PREREQ-26.6` gaps with passing security, `lint-imports`, PII scrubbing, RBAC, and prompt SHA-256 parity tests.
- Story `3` ships `MarkdownPluginRegistry` with streaming-aware rendering and extracted MathML plugin while shrinking `FormattedMarkdownContent.tsx` to `<= 250` lines.
- Story `4` delivers `<PluginWebviewFrame />` and the lazy Mermaid pilot (`mermaid` pinned in `ARCHITECTURE-SPINE.md` `## Stack`) passing zero-egress CSP and Playwright tests.
- Story `5` completes `PackDraftEntityType.ASSISTANT_PLUGIN`, CAS-pinned `/plugin-assets/<asset_sha256>`, MCP App `ui://` rendering, `audit_ledger` security events, and `/admin` + Space UI controls.

## Boundaries

- Non-goal: No Node.js `.vsix` runtime or `vscode` IDE API shim (`vscode.window`, `TextDocument`, LSP).
- Non-goal: No new top-level `/admin` or sidebar navigation tab (`AD-14` A3).
- Non-goal: No routine Webview load or benign syntax-error writes to `audit_ledger` (`AD-12`, `AD-23`).
- Non-goal: No dynamic Python imports inside Packs or Assistant Plugins (`AD-20`).

## References

- adr — `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md`, full rules & `PREREQ-26.1..6`
- spine — `docs/architecture/ARCHITECTURE-SPINE.md`, `AD-26` condensed invariant
- nginx — `infra/docker/nginx.conf`, SPA serving & baseline security headers
- router — `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py`, Steps A–E
- pii — `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py`, `PiiReversibleScrubber`
- packs — `packages/orcia-core/src/orcia_core/packs/models.py`, `PackDraftEntityType`
- markdown — `packages/ui/src/components/FormattedMarkdownContent.tsx`, commit `e1a36a34` baseline

## Notes

- Decision (2026-12-19): Stories `1` (Phase 0a) and `3` (Phase 1 Tier 1) can execute in parallel (`after = []`). Story `2` follows Story `1` (`after = [1]`). Story `4` (Phase 2 Tier 2) is hard-blocked on `[1, 2, 3]`, ensuring all `PREREQ-26.1..6` gates and the Tier 1 registry land before any Tier 2 Webview ships. Story `5` follows Story `4` (`after = [4]`).
- Decision (2026-12-19): `navigate-to 'none'` is intentionally excluded from the Tier 2 CSP string (unsupported in modern browsers); omitting `allow-top-navigation` / `allow-popups` plus `form-action 'none'` and `base-uri 'none'` enforces navigation containment.
