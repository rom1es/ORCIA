---
title: 'ORC-01: Fail-closed blind diff, shared path normalizer, agent_search positional arg, and KPI telemetry'
type: feature
ticket: '1'
created: '2026-12-06'
status: built
baseline_revision: '354d34cdb0c046e2481f205f208c5b2c8d1cd022'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: thorough
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 0
context:
  - scripts/agent_check_lib/changes.py
  - scripts/agent_check_lib/stage_diff.py
  - scripts/agent_check_lib/gate_contracts.py
  - scripts/agent_check_lib/playwright_shards.py
  - scripts/agent_check_lib/tier1_risk.py
  - scripts/preflight_story_scope.py
  - scripts/agent_search.py
  - scripts/agent_check_lib/token_parser.py
  - scripts/agent_token_report.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, REQ-04, INV-2, INV-4, INV-5, INV-6, OKR-1, OKR-2, OKR-3, OKR-4, OKR-5

**Problem:** `OPT-06` exposed four deterministic tooling gaps: `stage-diff` leaks `*-plan.md`/`tech-lead-reports/` into blind review diffs, `.lstrip("./")` corrupts leading-dot paths (e.g. `.github/workflows/ci.yml`) across 6 scripts, `agent_search.py` rejects positional patterns, and `agent_token_report.py` lacks peak-context, `edit_file`-failure, and reused-worker KPIs.

**Approach:** Deliver all four fixes in two sequential bounded lots (`<= 10` files in Lot 1, `<= 4` files in Lot 2): fail-closed `PLANNING_ARTIFACT_EXCLUDES` in `stage_diff.py`, a single `normalize_rel_posix_path()` helper in `changes.py` wired to all 6 sites, positional + `--pattern` CLI support in `agent_search.py`, and extracted KPI telemetry (`token_kpi.py`, `token_parser.py`, `agent_token_report.py`) verified against unit matrices and the local `OPT-06` transcript.

## Boundaries & Constraints

**Always:** `INV-2` (exclude `docs/implementation-artifacts/bmad/**/tickets/*-plan.md`, `*-claims.md`, and `docs/implementation-artifacts/tech-lead-reports/**` by default across tracked and untracked files in `stage_diff.py` with `--include-planning-artifacts` opt-out); `INV-4` (single `normalize_rel_posix_path()` in `changes.py` across all 6 sites preserving leading dots); `INV-5` (deterministic KPI telemetry in JSON + Markdown); `INV-6` (`<= 12` modified files per worker lot); `R-CORE-11` (all files `<= 400 L`).

