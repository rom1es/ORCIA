---
title: "Add Capability Pill Popover and Auto-Growing Pill Textarea Composer"
type: feature
ticket: '3'
created: '2026-12-22'
status: done
baseline_revision: '8ecb8a2dfcf38adc396f8396219d9641be4ccf57'  # pragma: allowlist secret
plan_conv_id: '925845d4-c669-47ef-9da3-7f57f086f728'
risk: high
context:
  - apps/web/src/features/inbox/InboxDisabledBanner.tsx
  - apps/web/src/features/inbox/index.tsx
  - packages/ui/src/primitives/AssistantStickyPromptFooter.tsx
  - packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx
  - packages/ui/src/primitives/AssistantSpeedSelectorHelpers.tsx
  - apps/web/src/i18n/locales/assistant_labels.ts
  - apps/web/src/i18n/locales/assistant_labels_fr.ts
  - apps/web/src/i18n/locales/assistant_labels_en.ts
---

# S3.3 — Add Capability Pill Popover and Auto-Growing Pill Textarea Composer

<frozen-after-approval>

## Intent
Upgrade `InboxDisabledBanner` into an interactive clickable capability pill opening an upward breakdown popover (active model, tool-calling state, RAG indexing status + source count, reindex state/error, and role-appropriate Admin vs Copy Request CTA), convert `AssistantStickyPromptFooter` from a single-line `<input>` into a `rounded-full` auto-growing `<textarea>` (`Enter` sends, `Shift+Enter` inserts newline), remove the remaining `text-white` utility on the send button in favor of `--color-primary-foreground`, and preserve 100% of existing attachments, `@`/`/` autocomplete, model/effort popover, `data-testid` contracts, and full Mode A `AssistantGovernanceModalAndStudio`.

## Boundaries
- **In scope**:
  - Upgrade `apps/web/src/features/inbox/InboxDisabledBanner.tsx` to wrap the status summary in a clickable button (`data-testid="assistant-capability-pill"`, `aria-expanded`, `aria-haspopup="dialog"`) that toggles an upward popover (`data-testid="assistant-capability-popover"`, `role="dialog"`) with close button, click-outside & `Escape` dismissal, breakdown rows (model, tool calling, RAG status & `ragSourceCount`, reindex error detail), and role-appropriate CTA.
  - Keep existing inline quick actions (`assistant-configure-chat-model-link`, `assistant-configure-embedding-link`, `assistant-relaunch-reindex-btn`, `assistant-capability-copy-request-btn`) as sibling controls outside the pill `<button>` when `needsConfiguration` is true so HTML5 validity and existing regression tests stay green.
  - Pass `ragSourceCount={orciaDocuments.length}` from `apps/web/src/features/inbox/index.tsx`.
  - Upgrade `AssistantStickyPromptFooter.tsx` to render an auto-growing `<textarea rows={1}>` inside a `rounded-full` composer bar (with `AssistantAttachedFilesInlineBar` rendered cleanly above the pill bar) and replace `text-white` with `text-[var(--color-primary-foreground)]`.
  - Update `inputRef` and `onInputKeyDown` types to `HTMLTextAreaElement` in `AssistantSpeedSelectorAndStreamView.tsx` and `AssistantSpeedSelectorHelpers.tsx`, allowing `Shift+Enter` to insert a newline while plain `Enter` triggers autocomplete selection or submit.
  - Add FR/EN i18n keys for the capability popover in `assistant_labels{,_fr,_en}.ts`.
  - Add L1a Vitest coverage in `apps/web/src/__tests__/story-s3-3-capability-pill-popover-and-pill-composer.test.tsx`.
- **Out of scope**:
  - Modifying `AssistantGovernanceModalAndStudio.tsx`, `AssistantGovernanceModeATabs.tsx`, `AssistantPromptPlusAndAutocomplete.tsx`, `AssistantModelAndEffortPopover.tsx`, or SSE/streaming hooks.
  - Changing `../ORCIA-DS`, `main`, backend APIs, routes, capabilities, or DB schemas.
  - Adding `lucide-react` imports, raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, or unapproved dependencies.

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `InboxDisabledBanner` (`assistant-capability-pill`) | Static non-interactive `<div>` pill | Clickable `<button>` (`aria-expanded`) toggling upward dialog popover (`assistant-capability-popover`) with model, tool calling, RAG status/count (`ragSourceCount`), reindex detail, and role-appropriate action; inline sibling quick CTAs preserved. |
| `AssistantStickyPromptFooter` (`assistant-three-speed-input`) | Single-line `<input type="text">` inside `rounded-2xl` | Auto-growing `<textarea rows={1}>` inside `rounded-full` pill (`assistant-composer-pill`); `Shift+Enter` inserts newline, `Enter` submits or accepts top `@`/`/` autocomplete match; attachments rendered above pill bar; send button uses `--color-primary-foreground`. |
| `AssistantGovernanceModalAndStudio` | Full Mode A dialog | Unchanged (`data-active-mode="MODE_A"`, all Mode A tabs preserved). |

</frozen-after-approval>

