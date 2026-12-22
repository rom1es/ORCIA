---
name: orcia-run-epic
description: >-
  Orchestrate multi-story BMAD epics via run_workflow using
  docs/agent-playbooks/epic-run-workflow-template.md as single source of truth.
  Use when asked to execute, run, or orchestrate a multi-story BMAD epic.
---

# ORCIA Run-Epic Orchestrator

Orchestrate multi-story BMAD epics through `run_workflow` using `docs/agent-playbooks/epic-run-workflow-template.md` as the single source of truth. Never duplicate its Python script here and never edit virgin upstream `.agents/skills/bmad-*` or `bmod-*` files (`INV-4`).

## Step 1 — Turn-1 Batched Discovery

In a single turn, read `docs/agent-playbooks/epic-run-workflow-template.md`, the target `epic-*.md`, and its ticket files under `tickets/`.
- Extract the topological story order and `after: [...]` dependency graph dynamically from ticket frontmatter.
- Derive epic paths, ticket paths, domain, active branch, and base SHA at runtime — never hardcode story IDs, epic paths, or branch names.

## Step 2 — Generate & Run `run_workflow` Script

Write the parameterized workflow script to the conversation scratch directory strictly from `docs/agent-playbooks/epic-run-workflow-template.md` (no ad-hoc prompt structure), then launch it with `run_workflow(ScriptPath=...)`. Preserve all five invariants:

1. **Pre-closure rotation (`Q-08` / `R-CORE-13`):** Run `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id <id>`, `.venv/bin/python scripts/agent_check.py stage-diff --base <sha>`, and one `quick` flash review (`<= 15–20` turns anchored on `.agent_check/tmp/diff-*.diff`). Whenever context exceeds `100k–120k` tokens or `40–45` turns, hand off `close-story` and Step 9 (`9a`–`9d` separate git commands) to a fresh closure worker receiving only `{plan_file}` and `.agent_check/gate_verdict.json`.
2. **Plan & TLR attribution:** Record `plan_conv_id` and `baseline_revision` (`# pragma: allowlist secret`) in every `*-plan.md`, and pass all relevant conversation UUIDs in `--conv` to `close-story`.
3. **Tool hygiene (`R-CORE-12`):** Zero `&&` shell chains, zero raw `grep`/`rg` (use `.venv/bin/python scripts/agent_search.py`), and never run `git push`.
4. **Fail-fast hotfix isolation (`Q-08` / `Q-08b`):** Delegate any story or Phase 2 fail-fast fix to a fresh `quick` (`model="flash"`) worker via `run_quick_hotfix(...)` — never edit code or run fix loops inside the orchestrator thread.
5. **Post-epic audit handoff:** Once Phase 2 (`gate --profile pre-merge`) completes cleanly, print the exact fresh-session FinOps audit command and stop:

```bash
.venv/bin/python scripts/agent_finops_audit.py --conv <orchestrator_uuid> --stories-count <N> --git-range <base>..<head> --format markdown
```

## Hard Guardrails

- Keep `AGENTS.md` untouched (`<= 4096 B`) and use repo-relative paths only (zero literal host home paths).
- Run independent stories only when their `after: [...]` dependencies are satisfied; serialize shared-worktree (`workspace="inherit"`) mutations.
