---
title: 'AD17-08: Harden agent_check runner meta-tests for critical impact, receipt invalidation, fail-closed errors, and mutants'
type: feature
ticket: 8
created: '2026-12-11'
status: done
baseline_revision: '2b28159fd65a0f704fa39fe4125817e08d8a4ae4'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - scripts/agent_check.py
  - scripts/agent_check_lib/receipts.py
  - scripts/agent_check_lib/coverage_gate.py
  - scripts/agent_check_lib/tier1_risk.py
  - scripts/agent_check_lib/stages.py
  - scripts/run_mutmut_gate.py
  - scripts/agent_check_lib/mutmut_gate.py
  - tests/unit/tooling/test_agent_check_receipts_and_bounce.py
  - tests/unit/tooling/test_stage3_coverage_and_impact_recall.py
  - tests/unit/tooling/test_agent_check_stages_and_edge_cases.py
  - tests/unit/tooling/test_mutmut_gate.py
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-19, REQ-20, OKR-4, INV-1

**Problem:** Existing runner meta-tests leave self-test blind spots across `.venv/*.dist-info` add/remove, governance JSON config (`test_budgets.json`, `lint_tests_ratchet.json`), `scripts/agent_check_lib/` edits, Tier-1 impact recall across unit/security/PG18 suites, Stage 3 fail-closed behavior on missing or corrupt `coverage.xml` and subprocess/infra errors (where `evaluate_tier1_coverage_xml` raises unhandled `ET.ParseError` and `run_combined_diff_cover` omits `fail_on_missing=True`), and end-to-end synthetic surviving-mutant rejection in `run_mutmut_gate`.

**Approach:** Tighten fail-closed XML validation and stale-XML cleanup in `tier1_risk.py`, `coverage_gate.py`, and `stages.py`, then extend the 4 canonical `tests/unit/tooling/` files with fast (`<= 1.0 s`), socket-hermetic sentinel meta-tests covering all 4 receipt axes, Tier-1 impact recall, Stage 3 infra/XML failure modes, and a zero-mock `tmp_path` synthetic surviving-mutant fixture.

## Boundaries & Constraints

**Always:** `INV-1` (Strict Anti-Bloat Guardrails — `scripts/lint_tests.py` exits `0`, `<= 5` mocks per test, `<= 10` hard cap, zero removed assertions); keep every new test socket-hermetic and `<= 1.0 s` under `scripts/agent_check.py budget` with zero new `slow_unit_test_allowlist` entries; keep `scripts/agent_check_lib/*.py <= 400 L`; remove all transient `mutants/`, `.coverage*`, and `coverage.xml` artifacts before commit.

**Never:** Touch production packages under `apps/` or `packages/`; mutate real repository files during tests; add new `slow_unit_test_allowlist` entries; reach into `AD17-09` (ref `9`: Playwright flake quarantine protocol, Nightly reliability telemetry, Test Data Strategy docs, and Nightly per-module Tier-1 mutant triage).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-19 | Receipt invalidation on all 4 axes | Mutate `.venv/*.dist-info` (add/edit/remove), `scripts/test_budgets.json` & `scripts/lint_tests_ratchet.json`, `ORCIA_*` env (add/edit/remove), or `scripts/agent_check_lib/*.py`; keep unrelated env unchanged | Digest changes on each of the 4 axes and `has_matching_receipt` returns `False`; unrelated env leaves digest identical; raw `ORCIA_*` secret absent from receipt JSON | No error expected |
| REQ-19 | Critical Tier-1 impact recall | Touch Tier-1 files (`auth.py`, `governed_tool_router.py`, `permissions/broker.py`, `outbox_relay.py`) in real-repo precomputed graph and miniature hermetic temp repo | `select_impacted_targets` selects impacted `tests/unit/`, `tests/security/`, and `tests/integration/` (PG18) suites | No error expected |
| REQ-19 | Missing or corrupt `coverage.xml` in Stage 3 | `coverage xml` exits `0` without writing XML, or `coverage.xml` contains truncated `<coverage><broken` / non-Cobertura `<html/>` | `evaluate_tier1_coverage_xml` returns `(1, "[tier1-coverage] failed: ...")`; `run_combined_diff_cover` & `run_stage_full` exit non-zero | Unlink stale/corrupt `coverage.xml`; write zero `full-unit`/`full-diff-cover` receipts |
| REQ-19 | Stage 3 subprocess / infra error | `coverage combine`, `coverage xml`, `diff-cover`, or `run_pytest_suite` returns non-zero / `127` / `timed_out=True` | `run_stage_full` exits non-zero, cleans `.coverage*`, records failure state | Zero `full-unit`/`full-diff-cover`/`full-vitest` receipts written; stale `coverage.xml` removed |
| REQ-20, OKR-4 | Synthetic surviving mutant detection | Temp repo with synthetic module, test, and executable `.venv/bin/mutmut` shim running original + 2 real mutated variants (1 killed, 1 surviving) | `execute_mutmut_gate` / `run_mutmut_gate` fails closed (`exit_code == 1`) on `min_score=75.0` and on empty `baseline_survivors` citing exact surviving mutant name; passes (`0`) once test kills mutant | Ephemeral `.agent_check/tmp/mutmut-*` and `mutants/` removed in `finally` |
| INV-1 | Anti-bloat & runtime budget | Full `tests/unit/tooling/` + `scripts/lint_tests.py` + `scripts/agent_check.py budget` | All tests pass in `<= 1.0 s` each (outside existing allowlist); `0` lint violations | Fail gate on any slow test or mock/assertion violation |

