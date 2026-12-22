# Epic `run_workflow` Orchestration Template

Canonical template for multi-story UI epic execution via `run_workflow` (Epics 4–5 and subsequent epics). Never edit virgin upstream `.agents/skills/bmad-*` or `.agents/skills/bmod-*` files (`INV-4`); team overrides live in `_bmad/custom/`.

## Mandatory Hardening Rules

1. **Fresh Closure Worker Handoff (`100k–120k` tokens or `40–45` turns):** When a story worker approaches or exceeds `100k–120k` tokens or `40–45` turns (or when `tokens_used(worker)["total_tokens"] >= 100_000`), stop cleanly after `gate --profile post-worker` / `static` and `quick` review pass, set `needs_closure_handoff: true`, and spawn a fresh **Closure Worker** receiving only `{plan_file}` and `.agent_check/gate_verdict.json` (plus `{story_id}`, `{domain}`, `{baseline_sha}`) to run `agent_check.py close-story` (omitting short `NotificationTimeoutSeconds` or setting `>= 600`) and Step 9 (`9a`–`9d`) as four separate `run_command` calls (never chained with `&&`, never `git push`).
2. **Explicit `R-CORE-12` Tool Hygiene:** Zero `&&` chains in `run_command`; use `.venv/bin/python scripts/agent_search.py` instead of raw `grep`/`rg`; run `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id <story_id>` / `.venv/bin/python scripts/agent_check.py static` before `close-story`.
3. **Capped `quick` Review Subagent (`<= 15–20` turns):** Stage the diff via `.venv/bin/python scripts/agent_check.py stage-diff --base <baseline_sha>` and invoke `TypeName="research"`, `Model="flash"` capped at `<= 15–20` turns, anchored strictly on `.agent_check/tmp/diff-*.diff` (inspection-only; no `static`, `pytest`, `ruff`, `mypy`, or full-file re-reads).
4. **Fail-Fast Hotfix Delegation (`Q-08` / `Q-08b`):** Never edit source or test files directly inside the paused orchestrator thread on a story or Phase 2 failure. Delegate any fail-fast hotfix to a fresh `quick` worker (`model="flash"`, `workspace="inherit"`) with only the failing diagnostic and target file paths.
5. **Story-Scoped Telemetry Attribution (Zero Orchestrator Double-Counting):** Story workers and closure workers MUST record **only their own story-scoped worker/planner/closure UUIDs** in `plan_conv_id`, `exec_conv_ids`, and `close-story --conv` — **never** pass the shared epic orchestrator UUID into per-story `close-story` invocations (the shared orchestrator is already attributed once at epic level via `agent_finops_audit.py --conv <orchestrator_uuid>`).
6. **In-Workflow Epic-Done Bookkeeping (Thin Orchestrator `<= 60k` Context):** Run final epic-done bookkeeping (marking `epic-*.md` `status: done`, committing cleanly, verifying `git status --porcelain` is empty) inside the `run_workflow` script itself via a fresh worker so the parent orchestrator stays thin (`<= 60k` context) and avoids `> 5 min` `idle_ttl_expiry` wakeups.

## Parameterized `run_workflow` Python Template

Copy to the conversation scratch directory and customize `INITIATIVE_DIR`, `EPIC_DIR`, `STORY_ORDER`, `DOMAIN`, and `PLAYWRIGHT_E2E_CMD` before calling `run_workflow(ScriptPath=...)`.

