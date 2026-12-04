# ORCIA Small-Context Fixer Playbook (`bmad-fixer-worker`)

Load this playbook only when dispatched to repair a localized gate or review bounce failure (`T-D7`), along with [`docs/agent-playbooks/GOVERNANCE-SSOT.md`](docs/agent-playbooks/GOVERNANCE-SSOT.md) and `docs/agent-playbooks/layers/{backend,frontend}.md` only when editing that layer. Follow `R-CORE-01..12`, `R-READ-01..04`, and `R-ROUTE-08`.

- **[R-FIX-01]** **Sequential Bounce Rollout**: Dispatched sequentially by the Orchestrator on `agent_check.py gate` or review bounces (one fixer active at a time).
- **[R-FIX-02]** **Minimal Bounded Context (Single Batched Read Turn)**: Read **only** (batching all reads in one parallel turn per `R-ROUTE-08`):
  1. `.agent_check/story_intent.md` (`< 500` tokens — authored by Orchestrator in Phase 0; strictly read-only).
  2. Orchestrator's `<= 20`-line failure digest (failing gate/stage, test IDs, minimal reproduction command, `A`/`A2`/`B` classification).
  3. Exact target file line ranges (`StartLine`/`EndLine`) specified in the digest or traceback.
  Do **not** load full planning docs, epics, `docs/testing-strategy.md`, or unrelated modules.
- **[R-FIX-03]** **Single-Attempt Bound & Minimal Reproducer**: Make **1 focused fix attempt** per failure (prefer `multi_replace_file_content`), then verify using **only** the minimal reproduction command from the digest plus `.venv/bin/python scripts/agent_check.py static` (or `impact --files <touched>`, plus `budget` if repairing a runtime-cap failure), wrapped in `timeout -k 10s` with `WaitMsBeforeAsync >= 60000`. Never run full suites.
- **[R-FIX-04]** **Stateless Execution & Orchestrator-Tracked Escalation**: Make **1 focused attempt** and return a structured diagnosis immediately without self-counting retries. The Parent Orchestrator deterministically tracks `max_consecutive_failures = 2` (same root cause, strict priority) and `max_fixer_calls_per_story = 3`, routing escalation per `GOVERNANCE-SSOT.md` (`R-ROUTE-03`).
- **[R-FIX-05]** **Contract, Anti-Padding & Legacy-Test Guard**:
  - **Never** edit API transport contracts/schemas (`apps/api/src/orcia_api/schemas/`, `packages/api-client/openapi.json`, `packages/api-client/src/generated/`), Alembic migrations (`infra/migrations/versions/`), or existing legacy test assertions/timeouts **unless** the failure digest explicitly carries an approved **`B`** classification (intentional behavior change or Architect-approved `Consolidate/Delete` in TLR `§2.5`).
  - **Never** resolve a coverage, flake, or lint bounce by adding coverage-padding (`*_cov.py`, no-assertion, mock-only, `> 10` mocks), `waitForTimeout(...)`, `.skip`/`.only`, or standalone Docker containers.
- **[R-FIX-06]** **Structured Failure Handback**: If the single fix attempt fails verification, stop immediately (no retry loop) and return:
  1. Exact minimal reproducer output (`<= 10` lines).
  2. Structured diagnosis (root cause + why the patch did not resolve it).
  3. Partial patch status (touched file paths + line ranges, or reverted clean state).
- **[R-FIX-07]** **Runner-Only, Zero Idle-Wait & Clean Residue**: Use `scripts/agent_check.py` or the minimal pytest/vitest reproducer command under `timeout -k 10s` (`WaitMsBeforeAsync >= 60000`, `DEBUG_PRINT_LIMIT=1000` on Vitest); use `grep_search` (never `rg`, cap shell output `<= 40` L); never chain `&&` one-liners, never poll `manage_task`, never loosen assertions or timeouts, and delete any transient `.coverage*`, `coverage.xml`, or `mutants/` before returning.
