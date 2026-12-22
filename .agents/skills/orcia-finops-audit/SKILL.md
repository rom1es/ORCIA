---
name: orcia-finops-audit
description: >-
  Run reproducible, low-token FinOps forensic audits of ORCIA agent conversations,
  stories, epics, or projects using scripts/agent_finops_audit.py against Wave 3
  baselines. Use when the user asks to audit token consumption, WtU cost, KV-cache
  cliffs, hybrid BMAD/ORCIA efficiency, or optimization axes for a conversation UUID,
  plan file, or project.
---

# ORCIA FinOps Audit Protocol

Audit conversations, stories, epics, or projects deterministically in a **3-turn flow** (`2–3` turns typical; `<= 4` turns hard cap) by delegating all transcript parsing, Wave 3 compliance checks, KV-cache cliff attribution, and TLR §3.4 gap math to `scripts/agent_finops_audit.py`.

## Self-FinOps Budget

- **Recommended model profile:** `fast` (`quick` / `standard` Low-Medium effort) targeting **`35k–75k` WtU** for routine single-conversation audits
- **Turns:** `3-turn` flow (`Turn 1` batch-read `audit-report-template.md` in parallel with running the single CLI command -> `Turn 2` optional bounded drill-down if `#### Anomalies (Max 3)` leaves an unexplained cliff -> `Turn 3` deliver report & clean stop; `<= 4` turns hard cap)
- **Peak context:** `< 50k` tokens
- **Cost ceiling:** `< 150k` WtU (single conversation) / `< 250k` WtU (project or epic)
- **Mode:** Strictly read-only. Never call `exit_plan_mode`, edit code, run `git commit`/`merge`, or chain implementation into an audit conversation (`Q-08` / `Q-08b`).

## Workflow

### Step 1 — Turn-1 Batch: Template Read + One Deterministic Forensic Command

On **Turn 1**, read [audit-report-template.md](./references/audit-report-template.md) **in parallel** with running **one** CLI command (zero `&&` chains, no deferred template reads):

```bash
# Recommended for current worktree / epic audits (exact URI path then basename; auto-excludes active conv)
.venv/bin/python scripts/agent_finops_audit.py --current-worktree --stories-count <N> --format markdown

# List available projects sorted by (-count, project_id) when --current-worktree reports no match
.venv/bin/python scripts/agent_finops_audit.py --list-projects --format markdown

# Single conversation (or comma-separated / repeated --conv for Plan + Exec-A + Exec-B)
.venv/bin/python scripts/agent_finops_audit.py --conv <uuid> --format markdown

# Single conversation paired with its commit or range (adds WtU / 1k LOC)
.venv/bin/python scripts/agent_finops_audit.py --conv <uuid> --git-commit <sha> --format markdown

# Story plan frontmatter (`plan_conv_id`) + Exec UUID(s)
.venv/bin/python scripts/agent_finops_audit.py --plan <path-to-plan.md> --conv <exec_uuid> --stories-count 1 --format markdown

# Fallback project name/UUID lookup (guarded by --max-project-convs=40; avoid substring collisions)
.venv/bin/python scripts/agent_finops_audit.py --project-name <name> --stories-count <N> --format markdown
.venv/bin/python scripts/agent_finops_audit.py --project-id <project_uuid> --stories-count <N> --format markdown
```

Use `--format json --output .agent_check/tmp/finops-audit.json` only if saving machine-readable output for comparison. Do **not** read the full JSON dump back into context when Markdown output suffices.

### Step 2 — Bounded Drill-Down (Optional, Max 1-2 Commands)

Run **only** when Step 1 + `#### Anomalies (Max 3)` leaves an unexplained `other_cold_miss` cliff, a `FAIL`/`P0` anomaly, or an unclear error sample that requires exact step context:

- Inspect only the flagged step window (e.g., 1 short Python snippet reading `step_index` in `[S-2, S+2]` from `~/.gemini/antigravity/brain/<uuid>/.system_generated/logs/transcript.jsonl`).
- Optionally run `git log -n 5 --oneline --stat` if commit attribution is missing.
- Skip Step 2 entirely when the forensic bundle already explains every cliff and cost driver.

### Step 3 — Deliver Reproducible Report & Clean Stop

1. Format the final answer strictly using [audit-report-template.md](./references/audit-report-template.md) and **copy CLI Markdown tables verbatim** from `scripts/agent_finops_audit.py` (no recalculation or resynthesis).
2. Enforce output budget: `<= 1,500` words for single-conversation audits, `<= 2,500` tokens (`<= 2,500` words max) for project/epic audits.
3. End with copy-pasteable fresh-session remediation prompt(s) for any actionable `P0`/`P1` item, then stop cleanly.

For standardized user requests, share or reuse [audit-prompt-templates.md](./references/audit-prompt-templates.md).

## Hard Guardrails

- **No redundant rediscovery or ad-hoc DB probing:** Do not run `agent_finops_audit.py --help` or `agent_token_report.py --help`, do not run ad-hoc `sqlite3` queries against `conversation_summaries.db` (use `--current-worktree` or `--list-projects`), and do not read `docs/strategy/strategie-agentique-hybride.md`, `scripts/agent_check_lib/token_parser.py`, `scripts/agent_token_report.py`, or `model-catalog.toml` just to look up flags, weights, or Wave 3 thresholds — `scripts/agent_finops_audit.py` encodes them canonically.
- **No raw `grep`/`rg` (`R-CORE-12`):** Never invoke raw `grep` or `rg` shell commands; use `.venv/bin/python scripts/agent_search.py --pattern "<regex>" --path <dir>` if searching is ever needed (never `--query`).
- **No scope creep:** Never implement fixes, open branches, or commit inside the audit thread. Hand off to a fresh session.
