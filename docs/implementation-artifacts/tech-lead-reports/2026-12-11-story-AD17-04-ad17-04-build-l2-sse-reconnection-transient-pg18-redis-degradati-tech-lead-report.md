---
date: 2026-12-11
story: "AD17-04"
domain: "General (feature)"
summary: "Extend the L2 resilience suite to verify SSE drop and cursor-based reconnection recovery, controlled degradation during transient Redis/PG18 unavailability, and LLM timeout plus late-response handlin…"
status: done
route: dispatch
baseline_commit: "304b7ab5bc6f3067b947675729e3bcf0438e82c8" # pragma: allowlist secret
review_loop_iteration: 0
---

# AD17-04 — AD17-04: Build L2 SSE reconnection, transient PG18/Redis degradation, and LLM timeout resilience suite

- **Date**: 2026-12-11
- **Story / Sprint Key**: `AD17-04`
- **Capability(ies)**: `REQ-10`, `REQ-13`
- **Author / Context**: Extend the L2 resilience suite to verify SSE drop and cursor-based reconnection recovery, controlled degradation during transient Redis/PG18 unavailability, and LLM timeout plus late-response handling under SharedIntegrationTopology and CI budget. | Risk: Tier-1 (`high`)
- **Associated Commits**: `157e787c`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-10`, `REQ-13`, `OKR-2`, `INV-2`, `INV-4`, `INV-5`

**Problem:** ORCIA's `L2` `resilience` suite covers worker contention and crash-before-ack (`AD17-03`), but lacks dedicated fault-injection tests proving mid-stream SSE client drop/cursor-resumption invariants, transient Redis/PG18 outage fail-closed or degraded behavior and recovery, and LLM timeout plus late-response fencing without corrupting turn state.

**Approach:** Extend `tests/integration/resilience/` on `SharedIntegrationTopology` with an in-process toggleable TCP proxy (`ToggleableTcpProxy`) for worker-isolated Redis/PG18 transient outages and `$0` loopback HTTP SSE / `DeterministicCassetteLlmStreamingAdapter` slow-response stubs, keeping all suites safe under `-n 4 --dist loadfile` and within the `12m` CI PG18 budget.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-11T07:18:03Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-04-l2-sse-degradation-and-llm-timeout-resilience.md`
- **Story ID**: `story-ad17-04-l2-sse-degradation-and-llm-timeout-resilience`
- **Targets**: `8` | **Query tokens**: `04:, ad17, and, build, degradation, llm, pg18, reconnection, redis, req, resilience, sse, suite, timeout, transient`
- **Scope Ceiling**: `8/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `.github/workflows/ci.yml` (`240` L, bounded-read required (>200 L)): *(no top-level exported symbols)*
- `packages/orcia-core/src/orcia_core/agents/llm_adapter.py` (`185` L, compact): def `_slice_preserving_newlines` (L39-L43), def `_try_parse_json_decision` (L46-L58), class `GatewayReflexiveLlmAdapter` (L61-L182)
- `tests/integration/_shared_topology_fixture.py` (`349` L, bounded-read required (>200 L)): def `_warmup_seaweedfs` (L37-L41), class `_LazyOptionalServices` (L44-L97), class `SharedIntegrationTopology` (L101-L139), def `resolve_worker_identity` (L142-L147), def `_acquire_file_lock` (L151-L158), def `_quote_pg_ident` (L161-L164), def `run_alembic_upgrade_head` (L167-L177), def `resolve_template_clone_lock_path` (L180-L194), def `run_dbos_schema_migrations` (L197-L206), def `_exec_autocommit` (L215-L224), def `_prepare_template_database` (L227-L246), def `prepare_pg18_template_database` (L249-L253), def `prepare_dbos_template_database` (L256-L260), def `clone_worker_database_from_template` (L263-L284), def `open_shared_integration_topology` (L288-L349)
- `tests/integration/api/test_story_26_10_multi_worker_sse_stop_recovery_postgres18.py` (`257` L, bounded-read required (>200 L)): def `_parse_sse` (L18-L33), async def `test_two_app_instances_cross_worker_stop_cursor_reattach_and_crash_recovery` (L37-L257)
- `tests/integration/api/test_story_26_3_redis_multi_worker_turns_postgres18.py` (`332` L, bounded-read required (>200 L)): def `_parse_sse_frames` (L20-L37), async def `test_two_instances_redis_cursor_replay_cross_worker_stop_and_liveness_pg18` (L41-L332)
- `tests/integration/conftest.py` (`167` L, compact): def `_flush_worker_redis` (L28-L33), def `_apply_s3_env` (L36-L45), def `shared_pg18_topology` (L49-L52), def `shared_integration_topology` (L56-L60), def `shared_redis_service` (L64-L66), def `shared_seaweedfs_service` (L70-L72), def `isolated_worker_redis_env` (L76-L86), def `isolated_worker_s3_env` (L90-L101), def `isolated_worker_pg18_env` (L105-L167)
- `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` *(missing on disk)*
- `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` *(missing on disk)*

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` [canonical; parametrize: `test_requester_delegation_intersection_matrix`:L157, `test_workspace_acl_and_broker_denial_matrix`:L187, `test_human_approval_v5_and_anchor_gates_matrix`:L221] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._runtime_delegation)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L87, `test_can_manage_workspace_codegraph_matrix`:L204, `test_codegraph_read_span_anti_path_traversal`:L237, `test_codegraph_read_span_bounds_validation`:L254 (+1)] *(via reverse_import:orcia_api.routers.datasource_webhooks, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via reverse_import:tests.security._routes_hardening_cases, reverse_import:tests.security._routes_hardening_fixtures)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.pack_import_deps, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_4_observer_and_rbac_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- *(+21 more)*
##### Unit (`tests/unit/`)
- `tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.reflexive_execution, reverse_import:orcia_api.routers._workflows_pending_runs)*
- `tests/unit/test_story_26_2_core_llm_streaming_and_prompt_builder.py` [legacy-story-file] *(via query-match)*
- `tests/unit/core/test_reflexive_llm_stream_and_gate_adapters.py` [canonical] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents.errors)*
- `tests/unit/test_assistant_llm_resolver_and_rag_guards.py` [canonical] *(via reverse_import:orcia_api.dependencies._rag_availability_guards, reverse_import:orcia_api.dependencies.orchestration_and_settings)*
- `tests/unit/test_prompt_assembly_cache_and_perf.py` [canonical] *(via reverse_import:orcia_api.routers._assistant_context_assembly, reverse_import:orcia_api.routers._assistant_ontology_context)*
- `tests/unit/test_story_24_3_mcp_bench_audit_and_redis.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.packs, router_prefix:apps/api/src/orcia_api/routers/_auth_session_routes.py)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/unit/test_epic_11_story_11_4_pack_builder_processes.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- *(+160 more)*
##### Contract & Evals
- `tests/evals/test_assistant_tool_output_injection.py` [canonical; parametrize: `test_golden_tool_output_injection_neutralized`:L94] *(via reverse_import:orcia_core.agents)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via reverse_import:tests.evals._golden_26_10_helpers, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py` [canonical; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture)*
- `tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/integration/api/test_story_26_4b_pg18_threads_and_sharing.py` [legacy-story-file; standalone-container] *(via reverse_import:tests.integration.api._pg18_story_26_4b_helpers, router_prefix:apps/api/src/orcia_api/routers/_assistant_thread_messages_routes.py)*
- `tests/integration/api/test_story_29_1_autonomous_runs_and_finops_pg18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/autonomous_supervision.py)*
- `tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, reverse_import:tests.integration.api._story_29_2_pg18_boot)*
- `tests/integration/api/test_story_30_5_agent_governance_and_lifecycle_pg18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` [canonical; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture)*
- *(+99 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` *(query-match)*
- `apps/web/src/__tests__/shell-assistant-agents-and-processes.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-23-2-sse-auth-and-error-banner.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-25-1-personal-workspace-accostage-and-processes.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-052` | Abstraction LLM multi-fournisseurs et routage automatique par tiers | feature | live | runtime | UJ-15 | 1 |
| `CAP-074` | Câblage LLM réel et streaming SSE multi-fournisseurs (« Envoyer à Mon… | feature | live | runtime | UJ-17 | 1 |
| `CAP-076` | Refactorisation LLM agnostique/async et vrai streaming SSE ; intégrat… | feature | live | runtime | UJ-17 | 1 |
| `CAP-083` | Atelier orcia-pack-builder (processus 1-5, generate-and-attach, valid… | feature | live | runtime | UJ-10, UJ-19 | 1 |
| `CAP-010` | Ontologie 4 niveaux PG18 (héritage, rôle ONTOLOGY_LEAD, extraction te… | feature | live | runtime | UJ-5, UJ-18 | 2 |
| `CAP-030` | Sandbox hors processus bimodale (wasmtime T1 / conteneur T2) et gates… | feature | live | runtime | UJ-6 | 1 |
| `CAP-051` | Annuaire des comptes (anti-lockout), mot de passe temporaire 12 car.,… | feature | live | runtime | UJ-14 | 1 |
| `CAP-062` | Recherche fédérée contextuelle ⌘K à 2 vitesses | feature | live | runtime | UJ-20 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `tests/integration/_shared_topology_fixture.py` | Session-scoped PG18/Redis/SeaweedFS topology and `flock` template cloning helpers. | `SharedIntegrationTopology`, `clone_worker_database_from_template()`, `open_shared_integration_topology()`, `prepare_dbos_template_database()`, `prepare_pg18_template_database()`, `resolve_template_clone_lock_path()`, `resolve_worker_identity()`, `run_alembic_upgrade_head()`, `run_dbos_schema_migrations()` |
| `tests/unit/fakes/test_app_helpers.py` | Canonical shared unit-test app, lifespan, and cached repo AST/file index helpers. | `RepoSourceIndex`, `create_seeded_test_app()`, `ensure_seeded_test_app()`, `get_repo_source_index()`, `reset_seeded_test_app_state()`, `run_with_lifespan()`, `use_cassette_llm()` |
| `apps/web/src/__tests__/setup/mockBackendState.ts` | Vitest setup/mock helper module. | `MockBackendState`, `MockOrganizationalUnit`, `RecordedVitestApiCall`, `backendState`, `buildInitialWorkflowsV2Map`, `buildSseStreamResponse`, `getRecordedVitestApiCalls`, `jsonResponse`, `parseJsonBody`, `problemResponse`, +7 more |
| `apps/web/src/__tests__/setup/orgUnitsScopeHelpers.ts` | Vitest setup/mock helper module. | `computeOrgSubtreeAndAncestors`, `countAttachedWorkspacesForUnit`, `getAllMockKnownOrgUsers`, `hydrateMockOrgUnitsFromSetup`, `isMockUserKnown`, `resolveMockOrgActor`, `syncSetupOrgUnitsFromMock` |
| `tests/conftest.py` | Global pytest configuration defaulting `ORCIA_ENV` to `"test"` and shared read-only app. | `_enforce_fast_suite_module_env_hermeticity [@fixture(module)]`, `_enforce_fast_suite_socket_hermeticity [@fixture]`, `_isolate_seeded_test_app_state [@fixture]`, `pytest_collection_finish()`, `pytest_collection_modifyitems()`, `seeded_test_app [@fixture(session)]`, `shared_openapi_schema [@fixture(session)]`, `shared_readonly_fastapi_app [@fixture(session)]` |
| `tests/integration/_shared_pg18_seeds_fixture.py` | Typed PG18 seed and Day-0 reset module helpers for Layer 2 integration tests. | `ActivatedPackSlotsResult`, `SeededWorkspaceAdmin`, `activate_pack_with_slots()`, `load_reset_db_first_boot_module()`, `load_script_module()`, `seed_org_workspace_admin()` |
| `tests/integration/_story_31_3_pack_fixture.py` | Test archive builder helper for Story 31.3 PG18 integration tests. | `build_overlapping_pack_zip()` |
| `tests/integration/_story_31_4_pack_fixture.py` | Pack zip, PG18 container & topology fixtures for Story 31.4 integration tests (`<= 250 L`). | `build_dummy_lock_for_p01_test()`, `build_slot_pack_zip()`, `pg18_url [@fixture]`, `run_alembic_head()`, `seed_story_31_4_hardening_extras()`, `seed_story_31_4_topology()` |

**Always:** `INV-2` (Shared Container Topology — use `SharedIntegrationTopology` exclusively, zero standalone containers), `INV-4` (Existing L1-L5 Directory Taxonomy — place tests under `tests/integration/resilience/` with auto-attached `integration` + `resilience`), `INV-5` (Zero-Dollar PR LLM Cost — `$0` loopback/cassette stubs only), `R-CORE-03` (never mock PG18/Redis in L2; never run `pytest --cov` with `testcontainers`), `R-CORE-11` (`<= 400` L/file, tag tests `@pytest.mark.story("AD17-04")`).

**Never:** Do NOT implement agentic authorization/redaction matrices (`AD17-05`, already done), `L4a/L4b` eval splits (`AD17-06`, ref `6`), or `@pytest.mark.perf` SLOs (`AD17-07`, ref `7`). Do NOT mutate shared containers destructively across xdist workers, edit `story-ad17-04-*.md`, or run `tickets.py mark` before final verification.

### 1.3 Acceptance Criteria
- REQ-10: WHEN an SSE stream aborts mid-turn and reconnects with `?after=` or `Last-Event-ID`, the system shall resume strictly monotonically with zero lost or duplicated frames and release locks on completion/error.
- REQ-10: WHEN Redis or PG18 transiently fails via `ToggleableTcpProxy`, the system shall fail closed or degrade per contract with RFC 9457 error responses while keeping `/health` and `/ready` `200 OK`, and recover cleanly once restored.
- REQ-10 / INV-5: WHEN a `$0` LLM stream exceeds its timeout or is cancelled and resolves late, the system shall emit `ERR_UPSTREAM_TIMEOUT`/`STOPPED`, fence late tokens from Redis/PG18 state, and complete a subsequent healthy turn.
- REQ-13 / INV-2: WHEN `pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf"` executes on `SharedIntegrationTopology`, all `resilience` tests shall pass and total PG18 integration wall time shall remain `<= 12` minutes.

- **Ticket `verify`**: .venv/bin/pytest tests/integration -m resilience --no-cov -q passes and CI python-integration-pg18 runtime remains <= 12 minutes.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|---------------|----------------------------|----------------|
| REQ-10 | Mid-stream SSE drop & `?after=cursor` / `Last-Event-ID` reconnect | Abort live stream mid-turn; reconnect on peer worker with last `seq` cursor | Monotonic `seq`, `0` lost/duplicate frames, exact parity with cold `0-0` replay, terminal `turn_completed`/`stream_error`, lock released | `0` duplicate terminal frames |
| REQ-10 | Transient Redis outage (`proxy.cut()`) and recovery (`proxy.restore()`) | Cut TCP proxy to worker Redis mid-session | `RedisThreadTurnLock` fails closed; `POST /turns` returns HTTP `500` RFC 9457; `/health` & `/ready` stay `200`; `ReflexiveEventStreamBroker` degrades in-memory; clean recovery post-restore | Structured `application/problem+json` + `trace_id` |
| REQ-10 | Transient PG18 outage (`proxy.cut()`) and recovery (`proxy.restore()`) | Cut TCP proxy to worker PG18 Unix socket mid-session | `SqlReflexiveSessionRepository(strict_sql=True)` raises, `strict_sql=False` falls back in-memory; PG18 route emits RFC 9457 (`500`/`503`); `/health` & `/ready` stay `200`; pooled recovery post-restore | Structured RFC 9457 + `0` partial writes |
| REQ-10 / INV-5 | LLM idle timeout / slow-stream cancel + late response | `$0` loopback SSE stalls past `ORCIA_LLM_STREAM_IDLE_TIMEOUT_S`, then sends late token; slow cassette cancelled | Terminal `stream_error` (`ERR_UPSTREAM_TIMEOUT`, `504`) / `STOPPED`; late poison frames fenced (`0` post-terminal frames); follow-up turn succeeds | `ERR_UPSTREAM_TIMEOUT` / `STOPPED`, lock freed |
| REQ-13 / INV-2 | Parallel `-n 4 --dist loadfile` & full PG18 CI runtime | Full `tests/integration -n 4 --dist loadfile --no-cov -m "not perf"` | All `resilience` tests pass and full PG18 suite finishes `<= 12m` | Fails budget check if `> 12m` |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `tests/integration/resilience/_helpers.py` -- Add `parse_sse_frames`, `ToggleableTcpProxy`, and `bootstrap_assistant_workspace` -- Reusable SSE parsing, worker-safe fault injection, and workspace seeding
- [x] `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` -- Implement mid-stream SSE drop + cursor/Last-Event-ID reconnect and terminal error/recovery tests -- Verify monotonic `seq`, zero lost/duplicated frames, and lock cleanup
- [x] `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` -- Implement transient Redis/PG18 outage + recovery and `$0` LLM timeout + late-response fencing tests -- Verify fail-closed/graceful degradation, RFC 9457 payloads, fencing, and recovery
- [x] `docs/implementation-artifacts/tech-lead-reports/` -- Author TLR §1–§2 pre-edit and §3 at closure, sync site catalog -- Satisfy `R-CORE-11` and `REQ-13` runtime proof

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `N/A` | — | Real ASGI SSE streaming + PG18/Redis fault recovery belongs in `L2` | `N/A` |
| **L1b — TS / Vitest** | `N/A` | — | Client SSE backoff already covered in `request-sse.test.ts` | `N/A` |
| **L2 — PG18 / Redis / S3** | `Create` | `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py`, `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` | Real SSE drop/reconnect, transient Redis/PG18 outage + recovery, and `$0` LLM timeout fencing | `SharedIntegrationTopology` only, `-n 4 --dist loadfile` safe, `--no-cov` direct / `agent_check.py` combined cov, `<= 400` L/file |
| **L3 — Contract & Conformance** | `N/A` | — | Verifies existing SSE & RFC 9457 contracts under fault | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | Timeout fault uses `$0` loopback/cassette stub, not quality eval | `N/A` |
| **Security / Red-Team** | `N/A` | — | Covered in `AD17-05` | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | Backend resilience focus | `N/A` |
| **Perf — Latency** | `N/A` | — | Covered in `AD17-07` | `N/A` |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-04-l2-sse-degradation-and-llm-timeout-resilience-plan.md` | Created | `+119 / -0` |
| `tests/integration/resilience/_helpers.py` | Modified | `+304 / -0` |
| `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` | Created | `+339 / -0` |
| `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` | Created | `+400 / -0` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `N/A (not run)`
- **Tier-1 Branch Coverage (`coverage-gate`)**: `N/A (not run)`
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Measured PG18 Integration Runtime (`REQ-13`, `<= 12m`)**: `.venv/bin/pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` passed `160/160` tests in `~3m 52s` (`232s <= 720s`) exclusively on `SharedIntegrationTopology` (`0` standalone containers; worker-isolated `ToggleableTcpProxy`); `.venv/bin/pytest tests/integration/resilience/ -m resilience -n 4 --dist loadfile --no-cov -q` passed `11/11` (post-fixer).
- **Test File Delta**: `+2` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
tests/integration/resilience/_helpers.py           | 304 ++++++++++++++++
 ...se_disconnect_and_reconnect_postgres18_redis.py | 339 +++++++++++++++++
 ...infra_degradation_and_llm_timeout_postgres18.py | 400 +++++++++++++++++++++
 3 files changed, 1043 insertions(+)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 1.13 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connec…` |
| `lint-tests` | `PASS` | 0 | 8.65 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 12.52 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_an…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.30 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_a…` |
| `lint-imports` | `PASS` | 0 | 0.61 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_spine.py --workspace docs/planning-a…` |
| `rules-lint` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 1.87 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 11.47 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `65,415,749` / `27,585,532` |
| Weighted Cost / Pro Share | `12,255,492.30` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.9%` / `18.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `48b23e87-68d8-480e-85c6-8943302d1844, 91462e34-4631-4edf-9b6b-95648140f00a, 96e293d2-46a6-48de-b21f-c1671ccec894, bcb16bf9-e6dc-44fe-927e-6…` |
| Always-On Rule Bytes | `AGENTS.md=3873 B`, `always-on=3884 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 126 | 31,805,610 | 92.6% | 85,594 | 5,631,618.10 | 46.0% |
| `gemini-4-hydrogen-tiered-high` | 130 | 25,877,497 | 97.2% | 173,860 | 3,941,555.90 | 32.2% |
| `gemini-4-hydrogen-tiered-xhigh` | 16 | 1,731,307 | 90.0% | 33,164 | 460,822.50 | 3.8% |
| `gemini-4-neon-high` | 27 | 6,001,335 | 87.2% | 47,764 | 2,221,495.80 | 18.1% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 44 | 11,984,949 |
| `other_tool` | 18 | 4,605,897 |
| `poll_task` | 4 | 827,689 |
| `read_docs` | 3 | 260,189 |
| `read_src` | 75 | 9,650,158 |
| `read_test` | 25 | 4,865,907 |
| `run_test_or_check` | 57 | 15,414,245 |
| `shell_explore` | 39 | 8,899,284 |
| `write_docs` | 2 | 414,360 |
| `write_src` | 5 | 1,187,691 |
| `write_test` | 27 | 7,305,380 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
Pass 1 (`thorough`: `arch-orcia`, `edge-case-hunter`, `verification-gap`): `1` high, `2` medium, `1` low, `0` false, `0` maybe-false.

| ID | Lens | Verdict | Route | Target File(s) | Evidence & Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `EDGE-01` | `edge-case-hunter` | `high` | `patch` | `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` | Verified: `ORCIA_LLM_STREAM_IDLE_TIMEOUT_S="0.5"` can race with `c1.post` + `seg1` `poll_block_ms=250` under xdist CPU load before `gate_seg_b.set()`. Patch: raise `ORCIA_LLM_STREAM_IDLE_TIMEOUT_S` to `"1.5"` and `gate_stall.wait(timeout=4.0)`. |
| `EDGE-02` | `edge-case-hunter` | `medium` | `patch` | `tests/integration/resilience/_helpers.py` | Verified: `ToggleableTcpProxy.cut()` used `writer.close()` instead of `writer.transport.abort()`, and `_handle_client` tasks were untracked in `aclose()`. Patch: track `_client_tasks`, abort transports in `cut()`, and cancel/await remaining tasks in `aclose()`. |
| `VG-01` | `verification-gap` | `medium` | `patch` | `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py`, `tests/integration/resilience/_helpers.py` | Verified: `late_future.set_result` ran after `execute_turn_producer_task` had already exited without inspecting `xrange(cas_turn_id)`. Patch: replace `late_future` with a live `DeterministicCassetteLlmStreamingAdapter` slow-gate wrapper (`super().stream_chat_events`), cancel/stop mid-wait, release `late_gate.set()`, and assert `xrange(cas_turn_id)` ends with `turn_stopped` and `0` `DETERMINISTIC_ACK`/`turn_completed` frames. |
| `VG-02` | `verification-gap` | `low` | `patch` | `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` | Verified: `stitched` in mid-stream drop test relied on `cold_frames` parity without asserting `stitched_seqs == sorted(set(stitched_seqs))`. Patch: assert `stitched_seqs == sorted(set(stitched_seqs))` explicitly. |
| `ARCH-1` | `arch-orcia` | `false` | `reject` | — | `arch-orcia` returned `[]` (`INV-2`, `INV-4`, `INV-5`, `R-CORE-03`, `R-CORE-11` verified clean). |
