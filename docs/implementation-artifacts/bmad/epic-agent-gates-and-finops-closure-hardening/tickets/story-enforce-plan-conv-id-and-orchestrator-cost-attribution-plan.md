---
title: 'Enforce plan_conv_id in close_story and Attribute Cost'
type: feature
ticket: '3'
created: '2026-12-22'
status: built
plan_conv_id: 'd372adf7-bbf5-447e-93b9-37868bc7721e'
exec_conv_ids: ['3900151c-5d98-4085-bc90-05ba9ca06186']
baseline_revision: '402f3e628c952a4e2ecafef1f3fe634631801128' # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: 'quick'
review_source: 'default'
lenses_ran: [quick]
review_loop_iteration: 1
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
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-07, REQ-08, REQ-09, INV-1, INV-4, INV-5, OKR-3

**Problem:** `close_story.py` allows missing/placeholder `plan_conv_id` when transcripts exist and ignores `exec_conv_ids`, leaving a `21.2%` TLR §3.4 attribution gap.

**Approach:** Centralize conv helpers in `token_kpi.py` (merging in `close_story_helpers.py`), enforce fail-closed checks in `preflight_story_scope.py` and `close_story.py`, and update `rules.toml` and `GOVERNANCE-SSOT.md`.

## Boundaries & Constraints

**Always:**
- **INV-1:** Keep `close_story.py`, `preflight_story_scope.py`, and all edited Python files `<= 400 L` (acyclic imports).
- **INV-4:** Update `_bmad/custom/rules.toml` and `GOVERNANCE-SSOT.md` only.
- **INV-5:** Extend `L1a` tooling tests; pass `agent_check.py static` (`diff-cover >= 80%`).

**Never:** Edit virgin BMAD templates (`bmad-*`, `bmod-*`), touch Story 4, or accept `plan_conv_id` alone when transcripts exist.

## I/O & Edge-Case Matrix

