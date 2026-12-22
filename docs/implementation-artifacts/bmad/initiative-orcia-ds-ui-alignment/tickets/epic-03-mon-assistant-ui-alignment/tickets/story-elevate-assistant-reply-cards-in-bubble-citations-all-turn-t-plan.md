---
title: "Elevate Assistant Reply Cards In-Bubble Citations All-Turn Toolbar and Process Picker"
type: feature
ticket: '2'
created: '2026-12-22'
status: done
baseline_revision: '4d654dcfa52cc47d061749a39543a97f7fbc0814'  # pragma: allowlist secret
plan_conv_id: 'ab7001d5-81d3-45ec-be5f-c6efcab07590'
risk: high
context:
  - packages/ui/src/primitives/AssistantQuestionBubbleAndSanitizer.tsx
  - packages/ui/src/primitives/AssistantActiveStreamContent.tsx
  - packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx
  - packages/ui/src/index.ts
  - apps/web/src/features/inbox/inboxCitationHelpers.ts
  - apps/web/src/features/inbox/AssistantProcessHandoffModal.tsx
  - apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx
  - apps/web/src/features/inbox/InboxActiveTraceAndTurns.tsx
  - apps/web/src/features/inbox/index.tsx
  - apps/web/src/i18n/locales/feature_inbox_assistant_labels.ts
  - apps/web/src/i18n/locales/feature_inbox_assistant_labels_fr.ts
  - apps/web/src/i18n/locales/feature_inbox_assistant_labels_en.ts
---

# S3.2 — Elevate Assistant Reply Cards In-Bubble Citations All-Turn Toolbar and Process Picker

<frozen-after-approval>

## Intent
Elevate assistant reply cards to `--color-surface-card` with optional Cobalt `@agentSlug` badge, move collapsible structured source/glossary/tool citation cards inside the reply bubble footer wired to `SourceLineInspectorDrawer`, render the compact `28x28` action toolbar on every assistant turn (with `OrciaTooltip` and Cobalt `Poursuivre dans un Processus` pill), and open a new `AssistantProcessHandoffModal` listing active space workflows when clicking `Poursuivre dans un Processus`, while preserving 100% of SSE streaming, approval cards, `PermissionBrokerCard`, MathML/Mermaid/MCP App Webview plugins, and Mode A governance.

## Boundaries
- **In scope**:
  - Elevate `AssistantReplyBubble` in `packages/ui/src/primitives/AssistantQuestionBubbleAndSanitizer.tsx` (`--color-surface-card`, `--color-border`, optional `agentSlug` badge, optional `citationsSlot`).
  - Add `AssistantInBubbleCitations` and `extractMentionedAgentSlug` in `AssistantQuestionBubbleAndSanitizer.tsx`, re-exported from `AssistantResponseFooterActionsAndCitations.tsx` and `packages/ui/src/index.ts`.
  - Extend `UiAssistantRagCitationItem` with optional `kind`, `detail`, `tag` metadata for structured source/glossary/tool citation cards.
  - Update `AssistantResponseFooterActionsAndCitations.tsx` with optional `hideCitations?: boolean`, `OrciaTooltip` on compact `28x28` icon buttons (keeping `border-0 bg-transparent` and icon-only text), and Cobalt pill styling on `Poursuivre dans un Processus`.
  - Update `AssistantActiveStreamContent.tsx` to render `AssistantInBubbleCitations` inside `AssistantReplyBubble` and hide duplicated citations in the footer toolbar while preserving streaming, stop badge, trace slot, and markdown plugins.
  - Extend `citationMapToRagItems` in `apps/web/src/features/inbox/inboxCitationHelpers.ts` to map sources, glossary items, and tool outputs into structured citation items.
  - Create `apps/web/src/features/inbox/AssistantProcessHandoffModal.tsx` using `OrciaDialog` to load and list active workflows (with role-aware 0-pack/empty state and RFC 9457 error handling).
  - Update `ActiveConversationMessagesView` in `SavedConversationsAndThreadView.tsx` to render in-bubble citations, `@agentSlug` badge, and the action toolbar on **every** assistant turn.
  - Wire `AssistantProcessHandoffModal` through `InboxActiveTraceAndTurns.tsx` and `apps/web/src/features/inbox/index.tsx`.
  - Add FR/EN i18n keys in `feature_inbox_assistant_labels{,_fr,_en}.ts`.
  - Add L1a Vitest coverage in `apps/web/src/__tests__/story-s3-2-reply-cards-citations-toolbar-process-picker.test.tsx`.
