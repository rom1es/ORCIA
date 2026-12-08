---
title: 'OPT-13: Burn down 16 Tier-1 ratchets (>= 80%), close SQL/Web/@orcia/api-client blind spots, and wire 3-tier CI governance'
type: refactor
ticket: '8'
created: '2026-12-08'
status: done
baseline_revision: 'a40a69159b2fd1798f9f4de68a6ffdd26d2a0ddc'  # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 0
context:
  - scripts/agent_check_lib/tier1_risk.py
  - scripts/agent_check_lib/budgets.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_patch.py
  - packages/orcia-core/src/orcia_core/agents/_internal/redis_event_stream.py
  - packages/api-client/vitest.config.ts
  - apps/web/vitest.config.ts
  - .github/workflows/ci.yml
  - docs/testing-strategy.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/implementation-artifacts/bmad/epic-test-estate-optimization/deferred-work.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-22, REQ-23, REQ-24, INV-1, INV-2, INV-3, INV-4, INV-5, INV-6, OKR-6

**Problem:** Sixteen Tier-1 Python modules sit below `80%` branch coverage behind ratchets in `tier1_risk.py`, non-Tier-1 SQL/Redis (`sql_workspace_patch.py`, `redis_event_stream.py`), `6` behavioral `@orcia/web` files, and `@orcia/api-client` (`55.57%` stmts / `45.80%` fn) have coverage blind spots, PR/Nightly 3-tier CI governance is unwired, and `OPT-12`'s `10` post-merge `mutmut_verified_consolidations` entries remain in `scripts/lint_tests_ratchet.json`.

**Approach:** Execute across `7` bounded `INV-6` lots (`<= 11` files/lot): reset `OPT-12`'s consolidation ratchet and burn down `9` `auth_iam` modules (Lot 1), burn down `7` `destructive_isolation`/`core_worker_packs_rag` modules and empty `TIER1_MODULE_RATCHET_FLOORS` (Lot 2), close SQL/Redis, `@orcia/web` (`6` behavioral files + documented `src/main.tsx` omit), and `@orcia/api-client` gaps (Lots 3–5), wire 3-tier CI (`budgets.py` `--max-unit-test-s`, unmarked PR SQL hot-path invariants, `.github/workflows/nightly-quality.yml` after live `mutmut --min-score 75` check) (Lot 6a), and close strategy docs, SSOT, and epic state (Lot 6b).

## Boundaries & Constraints

**Always:**
- `INV-1` (hermetic `L1a`), `INV-2` (`coverage run --parallel-mode --branch -m pytest --no-cov`, never `pytest --cov` with `testcontainers`, strictly `--no-cov` on `@pytest.mark.perf`), `INV-3` (fail-closed `scripts/run_mutmut_gate.py`: `suspicious == 0`, `killed + survived > 0`, `>= 75%`), `INV-4` (zero `*_cov.py`, zero fake SQL engines in `tests/unit/`, zero no-assertion/mock-only tests, zero per-test `create_app()`, zero new `test_story_*` filenames), `INV-5` (real PG18/Redis assertions via `SharedIntegrationTopology`), `INV-6` (`<= 12` modified files/lot), `R-CORE-11` (`<= 400 L` on new/split files).
- Omit `apps/web/src/main.tsx` in `apps/web/vitest.config.ts` `coverage.exclude` with inline pure-entrypoint rationale (no brittle `createRoot` / `virtual:orcia-tailwind.css` mock).
- Verify live `.venv/bin/python scripts/run_mutmut_gate.py --package apps/api --min-score 75` and `--package packages/orcia-core --min-score 75` pass in Lot 6a BEFORE finalizing `.github/workflows/nightly-quality.yml`; never ship a red nightly workflow and never silently lower `--min-score 75` without escalating.
- Keep the Lot 1 `tests/unit/tooling/test_lint_tests_ratchet.py` (`404 L`) reset back to `[]` / `consolidations=0` net-neutral or net-negative on line count (`<= 404 L`).

