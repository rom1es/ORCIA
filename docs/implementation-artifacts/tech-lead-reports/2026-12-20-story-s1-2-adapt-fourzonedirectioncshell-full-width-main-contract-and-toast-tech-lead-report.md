---
date: 2026-12-20
story: "S1-2"
domain: "UI Foundation & Shell"
summary: "Add an opt-in full-width edge-to-edge `<main>` layout mode to `FourZoneDirectionCShell` while preserving default padding for unmigrated routes, and mount a global `OrciaToastContainer` provider along…"
status: done
route: dispatch
baseline_commit: "5adeb405c31347336b30644aedb8ee4b4eaeee87" # pragma: allowlist secret
review_loop_iteration: 0
---

# S1-2 — Adapt FourZoneDirectionCShell Full-Width Main Contract and Toast Provider

- **Date**: 2026-12-20
- **Story / Sprint Key**: `S1-2`
- **Capability(ies)**: `E01-REQ-05`
- **Author / Context**: Add an opt-in full-width edge-to-edge `<main>` layout mode to `FourZoneDirectionCShell` while preserving default padding for unmigrated routes, and mount a global `OrciaToastContainer` provider alongside persistent RFC 9457 banners. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Add an opt-in edge-to-edge `<main>` layout mode (`integratedLayout`) to `FourZoneDirectionCShell` while preserving default `p-6 overflow-y-auto` padding for unmigrated routes, and mount a global `OrciaToastProvider` wrapping `OrciaToastContainer` inside `ShellContainer` alongside persistent RFC 9457 banners.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Shell unit tests verify both edge-to-edge and padded layout modes plus toast queue behavior (`aria-live="polite"`, max 3, auto-dismiss).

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
| L1a | create | `packages/ui/src/__tests__/story-s1-2-shell-integrated-layout.test.tsx`, `apps/web/src/__tests__/story-s1-2-toast-provider-and-shell.test.tsx` | Verifies `E01-REQ-05a/b/c`, desktop & mobile `integratedLayout`, FIFO max-3 toast queue, auto-dismiss, manual dismiss, `aria-live="polite"`, and `ShellContainer` RFC 9457 banner preservation. |
| L1b | N/A | None | Pure UI layout prop & React toast state; no backend/DB/Python domain changes. |
| L2 | N/A | None | No FastAPI routes, schemas, or API client contracts touched. |
| L3 | N/A | None | No Redis/PG18/worker/SSE integration code changed. |
| L4 | N/A | None | No LLM/cassette/prompt workflow changes. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; existing auth/password banners explicitly preserved. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`00, 11, 23, 29, 30`) runs at Epic 1 completion (`INV-7`); no route defaults change in S1.2. |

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
| `mypy` | `PASS` | 0 | 0.65 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 9.22 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.40 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.13 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.37 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.46 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.55 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `2,971,402` / `622,727` |
| Weighted Cost / Pro Share | `609,966.10` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.4%` / `2.5%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `943e8cf0-22fc-4d2a-9d69-317df6cd67a6, e97e26c1-7fd8-455e-978b-ad10c1e38929` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 13 | 377,508 | 86.4% | 8,644 | 118,603.00 | 19.4% |
| `gemini-helium-high` | 30 | 2,593,894 | 94.4% | 25,361 | 491,363.10 | 80.6% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 5 | 456,752 |
| `other_tool` | 2 | 143,332 |
| `read_docs` | 2 | 124,625 |
| `read_src` | 13 | 597,832 |
| `read_test` | 4 | 253,532 |
| `run_test_or_check` | 3 | 286,279 |
| `shell_explore` | 8 | 541,671 |
| `write_docs` | 4 | 396,290 |
| `write_src` | 1 | 88,173 |
| `write_test` | 1 | 82,916 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
