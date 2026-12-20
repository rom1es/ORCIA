---
id: 2
type: story
title: "Elevate Assistant Reply Cards In-Bubble Citations All-Turn Toolbar and Process Picker"
parent: epic-03-mon-assistant-ui-alignment
covers: [E03-REQ-04, E03-REQ-05, E03-REQ-06]
okrs: [OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [packages/ui/src/primitives/AssistantQuestionBubbleAndSanitizer.tsx, packages/ui/src/primitives/AssistantActiveStreamContent.tsx, packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx, apps/web/src/features/inbox/InboxActiveTraceAndTurns.tsx, packages/ui/src/components/SourceLineInspectorDrawer.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1]
refined: true
hitl: false
risk: high
---

# Elevate Assistant Reply Cards In-Bubble Citations All-Turn Toolbar and Process Picker

## Description

Renders assistant replies on elevated `--color-surface-card` bubbles with optional `@agentSlug` badge, moves collapsible structured source/glossary citation cards into the bubble footer wired to `SourceLineInspectorDrawer`, shows the compact `28x28` action toolbar on every assistant turn, and opens an active-process picker modal when clicking `Poursuivre dans un Processus`.

## Requirements

- **E03-REQ-04 — Elevated Reply Cards & In-Bubble Citations:** Assistant messages shall render on `--color-surface-card` with optional `@agentSlug` badge and collapsible source/glossary citation cards inside the bubble footer wired to `SourceLineInspectorDrawer`.
- **E03-REQ-05 — All-Turn Action Toolbar & Process Picker:** Every assistant turn shall display compact `28x28` action buttons (`LIKE`/`DISLIKE`, copy, regenerate, save draft, deepen) and `Poursuivre dans un Processus` opening an active-process picker modal.
- **E03-REQ-06 — Streaming & Plugin Continuity:** Assistant rendering shall preserve live SSE streaming, abort/stop, `Follow live`, `AssistantThinkingSubWindow`, `AgentExecutionTrace`, approval cards, and MathML/Mermaid/MCP App Webview plugins.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `useAssistantStreamingTurn`, `markdownPluginRegistry`, `AssistantApprovalRequiredCard`, or `PermissionBrokerCard`.
- Planned new file: `apps/web/src/features/inbox/AssistantProcessHandoffModal.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-04 | Expand citations pill inside assistant reply card and click citation | Displays structured source/glossary cards and opens `SourceLineInspectorDrawer` | Vitest |
| E03-REQ-05 | Render 3 turns and click `Poursuivre dans un Processus` | All 3 assistant turns show action toolbar; picker modal lists active processes | Vitest |
| E03-REQ-06 | Render streaming reply with MathML, Mermaid, and MCP App card | Live trace, stop button, and all markdown plugins render intact | Vitest |

Verify: Unit tests confirm in-bubble citations open `SourceLineInspectorDrawer`, all turns display feedback/copy/save/deepen actions, process picker lists active processes, and SSE/MathML/Mermaid/MCP App Webview plugins remain intact.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-03-mon-assistant-ui-alignment/epic-03-mon-assistant-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [AssistantView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/AssistantView.tsx)
