---
title: 'Archive v6 Root Epics Research and E2E'
type: chore
ticket: '7'
created: '2026-12-12'
status: done
baseline_revision: '92e21386aa2191069a25e821ee9b1f0c89557122'  # pragma: allowlist secret
route: full
route_source: pinned
risk: low
review: quick
review_source: native-plan-execute
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - docs/implementation-artifacts/archive-v6/sprint-change-proposal-2026-10-27.md
  - docs/implementation-artifacts/archive-v6/epics/00-requirements-inventory.md
  - scripts/check_markdown_english.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-10, INV-2, INV-4, INV-5, OKR-3

**Problem:** Under `docs/implementation-artifacts/archive-v6/`, 109/150 `.md` files (`13,556` L, `7,075` strict hits) retain French prose, including 21 UTF-8 `spec-*.md` files skipped by `scripts/check_markdown_english.py` due to git path quoting.

**Approach:** Pass `-c core.quotepath=false` in `_git_ls_markdown()` (+ unit test), then translate all 109 FR `.md` files in-place across 7 Q-08 waves (`<= 25` files/wave), leaving 41 EN `.md` and 3 non-`.md` files untouched.

## Boundaries & Constraints

**Always:** `INV-2` (in-place, zero renames, keep dates & `E1..E35`/`FR-xx`/`AD-NN`/`CAP-xxx`/`UJ-xx`/`REQ-xx`); `INV-4` (keep code/CLI, endpoints, SQL/TS/Py symbols, Mermaid IDs, links; backtick FR UI quotes); `INV-5` (7 waves `<= 25` files/wave, `--strict` check + rotation/wave). Python `<= 400` L, ASCII-English.

**Never:** Edit `.yaml`/`.json`, `docs/help/fr/**`, `packs/sdlc/help/fr/**`, `docs/implementation-artifacts/tech-lead-reports/README.md`, `packs/`, `specs/`, `docs/implementation-artifacts/tech-lead-reports/`, or active BMAD docs.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output | Error |
|---|---|---|---|---|
| REQ-10 | UTF-8 paths | `spec-1-1-amorçage-...md` | Scans all 150 `.md` files | Unquoted paths resolve |
| REQ-10 | Clean archive | `--strict --path docs/implementation-artifacts/archive-v6` | `0` hits / `150` files, exit `0` | Hit exits `1` |
| INV-2 | Links/names | `git diff --name-status` | Only `M` (`0` `R`/`D`/`A`) | Rename fails |
| INV-4 | FR UI quotes | Single-hit EN docs | FR text in backticks | Strict `0` hits |
| INV-5 | Q-08 waves | 19, 25, 13, 14, 12, 16, 10 files | Each `<= 25` passes `--strict` | Fails if > 0 |

</frozen-after-approval>

## Code Map

- `.agent_check/tmp/scout_pack-story-archive-v6-root-epics-research-and-e2e.md` -- Scout pack.
- `scripts/check_markdown_english.py` -- Pass `"-c", "core.quotepath=false"` in `_git_ls_markdown()` (L116–L120; 351 L).
- `tests/unit/tooling/test_check_markdown_english.py` -- UTF-8 filename L1a test (201 L).
- `docs/implementation-artifacts/archive-v6/` -- 109 FR `.md` files (root 57, epics 26, e2e 16, research 9, reviews 1); 41 EN `.md` untouched.
- `tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py` & `tests/unit/tooling/test_generate_capabilities_index.py` -- Regression tests.

## Tasks & Acceptance

**Execution:**
- [x] **Wave 1 (Audit fix + 19 root, 1,948 L):** Fix `_git_ls_markdown()`, add unit test, translate 10 root context/brief/retro/validation + 9 `spec-1-*`/`spec-2-*` files (`REQ-10`, `INV-2`, `INV-4`, `INV-5`).
- [x] **Wave 2 (25 root specs, 1,386 L):** Translate `spec-3-*` (12), `spec-4-*` (5), `spec-5-*` (4), `spec-6-*` (4).
- [x] **Wave 3 (13 root spec-8 + SCPs, 1,941 L):** Translate `spec-8-*` (6) + 7 FR `sprint-change-proposal-*.md` (backtick FR UI quotes in Epic 28/30 SCPs).
- [x] **Wave 4 (14 epics, 1,506 L):** Translate `00-requirements-inventory.md`, `epic-01.md`..`epic-13.md`.
- [x] **Wave 5 (12 epics, 1,503 L):** Translate `epic-14.md`..`epic-25.md`.
- [x] **Wave 6 (16 E2E docs, 2,678 L):** Translate 4 files each in `e2e-campaign-epic-21`..`24`.
- [x] **Wave 7 (10 research/review, 2,573 L):** Translate 7 FR files in `docs/implementation-artifacts/archive-v6/research/` (backtick quote in `wip-ux-space-selection-and-assistant-analysis-2026-11-28.md`), `brief.md` + `research.md`, and `validation-report-2026-10-27.md`.

