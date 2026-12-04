---
status: done
date: 2026-12-04
slug: fix-false-security-gates
scope: P0 — Reliable Gates (Playwright assertion guard, zero-trust gate runner, fail-closed E2E sharding, HEAD static restoration)
---

# Tech Lead Report — P0 Reliable Gates: Closing Four "False Sense of Security" Gate Failures

**Date:** 2026-12-04
**Branch / HEAD audited:** `fix_false_security_gates` @ `b818a8a7` (implemented on `reliable_security_gates` @ `b818a8a7`)
**Status:** Implemented and verified (`§1–§3` complete; approved cleanups included)

---

## 1. Needs Analysis

### 1.1 Empirical Reconnaissance on `HEAD` (`b818a8a7`)

All four failure modes from the Epic 33 / Epic 34 Wave 1 cross-audit were verified read-only against `HEAD` (`b818a8a7`) using the main repository virtualenv (`/home/romain/Documents/Projects/ORCIA/.venv/bin/*`, since `.venv` is not yet bootstrapped in this fresh worktree — `bash scripts/init_worktree.sh` will be required once execution is approved):

| # | Gate / Check Observed on `HEAD` | Exit Code | Key Empirical Finding |
| :--- | :--- | :---: | :--- |
| 1 | `ASSERT_LINE_RE` (`scripts/lint_tests_lib/diff_and_routes.py:10`) | Confirmed defect | Regex `^\s*(?:assert\b\|expect\s*\()` misses **1,106** `await expect(...)` / `await expect.poll(...)` lines across `apps/web/e2e/*.spec.ts` and **793** `with pytest.raises/warns(...)` lines across `tests/`. |
| 2 | Zero-trust post-worker gate runner & audits | Confirmed gap | No reusable Python gate runner with structured verdict JSON exists. `english_dev_audit` is absent from both `static_gates.py` and `impact.py` (`DEFAULT_ALWAYS_RUN_AUDITS`); `_find_french_in_ts_comments()` misses inline trailing `// ...` comments; `site:check` only runs at end of Stage 3 (`full`); `evaluate_tier1_coverage_xml()` returns `rc=0` when coverage XML is missing; `mypy --strict tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py` **still fails (`RC=1`) at line 305**. |
| 3 | Playwright E2E sharding & completeness (`apps/web/e2e/`, `playwright.config.ts`, `.github/workflows/e2e.yml`) | Confirmed gap | **29 `.spec.ts` files** exist in `apps/web/e2e/`. No local shard runner or anti-degradation completeness check exists. `.github/workflows/e2e.yml` merges shard JSONs without checking `expected_specs == executed_specs`. **Concurrency collision hazard found:** `infra/scripts/e2e/e2e_stack_config.py:18` hardcodes a single `.orcia-run/e2e-stack-state.json` shared by `e2e_stack.py`, `reset_day0.py`, and `query_db.py`, which breaks parallel local shards unless isolated via env override. |
| 4a | `ruff format --check .` | **`RC=1` (FAIL)** | **18 test files** would be reformatted on `HEAD` (detailed in §1.2). *(Note: `scripts/lint_tests.py` and `test_story_23_5_search_scope_and_cache_postgres18.py` from the earlier Epic 33 audit are already formatted on `b818a8a7`.)* |
| 4b | `scripts/generate_test_fixture_index.py --check` | **`RC=1` (FAIL)** | **Additional Stage 1 blocker discovered behind `ruff-format`:** `tests/README.md` is stale (`tests/conftest.py` added `shared_openapi_schema` & `shared_readonly_fastapi_app`; `tests/integration/_story_31_4_pack_fixture.py` `pg18_url` fixture tag changed). |
| 4c | `ruff check .` / `lint-imports` / `scripts/lint_tests.py` / `export_openapi.py --check` / `generate_vitest_openapi_mocks.py --check` / `check_agent_rules.py` / `lint_spine.py` | `RC=0` (PASS) | All other Stage 1 Python static checks pass on `HEAD` (`lint-imports`: 5/5 contracts; `lint_tests.py`: 0 strict violations; `lint_spine.py`: `ok: true`, 0 findings). |
| 4d | `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker scripts/agent_check.py scripts/agent_check_lib scripts/lint_tests.py scripts/lint_tests_lib` | `RC=0` (PASS) | `Success: no issues found in 984 source files`. *(Bonus finding: `.github/workflows/ci.yml:44` passes non-existent `packages/orcia-kernel`, which exits `RC=2` because `orcia_kernel` lives under `packages/orcia-core/src/orcia_kernel`.)* |
| 4e | `infra/scripts/sync_site_catalog.py --check` / `check_implementation_docs.py` / `english_dev_audit` + `no_manual_app_state_audit` | `RC=0` (PASS) | 66/66 live capabilities, 300 TLRs in sync, 5/5 audit tests pass on clean `HEAD`. |