```python
import json

INITIATIVE_DIR = "docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment"
EPIC_DIR = f"{INITIATIVE_DIR}/tickets/<epic-slug>"
EPIC_MD = f"{EPIC_DIR}/<epic-slug>.md"
STORY_ORDER = ["S4.1", "S4.2"]
DOMAIN = "ui"
CLOSURE_TOKEN_THRESHOLD = 100_000
PLAYWRIGHT_E2E_CMD = "pnpm --filter @orcia/web test:e2e <spec-paths>"

STORY_SCHEMA = {
    "type": "object",
    "properties": {
        "story": {"type": "string"},
        "passed": {"type": "boolean"},
        "needs_closure_handoff": {"type": "boolean"},
        "plan_path": {"type": "string"},
        "baseline_sha": {"type": "string"},
        "commit_sha": {"type": "string"},
        "summary": {"type": "string"},
        "blocking_error": {"type": "string"},
    },
    "required": [
        "story",
        "passed",
        "needs_closure_handoff",
        "plan_path",
        "baseline_sha",
        "commit_sha",
        "summary",
        "blocking_error",
    ],
}

CLOSURE_SCHEMA = {
    "type": "object",
    "properties": {
        "story": {"type": "string"},
        "passed": {"type": "boolean"},
        "commit_sha": {"type": "string"},
        "tlr_path": {"type": "string"},
        "blocking_error": {"type": "string"},
    },
    "required": ["story", "passed", "commit_sha", "tlr_path", "blocking_error"],
}

HOTFIX_SCHEMA = {
    "type": "object",
    "properties": {
        "fixed": {"type": "boolean"},
        "modified_paths": {"type": "array", "items": {"type": "string"}},
        "verification": {"type": "string"},
        "blocking_error": {"type": "string"},
    },
    "required": ["fixed", "modified_paths", "verification", "blocking_error"],
}


def build_story_prompt(story_id: str, story_path: str, plan_path: str) -> str:
    return f"""Implement {story_id} on the active feature branch (`workspace="inherit"`).

### Mandatory Tool & Session Hygiene (`R-CORE-12`, `Q-08`)
- NEVER chain commands with `&&` in `run_command`; execute one command per call.
- NEVER use raw `grep`/`rg`; use `.venv/bin/python scripts/agent_search.py`.
- Run `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id {story_id}` (and `.venv/bin/python scripts/agent_check.py static` when needed) before `close-story`.
- Stage diff via `.venv/bin/python scripts/agent_check.py stage-diff --base <baseline_sha>` and launch one `quick` review subagent (`TypeName="research"`, `Model="flash"`) capped at `<= 15–20` turns, anchored strictly on `.agent_check/tmp/diff-*.diff` (inspection-only; no `static`/`pytest`/`ruff`/`mypy`, no full-file re-reads).
- **Pre-closure handoff trigger:** If context exceeds `100k–120k` tokens or `40–45` turns after `gate --profile post-worker` / `static` and `quick` review pass, DO NOT run `close-story` or Step 9 here. Set `needs_closure_handoff: true`, `passed: true`, and stop cleanly with `{plan_path}` and `.agent_check/gate_verdict.json` updated on disk.

### Steps
1. Read `{EPIC_MD}` and `{story_path}`; run `.venv/bin/python scripts/agent_check.py preflight --story {story_path}`.
2. Capture `baseline_sha` with `git rev-parse HEAD` and confirm `git status --porcelain` is clean.
3. Author `{plan_path}` with frontmatter (`baseline_revision`, `plan_conv_id`, optional `exec_conv_ids`, `status: in-progress`) and `### AD-17 Test Delta`. Record **only** story-scoped worker/planner/closure UUIDs — **never** the shared epic orchestrator UUID.
4. Implement in TDD within `<= 400 L` per file and all project design-system/i18n/RGAA invariants.
5. Run targeted tests, `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id {story_id}`, `.venv/bin/python scripts/agent_check.py stage-diff --base <baseline_sha>`, and capped `quick` flash review (`<= 15–20` turns on `.agent_check/tmp/diff-*.diff`).
6. If context is still `< 100k` tokens and `< 40` turns, run `close-story` passing **only** story-scoped worker/planner/closure UUIDs in `--conv` (never the shared epic orchestrator UUID; omit `NotificationTimeoutSeconds` or set `>= 600`) and Step 9 (`9a`–`9d` as four separate `run_command` calls, never `&&`, never `git push`). Otherwise return `needs_closure_handoff: true`.
"""


def build_closure_prompt(story_id: str, plan_file: str, domain: str, baseline_sha: str) -> str:
    return f"""Closure worker for {story_id} (`Q-08` / `Q-08b` fresh context).

Inputs ONLY:
- Plan file: `{plan_file}`
- Gate verdict: `.agent_check/gate_verdict.json`
- Story ID: `{story_id}`, domain: `{domain}`, baseline SHA: `{baseline_sha}`

