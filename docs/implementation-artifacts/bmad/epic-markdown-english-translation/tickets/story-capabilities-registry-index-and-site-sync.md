---
id: 4
type: story
title: "Capabilities Registry Index and Site Sync"
parent: "epic-markdown-english-translation"
covers: [REQ-06]
okrs: [OKR-2]
invariants: [INV-2, INV-3, INV-4, INV-5]
context:
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
  - scripts/generate_capabilities_index.py
  - infra/scripts/sync_site_catalog.py
after: [1]
refined: true
hitl: false
risk: medium
---

# Capabilities Registry Index and Site Sync

## Description

Translates the 66 French capability titles (and any French summary strings) in `docs/product/capabilities.yaml` to English, then regenerates `docs/product/capabilities-index.md` deterministically via `scripts/generate_capabilities_index.py` and syncs the showcase site catalog via `pnpm site:sync` + `pnpm site:check`.

## Requirements

- **REQ-06 (OKR-2) — Capabilities YAML Titles Translation & Deterministic Index/Site Sync:** WHEN translating product capabilities, all 66 capability titles in `docs/product/capabilities.yaml` shall be translated to English and `docs/product/capabilities-index.md` plus site artifacts regenerated via `generate_capabilities_index.py` and `pnpm site:sync`.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Filename, Slug & Contract Stability), `INV-3` (Generated Artifacts & Governance Guardrails), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: `CAP-xxx` IDs, `kind`, `status`, `verification`, `user_journeys` (`UJ-xx`), `tests`, or `e2e_specs` references in `docs/product/capabilities.yaml`. Never hand-edit `docs/product/capabilities-index.md`, `orciaSiteManifest.ts`, or `docs/site-catalog/index.html` / `dist/orcia-site/index.html`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-06 | Run `.venv/bin/python scripts/generate_capabilities_index.py` & `pnpm site:sync` | `docs/product/capabilities-index.md` & site artifacts regenerated in English | Generator + site sync |
| REQ-06 | `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/product` | Reports `0` French hits in `docs/product/capabilities-index.md` | Audit script execution |
| INV-3 | Run `pnpm site:check` | Exits `0` confirming `CAP ↔ UJ ↔ Spec E2E` parity | `pnpm site:check` |

Verify: `docs/product/capabilities.yaml` titles are English, `docs/product/capabilities-index.md` reports `0` French hits, and `pnpm site:check` exits `0`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- registry — `docs/product/capabilities.yaml`, `docs/product/capabilities-index.md`
- generators — `scripts/generate_capabilities_index.py`, `infra/scripts/sync_site_catalog.py`

## Notes

- Per `[R-READ-02]` and `[R-CORE-11]`, do not full-read `capabilities.yaml` in one shot—edit via bounded line slices or structured script updates and verify `pnpm site:sync` then `pnpm site:check`.
