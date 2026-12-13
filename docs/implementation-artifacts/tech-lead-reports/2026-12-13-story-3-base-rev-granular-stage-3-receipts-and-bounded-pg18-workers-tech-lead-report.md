---
date: 2026-12-13
story: "3"
domain: "Tooling (feature)"
summary: "Bind granular `full-pg18` and `full-diff-cover` receipts on `(code_digest, base_rev)` plus on-disk `coverage_xml_sha256` verification for coupled coverage-bundle skipping, add adaptive PG18 xdist wor…"
status: built
route: dispatch
baseline_commit: "333628c71fba067859857c96648dbd1459a68a59" # pragma: allowlist secret
review_loop_iteration: 0
---

# 3 — Base-Rev Granular Stage 3 Receipts and Bounded PG18 Workers

- **Date**: 2026-12-13
- **Story / Sprint Key**: `3`
- **Capability(ies)**: `REQ-07`, `REQ-08`, `REQ-09`
- **Author / Context**: Bind granular `full-pg18` and `full-diff-cover` receipts on `(code_digest, base_rev)` plus on-disk `coverage_xml_sha256` verification for coupled coverage-bundle skipping, add adaptive PG18 xdist workers (`ORCIA_PG18_WORKERS`, clamped `1 <= n <= 8`), and replace blanket 92-file `lifespan_touched` fan-out with a curated PG18 lifespan smoke subset. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-07, REQ-08, REQ-09, INV-1, INV-2, INV-3, INV-4, INV-5, OKR-3
**Problem:** Stage 3 (`full`) disables granular receipts whenever `--base-rev` is passed (`and not base_rev`), hardcodes `-n 4` PG18 xdist workers regardless of suite size, and `allow_main_hub` in `impact.py` fans out any `lifespan` edit across all 90+ `orcia_api.main` PG18 integration tests.
**Approach:** Bind granular `full-pg18` and `full-diff-cover` receipts to `(code_digest, base_rev)` plus on-disk `coverage_xml_sha256` verification to gate the coupled `full-unit` + `full-pg18` + `full-diff-cover` bundle (`stage_full_helpers.py`, `stages.py`), scale PG18 workers adaptively (`4` for `< 24` files, `6` for `>= 24`, overridable via `ORCIA_PG18_WORKERS`, clamped `1 <= n <= 8`), and replace `allow_main_hub` with a curated `LIFESPAN_PG18_SMOKE_TESTS` subset in `impact.py`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1` preserve 100% of core/Tier-1 recall; `INV-2` keep `coverage_parallel=True` on `full-pg18` and keep `full-unit` + `full-pg18` coupled; `INV-3` fail closed on any `base_rev` mismatch, missing/tampered `coverage.xml`, legacy receipt missing `base_rev`, or `--no-skip`; `INV-4` clamp PG18 workers strictly to `1 <= n <= 8`; `INV-5` keep every modified/created file `<= 400` lines.
**Never:** Disable `coverage_parallel=True` on `full-pg18`; skip `full-unit` while re-running `full-pg18`; emit `-n auto` or `> 8` PG18 workers.

### 1.3 Acceptance Criteria
- REQ-07/REQ-08/REQ-09 (`OKR-3`, `INV-1..INV-5`): Coupled Stage 3 bundle skips on exact `(code_digest, base_rev, coverage_xml_sha256)` and fails closed on any mismatch or `--no-skip`; PG18 xdist workers scale adaptively (`4` for `< 24`, `6` for `>= 24`) and clamp strictly to `1 <= n <= 8`; lifespan edits select `LIFESPAN_PG18_SMOKE_TESTS` (`< 20` PG18 files) without breaking recall; all modified/created files are `<= 400` lines.

- **Ticket `verify`**: Unit tests in `test_agent_check_stages.py`, `test_agent_check_stages_and_edge_cases.py`, and `test_guardrails_ssot_and_p2_hardening.py` confirm fail-closed `(code_digest, base_rev, coverage_xml_sha256)` receipt reuse, `ORCIA_PG18_WORKERS` clamping (`<= 8`), and curated lifespan PG18 recall.

### 1.4 I/O, Edge Cases & Design Notes
_No I/O matrix recorded in plan._
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/receipts.py` -- Expose `non_empty_sha256` (keeping `_non_empty_sha256` alias)
- [x] `scripts/agent_check_lib/stage_full_helpers.py` -- Implement `resolve_pg18_workers`, `build_pg18_pytest_args`, `write_granular_receipt`, `has_matching_granular_receipt`, and `can_skip_stage_full_coverage_bundle`
- [x] `scripts/agent_check_lib/stages.py` -- Replace `and not base_rev` with coupled `(code_digest, base_rev, coverage_xml_sha256)` bundle gating and adaptive bounded PG18 workers while preserving `coverage_parallel=True`
- [x] `scripts/agent_check_lib/impact.py` -- Replace `allow_main_hub` bypass with curated `LIFESPAN_PG18_SMOKE_TESTS` selection
- [x] `tests/unit/tooling/test_agent_check_stages.py` -- Add unit tests for `(code_digest, base_rev, coverage_xml_sha256)` coupled bundle skipping/fail-closed behavior and `ORCIA_PG18_WORKERS` clamping (`1 <= n <= 8`)
- [x] `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` -- Update coverage XML tampering test and assert `LIFESPAN_PG18_SMOKE_TESTS` paths exist
- [x] `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` -- Add unit test verifying lifespan edits select `LIFESPAN_PG18_SMOKE_TESTS` and direct importers with `< 20` PG18 files

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `tests/unit/tooling/test_agent_check_stages.py`, `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py`, `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` | Pure Python tooling (`receipts.py`, `stage_full_helpers.py`, `stages.py`, `impact.py`); hermetic `<= 1.0 s` |
| L1b | N/A | N/A | No frontend UI or TypeScript changes |
| L2 | N/A | N/A | No database, SQL, or integration fixture changes |
| L3 | N/A | N/A | No FastAPI router runtime or OpenAPI schema changes |
| L4 | N/A | N/A | No browser or LLM evaluation changes |
| Security | N/A | N/A | No auth, RBAC, SSRF, or redaction changes |
| L5 | N/A | N/A | No production runtime or performance benchmark target |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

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
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 1.01 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/mypy --strict apps/api apps/worker packages/…` |
| `lint-tests` | `PASS` | 0 | 11.34 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 16.38 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python -m pytest tests/unit/test_i18n_backen…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.15 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python -m pytest tests/unit/test_integration…` |
| `lint-imports` | `PASS` | 0 | 0.63 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/lint_spine.py --workspace doc…` |
| `rules-lint` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.23 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/generate_test_fixture_index.p…` |
| `openapi-check` | `PASS` | 0 | 12.70 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/generate_vitest_openapi_mocks…` |
| `coverage-gate` | `PASS` | 0 | 0.46 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/agent_check_lib/coverage_gate…` |
| `diff-cover` | `PASS` | 0 | 0.58 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python -m diff_cover.diff_cover_tool /home/r…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `6,843,632` / `2,513,350` |
| Weighted Cost / Pro Share | `1,802,550.35` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `91.6%` / `2.1%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `1bee06d8-3b8f-4e9f-a5b0-313cc13d11f7, f6089de4-544e-4f80-9464-1efeff979528` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 32 | 4,578,955 | 93.2% | 29,700 | 857,360.50 | 47.6% |
| `gemini-4-hydrogen-tiered-high` | 14 | 473,592 | 86.3% | 14,749 | 164,885.80 | 9.2% |
| `gemini-4-neon-high` | 22 | 1,791,085 | 88.9% | 40,733 | 780,304.05 | 43.3% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 7 | 963,718 |
| `other_tool` | 5 | 673,146 |
| `read_docs` | 3 | 162,287 |
| `read_src` | 14 | 852,824 |
| `read_test` | 8 | 699,750 |
| `run_test_or_check` | 11 | 1,548,180 |
| `shell_explore` | 14 | 1,157,675 |
| `write_docs` | 1 | 145,274 |
| `write_src` | 3 | 375,358 |
| `write_test` | 2 | 265,420 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Quick (`quick`, flash):** 0 CRITICAL / 0 HIGH / 0 MEDIUM / 1 LOW informational note (`lifespan_touched` matches any path containing `"lifespan"`, now bounded to the 4 curated `LIFESPAN_PG18_SMOKE_TESTS`, no action required). Verified `REQ-07..REQ-09`, `INV-1..INV-5` (`<= 400 L` on all modified/created files) on `.agent_check/tmp/diff-333628c71fba.diff`.
