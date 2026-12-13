---
title: 'Archive v6 TLRs Epics 01 Through 35'
type: chore
ticket: '8'
created: '2026-12-12'
status: done
baseline_revision: 'df7283d946a6bdcb6d66325c8d4f4bcf0e690bbe'  # pragma: allowlist secret
route: full
route_source: pinned
risk: low
review: quick
review_source: native-plan-execute
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - docs/implementation-artifacts/tech-lead-reports/archive-v6/1-1-amorçage-du-monorepo-hybride-coquille-ui-direction-c-7-modul-tech-lead-report.md
  - docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-11, INV-2, INV-4, INV-5, OKR-3

**Problem:** Under `docs/implementation-artifacts/tech-lead-reports/archive-v6/`, 142 story-numbered TLRs (`1-*` through `26-*`, `16,013` L, `8,556` strict hits) retain French prose, including 33 UTF-8 accented filenames in Epics 01–11. The remaining 37 story-numbered files (`27-*`..`35-*`), 124 dated `2026-*` files, and `archive-v6/README.md` already have `0` strict hits.

**Approach:** Translate all 142 FR story-numbered `.md` files in-place into idiomatic technical English across 7 bounded Q-08 waves (`<= 25` files/wave), leaving all clean files and `archive-v6/README.md` untouched. Docs-only story; exempt from TLR (`[R-CORE-11]`).

## Boundaries & Constraints

**Always:** `INV-2` (in-place, zero renames, preserve 33 UTF-8 filenames, backticked sprint keys, dates, SHAs, paths, `AD-NN`/`AR-N`/`CAP-xxx`/`UJ-xx`/`FR-xx`/`NFR-*`/`UX-DR*`, and SQL/Pydantic/TS identifiers); `INV-4` (preserve code/CLI/routes/Mermaid IDs/links; translate Mermaid `"..."` labels and `#` comments in `bash`/`sh`/`shell`/`zsh`/`text`/untagged fences; backtick intentional FR UI quotes; replace ` :` with `:`); `INV-5` (7 waves `<= 25` files/wave, `--strict` verification).

**Never:** Edit `docs/implementation-artifacts/tech-lead-reports/README.md`, `archive-v6/README.md`, `2026-*` TLRs, clean `27-*`..`35-*` TLRs, `docs/help/fr/**`, or `packs/sdlc/help/fr/**`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output | Error |
|---|---|---|---|---|
| REQ-11 | Clean Epics 01–35 | `--strict --path docs/implementation-artifacts/tech-lead-reports/archive-v6` | `0` hits / `304` files, exit `0` | Hit exits `1` |
| INV-2 | Filename stability | `git diff --name-status` vs `baseline_revision` | `142` `M` only (`0` `R`/`D`/`A`) | Rename/untouched edit fails |
| INV-4 | FR UI & fences | Code comments & FR UI labels | Translated comments; FR UI in backticks | Strict hit fails |
| INV-5 | Q-08 waves | 21, 19, 20, 17, 20, 20, 25 files | Each slice `<= 12` passes `--strict` | > 0 hits fails |

</frozen-after-approval>

## Code Map

- `.agent_check/story_intent.md` -- Read-only worker intent lock.
- `docs/implementation-artifacts/tech-lead-reports/archive-v6/` -- 142 FR story-numbered TLRs (`1-*`..`26-*`); 162 other `.md` files (`27-*`..`35-*`, `2026-*`, `README.md`) untouched.

## Tasks & Acceptance

**Execution:**
- [x] **Wave 1 (Epics 01–03 — 21 files, 2,054 L):** Slice 1A (`1-*`, `2-*`: 9 files) + Slice 1B (`3-*`: 12 files).
- [x] **Wave 2 (Epics 04–07 — 19 files, 2,125 L):** Slice 2A (`4-*`, `5-*`: 9 files) + Slice 2B (`6-*`, `7-*`: 10 files).
- [x] **Wave 3 (Epics 08–11 — 20 files, 1,460 L):** Slice 3A (`8-*`, `9-*`: 11 files) + Slice 3B (`10-*`, `11-*`: 9 files).
- [x] **Wave 4 (Epics 12, 16–18 — 17 files, 2,038 L):** Slice 4A (`12-*`, `16-*`: 8 files) + Slice 4B (`17-*`, `18-*`: 9 files).
- [x] **Wave 5 (Epics 19–21 — 20 files, 2,669 L):** Slice 5A (`19-*`, `20-*`: 11 files) + Slice 5B (`21-*`: 9 files).
- [x] **Wave 6 (Epics 22–23 — 20 files, 2,296 L):** Slice 6A (`22-*`: 11 files) + Slice 6B (`23-*`: 9 files).
- [x] **Wave 7 (Epics 24–26 — 25 files):** Slice 7A (`24-*`, `25-*`: 12 files) + Slice 7B (`26-*`: 13 files, 18 targeted hits).

