---
id: 1
type: story
title: "Guardrails, Search, and Scope Archive Exclusions"
parent: epic-bmad-v6-to-v7-artifacts-cleanup
covers: [REQ-01, REQ-02, REQ-03]
okrs: [OKR-1, OKR-3]
invariants: [INV-1, INV-4]
context: [_bmad/custom/eng-guardrails.toml, .rgignore, scripts/agent_check_lib/token_parser.py, scripts/scout_pack.py, scripts/preflight_story_scope.py]
after: []
refined: true
hitl: false
risk: low
---

# Guardrails, Search, and Scope Archive Exclusions

## Description

Exclude cold archive directories (`docs/implementation-artifacts/archive-v6/**` and `docs/implementation-artifacts/bmad/archive/**`) across diff staging, repository search, transcript `R-READ-02` telemetry, scout packs, and story preflight scope checks before executing any bulk file moves.

## Requirements

- **REQ-01 (OKR-1) — Diff and Search Archive Exclusions:** WHEN diff or search tooling scans the repository, `_bmad/custom/eng-guardrails.toml` and `.rgignore` shall exclude cold archive directories.
- **REQ-02 (OKR-1) — Archive Full-Read Telemetry Guard:** WHEN `token_parser.py` analyzes transcripts, `R_READ_02_PATH_RE` shall flag full-reads targeting `archive-v6/` paths.
- **REQ-03 (OKR-3) — Defensive Scope and Scout Archive Filtering:** IF a story or CLI passes `diff_excludes` archive paths, THEN `preflight_story_scope.py` and `scout_pack.py` shall exclude them from counts and targets.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Zero CI and Governance Regression), `INV-4` (Bounded Story Sizing and Staged Hygiene)
- Must not change: Existing `diff_excludes` behavior on source/test files or `PLANNING_ARTIFACT_EXCLUDES` opt-out (`--include-planning-artifacts`).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | Tracked or untracked file under `docs/implementation-artifacts/archive-v6/` or `bmad/archive/` | `stage-diff` omits it and `agent_search.py` skips it | Unit test (`test_stage_diff_and_bmad_overrides.py`, `agent_search` test) |
| REQ-02 | Transcript `read_file` targeting `docs/implementation-artifacts/archive-v6/...` without line bounds | `token_parser.py` increments `r_read_02_full_read_count` | Unit test (`test_agent_token_report.py`) |
| REQ-03 | Story markdown or `--targets` listing an excluded archive path | `preflight_story_scope.py` omits it from `estimated_files` and `scout_pack.py` filters targets | Unit test (`test_preflight_and_scout_pack.py`) |
| INV-1 | Full tooling static gate after edits | `scripts/agent_check.py static` exits `0` | CLI (`agent_check.py static`) |

Verify: Running unit tests for `stage_diff`, `agent_search`, `token_parser`, `scout_pack`, and `preflight_story_scope` plus `agent_check.py static` exits `0` with archive paths excluded.

## References

- parent — `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/epic-bmad-v6-to-v7-artifacts-cleanup.md`, section Requirements
- guardrails — `_bmad/custom/eng-guardrails.toml`, diff_excludes
- governance — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, §1–§3

## Notes

- Decision (2026-12-10): Add `docs/implementation-artifacts/archive-v6/**` and `docs/implementation-artifacts/bmad/archive/**` to `_bmad/custom/eng-guardrails.toml` (`diff_excludes`) and `.rgignore` (`docs/implementation-artifacts/archive-v6/` and `docs/implementation-artifacts/bmad/archive/`).
- Decision (2026-12-10): Run Story 1 first so Stories 2–4 immediately benefit from clean `stage-diff`, `agent_search.py`, `scout_pack.py`, and `preflight_story_scope.py` filtering.
