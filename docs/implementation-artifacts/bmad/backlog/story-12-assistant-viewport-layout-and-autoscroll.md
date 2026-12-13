---
id: 12
type: story
title: "Fix Assistant viewport-locked layout and auto-scroll behavior"
parent: backlog
covers: [CAP-075, CAP-160]
invariants: [AD-17, R-CORE-02, R-CORE-11]
context:
  - docs/architecture/ARCHITECTURE-SPINE.md
  - docs/product/capabilities-index.md
  - apps/web/src/routes/SpaceLayoutGuardView.tsx
  - apps/web/src/components/ModuleWorkspaceView.tsx
  - apps/web/src/features/inbox/index.tsx
  - packages/ui/src/primitives/AssistantSpeedSelectorHelpers.tsx
  - packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx
  - apps/web/src/__tests__/assistant-space-canvas-and-ux-fixes.test.tsx
  - packages/ui/src/__tests__/assistant-workspace-core.test.tsx
after: []
refined: true
hitl: false
risk: medium
---

# Fix Assistant viewport-locked layout and auto-scroll behavior

## Description

In `/spaces/$wsId/assistant`, a missing flex and height constraint on the space route shell breaks the `100dvh` layout chain, pushing the scrollbar onto outer `<main>`, letting the `Historique` card overflow past the viewport, and hiding the sticky prompt footer. Additionally, `useAssistantPinnedScroll` misses trace, step-count, error, stop, and prompt triggers, unpins during large streamed chunks, mutates `scrollTop` inside `requestAnimationFrame` without re-checking pin state, and forces `fullHeightCanvas={true}` on mobile. Restoring the flex height chain, preserving the mobile fallback, and hardening pinned scroll behavior keeps scrolling inside `assistant-central-scrollable-stream` and tracks live Assistant updates.

## Requirements

- **REQ-01 — Space route flex chain:** WHEN `/spaces/$wsId/assistant` renders, `SpaceLayoutGuardView` shall apply `flex h-full min-h-0 flex-1 flex-col` without `overflow-hidden` to `space-route-shell-${wsId}`.
- **REQ-02 — Assistant canvas flex grow:** WHEN `isAssistantFullCanvas` is true, `ModuleWorkspaceView` shall include `flex-1` in `flex h-full min-h-0 flex-1 flex-col gap-3`.
- **REQ-03 — Desktop viewport bounding:** WHEN the Assistant view renders on desktop, the layout shall bound the Assistant card, `Historique` panel, and prompt footer inside the viewport.
- **REQ-04 — Non-assistant space scrolling:** WHEN a non-assistant space page renders inside `SpaceLayoutGuardView`, the outer `<main>` container shall scroll vertically without clipping.
- **REQ-05 — Mobile canvas height fallback:** IF `isMobile` is true, THEN `InboxFeaturePanel` shall pass `fullHeightCanvas={false}` to activate the `calc(100dvh - 190px)` fallback.
- **REQ-06 — Expanded auto-scroll triggers:** WHEN `reflexiveTraceSlot`, `stepProgress.length`, `errorMessage`, `errorSlot`, `isStoppedVisible`, or `shownUserQuestion` changes while pinned, `useAssistantPinnedScroll` shall scroll the stream to bottom.
- **REQ-07 — Programmatic scroll guard:** IF a large streamed chunk grows `scrollHeight` during programmatic scrolling, THEN `handleStreamScroll` shall keep `isUserPinnedToBottomRef` true.
- **REQ-08 — Animation frame pin check:** WHEN a scheduled `requestAnimationFrame` callback executes, `useAssistantPinnedScroll` shall verify `isUserPinnedToBottomRef` before updating `scrollTop`.
- **REQ-09 — Manual unpin on scroll up:** WHEN a user scrolls more than 48 pixels above the stream bottom, `handleStreamScroll` shall set pinned state to false.
- **REQ-10 — Reset pin on conversation change:** WHEN `resetSignal` increments or a user switches threads in `Historique`, `useAssistantPinnedScroll` shall reset pinned state to true.

