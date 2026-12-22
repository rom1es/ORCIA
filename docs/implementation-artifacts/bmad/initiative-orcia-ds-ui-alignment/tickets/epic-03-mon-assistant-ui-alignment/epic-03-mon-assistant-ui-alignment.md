---
type: epic
title: "Mon Assistant UI Alignment"
parent: "initiative-orcia-ds-ui-alignment"
covers: [CAP-3]
okrs: [OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-7]
sources:
  - apps/web/src/features/inbox/index.tsx
  - apps/web/src/features/inbox/AssistantTopToolbar.tsx
  - apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx
  - apps/web/src/features/inbox/InboxDisabledBanner.tsx
  - packages/ui/src/primitives/AssistantStickyPromptFooter.tsx
companions: []
after: [epic-01-ui-foundation-and-shell-chrome]
refined: true
risk: high
status: done
---

# Mon Assistant UI Alignment

## Description

This epic aligns `Mon Assistant` (`/spaces/$workspaceId/assistant`) to `ORCIA-DS@42855a5`'s flush full-height split layout, compact integrated header, centered `max-w-3xl` stream, 2x2 `@agent` starter empty state, elevated reply cards with in-bubble citations, interactive capability pill popover, auto-growing pill `<textarea>` composer, and opt-in process picker handoff modal, preserving 100% of real SSE streaming, plugins, attachments, and Mode A governance.

## Outcome

Users read and converse inside a calm, full-height `Mon Assistant` workspace with multiline drafting, discoverable `@agent` starters, transparent capability status, and explicit process handoffs without losing any streaming, plugin, citation inspection, or governance control.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-3 | `Mon Assistant` UI Alignment | Nested card borders, uncentered stream, single-line `<input>`, citations only on last turn, blind process navigation | Full-height split, compact header, `max-w-3xl` feed, 2x2 `@agent` empty state, in-bubble citations, popover pill, `<textarea>` pill composer, process picker | Full SSE/stop/reattach, MathML/Mermaid/MCP App Webview plugins, Mode A governance intact | All Assistant turns show compact toolbar and citations open `SourceLineInspectorDrawer` | Unit tests, `agent_check.py static`, Playwright `02, 12, 21, 22, 29, 30` | `S3.1`–`S3.3` |

## Invariants

- **INV-1 — Source-of-Truth & No Copy-Paste Rule:** Engineers shall adapt existing `ORCIA` inbox and `Assistant*` primitives toward `ORCIA-DS@42855a5` and shall never copy-paste `AssistantView.tsx` to rewire logic.
- **INV-2 — Design System & Zero Unapproved Dependencies (`AD-22` / `R-CORE-06`):** Production UI shall contain zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, zero `lucide-react` imports, and zero unapproved dependencies.
- **INV-3 — Bilingual i18n & English Docs:** Production UI shall externalize all user-facing strings into `apps/web/src/i18n/locales/{fr,en}.ts`, and tracked Markdown docs shall pass `check_markdown_english.py`.
- **INV-4 — Route, TestID, Governance & RGAA 4.1 Continuity:** Preserve SSE background streaming, stop/abort, `AssistantThinkingSubWindow`, `AgentExecutionTrace`, `AssistantApprovalRequiredCard`, `PermissionBrokerCard`, MathML/Mermaid/MCP App Webview plugins, file uploads, `@`/`/` autocomplete, `SourceLineInspectorDrawer`, and full `AssistantGovernanceModalAndStudio` Mode A.
- **INV-5 — File Hygiene & Story Scope (`R-CORE-11`):** Every created or modified file shall stay `<= 400` lines and every story shall stay within `<= 15` touched files.
- **INV-7 — Incremental Merge & E2E Baseline/Post-Epic Gate:** Verify Playwright specs `02, 12, 21, 22, 29, 30` green before `S3.1`, pass `agent_check.py gate --profile pre-merge` and those specs after `S3.3`, and merge to `main`.

## Requirements

