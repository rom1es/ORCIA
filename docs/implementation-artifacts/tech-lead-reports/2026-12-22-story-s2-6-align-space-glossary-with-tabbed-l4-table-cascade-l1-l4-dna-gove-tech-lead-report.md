---
date: 2026-12-22
story: "S2.6"
domain: "ui"
summary: "Align `SpaceGlossaryRouteView` and `WorkspaceGlossaryAndOntologyTab` with `OrciaIntegratedPageHeader`, Platform Glossary link, `Termes L4`/`Cascade L1-L4`/`Validation & Règles DNA` tabs, quick-add ba…"
status: done
route: dispatch
baseline_commit: "4fad0d69b7d39b9dbe5710b41e6503e3482ebc9c" # pragma: allowlist secret
review_loop_iteration: 0
---

# S2.6 — Align Space Glossary with Tabbed L4 Table Cascade L1-L4 DNA Governance and Edit Dialog

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S2.6`
- **Capability(ies)**: `E02-REQ-09`
- **Author / Context**: Align `SpaceGlossaryRouteView` and `WorkspaceGlossaryAndOntologyTab` with `OrciaIntegratedPageHeader`, Platform Glossary link, `Termes L4`/`Cascade L1-L4`/`Validation & Règles DNA` tabs, quick-add bar, search, and `OrciaDialog` term editor while preserving Starlark, Top-3, and FIFO `/15` governance. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Align `/spaces/$workspaceId/glossary` (`SpaceGlossaryRouteView` and `WorkspaceGlossaryAndOntologyTab`) onto `OrciaIntegratedPageHeader` with a Platform Glossary navigation link (`/organization?tab=glossary`), three underline tabs (`Termes L4`, `Cascade L1-L4`, `Validation & Règles DNA`), a flush search toolbar with live count and clear button, a compact quick-add bar, a dense L4 table with `32×32` icon actions (including upper-tier sibling badges), and a new `@orcia/ui` `GlossaryTermEditDialog` backed by `OrciaDialog` that preserves all 6 ontology translation profiles, while preserving `writableLevels`/`writableScopes` RBAC, personal-space L3 omission, `DnaStarlarkCompilerAndGlossaryLifecycleView` (Starlark compiler, Top-3 batch promote, FIFO `/15` queue), and embedded 5-tab compatibility (`WorkspaceDnaAndWaiversSection`).

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests verify tabbed L4/Cascade/DNA views, search, term edit dialog, promotion affordances, 6-profile payload preservation, and intact `DnaStarlarkCompilerAndGlossaryLifecycleView`.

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
| L1a | create | `apps/web/src/__tests__/story-s2-6-space-glossary-alignment.test.tsx`, `shell-assistant-agents-and-processes.test.tsx`, `shell-org-and-workspaces-studio.test.tsx`, `story-33-2a-space-core-views-and-waivers.test.tsx` | Verifies `E02-REQ-09a/b`, `INV-2`, `INV-3`, `INV-4`: `OrciaIntegratedPageHeader`, Platform Glossary link, `Termes L4` / `Cascade L1-L4` / `Validation & Règles DNA` tabs, search/clear/count, dense L4 table with upper-tier siblings, `GlossaryTermEditDialog` 6-profile payload preservation, promotion affordances, `writableLevels` RBAC, personal-space L3 omission, intact `DnaStarlarkCompilerAndGlossaryLifecycleView` (`/15` FIFO + Top-3), FR/EN i18n, and embedded 5-tab compatibility. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; `writableLevels` edit gating and personal-space L3 omission verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); existing `space-glossary-*` and `workspace-glossary-*` `data-testid`s preserved. |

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
| `mypy` | `PASS` | 0 | 0.58 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 10.16 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.99 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.62 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.45 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 11.36 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `19,785,367` / `9,514,168` |
| Weighted Cost / Pro Share | `3,256,662.90` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `95.1%` / `4.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `0c3dbc66-1f3e-4f72-aabf-304787d3a983, 2b6334e6-4a85-4552-8dc0-d2c3337a8dc6` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 20 | 1,464,541 | 92.2% | 16,195 | 314,163.50 | 9.7% |
| `gemini-helium-high` | 108 | 18,320,826 | 95.3% | 85,150 | 2,942,499.40 | 90.3% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 19 | 3,811,396 |
| `other_tool` | 2 | 263,241 |
| `read_src` | 18 | 1,512,247 |
| `read_test` | 22 | 2,740,760 |
| `run_test_or_check` | 22 | 4,373,508 |
| `shell_explore` | 25 | 3,481,343 |
| `write_docs` | 3 | 575,204 |
| `write_src` | 4 | 627,768 |
| `write_test` | 13 | 2,399,900 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
