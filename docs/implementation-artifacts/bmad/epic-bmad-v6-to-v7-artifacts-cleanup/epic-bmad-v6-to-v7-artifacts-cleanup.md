---
type: epic
title: "BMAD v6 to v7.2 Artifacts Cleanup & Architecture Relocation"
okrs: [OKR-1, OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4]
sources:
  - _bmad/custom/config.toml
  - _bmad/custom/eng-guardrails.toml
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - AGENTS.md
companions:
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - _bmad/custom/eng-guardrails.toml
after: []
refined: true
risk: medium
---

# BMAD v6 to v7.2 Artifacts Cleanup & Architecture Relocation

## Description

ORCIA has completed its BMAD v7.2 migration (`epic-test-estate-optimization` `8/8 done`, `epic-agent-orchestration-optimization` `3/3 done`), yet hundreds of closed BMAD v6 artifacts, flat legacy `sprint-status.yaml` / `epics.md` trackers, dated `architecture-ORCIA-2026-10-24/` wrapper paths, and `303` pre-v7 Tech Lead Reports still sit alongside active v7.2 files. This standalone epic isolates cold v6 history behind deterministic diff/search/read exclusions, relocates the living architecture workspace to `docs/architecture/` with zero broken references, retires `sprint-status.yaml` and closed v7 epics into cold archives, normalizes living companions, and splits `tech-lead-reports/` into active (`>= 2026-12-05`) and archived (`< 2026-12-05`) indices while preserving all `316` showcase entries.

## Outcome

Contributors and BMAD agents operate against a single clean v7.2 ticket tree and `docs/architecture/` SSOT where cold v6 artifacts never pollute diffs, searches, or scope checks and all CI/showcase gates stay green.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Cold v6 & closed v7 archive isolation | Closed v6 specs/retros/epics/TLRs exposed in active tree; unexcluded | `100%` of scoped v6 artifacts in `archive-v6/`, `bmad/archive/`, `tech-lead-reports/archive-v6/` | Excluded from `stage-diff`, `agent_search.py`, and `R-READ-02` | Zero unexcluded archive hits in scout/preflight/diff | `eng-guardrails.toml`, `.rgignore`, `agent_search.py`, `git status` | `1, 3, 4` |
| OKR-2 | Active path & metadata consistency | Hardcoded `architecture-ORCIA-2026-10-24/` & `sprint-status.yaml` refs; `ORC-01/02` `built`; `ORC-01..02` title | `0` active `architecture-ORCIA-2026-10-24` hits; `0` live `sprint-status.yaml` refs | `ORC-01/02` `done`; `ORC-01..03` epic title; duplicate `deferred-work.md` removed | `0` stale links across CI, pre-commit, runtime, tests, and backlog | `agent_search.py`, frontmatter & `tickets.py status` checks | `2, 3, 4` |
| OKR-3 | Zero CI, governance, or showcase regressions | `316` showcase TLRs; `lint_spine.py` & `site:check` green on old paths | `agent_check.py static`, `lint_spine.py --workspace docs/architecture`, `tickets.py trace` exit `0` | `check_implementation_docs.py` & `pnpm site:check` green (`316` showcase TLRs) | Full `pytest` unit/tooling parity + zero unrelated diff noise | `agent_check.py static`, `lint_spine.py`, `pnpm site:check`, `tickets.py trace` | `1, 2, 3, 4` |

## Invariants

- **INV-1 — Zero CI and Governance Regression:** All verification gates shall pass with zero broken references or governance regressions.
- **INV-2 — Zero Loss of History:** Archive operations shall move historical files with `git mv` and remove only tracked debris.
- **INV-3 — Single Source of Truth Preserved:** Active SSOT documents shall remain intact and linked without breaking consumers.
- **INV-4 — Bounded Story Sizing and Staged Hygiene:** Each story lot shall respect ORCIA scope ceilings and leave unrelated staged UX deletions untouched.

## Requirements

