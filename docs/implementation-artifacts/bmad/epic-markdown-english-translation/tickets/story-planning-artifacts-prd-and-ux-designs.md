---
id: 3
type: story
title: "Planning Artifacts PRD and UX Designs"
parent: "epic-markdown-english-translation"
covers: [REQ-05]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-4, INV-5]
context:
  - docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md
  - docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md
  - docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md
after: [1]
refined: true
hitl: false
risk: low
---

# Planning Artifacts PRD and UX Designs

## Description

Translates the planning and UX artifacts—`docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` (769 L), `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` (257 L), and `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md` (222 L, residual French examples)—into English while preserving intentional bilingual UI label illustrations.

## Requirements

- **REQ-05 (OKR-1) — Product Requirements & UX Design Artifacts Translation:** WHEN translating planning artifacts, `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` and `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/{EXPERIENCE.md,DESIGN.md}` shall be translated into English preserving intentional bilingual UI label examples.

## Invariants & Boundaries

- Binding invariants: `INV-1` (i18n Preservation), `INV-2` (Filename, Slug & Contract Stability), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: FR/EN localization examples explicitly illustrating bilingual UI strings (e.g., `DESIGN.md` L111/L127 bilingual callouts if intentionally documenting FR vs EN), capability/journey IDs (`UJ-xx`, `FR-xx`, `NFR-xx`), or design token names.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-05 | `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/planning-artifacts` | Reports `0` unallowlisted French hits across `prd.md`, `EXPERIENCE.md`, and `DESIGN.md` | Audit script execution |
| INV-4 | Inspect markdown tables, Mermaid diagrams, and `UJ-xx`/`NFR-xx` IDs | Structure and IDs preserved verbatim | Diff inspection |

Verify: All planning artifacts under `docs/planning-artifacts/` pass `scripts/check_markdown_english.py --strict` with structural formatting and IDs intact.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- prd — `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md`
- ux — `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md`, `DESIGN.md`

## Notes

- `prd.md` is 769 lines: read/translate in bounded non-overlapping slices (`<= 150` L per read) to respect context discipline.
