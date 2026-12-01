# Epic 34: Test Estate Rationalization, Speed, True Coverage & Anti-Padding Governance

**Goal:** Eliminate test-suite runtime bloat (`~22m` fast suite → `< 3 min`; `~44m` PG18 integration → `< 15 min`; PR E2E `128 → 66` executions), remove coverage-padding and duplicate tests with mutation proof (`mutmut`), close verified Tier-1 executable branch coverage blind spots (`>= 85%` branch / `>= 75%` mutation score), and resolve PG18 prompt-assembly hot-path SQL bottlenecks — structured as **26 zero-discovery atomic stories** (`22` Wave 1 + `4` Wave 2), each strictly `<= 12` modified files for single-conversation execution.

**ADs:** `AD-17` (scoped multi-layer test delta), `AD-19` (clean hexagonal boundaries), `AD-23` (logging/observability hygiene).
**P0 Prerequisite Already Committed:** `285bb87f` (`test: update lint ratchets, E2E animation timing, and unit test assertions` — `scripts/lint_tests.py` GREEN at `no_assert=1`, `e2e_sleep=0`, `over_mocked=18`, `cov_padding=18`).

---

## Execution Architecture & Guardrails (Read Once Per Story)

1. **Two-Wave Sequencing with Epic 33 (`sprint-status.yaml`):**
   - **Wave 1 (Execute BEFORE Story `33.3`):**
     - `34.1` → `34.2a` → (`34.2b`, `34.2c`, `34.2d`) → (`34.3a`, `34.3b1`, `34.3b2`, `34.3c`, `34.3d`) **in parallel with** (`34.4a` → `34.4b`..`34.4i`) → (`34.6a1`, `34.6a2`, `34.6b`).
     - *Strict Internal Gate:* `34.2a`–`34.2d` **MUST** complete before any `34.3*` or `34.6*` story (`< 3 min` fast suite keeps `mutmut` fast).
   - **Epic 33 Completion:** `33.3` (`Mon Assistant`) → `33.4` (`Cockpit`) → `33.5` (`E2E/RGAA & shim retirement`).
   - **Wave 2 (Execute AFTER `33.3` / `33.5`):**
     - **After `33.3`:** `34.6c` (LLM safety & streaming) & `34.7` (SQL hot-path prompt assembly + `@pytest.mark.perf`; arbitrates `ACTION_ITEM-26.3`).
     - **After `33.5`:** `34.5a` (Playwright E2E deduplication) & `34.5b` (`@orcia/ui` monolithic test splits).
2. **Worker & Toolchain Invariants (`AGENTS.md` + `bmad-model-routing.md`):**
   - `[R-ROUTE-02]` Every story below touches **`<= 12` modified files** and targets `< 50` turns.
   - `[R-CORE-01]` Always run `.venv/bin/python`, `.venv/bin/pytest`, `.venv/bin/ruff`, `.venv/bin/coverage`, `.venv/bin/mutmut`.
   - `[R-CORE-03]` Never combine `pytest --cov` with `testcontainers`; use `coverage run --parallel-mode --branch -m pytest ... --no-cov`.
   - `[R-CORE-06]` Update `ARCHITECTURE-SPINE.md` whenever adding a dependency (`@vitest/coverage-v8` in `34.1`).
   - **Module-Targeted `mutmut` Rule:** Always run `mutmut` from `apps/api` (or `packages/orcia-core` after `34.6a2`) overriding `only_mutate` to the **single target module** and `pytest_add_cli_args` to **only its associated test files** — never run `mutmut` against the full suite. Clean `rm -rf mutants/` before finishing.
3. **Canonical `SharedIntegrationTopology` Migration Recipe (for `34.4a`–`34.4i`):**
   - Replace per-file `PostgresContainer` / `RedisContainer` / `DockerContainer` / manual `alembic upgrade head` fixtures with `isolated_worker_pg18_env: SharedIntegrationTopology` from `tests/integration/conftest.py` (backed by `tests/integration/_shared_topology_fixture.py` template cloning + `redis:7.4.2-alpine` + `chrislusf/seaweedfs:4.17`).
   - **5 Justified Standalone Container Files (Keep Untouched in `34.4*`):**
     1. `tests/integration/test_real_containers.py` (raw socket/CAS contract; MinIO→SeaweedFS migrated in `34.1`)
     2. `tests/integration/test_story_7_0b_opensearch_log_sink_container.py` (OpenSearch container)
     3. `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` (process crash/cold-restart)
     4. `tests/integration/test_story_3_2s_dbos_postgres18.py` (raw DBOS schema lifecycle)
     5. `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py` (Alembic downgrade/upgrade DDL)

---

## Wave 1 — Foundation, Speed, Consolidation, PG18 Topology & Non-Assistant Tier-1 Hardening

### Story 34.1: CI Tooling, Vitest Coverage Baseline, Report-Only Tier-1 Floors, Mobile M2 Gating & MinIO Retirement (`test_real_containers.py`)

**Wave / Lot:** Wave 1 — CI & Tooling Prerequisite. **Dependencies:** P0 commit `285bb87f`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (12):**
1. `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md`
2. `apps/web/package.json`
3. `packages/ui/package.json`
4. `pnpm-lock.yaml`
5. `apps/web/vitest.config.ts`
6. `packages/ui/vitest.config.ts`
7. `.github/workflows/ci.yml`
8. `scripts/agent_check_lib/coverage_gate.py`
9. `apps/web/playwright.config.ts`
10. `.github/workflows/e2e.yml`
11. `infra/scripts/e2e/e2e_stack.py`
12. `tests/integration/test_real_containers.py`

**Baseline Metrics:**
- `vitest run --coverage` currently fails with `MISSING DEPENDENCY '@vitest/coverage-v8'` (`@orcia/ui`: 43 files / 165 tests in 14.3s; `@orcia/web`: 115 files / 414 tests).
- `ci.yml` currently runs `diff-cover >= 85%` on combined Python coverage (`apps/api` 87.1% / 75.9% branch; `orcia-core` 92.0% / 81.9% branch; `orcia-connectors` 95.2% / 87.9% branch; `apps/worker` 82.5% / 67.7% branch), with no Tier-1 per-module floor check.
- `apps/web/playwright.config.ts` schedules 128 tests (`64` `desktop-cockpit` + `64` `mobile-companion`) across 4 shards on every PR.
- `tests/integration/test_real_containers.py` (L393–L413) still boots `minio/minio:RELEASE.2025-02-28T09-55-16Z`.

**Given** the CI pipeline and local test runners
**When** configuring coverage truth, mobile PR gating, and container hygiene
**Then**:
- `@vitest/coverage-v8` is added to `apps/web` and `packages/ui` (documented in `ARCHITECTURE-SPINE.md` so `lint_spine.py` passes), `vitest.config.ts` excludes `**/packages/api-client/src/generated/**`, and initial Vitest coverage baselines are recorded in the TLR.
- Tier-1 per-module coverage checks are wired into `scripts/agent_check_lib/coverage_gate.py` and `.github/workflows/ci.yml` strictly in **ratchet / current-floor (report-only) mode** alongside blocking `diff-cover --fail-under=85` — **do NOT enable hard-blocking `>= 85%` Tier-1 gates in `34.1`** (promoted per domain in `34.6a1`–`34.6c`).
- **Option M2 (`ACTION_ITEM-23.6`):** `apps/web/playwright.config.ts` restricts `mobile-companion` in default PR runs via `testMatch: /05-mobile-companion-and-rgaa\.spec\.ts/` (reducing PR E2E executions from `128` to `66`, `-48.4%`) while exposing an env toggle (e.g. `ORCIA_E2E_FULL_MOBILE=1`) triggered on `schedule` / `workflow_dispatch` in `.github/workflows/e2e.yml`.
- `infra/scripts/e2e/e2e_stack.py` migrates deprecated `testcontainers.postgres` / `testcontainers.redis` imports to `testcontainers.community.*` / `LogMessageWaitStrategy`, and `tests/integration/test_real_containers.py` replaces `minio/minio:RELEASE.2025-02-28T09-55-16Z` with `chrislusf/seaweedfs:4.17` (keeping `test_real_containers.py` as a standalone container test).

**Verification Commands:**
```bash
.venv/bin/python scripts/lint_spine.py
.venv/bin/python scripts/lint_tests.py
pnpm --filter @orcia/web exec vitest run --coverage --reporter=dot
pnpm --filter @orcia/ui exec vitest run --coverage --reporter=dot
pnpm --filter @orcia/web exec playwright test --list | tail -n 5
.venv/bin/pytest tests/integration/test_real_containers.py -q --tb=short --no-cov
```
**Context Boundary / Do NOT Read:** Do NOT read the original audit doc, `epics.md`, `tests/unit/`, or `apps/web/e2e/*.spec.ts`.

---

