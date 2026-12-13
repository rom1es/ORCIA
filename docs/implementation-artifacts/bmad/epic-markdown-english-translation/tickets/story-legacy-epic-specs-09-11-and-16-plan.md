---
story: story-legacy-epic-specs-09-11-and-16
ticket: 6
epic: epic-markdown-english-translation
status: done
risk: low
covers: [REQ-09]
invariants: [INV-2, INV-4, INV-5]
baseline_revision: "f818aa0529f640090129a56ab6245e14b84f8c20" # pragma: allowlist secret
---

# Plan — Story 6: Legacy Epic Specs 09, 11, and 16

## Intent & Context
Translate all 13 legacy specification files (1,930 lines) under `specs/` into idiomatic technical English in-place (`REQ-09`, `OKR-2`). Docs-only story; exempt from TLR per `[R-CORE-11]`.
- Scout inventory: [scout_pack-story-legacy-epic-specs-09-11-and-16.md](../../../../.agent_check/tmp/scout_pack-story-legacy-epic-specs-09-11-and-16.md)
- Zero code/test references to `specs/epic-*` found via `scripts/agent_search.py`.

## Code Map (In-Place Targets)
- `specs/epic-09-process-studio/` (5 files, 997 L): `00-epic-brief-and-stories.md`, `01-ux-ascii-wireframes.md`, `02-backend-architecture-and-schemas.md`, `03-antigravity-tasks-breakdown.md`, `04-antigravity-master-prompt.md`
- `specs/epic-11-reflexive-agent-harness/` (4 files, 707 L): `00-prd-and-stories-invest.md`, `01-ux-ascii-wireframes.md`, `02-backend-architecture-and-schemas.md`, `03-antigravity-tasks-breakdown.md`
- `specs/epic-16-reflexive-agent-harness/` (4 files, 226 L): `00-prd-and-stories-invest.md`, `01-ux-ascii-wireframes.md`, `02-backend-architecture-and-schemas.md`, `03-antigravity-tasks-breakdown.md`

## Guardrails (`INV-2`, `INV-4`, `INV-5`)
- Preserve filenames, links, IDs (`EPIC-*`, `Story *`, `CA-*`, `ADR-*`, `US-*`), schema/code identifiers, API routes, CLI commands, and ASCII wireframe box alignment.
- Translate natural-language prose, frontmatter titles, Mermaid quoted labels, `#` comments, code comments, and UI labels inside ASCII wireframes; replace `\text{ Ko}` with `\text{ KB}`.

## Verification
- `.venv/bin/python scripts/check_markdown_english.py --strict --path specs` -> `OK: 0 French prose hits across 13 scanned file(s)`
- `.venv/bin/python scripts/lint_spine.py` -> exits `0`
- `quick` flash review lens on `.agent_check/tmp/` staged diff (`--base f818aa0529f640090129a56ab6245e14b84f8c20`)

### AD-17 Test Delta
- `L1a` Unit / `L2` Integration / `L3` E2E / `Security` / `diff-cover` / `mutmut`: `N/A` (docs-only Markdown translation; zero code or runtime test references to `specs/epic-*`).
- Deterministic doc checks: `scripts/check_markdown_english.py --strict --path specs` (`0` hits) and `scripts/lint_spine.py` (`exit 0`).
