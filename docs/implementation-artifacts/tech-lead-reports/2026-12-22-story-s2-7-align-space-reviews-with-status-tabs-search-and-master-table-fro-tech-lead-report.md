---
date: 2026-12-22
story: "S2.7"
domain: "ui"
summary: "Refactor `SpaceReviewsRouteView` and `GatesFeaturePanel` onto `OrciaIntegratedPageHeader` with `En attente`/`Traitées`/`Toutes` tabs, search toolbar, and 5-column master table opening the adaptive re…"
status: done
route: dispatch
baseline_commit: "fce3b08ceb067dc7556e2650de3bbe14deb30348" # pragma: allowlist secret
review_loop_iteration: 0
---

# S2.7 — Align Space Reviews with Status Tabs Search and Master Table Fronting Adaptive Review

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S2.7`
- **Capability(ies)**: `E02-REQ-10`, `E02-REQ-11`, `E02-REQ-12`
- **Author / Context**: Refactor `SpaceReviewsRouteView` and `GatesFeaturePanel` onto `OrciaIntegratedPageHeader` with `En attente`/`Traitées`/`Toutes` tabs, search toolbar, and 5-column master table opening the adaptive review while preserving `<15s` anti-rubber-stamping, chunk validation, and Upstream Challenge. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
Align `/spaces/$workspaceId/reviews` (`SpaceReviewsRouteView` and `GatesFeaturePanel`) onto `OrciaIntegratedPageHeader` with `En attente`/`Traitées`/`Toutes` underline tabs, a flush search toolbar with clear button and live tabular count, and a 5-column master table (`GatesReviewsMasterTable`) replacing the legacy `<select>` queue dropdown to front the adaptive human review workflow (`CognitiveReviewBriefingGrid`, chunk-by-chunk validation with `Alt+Up/Down`, `<15s` / `>1000` words `ChunkValidationGuardModal`, staged Jira commit, `HumanLedAnchorCard`, and Upstream Challenge rewind modal). Strictly forbid 1-click row approval on pending gates (`E02-REQ-11`).

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests verify 1-click row approval stays blocked when chunks are pending or hypotheses uninspected, `<15s` guard modal triggers, and Epic 2 passes `gate --profile pre-merge` plus Playwright specs `07, 11, 19, 29, 30, 31, 32, 33`.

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
| L1a | create | `apps/web/src/__tests__/story-s2-7-space-reviews-alignment.test.tsx`, `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` | Verifies `E02-REQ-10`, `E02-REQ-11`, `INV-2`, `INV-3`, `INV-4`: `OrciaIntegratedPageHeader`, `En attente`/`Traitées`/`Toutes` tabs, search/clear/count, 5-column master table replacing `<select>`, clicking pending/decided rows opens adaptive review panel, zero 1-click row approval, anti-rubber-stamping `<15s` / `>1000` words `ChunkValidationGuardModal`, uninspected hypotheses block, `READ_ONLY_OBSERVER` lock, and FR/EN i18n. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; 1-click bypass prevention and `READ_ONLY_OBSERVER` gating verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 merge boundary (`INV-7`); existing `space-reviews-*`, `gates-*`, and `review-*` `data-testid`s are preserved. |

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
| `mypy` | `PASS` | 0 | 0.70 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 8.88 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.04 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.21 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.52 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 11.24 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `10,186,321` / `2,889,039` |
| Weighted Cost / Pro Share | `1,875,579.80` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.3%` / `7.7%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `33652022-5da8-407e-b914-ef49634aa629, 485031f2-65b3-4f27-9797-3ac98a124012` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 15 | 711,637 | 89.3% | 10,828 | 182,699.30 | 9.7% |
| `gemini-helium-high` | 68 | 9,474,684 | 93.6% | 49,398 | 1,692,880.50 | 90.3% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 14 | 2,159,537 |
| `other_tool` | 2 | 214,456 |
| `read_src` | 16 | 1,059,800 |
| `read_test` | 8 | 581,552 |
| `run_test_or_check` | 11 | 1,773,156 |
| `shell_explore` | 22 | 2,940,664 |
| `write_docs` | 2 | 313,106 |
| `write_src` | 4 | 609,719 |
| `write_test` | 4 | 534,331 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
