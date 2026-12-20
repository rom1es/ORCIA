---
id: 4
type: story
title: "Align TopBar Brand Mark Quick Theme Toggle Compact Search Trigger and Help Button"
parent: epic-01-ui-foundation-and-shell-chrome
covers: [E01-REQ-08, E01-REQ-09, E01-REQ-12]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-7]
context: [packages/ui/src/primitives/FourZoneTopHeaderSection.tsx, packages/ui/src/primitives/FourZoneNotificationsDrawer.tsx, apps/web/src/components/ShellContainer.tsx, apps/web/src/components/useSidebarAccountSettings.ts, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1, 2]
refined: true
hitl: false
risk: medium
---

# Align TopBar Brand Mark Quick Theme Toggle Compact Search Trigger and Help Button

## Description

Updates `FourZoneTopHeaderSection` with the SVG `brandLogo` mark (`w-7 h-7`), `text-sm` breadcrumbs, deduplicated `⌘K` trigger, backend-persisted quick Theme toggle, and `OrciaButton` Help toggle while preserving `FourZoneNotificationsDrawer`, then closes Epic 1 with pre-merge and E2E gates.

## Requirements

- **E01-REQ-08 — TopBar Alignment & Theme Toggle:** `FourZoneTopHeaderSection` shall render SVG `brandLogo`, `text-sm` breadcrumbs, deduplicated `⌘K` trigger, `OrciaButton` Help toggle, and backend-persisted theme toggle.
- **E01-REQ-09 — Notifications Continuity:** `FourZoneTopHeaderSection` shall preserve `FourZoneNotificationsDrawer` with SSE updates, claim/release actions, and `/activity` link.
- **E01-REQ-12 (OKR-1) — Pre/Post Epic E2E Verification:** WHEN Epic 1 finishes, `agent_check.py gate --profile pre-merge` and Playwright specs `00, 11, 23, 29, 30` shall record passing results before merging to `main`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`, `INV-7`.
- Must not change: Notification SSE subscriptions, claim/release lock pills, or `/help` route active-button disabled guard.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-08 | Click quick Theme toggle in TopBar | Calls `handleUpdatePreferences({ theme })` and updates `[data-theme]` immediately | Vitest |
| E01-REQ-09 | Click Notifications trigger with unread count | Opens `FourZoneNotificationsDrawer` with claim/release and `/activity` link intact | Vitest |
| E01-REQ-12 | Run `agent_check.py gate --profile pre-merge` and Playwright `00, 11, 23, 29, 30` | All checks pass before Epic 1 merges into `main` | Gate + E2E |

Verify: TopBar tests confirm theme toggle persistence via `useSidebarAccountSettings`, intact notifications drawer, and Epic 1 passes `gate --profile pre-merge` plus Playwright specs `00, 11, 23, 29, 30`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-01-ui-foundation-and-shell-chrome/epic-01-ui-foundation-and-shell-chrome.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [TopBar.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/TopBar.tsx), [HelpDrawer.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/HelpDrawer.tsx)
