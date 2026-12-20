---
id: 3
type: story
title: "Align Contextual Sidebar Collapse Collapsed Controls and Navigation Labels"
parent: epic-01-ui-foundation-and-shell-chrome
covers: [E01-REQ-06, E01-REQ-07]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [packages/ui/src/primitives/FourZoneSidebarRail.tsx, packages/ui/src/primitives/ContextualSidebarPlatformMode.tsx, packages/ui/src/primitives/ContextualSidebarSpaceMode.tsx, packages/ui/src/primitives/SpaceSwitcherPopover.tsx, packages/ui/src/primitives/SidebarAccountPopover.tsx, apps/web/src/components/ShellContainer.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1, 2]
refined: true
hitl: false
risk: medium
---

# Align Contextual Sidebar Collapse Collapsed Controls and Navigation Labels

## Description

Aligns `FourZoneSidebarRail` and mode panels with `ORCIA-DS@42855a5`: inline Space-mode collapse, `64px` collapsed Space Switcher, `+` button, and indicator dots, adding `Mon Glossaire` (Platform) and `Processus` (Space Configuration) entries plus `Mon Travail` labels, while preserving `SidebarAccountPopover` and real RBAC.

## Requirements

- **E01-REQ-06 — Contextual Sidebar Alignment:** `FourZoneSidebarRail` and mode panels shall align Space-mode inline collapse, 64px collapsed controls, `Mon Glossaire`, `Processus`, and `Mon Travail` labels.
- **E01-REQ-07 — Sidebar Account Guard:** IF a contributor opens the sidebar footer, THEN the shell shall render `SidebarAccountPopover` and never render a demo role switcher.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: Real RBAC gating, `readOnlyObserver` handling, Day-0 `disabledMenuKeys` tooltips, or `SidebarAccountPopover` menu items.
- Use `<OrciaIcon />` exclusively (zero `lucide-react` imports; replace `text-white` with `text-[var(--color-primary-foreground)]`).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-06a | Render Space mode expanded and collapsed (`64px`) | Inline collapse sits beside back link; collapsed rail keeps switcher, `+`, and indicator dots | Vitest |
| E01-REQ-06b | Render Platform and Space nav lists in FR and EN | Shows `Mon Glossaire`, `Mon Travail`, and `Processus` (`process-studio`) localized labels | Vitest |
| E01-REQ-07 | Open sidebar footer menu | Renders `SidebarAccountPopover` with real user identity and zero demo role switcher | Vitest |

Verify: Sidebar unit tests confirm expanded and collapsed controls, updated FR/EN labels, zero demo role switcher, and intact `SidebarAccountPopover` plus Day-0 disabled tooltips.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-01-ui-foundation-and-shell-chrome/epic-01-ui-foundation-and-shell-chrome.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [Sidebar.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/Sidebar.tsx)
