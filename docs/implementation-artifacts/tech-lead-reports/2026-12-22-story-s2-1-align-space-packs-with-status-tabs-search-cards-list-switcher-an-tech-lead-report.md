---
date: 2026-12-22
story: "S2.1"
domain: "ui"
summary: "Refactor `SpacePacksRouteView` and `WorkspacePacksPanel` onto `OrciaIntegratedPageHeader` with `Tous`/`Actifs`/`Disponibles` tabs, search toolbar, `Cartes`/`Liste` switcher, and DS collapsible catalo…"
status: done
route: dispatch
baseline_commit: "fca7aec5d7d5674945aa14736d6770ab9caa2a0c" # pragma: allowlist secret
review_loop_iteration: 0
---

# S2.1 — Align Space Packs with Status Tabs Search Cards-List Switcher and Catalog Header

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S2.1`
- **Capability(ies)**: `E02-REQ-01`, `E02-REQ-02`
- **Author / Context**: Refactor `SpacePacksRouteView` and `WorkspacePacksPanel` onto `OrciaIntegratedPageHeader` with `Tous`/`Actifs`/`Disponibles` tabs, search toolbar, `Cartes`/`Liste` switcher, and DS collapsible catalog header without removing priority ordering, slot binding, or 4-layer overrides. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Align `/spaces/$workspaceId/packs` (`SpacePacksRouteView`, `WorkspacePacksTabSection`, `WorkspacePacksPanel`, and `WorkspacePackCard`) onto `OrciaIntegratedPageHeader` with `Tous`/`Actifs`/`Disponibles` underline status tabs, flush search toolbar, tabular `X / Y` active counter, `Cartes`/`Liste` view switcher (`WorkspacePacksTable`), and a styled collapsible federated catalog header, while preserving 100% of `useWorkspacePacksController`, priority reordering, `PackSlotBindingDrawer`, `PluginRuntimeTierBadges`, read-only modes, RFC 9457 `PackSlotUnboundInlineAlert`, 4-layer catalog explorer, and Admin `/admin?tab=packs` card-mode compatibility.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests verify status tab filtering, search, Cards/List toggle, intact `PackSlotBindingDrawer`, priority moves, read-only modes, and `PluginRuntimeTierBadges`.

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
| L1a | create | `packages/ui/src/__tests__/story-s2-1-workspace-packs-alignment.test.tsx`, `apps/web/src/__tests__/story-s2-1-space-packs-route.test.tsx` | Verifies `E02-REQ-01/02`: status tabs (`Tous`/`Actifs`/`Disponibles`), search + clear, `Cartes`/`Liste` toggle, tabular `X / Y` counter, priority reordering, `PackSlotBindingDrawer`, `PluginRuntimeTierBadges`, observer/contributor read-only modes, and collapsible 4-layer catalog header. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; read-only observer/contributor gating explicitly tested in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); existing `data-testid`s and Admin `card` mode preserved. |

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
| `mypy` | `PASS` | 0 | 0.63 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 9.49 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.08 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.40 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.68 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.19 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 11.62 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `9,121,199` / `3,071,944` |
| Weighted Cost / Pro Share | `1,426,272.60` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `96.4%` / `3.4%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `19dbeaaf-3b46-4485-92fa-3d3ed9db0129, 27861c99-a889-4a4b-b3aa-3f75a7a3f23d` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 15 | 640,444 | 88.5% | 6,678 | 157,036.00 | 11.0% |
| `gemini-helium-high` | 55 | 8,480,755 | 97.0% | 47,668 | 1,269,236.60 | 89.0% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `manage_task` | 1 | 147,315 |
| `no_tool_turn` | 11 | 1,931,447 |
| `other_tool` | 2 | 236,127 |
| `read_src` | 15 | 938,259 |
| `read_test` | 8 | 750,420 |
| `run_test_or_check` | 11 | 2,006,513 |
| `shell_explore` | 14 | 1,770,915 |
| `write_docs` | 1 | 136,915 |
| `write_src` | 5 | 888,277 |
| `write_test` | 2 | 315,011 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
