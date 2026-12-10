---
id: 3
type: story
title: "BMAD v6 Cold Archiving, Closed v7 Epics, and Companion Normalization"
parent: epic-bmad-v6-to-v7-artifacts-cleanup
covers: [REQ-07, REQ-08, REQ-09, REQ-10, REQ-11]
okrs: [OKR-1, OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation-artifacts/sprint-status.yaml, tests/unit/tooling/test_generate_capabilities_index.py, docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md, docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md, docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md, docs/implementation-artifacts/bmad/backlog/tickets.toml, AGENTS.md]
after: [1, 2]
refined: true
hitl: false
risk: medium
---

# BMAD v6 Cold Archiving, Closed v7 Epics, and Companion Normalization

## Description

Isolate all closed BMAD v6 planning/implementation artifacts and legacy `sprint-status*.yaml` files into `docs/implementation-artifacts/archive-v6/`, retire live `sprint-status.yaml` dependencies, archive closed v7 epics into `bmad/archive/` with title/deferred-work fixes, promote `strategie-agentique-hybride.md` to `docs/strategy/`, and normalize living companions.

## Requirements

- **REQ-07 (OKR-1) — BMAD v6 Cold Archiving and Debris Removal:** WHEN isolating closed v6 artifacts, `git mv` shall move legacy specs, retros, campaigns, `migration-v7/`, epics, proposals, and sprint-status into `archive-v6/` and remove `playwright-results.json`.
- **REQ-08 (OKR-2) — Sprint-Status Dependency Retirement:** WHEN retiring `sprint-status.yaml` and legacy `action_items`, active tests, templates, `AGENTS.md`, `token_parser.py`, `capabilities.yaml`, and backlog files shall drop live `sprint-status.yaml` dependencies.
- **REQ-09 (OKR-1) — Closed v7 Epics Archiving and Consolidation:** WHEN archiving closed v7 epics, cleanup shall update `epic-agent-orchestration-optimization.md` to `ORC-01..03`, drop empty duplicate `deferred-work.md`, and move both epics into `bmad/archive/`.
- **REQ-10 — Living Companion Normalization and Strategy Promotion:** WHEN normalizing planning docs, `DESIGN.md` and `EXPERIENCE.md` shall set status active, promote `strategie-agentique-hybride.md` to `docs/strategy/`, and archive closed research plus `product-brief.md`.
- **REQ-11 (OKR-3) — Companion Source Link Repair:** IF `product-brief.md` moves to `archive-v6/`, THEN `ARCHITECTURE-SPINE.md` and `EXPERIENCE.md` shall update `sources:` entries without dangling references.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Zero CI and Governance Regression), `INV-2` (Zero Loss of History), `INV-3` (Single Source of Truth Preserved), `INV-4` (Bounded Story Sizing and Staged Hygiene)
- Must not change: `prd-ORCIA-2026-10-24/`, `ux-ORCIA-2026-10-24/` folder path, `bmad/backlog/` planned items (`#1`–`#5` kept intact, `#6` kept `done`), and the 4 pre-existing staged UX deletions.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-07 | Closed v6 `spec-*`, `epic-*`, `e2e-campaign-*`, `test-optimization-*`, `migration-v7/`, `3-2s-*`, `epics*`, `sprint-change-proposal-*`, `sprint-status*.yaml`, `playwright-results.json` | Moved via `git mv` into `archive-v6/`, `archive/` removed, `playwright-results.json` removed via `git rm` | Git status & directory inspection |
| REQ-08 | `test_generate_capabilities_index.py`, `AGENTS.md`, `token_parser.py`, `capabilities.yaml`, `TECH-LEAD-REPORT-TEMPLATE.md`, `bmad/backlog/` | Retired v6 sprint-status test removed; `agent_search.py "sprint-status"` returns `0` active hits; `AGENTS.md <= 4096 B` | `pytest`, `agent_check.py static`, `agent_search.py` |
| REQ-09 | `epic-test-estate-optimization/`, `epic-agent-orchestration-optimization/` | Title/prose updated to `ORC-01..03`, empty `deferred-work.md` removed, both moved to `bmad/archive/`, `tickets.py status archive/<epic>` passes | CLI (`tickets.py status`, `tickets.py trace`) |
| REQ-10, REQ-11 | `DESIGN.md`, `EXPERIENCE.md`, `ARCHITECTURE-SPINE.md`, `docs/strategy/strategie-agentique-hybride.md`, `research/*`, `product-brief.md` | `status: active` set, strategy promoted, closed research & `product-brief.md` archived, `sources:` updated, `lint_agent_governance.py` & `lint_spine.py` pass | CLI (`lint_spine.py`, `lint_agent_governance.py`, `pnpm site:sync`) |

Verify: All closed v6 artifacts and both closed v7 epics reside in their respective archives, `agent_search.py "sprint-status"` reports `0` active hits, `tickets.py status` on `bmad/archive/*` and `backlog` succeed, and `agent_check.py static` + `pnpm site:check` exit `0`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/epic-bmad-v6-to-v7-artifacts-cleanup.md`, section Requirements
- sprint-status — `docs/implementation-artifacts/sprint-status.yaml`, development_status and action_items
- backlog — `docs/implementation-artifacts/bmad/backlog/tickets.toml`, legacy references
- rules — `AGENTS.md`, Core Invariants (`R-CORE-07`, `R-READ-02`)

## Notes

- Decision (2026-12-10, D1): Do NOT migrate the 30 legacy `action_items` or `epic-13` into `bmad/backlog/tickets.toml`; retire them directly into `archive-v6/`.
- Decision (2026-12-10): Runs after Story 2 so `ARCHITECTURE-SPINE.md` is already relocated at `docs/architecture/ARCHITECTURE-SPINE.md` when updating its `sources:` for `product-brief.md`.
- Decision (2026-12-10): Local gitignored `_bmad/custom/config.user.toml` and ephemeral `_bmad/**/__pycache__/` remain excluded from committed ACs.
