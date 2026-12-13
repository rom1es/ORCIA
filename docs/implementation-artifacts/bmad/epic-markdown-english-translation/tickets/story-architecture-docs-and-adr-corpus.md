---
id: 2
type: story
title: "Architecture Docs and ADR Corpus"
parent: "epic-markdown-english-translation"
covers: [REQ-03, REQ-04]
okrs: [OKR-1]
invariants: [INV-2, INV-3, INV-4, INV-5]
context:
  - docs/architecture/architecture.md
  - docs/architecture/faq-architecture-modele-metier.md
  - docs/architecture/adr/00-spine-context.md
  - docs/architecture/adr/AD-01-monorepo-hybride-typescript-python-spa-pure.md
  - tests/unit/test_help_orcia_docs_workflow_count.py
after: [1]
refined: true
hitl: false
risk: medium
---

# Architecture Docs and ADR Corpus

## Description

Translates the core architecture documentation (`docs/architecture/architecture.md`, 470 L; `docs/architecture/faq-architecture-modele-metier.md`, 156 L) and all 25 ADR documents under `docs/architecture/adr/` (`00-spine-context.md` and `AD-01` through `AD-24`, 516 L total) into technical English in-place.

## Requirements

- **REQ-03 (OKR-1) — Architecture Overview & Business Model FAQ Translation:** WHEN translating core architecture prose, `docs/architecture/architecture.md` and `docs/architecture/faq-architecture-modele-metier.md` shall be translated in-place preserving filenames and cross-links.
- **REQ-04 (OKR-1) — All 25 Architecture Decision Records Translation:** WHEN translating `docs/architecture/adr/`, `00-spine-context.md` and `AD-01` through `AD-24` shall be translated in-place keeping `AD-NN` IDs, filenames, and binding contracts intact.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Filename, Slug & Contract Stability), `INV-3` (Generated Artifacts & Governance Guardrails), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: File paths/names (`faq-architecture-modele-metier.md`, `AD-01..24-*.md`) referenced by `ARCHITECTURE-SPINE.md`, packs, and unit tests (`test_help_orcia_docs_workflow_count.py`), nor `AD-NN` decision numbers, `[ADOPTED]` tags, or code/package identifiers.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-03 | `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/architecture/architecture.md docs/architecture/faq-architecture-modele-metier.md` | Reports `0` French hits; relative links resolve | Audit script + link check |
| REQ-04 | `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/architecture/adr` | Reports `0` French hits across all 25 ADR files | Audit script execution |
| INV-2/3 | Run `.venv/bin/python scripts/lint_spine.py` and `.venv/bin/pytest tests/unit/test_help_orcia_docs_workflow_count.py` | Both pass with exit `0` | Spine linter + pytest |

Verify: All files under `docs/architecture/` report `0` French hits, filenames/AD-NN contracts remain intact, and `lint_spine.py` and `test_help_orcia_docs_workflow_count.py` pass.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- arch — `docs/architecture/architecture.md`, `docs/architecture/faq-architecture-modele-metier.md`
- adrs — `docs/architecture/adr/` (25 files)

## Notes

- Per `[R-READ-02]`, read `docs/architecture/architecture.md` in bounded slices (`<= 150` L) when translating, and execute the 25 ADRs in two clean batches (`00-spine-context.md` + `AD-01..12`, then `AD-13..24`).
