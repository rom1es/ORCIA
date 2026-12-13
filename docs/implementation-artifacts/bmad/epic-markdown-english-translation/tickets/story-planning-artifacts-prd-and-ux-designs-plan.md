# Story 3 Plan — Planning Artifacts PRD and UX Designs

## Intent
Translate the planning and UX artifacts under `docs/planning-artifacts/` into technical English in-place (REQ-05, OKR-1) while preserving intentional bilingual UI label illustrations, structural markdown/Mermaid formatting, and all cross-artifact test contracts (`UJ-1..UJ-20`, `FR-1..FR-36`, `NFR-*`, `CAP-*`, `status: active`, and relative source paths).

Docs-only story; exempt from TLR per `[R-CORE-11]`.

## Scope
1. `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md` — Minor consistency polish (preserve `status: active`, design tokens, and intentional FR/EN bilingual UI examples).
2. `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` — Full English translation using canonical `DESIGN.md` terminology, preserving `status: active`, relative paths, `## 9. Key Flows`, `### Flow N` headings, and `UJ-1..UJ-20` coverage.
3. `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` — Full English translation in-place, preserving `#### UJ-N.` (`UJ-1..UJ-20`), `#### FR-N :` (`FR-1..FR-36`), `UJ-*` references, `NFR-*`, `CAP-*`, `AD-*`, SQL/API identifiers, and ASCII persona names.

## Verification
- `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/planning-artifacts` (`0` hits)
- `.venv/bin/pytest tests/unit/test_uj_prd_experience_consistency.py tests/unit/tooling/test_generate_capabilities_index.py tests/unit/test_uj_e2e_coverage_gate.py` (all pass)
- `git status --short` and `git diff --stat` (only target planning files + this plan file)
