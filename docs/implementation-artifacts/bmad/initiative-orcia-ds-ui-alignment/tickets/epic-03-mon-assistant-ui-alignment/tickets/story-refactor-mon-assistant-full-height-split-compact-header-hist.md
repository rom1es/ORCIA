---
id: 1
type: story
title: "Refactor Mon Assistant Full-Height Split Compact Header History Drawer and 2x2 Empty State"
parent: epic-03-mon-assistant-ui-alignment
covers: [E03-REQ-01, E03-REQ-02, E03-REQ-03]
okrs: [OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/features/inbox/index.tsx, apps/web/src/features/inbox/AssistantTopToolbar.tsx, apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: medium
---

# Refactor Mon Assistant Full-Height Split Compact Header History Drawer and 2x2 Empty State

## Description

Refactors `InboxFeaturePanel` into a flush full-height split with a `240px` collapsible `AssistantHistoryDrawer` (Cobalt active tint, `PanelLeftClose`, hover trash icon with tooltip), an `OrciaIntegratedPageHeader compact` right pane, `max-w-3xl mx-auto` feed centering, and an actionable 2x2 `@agent` starter empty state plus 0-pack onboarding banner.

## Requirements

- **E03-REQ-01 — Full-Height Split & Compact Header:** `InboxFeaturePanel` shall render a flush `240px` collapsible `AssistantHistoryDrawer` beside an `OrciaIntegratedPageHeader compact` pane without nested card borders.
- **E03-REQ-02 — History Drawer Icon Actions:** `AssistantHistoryDrawer` shall show Cobalt active styling, `PanelLeftClose` collapse button, and hover-revealed crimson trash icon button with tooltip while preserving server thread deletion.
- **E03-REQ-03 — Centered Feed & Actionable Empty State:** The conversation feed shall constrain width to `max-w-3xl mx-auto` and render either a 0-pack onboarding banner or a 2x2 `@agent` starter prompt grid when empty.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `useServerAssistantThreads` persistence, thread selection/resume, or existing `data-testid`s.
- Planned new file: `apps/web/src/features/inbox/AssistantEmptyStateCards.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-01 | Render `InboxFeaturePanel` with open and closed drawer | Full-height split without double card border and compact header | Vitest |
| E03-REQ-02 | Hover thread item and click trash icon button | Calls server thread delete handler with tooltip accessible label | Vitest |
| E03-REQ-03 | Render empty workspace (0 packs) and active workspace | Shows role-aware 0-pack banner or 2x2 `@agent` cards prefilling composer | Vitest |

Verify: Unit tests confirm full-height split without nested card borders, hover delete icon wired to server deletion, 0-pack role-aware banner, and `@agent` starter prompt prefill.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-03-mon-assistant-ui-alignment/epic-03-mon-assistant-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [AssistantView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/AssistantView.tsx)