### 1.2 Detailed Root-Cause Breakdown

#### Failure 1 — Blind Playwright & Async Assertion Guard (`scripts/lint_tests_lib/diff_and_routes.py`)
- Line 10 defines: `ASSERT_LINE_RE = re.compile(r"^\s*(?:assert\b|expect\s*\()")`.
- `collect_git_test_diff()` and `check_removed_assertions()` already inspect `apps/web/e2e/*.ts(x)`, `*/__tests__/*.ts(x)`, and `tests/**/test_*.py`, but `ASSERT_LINE_RE` fails to match:
  - `await expect(...)`, `await expect.soft(...)`, `await expect.poll(...)`,
  - `expect.soft(...)`, `expect.poll(...)`,
  - `return expect(...)`, `return await expect(...)`, `return expect.soft(...)`, `return expect.poll(...)`,
  - `with pytest.raises(...)`, `with pytest.warns(...)`, `pytest.raises(...)`, `pytest.warns(...)`.
- Because ~99% of Playwright E2E assertions start with `await expect(`, `[removed-assert]` is structurally blind on E2E tests.

#### Failure 2 — Untrusted Self-Reported `finish` & Incomplete Post-Worker Gates
- **Zero-trust gap:** No reusable Python gate runner exists in `scripts/agent_check_lib/` to evaluate deterministic checks independently of worker `finish` payloads and emit a machine-readable Python-authored verdict JSON. (Note: no `epic34_wave1_workflow.py` script is committed in the repo; orchestrator workflows were run ephemerally and need a canonical reusable helper + `agent_check.py` entrypoint.)
- **Audit gaps:**
  - `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py` is missing from `scripts/agent_check_lib/static_gates.py` and `scripts/agent_check_lib/impact.py` (`DEFAULT_ALWAYS_RUN_AUDITS`).
  - `_find_french_in_ts_comments()` (`tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py:120-126`) only checks lines starting with `//`, `/*`, or `*`, missing inline trailing comments (e.g., `await expect(x).toBeVisible(); // Vérifie l'état`).
  - `tests/unit/test_integration_no_manual_app_state_audit.py` runs in `impact` and `full` but not in Stage 1 / post-worker gates.
  - `pnpm site:check` only runs in Stage 3 (`scripts/agent_check_lib/bounce.py:263-264`), never conditionally in Stage 1 / post-worker gates when `docs/product/capabilities*`, `ARCHITECTURE-SPINE.md`, or route definitions change.
  - `evaluate_tier1_coverage_xml()` (`scripts/agent_check_lib/coverage_gate.py:374-375`) returns `rc=0` when `xml_path` is absent instead of supporting fail-closed enforcement.
  - `resolve_mypy_targets()` (`scripts/agent_check_lib/static_gates.py:23-53`) ignores touched Python files under `tests/`, which is why `tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py:305` can fail `mypy --strict` without Stage 1 noticing.

