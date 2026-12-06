# Hybrid Agentic Efficiency Audit & Remediation Plan

**Reference Session:** `92bf1cec-d5c4-41a4-9ade-fc478d4cc2a9` (2026-12-05, worktree `fix_hermeticity_coverage_cleanup`, base `83bc3c20`, commit `c6ae0b9e`)
**Baseline Governance:** *Consolidated Reference Document — Hybrid Agentic Strategy (BMAD v7.2 + ORCIA Zero-Token Guardrails)*

---

## 1. Objective

Evaluate a real ad-hoc bugfix session against ORCIA's hybrid agentic engineering standards (KV-Cache discipline `Q-08`, zero-token tooling `Q-07` / `R-CORE-01`, attention budgets, and Git worktree isolation) to eliminate avoidable token waste, wall-clock overhead, and operational failures—without relaxing zero-trust quality gates.

---

## 2. Quantitative Analysis

| Metric | Observed in Session | Target / Standard | Status |
| :--- | :--- | :--- | :--- |
| **Total LLM calls** | **64** (`32` `neon-high`, `32` `hydrogen-high`) — 46 for Task 1 alone | `<= 45` coordinator turns; rotate at phase boundaries | **Exceeded (+42%)** |
| **Fresh input tokens (`1.00×`)** | **760,133** (~496,269 from 4 avoidable cache-miss cliffs) | Maximize `cached_input` (`0.10×`) | **High waste (65% avoidable)** |
| **Output tokens (`4.00×`)** | **63,049** (40,732 in Task 1 Plan; 9,333 in step 91 alone) | Target plan `900–1,300` tokens (alert `> 1,600`) | **Over-planning** |
| **Session rotation (`Q-08`)** | **0 rotations** across 5 distinct tasks (fix → commit → merge → cleanup 1 → cleanup 2) | Rotate at Checkpoint 1 and between stories/tasks | **Non-compliant** |
| **Shell & search hygiene** | `16+` `&&` chains, `12+` raw `grep -rn`, `0` calls to `agent_search.py` | No `&&`, bounded 0-token `agent_search.py` | **Non-compliant** |
| **Zero-trust verification** | `agent_check.py full` + `gate --profile pre-merge` (`17/17 PASS`), no `git push` | Independent deterministic gates, no upstream edits | **Compliant** |

### Breakdown of the 4 Cache-Miss Cliffs (~496k Fresh Input Tokens)

1. **Step 94 (Plan `neon-high` → Exec `hydrogen-high`, no `Q-08` rotation):** `132,405` fresh input tokens (`cache_read = 0`). Switching models mid-thread invalidated 100% of the KV-Cache.
2. **Step 134 (Resume after 2m35s failed `agent_check.py full`):** `128,366` fresh input tokens (`cache_read = 19,619`). Background wait evicted ~87% of the warm cache—triggered solely by missing `node_modules` in the worktree.
3. **Step 159 (Reusing 150k+ thread for `git commit`):** `38,087` fresh input tokens + unnecessary Plan→Exec model switch for a 2-command Git task.
4. **Step 197 (Reusing thread after deleting its own CWD worktree):** `197,411` fresh input tokens (`cache_read = 0`) spent on a shell command that immediately failed with `no such directory`.

---

## 3. Key Findings

### Strengths to Preserve
* **Fixture-index discipline & batched reads (`R-READ-03`):** Consulted `tests/README.md` at step 1 and consistently batched 3–6 parallel file reads with near-zero duplicate reads.
* **Non-blocking async execution:** Used `WaitMsBeforeAsync=10000` and `NotificationTimeoutSeconds=600` on long checks (`task-131`, `task-147`, `task-151`) with zero polling loops.
* **Root-cause rigor & zero-trust validation:** Caught import-time `load_orcia_env()` leaks, module-scoped security fixtures, and `tests/README.md` regeneration (`fixture-index`), then validated with hostile Redis env injection, `agent_check.py full`, `gate --profile pre-merge` (`17/17`), and a live `.env` smoke test on `main`.
* **Git safety:** Ran `scripts/init_worktree.sh`, verified `git merge-base --is-ancestor` and working-tree diffs before deleting worktrees, and respected all upstream/push prohibitions.