- **REQ-01 (OKR-1) — Diff and Search Archive Exclusions:** WHEN diff or search tooling scans the repository, `_bmad/custom/eng-guardrails.toml` and `.rgignore` shall exclude cold archive directories.
- **REQ-02 (OKR-1) — Archive Full-Read Telemetry Guard:** WHEN `token_parser.py` analyzes transcripts, `R_READ_02_PATH_RE` shall flag full-reads targeting `archive-v6/` paths.
- **REQ-03 (OKR-3) — Defensive Scope and Scout Archive Filtering:** IF a story or CLI passes `diff_excludes` archive paths, THEN `preflight_story_scope.py` and `scout_pack.py` shall exclude them from counts and targets.
- **REQ-04 — Architecture Workspace Relocation:** WHEN relocating living architecture assets, `git mv` shall place spine, architecture, FAQ, and ADRs in `docs/architecture/` and archive `validation-report-2026-10-27.md`.
- **REQ-05 (OKR-2) — Active Hardcoded Path Rewrite:** WHEN active CI, pre-commit, tooling, core workflow, tests, BMAD config, and backlog files cite the spine workspace, each shall point to `docs/architecture/`.
- **REQ-06 (OKR-3) — Internal Link Re-Leveling and Spine Parity:** WHEN `lint_spine.py`, `agent_search.py`, and `site:check` run after relocation, re-leveled relative links shall resolve with zero active `architecture-ORCIA-2026-10-24` hits.
- **REQ-07 (OKR-1) — BMAD v6 Cold Archiving and Debris Removal:** WHEN isolating closed v6 artifacts, `git mv` shall move legacy specs, retros, campaigns, `migration-v7/`, epics, proposals, and sprint-status into `archive-v6/` and remove `playwright-results.json`.
- **REQ-08 (OKR-2) — Sprint-Status Dependency Retirement:** WHEN retiring `sprint-status.yaml` and legacy `action_items`, active tests, templates, `AGENTS.md`, `token_parser.py`, `capabilities.yaml`, and backlog files shall drop live `sprint-status.yaml` dependencies.
- **REQ-09 (OKR-1) — Closed v7 Epics Archiving and Consolidation:** WHEN archiving closed v7 epics, cleanup shall update `epic-agent-orchestration-optimization.md` to `ORC-01..03`, drop empty duplicate `deferred-work.md`, and move both epics into `bmad/archive/`.
- **REQ-10 — Living Companion Normalization and Strategy Promotion:** WHEN normalizing planning docs, `DESIGN.md` and `EXPERIENCE.md` shall set status active, promote `strategie-agentique-hybride.md` to `docs/strategy/`, and archive closed research plus `product-brief.md`.
- **REQ-11 (OKR-3) — Companion Source Link Repair:** IF `product-brief.md` moves to `archive-v6/`, THEN `ARCHITECTURE-SPINE.md` and `EXPERIENCE.md` shall update `sources:` entries without dangling references.
- **REQ-12 (OKR-2) — ORC-01 and ORC-02 Status Reconciliation:** WHEN reconciling v7 TLR metadata, `ORC-01` and `ORC-02` report frontmatter shall record status done.
- **REQ-13 (OKR-1) — Pre-v7 TLR Archive Split and Dual Index:** WHEN archiving pre-v7 TLRs before `2026-12-05` into `archive-v6/`, `generate_tlr_index.py` and `check_implementation_docs.py` shall maintain active `README.md` and `archive-v6/README.md`.
- **REQ-14 (OKR-3) — Showcase Catalog Parity:** WHEN `site:sync` and `site:check` run, `sync_site_catalog.py` shall merge active and archive TLR indices to preserve all `316` showcase entries.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Guardrails, Search, and Scope Archive Exclusions | `REQ-01, REQ-02, REQ-03` | `INV-1, INV-4` | `OKR-1, OKR-3` |
| **S2** | Architecture Relocation to `docs/architecture` and Active Path Rewrite | `REQ-04, REQ-05, REQ-06` | `INV-1, INV-2, INV-3, INV-4` | `OKR-2, OKR-3` |
| **S3** | BMAD v6 Cold Archiving, Closed v7 Epics, and Companion Normalization | `REQ-07, REQ-08, REQ-09, REQ-10, REQ-11` | `INV-1, INV-2, INV-3, INV-4` | `OKR-1, OKR-2, OKR-3` |
| **S4** | TLR Archive Split, `ORC-01` and `ORC-02` Reconciliation, and Showcase Sync | `REQ-12, REQ-13, REQ-14` | `INV-1, INV-2, INV-3, INV-4` | `OKR-1, OKR-2, OKR-3` |