**Never:** Never modify production code under `apps/` or `packages/` (tests and `vitest.config.ts` only), never chain shell commands with `&&`, never leave transient `.coverage*`/`coverage*.xml`/`mutants/` artifacts, never read/edit `docs/implementation-artifacts/tech-lead-reports/README.md`, and never run `git commit` without explicit user instruction.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-22 | Tier-1 combined enforcement | Combined Unit + PG18 `coverage-combined.xml` -> `coverage_gate --mode enforce` | `TIER1_MODULE_RATCHET_FLOORS == {}`; all `4` Tier-1 domains `>= 80.0%` branch; `lint_tests.py` exits `0` (`consolidations=0`) | Fail `rc=1` on any Tier-1 module `< 80.0%` |
| REQ-23 | Blind-spot closure & TS gate | Combined XML + `vitest run --coverage` on `@orcia/web` & `@orcia/api-client` | `sql_workspace_patch` & `redis_event_stream` `>= 75%` stmts / `>= 65%` br; `6` `@orcia/web` files `>= 75%` stmts (`main.tsx` omitted); `@orcia/api-client >= 75%` stmts / `>= 70%` fn | Fail if Vitest thresholds (`75`/`70`) or Python targets miss |
| REQ-24 | Budget local vs CI PR cap | `agent_check.py budget` default vs `--max-unit-test-s 2.5` / `ORCIA_BUDGET_MAX_UNIT_TEST_S=2.5` | Local enforces `<= 1.0s`; CI PR overrides per-test cap (`--max-unit-test-s > ORCIA_BUDGET_MAX_UNIT_TEST_S > 1.0s`) while enforcing suite wall-time | Reject invalid `<= 0` or non-numeric cap |
| REQ-24, INV-5 | PR SQL invariant split | Unmarked PR PG18 test vs Nightly `@pytest.mark.perf --no-cov` | `test_assistant_hot_path_sql_invariants_postgres18.py` asserts `assert_zero_hot_path_sql_defects` + query bounds on PR (`-m "not perf"`); Nightly runs `p95 <= 50ms` | Fail on any `to_regclass`, ontology, or unfiltered scan |
| REQ-24, INV-3 | Nightly quality workflow | `.github/workflows/nightly-quality.yml` schedule / manual dispatch | Runs `@pytest.mark.perf --no-cov` and fail-closed `run_mutmut_gate.py --min-score 75` for `apps/api` & `packages/orcia-core` | Live pre-check fails closed before shipping workflow |

</frozen-after-approval>

## Code Map

- `scripts/agent_check_lib/tier1_risk.py` (`308 L`, `L48-86`) -- `TIER1_MODULE_RATCHET_FLOORS` (`16` entries -> `{}`). Update `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` (`393 L`, `L256-332`) to assert `{}` while keeping ratchet-engine coverage via explicit `ratchet_floors={...}`.
- `scripts/lint_tests_ratchet.json` (`L232-243`) & `tests/unit/tooling/test_lint_tests_ratchet.py` (`404 L`, `L164-177, L326-343`) -- Reset `mutmut_verified_consolidations` to `[]` and restore `== []` / `consolidations=0` net-neutral/net-negative (mirroring `8092fa9b`).
- **`auth_iam` (`9` Tier-1 modules -> `>= 80%` branch):**
  - `_auth_bearer_rehydration.py` (`72 L`) -> `tests/unit/test_auth_pg_rehydration_after_reload.py` (`209 L`).
  - `_auth_passthrough_routes.py` (`52 L`) -> `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py` (`235 L`).
  - `_auth_session_routes.py` (`275 L`) -> `tests/unit/test_auth_session_bootstrap_idempotency.py` (`108 L`) + L2 `tests/integration/api/test_auth_pg_rehydration_postgres18.py` (`185 L`).
  - `_iam_accounts_passwords.py` (`276 L`) & `_iam_accounts_routes_helpers.py` (`259 L`) -> new `tests/unit/test_iam_accounts_passwords_and_route_helpers.py` (`<= 340 L`).
  - SQL modules (`SharedIntegrationTopology`, no fake SQL): `sql_auth_policy.py` (`278 L`), `sql_iam_account_helpers.py` (`249 L`), `sql_iam_grants.py` (`279 L`), `sql_org_iam_role_sync.py` (`298 L`) -> 4 new `tests/integration/db/test_sql_*_postgres18.py` files (`<= 260 L` each).