| ID | Scenario | Input | Expected | Edge |
|---|---|---|---|---|
| REQ-07 | Placeholders | `""`, `"TBD"`, `"<uuid>"`, `"none"` | Identical rejection via `token_kpi` | Names field |
| REQ-08 | Bad `plan_conv_id` | Active tdir + bad/missing `plan_conv_id` (even w/ `--conv`) | `passed=False`, `failed_step="preconditions"`, `steps_executed=0` | `CloseStoryError` |
| REQ-08 | `plan_conv_id` only | Active tdir + valid `plan_conv_id`, no exec conv | Fails closed on missing execution conv ID | `steps_executed=0` |
| REQ-08 | Merge + absent tdir | List/CSV `exec_conv_ids` + `--conv`; or absent tdir | Deduplicated `--conv` forwarded; absent tdir skips `require_plan_conv_id` | Rejects placeholder `exec_conv_ids` |
| REQ-09 | Rules & SSOT | `rules.toml`, `GOVERNANCE-SSOT.md` | Mandate `plan_conv_id`, document `exec_conv_ids` | Upstream untouched |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-enforce-plan-conv-id-and-orchestrator-cost-attribution.md`

- `token_kpi.py` (`272 L`, `L220-272`) -- Export `PLACEHOLDER_CONV_IDS`, `extract_conv_ids_field`, `validate_conv_id_list`, `extract_exec_conv_ids`; extend `resolve_report_conv_ids`.
- `preflight_story_scope.py` (`397 L`, `L159-219`) -- Reuse `token_kpi` for `plan_conv_id` & `exec_conv_ids` (`<= 385 L`).
- `close_story_helpers.py` (`165 L`, `L45-50`) -- Add `validate_frontmatter_conv_ids`, `merge_close_conv_ids`; add `frontmatter=None` to `resolve_exec_conv_ids`.
- `close_story.py` (`398 L`, `L103-179, L251-262`) -- Add `require_plan_conv_id=False`, resolve `has_transcripts_dir` first, delegate to helpers (`<= 392 L`).
- `_bmad/custom/rules.toml` (`L123`) & `GOVERNANCE-SSOT.md` (`L58`) -- Mandate `plan_conv_id: "<uuid>"` & document `exec_conv_ids: ["<exec_a_uuid>", "<exec_b_uuid>"]`.
- `tests/unit/tooling/{test_close_story,test_agent_token_report,test_preflight_and_governance_lint}.py` -- Extend `L1a` tests; seed `plan_conv_id` at `test_close_story.py:L693`.

## Tasks & Acceptance

**Execution:**
- [x] `scripts/agent_check_lib/token_kpi.py` -- Export shared conv helpers & extend `resolve_report_conv_ids` (`REQ-07..08`, `INV-1`).
- [x] `scripts/preflight_story_scope.py` -- Delegate `plan_conv_id` & `exec_conv_ids` checks to `token_kpi` (`REQ-07`, `INV-1`).
- [x] `scripts/agent_check_lib/{close_story_helpers,close_story}.py` -- Add conv validation/merge helpers, `frontmatter` param, and `require_plan_conv_id` enforcement (`REQ-07..08`, `INV-1`).
- [x] `_bmad/custom/rules.toml` & `docs/agent-playbooks/GOVERNANCE-SSOT.md` -- Mandate `plan_conv_id` & document `exec_conv_ids` (`REQ-09`, `INV-4`).
- [x] `tests/unit/tooling/{test_close_story,test_agent_token_report,test_preflight_and_governance_lint}.py` -- Split `L624`, fix `L693`, cover matrix & lint (`REQ-07..09`, `INV-5`).

**Acceptance Criteria:**
- REQ-07: Preflight & `close_story` share `token_kpi` helpers; all modified modules `<= 400 L`.
- REQ-08: Active tdir fails closed at `preconditions` on bad `plan_conv_id`, placeholder `exec_conv_ids`, or missing exec conv ID; valid IDs merge deduplicated.
- REQ-09: `rules.toml` & `GOVERNANCE-SSOT.md` enforce `plan_conv_id` and document `exec_conv_ids`; virgin templates untouched.

## Implementation Notes

- Centralized `PLACEHOLDER_CONV_IDS`, `extract_conv_ids_field`, `validate_conv_id_list`, `_read_plan_frontmatter`, and `extract_exec_conv_ids` in `scripts/agent_check_lib/token_kpi.py`; extended `resolve_report_conv_ids` to merge `plan_conv_id`, `exec_conv_ids`, and CLI/env conv IDs in order.
- Replaced local placeholder list and inline check in `scripts/preflight_story_scope.py` with `token_kpi` helpers for both `plan_conv_id` (required) and `exec_conv_ids` (optional).
- Added `validate_frontmatter_conv_ids`, `merge_close_conv_ids`, and `frontmatter=` param on `resolve_exec_conv_ids` in `scripts/agent_check_lib/close_story_helpers.py`.
- Removed 3 unused private passthrough wrappers in `scripts/agent_check_lib/close_story.py`, added `require_plan_conv_id: bool = False` to `validate_close_story_preconditions`, and resolved `has_transcripts_dir` prior to validation in `run_close_story`.
- Updated `_bmad/custom/rules.toml` (`L123`) and `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`L58`) without touching virgin `.agents/skills/` templates.
- Extended `L1a` tests across `test_close_story.py` (fixed `L693`, split `L624`), `test_agent_token_report.py`, and `test_preflight_and_governance_lint.py`.

## Plan Change Log

## Review Triage Log

- **Iteration 1 (`quick` flash lens — `PASS`, `post-worker` 6/6):** Zero `BLOCKER`, `PATCH`, or `NIT` findings across `.agent_check/tmp/diff-402f3e628c95.diff`. Verified `REQ-07..09`, `INV-1` (`token_kpi.py` 323 L, `preflight_story_scope.py` 389 L, `close_story_helpers.py` 216 L, `close_story.py` 388 L), `INV-4` (`.agents/skills/` untouched), and `INV-5` (`L1a` matrix coverage).

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `test_close_story.py`, `test_agent_token_report.py`, `test_preflight_and_governance_lint.py` | `REQ-07..09`, `INV-1/4/5`, `OKR-3`. |
| L1b/L2/L3/L4/Security/L5 | N/A | None | Tooling & governance docs only. |

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_close_story.py tests/unit/tooling/test_agent_token_report.py tests/unit/tooling/test_preflight_and_governance_lint.py --no-cov -q` -- exit 0.
- `.venv/bin/python scripts/agent_check.py static` -- exit 0 (`<= 400 L`).
