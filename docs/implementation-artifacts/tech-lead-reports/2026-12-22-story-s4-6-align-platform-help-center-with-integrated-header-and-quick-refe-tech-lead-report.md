---
date: 2026-12-22
story: "S4.6"
domain: "ui"
summary: "Align Platform Help Center with Integrated Header and Quick Reference Shortcuts Cards"
status: done
route: dispatch
baseline_commit: "4d81f639667c9f0e5beacff44ea6b09fc8752ffb" # pragma: allowlist secret
review_loop_iteration: 0
---

# S4.6 — Align Platform Help Center with Integrated Header and Quick Reference Shortcuts Cards

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S4.6`
- **Capability(ies)**: `none`
- **Author / Context**: Align Platform Help Center with Integrated Header and Quick Reference Shortcuts Cards | Risk: Standard (`low`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`low`)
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
| L1a Unit (TS / Vitest) | `create` | `apps/web/src/__tests__/story-s4-6-help-center-alignment.test.tsx` | Verifies `E04-REQ-08`: integrated header, 3 CTAs (`<= 1` primary), command palette modal open, help drawer preference toggle with Zone 4 suppressed, `/showcase` navigation, 2-column Quick Reference & `<kbd>` cards above dynamic article, zero raw `**`/backticks, EN/FR localization, intact `resolveContextualHelp`, admin Redis cache metadata, rollback controls, and banner. Plus full `pnpm --filter @orcia/web test`. |
| L1b Integration (PG18/Redis) | `n/a` | N/A | UI-only change; no backend/DB/Redis schema modifications. |
| L2 Contract / OpenAPI | `n/a` | N/A | Zero API schema changes (`@orcia/api-client` untouched). |
| L3 E2E (Playwright) | `n/a` | N/A (deferred to Phase 2 `E04-REQ-09`) | Existing specs `07, 11, 14, 15, 16, 21, 23, 29, 31` run in Phase 2 (`E04-REQ-09`). |
| L4 LLM / Cassette | `n/a` | N/A | No DB/Redis/LLM orchestration changes. |
| Security (RBAC / Audit) | `n/a` | N/A | Admin Redis cache metadata (`showTechnicalMetadata`), rollback controls, and Zone 4 suppression invariants preserved; static/DS/i18n checks enforced via `gate --profile post-worker`. |
| L5 Perf / Budget | `n/a` | N/A | Client-side layout and static shortcut reference rendering over existing `resolveContextualHelp` flow; no new network calls or queries. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/story-s4-6-help-center-alignment.test.tsx` | Created | `+189 / -0` |
| `apps/web/src/components/ShellContainer.tsx` | Modified | `+4 / -1` |
| `apps/web/src/components/shellNavigationContext.ts` | Modified | `+4 / -0` |
| `apps/web/src/i18n/locales/ontology_glossary_labels.ts` | Modified | `+43 / -0` |
| `apps/web/src/routes/SettingsIamOrganizationSection.tsx` | Modified | `+6 / -3` |
| `apps/web/src/routes/__root.tsx` | Modified | `+1 / -1` |
| `apps/web/src/routes/help.tsx` | Modified | `+139 / -31` |
| `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/tickets/story-align-platform-help-center-with-integrated-header-and-quick-plan.md` | Created | `+47 / -0` |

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
| `mypy` | `PASS` | 0 | 0.97 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 13.02 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 17.89 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.57 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.56 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.08 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.35 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.25 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 14.73 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `9,919,954` / `2,279,357` |
| Weighted Cost / Pro Share | `2,633,088.70` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `91.5%` / `6.1%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `164b8405-02a0-4dc8-8477-9cc633c464b8, 26836e08-775a-4742-94bc-4a0f44706e75, 57abd5db-dc0c-4132-aab6-e682cf9feb9b, 62217680-7af1-492b-b831-5…` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 51 | 2,693,919 | 91.5% | 34,378 | 612,335.20 | 23.3% |
| `gemini-4-neon-high` | 25 | 2,390,405 | 91.5% | 42,867 | 889,687.20 | 33.8% |
| `gemini-helium-high` | 50 | 4,835,630 | 91.5% | 69,325 | 1,131,066.30 | 43.0% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 19 | 1,702,830 |
| `other_tool` | 19 | 2,243,146 |
| `read_docs` | 6 | 295,017 |
| `read_src` | 29 | 1,501,313 |
| `read_test` | 15 | 1,176,831 |
| `run_test_or_check` | 10 | 769,432 |
| `shell_explore` | 16 | 1,136,877 |
| `write_docs` | 2 | 59,117 |
| `write_src` | 6 | 702,297 |
| `write_test` | 4 | 333,094 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
