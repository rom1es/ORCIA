# ORCIA — Complete Test Estate Audit & Remediation Epic Blueprint

* **Project:** ORCIA (`https://github.com/rom1es/ORCIA`)
* **Document Purpose:** Master evidence-based audit of the entire ORCIA test estate (Backend API, Core Packages, Connectors, Frontend/TS, Playwright E2E, CI/CD, and AI Agent Governance) designed to serve as direct input for creating remediation Epics and Stories.
* **Status:** `FINALIZED (v1.0)` — All 5 audit passes analyzed; 2 minor follow-up measurements (`vitest --coverage` via `pnpm turbo` and `mutmut` monorepo path fix) are embedded as Story 1/3 entry tasks.
* **Audit Date:** 2026-11-29
* **Owner:** Engineering / Platform QA

---

## 1\. Executive Summary

Across Python (`apps/api`, `packages/orcia-core`, `packages/orcia-connectors`, `apps/worker`), TypeScript (`apps/web`, `packages/ui`, `packages/api-client`), and Playwright E2E, ORCIA has built an extensive safety net (`1,666` Python tests \+ hundreds of Vitest tests \+ `128` listed Playwright E2E executions). The audit reveals that **the core problem is not sloppy copy-paste testing**, but **structural incentives and architectural drift** accumulated across 33+ stories:

1. **Severe Runtime Bloat (Local & CI):**

   * Full Python suite: **`1h 04m 16s`** (`3,856s`) for `1,666` tests.
   * "Fast" Python suite (`unit` \+ `security` \+ `contract` \+ `evals`): **`23m 58s`** (`1,439s`) for `1,529` tests, driven by unexcluded Schemathesis fuzzing (`82.7s`), repeated `create_app()` \+ OpenAPI generation (`181.6s` across 5 tests), and dozens of `7s–15s` "unit" tests booting full FastAPI apps.
   * Integration suite: **`57+` separate integration test files/fixtures** independently spin up Docker containers (PG18 \+ Alembic \+ 40+ DBOS migrations \+ Redis \+ MinIO/SeaweedFS), while only **11** files use the shared session topology (`_shared_topology_fixture.py`).
   * **Duplicate CI E2E execution:** Both `.github/workflows/ci.yml` and `.github/workflows/e2e.yml` trigger on `pull_request` and `push: [main]`, executing the **exact same 4-shard Playwright E2E suite twice (8 runners per PR)**. Furthermore, Playwright lists all `64` E2E tests on both `desktop-cockpit` and `mobile-companion` (`128` total), only to skip desktop-only flows inside `13` spec files.
2. **Coverage Illusion & Explicit Coverage-Padding:**

   * `pyproject.toml` `[tool.coverage.run]` omits only `*/tests/*` and `*/__pycache__/*`. Consequently, thousands of 0-branch declarative lines (`apps/api/src/orcia_api/schemas/*` alone \= `4,634` stmts / `28.6%` of API code; plus `*_locales.py`, `*_error_catalog.py`, `ports/*.py`, `testing/cassette_llm.py`, `e2e_test_hooks.py`) inflate headline coverage to `90%` on API and `>90%` on `orcia-core`.
   * Meanwhile, `AGENTS.md` `[R-CORE-02]` enforces a blanket `>=90% coverage` rule (and `ci.yml` gates only `packages/orcia-core/*` globally, ignoring `apps/api` and `diff-cover` despite `diff-cover` being installed). This has directly produced **13+ dedicated `*_cov.py` / `*_coverage.py` files** and tests literally named `test_p2_dependencies_edge_branches_for_90_coverage`, hyper-mocked unit tests (up to **44 mocks** in a single function), and confirmed zero-assertion padding (`test_sql_audit_ledger_list_entries_all_filters`).
   * Behind the `90%` headline, critical business/security modules remain severely under-tested: Auth/OIDC/PG/2FA (`35%–67%`), LLM bridge & prompt sanitization (`44%–67%`), destructive workflow deletion (`40%`), personal workspace sync (`48%`), and core pack closure/export logic (`12%–50%`).
3. **Inter-Story & Cross-Layer Redundancy:**

   * Across the `1,278` tests captured in the fast-suite arc coverage DB (`apps/api/src` \+ `packages/`), **`25` exact-duplicate arc groups** and heavy duplication exist between `tests/security/` and `tests/unit/` (e.g., SSRF guards tested across **6 separate files**, `can_manage_workspace_codegraph` duplicated across 17 exact-match cases, webhook HMAC duplicated 3×, i18n/outbox locale tests duplicated across Stories 6.1, 24.3, and 27.7, and overlapping RAG/embedding/org-unit stories).
4. **Frontend & Governance Strengths to Leverage:**

   * Vitest unit/component tests are structurally clean (`0` `NO_EXPECT`, `0` `OVER_MOCKED_TS`, `0` `HARD_SLEEP_WAIT`).
   * ORCIA already has `scripts/lint_tests.py` running in CI and a strong behavioral `verification-gap.md` review lens — providing ready-made enforcement hooks to prevent test debt from returning.

---

## 2\. Audit Pass Summary & Evidence Ledger

