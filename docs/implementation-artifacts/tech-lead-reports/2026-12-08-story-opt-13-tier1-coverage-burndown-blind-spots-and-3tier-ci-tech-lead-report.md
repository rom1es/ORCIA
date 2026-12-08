---
date: 2026-12-08
story: "8"
domain: "Tier-1 Coverage Burn-Down, Blind-Spot Closure & 3-Tier CI Governance (refactor)"
summary: "Burn down all 16 Tier-1 coverage ratchets to >= 80% branch, close SQL/Redis/@orcia/web/@orcia/api-client blind spots, reset OPT-12 consolidation ratchets, and wire 3-tier CI governance."
status: done
route: full
baseline_commit: "a40a69159b2fd1798f9f4de68a6ffdd26d2a0ddc" # pragma: allowlist secret
review_loop_iteration: 0
---

# 8 (`OPT-13`) — Burn down 16 Tier-1 ratchets (>= 80%), close SQL/Web/@orcia/api-client blind spots, and wire 3-tier CI governance

- **Date**: 2026-12-08
- **Story / Sprint Key**: `8` (`OPT-13`, `epic-test-estate-optimization`)
- **Capability(ies)**: `N/A` (test estate, coverage ratchets, 3-tier CI governance & documentation closure; no new runtime capability)
- **Author / Context**: Eliminate all `16` ratcheted Tier-1 modules in `scripts/agent_check_lib/tier1_risk.py`, close non-Tier-1 SQL/Redis/`@orcia/web`/`@orcia/api-client` blind spots, reset `OPT-12`'s post-merge consolidation ratchet, wire PR `budget` + unmarked SQL invariants and Nightly `perf` + Tier-1 `mutmut >= 75%`, and align `docs/testing-strategy.md`. | Risk: `high`
- **Associated Commits**: Pending implementation (baseline `a40a69159b2fd1798f9f4de68a6ffdd26d2a0ddc`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `high` (final story of `epic-test-estate-optimization`; modifies Tier-1 coverage enforcement, `scripts/agent_check_lib/budgets.py`, PR/Nightly CI workflows, and ~48 test/tooling/doc files; requires `route: full`, `review: thorough` with `arch-orcia` + `edge-case-hunter` + `verification-gap`, and `done_checkpoint = true`).
**Traces:** REQ-22, REQ-23, REQ-24, INV-1, INV-2, INV-3, INV-4, INV-5, INV-6, OKR-6

**Problem:** Sixteen Tier-1 Python modules sit below `80%` branch coverage behind ratchets in `tier1_risk.py`, non-Tier-1 SQL/Redis (`sql_workspace_patch.py`, `redis_event_stream.py`), `6` behavioral `@orcia/web` files, and `@orcia/api-client` (`55.57%` stmts / `45.80%` fn) have coverage blind spots, PR/Nightly 3-tier CI governance is unwired, and `OPT-12`'s `10` post-merge `mutmut_verified_consolidations` entries remain in `scripts/lint_tests_ratchet.json`.

**Approach:** Execute across `7` bounded `INV-6` lots (`<= 11` files/lot): reset `OPT-12`'s consolidation ratchet and burn down `9` `auth_iam` modules (Lot 1), burn down `7` `destructive_isolation`/`core_worker_packs_rag` modules and empty `TIER1_MODULE_RATCHET_FLOORS` (Lot 2), close SQL/Redis, `@orcia/web` (`6` behavioral files + documented `src/main.tsx` pure-entrypoint omit), and `@orcia/api-client` blind spots (Lots 3–5), wire 3-tier CI (`budgets.py` `--max-unit-test-s`, unmarked PR SQL hot-path invariants, `.github/workflows/nightly-quality.yml` after live `mutmut --min-score 75` check) (Lot 6a), and close `docs/testing-strategy.md`, `GOVERNANCE-SSOT.md`, `deferred-work.md`, and epic/story state (Lot 6b).

### 1.2 Live-Tree Baseline Inventory & Technical Debt Audit (Pre-Edit)
- **Tier-1 Ratchets (`scripts/agent_check_lib/tier1_risk.py:48-86`):** Exact `16` ratcheted modules remain:
  - `auth_iam` (`9`): `_auth_bearer_rehydration.py` (`69%` floor / `71.4%` live), `_auth_passthrough_routes.py` (`48%`/`50.0%`), `_auth_session_routes.py` (`70%`/`72.7%`), `_iam_accounts_passwords.py` (`66%`/`68.8%`), `_iam_accounts_routes_helpers.py` (`66%`/`68.8%`), `sql_auth_policy.py` (`64%`/`66.7%`), `sql_iam_account_helpers.py` (`63%`/`65.6%`), `sql_iam_grants.py` (`75%`/`77.3%`), `sql_org_iam_role_sync.py` (`67%`/`69.2%`).
  - `destructive_isolation` (`4`): `_org_units_evaluator_ops.py` (`48%`/`50.0%`), `_org_units_users.py` (`44%`/`46.7%`), `sql_org_units_queries.py` (`70%`/`72.2%`), `assistant_folders_and_sharing.py` (`62%`/`64.3%`, `"post-33.3"` — confirmed purely test coverage).
  - `core_worker_packs_rag` (`3`): `_pack_export_infra_loader.py` (`67%`/`69.0%`), `_pack_export_views.py` (`54%`/`56.2%`), `_pack_export_workflow_scrubber.py` (`76%`/`78.2%`).
  - Affected tooling test: `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` (`393 L`, `L256-332`).
- **Non-Tier-1 Python, `@orcia/web` & `@orcia/api-client` Blind Spots:**
  - Python (`2`): `sql_workspace_patch.py` (`262 L`), `redis_event_stream.py` (`145 L`).
  - `@orcia/web` (`7` files, `0` test refs): `CreateWorkspaceCard.tsx` (`248 L`), `useCatalogRemoteTestBench.ts` (`216 L`), `PlatformOnboardingChecklistCard.tsx` (`157 L`), `AssistantReindexingBanner.tsx` (`99 L`), `AssistantNoEmbeddingBanner.tsx` (`57 L`), `OrgPedagogicalCallout.tsx` (`45 L`), plus `src/main.tsx` (`32 L`, documented pure-entrypoint omit in `apps/web/vitest.config.ts`).
  - `@orcia/api-client` (live measured via `vitest run --coverage`): `55.57%` statements / `45.80%` functions across `src/domains/*.ts` and `src/sseAndQueryHelpers.ts`; `packages/api-client/vitest.config.ts` currently sets no `thresholds`.
- **3-Tier CI & `OPT-12` Split Alignment:**
  - `test_story_26_7_unified_turn_engine_postgres18.py` was retired in `OPT-12` (`a40a6915`) into `test_assistant_prompt_assembly_perf_postgres18.py` (`108 L`, `@pytest.mark.perf`) and `_assistant_turn_engine_pg18_helpers.py` (`145 L`, canonical `assert_zero_hot_path_sql_defects`). `test_story_26_5_real_context_and_history_postgres18.py` (`428 L`) holds a duplicate private `_assert_zero_hot_path_sql_defects` (`L22-37`).
  - `budgets.py` (`239 L`) and `agent_check.py` (`269 L`) currently have no `--max-unit-test-s` / `ORCIA_BUDGET_MAX_UNIT_TEST_S` override for the CI PR `2.5s` cap. `[tool.mutmut]` is already configured in `apps/api/pyproject.toml` and `packages/orcia-core/pyproject.toml`.
- **Post-Merge `OPT-12` Deferred Cleanup (`deferred-work.md`):**
  - `scripts/lint_tests_ratchet.json` (`L232-243`) has `10` entries in `mutmut_verified_consolidations` and `tests/unit/tooling/test_lint_tests_ratchet.py` (`404 L`, `L167, L172, L331`) asserts `== 10`. Reset to `[]` / `consolidations=0` net-neutral or net-negative on line count.
- **Strategy Docs:** `docs/testing-strategy.md` holds `14` remaining `OPT-*` footnotes (`L62, L93, L111-113, L121, L126-127, L129, L137, L141, L171, L194, L274`) plus outdated `-n 2` / `site:check` nodes in §8.4 Mermaid; `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`L10`) references the `16` ratcheted Tier-1 modules.

**Always:** `INV-1..INV-6`, `R-CORE-11` (`<= 400 L` on new/split files), documented `src/main.tsx` pure-entrypoint omit, live `run_mutmut_gate.py --min-score 75` pass on `apps/api` and `packages/orcia-core` before finalizing `nightly-quality.yml`, net-neutral/negative line count on `test_lint_tests_ratchet.py`.

**Never:** Modify production code under `apps/` or `packages/` (tests and `vitest.config.ts` only), use fake SQL engines in `tests/unit/`, combine `pytest --cov` with `testcontainers`, chain commands with `&&`, leave `.coverage*`/`coverage*.xml`/`mutants/`, read/edit `tech-lead-reports/README.md`, or run `git commit`.

### 1.3 Acceptance Criteria
- REQ-22: WHEN combined Unit + PG18 coverage XML is evaluated via `coverage_gate --mode enforce`, `TIER1_MODULE_RATCHET_FLOORS` shall equal `{}` and all `4` Tier-1 domains shall pass `>= 80.0%` branch with `scripts/lint_tests.py` exiting `0` (`consolidations=0`).
- REQ-23: WHEN Python combined coverage and Vitest `--coverage` execute, `sql_workspace_patch.py` and `redis_event_stream.py` shall reach `>= 75%` statements / `>= 65%` branches, `6` behavioral `@orcia/web` files shall reach `>= 75%` statements (`src/main.tsx` excluded), and `@orcia/api-client` shall enforce `>= 75%` statements / `>= 70%` functions.
- REQ-24 (OKR-6): WHEN PR and Nightly workflows are verified, PR `.github/workflows/ci.yml` shall enforce `budget` (`--max-unit-test-s 2.5`) and unmarked SQL hot-path invariants, `.github/workflows/nightly-quality.yml` shall schedule `@pytest.mark.perf --no-cov` and live-verified `run_mutmut_gate.py --min-score 75`, and `docs/testing-strategy.md` shall have `0` stale `OPT-*` footnotes.

### 1.4 I/O & Edge-Case Matrix
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-22 | Tier-1 combined enforcement | Combined Unit + PG18 XML -> `coverage_gate --mode enforce` | `TIER1_MODULE_RATCHET_FLOORS == {}`; all `4` domains `>= 80.0%`; `consolidations=0` | Fail `rc=1` on `< 80.0%` |
| REQ-23 | Blind-spot closure & TS gate | Combined XML + Vitest `--coverage` | `sql_workspace_patch` & `redis_event_stream` `>= 75%/65%`; `6` Web files `>= 75%`; `api-client >= 75%/70%` | Fail on threshold miss |
| REQ-24 | Budget local vs CI PR cap | Default `1.0s` vs `--max-unit-test-s 2.5` / env override | Local `<= 1.0s`; CI PR relaxed cap + wall-time caps | Fail closed on `<= 0` cap |
| REQ-24, INV-5 | PR SQL invariant split | Unmarked PR PG18 test vs Nightly `@pytest.mark.perf --no-cov` | PR asserts `assert_zero_hot_path_sql_defects` + query bounds; Nightly checks `p95 <= 50ms` | Fail on hot-path SQL scan |
| REQ-24, INV-3 | Nightly quality workflow | `.github/workflows/nightly-quality.yml` | Runs `perf --no-cov` and `run_mutmut_gate.py --min-score 75` | Live check before shipping |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Lot 1 — `auth_iam` (`9` Tier-1 Modules) & `OPT-12` Ratchet Reset (`11` files)
- [x] Reset `mutmut_verified_consolidations` to `[]` in `scripts/lint_tests_ratchet.json` and restore `== []` / `consolidations=0` assertions in `tests/unit/tooling/test_lint_tests_ratchet.py` (net-neutral/negative lines `<= 404 L`).
- [x] Extend `tests/unit/test_auth_pg_rehydration_after_reload.py`, `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py`, `tests/unit/test_auth_session_bootstrap_idempotency.py`, and add `tests/unit/test_iam_accounts_passwords_and_route_helpers.py` (`<= 340 L`) + L2 `tests/integration/api/test_auth_pg_rehydration_postgres18.py`.
- [x] Add 4 real-PG18 suites (`tests/integration/db/test_sql_{auth_policy,iam_account_helpers,iam_grants,org_iam_role_sync}_postgres18.py`, `<= 260 L` each) covering SQL branches to `>= 80%` branch.

### 2.2 Lot 2 — `destructive_isolation` (`4`), `core_worker_packs_rag` (`3`) & Empty Ratchets (`11` files)
- [x] Add `tests/unit/test_org_units_evaluator_and_users.py` (`<= 340 L`) and extend `test_org_units_workspace_visibility_filter.py`, `test_story_26_4b_governance_feedback_folders_and_audit.py`, `test_story_31_5_closure_analyzer_and_helpers.py`, `test_story_31_5_export_scrubber.py`.
- [x] Extend L2 PG18 suites `test_multi_lead_and_bu_no_members_postgres18.py`, `test_org_units_workspace_privacy_isolation_postgres18.py`, `test_story_26_4b_pg18_threads_and_sharing.py`, and `test_story_31_5_rbac_and_roundtrip_postgres18.py`.
- [x] Clear `TIER1_MODULE_RATCHET_FLOORS = {}` in `scripts/agent_check_lib/tier1_risk.py` and update `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`.

### 2.3 Lot 3 — Non-Tier-1 SQL & Redis Blind Spots (`3` files)
- [x] Add `tests/integration/db/test_sql_workspace_patch_postgres18.py` (`<= 260 L`) covering `sql_workspace_patch.py` to `>= 75%` statements / `>= 65%` branches.
- [x] Extend `tests/unit/core/test_reflexive_llm_stream_and_gate_adapters.py` and add `tests/integration/api/test_reflexive_redis_event_stream_postgres18.py` (`<= 180 L`) covering `redis_event_stream.py` to `>= 75%` statements / `>= 65%` branches.

### 2.4 Lot 4 — `@orcia/web` `0%` Coverage Closure (`6` files)
- [x] Add `5` Vitest files (`create-workspace-card.test.tsx`, `catalog-remote-test-bench.test.tsx`, `platform-onboarding-checklist-card.test.tsx`, `assistant-inbox-banners.test.tsx`, `org-pedagogical-callout.test.tsx`) covering the `6` behavioral components to `>= 75%` statements.
- [x] Exclude `src/main.tsx` with inline pure-entrypoint rationale in `apps/web/vitest.config.ts`.

### 2.5 Lot 5 — `@orcia/api-client` Coverage Closure (`5` files)
- [x] Add `4` subdomain test files under `packages/api-client/src/__tests__/` (`auth-org-and-bootstrap-domains.test.ts`, `catalog-agents-and-ai-models-domains.test.ts`, `workflows-triggers-and-reflexive-domains.test.ts`, `governance-finops-and-autonomy-domains.test.ts`) lifting `@orcia/api-client` to `>= 75%` statements / `>= 70%` functions.
- [x] Enforce `thresholds: { statements: 75, functions: 70 }` in `packages/api-client/vitest.config.ts`.

### 2.6 Lot 6a — 3-Tier CI Governance, Budget Cap & PR SQL Invariants (`7` files)
- [x] Add `--max-unit-test-s` / `ORCIA_BUDGET_MAX_UNIT_TEST_S` override support to `scripts/agent_check_lib/budgets.py` & `scripts/agent_check.py`, plus `tests/unit/tooling/test_budget_ci_override.py` (`<= 80 L`).
- [x] Reuse canonical `assert_zero_hot_path_sql_defects` in `test_story_26_5_real_context_and_history_postgres18.py` and add unmarked PR `tests/integration/api/test_assistant_hot_path_sql_invariants_postgres18.py` (`<= 190 L`).
- [x] Wire `agent_check.py budget --max-unit-test-s 2.5` into `.github/workflows/ci.yml`; verify live `run_mutmut_gate.py --min-score 75` (`apps/api` + `packages/orcia-core`) passes before creating `.github/workflows/nightly-quality.yml`.

### 2.7 Lot 6b — Strategy Docs, SSOT & Story/Epic Closure (`5` files)
- [x] Remove all `14` completed `OPT-*` tracking footnotes and update §8.4 Mermaid in `docs/testing-strategy.md`.
- [x] Update `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`L10`), clear `deferred-work.md`, populate TLR §3, set plan/ticket `done`, run full gates + `pnpm site:sync` + `pnpm site:check`, and clean transient coverage/mutation artifacts.

