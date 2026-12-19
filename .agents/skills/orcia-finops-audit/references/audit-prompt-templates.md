# ORCIA FinOps Audit Prompt Templates

Copy and paste the matching prompt into a **fresh, read-only session** using a **`fast` / Low-Medium effort** model (target **`35k–75k` WtU**, **3-turn flow**). Each prompt invokes the `orcia-finops-audit` skill and stops cleanly after delivering the report.

---

## A. Single Conversation / Bugfix / Housekeeping Audit

```text
Use the `orcia-finops-audit` skill to run a FinOps forensic audit of conversation `<CONVERSATION_UUID>` (optional commit: `<COMMIT_SHA>`).

Run:
.venv/bin/python scripts/agent_finops_audit.py --conv <CONVERSATION_UUID> --git-commit <COMMIT_SHA> --format markdown

Deliver the reproducible report following `audit-report-template.md` (`<= 1,500` words), copying the CLI Markdown tables verbatim and skipping Step 2 if Step 1 + `#### Anomalies (Max 3)` explains all cliffs. Do not modify files or implement fixes in this session.
```

*(Omit `--git-commit <COMMIT_SHA>` when no commit is associated with the session.)*

---

## B. Story Multi-Session Audit (`Plan + Exec-A + Exec-B`)

```text
Use the `orcia-finops-audit` skill to audit story `<STORY_ID>` across all its sessions (`Plan`, `Exec-A`, `Exec-B`, and any Git housekeeping session).

Run:
.venv/bin/python scripts/agent_finops_audit.py --plan <PATH_TO_PLAN_MD> --conv <EXEC_A_UUID> --conv <EXEC_B_UUID> --stories-count 1 --git-range <BASE_SHA>..<HEAD_SHA> --format markdown

Deliver the reproducible report following `audit-report-template.md`, copying the CLI Markdown tables verbatim and skipping Step 2 if Step 1 + `#### Anomalies (Max 3)` explains all cliffs, highlighting `Q-08` split compliance, `cliff_excess_wtu`, `close-story` retries, and the TLR §3.4 attribution gap. Stop after the report; do not implement fixes here.
```

---

## C. Project / Epic Audit (`--project-name` or `--project-id`)

```text
Use the `orcia-finops-audit` skill to run a FinOps audit of project/epic `<PROJECT_NAME>` (`<STORIES_COUNT>` stories) and evaluate hybrid BMAD + ORCIA efficiency against Wave 3 baselines.

Run:
.venv/bin/python scripts/agent_finops_audit.py --project-name <PROJECT_NAME> --stories-count <STORIES_COUNT> --format markdown

If the workspace guard triggers because the project shares `conversation_summaries.db` with unrelated sessions, stop and report the exact conversation count instead of forcing `--allow-large-project`.
Deliver the reproducible report following `audit-report-template.md` (`<= 2,500` words), copying the CLI Markdown tables verbatim and skipping Step 2 if Step 1 + `#### Anomalies (Max 3)` explains all cliffs, with ranked `P0`/`P1`/`P2` optimization axes and fresh-session handoff prompts. Do not modify files in this session.
```