- **E03-REQ-01 — Full-Height Split & Compact Header:** `InboxFeaturePanel` shall render a flush `240px` collapsible `AssistantHistoryDrawer` beside an `OrciaIntegratedPageHeader compact` pane without nested card borders.
- **E03-REQ-02 — History Drawer Icon Actions:** `AssistantHistoryDrawer` shall show Cobalt active styling, `PanelLeftClose` collapse button, and hover-revealed crimson trash icon button with tooltip while preserving server thread deletion.
- **E03-REQ-03 — Centered Feed & Actionable Empty State:** The conversation feed shall constrain width to `max-w-3xl mx-auto` and render either a 0-pack onboarding banner or a 2x2 `@agent` starter prompt grid when empty.
- **E03-REQ-04 — Elevated Reply Cards & In-Bubble Citations:** Assistant messages shall render on `--color-surface-card` with optional `@agentSlug` badge and collapsible source/glossary citation cards inside the bubble footer wired to `SourceLineInspectorDrawer`.
- **E03-REQ-05 — All-Turn Action Toolbar & Process Picker:** Every assistant turn shall display compact `28x28` action buttons (`LIKE`/`DISLIKE`, copy, regenerate, save draft, deepen) and `Poursuivre dans un Processus` opening an active-process picker modal.
- **E03-REQ-06 — Streaming & Plugin Continuity:** Assistant rendering shall preserve live SSE streaming, abort/stop, `Follow live`, `AssistantThinkingSubWindow`, `AgentExecutionTrace`, approval cards, and MathML/Mermaid/MCP App Webview plugins.
- **E03-REQ-07 — Interactive Capability Pill Popover:** `InboxDisabledBanner` shall present a single clickable capability pill opening a popover with active model, tool-calling state, RAG count, reindex status, and role-appropriate action.
- **E03-REQ-08 — Auto-Growing Pill Composer:** `AssistantStickyPromptFooter` shall upgrade the single-line `<input>` to an auto-growing `<textarea>` (`Enter` send, `Shift+Enter` newline) inside a `rounded-full` pill preserving attachments, `@`/`/` autocomplete, and model/effort popover.
- **E03-REQ-09 — Full Mode A Governance Continuity:** `AssistantGovernanceModalAndStudio` shall remain fully wired and never downgrade to the two mock switches shown in `ORCIA-DS`.
- **E03-REQ-10 (OKR-3) — Pre/Post Epic E2E Verification:** WHEN Epic 3 finishes, `agent_check.py gate --profile pre-merge` and Playwright specs `02, 12, 21, 22, 29, 30` shall record passing results before merging to `main`.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S3.1** | Full-height split, compact header, History Drawer & 2x2 `@agent` empty state | `E03-REQ-01, E03-REQ-02, E03-REQ-03` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-3` |
| **S3.2** | Elevated reply cards, in-bubble citations, all-turn toolbar & Process Picker | `E03-REQ-04, E03-REQ-05, E03-REQ-06` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-3` |
| **S3.3** | Interactive capability pill popover & auto-growing pill `<textarea>` composer | `E03-REQ-07, E03-REQ-08, E03-REQ-09, E03-REQ-10` | `INV-1, INV-2, INV-3, INV-4, INV-5, INV-7` | `OKR-3` |

## Done when

- Baseline Playwright specs `02, 12, 21, 22, 29, 30` were verified green before `S3.1`, and pass again after `S3.3` (`INV-7`, `OKR-3`).
- `Mon Assistant` renders edge-to-edge with `max-w-3xl` centering, 2x2 `@agent` empty state, in-bubble citations, all-turn toolbar, popover capability pill, `<textarea>` pill composer, and process picker modal (`E03-REQ-01`..`08`).
- Full SSE abort/reattach, plugins (MathML/Mermaid/MCP App Webview), attachments, and Mode A governance pass regression checks (`E03-REQ-06`, `E03-REQ-09`, `INV-4`).
- `agent_check.py gate --profile pre-merge` passes and Epic 3 merges to `main` (`INV-7`).

## Boundaries

- Non-goal: Do not alter backend SSE protocols, background stream store semantics, or Mode A prompt telemetry assembly.
- Non-goal: Do not implement Workflow Studio or Launch/Cancel modals (Epic 5).

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/initiative-orcia-ds-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [AssistantView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/AssistantView.tsx)
