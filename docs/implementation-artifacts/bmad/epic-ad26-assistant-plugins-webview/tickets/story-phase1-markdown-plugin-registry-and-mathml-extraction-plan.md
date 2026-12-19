---
ticket: "3"
story: "story-phase1-markdown-plugin-registry-and-mathml-extraction"
epic: "epic-ad26-assistant-plugins-webview"
baseline_revision: "b038ef19ce0019664a471126a6642872b0166709" # pragma: allowlist secret
status: "done"
---

# Story 3 Plan — Phase 1 `MarkdownPluginRegistry` & MathML Extraction

## Scope & Intent

Refactors the closed markdown renderer in `@orcia/ui` into an extensible Tier 1 plugin registry (`MarkdownPluginRegistry`), wires `isStreaming` awareness from `AssistantActiveStreamContent.tsx`, and extracts commit `e1a36a34`'s LaTeX MathML block/inline logic into the built-in Tier 1 `mathPlugin`. Satisfies `REQ-07`, `REQ-08`, and `REQ-09` while preserving `INV-2`, `INV-3`, `INV-5`, pure `@orcia/ui` isolation (`AD-22`), zero new npm dependencies, zero `dangerouslySetInnerHTML`, and `FormattedMarkdownContent.tsx <= 250` lines.

## Tasks & Acceptance

**Execution:**

- [x] `packages/ui/src/components/markdownPluginRegistry.ts`: Create typed `MarkdownPluginRegistry` (`FencedBlockPlugin`, `InlineSyntaxPlugin`, `MarkdownPluginBundle`, priority ordering, idempotent registration, `clone`/`unregister`, safe `canHandle` guard) plus `createDefaultMarkdownPluginRegistry` and `defaultMarkdownPluginRegistry`.
- [x] `packages/ui/src/components/plugins/mathPlugin.tsx`: Extract `findInlineMathEnd`, `mathFencedBlockPlugin` (`math`/`latex`), `mathInlineSyntaxPlugin` (`\$`, `$$...$$`, `\[...\]`, `\(...\)`, `$...$`), and `mathPlugin` bundle reusing existing `latexMathRenderer.ts` in place.
- [x] `packages/ui/src/components/markdownBlockParser.ts`: Add optional `isIncomplete?: boolean` to `ParsedMarkdownBlock` and detect trailing unclosed fenced blocks without applying Python reindent/prose regexes to incomplete fence bodies.
- [x] `packages/ui/src/components/FormattedMarkdownContent.tsx`: Refactor to delegate fenced blocks (including `math`) and inline syntax to `MarkdownPluginRegistry`, propagate `isStreaming` and `pluginRegistry`, add non-silent try/catch raw fallback, and shrink file to `<= 250` lines with zero `dangerouslySetInnerHTML`.
- [x] `packages/ui/src/primitives/AssistantActiveStreamContent.tsx`: Add optional `pluginRegistry` prop and pass `isStreaming={isGenerating}` and `pluginRegistry={pluginRegistry}` into `FormattedMarkdownContent`.
- [x] `packages/ui/src/index.ts`: Export `InlineMarkdownRenderOptions`, `ParsedMarkdownBlock`, `MarkdownPluginRegistry`, default registry helpers/types, and `mathPlugin` exports.
- [x] `packages/ui/src/__tests__/markdown-plugin-registry.test.tsx`: Add Vitest coverage for custom fenced/inline plugins, priority/order/idempotency/unregister, throwing/null fallbacks, `isStreaming` + incomplete SSE fence propagation, `mathPlugin` extraction, `FormattedMarkdownContent.tsx <= 250` lines, and zero `dangerouslySetInnerHTML`.

**Acceptance Criteria:**

- `REQ-07`: Custom `FencedBlockPlugin` and `InlineSyntaxPlugin` execute in deterministic priority order; unregistered languages, `null` returns, and throwing plugins safely fall back to copyable raw code blocks / plain text.
- `REQ-08`: `isStreaming` and `isIncomplete` propagate from `AssistantActiveStreamContent` (`isGenerating`) into `FormattedMarkdownContent` and fenced/inline plugin contexts without throwing or flicker.
- `REQ-09`: `mathPlugin` is registered by default in `MarkdownPluginRegistry`, `formatted-markdown-math.test.tsx` passes with zero regression, `FormattedMarkdownContent.tsx <= 250` lines, and zero `dangerouslySetInnerHTML` exists across all markdown/plugin modules.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Rationale / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | N/A | N/A | Pure `@orcia/ui` frontend refactor; no Python core/domain/API changes. |
| L1b | Create | `packages/ui/src/__tests__/markdown-plugin-registry.test.tsx` (extend runs of `formatted-markdown-math.test.tsx`, `assistant-workspace-core.test.tsx`, `story-23-2-assistant-error-banner.test.tsx`) | Verifies `REQ-07`, `REQ-08`, `REQ-09` registry contract, priority ordering, incomplete SSE fence streaming propagation, and `mathPlugin` extraction. |
| L2 | N/A | N/A | No database, Redis, SeaweedFS, or HTTP integration surface touched. |
| L3 | N/A | N/A | No backend API contract or OpenAPI schema changes. |
| L4 | N/A | N/A | No LLM prompt, tool catalog, or evaluation pipeline changes. |
| Security | Extend | `packages/ui/src/__tests__/markdown-plugin-registry.test.tsx`, `packages/ui/src/__tests__/ui-isolation.test.ts` | Asserts zero `dangerouslySetInnerHTML` across all markdown/plugin modules, safe exception fallback, and `@orcia/ui` import/token isolation (`INV-2`, `INV-3`, `INV-5`). |
| L5 | N/A | N/A | No Playwright E2E flow or routing changes; UI behavior covered deterministically by `@orcia/ui` Vitest suite and `@orcia/web` typecheck. |

**Commands:**

- `pnpm --filter @orcia/ui test`
- `pnpm --filter @orcia/ui typecheck`
- `pnpm --filter @orcia/web typecheck`

## Review Triage Log

Quick flash review lens (`research` / `flash` on `.agent_check/tmp/diff-b038ef19ce00.diff`) returned **`NO_BLOCKERS`** with 3 minor observations — all addressed in-place:

| Severity | Location | Finding | Resolution |
| :--- | :--- | :--- | :--- |
| minor | `packages/ui/src/components/FormattedMarkdownContent.tsx` | Third-party `InlineSyntaxPlugin` returning an unkeyed React element could trigger a missing-`key` warning | Fixed: wrap `rendered` in `<React.Fragment key={inlineKey}>` when `React.isValidElement(rendered) && rendered.key == null` |
| minor | `packages/ui/src/components/markdownBlockParser.ts` | Incomplete fence regex matched `\n` but not `\r\n` (CRLF) | Fixed: changed `[ \t]*\n` to `[ \t]*\r?\n` |
| minor | `packages/ui/src/__tests__/markdown-plugin-registry.test.tsx` | Clone isolation assertion ran before `unregister`; `findInlineEmphasisEnd` plugin-skip branch wasn't directly tested with `*` inside math | Fixed: assert `defaultMarkdownPluginRegistry.has(mathPlugin.id)` after `withoutMath.unregister(...)` and added `*calc $a * b$ end*` case |