### 2.8 Scoped AD-17 Test Delta
- **L1a Python Unit:** Extend + new subdomain files (`auth_iam`, `org_units`, `packs`, `redis_event_stream`, `budgets` override).
- **L1b TS / Vitest:** `5` new `@orcia/web` behavioral test files (`src/main.tsx` documented omit) + `4` new `@orcia/api-client` domain test files with `75/70` thresholds.
- **L2 PG18 / Redis:** `SharedIntegrationTopology` coverage (`--no-cov` + `coverage run --parallel-mode --branch`) for all `7` SQL-backed modules, `redis_event_stream`, and unmarked PR hot-path SQL invariants.
- **Perf / Mutation:** `@pytest.mark.perf --no-cov` SLA verification + live `run_mutmut_gate.py --min-score 75` pre-check for `nightly-quality.yml`.
- **L3 / L4 / L5:** `N/A` (no OpenAPI/port, cognitive eval, or E2E journey modified).

---

## 3. Summary of Changes & Verification (Post-Implementation)

### 3.1 Delivered Scope (Lots 1–6b, Zero Production Code Modified)
- **Lot 1 (`OPT-12` Reset & `auth_iam` Tier-1 Burn-Down, 11 files):** Reset `mutmut_verified_consolidations` to `[]` in `scripts/lint_tests_ratchet.json` and restored `consolidations=0` assertions in `tests/unit/tooling/test_lint_tests_ratchet.py` (`403 L <= 404 L`). Extended L1a/L2 coverage across all `9` `auth_iam` modules (including `4` new real-PG18 suites in `tests/integration/db/test_sql_*_postgres18.py`).
- **Lot 2 (`destructive_isolation` / `core_worker_packs_rag` Burn-Down & Ratchet Removal, 11 files):** Extended L1a/L2/security coverage across the remaining `7` ratcheted modules, cleared `TIER1_MODULE_RATCHET_FLOORS = {}` in `scripts/agent_check_lib/tier1_risk.py`, and updated `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`.
- **Lot 3 (Non-Tier-1 SQL & Redis Blind Spots, 3 files):** Added `tests/integration/db/test_sql_workspace_patch_postgres18.py`, extended `tests/unit/core/test_reflexive_llm_stream_and_gate_adapters.py`, and added `tests/integration/api/test_reflexive_redis_event_stream_postgres18.py` on real PG18 + Redis 7.4.
- **Lot 4 (`@orcia/web` Blind Spots, 6 files):** Added `5` Vitest files covering all `6` `0%` behavioral components (`CreateWorkspaceCard.tsx`, `useCatalogRemoteTestBench.ts`, `PlatformOnboardingChecklistCard.tsx`, `AssistantReindexingBanner.tsx`, `AssistantNoEmbeddingBanner.tsx`, `OrgPedagogicalCallout.tsx`) and excluded `src/main.tsx` with pure-entrypoint rationale in `apps/web/vitest.config.ts`.
- **Lot 5 (`@orcia/api-client` Coverage Closure, 5 files):** Added `4` domain test suites under `packages/api-client/src/__tests__/` and enforced `thresholds: { statements: 75, functions: 70 }` in `packages/api-client/vitest.config.ts`.
- **Lot 6a (3-Tier CI Governance, Budget Override & PR SQL Invariants, 7 files):** Added `--max-unit-test-s` / `ORCIA_BUDGET_MAX_UNIT_TEST_S` override support (`cli > env > config`, fail-closed on `<= 0` / non-finite / non-numeric) in `scripts/agent_check_lib/budgets.py` and `scripts/agent_check.py` + `tests/unit/tooling/test_budget_ci_override.py`; deduplicated `_assert_zero_hot_path_sql_defects` in `test_story_26_5_real_context_and_history_postgres18.py` and split unmarked PR SQL invariants into `tests/integration/api/test_assistant_hot_path_sql_invariants_postgres18.py`; wired `agent_check.py budget --max-unit-test-s 2.5` into `.github/workflows/ci.yml`; created `.github/workflows/nightly-quality.yml` after live `run_mutmut_gate.py --min-score 75` verification.
- **Lot 6b (Strategy Docs, SSOT & Epic Closure):** Closed all `14` `OPT-*` footnotes and updated §8.4 Mermaid in `docs/testing-strategy.md` (`0` remaining `OPT-*` footnotes), updated `docs/agent-playbooks/GOVERNANCE-SSOT.md`, and cleared resolved `OPT-12` notes in `deferred-work.md`.

