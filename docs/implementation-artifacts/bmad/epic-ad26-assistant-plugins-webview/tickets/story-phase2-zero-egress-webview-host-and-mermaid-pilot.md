---
id: 4
type: story
title: "Phase 2 Zero-Egress Webview Host and Mermaid Pilot"
parent: "epic-ad26-assistant-plugins-webview"
covers: [REQ-10, REQ-11, REQ-12]
okrs: [OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context:
  - docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md
  - docs/architecture/ARCHITECTURE-SPINE.md
  - packages/ui/package.json
  - packages/ui/src/components/FormattedMarkdownContent.tsx
  - packages/ui/src/primitives/AssistantActiveStreamContent.tsx
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_catalog.py
  - packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py
after: [1, 2, 3]
refined: true
hitl: false
risk: high
---

# Phase 2 Zero-Egress Webview Host and Mermaid Pilot

## Description

Delivers the first Tier 2 sandboxed extension host (`<PluginWebviewFrame />`) and validates it end-to-end with a lazy-loaded Mermaid diagram plugin. Hard-blocked on Stories `1`, `2`, and `3` (`after = [1, 2, 3]`) so every `PREREQ-26.1..6` security gate and the Tier 1 `MarkdownPluginRegistry` are in place before any Tier 2 Webview ships. Pins `mermaid` in `ARCHITECTURE-SPINE.md` `## Stack` (`R-CORE-06`) and enforces opaque-origin zero-egress CSP (no `navigate-to 'none'`).

## Requirements

- **REQ-10 (OKR-3) — `<PluginWebviewFrame />` Zero-Egress Host:** Implement `<PluginWebviewFrame />` rendering `<iframe sandbox="allow-scripts" referrerpolicy="no-referrer">` with restrictive `allow` Permissions-Policy (omitting `allow-same-origin`, `allow-popups`, `allow-forms`, `allow-top-navigation`, `allow-modals`, `allow-downloads`), zero-egress CSP (`default-src 'none'; script-src 'nonce-<nonce>'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; frame-src 'none'; child-src 'none'; worker-src 'none'; object-src 'none'; media-src 'none'; form-action 'none'; base-uri 'none'; sandbox allow-scripts;`), `event.source` + manifest-checked `postMessage` JSON-RPC bridge, `5,000 ms` render timeout watchdog, and `256 KB` payload cap.
- **REQ-11 (OKR-3) — Mermaid Dependency Pin & Lazy UI Plugin:** Pin the exact `mermaid` version in `ARCHITECTURE-SPINE.md` `## Stack` (`lint_spine.py = 0`, `pnpm site:sync` + `pnpm site:check`) and add a lazy-loaded `mermaid` plugin (`securityLevel: "strict"`) registered on `onFence:mermaid` with Preview/Source toggle, Zoom/Fullscreen, host-proxied Copy/Export SVG, light/dark `.orcia-ds-*` theme sync, streaming-safe preview, and graceful syntax-error fallback.
- **REQ-12 (OKR-3) — Mermaid Prompt Capability & Validator Tool:** Register Mermaid's concise Layer 2/4 `<plugin_formatting_capabilities>` snippet (within the `<= 800`-char cap from Story 2) and an optional read-only Mermaid syntax validation tool descriptor in `_assistant_tool_catalog.py` routed through `GovernedAssistantToolRouter`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Never include `navigate-to 'none'` in CSP strings; never grant `'unsafe-eval'` or `allow-same-origin`.
- Zero `dangerouslySetInnerHTML` in React host components; Mermaid SVG markup exists strictly inside the opaque-origin sandboxed iframe.
- Bundle Mermaid as a lazy Vite chunk (`0 KB` cost on screens without diagrams). Keep all files `<= 400` lines.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-10 | Given a Webview attempting `fetch()`, `XHR`, external `<img src="https://...">`, or hanging `> 5s`, when `<PluginWebviewFrame />` mounts, then network calls fail and timeout unmounts back to raw source | Zero external requests; fallback banner after `5,000 ms`; `256 KB` cap enforced | Vitest + Playwright E2E security spec |
| REQ-11 | Given a `mermaid` fenced block in streaming and completed states, when rendered, then streaming shows raw preview, completed renders SVG in iframe with Preview/Source/Zoom/Copy/Export, and invalid syntax falls back cleanly | Valid SVG rendered inside opaque-origin iframe; `lint_spine.py = 0`; `pnpm site:check = 0` | Vitest + Playwright E2E + `lint_spine.py` |
| REQ-12 | Given Mermaid capability enabled in a Space, when `AssistantTurnEngine` builds prompts and tool catalogs, then `<plugin_formatting_capabilities>` is `<= 800` chars and validator tool is read-only | Prompt SHA-256 parity preserved; read-only tool obeys Steps A–E | `L1a` core unit tests |

Verify: AD-17 impacted layers: `ui`, `web` (Playwright E2E), `core`, `docs` (`ARCHITECTURE-SPINE.md` + `site:sync`/`site:check`). Run targeted Vitest, `pytest`, Playwright, `lint_spine.py`, and `diff-cover >= 80%`.

## References

- adr — `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md`, Rules 3, 5, 6
- spine — `docs/architecture/ARCHITECTURE-SPINE.md`, `## Stack` dependency pinning (`R-CORE-06`)
- catalog — `packages/orcia-core/src/orcia_core/agents/_assistant_tool_catalog.py`

## Notes

- Hard dependency: `after = [1, 2, 3]` (all Phase 0 prerequisites + Tier 1 registry).
- Planned new files (intentionally omitted from `context:` until created): `packages/ui/src/components/PluginWebviewFrame.tsx`, `packages/ui/src/components/plugins/mermaidPlugin.tsx`, Playwright E2E spec, and unit tests.