| Pass | Scope | Execution Evidence | Status | Key Outcome |
| :---- | :---- | :---- | :---- | :---- |
| **Pass 1** | Full Python suite \+ `apps/api/src` arc coverage | `1,665 passed, 1 failed, 76 warnings` in `3,856.14s` (`1h 04m 16s`); `90%` headline (`16,216` stmts, `2,822` branches) | **COMPLETE** | Exposed 28.6% schema inflation, Auth/LLM blind spots (`35%–67%`), 76 warnings, and PG18 latency/SQL hot-path defects. |
| **Pass 2** | Fast Python suite (`unit`, `security`, `contract`, `evals`) \+ `apps/api/src` & `packages/` | `1,529 passed, 1 warning` in `1,438.83s` (`23m 58s`); `82%` combined (`53,109` stmts, `11,700` branches); `1,273` AST funcs, `1,278` cov DB tests | **COMPLETE** | Confirmed `25` exact duplicate groups, `security/` vs `unit/` duplication, `24m` fast-suite bottleneck, `12%–68%` core gaps, and source-verified P0 anomalies. |
| **Pass 3** | Targeted Mutation Testing (`mutmut 3.9.0`) | `485` mutants generated across 4 API router files (`_assistant_turn_locale_messages`, `_assistant_prompt_sanitization`, `_workflows_helpers`, `_workspace_packs_guards`) | **DIAGNOSED** | Blocked on monorepo module-path key mismatch (`orcia_api.*` vs `apps.api.src.orcia_api.*`); exact fix documented in Section 4.3. |
| **Pass 4** | Frontend (TS/Vitest) & Playwright E2E | TS static scan (`238` raw files / `881` tests, inflated by `mutants/` copy); Playwright `--list` (`128` tests across `29` specs) | **COMPLETE**\* | Vitest unit tests clean; `13/29` E2E specs have `.skip`/`.only` (17 hits); `2` hard `waitForTimeout` sleeps; desktop/mobile 2× execution overlap. *(Run `pnpm turbo run test -- --coverage` in Story 1 for TS coverage numbers.)* |
| **Pass 5** | CI/CD (`ci.yml`, `e2e.yml`), `pyproject.toml`, `AGENTS.md`, `CLAUDE.md`, review prompts | Full config & workflow snapshot analyzed | **COMPLETE** | Discovered duplicate E2E CI workflows (8 runners/PR), unconfigured `diff-cover`, ungated `apps/api`, `R-CORE-03` vs `ci.yml` contradiction, and `CLAUDE.md` duplication. |

---

## 3\. Detailed Findings by Domain

### 3.1 Static AST Verification (Source-Confirmed Triage)

Out of `1,273` active Python test functions (`31` flagged, `0` AST clone groups, `0` pure `TAUTOLOGICAL_MOCK_TEST`), source inspection resolved every P0 `NO_ASSERTION` flag and confirmed the highest-priority over-mocked tests:

| Priority | Test Node | Verified Status | Root Issue & Action |
| :---- | :---- | :---- | :---- |
| **P0 — REAL DEFECT** | `tests/unit/test_story_6_1_sql_audit_ledger.py::test_sql_audit_ledger_list_entries_all_filters` (L344) | **TRUE POSITIVE (Coverage Padding)** | Calls `service.list_entries(p1/p2/p3, conn=mock_conn)` on `AsyncMock`/`MagicMock` with **zero assertions**. Either assert generated SQL clauses & bound parameters or delete. |
| **P1 — WEAK CHECK** | `tests/integration/api/test_story_26_4a_redis_locks_outbox_ddl_postgres18.py::test_alembic_26_4a_upgrade_downgrade_upgrade_reversibility` (L67) | **WEAK VERIFICATION** | Only checks `subprocess.run(..., check=True)` exit code `0`; never asserts schema tables/columns/indexes exist before/after downgrade/re-upgrade. Add SQL catalog assertions. |
| **P1 — OVER-MOCKED** | `tests/unit/test_prompt_assembly_cache_and_perf.py::test_load_ontology_governance_service_pg_single_conn_and_shared_context` (L144) | **EXTREME COUPLING** | **`44` mock setups** (`823` AST nodes) for `5` assertions. Brittle white-box script coupled to SQLAlchemy internals. Replace with narrow port test or real PG18 test. |
| **P1 — OVER-MOCKED** | `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py::test_execute_codegraph_index_job_async_with_mocked_db_branches` (L307) | **SUSPECT PADDING** | **`23` mock setups** for `6` assertions (`with_mocked_db_branches`). Refactor to behavioral test against fake repository or PG18. |
| **P1 — OVER-MOCKED \+ SUBSUMED** | `tests/unit/test_accostage_and_backfill_optimizations.py::test_authorizer_hydrates_broker_via_fingerprint_and_rag_uses_engine_connect` (L63) | **DOUBLE RED FLAG** | **`14` mocks**, `4` mock assertions, strictly subsumed (`9` arcs on API). Validate with `mutmut` and purge/replace. |
| **P1 — OVER-MOCKED** | `test_workspace_context_and_rag_cache_guards.py` (2 tests: `21` & `13` mocks), `test_epic_25_guards_and_helpers_coverage.py` (`17` mocks), `test_change_password_current_check_and_pg_hydration.py` (`14` & `7` mocks), `test_story_25_4_ai_model_delete_and_reindex_empty.py` (`12` mocks), `test_story_6_4_sql_connector_quotas_unit.py` (`12` mocks) | **HIGH COUPLING** | Audit and simplify mock setups (`<= 5` mocks max) or migrate SQL-branch assertions to shared PG18 fixtures. |
| **FALSE POSITIVE (Tooling Fix)** | `tests/unit/test_epic_10_story_10_4_folders_and_sharing.py::test_story_10_4_fastapi_endpoints_and_rfc9457_errors` (L183) | **HAS REAL ASSERTIONS** | Delegates assertions to `_run_story_10_4_fastapi_endpoints_assertions()`. Keep assertions, optimize `9.31s` runtime, and teach AST linter to follow local helper calls. |
| **FALSE POSITIVE (Tooling Fix)** | `tests/unit/test_story_19_2_ai_models_discover_endpoint.py::test_app` (L64) | **PYTEST FIXTURE** | Decorated with `@pytest.fixture`; not executed as a test. Update AST linter to ignore `@pytest.fixture` functions (or rename fixture to `discover_app`). |
| **HYGIENE** | `.orcia-run/backup-20261115-split/` & `mutants/` | **LOCAL ARTIFACTS** | Untracked directories polluting AST/TS scans. Delete `mutants/` and stale backups; ensure both `.orcia-run/` and `mutants/` are in `.gitignore` and linter exclusions. |

