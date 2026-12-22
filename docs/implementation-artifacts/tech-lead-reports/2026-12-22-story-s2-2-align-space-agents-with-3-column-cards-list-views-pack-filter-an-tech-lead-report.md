---
date: 2026-12-22
story: "S2.2"
domain: "ui"
summary: "Align `AgentsAndSkillsManagerView` to `OrciaIntegratedPageHeader` (retaining `Agents`/`Compétences`/`Connexions` tabs and `Gérer les packs`), add pack filters, search, and 3-column `Cartes`/`Liste` t…"
status: done
route: dispatch
baseline_commit: "2203bac1f625d956a9a6182b9457fb0564188d50" # pragma: allowlist secret
review_loop_iteration: 0
---

# S2.2 — Align Space Agents with 3-Column Cards-List Views Pack Filter and Streamlined Cards

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S2.2`
- **Capability(ies)**: `E02-REQ-03`, `E02-REQ-04`
- **Author / Context**: Align `AgentsAndSkillsManagerView` to `OrciaIntegratedPageHeader` (retaining `Agents`/`Compétences`/`Connexions` tabs and `Gérer les packs`), add pack filters, search, and 3-column `Cartes`/`Liste` toggle, and streamline card bodies while preserving 6-block governance modal and sandbox. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Align `/spaces/$workspaceId/agents` (`AgentsAndSkillsManagerView`, `AgentsAndSkillsHeaderAndToolbar`, `AgentStudioCardItem`, and `CatalogFeaturePanel`) onto `OrciaIntegratedPageHeader` with `Agents`/`Compétences`/`Connexions` underline tabs, `Gérer les packs` header action, flush search/filter toolbar with pack filter pills, tabular active counter, 3-column `Cartes`/`Liste` view switcher (`AgentStudioTable`), and streamlined cards, while preserving 100% of `@assistant` pinned card, 6-block `AgentDetailAndSandboxModal`, `DRAFT`/`ACTIVE` lifecycle, `PACK` read-only protection, `AgentTestBenchSection`, `Skills` CRUD tab, `Connexions` MCP exposure card, `EntityUnlinkConfirmDialog`, and `writeAssistantPrefillPrompt` routing.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests verify Cards/List toggle, pack filtering, intact `@assistant` pinned card, `DRAFT`/`ACTIVE` lifecycle, `PACK` read-only protection, and `AgentTestBenchSection`.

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
| L1a | create | `packages/ui/src/__tests__/story-s2-2-space-agents-alignment.test.tsx`, `apps/web/src/__tests__/story-s2-2-space-agents-route.test.tsx` | Verifies `E02-REQ-03/04`: `OrciaIntegratedPageHeader`, `Gérer les packs` navigation, pack filter pills, search + clear, 3-column `Cartes`/`Liste` toggle, `@assistant` pinned card, `DRAFT`/`ACTIVE` lifecycle, `PACK` read-only protection in cards & table, 6-block `AgentDetailAndSandboxModal`, and `AgentTestBenchSection` trace wiring. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; `PACK` read-only and `canManagePacks` gating tested in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); existing `data-testid`s preserved. |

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
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.91 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 9.37 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.26 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.46 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.40 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.70 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 11.56 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `12,873,938` / `3,593,343` |
| Weighted Cost / Pro Share | `1,949,384.00` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `96.8%` / `1.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `2f805b03-d4fa-456d-8efc-c79f343c7808, 9ff0d586-98a2-4171-b235-5c5be8ada822` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 36 | 2,519,627 | 94.3% | 16,576 | 447,341.10 | 22.9% |
| `gemini-helium-high` | 69 | 10,354,311 | 97.4% | 55,214 | 1,502,042.90 | 77.0% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 16 | 2,719,185 |
| `other_tool` | 2 | 262,227 |
| `read_docs` | 1 | 18,575 |
| `read_src` | 30 | 2,317,207 |
| `read_test` | 7 | 646,154 |
| `run_test_or_check` | 12 | 2,078,326 |
| `shell_explore` | 24 | 2,867,438 |
| `write_docs` | 1 | 112,505 |
| `write_src` | 6 | 983,458 |
| `write_test` | 6 | 868,863 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