- **`destructive_isolation` (`4`) & `core_worker_packs_rag` (`3` -> `>= 80%` branch):**
  - `_org_units_evaluator_ops.py` (`219 L`) & `_org_units_users.py` (`180 L`) -> new `tests/unit/test_org_units_evaluator_and_users.py` (`<= 340 L`) + L2 `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py` (`312 L`).
  - `sql_org_units_queries.py` (`287 L`) -> `tests/unit/test_org_units_workspace_visibility_filter.py` (`140 L`) + L2 `tests/integration/api/test_org_units_workspace_privacy_isolation_postgres18.py` (`236 L`).
  - `assistant_folders_and_sharing.py` (`267 L`) -> `tests/unit/test_story_26_4b_governance_feedback_folders_and_audit.py` (`281 L`) + L2 `tests/integration/api/test_story_26_4b_pg18_threads_and_sharing.py` (`190 L`).
  - `_pack_export_views.py` (`115 L`) -> `tests/unit/packs/test_story_31_5_closure_analyzer_and_helpers.py` (`145 L`).
  - `_pack_export_workflow_scrubber.py` (`235 L`) & `_pack_export_infra_loader.py` (`extract_host`) -> `tests/unit/packs/test_story_31_5_export_scrubber.py` (`129 L`); `load_tenant_infra_identifiers_conn` -> L2 `tests/integration/test_story_31_5_rbac_and_roundtrip_postgres18.py` (`265 L`).