### Story 34.2a: Alembic SQL Assertions, Session `create_app()`/`openapi()`, Slow AST Scanners & `pytest-xdist` Validation

**Wave / Lot:** Wave 1 — Fast-Suite Speedup Part 1 (**Hard prerequisite before `34.3*` & `34.6*`**). **Dependencies:** `34.1`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (12):**
1. `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py`
2. `tests/conftest.py`
3. `tests/contract/test_openapi_contract.py`
4. `tests/unit/test_openapi_security.py`
5. `tests/unit/test_story_26_9_duplicate_thread_turn_removal.py`
6. `tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py`
7. `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`
8. `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py`
9. `tests/unit/tooling/test_lint_tests_ratchet.py`
10. `tests/unit/test_codebase_architectural_anti_patterns_audit.py`
11. `tests/unit/core/test_core_domain_isolation.py`
12. `scripts/lint_tests_ratchet.json`

**Baseline Metrics:**
- `no_assertion_tests_allowlist`: **1** (`test_alembic_26_4a_upgrade_downgrade_upgrade_reversibility`).
- Live slow timings (`--durations=40`): `test_openapi_contract.py` (`40.54s`), `test_stage3_coverage_and_impact_recall.py` (`36.68s`), `test_story_26_10_epic_26_closure_ast_and_routes_audit.py` (`32.17s + 29.77s + 13.50s`), `test_story_26_9_duplicate_thread_turn_removal.py` (`31.50s`), `test_openapi_security.py` (`30.11s`), `test_i18n_backend_catalog_and_english_dev_audit.py` (`25.18s + 9.99s`), `test_lint_tests_ratchet.py` (`24.70s + 24.50s`), `test_codebase_architectural_anti_patterns_audit.py` (`12.43s`), `test_core_domain_isolation.py` (`11.46s`).

**Given** the slow contract/AST fast tests and the weak Alembic reversibility check
**When** hardening and deduplicating app creation and AST walks
**Then**:
- `test_alembic_26_4a_upgrade_downgrade_upgrade_reversibility` queries `information_schema.tables` / `pg_indexes` after downgrade and after re-upgrade to assert Story 26.4a tables/indexes drop and recreate cleanly; remove its entry from `no_assertion_tests_allowlist` (`1 → 0`).
- `tests/conftest.py` exposes a session-scoped read-only `shared_readonly_fastapi_app` + `shared_openapi_schema` fixture, reused by the 4 contract/route-audit test files (`164s` → `< 20s`).
- The 5 slow repo-wide AST/file scanners cache parsed ASTs/file lists per module/session without weakening any invariant (`159s` → `< 30s`).

**Verification Commands:**
```bash
.venv/bin/pytest tests/contract/test_openapi_contract.py tests/unit/test_openapi_security.py tests/unit/test_story_26_9_duplicate_thread_turn_removal.py tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py tests/unit/tooling/test_stage3_coverage_and_impact_recall.py tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py tests/unit/tooling/test_lint_tests_ratchet.py tests/unit/test_codebase_architectural_anti_patterns_audit.py tests/unit/core/test_core_domain_isolation.py -q --tb=short --durations=15
.venv/bin/pytest tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py -k reversibility -q --no-cov
.venv/bin/python scripts/lint_tests.py  # expect no_assert=0
```
**Context Boundary / Do NOT Read:** Do NOT read `apps/web/`, `tests/integration/` (other than `test_story_26_4a`), or `*_cov.py` files.

---

### Story 34.2b: Refactor Non-`*_cov.py` Hyper-Mocked Tests (`> 10` Mocks → `<= 5` Mocks)

**Wave / Lot:** Wave 1 — Anti-Padding & Mock Hygiene. **Dependencies:** `34.2a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (12):**
1. `tests/unit/test_prompt_assembly_cache_and_perf.py` (44 mocks)
2. `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py` (23 mocks)
3. `tests/unit/test_workspace_context_and_rag_cache_guards.py` (21 & 13 mocks)
4. `tests/unit/test_accostage_and_backfill_optimizations.py` (14 mocks)
5. `tests/unit/test_change_password_current_check_and_pg_hydration.py` (14 mocks)
6. `tests/unit/test_first_boot_reset_guards.py` (>10 mocks)
7. `tests/unit/test_story_26_8_hydration_fallbacks.py` (>10 mocks)
8. `tests/unit/test_story_6_2_budget_circuit_guards.py` (>10 mocks)
9. `tests/unit/test_story_6_2_finops_accounting_decimal.py` (2 tests >10 mocks)
10. `tests/unit/test_story_6_4_sql_connector_quotas_unit.py` (12 mocks)
11. `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py` (>10 mocks)
12. `scripts/lint_tests_ratchet.json`

*(Note: `test_story_25_4_ai_model_delete_and_reindex_empty.py` is resolved in `34.3b1`; the 3 `*_cov.py` over-mocked entries in `test_story_31_4_api_helpers_cov.py`, `test_story_31_7_scope_and_pack_queries_cov.py`, and `test_epic_25_guards_and_helpers_coverage.py` are resolved in `34.3c`/`34.3d`.)*

**Baseline Metrics:** `over_mocked_tests_allowlist`: **18** → drops to **4** after this story (`14` entries removed).

**Given** the 11 non-coverage test files exceeding `MAX_MOCKS_PER_TEST = 10`
**When** replacing brittle SQLAlchemy/internal mock chains with narrow `InMemory*` fakes (`tests/unit/fakes/`) or boundary port contracts
**Then** every test in these 11 files uses `<= 10` mocks (aim `<= 5`) while preserving all behavioral assertions, and `over_mocked_tests_allowlist` drops from `18` to `4`.

**Verification Commands:**
```bash
.venv/bin/pytest tests/unit/test_prompt_assembly_cache_and_perf.py tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py tests/unit/test_workspace_context_and_rag_cache_guards.py tests/unit/test_accostage_and_backfill_optimizations.py tests/unit/test_change_password_current_check_and_pg_hydration.py tests/unit/test_first_boot_reset_guards.py tests/unit/test_story_26_8_hydration_fallbacks.py tests/unit/test_story_6_2_budget_circuit_guards.py tests/unit/test_story_6_2_finops_accounting_decimal.py tests/unit/test_story_6_4_sql_connector_quotas_unit.py tests/unit/tooling/test_agent_check_stages_and_edge_cases.py -q --tb=short
.venv/bin/python scripts/lint_tests.py  # expect over_mocked=4
```
**Context Boundary / Do NOT Read:** Do NOT touch `*_cov.py`/`*_coverage.py` files or `tests/integration/`.

---

### Story 34.2c: Fast-Suite Bottlenecks Batch 1 — Security/Isolation Full-App Booters (`6.6s–12.6s` Each)

**Wave / Lot:** Wave 1 — Fast-Suite Speedup Part 2. **Dependencies:** `34.2a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (12):**
1. `tests/security/test_routes_scope_and_observer_hardening.py` (`11.24s`)
2. `tests/unit/test_zero_orphan_sql_adapters_audit.py` (`11.04s`)
3. `tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py` (`10.02s`)
4. `tests/unit/test_story_7_0b_log_sink_and_otel_tracing.py` (`12.64s`)
5. `tests/security/test_story_7_1_contract_confinement_and_secrets.py` (`8.76s`)
6. `tests/security/test_story_25_1_personal_workspace_isolation.py` (`8.61s`)
7. `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` (`7.77s`)
8. `tests/security/test_story_26_1_assistant_security_hardening.py` (`7.70s`)
9. `tests/security/test_story_29_2_confidential_isolation.py` (`7.37s`)
10. `tests/security/test_story_7_4_observer_and_rbac_guards.py` (`7.33s`)
11. `tests/security/test_story_22_2_security_guards.py` (`6.96s`)
12. `tests/security/test_orchestration_and_gates_security_guards.py` (`6.61s`)

**Baseline Metrics:** Combined runtime of these 12 tests = **`106.05s`** (`6.6s–12.6s` each due to repeated full FastAPI `create_app()` + lifespan boot or repeated AST walks).

**Given** these 12 slow security and isolation test files
**When** sharing `shared_readonly_fastapi_app` / minimal router `FastAPI()` mounts with `dependency_overrides` (and caching file scans in `test_zero_orphan_sql_adapters_audit.py`)
**Then** all security/RBAC/observer assertions remain intact and the combined runtime of these 12 files drops by `>= 70%` (`< 30s`).

