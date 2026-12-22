---
type: epic
title: "Space Screens UI Alignment"
parent: "initiative-orcia-ds-ui-alignment"
covers: [CAP-2]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-7]
sources:
  - apps/web/src/routes/SpacePacksRouteView.tsx
  - apps/web/src/routes/SpaceSecondaryRouteViews.tsx
  - apps/web/src/routes/SpaceReviewsRouteView.tsx
  - apps/web/src/features/catalog/index.tsx
  - apps/web/src/features/gates/index.tsx
companions: []
after: [epic-01-ui-foundation-and-shell-chrome]
refined: true
risk: high
status: done
---

# Space Screens UI Alignment

## Description

This epic aligns all 7 Space screens (`Packs`, `Agents`, `Sources`, `Deliverables`, `Settings`, `Glossary`, and `Reviews`) to `ORCIA-DS@42855a5`'s flush `OrciaIntegratedPageHeader`, sticky search/filter toolbars, dense tables and card grids, and compact icon-only row actions, while keeping every production API, RBAC guard, and anti-rubber-stamping workflow intact.

## Outcome

Contributors and managers scan and act across all 7 Space screens using consistent integrated headers, search toolbars, and `Cartes`/`Liste` views with zero functional regression on Pack slots, Agent 6-block governance, GitNexus/SSH source onboarding, DNA Starlark rules, or adaptive human reviews.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-2 | Space Screens UI Alignment | Floating cards, redundant header badges, stacked Agent cards, no `Cartes`/`Liste` toggles, `<select>` queue on `Mes Revues` | All 7 Space screens adopt integrated headers, toolbars, and dense tables/grids | All `data-testid`s preserved, `<15s` anti-rubber-stamping and full `WorkspaceSourceAttachModal` intact | Zero `rgba()` or unapproved classes, all Space E2E baseline and post-epic runs green | Unit tests, `agent_check.py static`, Playwright `07, 11, 19, 29, 30, 31, 32, 33` | `S2.1`–`S2.7` |

## Invariants

- **INV-1 — Source-of-Truth & No Copy-Paste Rule:** Engineers shall adapt existing `ORCIA` components and hooks JSX/layout toward `ORCIA-DS@42855a5` and shall never copy-paste `ORCIA-DS` views to rewire logic.
- **INV-2 — Design System & Zero Unapproved Dependencies (`AD-22` / `R-CORE-06`):** Production UI shall contain zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, zero `lucide-react` imports, exclusive `--color-human-led-violet` on `HumanLedAnchorCard`, and zero unapproved dependencies.
- **INV-3 — Bilingual i18n & English Docs:** Production UI shall externalize all user-facing strings into `apps/web/src/i18n/locales/{fr,en}.ts`, and tracked Markdown docs shall pass `check_markdown_english.py`.
- **INV-4 — Route, TestID, Governance & RGAA 4.1 Continuity:** Every story shall preserve existing E2E `data-testid` contracts, embedded 5-tab compatibility (`WorkspaceDnaAndWaiversSection`), `<15s` anti-rubber-stamping on `Mes Revues`, and full `WorkspaceSourceAttachModal`.
- **INV-5 — File Hygiene & Story Scope (`R-CORE-11`):** Every created or modified file shall stay `<= 400` lines and every story shall stay within `<= 15` touched files.
- **INV-7 — Incremental Merge & E2E Baseline/Post-Epic Gate:** Verify Playwright specs `07, 11, 19, 29, 30, 31, 32, 33` green as a baseline before `S2.1`, pass `agent_check.py gate --profile pre-merge` and those specs after `S2.7`, and merge to `main`.

## Requirements

