---
date: 2026-12-21
story: "S1-4"
domain: "UI Foundation & Shell"
summary: "Update `FourZoneTopHeaderSection` with SVG `brandLogo`, `text-sm` breadcrumbs, deduplicated `⌘K` trigger, backend-persisted theme toggle, and `OrciaButton` Help control while preserving `FourZoneNoti…"
status: done
route: dispatch
baseline_commit: "713d194cc4197f69c01a58eafd808a366a81daa5" # pragma: allowlist secret
review_loop_iteration: 0
---

# S1-4 — Align TopBar Brand Mark Quick Theme Toggle Compact Search Trigger and Help Button

- **Date**: 2026-12-21
- **Story / Sprint Key**: `S1-4`
- **Capability(ies)**: `E01-REQ-08`, `E01-REQ-09`, `E01-REQ-12`
- **Author / Context**: Update `FourZoneTopHeaderSection` with SVG `brandLogo`, `text-sm` breadcrumbs, deduplicated `⌘K` trigger, backend-persisted theme toggle, and `OrciaButton` Help control while preserving `FourZoneNotificationsDrawer`, then run Epic 1 pre-merge and E2E gates. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Align `FourZoneTopHeaderSection` toward `ORCIA-DS@42855a5` (`TopBar.tsx`) by replacing the literal single-letter brand badge with the `w-7 h-7` SVG `brandLogo` mark, upgrading breadcrumbs to `text-sm`, deduplicating the `⌘K` search trigger label, adding a backend-persisted quick Theme toggle wired to `useSidebarAccountSettings`, upgrading the Help toggle to `OrciaButton` (`compass` icon + `orcia-ds-btn-cobalt-outline` active state), and using the `menu` mobile icon — while preserving `FourZoneNotificationsDrawer` (SSE, claim/release, `/activity` link) and all RGAA 4.1 / E2E `data-testid` contracts.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: TopBar tests confirm theme toggle persistence via `useSidebarAccountSettings`, intact notifications drawer, and Epic 1 passes `gate --profile pre-merge` plus Playwright specs `00, 11, 23, 29, 30`.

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
| L1a | N/A | None | No Python kernel/domain/backend code modified in this UI-only story. |
| L1b | Extend | `packages/ui/src/__tests__/story-s1-4-topbar-alignment.test.tsx`, `apps/web/src/__tests__/story-s1-4-topbar-theme-persistence.test.tsx` | New Vitest suites cover `E01-REQ-08` (SVG `brandLogo`, `text-sm` breadcrumb, deduplicated `⌘K`, `OrciaButton` Help guard, `topbar-theme-toggle` optimistic update + rollback + `PATCH /api/v1/users/me/preferences`) and `E01-REQ-09` (`FourZoneNotificationsDrawer` continuity). |
| L2 | N/A | None | No HTTP route, DB schema, or SQLAlchemy repository changes; existing `PATCH /api/v1/users/me/preferences` contract is reused unchanged. |
| L3 | N/A | None | No DBOS workflow, Dramatiq actor, or Redis stream changes. |
| L4 | N/A | None | No LLM prompt, tool, or deterministic cassette changes. |
| Security | N/A | None | No auth, RBAC, OIDC, or secret handling changes; `readOnlyObserver` header in `useSidebarAccountSettings` and `/help` disabled guard remain preserved. |
| L5 | N/A | None | Deferred to Epic 1 closure (`E01-REQ-12`: Playwright specs `00, 11, 23, 29, 30` and `gate --profile pre-merge`); `bilingualI18nHelpers.ts` search expectation updated proactively. |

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
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.70 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 8.81 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.39 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.29 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.36 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.43 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.65 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `6,300,458` / `1,879,075` |
| Weighted Cost / Pro Share | `1,273,020.00` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `92.6%` / `6.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `35ecd637-ce14-40c2-b6fc-3f64f33bcff5, eb5d8991-4288-49a8-9d91-4eea2999fd63` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 18 | 966,774 | 89.8% | 14,795 | 244,927.70 | 19.2% |
| `gemini-helium-high` | 42 | 5,333,684 | 93.1% | 40,730 | 1,028,092.30 | 80.8% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `manage_task` | 1 | 134,620 |
| `no_tool_turn` | 7 | 992,113 |
| `other_tool` | 2 | 233,555 |
| `read_docs` | 2 | 172,590 |
| `read_src` | 18 | 1,162,719 |
| `read_test` | 4 | 285,079 |
| `run_test_or_check` | 8 | 1,195,138 |
| `shell_explore` | 10 | 1,066,913 |
| `write_docs` | 3 | 413,851 |
| `write_src` | 2 | 245,022 |
| `write_test` | 3 | 398,858 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
