---
title: 'AD17-09: Flake quarantine, test data & mutant triage'
type: feature
ticket: 9
created: '2026-12-11'
status: built
baseline_revision: '833f48e684441202fee0172bbe406f34f6720aa1'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: thorough
review_source: pinned
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 0
context:
  - .agent_check/tmp/scout_pack-story-ad17-09-flake-quarantine-test-data-and-mutant-triage.md
  - apps/web/playwright.config.ts
  - .github/workflows/e2e.yml
  - .github/workflows/nightly-quality.yml
  - scripts/lint_tests.py
  - scripts/lint_tests_ratchet.json
  - scripts/agent_check_lib/mutmut_gate.py
  - scripts/agent_check_lib/_mutmut_ephemeral.py
  - docs/testing-strategy.md
---

<frozen-after-approval reason="human-owned intent">

## Intent
**Traces:** REQ-21, REQ-22, REQ-23, REQ-24, INV-1, INV-3, INV-4, OKR-4
**Problem:** `--retries=0` Playwright CI & Nightly `mutmut` lack linted quarantine, telemetry, Test Data docs, and Tier-1 triage.
**Approach:** Lint `test_quarantine.json`, emit pass/flake JSONs, add `--triage-report`, update `docs/testing-strategy.md`, extend tests.

## Boundaries & Constraints
**Always:** `INV-1`, `INV-3`, `INV-4`; `retries: 0`/`--retries=0`; delegate (`bmad-dev-worker`, `R-ROUTE-01`, `<=12` files); `T-D3` `thorough` (`arch-orcia` `pro`, `edge-case-hunter` `flash`, `verification-gap` `flash`) for story `9/9`.
**Never:** Retries; unowned/unexpiring quarantine; alter `write_survivors_report`; edit `apps/`/`packages/`; break `test_agent_rules_and_fixture_index.py`; push.

## I/O & Edge-Case Matrix
| ID | Scenario | Input | Expected | Error |
|---|---|---|---|---|
| REQ-21 | Quarantine | Valid vs bad/expired/unreg | Valid ok; bad fails | `[quarantine]` |
| REQ-22, OKR-4 | Telemetry | Shard & Nightly JSONs | Pass/flake; `--retries=0` | Bad JSON ok |
| REQ-23 | Docs | `docs/testing-strategy.md` | Factories, JSONL, PII | `site:check` |
| REQ-24, OKR-4 | Triage | Tier-1 & other survivors | `[TIER-1:<domain>]` + JSON | Survivors ok |
| INV-1, INV-3 | Gates | Lint/full/budget/BMAD | Exit `0`, `entries: []` | Blocks close |

</frozen-after-approval>

## Code Map
- `.agent_check/tmp/scout_pack-story-ad17-09-flake-quarantine-test-data-and-mutant-triage.md`
- `scripts/test_quarantine.json` - `{"schema_version": 1, "entries": []}`
- `scripts/lint_tests_lib/quarantine.py` (`<=160L`) - Registry/AST
- `scripts/lint_tests_lib/anti_padding.py` (L1-25) - Re-exports
- `scripts/lint_tests.py` (L103-211) - `check_test_quarantine`
- `scripts/ci_reliability_summary.py` (`<=180L`, stdlib) - CLI
- `scripts/agent_check_lib/_mutmut_ephemeral.py` (L183-242) - `build_survivor_triage_report`, `write_triage_report`
- `scripts/agent_check_lib/mutmut_gate.py` (L171-367) - `--triage-report`, stdout
- `.github/workflows/e2e.yml` (L130-166) - Telemetry; `--retries=0`
- `.github/workflows/nightly-quality.yml` (L69-93+) - `--triage-report`, summary
- `docs/testing-strategy.md` (§4.4-4.7, §6, §8.4) - Quarantine/Data
- `tests/unit/tooling/{test_lint_tests_ratchet,test_mutmut_gate}.py` - `AD17-09`

## Tasks & Acceptance
**Execution (`bmad-dev-worker`, `R-ROUTE-01`, 12 files):**
- [x] TLR §1-2 (`.agent_check/tmp/pre-edit-tlr-ad17-09.md`)
- [x] Quarantine lint (`REQ-21`) & telemetry (`REQ-22`)
- [x] Tier-1 triage & Nightly upload (`REQ-24`)
- [x] Docs (`REQ-23`) & unit tests (`REQ-21..24`, `<=1.0s`, `<=5` mocks)
- [x] `post-worker`, `T-D3` `thorough` review, TLR §3, closure

**ACs:**
- REQ-21: WHEN quarantine invalid/expired/unreg, `lint_tests.py` fails `[quarantine]`; `--retries=0` kept.
- REQ-22 (OKR-4): WHEN `e2e.yml`/`nightly-quality.yml` run telemetry, CI emits pass/flake JSONs.
- REQ-23: WHEN checking `docs/testing-strategy.md`, factories/JSONL/PII/quarantine pass `check_agent_rules.py` & `site:check`.
- REQ-24 (OKR-4): WHEN survivors exist, stdout & `--triage-report` lead Tier-1; Nightly uploads on fail.

## Implementation Notes
## Plan Change Log
- **Review-driven `R-CORE-11` & marker-registry adjustment (`2026-12-11`):** Reverted edits to pre-existing `> 400 L` files (`scripts/lint_tests_lib/anti_padding.py`, `tests/unit/tooling/test_lint_tests_ratchet.py`, `tests/unit/tooling/test_mutmut_gate.py`), imported `quarantine.py` directly in `scripts/lint_tests.py`, added `pyproject.toml` (`quarantine` marker registration), and placed `AD17-09` tests into dedicated `<= 400 L` subdomain modules (`tests/unit/tooling/test_quarantine_and_reliability_summary.py`, `tests/unit/tooling/test_mutmut_triage.py`), keeping total repo files at 12.

## Review Triage Log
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
## Design Notes
Quarantine in `quarantine.py` (`anti_padding.py` 410L); require `test_quarantine.json` on repo/arg. Emit `--triage-report` unconditionally; keep `write_survivors_report`.

## Verification
### AD-17 Test Delta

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

**Commands (`EPIC=docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution`):**
- `.venv/bin/python scripts/lint_tests.py`
- `.venv/bin/pytest tests/unit/tooling/test_{lint_tests_ratchet,mutmut_gate,agent_rules_and_fixture_index,live_eval_harness_budget,perf_benchmark_stats}.py --no-cov -q`
- `.venv/bin/python scripts/agent_check.py static`
- `.venv/bin/python scripts/agent_check.py full`
- `.venv/bin/python scripts/agent_check.py budget`
- `.venv/bin/python _bmad/method/scripts/tickets.py status $EPIC`
- `.venv/bin/python _bmad/method/scripts/tickets.py trace $EPIC`
- `.venv/bin/python _bmad/method/scripts/spec_lint.py $EPIC`
- `.venv/bin/python scripts/check_implementation_docs.py`
- `pnpm site:check`
