---
name: orcia-bugfix
description: Investigate and fix bugs in ORCIA under FinOps discipline
---

# ORCIA Surgical Bugfix Protocol (Wave 3 FinOps)

## Mode A — Diagnosis & Implementation (Default)

### Phase 1 — Bounded Root-Cause Diagnosis (`< 60k` tokens, `<= 12` turns)
1. **Search Before Reading:** Use `.venv/bin/python scripts/agent_search.py --pattern "<regex>" --path <dir>` (exact flag is `--pattern`, NEVER `--query`; no raw `grep`/`rg` or full-file reads).
2. **Delegate Heavy Exploration:** If root cause spans `> 3` files or crosses API + Frontend, spawn **one** `research` (`flash`) subagent to return exact file paths, line ranges, and root cause.
3. **Scope Gate:**
   - **Small fix (`<= 4` files AND `<= 200` inserted LOC, no auth/workspace/guard/schema changes):** Proceed directly to Phase 2 in this session (single `exit_plan_mode`, `<= 25` execution turns).
   - **Broad, large, or sensitive fix (`> 4` files OR `> 200` inserted LOC OR touching auth, workspace/`PRIVATE` isolation, lifecycle guards, prompts, or DB):** Write a compact `< 1,000`-token plan to `.agent_check/tmp/bugfix-plan.md` (target line ranges + test delta) and **STOP** so implementation runs in a fresh session.

### Phase 2 — Surgical Implementation & Verification (`<= 25` turns)
1. **Zero Read & Write Waste (`R-READ-01` / `R-EDIT-01`):**
   - Read only targeted slices (`StartLine = prev_EndLine + 1`, zero confirmatory post-edit `read_file`).
   - **NEVER** overwrite a `> 100`-line file with `write_file` on test failure — patch with `edit_file`.
   - Keep every modified production file `<= 400` lines.
2. **Regression Tests:** Cover the bug and key edge cases (workspace/scope isolation, error handling, empty/disabled states) in the canonical test layer.
3. **Strictly Sequential Verification (NO parallel background fan-out, NO `&&` chains):**
   - `.venv/bin/python scripts/agent_check.py fmt-fix <modified_py_files>` (if Python files touched).
   - Run **one** targeted test command (e.g. `.venv/bin/pytest -q <exact_tests>` or `pnpm --filter <pkg> test <exact_test>`).
   - `.venv/bin/python scripts/agent_check.py gate --profile post-worker --files <modified_files>` (if backgrounded, end turn cleanly with no filler message).
4. **Stop Cleanly:**
   - **Small low-risk fix:** Verify `git status --porcelain` and commit cleanly (no `git push`).
   - **Broad/large/sensitive fix:** **STOP** after `gate --profile post-worker` passes. Hand off to a fresh **Mode B (Exec-B)** session.

## Mode B — Exec-B Closure (Fresh Session for Broad/Sensitive Fixes)
1. Run `.venv/bin/python scripts/agent_check.py stage-diff --base HEAD`.
2. Run `edge-case-hunter` and `verification-gap` (`flash`) in parallel anchored strictly on the staged diff + `diff-*-signatures.md`.
3. Fix valid High/Medium findings (`edit_file` only), run `agent_check.py fmt-fix` on touched Python files, and run `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --files <modified_files>`.
4. Once `pre-merge` passes, verify `git status --porcelain` and commit cleanly (no `git push`).