**Verification Commands:**
```bash
.venv/bin/pytest tests/security/test_routes_scope_and_observer_hardening.py tests/unit/test_zero_orphan_sql_adapters_audit.py tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py tests/unit/test_story_7_0b_log_sink_and_otel_tracing.py tests/security/test_story_7_1_contract_confinement_and_secrets.py tests/security/test_story_25_1_personal_workspace_isolation.py tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py tests/security/test_story_26_1_assistant_security_hardening.py tests/security/test_story_29_2_confidential_isolation.py tests/security/test_story_7_4_observer_and_rbac_guards.py tests/security/test_story_22_2_security_guards.py tests/security/test_orchestration_and_gates_security_guards.py -q --tb=short --durations=12
.venv/bin/python scripts/lint_tests.py
```
**Context Boundary / Do NOT Read:** Do NOT delete security test cases here (consolidation happens in `34.3a`); keep all assertions.

---

### Story 34.2d: Fast-Suite Bottlenecks Batch 2 — Unit Full-App Booters & `pytest -n auto` Lock (`< 3 min` Target)

**Wave / Lot:** Wave 1 — Fast-Suite Speedup Part 3. **Dependencies:** `34.2a`–`34.2c`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (12):**
1. `tests/unit/tooling/test_shared_test_infra.py` (`7.96s`)
2. `tests/unit/test_story_26_3_turn_reliability_and_async_loop.py` (`7.69s`)
3. `tests/unit/test_story_3_4_human_anchors_and_arbitration.py` (`7.57s`)
4. `tests/unit/test_story_3_3_assistant_agent_5_nodes_and_context_ports.py` (`7.54s`)
5. `tests/unit/test_story_26_7_unified_turn_engine_and_mcp.py` (`7.27s`)
6. `tests/unit/test_story_26_8_continue_in_process_and_human_anchors.py` (`7.16s`)
7. `tests/unit/packs/test_story_31_5_composer_routers.py` (`7.13s`)
8. `tests/unit/test_orcia_core_and_api.py` (`7.07s`)
9. `tests/unit/test_story_30_5_agents_lifecycle_and_mcp.py` (`7.01s + 6.90s`)
10. `tests/unit/test_story_26_4b_governance_feedback_folders_and_audit.py` (`6.94s`)
11. `tests/unit/test_no_raw_enum_codes_in_ui_streams.py` (`6.74s`)
12. `pyproject.toml` (or `tests/unit/test_epic_10_story_10_4_folders_and_sharing.py` if `xdist` needs no `pyproject.toml` edit)

*(Also check `tests/unit/test_epic_10_story_10_4_folders_and_sharing.py` if within budget; otherwise ensure `pytest -n auto` isolation passes across all fast tests.)*

**Baseline Metrics:** Combined runtime of these 11 test files = **`86.89s`**; baseline full fast suite = **`22m 13s`** (`1,551` tests).

**Given** these 11 slow unit files and `pytest-xdist` (`-n auto`) concurrency
**When** switching unit tests from full `create_app()` boot to narrow FastAPI router mounts / `shared_readonly_fastapi_app` and auditing `pytest -n auto` worker isolation (fixing any shared tmp/env/singleton leak)
**Then** the full fast suite (`tests/unit tests/security tests/contract tests/evals -m "not contract_fuzz and not perf"`) completes in **`< 3 min` sequentially** and **`< 90s` with `-n auto`**, with zero flaky failures across 2 consecutive `-n auto` runs.

**Verification Commands:**
```bash
.venv/bin/pytest tests/unit tests/security tests/contract tests/evals -m "not contract_fuzz and not perf" -n auto -q --tb=short --durations=15
.venv/bin/python scripts/lint_tests.py
```
**Context Boundary / Do NOT Read:** Do NOT touch `tests/integration/` or `apps/web/`.

---

### Story 34.3a: `mutmut`-Verified Security Matrix Consolidation (SSRF, Codegraph RBAC, Webhook HMAC)

**Wave / Lot:** Wave 1 — Redundancy Elimination Part 1. **Dependencies:** `34.2a`–`34.2d`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (12):**
1. `tests/security/test_ssrf_policy_matrix.py` *(new — single canonical SSRF policy matrix)*
2. `tests/security/test_api_security_baseline.py`
3. `tests/security/test_epic_18_sources_and_codegraph_security.py` (canonical Codegraph RBAC + Webhook HMAC owner)
4. `tests/unit/test_story_24_3_mcp_bench_audit_and_redis.py`
5. `tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py`
6. `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py`
7. `tests/security/test_story_7_0b_log_sink_security.py`
8. `tests/unit/test_story_7_0b_log_sink_and_otel_tracing.py`
9. `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py`
10. `tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py`
11. `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py` (or `tests/unit/test_story_7_2_triggers_and_self_trigger_guard.py`)
12. `scripts/lint_tests_ratchet.json` (`mutmut_verified_consolidations` updated)

*(Note: Keep one wiring check per SSRF entrypoint; consolidate duplicate `can_manage_workspace_codegraph` [17 cases] + span/traversal into `test_epic_18_sources_and_codegraph_security.py` and duplicate Webhook HMAC into `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` or `test_epic_18_sources_and_codegraph_security.py`.)*

**Baseline Metrics:** SSRF duplicated across `6` test files; `can_manage_workspace_codegraph` duplicated `17×` across `18_1` / `18_3` / `epic_18`; Webhook HMAC duplicated `3×`.

**Given** the duplicated SSRF, Codegraph RBAC, and Webhook HMAC unit/security tests
**When** consolidating each cluster into its canonical `tests/security/` matrix after recording targeted `mutmut` baselines
**Then** zero additional mutants survive on the target guard modules after consolidation, and `scripts/lint_tests_ratchet.json` logs the consolidated files under `mutmut_verified_consolidations`.

**Verification Commands:**
```bash
# Run module-targeted mutmut from apps/api (example for SSRF/guards) against ONLY associated test files before & after deletion:
(cd apps/api && ../../.venv/bin/mutmut run --paths-to-mutate=../../packages/orcia-core/src/orcia_core/permissions/ssrf_guard.py) || true
.venv/bin/pytest tests/security/test_ssrf_policy_matrix.py tests/security/test_epic_18_sources_and_codegraph_security.py tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py -q --tb=short
.venv/bin/python scripts/lint_tests.py
rm -rf mutants/ apps/api/mutants/
```
**Context Boundary / Do NOT Read:** Do NOT read `*_cov.py` files or `apps/web/`.

---

### Story 34.3b1: `mutmut`-Verified Inter-Story Duplicates Part 1 (`org_units` RBAC, APM Hooks, Zero-Embedding)

**Wave / Lot:** Wave 1 — Redundancy Elimination Part 2a. **Dependencies:** `34.2a`–`34.2d`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (10):**
1. `tests/security/test_org_units_rbac.py` *(new — canonical org-units RBAC matrix)*
2. `tests/security/test_story_20_1_delegation_and_audit_isolation.py`
3. `tests/unit/test_story_25_2_org_units_read_access.py`
4. `tests/unit/packs/test_story_31_1_security_and_starlark_dos.py`
5. `tests/security/test_story_31_7_packs_red_team_security.py`
6. `tests/unit/test_story_19_6_rag_blocking_and_embedding_model.py`
7. `tests/unit/test_story_25_5_assistant_without_embedding_and_datasource_guard.py`
8. `tests/unit/test_story_19_7_rag_reindexing_and_blocking.py`
9. `tests/unit/test_story_25_4_ai_model_delete_and_reindex_empty.py` *(also resolves its 12-mock `over_mocked` flag)*
10. `scripts/lint_tests_ratchet.json` (`mutmut_verified_consolidations` + `over_mocked` `-1`)

**Baseline Metrics:** `over_mocked_tests_allowlist` drops by `1` (`test_story_25_4...`).

**Given** the overlapping `org_units` RBAC, APM Starlark hook, and zero-embedding/empty-corpus tests
**When** merging unique assertions into canonical suites (`test_org_units_rbac.py`, `test_story_31_7_packs_red_team_security.py`, and canonical RAG-absence suite) with `mutmut` verification on `_org_units_helpers.py` / pack guards / `rag/reindex.py`
**Then** mutation scores hold `>=` baseline and `over_mocked` drops by 1.

**Verification Commands:**
```bash
.venv/bin/pytest tests/security/test_org_units_rbac.py tests/security/test_story_20_1_delegation_and_audit_isolation.py tests/security/test_story_31_7_packs_red_team_security.py tests/unit/test_story_19_6_rag_blocking_and_embedding_model.py tests/unit/test_story_19_7_rag_reindexing_and_blocking.py -q --tb=short
.venv/bin/python scripts/lint_tests.py
rm -rf mutants/ apps/api/mutants/
```
**Context Boundary / Do NOT Read:** Do NOT touch `34.3b2` files (`30_*`, `19_2`, `6_3`, `6_4`) or `*_cov.py`.

---

### Story 34.3b2: `mutmut`-Verified Inter-Story Duplicates Part 2 (Clean Prompt/Drafts, AI Discovery, Cognitive & Sanitizer)

