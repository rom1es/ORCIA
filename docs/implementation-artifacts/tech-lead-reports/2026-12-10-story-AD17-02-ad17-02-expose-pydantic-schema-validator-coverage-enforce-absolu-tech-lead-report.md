---
date: 2026-12-10
story: "AD17-02"
domain: "Coverage & Test Linting Governance"
summary: "Replace blanket apps/api/src/orcia_api/schemas/* coverage omission so validators and helpers are measured, enforce a >= 70% absolute per-module floor plus expanded Tier-1 specs in tier1_risk.py, and…"
status: done
route: dispatch
baseline_commit: "56360e339f8a6d6f880c8d9913f7946e0ec53572" # pragma: allowlist secret
review_loop_iteration: 0
---

# AD17-02 — AD17-02: Expose Pydantic schema validator coverage, enforce absolute per-module floor, and add narrow no-throw marker

- **Date**: 2026-12-10
- **Story / Sprint Key**: `AD17-02`
- **Capability(ies)**: `REQ-05`, `REQ-06`, `REQ-07`
- **Author / Context**: Replace blanket apps/api/src/orcia_api/schemas/* coverage omission so validators and helpers are measured, enforce a >= 70% absolute per-module floor plus expanded Tier-1 specs in tier1_risk.py, and add a narrow reasoned @pytest.mark.no_throw_invariant marker in lint_tests.py. | Risk: Standard (`medium`)
- **Associated Commits**: `f9ad8664`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Eliminate coverage blind spots in `apps/api/src/orcia_api/schemas/` (`REQ-05`), enforce an explicit `>= 70%` absolute per-module branch floor (`TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT = 70.0`) alongside `>= 80%` Tier-1 target enforcement while expanding `TIER1_DOMAIN_SPECS` to agent tool-security, `permissions/broker.py`, and `orcia_worker/{outbox_relay,dbos_workflow_runner}.py` (`REQ-06`), and add a narrow, strictly reasoned `@pytest.mark.no_throw_invariant(reason=..., category=...)` exception in `scripts/lint_tests.py` (`REQ-07`).

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

- **Invariants:** `INV-1` (Strict Anti-Bloat Guardrails), `INV-4` (Existing L1-L5 Directory Taxonomy).
- **Coverage Vigilance:** Keep `TIER1_MODULE_RATCHET_FLOORS == {}` by adding targeted behavioral unit tests so all newly exposed Tier-1 modules measure `>= 80%` branch coverage.
- **No-Throw Guardrail:** `@pytest.mark.no_throw_invariant` MUST be a function-level decorator with explicit non-empty `reason=` and `category` in `{"idempotence", "parser_acceptance"}` and zero positional arguments.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: .venv/bin/python scripts/lint_tests.py, .venv/bin/python -m scripts.agent_check_lib.coverage_gate --help, and unit tests in tests/unit/tooling/ pass with schema validators included in coverage XML.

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
| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend` | `tests/unit/test_api_schemas_validators.py`, `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`, `tests/unit/tooling/test_lint_tests_ratchet.py`, `tests/unit/test_assistant_workspace_guards_and_sanitization.py`, `tests/unit/test_story_22_3_folders_notifications_and_broker.py`, `tests/unit/test_story_3_2c_outbox_and_plugins.py` | Schema helper execution & `coverage xml` exposure, `>= 70%` per-module floor masking guard, `no_throw_invariant` strict validation, and `>= 80%` branch coverage on newly enforced Tier-1 modules | `< 100 ms` target (`<= 1.0 s`), `0` padding, `@pytest.mark.story("AD17-02")` |
| **L1b — TS / Vitest** | `N/A` | — | Python coverage and pytest lint scope only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | No SQL, schema, or container persistence change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No API route or OpenAPI payload change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No prompt or LLM eval change | `N/A` |
| **Security / Red-Team** | `N/A` | — | Covered by `L1a` tooling & sanitization tests; full matrices in `AD17-05` | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow change | `N/A` |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-02-schema-validators-per-module-floor-and-nothrow-marker-plan.md` | Created | `+96 / -0` |
| `docs/testing-strategy.md` | Modified | `+3 / -3` |
| `pyproject.toml` | Modified | `+2 / -1` |
| `scripts/agent_check_lib/coverage_gate.py` | Modified | `+13 / -0` |
| `scripts/agent_check_lib/tier1_risk.py` | Modified | `+42 / -11` |
| `scripts/lint_tests.py` | Modified | `+4 / -0` |
| `scripts/lint_tests_lib/anti_padding.py` | Modified | `+15 / -0` |
| `scripts/lint_tests_lib/no_throw_marker.py` | Created | `+109 / -0` |
| `tests/unit/test_api_schemas_validators.py` | Created | `+140 / -0` |
| `tests/unit/test_assistant_workspace_guards_and_sanitization.py` | Modified | `+29 / -0` |
| `tests/unit/test_story_22_3_folders_notifications_and_broker.py` | Modified | `+39 / -0` |
| `tests/unit/test_story_3_2c_outbox_and_plugins.py` | Modified | `+58 / -0` |
| `tests/unit/tooling/test_lint_tests_ratchet.py` | Modified | `+77 / -0` |
| `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` | Modified | `+61 / -5` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+1` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
tests/unit/test_api_schemas_validators.py          | 140 +++++++++++++++++++++
 ..._assistant_workspace_guards_and_sanitization.py |  29 +++++
 ..._story_22_3_folders_notifications_and_broker.py |  39 ++++++
 tests/unit/test_story_3_2c_outbox_and_plugins.py   |  58 +++++++++
 tests/unit/tooling/test_lint_tests_ratchet.py      |  77 ++++++++++++
 .../test_stage3_coverage_and_impact_recall.py      |  66 +++++++++-
 6 files changed, 404 insertions(+), 5 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.88 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connec…` |
| `lint-tests` | `PASS` | 0 | 10.30 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.75 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_an…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.78 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_a…` |
| `lint-imports` | `PASS` | 0 | 0.62 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_spine.py --workspace docs/planning-a…` |
| `rules-lint` | `PASS` | 0 | 0.20 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.15 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.24 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 17.57 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |
| `coverage-gate` | `PASS` | 0 | 0.44 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --xml /h…` |
| `diff-cover` | `PASS` | 0 | 0.57 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/Docume…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `9,971,913` / `2,711,028` |
| Weighted Cost / Pro Share | `2,731,432.65` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `86.7%` / `2.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `36bba7ee-2c95-44e2-82a7-300736acc96a, 9f08d4dd-89f7-44d4-9386-7d074d17e247` |
| Always-On Rule Bytes | `AGENTS.md=3873 B`, `always-on=3884 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 52 | 8,141,973 | 88.1% | 32,870 | 1,813,962.20 | 66.4% |
| `gemini-4-hydrogen-tiered-high` | 9 | 264,058 | 79.6% | 6,648 | 101,382.70 | 3.7% |
| `gemini-4-neon-high` | 18 | 1,565,882 | 80.5% | 28,232 | 816,087.75 | 29.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 17 | 2,520,443 |
| `other_tool` | 5 | 653,915 |
| `poll_task` | 1 | 164,918 |
| `read_docs` | 2 | 161,280 |
| `read_src` | 14 | 1,223,490 |
| `read_test` | 5 | 507,087 |
| `run_test_or_check` | 13 | 1,909,259 |
| `shell_explore` | 16 | 1,957,406 |
| `write_docs` | 2 | 343,140 |
| `write_src` | 2 | 236,293 |
| `write_test` | 2 | 294,682 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
