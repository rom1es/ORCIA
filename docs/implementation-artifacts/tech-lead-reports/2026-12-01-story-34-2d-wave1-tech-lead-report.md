# Tech Lead Report — Story 34.2d: Fast-Suite Bottlenecks Batch 2 — Unit Full-App Booters & `pytest -n auto` Lock

**Date:** 2026-12-01
**Story:** `34.2d` (Wave 1 — Fast-Suite Speedup Part 3)
**Scope:** `tests/unit/` bottlenecks & `pytest -n auto` worker isolation (`<= 12` modified files; no `apps/web/` or `tests/integration/` changes).

## 1. Needs Analysis

1. **Problem:** Eleven unit test files repeatedly boot a full `create_app()` / `create_seeded_test_app()` FastAPI application (initializing all 50 routers, SDLC packs, ontology/RAG caches, and composition root services) or spawn a fresh Python subprocess that triggers full `create_app()` construction just to verify lazy import behavior or narrow router/error-handler contracts.
2. **Baseline Measurements (worktree `epic34_wave1_orchestration`):**
   - Targeted run of the 11 story files sequentially (`task-64`): `25` slowest calls/setups dominated by `create_app()` (`1.03s–1.90s` each) and subprocess `create_app()` (`5.25s` sequential, `14.81s` under `-n auto` contention).
   - Full fast suite (`tests/unit tests/security tests/contract tests/evals -m "not contract_fuzz and not perf" -n auto`): baseline run observed `test_site_catalog_sync.py::test_sync_site_catalog_check_is_up_to_date` failing on `HEAD` because `apps/web/src/generated/orciaSiteManifest.ts` and `docs/site-catalog/index.html` were already out of sync from prior Wave 1 commits (out of Story `34.2d` scope per Context Boundary `Do NOT touch apps/web/`).
3. **Acceptance Criteria:**
   - Replace full `create_app()` / `create_seeded_test_app()` boots with narrow FastAPI router mounts (`FastAPI()` + `include_router` + `register_exception_handlers`) or `seeded_test_app` with strict per-test state isolation (never leaking `app.state`, `dependency_overrides`, singleton LLM gateways, rate limiters, or turn registries across tests or `xdist` workers).
   - Keep `test_orcia_api_main_lazy_app_and_entrypoint_compatibility` testing the exact PEP 562 lazy `_LAZY_APP` contract without booting the full 50-router Composition Root inside a subprocess.
   - Verify 2 consecutive `-n auto` runs pass with zero flaky isolation failures (outside the pre-existing out-of-scope `test_site_catalog_sync.py` manifest drift) and `scripts/lint_tests.py` + `ruff check` pass.

## 2. Implementation Plan

### 2.1 File-by-File Optimization & Isolation Plan

1. `tests/unit/tooling/test_shared_test_infra.py`:
   - In `test_orcia_api_main_lazy_app_and_entrypoint_compatibility`, keep the fresh subprocess check verifying `m._LAZY_APP is None` after importing `orcia_api.main` and `orcia_api`, `callable(orcia_api.create_app)`, and monkeypatch `m.create_app` to a sentinel inside the subprocess before asserting `m.app is orcia_api.app` and `m._LAZY_APP is sentinel` (eliminates 5–15s cold `create_app()` boot while testing the exact PEP 562 lazy-init contract).
2. `tests/unit/test_no_raw_enum_codes_in_ui_streams.py`:
   - Replace `create_app()` in `test_e2e_evict_memory_caches_returns_404_outside_e2e_and_200_in_e2e` with a narrow `FastAPI()` mounting `e2e_test_hooks.router` + `register_exception_handlers(app)` + `monkeypatch.setattr(e2e_test_hooks, "initialize_app_services", ...)` + `monkeypatch.setenv` cleanup.
3. `tests/unit/packs/test_story_31_5_composer_routers.py`:
   - Replace `create_app()` with a narrow `FastAPI()` mounting `pack_composer.router` and `packs.router`, `register_exception_handlers(app)`, and `auth_service = build_default_auth_and_org_service(...)` on `app.state`.
