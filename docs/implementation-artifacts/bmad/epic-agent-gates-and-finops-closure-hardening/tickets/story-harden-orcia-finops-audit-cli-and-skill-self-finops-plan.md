---
title: 'Harden orcia-finops-audit CLI and Skill Self-FinOps'
type: feature
ticket: '4'
created: '2026-12-22'
status: built
plan_conv_id: '5800916a-f971-42e2-8ef2-ebc1c0879dee'
exec_conv_ids: ['1c27352b-9070-4cb2-94ba-c32488e548c7']
baseline_revision: '5c93dee7b828a2a71292dd949be2f381ac201cae' # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - scripts/agent_finops_audit.py
  - scripts/agent_check_lib/finops_audit_meta.py
  - scripts/agent_check_lib/finops_audit_render.py
  - scripts/agent_check_lib/token_discovery.py
  - .agents/skills/orcia-finops-audit/SKILL.md
  - .agents/skills/orcia-finops-audit/references/audit-prompt-templates.md
  - tests/unit/tooling/test_agent_finops_audit.py
  - tests/unit/tooling/test_preflight_and_governance_lint.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-10, REQ-11, REQ-12, INV-1, INV-5, OKR-4

**Problem:** Epic audits take `10` turns (`236k` WtU) from manual SQLite/`--help`/`grep` lookup, deferred template reads, and `ORCIA` vs `ORCIA-source-code-rag` substring collisions.

**Approach:** Add `--current-worktree` (exact URI path then basename match + active-conv exclusion before `--max-project-convs`) and `--list-projects`; harden ORCIA-owned skill docs.

## Boundaries & Constraints

**Always:**
- **INV-1:** Keep `agent_finops_audit.py`, `finops_audit_meta.py`, `finops_audit_render.py`, `token_discovery.py <= 400 L` (acyclic).
- **INV-5:** Extend `L1a` tests; pass `agent_check.py static` (`diff-cover >= 80%`).
- Keep `9` tokens (`fast`, `Low-Medium`, `35k`, `75k`, `3-turn`, `verbatim`, `1,500`, `2,500`, `read-only`) in `SKILL.md` & `audit-prompt-templates.md`, and zero home-path literals in the `7` checked files.

**Never:** Substring-match in `--current-worktree`, bypass `--max-project-convs`, add `.md` files in `orcia-finops-audit`, embed home-path literals, or edit virgin BMAD templates.

## I/O & Edge-Case Matrix