### 3.2 Real Coverage Blind Spots (Hidden Behind Declarative Inflation)

#### A. Declarative Files Inflating Headline Coverage (Candidates for `[tool.coverage.run] omit`)

* `apps/api/src/orcia_api/schemas/*` (`4,634` stmts, `0` branches, `99.98%` on import — `28.6%` of API).
* `apps/api/src/orcia_api/locales/*` & `packages/orcia-core/src/orcia_core/**/*_locales.py` (static bilingual strings).
* `*_error_catalog.py` & static exception-class registries (`errors/_api_error_catalog.py`, `_registry_*classes.py`).
* Pure protocol/interface files (`packages/orcia-core/src/orcia_core/ports/*.py`, `orcia_kernel/*.py` re-exports).
* Test-only runtime code (`apps/api/src/orcia_api/routers/e2e_test_hooks.py`, `packages/orcia-core/src/orcia_core/testing/*`).

#### B. Under-Tested High-Risk Production Modules (True Gaps)

| Domain | Module | Observed Coverage | Notes |
| :---- | :---- | :---- | :---- |
| **Auth / IAM / Security (API)** | `_auth_oidc_helpers.py`, `_auth_pg_helpers.py`, `_auth_policy_runtime.py`, `_iam_accounts_pg_cleanup.py`, `_auth_2fa_helpers.py`, `_auth_session_routes.py` | **35% – 77%** | Measured in full suite (Pass 1, incl. PG18). Critical security gap. |
| **LLM Bridge & Prompt Safety (API)** | `assistant_llm_bridge.py`, `_assistant_llm_stream_bridge.py`, `_assistant_llm_tools_and_budget.py`, `_assistant_prompt_sanitization.py`, `_assistant_context_assembly.py` | **44% – 76%** | Measured in full suite (Pass 1). Prompt injection, budget, and stream failure paths under-tested. |
| **Destructive Ops & Isolation (API)** | `_workflows_delete_routes.py` (`40%`), `_personal_workspace_sync.py` (`48%`), `_org_units_helpers.py` (`56%`), `_org_units_users.py` (`63%`), `_ontology_promotions_handlers.py` (`66%`) | **40% – 66%** | Measured in full suite (Pass 1). High blast radius. |
| **Core Packs Logic (`orcia-core`)** | `_pack_closure_analyzer.py` (`12%`, 54 branches\!), `_pack_export_infra_loader.py` (`18%`), `_pack_export_loaders.py` (`50%`), `composer_service.py` (`64%`) | **12% – 64%** | Fast-suite measurement (verify combined coverage with PG18, especially pure closure analyzer). |
| **Core Orchestration & Permissions (`orcia-core`)** | `assistant_folders_and_sharing.py` (`59%`), `_broker_access_channel.py` (`54%`), `_broker_pg_ops.py` (`56%`), `rag/reindex.py` (`60%`), `_studio_and_packs_helpers.py` (`66%`), `assistant_three_speed_steps.py` (`68%`), `storage/claim_check.py` (`73%`), `enterprise_connectors.py` (`74%`), `resource_leases.py` (`74%`), `yaml_validator.py` (`77%`), `cognitive_router.py` (`78%`), `hierarchical_rbac.py` (`79%`) | **54% – 79%** | Core domain logic with high partial-branch counts (`10–11` partial branches in `yaml_validator`, `enterprise_connectors`, `hierarchical_rbac`). |
| **Connectors & Wiring (API)** | `_workspace_datasources_helpers.py` (`69%`), `enterprise_connectors.py` (`73%`), `ontology_rag_helpers.py` (`74%`), `finops_and_triggers.py` (`76%`), `orchestration_and_settings.py` (`78%`) | **69% – 78%** | Measured in full suite (Pass 1). |

### 3.3 Confirmed Redundancy Map (Fast Suite \+ Integration)

#### A. High-Confidence Consolidation Targets (`tests/unit/` vs `tests/security/` & Inter-Story)

