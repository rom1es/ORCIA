---
title: 'Active BMAD TLR Cleanup and Final Zero-French Gate'
type: chore
ticket: '10'
created: '2026-12-13'
status: done # draft | ready-for-dev | in-progress | in-review | built | done | blocked | dropped
baseline_revision: 'c5590cd6cf6fd1794151b3d907400f10244b63d9'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - docs/implementation-artifacts/bmad/backlog/story-ai-models-edit-tier-effort-primary-model-and-labels.md
  - docs/implementation-artifacts/tech-lead-reports/README.md
  - scripts/lint_spine.py
  - scripts/agent_check.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-14, REQ-15, INV-1, INV-2, INV-3, INV-4, INV-5, OKR-4

**Problem:** Residual French capability table rows remain in 7 active Tech Lead Reports (`docs/implementation-artifacts/tech-lead-reports/`), and `scripts/check_markdown_english.py` flags two false positives (nested multi-backtick inline code spans and English plural loanword `clichés`) while stripping leading dots on dot-prefixed directories like `.agents/`.

**Approach:** Fix multi-backtick inline code stripping, add `clichés` to `_EN_LOANWORDS`, and preserve dot-prefixed directory names via `_strip_leading_rel_prefix` in `scripts/check_markdown_english.py` with TDD unit coverage; replace all stale French `CAP-*` table rows in the 7 active TLRs with canonical English titles from `docs/product/capabilities-index.md` without modifying `tech-lead-reports/README.md` or any i18n assets; then run the repo-wide strict zero-French gate and full static/site/spine verification.

## Boundaries & Constraints

**Always:** `INV-1` (zero modifications to `docs/help/fr/*.md`, `packs/sdlc/help/fr/spaces-sources.md`, `apps/web/src/i18n/**`, or intentional FR UI quote literals); `INV-2` (zero `.md` renames, preserve `CAP-xxx` / `UJ-xx` / `AD-NN` IDs); `INV-3` (never edit `docs/implementation-artifacts/tech-lead-reports/README.md`; keep `pnpm site:check` and `scripts/lint_spine.py` green); `INV-4` (preserve markdown table structure, links, and code blocks); `INV-5` (verify with `scripts/check_markdown_english.py --strict`); keep Python files `<= 400` L with pure ASCII-English comments/docstrings.

**Never:** Run `agent_check.py close-story` or touch `docs/implementation-artifacts/tech-lead-reports/README.md`; modify archived v6 files already translated in Stories 7–9; push to remote.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-14 | Multi-backtick inline code & plural loanword | `` `` `"Niveau de modèle"` `` `` and `clichés` in prose | Stripped/allowlisted with `0` French hits | Real French outside backticks still flagged |
| REQ-14 | Dot-prefixed relative paths | `.agents/skills/doc.md`, `./.agents/doc.md` | Normalized with leading `.` intact (`.agents/...`) | `./` and `/` trimmed cleanly without stripping `.` |
| REQ-14 | Active TLR capability tables | 7 active TLRs with stale French `CAP-*` rows | Updated to canonical English `capabilities-index.md` titles | `tech-lead-reports/README.md` untouched |
| REQ-15 | Final repo-wide zero-French & static gates | All tracked `.md` files (incl. Story 10 plan) | `--strict` reports `0` hits; i18n zero-diff, `site:check`, `lint_spine.py`, `gate --profile pre-merge` pass | Any non-zero exit fails closure |

</frozen-after-approval>

## Code Map

- `scripts/check_markdown_english.py` -- Updated `_INLINE_CODE_RE` for multi-backtick spans, added `clichés` to `_EN_LOANWORDS`, and added `_strip_leading_rel_prefix` for `normalize_rel_path` and `is_excluded_path` (359 L).
- `tests/unit/tooling/test_check_markdown_english.py` -- Added TDD assertions for multi-backtick spans, `clichés`, and dot-prefixed directory normalization (239 L).
- `docs/implementation-artifacts/tech-lead-reports/2026-12-05-story-6-*.md` -- Synced 8 capability rows (`CAP-033`, `CAP-002`, `CAP-004`, `CAP-020`, `CAP-030`, `CAP-031`, `CAP-032`, `CAP-054`) to canonical English titles.
- `docs/implementation-artifacts/tech-lead-reports/2026-12-06-story-1-*.md` -- Synced 8 capability rows (`CAP-031`, `CAP-033`, `CAP-011`, `CAP-022`, `CAP-030`, `CAP-032`, `CAP-061`, `CAP-069`) to canonical English titles.
- `docs/implementation-artifacts/tech-lead-reports/2026-12-10-story-2-*.md` -- Synced 3 capability rows (`CAP-030`, `CAP-083`, `CAP-140`) to canonical English titles.
- `docs/implementation-artifacts/tech-lead-reports/2026-12-10-story-AD17-01-*.md` -- Synced 2 capability rows (`CAP-030`, `CAP-083`) to canonical English titles.
- `docs/implementation-artifacts/tech-lead-reports/2026-12-10-story-story-guardrails-*.md` -- Synced 2 capability rows (`CAP-030`, `CAP-083`) to canonical English titles.
- `docs/implementation-artifacts/tech-lead-reports/2026-12-11-story-1-*.md` -- Synced 2 capability rows (`CAP-030`, `CAP-083`) to canonical English titles.
- `docs/implementation-artifacts/tech-lead-reports/2026-12-11-story-AD17-04-*.md` -- Synced 8 capability rows (`CAP-052`, `CAP-074`, `CAP-076`, `CAP-083`, `CAP-010`, `CAP-030`, `CAP-051`, `CAP-062`) to canonical English titles.

