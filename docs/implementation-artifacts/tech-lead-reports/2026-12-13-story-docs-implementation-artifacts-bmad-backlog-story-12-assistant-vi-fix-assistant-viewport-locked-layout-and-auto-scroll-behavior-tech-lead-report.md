---
date: 2026-12-13
story: "docs/implementation-artifacts/bmad/backlog/story-12-assistant-viewport-layout-and-autoscroll.md"
domain: "General (feature)"
summary: "Restore the 100dvh flex/height chain across SpaceLayoutGuardView and ModuleWorkspaceView, preserve the mobile maxHeight fallback in InboxFeaturePanel, and harden useAssistantPinnedScroll triggers, pr…"
status: built
route: dispatch
baseline_commit: "ec3ab4a953a0914a3ee5fff72b594db4eea3c1d5" # pragma: allowlist secret
review_loop_iteration: 0
---

# docs/implementation-artifacts/bmad/backlog/story-12-assistant-viewport-layout-and-autoscroll.md — Fix Assistant viewport-locked layout and auto-scroll behavior

- **Date**: 2026-12-13
- **Story / Sprint Key**: `docs/implementation-artifacts/bmad/backlog/story-12-assistant-viewport-layout-and-autoscroll.md`
- **Capability(ies)**: `CAP-075`, `CAP-160` — **Checklist:** sync `docs/product/capabilities.yaml` and verify `pnpm site:check`
- **Author / Context**: Restore the 100dvh flex/height chain across SpaceLayoutGuardView and ModuleWorkspaceView, preserve the mobile maxHeight fallback in InboxFeaturePanel, and harden useAssistantPinnedScroll triggers, programmatic scroll guarding, rAF pin checks, and thread/reset pin resets. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** `CAP-075`, `CAP-160`, `REQ-01`..`REQ-10`, `AD-17`, `R-CORE-02`, `R-CORE-11`

**Problem:** Missing flex/height classes break the Assistant `100dvh` layout chain, mobile forces `fullHeightCanvas={true}`, and `useAssistantPinnedScroll` misses triggers, false-unpins on large chunks, skips `rAF` pin checks, and ignores thread switches.

**Approach:** Restore flex height chain (no `overflow-hidden`), pass `fullHeightCanvas={!isMobile}` and `activeConversationId`, and harden `useAssistantPinnedScroll`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** Keep non-assistant `<main>` scroll, mobile `calc(100dvh - 190px)` fallback, Assistant card styling, `AD-17` tests, and `<= 400` L per file (`R-CORE-11`).

**Never:** Add `overflow-hidden` to `SpaceLayoutGuardView`, suppress manual scroll-up unpinning, or `git push`.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Targeted Vitest suites (apps/web/src/__tests__/assistant-space-canvas-and-ux-fixes.test.tsx and packages/ui/src/__tests__/assistant-workspace-core.test.tsx), frontend typecheck/lint, and agent_check static/impact pass.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Expected | Guard |
|---|---|---|---|
| REQ-01..03 | Desktop Assistant | `flex h-full min-h-0 flex-1 flex-col` (no `overflow-hidden`); `flex-1` bounds stream, `Historique`, footer | None |
| REQ-04..05 | Non-assistant / mobile | `<main>` `overflow-y-auto`; mobile `fullHeightCanvas={false}` -> `calc(100dvh - 190px)` | Restore `innerWidth` |
| REQ-06..09 | Triggers, chunk, `rAF`, up | Expanded triggers + `ResizeObserver` scroll; `>48px` chunk keeps pin; `rAF` checks pin; `>48px` up unpins | Cleanup on unmount |
| REQ-10 | Pin reset | `resetSignal` or `Historique` switch resets pin to `true` | None |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] Add `REQ-01`..`REQ-10` Vitest regression tests (`<= 400` L).
- [x] Fix flex/height chain, mobile fallback, and `useAssistantPinnedScroll`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Target Files / Scope | Rationale / Invariant |
|---|---|---|---|
| L1a | N/A | None | Frontend layout/scroll fix only; no Python units |
| L1b | N/A | None | No API schema or HTTP client changes |
| L2 | N/A | None | No DB, Redis, SeaweedFS, or backend changes |
| L3 | N/A | None | No DBOS/Dramatiq workflow or queue changes |
| L4 | N/A | None | No LLM/RAG pipeline or prompt changes |
| Security | N/A | None | No auth, RBAC, tenant, or secret changes |
| L5 | Extend | `packages/ui/src/__tests__/assistant-workspace-core.test.tsx`, `apps/web/src/__tests__/assistant-space-canvas-and-ux-fixes.test.tsx` | Verifies `REQ-01`..`REQ-10` layout, mobile fallback, triggers, guards, `rAF`, resets |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `N/A (not run)`
- **Tier-1 Branch Coverage (`coverage-gate`)**: `N/A (not run)`
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 2.76 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/mypy --strict apps/api apps/wor…` |
| `lint-tests` | `PASS` | 0 | 9.13 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.23 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/python -m pytest tests/unit/tes…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.57 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/python -m pytest tests/unit/tes…` |
| `lint-imports` | `PASS` | 0 | 0.39 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/python scripts/lint_spine.py --…` |
| `rules-lint` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/python scripts/check_agent_rule…` |
| `governance-lint` | `PASS` | 0 | 2.55 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/python scripts/lint_agent_gover…` |
| `fixture-index` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/python scripts/generate_test_fi…` |
| `openapi-check` | `PASS` | 0 | 10.75 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/python scripts/export_openapi.p…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-assistant-viewport-autoscroll/.venv/bin/python scripts/generate_vitest_…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `5,601,391` / `1,473,114` |
| Weighted Cost / Pro Share | `1,516,020.85` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `91.0%` / `3.5%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `d3cdbf4d-8af7-4fe9-b13b-3624b7855804, de17220d-5b33-4faa-851c-0efedd99afea` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 25 | 3,689,869 | 92.0% | 36,720 | 783,301.90 | 51.7% |
| `gemini-4-hydrogen-tiered-high` | 15 | 759,259 | 88.4% | 16,010 | 219,046.20 | 14.4% |
| `gemini-4-neon-high` | 15 | 1,152,263 | 89.9% | 30,679 | 513,672.75 | 33.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 7 | 1,005,731 |
| `other_tool` | 3 | 340,927 |
| `read_docs` | 1 | 19,762 |
| `read_src` | 14 | 925,900 |
| `read_test` | 8 | 599,754 |
| `run_test_or_check` | 2 | 323,766 |
| `shell_explore` | 13 | 1,397,280 |
| `write_docs` | 2 | 330,379 |
| `write_src` | 1 | 108,298 |
| `write_test` | 4 | 549,594 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- `quick` (`flash`) on `.agent_check/tmp/diff-ec3ab4a953a0.diff`: `0 high`, `0 medium`, `1 low` (`assistant-workspace-core.test.tsx:29` duplicate spread -> removed, re-verified).