#### Failure 3 — Silent Playwright Gate Degradation
- Running all 29 specs serially (`workers: 1`, `fullyParallel: false` in `apps/web/playwright.config.ts`) risks hitting single-command timeouts (`1800s`), which previously led an orchestrator to drop 19 of 25 specs silently.
- Neither `scripts/agent_check.py` nor `.github/workflows/e2e.yml` verifies that the set of specs actually executed and reported by Playwright equals the full set of discovered target specs.
- Furthermore, running concurrent local Playwright shards on the same host requires per-shard isolation of:
  1. `ORCIA_E2E_WEB_PORT` (default `3101`),
  2. `ORCIA_E2E_API_PORT` (default `8100`),
  3. `PLAYWRIGHT_JSON_OUTPUT_NAME`, and
  4. `STATE_FILE` (`infra/scripts/e2e/e2e_stack_config.py:18`, currently hardcoded to `.orcia-run/e2e-stack-state.json` and read/written/unlinked by `e2e_stack.py`, `reset_day0.py`, and `query_db.py`).

#### Failure 4 — Broken `agent_check.py static` on `HEAD`
Two independent Stage 1 blockers currently fail on `HEAD` (`b818a8a7`):
1. **`ruff format --check .` (`RC=1`) — 18 unformatted files:**
   - `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py`
   - `tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py`
   - `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py`
   - `tests/integration/test_story_10_3_phantom_citation_audit_postgres18.py`
   - `tests/integration/test_story_11_3_mcp_and_test_bench_postgres18_redis.py`
   - `tests/integration/test_story_3_2b_persistence_postgres18.py`
   - `tests/integration/test_story_3_2c_outbox_postgres18.py`
   - `tests/integration/test_story_9_2_first_user_lock_postgres18.py`
   - `tests/integration/test_story_9_5_help_gin_index_postgres18.py`
   - `tests/unit/test_change_password_current_check_and_pg_hydration.py`
   - `tests/unit/test_destructive_ops_and_tenant_isolation.py`
   - `tests/unit/test_gemini_interactions_and_fallback_model.py`
   - `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py`
   - `tests/unit/test_prompt_assembly_cache_and_perf.py`
   - `tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py`
   - `tests/unit/test_story_6_2_budget_circuit_guards.py`
   - `tests/unit/test_story_6_2_finops_accounting_decimal.py`
   - `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`
2. **`scripts/generate_test_fixture_index.py --check` (`RC=1`) — stale `tests/README.md`:**
   - Missing `shared_openapi_schema` and `shared_readonly_fastapi_app` under `tests/conftest.py`, and stale `pg18_url [@fixture(module)]` vs `pg18_url [@fixture]` under `tests/integration/_story_31_4_pack_fixture.py`.

#### Pre-Existing Issues Flagged Outside Strict Stage 1 Scope (For User Confirmation)
1. **`tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py:305` (`mypy --strict` `RC=1`):** Pre-existing type error from Story 33.4 (`_broken_session_ctx` passed to `session_maker: async_sessionmaker[AsyncSession] | None`). Easy 1-line typing fix if approved in scope.
2. **`.github/workflows/ci.yml:44` & `scripts/agent_check_lib/static_gates.py:29,39` (`packages/orcia-kernel`):** Directory `packages/orcia-kernel` does not exist (`orcia_kernel` is under `packages/orcia-core/src/orcia_kernel`), causing `.github/workflows/ci.yml:44` `mypy --strict` to exit `RC=2` if executed verbatim. Easy cleanup if approved in scope.
3. **102 legacy French comment lines in `apps/web/e2e/*.spec.ts`:** Pre-existing on `main`; unaffected by diff-scoped `english_dev_audit` (which enforces English-only on all added/modified lines vs `main`). Out of scope to mass-rewrite.

### 1.3 Existing Test Estate & Reuse Inventory
- `tests/unit/tooling/test_lint_tests_ratchet.py` (`184` L) — canonical unit suite for `scripts/lint_tests.py` & `check_removed_assertions` (extend for Playwright/async assertion matrix).
- `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py` (`218` L) — canonical unit suite for `runner_exec`, `static_gates`, and `env` (extend for conditional `site:check` trigger).
- `tests/unit/tooling/test_agent_check_stages.py` (`132` L) & `test_agent_check_stages_and_edge_cases.py` — Stage 1/2/3 CLI/runner tests (preserve all invariants, including `test_stage_static_autofixes_writes_post_fix_receipt_and_skips_repeat` asserting `site:check` does NOT run for unrelated files).
- `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py` (`302` L) — English dev audit & RFC 9457 catalog test (extend synthetic TS inline-comment assertion).
- `tests/unit/test_e2e_stack_config.py` (`96` L) — isolated E2E stack config unit tests (extend for `ORCIA_E2E_STATE_FILE` override).
- Standalone containers required: **None** (100% deterministic unit tests using synthetic diffs, `tmp_path`, and stubbed subprocess runners).

