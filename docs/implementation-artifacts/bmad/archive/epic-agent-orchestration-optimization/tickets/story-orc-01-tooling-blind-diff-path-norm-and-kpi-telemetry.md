---
id: 1
type: story
title: "ORC-01: Fail-closed blind diff, shared path normalizer, agent_search positional arg, and KPI telemetry"
parent: epic-agent-orchestration-optimization
covers: [REQ-01, REQ-02, REQ-03, REQ-04]
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5]
invariants: [INV-2, INV-4, INV-5, INV-6]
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
after: []
refined: true
hitl: false
risk: medium
---

# ORC-01: Fail-closed blind diff, shared path normalizer, agent_search positional arg, and KPI telemetry

## Description

Eliminate the deterministic tooling bugs and telemetry blind spots exposed in the `OPT-06` multi-agent audit: prevent `stage-diff` from leaking `*-plan.md` or Tech Lead Reports into blind review diffs, replace the `.lstrip("./")` dot-stripping bug across all 6 script sites with one shared helper, accept positional patterns in `agent_search.py`, and extend `agent_token_report.py` (`token_parser.py`) to measure peak context, `edit_file` failures, and reused worker sessions.

## Requirements

- **REQ-01 (INV-2, OKR-5) — Fail-Closed Planning & TLR Diff Exclusion:** WHEN `scripts/agent_check.py stage-diff` runs without `--include-planning-artifacts`, `stage_diff.py` shall exclude `docs/implementation-artifacts/bmad/**/tickets/*-plan.md`, `docs/implementation-artifacts/bmad/**/tickets/*-claims.md`, and `docs/implementation-artifacts/tech-lead-reports/**` across both tracked changes and untracked files, while preserving `--include-planning-artifacts` opt-out.
- **REQ-02 (INV-4, OKR-4) — Shared Leading-Dot-Safe Path Normalization:** WHEN normalizing CLI or diff paths in `changes.py`, `stage_diff.py`, `gate_contracts.py`, `playwright_shards.py`, `tier1_risk.py`, and `preflight_story_scope.py`, all 6 call sites shall use a single `normalize_rel_posix_path()` helper in `scripts/agent_check_lib/changes.py` that strips only repeated `./` prefixes so `.github/workflows/ci.yml` never degrades to `github/workflows/ci.yml`.
- **REQ-03 (OKR-4) — Positional & Flag Pattern Support in `agent_search.py`:** WHEN `scripts/agent_search.py` is called with either positional `pattern` (`nargs="?"`) or `--pattern`, `agent_search.py` shall behave identically and exit non-zero cleanly if neither or both conflicting values are supplied.
- **REQ-04 (INV-5, OKR-1..OKR-4) — Peak Context, Edit-Failure & Reused-Worker KPI Telemetry:** WHEN `scripts/agent_token_report.py` parses root and subagent JSONL transcripts, `token_parser.py` and `agent_token_report.py` shall compute and emit `root_peak_context_tokens`, `max_subagent_peak_context_tokens`, `per_conversation_peaks`, `edit_file_failure_count`, and `reused_worker_session_count` in both JSON and Markdown formats using these exact definitions:
  - `peak_context_tokens`: `max(input_tokens + cache_read_tokens)` (via `extract_tokens()` `(fresh, cached)`) across all `PLANNER_RESPONSE` turns of a conversation.
  - `edit_file_failure_count`: count of failed `edit_file` tool results/errors (e.g., error status or `target content not found`).
  - `reused_worker_session_count`: count of worker subagent sessions re-engaged after completion or cache-TTL idle gap (same `subagent_conv_id` invoked `> 1` time by the parent, or a subsequent user turn on a worker subagent after a `>= 5 min` gap).

## Invariants & Boundaries

