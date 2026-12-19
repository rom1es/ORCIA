---
title: 'Lot 1: close-story Fail-Fast & TLR Telemetry Hardening'
type: feature
ticket: 'lot1-close-story-failfast-tlr-hardening'
created: '2026-12-19'
status: built
baseline_revision: '89dc7033ce2fc14a0fad71bde2856c0248e192b8' # pragma: allowlist secret
plan_conv_id: '1828a0cc-3598-48aa-a24c-a66336871c5f'
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap]
review_loop_iteration: 1
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`, `INV-5`, `R-CORE-11`, `R-CORE-12`, `AD-17`

**Problem:** `close-story` leaked paths into TLR filenames, printed `ORCIA_TRANSCRIPTS_DIR unset` despite `~/.gemini/antigravity/brain` existing, ran heavy suites before `mypy`/`@orcia/ui`/`@orcia/web` typechecks, bounced at `13/14` on missing `coverage.xml` after bounce-mode `full`, and flaked at `1.01s–1.02s` on tooling tests.

**Approach:** Auto-default transcripts dir and sanitize `--story` slugs, prepend fast `mypy` + impacted TS typechecks and missing-`coverage.xml` recovery in `close-story` (extracting helpers for `<= 400` L/file), and add a scoped `2.5s` cap for `tests.unit.tooling.*` while keeping `1.0s` for core/API unit tests.

## Boundaries & Constraints

**Always:** `INV-5` every touched or new `scripts` file `<= 400` L; `1.0s` cap preserved for non-tooling unit tests; hermetic `L1a` tests; preserve `--allow-partial` and unset-dir `SKIP:` contracts.

**Never:** No API, core, frontend, DB, auth, or sandbox edits; no weakening `1.0s` core/API cap or `diff-cover >= 80%`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input | Expected Output | Error Handling |
|---|---|---|---|---|
| REQ-01 | Unset transcripts env | Brain dir exists | Auto-defaults dir, populates TLR §3.4 | Absent omits flag; `0` matches -> `0 conversations matched` |
| REQ-01 | Path `--story` | Prefixed `story-4-foo-plan.md` | Strips dirs, `.md`, `-plan` -> `story-4-foo` | Empty/`.`/`..` falls back to ticket or stem |
| REQ-02 | Pre-check fail | Py or `@orcia/ui`/`@orcia/web` type error | `ruff`, `mypy`, `ts-typecheck` fail first | Non-zero `< 15s`; skips `budget`/`full` |
| REQ-03 | Missing `coverage.xml` | Py diff + bounce or no XML | Runs `full --no-skip` before `pre-merge` | Recovery failure exits non-zero; 0 Py skips |
| REQ-04 | Tooling vs core cap | Tooling `1.45s`, core `1.02s` | Tooling passes (`<= 2.5s`); core fails | Invalid cap raises `ValueError` |

</frozen-after-approval>

## Code Map

- `scripts/agent_check_lib/token_discovery.py` (`259` L) -- add `default_transcripts_dir()` reused in `resolve_transcripts_dir()`.
- `scripts/tlr_generator_lib/parsers.py` (`365` L), `scripts/tlr_generator_lib/renderer.py` (`394` L), `scripts/generate_story_tlr.py` (`203` L) -- `sanitize_story_slug()`, missing-telemetry auto-collection, `0 conversations matched` label.
- `scripts/agent_check_lib/close_story_helpers.py` (new, to create, `<= 180` L), `scripts/agent_check_lib/close_story.py` (`400` L), `scripts/agent_check.py` (`358` L) -- fast `mypy`/TS pre-checks, transcripts env default, slug sanitization, `coverage.xml`/bounce recovery.
- `scripts/agent_check_lib/budgets.py` (`321` L), `scripts/test_budgets.json` (`30` L) -- validated `max_tooling_unit_test_s` (`2.5s`) for `tests.unit.tooling.*`.

## Tasks & Acceptance

**Execution:**
- [x] `token_discovery.py`: add `default_transcripts_dir()`; honor `--plan` and `ANTIGRAVITY_CONVERSATION_ID` when brain dir exists (`REQ-01`).
- [x] `parsers.py`, `renderer.py`, `generate_story_tlr.py`: add `sanitize_story_slug()`, auto-collect missing telemetry when conv IDs + brain dir exist, refine `0 conversations matched` (`REQ-01`).
- [x] Create `scripts/agent_check_lib/close_story_helpers.py`; update `close_story.py` & `agent_check.py`: prepend touched `mypy` + impacted `ts-typecheck:<pkg>`, default `ORCIA_TRANSCRIPTS_DIR`, sanitize `--story`, recover missing `coverage.xml`/bounce via `full --no-skip` (`REQ-02`, `REQ-03`, `INV-5`).
- [x] `budgets.py` & `test_budgets.json`: add `max_tooling_unit_test_duration_s: 2.5` (`max_tooling_unit_test_s: float | None = None`) for `tests.unit.tooling.*` (`REQ-04`).
- [x] Extend `L1a` tooling unit tests (listed in AD-17) for all I/O matrix cases (`AD-17`).

**Acceptance Criteria:**
- REQ-01: Unset `ORCIA_TRANSCRIPTS_DIR` auto-resolves `~/.gemini/antigravity/brain`; path `--story` yields basename-only TLR slug.
- REQ-02: Python or `@orcia/ui`/`@orcia/web` lint/type errors fail `close-story` before `budget` or `full`.
- REQ-03: Python changes with active `last_failure.json` or missing `coverage.xml` run `full --no-skip` before `pre-merge`.
- REQ-04: `tests.unit.tooling.*` enforces `max(max_unit_test_s, 2.5s)`; non-tooling unit tests strictly enforce `1.0s`.
- INV-5: Every modified or new `scripts` file is `<= 400` L.

## Implementation Notes

- Exec-B verification unblocked two pre-existing environment/isolation issues outside `scripts/`: ran `pnpm install --frozen-lockfile` (`mermaid@13.0.0` missing from stale `node_modules/.pnpm`) and isolated `CODEGRAPH_PROVIDER`, `ORCIA_PASSTHROUGH_MASTER_KEY`, and `ORCIA_LLM_ALLOWED_PRIVATE_HOSTS` in `tests/unit/test_e2e_stack_config.py::test_run_codegraph_indexer_cli_guard_and_serialization` (preventing xdist env leak into `test_decoupled_sidecar_status_and_probe_token_handling`).
- User waived the no-frontend-edits boundary for `apps/web/e2e/35-ad26-phase3-admin-digests-and-mcp-apps.spec.ts` only to migrate its 7 raw `request.*` calls to `typedApiRequest` (`apiGet`/`apiPatch`/`apiPost`/`apiDelete`), unblocking `e2e-openapi-helper-audit.test.ts`.

## Plan Change Log

## Review Triage Log

- **Lenses run (`quick`, `flash`):** `edge-case-hunter` (4 findings), `verification-gap` (3 findings) on `.agent_check/tmp/diff-89dc7033ce2f.diff` + signatures manifest.
- **Fixed (6):**
  - `edge-case-hunter` #1 (`close_story_helpers.py:has_python_diff_vs_base`): fail closed (`return True`) on `OSError`/`ValueError` when `.git` exists so coverage recovery still runs.
  - `edge-case-hunter` #3 (`close_story.py:run_close_story`): assign `sub_env["ORCIA_TRANSCRIPTS_DIR"] = resolved_tdir` directly instead of `setdefault` so blank/stale env values are overwritten.
  - `edge-case-hunter` #4 (`close_story.py:run_close_story`): fail closed with `full-coverage-recovery` if `coverage.xml` remains missing/empty after `full --no-skip` exits `0`.
  - `verification-gap` #1 (`test_close_story.py:test_close_story_reruns_full_fail_closed`): added `empty_cov` (`0`-byte `coverage.xml`) case; stubbed `full` writes `<coverage/>` for `missing_cov`/`empty_cov`.
  - `verification-gap` #2 (`test_close_story.py:test_close_story_bounce_and_missing_coverage_xml_recovery`): added recovery-success (`Case 2b`) and post-recovery missing-XML fail-closed (`Case 2c`) subcases.
  - `verification-gap` #3 (`test_generate_story_tlr.py:test_generate_story_tlr_sanitizes_story_path_and_distinguishes_zero_matches`): exercised `_auto_collect_token_report` directly with unlinked `token_report.json` and non-existent `plan_conv_id`.
- **Dismissed (1):**
  - `edge-case-hunter` #2 (`generate_story_tlr.py:_auto_collect_token_report`): preserves existing `ORCIA_TRANSCRIPTS_DIR unset` contract verified by `test_generate_story_tlr_allow_partial_and_missing_token_fallback` when neither `plan_conv_id` nor `ANTIGRAVITY_CONVERSATION_ID` is set.

## Design Notes

- Trailing default `BudgetConfig.max_tooling_unit_test_s: float | None = None` keeps 4-arg positional test callers intact.
- Emit `ORCIA_TRANSCRIPTS_DIR unset` only when `token_report is None` (`--allow-partial`); reuse `resolve_gate_mypy_targets` (`post-worker`) and `resolve_ts_packages` (`force_all=False`) in new `scripts/agent_check_lib/close_story_helpers.py`.

## Verification

**Commands:**
- `.venv/bin/python -m pytest` on the 4 `L1a` targets below (`--no-cov -q`) -- expected: `0` failures.
- `.venv/bin/python scripts/agent_check.py fmt-check` on touched `scripts` files -- expected: `PASS`, all `<= 400` L.
- `.venv/bin/python scripts/agent_check.py budget` -- expected: `PASS`.

### AD-17 Test Delta

| Layer | Action | Targets | Justification |
| :--- | :--- | :--- | :--- |
| L1a | Extend | `tests/unit/tooling/test_close_story.py`, `tests/unit/tooling/test_generate_story_tlr.py`, `tests/unit/tooling/test_budget_ci_override.py`, `tests/unit/tooling/test_agent_token_report.py` | Tooling CLI, TLR slug/telemetry, scoped perf budget |
| L1b | N/A | none | CLI tooling only; no Vitest changes |
| L2 | N/A | none | CLI tooling only; no PG18/API changes |
| L3 | N/A | none | CLI tooling only; no live LLM changes |
| L4 | N/A | none | CLI tooling only; no contract fuzz changes |
| Security | N/A | none | CLI tooling only; no auth/sandbox changes |
| L5 | N/A | none | CLI tooling only; no Playwright E2E changes |
