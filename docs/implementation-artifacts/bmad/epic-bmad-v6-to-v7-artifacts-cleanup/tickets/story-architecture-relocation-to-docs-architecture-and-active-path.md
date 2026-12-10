---
id: 2
type: story
title: "Architecture Relocation to docs/architecture and Active Path Rewrite"
parent: epic-bmad-v6-to-v7-artifacts-cleanup
covers: [REQ-04, REQ-05, REQ-06]
okrs: [OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md, .github/workflows/ci.yml, .pre-commit-config.yaml, scripts/agent_check_lib/gate_contracts.py, infra/scripts/sync_site_catalog.py, packages/orcia-core/src/orcia_core/orchestration/_help_orcia_docs_workflow.py, tests/unit/tooling/test_deterministic_gate_runner.py, AGENTS.md]
after: [1]
refined: true
hitl: false
risk: medium
---

# Architecture Relocation to docs/architecture and Active Path Rewrite

## Description

Relocate living architecture assets (`ARCHITECTURE-SPINE.md`, `architecture.md`, `faq-architecture-modele-metier.md`, and `adr/`) from `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/` into `docs/architecture/`, archive `reviews/validation-report-2026-10-27.md`, remove the empty dated wrapper, and rewrite every active consumer reference.

## Requirements

- **REQ-04 — Architecture Workspace Relocation:** WHEN relocating living architecture assets, `git mv` shall place spine, architecture, FAQ, and ADRs in `docs/architecture/` and archive `validation-report-2026-10-27.md`.
- **REQ-05 (OKR-2) — Active Hardcoded Path Rewrite:** WHEN active CI, pre-commit, tooling, core workflow, tests, BMAD config, and backlog files cite the spine workspace, each shall point to `docs/architecture/`.
- **REQ-06 (OKR-3) — Internal Link Re-Leveling and Spine Parity:** WHEN `lint_spine.py`, `agent_search.py`, and `site:check` run after relocation, re-leveled relative links shall resolve with zero active `architecture-ORCIA-2026-10-24` hits.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Zero CI and Governance Regression), `INV-2` (Zero Loss of History), `INV-3` (Single Source of Truth Preserved), `INV-4` (Bounded Story Sizing and Staged Hygiene)
- Must not change: Immutable files under `tech-lead-reports/` or v6 archive inputs, `prd-ORCIA-2026-10-24/`, `ux-ORCIA-2026-10-24/`, and the 4 pre-existing staged UX deletions.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-04 | Living architecture files & `validation-report-2026-10-27.md` moved via `git mv` | `docs/architecture/{ARCHITECTURE-SPINE.md,architecture.md,faq-architecture-modele-metier.md,adr/}` exist; `docs/planning-artifacts/architecture/` removed | Git status & directory check |
| REQ-05 | Active workflows, scripts, `_help_orcia_docs_workflow.py`, `_bmad/custom/*`, `AGENTS.md`, `backlog/`, tests | All active references resolve to `docs/architecture/` | CLI (`agent_search.py "architecture-ORCIA-2026-10-24"`) returns `0` active hits |
| REQ-05 (`orcia-core`) | Process 6 FAQ lookup in `_help_orcia_docs_workflow.py` | Loads `docs/architecture/faq-architecture-modele-metier.md` (`faq_present == True`) | Unit test + `mypy --strict` + `lint-imports` + `diff-cover >= 80%` |
| REQ-06 | Moved spine workspace & site catalog | `lint_spine.py --workspace docs/architecture` returns `0` findings; `pnpm site:sync && pnpm site:check` exits `0` | CLI (`lint_spine.py`, `pnpm site:check`) |

Verify: `lint_spine.py --workspace docs/architecture` reports `0` findings, `agent_search.py "architecture-ORCIA-2026-10-24"` reports `0` active matches, Process 6 FAQ unit test + `mypy --strict` pass, and `pnpm site:check` + `agent_check.py static` exit `0`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/epic-bmad-v6-to-v7-artifacts-cleanup.md`, section Requirements
- spine — `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md`, frontmatter and body
- ci — `.github/workflows/ci.yml`, lint-spine step
- governance — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, §2 (`R-ROUTE-02` atomic worker lot cap)

## Notes

- Decision (2026-12-10): Split execution inside `bmad-build` into 2 atomic lots (`<= 12` edited files/lot per `R-ROUTE-02`): Lot 1 performs mechanical `git mv` to `docs/architecture/` and `archive-v6/reviews/` plus internal frontmatter/relative link updates (`architecture.md` `../testing-strategy.md`, `faq-architecture-modele-metier.md` `../../infra/migrations/versions/0002_story_1_2_auth_org_workspaces_permissions.py`); Lot 2 rewrites active references (`.github/workflows/ci.yml`, `.pre-commit-config.yaml`, `gate_contracts.py`, `sync_site_catalog.py`, `_help_orcia_docs_workflow.py`, `_bmad/custom/rules.toml`, `_bmad/custom/bmad-code-review.toml`, `AGENTS.md`, `backlog/tickets.toml`, `story-purge-...md/-plan.md`, `test_deterministic_gate_runner.py`), adds FAQ resolution test, and runs `pnpm site:sync`.
- Decision (2026-12-10): `scripts/lint_spine.py` takes `--workspace` dynamically and requires no edits. Verify zero residual refs via `.venv/bin/python scripts/agent_search.py "architecture-ORCIA-2026-10-24"` (never raw `rg`).
