---
date: 2026-12-11
story: "AD17-09"
domain: "Testing Governance (feature)"
summary: "Preserve zero Playwright CI retries while adding Nightly flake detection, a lint-enforced time-boxed quarantine registry with owner/ticket/expiry, Test Data Strategy documentation in AD-17, and per-m…"
status: built
route: dispatch
baseline_commit: "833f48e684441202fee0172bbe406f34f6720aa1" # pragma: allowlist secret
review_loop_iteration: 0
---

# AD17-09 — AD17-09: Formalize flaky test quarantine protocol, test data strategy, and Tier-1 surviving mutant triage

- **Date**: 2026-12-11
- **Story / Sprint Key**: `AD17-09`
- **Capability(ies)**: `REQ-21`, `REQ-22`, `REQ-23`, `REQ-24`
- **Author / Context**: Preserve zero Playwright CI retries while adding Nightly flake detection, a lint-enforced time-boxed quarantine registry with owner/ticket/expiry, Test Data Strategy documentation in AD-17, and per-module surviving mutant triage in Nightly mutmut reporting. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-21, REQ-22, REQ-23, REQ-24, INV-1, INV-3, INV-4, OKR-4
**Problem:** `--retries=0` Playwright CI & Nightly `mutmut` lack linted quarantine, telemetry, Test Data docs, and Tier-1 triage.
**Approach:** Lint `test_quarantine.json`, emit pass/flake JSONs, add `--triage-report`, update `docs/testing-strategy.md`, extend tests.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1`, `INV-3`, `INV-4`; `retries: 0`/`--retries=0`; delegate (`bmad-dev-worker`, `R-ROUTE-01`, `<=12` files); `T-D3` `thorough` (`arch-orcia` `pro`, `edge-case-hunter` `flash`, `verification-gap` `flash`) for story `9/9`.
**Never:** Retries; unowned/unexpiring quarantine; alter `write_survivors_report`; edit `apps/`/`packages/`; break `test_agent_rules_and_fixture_index.py`; push.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: .venv/bin/python scripts/lint_tests.py rejects expired/unowned quarantines, nightly-quality.yml & e2e.yml emit reliability and per-module mutant triage reports, and AD-17 documents the Test Data Strategy.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input | Expected | Error |
|---|---|---|---|---|
| REQ-21 | Quarantine | Valid vs bad/expired/unreg | Valid ok; bad fails | `[quarantine]` |
| REQ-22, OKR-4 | Telemetry | Shard & Nightly JSONs | Pass/flake; `--retries=0` | Bad JSON ok |
| REQ-23 | Docs | `docs/testing-strategy.md` | Factories, JSONL, PII | `site:check` |
| REQ-24, OKR-4 | Triage | Tier-1 & other survivors | `[TIER-1:<domain>]` + JSON | Survivors ok |
| INV-1, INV-3 | Gates | Lint/full/budget/BMAD | Exit `0`, `entries: []` | Blocks close |

Quarantine in `quarantine.py` (`anti_padding.py` 410L); require `test_quarantine.json` on repo/arg. Emit `--triage-report` unconditionally; keep `write_survivors_report`.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] TLR §1-2 (`.agent_check/tmp/pre-edit-tlr-ad17-09.md`)
- [x] Quarantine lint (`REQ-21`) & telemetry (`REQ-22`)
- [x] Tier-1 triage & Nightly upload (`REQ-24`)
- [x] Docs (`REQ-23`) & unit tests (`REQ-21..24`, `<=1.0s`, `<=5` mocks)
- [x] `post-worker`, `T-D3` `thorough` review, TLR §3, closure

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Create` | `tests/unit/tooling/test_quarantine_and_reliability_summary.py`, `tests/unit/tooling/test_mutmut_triage.py` | Quarantine expiry/owner/ticket/marker lint (`REQ-21`), E2E/Nightly telemetry (`REQ-22`), docs contracts (`REQ-23`), Tier-1 survivor triage (`REQ-24`) | `<= 1.0 s` per test, socket-hermetic, `<= 5` mocks, `0` padding, `@pytest.mark.story("AD17-09")` |
| **L1b — TS / Vitest** | `N/A` | — | Python lint, CI workflow, and docs scope only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | No database, Redis, or S3 runtime change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No OpenAPI or connector port change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | Golden dataset versioning documented, not altered at runtime | `N/A` |
| **Security / Red-Team** | `N/A` | — | No runtime security matrix change | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | Preserves `--retries=0`; CI JSON telemetry summary added in `e2e.yml` | `N/A` |
| **Perf — Latency** | `N/A` | — | No latency benchmark change | `N/A` |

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
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.95 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connec…` |
| `lint-tests` | `PASS` | 0 | 9.69 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 17.01 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_an…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.11 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_a…` |
| `lint-imports` | `PASS` | 0 | 0.58 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_spine.py --workspace docs/planning-a…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.96 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 17.06 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |
| `coverage-gate` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --xml /h…` |
| `diff-cover` | `PASS` | 0 | 0.55 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/Docume…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `19,498,656` / `7,481,311` |
| Weighted Cost / Pro Share | `4,546,683.50` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `91.4%` / `9.8%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `46b8189b-7526-4687-abcc-6d5a4bfb475a, 5902beb1-92fa-401b-b8bd-a28c25875879, 59b208f2-49ca-4361-90ed-2595a36877ca, acbeb9ed-321c-4a20-a10d-0…` |
| Always-On Rule Bytes | `AGENTS.md=3873 B`, `always-on=3884 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 52 | 8,949,094 | 91.6% | 30,839 | 1,691,322.30 | 37.2% |
| `gemini-4-hydrogen-tiered-high` | 93 | 7,930,008 | 93.1% | 129,617 | 1,801,363.10 | 39.6% |
| `gemini-4-hydrogen-tiered-xhigh` | 14 | 1,385,847 | 88.8% | 24,312 | 375,488.40 | 8.3% |
| `gemini-4-neon-high` | 16 | 1,233,707 | 81.9% | 32,090 | 678,509.70 | 14.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 30 | 4,535,730 |
| `other_tool` | 15 | 2,073,998 |
| `read_docs` | 4 | 353,075 |
| `read_src` | 37 | 2,860,396 |
| `read_test` | 20 | 1,654,107 |
| `run_test_or_check` | 43 | 4,988,371 |
| `shell_explore` | 10 | 1,208,227 |
| `write_docs` | 3 | 431,854 |
| `write_src` | 5 | 554,065 |
| `write_test` | 8 | 838,833 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
- **Review-driven `R-CORE-11` & marker-registry adjustment (`2026-12-11`):** Reverted edits to pre-existing `> 400 L` files (`scripts/lint_tests_lib/anti_padding.py`, `tests/unit/tooling/test_lint_tests_ratchet.py`, `tests/unit/tooling/test_mutmut_gate.py`), imported `quarantine.py` directly in `scripts/lint_tests.py`, added `pyproject.toml` (`quarantine` marker registration), and placed `AD17-09` tests into dedicated `<= 400 L` subdomain modules (`tests/unit/tooling/test_quarantine_and_reliability_summary.py`, `tests/unit/tooling/test_mutmut_triage.py`), keeping total repo files at 12.
- **Review Triage Log**:
| Lens | Finding | Verdict | Evidence / Resolution |
| :--- | :--- | :--- | :--- |
| `arch-orcia` | `anti_padding.py` (422 L), `test_lint_tests_ratchet.py` (732 L), `test_mutmut_gate.py` (629 L) exceed `R-CORE-11` (`<= 400 L`) / subdomain cohesion | `high` (`bad_plan` -> fixed) | Reverted all 3 pre-existing files; imported `quarantine.py` directly in `scripts/lint_tests.py`; split `AD17-09` tests into `test_quarantine_and_reliability_summary.py` (285 L) and `test_mutmut_triage.py` (160 L). |
| `arch-orcia` | `@pytest.mark.quarantine` unregistered in `pyproject.toml` `[tool.pytest.ini_options].markers` & `docs/testing-strategy.md` §7.2 | `medium` (`bad_plan` -> fixed) | Registered `quarantine` in `pyproject.toml` markers and added `quarantine` to `docs/testing-strategy.md` §7.2 prose & marker table. |
| `arch-orcia` / `edge-case-hunter` | Python class-level `@pytest.mark.quarantine` (`ast.ClassDef.decorator_list`) ignored in `scripts/lint_tests_lib/quarantine.py` | `medium` (`patch` -> fixed) | Added `cls.decorator_list` check (`Unregistered class quarantine marker: <rel>::<cls.name>`) and `(cls.name, fn)` method resolution in `quarantine.py`. |
| `arch-orcia` / `edge-case-hunter` | Playwright multi-line / comment-preceded `test.skip`/`test.fixme` missed & `startswith(f"{rel}::")` suppressed unregistered `@quarantine` tests in same `.spec.ts` | `medium` (`patch` -> fixed) | Updated `quarantine.py` to strip comments, match multi-line `test|describe.(skip|fixme)` with `quarantine|flaky`, check `prev_comment`, and require `rel in registered_ids`. |
| `arch-orcia` | `date.today()` uses local TZ instead of UTC; stale `test_id` symbol existence not checked | `low` (`patch` UTC / `rejected` stale `test_id`) | Switched `load_quarantine_registry` to `datetime.now(UTC).date()`; rejected stale `test_id` AST symbol lookup as unnecessary complexity while `entries: []` is enforced empty in CI. |
| `arch-orcia` | `nightly-reliability-summary` uses `if: always()` instead of `if: always() && !cancelled()` | `low` (`patch` -> fixed) | Updated `.github/workflows/nightly-quality.yml` job `if` condition to `if: always() && !cancelled()`. |
| `edge-case-hunter` | `_resolve_mutant_module` could match directory entry in `only_mutate` without `.py` suffix | `medium` (`patch` -> fixed) | Added `if not rel_mod.endswith(".py"): continue` in `scripts/agent_check_lib/_mutmut_ephemeral.py`. |
| `edge-case-hunter` | `_walk_playwright_suite` raises `TypeError` on non-list scalar `specs`/`tests`/`suites` | `medium` (`patch` -> fixed) | Guarded `specs`, `tests`, and `suites` with `isinstance(..., list)` in `scripts/ci_reliability_summary.py`. |
| `verification-gap` | Missing `run_mutmut_gate` test verifying unconditional `--triage-report` + `write_survivors` emission on passing 0-survivor run | `medium` (`patch` -> fixed) | Added 0-survivor `run_mutmut_gate(..., write_survivors=..., triage_report=...)` dual-output assertion in `tests/unit/tooling/test_mutmut_triage.py`. |