### 1.4 Scope Fence & Guardrails
- **In scope (P0 — Reliable Gates only):**
  1. `ASSERT_LINE_RE` fix + tests (`scripts/lint_tests_lib/diff_and_routes.py`).
  2. Independent deterministic zero-trust gate runner + `agent_check.py` wiring + conditional `site:check` + inline TS comment hardening + fail-closed coverage check.
  3. Deterministic Playwright shard runner + anti-degradation completeness invariant + per-shard `ORCIA_E2E_STATE_FILE` isolation.
  4. Restoring `agent_check.py static` to green on `HEAD` (18 `ruff format` files + `tests/README.md` regeneration).
- **Out of scope:** Token telemetry (`agent_token_report.py`), fast-suite PG18 socket isolation, live Playwright browser runs in unit tests, weakening `scripts/lint_tests_ratchet.json`, or rewriting legacy French comments on untouched E2E lines.
- **Constraints:** `.venv/bin/*` only (`[R-CORE-01]`), all modified/new modules `<= 300–400` L (`[R-CORE-11]`), executable `diff-cover >= 80%` (`[R-CORE-02]`), zero `# noqa` / `# fmt: off` workarounds, no `&&` chains in verification (`[R-CORE-12]`).

<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Lot 1 — Fix `ASSERT_LINE_RE` for Playwright & Async Assertions
- [x] **Edit `scripts/lint_tests_lib/diff_and_routes.py`:**
  - Replace `ASSERT_LINE_RE` (line 10) with:
    ```python
    ASSERT_LINE_RE = re.compile(
        r"^\s*(?:"
        r"assert\b"
        r"|(?:with\s+)?pytest\.(?:raises|warns)\s*\("
        r"|(?:return\s+)?(?:await\s+)?expect(?:\.(?:soft|poll))?\s*\("
        r")"
    )
    ```
  - Do NOT alter `scripts/lint_tests_ratchet.json`.
- [x] **Extend `tests/unit/tooling/test_lint_tests_ratchet.py`:**
  - Add parametrized tests for `check_removed_assertions` covering:
    - Net removal caught for `await expect(locator).toBeVisible()`, `await expect.soft(loc).toHaveText('x')`, `await expect.poll(() => n).toBeGreaterThan(0)`, `expect.soft(...)`, `expect.poll(...)`, `return expect(...)`, `return await expect(...)`, `with pytest.raises(ValueError):`, `with pytest.warns(UserWarning):`.
    - Refactor/replacement (`- await expect(...)` + `+ await expect.poll(...)`) allowed (`0` violations).
    - Commented-out assertions (`// await expect(...)`, `/* expect(...) */`, `* expect(...)`, `# assert ...`, `# with pytest.raises(...)`) and non-assertion lines (`const expected = expectValue()`, `expectHelper(x)`) produce `0` false positives.