- Binding invariants: `INV-2` (Fail-Closed Blind Diff Isolation), `INV-4` (Shared Safe Path Normalization), `INV-5` (Automated KPI Measurement), `INV-6` (`<= 12` modified files per worker lot).
- Verified `ai_lint.py` coupling: `scripts/ai_lint.py` uses `cfg.diff_excludes` solely for optional pre-commit `AI_MODE=OLLAMA|GEMINI` security/architecture checks and does not rely on linting plans/TLRs. Scope `PLANNING_ARTIFACT_EXCLUDES` inside `scripts/agent_check_lib/stage_diff.py` rather than mutating `DEFAULT_DIFF_EXCLUDES` in `guardrails_config.py`, so existing `eng-guardrails.toml` unit fixtures stay intact and `--include-planning-artifacts` toggles cleanly.
- Execution split (`INV-6`): Execute in **2 sequential bounded worker lots** (Lot 1 `<= 10` files; Lot 2 `<= 4` files) because total touched files across scripts + canonical tests may reach `13–14`.
- Must not change: Existing `agent_search.py --pattern` CLI contract, `guardrails_config.py` `diff_excludes` schema, or existing `agent_token_report.py` output keys.

## Target Files (2 Bounded Lots per `INV-6`)

### Lot 1 (`<= 10` files) — Blind Diff, Path Normalization & Search CLI

- `scripts/agent_check_lib/changes.py` (`L76`: add `normalize_rel_posix_path()` looping `while norm.startswith("./"): norm = norm[2:]` after backslash normalization; wire into `normalize_file_args()`).
- `scripts/agent_check_lib/stage_diff.py` (`L55`, `L86–L193`: replace `.lstrip("./")` with `normalize_rel_posix_path()`; define `PLANNING_ARTIFACT_EXCLUDES` covering `docs/implementation-artifacts/bmad/**/tickets/*-plan.md`, `docs/implementation-artifacts/bmad/**/tickets/*-claims.md`, and `docs/implementation-artifacts/tech-lead-reports/**` and apply by default unless `--include-planning-artifacts` / `include_planning_artifacts=True` is passed).
- `scripts/agent_check_lib/gate_contracts.py` (`L14`: replace `.replace("\\", "/").lstrip("./")` with `normalize_rel_posix_path()`).
- `scripts/agent_check_lib/playwright_shards.py` (`L139`: replace `.replace("\\", "/").lstrip("./")` with `normalize_rel_posix_path()`).
- `scripts/agent_check_lib/tier1_risk.py` (`L142`, `L216`: replace both `.replace("\\", "/").lstrip("./")` calls with `normalize_rel_posix_path()`).
- `scripts/preflight_story_scope.py` (`L137`, `L174`: replace both `.lstrip("./")` calls with `normalize_rel_posix_path()`).
- `scripts/agent_search.py` (`L161–L180`: add optional positional `pattern_pos` `nargs="?"` alongside `--pattern` with clean error on missing/conflicting inputs).
- Canonical unit tests (extend existing matrices):
  - `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` (default plan, claims, and TLR exclusion for tracked + untracked files, `--include-planning-artifacts` opt-out, dot-prefixed path exclusion).
  - `tests/unit/tooling/test_scout_pack.py` (`.github/workflows/ci.yml` and `./.github/workflows/ci.yml` resolution without false `missing on disk`, plus `normalize_rel_posix_path` edge cases).
  - `tests/unit/tooling/test_agent_search.py` (positional pattern, `--pattern` compatibility, missing/conflicting pattern error).

### Lot 2 (`<= 4` files) — KPI Telemetry Extensions

