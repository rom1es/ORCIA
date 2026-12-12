---
id: 9
type: story
title: "Archive v6 TLRs Dated and Index Sync"
parent: "epic-markdown-english-translation"
covers: [REQ-12, REQ-13]
okrs: [OKR-3]
invariants: [INV-2, INV-3, INV-4, INV-5]
context:
  - docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-04-audit-et-cablage-vertical-epics-1-a-7-tech-lead-report.md
  - docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md
  - infra/scripts/sync_site_catalog.py
after: [8]
refined: true
hitl: false
risk: medium
---

# Archive v6 TLRs Dated and Index Sync

## Description

Translates the remaining 86 dated (`2026-11-*`: 82 files; `2026-12-*`: 4 files) archived Tech Lead Reports in bounded Q-08 waves (`<= 25` files/wave), translates `docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md` (311 L, preserving `parse_tech_lead_reports` markdown table columns and `reportFile` names), and runs `pnpm site:sync` + `pnpm site:check`.

## Requirements

- **REQ-12 (OKR-3) — Archived Tech Lead Reports (Dated 2026-11 / 2026-12) Translation:** WHEN translating dated archived TLRs under `docs/implementation-artifacts/tech-lead-reports/archive-v6/`, all 86 dated files (`2026-11-*` and `2026-12-*`) shall be translated in bounded Q-08 waves.
- **REQ-13 (OKR-3) — Archived TLR Index Translation & Site Catalog Sync:** WHEN translating `docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md`, domain and summary prose shall be translated while keeping `reportFile` names and `parse_tech_lead_reports` structure intact, followed by `pnpm site:sync` and `pnpm site:check`.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Filename, Slug & Contract Stability), `INV-3` (Generated Artifacts & Governance Guardrails), `INV-4` (Technical & Structural Fidelity), `INV-5` (Deterministic Audit & Q-08 Wave Hygiene).
- Must not change: `docs/implementation-artifacts/tech-lead-reports/README.md` (active TLR index, untouched per `[R-CORE-11]`), `reportFile` link targets in `archive-v6/README.md`, or `parse_tech_lead_reports` column order.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-12/13 | `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/implementation-artifacts/tech-lead-reports/archive-v6` | Reports `0` French hits across all 199 files (`README.md` + 198 reports) | Audit script execution |
| REQ-13 | Run `pnpm site:sync` then `pnpm site:check` | Both exit `0`; `orciaSiteManifest.ts` & HTML catalog updated cleanly | `pnpm site:sync`, `pnpm site:check` |

Verify: All 199 files in `docs/implementation-artifacts/tech-lead-reports/archive-v6/` report `0` French hits and `pnpm site:check` passes after `pnpm site:sync`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-markdown-english-translation/epic-markdown-english-translation.md`, section Requirements
- archive-index — `docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md`
- site-sync — `infra/scripts/sync_site_catalog.py`, `parse_tech_lead_reports`

## Notes

- Execute the 86 dated reports across 4 bounded Q-08 waves (`<= 25` files/wave), then translate `archive-v6/README.md` and run `pnpm site:sync` + `pnpm site:check` in the final wave.