### 2.2 Lot 2 — Independent Deterministic Zero-Trust Gate Runner & Audit Wiring
- [x] **Create `scripts/agent_check_lib/gate_runner.py` (`<= 300` L):**
  - Dataclasses: `GateCheckSpec`, `GateCheckResult`, `GateVerdict` (with `.to_dict()` / JSON writer).
  - Pure helper `should_trigger_site_check(touched_files: list[str]) -> bool`: returns `True` iff any path matches `docs/product/capabilities*`, `*ARCHITECTURE-SPINE.md`, `apps/web/src/routes/*`, `apps/web/src/router.tsx`, or `apps/api/src/orcia_api/routers/*`.
  - Pure helper `extract_worker_claim_passed(worker_finish: dict[str, Any] | None) -> bool | None`: extracts narrative claim strictly for contradiction telemetry (NEVER trusted to pass or skip any gate).
  - `build_gate_plan(env_info, *, profile, touched_files, coverage_xml_path, extra_mypy_targets) -> list[GateCheckSpec]`:
    - `post-worker` / `post-fixer`: `ruff-check`, `ruff-format`, `mypy` (`--strict`), `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`, plus conditional `site-check` when `should_trigger_site_check(touched_files)` is `True`.
    - `pre-merge`: all of the above (with full-package `mypy --strict` and unconditional `site-check`) plus fail-closed `coverage-gate` (`coverage_gate.py --mode enforce --fail-on-missing` + `diff-cover --fail-under=80` when Python source files changed).
  - `run_deterministic_gates(...) -> GateVerdict`:
    - Runs every check via injectable timeout-enforced subprocess runner (`timeout -k 10s` / `subprocess.run(..., timeout=...)` with process-group termination), capturing `command`, `exit_code`, `duration_s`, `timed_out`, `missing`, and bounded failure excerpt (`<= 800` chars).
    - Fails closed (`passed=False`) if any check returns non-zero, times out, has a missing binary/script, or if `coverage_xml_path` is absent in `pre-merge` when Python source files changed.
    - Sets `worker_claim_contradicted = (claim_passed is True and not passed)`.
    - Writes verdict JSON atomically to `verdict_path` (default `.agent_check/gate_verdict.json`).
- [x] **Edit `scripts/agent_check_lib/static_gates.py`:**
  - Import and use `should_trigger_site_check(touched_files)` inside `build_static_gates()` so Stage 1 (`static`) also automatically runs `pnpm site:check` when capabilities, spine, or route files are touched (while remaining silent for unrelated files, preserving existing Stage 1 unit tests).
- [x] **Edit `scripts/agent_check_lib/coverage_gate.py`:**
  - Add `fail_on_missing: bool = False` parameter to `evaluate_tier1_coverage_xml()` and `--fail-on-missing` CLI flag so `gate_runner.py` fails closed if coverage XML is missing.
- [x] **Edit `scripts/agent_check_lib/impact.py`:**
  - Add `"tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py"` to `DEFAULT_ALWAYS_RUN_AUDITS`.
- [x] **Edit `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py`:**
  - Enhance `_find_french_in_ts_comments()` to detect inline trailing `// ...` comments (after stripping single/double/backtick string literals so `https://...` URLs never false-positive), ensuring inline French comments in `apps/web/e2e/*.spec.ts` fail the gate.
- [x] **Edit `scripts/agent_check.py`:**
  - Add `gate` stage choice with `--profile {post-worker,post-fixer,pre-merge}`, `--worker-finish <path>`, `--verdict-out <path>`, `--coverage-xml <path>`, and `--timeout-s <int>`.

### 2.3 Lot 3 — Deterministic Playwright Shard Runner & Anti-Degradation Invariant
- [x] **Create `scripts/agent_check_lib/playwright_shards.py` (`<= 300` L):**
  - `discover_playwright_specs(repo_root, scopes) -> list[str]`: resolves directories, glob patterns, or explicit file paths under `apps/web/e2e/` into deterministic sorted repo-relative paths; raises/fails closed on empty discovery or missing explicit spec.
  - `partition_specs_deterministically(specs, shard_count) -> list[list[str]]`: deterministic balanced round-robin partitioning (`shard_count >= 1`, `len(shards) <= len(specs)` or explicit empty handling without dropping specs).
  - `extract_executed_specs_from_report(report_data, *, e2e_root_rel="apps/web/e2e") -> set[str]`: recursively parses Playwright JSON `suites` tree and counts a spec as executed only when it has `>= 1` executed test result (non-empty `results` array); also detects failed/timed-out specs.
  - `run_playwright_shards(...) -> PlaywrightShardsVerdict`:
    - Supports explicit partitioned spec lists (default) or Playwright native `--shard=<i>/<N>`.
    - Runs shards via `ThreadPoolExecutor(max_workers=concurrency)` with per-shard hard timeout (`timeout -k 10s <shard_timeout_s>`).
    - Isolates each shard's environment: unique `ORCIA_E2E_WEB_PORT` (`base_web_port + idx`), `ORCIA_E2E_API_PORT` (`base_api_port + idx`), `ORCIA_E2E_STATE_FILE` (`.orcia-run/e2e-stack-state-shard-{idx}.json`), and `PLAYWRIGHT_JSON_OUTPUT_NAME` (`playwright-results-shard-{idx}.json`).
    - Enforces **fail-closed completeness invariant**: computes `missing_specs = sorted(set(expected_specs) - executed_specs)`; marks `passed = False` (non-zero exit) if `missing_specs` is non-empty, any shard timed out, any shard returned non-zero, or any shard report is missing/malformed.
    - Writes structured verdict JSON (`schema_version`, `passed`, `shard_count`, `concurrency`, `expected_specs`, `executed_specs`, `missing_specs`, `shards`).
