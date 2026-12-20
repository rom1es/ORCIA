---
id: 3
type: story
title: "Add Capability Pill Popover and Auto-Growing Pill Textarea Composer"
parent: epic-03-mon-assistant-ui-alignment
covers: [E03-REQ-07, E03-REQ-08, E03-REQ-09, E03-REQ-10]
okrs: [OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-7]
context: [apps/web/src/features/inbox/InboxDisabledBanner.tsx, packages/ui/src/primitives/AssistantStickyPromptFooter.tsx, packages/ui/src/primitives/AssistantPromptPlusAndAutocomplete.tsx, packages/ui/src/primitives/AssistantModelAndEffortPopover.tsx, packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1]
refined: true
hitl: false
risk: high
---

# Add Capability Pill Popover and Auto-Growing Pill Textarea Composer

## Description

Upgrades `InboxDisabledBanner` into an interactive capability pill popover displaying model, tool-calling, RAG indexing, source count, and role-appropriate action, converts `AssistantStickyPromptFooter` to a `rounded-full` auto-growing `<textarea>` (`Enter` send, `Shift+Enter` newline), keeps full Mode A governance intact, and closes Epic 3 with pre-merge and E2E gates.

## Requirements

- **E03-REQ-07 — Interactive Capability Pill Popover:** `InboxDisabledBanner` shall present a single clickable capability pill opening a popover with active model, tool-calling state, RAG count, reindex status, and role-appropriate action.
- **E03-REQ-08 — Auto-Growing Pill Composer:** `AssistantStickyPromptFooter` shall upgrade the single-line `<input>` to an auto-growing `<textarea>` (`Enter` send, `Shift+Enter` newline) inside a `rounded-full` pill preserving attachments, `@`/`/` autocomplete, and model/effort popover.
- **E03-REQ-09 — Full Mode A Governance Continuity:** `AssistantGovernanceModalAndStudio` shall remain fully wired and never downgrade to the two mock switches shown in `ORCIA-DS`.
- **E03-REQ-10 (OKR-3) — Pre/Post Epic E2E Verification:** WHEN Epic 3 finishes, `agent_check.py gate --profile pre-merge` and Playwright specs `02, 12, 21, 22, 29, 30` shall record passing results before merging to `main`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`, `INV-7`.
- Must not change: Local file upload picker, workspace document attach menu, `PackSlotUnboundInlineAlert`, or Mode A 5-layer prompt telemetry.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-07 | Click capability pill above composer | Opens upward popover showing model, tools, RAG source count, and CTA | Vitest |
| E03-REQ-08 | Press `Shift+Enter` then `Enter` inside `<textarea>` | Inserts newline on `Shift+Enter`; submits prompt on `Enter` | Vitest |
| E03-REQ-09 | Open Assistant Settings | Renders full `AssistantGovernanceModalAndStudio` Mode A tabs intact | Vitest |
| E03-REQ-10 | Run `gate --profile pre-merge` and Playwright `02, 12, 21, 22, 29, 30` | All gates pass before Epic 3 merges into `main` | Gate + E2E |

Verify: Unit tests confirm popover breakdown, multiline `Shift+Enter` vs `Enter` submit, intact attachments and Mode A governance modal, and Epic 3 passes `gate --profile pre-merge` plus Playwright specs `02, 12, 21, 22, 29, 30`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-03-mon-assistant-ui-alignment/epic-03-mon-assistant-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [AssistantView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/AssistantView.tsx)