</frozen-after-approval>

## Code Map

- `scripts/agent_check_lib/tier1_risk.py` (`evaluate_tier1_coverage_xml`, L155–176) -- Catch `(ET.ParseError, OSError)` and reject `root.tag != "coverage"` with `(1, "[tier1-coverage] failed: corrupt coverage XML ...")`.
- `scripts/agent_check_lib/coverage_gate.py` (`run_combined_diff_cover`, L219–299; imports L18–48) -- Collapse multi-line `tier1_risk` imports to stay `<= 400 L`; fail closed if `xml_path` missing after `coverage xml`; pass `fail_on_missing=True` to `evaluate_tier1_coverage_xml`; unlink `xml_path` on `combine`/`xml`/`diff-cover`/`tier1` failure. Do NOT unlink `xml_path` before `coverage xml` directly inside `run_combined_diff_cover` (preserves `test_coverage_gate_base_rev.py` L196–205).
- `scripts/agent_check_lib/stages.py` (`run_stage_full`, L178–260) -- Unlink stale `coverage_xml_path` when `not can_skip_unit` before running suites and on `rc_dc != 0`.
- `scripts/agent_check_lib/receipts.py` (`compute_worktree_digest`, `_venv_dist_digest`, `_runner_source_digest`, L55–150) -- Read-only reference; all 4 axes already hashed.
- `scripts/agent_check_lib/mutmut_gate.py` & `_mutmut_ephemeral.py` (`execute_mutmut_gate`, `run_mutmut_gate`, `stage_ephemeral_workspace`) -- Read-only reference; exercises real `_default_run_cmd` against `resolve_venv_dir(repo_root) / "bin" / "mutmut"`.
- `tests/unit/tooling/test_agent_check_receipts_and_bounce.py` (176 L) -- Reuse `_init_temp_git_repo`; add 4-axis invalidation sentinel test.
- `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` (453 L) -- Reuse precomputed `graph` in `test_impact_selector_selects_pg18_integration_and_epic30_31_recall` for real Tier-1 recall; update L127 fake `coverage xml` handler to write `<coverage/>` so `diff-cover` fail branch stays exercised; add fast (`< 50 ms`) hermetic sentinel for Tier-1 impact + missing/corrupt `coverage.xml`.
- `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py` (302 L) -- Reuse `_setup_repo`; add Stage 3 fail-closed subprocess/infra & corrupt-XML no-receipt test.
- `tests/unit/tooling/test_mutmut_gate.py` (397 L) -- Reuse `_init_fake_repo` pattern; add zero-mock executable `.venv/bin/mutmut` synthetic surviving-mutant sentinel test.

## Tasks & Acceptance