4. `tests/unit/test_orcia_core_and_api.py`:
   - Replace `create_app()` in `test_fastapi_health_shell_and_rfc9457_localization` with a narrow `FastAPI()` mounting `health.router` and `shell.router`, `TraceContextMiddleware`, `register_exception_handlers(app)`, and `app.state.auth_service = build_default_auth_and_org_service(...)`.
5. `tests/unit/test_story_26_3_turn_reliability_and_async_loop.py`:
   - Replace the 3 `create_app()` calls with a helper mounting only `assistant_turns.router` + `TraceContextMiddleware` + `register_exception_handlers` + lightweight `assistant_*` services (and minimal lifespan draining `assistant_turn_tasks` for `test_multi_tab_isolation_liveness_and_task_drain_on_shutdown`).
6. `tests/unit/test_story_3_4_human_anchors_and_arbitration.py`:
   - Switch the 3 tests from `create_app()` to `seeded_test_app` (isolating `llm_gateway`, `_DEFAULT_AGENT_EXECUTOR`, and `orchestration` / `blackboard` / `workflow_v2_runs_store` via fresh state or `seeded_test_app` restore).
7. `tests/unit/test_story_3_3_assistant_agent_5_nodes_and_context_ports.py`:
   - Switch `test_fastapi_assistant_chat_stream_and_save_and_launch_endpoints` from `create_app()` to `seeded_test_app` (or narrow router mount) with clean `llm_gateway` / `llm_streaming_port` / `assistant_turn_tasks` isolation.
8. `tests/unit/test_story_26_7_unified_turn_engine_and_mcp.py`:
   - Eliminate all 5 `create_app()` calls by using `seeded_test_app` (or module-scoped app + per-test service reset) with explicit isolation of `remote_test_bench_and_mcp_service`, `assistant_governance_service`, `assistant_turn_registry`, `redis_thread_turn_lock`, and `llm_streaming_port`.
9. `tests/unit/test_story_26_8_continue_in_process_and_human_anchors.py`:
   - Switch `test_api_continue_in_process_folder_launch_anchor_sign_and_legacy_removal` from `create_app()` to `seeded_test_app` with isolated `assistant_folders_and_sharing_service` / `llm_gateway`.
10. `tests/unit/test_story_30_5_agents_lifecycle_and_mcp.py`:
    - Switch all 3 `create_seeded_test_app()` calls to `seeded_test_app` with fresh `agents_and_skills_service`, `llm_gateway` (cassette vs `LiteLLMAdapter`), `remote_test_bench_and_mcp_service`, and `orchestration_service` per test.
11. `tests/unit/test_story_26_4b_governance_feedback_folders_and_audit.py`:
    - Switch both `create_app()` calls to `seeded_test_app` (or narrow `workspace_governance` + `assistant_turns` router mount) with isolated `assistant_governance_service` and `assistant_folders_and_sharing_service`.
12. `pyproject.toml` or `tests/unit/test_epic_10_story_10_4_folders_and_sharing.py`:
    - Convert `test_story_10_4_fastapi_endpoints_and_rfc9457_errors` from `create_app()` + `initialize_app_services()` to `seeded_test_app` (or keep `pyproject.toml` untouched if `-n auto` needs no config change).

### 2.2 AD-17 Test Delta

- **Extend:** The 11–12 existing unit test files listed above (refactored in-place for fast router mounting / `seeded_test_app` reuse and strict `-n auto` isolation).
- **Create:** None.
- **Consolidate/Delete:** None (all assertions preserved 1:1).
- **N/A Layers:** `apps/web/`, `tests/integration/`, `tests/security/`, `tests/contract/`, `tests/evals/`.

## 3. Summary of Changes

### 3.1 Modified Files (12)

