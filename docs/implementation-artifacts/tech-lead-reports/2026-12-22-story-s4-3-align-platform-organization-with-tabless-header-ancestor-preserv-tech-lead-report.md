---
date: 2026-12-22
story: "S4.3"
domain: "ui"
summary: "Align Platform Organization with Tabless Header Ancestor-Preserving Search and Icon-Action Cards"
status: done
route: dispatch
baseline_commit: "9b984b2c888e17aee05aaad32c9051568a181295" # pragma: allowlist secret
review_loop_iteration: 0
---

# S4.3 — Align Platform Organization with Tabless Header Ancestor-Preserving Search and Icon-Action Cards

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S4.3`
- **Capability(ies)**: `none`
- **Author / Context**: Align Platform Organization with Tabless Header Ancestor-Preserving Search and Icon-Action Cards | Risk: Standard (`medium`)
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
| `L1a` Unit / Component | `create` | `apps/web/src/__tests__/story-s4-3-organization-alignment.test.tsx`; updated `story-17-2-org-hierarchy-and-modals.test.tsx`, `shell-settings-packs-and-activity.test.tsx`; existing `story-29-6`, `story-20-1`, `story-s4-1`, `page-header-structure-and-visual-grammar-audit`, `day0-modal-and-settings-auth-token-wiring`, `shell-org-and-workspaces-studio`, `packages/ui/src/__tests__/icon-registry-centralization.test.tsx` | Verifies tabless `OrciaIntegratedPageHeader`, removed Glossary tab with preserved `/organization?tab=glossary -> /glossary` redirect, ancestor-preserving search + count, `cornerDownRight`/`userPlus` icons, `32x32` icon actions, disabled delete icon + tooltip on parent units, ontology lead badges, read-only dimming, and intact member/invite/delete modals (`E04-REQ-05`, `E04-REQ-05a`, `E04-REQ-05b`). |
| `L1b` Contract / Snapshot | `n/a` | None | Zero API schema, OpenAPI, or capability catalog route changes (`/organization` route and redirect unchanged). |
| `L2` API / DB Integration | `n/a` | None | Zero backend, API, or PG18 migration changes; reuses existing `/api/v1/org-units` endpoints. |
| `L3` Service / Workflow Integration | `n/a` | None | Zero worker, Dramatiq, or DBOS workflow changes; UI-only alignment. |
| `L4` E2E (Playwright) | `n/a` | Preserved specs `07, 11, 14, 15, 16, 21, 23, 29, 31` | Existing `data-testid`s and `/organization?tab=glossary` redirect preserved; full Playwright gate runs post-Epic 4 (`INV-7`). |
| `Security` RBAC / Authz | `extend` | `story-s4-3-organization-alignment.test.tsx`, `story-29-6-spaces-org-help-and-secondary-convergence.test.tsx`, `story-20-1-mon-organisation-and-scoped-activity.test.tsx` | Preserves `capabilitiesById`, `ontologyLeadUserIds`, read-only ancestor/sibling dimming, and hidden write icons for `TEAM_LEAD`/`OBSERVER` (`INV-4`). |
| `L5` Perf / Visual / Static | `extend` | `agent_check.py gate --profile post-worker --auto-format --story-id S4.3` | Static checks, typecheck (`@orcia/ui`, `@orcia/web`), Vitest UI audits, zero raw hex/`rgba()`/`text-white`/`lucide-react`, file size `<= 400` L, and `i18n` parity pass (`9/9`). |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx` | Modified | `+3 / -4` |
| `apps/web/src/__tests__/story-17-2-org-hierarchy-and-modals.test.tsx` | Modified | `+4 / -5` |
| `apps/web/src/__tests__/story-s4-3-organization-alignment.test.tsx` | Created | `+258 / -0` |
| `apps/web/src/features/admin/organization/orgTreeHelpers.ts` | Modified | `+63 / -0` |
| `apps/web/src/i18n/locales/organization_tab_labels.ts` | Modified | `+55 / -4` |
| `apps/web/src/routes/SettingsOrganizationUnitRow.tsx` | Modified | `+160 / -142` |
| `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` | Modified | `+205 / -115` |
| `apps/web/src/routes/organization.tsx` | Modified | `+19 / -103` |
| `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/tickets/story-align-platform-organization-with-tabless-header-ancestor-pre-plan.md` | Created | `+56 / -0` |
| `packages/ui/src/components/icons/iconRegistry.ts` | Modified | `+4 / -0` |
| `packages/ui/src/components/icons/iconSvgPaths.ts` | Modified | `+2 / -0` |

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
| `mypy` | `PASS` | 0 | 0.99 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 12.43 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 16.86 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.23 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.64 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.38 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.22 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 14.43 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `16,302,644` / `4,071,945` |
| Weighted Cost / Pro Share | `3,700,859.00` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `92.8%` / `6.9%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `0173ebc7-7f57-4ab9-974f-0cac0eafa247, 3afa0a42-61a4-4a4c-84a0-b2231eecd8e2, 3fb1b46c-1347-4509-b23e-82650279e530, 57abd5db-dc0c-4132-aab6-e…` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 90 | 2,976,796 | 85.8% | 48,212 | 870,057.60 | 23.5% |
| `gemini-4-neon-high` | 25 | 2,390,405 | 91.5% | 42,867 | 889,687.20 | 24.0% |
| `gemini-helium-high` | 76 | 10,935,443 | 95.0% | 89,697 | 1,941,114.20 | 52.5% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 30 | 2,795,240 |
| `other_tool` | 25 | 2,662,593 |
| `read_docs` | 6 | 451,024 |
| `read_src` | 45 | 2,544,958 |
| `read_test` | 25 | 2,136,879 |
| `run_test_or_check` | 20 | 1,584,321 |
| `shell_explore` | 25 | 2,270,377 |
| `write_docs` | 4 | 538,456 |
| `write_src` | 8 | 968,051 |
| `write_test` | 3 | 350,745 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