- **Non-Tier-1 Python (`2` -> `>= 75%` stmts / `>= 65%` br):** `sql_workspace_patch.py` (`262 L`) -> new L2 `tests/integration/db/test_sql_workspace_patch_postgres18.py` (`<= 260 L`); `redis_event_stream.py` (`145 L`) -> L1a `tests/unit/core/test_reflexive_llm_stream_and_gate_adapters.py` (`140 L`) + new L2 `tests/integration/api/test_reflexive_redis_event_stream_postgres18.py` (`<= 180 L`).
- **`@orcia/web` (`6` behavioral + `src/main.tsx` omit):** `CreateWorkspaceCard.tsx` (`248 L`), `useCatalogRemoteTestBench.ts` (`216 L`), `PlatformOnboardingChecklistCard.tsx` (`157 L`), `AssistantReindexingBanner.tsx` (`99 L`), `AssistantNoEmbeddingBanner.tsx` (`57 L`), `OrgPedagogicalCallout.tsx` (`45 L`) -> `5` new Vitest files + `apps/web/vitest.config.ts` (`src/main.tsx` exclude).
- **`@orcia/api-client` (`55.57%` stmts / `45.80%` fn):** `4` new domain test files under `packages/api-client/src/__tests__/` + `packages/api-client/vitest.config.ts` (`thresholds: { statements: 75, functions: 70 }`).
- **3-Tier CI & Docs:** `scripts/agent_check_lib/budgets.py` (`239 L`), `scripts/agent_check.py` (`269 L`), new `tests/unit/tooling/test_budget_ci_override.py` (`<= 80 L`), `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` (`428 L`, reuse canonical `assert_zero_hot_path_sql_defects` from `_assistant_turn_engine_pg18_helpers.py`), new `tests/integration/api/test_assistant_hot_path_sql_invariants_postgres18.py` (`<= 190 L`, unmarked PR invariant covering 26.5 + 26.7), `.github/workflows/ci.yml`, new `.github/workflows/nightly-quality.yml`, `docs/testing-strategy.md` (`14` `OPT-*` footnotes + §8.4 Mermaid), `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`L10`), `deferred-work.md`.

## Tasks & Acceptance

**Execution (`INV-6` <= 12 files/lot):**
- [x] **Lot 1 (`11` files):** Reset `mutmut_verified_consolidations` to `[]` in `scripts/lint_tests_ratchet.json` and restore `== []` / `consolidations=0` in `tests/unit/tooling/test_lint_tests_ratchet.py` (net-neutral/negative lines); cover all `9` `auth_iam` modules to `>= 80%` branch across `test_auth_pg_rehydration_after_reload.py`, `test_story_17_4_connectors_passthrough_and_rag_referent.py`, `test_auth_session_bootstrap_idempotency.py`, `test_iam_accounts_passwords_and_route_helpers.py`, `test_auth_pg_rehydration_postgres18.py`, and the `4` new `tests/integration/db/test_sql_*_postgres18.py` suites.
- [x] **Lot 2 (`11` files):** Cover all `7` `destructive_isolation` & `core_worker_packs_rag` modules to `>= 80%` branch across `test_org_units_evaluator_and_users.py`, `test_org_units_workspace_visibility_filter.py`, `test_story_26_4b_governance_feedback_folders_and_audit.py`, `test_story_31_5_closure_analyzer_and_helpers.py`, `test_story_31_5_export_scrubber.py`, `test_multi_lead_and_bu_no_members_postgres18.py`, `test_org_units_workspace_privacy_isolation_postgres18.py`, `test_story_26_4b_pg18_threads_and_sharing.py`, and `test_story_31_5_rbac_and_roundtrip_postgres18.py`; clear `TIER1_MODULE_RATCHET_FLOORS = {}` in `scripts/agent_check_lib/tier1_risk.py` and update `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`.
- [x] **Lot 3 (`3` files):** Cover `sql_workspace_patch.py` and `redis_event_stream.py` to `>= 75%` statements / `>= 65%` branches across `test_sql_workspace_patch_postgres18.py`, `test_reflexive_llm_stream_and_gate_adapters.py`, and `test_reflexive_redis_event_stream_postgres18.py`.
- [x] **Lot 4 (`6` files):** Cover all `6` behavioral `@orcia/web` `0%` files to `>= 75%` statements (`create-workspace-card.test.tsx`, `catalog-remote-test-bench.test.tsx`, `platform-onboarding-checklist-card.test.tsx`, `assistant-inbox-banners.test.tsx`, `org-pedagogical-callout.test.tsx`) and exclude `src/main.tsx` with rationale in `apps/web/vitest.config.ts`.
- [x] **Lot 5 (`5` files):** Cover `@orcia/api-client` domain clients (`auth-org-and-bootstrap-domains.test.ts`, `catalog-agents-and-ai-models-domains.test.ts`, `workflows-triggers-and-reflexive-domains.test.ts`, `governance-finops-and-autonomy-domains.test.ts`) to `>= 75%` statements / `>= 70%` functions and enforce thresholds in `packages/api-client/vitest.config.ts`.
- [x] **Lot 6a (`7` files):** Add `--max-unit-test-s` / `ORCIA_BUDGET_MAX_UNIT_TEST_S` to `budgets.py` & `agent_check.py` + `test_budget_ci_override.py`; deduplicate `_assert_zero_hot_path_sql_defects` in `test_story_26_5_real_context_and_history_postgres18.py` and split unmarked PR SQL invariants into `test_assistant_hot_path_sql_invariants_postgres18.py`; wire `agent_check.py budget --max-unit-test-s 2.5` into `.github/workflows/ci.yml`; run live `run_mutmut_gate.py --min-score 75` (`apps/api` + `packages/orcia-core`) before creating `.github/workflows/nightly-quality.yml`.
- [x] **Lot 6b (`5` files):** Close `14` `OPT-*` footnotes and update §8.4 Mermaid in `docs/testing-strategy.md`; update `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`L10`); clear resolved `OPT-12` note in `deferred-work.md`; finalize TLR §3, plan `status: done`, `tickets.py` status, and run full verification + artifact cleanup.