| Category | Redundant / Overlapping Tests | Canonical Owner to Keep / Merge Into | Action |
| :---- | :---- | :---- | :---- |
| **Explicit Coverage-Padding** | `test_story_26_6b_security_and_composition_root.py::test_coverage_branches_for_audit_runtime_and_helpers` (`9` arcs) & `test_p2_dependencies_edge_branches_for_90_coverage` (`3,503` arcs); plus audit all `*_cov.py` / `*_coverage.py` files (`13+` files) | Domain behavioral suites (`test_story_26_6b_execution_profile_and_loop.py`, etc.) | **MUTMUT \-\> PURGE / MERGE** |
| **SSRF Guard (6× Duplicated)** | Duplicated across `test_api_security_baseline.py`, `test_epic_18_sources_and_codegraph_security.py`, `test_story_24_3_mcp_bench_audit_and_redis.py`, `test_story_17_5_ai_models_hub_secrets_and_lifecycle.py`, `test_story_17_4_connectors_passthrough_and_rag_referent.py`, `test_story_7_0b_log_sink_security.py` \+ `test_story_7_0b_log_sink_and_otel_tracing.py` | One canonical SSRF security matrix (`tests/security/test_ssrf_policy_matrix.py`) \+ 1 integration wiring check per entry point | **CONSOLIDATE** |
| **Codegraph RBAC & Bounds** | `test_epic_18_sources_and_codegraph_security.py` (`17` exact duplicates on `can_manage_workspace_codegraph` \+ `10` subsumed span/traversal cases) vs `test_story_18_1_workspace_sources_multi_nature_and_codegraph.py` & `test_story_18_3_codegraph_mcp_tools_and_providers.py` | Keep single canonical matrix in `tests/security/test_epic_18_sources_and_codegraph_security.py`; remove unit mirror | **MERGE** |
| **Webhook HMAC (3× Duplicated)** | `test_epic_18_sources_and_codegraph_security.py` \== `test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py` ≈ `test_story_7_2_triggers_and_self_trigger_guard.py` | Single canonical test in `tests/security/` | **MERGE** |
| **Locale & Outbox i18n** | `test_story_27_7_locale_bundles_coverage.py` duplicates `test_assistant_locale_and_tool_loop_i18n.py` (exact `29` arcs), `test_story_6_1_outbox_subscriber.py`, and `test_story_24_3_mcp_bench_audit_and_redis.py` | Keep domain tests; delete duplicate cases in `test_story_27_7_locale_bundles_coverage.py` | **MUTMUT \-\> DELETE** |
| **Zero-Embedding & Empty Corpus** | Story 19.6 (`test_story_19_6_rag_blocking_and_embedding_model.py`) vs Story 25.5 (`test_story_25_5_assistant_without_embedding_and_datasource_guard.py`); Story 19.7 vs Story 25.4 (`test_story_25_4_ai_model_delete_and_reindex_empty.py`) | Consolidate into canonical RAG/embedding-absence suite | **MERGE** |
| **Org Units Read-Only RBAC** | Story 25.2 (`test_story_25_2_org_units_read_access.py`, 3 parametrized roles) subsumed by Story 20.1 (`test_story_20_1_delegation_and_audit_isolation.py`) | Merge role matrix into `tests/security/test_org_units_rbac.py` | **MERGE** |
| **Clean Prompt & Draft Agents** | Story 30.2 (`test_story_30_2_assistant_conversational_prompt.py`) identical to Story 30.6 golden evals (`577` API arcs); Story 30.6 draft red-team subsumed by Story 30.5 (`test_story_30_5_agents_lifecycle_and_mcp.py`) | Keep golden evals \+ single draft-agent guard matrix | **MERGE** |
| **AI Models Discovery (19.2)** | `test_story_19_2_ai_models_discovery.py` (`anthropic`, `404`, `ssrf`) subsumed by `test_story_19_2_ai_models_discover_endpoint.py`; 4 RFC9457 error tests share identical `297`\-arc API footprints | Collapse 4 error tests into `@pytest.mark.parametrize`; deduplicate unit vs endpoint | **REFACTOR** |
| **Story 6.3 & 6.4 Overlaps** | `test_story_6_3_cognitive_governance_evals.py` duplicates `test_story_6_3_cognitive_governance_and_drift.py` (`4` exact duplicates \+ `2` subsumed); `test_story_6_4_remote_usage_sanitizer.py` duplicates Hypothesis cases with explicit `bad_payload0..4` | Consolidate into single cognitive governance & sanitizer suites | **MERGE** |
| **APM Hooks & Core Loaders** | `test_story_31_1_security_and_starlark_dos.py` (6 executable-hook cases) subsumed by `test_story_31_7_packs_red_team_security.py`; `test_core_domain_isolation.py` & `test_process_orchestration_dispatcher.py` pack-loader tests subsumed by `test_declarative_packs_loading.py` | Keep red-team matrix & `test_declarative_packs_loading.py` | **MERGE** |
| **Heavy PG18 Integration Overlaps** | `test_story_24_6_cmdk_locale_postgres18.py` (`1,568` arcs) ⊂ `test_story_23_5_federated_search_postgres18.py` (`1,569` arcs); `test_http_vertical_day0_and_agents_postgres18.py::test_agent_creation...` ⊂ `test_story_30_5_agent_governance_and_lifecycle_pg18.py`; `test_e2e_reset_day0_postgres18_and_redis.py` ⊂ `test_story_24_1_jira_mcp_vsm_postgres18.py`; `test_local_auth_logout_and_temp_password_postgres18.py` ⊂ `test_http_vertical_day0_and_agents_postgres18.py` | Merge overlapping assertions into shared-topology PG18 scenarios | **CONSOLIDATE** |

#### B. Explicitly Preserved Categories (Do NOT Delete on Coverage Subsumption Alone)

* **OpenAPI / Route / Architectural AST Gates** (`test_openapi_contract.py`, `test_openapi_security.py`, `test_story_26_10_epic_26_closure_ast_and_routes_audit.py`, `test_codebase_architectural_anti_patterns_audit.py`) — distinct invariants; **optimize runtime via session-scoped `create_app()` fixture**.
* **Parametrized Decision-Table & Security Matrices** (`test_is_public_openapi_operation_classification`, `test_cross_workspace_idor_rejected_for_uuid_and_slug`, `test_canonical_route_resolves_to_dedicated_help_article`, `test_golden_tool_output_injection_neutralized`, `test_pack_routes_observer_and_cross_tenant_403_matrix`).
* **Clean, Fast Unit Tests (\<100ms, \<=3 mocks)** even when subsumed by multi-second PG18 integration tests.

