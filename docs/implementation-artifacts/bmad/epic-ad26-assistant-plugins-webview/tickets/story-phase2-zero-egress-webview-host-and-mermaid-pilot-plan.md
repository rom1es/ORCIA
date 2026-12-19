---
ticket: "4"
story: "story-phase2-zero-egress-webview-host-and-mermaid-pilot"
epic: "epic-ad26-assistant-plugins-webview"
baseline_revision: "dfc89202da6c112de304bd1bcd7788eb6877adbb" # pragma: allowlist secret
status: "done"
---

# Story 4 Plan — Phase 2 Zero-Egress Webview Host & Mermaid Pilot

## Scope & Intent

Delivers the first Tier 2 sandboxed extension host (`<PluginWebviewFrame />`) and validates it end-to-end with a lazy-loaded Mermaid diagram plugin (`mermaid@13.0.0`, pinned in `ARCHITECTURE-SPINE.md` `## Stack`), plus Mermaid's concise Layer 2/4 `<plugin_formatting_capabilities>` snippet and read-only `mermaid.validate` tool descriptor routed through `GovernedAssistantToolRouter`. Scout context: [scout_pack-story-phase2-zero-egress-webview-host-and-mermaid-pilot.md](../../../../../.agent_check/tmp/scout_pack-story-phase2-zero-egress-webview-host-and-mermaid-pilot.md).

Satisfies `REQ-10`, `REQ-11`, `REQ-12` while preserving `INV-1..5`, `AD-19` (`lint-imports = 0`), `AD-22` (zero raw hex colors outside `styles/`), `AD-26` Rules 3/5/6, zero `dangerouslySetInnerHTML`, no `navigate-to 'none'`, no `'unsafe-eval'`, and all files `<= 400` lines.

## Tasks & Acceptance

**Execution:**

- [x] Pin exact `"mermaid": "13.0.0"` in `packages/ui/package.json` (`pnpm install`) and `docs/architecture/ARCHITECTURE-SPINE.md` `## Stack` (`lint_spine.py = 0`, `pnpm site:sync` + `pnpm site:check`).
- [x] `packages/ui/src/components/pluginWebviewProtocol.ts` & `packages/ui/src/components/PluginWebviewFrame.tsx`: Opaque-origin `<iframe sandbox="allow-scripts" referrerpolicy="no-referrer">`, restrictive `allow`, zero-egress nonce CSP, `event.source` + `manifest.declaredTools` JSON-RPC bridge, `5,000 ms` watchdog, `256 KB` payload cap, host-proxied Copy/Export SVG.
- [x] `packages/ui/src/types/rawAssets.d.ts`, `packages/ui/src/components/plugins/mermaidRuntimeLoader.ts`, `packages/ui/src/components/plugins/mermaidPlugin.tsx`: Lazy `mermaid/dist/mermaid.min.js?raw` loader, `securityLevel: "strict"` inside iframe, Preview/Source toggle, Zoom, Fullscreen modal, host-proxied Copy/Export SVG, light/dark `.orcia-ds-*` theme sync, streaming-safe raw preview, syntax-error fallback; register in `markdownPluginRegistry.ts` and export from `packages/ui/src/index.ts`.
- [x] `packages/orcia-core/src/orcia_core/orchestration/_plugin_prompt_capabilities.py` & `assistant_turn_engine.py`: Add `MERMAID_PLUGIN_ID`, `MERMAID_PROMPT_CAPABILITY_SNIPPET` (`<= 800` chars), `build_mermaid_prompt_capability()`, and forward `plugin_capabilities` through `AssistantTurnEngine.n2_plan_and_assemble_async`.
- [x] `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py`, `packages/orcia-core/src/orcia_core/agents/_assistant_mermaid_validator.py`, `_assistant_tool_catalog.py`, `_assistant_tool_execution.py`: Add `"plugin_validator"` category, `mermaid_validator_enabled` flag, read-only `mermaid.validate` descriptor & syntax validator routed via `GovernedAssistantToolRouter`.
- [x] Add unit + Playwright security specs covering `REQ-10`, `REQ-11`, `REQ-12`.

**Acceptance Criteria:**

