---
type: epic
title: "Platform Screens UI Alignment"
parent: "initiative-orcia-ds-ui-alignment"
covers: [CAP-4]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-7]
sources:
  - apps/web/src/router.tsx
  - apps/web/src/routes/cockpit.tsx
  - apps/web/src/routes/organization.tsx
  - apps/web/src/routes/finops.tsx
  - apps/web/src/routes/activity.tsx
  - apps/web/src/routes/settings.tsx
  - apps/web/src/routes/help.tsx
companions: []
after: [epic-01-ui-foundation-and-shell-chrome]
refined: true
risk: high
status: done
---

# Platform Screens UI Alignment

## Description

This epic promotes `Mon Glossaire` to a dedicated `/glossary` Platform route (redirecting `/organization?tab=glossary`) and aligns `Cockpit`, `Organization`, `FinOps`, `/activity`, `Administration`, and `Help Center` to `ORCIA-DS@42855a5`'s integrated headers, attached search/filter toolbars, dense tables, and icon-only row actions while preserving all real backend RBAC, OIDC/IAM/SecOps, AI Models, MCP, Pack registry, and immutable audit ledger workflows.

## Outcome

Platform administrators, team leads, and contributors operate every Platform screen through a unified integrated header and tabular layout, with a standalone `/glossary` route and FinOps team/space burn bars, without losing any governance or compliance feature.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-4 | Platform Screens Alignment & `/glossary` Promotion | Glossary nested in `/organization?tab=glossary`, floating headers, missing FinOps burn bars, stacked Admin panels | Dedicated `/glossary` route (+ redirect), 3-tab `Cockpit`, tabless `Organization`, FinOps burn bars, aligned `/activity`, 5-tab `Administration`, `Help Center` | `pnpm site:sync && pnpm site:check` green, real RBAC/OIDC/IAM/SecOps/AI models/MCP/Packs intact | Every Platform screen uses integrated header, search toolbar, and icon-only row actions | Unit tests, `agent_check.py static`, `pnpm site:check`, Playwright `07, 11, 14, 15, 16, 21, 23, 29, 31` | `S4.1`–`S4.6` |

## Invariants

- **INV-1 — Source-of-Truth & No Copy-Paste Rule:** Engineers shall adapt existing `ORCIA` Platform routes, hooks, and primitives toward `ORCIA-DS@42855a5` and shall never copy-paste `ORCIA-DS` views to rewire logic.
- **INV-2 — Design System & Zero Unapproved Dependencies (`AD-22` / `R-CORE-06`):** Production UI shall contain zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, zero `lucide-react` imports, and zero unapproved dependencies.
- **INV-3 — Bilingual i18n & English Docs:** Production UI shall externalize all user-facing strings into `apps/web/src/i18n/locales/{fr,en}.ts`, and tracked Markdown docs shall pass `check_markdown_english.py`.
- **INV-4 — Route, TestID, Governance & RGAA 4.1 Continuity:** Preserve `/activity` as the immutable PG18 audit ledger, `/showcase`, `/wizards`, `/organization?tab=glossary` redirect compatibility, OIDC/2FA/write-only secrets, IAM role scopes & SecOps, AI model routing/rotation/reindex, MCP test bench/pinning, Pack registry/ZIP/Tier-2 SHA-256 governance, and `resolveContextualHelp`.
- **INV-5 — File Hygiene & Story Scope (`R-CORE-11`):** Every created or modified file shall stay `<= 400` lines and every story shall stay within `<= 15` touched files.
- **INV-7 — Incremental Merge & E2E Baseline/Post-Epic Gate:** Verify Playwright specs `07, 11, 14, 15, 16, 21, 23, 29, 31` green before `S4.1`, pass `agent_check.py gate --profile pre-merge` and those specs after `S4.6`, and merge to `main`.

## Requirements

