---
id: 10
type: story
title: "Active BMAD TLR Cleanup and Final Zero-French Gate"
parent: "epic-markdown-english-translation"
covers: [REQ-14, REQ-15]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context:
  - docs/implementation-artifacts/bmad/backlog/story-ai-models-edit-tier-effort-primary-model-and-labels.md
  - docs/implementation-artifacts/tech-lead-reports/README.md
  - scripts/lint_spine.py
  - scripts/agent_check.py
after: [2, 3, 4, 5, 6, 7, 9]
refined: true
hitl: false
risk: medium
---

# Active BMAD TLR Cleanup and Final Zero-French Gate

## Description

Cleans up residual French prose in active BMAD tickets (`docs/implementation-artifacts/bmad/`) and active TLRs (`docs/implementation-artifacts/tech-lead-reports/`, strictly preserving intentional FR UI localization quotes like `"Niveau de modèle"` / `"Modèles IA"` and leaving `tech-lead-reports/README.md` untouched), then runs the repository-wide strict zero-French gate, i18n zero-diff guard, `pnpm site:check`, `scripts/lint_spine.py`, and `scripts/agent_check.py static`.

## Requirements

- **REQ-14 (OKR-4) — Active BMAD & TLR Residual French Cleanup:** WHEN auditing active `docs/implementation-artifacts/bmad/` and active `docs/implementation-artifacts/tech-lead-reports/`, stray French prose shall be translated while preserving intentional FR UI quotes and leaving `tech-lead-reports/README.md` untouched.
- **REQ-15 (OKR-4) — Repo-Wide Zero-French Gate & Full Static/Site Verification:** WHEN all translation stories complete, `scripts/check_markdown_english.py --strict`, i18n zero-diff verification, `pnpm site:check`, `scripts/lint_spine.py`, and `scripts/agent_check.py static` shall all pass.

## Invariants & Boundaries

- Binding invariants: `INV-1` (i18n Preservation), `INV-2` (Filename, Slug & Contract Stability), `INV-3` (Generated Artifacts & Governance Guardrails), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: `docs/help/fr/*.md` (19 files), `packs/sdlc/help/fr/spaces-sources.md`, `apps/web/src/i18n/**`, `docs/implementation-artifacts/tech-lead-reports/README.md`, or intentional FR UI test quotes in `story-ai-models-edit-tier-effort-primary-model-and-labels.md` and TLR summaries.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-14/15 | `.venv/bin/python scripts/check_markdown_english.py --strict` | Exits `0` across all git-tracked `.md` files | Full repo audit |
| INV-1/3 | `git diff --name-only main -- docs/help/fr packs/sdlc/help/fr apps/web/src/i18n docs/implementation-artifacts/tech-lead-reports/README.md` | Empty output (`0` modified protected/i18n files) | Git diff check |
| REQ-15 | `pnpm site:check`, `.venv/bin/python scripts/lint_spine.py`, `.venv/bin/python scripts/agent_check.py static` | All 3 checks exit `0` | Site, spine & static gate |

Verify: `scripts/check_markdown_english.py --strict` exits `0` repo-wide, zero i18n files or active TLR `README.md` are modified, and `pnpm site:check`, `lint_spine.py`, and `agent_check.py static` pass.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- backlog — `docs/implementation-artifacts/bmad/backlog/`
- tlrs — `docs/implementation-artifacts/tech-lead-reports/`
- checks — `scripts/lint_spine.py`, `scripts/agent_check.py`

## Notes

- Final closure story (`done_checkpoint = true`). Any intentional French UI literal quotes in active tickets/TLRs must be explicitly allowlisted (e.g., quoted inline code spans or explicit allowlist rules) in `scripts/check_markdown_english.py` rather than erasing FR UI test evidence.
