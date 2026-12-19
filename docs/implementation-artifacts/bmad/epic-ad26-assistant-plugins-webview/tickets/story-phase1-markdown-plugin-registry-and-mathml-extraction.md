---
id: 3
type: story
title: "Phase 1 MarkdownPluginRegistry and MathML Extraction"
parent: "epic-ad26-assistant-plugins-webview"
covers: [REQ-07, REQ-08, REQ-09]
okrs: [OKR-2]
invariants: [INV-2, INV-3, INV-5]
context:
  - docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md
  - packages/ui/src/components/FormattedMarkdownContent.tsx
  - packages/ui/src/components/markdownBlockParser.ts
  - packages/ui/src/components/latexMathRenderer.ts
  - packages/ui/src/primitives/AssistantActiveStreamContent.tsx
  - packages/ui/src/__tests__/formatted-markdown-math.test.tsx
  - packages/ui/src/index.ts
after: []
refined: true
hitl: false
risk: medium
---

# Phase 1 MarkdownPluginRegistry and MathML Extraction

## Description

Refactors the closed markdown renderer in `@orcia/ui` into an extensible Tier 1 plugin registry (`MarkdownPluginRegistry`), wires `isStreaming` awareness from `AssistantActiveStreamContent.tsx`, and extracts commit `e1a36a34`'s LaTeX MathML renderer into the first built-in Tier 1 plugin. This validates the plugin contract with zero new npm dependencies and shrinks `FormattedMarkdownContent.tsx` well below ORCIA's 400-line cap (`<= 250` lines) while preserving zero `dangerouslySetInnerHTML`.

## Requirements

- **REQ-07 (OKR-2) — `MarkdownPluginRegistry` Core:** Create a typed `MarkdownPluginRegistry` in `@orcia/ui` supporting `FencedBlockPlugin` (matched by fence language, e.g., `mermaid`, `vega-lite`) and `InlineSyntaxPlugin` (matched by inline token/delimiter), with deterministic priority ordering and safe raw-code fallback.
- **REQ-08 (OKR-2) — Streaming-Aware Render Contract:** Add `isStreaming?: boolean` to `FormattedMarkdownContentProps` and plugin render contexts, wired from `AssistantActiveStreamContent.tsx`, so incomplete SSE fences render progressive raw previews without parse errors or layout flicker.
- **REQ-09 (OKR-2) — MathML Extraction (Tier 1 Plugin):** Extract commit `e1a36a34`'s LaTeX MathML block/inline logic into the built-in Tier 1 `mathPlugin` registered by default in `MarkdownPluginRegistry`, shrinking `FormattedMarkdownContent.tsx` to `<= 250` lines with zero `dangerouslySetInnerHTML`.

## Invariants & Boundaries

- Binding invariants: `INV-2`, `INV-3`, `INV-5`.
- `@orcia/ui` remains pure: zero network calls, zero `@tanstack/react-router` or `@orcia/api-client` imports (`AD-22`).
- Zero `dangerouslySetInnerHTML` across `FormattedMarkdownContent.tsx`, `latexMathRenderer.ts`, and all new registry/plugin modules.
- Preserve all existing currency (`$50-$100`), escaped `\$`, code-block isolation, and malformed streaming LaTeX behaviors verified by `formatted-markdown-math.test.tsx`.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-07 | Given a custom `FencedBlockPlugin` registered for language `demo`, when `FormattedMarkdownContent` renders a `demo` fence, then the plugin renders it; unregistered languages fall back to code block | Custom renderer invoked; unknown fences keep copyable code block | Vitest unit test in `@orcia/ui` |
| REQ-08 | Given an incomplete or active SSE fence with `isStreaming={true}`, when `AssistantActiveStreamContent` renders, then plugin receives `isStreaming: true` and renders safe preview without throwing | Zero thrown errors; `isStreaming` flag propagated end-to-end | Vitest unit test in `@orcia/ui` |
| REQ-09 | Given `mathPlugin` extracted and registered by default, when `formatted-markdown-math.test.tsx` runs, then all tests pass and `FormattedMarkdownContent.tsx <= 250` lines | 100% pass; `wc -l <= 250`; zero `dangerouslySetInnerHTML` | Vitest + `wc -l` assertion |

Verify: AD-17 impacted layers: `ui` (`@orcia/ui` Vitest units & `typecheck`). Backend/DB/E2E: N/A. Run `pnpm --filter @orcia/ui test` and `pnpm --filter @orcia/ui typecheck`.

## References

- adr — `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md`, Rule 3 (Tier 1)
- markdown — `packages/ui/src/components/FormattedMarkdownContent.tsx`, commit `e1a36a34` baseline
- stream — `packages/ui/src/primitives/AssistantActiveStreamContent.tsx`, active SSE rendering

## Notes

- Can execute in parallel with Story 1 (`after = []`); no Tier 2 code is introduced in this story.
- Planned new files (intentionally omitted from `context:` until created): `packages/ui/src/components/markdownPluginRegistry.ts`, `packages/ui/src/components/plugins/mathPlugin.tsx`, and unit test file under `packages/ui/src/__tests__/`.
