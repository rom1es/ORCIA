---
trigger: always_on
---

# BMAD Model Routing & Token Discipline

Canonical ceilings, AD-17 targets, review cadence (`T-D3`), and escalation rules live in [`docs/agent-playbooks/GOVERNANCE-SSOT.md`](docs/agent-playbooks/GOVERNANCE-SSOT.md).

- **[R-ROUTE-01]** **Thin Orchestrator (Zero Direct Coding/Test-Chasing)**: Parent reads only `docs/` indexes/stories (`sprint-status.yaml`, `docs/product/capabilities-index.md`, target `docs/planning-artifacts/epics/epic-NN.md`, target TLR). **NEVER** full-read `epics.md`, `capabilities.yaml`, `architecture.md`, or `docs/testing-strategy.md`, **NEVER** edit `apps/`/`packages/`/`tests/` directly (except `<= 2`-file trivial doc/config fixes), and **NEVER** run iterative test/fix loops in the parent thread. Delegate `> 2`-file exploration to `bmad-scout` (`flash`).
- **[R-ROUTE-02]** **Mandatory Lot-Bounded Delegation**:
  - `bmad-scout` (`flash`, read-only): targeted exploration **after** deterministic `.venv/bin/python scripts/scout_pack.py` (`<= 10` turns; `<= 20` max on large unknown domains).
  - `bmad-dev-worker` (`flash`): ALL implementation & test writing, split by bounded layer/lot (`<= 12` files or `<= 50` turns per worker — e.g. 1 backend worker, 1 UI/web worker — never one giant multi-layer worker).
  - `bmad-fixer-worker` (`flash`, stateless): ALL localized gate/review/build bounce failures, sequential `1` at a time (`1` focused attempt/call; Orchestrator tracks `<= 3` calls/story per `GOVERNANCE-SSOT.md`).
  - `bmad-architect-worker` (`pro`, docs-only): pre-impl TLR + Test Delta plan gate and `T-D3` post-impl filtered `git diff` `VALIDATE` review per `GOVERNANCE-SSOT.md` (`<= 20` turns; zero code edits or `run_command`).
- **[R-ROUTE-03]** **Deterministic 2-Failure Escalation**: The Orchestrator tracks consecutive failures (`max_consecutive_failures = 2` on the same root cause, taking strict priority over remaining fixer budget). Workers stop on 2 consecutive same-root-cause failures and return a concise 3-point diagnostic (command/error, root cause, attempts/blocker). Route design/contract ambiguity to `bmad-architect-worker` (`pro`, docs-only diagnosis report under `docs/`); escalate code/runtime/environment execution blockers to the human operator / parent planning turn (never assign code edits or `run_command` to a `docs-only` agent).
- **[R-ROUTE-04]** **Disk Handoff & Compact Output**: Pass plans, `.agent_check/story_intent.md` (authored by Orchestrator in Phase 0; read-only for workers), TLRs, and failure logs by path; zero conversational filler. Always run pytest/vitest with compact flags (`-q --tb=short` / `--reporter=dot`) or inspect only failing summaries—never dump full passing logs into context.
- **[R-ROUTE-05]** **Role Playbooks & Scoped GitNexus**: Workers load only `docs/agent-playbooks/GOVERNANCE-SSOT.md` and their role playbook (`docs/agent-playbooks/{orchestrator,coder,fixer,architect}.md` + needed `layers/{backend,frontend}.md`), following `R-CORE-12`. Run GitNexus `impact` only on modified **exported/shared** symbols (skip new files & private local helpers).
- **[R-ROUTE-06]** **Parent Ceiling (`<= 45` Turns) & KV-Cache Phase Rotation**: Keep parent orchestrator threads `<= 45` turns (rotate to a fresh conversation at `> 45` turns, passing only TLR and review paths). Rotate sessions at phase boundaries, Plan/Execution switches, stories, and after idle gaps per `GOVERNANCE-SSOT.md`.
- **[R-ROUTE-07]** **Story Execution Protocol**: On any story execution request (e.g., `"lance 33.2b"` or `"execute story XX.Y"`), parent loads `docs/agent-playbooks/orchestrator.md` once and follows its phase pipeline strictly.
- **[R-ROUTE-08]** **Tool Batching, Shell Hygiene & Zero Idle-Wait Turns**:
  - **Batch parallel calls**: Issue independent `read_file`/`view_file`/`grep_search` calls in a single turn; prefer `multi_replace_file_content` over sequential single-hunk edits; never re-read an unchanged file or line range already in context.
  - **Zero `rg` & bounded search**: Use native `grep_search` (never invoke `rg` via `run_command` — not installed). When shell search is unavoidable, use `git grep -n` or `grep -rn ... | head -n 40`.
  - **Avoid premature backgrounding (`no_tool_turn`)**: Set `WaitMsBeforeAsync >= 60000` on `< 60 s` checks (`typecheck`, `lint_tests.py`, `agent_check.py static`, targeted pytest/vitest) so they finish synchronously without wasting an empty "waiting..." turn.
