---
title: 'Guardrails, Search, and Scope Archive Exclusions'
type: chore
ticket: '1'
created: '2026-12-10'
status: built
baseline_revision: '21a2aa50e8031ca20863d043308f1c168f9b078b'  # pragma: allowlist secret
route: full
route_source: pinned
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad/custom/eng-guardrails.toml
  - .rgignore
  - scripts/agent_check_lib/token_parser.py
  - scripts/scout_pack.py
  - scripts/preflight_story_scope.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, INV-1, INV-4, OKR-1, OKR-3

**Problem:** Cold archive trees (`docs/implementation-artifacts/archive-v6/` and `docs/implementation-artifacts/bmad/archive/`) are not yet excluded from diff staging, repository search, `R-READ-02` transcript telemetry, preflight scope counting, or scout-pack target resolution. Bulk moves in Stories 2–4 would pollute diffs, searches, and scope gates without these guards.

**Approach:** Add the two archive directory patterns to `_bmad/custom/eng-guardrails.toml` and `.rgignore`, flag `archive-v6/` full-reads in `token_parser.py`, and filter `cfg.diff_excludes` paths via a shared helper in `guardrails_config.py` consumed by `preflight_story_scope.py` and `scout_pack.py`.

## Boundaries & Constraints

**Always:** `INV-1` (Zero CI and Governance Regression: all static/unit gates pass with zero broken references); `INV-4` (Bounded Story Sizing and Staged Hygiene: keep lot within ceiling and leave unrelated staged UX deletions untouched); preserve existing `diff_excludes` behavior on source/test files and `PLANNING_ARTIFACT_EXCLUDES` opt-out (`--include-planning-artifacts`); keep all modified files `<= 400` lines (`R-CORE-11`) and Python 3.12 compatible.

**Never:** Relocate architecture files or rewrite active paths (Story `2`); move/archive v6 artifacts, retire `sprint-status.yaml`, or archive closed v7 epics (Story `3`); split TLRs or edit `sync_site_catalog.py` (Story `4`); touch `scripts/agent_search.py` `BUILTIN_EXCLUDES` unnecessarily; track gitignored `_bmad/custom/config.user.toml`; push to remote.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | `stage-diff` skips archive files | Tracked & untracked files in `docs/implementation-artifacts/archive-v6/` and `bmad/archive/` | Both omitted from staged diff even with `--include-planning-artifacts`; source changes kept | No error expected |
| REQ-01 | `agent_search.py` skips archive dirs | Repo `.rgignore` loaded; matching token in `archive-v6/` and `bmad/archive/` + active file | Only active file hits returned; direct `--path` into either archive dir returns `[]` | No error expected |
| REQ-02 | `R-READ-02` flags `archive-v6/` full-read | Unbounded `read_file` on `docs/implementation-artifacts/archive-v6/...` or `tech-lead-reports/archive-v6/...` | `r_read_02_full_read_count` increments by 1; `generated_full_read_count` stays `0`; bounded reads unaffected | No error expected |
| REQ-03 | Preflight filters excluded archive paths | Story markdown or `--impact-files`/`--impact-json` citing `docs/implementation-artifacts/archive-v6/...` or `bmad/archive/...` | Excluded paths omitted from `estimated_files` and `missing_paths`; non-excluded missing paths still fail | Non-excluded missing/oversize still exit `1` |
| REQ-03 | Scout pack filters excluded targets | `--story` or `--targets` listing active files plus excluded archive paths | Archive paths omitted from Markdown `Targets` count, symbol list, and CLI `target(s)` count | Invalid/missing `--story` still exits `2` |
| INV-1 | Prefix-collision safety | Path `docs/implementation-artifacts/archive-v60/doc.md` vs exclude `docs/implementation-artifacts/archive-v6/**` | Not excluded (segment boundary enforced) | No error expected |

</frozen-after-approval>

## Code Map