### 3.2 Measured Coverage & Quality Evidence
- **Combined Unit + PG18 Tier-1 Gate (`coverage_gate --mode enforce` on `coverage-combined.xml`, `TIER1_MODULE_RATCHET_FLOORS == {}`):**
  - `auth_iam [ENFORCE] PASS`: `modules=22`, `mean_branch=94.0%`, `min_branch=82.1%` (`sql_iam_accounts.py`), `below_floor=0`, `below_target=0`
  - `destructive_isolation [ENFORCE] PASS`: `modules=15`, `mean_branch=94.9%`, `min_branch=85.0%` (`_sql_org_units_mutations.py`), `below_floor=0`, `below_target=0`
  - `core_worker_packs_rag [ENFORCE] PASS`: `modules=15`, `mean_branch=94.9%`, `min_branch=85.2%` (`_pack_closure_analyzer.py`), `below_floor=0`, `below_target=0`
  - `llm_safety [ENFORCE] PASS`: `modules=11`, `mean_branch=98.9%`, `min_branch=92.9%` (`_assistant_llm_tools_and_budget.py`), `below_floor=0`, `below_target=0`
- **All 16 Former Ratcheted Tier-1 Modules (`>= 80%` branch achieved in `coverage-combined.xml`):** `_auth_bearer_rehydration.py` (`100.00%` br), `_auth_passthrough_routes.py` (`100.00%`), `_auth_session_routes.py` (`95.45%`), `_iam_accounts_passwords.py` (`96.88%`), `_iam_accounts_routes_helpers.py` (`93.75%`), `sql_auth_policy.py` (`100.00%`), `sql_iam_account_helpers.py` (`84.38%`), `sql_iam_grants.py` (`95.45%`), `sql_org_iam_role_sync.py` (`98.08%`), `_org_units_evaluator_ops.py` (`100.00%`), `_org_units_users.py` (`90.00%`), `sql_org_units_queries.py` (`88.89%`), `assistant_folders_and_sharing.py` (`100.00%`), `_pack_export_infra_loader.py` (`90.48%`), `_pack_export_views.py` (`100.00%`), `_pack_export_workflow_scrubber.py` (`94.87%`).
- **Non-Tier-1 Python Blind Spots (`coverage-combined.xml`):**
  - `sql_workspace_patch.py`: `100.00%` line / `100.00%` branch (target `>= 75%` / `>= 65%`)
  - `redis_event_stream.py`: `100.00%` line / `100.00%` branch (target `>= 75%` / `>= 65%`)