### Weaknesses to Remediate
1. **Incomplete worktree bootstrap (`scripts/init_worktree.sh`):** Wires `.venv` and `.secrets.baseline`, but does not bootstrap `node_modules`. This caused a cold `full-vitest` failure (`vitest not found`) after 160s of Python tests, wasting ~3m30s, 7 turns, and >130k fresh input tokens (offline `pnpm install` itself took `925 ms`).
2. **Missing `Q-08` session rotation on ad-hoc tasks:** `Q-08` is well codified for `bmad-build*`, but was not applied to an ad-hoc fix session—causing both the 132k Plan→Exec cliff and 150k–197k context carry-over into trivial Git housekeeping.
3. **Over-sized inline plans:** Step 91 emitted `9,333` output tokens (equivalent to ~37k fresh input tokens at `4.00×`) by embedding near-verbatim code instead of writing a concise contract (`<= 1,300` tokens).
4. **Tooling hygiene drift outside `bmad-build`:** Repeated raw `grep -rn` calls (causing a 10 KB truncation at step 79) instead of `scripts/agent_search.py`; `16+` `&&` shell chains; manual `ruff`/`mypy` calls instead of `scripts/agent_check.py static` (leading to two avoidable Ruff `E501`/`I001` retry cycles at steps 115 and 163).
5. **Worktree CWD self-destruction:** Removing the worktree matching the active session `PWD` at step 193 left the session unable to spawn any shell command (`no such directory` at step 198), wasting 197k fresh tokens on the follow-up turn.

---

## 4. Remediation Plan

### R1 — Bootstrap `node_modules` Offline in `scripts/init_worktree.sh`
* **Scope:** `scripts/init_worktree.sh` + unit test in `tests/unit/tooling/test_init_worktree.py`.
* **Change:** In worktree mode (when `package.json` and `pnpm-lock.yaml` exist, `node_modules` is absent, and `pnpm` is available), run `pnpm install --frozen-lockfile --offline` idempotently without mutating `MAIN_ROOT`. Emit a non-fatal warning if the offline store is unavailable so Python-only workflows remain unblocked.
* **Expected impact:** Eliminates cold `full-vitest` failures in fresh worktrees (~3m30s and >130k fresh tokens saved per worktree session).

### R2 — Harden Governance Rules for Ad-Hoc Tasks & Worktree CWD Safety
* **Scope:** `_bmad/custom/rules.toml` and `docs/agent-playbooks/GOVERNANCE-SSOT.md` (and `AGENTS.md` only if strictly needed, preserving `AGENTS.md <= 4,096 B` and cumulative always-on `<= 20,480 B`).
* **Changes:**
  1. **Worktree CWD self-deletion guard:** Forbid deleting the worktree corresponding to the active session's `PWD` without explicitly warning the operator that the session will lose shell execution capability and must be rotated immediately.
  2. **Ad-hoc `Q-08` rotation & compact plan cap:** Recommend rotating to a fresh session before execution when ad-hoc planning exceeds ~40–50k context tokens, keep transition plans concise (`<= 1,300` tokens), and never reuse a heavy coding thread for post-merge Git/worktree housekeeping.
  3. **Ad-hoc tooling reminder:** Explicitly reinforce `scripts/agent_search.py` (over raw `grep -rn`), `scripts/agent_check.py static` (over manual `ruff`/`mypy` loops), and single-command execution (no `&&` chaining) even outside `bmad-build*`.

### R3 — Token Telemetry Visibility (Verify Before Editing)
* **Scope:** `scripts/agent_token_report.py` (+ `scripts/agent_check_lib/token_parser.py` if applicable) and `tests/unit/tooling/test_agent_token_report*.py`.
* **Change:** Check whether `agent_token_report.py` already flags:
  * Mid-session KV-Cache cliffs (e.g., `fresh_input >= 50,000` with `cache_hit_rate < 20%` after turn 1),
  * Raw `grep -rn` / `&&` chaining / missing `agent_search.py` usage.
  * Add lightweight, deterministic warning counters only for gaps not already covered.

### R4 — Mandatory Deterministic Verification
* All modified Python files `<= 400` lines, passing `ruff check`, `ruff format --check`, and `mypy --strict`.
* `.venv/bin/python scripts/check_agent_rules.py` (`AGENTS.md <= 4,096 B`, always-on `<= 20,480 B`, unique `[R-*-NN]` IDs).
* `.venv/bin/python scripts/lint_agent_governance.py` (includes `resolve_config.py --check` and `resolve_customization.py --check`).
* `.venv/bin/pytest --no-cov -q tests/unit/tooling/test_init_worktree.py tests/unit/tooling/test_agent_rules_and_fixture_index.py tests/unit/tooling/test_preflight_and_governance_lint.py`.
* `.venv/bin/python scripts/agent_check.py full` and `.venv/bin/python scripts/agent_check.py gate --profile pre-merge`.
* No edits under `_bmad/method/` or `.agents/skills/bmad-*`; no `git push`.