- `_bmad/custom/eng-guardrails.toml` (L10-L17) -- `diff_excludes` list loaded by `load_guardrails_config()`; consumed automatically by `scripts/agent_check_lib/stage_diff.py` (`build_exclude_pathspecs`) and `scripts/ai_lint.py`.
- `.rgignore` (L1-L17) -- loaded by `scripts/agent_search.py:load_ignore_patterns` (L52-L61); `_is_excluded` (L64-L88) already prunes multi-segment trailing-slash directory patterns.
- `scripts/agent_check_lib/guardrails_config.py` (208 L; L171-L208) -- guardrails loader already imported by both `preflight_story_scope.py` and `scout_pack.py`; add `is_diff_excluded(path, excludes)` here to avoid duplicating glob logic and keep `scout_pack.py <= 400` L.
- `scripts/agent_check_lib/token_parser.py` (392 L; L32-L38, L326) -- `R_READ_02_PATH_RE` checked when `is_full` is True; add `archive-v6/|`.
- `scripts/preflight_story_scope.py` (229 L; L147-L191) -- `evaluate_story_scope()` loads config (`L162`), extracts `spec_paths`/`required` (`L166`), merges `impact_json`/`impact_files` (`L168-L176`); filter `diff_excludes` across `spec_paths`, `required`, and `merged`.
- `scripts/scout_pack.py` (395 L; L191-L245, L348-L391) -- `build_scout_pack()` and `main()` both need `is_diff_excluded` filtering so Markdown `Targets` and CLI `target(s)` counts stay identical.
- Canonical unit tests (extend in place, keep each `<= 400` L): `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` (397 L), `tests/unit/tooling/test_agent_search.py` (108 L), `tests/unit/tooling/test_agent_token_report.py` (393 L), `tests/unit/tooling/test_preflight_and_governance_lint.py` (316 L), `tests/unit/tooling/test_scout_pack.py` (302 L).

## Tasks & Acceptance

**Execution:**
- [x] `_bmad/custom/eng-guardrails.toml` -- append `"docs/implementation-artifacts/archive-v6/**"` and `"docs/implementation-artifacts/bmad/archive/**"` to `diff_excludes` -- satisfies REQ-01 for `stage-diff` and downstream guardrails consumers.
- [x] `.rgignore` -- append `docs/implementation-artifacts/archive-v6/` and `docs/implementation-artifacts/bmad/archive/` -- satisfies REQ-01 for `agent_search.py` and ripgrep without touching `BUILTIN_EXCLUDES`.
- [x] `scripts/agent_check_lib/token_parser.py` -- add `archive-v6/|` to `R_READ_02_PATH_RE` (L32-L38) -- satisfies REQ-02 for root and nested (`tech-lead-reports/archive-v6/`) full-read telemetry.
- [x] `scripts/agent_check_lib/guardrails_config.py` -- add `is_diff_excluded(path: str, excludes: Iterable[str]) -> bool` using `normalize_rel_posix_path` and `fnmatch.fnmatchcase` (Python 3.12 safe) with segment-safe `/**`, `/*`, `/` prefix handling -- shared DRY matcher for REQ-03.
- [x] `scripts/preflight_story_scope.py` -- filter `spec_paths`, `required`, and merged `impact_json`/`impact_files` through `is_diff_excluded(..., cfg.diff_excludes)` in `evaluate_story_scope()` -- satisfies REQ-03 scope counting and existence checks.
- [x] `scripts/scout_pack.py` -- filter `targets` through `is_diff_excluded(..., cfg.diff_excludes)` in both `build_scout_pack()` and `main()` (before computing `len(targets)` in CLI output) -- satisfies REQ-03 target filtering.
- [x] `tests/unit/tooling/{test_stage_diff_and_bmad_overrides,test_agent_search,test_agent_token_report,test_preflight_and_governance_lint,test_scout_pack}.py` -- extend canonical matrices for all I/O Matrix rows and prefix-collision safety while keeping every file `<= 400` L -- proves REQ-01..03 and INV-1.

**Acceptance Criteria:**
- REQ-01: WHEN `agent_check.py stage-diff` or `agent_search.py` runs, tracked/untracked files under `docs/implementation-artifacts/archive-v6/` and `docs/implementation-artifacts/bmad/archive/` shall be excluded while active files and `--include-planning-artifacts` opt-out remain intact.
- REQ-02: WHEN `token_parser.py` parses an unbounded `read_file` targeting any `archive-v6/` path, `r_read_02_full_read_count` shall increment while `generated_full_read_count` remains unchanged.
- REQ-03: WHEN `preflight_story_scope.py` or `scout_pack.py` receives paths matching `cfg.diff_excludes`, those paths shall be excluded from `estimated_files`, `missing_paths`, and scout targets.
- INV-1 / INV-4: WHEN `scripts/agent_check.py static` and targeted tooling pytest suites run after edits, all checks shall exit `0` with zero unrelated file changes.