### 3.4 Runtime & Performance Bottlenecks

#### A. Fast Suite Taking `23m 58s` (Target: `< 2–3 min` locally, `< 60s` with `pytest-xdist`)

1. **Unexcluded Schemathesis fuzzing:** `test_schemathesis_openapi_contract_compliance` took **`82.67s`** in the fast run because `addopts` lacks `-m "not contract_fuzz"`.
2. **Repeated `create_app()` \+ `app.openapi()` calls:** 5 contract/route-audit tests burned **`181.56s`** (`49.2s` \+ `37.7s` \+ `34.8s` \+ `34.5s` \+ `25.4s`). Sharing a read-only session-scoped app fixture eliminates \>80% of this time.
3. **Full-app boot in unit tests:** `25+` tests in `tests/unit/` take **`7s–15s` each** (`test_story_29_2`, `test_story_26_8`, `test_story_3_4`, `test_story_30_3`, `test_story_30_5`, `test_epic_10_story_10_4`, `test_epic_11_*`, etc.) because each builds and tears down a full FastAPI composition root.
4. **Repository-wide AST/file scanners running inside pytest:** `test_stage3_coverage_and_impact_recall.py` (`26.9s`), `test_i18n_backend_catalog_and_english_dev_audit.py` (`25.9s` \+ `12.6s`), `test_codebase_architectural_anti_patterns_audit.py` (`18.0s`), `test_lint_tests_ratchet.py` (`11.8s` \+ `11.1s`), `test_core_domain_isolation.py` (`11.8s`). Running them with `-n auto` (`pytest-xdist`, already in dev deps\!) or as static checks drastically cuts wall-clock time.

#### B. Integration Suite Taking `> 40 min` (Target: `< 12–15 min`)

* **`57+` integration files/fixtures** launch independent Docker containers instead of using `tests/integration/_shared_topology_fixture.py` (currently adopted by only `11` files).
* Every container boot re-applies Alembic migrations \+ 40+ DBOS system migrations.
* **Image tag inconsistency:** `redis:7.4-alpine` vs `redis:7.4.2-alpine`; `minio/minio:RELEASE.2025-02-28T09-55-16Z` vs `chrislusf/seaweedfs:4.17` (causing extra image pulls and divergence).

#### C. Failing Test (`test_story_26_5...`) & Production SQL Bottlenecks

* **Failure:** `100.122ms > 100.0ms` (`p50=92.461ms`, `samples=[84.883, 89.608, 92.461, 96.147, 100.122]`).
  * **Test bugs:** (1) SLA benchmark executed under `--cov-branch --cov-context=test` overhead; (2) `warm_p95 = warm_latencies[-1]` on 5 samples measures `p100` (max), not `p95`.
  * **Production bugs surfaced by SQL trace (spin off as dedicated perf story):**
    1. `SELECT to_regclass('public.assistant_folders')` executed on **every warm turn** (should be cached once at lifespan).
    2. Unfiltered full-table `SELECT` on `org_units`, `workspaces`, and `workspace_memberships` on every request followed by `ROLLBACK`.
    3. Full-table `bit_xor(hashtextextended(...))` scans over ontology and permission broker tables on every warm turn.
    4. Verbose SQL `INFO` logging (including truncated `halfvec(1024)` embeddings) active on the hot path.

### 3.5 Frontend (Vitest / TS) & Playwright E2E Findings

* **Vitest / TypeScript Unit Suite:**
  * Clean static hygiene across `apps/web`, `packages/ui`, and `packages/api-client`: **`0` `NO_EXPECT`**, **`0` `OVER_MOCKED_TS`**, **`0` `WEAK_EXPECT_ONLY`**, **`0` `HARD_SLEEP_WAIT`**.
  * Monolithic test files worth splitting for maintainability: `packages/ui/src/__tests__/assistant-workspace.test.tsx` (`1,443` L, `158` expects, `24` mocks) and `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` (`1,141` L, `127` expects, `23` mocks).
  * *Follow-up measurement required:* Run `pnpm turbo run test -- --coverage` (the earlier root `npx vitest` produced an empty log) to verify real TS logic coverage excluding `packages/api-client/src/generated/`.
* **Playwright E2E Suite (`29` spec files, `128` listed executions):**
  * **Desktop \+ Mobile full duplication:** All `64` tests run under both `[desktop-cockpit]` and `[mobile-companion]`, while **`13` of `29` spec files** contain `.skip`/`.fixme`/`.only` (`17` occurrences) to bypass desktop-only scenarios on mobile. Mobile should only execute specs tagged `@mobile` or matched via `testMatch` in `playwright.config.ts` (`05-mobile-companion`, `12-finops`, `13-epic-7`, `12-epic16`, etc.).
  * **Hard sleep anti-pattern:** `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` contains `2` `waitForTimeout(...)` calls.
  * **Scenario overlap across sequential story specs:** Repeated Day-0 boot/smoke assertions across `00-stack-smoke`, `01-day0-boot`, `11-screens-smoke`, `29-epic-29`, `30-epic-30`, and `shell.spec.ts`; overlapping assistant/FinOps/agent specs (`02` vs `21` vs `22`, `08` vs `20` vs `30`, `12` vs `20`).

### 3.6 CI/CD & AI Agent Governance Gaps