- **Vitest Coverage:**
  - `@orcia/web`: `122` files / `436` tests passed; `91.36%` total statements; all `6` target behavioral files at `100%` statements (`93.02%–100%` branches, `100%` functions); `src/main.tsx` excluded with rationale.
  - `@orcia/api-client`: `8` files / `38` tests passed; `94.61%` statements / `86.67%` branches / `95.2%` functions (`75`/`70` thresholds enforced).
- **Live Mutation Testing (`scripts/run_mutmut_gate.py --min-score 75`):**
  - `apps/api`: `PASS` (`killed=688`, `survived=173`, `suspicious=0`, `timeout=0`, `no_tests=0`, `score=79.9%`)
  - `packages/orcia-core`: `PASS` (`killed=760`, `survived=186`, `suspicious=0`, `timeout=0`, `no_tests=0`, `score=80.3%`)
- **Perf, PR SQL Invariants & Deterministic Gates:**
  - `.venv/bin/pytest tests/integration -m perf --no-cov -q`: `2 passed`
  - `.venv/bin/pytest tests/integration/api/test_assistant_hot_path_sql_invariants_postgres18.py --no-cov -q`: `2 passed`
  - `.venv/bin/python scripts/lint_tests.py`: `PASS` (`0` strict violations, `fake_sql=0`, `consolidations=0`)
  - `.venv/bin/python scripts/agent_check.py budget`: `PASS` (`tests/unit` `84.72s <= 120.00s`, `evals_security_contract` `31.51s <= 45.00s`, `unit_test <= 1.0s` in `116.26s`)
  - `.venv/bin/python scripts/agent_check.py budget --max-unit-test-s 2.5`: `PASS` (`tests/unit` `82.06s <= 120.00s`, `evals_security_contract` `30.24s <= 45.00s`, `unit_test <= 2.5s` in `112.33s`)
  - `.venv/bin/python scripts/agent_check.py static`: `PASS` (`16 gates in 71.66s`)
  - `.venv/bin/python scripts/agent_check.py gate --profile post-fixer`: `PASS` (`6/6 checks`: `ruff-check`, `ruff-format`, `mypy --strict`, `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`)

### 3.3 Step 4 `thorough` Review Triage Summary
- **`edge-case-hunter` (blind, `flash`):** `[]` (`0` findings).
- **`arch-orcia` (`pro`):** `PASS` (`0` Critical/High/Medium findings; `1` low TLR closure sync note resolved in Step 5).
- **`verification-gap` (`flash`):** `2` pre-verified `medium` `patch` findings, both resolved via stateless `bmad-fixer-worker` and re-verified (`14 passed` on `test_assistant_hot_path_sql_invariants_postgres18.py` + `test_budget_ci_override.py`, `mypy --strict` clean, `gate --profile post-fixer` `6/6` PASS):
  1. Added `parse_sse` `"turn_completed"` / zero `"stream_error"` assertions and `assert turn_rec.status == "COMPLETED"` in `tests/integration/api/test_assistant_hot_path_sql_invariants_postgres18.py`.
  2. Added un-stubbed `test_run_stage_budget_enforces_default_and_override_slow_unit_test_cap` in `tests/unit/tooling/test_budget_ci_override.py`.