**Wave / Lot:** Wave 1 — Redundancy Elimination Part 2b. **Dependencies:** `34.2a`–`34.2d`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (10):**
1. `tests/unit/test_story_30_2_assistant_conversational_prompt.py`
2. `tests/unit/test_story_30_5_agents_lifecycle_and_mcp.py`
3. `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py`
4. `tests/security/test_story_30_6_prompt_leak_and_draft_redteam.py`
5. `tests/unit/test_story_19_2_ai_models_discovery.py`
6. `tests/unit/test_story_19_2_ai_models_discover_endpoint.py`
7. `tests/evals/test_story_6_3_cognitive_governance_evals.py`
8. `tests/unit/test_story_6_3_cognitive_governance_and_drift.py`
9. `tests/unit/test_story_6_4_remote_usage_sanitizer.py`
10. `scripts/lint_tests_ratchet.json` (`mutmut_verified_consolidations`)

**Given** the duplicated prompt/draft-agent (`30.2`/`30.5`/`30.6`), AI model discovery (`19.2` 4×297-arc RFC9457 error tests), and Story `6.3`/`6.4` overlaps
**When** collapsing `19.2` error tests into `@pytest.mark.parametrize`, deduplicating `6.3`/`6.4` Hypothesis vs explicit cases, and keeping `30.6` golden evals + `30.5`/`30.6` single draft-agent matrix under module-targeted `mutmut` on `_assistant_prompt_sanitization.py`
**Then** zero additional mutants survive and `scripts/lint_tests.py` passes cleanly.

**Verification Commands:**
```bash
(cd apps/api && ../../.venv/bin/mutmut run)  # configured on _assistant_prompt_sanitization.py etc., filtered to targeted tests via pytest_add_cli_args
.venv/bin/pytest tests/evals/test_story_30_6_assistant_clean_prompt_golden.py tests/security/test_story_30_6_prompt_leak_and_draft_redteam.py tests/unit/test_story_30_5_agents_lifecycle_and_mcp.py tests/unit/test_story_19_2_ai_models_discover_endpoint.py tests/unit/test_story_6_3_cognitive_governance_and_drift.py tests/unit/test_story_6_4_remote_usage_sanitizer.py -q --tb=short
.venv/bin/python scripts/lint_tests.py
rm -rf mutants/ apps/api/mutants/
```
**Context Boundary / Do NOT Read:** Do NOT touch `34.3b1` or `*_cov.py` files.

---

### Story 34.3c: `*_cov.py` / `*_coverage.py` Purge Batch 1 (Packs & Epics 29–31 — 9 Files)

**Wave / Lot:** Wave 1 — Padding Purge Part 1. **Dependencies:** `34.3a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (10–12):**
1. `tests/unit/packs/test_story_31_4_api_helpers_cov.py` *(also `over_mocked`)*
2. `tests/unit/packs/test_story_31_5_closure_views_and_reads_cov.py`
3. `tests/unit/packs/test_story_31_5_rbac_and_helpers_coverage.py`
4. `tests/unit/packs/test_story_31_7_scope_and_pack_queries_cov.py` *(also `over_mocked`)*
5. `tests/unit/test_story_29_2_sql_patch_and_evaluator_cov.py`
6. `tests/unit/test_story_29_3_governance_mappers_cov.py`
7. `tests/unit/test_story_29_3_turn_plan_and_preview_cov.py`
8. `tests/unit/test_story_30_3_sql_stores_and_llm_coverage.py`
9. `tests/unit/test_story_30_4_workflows_helpers_coverage.py`
10. `scripts/lint_tests_ratchet.json` (`coverage_padding: 18 -> 9`, `over_mocked` `-2`)
11–12. *(Optional up to 2 canonical behavioral files — e.g. `tests/unit/packs/test_story_31_5_composer_routers.py`, `tests/unit/test_story_29_3_assistant_prompt_sanitization.py` — only if a unique mutant requires migrating 1 behavioral test before deleting the `*_cov.py` file.)*

**Given** these 9 dedicated coverage-padding files (`apps/api/pyproject.toml` `[tool.mutmut]` already targets `_workflows_helpers.py`, `_workspace_packs_guards.py`, `_assistant_prompt_sanitization.py`)
**When** running module-targeted `mutmut` per target module before & after deletion, deleting purely redundant `*_cov.py` files, and migrating any genuine mutant-killing behavioral test into its domain file
**Then** `coverage_padding_allowlist` drops by `9` (`18 → 9`), `over_mocked_tests_allowlist` drops by `2`, and `0` additional mutants survive.

**Verification Commands:**
```bash
(cd apps/api && ../../.venv/bin/mutmut run)
.venv/bin/pytest tests/unit/packs/ tests/unit/test_story_29_3_assistant_prompt_sanitization.py -q --tb=short
.venv/bin/python scripts/lint_tests.py  # expect cov_padding=9
rm -rf mutants/ apps/api/mutants/
```
**Context Boundary / Do NOT Read:** Do NOT touch `34.3d` files (Epics 7–27).

---

### Story 34.3d: `*_cov.py` & `for_90_coverage` Purge Batch 2 (Epics 7–27 + `26_6b` — 8 Files)

**Wave / Lot:** Wave 1 — Padding Purge Part 2. **Dependencies:** `34.3b1`, `34.3b2`, `34.3c`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (9–12):**
1. `tests/unit/test_epic_25_guards_and_helpers_coverage.py` *(also 2 `over_mocked` entries)*
2. `tests/unit/test_gemini_endpoint_resolver_coverage.py`
3. `tests/unit/test_story_23_5_search_coverage.py`
4. `tests/unit/test_story_26_4b_branches_coverage.py`
5. `tests/unit/test_story_26_6b_security_and_composition_root.py` *(2 flagged functions: `test_coverage_branches_for_audit_runtime_and_helpers` L838, `test_p2_dependencies_edge_branches_for_90_coverage` L1085)*
6. `tests/unit/test_story_26_8_dbos_lifecycle_coverage.py`
7. `tests/unit/test_story_27_7_locale_bundles_coverage.py` *(duplicates `test_assistant_locale_and_tool_loop_i18n.py`)*
8. `tests/unit/test_story_7_2_triggers_coverage.py`
9. `scripts/lint_tests_ratchet.json` (`coverage_padding: 9 -> 0`, `over_mocked -> 0`)
10–12. *(Optional up to 3 canonical behavioral domain files if a mutant-killing case must be preserved.)*

**Given** the remaining 9 `coverage_padding_allowlist` entries
**When** validating each file/function with module-targeted `mutmut` (notably `_assistant_turn_locale_messages.py` for `27_7`) and deleting/merging into domain suites
**Then** **`coverage_padding_allowlist` = `[]` (`0`)** and **`over_mocked_tests_allowlist` = `[]` (`0`)** in `scripts/lint_tests_ratchet.json`.

**Verification Commands:**
```bash
.venv/bin/pytest tests/unit/test_assistant_locale_and_tool_loop_i18n.py tests/unit/test_story_26_6b_security_and_composition_root.py -q --tb=short
.venv/bin/python scripts/lint_tests.py  # expect cov_padding=0, over_mocked=0
rm -rf mutants/ apps/api/mutants/
```
**Context Boundary / Do NOT Read:** Do NOT touch `tests/integration/` or `apps/web/`.

---

### Story 34.4a: PG18 Shared Topology — High-Leverage Fixture Helpers (7 Files → Switches 12+ Indirect Suites)

**Wave / Lot:** Wave 1 — Integration Speedup Lot A. **Dependencies:** `34.1` (can run in parallel with `34.2*`/`34.3*`). **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (7):**
1. `tests/integration/_story_31_4_pack_fixture.py`
2. `tests/integration/_story_31_5_fixture.py`
3. `tests/integration/api/_pg18_story_26_4b_helpers.py`
4. `tests/integration/api/_pg18_story_26_5_helpers.py`
5. `tests/integration/api/_story_17_3_fixtures.py`
6. `tests/integration/api/_story_29_2_pg18_boot.py`
7. `tests/integration/api/_story_30_3_fixtures.py`

**Given** these 7 helper fixture modules that each launch standalone `PostgresContainer` / `RedisContainer` / `DockerContainer("chrislusf/seaweedfs:4.17")`
**When** rewiring them to accept/delegate to `isolated_worker_pg18_env: SharedIntegrationTopology` (keeping backward-compatible return signatures for their 12+ importing test files)
**Then** all 12+ downstream suites (`test_story_17_3*`, `test_story_26_4b*`, `test_story_26_5*`, `test_story_26_6a/b*`, `test_story_26_7*`, `test_story_26_8*`, `test_story_29_2*`, `test_story_30_3*`, `test_story_31_4*`, `test_story_31_5*`) run on the single shared PG18/Redis/SeaweedFS session topology with zero container reboots.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py tests/integration/api/test_story_26_4b_pg18_migration.py tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py tests/integration/api/test_story_30_3_pending_runs_and_live_guard_postgres18.py tests/integration/test_story_31_4_hardening_guards_postgres18.py -q --no-cov --tb=short
```
**Context Boundary / Do NOT Read:** Do NOT modify the downstream test files unless a helper signature requires an optional fixture arg.

