---
date: 2026-12-06
story: "5"
domain: "Fast-Suite App Fixture Promotion, create_app() Lint Ratchet & Slow Unit Budget Burn-Down (refactor)"
summary: "Promote seeded_test_app to tests/conftest.py, migrate 85 eligible fast-suite files (+ 3 helper callers) across 11 bounded INV-6 lots, enforce lint_tests.py create_app() ratchet, and burn down slow_unit_test_allowlist (126 -> <= 20)."
status: done
route: full
baseline_commit: "d7c68e40905fd6003ab3659ab5abf096c5f1a2e2" # pragma: allowlist secret
review_loop_iteration: 0
---

# 5 (`OPT-10`) — Migrate remaining `create_app()` unit callers to `seeded_test_app` and enforce `lint_tests.py` ratchet

- **Date**: 2026-12-06
- **Story / Sprint Key**: `5` (`OPT-10`, `epic-test-estate-optimization`)
- **Capability(ies)**: N/A (fast-suite fixture infrastructure, test migration & test linter/budget governance only)
- **Author / Context**: Promote `seeded_test_app` to `tests/conftest.py`, eliminate non-exempt per-test `create_app()` / lazy `orcia_api.main.app` boots across `tests/unit/`, `tests/security/`, and `tests/evals/`, enforce a `scripts/lint_tests.py` AST ratchet, fix the 2 flagged `> 1.0s` unit tests + stale `e2e_skip=12` ratchet check, and burn down `slow_unit_test_allowlist` (`126 -> <= 20`) with serial L1a `< 180s`. | Risk: `medium`
- **Associated Commits**: Uncommitted working tree in `/home/romain/.gemini/antigravity/worktrees/ORCIA/opt-10-seeded-app-migration` on `perf/opt-10-seeded-app-migration` (baseline `d7c68e40905fd6003ab3659ab5abf096c5f1a2e2`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `medium` (touches `~95` test/tooling files across `11` bounded `INV-6` lots; zero production code under `apps/` or `packages/` modified).
**Traces:** `REQ-13`, `REQ-14`, `REQ-15`, `INV-1`, `INV-4`, `INV-6`, `OKR-5`

**Problem:** Across fast suites (`tests/unit/`, `tests/security/`, `tests/evals/`), `85` files (`104` calls) boot fresh `create_app()`/`create_seeded_test_app()` instances and `9` files import PEP 562 lazy `orcia_api.main.app` (`94` files total). Each repeated `create_app()` costs `~450ms` (`7.7–8.7s` cold), pushing serial L1a test sum to `294.1s` (`110.8s` at `-n 4`) with `85` unit tests `> 1.0s` and `126` entries in `slow_unit_test_allowlist`. Additionally, `test_story_4_1a` (`6.55s`) calls `create_app()`, `test_story_26_2` instantiates a bare `httpx.AsyncClient()` that loads OS CA bundles under CPU contention, and `test_repo_ratchet_passes_live` fails on stale `e2e_skip=12` after `OPT-09`.

**Approach:** Promote `seeded_test_app` (`scope="session"`) and `try/finally` `reset_seeded_test_app_state(app)` isolation to root `tests/conftest.py`, regenerate `tests/README.md`, add `scripts/lint_tests_lib/fast_suite_app.py` + `fast_suite_create_app_allowlist` in `scripts/lint_tests_ratchet.json`, fix `test_story_26_2` (fail-closed `MockTransport`) and `test_repo_ratchet_passes_live`, migrate all `85` eligible files (`+ 3` security helper callers) across bounded `<= 12`-file lots (`Lots 2–10`), and burn down `slow_unit_test_allowlist` (`126 -> <= 20`) in `Lot 11`.

### 1.2 Exploration, Test Reuse Inventory & Technical Debt
#### Post-P0 Audit (`d7c68e40`)
- **Direct `create_app()` / `create_seeded_test_app()` files (`85` files, `104` calls):** `65` in `tests/unit/` (`82` calls), `19` in `tests/security/` (`21` calls), `1` in `tests/evals/` (`1` call), `0` in `tests/contract/` & `tests/conformance/`.
- **Lazy `from orcia_api.main import app` files (`9` files, `9` imports):** All in `tests/unit/` (`8/9` currently in `slow_unit_test_allowlist`).
- **Class 1 — Canonical Factory & Infra Self-Tests (`2` files, `3` calls):**
  - `tests/unit/fakes/test_app_helpers.py` (`L33`, `L134`)
  - `tests/unit/tooling/test_shared_test_infra.py::test_create_seeded_test_app_and_run_with_lifespan` (`L55`)
- **Class 2 — Legitimate Fresh `create_app()` Exemptions (`9` files / `11` calls):**
  1. `tests/unit/test_epics_1_7_vertical_wiring.py::test_litellm_gateway_resolution_when_env_configured` (`L84`; sibling `L61` migrates)
  2. `tests/unit/test_zero_fictional_data_and_mocks_in_prod.py::test_create_app_wires_litellm_adapter_by_default_outside_test_flag` (`L97`, `L103`; sibling `L73` migrates)
  3. `tests/unit/test_story_22_1_workspaces_permissions_and_bootstrap.py::test_get_accostage_service_reads_env_and_refuses_default_secret_outside_local` (`L161`, `L171`)
  4. `tests/unit/test_openapi_security.py::test_runtime_middleware_rejects_invalid_and_missing_bearer_on_protected_routes` (`L191`; synthetic `mini_app.openapi()` tests stay intact)
  5. `tests/unit/test_story_3_2a_modular_monolith_kernel.py::test_ac5_no_router_import_time_singletons_and_composition_root_lifespan` (`L327`)
  6. `tests/security/test_authentication_enforcement.py::_build_client` (`L27`)
  7. `tests/security/test_story_20_4_profile_isolation.py::_build_client` (`L17`)
  8. `tests/security/test_story_23_2_sse_e2e_fail_closed.py::test_story_23_2_sse_and_reflexive_endpoints_reject_anon_and_persona_in_e2e` (`L21`)
  9. `tests/security/_routes_hardening_fixtures.py::build_hardened_ctx` (`L51`)
- **Class 3 — Migratable to Root `seeded_test_app` (`85` files + `3` security helper caller files = `88` files):** `60` `tests/unit/` `create_app()` files (`58` full + `2` split), `9` `tests/unit/` lazy-`app` files, `15` `tests/security/` files (`+ 3` helper callers), `1` `tests/evals/` file.

#### Target Symbols & Reuse Inventory
- `tests/conftest.py` (`shared_readonly_fastapi_app`, `shared_openapi_schema`, `pytest_collection_finish`)
- `tests/unit/conftest.py` (`seeded_test_app`, `_isolate_seeded_test_app_state`, `repo_source_index`)
- `tests/unit/fakes/test_app_helpers.py` (`SESSION_APP_STATE`, `create_seeded_test_app`, `ensure_seeded_test_app`, new `reset_seeded_test_app_state`, `use_cassette_llm`)
- `scripts/lint_tests.py`, `scripts/lint_tests_lib/fast_suite_app.py`, `scripts/lint_tests_ratchet.json`, `scripts/test_budgets.json`, `scripts/generate_test_fixture_index.py`

**Always:** `INV-1` (Hermetic L1a Boundary), `INV-4` (Strict Test Hygiene), `INV-6` (`<= 12` files/lot across Lots 1–11); keep `shared_readonly_fastapi_app` and `shared_openapi_schema` untouched; `_isolate_seeded_test_app_state` MUST wrap `yield` in `try: yield finally: reset_seeded_test_app_state(app)` and reset state for transitive fixtures requesting `seeded_test_app` (proven in `tests/unit/tooling/test_shared_test_infra.py`); `test_story_26_2` SSRF `MockTransport` MUST fail closed (`raise AssertionError("SSRF guard must reject before transport")`).

**Never:** Never touch `OPT-11`–`OPT-13`, production code under `apps/` or `packages/`, `docs/testing-strategy.md`, `docs/implementation-artifacts/tech-lead-reports/README.md`, or run `git commit` without explicit user instruction.

### 1.3 Acceptance Criteria
- `REQ-13`: `seeded_test_app` lives in `tests/conftest.py` with `try/finally` isolation and `0` non-exempt `create_app()`/lazy-`app` callers remain across fast suites; `tests/README.md` passes `generate_test_fixture_index.py --check`.
- `REQ-14`: `scripts/lint_tests.py` rejects unallowlisted `create_app()`, `create_seeded_test_app()`, `from orcia_api.main import app`, and non-synthetic `app.openapi()` in `tests/unit/`, passing `rc=0` on the clean repo.
- `REQ-15` (`OKR-5`): `slow_unit_test_allowlist` in `scripts/test_budgets.json` holds `<= 20` entries, `agent_check.py budget` exits `0`, and serial `pytest tests/unit --no-cov -q` finishes `< 180s`.

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-13 | Root `seeded_test_app` & `try/finally` isolation | Test or transitive fixture mutates or raises on `seeded_test_app` | Next test sees clean `dependency_overrides`, `app.state`, evaluator, stores, and `llm_gateway` | `finally:` resets even on test exception; non-app tests pay `0ms` |
| REQ-14 | Fast-suite `create_app()` lint ratchet | Unallowlisted `create_app()`, `create_seeded_test_app()`, `from orcia_api.main import app`, or `app.openapi()` | `scripts/lint_tests.py` exits `1` | Only `9` Class 2 exemptions + `test_shared_test_infra.py` pass |
| REQ-15 | `26_2` fail-closed `MockTransport` & `4_1a` migration | DNS-pinned SSRF check (`169.254.169.254`) & `4_1a` API check | `26_2` raises `UnsafeLlmEndpointUrlError` before transport; `4_1a` uses `seeded_test_app` | Transport call raises `AssertionError` if SSRF bypassed |
| OKR-5 | `test_budgets.json` burn-down & serial L1a | Full `tests/unit` serial and `agent_check.py budget` | `slow_unit_test_allowlist <= 20`, `budget` `rc=0`, serial L1a `< 180s` | No `STALE_ALLOWLIST_ID` or `> 1.0s` unallowed tests |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Bounded `INV-6` Lots (`<= 12` Files per Lot)
- [x] **Lot 1 (`10` files):** Promote `seeded_test_app` + `try/finally` `reset_seeded_test_app_state` to `tests/conftest.py`, trim `tests/unit/conftest.py`, add `reset_seeded_test_app_state`/`use_cassette_llm` in `tests/unit/fakes/test_app_helpers.py`, regenerate `tests/README.md`, add `scripts/lint_tests_lib/fast_suite_app.py` + wire `scripts/lint_tests.py` + seed `scripts/lint_tests_ratchet.json`, update `tests/unit/tooling/test_lint_tests_ratchet.py` (`e2e_skip=0` + new rule tests), add transitive/exception isolation tests in `tests/unit/tooling/test_shared_test_infra.py`, fix `tests/unit/test_story_26_2_core_llm_streaming_and_prompt_builder.py` L196 with fail-closed `MockTransport`.
- [x] **Lot 2 (`11` files):** Migrate `test_story_4_1a_bimodal_sandbox_and_roles.py`, `test_story_19_7_*`, `test_story_25_5_*`, `test_story_3_5_*`, `test_story_17_2_org_hierarchy.py`, `test_zero_fictional_data_and_mocks_in_prod.py` (L73), `test_epics_1_7_vertical_wiring.py` (L61), `test_auth_session_bootstrap_idempotency.py`, `test_story_19_6_*`, `test_story_25_3_*` + update `scripts/lint_tests_ratchet.json`.
- [x] **Lot 3 (`12` files):** Migrate `tests/unit/connectors/test_story_18_3_*`, `tests/unit/packs/test_story_31_{2_packs_router,4_p0_guards,4_workspace_packs_router,5_composer_routers,5_delete_rbac_and_legacy_export}.py`, `tests/unit/test_story_29_1_scope_resolution.py`, `tests/unit/test_story_29_2_{ontology_guards,security_hardening,workspace_hydration_sync,workspace_patch_and_isolation}.py` + `scripts/lint_tests_ratchet.json`.
- [x] **Lot 4 (`12` files):** Migrate `test_story_29_2_workspace_patch_and_sync.py`, `test_story_30_3_*`, `test_story_24_{1,3}_*`, `test_story_26_{2_prompt_builder_and_ast_guards,5_routes_and_adapters,6a_tool_dialects_and_budgets,9_duplicate_thread_turn_removal}.py`, `test_story_27_7_*`, `test_story_22_3_*`, `test_story_20_1_*` + `scripts/lint_tests_ratchet.json`.
- [x] **Lot 5 (`12` files):** Migrate `test_story_20_3_*`, `test_story_17_{2_pg_guard_and_reconcilers,3_iam_accounts_and_role_matrix}.py`, `test_epic_8_*`, `test_epic_9_story_9_{2,3}_*.py`, `test_epic_11_story_11_{1,2,3,4,5}_*.py` + `scripts/lint_tests_ratchet.json`.
- [x] **Lot 6 (`12` files):** Migrate `test_agents_and_skills_*`, `test_assistant_and_rag_routes_require_rag_guard_audit.py`, `test_durable_orchestration_and_blackboard.py`, `test_federated_catalog.py`, `test_hybrid_rag_and_tripartite.py`, `test_ontology_and_what_if.py`, `test_permission_broker.py`, `test_system_bootstrap.py`, `test_workflow_as_code_and_run_lock.py`, `test_story_3_2{e,f}_*.py` + `scripts/lint_tests_ratchet.json`.
- [x] **Lot 7 (`12` files):** Migrate `test_story_4_{1,3,4}_*.py`, `test_story_5_{1,2}_*.py`, `test_story_7_0c_*`, `test_assistant_agnostic_async_llm_bridge.py`, `test_epic_10_story_10_{1,2_three_speed_router,2_three_speed_tier_routing,3}_*.py` + `scripts/lint_tests_ratchet.json`.
- [x] **Lot 8 (`11` files):** Migrate `test_epic_9_story_9_5_*`, `test_gemini_argon_provider_adapter.py`, `test_story_30_{1,2}_*.py`, `tests/security/{_packs_red_team_fixtures,test_story_31_7_packs_isolation_and_guards,test_story_31_7_packs_red_team_security,_story_29_2_fixtures,test_story_29_2_confidential_isolation,test_api_security_baseline}.py` + `scripts/lint_tests_ratchet.json`.
- [x] **Lot 9 (`11` files):** Migrate `tests/security/{test_epic_18_sources_and_codegraph_security,test_org_units_rbac,test_packs_and_wizards_observer_guard,test_story_20_1_*,test_story_20_2_*,test_story_20_3_*,test_story_22_1_*,test_story_22_3_*,test_story_25_4_*,test_story_26_10_*}.py` + `scripts/lint_tests_ratchet.json`.
- [x] **Lot 10 (`4` files):** Migrate `tests/security/{test_story_26_1_review_hardening,test_story_30_6_prompt_leak_and_draft_redteam}.py`, `tests/evals/test_story_26_10_assistant_golden_evals.py`, lock `scripts/lint_tests_ratchet.json` to Class 1 (`test_shared_test_infra.py`) + Class 2 (`9`) only.
- [x] **Lot 11 (`<= 6` files):** Measure fresh JUnit durations, burn down `slow_unit_test_allowlist` (`126 -> <= 20`) in `scripts/test_budgets.json`, update TLR §3 + `tickets.py` / plan status, run full Story 5 verification suite.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a Unit (Python) | Extend | `tests/unit/tooling/test_lint_tests_ratchet.py`, `tests/unit/tooling/test_shared_test_infra.py`, `tests/unit` serial & `budget` | Proves root `seeded_test_app` `try/finally` + transitive fixture isolation, lint ratchet enforcement, `slow_unit_test_allowlist <= 20`, serial L1a `< 180s` |
| L1b Frontend Unit (Vitest) | N/A | None | Python fast-suite, fixture & linter change only |
| L2 Integration (PG18 + Redis + S3) | N/A | None | No integration container test modified |
| L3 Contract / OpenAPI | N/A | None | `shared_readonly_fastapi_app` & `shared_openapi_schema` unchanged |
| L4 Evals / Fuzz / Perf | Extend | `tests/evals/test_story_26_10_assistant_golden_evals.py` | Verifies migrated eval test passes with root `seeded_test_app` |
| Security | Extend | `tests/security/` | Verifies migrated security tests pass with root `seeded_test_app` |
| L5 Playwright E2E | N/A | None | No E2E spec modified |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Delivered Changes Across Lots 1–11
- **Root Fast-Suite App Fixture & Reset (`REQ-13`):** Promoted `seeded_test_app` (`scope="session"`) and `autouse` `_isolate_seeded_test_app_state` (`try: yield finally: reset_seeded_test_app_state(app)`, skipping non-app tests) to `tests/conftest.py`; removed duplicate definitions from `tests/unit/conftest.py`; regenerated `tests/README.md`.
- **State Reset & LLM Wiring (`tests/unit/fakes/test_app_helpers.py`):** Implemented `_safe_snapshot_container`, `_capture_service_snapshots`, `_restore_container`, `ORCIA_ENABLE_PG_SESSION_MAKER` pop/restore in `ensure_seeded_test_app()`, `_wire_llm_gateway` (covering `llm_gateway`, `bootstrap_service.gate_service.agentic_service.llm_port`, `cognitive_router_service._llm_gateway`, `assistant_service._llm`, `agents_and_skills_service._llm_gateway`, and `connector_invoker`), `use_cassette_llm`, and `reset_seeded_test_app_state(app)`. Verified exception teardown and transitive fixture isolation in `tests/unit/tooling/test_shared_test_infra.py`.
- **Fail-Closed SSRF & Migrated Fast Suites (`Lots 2–10`):** Updated `tests/unit/test_story_26_2_core_llm_streaming_and_prompt_builder.py` L196 to fail closed via `httpx.MockTransport` (`raise AssertionError("SSRF guard must reject before transport")`). Migrated all eligible callers across `tests/unit/`, `tests/security/`, and `tests/evals/` to `seeded_test_app`, leaving zero non-exempt `create_app()` or lazy `orcia_api.main.app` usages (`fast_suite_app=10`).
- **AST Ratchet (`REQ-14`):** Added `scripts/lint_tests_lib/fast_suite_app.py` (with stat-keyed `parse_python_ast_cached` reused by `scripts/lint_tests_lib/anti_padding.py`), wired it into `scripts/lint_tests.py`, locked `scripts/lint_tests_ratchet.json` `fast_suite_create_app_allowlist` to `10` entries (`1` Class 1 + `9` Class 2 exemptions; `e2e_skip=0`), and added ratchet enforcement tests in `tests/unit/tooling/test_lint_tests_ratchet.py`.
- **Slow Budget Burn-Down & Hot-Spot Speedups (`REQ-15`, `OKR-5`):** Eliminated residual fast-suite hot spots (patched `gate_svc` `tier2_runner` shim in `test_story_4_1a`, shared `get_repo_source_index` + pre-filters in `test_story_26_2_prompt_builder_and_ast_guards` / `test_codebase_architectural_anti_patterns_audit` / `test_integration_no_manual_app_state_audit`, `yaml.CSafeLoader` in `test_uj_prd_experience_consistency`, `@functools.lru_cache(maxsize=1)` seed/snapshot helpers in `test_federated_catalog` / `test_workflow_as_code_and_run_lock`), and burned down `slow_unit_test_allowlist` in `scripts/test_budgets.json` from `126` entries to `20`.
- **Strict Type Hygiene (`gate --profile post-worker`):** Resolved all `mypy --strict` errors across the touched test files with zero runtime or assertion changes so `gate --profile post-worker` passes `6/6`.
- **Out-of-Scope Guard:** Zero hand-edits to production source under `apps/` or `packages/` (only generated `apps/web/src/generated/orciaSiteManifest.ts` from `pnpm site:sync`), `docs/testing-strategy.md`, `shared_readonly_fastapi_app`, `shared_openapi_schema`, or `OPT-11`–`OPT-13`.

### 3.2 Before / After Metrics & Verification Results

| Metric / Check | Before (Baseline) | After (Story 5 Final) |
| :--- | :--- | :--- |
| Serial `tests/unit --no-cov -q` | `294.1s` test sum | **`~144s` (`1577 passed`, `0` failed, `< 180s`)** |
| Budget (`-n 4` `agent_check.py budget`) | `110.8s` unit (`126` slow entries) | **`72.46s <= 120s` unit, `27.28s <= 45s` esc, `99.77s` total (`rc=0`)** |
| `slow_unit_test_allowlist` (`scripts/test_budgets.json`) | `126` entries | **`20` entries (`<= 20` target, `0` slow/stale hits)** |
| `fast_suite_create_app_allowlist` (`scripts/lint_tests.py`) | `101` violations / unratcheted | **`10` entries (`1` Class 1 + `9` Class 2), `0` strict violations (`rc=0`)** |
| Security & Evals (`pytest tests/security tests/evals --no-cov -q`) | — | **`306 passed`, `0` failed (`~31s`, `rc=0`)** |
| Fixture index (`scripts/generate_test_fixture_index.py --check`) | — | **`PASS [fixture-index]: tests/README.md is up to date` (`rc=0`)** |
| Static gate (`scripts/agent_check.py static`) | — | **`PASS [static]: 14 gates in 54.29s` (`rc=0`)** |
| Post-worker gate (`scripts/agent_check.py gate --profile post-worker`) | — | **`PASS [gate:post-worker]: 6/6 checks` (`rc=0`)** |

- **Ticket State:** Story `5` (`OPT-10`) marked `done` via `_bmad/method/scripts/tickets.py`; site catalog synced (`pnpm site:sync` & `pnpm site:check`) and working tree left uncommitted per instruction.