## Tasks & Acceptance

**Execution:**
- [x] `tests/unit/tooling/test_check_markdown_english.py` -- add failing TDD assertions for nested backticks, `clichés`, and `.agents/` normalization -- satisfies REQ-14.
- [x] `scripts/check_markdown_english.py` -- fix multi-backtick regex, loanword set, and `_strip_leading_rel_prefix` -- satisfies REQ-14 and INV-1..INV-5.
- [x] Active TLRs (`docs/implementation-artifacts/tech-lead-reports/2026-12-*.md`) -- replace 33 stale French `CAP-*` rows across 7 active TLRs with canonical English titles -- satisfies REQ-14 and INV-2/INV-3.
- [x] Final verification -- run `check_markdown_english.py --strict`, protected-file `git diff`, `lint_spine.py`, `pnpm site:check`, and `agent_check.py gate --profile pre-merge` -- satisfies REQ-15.

**Acceptance Criteria:**
- REQ-14: WHEN auditing active `docs/implementation-artifacts/bmad/` and `docs/implementation-artifacts/tech-lead-reports/`, all residual French capability titles are updated to canonical English while leaving `tech-lead-reports/README.md` and intentional FR UI quotes intact.
- REQ-15: WHEN running `scripts/check_markdown_english.py --strict`, it exits `0` across all tracked `.md` files with zero diffs on `docs/help/fr/`, `packs/sdlc/help/fr/`, `apps/web/src/i18n/`, and `tech-lead-reports/README.md`, and `pnpm site:check`, `lint_spine.py`, and `agent_check.py gate --profile pre-merge` pass.

## Implementation Notes

- Extended `tests/unit/tooling/test_check_markdown_english.py` first (verified 3 expected failures) before updating `scripts/check_markdown_english.py` (all 19 cases passing).
- Replaced stale French capability table rows across 7 active TLRs (`2026-12-05` through `2026-12-11`) using exact strings from `docs/product/capabilities-index.md`.

## Plan Change Log

## Review Triage Log

- **Pass 1 (`quick`, `flash`)**: `0` high / `0` medium / `2` low (`_INLINE_CODE_RE` unmatched-backtick guard, `_strip_leading_rel_prefix` `/./` loop order, and `is_excluded_path` `./.agents/` test assertion). Fixed both low items in `scripts/check_markdown_english.py` and `tests/unit/tooling/test_check_markdown_english.py`.

## Design Notes

- Using backreference `` (?<!`)(`+)(.+?)(?<!`)\1(?!`) `` strips multi-backtick inline code spans (such as `` `` `"Niveau de modèle"` `` ``) without matching across separate single-backtick spans or unmatched backtick pairs.
- `_strip_leading_rel_prefix` loops `while norm.startswith(("./", "/"))` instead of `lstrip("./")`, which previously stripped the leading dot from `.agents/...`.

## Verification

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_check_markdown_english.py --no-cov -q` -- expected: 19 passed.
- `.venv/bin/python scripts/check_markdown_english.py --strict` -- expected: `OK: 0 French prose hits`, exit `0`.
- `git diff --name-only main -- docs/help/fr packs/sdlc/help/fr apps/web/src/i18n docs/implementation-artifacts/tech-lead-reports/README.md` -- expected: empty output.
- `git diff --diff-filter=R --name-only main` -- expected: empty output.
- `.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` -- expected: exit `0`, `total_findings == 0`.
- `pnpm site:check` -- expected: exit `0`.
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev c5590cd6cf6fd1794151b3d907400f10244b63d9` -- expected: exit `0`.

### AD-17 Test Delta

- `L1a` unit (`tests/unit/tooling/test_check_markdown_english.py`): +3 test cases (nested double-backtick span, `clichés` loanword, `.agents/` dot-directory path normalization), hermetic `tmp_path` only.