1. **Duplicate GitHub Actions E2E Workflows (Immediate 50% E2E CI Cost Cut):**
   * `.github/workflows/ci.yml` (`playwright-e2e-sharded` \+ `playwright-e2e-merge-and-site-check`) and `.github/workflows/e2e.yml` (`playwright-e2e-sharded` \+ `e2e-merge-and-check`) **both trigger on `pull_request` and `push: [main]`** and run the identical 4-shard Playwright matrix. Remove the duplicate trigger or consolidate into a single reusable workflow (`workflow_call`).
2. **Coverage Gate Misalignment (`ci.yml` \+ `pyproject.toml`):**
   * `ci.yml` gates only `packages/orcia-core/*` at `90%` (leaving `apps/api` and `packages/orcia-connectors` ungated) and does not run `diff-cover` even though `diff-cover>=11.0.4` is installed in dev dependencies.
   * `AGENTS.md` `[R-CORE-03]` states *"never combine `pytest --cov` with `testcontainers`"*, yet `ci.yml` (`python-integration-pg18`) runs `coverage run ... -m pytest tests/integration` with Testcontainers.
   * `pyproject.toml` lacks registered markers for `unit`, `integration`, `security`, `perf` (causing `PytestUnknownMarkWarning`), and does not exclude `contract_fuzz` in default `addopts`.
3. **Agent Governance Drift:**
   * `CLAUDE.md` duplicates its `@AGENTS.md` include and instructions block twice.
   * `AGENTS.md` `[R-CORE-02]` demands `>=90% coverage` without Anti-Coverage-Padding guardrails — incentivizing agents to generate `*_cov.py` / `for_90_coverage` tests.
   * `.agent/skills/bmad-code-review/review-prompts/verification-gap.md` already has high-grade behavioral verification criteria (rejecting mock-only, no-throw, and source-text checks). Align `AGENTS.md`, `scripts/lint_tests.py`, and GitNexus `ci-coverage-lens.md` with these exact criteria.

---

## 4\. Technical Fixes for Audit Tooling (Ready to Apply)

### 4.1 Fixing `mutmut 3.9.0` in ORCIA's Monorepo Layout

Pass 3 generated `485` mutants across 4 target router files (`_assistant_turn_locale_messages.py`: 31, `_assistant_prompt_sanitization.py`: 87, `_workflows_helpers.py`: 142, `_workspace_packs_guards.py`: 225), then stopped because tests imported `orcia_api.routers.*` while `mutmut` keyed mutants as `apps.api.src.orcia_api.routers.*`.

**Resolution:** Run `mutmut` with `apps/api` as working directory (using `source_paths = ["src"]`, which `mutmut` strips automatically from module keys):

```toml
# Inside apps/api/pyproject.toml (or temporary config when mutating apps/api)
[tool.mutmut]
source_paths = ["src"]
only_mutate = [
    "src/orcia_api/routers/_assistant_turn_locale_messages.py",
    "src/orcia_api/routers/_workflows_helpers.py",
    "src/orcia_api/routers/_assistant_prompt_sanitization.py",
    "src/orcia_api/routers/_workspace_packs_guards.py",
]
also_copy = ["../../packages", "../../tests", "../../scripts", "../../packs"]
pytest_add_cli_args = ["-q", "--no-cov", "-c", "../../pyproject.toml"]
max_stack_depth = 8
mutate_only_covered_lines = true
```

&nbsp;

*(Always `rm -rf mutants/` and add `mutants/` to `.gitignore`.)*

### 4.2 Upgrading `scripts/lint_tests.py` (Single CI Quality Gate)

Extend the existing `scripts/lint_tests.py` (already enforced in `ci.yml` under `Anti-bloat & Security Test Lint`) with:

1. `NO_ASSERTION` check (skipping `@pytest.fixture` functions and following 1-hop local `_assert*`/`_run_*_assertions` helpers).
2. `OVER_MOCKED` ratchet (hard fail on `> 10` mocks in new/modified tests; ratchet down existing `31` flagged tests to `0`).
3. Ban on coverage-padding names (`*_for_90_coverage*`, `*_cov.py` without domain behavioral justification).
4. TS/Playwright check banning `waitForTimeout(` in `apps/web/e2e/` and warning on `.only` / untracked `.skip`.

---

## 5\. Remediation Epic & Story Architecture (Ready for BMAD Epic Creation)

**Recommended Parent Epic:** `Epic XX — Test Estate Rationalization, True Coverage, Speed & Anti-Padding Governance` *(Can alternatively be split into Epic XX-A: Governance, Speed & Deduplication \[Stories 1–5\] and Epic XX-B: High-Risk Coverage & Perf Hardening \[Stories 6–7\].)*

### Story 1 — CI Hygiene, Coverage Truthfulness, Markers & E2E Deduplication *(Prerequisite — Do First)*