**Execution:**
- [x] `docs/implementation-artifacts/tech-lead-reports/2026-12-11-story-ad17-08-agent-check-runner-and-mutmut-meta-tests-tech-lead-report.md` -- Create TLR §1–§2 pre-edit (staged in `.agent_check/tmp/pre-edit-tlr-ad17-08.md` to keep `test_generate_tlr_index.py`/`test_site_catalog_sync.py` green until closure §3 sync) -- Satisfies `R-CORE-11`.
- [x] `scripts/agent_check_lib/tier1_risk.py` -- Handle `(ET.ParseError, OSError)` and non-`<coverage>` root in `evaluate_tier1_coverage_xml` -- Guarantees fail-closed exit `1` on corrupt `coverage.xml` (`REQ-19`).
- [x] `scripts/agent_check_lib/coverage_gate.py` & `scripts/agent_check_lib/stages.py` -- Fail closed on missing XML after `coverage xml`, pass `fail_on_missing=True`, unlink stale/corrupt `coverage.xml` on Stage 3 start (when running) and on failure, keep `coverage_gate.py <= 400 L` -- Eliminates silent Stage 3 skips and stale XML (`REQ-19`).
- [x] `tests/unit/tooling/test_agent_check_receipts_and_bounce.py` -- Add `@pytest.mark.story("AD17-08")` test verifying all 4 receipt invalidation axes + unrelated env stability -- Covers `REQ-19` receipt axis matrix.
- [x] `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` -- Add real-repo Tier-1 recall cases (reusing existing `graph`) + fast hermetic Tier-1 impact and missing/corrupt `coverage.xml` fail-closed sentinel -- Covers `REQ-19` impact + XML without exceeding `1.0 s`.
- [x] `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py` -- Add `@pytest.mark.story("AD17-08")` test for `run_stage_full` & `coverage_gate` fail-closed subprocess/infra/corrupt-XML exits with zero receipts written and `.coverage*`/`coverage.xml` cleanup -- Covers `REQ-19` Stage 3 resilience.
- [x] `tests/unit/tooling/test_mutmut_gate.py` -- Add `@pytest.mark.story("AD17-08")` zero-mock synthetic surviving-mutant fixture test invoking real `_default_run_cmd` against `tmp_path/.venv/bin/mutmut` -- Covers `REQ-20` / `OKR-4` without touching real repo files.

**Acceptance Criteria:**
- REQ-19: WHEN `.venv/*.dist-info`, `scripts/test_budgets.json`, `scripts/lint_tests_ratchet.json`, `ORCIA_*` env, or `scripts/agent_check_lib/*.py` changes, `compute_worktree_digest` shall change and `has_matching_receipt` shall return `False`.
- REQ-19: WHEN a critical Tier-1 file (`auth.py`, `governed_tool_router.py`, `permissions/broker.py`, `outbox_relay.py`) changes, `select_impacted_targets` shall include impacted unit, security, and PG18 integration tests.
- REQ-19: WHEN `coverage.xml` is missing, truncated, malformed, or Stage 3 hits a subprocess/infra failure, `evaluate_tier1_coverage_xml`, `run_combined_diff_cover`, and `run_stage_full` shall exit non-zero, remove stale/corrupt XML and `.coverage*`, and write zero receipts.
- REQ-20 (OKR-4): WHEN an injected synthetic surviving mutant runs through `execute_mutmut_gate` / `run_mutmut_gate` via real subprocess execution in `tmp_path`, the gate shall fail closed citing the surviving mutant name, pass once killed, and leave zero `mutants/` directories.
- INV-1: WHEN `scripts/agent_check.py budget`, `scripts/lint_tests.py`, `scripts/agent_check.py static`, and `scripts/agent_check.py full` run, all checks shall exit `0` with zero new `slow_unit_test_allowlist` entries and zero leftover `mutants/`, `.coverage*`, or `coverage.xml` files.

## Implementation Notes

## Plan Change Log

## Review Triage Log