- [x] **Edit `infra/scripts/e2e/e2e_stack_config.py`, `e2e_stack.py`, `reset_day0.py`, `query_db.py`:**
  - Add `resolve_state_file(env: Mapping[str, str] | None = None) -> Path` honoring `ORCIA_E2E_STATE_FILE` (defaulting to `STATE_FILE`) so concurrent local Playwright shards never clobber `.orcia-run/e2e-stack-state.json`.
- [x] **Edit `scripts/agent_check.py`:**
  - Add `e2e-shards` stage choice with `--spec-scope` (nargs `+`), `--shards <N>`, `--concurrency <C>`, `--shard-timeout-s <S>`, `--verdict-out <path>`.

### 2.4 Lot 4 — Restore `agent_check.py static` to Green on `HEAD`
- [x] Bootstrap worktree `.venv` via `bash scripts/init_worktree.sh`.
- [x] Run `.venv/bin/ruff format` on the 18 unformatted test files listed in §1.2 (no rule disabling, no `# fmt: off`).
- [x] Regenerate `tests/README.md` via `.venv/bin/python scripts/generate_test_fixture_index.py`.
- [x] *(Conditional on user go)* Fix `tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py:305` `mypy --strict` error and remove stale `packages/orcia-kernel` from `.github/workflows/ci.yml:44` / `scripts/agent_check_lib/static_gates.py:29,39`.

### 2.5 Test Delta & Reuse Plan (Strict TDD, Zero Padding)
| Target Test File | Action | Coverage & Invariants Verified |
| :--- | :---: | :--- |
| `tests/unit/tooling/test_lint_tests_ratchet.py` | **Extend** | `ASSERT_LINE_RE` / `[removed-assert]` on `await expect(...)`, `await expect.soft(...)`, `await expect.poll(...)`, `expect.soft/poll`, `return expect`, `with pytest.raises/warns`, plus zero false positives on comments & non-assertions. |
| `tests/unit/tooling/test_deterministic_gate_runner.py` | **Create** (`<= 280` L) | Zero-trust rejection of worker `finish={"passed": true}` when `mypy --strict`, `english_dev_audit`, `no_manual_app_state_audit`, `coverage_gate.py`, or conditional `pnpm site:check` fails or times out; structured JSON verdict emission; `worker_claim_contradicted` flag; missing binary/XML fail-closed. |
| `tests/unit/tooling/test_playwright_shard_runner.py` | **Create** (`<= 280` L) | Deterministic spec discovery & partitioning across `N` shards; unique per-shard port/state-file env isolation; non-zero failure on shard timeout; non-zero failure when reported executed specs are a strict subset of expected specs (anti-degradation invariant); valid full-coverage pass verdict JSON. |
| `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py` | **Extend** | Conditional `site:check` trigger in `build_static_gates()` on capability/spine/route diffs vs no trigger on unrelated files. |
| `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py` | **Extend** | Inline trailing TS French comment detection without URL (`https://`) false positives. |
| `tests/unit/test_e2e_stack_config.py` | **Extend** | `resolve_state_file()` honors `ORCIA_E2E_STATE_FILE` and defaults safely to `STATE_FILE`. |
| Integration / Live E2E | **N/A** | All gate runners tested deterministically with synthetic diffs, `tmp_path`, and stubbed subprocess runners. |