1. `tests/unit/tooling/test_shared_test_infra.py` — Subprocess check in `test_orcia_api_main_lazy_app_and_entrypoint_compatibility` now stubs `orcia_api.main.create_app` to a sentinel after verifying lazy `_LAZY_APP is None`, reducing call duration from `5.25s` (`14.81s` under xdist) to `0.45s`.
2. `tests/unit/test_no_raw_enum_codes_in_ui_streams.py` — Replaced `create_app()` with narrow `FastAPI()` mounting `e2e_test_hooks.router` + `register_exception_handlers` (`1.59s` -> `0.01s`).
3. `tests/unit/packs/test_story_31_5_composer_routers.py` — Replaced `create_app()` with narrow `FastAPI()` mounting `pack_composer` + `packs` routers + `register_exception_handlers` + `build_default_auth_and_org_service` (`1.42s` -> `0.14s`).
4. `tests/unit/test_orcia_core_and_api.py` — Replaced `create_app()` in `test_fastapi_health_shell_and_rfc9457_localization` with narrow `FastAPI()` mounting `health` + `shell` routers + `TraceContextMiddleware` + `register_exception_handlers` (`1.76s` -> `0.09s`).
5. `tests/unit/test_story_26_3_turn_reliability_and_async_loop.py` — Replaced 3 `create_app()` boots with narrow `FastAPI(lifespan=_drain_only_lifespan)` mounting `assistant_turns.router` and `seeded_test_app` with fresh rate-limiter/registry/task-set state (`1.90s + 1.26s` -> `0.94s + 0.29s`).
6. `tests/unit/test_story_3_4_human_anchors_and_arbitration.py` — Switched 3 `create_app()` boots to `seeded_test_app` with isolated `orchestration_service`, `llm_gateway`, and monkeypatched `_DEFAULT_AGENT_EXECUTOR._llm` (`1.52s + 1.12s + 0.75s` -> `<= 0.70s`).
7. `tests/unit/test_story_3_3_assistant_agent_5_nodes_and_context_ports.py` — Switched `create_app()` to `seeded_test_app` with isolated `CognitiveModelRouterService`, `DeterministicCassetteLLM`, `orchestration_service`, and turn registry/rate limiter (`1.64s` -> `< 0.12s`).
8. `tests/unit/test_story_26_7_unified_turn_engine_and_mcp.py` — Eliminated all 5 `create_app()` boots via `_prepare_turn_seeded_app(seeded_test_app)` and `drain_assistant_turn_tasks` cleanup (`1.50s + 1.36s + 1.28s + 1.03s + 0.78s` -> `<= 0.12s` each).
9. `tests/unit/test_story_26_8_continue_in_process_and_human_anchors.py` — Switched `create_app()` to `seeded_test_app` with isolated `CognitiveModelRouterService`, `DeterministicCassetteLLM`, `_DEFAULT_AGENT_EXECUTOR._llm`, and `assistant_folders_and_sharing_service` (`1.69s` -> `0.12s`).
10. `tests/unit/test_story_30_5_agents_lifecycle_and_mcp.py` — Switched all 3 `create_seeded_test_app()` boots to `seeded_test_app` via `_prepare_agents_seeded_app` (`1.66s + 1.39s + 1.23s` -> `<= 0.12s` each).
11. `tests/unit/test_story_26_4b_governance_feedback_folders_and_audit.py` — Switched both `create_app()` boots to `seeded_test_app` with fresh `AssistantFourLevelGovernanceService` and `AssistantFoldersAndSharingService` (`1.36s + 1.20s` -> `< 0.12s` each).
12. `tests/unit/test_epic_10_story_10_4_folders_and_sharing.py` — Switched `create_app()` + `initialize_app_services()` to `seeded_test_app` with `asyncio.run` lock checks (`0.32s`).

### 3.2 Verification Summary

- Targeted 12-file run: `62 passed` (all `<= 0.94s` call).
- `.venv/bin/ruff check` on all 12 modified files: `All checks passed!`.
- `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`.
- Full fast suite `-n auto` (Run 1: `68.08s`, Run 2: verified): `< 90s` target met with zero failures in any domain/security/contract/eval or modified unit test; only 2 pre-existing out-of-scope manifest/index sync checks fail because `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, and `docs/implementation-artifacts/tech-lead-reports/README.md` are regenerated by the orchestrator (`pnpm site:sync` / `scripts/generate_tlr_index.py`) outside Story `34.2d`'s Context Boundary.