* **Goal:** Establish honest metrics, eliminate 50% wasted E2E CI runs, and fix all 76 test warnings.
* **Scope:** `.github/workflows/{ci,e2e}.yml`, `pyproject.toml`, `infra/migrations/alembic.ini`, `CLAUDE.md`, `.gitignore`, `apps/web/playwright.config.ts`.
* **Deliverables:**
  1. Remove duplicate PR/push execution between `ci.yml` and `e2e.yml` (single 4-shard E2E trigger per PR).
  2. Register pytest markers (`unit`, `integration`, `security`, `contract`, `eval`, `perf`, `contract_fuzz`) and exclude `contract_fuzz` & `perf` from default fast runs.
  3. Update `[tool.coverage.run] omit` to exclude declarative schemas (`apps/api/src/orcia_api/schemas/*`), `*_locales.py`, `*_error_catalog.py`, `ports/*`, `orcia_kernel/*`, `testing/*`, `e2e_test_hooks.py`; add `mutants/` and `.orcia-run/` to `.gitignore`.
  4. Resolve the `AGENTS.md` `[R-CORE-03]` vs `ci.yml` coverage-with-testcontainers contradiction and capture Vitest baseline coverage (`pnpm turbo run test -- --coverage`).
  5. Fix all `76` deprecation warnings (`testcontainers.community.*`, `LogMessageWaitStrategy`, Alembic `path_separator = os`, `CLAUDE.md` duplicated `@AGENTS.md`).
  6. Configure Playwright `mobile-companion` project with explicit `testMatch` / `@mobile` tag instead of running & skipping desktop-only specs.
* **Acceptance Criteria:** `0` pytest/testcontainers/alembic warnings; only `4` E2E shards run per PR (down from `8`); honest executable coverage baseline recorded for `apps/api`, `orcia-core`, `orcia-connectors`, and `apps/web`.

### Story 2 — Anti-Coverage-Padding Governance & CI Ratchet Gates *(Do Early to Stop Bleeding)*

* **Goal:** Prevent AI agents and contributors from generating new redundant or coverage-padding tests while cleanup proceeds.
* **Scope:** `AGENTS.md`, `CLAUDE.md`, `docs/testing-strategy.md`, `scripts/lint_tests.py`, `.github/workflows/ci.yml`, `.agent/skills/gitnexus/gitnexus-review/ci-personas/ci-coverage-lens.md`.
* **Deliverables:**
  1. Add `diff-cover` (`--fail-under=85` on executable diff lines) to `ci.yml` alongside tiered domain thresholds (`orcia-core`, `apps/api`, `orcia-connectors`), replacing blind global padding pressure.
  2. Extend `scripts/lint_tests.py` with `NO_ASSERTION`, `OVER_MOCKED` ratchet, and Playwright `waitForTimeout` / `.only` checks.
  3. Codify 4 Anti-Coverage-Padding rules in `AGENTS.md` (`[R-CORE-02]`) and `ci-coverage-lens.md`:
     * Every new test must state the business invariant, boundary condition, or failure mode it locks.
     * Never write tests solely to hit coverage on declarative/wiring code (use justified `omit` or `# pragma: no cover`).
     * Block mock-only verification tests that assert internal call chains without observing state or contract outputs.
     * Extend existing domain parametrized matrices instead of creating overlapping story-numbered files.
* **Acceptance Criteria:** `scripts/lint_tests.py` blocks zero-assertion and `>10`\-mock regressions in CI; `diff-cover` runs on PRs; `AGENTS.md` & review lenses aligned.

### Story 3 — Purge Zero-Assertion, Hyper-Mocked & Fast-Suite Bottleneck Tests

* **Goal:** Eliminate confirmed padding defects, refactor brittle hyper-mocked tests, and cut fast-suite execution from `24 min` to `< 3 min`.
* **Scope:** Confirmed AST-flagged files (Section 3.1) \+ top 40 slowest fast-suite tests (Section 3.4A).
* **Deliverables:**
  1. Fix or remove `test_sql_audit_ledger_list_entries_all_filters` (`NO_ASSERTION` padding) and strengthen `test_alembic_26_4a_upgrade_downgrade_upgrade_reversibility` with schema assertions.
  2. Refactor hyper-mocked tests (`44` mocks in `test_prompt_assembly_cache_and_perf.py`, `23` in `test_story_18_2...`, `21`/`13` in `test_workspace_context_and_rag_cache_guards.py`, `17` in `test_epic_25_guards_and_helpers_coverage.py`, `14` in `test_accostage_and_backfill_optimizations.py`, `14` in `test_change_password...`).
  3. Introduce a read-only session-scoped `create_app()` \+ OpenAPI fixture for the 5 contract/route-audit tests (recovering `~150s+`) and enable `pytest -n auto` (`pytest-xdist`) for fast suites.
  4. Parametrize `test_story_19_2_ai_models_discover_endpoint.py` error cases and remove `2` `waitForTimeout` sleeps in `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts`.
* **Acceptance Criteria:** `0` `NO_ASSERTION` flags; `0` tests with `> 10` mocks; fast suite runs in `< 3 min` (`< 90s` with `-n auto`); `0` `waitForTimeout` in E2E.

### Story 4 — Mutation-Verified Consolidation of Redundant Unit & Security Tests

* **Goal:** Eliminate inter-story and `unit/` vs `security/` test duplication with mathematical proof of zero safety loss.
* **Scope:** Redundancy clusters in Section 3.3A \+ `mutmut` monorepo setup (`apps/api/pyproject.toml`).
* **Deliverables:**
  1. Enable working `mutmut 3.9.0` execution from `apps/api` (Section 4.1) and record baseline mutation scores for target modules.
  2. Consolidate: SSRF guards (6 files \-\> 1 canonical matrix), Codegraph RBAC & bounds (18.1/18.3/security), Webhook HMAC (3× \-\> 1), i18n/outbox locales (27.7/6.1/24.3), zero-embedding/empty-corpus (19.6/25.5 & 19.7/25.4), `org_units` RBAC (20.1/25.2), clean prompt/draft agents (30.2/30.5/30.6), Story 6.3/6.4 overlaps, APM hooks (31.1/31.7), and explicit `*_for_90_coverage` / `*_cov.py` files.
  3. Verify `0` additional surviving mutants after every batch deletion/merge.