- **Out of scope**:
  - Modifying `useAssistantStreamingTurn`, `markdownPluginRegistry`, `AssistantApprovalRequiredCard`, or `PermissionBrokerCard`.
  - S3.3 items (interactive capability pill popover, auto-growing `<textarea>` pill composer).
  - Mutating `../ORCIA-DS`, `main`, backend APIs, or DB schemas.
  - Adding `lucide-react` imports or raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`.

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `AssistantReplyBubble` | `--color-bg-elevated`, children only | Elevated `--color-surface-card` + `--color-border`, optional Cobalt `@agentSlug` badge (`assistant-reply-agent-badge`), optional `citationsSlot` inside bubble footer. |
| `AssistantInBubbleCitations` | Citations rendered outside bubble below toolbar | Collapsible pill (`assistant-citations-toggle-btn`) inside bubble footer expanding structured source/glossary/tool cards (`assistant-rag-citations-list`) wired to `SourceLineInspectorDrawer`. |
| `ActiveConversationMessagesView` | Footer toolbar only on last saved turn | Compact `28x28` action toolbar (`assistant-response-actions-bar`) rendered on every assistant turn; `Poursuivre dans un Processus` passes turn reply content. |
| `AssistantProcessHandoffModal` | Clicking process CTA jumped straight to `/processes` | Opens `OrciaDialog` (`assistant-process-handoff-modal`) listing active non-archived workflows scoped to space packs, with role-aware empty state and navigation to `/processes/studio/:id`. |

</frozen-after-approval>

## Code Map
- `packages/ui/src/primitives/AssistantQuestionBubbleAndSanitizer.tsx`: elevate `AssistantReplyBubble`, add `extractMentionedAgentSlug` and `AssistantInBubbleCitations`.
- `packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx`: extend `UiAssistantRagCitationItem`, re-export in-bubble helpers, add `hideCitations`, `OrciaTooltip`, Cobalt process CTA pill.
- `packages/ui/src/primitives/AssistantActiveStreamContent.tsx`: place citations inside `AssistantReplyBubble`, pass `agentSlug`, keep streaming/plugins intact.
- `packages/ui/src/index.ts`: export `AssistantInBubbleCitations`, `extractMentionedAgentSlug`, and `AssistantInBubbleCitationsProps`.
- `apps/web/src/features/inbox/inboxCitationHelpers.ts`: include structured `sources`, `glossaryItems`, and `toolOutputs` in `citationMapToRagItems`.
- `apps/web/src/features/inbox/AssistantProcessHandoffModal.tsx` (new): active process picker modal using `OrciaDialog` and `listWorkflowsV2()`.
- `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx`: render `@agentSlug` badge, in-bubble citations, and action toolbar on every assistant turn.
- `apps/web/src/features/inbox/InboxActiveTraceAndTurns.tsx`: pass reply content to `onContinueInProcess` and host `AssistantProcessHandoffModal`.
- `apps/web/src/features/inbox/index.tsx`: manage `processPickerContext` state and wire handoff modal.
- `apps/web/src/i18n/locales/feature_inbox_assistant_labels{,_fr,_en}.ts`: add FR/EN `processPicker` and citation labels.
- `apps/web/src/__tests__/story-s3-2-reply-cards-citations-toolbar-process-picker.test.tsx` (new): L1a Vitest coverage for `E03-REQ-04..06`, `INV-2..4`.

## Tasks & Acceptance
1. Write failing TDD Vitest tests in `apps/web/src/__tests__/story-s3-2-reply-cards-citations-toolbar-process-picker.test.tsx`.
2. Add FR/EN i18n keys in `feature_inbox_assistant_labels{,_fr,_en}.ts`.
3. Update `@orcia/ui` primitives (`AssistantQuestionBubbleAndSanitizer.tsx`, `AssistantResponseFooterActionsAndCitations.tsx`, `AssistantActiveStreamContent.tsx`, `index.ts`).
4. Update `inboxCitationHelpers.ts`, create `AssistantProcessHandoffModal.tsx`, and update `SavedConversationsAndThreadView.tsx`, `InboxActiveTraceAndTurns.tsx`, and `index.tsx`.
5. Run targeted Vitest suites, `agent_check.py static`, `stage-diff` + quick flash review lens, update plan status to `done`, run `agent_check.py close-story`, verify TLR, and commit atomically.

## Verification
Targeted Vitest suites passed:
- `@orcia/ui`: `assistant-workspace-core.test.tsx`, `assistant-workspace-citations-and-tools.test.tsx`, `assistant-workspace-governance.test.tsx`, `assistant-workspace-history-and-stream.test.tsx`, `story-26-9-assistant-ui-primitives.test.tsx`, `icon-registry-centralization.test.tsx`, `markdown-plugin-registry.test.tsx`, `mermaid-plugin.test.tsx`, `mcp-app-webview-card.test.tsx` (9/9 suites, 37/37 tests passed; post-review re-run of 3 targeted suites: 10/10 passed).
- `@orcia/web`: `story-s3-2-reply-cards-citations-toolbar-process-picker.test.tsx` (4/4), `story-s3-1-mon-assistant-split-header-empty-state.test.tsx`, `story-26-9-inbox-server-history-citations-and-deepen.test.tsx`, `story-23-5-sobriety-and-citations-wiring.test.tsx`, `assistant-space-canvas-and-ux-fixes.test.tsx` (5/5, updated legacy continue-in-process assertion to S3.2 modal contract), `story-22-3-assistant-inbox-and-broker.test.tsx`, `story-29-3-assistant-sanitization-and-rbac-notices.test.tsx` (7/7 suites, 31/31 tests passed; post-review re-run of 4 targeted suites: 18/18 passed).
- `agent_check.py static`: passed (15/15 gates in 53.82s).
- Quick flash review lens findings fixed: fail-closed active-pack scoping + `useSpaceActivePacks` reactivity in `AssistantProcessHandoffModal` and `index.tsx`, replaced inline `style` overriding `:hover` on citation links and process picker rows with Tailwind CSS-var classes, persisted handoff context snippet in `sessionStorage` (`ASSISTANT_PROCESS_HANDOFF_CONTEXT_KEY`) before navigating, guarded empty-URI source citations against `<a href="">`, and reset modal state on close/workspace change. Native `title` attributes were intentionally retained alongside `OrciaTooltip` to preserve existing `getAttribute("title")` regression test contracts.
- All created/modified files stay `<= 400` lines (`index.tsx`: 380, `story-s3-2-reply-cards-citations-toolbar-process-picker.test.tsx`: 396, `SavedConversationsAndThreadView.tsx`: 352, `AssistantResponseFooterActionsAndCitations.tsx`: 336, `AssistantQuestionBubbleAndSanitizer.tsx`: 271, `InboxActiveTraceAndTurns.tsx`: 239, `inboxCitationHelpers.ts`: 231, `AssistantActiveStreamContent.tsx`: 227, `AssistantProcessHandoffModal.tsx`: 214).

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `apps/web/src/__tests__/story-s3-2-reply-cards-citations-toolbar-process-picker.test.tsx` | Covers `E03-REQ-04..06`, `INV-2..4`. |
| L1b | N/A | None | Pure UI alignment and i18n; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods modified. |
| L3 | N/A | None | No PG18/Redis/SeaweedFS integration changes. |
| L4 | N/A | None | No LLM/prompt/cassette logic changed. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`02, 12, 21, 22, 29, 30`) runs at Epic 3 completion (`INV-7`). |