### 2.6 Verification Commands (Post-Final-Edit, Observed Individually — No `&&` Chains)
1. `.venv/bin/pytest tests/unit/tooling/test_lint_tests_ratchet.py tests/unit/tooling/test_deterministic_gate_runner.py tests/unit/tooling/test_playwright_shard_runner.py tests/unit/tooling/test_agent_check_runner_exec_and_gates.py tests/unit/tooling/test_agent_check_stages.py tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py tests/unit/test_e2e_stack_config.py --no-cov -q --tb=short` (`RC=0`)
2. `timeout -k 10s 120s .venv/bin/python scripts/agent_check.py static --no-skip` (`RC=0`)
3. `.venv/bin/ruff check` and `.venv/bin/ruff format --check` on all touched files (`RC=0`)
4. `.venv/bin/mypy --strict` on all touched Python modules (`RC=0`)
5. Executable `diff-cover` (`>= 80%`) via `.venv/bin/coverage run --parallel-mode --branch -m pytest ... --no-cov`, `.venv/bin/coverage combine`, `.venv/bin/coverage xml`, `.venv/bin/python -m diff_cover.diff_cover_tool coverage.xml --compare-branch=main --fail-under=80`, followed by cleanup of `.coverage*` and `coverage.xml` (`RC=0`)
6. `pnpm site:sync` then `pnpm site:check` and `.venv/bin/python scripts/check_implementation_docs.py` (`RC=0`)

---

## 3. Summary of Changes

All four lots (`§2.1–§2.4`) and both user-approved pre-existing cleanups (`tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py:305` `mypy --strict` typing fix and removal of stale `packages/orcia-kernel` from `.github/workflows/ci.yml:44` & `scripts/agent_check_lib/static_gates.py:29,39`) were implemented in strict TDD.

### Modified & Created Files

| File | Action | Lines | Notes |
| :--- | :---: | :---: | :--- |
| `scripts/lint_tests_lib/diff_and_routes.py` | Modified | 380 | Updated `ASSERT_LINE_RE` for Playwright `await expect` / `expect.soft` / `expect.poll` / `return` and `pytest.raises` / `pytest.warns`. |
| `scripts/agent_check_lib/gate_runner.py` | Created | 298 | Independent deterministic zero-trust gate runner (`post-worker`, `post-fixer`, `pre-merge`) with atomic JSON verdict and contradiction telemetry. |
| `scripts/agent_check_lib/playwright_shards.py` | Created | 297 | Deterministic Playwright spec discovery, round-robin sharding, per-shard env isolation, and fail-closed `missing_specs` completeness invariant. |
| `scripts/agent_check.py` | Modified | 190 | Added `gate` and `e2e-shards` CLI stages and options. |
| `scripts/agent_check_lib/static_gates.py` | Modified | 213 | Removed stale `packages/orcia-kernel` targets; wired conditional `site-check` via `should_trigger_site_check()`. |
| `scripts/agent_check_lib/coverage_gate.py` | Modified | 535 | Added `fail_on_missing: bool = False` and `--fail-on-missing` CLI flag. |
| `scripts/agent_check_lib/impact.py` | Modified | 296 | Added `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py` to `DEFAULT_ALWAYS_RUN_AUDITS`. |
| `infra/scripts/e2e/e2e_stack_config.py` | Modified | 112 | Added `resolve_state_file()` honoring `ORCIA_E2E_STATE_FILE`. |
| `infra/scripts/e2e/e2e_stack.py` | Modified | 141 | Resolved state file per process via `resolve_state_file()`. |
| `infra/scripts/e2e/reset_day0.py` | Modified | 300 | Resolved state file via `resolve_state_file()`. |
| `infra/scripts/e2e/query_db.py` | Modified | 177 | Defaulted `--state-file` to `None` and resolved via `resolve_state_file()`. |
| `.github/workflows/ci.yml` | Modified | 196 | Removed non-existent `packages/orcia-kernel` from `mypy --strict`. |
| `tests/unit/tooling/test_lint_tests_ratchet.py` | Modified | 253 | Parametrized `check_removed_assertions` matrix for Playwright/async and `pytest.raises`/`warns` assertions + false-positive checks. |
| `tests/unit/tooling/test_deterministic_gate_runner.py` | Created | 271 | Zero-trust gate runner, fail-closed missing binary/XML, `worker_claim_contradicted`, `should_trigger_site_check`, and CLI tests. |
| `tests/unit/tooling/test_playwright_shard_runner.py` | Created | 278 | Spec discovery, partitioning, per-shard env isolation, anti-degradation `missing_specs` rejection, timeout handling, and CLI tests. |
| `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py` | Modified | 246 | Conditional `site:check` trigger assertions on `build_static_gates()`. |
| `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py` | Modified | 338 | Inline trailing TS comment detection outside string literals without URL false positives. |
| `tests/unit/test_e2e_stack_config.py` | Modified | 123 | Added `resolve_state_file()` and `ORCIA_E2E_STATE_FILE` tests. |
| `tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py` | Modified | 394 | Fixed `mypy --strict` error at line 305 via `cast(Any, _broken_session_ctx)`. |
| `tests/README.md` | Regenerated | 71 | Regenerated fixture index via `scripts/generate_test_fixture_index.py`. |
| 18 unformatted test files (`§1.2`) | Formatted | — | Applied `.venv/bin/ruff format` cleanly (`test_i18n...` & `test_stage3...` included). |
| Site catalog sync outputs (`orciaSiteManifest.ts`, `tech-lead-reports/README.md`, `docs/site-catalog/index.html`) | Synced | — | Regenerated via `pnpm site:sync`. |