- `REQ-10`: `<PluginWebviewFrame />` emits opaque-origin `sandbox="allow-scripts"` zero-egress CSP (no `navigate-to 'none'`, no `'unsafe-eval'`, no `allow-same-origin`), enforces `event.source` + `manifest.declaredTools`, unmounts after `5,000 ms` timeout, and blocks `> 256 KB` payloads.
- `REQ-11`: `mermaid` `13.0.0` is pinned in `ARCHITECTURE-SPINE.md` (`lint_spine.py = 0`, `pnpm site:check = 0`), bundled as a lazy Vite chunk (`0 KB` cost without diagrams), streams raw preview safely, renders SVG strictly inside the iframe with Preview/Source/Zoom/Fullscreen/Copy/Export/Theme sync, and falls back cleanly on syntax error.
- `REQ-12`: `<plugin_formatting_capabilities>` snippet for Mermaid is `<= 800` chars with Layer 2/4 SHA-256 parity between runtime and preview; `mermaid.validate` is read-only and obeys Steps A–E through `GovernedAssistantToolRouter`.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Rationale / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | Create | `tests/unit/test_ad26_phase2_mermaid_prompt_and_validator.py` (re-run `tests/unit/test_ad26_phase0b_rbac_tool_bridge_and_prompt_parity.py`) | Verifies `REQ-12` Mermaid prompt capability cap, Layer 2/4 SHA-256 parity, catalog gating, and read-only `mermaid.validate` Steps A–E execution & PII scrubbing. |
| L1b | Create | `packages/ui/src/__tests__/plugin-webview-frame.test.tsx`, `packages/ui/src/__tests__/mermaid-plugin.test.tsx` | Verifies `REQ-10` & `REQ-11` CSP, sandbox/allow attrs, `256 KB` cap, `5,000 ms` watchdog, JSON-RPC bridge, streaming safety, controls, theme sync, and fallback. |
| L2 | N/A | N/A | No DB/Redis/SeaweedFS schema or adapter changes. |
| L3 | N/A | N/A | No HTTP route or OpenAPI schema changes. |
| L4 | N/A | N/A | No live LLM invocation; prompt parity checked deterministically in L1a. |
| Security | Extend | `plugin-webview-frame.test.tsx`, `34-ad26-webview-zero-egress-and-mermaid.spec.ts`, `test_ad26_phase2_mermaid_prompt_and_validator.py` | Verifies zero egress, opaque origin, no `dangerouslySetInnerHTML`, no `navigate-to 'none'`, no `'unsafe-eval'`, undeclared `callTool` block, and observer denial. |
| L5 | Create | `apps/web/e2e/34-ad26-webview-zero-egress-and-mermaid.spec.ts` | Proves real Chromium zero-egress CSP enforcement, lazy chunk loading, opaque iframe origin, interactive controls, 5s timeout unmount, and `> 256 KB` fallback. |

**Commands:**

- `.venv/bin/python scripts/lint_spine.py --workspace docs/architecture`
- `pnpm site:sync`
- `pnpm site:check`
- `pnpm --filter @orcia/ui test`
- `pnpm --filter @orcia/ui typecheck`
- `pnpm --filter @orcia/web typecheck`
- `pnpm --filter @orcia/web build`
- `.venv/bin/pytest tests/unit/test_ad26_phase2_mermaid_prompt_and_validator.py tests/unit/test_ad26_phase0b_rbac_tool_bridge_and_prompt_parity.py`
- `.venv/bin/lint-imports`
- `pnpm --filter @orcia/web exec playwright test e2e/34-ad26-webview-zero-egress-and-mermaid.spec.ts --project=desktop-cockpit`

## Review Triage Log

Parallel read-only reviews ran on `.agent_check/tmp/diff-dfc89202da6c.diff` (`quick` flash lens + `arch-orcia` pro security reviewer per T-D3 `risk: high` / security / spine). All blocking and valid findings were resolved in one batched pass and re-verified:

| Source | Severity | Location | Finding | Resolution |
| --- | --- | --- | --- | --- |
| `arch-orcia` | High (Blocker) | `PluginWebviewFrame.tsx`, `mermaidPlugin.tsx` | Unsolicited/unsanitized `orcia.copy`/`orcia.exportSvg` proxy lacked size cap, user-activation gate, SVG check, and filename sanitization | Fixed: added `hasUserActivation()`, `maxPayloadBytes`, `isValidSvgMarkup()`, `sanitizeSvgExportFilename()`; removed iframe-initiated `onCopyText`/`onExportSvg` wiring from `mermaidPlugin.tsx` (host toolbar owns Copy/Export) |
| `arch-orcia` | Medium | `mermaidPlugin.tsx` | Undefined `.orcia-ds-badge` / `.orcia-ds-badge-warning` classes | Fixed: reused existing `<StatusBadge tone="amber" ... />` DS primitive |
| `arch-orcia` | Medium | `PluginWebviewFrame.tsx` | Missing `key={nonce}`, uncanceled `onCallTool` async settlement across reloads, inline `manifest.declaredTools` resetting watchdog | Fixed: added `key={nonce}`, effect-local `cancelled` flag, and `declaredToolsRef` outside effect deps; extracted helpers to `pluginWebviewProtocol.ts` (`374` L / `338` L) |
| `quick` | Medium | `_assistant_mermaid_validator.py` | Fence stripping before `.strip()`; false positives on multi-line `%%{init:...}%%` and flowchart asymmetric `id>label]` nodes | Fixed: `source.strip()` before fence check, raw byte cap before splitting, multi-line directive tracking, asymmetric node support, extended unsafe markup regex |
| `arch-orcia` / `quick` | Low | `pluginWebviewProtocol.ts`, `mermaidRuntimeLoader.ts`, `mermaidPlugin.tsx`, `_assistant_tool_execution.py` | `Math.random()` nonce fallback, missing `event.source === window.parent` in iframe, permanent rejected import cache, `zoom²` CSS width, copy timer cleanup, `source` mode zoom disable, `runtimeLoadError` `testIdSuffix`, non-string `source` coercion | Fixed all; added CSP3 `<meta>` `sandbox` note preserving `AD-26` Rule 3 verbatim contract |
| `quick` | Low (Tests) | UI & core unit tests | Missing cases for invalid/traversal `exportSvg`, `resize` clamp, `onCallTool` error mapping, `runtimeLoader` rejection, multi-line directive, `javascript:`/`<foreignObject>`, unexpected `end` | Fixed: expanded all three test suites (`198/198` `@orcia/ui`, `25/25` `pytest`) |
