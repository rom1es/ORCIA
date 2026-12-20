---
type: initiative
title: "ORCIA-DS to ORCIA Full UI Alignment"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5]
sources:
  - .agents/skills/orcia-ds-bridge/SKILL.md
  - docs/architecture/ARCHITECTURE-SPINE.md
  - apps/web/src/routes/SpaceRoutesTree.tsx
  - apps/web/src/router.tsx
  - packages/ui/src/index.ts
companions: []
risk: high
---

# ORCIA-DS to ORCIA Full UI Alignment

## Description

This initiative aligns ORCIA's production web interface and `@orcia/ui` package with the pinned `ORCIA-DS@42855a5` visual reference while preserving 100% of ORCIA's production API wiring, RBAC, governance workflows, RGAA 4.1 accessibility, and bilingual FR/EN i18n. It uses Option B flat topology (`initiative-orcia-ds-ui-alignment` with 5 sequenced epics totaling 26 stories and 1 architecture spike).

## Outcome

Users navigate and operate every Platform and Space screen with `ORCIA-DS@42855a5`'s integrated full-width header, dense table/card layouts, and consistent dark/light tokens, without losing any ORCIA production capability, security guard, or E2E contract.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Children |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | `@orcia/ui` Foundation & Shell/Chrome Alignment | Floating `OrciaPageHeader`, `p-6` `<main>`, missing `OrciaIntegratedPageHeader`/`OrciaToastContainer`, literal `O` brand mark, no quick theme toggle | Promoted primitives, opt-in full-width `<main>`, aligned Sidebar/TopBar, `RgaaModalDialog` on `CreateWorkspaceModal`, Speed 1 `⌘K` | Zero `lucide-react`, zero raw hex, `--ds-only --dry-run` verified, `check_ds_drift.mjs` + `.sync-manifest.json` + `AI_STUDIO_RULES.md` guardrails (`S1.6`), all Shell E2E green | Promoted primitives synced to `ORCIA-DS` post-merge and dark/light parity verified | Unit tests, `agent_check.py static`, Playwright `00, 11, 23, 29, 30` | `epic-01-ui-foundation-and-shell-chrome` |
| OKR-2 | Space Screens UI Alignment | Floating cards, redundant header badges, stacked Agent cards, no `Cartes`/`Liste` toggles, `<select>` queue on `Mes Revues` | All 7 Space screens (`Packs`, `Agents`, `Sources`, `Deliverables`, `Settings`, `Glossary`, `Reviews`) use integrated headers, toolbars, and tables/grids | All `data-testid`s preserved, `<15s` anti-rubber-stamping and full `WorkspaceSourceAttachModal` intact | Zero `rgba()` or unapproved classes, all Space E2E baseline and post-epic runs green | Unit tests, `agent_check.py static`, Playwright `07, 11, 19, 29, 30, 31, 32, 33` | `epic-02-space-screens-ui-alignment` |
| OKR-3 | `Mon Assistant` UI Alignment | Nested borders, uncentered stream, single-line `<input>`, citations only on last turn, blind process navigation | Full-height split, compact header, `max-w-3xl` stream, 2x2 `@agent` empty state, in-bubble citations, popover pill, auto-growing `<textarea>`, process picker | Full SSE/stop/reattach, MathML/Mermaid/MCP App Webview plugins, Mode A governance intact | All Assistant turns carry compact toolbar and citations open `SourceLineInspectorDrawer` | Unit tests, `agent_check.py static`, Playwright `02, 12, 21, 22, 29, 30` | `epic-03-mon-assistant-ui-alignment` |
| OKR-4 | Platform Screens Alignment & `/glossary` Promotion | Glossary nested under `/organization?tab=glossary`, floating headers, missing FinOps team/space burn bars, stacked Admin panels | Dedicated `/glossary` route (+ redirect), 3-tab `Cockpit`, tabless `Organization`, FinOps burn bars, aligned `/activity`, 5-tab `Administration`, `Help Center` | `pnpm site:sync && pnpm site:check` green, real RBAC/OIDC/IAM/SecOps/AI models/MCP/Packs intact | Every Platform screen uses integrated header, search toolbar, and icon-only row actions | Unit tests, `agent_check.py static`, `pnpm site:check`, Playwright `07, 11, 14, 15, 16, 21, 23, 29, 31` | `epic-04-platform-screens-ui-alignment` |
| OKR-5 | `Mes Processus`, Execution Detail & 2D Workflow Studio | No `/spaces/$workspaceId/process-studio` route, 5-block form only, deliverable-only run detail, no Launch/Cancel modals | ADR spike signed off, `WorkflowPortAnchor` promoted, studio catalog route added, modular 2D canvas bridged to 5 blocks, hybrid run detail, Launch & Cancel modals | Every studio/canvas file `<= 400` lines, Autonomy Contract/Triggers/DBOS HITL/Reasoning Rail preserved | Post-merge `--ds-only` sync executed and all workflow E2E specs green | ADR review, unit tests, `agent_check.py static`, `pnpm site:check`, Playwright `11, 12, 19, 29, 30` | `epic-05-processes-execution-and-2d-workflow-studio` |