- `scripts/agent_check_lib/token_parser.py` (`ConversationStats`, `analyze_transcript()`: track `peak_context_tokens = max(fresh + cached)`, `edit_file_failure_count` from failed `edit_file` tool results/errors such as error status or `target content not found`, and `reused_worker_session_count` when the same `subagent_conv_id` is invoked `> 1` time by the parent or receives a subsequent user turn after a `>= 5 min` gap).
- `scripts/agent_token_report.py` (`aggregate_reports()`, `format_markdown()`: emit `root_peak_context_tokens`, `max_subagent_peak_context_tokens`, `per_conversation_peaks`, `edit_file_failure_count`, and `reused_worker_session_count`).
- Canonical unit tests (extend existing matrices):
  - `tests/unit/tooling/test_agent_token_report.py`
  - `tests/unit/tooling/test_agent_token_report_catalog_and_output.py`

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Extend | `tests/unit/tooling/` (`test_stage_diff_and_bmad_overrides.py`, `test_scout_pack.py`, `test_agent_search.py`, `test_agent_token_report*.py`) | Covers all CLI flags, exclusions, path normalization, and telemetry counters |
| **L1b — TS / Vitest** | N/A | — | N/A: Python developer-tooling scripts only |
| **L2 — PG18 / Redis / S3** | N/A | — | N/A: no database, Redis, or SeaweedFS code touched |
| **L3 — Contract & Conformance** | N/A | — | N/A: no FastAPI/OpenAPI or connector contract change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no LLM prompt or cognitive eval change |
| **Security / Red-Team** | N/A | — | N/A: dev-only CLI tooling; no auth/RBAC/SSRF boundary change |
| **L5 — Playwright E2E** | N/A | — | N/A: no web UI or E2E spec change |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-01 | Git repo with tracked & untracked `*-plan.md`, `*-claims.md`, `tech-lead-reports/*.md`, and `src/*.py` | Default `stage-diff` omits plan/claims/TLR files; `--include-planning-artifacts` includes them | `.venv/bin/pytest tests/unit/tooling/test_stage_diff_and_bmad_overrides.py --no-cov -q` |
| REQ-02 | `--targets .github/workflows/ci.yml ././.github/workflows/ci.yml` across `scout_pack.py` & `stage_diff.py` | Leading dot preserved (`.github/...`), `0` false `missing on disk` | `.venv/bin/pytest tests/unit/tooling/test_scout_pack.py --no-cov -q` |
| REQ-03 | `agent_search.py "pattern"` vs `agent_search.py --pattern "pattern"` vs missing pattern | Identical hits for positional & `--pattern`; non-zero exit when omitted/conflicting | `.venv/bin/pytest tests/unit/tooling/test_agent_search.py --no-cov -q` |
| REQ-04 | Synthetic root + subagent JSONL transcripts with KV-cliff, edit error, and reused worker | Accurate `root_peak_context_tokens`, `max_subagent_peak_context_tokens`, `edit_file_failure_count`, `reused_worker_session_count` | `.venv/bin/pytest tests/unit/tooling/test_agent_token_report.py tests/unit/tooling/test_agent_token_report_catalog_and_output.py --no-cov -q` |
| REQ-04 (Golden `OPT-06`, dev-only) | Local `OPT-06` transcript tree (`--conv 5bae289b`) | Reproduces `reused_worker_session_count == 1`, `edit_file_failure_count == 9`, and peak contexts (`~180k` root / `~424k` dev worker / `~274k` `arch-orcia`) | `.venv/bin/python scripts/agent_token_report.py --transcripts-dir "${ORCIA_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}" --conv 5bae289b --format json` |
| Static & Coverage | All touched `scripts/` modules | `0` ruff/mypy/import-linter/governance violations and `>= 80%` `diff-cover` | `.venv/bin/python scripts/agent_check.py static` |

## References

- parent — `docs/implementation-artifacts/bmad/epic-agent-orchestration-optimization/epic-agent-orchestration-optimization.md`
- sibling — `scripts/agent_check_lib/guardrails_config.py`, `scripts/ai_lint.py`

## Notes

- Risk `medium`: Touches shared `agent_check_lib` helpers (`changes.py`, `stage_diff.py`, `token_parser.py`); requires `plan_checkpoint = true` and `>= 80%` executable `diff-cover` across `scripts/`.
