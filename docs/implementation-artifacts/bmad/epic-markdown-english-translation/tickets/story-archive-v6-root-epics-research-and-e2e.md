---
id: 7
type: story
title: "Archive v6 Root Epics Research and E2E"
parent: "epic-markdown-english-translation"
covers: [REQ-10]
okrs: [OKR-3]
invariants: [INV-2, INV-4, INV-5]
context:
  - docs/implementation-artifacts/archive-v6/sprint-change-proposal-2026-10-27.md
  - docs/implementation-artifacts/archive-v6/epics/00-requirements-inventory.md
after: [1]
refined: true
hitl: false
risk: low
---

# Archive v6 Root Epics Research and E2E

## Description

Translates all 93 cold-archive markdown files (~12,800 lines) under `docs/implementation-artifacts/archive-v6/` into English in-place, partitioned into bounded Q-08 waves (`<= 25` files/wave): root files (37 files, 3,988 L across 2 waves), `epics/` (30 files, 3,561 L across 2 waves), and `research/` + `reviews/` + `e2e-campaign-epic-21..24/` (26 files, 5,251 L across 2 waves).

## Requirements

- **REQ-10 (OKR-3) — BMAD v6 Cold Archive Translation:** WHEN translating `docs/implementation-artifacts/archive-v6/`, all 93 files across root, `epics/`, `research/`, `reviews/`, and `e2e-campaign-epic-21..24/` shall be translated in bounded Q-08 waves.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Filename, Slug & Contract Stability), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: File paths/names, historical dates, story/epic IDs (`E1..E35`, `FR-xx`, `AD-NN`), fenced code/CLI blocks, or relative markdown links.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-10 | `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/implementation-artifacts/archive-v6` | Reports `0` French hits across all 93 files | Audit script execution |
| INV-5 | Verify Q-08 wave partitioning (`<= 25` files/wave) in `*-plan.md` | All 6 waves completed and verified incrementally | Wave log + audit script |

Verify: Every file under `docs/implementation-artifacts/archive-v6/` passes `scripts/check_markdown_english.py --strict` with zero renamed files or broken links.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- archive — `docs/implementation-artifacts/archive-v6/`

## Notes

- Execute in 6 bounded Q-08 waves (`<= 25` files/wave; rotate session between waves per `GOVERNANCE-SSOT.md` §5). Note `[R-READ-02]` exempts normal exploration from full-reading `archive-v6/`, so scope reads strictly to the wave's assigned files during execution of this story.