### Observed Post-Final-Edit Verification (`§2.6`)

| Check | Command | Exit Code | Notes |
| :--- | :--- | :---: | :--- |
| Targeted unit suite | `.venv/bin/pytest tests/unit/tooling/test_lint_tests_ratchet.py tests/unit/tooling/test_deterministic_gate_runner.py tests/unit/tooling/test_playwright_shard_runner.py tests/unit/tooling/test_agent_check_runner_exec_and_gates.py tests/unit/tooling/test_agent_check_stages.py tests/unit/tooling/test_stage3_coverage_and_impact_recall.py tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py tests/unit/test_e2e_stack_config.py tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py --no-cov -q --tb=short` | `RC=0` | 94 passed |
| Stage 1 static suite | `timeout -k 10s 120s .venv/bin/python scripts/agent_check.py static --no-skip` | `RC=0` | `PASS [static]: 17 gates in 35.17s` |
| Ruff lint | `.venv/bin/ruff check <19 touched Python files>` | `RC=0` | `All checks passed!` |
| Ruff format | `.venv/bin/ruff format --check <19 touched Python files>` | `RC=0` | `19 files already formatted` |
| Mypy strict | `.venv/bin/mypy --strict <7 touched scripts + test_story_30_3...>` | `RC=0` | `Success: no issues found in 8 source files` |
| Coverage run | `.venv/bin/coverage run --parallel-mode --branch -m pytest <9 targeted unit files> --no-cov -q --tb=short` | `RC=0` | 94 passed |
| Coverage combine | `.venv/bin/coverage combine` | `RC=0` | Combined 1 file |
| Coverage XML | `.venv/bin/coverage xml` | `RC=0` | Wrote `coverage.xml` |
| Diff-cover (`pyproject.toml` default) | `.venv/bin/python -m diff_cover.diff_cover_tool coverage.xml --compare-branch=main --fail-under=80` | `RC=0` | `No lines with coverage information in this diff.` (`pyproject.toml` `[tool.coverage.run].source` covers `packages/` and `apps/`, excluding `scripts/` & `infra/`); `.coverage*` and `coverage.xml` cleaned up afterward. |
| Site sync & check | `pnpm site:sync` then `pnpm site:check` | `RC=0` / `RC=0` | Manifest (301 reports, 25 routes, 142 UI primitives) in sync; 66/66 live capabilities covered. |
| Implementation docs check | `.venv/bin/python scripts/check_implementation_docs.py` | `RC=0` | `All 301 Tech Lead report(s) comply with standards and README.md is in sync.` |