## Capabilities

| ID | Capability / Workstream | Owning Children | OKRs Moved |
| --- | --- | --- | --- |
| CAP-1 | `@orcia/ui` Foundation & Shell/Chrome | `epic-01-ui-foundation-and-shell-chrome` | OKR-1 |
| CAP-2 | Space Screens UI Alignment (`Packs`, `Agents`, `Sources`, `Deliverables`, `Settings`, `Glossary`, `Reviews`) | `epic-02-space-screens-ui-alignment` | OKR-2 |
| CAP-3 | `Mon Assistant` UI Alignment | `epic-03-mon-assistant-ui-alignment` | OKR-3 |
| CAP-4 | Platform Screens UI Alignment & `/glossary` Route | `epic-04-platform-screens-ui-alignment` | OKR-4 |
| CAP-5 | `Mes Processus`, Execution Detail & 2D Workflow Studio | `epic-05-processes-execution-and-2d-workflow-studio` | OKR-5 |

## Invariants

- **INV-1 — Source-of-Truth & No Copy-Paste Rule:** Engineers shall adapt existing `ORCIA` components and hooks JSX/layout toward `ORCIA-DS@42855a5` and shall never copy-paste `ORCIA-DS` views to rewire logic.
- **INV-2 — Design System & Zero Unapproved Dependencies (`AD-22` / `R-CORE-06`):** Production UI shall contain zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, zero `lucide-react` imports (100% `<OrciaIcon />`), exclusive `--color-human-led-violet` on `HumanLedAnchorCard`, and zero unapproved dependencies.
- **INV-3 — Bilingual i18n & English Docs:** Production UI shall externalize all user-facing strings into `apps/web/src/i18n/locales/{fr,en}.ts`, and tracked Markdown docs shall pass `check_markdown_english.py`.
- **INV-4 — Route, TestID, Governance & RGAA 4.1 Continuity:** Every epic shall preserve all 9 ORCIA-exclusive routes (`/login`, `/bootstrap`, `/profile`, `/activity`, `/showcase`, `/wizards`, `/processes/vsm/$vsmId`, `/processes/studio/$workflowId`, `/processes/runs/$runId`), existing E2E `data-testid` contracts, RGAA 4.1 controls, and real RBAC/governance flows (`AccountPopover`, `<15s` anti-rubber-stamping, full `WorkspaceSourceAttachModal`, SSE/plugins/Mode A governance, DBOS HITL/Reasoning Rail, Autonomy Contract & Triggers).
- **INV-5 — File Hygiene & Story Scope (`R-CORE-11`):** Every created or modified file shall stay `<= 400` lines and every story shall stay within `<= 15` touched files.
- **INV-6 — Long-Term SSOT Convergence & `ORCIA-DS` Immutability:** `ORCIA` (`packages/ui`) is the long-term SSOT; during `S1.1` and `S5.2` run `orcia-ds-bridge` `--dry-run` only, and execute `--ds-only` on `../ORCIA-DS` (with promoted `proposals/` purge) only after Epic validation and merge into `main`.
- **INV-7 — Incremental Merge & E2E Baseline/Post-Epic Gate:** Teams shall verify targeted Playwright E2E specs green as a baseline before each Epic, pass `agent_check.py gate --profile pre-merge` and targeted Playwright E2E after each Epic, and merge into `main` before starting the next Epic.

