---
id: 2
type: story
title: "Align Platform Cockpit with 3-Tab Integrated Header Search-Window Toolbar and 5-Column Tables"
parent: epic-04-platform-screens-ui-alignment
covers: [E04-REQ-03, E04-REQ-04]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/routes/cockpit.tsx, apps/web/src/features/cockpit/index.tsx, apps/web/src/features/cockpit/CockpitRunsSection.tsx, packages/ui/src/primitives/StreamlinedCockpitView.tsx, packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: medium
---

# Align Platform Cockpit with 3-Tab Integrated Header Search-Window Toolbar and 5-Column Tables

## Description

Refactors `Cockpit` onto `OrciaIntegratedPageHeader` with role badge and `Vue d'ensemble`/`Décisions & Revues`/`Activité récente` tabs, unified search plus `24h`/`7j` toolbar, compact `h-1` onboarding bar with cross-role copy-request button, and clickable 5-column tables while keeping Tie-Break, Focus Workshop, Human-Led governance, and Upstream Challenge.

## Requirements

- **E04-REQ-03 — Cockpit 3-Tab Layout & Tables:** `Cockpit` shall adopt `OrciaIntegratedPageHeader` with role badge, `Vue d'ensemble`/`Décisions & Revues`/`Activité récente` tabs, unified search plus `24h`/`7j` toolbar, compact `h-1` onboarding bar, and 5-column clickable tables.
- **E04-REQ-04 — Cockpit Governance Continuity:** `Cockpit` shall preserve backend accostage milestones, inline Tie-Break, Focus Workshop Redis lock lease, `CockpitHumanLedGovernanceSection`, `CockpitUpstreamChallengePanel`, and `/activity` link.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `useCockpitDecisionHubData`, `useCockpitGovernancePoll`, scope filtering (`WORKSPACE`/`TEAM`/`GLOBAL`), or Day-0 empty state.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-03 | Switch 3 tabs, search, toggle `24h`/`7j`, click table row | Filters both reviews and runs; row click navigates to target space view | Vitest |
| E04-REQ-04 | Render active Tie-Break, Human-Led anchor, and Upstream Challenge | Preserves live governance widgets, Redis lock lease, and `/activity` CTA | Vitest |

Verify: Unit tests confirm 3-tab navigation, search and window filtering, cross-role copy-request onboarding action, intact Redis lock/Tie-Break/HumanLed governance, and `/activity` link.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/epic-04-platform-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [CockpitView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/CockpitView.tsx)
