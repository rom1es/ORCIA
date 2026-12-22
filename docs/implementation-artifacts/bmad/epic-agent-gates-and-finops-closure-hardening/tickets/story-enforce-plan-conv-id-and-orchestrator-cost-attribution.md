---
id: 3
type: story
title: "Enforce plan_conv_id in close_story and Attribute Cost"
parent: "epic-agent-gates-and-finops-closure-hardening"
covers: [REQ-07, REQ-08, REQ-09]
okrs: [OKR-3]
invariants: [INV-1, INV-4, INV-5]
context:
  - scripts/agent_check_lib/close_story.py
  - scripts/agent_check_lib/close_story_helpers.py
  - scripts/agent_check_lib/token_kpi.py
  - scripts/preflight_story_scope.py
  - scripts/agent_token_report.py
  - scripts/agent_check.py
  - _bmad/custom/rules.toml
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - tests/unit/tooling/test_close_story.py
  - tests/unit/tooling/test_agent_token_report.py
  - tests/unit/tooling/test_preflight_and_governance_lint.py
after: [2]
refined: true
hitl: false
risk: medium
---

# Enforce plan_conv_id in close_story and Attribute Cost

## Description

Fix 3 (P2) closes the `21.2%` TLR §3.4 attribution gap by enforcing non-placeholder `plan_conv_id` frontmatter in `close_story.py` when a transcripts dir exists, supporting optional `exec_conv_ids` frontmatter, and strengthening BMAD plan rules without editing virgin upstream templates.

## Requirements

- **REQ-07 (OKR-3) — Shared Conv Validation Helpers:** Extract canonical `PLACEHOLDER_CONV_IDS`, `validate_plan_conv_ids`, and `exec_conv_ids` helpers into `scripts/agent_check_lib/token_kpi.py` (with merging helpers in `close_story_helpers.py`) and reuse them from `preflight_story_scope.py` and `close_story.py`.
- **REQ-08 (OKR-3) — Fail-Closed `plan_conv_id` & Optional `exec_conv_ids`:** Add `require_plan_conv_id: bool = False` to `validate_close_story_preconditions()` (passed `True` by `run_close_story()` when the resolved transcripts dir exists). Reject missing, empty, or placeholder `plan_conv_id` (and placeholder `exec_conv_ids` entries). Merge deduplicated `[plan_conv_ids, frontmatter exec_conv_ids, CLI --conv / env ANTIGRAVITY_CONVERSATION_ID]` into `agent_token_report.py` `--conv` flags; keep an execution conv ID mandatory when transcripts exist.
- **REQ-09 (OKR-3) — Upgrade-Safe BMAD Plan Rules:** Update `_bmad/custom/rules.toml` and `docs/agent-playbooks/GOVERNANCE-SSOT.md` to mandate `plan_conv_id: "<uuid>"` and document optional `exec_conv_ids: ["<exec_a_uuid>", "<exec_b_uuid>"]` in every `*-plan.md` frontmatter without editing virgin `.agents/skills/` templates.

## Impact Analysis & Adjusted Plan

1. **Line-Cap Constraint (`INV-1`):** `close_story.py` is `398` L (`2` L headroom) and `preflight_story_scope.py` is `397` L (`3` L headroom), while `token_kpi.py` is `272` L and `close_story_helpers.py` is `165` L. Centralizing helpers in `token_kpi.py` and delegating via `close_story_helpers.py` shrinks both crowded modules strictly below `400 L` with zero duplication.
2. **Virgin Template Boundary (`INV-4`):** Both `bmad-build` and `bmad-build-auto` `plan-template.md` files under `.agents/skills/` are virgin upstream files overwritten on upgrade. Keep them untouched; enforce via `_bmad/custom/rules.toml` (`orcia-build-shared-orchestration`) and `GOVERNANCE-SSOT.md`.
3. **Existing Test Impact:** `test_close_story_fails_fast_without_exec_conv_when_transcripts_dir_exists` in `test_close_story.py` parametrizes `plan_conv_id=[None, "plan-uuid-only"]` with an active `tdir.mkdir()` and expects `"Missing execution conversation ID"`. Split it to assert: (a) missing/placeholder `plan_conv_id` fails closed even with `--conv`; (b) valid `plan_conv_id` without CLI `--conv`, env var, or `exec_conv_ids` fails on missing execution conv ID; (c) valid `plan_conv_id` + `exec_conv_ids` forwards all deduplicated UUIDs.
4. **Steps:**
   - `token_kpi.py`: export `PLACEHOLDER_CONV_IDS`, `extract_conv_ids_field`, `validate_conv_id_list`, `extract_exec_conv_ids`, and extend `resolve_report_conv_ids()`.
   - `preflight_story_scope.py`: delegate `plan_conv_id` (and optional `exec_conv_ids`) checks to `token_kpi.py`.
   - `close_story_helpers.py` & `close_story.py`: add `validate_frontmatter_conv_ids`, accept optional `frontmatter` in `resolve_exec_conv_ids`, pass `require_plan_conv_id` when transcripts dir exists, and merge conv IDs into `build_close_story_steps()`.
   - `rules.toml` & `GOVERNANCE-SSOT.md`: mandate `plan_conv_id` and document optional `exec_conv_ids`.
   - Update `test_close_story.py`, `test_agent_token_report.py`, and `test_preflight_and_governance_lint.py`.

## Invariants & Boundaries

- Binding: `INV-1`, `INV-4`, `INV-5`.
- Never edit upstream `.agents/skills/` templates, never allow `plan_conv_id` alone when transcripts exist, and keep all modified modules `<= 400 L`.

## Verification

| Case | Scenario | Expected | Check |
| --- | --- | --- | --- |
| REQ-07 | Shared helper vs placeholders (`""`, `tbd`, `<uuid>`) | Identical rejection in preflight and `close-story`; all `<= 400 L` | `L1a` `test_preflight_and_governance_lint.py` |
| REQ-08 | Active transcripts dir + missing/placeholder `plan_conv_id` | `passed=False`, `failed_step="preconditions"`, `steps_executed=0` | `L1a` `test_close_story.py` |
| REQ-08 | Valid `plan_conv_id` + `exec_conv_ids` (list or CSV) | Forwards deduplicated `--conv` UUIDs to `agent_token_report.py` | `L1a` `test_close_story.py` & `test_agent_token_report.py` |
| REQ-09 | `rules.toml` + `GOVERNANCE-SSOT.md` | Mandate `plan_conv_id`, document `exec_conv_ids`; `.agents/skills/` untouched | `L1a` `test_preflight_and_governance_lint.py` |

Verify: AD-17 layers: `tooling` (`L1a` only; `api`/`core`/`connectors`/`web`: N/A). Run `.venv/bin/pytest tests/unit/tooling/test_close_story.py tests/unit/tooling/test_agent_token_report.py tests/unit/tooling/test_preflight_and_governance_lint.py -q` and `.venv/bin/python scripts/agent_check.py static` (`diff-cover >= 80%`).

## References

- epic — `docs/implementation-artifacts/bmad/epic-agent-gates-and-finops-closure-hardening/epic-agent-gates-and-finops-closure-hardening.md`, `REQ-07..REQ-09`
