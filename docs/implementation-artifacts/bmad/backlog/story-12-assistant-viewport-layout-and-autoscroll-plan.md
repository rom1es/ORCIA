---
title: 'Story 12: Fix Assistant viewport-locked layout and auto-scroll behavior'
type: bugfix
ticket: '12'
created: '2026-12-13'
status: built
baseline_revision: 'ec3ab4a953a0914a3ee5fff72b594db4eea3c1d5' # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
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
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `CAP-075`, `CAP-160`, `REQ-01`..`REQ-10`, `AD-17`, `R-CORE-02`, `R-CORE-11`

**Problem:** Missing flex/height classes break the Assistant `100dvh` layout chain, mobile forces `fullHeightCanvas={true}`, and `useAssistantPinnedScroll` misses triggers, false-unpins on large chunks, skips `rAF` pin checks, and ignores thread switches.

**Approach:** Restore flex height chain (no `overflow-hidden`), pass `fullHeightCanvas={!isMobile}` and `activeConversationId`, and harden `useAssistantPinnedScroll`.

## Boundaries & Constraints

**Always:** Keep non-assistant `<main>` scroll, mobile `calc(100dvh - 190px)` fallback, Assistant card styling, `AD-17` tests, and `<= 400` L per file (`R-CORE-11`).

**Never:** Add `overflow-hidden` to `SpaceLayoutGuardView`, suppress manual scroll-up unpinning, or `git push`.

## I/O & Edge-Case Matrix

| ID | Scenario | Expected | Guard |
|---|---|---|---|
| REQ-01..03 | Desktop Assistant | `flex h-full min-h-0 flex-1 flex-col` (no `overflow-hidden`); `flex-1` bounds stream, `Historique`, footer | None |
| REQ-04..05 | Non-assistant / mobile | `<main>` `overflow-y-auto`; mobile `fullHeightCanvas={false}` -> `calc(100dvh - 190px)` | Restore `innerWidth` |
| REQ-06..09 | Triggers, chunk, `rAF`, up | Expanded triggers + `ResizeObserver` scroll; `>48px` chunk keeps pin; `rAF` checks pin; `>48px` up unpins | Cleanup on unmount |
| REQ-10 | Pin reset | `resetSignal` or `Historique` switch resets pin to `true` | None |

</frozen-after-approval>

## Code Map

Scout: `.agent_check/tmp/scout_pack-story-12-assistant-viewport-layout-and-autoscroll.md`

- `apps/web/src/routes/SpaceLayoutGuardView.tsx` & `apps/web/src/components/ModuleWorkspaceView.tsx` -- Flex/height chain (`REQ-01`..`REQ-04`).
- `apps/web/src/features/inbox/index.tsx` -- `fullHeightCanvas={!isMobile}` and `activeConversationId` (`REQ-05`, `REQ-10`).
- `packages/ui/src/primitives/AssistantSpeedSelectorTypes.ts`, `packages/ui/src/primitives/AssistantSpeedSelectorHelpers.tsx`, `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` -- Hardened `useAssistantPinnedScroll` (`REQ-06`..`REQ-10`).

## Tasks & Acceptance

**Execution:**
- [x] Add `REQ-01`..`REQ-10` Vitest regression tests (`<= 400` L).
- [x] Fix flex/height chain, mobile fallback, and `useAssistantPinnedScroll`.

## Implementation Notes

- Implemented `REQ-01`..`REQ-10`; all 8 edited files `<= 391` L. `@orcia/ui` Vitest (4/4) & typecheck, `@orcia/web` Vitest (9/9) & lint, and `post-worker` gate (6/6) pass. (`@orcia/web` `tsc` has 1 pre-existing unrelated error in `story-guided-git-sources-onboarding-and-unified-health.test.tsx:367`.)

## Plan Change Log

## Review Triage Log

- `quick` (`flash`) on `.agent_check/tmp/diff-ec3ab4a953a0.diff`: `0 high`, `0 medium`, `1 low` (`assistant-workspace-core.test.tsx:29` duplicate spread -> removed, re-verified).

## Verification

### AD-17 Test Delta

| Layer | Action | Target Files / Scope | Rationale / Invariant |
|---|---|---|---|
| L1a | N/A | None | Frontend layout/scroll fix only; no Python units |
| L1b | N/A | None | No API schema or HTTP client changes |
| L2 | N/A | None | No DB, Redis, SeaweedFS, or backend changes |
| L3 | N/A | None | No DBOS/Dramatiq workflow or queue changes |
| L4 | N/A | None | No LLM/RAG pipeline or prompt changes |
| Security | N/A | None | No auth, RBAC, tenant, or secret changes |
| L5 | Extend | `packages/ui/src/__tests__/assistant-workspace-core.test.tsx`, `apps/web/src/__tests__/assistant-space-canvas-and-ux-fixes.test.tsx` | Verifies `REQ-01`..`REQ-10` layout, mobile fallback, triggers, guards, `rAF`, resets |

**Commands:**
- `pnpm --filter @orcia/ui test src/__tests__/assistant-workspace-core.test.tsx`
- `pnpm --filter @orcia/web test src/__tests__/assistant-space-canvas-and-ux-fixes.test.tsx src/__tests__/shell-desktop-viewport-scroll-lock-audit.test.tsx`
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --story-id story-12-assistant-viewport-layout-and-autoscroll`
- `.venv/bin/python scripts/agent_check.py close-story --story docs/implementation-artifacts/bmad/backlog/story-12-assistant-viewport-layout-and-autoscroll.md`
