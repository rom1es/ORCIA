---
id: 5
type: story
title: "Declarative Packs Agents Skills and Gates"
parent: "epic-markdown-english-translation"
covers: [REQ-07, REQ-08]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-4, INV-5]
context:
  - packs/sdlc/agents/orchestrateur-produit.md
  - packs/sdlc/agents/agent-us.md
  - packs/sdlc/skills/redaction-prd-wsjf.md
  - packs/orcia-docs/agents/redacteur-documentation-orcia.md
  - tests/unit/packs/test_declarative_packs_loading.py
after: [1]
refined: true
hitl: false
risk: high
---

# Declarative Packs Agents Skills and Gates

## Description

Translates the 13 non-i18n declarative pack markdown files (`packs/sdlc/agents/{agent-us,crl-etude-archi,crl-socle-generateur,orchestrateur-produit}.md`, `packs/sdlc/skills/{decoupe-us-invest,diagrammes-mermaid,qualification-besoin,redaction-prd-wsjf}.md`, `packs/sdlc/gates/{hunter-archi-contradicteur,hunter-prd-challenger,hunter-us-controller}.md`, `packs/orcia-docs/agents/redacteur-documentation-orcia.md`, `packs/orcia-docs/skills/redaction-aide-bilingue.md`) in-place while preserving all filenames, slugs, and YAML frontmatter contracts, and verifies pack loading and UI tests.

## Requirements

- **REQ-07 (OKR-2) — Declarative Packs Agent, Skill & Gate Prose Translation:** WHEN translating declarative packs, the 13 non-i18n markdown files under `packs/sdlc/{agents,skills,gates}/` and `packs/orcia-docs/{agents,skills}/` shall be translated in-place preserving filenames, frontmatter contract keys, and `packs/sdlc/help/fr/`.
- **REQ-08 (OKR-2) — Pack Loader & Test Non-Regression Verification:** WHEN pack prose changes land, `tests/unit/packs/test_declarative_packs_loading.py` and affected unit/UI tests shall pass with zero regressions.

## Invariants & Boundaries

- Binding invariants: `INV-1` (i18n Preservation), `INV-2` (Filename, Slug & Contract Stability), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: `packs/sdlc/help/fr/spaces-sources.md`; `.md` filenames (`orchestrateur-produit.md`, `crl-etude-archi.md`, etc.); `pack://` URIs; frontmatter `command_handle` (`/redaction-prd-wsjf`), `skill_refs`, `connector_slots`, `input_parameters`, `x-orcia` fields, or `@Redacteur-Documentation-Orcia` handle if referenced by workflows/tests.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-07 | `.venv/bin/python scripts/check_markdown_english.py --strict --path packs` | Reports `0` French hits (`packs/sdlc/help/fr/` excluded and unchanged) | Audit script + `git diff` |
| REQ-08 | `.venv/bin/pytest tests/unit/packs/test_declarative_packs_loading.py` | All pack loading assertions pass (`exit 0`) | Pytest pack unit suite |
| REQ-08 | Run affected workflow/pack tests (`test_federated_catalog.py`, `test_help_orcia_docs_workflow_count.py`, Vitest pack/studio tests) | Zero regressions across backend & frontend pack tests | Pytest + Vitest |

Verify: All 13 pack markdown files are English with zero changes to `packs/sdlc/help/fr/` or contract slugs, and pack loading/catalog/UI tests pass.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- packs — `packs/sdlc/`, `packs/orcia-docs/`
- tests — `tests/unit/packs/test_declarative_packs_loading.py`

## Notes

- Inspect `packs/sdlc/workflows/*.yaml`, `packs/orcia-docs/workflows/*.yaml`, and `apps/web/src/features/processes/` via `scripts/agent_search.py` before editing frontmatter `name:` fields to confirm whether any test asserts on display `name:` vs filename slug.
