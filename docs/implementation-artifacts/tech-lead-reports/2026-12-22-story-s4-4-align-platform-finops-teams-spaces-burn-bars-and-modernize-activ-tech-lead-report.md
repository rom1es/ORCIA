---
date: 2026-12-22
story: "S4.4"
domain: "ui"
summary: "Align Platform FinOps Teams-Spaces Burn Bars and Modernize Activity Audit Ledger UI"
status: done
route: dispatch
baseline_commit: "001c605e89048e7d49ad0a52cdb9905ee5dd9759" # pragma: allowlist secret
review_loop_iteration: 0
---

# S4.4 — Align Platform FinOps Teams-Spaces Burn Bars and Modernize Activity Audit Ledger UI

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S4.4`
- **Capability(ies)**: `none`
- **Author / Context**: Align Platform FinOps Teams-Spaces Burn Bars and Modernize Activity Audit Ledger UI | Risk: Standard (`medium`)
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
| Layer | Action | Target(s) | Justification / Invariant |
| --- | --- | --- | --- |
| L1a Unit (TS / Vitest) | `create` | `apps/web/src/__tests__/story-s4-4-finops-activity-alignment.test.tsx` | Verifies `79%` cobalt vs `85%` amber burn bars, `Par équipe`/`Par espace` search filtering, integrated header, 4 KPIs, budget modal continuity, `/activity` dense table, filters, and JSON/MD provenance export (`E04-REQ-06a`, `E04-REQ-06b`, `OKR-4`) |
| L1b Integration (PG18/Redis) | `n/a` | N/A | UI-only alignment; zero backend/API/schema changes |
| L2 Contract / OpenAPI | `n/a` | N/A | Zero API schema changes |
| L3 E2E (Playwright) | `n/a` | N/A (deferred to S4.6 Epic gate) | Existing testids preserved for specs `07, 11, 12, 13, 20` (`INV-4`, `INV-7`) |
| L4 LLM / Cassette | `n/a` | N/A | No LLM workflow changes |
| Security (RBAC / Audit) | `n/a` | N/A | Existing RBAC, scope pills, and provenance/audit invariants preserved without new auth surfaces |
| L5 Perf / Budget | `n/a` | N/A | Static client-side table rendering over existing dashboard/audit data; no new network calls or queries |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/story-s4-4-finops-activity-alignment.test.tsx` | Created | `+213 / -0` |
| `apps/web/src/features/finops/index.tsx` | Modified | `+2 / -0` |
| `apps/web/src/features/finops/useFinopsDashboardController.ts` | Modified | `+55 / -0` |
| `apps/web/src/generated/orciaSiteManifest.ts` | Modified | `+2 / -1` |
| `apps/web/src/i18n/locales/activity_labels.ts` | Modified | `+16 / -0` |
| `apps/web/src/i18n/locales/finops_labels.ts` | Modified | `+6 / -1` |
| `apps/web/src/i18n/locales/finops_labels_en.ts` | Modified | `+25 / -0` |
| `apps/web/src/i18n/locales/finops_labels_fr.ts` | Modified | `+25 / -0` |
| `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/tickets/story-align-platform-finops-teams-spaces-burn-bars-and-modernize-a-plan.md` | Created | `+73 / -0` |
| `docs/site-catalog/index.html` | Modified | `+1 / -1` |
| `packages/ui/src/index.ts` | Modified | `+7 / -0` |
| `packages/ui/src/primitives/ActivityLogEventsList.tsx` | Modified | `+156 / -72` |
| `packages/ui/src/primitives/ActivityLogExplorerView.tsx` | Modified | `+47 / -50` |
| `packages/ui/src/primitives/activityLogHelpers.ts` | Modified | `+8 / -0` |
| `packages/ui/src/primitives/finops/FinopsDashboardTypes.ts` | Modified | `+55 / -1` |
| `packages/ui/src/primitives/finops/FinopsGovernanceDashboardView.tsx` | Modified | `+178 / -72` |
| `packages/ui/src/primitives/finops/FinopsTeamsAndSpacesTab.tsx` | Created | `+339 / -0` |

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
| `ruff-format` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 1.02 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 12.98 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 17.64 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.47 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.64 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.37 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.24 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 14.52 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.19 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `13,170,274` / `1,871,444` |
| Weighted Cost / Pro Share | `3,008,954.60` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.4%` / `5.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `53b7e980-9c46-45fd-891b-fd58cdac688a, 57abd5db-dc0c-4132-aab6-e682cf9feb9b, 5c270168-19c4-4119-a253-7102231c1e93, c49f8b70-6520-49d9-871c-4…` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 31 | 1,090,942 | 87.9% | 17,713 | 298,557.20 | 9.9% |
| `gemini-4-neon-high` | 25 | 2,390,405 | 91.5% | 42,867 | 889,687.20 | 29.6% |
| `gemini-helium-high` | 76 | 9,688,927 | 94.5% | 93,413 | 1,820,710.20 | 60.5% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 14 | 1,732,915 |
| `other_tool` | 18 | 2,378,093 |
| `read_docs` | 5 | 265,241 |
| `read_src` | 42 | 2,817,657 |
| `read_test` | 9 | 911,006 |
| `run_test_or_check` | 7 | 636,128 |
| `shell_explore` | 24 | 2,717,266 |
| `write_docs` | 3 | 335,212 |
| `write_src` | 8 | 1,052,446 |
| `write_test` | 2 | 324,310 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
