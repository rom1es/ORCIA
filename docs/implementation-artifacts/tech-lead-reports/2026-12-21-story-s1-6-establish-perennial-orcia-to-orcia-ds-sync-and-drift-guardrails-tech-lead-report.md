---
date: 2026-12-21
story: "S1-6"
domain: "UI Foundation & Shell"
summary: "Create deterministic SHA-256 drift checking via `.sync-manifest.json` (`--write-manifest`, `--strict-proposals`, `--json`), export English `AI_STUDIO_RULES.md` during `--ds-only` (outside `--dry-run`…"
status: done
route: dispatch
baseline_commit: "8412e6d4ea393564db83830f63ee561195809350" # pragma: allowlist secret
review_loop_iteration: 0
---

# S1-6 — Establish Perennial ORCIA to ORCIA-DS Sync and Drift Guardrails

- **Date**: 2026-12-21
- **Story / Sprint Key**: `S1-6`
- **Capability(ies)**: `E01-REQ-13`, `E01-REQ-14`, `E01-REQ-15`
- **Author / Context**: Create deterministic SHA-256 drift checking via `.sync-manifest.json` (`--write-manifest`, `--strict-proposals`, `--json`), export English `AI_STUDIO_RULES.md` during `--ds-only` (outside `--dry-run`), document the 4-step sync workflow in English, and cover all cases with temp-dir unit tests without mutating `../ORCIA-DS`. | Risk: Standard (`low`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`low`)
Provide deterministic SHA-256 drift detection between ORCIA (`packages/ui/src/`) and Google AI Studio (`../ORCIA-DS`) via `.sync-manifest.json`, export an English `AI_STUDIO_RULES.md` contract during `--ds-only` (and full starter) exports outside `--dry-run`, document the perennial 4-step sync workflow in English, and cover all drift scenarios with hermetic temp-dir tests.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Temp-dir unit tests pass for clean, tampered, stale, `--strict-proposals`, and `--json` cases; temp-dir `--ds-only` export plus drift check exits `0`; English Markdown and static gates pass without mutating `../ORCIA-DS`.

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
| L1a | create | `scripts/__tests__/check_ds_drift.test.mjs` | Covers `E01-REQ-13`, `E01-REQ-14` (`clean`, `tampered`, `missing`, `untracked`, `stale`, `--strict-proposals`, `--write-manifest`, `--json`, invalid path-traversal key), `CAP-1` in temp dirs |
| L1b | N/A | None | No domain models, persistence, or Python/backend services touched |
| L2 | N/A | None | No HTTP API routes, OpenAPI schema, or database migrations touched |
| L3 | N/A | None | No Dramatiq/DBOS workers or external connectors touched |
| L4 | N/A | None | No LLM/agent prompts, cassettes, or RAG pipelines touched |
| Security | N/A | None | Local dev/CI CLI using built-in `node:*` APIs and strict manifest-key path validation within `--ds-dir`; no auth/RBAC/tenant surface touched (`agent_check.py static` covers `detect-secrets` and English docs) |
| L5 | N/A | None | No runtime `apps/web` or `@orcia/ui` components/routes touched; existing Playwright Shell specs remain unaffected |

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
| `mypy` | `PASS` | 0 | 0.77 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 9.26 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.68 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.81 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.60 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.40 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.37 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `3,050,056` / `341,294` |
| Weighted Cost / Pro Share | `647,928.70` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.4%` / `0.0%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `2167d973-f530-4ab1-88c0-eaa651878cc7, 40126750-00fb-4b2a-8d61-f5b9511ff07a` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 6 | 223,620 | 76.4% | 9,611 | 108,205.40 | 16.7% |
| `gemini-helium-high` | 38 | 2,826,436 | 94.8% | 31,030 | 539,723.30 | 83.3% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 3 | 224,927 |
| `other_tool` | 2 | 127,877 |
| `read_docs` | 1 | 18,075 |
| `read_src` | 6 | 393,488 |
| `read_test` | 2 | 36,318 |
| `run_test_or_check` | 1 | 77,287 |
| `shell_explore` | 18 | 1,298,250 |
| `write_docs` | 7 | 577,800 |
| `write_src` | 1 | 68,345 |
| `write_test` | 3 | 227,689 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