**Acceptance Criteria:**
- REQ-22: WHEN combined Unit + PG18 coverage XML is evaluated via `coverage_gate --mode enforce`, `TIER1_MODULE_RATCHET_FLOORS` shall equal `{}` and all `4` Tier-1 domains shall pass `>= 80.0%` branch with `scripts/lint_tests.py` exiting `0` (`consolidations=0`).
- REQ-23: WHEN Python combined coverage and Vitest `--coverage` execute, `sql_workspace_patch.py` and `redis_event_stream.py` shall reach `>= 75%` statements / `>= 65%` branches, `6` behavioral `@orcia/web` files shall reach `>= 75%` statements (`src/main.tsx` excluded), and `@orcia/api-client` shall enforce `>= 75%` statements / `>= 70%` functions.
- REQ-24 (OKR-6): WHEN PR and Nightly workflows are verified, PR `.github/workflows/ci.yml` shall enforce `budget` (`--max-unit-test-s 2.5`) and unmarked SQL hot-path invariants, `.github/workflows/nightly-quality.yml` shall schedule `@pytest.mark.perf --no-cov` and live-verified `run_mutmut_gate.py --min-score 75`, and `docs/testing-strategy.md` shall have `0` stale `OPT-*` footnotes.

## Implementation Notes

- Executed across all 7 bounded `INV-6` lots (`Lots 1–6b`, `<= 11` files/lot) with zero production code edits under `apps/` or `packages/`.
- Resets `OPT-12` `mutmut_verified_consolidations` to `[]` (`consolidations=0`, `test_lint_tests_ratchet.py` `403 L <= 404 L`), empties `TIER1_MODULE_RATCHET_FLOORS = {}` with all 4 Tier-1 domains `>= 80.0%` branch (`min_branch >= 82.1%`), covers `sql_workspace_patch.py` and `redis_event_stream.py` to `100.00%` line / `100.00%` branch on real PG18/Redis, covers `6` `@orcia/web` files to `100%` stmts (with `src/main.tsx` omitted), lifts `@orcia/api-client` to `94.61%` stmts / `95.2%` fn (`75/70` thresholds), wires `--max-unit-test-s 2.5` + unmarked PR SQL invariants + `.github/workflows/nightly-quality.yml` (after live `run_mutmut_gate.py --min-score 75` passed at `79.9%` / `80.3%`), and closes all `14` `OPT-*` footnotes in `docs/testing-strategy.md`.

## Plan Change Log

## Review Triage Log

| # | Lens | Location | Verdict | Route | Evidence & Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `verification-gap` | `tests/integration/api/test_assistant_hot_path_sql_invariants_postgres18.py:59-90,177-184` | `medium` | `patch` (resolved) | Pre-verified: `_run_turns_and_record_sql` drained SSE lines without asserting `turn_completed` / zero `stream_error`, and `L177-184` omitted `assert turn_rec.status == "COMPLETED"`. Patched via `parse_sse` + status assertion; verified via `pytest --no-cov` and `gate --profile post-fixer` (`6/6`). |
| 2 | `verification-gap` | `tests/unit/tooling/test_budget_ci_override.py:70-81` (`scripts/agent_check_lib/budgets.py:252-292`) | `medium` | `patch` (resolved) | Pre-verified: `test_budget_cli_forwards_max_unit_test_s_and_junit_filtering` stubbed `run_stage_budget`, leaving `run_stage_budget(..., max_unit_test_s=2.5)` -> `_run_raw_budget_suite` forwarding untested directly. Added un-stubbed `test_run_stage_budget_enforces_default_and_override_slow_unit_test_cap` (`run_cmd` stubbed with `1.80s` JUnit XML); verified via `pytest --no-cov` and `gate --profile post-fixer` (`6/6`). |
| 3 | `arch-orcia` | `story-opt-13-...-plan.md:90` / TLR `§3` | `low` | `reject` (resolved in Step 5) | Pre-merge closure hygiene only (`0` code defects): TLR `§3` populated and `status: done` set in Step 5 before final `pnpm site:sync` / `site:check`. |

## Design Notes

