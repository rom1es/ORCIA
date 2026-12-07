---
title: 'OPT-10: Migrate remaining create_app() fast-suite callers to seeded_test_app and enforce lint_tests.py ratchet'
type: refactor
ticket: '5'
created: '2026-12-06'
status: done
baseline_revision: 'd7c68e40905fd6003ab3659ab5abf096c5f1a2e2' # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - tests/conftest.py
  - tests/unit/conftest.py
  - tests/unit/fakes/test_app_helpers.py
  - scripts/lint_tests.py
  - scripts/lint_tests_ratchet.json
  - scripts/test_budgets.json
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-13`, `REQ-14`, `REQ-15`, `INV-1`, `INV-4`, `INV-6`, `OKR-5`

**Problem:** Across fast suites (`tests/unit/`, `tests/security/`, `tests/evals/`), `85` files (`104` calls) boot fresh `create_app()`/`create_seeded_test_app()` instances and `9` files import lazy `orcia_api.main.app`, inflating serial L1a runtime (`294.1s` sum) and `slow_unit_test_allowlist` (`126` entries). Meanwhile, `test_story_4_1a` (`6.55s`) calls `create_app()`, `test_story_26_2` loads OS CA bundles in bare `httpx.AsyncClient()`, and `test_repo_ratchet_passes_live` fails on stale `e2e_skip=12`.

**Approach:** Promote `seeded_test_app` and `try/finally` state isolation to root `tests/conftest.py`, regenerate `tests/README.md`, enforce a `scripts/lint_tests.py` AST ratchet blocking new fast-suite `create_app()`/lazy-`app`/`app.openapi()` calls, fix `test_story_26_2` (fail-closed `MockTransport`) and `test_repo_ratchet_passes_live`, migrate all `85` eligible callers (+ `3` helper callers) across bounded `<= 12`-file lots (`INV-6`), and burn down `slow_unit_test_allowlist` (`126 -> <= 20`) with serial L1a `< 180s`.

## Boundaries & Constraints

**Always:**
- `INV-1` (Hermetic L1a Boundary), `INV-4` (Strict Test Hygiene), `INV-6` (`<= 12` modified files per lot).
- Keep `shared_readonly_fastapi_app` and `shared_openapi_schema` untouched.
- `_isolate_seeded_test_app_state` MUST wrap `yield` in `try: yield finally: reset_seeded_test_app_state(app)` and reset state for transitive fixtures requesting `seeded_test_app` (proven in `tests/unit/tooling/test_shared_test_infra.py`).
- `test_story_26_2` SSRF `MockTransport` MUST fail closed (`raise AssertionError("SSRF guard must reject before transport")`).

**Never:** Touch `OPT-11`–`OPT-13`, production code under `apps/` or `packages/`, `docs/testing-strategy.md`, `docs/implementation-artifacts/tech-lead-reports/README.md`, or run `git commit` without explicit user instruction.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-13 | Root `seeded_test_app` & `try/finally` isolation | Unit/security/eval test or transitive fixture mutates or raises on `seeded_test_app` | Next test sees clean `dependency_overrides`, `app.state`, evaluator, stores, and `llm_gateway` | `finally:` resets even on test exception; non-app tests pay `0ms` |
| REQ-14 | Fast-suite `create_app()` lint ratchet | Unallowlisted `create_app()`, `create_seeded_test_app()`, `from orcia_api.main import app`, or `app.openapi()` | `scripts/lint_tests.py` rejects violation (`rc=1`) | Only `9` Class 2 exemptions + `test_shared_test_infra.py` pass |
| REQ-15 | `26_2` fail-closed `MockTransport` & `4_1a` migration | DNS-pinned SSRF check (`169.254.169.254`) & `4_1a` API check | `26_2` raises `UnsafeLlmEndpointUrlError` before transport; `4_1a` uses `seeded_test_app` | Transport call raises `AssertionError` if SSRF bypassed |
| OKR-5 | `test_budgets.json` burn-down & serial L1a | Full `tests/unit` serial and `agent_check.py budget` | `slow_unit_test_allowlist <= 20`, `budget` `rc=0`, serial L1a `< 180s` | No `STALE_ALLOWLIST_ID` or `> 1.0s` unallowed tests |

</frozen-after-approval>

## Code Map

- `tests/conftest.py` -- Promote `seeded_test_app` (`scope="session"`) and `autouse` `_isolate_seeded_test_app_state` (`try/finally` + `if "seeded_test_app" not in request.fixturenames` guard); keep `shared_readonly_fastapi_app` / `shared_openapi_schema` / `pytest_collection_finish`.
- `tests/unit/conftest.py` -- Keep `repo_source_index` (`scope="session"`) and import-time `neutralize_fast_suite_infra_env()`; remove moved `seeded_test_app` fixtures.
- `tests/unit/fakes/test_app_helpers.py` -- Add `reset_seeded_test_app_state(app)` and `use_cassette_llm(app)` (Class 1 factory, exempt).
- `scripts/lint_tests_lib/fast_suite_app.py` (new), `scripts/lint_tests.py`, `scripts/lint_tests_ratchet.json` -- AST rule + `fast_suite_create_app_allowlist` (`<rel>::<fn_or_module>`).
- **Class 1 Exempt (`2`):** `tests/unit/fakes/test_app_helpers.py`, `tests/unit/tooling/test_shared_test_infra.py::test_create_seeded_test_app_and_run_with_lifespan`.
- **Class 2 Legitimate Fresh `create_app()` Exemptions (`9`):**
  1. `tests/unit/test_epics_1_7_vertical_wiring.py::test_litellm_gateway_resolution_when_env_configured`
  2. `tests/unit/test_zero_fictional_data_and_mocks_in_prod.py::test_create_app_wires_litellm_adapter_by_default_outside_test_flag`
  3. `tests/unit/test_story_22_1_workspaces_permissions_and_bootstrap.py::test_get_accostage_service_reads_env_and_refuses_default_secret_outside_local`
  4. `tests/unit/test_openapi_security.py::test_runtime_middleware_rejects_invalid_and_missing_bearer_on_protected_routes`
  5. `tests/unit/test_story_3_2a_modular_monolith_kernel.py::test_ac5_no_router_import_time_singletons_and_composition_root_lifespan`
  6. `tests/security/test_authentication_enforcement.py::_build_client`
  7. `tests/security/test_story_20_4_profile_isolation.py::_build_client`
  8. `tests/security/test_story_23_2_sse_e2e_fail_closed.py::test_story_23_2_sse_and_reflexive_endpoints_reject_anon_and_persona_in_e2e`
  9. `tests/security/_routes_hardening_fixtures.py::build_hardened_ctx`

## Tasks & Acceptance

**Execution (`INV-6` <= 12 files/lot):**
- [x] **Lot 1 (`10` files):** Promote `seeded_test_app` + `try/finally` `reset_seeded_test_app_state` to `tests/conftest.py`, trim `tests/unit/conftest.py`, add `reset_seeded_test_app_state`/`use_cassette_llm` in `tests/unit/fakes/test_app_helpers.py`, regen `tests/README.md`, add `scripts/lint_tests_lib/fast_suite_app.py` + wire `scripts/lint_tests.py` + seed `scripts/lint_tests_ratchet.json`, update `tests/unit/tooling/test_lint_tests_ratchet.py` (`e2e_skip=0` + new rule tests), add transitive/exception isolation tests in `tests/unit/tooling/test_shared_test_infra.py`, fix `tests/unit/test_story_26_2_core_llm_streaming_and_prompt_builder.py` L196 with fail-closed `MockTransport`.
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

**Acceptance Criteria:**
- `REQ-13`: `seeded_test_app` lives in `tests/conftest.py` with `try/finally` isolation and `0` non-exempt `create_app()`/lazy-`app` callers remain across fast suites.
- `REQ-14`: `scripts/lint_tests.py` rejects unallowlisted `create_app()`, `create_seeded_test_app()`, `from orcia_api.main import app`, and non-synthetic `app.openapi()` in `tests/unit/`, passing `rc=0` on the repo.
- `REQ-15` (`OKR-5`): `slow_unit_test_allowlist <= 20`, `agent_check.py budget` exits `0`, and serial `pytest tests/unit --no-cov -q` completes `< 180s`.

## Implementation Notes

- Executed Lots 1–11 strictly within bounded `<= 12` file batches with zero production code edits under `apps/` or `packages/`.
- Extended `_wire_llm_gateway` in `tests/unit/fakes/test_app_helpers.py` so cassette/live gateway swaps propagate cleanly to `assistant_service._llm` and `agents_and_skills_service._llm_gateway`.
- Sped up residual slow fast-suite checks in Lot 11 (`test_story_4_1a` `tier2_runner` shim, shared `RepoSourceIndex` + substring pre-filters in `test_story_26_2_prompt_builder_and_ast_guards`/`test_codebase_architectural_anti_patterns_audit`/`test_integration_no_manual_app_state_audit`, `parse_python_ast_cached` in `scripts/lint_tests_lib/`, `yaml.CSafeLoader` in `test_uj_prd_experience_consistency`, and `@functools.lru_cache(maxsize=1)` seed/snapshot helpers in `test_federated_catalog`/`test_workflow_as_code_and_run_lock`), burning `slow_unit_test_allowlist` down from `126` to `20` and cutting serial L1a to `~144s` (`< 180s`).
- Resolved pre-existing `mypy --strict` issues across touched test files so `scripts/agent_check.py gate --profile post-worker` passes `6/6` with zero runtime or assertion changes.

## Plan Change Log

## Review Triage Log

## Design Notes

- Non-copyable `app.state` services (due to `_thread.lock`/`RLock`) are reset explicitly via `reset_seeded_test_app_state(app)` in `< 5ms` rather than re-running `initialize_app_services(app)` (`~430ms`), keeping per-test overhead negligible while preserving cross-service references (e.g. shared `evaluator`).

## Verification

### AD-17 Test Delta

| Layer | Action | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a Unit (Python) | Extend | `tests/unit/tooling/test_lint_tests_ratchet.py`, `tests/unit/tooling/test_shared_test_infra.py`, `tests/unit` serial & `budget` | Proves root `seeded_test_app` isolation, lint ratchet enforcement, `slow_unit_test_allowlist <= 20`, serial L1a `< 180s` |
| Security & Evals | Extend | `tests/security/`, `tests/evals/` | Verifies migrated security/eval tests pass with root `seeded_test_app` |
| L1b / L2 / L3 / L5 | N/A | — | Python fast-suite, fixture & linter scope only |

**Commands:**
- `.venv/bin/python scripts/lint_tests.py` -- expected: `rc=0` with `0` unallowlisted fast-suite `create_app()` callers
- `.venv/bin/python scripts/generate_test_fixture_index.py --check` -- expected: `rc=0`
- `.venv/bin/python scripts/agent_check.py budget` -- expected: `rc=0`, `slow_unit_test_allowlist <= 20`
- `.venv/bin/pytest tests/unit --no-cov -q` -- expected: `0` failures in `< 180s`
- `.venv/bin/pytest tests/security tests/evals --no-cov -q` -- expected: `0` failures
- `.venv/bin/python scripts/agent_check.py static` and `gate --profile post-worker` and `pnpm site:sync && pnpm site:check` -- expected: all `rc=0`