Execute sequentially as separate `run_command` calls (NEVER chain with `&&`, NEVER run `git push`):
1. Read `{plan_file}` and `.agent_check/gate_verdict.json` once; verify `post-worker` / `static` passed.
2. Run `.venv/bin/python scripts/agent_check.py close-story --plan {plan_file} --story {story_id} --domain {domain} --base-rev {baseline_sha} --conv <story_scoped_uuids>` (record ONLY story-scoped worker/planner/closure UUIDs in `plan_conv_id`, `exec_conv_ids`, and `--conv` — NEVER pass the shared epic orchestrator UUID; omit `NotificationTimeoutSeconds` or set `>= 600`; never poll).
3. Step 9 (`9a`–`9d` four separate `run_command` calls):
   - `9a`: `git add` generated TLR, `docs/implementation-artifacts/tech-lead-reports/README.md`, and modified story/catalog files.
   - `9b`: `git diff --cached --quiet` (exit `0` skips `9c`; exit `1` runs `9c`).
   - `9c`: Conditional `git commit -m "feat(ui): ... ({story_id})"` (never `git push`).
   - `9d`: `git status --porcelain` (verify empty).
4. Call `finish` with the closure result.
"""


async def run_quick_hotfix(diagnostic: str, target_paths: list[str]) -> dict:
    """Delegate any fail-fast hotfix to a fresh quick worker (Q-08 / Q-08b)."""
    paths_block = "\n".join(f"- `{p}`" for p in target_paths)
    prompt = f"""Fresh `quick` hotfix worker (`Q-08` / `Q-08b` — never patch in paused orchestrator).

Diagnostic:
{diagnostic}

Target paths:
{paths_block}

Rules (`R-CORE-12`): zero `&&` chains; use `.venv/bin/python scripts/agent_search.py` instead of raw `grep`/`rg`; run targeted verification and `.venv/bin/python scripts/agent_check.py static` before finishing. Never run `git push`.
"""
    return await agent(
        prompt=prompt, schema=HOTFIX_SCHEMA, role="Quick Hotfix", model="flash", workspace="inherit"
    )


def build_epic_bookkeeping_prompt(epic_md: str) -> str:
    return f"""Fresh epic-done bookkeeping worker (keep parent orchestrator `<= 60k` context, avoiding `> 5 min` `idle_ttl_expiry` wakeups).

Rules (`R-CORE-12`): zero `&&` chains; never run `git push`.
1. Update `{epic_md}` frontmatter to `status: done` (only after Phase 2 `gate --profile pre-merge` passes).
2. Stage and commit `{epic_md}` as separate `run_command` calls (`git add`, `git commit -m "chore(bmad): mark epic done"`).
3. Verify `git status --porcelain` is empty and return status.
"""


# Example Phase 1 execution pattern:
# worker = agent(role=f"Story {sid}", workspace="inherit")
# res = await worker(build_story_prompt(sid, story_path, plan_path), STORY_SCHEMA)
# usage = tokens_used(worker)
# if res["passed"] and (res["needs_closure_handoff"] or usage["total_tokens"] >= CLOSURE_TOKEN_THRESHOLD):
#     closed = await agent(
#         prompt=build_closure_prompt(sid, res["plan_path"], DOMAIN, res["baseline_sha"]),
#         schema=CLOSURE_SCHEMA,
#         role=f"Closure {sid}",
#         workspace="inherit",
#     )
# elif not res["passed"]:
#     # Delegate hotfix instead of editing inside the paused orchestrator thread.
#     hotfix = await run_quick_hotfix(res["blocking_error"], [story_path])
```

## Phase 2 Notes

- After all stories pass with clean commits, spawn a fresh Phase 2 worker to run `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` and stop (`R-CORE-12`).
- If Phase 2 fails, delegate remediation via `run_quick_hotfix(...)` rather than editing inside the orchestrator thread.
- Run final epic-done bookkeeping (`build_epic_bookkeeping_prompt(EPIC_MD)`) **inside the `run_workflow` script itself** after Phase 2 passes so the parent orchestrator stays thin (`<= 60k` context) and avoids `> 5 min` `idle_ttl_expiry` wakeups; the orchestrator only prints `.venv/bin/python scripts/agent_finops_audit.py --conv <orchestrator_uuid> --stories-count <N> --git-range <base>..<head> --format markdown` and stops.
