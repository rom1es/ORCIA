---
id: 6
type: story
title: "Legacy Epic Specs 09 11 and 16"
parent: "epic-markdown-english-translation"
covers: [REQ-09]
okrs: [OKR-2]
invariants: [INV-2, INV-4, INV-5]
context:
  - specs/epic-09-process-studio/00-epic-brief-and-stories.md
  - specs/epic-11-reflexive-agent-harness/00-prd-and-stories-invest.md
  - specs/epic-16-reflexive-agent-harness/00-prd-and-stories-invest.md
after: [1]
refined: true
hitl: false
risk: low
---

# Legacy Epic Specs 09 11 and 16

## Description

Translates all 13 legacy specification files (1,930 lines total) across `specs/epic-09-process-studio/` (5 files, 997 L), `specs/epic-11-reflexive-agent-harness/` (4 files, 707 L), and `specs/epic-16-reflexive-agent-harness/` (4 files, 226 L) into English in-place.

## Requirements

- **REQ-09 (OKR-2) — Legacy Epic 09, 11 & 16 Specs Translation:** WHEN translating legacy specifications, all 13 markdown files across `specs/epic-09-process-studio/`, `specs/epic-11-reflexive-agent-harness/`, and `specs/epic-16-reflexive-agent-harness/` shall be translated in-place.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Filename, Slug & Contract Stability), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: Directory/file names, SQL/JSON/TypeScript/Python code blocks, API route paths, ASCII wireframe box-drawing layout alignment, or schema field identifiers.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-09 | `.venv/bin/python scripts/check_markdown_english.py --strict --path specs` | Reports `0` French hits across all 13 spec files | Audit script execution |
| INV-4 | Inspect ASCII wireframes and fenced schema blocks in `01-ux-ascii-wireframes.md` & `02-backend-architecture-and-schemas.md` | Wireframe alignment & code identifiers preserved | Diff inspection |

Verify: All 13 files under `specs/` report `0` French hits via `scripts/check_markdown_english.py --strict` with technical schemas and wireframes intact.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- specs — `specs/epic-09-process-studio/`, `specs/epic-11-reflexive-agent-harness/`, `specs/epic-16-reflexive-agent-harness/`

## Notes

- Read `02-backend-architecture-and-schemas.md` (600 L in epic-09, 392 L in epic-11) in bounded non-overlapping slices (`<= 150` L) when translating.
