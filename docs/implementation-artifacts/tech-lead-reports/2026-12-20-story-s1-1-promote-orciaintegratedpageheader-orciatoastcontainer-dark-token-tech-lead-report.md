---
date: 2026-12-20
story: "S1-1"
domain: "UI Foundation & Shell"
summary: "Promote `OrciaIntegratedPageHeader` and `OrciaToastContainer` into `@orcia/ui`, add `ORCIA-DS` dark-mode derived tints, scrollbar tokens, and missing `OrciaIcon` glyphs (`slidersHorizontal`, `cornerD…"
status: done
route: dispatch
baseline_commit: "b0c98a91fcc6f850d5ab171cc5df3f963d485eef" # pragma: allowlist secret
review_loop_iteration: 0
---

# S1-1 — Promote OrciaIntegratedPageHeader OrciaToastContainer Dark Tokens and Missing Icons

- **Date**: 2026-12-20
- **Story / Sprint Key**: `S1-1`
- **Capability(ies)**: `E01-REQ-01`, `E01-REQ-02`, `E01-REQ-03`, `E01-REQ-04`
- **Author / Context**: Promote `OrciaIntegratedPageHeader` and `OrciaToastContainer` into `@orcia/ui`, add `ORCIA-DS` dark-mode derived tints, scrollbar tokens, and missing `OrciaIcon` glyphs (`slidersHorizontal`, `cornerDownLeft`, `menu`), and verify `export_aistudio_starter.mjs --ds-only --dry-run`. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Promote `OrciaIntegratedPageHeader` and `OrciaToastContainer` into `@orcia/ui` primitives, add `ORCIA-DS` dark-mode derived tints, scrollbar styling, and missing monochrome `OrciaIcon` glyphs (`slidersHorizontal`, `cornerDownLeft`, `menu`), register both primitives in the AI Studio DS exporter, and verify `--ds-only --dry-run` without mutating `../ORCIA-DS`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests confirm header/toast rendering, dark tokens contain zero raw hex, `iconRegistry.ts` includes the new glyphs, and `--ds-only --dry-run` passes without mutating `../ORCIA-DS`.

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
| Layer | Status | Targets | Rationale / Invariant |
| --- | --- | --- | --- |
| L1a | N/A | None | No Python backend/kernel/core code touched; pure `@orcia/ui` TypeScript/CSS and Node exporter script changes. |
| L1b | Create | `packages/ui/src/__tests__/story-s1-1-foundation-primitives.test.tsx` | Covers `OrciaIntegratedPageHeader`, `OrciaToastContainer`, new `OrciaIcon` glyphs, and dark/scrollbar CSS tokens (`E01-REQ-01..03`). |
| L2 | N/A | None | No database schema, repository, or PG18/Redis integration surface touched. |
| L3 | N/A | None | No API routes, DTOs, or FastAPI contracts modified. |
| L4 | N/A | None | No LLM agent, prompt, or cassette pipeline touched. |
| Security | Extend | `ui-isolation.test.ts`, `css-class-integrity-audit.test.ts`, `export_aistudio_starter.mjs` | Verifies zero raw hex outside `styles/`, `--color-human-led-violet` isolation, zero forbidden imports/deps (`E01-REQ-04`). |
| L5 | N/A | None | Primitives promoted for downstream adoption in S1.2–S1.5; no mounted route changed in S1.1. CLI `--ds-only --dry-run` verified directly. |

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
| `mypy` | `PASS` | 0 | 0.59 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 9.08 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.43 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.68 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.58 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.35 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.68 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `7,550,805` / `1,860,120` |
| Weighted Cost / Pro Share | `1,345,122.30` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `94.0%` / `0.0%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `d2a2e2f1-a683-43fb-9bbf-440a190050fb, f00d9dd2-593d-4558-bd67-a905e1fb5a75` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 14 | 605,420 | 87.8% | 9,936 | 166,493.60 | 12.4% |
| `gemini-helium-high` | 56 | 6,945,385 | 94.5% | 35,586 | 1,178,628.70 | 87.6% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 9 | 1,184,975 |
| `other_tool` | 1 | 66,799 |
| `read_docs` | 1 | 18,022 |
| `read_src` | 21 | 1,361,529 |
| `read_test` | 3 | 225,541 |
| `run_test_or_check` | 9 | 1,269,623 |
| `shell_explore` | 15 | 1,991,250 |
| `write_docs` | 5 | 649,150 |
| `write_src` | 3 | 418,960 |
| `write_test` | 3 | 364,956 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
