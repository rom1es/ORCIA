---
date: 2026-12-22
story: "S2.4"
domain: "ui"
summary: "Upgrade `SpaceDeliverablesRouteView` and `DeliverablesTabPanel` to `OrciaIntegratedPageHeader` with 4 status tabs, search toolbar, 6-column table, and `OrciaDialog` preview while preserving sanitized…"
status: done
route: dispatch
baseline_commit: "c2ec3d105619fb9a0590c9b7b28ab4554963669c" # pragma: allowlist secret
review_loop_iteration: 0
---

# S2.4 — Align Space Deliverables with Status Tabs Search 6-Column Table and Preview Dialog

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S2.4`
- **Capability(ies)**: `E02-REQ-07`
- **Author / Context**: Upgrade `SpaceDeliverablesRouteView` and `DeliverablesTabPanel` to `OrciaIntegratedPageHeader` with 4 status tabs, search toolbar, 6-column table, and `OrciaDialog` preview while preserving sanitized CAS URIs, `@v1` tags, and `HUMAN_AMENDED_EXTERNAL`. | Risk: Standard (`low`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`low`)
Align `/spaces/$workspaceId/deliverables` (`SpaceDeliverablesRouteView`, `DeliverablesTabPanel`, and new `DeliverablePreviewDialog`) onto `OrciaIntegratedPageHeader` with 4 counted underline status tabs (`Tous`/`Validés`/`En revue`/`Brouillons`), a flush search toolbar with live tabular count and clear button, a dense 6-column table with `32x32` preview icon action, and an `OrciaDialog` preview dialog, while preserving `sanitizeUiDestinationUri` (`orcia://`), `@v1` tags, `HUMAN_AMENDED_EXTERNAL` sections with locked badges, `deliverablesTabSlot`, embedded 5-tab compatibility, and all existing `workspace-deliverables-*` and `space-deliverables-*` `data-testid` contracts.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests verify status filtering, search, preview modal rendering, sanitized `orcia://` URIs, `HUMAN_AMENDED_EXTERNAL` badges, and existing `data-testid` contracts.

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
| L1a | create | `packages/ui/src/__tests__/story-s2-4-deliverables-panel.test.tsx`, `apps/web/src/__tests__/story-s2-4-space-deliverables-alignment.test.tsx` | Verifies `E02-REQ-07a/b/c`, `INV-2`, `INV-3`, `INV-4`: `OrciaIntegratedPageHeader`, 4 status tabs with counts, search filtering/clear/tabular count, 6-column table, `OrciaDialog` preview with sanitized CAS URI (`orcia://`), `@v1`, status badge, `HUMAN_AMENDED_EXTERNAL` locked badges, `deliverablesTabSlot`, FR/EN i18n, and preserved `data-testid`s. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; `sanitizeUiDestinationUri` protection preserved and verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); all existing `workspace-deliverables-*` and `space-deliverables-*` `data-testid`s preserved. |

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
| `mypy` | `PASS` | 0 | 0.57 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 7.94 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 12.55 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.55 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.40 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.08 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 9.72 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `5,299,502` / `1,330,891` |
| Weighted Cost / Pro Share | `998,968.20` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `94.9%` / `3.8%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `146cff8e-ee5d-4be0-9f45-ef610d2fa27a, f799f19d-0a3a-4544-a467-f5188da64b1b` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 19 | 880,182 | 90.8% | 11,631 | 207,519.60 | 20.8% |
| `gemini-helium-high` | 40 | 4,419,320 | 95.7% | 44,680 | 791,448.60 | 79.2% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 8 | 1,061,505 |
| `other_tool` | 1 | 66,498 |
| `read_src` | 18 | 929,344 |
| `read_test` | 6 | 410,874 |
| `run_test_or_check` | 5 | 670,609 |
| `shell_explore` | 15 | 1,399,891 |
| `write_src` | 4 | 511,373 |
| `write_test` | 2 | 249,408 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