## Code Map
- `apps/web/src/features/inbox/InboxDisabledBanner.tsx`: clickable capability pill button + upward dialog popover + click-outside/`Escape` handling + optional `ragSourceCount` prop.
- `apps/web/src/features/inbox/index.tsx`: pass `ragSourceCount={orciaDocuments.length}` to `InboxDisabledBanner`.
- `packages/ui/src/primitives/AssistantStickyPromptFooter.tsx`: `HTMLTextAreaElement` auto-growing `<textarea>`, `rounded-full` pill container (`data-testid="assistant-composer-pill"`), attachments bar above pill, `--color-primary-foreground` send button.
- `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`: `HTMLTextAreaElement` ref/keydown, `Shift+Enter` newline vs `Enter` send/autocomplete.
- `packages/ui/src/primitives/AssistantSpeedSelectorHelpers.tsx`: `HTMLTextAreaElement` ref type on `useAssistantSpeedViewState`.
- `apps/web/src/i18n/locales/assistant_labels{,_fr,_en}.ts`: FR/EN popover title, labels, RAG count template, non-admin guidance, close aria-label.
- `apps/web/src/__tests__/story-s3-3-capability-pill-popover-and-pill-composer.test.tsx` (new): L1a tests for `E03-REQ-07..09` and `INV-2..4`.

## Tasks & Acceptance
1. Write failing TDD L1a tests in `apps/web/src/__tests__/story-s3-3-capability-pill-popover-and-pill-composer.test.tsx`.
2. Add FR/EN i18n keys in `apps/web/src/i18n/locales/assistant_labels{,_fr,_en}.ts`.
3. Update `apps/web/src/features/inbox/InboxDisabledBanner.tsx` and wire `ragSourceCount` in `apps/web/src/features/inbox/index.tsx`.
4. Update `AssistantStickyPromptFooter.tsx`, `AssistantSpeedSelectorAndStreamView.tsx`, and `AssistantSpeedSelectorHelpers.tsx`.
5. Run targeted Vitest suites (`@orcia/ui` + `@orcia/web`), `agent_check.py static`, `stage-diff` + quick flash review lens, update plan to `done`, run `agent_check.py close-story`, verify TLR, and commit atomically.

## Verification
Targeted Vitest suites passed:
- `@orcia/ui`: `assistant-workspace-core.test.tsx`, `assistant-workspace-citations-and-tools.test.tsx`, `assistant-workspace-governance.test.tsx`, `assistant-workspace-history-and-stream.test.tsx`, `story-26-9-assistant-ui-primitives.test.tsx`, `icon-registry-centralization.test.tsx` (6/6 suites, 21/21 tests passed; post-review re-run of 3 targeted suites: 9/9 passed).
- `@orcia/web`: `story-s3-3-capability-pill-popover-and-pill-composer.test.tsx`, `story-s3-2-reply-cards-citations-toolbar-process-picker.test.tsx`, `story-s3-1-mon-assistant-split-header-empty-state.test.tsx`, `assistant-space-canvas-and-ux-fixes.test.tsx`, `shell-assistant-agents-and-processes.test.tsx`, `story-19-6-assistant-no-embedding-blocking-and-f5.test.tsx`, `story-19-7-reindexing-banner-hub-and-f5.test.tsx`, `story-25-5-assistant-unlocked-and-rag-source-blocked.test.tsx`, `story-29-3-assistant-sanitization-and-rbac-notices.test.tsx`, `story-30-1-assistant-settings-explicit-save.test.tsx`, `story-31-6-composer-unlink-and-autocomplete.test.tsx`, `story-26-9-inbox-server-history-citations-and-deepen.test.tsx`, `story-22-3-assistant-inbox-and-broker.test.tsx`, `story-23-5-sobriety-and-citations-wiring.test.tsx`, `story-23-2-sse-auth-and-error-banner.test.tsx` (15/15 suites, 62/62 tests passed; post-review re-run of 7 targeted suites: 27/27 passed).
- `agent_check.py static`: passed (15 gates in 47.11s).
- Quick flash review lens findings fixed: derived accurate per-state `pillTitle` in `InboxDisabledBanner.tsx`, moved the `role="alert"` / `role="status"` live region wrapper outside `<button data-testid="assistant-capability-pill">` (RGAA 4.1), added `triggerRef` focus restoration and `aria-controls` on popover dismissal (`Escape` / close button), cleared popover-scoped copy feedback on close, and added `isMobile` to the textarea auto-grow `useEffect` dependency list in `AssistantStickyPromptFooter.tsx`.
- Stabilized `useUnsavedChangesDialogGuard` in `packages/ui/src/components/RgaaModalDialog.tsx` using `isDirtyRef` / `onCloseRef` so the `window` `Escape` listener does not tear down/re-register on every render (eliminating a race condition in `rgaa-modals-escape-unsaved-guard.test.tsx` observed during full `close-story` parallel Vitest execution).
- All created/modified files stay `<= 400` lines (`AssistantSpeedSelectorHelpers.tsx`: 389, `InboxDisabledBanner.tsx`: 383, `index.tsx`: 381, `AssistantSpeedSelectorAndStreamView.tsx`: 333, `AssistantStickyPromptFooter.tsx`: 297, `story-s3-3-capability-pill-popover-and-pill-composer.test.tsx`: 282, `assistant_labels_fr.ts`: 152, `assistant_labels_en.ts`: 149, `assistant_labels.ts`: 77).
- `E03-REQ-10` note: Epic-level `agent_check.py gate --profile pre-merge` and Playwright E2E specs `02, 12, 21, 22, 29, 30` execute at Epic 3 completion before merging to `main` (`INV-7`).

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `apps/web/src/__tests__/story-s3-3-capability-pill-popover-and-pill-composer.test.tsx` | Covers `E03-REQ-07..09`, `INV-2..4`, focus restoration, live-region ARIA placement, `Shift+Enter` vs `Enter`, `rounded-full` pill composer, and Mode A governance continuity. |
| L1b | N/A | None | Pure UI alignment and i18n; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods modified. |
| L3 | N/A | None | No PG18/Redis/SeaweedFS integration changes. |
| L4 | N/A | None | No LLM/prompt/cassette logic changed. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`02, 12, 21, 22, 29, 30`) runs at Epic 3 completion (`INV-7`). |