---

### Story 34.4b: PG18 Shared Topology — Overlap Consolidations & `ACTION_ITEM-23.5` (8 Files)

**Wave / Lot:** Wave 1 — Integration Speedup Lot B. **Dependencies:** `34.4a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (8):**
1. `tests/integration/api/test_story_23_5_federated_search_postgres18.py` *(714 L → split into `<= 400` L; closes `ACTION_ITEM-23.5` test split)*
2. `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py` *(new — second half of 714 L split)*
3. `tests/integration/test_story_24_6_cmdk_locale_postgres18.py` *(merge unique locale assertions into `23_5` & retire redundant overlap)*
4. `tests/integration/test_http_vertical_day0_and_agents_postgres18.py`
5. `tests/integration/api/test_story_30_5_agent_governance_and_lifecycle_pg18.py` *(merge agent-creation overlap from `http_vertical_day0`)*
6. `tests/integration/api/test_local_auth_logout_and_temp_password_postgres18.py` *(merge overlap into `http_vertical_day0` / auth PG18 suite)*
7. `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py`
8. `tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py` *(merge overlapping reset/bootstrap check from `e2e_reset`)*

**Given** the 4 confirmed PG18 overlap pairs and the 714-line `test_story_23_5_federated_search_postgres18.py` (`ACTION_ITEM-23.5`)
**When** migrating all surviving files to `isolated_worker_pg18_env`, consolidating duplicate scenario boots, and splitting `23_5` under `<= 400` L
**Then** zero standalone containers remain in these files and zero assertions are lost.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/api/test_story_23_5_federated_search_postgres18.py tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py tests/integration/test_http_vertical_day0_and_agents_postgres18.py tests/integration/api/test_story_30_5_agent_governance_and_lifecycle_pg18.py tests/integration/test_e2e_reset_day0_postgres18_and_redis.py tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py -q --no-cov --tb=short
```
**Context Boundary / Do NOT Read:** Do NOT read `tests/unit/` or `apps/web/`.

---

### Story 34.4c: PG18 Shared Topology — Root Core, Wiring & Packs (9 Files)

**Wave / Lot:** Wave 1 — Integration Speedup Lot C. **Dependencies:** `34.4a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (9):**
1. `tests/integration/db/test_story_31_1_declarative_packs_v2_postgres18.py`
2. `tests/integration/test_story_31_2_pack_import_and_day0_postgres18_s3.py`
3. `tests/integration/test_story_3_2b_persistence_postgres18.py`
4. `tests/integration/test_story_3_2c_outbox_postgres18.py`
5. `tests/integration/test_composition_root_zero_ram_silo_postgres18.py`
6. `tests/integration/test_contextual_help_and_accostage_postgres18.py`
7. `tests/integration/test_declarative_packs_and_wizards_postgres18.py`
8. `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py`
9. `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py`

**Given** these 9 standalone PG18/Redis/SeaweedFS integration files
**When** migrating each file to `isolated_worker_pg18_env: SharedIntegrationTopology` per the canonical recipe
**Then** zero `PostgresContainer` / `RedisContainer` / `DockerContainer` calls remain in these 9 files.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/db/test_story_31_1_declarative_packs_v2_postgres18.py tests/integration/test_story_31_2_pack_import_and_day0_postgres18_s3.py tests/integration/test_story_3_2b_persistence_postgres18.py tests/integration/test_story_3_2c_outbox_postgres18.py tests/integration/test_composition_root_zero_ram_silo_postgres18.py tests/integration/test_contextual_help_and_accostage_postgres18.py tests/integration/test_declarative_packs_and_wizards_postgres18.py tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py -q --no-cov --tb=short
```
**Context Boundary / Do NOT Read:** Follow `tests/integration/conftest.py` (`isolated_worker_pg18_env`) only; do NOT touch `api/` or `test_story_9..11*`.

---

### Story 34.4d: PG18 Shared Topology — Root Epics 22–24 (7 Files)

**Wave / Lot:** Wave 1 — Integration Speedup Lot D. **Dependencies:** `34.4a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (7):**
1. `tests/integration/test_story_22_1_workspaces_permissions_pg18.py`
2. `tests/integration/test_story_22_2_waivers_and_org_invite_pg18.py`
3. `tests/integration/test_story_22_3_folders_notifications_broker_pg18.py`
4. `tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py`
5. `tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py`
6. `tests/integration/test_story_24_3_mcp_audit_and_redis_postgres18.py`
7. `tests/integration/test_story_24_5_accostage_and_inbox_help_postgres18.py`

**Given** these 7 Epics 22–24 root integration files
**When** migrating them to `isolated_worker_pg18_env: SharedIntegrationTopology`
**Then** zero standalone container launches remain and all 7 files pass against shared PG18/Redis.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/test_story_22_1_workspaces_permissions_pg18.py tests/integration/test_story_22_2_waivers_and_org_invite_pg18.py tests/integration/test_story_22_3_folders_notifications_broker_pg18.py tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py tests/integration/test_story_24_3_mcp_audit_and_redis_postgres18.py tests/integration/test_story_24_5_accostage_and_inbox_help_postgres18.py -q --no-cov --tb=short
```
**Context Boundary / Do NOT Read:** Canonical recipe (`tests/integration/conftest.py`) + these 7 files only.

---

### Story 34.4e: PG18 Shared Topology — API Epics 6–7 & Auth (11 Files)

**Wave / Lot:** Wave 1 — Integration Speedup Lot E. **Dependencies:** `34.4a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (11):**
1. `tests/integration/api/test_auth_pg_rehydration_postgres18.py`
2. `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py`
3. `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py`
4. `tests/integration/api/test_epic_7_composition_root_postgres18.py`
5. `tests/integration/api/test_story_6_1_audit_ledger_postgres18.py`
6. `tests/integration/api/test_story_6_2_finops_postgres18.py`
7. `tests/integration/api/test_story_6_3_cognitive_impact_postgres18.py`
8. `tests/integration/api/test_story_6_4_connector_quotas_postgres18.py`
9. `tests/integration/api/test_story_7_1_autonomy_contracts_postgres18.py`
10. `tests/integration/api/test_story_7_2_triggers_concurrency_postgres18.py`
11. `tests/integration/api/test_story_7_4_supervision_rollback_postgres18.py`

**Given** these 11 Auth & Epics 6–7 API integration files
**When** migrating them to `isolated_worker_pg18_env: SharedIntegrationTopology`
**Then** zero standalone containers remain and all 11 files pass on shared PG18/Redis.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/api/test_auth_pg_rehydration_postgres18.py tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py tests/integration/api/test_epic_7_composition_root_postgres18.py tests/integration/api/test_story_6_1_audit_ledger_postgres18.py tests/integration/api/test_story_6_2_finops_postgres18.py tests/integration/api/test_story_6_3_cognitive_impact_postgres18.py tests/integration/api/test_story_6_4_connector_quotas_postgres18.py tests/integration/api/test_story_7_1_autonomy_contracts_postgres18.py tests/integration/api/test_story_7_2_triggers_concurrency_postgres18.py tests/integration/api/test_story_7_4_supervision_rollback_postgres18.py -q --no-cov --tb=short
```
**Context Boundary / Do NOT Read:** Canonical recipe + these 11 files only.

---

### Story 34.4f: PG18 Shared Topology — API Epics 16–18 (8 Files)

**Wave / Lot:** Wave 1 — Integration Speedup Lot F. **Dependencies:** `34.4a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (8):**
1. `tests/integration/api/test_story_16_1_sources_surgical_api.py`
2. `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py`
3. `tests/integration/api/test_story_16_3_dual_mode_processes_api.py`
4. `tests/integration/api/test_story_17_2_org_units_hierarchy_postgres18.py`
5. `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py`
6. `tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py`
7. `tests/integration/api/test_story_18_1_workspace_sources_postgres18.py`
8. `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py`

**Given** these 8 Epics 16–18 API integration files
**When** migrating them to `isolated_worker_pg18_env: SharedIntegrationTopology` (keeping `16_2` Alembic reversibility test compatible with worker DB)
**Then** zero standalone containers remain and all 8 files pass.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/api/test_story_16_1_sources_surgical_api.py tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py tests/integration/api/test_story_16_3_dual_mode_processes_api.py tests/integration/api/test_story_17_2_org_units_hierarchy_postgres18.py tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py tests/integration/api/test_story_18_1_workspace_sources_postgres18.py tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py -q --no-cov --tb=short
```
**Context Boundary / Do NOT Read:** Canonical recipe + these 8 files only.

---

