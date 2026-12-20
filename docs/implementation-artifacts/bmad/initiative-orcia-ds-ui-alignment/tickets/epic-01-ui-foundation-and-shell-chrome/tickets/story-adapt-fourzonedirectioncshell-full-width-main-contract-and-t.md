---
id: 2
type: story
title: "Adapt FourZoneDirectionCShell Full-Width Main Contract and Toast Provider"
parent: epic-01-ui-foundation-and-shell-chrome
covers: [E01-REQ-05]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-4, INV-5]
context: [packages/ui/src/primitives/FourZoneDirectionCShell.tsx, packages/ui/src/primitives/FourZoneShellWorkspaceBody.tsx, apps/web/src/components/ShellContainer.tsx]
after: [1]
refined: true
hitl: false
risk: medium
---

# Adapt FourZoneDirectionCShell Full-Width Main Contract and Toast Provider

## Description

Adds an opt-in full-width edge-to-edge `<main>` layout mode to `FourZoneDirectionCShell` while preserving default `p-6` padding for unmigrated routes, and mounts a global `OrciaToastProvider` wrapping `OrciaToastContainer` alongside persistent RFC 9457 banners.

## Requirements

- **E01-REQ-05 — Edge-to-Edge Shell Main Contract:** `FourZoneDirectionCShell` shall support an opt-in full-width `<main>` mode while preserving default padding for unmigrated routes.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-4`, `INV-5`.
- Must not change: Default rendering of `/login`, `/bootstrap`, `/profile`, `/showcase`, `/wizards`, or persistent RFC 9457 banners.
- Planned new file: `apps/web/src/components/OrciaToastProvider.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-05a | Mount `FourZoneDirectionCShell` with `integratedLayout={true}` | `<main>` drops `p-6` and uses `overflow-hidden` so child owns inner scroll | Vitest |
| E01-REQ-05b | Mount `FourZoneDirectionCShell` with default props | `<main>` retains `p-6 overflow-y-auto` for unmigrated routes | Vitest |
| E01-REQ-05c | Enqueue 4 toasts via `OrciaToastProvider` | Displays max 3 toasts and auto-dismisses after timeout | Vitest |

Verify: Shell unit tests verify both edge-to-edge and padded layout modes plus toast queue behavior (`aria-live="polite"`, max 3, auto-dismiss).

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-01-ui-foundation-and-shell-chrome/epic-01-ui-foundation-and-shell-chrome.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [App.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/App.tsx), [Toast.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/Toast.tsx)