- **E02-REQ-01 — Space Packs Alignment:** `SpacePacksRouteView` and `WorkspacePacksPanel` shall render `OrciaIntegratedPageHeader` with `Tous`/`Actifs`/`Disponibles` tabs, search toolbar, `Cartes`/`Liste` toggle, and styled collapsible federated catalog header.
- **E02-REQ-02 — Space Packs Functional Continuity:** `WorkspacePacksTabSection` shall preserve priority reordering, `PackSlotBindingDrawer`, `PluginRuntimeTierBadges`, observer/contributor read-only modes, and 4-layer catalog overrides.
- **E02-REQ-03 — Space Agents Alignment:** `AgentsAndSkillsManagerView` shall render `OrciaIntegratedPageHeader` retaining `Agents`/`Compétences`/`Connexions` tabs plus `Gérer les packs`, pack filter pills, search, and 3-column `Cartes`/`Liste` toggle.
- **E02-REQ-04 — Space Agents Functional Continuity:** `CatalogFeaturePanel` shall preserve `@assistant` pinned card, 6-block `AgentDetailAndSandboxModal`, `DRAFT`/`ACTIVE` lifecycle, `PACK` read-only protection, and `AgentTestBenchSection`.
- **E02-REQ-05 — Space Sources Alignment:** `SpaceSourcesRouteView` and `WorkspaceSourcesMasterTable` shall lift refresh/attach CTAs and nature tabs into `OrciaIntegratedPageHeader`, add search, replace `rgba()` banner styles, and use icon row actions.
- **E02-REQ-06 — Space Sources Attach Guard:** `WorkspaceSourceAttachModal` shall retain embedding guard, Git URI checks, SSH deploy key generation, `Probe Git`, webhook HMAC guidance, GitNexus switch, `INV-4` health, and referent renewal.
- **E02-REQ-07 — Space Deliverables Alignment:** `SpaceDeliverablesRouteView` and `DeliverablesTabPanel` shall render `OrciaIntegratedPageHeader` with 4 status tabs, search toolbar, 6-column table, and `OrciaDialog` preview while keeping sanitized CAS URIs, `@v1`, and `HUMAN_AMENDED_EXTERNAL`.
- **E02-REQ-08 — Space Settings Alignment:** `SpaceSettingsRouteView` and `WorkspaceMembersAndSettingsTab` shall render `OrciaIntegratedPageHeader` with space-type badge, `Général`/`Membres` tabs, member search, and 3-column roster table while preserving visibility mode and custom instructions.
- **E02-REQ-09 — Space Glossary Alignment:** `SpaceGlossaryRouteView` and `WorkspaceGlossaryAndOntologyTab` shall render `OrciaIntegratedPageHeader` with Platform Glossary link, `Termes L4`/`Cascade L1-L4`/`Validation & Règles DNA` tabs, quick-add bar, search, edit dialog, and Starlark/Top-3/FIFO governance.
- **E02-REQ-10 — Space Reviews Master Table:** `SpaceReviewsRouteView` and `GatesFeaturePanel` shall render `OrciaIntegratedPageHeader` with `En attente`/`Traitées`/`Toutes` tabs, search toolbar, and 5-column master table replacing the `<select>` queue.
- **E02-REQ-11 — Anti-Rubber-Stamping Review Guard:** IF a human gate has pending chunks or uninspected hypotheses, THEN `Mes Revues` shall block 1-click row approval and require `CognitiveReviewBriefingGrid`, chunk sign-off, and `<15s` `ChunkValidationGuardModal`.
- **E02-REQ-12 (OKR-2) — Pre/Post Epic E2E Verification:** WHEN Epic 2 finishes, `agent_check.py gate --profile pre-merge` and Playwright specs `07, 11, 19, 29, 30, 31, 32, 33` shall record passing results before merging to `main`.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S2.1** | Align Space `Packs` with status tabs, search, `Cartes`/`Liste`, and catalog header | `E02-REQ-01, E02-REQ-02` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-2` |
| **S2.2** | Align Space `Agents` with 3-column `Cartes`/`Liste`, pack filter, and calm cards | `E02-REQ-03, E02-REQ-04` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-2` |
| **S2.3** | Align Space `Sources` with nature tabs, header CTAs, search, and icon actions | `E02-REQ-05, E02-REQ-06` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-2` |
| **S2.4** | Align Space `Deliverables` with status tabs, search, 6-col table, and preview modal | `E02-REQ-07` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-2` |
| **S2.5** | Align Space `Settings` with `Général`/`Membres` tabs, search, and roster table | `E02-REQ-08` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-2` |
| **S2.6** | Align Space `Glossary` with tabbed L4 table, Cascade, DNA Starlark, and edit modal | `E02-REQ-09` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-2` |
| **S2.7** | Align Space `Reviews` with status tabs, search, and master table fronting HITL | `E02-REQ-10, E02-REQ-11, E02-REQ-12` | `INV-1, INV-2, INV-3, INV-4, INV-5, INV-7` | `OKR-2` |

## Done when

- Baseline Playwright specs `07, 11, 19, 29, 30, 31, 32, 33` were verified green before `S2.1`, and pass again after `S2.7` (`INV-7`, `OKR-2`).
- All 7 Space screens use `OrciaIntegratedPageHeader`, flush toolbars, and icon-only row actions with zero raw hex/`rgba()`/`lucide-react` (`INV-2`).
- Embedded 5-tab workspace views (`WorkspaceDnaAndWaiversSection`) remain compatible without regression (`INV-4`).
- `WorkspaceSourceAttachModal` and `Mes Revues` `<15s` anti-rubber-stamping remain 100% functional (`INV-4`, `E02-REQ-06`, `E02-REQ-11`).
- `agent_check.py gate --profile pre-merge` passes and Epic 2 merges to `main` (`INV-7`).

## Boundaries

- Non-goal: Do not refactor `Mon Assistant` (Epic 3), Platform screens (Epic 4), or `Mes Processus` / Studio (Epic 5).
- Non-goal: Do not simplify `WorkspaceSourceAttachModal` or replace adaptive human-gate chunk validation with 1-click DS approval.
- Touch point: `apps/web/src/features/workspaces/WorkspaceDnaAndWaiversSection.tsx` — shared embedded 5-tab wrapper consumed alongside standalone routes.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/initiative-orcia-ds-ui-alignment.md`
- routes — `apps/web/src/routes/SpaceRoutesTree.tsx`
- external-ui-ref — `../ORCIA-DS@42855a5`: [PacksView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/PacksView.tsx), [AgentsView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/AgentsView.tsx), [SpaceSecondaryViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/SpaceSecondaryViews.tsx)