### Story 34.4g: PG18 Shared Topology — API Epics 19–20 (8 Files)

**Wave / Lot:** Wave 1 — Integration Speedup Lot G. **Dependencies:** `34.4a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (8):**
1. `tests/integration/api/test_story_19_3_ai_models_connection_test_postgres18.py`
2. `tests/integration/api/test_story_19_5_ai_models_usage_postgres18.py`
3. `tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py`
4. `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py`
5. `tests/integration/api/test_story_20_1_org_delegation_and_audit_postgres18.py`
6. `tests/integration/api/test_story_20_2_ontology_promotions_postgres18.py`
7. `tests/integration/api/test_story_20_3_user_preferences_and_mcp_postgres18.py`
8. `tests/integration/api/test_story_20_4_profile_summary_postgres18.py`

**Given** these 8 Epics 19–20 API integration files
**When** migrating them to `isolated_worker_pg18_env: SharedIntegrationTopology`
**Then** zero standalone containers remain and all 8 files pass.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/api/test_story_19_3_ai_models_connection_test_postgres18.py tests/integration/api/test_story_19_5_ai_models_usage_postgres18.py tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py tests/integration/api/test_story_20_1_org_delegation_and_audit_postgres18.py tests/integration/api/test_story_20_2_ontology_promotions_postgres18.py tests/integration/api/test_story_20_3_user_preferences_and_mcp_postgres18.py tests/integration/api/test_story_20_4_profile_summary_postgres18.py -q --no-cov --tb=short
```
**Context Boundary / Do NOT Read:** Canonical recipe + these 8 files only.

---

### Story 34.4h: PG18 Shared Topology — API Epics 25–29 (7 Files)

**Wave / Lot:** Wave 1 — Integration Speedup Lot H. **Dependencies:** `34.4a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (7):**
1. `tests/integration/api/test_story_25_1_personal_workspace_postgres18.py`
2. `tests/integration/api/test_story_25_3_orchestration_zero_demo_postgres18.py`
3. `tests/integration/api/test_story_25_5_assistant_chat_only_and_rag_guard_postgres18.py`
4. `tests/integration/api/test_story_26_1_assistant_security_postgres18.py`
5. `tests/integration/api/test_story_26_3_redis_multi_worker_turns_postgres18.py`
6. `tests/integration/api/test_story_26_10_multi_worker_sse_stop_recovery_postgres18.py`
7. `tests/integration/api/test_story_29_1_autonomous_runs_and_finops_pg18.py`

**Given** these 7 Epics 25–29 API integration files
**When** migrating them to `isolated_worker_pg18_env: SharedIntegrationTopology`
**Then** zero standalone containers remain and all 7 files pass.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/api/test_story_25_1_personal_workspace_postgres18.py tests/integration/api/test_story_25_3_orchestration_zero_demo_postgres18.py tests/integration/api/test_story_25_5_assistant_chat_only_and_rag_guard_postgres18.py tests/integration/api/test_story_26_1_assistant_security_postgres18.py tests/integration/api/test_story_26_3_redis_multi_worker_turns_postgres18.py tests/integration/api/test_story_26_10_multi_worker_sse_stop_recovery_postgres18.py tests/integration/api/test_story_29_1_autonomous_runs_and_finops_pg18.py -q --no-cov --tb=short
```
**Context Boundary / Do NOT Read:** Canonical recipe + these 7 files only.

---

### Story 34.4i: PG18 Shared Topology & `TEST-07` HTTP Refactor — Stories 9–11 + Final MinIO Retirement (11 Files)

**Wave / Lot:** Wave 1 — Integration Speedup Lot I (`TEST-07` Coupled). **Dependencies:** `34.4a`–`34.4h`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (11):**
1. `tests/integration/test_story_9_2_first_user_lock_postgres18.py`
2. `tests/integration/test_story_9_5_help_gin_index_postgres18.py`
3. `tests/integration/test_story_10_1_assistant_overrides_postgres18.py`
4. `tests/integration/test_story_10_2_redis_prompt_cache_and_outbox.py`
5. `tests/integration/test_story_10_3_phantom_citation_audit_postgres18.py`
6. `tests/integration/test_story_10_4_folders_and_turn_lock_postgres18_redis.py`
7. `tests/integration/test_story_11_1_waivers_and_external_rebase_postgres18.py`
8. `tests/integration/test_story_11_2_dna_and_glossary_postgres18_redis.py`
9. `tests/integration/test_story_11_3_mcp_and_test_bench_postgres18_redis.py`
10. `tests/integration/test_story_11_4_pack_builder_postgres18_s3.py` *(retire `minio/minio` → `seaweedfs`)*
11. `tests/integration/test_story_11_5_help_hot_attach_postgres18_redis_s3.py` *(retire `minio/minio` → `seaweedfs`)*