* **Acceptance Criteria:** All confirmed duplicate clusters consolidated; `mutmut` mutation score `>=` pre-cleanup baseline on every touched module.

### Story 5 — Shared-Topology Migration & Deduplication for PG18 Integration & E2E Suites

* **Goal:** Cut PG18 integration runtime by `>= 60%` (from `> 40 min` to `< 15 min`) and deduplicate overlapping PG18 & E2E scenarios.
* **Scope:** `tests/integration/` (`57+` standalone container files) & `apps/web/e2e/` (`29` specs).
* **Deliverables:**
  1. Migrate standalone `PostgresContainer`/`RedisContainer`/`DockerContainer` integration tests in batches to `SharedIntegrationTopology` (`_shared_topology_fixture.py`) with per-test template DB cloning.
  2. Standardize Docker image tags across all tests (`pgvector/pgvector:pg18`, single `redis:7.4.2-alpine`, single `chrislusf/seaweedfs:4.17` replacing legacy MinIO where applicable).
  3. Consolidate the 4 confirmed PG18 integration overlaps (`24_6`/`23_5`, `day0_and_agents`/`30_5`, `e2e_reset`/`24_1`, `local_auth`/`day0_and_agents`).
  4. Rationalize overlapping Playwright E2E Day-0 smoke/assistant/FinOps specs and split the 2 monolithic UI test files (`>1,100` L) if touched.
* **Acceptance Criteria:** `<= 5` justified standalone container tests remain (e.g., crash-kill/restart tests); full PG18 integration suite completes in `< 15 min` with `0` regressions.

### Story 6 — Close High-Risk Coverage & Mutation Gaps (Auth, LLM Safety, Deletions & Pack Closure)

* **Goal:** Reinvest cleaned-up test budget into real behavioral protection on the highest-risk under-tested modules.
* **Scope:** Modules listed in Section 3.2B.
* **Deliverables:**
  1. **Auth / IAM / Security:** Close gaps in `_auth_oidc_helpers.py` (`35%`), `_auth_pg_helpers.py` (`57%`), `_auth_policy_runtime.py` (`58%`), `_iam_accounts_pg_cleanup.py` (`62%`), `_auth_2fa_helpers.py` (`67%`), `hierarchical_rbac.py` (`79%`).
  2. **LLM Safety & Prompt Hygiene:** Close gaps in `assistant_llm_bridge.py` (`44%`), `_assistant_llm_stream_bridge.py` (`59%`), `_assistant_llm_tools_and_budget.py` (`59%`), `_assistant_prompt_sanitization.py` (`67%`).
  3. **Destructive Ops, Isolation & Pack Closure:** Close gaps in `_workflows_delete_routes.py` (`40%`), `_personal_workspace_sync.py` (`48%`), `_pack_closure_analyzer.py` (`12%`), `_pack_export_infra_loader.py` (`18%`), `assistant_folders_and_sharing.py` (`59%`), `rag/reindex.py` (`60%`).
  4. Validate Tier-1 security/sanitization modules with `mutmut` (`>= 75%` mutation score).
* **Acceptance Criteria:** Every Tier-1 security/LLM-safety/deletion module reaches `>= 85%` real branch coverage (excluding declarative omits) and `>= 75%` mutation score.

### Story 7 — Isolate Performance Benchmarks & Fix Assistant Prompt Assembly Hot-Path SQL

* **Goal:** Fix the flaky `test_story_26_5` failure and resolve the 4 real PG18 hot-path latency defects surfaced by its SQL trace.
* **Scope:** `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py`, `_assistant_context_assembly.py`, `_assistant_ontology_cache.py`, workspace/membership loaders.
* **Deliverables:**
  1. Tag `test_story_26_5` latency assertion as `@pytest.mark.perf`, exclude from `--cov` runs, and compute true `p95` over `>= 20` warm samples.
  2. Cache `to_regclass('public.assistant_folders')` check once at app lifespan.
  3. Replace unfiltered full-table `SELECT` on `org_units`, `workspaces`, and `workspace_memberships` with scoped `WHERE` queries.
  4. Avoid full-table `bit_xor(hashtextextended(...))` scans on every warm turn (use event/TTL invalidation or lightweight version watermark) and lower SQL `INFO` logging in benchmark/production hot paths.
* **Acceptance Criteria:** Warm prompt assembly achieves true `p95 < 50ms` on PG18 without `--cov`; `0` `to_regclass` or unfiltered full-table reads per warm turn.

---

## 6\. Execution Order & Quick-Win Checklist

1. **Immediate Local Hygiene (5 min):** Run `rm -rf mutants/` and verify `git status` is clean of `audit-artifacts/` and `.orcia-run/` backups.
2. **Sprint 1 (Stop Bleeding \+ Instant ROI):** Execute **Story 1** (halves E2E CI runners immediately \+ fixes coverage truth & 76 warnings) and **Story 2** (locks anti-padding rules \+ `diff-cover` \+ `lint_tests.py`).
3. **Sprint 2 (Cleanup & Speed):** Execute **Story 3** (fast suite `24 min -> <3 min` \+ purge padding/hyper-mocked tests) and **Story 4** (mutation-verified deduplication).
4. **Sprint 3 (Integration Speed, Security Gaps & Perf):** Execute **Story 5** (shared PG18 topology), **Story 6** (close `35%–67%` Auth/LLM/Deletion gaps), and **Story 7** (fix warm prompt assembly SQL hot path).
