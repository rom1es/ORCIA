---
date: 2026-12-20
story: "S1-3"
domain: "UI Foundation & Shell"
summary: "Align `FourZoneSidebarRail` and mode panels with inline Space-mode collapse, 64px collapsed Space Switcher, `+` button, and indicator dots, adding `Mon Glossaire` and `Processus` entries and `Mon Tra…"
status: done
route: dispatch
baseline_commit: "d30b0fa519d1c0737b07338b6e7151e374134c08" # pragma: allowlist secret
review_loop_iteration: 0
---

# S1-3 — Align Contextual Sidebar Collapse Collapsed Controls and Navigation Labels

- **Date**: 2026-12-20
- **Story / Sprint Key**: `S1-3`
- **Capability(ies)**: `E01-REQ-06`, `E01-REQ-07`
- **Author / Context**: Align `FourZoneSidebarRail` and mode panels with inline Space-mode collapse, 64px collapsed Space Switcher, `+` button, and indicator dots, adding `Mon Glossaire` and `Processus` entries and `Mon Travail` labels while keeping `SidebarAccountPopover` and real RBAC. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Align `FourZoneSidebarRail`, `ContextualSidebarPlatformMode`, `ContextualSidebarSpaceMode`, `SpaceSwitcherPopover`, and FR/EN contextual shell labels with `ORCIA-DS@42855a5`'s `Sidebar.tsx` layout without copy-pasting or weakening ORCIA's real auth, RBAC, Day-0 disabled tooltips, or `SidebarAccountPopover`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Sidebar unit tests confirm expanded and collapsed controls, updated FR/EN labels, zero demo role switcher, and intact `SidebarAccountPopover` plus Day-0 disabled tooltips.

### 1.4 I/O, Edge Cases & Design Notes
_No I/O matrix recorded in plan._
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- _None._

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Rationale |
| --- | --- | --- | --- |
| L1a | Extend | `apps/web/src/components/shellPresets.ts`, `packages/ui/src/primitives/FourZoneShellTypes.ts` | Pure label/routing mapping checks and icon maps verified via Vitest. |
| L1b | Extend | `packages/ui/src/__tests__/story-33-1-contextual-shell-and-drawer.test.tsx`, `apps/web/src/__tests__/direction-c-shell-mobile-companion-and-dynamic-help.test.tsx`, `apps/web/src/__tests__/shell-day0-and-f5-navigation.test.tsx` | jsdom tests cover `E01-REQ-06a/b` (inline collapse, `64px` switcher/plus/dots, FR/EN labels) and `E01-REQ-07` (`SidebarAccountPopover`, zero demo role switcher). |
| L2 | N/A | None | No backend API, SQLAlchemy schema, or worker changes. |
| L3 | N/A | None | No HTTP contract or OpenAPI client changes; existing routes reused until `S4.1`/`S5.2`. |
| L4 | N/A | None | No LLM, prompt, or cassette behavior touched. |
| Security | N/A | None | No auth, RBAC, or secret-handling logic changed; `SidebarAccountPopover` and `admin` gating preserved and asserted in L1b. |
| L5 | N/A | None | Playwright Shell E2E baseline/post-epic gate (`00, 11, 23, 29, 30`) executes at Epic 1 close (`S1.4`/`INV-7`); no new route or E2E selector added in S1.3. |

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
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.83 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 8.68 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.42 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.98 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.43 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.43 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.59 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `7,883,661` / `2,530,875` |
| Weighted Cost / Pro Share | `1,469,861.20` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.6%` / `5.8%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `9c9ebfc5-0f28-45e5-b73a-2a537a1a1c0c, fcd5d911-f071-4f30-9f5d-050db0dd5104` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 18 | 1,042,229 | 90.2% | 13,815 | 251,449.40 | 17.1% |
| `gemini-helium-high` | 48 | 6,841,432 | 94.1% | 42,736 | 1,218,411.80 | 82.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 8 | 1,266,841 |
| `other_tool` | 2 | 239,894 |
| `read_docs` | 1 | 17,972 |
| `read_src` | 22 | 1,621,880 |
| `read_test` | 6 | 720,776 |
| `run_test_or_check` | 8 | 1,332,155 |
| `shell_explore` | 10 | 1,280,852 |
| `write_docs` | 5 | 796,523 |
| `write_src` | 1 | 128,824 |
| `write_test` | 3 | 477,944 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