## Done when

- All 5 epics (`epic-01` through `epic-05`) finish with `gate --profile pre-merge` and targeted Playwright E2E green, merged incrementally to `main` (`OKR-1`..`OKR-5`, `INV-7`).
- Every promoted primitive (`OrciaIntegratedPageHeader`, `OrciaToastContainer`, `WorkflowPortAnchor`) and updated icon/token is registered in `export_aistudio_starter.mjs`, guarded by `scripts/check_ds_drift.mjs`, `.sync-manifest.json`, and `AI_STUDIO_RULES.md` (`S1.6`), and synced to `../ORCIA-DS` via `--ds-only` post-merge (`INV-6`).
- Zero `lucide-react` imports, zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, and zero unapproved dependencies exist (`INV-2`).
- All 9 ORCIA-exclusive routes, existing E2E `data-testid`s, and production RBAC/governance invariants remain green (`INV-4`).
- `pnpm site:check`, `check_markdown_english.py`, and `tickets.py trace` report zero errors (`INV-3`).

## Boundaries

- Non-goal: Do not replace ORCIA APIs, stores, RBAC, or governance workflows with `ORCIA-DS` mock data or demo role switchers.
- Non-goal: Do not modify `../ORCIA-DS` during story implementation; only run post-merge `--ds-only` sync after each owning epic merges to `main`.
- Non-goal: Do not add dependencies outside `docs/architecture/ARCHITECTURE-SPINE.md`.
- Touch point: `docs/product/capabilities.yaml` and `apps/web/src/routes/` — new `/glossary` (`S4.1`) and `/spaces/$workspaceId/process-studio` (`S5.2`) routes require `pnpm site:sync && pnpm site:check`.

## References

- bridge — `.agents/skills/orcia-ds-bridge/SKILL.md`, Direction 1 and Direction 2 guardrails
- spine — `docs/architecture/ARCHITECTURE-SPINE.md`, approved stack and dependency rules
- routes — `apps/web/src/routes/SpaceRoutesTree.tsx` and `apps/web/src/router.tsx`
- ui — `packages/ui/src/index.ts`, `@orcia/ui` barrel exports
- external-ui-ref — `../ORCIA-DS` pinned at commit `42855a5c5e00c9351560c8d3a87e102b4f19fcdf` (`origin/main`)

## Notes

- Decision: 2026-12-20 — `ORCIA-DS` UI reference pinned to commit `42855a5c5e00c9351560c8d3a87e102b4f19fcdf` (`origin/main`).
- Decision: 2026-12-20 — Option B flat initiative topology selected (`initiative-orcia-ds-ui-alignment` -> 5 epics, no redundant `program` wrapper).
- Decision: 2026-12-20 — Epic 1 blocks Epics 2–5; Epics 2–4 run sequentially or in parallel after Epic 1 merges to `main`; Epic 5 runs last gated by `S5.1` ADR spike.
- Decision: 2026-12-20 — User split old `S2.5` into `S2.5` (`Space Settings`) and `S2.6` (`Space Glossary`), shifting `Reviews` to `S2.7`; split old `S4.5` into `S4.5` (`Platform Administration`) and `S4.6` (`Help Center`).
- Decision: 2026-12-20 — Long-term SSOT convergence: `ORCIA` (`packages/ui`) is the SSOT; `S1.1` and `S5.2` run `--ds-only --dry-run` only, executing real `--ds-only` sync (and purging promoted `proposals/`) only after epic merge into `main`.
- Decision: 2026-12-20 — Added Story `S1.6` (`Establish Perennial ORCIA to ORCIA-DS Sync and Drift Guardrails`, `after = [1]`) to Epic 1 covering SHA-256 `.sync-manifest.json`, `scripts/check_ds_drift.mjs`, `AI_STUDIO_RULES.md` export, temp-dir unit tests, and workflow docs.
