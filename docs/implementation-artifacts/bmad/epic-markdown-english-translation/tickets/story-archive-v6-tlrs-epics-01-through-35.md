---
id: 8
type: story
title: "Archive v6 TLRs Epics 01 Through 35"
parent: "epic-markdown-english-translation"
covers: [REQ-11]
okrs: [OKR-3]
invariants: [INV-2, INV-4, INV-5]
context:
  - docs/implementation-artifacts/tech-lead-reports/archive-v6/1-1-amorçage-du-monorepo-hybride-coquille-ui-direction-c-7-modul-tech-lead-report.md
  - docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md
after: [1]
refined: true
hitl: false
risk: low
---

# Archive v6 TLRs Epics 01 Through 35

## Description

Translates all 112 story-numbered archived Tech Lead Reports (`1-*` through `35-*`) under `docs/implementation-artifacts/tech-lead-reports/archive-v6/` into English in-place across bounded Q-08 waves (`<= 25` files/wave): `epic-01-10` (25 files), `epic-11-20` (30 files, 2 waves), and `epic-21-35` (57 files, 3 waves).

## Requirements

- **REQ-11 (OKR-3) — Archived Tech Lead Reports (Epics 01–35) Translation:** WHEN translating story-numbered archived TLRs under `docs/implementation-artifacts/tech-lead-reports/archive-v6/`, all 112 files (`1-*` through `35-*`) shall be translated in bounded Q-08 waves.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Filename, Slug & Contract Stability), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: TLR filenames (referenced by `archive-v6/README.md` and `orciaSiteManifest.ts`), test commands/outputs, SHA/date metadata, or `docs/implementation-artifacts/tech-lead-reports/README.md`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-11 | `.venv/bin/python scripts/check_markdown_english.py --strict` on story-numbered `archive-v6/` TLRs | Reports `0` French hits across all 112 files | Audit script execution |
| INV-2 | `git status` shows `M` only (zero `R` renames) | All 112 filenames unchanged | `git status` check |

Verify: All 112 story-numbered archived TLRs pass `scripts/check_markdown_english.py --strict` with zero filename renames.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- archive-tlrs — `docs/implementation-artifacts/tech-lead-reports/archive-v6/`

## Notes

- Execute in 6 bounded Q-08 waves (`<= 25` files/wave) to prevent context bloat; `archive-v6/README.md` itself is translated in Story 9 after Story 8 completes.
