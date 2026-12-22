---
date: 2026-12-22
story: "S4.5"
domain: "ui"
summary: "Align Platform Administration 5-Tab Order Per-Tab Search Toolbars and Dense Tables"
status: done
route: dispatch
baseline_commit: "fd6d5f5c6fcd95f810126e139567e54932610523" # pragma: allowlist secret
review_loop_iteration: 0
---

# S4.5 — Align Platform Administration 5-Tab Order Per-Tab Search Toolbars and Dense Tables

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S4.5`
- **Capability(ies)**: `none`
- **Author / Context**: Align Platform Administration 5-Tab Order Per-Tab Search Toolbars and Dense Tables | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
Align `/admin` (`Administration`) with `ORCIA-DS@42855a5`'s `AdminView`:
- Replace `OrciaPageHeader` with `OrciaIntegratedPageHeader` (`icon="shield"`, Cobalt role `contextBadge` for `Administrateur`/`SecOps`).
- Keep canonical 5-tab order `iam`, `authentication`, `models`, `connectors`, `packs` in both `VALID_SETTINGS_TABS` and `ALL_SETTINGS_TABS` while preserving exact tab labels (`textContent`) and `settings-tab-*` testids.
- Add attached per-tab search toolbar directly beneath the header on `iam`, `connectors`, and `packs` (with clear button and live filtered count). Reset search query on tab switch.
- Convert Accounts, Connectors, and Installed Packs lists into dense tables with 32x32 icon-only action buttons wrapped in `OrciaTooltip` with accessible `aria-label`s, preserving all existing `data-testid`s and `.orcia-ds-btn-danger` classes.
- Make Packs sub-sections (`PacksRegistryPage`, `Tier2PluginGovernancePanel`, `EmbeddedCatalogExplorerSection`) collapsible with accessible `aria-expanded` toggles defaulting to expanded so existing E2E and unit tests stay green.
- Remove the 2 pre-existing `rgba(...)` literals in `EnterpriseConnectorsSettingsSection.tsx` in favor of `StatusBadge`.
- Extract `resolveAccountTopology` into `iamAccountTopology.ts` so every modified/created file remains `<= 400` lines and total touched files stays `<= 15`.
- Leave `apps/web/src/routes/__root.tsx` untouched so `four-zone-central-workspace` keeps `overflowY === "auto"` as asserted by existing shell tests.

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
| L1a Unit (TS / Vitest) | `create` | `apps/web/src/__tests__/story-s4-5-administration-alignment.test.tsx` | Covers `E04-REQ-07a` (header, badge, 5-tab order, per-tab search toolbars & filtering, RBAC & `?tab=organization` redirect) and `E04-REQ-07b` (dense tables, icon-only actions, SecOps drawer toggle, collapsible Packs sub-sections, Tier-2 governance, AI models & MCP continuity); full `@orcia/web` Vitest suite run for regressions. |
| L1b Integration (PG18/Redis) | `n/a` | N/A | UI-only alignment story; zero backend, schema, or `@orcia/api-client` changes. |
| L2 Contract / OpenAPI | `n/a` | N/A | Zero API schema changes (`@orcia/api-client` untouched). |
| L3 E2E (Playwright) | `n/a` | N/A (deferred to S4.6 Epic gate) | Existing `data-testid`s, routes, and `.orcia-ds-btn-danger` classes preserved for specs `07, 11, 14, 15, 16, 21, 23, 29, 31, 35` (`INV-7`). |
| L4 LLM / Cassette | `n/a` | N/A | No LLM workflow changes. |
| Security (RBAC / Audit) | `n/a` | N/A | Existing RBAC, `?tab=organization` redirect, SecOps drawer, and audit invariants preserved without new auth surfaces; static/DS/i18n checks enforced via `gate --profile post-worker`. |
| L5 Perf / Budget | `n/a` | N/A | Client-side search filtering and dense table rendering over existing admin data; no new network calls or queries. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/ad26-phase3-admin-and-space-plugins.test.tsx` | Modified | `+1 / -1` |
| `apps/web/src/__tests__/story-s4-5-administration-alignment.test.tsx` | Created | `+276 / -0` |
| `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx` | Modified | `+144 / -130` |
| `apps/web/src/features/admin/iam/IamAccountsDirectoryCard.tsx` | Modified | `+269 / -280` |
| `apps/web/src/features/admin/iam/iamAccountTopology.ts` | Created | `+66 / -0` |
| `apps/web/src/i18n/locales/routes_and_wizards_labels.ts` | Modified | `+32 / -0` |
| `apps/web/src/i18n/locales/routes_and_wizards_labels_en.ts` | Modified | `+32 / -0` |
| `apps/web/src/i18n/locales/routes_and_wizards_labels_fr.ts` | Modified | `+32 / -0` |
| `apps/web/src/routes/SettingsIamOrganizationSection.tsx` | Modified | `+7 / -0` |
| `apps/web/src/routes/SettingsPacksCatalogCard.tsx` | Modified | `+77 / -106` |
| `apps/web/src/routes/SettingsPacksSection.tsx` | Modified | `+195 / -87` |
| `apps/web/src/routes/SettingsSecondaryTabsSection.tsx` | Modified | `+6 / -0` |
| `apps/web/src/routes/settings.tsx` | Modified | `+211 / -85` |
| `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/tickets/story-align-platform-administration-5-tab-order-per-tab-search-too-plan.md` | Created | `+60 / -0` |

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
| `mypy` | `PASS` | 0 | 0.97 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 12.71 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 17.52 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.48 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.64 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.06 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.20 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 14.04 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.19 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `13,869,506` / `3,031,996` |
| Weighted Cost / Pro Share | `3,152,900.60` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.6%` / `4.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `4ab8edf7-f6ce-4a8c-85f7-6ad889d8595b, 57abd5db-dc0c-4132-aab6-e682cf9feb9b, 5bb0100f-b584-4a37-8c84-1635cf2c0d13, c3905721-394b-4bc4-9599-d…` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 24 | 847,376 | 84.8% | 15,629 | 263,309.50 | 8.3% |
| `gemini-4-neon-high` | 25 | 2,390,405 | 91.5% | 42,867 | 889,687.20 | 28.2% |
| `gemini-helium-high` | 71 | 10,631,725 | 94.8% | 108,897 | 1,999,903.90 | 63.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 18 | 2,651,196 |
| `other_tool` | 18 | 2,473,362 |
| `read_docs` | 5 | 265,245 |
| `read_src` | 28 | 1,951,157 |
| `read_test` | 9 | 1,330,473 |
| `run_test_or_check` | 8 | 1,122,161 |
| `shell_explore` | 20 | 2,105,568 |
| `write_docs` | 1 | 35,911 |
| `write_src` | 10 | 1,355,071 |
| `write_test` | 3 | 579,362 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