**Never:** Do not mutate `DEFAULT_DIFF_EXCLUDES` in `guardrails_config.py`, do not break existing `agent_search.py --pattern` or existing 25 JSON keys / `Session Hygiene` / `Weighted Cost` Markdown strings in `agent_token_report.py`, do not modify `core.active_initiative`, and do not touch `_bmad/custom/*` or `GOVERNANCE-SSOT.md` (deferred to `ORC-02`, ticket ref `2`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | Default blind `stage-diff` | Tracked + untracked `*-plan.md`, `*-claims.md`, `tech-lead-reports/*.md`, and `src/a.py` | Diff contains `src/a.py` only; `0` plan/claims/TLR entries | Invalid base rev still exits non-zero |
| REQ-01 | Opt-out flag | Same repo with `--include-planning-artifacts` | Diff includes plan, claims, and TLR changes | No error expected |
| REQ-02 | Hidden-dot paths | `.github/workflows/ci.yml`, `././.github/workflows/ci.yml`, `.\.github\workflows\ci.yml` | Normalizes to `.github/workflows/ci.yml`; `0` false `missing on disk`; dot-path excludes preserved | Empty/whitespace normalizes to `""` |
| REQ-03 | Positional vs flag pattern | `agent_search.py "pat"` vs `--pattern "pat"` vs neither vs conflicting both | Identical hits for positional & `--pattern` | Non-zero `argparse` error on missing or conflicting values |
| REQ-04 | Synthetic KPI telemetry | Root + subagent JSONL with KV-cliff, `edit_file` error (`status=ERROR` / `target content not found`), and reused subagent (`>1` parent invocation or `>=5 min` gap) | Accurate `root_peak_context_tokens`, `max_subagent_peak_context_tokens`, `per_conversation_peaks`, `edit_file_failure_count`, `reused_worker_session_count` in JSON & Markdown | Missing timestamps/errors default safely to `0` |

</frozen-after-approval>

## Code Map

- `scripts/agent_check_lib/changes.py` (104L): add `normalize_rel_posix_path()`, wire `L76` (`normalize_file_args`).
- `scripts/agent_check_lib/stage_diff.py` (193L): `PLANNING_ARTIFACT_EXCLUDES`, `include_planning_artifacts=False`, `--include-planning-artifacts`, `L55` normalizer (`agent_check.py` forwards args transparently).
- `scripts/agent_check_lib/{gate_contracts.py:14,playwright_shards.py:139,tier1_risk.py:142&216}`, `scripts/preflight_story_scope.py:78-82,137,174`: wire `normalize_rel_posix_path()`.
- `scripts/agent_search.py:161-180` (184L): optional positional `pattern_pos` (`nargs="?"`) + `--pattern`.
- `scripts/agent_check_lib/token_kpi.py` (new ~130L), `token_parser.py` (398L), `agent_token_report.py` (334L): KPI helpers, `ConversationStats`/`analyze_transcript()`, JSON+Markdown emission.
- Tests: `tests/unit/tooling/{test_stage_diff_and_bmad_overrides.py (247L), test_scout_pack.py (67L), test_agent_search.py (51L), test_agent_token_report_catalog_and_output.py (252L)}` (keep `test_agent_token_report.py` 393L untouched).

## Tasks & Acceptance

**Execution:**
*Lot 1 (10 files):*
- [x] `scripts/agent_check_lib/changes.py` -- Add `normalize_rel_posix_path()` (backslash->`/`, strip repeated `./` and leading `/` without stripping bare `.`) & wire `normalize_file_args()` -- `REQ-02`/`INV-4`.
- [x] `scripts/agent_check_lib/stage_diff.py` -- Replace `L55` `.lstrip("./")`, add `PLANNING_ARTIFACT_EXCLUDES`, `include_planning_artifacts: bool = False`, and `--include-planning-artifacts` -- `REQ-01`/`INV-2`.
- [x] `scripts/agent_check_lib/gate_contracts.py` -- Wire `normalize_rel_posix_path()` at `L14` (`_norm_rel`) -- `REQ-02`.
- [x] `scripts/agent_check_lib/playwright_shards.py` -- Wire `normalize_rel_posix_path()` at `L139` (`_normalize_spec_rel`) -- `REQ-02`.
- [x] `scripts/agent_check_lib/tier1_risk.py` -- Wire `normalize_rel_posix_path()` at `L142, L216` -- `REQ-02`.
- [x] `scripts/preflight_story_scope.py` -- Wire `normalize_rel_posix_path()` in `_normalize_candidate()` (after `/` guard), `load_impact_json()` (`L137`), `evaluate_story_scope()` (`L174`) -- `REQ-02`.
- [x] `scripts/agent_search.py` -- Accept positional `pattern_pos` (`nargs="?"`) or `--pattern`; `parser.error()` on missing/conflicting values -- `REQ-03`.
- [x] `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` -- Test tracked+untracked plan/claims/TLR default exclusion, `--include-planning-artifacts`, and leading-dot excludes -- `REQ-01`/`REQ-02`.
- [x] `tests/unit/tooling/test_scout_pack.py` -- Test `normalize_rel_posix_path()` matrix and `.github/workflows/ci.yml` / `././.github/workflows/ci.yml` resolution -- `REQ-02`.
- [x] `tests/unit/tooling/test_agent_search.py` -- Test `main()` positional, `--pattern` parity, missing, and conflicting pattern errors -- `REQ-03`.

*Lot 2 (4 files):*
- [x] `scripts/agent_check_lib/token_kpi.py` -- Extract `parse_iso_timestamp()`, `is_edit_file_failure()`, parent/subagent message extraction, and deduplicated `count_reused_worker_sessions()` -- `REQ-04`/`R-CORE-11`.
- [x] `scripts/agent_check_lib/token_parser.py` -- Extend `ConversationStats` (`peak_context_tokens`, `edit_file_failure_count`, `parent_message_turns`, `has_reused_turn_gap`, `subagent_invocations`) and hook `token_kpi` in `analyze_transcript()` before `_is_llm_turn_record()` skip -- `REQ-04`.
- [x] `scripts/agent_token_report.py` -- Emit `root_peak_context_tokens`, `max_subagent_peak_context_tokens`, `per_conversation_peaks`, `edit_file_failure_count`, `reused_worker_session_count` in `aggregate_reports()` & `format_markdown()` -- `REQ-04`/`INV-5`.
- [x] `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` -- Add synthetic root+subagent unit tests for all 5 KPIs, `/task-` exclusion, and JSON/Markdown rendering (`<= 400 L`) -- `REQ-04`.

**Acceptance Criteria:**
- REQ-01: Default `stage-diff` omits `*-plan.md`, `*-claims.md`, and `tech-lead-reports/**` (tracked+untracked); `--include-planning-artifacts` includes them.
- REQ-02: Zero `.lstrip("./")` calls remain under `scripts/`; leading dots on `.github/...` are preserved.
- REQ-03: Positional and `--pattern` produce identical hits; omitted/conflicting patterns exit non-zero.
- REQ-04: Synthetic fixtures and local `OPT-06` (`--conv 5bae289b`) emit all 5 KPIs in JSON+Markdown, reproducing `reused_worker_session_count == 1`, `edit_file_failure_count == 9`, dev-worker peak `423,847` (`~424k`), and `arch-orcia` peak `274,347` (`~274k`).

## Implementation Notes

## Plan Change Log

## Review Triage Log

| Lens | Location | Claim Summary | Verdict | Route / Disposition | Evidence / Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `edge-case-hunter` / `arch-orcia` | `scripts/agent_search.py:164-190` | `--path <dir> <pos>` consumes `<pos>` into `--path` (`nargs='*'`) | `low` | Reject | Standard `argparse` behavior; avoiding it requires custom parsing complexity while documented usage puts pattern first or uses `--pattern`. |
| `edge-case-hunter` | `scripts/preflight_story_scope.py:79-81` | `\tmp\x.py` bypasses `startswith("/")` before `normalize_rel_posix_path()` | `low` | `patch` | Confirmed at L79-81; trivial fix: check `token.startswith(("/", "\\"))` before normalization. |
| `edge-case-hunter` | `scripts/agent_check_lib/stage_diff.py:61-70` | Exclude `.` or `./.` normalizes to `.` and emits `:(top,exclude).` | `medium` | `patch` | Confirmed at L61-70; `.lstrip("./")` previously skipped `.`/`./.`; trivial fix: `if not cleaned or cleaned == ".": continue`. |
| `verification-gap` | `scripts/agent_check_lib/token_kpi.py:71-144` | `subagent_invocations > 1` & `parent_message_turns > 1` not isolated from `has_reused_turn_gap` | `medium` | `patch` | Pre-verified; add isolated test cases in `test_agent_token_report_catalog_and_output.py` (`<= 400 L`). |
| `verification-gap` | `scripts/preflight_story_scope.py:138,176` | `load_impact_json` & `evaluate_story_scope(impact_files=...)` lack leading-dot tests | `medium` | `patch` | Pre-verified; add assertions in `test_scout_pack.py` for `./.github/workflows/ci.yml` & `.\.github\workflows\ci.yml`. |
| `arch-orcia` | `tests/unit/tooling/test_agent_token_report_catalog_and_output.py:397` | File at 397 L (3 lines below 400 L ceiling) | `false` | Reject (Note) | Currently `397 <= 400` L (`R-CORE-11` satisfied); patch worker will compact lines to stay `<= 400` L. |

## Design Notes

- **Blind diff & excludes (`stage_diff.py`):** Git 2.43.0 `:(top,glob,exclude)` filters both `git diff` and `git ls-files --others --exclude-standard`. When `include_planning_artifacts=False`, compute `effective_excludes = (*cfg.diff_excludes, *PLANNING_ARTIFACT_EXCLUDES)` and pass it to **both** `build_exclude_pathspecs()` and `StageDiffResult.excludes` (leave `guardrails_config.DEFAULT_DIFF_EXCLUDES` untouched).
- **Absolute-path `/` guard (`preflight_story_scope.py:78-82`):** In `_normalize_candidate()`, check `token.startswith("/")` **before** calling `normalize_rel_posix_path()` so absolute Markdown paths (e.g. `/tmp/x.py`) do not lose `/` and slip past the rejection guard.
- **File-size split (`<= 400 L`):** `token_parser.py` (398L) and `test_agent_token_report.py` (393L) are near ceiling; extract `token_kpi.py` and place Lot 2 tests in `test_agent_token_report_catalog_and_output.py` (252L).
- **KPI formulas & `OPT-06` (`5bae289b`) shapes:** `peak_context_tokens = max(fresh + cached)` across `PLANNER_RESPONSE` turns via `extract_tokens()`. Inspect non-LLM records before `_is_llm_turn_record()` skip: `edit_file_failure_count` matches `type="GENERIC"`, `status="ERROR"` with `"target content not found"` / `"no edits were applied"` (`9` on `f548409d`); `reused_worker_session_count` counts unique subagents invoked `>1` time by parent or receiving a subsequent parent/user turn after `>= 5 min` gap (`PARENT_SENDER_RE` `(?=\s|$)` excludes `<root>/task-N`; `1` on `5bae289b`). Peaks: `f548409d` `423,847`, `a71a749d` `274,347`, full 436-step root `456,381`. Preserve existing `- Session Hygiene:` / `Weighted Cost:` Markdown lines verbatim; render new KPIs on a dedicated bullet + `Per-Conversation Peak Context` table.

## Verification

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Extend | `tests/unit/tooling/{test_stage_diff_and_bmad_overrides,test_scout_pack,test_agent_search,test_agent_token_report*}.py` | Blind diff, path norm, CLI search, KPI telemetry |
| **L1b — TS / Vitest** | N/A | — | N/A: Python developer-tooling scripts only |
| **L2 — PG18 / Redis / S3** | N/A | — | N/A: no database, Redis, or SeaweedFS code touched |
| **L3 — Contract & Conformance** | N/A | — | N/A: no FastAPI/OpenAPI or connector contract change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no LLM prompt or cognitive eval change |
| **Security / Red-Team** | N/A | — | N/A: dev-only CLI tooling; no auth/RBAC/SSRF boundary change |
| **L5 — Playwright E2E** | N/A | — | N/A: no web UI or E2E spec change |

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_scout_pack.py tests/unit/tooling/test_agent_search.py tests/unit/tooling/test_agent_search_and_bounded_exec.py --no-cov -q` -- Lot 1 passes
- `.venv/bin/pytest tests/unit/tooling/test_agent_token_report.py tests/unit/tooling/test_agent_token_report_catalog_and_output.py --no-cov -q` -- Lot 2 passes
- `.venv/bin/python scripts/agent_token_report.py --transcripts-dir "${ORCIA_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}" --conv 5bae289b --format json` -- `reused_worker_session_count == 1`, `edit_file_failure_count == 9`, `max_subagent_peak_context_tokens == 423847`, `a71a749d` peak `274347`
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker` -- `0` static/governance errors, `>= 80%` `diff-cover`
