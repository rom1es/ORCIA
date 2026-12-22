---
date: 2026-12-22
story: "S2.5"
domain: "ui"
summary: "Align `SpaceSettingsRouteView` and `WorkspaceMembersAndSettingsTab` with `OrciaIntegratedPageHeader`, semantic space-type badge, `Général`/`Membres` tabs, member search toolbar, and 3-column initials…"
status: done
route: dispatch
baseline_commit: "dd15cab4e795de88193968c36461aaffd6aa94a9" # pragma: allowlist secret
review_loop_iteration: 0
---

# S2.5 — Align Space Settings with General-Members Tabs Member Search and 3-Column Roster Table

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S2.5`
- **Capability(ies)**: `E02-REQ-08`
- **Author / Context**: Align `SpaceSettingsRouteView` and `WorkspaceMembersAndSettingsTab` with `OrciaIntegratedPageHeader`, semantic space-type badge, `Général`/`Membres` tabs, member search toolbar, and 3-column initials roster table while preserving visibility mode and custom instructions. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Align `/spaces/$workspaceId/settings` (`SpaceSettingsRouteView` and `WorkspaceMembersAndSettingsTab`) onto `OrciaIntegratedPageHeader` with a semantic space-type badge (`Espace personnel` / `Espace d'équipe`), `Général` / `Membres` underline tabs, a conditional member search toolbar (with live tabular count and clear button), and a 3-column initials roster table (`Membre`, `Adresse e-mail`, `Rôle`), while preserving visibility governance, the personal FinOps exclusion notice, `READ_ONLY_OBSERVER` locks, `hidePacksSection`, debounced custom space instructions (`WorkspaceMembersInstructionsCard`), and embedded 5-tab compatibility (`WorkspaceDnaAndWaiversSection`).

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests verify tab switching, member search, personal FinOps notice, `visibilityMode` rules, debounced `WorkspaceMembersInstructionsCard` saves, and embedded 5-tab compatibility.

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
| L1a | create | `apps/web/src/__tests__/story-s2-5-space-settings-alignment.test.tsx`, `story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx`, `story-28-3-scoped-sources-deliverables-and-members-tabs.test.tsx`, `story-29-6-spaces-org-help-and-secondary-convergence.test.tsx` | Verifies `E02-REQ-08a/b`, `INV-2`, `INV-3`, `INV-4`: `OrciaIntegratedPageHeader`, semantic space-type badge, `Général`/`Membres` tabs, conditional member search/clear/count, 3-column initials roster table, personal FinOps notice, `visibilityMode` rules, `READ_ONLY_OBSERVER` locks, debounced `WorkspaceMembersInstructionsCard` saves, FR/EN i18n, and embedded 5-tab compatibility. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; `READ_ONLY_OBSERVER` and personal-space isolation verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); existing `space-settings-*` and `workspace-*` `data-testid`s preserved. |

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
| `lint-tests` | `PASS` | 0 | 9.61 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.40 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.12 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.38 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.63 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 11.77 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `6,964,008` / `2,247,649` |
| Weighted Cost / Pro Share | `1,176,192.60` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `95.8%` / `2.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `b46dc074-f79c-4ead-91a5-3ade3fca1ac1, bf57dd17-8c77-482c-869e-fe390099a842` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 16 | 613,399 | 88.8% | 7,947 | 154,817.50 | 13.2% |
| `gemini-helium-high` | 54 | 6,350,609 | 96.5% | 46,683 | 1,021,375.10 | 86.8% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 11 | 1,396,736 |
| `other_tool` | 2 | 182,415 |
| `read_docs` | 2 | 65,055 |
| `read_src` | 12 | 575,034 |
| `read_test` | 6 | 459,805 |
| `run_test_or_check` | 8 | 1,053,934 |
| `shell_explore` | 17 | 1,679,458 |
| `write_docs` | 3 | 428,018 |
| `write_src` | 3 | 389,643 |
| `write_test` | 6 | 733,910 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