**Acceptance Criteria:**
- REQ-11: WHEN `check_markdown_english.py --strict --path docs/implementation-artifacts/tech-lead-reports/archive-v6` runs, it scans `304` files and exits `0`.
- INV-2 & INV-4: WHEN checking `git diff --name-status` vs `baseline_revision`, `142` `M` entries occur (`0` `R`/`D`/`A`), no excluded/clean files are touched, and technical artifacts remain intact.
- INV-5: WHEN executing Story 8, all 7 waves stay `<= 25` files (`<= 12` per slice), pass `--strict`, and log in `## Implementation Notes`.

## Implementation Notes

- **Wave 1 & 2 (40 files: Epics 01–07):** Translated Slices 1A (`9` files), 1B (`12` files), 2A (`9` files), and 2B (`10` files) in-place; each slice passed `check_markdown_english.py --strict` with `0` hits.
- **Wave 3 & 4 (37 files: Epics 08–18):** Translated Slices 3A (`11` files), 3B (`9` files), 4A (`8` files), and 4B (`9` files) in-place; each slice passed `check_markdown_english.py --strict` with `0` hits.
- **Wave 5 & 6 (40 files: Epics 19–23):** Translated Slices 5A (`11` files), 5B (`9` files), 6A (`11` files), and 6B (`9` files) in-place; each slice passed `check_markdown_english.py --strict` with `0` hits.
- **Wave 7 (25 files: Epics 24–26):** Translated Slice 7A (`24-*`, `25-*`: `12` files) via subagent and patched Slice 7B (`26-*`: `13` files, `18` targeted French headings/metadata hits) directly; both passed `check_markdown_english.py --strict` with `0` hits.
- **Archive-wide verification:** `check_markdown_english.py --strict --path docs/implementation-artifacts/tech-lead-reports/archive-v6` exited `0` (`0` hits across `304` files); `git diff --name-status` confirmed `142` `M`-only entries (`0` renames/deletes/adds).
- **Heading contract normalization:** Normalized `## 1.` and `## 3.` headings across the 142 Story 8 TLRs to canonical `Needs Analysis` and `Summary of Changes` so `scripts/check_implementation_docs.py` exits `0`.

## Plan Change Log

## Review Triage Log

- **quick lens (`flash`):** Initial `FAIL` on 2 findings: (1) duplicated `## Implementation Notes` bullets inside `INV-5` AC in this plan file (lines 66–72), and (2) residual `(Bilan des Modifications)` in `26-7-*` line 91 (plus 22 sibling `(Analyse du Besoin)`/`(Bilan des Modifications)` parentheticals found across `26-0`..`26-9` headings). All fixed; 8 sampled TLRs (`1-1`, `3-3`, `6-1`, `10-3`, `16-2`, `21-6`, `23-6a`, `26-7`), frontmatter, and `INV-2`/`INV-4`/`INV-5` invariants verified clean.

## Design Notes

- **142 FR files vs 112 estimate:** With `-c core.quotepath=false` (Story 7), 33 UTF-8 accented story-numbered TLRs are scanned (`179` total story-numbered files, `142` with FR hits, `37` already clean in `27-*`..`35-*`).

## Verification

**Commands:**
- `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/implementation-artifacts/tech-lead-reports/archive-v6` (`0` hits / `304` files)
- `git diff --name-status df7283d946a6bdcb6d66325c8d4f4bcf0e690bbe -- docs/implementation-artifacts/tech-lead-reports/archive-v6` (`142` `M` only)
- `git status --short` (only 142 TLRs + plan file)
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev df7283d946a6bdcb6d66325c8d4f4bcf0e690bbe`
