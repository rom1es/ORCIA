---
id: 4
type: story
title: "TLR Archive Split, ORC-01 and ORC-02 Reconciliation, and Showcase Sync"
parent: epic-bmad-v6-to-v7-artifacts-cleanup
covers: [REQ-12, REQ-13, REQ-14]
okrs: [OKR-1, OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [scripts/generate_tlr_index.py, scripts/check_implementation_docs.py, infra/scripts/sync_site_catalog.py, tests/unit/tooling/test_generate_tlr_index.py, tests/unit/test_site_catalog_sync.py]
after: [1, 2, 3]
refined: true
hitl: false
risk: medium
---

# TLR Archive Split, ORC-01 and ORC-02 Reconciliation, and Showcase Sync

## Description

Reconcile `ORC-01` and `ORC-02` TLR frontmatter `status` from `built` to `done`, move the `303` pre-v7 Tech Lead Reports (`date < 2026-12-05`) into `docs/implementation-artifacts/tech-lead-reports/archive-v6/`, split `generate_tlr_index.py` / `check_implementation_docs.py` across active and archive indices, and merge both in `sync_site_catalog.py`.

## Requirements

- **REQ-12 (OKR-2) — ORC-01 and ORC-02 Status Reconciliation:** WHEN reconciling v7 TLR metadata, `ORC-01` and `ORC-02` report frontmatter shall record status done.
- **REQ-13 (OKR-1) — Pre-v7 TLR Archive Split and Dual Index:** WHEN archiving pre-v7 TLRs before `2026-12-05` into `archive-v6/`, `generate_tlr_index.py` and `check_implementation_docs.py` shall maintain active `README.md` and `archive-v6/README.md`.
- **REQ-14 (OKR-3) — Showcase Catalog Parity:** WHEN `site:sync` and `site:check` run, `sync_site_catalog.py` shall merge active and archive TLR indices to preserve all `316` showcase entries.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Zero CI and Governance Regression), `INV-2` (Zero Loss of History), `INV-3` (Single Source of Truth Preserved), `INV-4` (Bounded Story Sizing and Staged Hygiene)
- Must not change: Historical content inside the `303` archived TLRs, `render_tlr_index()` flat non-recursive directory contract tested by `test_generate_tlr_index.py`, and Process 6 archive exclusion tested by `test_help_orcia_docs_workflow_count.py`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-12 | `2026-12-06-story-1-orc-01-...md` & `2026-12-06-story-2-orc-02-...md` | YAML frontmatter `status: done` on both files | File inspection & `check_implementation_docs.py` |
| REQ-13 | `303` TLRs (`< 2026-12-05`) in `archive-v6/`; `13+` active TLRs (`>= 2026-12-05`) | `README.md` indexes active TLRs; `archive-v6/README.md` indexes `303` archived TLRs; `.pre-commit-config.yaml` hook passes | Unit tests (`test_generate_tlr_index.py`) & CLI (`check_implementation_docs.py`) |
| REQ-14 | `pnpm site:sync` and `pnpm site:check` | `sync_site_catalog.py` merges active + archive indices; `techLeadReportsCount >= 316` (`>= 71`); `test_site_catalog_sync.py` passes | `pytest`, `pnpm site:sync && pnpm site:check` |
| INV-1 | Final static & traceability gate across cleaned repo | `agent_check.py static` and `tickets.py trace` exit `0` | CLI (`agent_check.py static`, `tickets.py trace`) |

Verify: `ORC-01`/`ORC-02` TLRs show `status: done`, `archive-v6/README.md` indexes `303` archived TLRs, `tech-lead-reports/README.md` indexes `13+` active v7.2+ TLRs, and `pytest` (TLR + site sync suites), `check_implementation_docs.py`, `pnpm site:check`, and `agent_check.py static` all pass.

## References

- parent — `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/epic-bmad-v6-to-v7-artifacts-cleanup.md`, section Requirements
- generator — `scripts/generate_tlr_index.py`, `collect_entries` and `run`
- checker — `scripts/check_implementation_docs.py`, `check_docs`
- showcase — `infra/scripts/sync_site_catalog.py`, `build_manifest_data` and `_run_check`

## Notes

- Decision (2026-12-10, D2): Cutoff `date < 2026-12-05` partitions `303` pre-v7 TLRs into `tech-lead-reports/archive-v6/` and keeps `13` v7.2+ TLRs (`2026-12-05+`) in `tech-lead-reports/` (plus any newly added story TLRs).
- Decision (2026-12-10): Keep `render_tlr_index()` non-recursive so existing `test_generate_tlr_index.py` subdirectory-exclusion tests pass; when `archive-v6/` exists, `generate_tlr_index.run()` and `check_implementation_docs.py` automatically generate/verify `archive-v6/README.md` so `.pre-commit-config.yaml` works with zero flag changes.
