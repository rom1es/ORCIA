---
id: 1
type: story
title: "Add Dedicated Platform Glossary Route with Entity-Level Filters Edit Modal and Org Redirect"
parent: epic-04-platform-screens-ui-alignment
covers: [E04-REQ-01, E04-REQ-02]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/router.tsx, apps/web/src/routes/organization.tsx, apps/web/src/features/ontology/index.tsx, apps/web/src/features/ontology/OntologyPromotionProposalsTab.tsx, packages/ui/src/shell/OntologyTripartiteAndStaleSection.tsx, docs/product/capabilities.yaml, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: high
---

# Add Dedicated Platform Glossary Route with Entity-Level Filters Edit Modal and Org Redirect

## Description

Creates the standalone `/glossary` Platform route with `Référentiel des termes`, `Demandes de promotion`, and tripartite audit tabs, search plus grouped `<optgroup>` entity selector and L1–L4 pill filters, quick-add bar, dense tables, and edit dialog, redirecting `/organization?tab=glossary` to `/glossary` and synchronizing `capabilities.yaml` and the showcase site.

## Requirements

- **E04-REQ-01 — Dedicated Platform Glossary Route:** `router.tsx` shall expose `/glossary` with `Référentiel des termes`, `Demandes de promotion`, and tripartite audit tabs, entity `<optgroup>` and L1–L4 pill filters, quick-add bar, dense tables, and edit dialog.
- **E04-REQ-02 — Organization Glossary Redirect & Site Sync:** IF a user visits `/organization?tab=glossary`, THEN the router shall redirect to `/glossary`, and `capabilities.yaml` plus `pnpm site:sync && pnpm site:check` shall stay synchronized.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `writableScopes` RBAC checks, `ONTOLOGY_LEAD` rules, promotion collision warnings, decision comments, or `OntologyTripartiteAndStaleSection` Doc-vs-Code audit.
- Planned new file: `apps/web/src/routes/glossary.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-01 | Filter by entity `<optgroup>`, L1–L4 pills, and edit term on `/glossary` | Filters table rows, displays sibling-level badges, opens edit dialog | Vitest |
| E04-REQ-02 | Navigate to `/organization?tab=glossary` and run `pnpm site:check` | Redirects cleanly to `/glossary`; `pnpm site:sync && pnpm site:check` exit `0` | Vitest + CLI |

Verify: Unit tests confirm `/glossary` filtering, collision warnings, decision comments, tripartite audit tab, `/organization?tab=glossary` redirect, and `pnpm site:sync && pnpm site:check`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/epic-04-platform-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [PlatformGlossaryView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/PlatformGlossaryView.tsx)
