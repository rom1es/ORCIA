---
story: 9
title: "Archive v6 TLRs Dated and Index Sync"
covers: [REQ-12, REQ-13]
---

# Plan: Story 9 — Archive v6 TLRs Dated and Index Sync

## Scope
- **REQ-12**: Translate all 79 French dated archived TLRs (`2026-11-04`..`2026-11-23`) in `docs/implementation-artifacts/tech-lead-reports/archive-v6/` across 4 bounded Q-08 waves (`<= 25` files/wave).
- **REQ-13**: Translate `story`, `domain`, and `summary` values in `scripts/tlr_index_legacy.json` (259 entries, exclusively `archive-v6/`), then regenerate `docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md` and showcase artifacts via `pnpm site:sync`.

## Waves
- **Wave 1 (20 files)**: Dated reports #1–#20 (`2026-11-04`..`2026-11-05`).
- **Wave 2 (20 files)**: Dated reports #21–#40 (`2026-11-06`..`2026-11-08`).
- **Wave 3 (20 files)**: Dated reports #41–#60 (`2026-11-08`..`2026-11-15`).
- **Wave 4 (19 files)**: Dated reports #61–#79 (`2026-11-15`..`2026-11-23`).
- **Wave 5 (Index & Sync)**: Translate `scripts/tlr_index_legacy.json`, run `pnpm site:sync`, verify `archive-v6/README.md` and `pnpm site:check`.

## Boundaries
- Never hand-edit `docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md`.
- Never modify `docs/implementation-artifacts/tech-lead-reports/README.md`, `docs/help/fr/`, `packs/sdlc/help/fr/`, `apps/web/src/i18n/`, or unrelated dirty files.

## Verification
- `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md` (`0` hits)
- `.venv/bin/python scripts/check_markdown_english.py --strict --json --path docs/implementation-artifacts/tech-lead-reports/archive-v6` (`0` hits on `README.md` and all 124 dated files)
- `pnpm site:check` (exits `0`)
- `.venv/bin/pytest tests/unit/tooling/test_generate_tlr_index.py` (passes)
