---
id: 4
type: story
title: "Harden orcia-finops-audit CLI and Skill Self-FinOps"
parent: "epic-agent-gates-and-finops-closure-hardening"
covers: [REQ-10, REQ-11, REQ-12]
okrs: [OKR-4]
invariants: [INV-1, INV-5]
context:
  - scripts/agent_finops_audit.py
  - scripts/agent_check_lib/finops_audit_meta.py
  - scripts/agent_check_lib/finops_audit_render.py
  - scripts/agent_check_lib/finops_audit_forensics.py
  - scripts/agent_check_lib/token_discovery.py
  - .agents/skills/orcia-finops-audit/SKILL.md
  - .agents/skills/orcia-finops-audit/references/audit-report-template.md
  - .agents/skills/orcia-finops-audit/references/audit-prompt-templates.md
  - tests/unit/tooling/test_agent_finops_audit.py
  - tests/unit/tooling/test_preflight_and_governance_lint.py
after: [3]
refined: true
hitl: false
risk: medium
---

# Harden orcia-finops-audit CLI and Skill Self-FinOps

## Description

Fix 4 cuts `orcia-finops-audit` epic audits from `10` turns / `236k` WtU to `<= 3` turns / `38k–55k` WtU by adding `--current-worktree` and `--list-projects` to `scripts/agent_finops_audit.py` and tightening the ORCIA-owned skill protocol.

## Requirements

- **REQ-10 (OKR-4) — Exact Worktree Resolution & Active-Conv Exclusion:** Add `--current-worktree` and `--list-projects` to `agent_finops_audit.py`, matching the Git worktree root via exact normalized URI path then exact URI basename segment (never substring), and excluding active `ANTIGRAVITY_CONVERSATION_ID` (plus its subagents) before `--max-project-convs`.
- **REQ-11 (OKR-4) — Turn-1 Template Read & Tool Bans:** Harden `SKILL.md` (and sync template C in `audit-prompt-templates.md` to `--current-worktree`) to batch-read `audit-report-template.md` on Turn 1, forbid `agent_finops_audit.py --help`, raw `grep`/`rg` (`R-CORE-12`), and ad-hoc `sqlite3` queries against `conversation_summaries.db`, cap output at `<= 2,500` tokens, and advise `fast` (`quick`) or `standard` Low-Medium effort.
- **REQ-12 (OKR-4) — `L1a` Tests & Path Hygiene:** Test `--current-worktree`, `--list-projects`, exact-basename collision protection (`ORCIA` vs `ORCIA-source-code-rag`), active-conv exclusion, mutual exclusivity, and preserve zero home-directory literal paths across the exact `7` files checked by `test_no_hardcoded_home_paths_in_new_files`.

## Impact Analysis & Adjusted Plan

1. **Substring Collision Bug (`finops_audit_meta.py`):** `resolve_project_by_name` checks `query in ws_uri.lower()`, so basename `ORCIA` falsely matches `ORCIA-source-code-rag` and selects the higher-count wrong project. Add `resolve_current_worktree_root()` (`git rev-parse --show-toplevel`, fallback `cwd`) and `resolve_project_by_worktree(db_path, worktree_root)` matching exact normalized URI path first, then exact basename segment, failing closed (`exit 2`, suggesting `--list-projects`) on no match.
2. **Active-Conv & Subagent Exclusion:** Filter `active_conv` out of `proj_convs` BEFORE `--max-project-convs` and pass filtered conv IDs to `discover_transcript_files` (never unfiltered `project_id`) so the audit does not measure itself; record `excluded_active_conv_id` in `scope`. Reject `--current-worktree` combined with `--project-id` or `--project-name` (`exit 2`).
3. **Standalone `--list-projects` & Line Caps (`INV-1`):** Add `list_projects(db_path)` in `finops_audit_meta.py` (`275` L) and `format_projects_markdown(projects)` in `finops_audit_render.py` (`170` L) supporting `--format markdown|json` and `--output`, keeping `agent_finops_audit.py` (`337` L) `<= 400 L`.
4. **Existing Test Couplings:** Preserve all `9` tokens checked by `test_lot2_rotation_async_tlr_guardrails_and_finops_audit_skill` (`fast`, `Low-Medium`, `35k`, `75k`, `3-turn`, `verbatim`, `1,500`, `2,500`, `read-only`) in both `SKILL.md` and `audit-prompt-templates.md`. Keep the exact `7` target files in `test_no_hardcoded_home_paths_in_new_files` free of literal `/home/` strings.
5. **Skill Ownership Boundary:** `orcia-finops-audit` is ORCIA-owned (not a virgin upstream BMAD template), so direct edits to `SKILL.md` and `audit-prompt-templates.md` are valid.
6. **Shared-Workspace Guard Note:** Running `agent_finops_audit.py --current-worktree --format markdown` inside a shared workspace with `> 40` convs is expected to trip `--max-project-convs=40` cleanly unless overridden or run in a dedicated epic worktree.

## Invariants & Boundaries

- Binding: `INV-1`, `INV-5`.
- Never fall back to substring matching in `--current-worktree`, never bypass `--max-project-convs` implicitly, never add literal home-directory paths, and keep modified Python modules `<= 400 L`.

## Verification

| Case | Scenario | Expected | Check |
| --- | --- | --- | --- |
| REQ-10 | DB has `ORCIA` and `ORCIA-source-code-rag` | `--current-worktree` selects exact match; excludes active conv before cap | `L1a` `test_agent_finops_audit.py` |
| REQ-10 | `--list-projects` + mutual-exclusivity errors | Lists projects in `markdown`/`json`; conflicting flags exit `2` | `L1a` `test_agent_finops_audit.py` |
| REQ-11 | Inspect `SKILL.md` & `audit-prompt-templates.md` | Turn-1 template read, explicit bans, `<= 2,500` cap, all `9` tokens kept | `L1a` `test_preflight_and_governance_lint.py` |
| REQ-12 | `test_no_hardcoded_home_paths_in_new_files` | `len(targets) == 7` with zero home-directory literals | `L1a` `test_agent_finops_audit.py` |

Verify: AD-17 layers: `tooling` (`L1a` only; `api`/`core`/`connectors`/`web`: N/A). Run `.venv/bin/pytest tests/unit/tooling/test_agent_finops_audit.py tests/unit/tooling/test_preflight_and_governance_lint.py -q`, `.venv/bin/python scripts/agent_check.py static`, `.venv/bin/python scripts/agent_finops_audit.py --list-projects --format markdown`, and `.venv/bin/python scripts/agent_finops_audit.py --current-worktree --format markdown`.

## References

- epic — `docs/implementation-artifacts/bmad/epic-agent-gates-and-finops-closure-hardening/epic-agent-gates-and-finops-closure-hardening.md`, `REQ-10..REQ-12`
