# Tech Lead Report — Story 34.2c: Fast-Suite Bottlenecks Batch 1 — Security/Isolation Full-App Booters

## 1. Needs Analysis

- **Problem:** Twelve security and unit isolation test files had a combined baseline runtime of `106.05s` (`~59s` in a single combined pytest process before optimization) due to repeated full `create_app()` + `register_all_routers()` + `app_lifespan` boots, repeated Python `subprocess.run` invocations, redundant `initialize_app_services()` calls, and uncached AST/source walks (`rglob` + full `ast.walk`).
- **Scope (`Story 34.2c`):** Preserve 100% of security, RBAC, observer, and AST audit assertions without deleting test cases, while reducing combined runtime by `>= 70%` (`< 30s`).
- **Constraints:** Only edit the Story 34.2c scoped test files (`<= 12` files) and this TLR; zero changes to production code, `sprint-status.yaml`, or shared fixtures.

## 2. Implementation Plan

1. **Minimal Router `FastAPI()` Mounts (Zero Full-App / Lifespan Boot):**
   - Replace `create_app()` (and remove duplicate `initialize_app_services()` calls) with minimal `FastAPI()` instances + `register_exception_handlers(app)` + only the routers exercised by each test + `initialize_app_services(app)` in:
     - `tests/security/test_story_7_1_contract_confinement_and_secrets.py`
     - `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py`
     - `tests/security/test_story_7_4_observer_and_rbac_guards.py`
     - `tests/security/test_story_25_1_personal_workspace_isolation.py`
     - `tests/security/test_story_22_2_security_guards.py`
     - `tests/security/test_orchestration_and_gates_security_guards.py`
     - `tests/security/test_story_26_1_assistant_security_hardening.py` (eliminating 9 `app_lifespan` `startup_declarative_packs_and_dbos` boots)
     - `tests/security/test_story_29_2_confidential_isolation.py` (monkeypatching `create_app` inside `_story_29_2_fixtures` to a minimal 10-router app)
   - Keep `tests/security/test_routes_scope_and_observer_hardening.py` on `build_hardened_ctx()` so `bearer_auth_rehydration_middleware` and `ORCIA_USE_CASSETTE_LLM=true` step execution remain exact without duplicating middleware.
2. **Eliminate Redundant Subprocess & Router Imports in Auth Isolation Tests:**
   - Update `tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py` to:
     - Use `FastAPI()` + `initialize_app_services()` / `build_default_auth_and_org_service` instead of `create_app()` in runtime persona isolation and session bootstrap tests.
     - Run the 4 `--apply` / `--confirm-demo-seed` maintenance script checks in-process via `runpy.run_path(..., run_name="__main__")` instead of spawning 4 Python subprocesses.
     - Avoid importing all 50 API routers in the `pytest`-absence subprocess check.
3. **Cached Repo Scans & Statement-Only AST Traversal:**
   - Update `tests/unit/test_story_7_0b_log_sink_and_otel_tracing.py` to reuse `get_repo_source_index(REPO_ROOT)` and pre-filter file text before AST parsing.
   - Update `tests/unit/test_zero_orphan_sql_adapters_audit.py` to use `collections.deque`, skip files lacking `orcia_` or relative imports, and walk only statement containers instead of all expression AST nodes.

## 3. Summary of Changes

- **Modified Test Files (11):**
  - `tests/unit/test_zero_orphan_sql_adapters_audit.py`
  - `tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py`
  - `tests/unit/test_story_7_0b_log_sink_and_otel_tracing.py`
  - `tests/security/test_story_7_1_contract_confinement_and_secrets.py`
  - `tests/security/test_story_25_1_personal_workspace_isolation.py`
  - `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py`
  - `tests/security/test_story_26_1_assistant_security_hardening.py`
  - `tests/security/test_story_29_2_confidential_isolation.py`
  - `tests/security/test_story_7_4_observer_and_rbac_guards.py`
  - `tests/security/test_story_22_2_security_guards.py`
  - `tests/security/test_orchestration_and_gates_security_guards.py`
- **Verification Results:**
  - Combined 12-file `pytest` suite: `43 passed` in `22.28s` wall time (down from `106.05s` baseline / `~59s` pre-edit combined run; `79.0%` faster vs `106.05s` baseline, `< 30s` target met).
  - `.venv/bin/ruff check` on all 12 scoped Python files: `All checks passed!`.
  - `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`.