**Given** these 11 Stories 9–11 files (remaining `TEST-07` HTTP vertical-wiring candidates + the final 2 `minio/minio` S3 containers)
**When** migrating all 11 to `isolated_worker_pg18_env: SharedIntegrationTopology`, retiring `minio/minio` in `11_4`/`11_5`, and wiring HTTP `AsyncClient(ASGITransport)` → `SELECT PG18` checks per `TEST-07`
**Then** `<= 5` justified standalone container files remain across all of `tests/integration/`, `0` `minio/minio` occurrences exist in `tests/integration/`, and full `tests/integration` (excl. `perf`) finishes in **`< 15 min`**.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/test_story_9_*.py tests/integration/test_story_10_*.py tests/integration/test_story_11_*.py -q --no-cov --tb=short
grep -rnE 'PostgresContainer\(|RedisContainer\(|DockerContainer\(' tests/integration/ | wc -l  # expect <= 7 (5 justified tests + 2 infra helpers)
grep -rn 'minio/minio' tests/integration/ | wc -l  # expect 0
```
**Context Boundary / Do NOT Read:** Canonical recipe + these 11 files + relevant router signatures only.

---

### Story 34.6a1: Tier-1 Coverage & Mutation — Auth, OIDC, 2FA & PG IAM (6 Prod Modules + Auth CI Gate)

**Wave / Lot:** Wave 1 — High-Risk Coverage & Mutation Part 1. **Dependencies:** `34.2a`–`34.2d`, `34.3*`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (`<= 10`):**
- **Target Prod Modules (read/harden only if real edge bug found):**
  1. `apps/api/src/orcia_api/routers/_auth_oidc_helpers.py` *(Baseline: **30.8%** tot, `44/120` stmts, **11.1%** branch `4/36`)*
  2. `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` *(Baseline: **57.3%** tot, `68/112` stmts, **47.4%** branch `18/38`)*
  3. `apps/api/src/orcia_api/routers/_auth_policy_runtime.py` *(Baseline: **57.5%** tot, `52/86` stmts, **45.0%** branch `9/20`)*
  4. `apps/api/src/orcia_api/routers/_iam_accounts_pg_cleanup.py` *(Baseline: **61.5%** tot, `26/40` stmts, **50.0%** branch `6/12`)*
  5. `apps/api/src/orcia_api/routers/_auth_2fa_helpers.py` *(Baseline: **67.4%** tot, `75/102` stmts, **52.4%** branch `22/42`)*
  6. `apps/api/src/orcia_api/routers/auth.py` *(Baseline: **66.1%** tot, `66/93` stmts, **45.5%** branch `10/22`)*
- **Modified Config & Canonical Test Files (`<= 6` modified):**
  - `tests/unit/test_auth_oidc_and_pg_helpers.py` *(new — unit/contract behavioral matrix for OIDC state/PKCE/nonce/clock-skew, PG hydration, policy runtime, 2FA recovery/lockout)*
  - `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` *(PG18 IAM cleanup & real auth edge paths)*
  - `apps/api/pyproject.toml` *(module-targeted `[tool.mutmut]` list)*
  - `scripts/agent_check_lib/coverage_gate.py` & `.github/workflows/ci.yml` *(promote **Auth/IAM Tier-1 gate** from report-only to hard-blocking `>= 85%` branch)*

**Given** the live combined branch coverage (`11.1%–52.4%`) on these 6 Auth/IAM modules
**When** adding behavioral failure-mode, replay, expiry, lockout, and PG cleanup tests + running module-by-module `mutmut`
**Then** every one of the 6 Auth/IAM modules reaches **`>= 85%` combined branch coverage** and **`>= 75%` mutation score**, and the Auth/IAM Tier-1 CI gate is promoted to blocking.

**Verification Commands:**
```bash
COVERAGE_FILE=.coverage.auth .venv/bin/coverage run --parallel-mode --branch -m pytest tests/unit/test_auth_oidc_and_pg_helpers.py tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py --no-cov -q
.venv/bin/coverage combine .coverage.auth* && .venv/bin/coverage report --include="apps/api/src/orcia_api/routers/_auth_*.py,apps/api/src/orcia_api/routers/_iam_accounts_pg_cleanup.py,apps/api/src/orcia_api/routers/auth.py" --show-missing
(cd apps/api && ../../.venv/bin/mutmut run)
rm -rf mutants/ apps/api/mutants/ .coverage*
.venv/bin/python scripts/lint_tests.py
```
**Context Boundary / Do NOT Read:** Do NOT read LLM bridge, packs, or frontend files.

---

### Story 34.6a2: Tier-1 Coverage & Mutation — Destructive Ops, Isolation & `orcia-core` `mutmut` Setup (6 Prod Modules + Isolation CI Gate)

**Wave / Lot:** Wave 1 — High-Risk Coverage & Mutation Part 2. **Dependencies:** `34.2a`–`34.2d`, `34.3*`, `34.4a`+. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (`<= 10`):**
- **Target Prod Modules (read):**
  1. `apps/api/src/orcia_api/routers/_workflows_delete_routes.py` *(Baseline: **39.6%** tot, `19/38` stmts, **0.0%** branch `0/10`)*
  2. `apps/api/src/orcia_api/routers/_personal_workspace_sync.py` *(Baseline: **48.1%** tot, `32/61` stmts, **33.3%** branch `6/18`)*
  3. `packages/orcia-core/src/orcia_core/storage/entity_delete_tx.py` *(Baseline: **48.1%** tot, `34/59` stmts, **22.7%** branch `5/22` — newly exposed)*
  4. `apps/api/src/orcia_api/routers/_org_units_helpers.py` *(Baseline: **55.6%** tot, `54/83` stmts, **32.4%** branch `11/34`)*
  5. `packages/orcia-core/src/orcia_core/permissions/_broker_access_channel.py` *(Baseline: **53.8%** tot, `21/33` stmts, **0.0%** branch `0/6`)*
  6. `packages/orcia-core/src/orcia_core/permissions/hierarchical_rbac.py` *(Baseline: **78.6%** tot, `67/80` stmts, **65.6%** branch `21/32`)*
- **Modified Config & Canonical Test Files:**
  - `packages/orcia-core/pyproject.toml` *(add `[tool.mutmut]` config for `orcia-core`)*
  - `tests/unit/test_destructive_ops_and_tenant_isolation.py` *(new — unit/contract coverage for delete routes, `entity_delete_tx`, `_broker_access_channel`, `hierarchical_rbac`)*
  - `tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py` *(PG18 destructive delete & personal-sync rollback branches)*
  - `scripts/agent_check_lib/coverage_gate.py` & `.github/workflows/ci.yml` *(promote **Isolation/Deletion Tier-1 gate** to hard-blocking `>= 85%` branch)*

**Given** the live `0%–65.6%` branch coverage on destructive deletions and tenant isolation
**When** configuring `mutmut` in `packages/orcia-core/pyproject.toml` and adding rollback, cross-tenant denial, and edge-permission tests
**Then** all 6 modules reach **`>= 85%` combined branch coverage** and **`>= 75%` mutation score**, and the Isolation/Deletion Tier-1 CI gate is promoted to blocking.

**Verification Commands:**
```bash
COVERAGE_FILE=.coverage.iso .venv/bin/coverage run --parallel-mode --branch -m pytest tests/unit/test_destructive_ops_and_tenant_isolation.py tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py --no-cov -q
.venv/bin/coverage combine .coverage.iso* && .venv/bin/coverage report --include="*_workflows_delete_routes.py,*_personal_workspace_sync.py,*entity_delete_tx.py,*_org_units_helpers.py,*_broker_access_channel.py,*hierarchical_rbac.py" --show-missing
(cd packages/orcia-core && ../../.venv/bin/mutmut run)
rm -rf mutants/ packages/orcia-core/mutants/ .coverage*
.venv/bin/python scripts/lint_tests.py
```
**Context Boundary / Do NOT Read:** Do NOT read Auth/OIDC or LLM bridge files.

---

### Story 34.6b: Tier-1 Coverage & Mutation — Core/Worker SQL & Daemon Blind Spots (6 Prod Modules + Core/Worker CI Gate)

**Wave / Lot:** Wave 1 — High-Risk Coverage & Mutation Part 3. **Dependencies:** `34.2a`–`34.2d`, `34.3*`, `34.6a2`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (`<= 10`):**
- **Target Prod Modules (read):**
  1. `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_declarative_packs.py` *(Baseline: **29.1%** tot, `30/83` stmts, **0.0%** branch `0/20` — newly exposed)*
  2. `packages/orcia-core/src/orcia_core/workflows/_internal/sql_vsm_v2.py` *(Baseline: **51.4%** tot, `67/123` stmts, **45.0%** branch `27/60` — newly exposed)*
  3. `packages/orcia-core/src/orcia_core/packs/_internal/_sql_pack_composer_scope.py` *(Baseline: **56.1%** tot, `43/67` stmts, **42.5%** branch `17/40` — newly exposed)*
  4. `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py` *(Baseline: **66.1%** tot, `71/99` stmts, **31.2%** branch `5/16` — newly exposed)*
  5. `apps/api/src/orcia_api/dependencies/finops_and_triggers.py` *(Baseline: **76.3%** tot, `95/116` stmts, **58.3%** branch `21/36` — exact path verified)*
  6. `packages/orcia-core/src/orcia_core/storage/claim_check.py` *(Baseline: **72.6%** tot, `40/50` stmts, **41.7%** branch `5/12`)*
- **Modified Config & Canonical Test Files:**
  - `tests/unit/test_core_worker_daemon_and_claim_check.py` *(new — unit coverage for `trigger_dispatcher_daemon`, `claim_check`, `finops_and_triggers` DI)*
  - `tests/integration/test_story_31_5_pack_composer_and_export_postgres18.py` *(or `tests/integration/db/test_story_31_1_declarative_packs_v2_postgres18.py` + `tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py` for PG18 SQL branches)*
  - `packages/orcia-core/pyproject.toml`, `scripts/agent_check_lib/coverage_gate.py`, `.github/workflows/ci.yml` *(promote **Core/Worker Tier-1 gate** to hard-blocking `>= 85%` branch)*

*(Note: `_pack_closure_analyzer.py` [91.4% / 85.2% branch], `composer_service.py` [100%], `_pack_export_loaders.py` [100%], `_broker_pg_ops.py` [100%], and `rag/reindex.py` [100%] were **dropped** from `34.6` scope after Step 2 live combined coverage proved they already exceed targets.)*

**Given** these 6 Core/Worker blind-spot modules (`0%–58.3%` branch)
**When** adding behavioral PG18 SQL, daemon error/idempotency, and claim-check overflow tests + targeted `mutmut`
**Then** all 6 modules reach **`>= 85%` combined branch coverage** and **`>= 75%` mutation score** on pure domain logic, and the Core/Worker Tier-1 CI gate is promoted to blocking.

**Verification Commands:**
```bash
COVERAGE_FILE=.coverage.core .venv/bin/coverage run --parallel-mode --branch -m pytest tests/unit/test_core_worker_daemon_and_claim_check.py tests/integration/db/test_story_31_1_declarative_packs_v2_postgres18.py tests/integration/test_story_31_5_pack_composer_and_export_postgres18.py tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py --no-cov -q
.venv/bin/coverage combine .coverage.core* && .venv/bin/coverage report --include="*sql_declarative_packs.py,*sql_vsm_v2.py,*_sql_pack_composer_scope.py,*trigger_dispatcher_daemon.py,*finops_and_triggers.py,*claim_check.py" --show-missing
.venv/bin/python scripts/lint_tests.py
rm -rf mutants/ packages/orcia-core/mutants/ .coverage*
```
**Context Boundary / Do NOT Read:** Do NOT read `_pack_closure_analyzer.py` (already 91.4%), Auth, or LLM bridge files.

---

## Wave 2 — Post-Epic-33 Assistant, Perf & E2E/UI Rationalization

### Story 34.6c: Tier-1 Coverage & Mutation — LLM Safety, Streaming & Prompt Sanitization (5 Prod Modules + Final CI Gate)

**Wave / Lot:** Wave 2 — High-Risk Coverage & Mutation Part 4. **Dependencies:** **Epic 33 Story `33.3`**, `34.2a`–`34.2d`, `34.6a2`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (`<= 9`):**
- **Target Prod Modules (read):**
  1. `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` *(Baseline: **44.2%** tot, `34/67` stmts, **0.0%** branch `0/10`)*
  2. `apps/api/src/orcia_api/routers/_assistant_llm_stream_bridge.py` *(Baseline: **59.3%** tot, `16/25` stmts, **0.0%** branch `0/2`)*
  3. `apps/api/src/orcia_api/routers/_assistant_llm_tools_and_budget.py` *(Baseline: **59.3%** tot, `39/58` stmts, **42.9%** branch `12/28`)*
  4. `apps/api/src/orcia_api/routers/_assistant_prompt_sanitization.py` *(Baseline: **66.7%** tot, `30/43` stmts, **60.0%** branch `12/20`)*
  5. `packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_steps.py` *(Baseline: **68.2%** tot, `15/20` stmts, **0.0%** branch `0/2`)*
- **Modified Config & Canonical Test Files:**
  - `tests/unit/test_story_29_3_assistant_prompt_sanitization.py` *(prompt injection, tag stripping, budget ceiling, tool-loop guard)*
  - `tests/unit/test_assistant_agnostic_async_llm_bridge.py` *(stream error/abort/timeout, fallback provider, budget truncation)*
  - `apps/api/pyproject.toml`, `scripts/agent_check_lib/coverage_gate.py`, `.github/workflows/ci.yml` *(promote final **LLM Safety Tier-1 gate** to hard-blocking `>= 85%` branch)*

**Given** the post-`33.3` Mon Assistant LLM bridge and sanitization modules (`0%–60%` branch)
**When** adding prompt-injection, SSE stream failure, tool-budget exhaustion, and 3-speed step tests + module-targeted `mutmut`
**Then** all 5 modules reach **`>= 85%` combined branch coverage** and **`>= 75%` mutation score**, completing 100% Tier-1 gate enforcement in CI.

**Verification Commands:**
```bash
COVERAGE_FILE=.coverage.llm .venv/bin/coverage run --parallel-mode --branch -m pytest tests/unit/test_story_29_3_assistant_prompt_sanitization.py tests/unit/test_assistant_agnostic_async_llm_bridge.py tests/security/test_story_26_1_assistant_security_hardening.py --no-cov -q
.venv/bin/coverage combine .coverage.llm* && .venv/bin/coverage report --include="*assistant_llm_bridge.py,*_assistant_llm_*.py,*_assistant_prompt_sanitization.py,*assistant_three_speed_steps.py" --show-missing
(cd apps/api && ../../.venv/bin/mutmut run)
rm -rf mutants/ apps/api/mutants/ .coverage*
.venv/bin/python scripts/lint_tests.py
```
**Context Boundary / Do NOT Read:** Execute ONLY after `33.3` merges; do NOT read frontend E2E or Auth modules.

---

### Story 34.7: Isolate `@pytest.mark.perf` & Fix Prompt Assembly Hot-Path SQL (7 Files — Arbitrates `ACTION_ITEM-26.3`)

**Wave / Lot:** Wave 2 — Performance Isolation & PG18 Hot-Path SQL. **Dependencies:** **Epic 33 Story `33.3`**, `34.4a`. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (7):**
1. `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` *(baseline failure: `155.77ms > 100ms`, only 5 samples using max `[-1]`)*
2. `tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py` *(newly discovered failure: `[97.66..124.03]ms > 100ms` under `--branch`)*
3. `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_assistant_folders.py` *(uncached `SELECT to_regclass('public.assistant_folders')` per turn)*
4. `apps/api/src/orcia_api/dependencies/_topology_sync.py` *(unfiltered full-table `SELECT` on `org_units`, `workspaces`, `workspace_memberships`)*
5. `packages/orcia-core/src/orcia_core/ontology/_internal/sql_ontology_context.py` *(per-turn full-table `bit_xor(hashtextextended(...))`)*
6. `apps/api/src/orcia_api/routers/_assistant_context_assembly.py`
7. `apps/api/src/orcia_api/routers/_assistant_ontology_context.py`

**Given** the two failing R6 warm-prompt-assembly latency assertions (`26_5` and `26_7`) and the 4 SQL hot-path defects
**When**:
- Tagging both `26_5` and `26_7` latency assertions as `@pytest.mark.perf` (excluded from `--cov` runs) computing true `p95` over `>= 20` warm samples,
- Caching `to_regclass('public.assistant_folders')` once at app lifespan,
- Replacing unfiltered `org_units`/`workspaces`/`workspace_memberships` reads with scoped `WHERE` queries,
- Replacing per-turn full-table `bit_xor(hashtextextended(...))` scans with lightweight version/event watermark invalidation and lowering hot-path SQL `INFO` logging,
**Then** warm prompt assembly achieves true **`p95 <= 50ms`** on PG18 without `--cov`, `0` `to_regclass` or unfiltered full-table scans occur per warm turn, and `ACTION_ITEM-26.3` (`Redis prompt cache deferred while p95 <= 50ms`) is formally resolved.

**Verification Commands:**
```bash
.venv/bin/pytest tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py -m perf --no-cov -q --tb=short
.venv/bin/pytest tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py -m "not perf" --no-cov -q --tb=short
.venv/bin/ruff check packages/orcia-core/src/orcia_core/ apps/api/src/orcia_api/
```
**Context Boundary / Do NOT Read:** Execute ONLY after `33.3` merges; do NOT touch `apps/web/`.

---

### Story 34.5a: Playwright E2E Deduplication Across Overlapping Day-0 / Assistant / FinOps Specs (12 Files)

**Wave / Lot:** Wave 2 — E2E Consolidation. **Dependencies:** **Epic 33 Story `33.5`** (and `34.1` mobile gating). **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (12):**
1. `apps/web/e2e/00-stack-smoke.spec.ts`
2. `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts`
3. `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts`
4. `apps/web/e2e/08-agents-skills-persistence.spec.ts`
5. `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts`
6. `apps/web/e2e/12-finops-and-audit-provenance.spec.ts`
7. `apps/web/e2e/20-process-studio-v2-finops-and-log-sink.spec.ts`
8. `apps/web/e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts`
9. `apps/web/e2e/22-assistant-tool-loop-approval-and-reattach.spec.ts`
10. `apps/web/e2e/29-epic-29-canonical-headers-bilingual.spec.ts`
11. `apps/web/e2e/30-epic-30-ux-hardening-and-lifecycle.spec.ts`
12. `apps/web/e2e/shell.spec.ts`

**Given** the overlapping Day-0 boot, smoke, assistant, and FinOps E2E scenarios stabilized after `33.5`
**When** keeping one canonical owner per journey (`01-day0-boot`, `11-screens-smoke`, `22-assistant-tool-loop`, `20-process-studio-v2`, `30-epic-30`, `shell.spec.ts`) and pruning pure duplicate setup/assertions without dropping any `CAP-*` runtime proof (`capabilities.yaml` parity)
**Then** E2E suite execution time drops while preserving `100%` capability coverage and `0` `waitForTimeout` calls.

**Verification Commands:**
```bash
.venv/bin/python scripts/lint_tests.py
pnpm --filter @orcia/web exec playwright test --list
pnpm site:check
```
**Context Boundary / Do NOT Read:** Execute ONLY after `33.5` merges; do NOT touch Python backend/tests.

---

### Story 34.5b: Split Monolithic `@orcia/ui` Test Files Under `<= 400` Lines (8 Files)

**Wave / Lot:** Wave 2 — UI Test Maintainability. **Dependencies:** **Epic 33 Story `33.5`**. **Agent:** `bmad-dev-worker` (`flash`).
**Modified Files (8):**
1. `packages/ui/src/__tests__/assistant-workspace.test.tsx` *(Baseline: `1,442` L — split into 3 files `<= 400` L each)*
2. `packages/ui/src/__tests__/assistant-workspace-history-and-stream.test.tsx` *(new)*
3. `packages/ui/src/__tests__/assistant-workspace-citations-and-tools.test.tsx` *(new)*
4. `packages/ui/src/__tests__/assistant-workspace-governance.test.tsx` *(new — or keep 1st file as `assistant-workspace-core.test.tsx`)*
5. `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` *(Baseline: `1,140` L — split into 3 files `<= 400` L each)*
6. `packages/ui/src/__tests__/four-zone-shell-sidebar-and-drawer.test.tsx` *(new)*
7. `packages/ui/src/__tests__/four-zone-shell-topbar-and-palette.test.tsx` *(new)*
8. `packages/ui/src/__tests__/cockpit-decision-hub.test.tsx` *(new)*

**Given** the two monolithic `@orcia/ui` test files exceeding `1,100` lines (`[R-CORE-11] <= 300-400` L rule)
**When** splitting them cleanly by UI subdomain with zero dropped assertions
**Then** every resulting `@orcia/ui` test file is `<= 400` lines and `pnpm --filter @orcia/ui test` passes 100%.

**Verification Commands:**
```bash
wc -l packages/ui/src/__tests__/assistant-workspace*.test.tsx packages/ui/src/__tests__/four-zone-*.test.tsx packages/ui/src/__tests__/cockpit-decision-hub.test.tsx
pnpm --filter @orcia/ui test
```
**Context Boundary / Do NOT Read:** Execute ONLY after `33.5` merges; do NOT touch `apps/web/` or Python files.