| ID | Scenario | Input | Expected | Error |
|---|---|---|---|---|
| REQ-10 | Exact match | `ORCIA` (JSON list or plain URI) & `ORCIA-source-code-rag` | Pass 1 exact path; Pass 2 exact basename (`ORCIA != ORCIA-source-code-rag`) | No match -> `exit 2`, suggest `--list-projects` |
| REQ-10 | Active conv | `ANTIGRAVITY_CONVERSATION_ID` + subagent, cap `1` | Exclude before `--max-project-convs` & discovery; set `scope.excluded_active_conv_id` | Never pass unfiltered `project_id` |
| REQ-10 | List & flags | `--list-projects` (`markdown`/`json` + `--output`) or conflicting flags | Sorted `(-count, project_id)` | Missing DB or conflict -> `exit 2` |
| REQ-11 | Skill docs | `SKILL.md` & Template C | Turn-1 `audit-report-template.md` read, `--current-worktree`, `--help`/`grep`/`rg`/`sqlite3` bans, `<= 2,500` | Keep all `9` tokens |
| REQ-12 | Hygiene | `test_no_hardcoded_home_paths_in_new_files` | `len(targets) == 7`, zero home-path literals | Fail on literal home path |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-harden-orcia-finops-audit-cli-and-skill-self-finops.md`

- `finops_audit_meta.py` (`275 L`, `L84-110`) -- `_parse_workspace_uris` (JSON list + plain URI), `_normalize_uri_path`, `resolve_current_worktree_root`, `resolve_project_by_worktree`, `list_projects` (`<= 375 L`).
- `finops_audit_render.py` (`170 L`) -- `format_projects_markdown` (`<= 210 L`).
- `token_discovery.py` (`268 L`) -- `exclude_active_conversation` (active conv + subagents, `<= 295 L`).
- `agent_finops_audit.py` (`337 L`, `L216-333`) -- `--current-worktree`, `--list-projects`, conflict check (`exit 2`), filtered discovery, `scope.excluded_active_conv_id` (`<= 385 L`).
- `.agents/skills/orcia-finops-audit/{SKILL.md,references/audit-prompt-templates.md}` -- Turn-1 batch read, bans, Template C.
- `tests/unit/tooling/{test_agent_finops_audit,test_preflight_and_governance_lint}.py` -- `L1a` coverage.

## Tasks & Acceptance

**Execution:**
- [x] `scripts/agent_check_lib/{finops_audit_meta,finops_audit_render}.py` -- URI/worktree resolution, `list_projects`, `format_projects_markdown` (`REQ-10`, `INV-1`).
- [x] `scripts/agent_check_lib/token_discovery.py` & `scripts/agent_finops_audit.py` -- `exclude_active_conversation`, `--current-worktree`, `--list-projects`, flag conflicts (`REQ-10`, `INV-1`).
- [x] `.agents/skills/orcia-finops-audit/{SKILL.md,references/audit-prompt-templates.md}` -- Harden protocol & Template C keeping `9` tokens (`REQ-11..12`).
- [x] `tests/unit/tooling/{test_agent_finops_audit,test_preflight_and_governance_lint}.py` -- Cover matrix & 7-file hygiene (`REQ-10..12`, `INV-5`).

**Acceptance Criteria:**
- REQ-10: `--current-worktree` exact-matches `ORCIA`, excludes active conv + subagents before `--max-project-convs`, exits `2` on conflicts/no match; `--list-projects` emits sorted `markdown` or `json`.
- REQ-11: `SKILL.md` & `audit-prompt-templates.md` enforce Turn-1 template read, `--current-worktree`, `--help`/`grep`/`rg`/`sqlite3` bans, `<= 2,500` cap, and `9` tokens.
- REQ-12: `L1a` tests & `static` pass (`7` files, zero home-path literals, Python modules `<= 400 L`).

## Implementation Notes

- Added `_parse_workspace_uris`, `_normalize_uri_path`, `_query_project_rows`, `resolve_current_worktree_root`, `resolve_project_by_worktree` (Pass 1 exact normalized URI path, Pass 2 exact URI basename — zero substring matching), and `list_projects` (`(-conversation_count, project_id)`) in `scripts/agent_check_lib/finops_audit_meta.py` (`388 L`).
- Added `format_projects_markdown` and `excluded_active_conv_id` rendering in `scripts/agent_check_lib/finops_audit_render.py` (`192 L`).
- Added `exclude_active_conversation` (fixed-point parent-chain expansion for spawned subagents) in `scripts/agent_check_lib/token_discovery.py` (`302 L`).
- Added `--current-worktree`, `--list-projects`, upfront mutual-exclusivity checks (`exit 2`), explicit `--summaries-db` handling for `--list-projects` (no fallback to default DB when missing), and active-conv exclusion before `--max-project-convs` via `resolve_target_transcripts(..., project_id=None)` in `scripts/agent_finops_audit.py` (`381 L`, reusing `_err()` and importing helpers from `finops_audit_meta` to stay `<= 400 L`).
- Hardened `.agents/skills/orcia-finops-audit/SKILL.md` and `references/audit-prompt-templates.md` with Turn-1 parallel `audit-report-template.md` read, `--current-worktree` default, `--list-projects`, explicit `--help`/`grep`/`rg`/`sqlite3` bans, `<= 2,500` token/word cap, and all `9` required tokens preserved.
- Smoke checks: `--list-projects --format markdown` exited `0` (13 projects sorted); `--current-worktree --format markdown` matched `ORCIA` (`5ba66b2e-...`, not `ORCIA-source-code-rag`), excluded active conv (`370 -> 369`), and cleanly triggered `--max-project-convs=40` (`exit 2`).
- Verification: `pytest` targeted L1a `23 passed`; `gate --profile post-worker --auto-format` `PASS 6/6 checks`.

## Plan Change Log

## Review Triage Log

- `quick` (`6a49074d`, `flash`, anchored on `.agent_check/tmp/diff-5c93dee7b828.diff`): `PASS` — zero unmet ACs/invariants, broken `R-CORE-*` rules, or concrete bugs found. Confirmed `REQ-10..12`, `INV-1` (`<= 400 L`, acyclic), `INV-5`, `9` skill tokens, and `len(targets) == 7` with zero `/home/` literals.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `test_agent_finops_audit.py`, `test_preflight_and_governance_lint.py` | `REQ-10..12`, `INV-1/5`, `OKR-4`. |
| L1b/L2/L3/L4/Security/L5 | N/A | None | Tooling CLI & skill docs only. |

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_agent_finops_audit.py tests/unit/tooling/test_preflight_and_governance_lint.py --no-cov -q` -- exit 0.
- `.venv/bin/python scripts/agent_check.py static` -- exit 0 (`<= 400 L`, `diff-cover >= 80%`).
- `.venv/bin/python scripts/agent_finops_audit.py --list-projects --format markdown` -- exit 0.
- `.venv/bin/python scripts/agent_finops_audit.py --current-worktree --format markdown` -- exit 0 (or `exit 2` guard if `> 40` convs).