- **Zero Fake SQL Engines (`INV-4`/`INV-5`):** Cover all `7` SQL-backed modules (`sql_auth_policy`, `sql_iam_account_helpers`, `sql_iam_grants`, `sql_org_iam_role_sync`, `sql_org_units_queries`, `_pack_export_infra_loader`, `sql_workspace_patch`) on real PG18 via `SharedIntegrationTopology`; keep `L1a` strictly to pure in-memory helpers.
- **`budgets.py` Override Precedence:** Resolve `max_unit_test_s` as `cli_override > env(ORCIA_BUDGET_MAX_UNIT_TEST_S) > guardrails/test_budgets.json (1.0s)`, rejecting non-positive or unparseable values fail-closed.
- **SQL Invariants vs Latency SLAs:** Keep `@pytest.mark.perf` strictly for `>= 20`-turn `p95 <= 50ms` latency SLAs (`--no-cov`, Nightly), while `test_assistant_hot_path_sql_invariants_postgres18.py` runs unmarked in PR `python-integration-pg18` asserting `assert_zero_hot_path_sql_defects` + query-count bounds.

## Verification

### AD-17 Test Delta

| Layer | Action | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a Unit (Python) | Extend + New | `auth_iam`, `org_units`, `packs`, `redis_event_stream`, `tooling` | `INV-1`, `INV-4` (`<= 1.0s` local) |
| L1b TS / Vitest | Extend + New | `6` `@orcia/web` behavioral files + `@orcia/api-client` domains | `>= 75%` stmts (`>= 70%` fn on `api-client`), `main.tsx` omit |
| L2 PG18 / Redis | Extend + New | `7` SQL-backed modules + `redis_event_stream` + PR SQL invariants | `INV-2` (`coverage run --parallel-mode --no-cov`), `INV-5` |
| L3 Contract / L4 Evals / L5 E2E | N/A | — | No OpenAPI/port, LLM prompt (`llm_safety` 0 ratchets), or E2E journey changed |
| Perf / Mutation | Verify + Wire | `@pytest.mark.perf --no-cov` + `run_mutmut_gate.py --min-score 75` | `INV-3` fail-closed Nightly CI verification |

**Commands:**
- `.venv/bin/coverage run --parallel-mode --branch -m pytest tests/unit tests/contract tests/conformance tests/evals tests/security -n auto --dist loadfile --no-cov -m "not contract_fuzz and not perf" -q` (save `.coverage.unit`)
- `.venv/bin/coverage run --parallel-mode --branch -m pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` (save `.coverage.integration`)
- `.venv/bin/coverage combine` + `.venv/bin/coverage xml -o coverage-combined.xml` + `.venv/bin/python -m scripts.agent_check_lib.coverage_gate --xml coverage-combined.xml --mode enforce` -- expected: exit `0`, `0` ratchets, all `4` Tier-1 domains `>= 80.0%` branch; `sql_workspace_patch.py` & `redis_event_stream.py` `>= 75%` stmts / `>= 65%` br.
- `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run --coverage` and `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/api-client exec vitest run --coverage` -- expected: exit `0`, targets `>= 75%` stmts (`>= 70%` fn on `@orcia/api-client`).
- `.venv/bin/pytest tests/integration -m perf --no-cov -q` -- expected: exit `0`.
- `.venv/bin/python scripts/run_mutmut_gate.py --package apps/api --min-score 75` and `--package packages/orcia-core --min-score 75` -- expected: `PASS`, `suspicious == 0`, `score >= 75%`.
- `.venv/bin/python scripts/lint_tests.py`, `.venv/bin/python scripts/generate_test_fixture_index.py --check`, `.venv/bin/python scripts/agent_check.py budget`, `.venv/bin/python scripts/agent_check.py budget --max-unit-test-s 2.5`, `.venv/bin/python scripts/agent_check.py static`, `.venv/bin/python scripts/agent_check.py gate --profile post-worker`, `pnpm site:sync`, `pnpm site:check` -- expected: all exit `0`; remove `.coverage*`, `coverage*.xml`, `mutants/`.