**Acceptance Criteria:**
- REQ-10: WHEN `check_markdown_english.py --strict --path docs/implementation-artifacts/archive-v6` runs, it scans `150` files and exits `0`.
- INV-2 & INV-4: WHEN checking `git diff --name-status` vs `baseline_revision`, `0` renames/deletes occur, IDs/code/Mermaid/links hold, and unit tests pass.
- INV-5: WHEN executing Story 7, all 7 waves stay `<= 25` files, pass `--strict`, and log in `## Implementation Notes`.

## Implementation Notes

- **Wave 1 (21 files: audit fix + unit test + 19 root archive-v6 files):** Fixed `_git_ls_markdown()` (`-c core.quotepath=false`), added `test_git_ls_markdown_discovers_utf8_accented_filenames`, and translated all 19 Wave 1 files in-place (`0/19` strict hits, `22` pytest passed, ruff/mypy clean, `19` `M` entries only).
- **Waves 2–7 (90 files across 8 parallel subagent slices):** Translated `spec-3..6` (25 files), `spec-8` + SCPs (13 files, including `sprint-change-proposal-2026-10-27.md` and backticked FR UI labels in Epic 28/30 SCPs), `epics/00..13` (14 files), `epics/14..25` (12 files), `e2e-campaign-epic-21..24` (16 files), and `research/` + `reviews/` (10 files, including `rework-from-exemple-2026-10-30.md` and backticked fallback quote in `wip-ux-space-selection-and-assistant-analysis-2026-11-28.md`).
- **Archive-wide verification:** `check_markdown_english.py --strict --path docs/implementation-artifacts/archive-v6` exited `0` (`0` hits / `150` files); `git diff --name-status ff89f6fa -- docs/implementation-artifacts/archive-v6` confirmed `109` `M`-only entries (`0` renames/deletes/adds); `pytest` (`22` passed), `ruff`, `mypy --strict`, and YAML frontmatter validation all passed.

## Plan Change Log

## Review Triage Log

- **quick lens (`flash`):** `PASS` (0 blocking findings; 1 minor info note on `baseline_revision` referencing `92e21386` while Story 7 delta checks against `ff89f6fa`). Verified `-c core.quotepath=false` + UTF-8 unit test, `ruff`/`mypy --strict` clean, `<frozen-after-approval>` intact, and 6 sampled `archive-v6/` translations clean.

## Design Notes

- **7 waves / 109 files vs 6 / 93:** `-c core.quotepath=false` adds 21 UTF-8 `spec-*.md` (`1,427` L) + 3 EN docs; 7 waves (`19, 25, 13, 14, 12, 16, 10`) keep `INV-5`.
- **Stage-diff:** `docs/implementation-artifacts/archive-v6/**` is in `diff_excludes`; `stage-diff` covers script/test diffs, `--strict` + `git diff --name-status` verify archive.

## Verification

**Commands:**
- `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/implementation-artifacts/archive-v6` (`0` hits / `150` files)
- `.venv/bin/pytest tests/unit/tooling/test_check_markdown_english.py tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py tests/unit/tooling/test_generate_capabilities_index.py --no-cov -q`
- `.venv/bin/ruff check scripts/check_markdown_english.py tests/unit/tooling/test_check_markdown_english.py`
- `.venv/bin/mypy --strict scripts/check_markdown_english.py tests/unit/tooling/test_check_markdown_english.py`
- `git diff --name-status 92e21386aa2191069a25e821ee9b1f0c89557122 -- docs/implementation-artifacts/archive-v6` (`M` only)
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev 92e21386aa2191069a25e821ee9b1f0c89557122`

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Modify | `tests/unit/tooling/test_check_markdown_english.py` | Test `-c core.quotepath=false` on UTF-8 paths; run hygiene/link guards. |
| **L1b — TS/Vitest** | N/A | — | N/A: no TS. |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no DB/Redis/S3. |
| **L3 — Contract** | N/A | — | N/A: no API/schema. |
| **L4 — Evals ($0)** | N/A | — | N/A: no LLM evals. |
| **Security/Red-Team** | N/A | — | N/A: no security. |
| **L5 — Playwright E2E** | N/A | — | N/A: no UI/E2E. |