## Implementation Notes

- Implemented via `bmad-dev-worker` (`flash`) across the 11 planned files (all `<= 399` L).
- Added `# pragma: allowlist secret` on frontmatter `baseline_revision` (matching existing ORCIA plan files) so `detect-secrets` inside `agent_check.py static` passes (`12/12` gates).
- Verified `gate --profile post-worker` (`6/6` checks), targeted tooling `pytest` (`98` passed), `agent_check.py impact` (`30` py), and `agent_check.py static` (`12` gates).
- Applied stateless `bmad-fixer-worker` single-suffix patch to `is_diff_excluded` (`guardrails_config.py` + `test_preflight_and_governance_lint.py`); `gate --profile post-fixer` (`6/6`), `pytest` (`98` passed), and `agent_check.py static` (`12` gates) all passed.

## Plan Change Log

## Review Triage Log

- **Pass 1 (`quick`, `flash`)**: `0` high / `0` medium / `1` low / `1` false / `0` maybe-false:
  - `low` (`patch`): `scripts/agent_check_lib/guardrails_config.py` chained `.removesuffix("/**").removesuffix("/*")` strips both suffixes on `/*/**` patterns (e.g., `docs/*/**` → `docs`). Fix with single-suffix slice (`pat[:-3]` / `pat[:-2]` / `pat`) + unit test assertions.
  - `false` (`rejected`): bare directory match `fnmatchcase(norm, prefix)` for glob `/*` patterns (e.g., `packages/ui/dist` against `packages/*/dist/*`) is intentional parity with non-glob directory exclusion (`norm == prefix`).

## Design Notes

- **Shared matcher in `guardrails_config.py`**: Both `preflight_story_scope.py` and `scout_pack.py` already import `load_guardrails_config`, and `guardrails_config.py` importing `normalize_rel_posix_path` from `scripts.agent_check_lib.changes` (stdlib-only) introduces no cycle. Placing `is_diff_excluded` there keeps `scout_pack.py` (`395` L) under the `400` L ceiling.
- **Python 3.12 compatibility**: Environment runs Python `3.12.3` (`PurePosixPath.full_match` does not exist). Match trailing `/**`, `/*`, and `/` by stripping the suffix to `prefix` and checking `norm.rstrip("/") == prefix or norm.startswith(f"{prefix}/")`; fall back to exact match, directory prefix, or `fnmatch.fnmatchcase(norm, pat)`.
- **Line-ceiling discipline on near-400 L test files**: Extend `test_agent_token_report.py` (`393` L) by adding 2 parametrize tuples to `test_token_parser_counts_r_read_02_full_reads` (`395` L). Extend `test_stage_diff_and_bmad_overrides.py` (`397` L) compactly inside `_seed_stage_diff_repo` + real config check (or trim redundant blank lines) to stay `<= 400` L.

## Verification

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_agent_search.py tests/unit/tooling/test_agent_token_report.py tests/unit/tooling/test_preflight_and_governance_lint.py tests/unit/tooling/test_scout_pack.py --no-cov -q` -- expected: exit `0`, all tests pass.
- `.venv/bin/python scripts/agent_check.py static` -- expected: exit `0` (ruff, mypy --strict, lint-imports, governance & rules lint).

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/tooling/{test_stage_diff_and_bmad_overrides,test_agent_search,test_agent_token_report,test_preflight_and_governance_lint,test_scout_pack}.py` | Covers REQ-01 (`stage-diff` + `.rgignore`/`agent_search`), REQ-02 (`R_READ_02_PATH_RE`), REQ-03 (`preflight_story_scope` + `scout_pack` + `is_diff_excluded` prefix/suffix boundaries); zero new test files; `diff-cover >= 80%`. |
| **L1b — TS/Vitest** | N/A | — | N/A: dev tooling and guardrails config only; no TypeScript/frontend code touched. |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no database, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector schema changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: deterministic tooling behavior verified in L1a unit tests. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, SSRF, or runtime security boundary changes. |
| **L5 — Playwright E2E** | N/A | — | N/A: no web UI or E2E spec changes. |