| Lens | Finding | Verdict | Evidence / Resolution |
| :--- | :--- | :--- | :--- |
| `quick` | Missing TLR file in `docs/implementation-artifacts/tech-lead-reports/` (`R-CORE-11`) | `false` | Pre-edit §1–§2 TLR was drafted at `.agent_check/tmp/pre-edit-tlr-ad17-08.md` (matching `AD17-04`/`AD17-05`) because an unindexed `*-tech-lead-report.md` in `tech-lead-reports/` breaks `test_generate_tlr_index.py` and `test_site_catalog_sync.py` prior to Step 5 `generate_story_tlr.py --sync-index` + `pnpm site:sync`. |
| `quick` | `test_stage3_coverage_and_impact_recall.py` (585 L) and `test_mutmut_gate.py` (529 L) exceed `<= 400 L` (`R-CORE-11`) | `low` (rejected) | `test_stage3_coverage_and_impact_recall.py` was already 453 L pre-edit; plan and `R-CORE-02` explicitly required extending the 4 canonical `tests/unit/tooling/` files without creating new files. All automated gates (`lint_tests.py`, `static`, `budget`, `full`) pass 0 violations; splitting into new files is a non-trivial refactor outside plan scope. |

## Design Notes

- **Budget-safe Tier-1 impact recall (`<= 1.0 s`):** Full-repo AST graph construction takes ~16–21 s and is already allowlisted in `test_impact_selector_selects_pg18_integration_and_epic30_31_recall`. Adding real-repo Tier-1 assertions inside that test reuses `graph` at ~20 ms cost, while a separate hermetic `tmp_path` sentinel verifies unit + security + PG18 selection in `< 30 ms` with zero new allowlist entries.
- **Zero-mock synthetic mutant detection (`< 150 ms`):** Writing a small executable Python script to `tmp_path/repo/.venv/bin/mutmut` lets `execute_mutmut_gate` run its real `stage_ephemeral_workspace` + `_default_run_cmd` (`subprocess.run`) + `parse_mutmut_results` + `evaluate_mutmut_gate` + baseline diff + `finally` cleanup path against real Python mutations of a synthetic `synth_guard.py` module without mutating repo files or exceeding `1.0 s`.
- **Backwards-compatible `run_combined_diff_cover`:** Unlinking stale `coverage.xml` inside `run_stage_full` (when `not can_skip_unit`) and on failure inside `run_combined_diff_cover` (rather than before `coverage xml` inside `run_combined_diff_cover`) preserves `test_coverage_gate_base_rev.py` while ensuring Stage 3 never reuses stale XML.

## Verification

### AD-17 Test Delta

| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend` | `tests/unit/tooling/test_agent_check_receipts_and_bounce.py`, `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`, `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py`, `tests/unit/tooling/test_mutmut_gate.py` | 4-axis receipt invalidation, Tier-1 impact recall, Stage 3 missing/corrupt XML & infra fail-closed exits with zero receipts, and synthetic surviving-mutant rejection | `<= 1.0 s` per test, socket-hermetic, `<= 5` mocks, `0` padding, `@pytest.mark.story("AD17-08")` |
| **L1b — TS / Vitest** | `N/A` | — | Python runner governance tooling only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | No database, Redis, or S3 runtime change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No OpenAPI or connector port change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No prompt or LLM eval change | `N/A` |
| **Security / Red-Team** | `N/A` | — | No runtime security matrix change | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow change | `N/A` |
| **Perf — Latency** | `N/A` | — | No latency benchmark change | `N/A` |

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/ --no-cov -q` -- expected: exit `0`, all new tests `<= 1.0 s`
- `.venv/bin/python scripts/lint_tests.py` -- expected: exit `0`
- `.venv/bin/python scripts/agent_check.py budget` -- expected: exit `0`, zero new `slow_unit_test_allowlist` entries
- `.venv/bin/python scripts/agent_check.py static` -- expected: exit `0`
- `.venv/bin/python scripts/agent_check.py full --base-rev 2b28159fd65a0f704fa39fe4125817e08d8a4ae4 --skip-docs-site` -- expected: exit `0`
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --story-id AD17-08` -- expected: exit `0`
- `git status --short` -- expected: zero leftover `mutants/`, `.coverage*`, or `coverage.xml` artifacts