- **E04-REQ-01 — Dedicated Platform Glossary Route:** `router.tsx` shall expose `/glossary` with `Référentiel des termes`, `Demandes de promotion`, and tripartite audit tabs, entity `<optgroup>` and L1–L4 pill filters, quick-add bar, dense tables, and edit dialog.
- **E04-REQ-02 — Organization Glossary Redirect & Site Sync:** IF a user visits `/organization?tab=glossary`, THEN the router shall redirect to `/glossary`, and `capabilities.yaml` plus `pnpm site:sync && pnpm site:check` shall stay synchronized.
- **E04-REQ-03 — Cockpit 3-Tab Layout & Tables:** `Cockpit` shall adopt `OrciaIntegratedPageHeader` with role badge, `Vue d'ensemble`/`Décisions & Revues`/`Activité récente` tabs, unified search plus `24h`/`7j` toolbar, compact `h-1` onboarding bar, and 5-column clickable tables.
- **E04-REQ-04 — Cockpit Governance Continuity:** `Cockpit` shall preserve backend accostage milestones, inline Tie-Break, Focus Workshop Redis lock lease, `CockpitHumanLedGovernanceSection`, `CockpitUpstreamChallengePanel`, and `/activity` link.
- **E04-REQ-05 — Organization Tabless Tree Alignment:** `Organization` shall render a tabless `OrciaIntegratedPageHeader`, ancestor-preserving search toolbar, and indented unit cards with `CornerDownRight` and icon-only actions while preserving `capabilitiesById`, `ontologyLeadUserIds`, and temporary-password invites.
- **E04-REQ-06 — FinOps Burn Bars & Activity Ledger Alignment:** `FinOps` shall add `Par équipe` (amber `>=80%` burn bars) and `Par espace` views with search toolbar while keeping 4 real KPIs and budget/quota modals; `/activity` shall adopt `OrciaIntegratedPageHeader`, attached filter strip, and dense audit table keeping PG18 provenance export.
- **E04-REQ-07 — Administration 5-Tab Alignment:** `Administration` (`/settings`) shall adopt `OrciaIntegratedPageHeader`, tab order `iam`/`authentication`/`models`/`connectors`/`packs`, per-tab search toolbars, dense tables, and collapsible Packs sub-sections while keeping all RBAC, OIDC, IAM/SecOps, AI models, MCP, and Pack governance flows.
- **E04-REQ-08 — Help Center Alignment:** `Help Center` (`/help`) shall adopt `OrciaIntegratedPageHeader` with Help drawer, `⌘K`, and `/showcase` CTAs plus 2-column Quick Reference and `<kbd>` shortcuts cards while preserving `resolveContextualHelp`.
- **E04-REQ-09 (OKR-4) — Pre/Post Epic E2E Verification:** WHEN Epic 4 finishes, `agent_check.py gate --profile pre-merge`, `pnpm site:check`, and Playwright specs `07, 11, 14, 15, 16, 21, 23, 29, 31` shall record passing results before merging to `main`.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S4.1** | Dedicated `/glossary` route, filters, edit dialog, redirect & site sync | `E04-REQ-01, E04-REQ-02` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-4` |
| **S4.2** | Align `Cockpit` with 3-tab header, search/`24h`-`7j` toolbar & 5-col tables | `E04-REQ-03, E04-REQ-04` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-4` |
| **S4.3** | Align `Organization` with tabless header, ancestor search & icon cards | `E04-REQ-05` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-4` |
| **S4.4** | Align `FinOps` burn bars and modernize `/activity` audit ledger UI | `E04-REQ-06` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-4` |
| **S4.5** | Align `Administration` 5-tab order, toolbars, dense tables & Packs layout | `E04-REQ-07` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-4` |
| **S4.6** | Align `Help Center` integrated header & Quick Reference shortcuts cards | `E04-REQ-08, E04-REQ-09` | `INV-1, INV-2, INV-3, INV-4, INV-5, INV-7` | `OKR-4` |

## Done when

- Baseline Playwright specs `07, 11, 14, 15, 16, 21, 23, 29, 31` were verified green before `S4.1`, and pass again after `S4.6` (`INV-7`, `OKR-4`).
- `/glossary` route resolves cleanly, `/organization?tab=glossary` redirects, and `pnpm site:check` passes (`E04-REQ-01`, `E04-REQ-02`).
- `Cockpit`, `Organization`, `FinOps`, `/activity`, `Administration`, and `Help Center` render with `OrciaIntegratedPageHeader`, zero raw hex/`rgba()`/`lucide-react`, and zero functional regression (`INV-2`, `INV-4`).
- `agent_check.py gate --profile pre-merge` passes and Epic 4 merges to `main` (`INV-7`).

## Boundaries

- Non-goal: Do not delete `/activity`, `/showcase`, or `/wizards` routes.
- Non-goal: Do not modify Space-level screens (Epic 2), `Mon Assistant` (Epic 3), or Process Studio (Epic 5).
- Touch point: `docs/product/capabilities.yaml` — register/align `/glossary` route metadata and run `pnpm site:sync && pnpm site:check`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/initiative-orcia-ds-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [CockpitView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/CockpitView.tsx), [PlatformGlossaryView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/PlatformGlossaryView.tsx), [PlatformViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/PlatformViews.tsx)
