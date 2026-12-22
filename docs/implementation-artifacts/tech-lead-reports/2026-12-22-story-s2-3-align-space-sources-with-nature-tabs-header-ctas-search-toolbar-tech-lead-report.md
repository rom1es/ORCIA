---
date: 2026-12-22
story: "S2.3"
domain: "ui"
summary: "Move refresh and attach CTAs plus counted nature tabs into `OrciaIntegratedPageHeader` on `SpaceSourcesRouteView`, add search toolbar, replace hardcoded `rgba()` banner styling, and switch table row…"
status: done
route: dispatch
baseline_commit: "82502aead560ac539bc19dcfb80c8cc4aa14d7a4" # pragma: allowlist secret
review_loop_iteration: 0
---

# S2.3 — Align Space Sources with Nature Tabs Header CTAs Search Toolbar and Icon Row Actions

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S2.3`
- **Capability(ies)**: `E02-REQ-05`, `E02-REQ-06`
- **Author / Context**: Move refresh and attach CTAs plus counted nature tabs into `OrciaIntegratedPageHeader` on `SpaceSourcesRouteView`, add search toolbar, replace hardcoded `rgba()` banner styling, and switch table row actions to `32x32` icon buttons while keeping `WorkspaceSourceAttachModal` intact. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
Align `/spaces/$workspaceId/sources` (`SpaceSourcesRouteView`, `WorkspaceSourcesRagTab`, `WorkspaceSourcesMasterTable`, `WorkspaceSourcesMasterRow`, and `WorkspaceSourcesColdStartBanner`) onto `OrciaIntegratedPageHeader` with header-lifted refresh/attach CTAs, counted underline nature tabs (`OrciaTabStrip`), a flush search toolbar with live result counter and clear button, token-backed cold-start and paused badges (zero raw `rgba()`), and `32x32` icon-only row actions, while keeping `WorkspaceSourceAttachModal`, `PluginRuntimeTierBadges`, `openUserSettingsModalAtTab("PASSTHROUGH_SOURCES")`, embedded 5-tab compatibility (`WorkspaceDnaAndWaiversSection`), and all existing `data-testid` contracts 100% intact.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests verify nature tab counts, search filtering, zero `rgba()` in `WorkspaceSourcesColdStartBanner`, and full preservation of SSH deploy keys, `Probe Git`, webhook HMAC guidance, and GitNexus switch.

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
| L1a | create | `apps/web/src/__tests__/story-s2-3-space-sources-alignment.test.tsx` | Verifies `E02-REQ-05/06`: `OrciaIntegratedPageHeader`, header-lifted refresh/attach CTAs, counted underline nature tabs (and hiding at 0 sources), search filtering + clear + count, zero raw `rgba()` in `WorkspaceSourcesColdStartBanner` & paused badge, `32x32` icon-only row actions with tooltips/aria-labels, `openUserSettingsModalAtTab("PASSTHROUGH_SOURCES")`, `PluginRuntimeTierBadges`, full `WorkspaceSourceAttachModal` (embedding guard, Git URI check, SSH deploy key, `Probe Git`, webhook HMAC guidance), lead-gated GitNexus switch, and referent renewal. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; lead-gated GitNexus switch, observer read-only mode, and URI/embedding guards verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); all existing `data-testid`s preserved. |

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
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.59 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 8.01 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 12.49 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.94 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.44 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.07 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 9.54 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `8,596,980` / `2,906,468` |
| Weighted Cost / Pro Share | `1,556,764.10` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `94.1%` / `8.5%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `d7a051b4-65d1-4919-8e00-86ca0a232c30, fb09dd45-9f4c-4d6b-adaa-7e0843c0e7f0` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 20 | 875,796 | 90.4% | 8,369 | 196,418.90 | 12.6% |
| `gemini-helium-high` | 58 | 7,721,184 | 94.6% | 52,482 | 1,360,345.20 | 87.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 9 | 1,402,479 |
| `other_tool` | 2 | 222,659 |
| `read_docs` | 1 | 85,519 |
| `read_src` | 20 | 1,365,551 |
| `read_test` | 8 | 732,896 |
| `run_test_or_check` | 10 | 1,607,458 |
| `shell_explore` | 16 | 1,423,132 |
| `write_docs` | 1 | 169,937 |
| `write_src` | 7 | 1,021,235 |
| `write_test` | 4 | 566,114 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
