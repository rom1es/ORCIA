---
id: 1
type: story
title: "Translation Audit Guard and Root Docs"
parent: "epic-markdown-english-translation"
covers: [REQ-01, REQ-02]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context:
  - README.md
  - docs/operations/openshift-clusterlogforwarder-contract.md
  - docs/architecture/ARCHITECTURE-SPINE.md
  - scripts/lint_spine.py
  - scripts/agent_check.py
after: []
refined: true
hitl: false
risk: medium
---

# Translation Audit Guard and Root Docs

## Description

Establishes a deterministic French-prose audit guard (`scripts/check_markdown_english.py`) that scans git-tracked `.md` files while excluding French i18n paths (`**/help/fr/**`), and translates the root `README.md` (303 L), `docs/operations/openshift-clusterlogforwarder-contract.md` (56 L), and the remaining French heading in `docs/architecture/ARCHITECTURE-SPINE.md` (L325).

## Requirements

- **REQ-01 (OKR-1) — Deterministic French Markdown Audit Script:** WHEN `scripts/check_markdown_english.py` runs, it shall scan git-tracked `.md` files (excluding `**/help/fr/**`), support `--path` and `--strict` flags, and fail if French prose remains outside allowlisted i18n examples.
- **REQ-02 (OKR-1) — Root README, Operations Contract & Spine Heading Translation:** WHEN translating root and operational docs, `README.md`, `docs/operations/openshift-clusterlogforwarder-contract.md`, and the French heading in `docs/architecture/ARCHITECTURE-SPINE.md` shall be written in English.

## Invariants & Boundaries

- Binding invariants: `INV-1` (i18n Preservation), `INV-2` (Filename, Slug & Contract Stability), `INV-3` (Generated Artifacts & Governance Guardrails), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: `docs/help/fr/*.md`, `packs/sdlc/help/fr/spaces-sources.md`, `docs/architecture/ARCHITECTURE-SPINE.md` architectural rules beyond the French heading (`### Core Entity-Relationship Diagram (Core ERD)`), or CLI/env var examples in `README.md` and `docs/operations/`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | `.venv/bin/python scripts/check_markdown_english.py --path docs/help/fr` | Exits `0` (i18n French help paths excluded by default) | CLI script + unit test |
| REQ-01 | `.venv/bin/python scripts/check_markdown_english.py --strict --path README.md` | Reports `0` French prose hits and exits `0` | CLI script execution |
| REQ-02 | Inspect `README.md`, `docs/operations/openshift-clusterlogforwarder-contract.md`, `ARCHITECTURE-SPINE.md` | All prose/headings in English; `lint_spine.py` and `pnpm site:check` pass | `scripts/lint_spine.py`, `pnpm site:check` |

Verify: `scripts/check_markdown_english.py` detects French prose reliably outside `**/help/fr/**`, and `README.md`, `docs/operations/openshift-clusterlogforwarder-contract.md`, and `ARCHITECTURE-SPINE.md` pass both the audit guard and `lint_spine.py`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- root — `README.md`
- ops — `docs/operations/openshift-clusterlogforwarder-contract.md`
- spine — `docs/architecture/ARCHITECTURE-SPINE.md`

## Notes

- Keep `scripts/check_markdown_english.py` self-contained using Python stdlib (`re`, `subprocess`, `pathlib`, `argparse`) so no new dependencies are added (`[R-CORE-06]`), and stay `<= 400` lines (`[R-CORE-11]`).
- If `ARCHITECTURE-SPINE.md` is edited, verify `pnpm site:sync` / `pnpm site:check` stays clean.
