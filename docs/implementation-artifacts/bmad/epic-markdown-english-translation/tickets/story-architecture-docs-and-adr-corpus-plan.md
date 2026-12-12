# Story 2 Plan — Architecture Docs and ADR Corpus

- **Story:** `story-architecture-docs-and-adr-corpus` (`REQ-03`, `REQ-04`, `OKR-1`)
- **Invariants:** `INV-2`, `INV-3`, `INV-4`, `INV-5`

## Scope & Baseline

Audit baseline (`scripts/check_markdown_english.py --strict --path docs/architecture`): **519 French hits across 26 files** (`ARCHITECTURE-SPINE.md`, `adr/AD-14-*.md`, and `adr/AD-25-*.md` already have `0` hits and stay untouched).

1. **Batch 1 — Core Architecture Docs (2 files):**
   - `docs/architecture/architecture.md` (470 L, 220 hits; read in bounded `<= 150`-line slices per `[R-READ-02]`)
   - `docs/architecture/faq-architecture-modele-metier.md` (156 L, 53 hits)
2. **Batch 2 — Spine Context & `AD-01` through `AD-13` (14 files):**
   - `docs/architecture/adr/00-spine-context.md` (200 L, 83 hits; read in 2 slices)
   - `docs/architecture/adr/AD-01-*.md` through `docs/architecture/adr/AD-13-*.md` (13 files)
3. **Batch 3 — `AD-15` through `AD-24` (10 files):**
   - `docs/architecture/adr/AD-15-*.md` through `docs/architecture/adr/AD-24-*.md` (10 files)

## Translation Rules

- Translate in-place with zero `.md` renames (`faq-architecture-modele-metier.md`, `AD-01..24-*.md` unchanged).
- Preserve `AD-NN` IDs, `[ADOPTED]` tags, `Binds` / `Prevents` / `Rule` sections, LaTeX math, Mermaid node IDs/syntax, relative links, and technical identifiers.
- Translate Mermaid quoted labels and `#` comments inside bash/shell/text/untagged fences checked by `--strict`.

## Verification

- `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/architecture` -> `0` hits
- `.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` -> `"ok": true`, `"total_findings": 0`
- `.venv/bin/pytest tests/unit/test_help_orcia_docs_workflow_count.py -q` -> pass
- `pnpm site:check` -> pass
- Relative Markdown links inside `docs/architecture/**/*.md` resolve to existing files.
