---
date: 2026-12-22
story: "S4.2"
domain: "ui"
summary: "Align Platform Cockpit with 3-Tab Integrated Header Search-Window Toolbar and 5-Column Tables"
status: done
route: dispatch
baseline_commit: "9a11635bf8a42e7826f2481af2b2ce313eeb9c10" # pragma: allowlist secret
review_loop_iteration: 0
---

# S4.2 — Align Platform Cockpit with 3-Tab Integrated Header Search-Window Toolbar and 5-Column Tables

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S4.2`
- **Capability(ies)**: `none`
- **Author / Context**: Align Platform Cockpit with 3-Tab Integrated Header Search-Window Toolbar and 5-Column Tables | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
_No intent section recorded._

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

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
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| `L1a` Unit / Component | `create` | `apps/web/src/__tests__/story-s4-2-cockpit-alignment.test.tsx`; existing `cockpit-decision-hub.test.tsx`, `story-33-4`, `story-25-3`, `story-25-1`, `wave0-lot2`, `story-29-6`, `shell-desktop-viewport-scroll-lock-audit` | Verifies integrated header + role badge, 3-tab navigation, unified search + `24h`/`7j` toolbar filtering, compact `h-1` onboarding bar with `aria-label` + cross-role copy request, clickable 5-col tables, inline Tie-Break, Focus Workshop Redis lock, Human-Led anchor, and `/activity` link (`E04-REQ-03`, `E04-REQ-04`). |
| `L1b` Contract / Snapshot | `n/a` | None | Zero API schema, OpenAPI, or capability catalog route changes (`/cockpit` route unchanged). |
| `L2` API / DB Integration | `n/a` | None | Zero backend, API, or PG18 migration changes; reuses existing `listProcessPendingRuns` and governance poll endpoints. |
| `L3` Service / Workflow Integration | `n/a` | None | Zero worker, Dramatiq, or DBOS workflow changes; UI-only alignment. |
| `L4` E2E (Playwright) | `n/a` | Preserved specs `01, 03, 05, 07, 10, 11, 19, 23` | Existing `data-testid`s (`cockpit-page-header`, `cockpit-block-accostage`, `cockpit-block-decisions`, `cockpit-calm-orientation-panel`, `cockpit-activity-feed-section`, `cockpit-activity-window-24h/7d`, `cockpit-run-card-*`, `cockpit-decision-card-*`, `accostage-blocked-copy-btn-*`) preserved; full Playwright gate runs post-Epic 4 (`INV-7`). |
| `Security` RBAC / Authz | `extend` | `story-33-4-cockpit-decision-hub-and-finops.test.tsx`, `wave0-lot2-banner-and-accostage-privacy.test.tsx` | Preserves non-admin PII stripping in onboarding banner and blocked prerequisite copy request (`INV-4`). |
| `L5` Perf / Visual / Static | `extend` | `agent_check.py gate --profile post-worker --auto-format --story-id S4.2` | Static checks, typecheck (`@orcia/ui`, `@orcia/web`), Vitest UI audits, zero raw hex/`rgba()`/`text-white`/`lucide-react`, file size `<= 400` L, and `i18n` parity pass (`9/9`). |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/story-s4-2-cockpit-alignment.test.tsx` | Created | `+249 / -0` |
| `apps/web/src/components/ModuleWorkspaceView.tsx` | Modified | `+4 / -2` |
| `apps/web/src/features/cockpit/CockpitHeaderAndToolbar.tsx` | Created | `+179 / -0` |
| `apps/web/src/features/cockpit/CockpitRunsSection.tsx` | Modified | `+175 / -136` |
| `apps/web/src/features/cockpit/index.tsx` | Modified | `+222 / -95` |
| `apps/web/src/features/cockpit/useCockpitDecisionHubData.ts` | Modified | `+2 / -0` |
| `apps/web/src/i18n/locales/feature_cockpit_gates_labels.ts` | Modified | `+31 / -0` |
| `apps/web/src/i18n/locales/feature_cockpit_gates_labels_en.ts` | Modified | `+32 / -0` |
| `apps/web/src/i18n/locales/feature_cockpit_gates_labels_fr.ts` | Modified | `+32 / -0` |
| `apps/web/src/routes/__root.tsx` | Modified | `+1 / -1` |
| `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/tickets/story-align-platform-cockpit-with-3-tab-integrated-header-search-w-plan.md` | Created | `+62 / -0` |
| `packages/ui/src/primitives/CockpitDecisionsCard.tsx` | Modified | `+112 / -68` |
| `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` | Modified | `+22 / -1` |
| `packages/ui/src/primitives/StreamlinedCockpitView.tsx` | Modified | `+8 / -0` |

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
| `ruff-check` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.94 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 13.08 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 17.64 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.51 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.69 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.51 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.24 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 14.75 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `8,564,471` / `1,823,354` |
| Weighted Cost / Pro Share | `1,970,161.30` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.3%` / `4.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `4367237f-9f2d-4b71-8866-d2d92a1fa328, 57abd5db-dc0c-4132-aab6-e682cf9feb9b, cc7346b2-dbdc-485f-bc63-04a5a7aa6095` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 6 | 160,102 | 73.0% | 6,650 | 81,540.60 | 4.1% |
| `gemini-4-neon-high` | 18 | 1,231,701 | 89.6% | 27,711 | 523,746.90 | 26.6% |
| `gemini-helium-high` | 56 | 7,172,668 | 94.4% | 71,778 | 1,364,873.80 | 69.3% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 11 | 1,489,386 |
| `other_tool` | 7 | 641,108 |
| `read_docs` | 5 | 295,699 |
| `read_src` | 21 | 1,533,625 |
| `read_test` | 5 | 459,816 |
| `run_test_or_check` | 9 | 1,067,699 |
| `shell_explore` | 12 | 1,689,589 |
| `write_docs` | 2 | 338,606 |
| `write_src` | 6 | 753,104 |
| `write_test` | 2 | 295,839 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
