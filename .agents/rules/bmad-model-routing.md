---
trigger: always_on
---

# BMAD Model Routing & Token Discipline

- **[R-ROUTE-01]** **Thin Orchestrator (Zero Direct Coding/Test-Chasing)**: Parent reads only `docs/` indexes/stories (`sprint-status.yaml`, `docs/product/capabilities-index.md`, target `docs/planning-artifacts/epics/epic-NN.md`, target TLR). **NEVER** full-read `epics.md`, `capabilities.yaml`, `architecture.md`, or `docs/testing-strategy.md`, **NEVER** edit `apps/`/`packages/`/`tests/` directly (except `<= 2`-file trivial doc/config fixes), and **NEVER** run iterative test/fix loops in the parent thread. Delegate `> 2`-file exploration to `bmad-scout` (`flash`).
- **[R-ROUTE-02]** **Mandatory Lot-Bounded Delegation**:
  - `bmad-scout` (`flash`, read-only): codebase/log exploration and existing test-reuse inventory (`<= 25` turns).
  - `bmad-dev-worker` (`flash`): ALL implementation & test writing, split by bounded layer/lot (`<= 12` files or `<= 50` turns per worker — e.g. 1 backend worker, 1 UI/web worker — never one giant multi-layer worker).
  - `bmad-fixer-worker` (`flash`): ALL test/lint/typecheck failures (from either dev or verifier runs), sequential 1 at a time, `<= 3` calls/story.
  - `bmad-architect-worker` (`pro`, docs-only): pre-impl TLR + Test Delta plan gate & post-impl `git diff` `VALIDATE` review (`<= 20` turns).
- **[R-ROUTE-03]** **Strict 2-Failure `pro` Escalation**: After 2 consecutive failures on the same root cause, stop immediately and escalate a concise 3-point diagnostic (command/error, root cause, attempts/blocker) to `pro`. Takes strict priority over remaining fixer budget.
- **[R-ROUTE-04]** **Disk Handoff & Compact Output**: Pass plans, `.agent_check/story_intent.md`, TLRs, and failure logs by path; zero conversational filler. Always run pytest/vitest with compact flags (`-q --tb=short` / `--reporter=dot`) or inspect only failing summaries—never dump full passing logs into context.
- **[R-ROUTE-05]** **Role Playbooks & Scoped GitNexus**: Workers load only their playbook (`docs/agent-playbooks/{coder,fixer,verifier,architect}.md` + needed `layers/{backend,frontend}.md`) and follow `R-CORE-12`. Run GitNexus `impact` only on modified **exported/shared** symbols (skip new files & private local helpers).
- **[R-ROUTE-06]** **Context Cap**: Keep every individual thread (parent and each subagent) under `~60` turns. On heavy `CHANGES_REQUIRED` reviews after `> 80` parent turns, commit WIP and remediate in a fresh session/worker from the review findings only.
- **[R-ROUTE-07]** **Story Execution Protocol**: On any story execution request (e.g., `"lance 33.2b"` or `"execute story XX.Y"`), parent loads `docs/agent-playbooks/orchestrator.md` once and follows its phase pipeline strictly.