## Done when

- `eng-guardrails.toml`, `.rgignore`, `token_parser.py`, `scout_pack.py`, and `preflight_story_scope.py` deterministically isolate `archive-v6/` and `bmad/archive/` (`OKR-1`, `INV-1`).
- `docs/architecture/` holds the live spine, architecture doc, FAQ, and ADRs with zero active `architecture-ORCIA-2026-10-24` hits via `agent_search.py` and passing `lint_spine.py --workspace docs/architecture` (`OKR-2`, `OKR-3`, `INV-3`).
- All closed v6 artifacts (`sprint-status*.yaml`, `epics*`, `spec-*`, `epic-*`, `e2e-campaign-*`, `test-optimization-*`, `migration-v7/`, `product-brief.md`, closed `research/*`) reside in `docs/implementation-artifacts/archive-v6/`, both closed v7 epics reside in `docs/implementation-artifacts/bmad/archive/`, and `strategie-agentique-hybride.md` resides in `docs/strategy/` (`OKR-1`, `INV-2`).
- `ORC-01` and `ORC-02` TLRs show `status: done`, `303` pre-v7 TLRs (`< 2026-12-05`) reside in `tech-lead-reports/archive-v6/`, and `scripts/agent_check.py static`, `scripts/check_implementation_docs.py`, `pnpm site:check` (`316` showcase TLRs), and `tickets.py trace` all pass with exit `0` (`OKR-2`, `OKR-3`, `INV-1`, `INV-4`).

## Boundaries

- Non-goal: Keep `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/` and `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/` in place.
- Non-goal: Do not modify, unstage, or commit the 4 pre-existing staged deletions under `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/{imports,screenshots}/`.
- Non-goal: Do not migrate the 30 retired `action_items` or `epic-13` from `sprint-status.yaml` into `bmad/backlog/tickets.toml`.
- Non-goal: Do not rewrite content inside immutable archived files or historical TLRs, and do not track local gitignored `_bmad/custom/config.user.toml` or ephemeral `__pycache__` in commits.

## References

- governance — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, §1–§5
- guardrails — `_bmad/custom/eng-guardrails.toml`, diff_excludes and max_story_files
- config — `_bmad/custom/config.toml`, output_folder
- rules — `AGENTS.md`, Core Invariants and Read Discipline

## Notes

- Decision (2026-12-10, D1): Archive `sprint-status.yaml` and `archive/sprint-status-epics-01-32-archive.yaml` as-is into `archive-v6/` (remove empty `archive/`) without migrating the 30 legacy `action_items` or `epic-13`; update `test_generate_capabilities_index.py`, `AGENTS.md`, `token_parser.py`, `capabilities.yaml`, `TECH-LEAD-REPORT-TEMPLATE.md`, and `bmad/backlog/`.
- Decision (2026-12-10, D2): Split `tech-lead-reports/` at cutoff `date < 2026-12-05` (`303` pre-v7 TLRs into `tech-lead-reports/archive-v6/README.md`, `13` v7.2+ TLRs in `tech-lead-reports/README.md`), merge both in `sync_site_catalog.py` (`316` showcase entries), and fix `ORC-01`/`ORC-02` frontmatter `status: built` to `done`.
- Decision (2026-12-10, D3): Promote `Document-de-référence-consolidé_Stratégie-agentique-hybride.md` to `docs/strategy/strategie-agentique-hybride.md` outside `docs/agent-playbooks/` to avoid governance linter false positives.
- Decision (2026-12-10, D4): Relocate `architecture-ORCIA-2026-10-24/` living assets to `docs/architecture/` and `reviews/validation-report-2026-10-27.md` to `archive-v6/reviews/`; rewrite all active refs (including `_help_orcia_docs_workflow.py:66` and `.pre-commit-config.yaml:38`; `lint_spine.py` requires no edits) and re-level internal relative links (`architecture.md:464`, `faq-architecture-modele-metier.md:30`); keep `prd-ORCIA-2026-10-24/` and `ux-ORCIA-2026-10-24/` as-is; omit `migration-v7/` from `sources:` and ephemeral `__pycache__` from committed ACs.