## Invariants & Boundaries

- Binding invariants: `AD-17` (scoped regression tests, zero test padding), `R-CORE-02` (TDD and Vitest regression coverage), `R-CORE-11` (modified files within the 400-line ceiling).
- Must not change: Non-assistant space page scrolling via `<main>`, mobile `maxHeight: "calc(100dvh - 190px)"` fallback, and existing Assistant card visual styling.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02, REQ-03, REQ-04 | Render `/spaces/$wsId/assistant` and non-assistant space routes on desktop | Full `flex h-full min-h-0 flex-1 flex-col` chain present without `overflow-hidden` on `space-route-shell-${wsId}` | Vitest (`apps/web/src/__tests__/assistant-space-canvas-and-ux-fixes.test.tsx`) |
| REQ-05 | Render `InboxFeaturePanel` with `isMobile === true` | `fullHeightCanvas` is `false` and `maxHeight: "calc(100dvh - 190px)"` applies | Vitest (`apps/web/src/__tests__/assistant-space-canvas-and-ux-fixes.test.tsx`) |
| REQ-06, REQ-07, REQ-08 | Update `reflexiveTraceSlot`, `stepProgress.length`, errors, stop state, or >48px streamed chunk while pinned | Stream scrolls to bottom without false unpinning; `rAF` respects `isUserPinnedToBottomRef` | Vitest (`packages/ui/src/__tests__/assistant-workspace-core.test.tsx`) |
| REQ-09, REQ-10 | Scroll up >48px, then trigger `resetSignal` (`+ Nouvelle conversation`) or switch threads in `Historique` | Manual scroll-up unpins; `resetSignal` or thread switch resets pinned state to `true` | Vitest (`packages/ui/src/__tests__/assistant-workspace-core.test.tsx`) |

Verify: Render `/spaces/$wsId/assistant` on desktop and mobile viewports, confirm inner stream scrolling with a bounded `Historique` card and visible sticky footer, and run targeted Vitest suites plus frontend typecheck/lint.

## References

- spine — `docs/architecture/ARCHITECTURE-SPINE.md` (`AD-17`)
- capabilities — `docs/product/capabilities-index.md` (`CAP-075`, `CAP-160`)
- frontend — `apps/web/src/routes/SpaceLayoutGuardView.tsx`, `apps/web/src/components/ModuleWorkspaceView.tsx`, `apps/web/src/features/inbox/index.tsx`
- ui — `packages/ui/src/primitives/AssistantSpeedSelectorHelpers.tsx`, `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`
- tests — `apps/web/src/__tests__/assistant-space-canvas-and-ux-fixes.test.tsx`, `packages/ui/src/__tests__/assistant-workspace-core.test.tsx`

## Notes

- Implementation targets from bugfix brief:
  - `apps/web/src/routes/SpaceLayoutGuardView.tsx` (L212-L216): add `className="flex h-full min-h-0 flex-1 flex-col"` to `space-route-shell-${resolvedWsId}` without `overflow-hidden`.
  - `apps/web/src/components/ModuleWorkspaceView.tsx` (L54-L56): include `flex-1` (`"flex h-full min-h-0 flex-1 flex-col gap-3"`) when `isAssistantFullCanvas` is `true`.
  - `apps/web/src/features/inbox/index.tsx` (L221): pass `fullHeightCanvas={!isMobile}`.
  - `packages/ui/src/primitives/AssistantSpeedSelectorHelpers.tsx` (L197-L247) and `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` (L67-L79): expand `useAssistantPinnedScroll` triggers (and optionally attach a `ResizeObserver` to the inner stream content wrapper), guard programmatic scroll against >48px `scrollHeight` growth false unpinning, re-check `isUserPinnedToBottomRef.current` inside `requestAnimationFrame`, and reset `isPinnedToBottom` on `resetSignal` (`+ Nouvelle conversation`) or `Historique` thread switches.
- Implementation, tests, and TLR closure will run in a separate conversation after approval.
