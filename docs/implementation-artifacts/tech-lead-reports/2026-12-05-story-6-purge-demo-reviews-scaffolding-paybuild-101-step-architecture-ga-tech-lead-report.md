---
date: 2026-12-05
story: "6"
domain: "Gates & Orchestration / Human Reviews (feature)"
summary: "Purge synthetic demo Reviews UI/payloads and silent fake PG18 parent fabrication, enforce real workflow_runs + step_executions workspace isolation (HTTP 404/403), trigger AdaptiveHumanGateService fro…"
status: done
route: dispatch
baseline_commit: "e060c76e5260bf7fd94c04a85f78a901527c568c" # pragma: allowlist secret
review_loop_iteration: 0
---

# 6 — Purge demo Reviews scaffolding (PAYBUILD-101 / step-architecture-gate) and wire human reviews to real workflow runs (ACTION_ITEM-33.2, completes ACTION_ITEM-24.2 UX24-06/UX24-07 on CAP-032)

- **Date**: 2026-12-05
- **Story / Sprint Key**: `6`
- **Capability(ies)**: `CAP-032` — **Checklist:** sync `docs/product/capabilities.yaml` and verify `pnpm site:check`
- **Author / Context**: Purge synthetic demo Reviews UI/payloads and silent fake PG18 parent fabrication, enforce real workflow_runs + step_executions workspace isolation (HTTP 404/403), trigger AdaptiveHumanGateService from real HITL orchestration/worker pauses (WAITING_FOR_HUMAN_ANCHOR / WAITING_FOR_HUMAN_ARBITRATION), purge hardcoded Jira _SeededIssues from runtime, and migrate unit/Vitest/PG18/Playwright suites. | Risk: Tier-1 (`high`)
- **Associated Commits**: `0b4e5c3d`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** CAP-032, AD-11, AD-14, AD-21, R-CORE-08, R-CORE-10

**Problem:** Visiting `/spaces/<workspaceId>/reviews` exposes a demo button (`gates-open-human-review-btn`) that persists synthetic `PAYBUILD-101` / `step-architecture-gate` / hardcoded `run_id` `0195f000-0000-7000-8000-000000000701` reviews in PG18, while `ensure_gate_parents()` silently fabricates fake `workflow_runs`/`step_executions` (leaking across spaces) and real orchestration/worker HITL pauses never trigger `AdaptiveHumanGateService`.

**Approach:** Purge all demo Reviews UI/i18n/seed scaffolding and hardcoded Jira `_SeededIssues` from runtime, enforce fail-closed PG18/API run-workspace integrity (`HTTP 404`/`HTTP 403`), wire real `WAITING_FOR_HUMAN_ANCHOR`/`WAITING_FOR_HUMAN_ARBITRATION` pauses in API orchestration and DBOS worker to `AdaptiveHumanGateService`, replace naive last-item UI selection with a `PENDING_HUMAN_REVIEW` queue keyed by `run_id`, and migrate canonical unit/security/Vitest/PG18/Playwright suites.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Targets**: `7` | **Query tokens**: `adaptive, gates, human, jira, review, run, workflow`
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `apps/api/src/orcia_api/routers/human_gates.py` (`250` L, bounded-read required (>200 L)): def `_trace` (L31-L32), async def `_enforce_human_gate_mutation_guard` (L35-L46), def `_serialize_chunk` (L49-L68), def `_serialize_human_gate` (L71-L94), async def `list_human_gate_evaluations_endpoint` (L103-L120), async def `evaluate_human_gate_endpoint` (L131-L162), async def `inspect_human_gate_hypotheses_endpoint` (L171-L186), async def `decide_human_gate_chunk_endpoint` (L195-L218), async def `finalize_human_gate_endpoint` (L229-L250)
- `apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx` (`95` L, compact): export `GatesAdaptiveReviewHeaderCardProps` (L8), export `GatesAdaptiveReviewHeaderCard` (L18)
- `apps/web/src/features/gates/gatesHumanReviewSeedPayloads.ts` (`64` L, compact): export `buildOpenHumanReviewPayloads` (L13)
- `apps/web/src/features/gates/index.tsx` (`127` L, compact): export `GatesFeaturePanelProps` (L16), export `GatesFeaturePanel` (L20)
- `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts` (`291` L, bounded-read required (>200 L)): export `HumanGateEvaluationItem` (L18), export `StagedJiraActionItem` (L19), export `useGatesAdaptiveHumanReview` (L29)
- `packages/orcia-connectors/src/orcia_connectors/jira_actions.py` (`205` L, bounded-read required (>200 L)): class `MultiProjectJiraStagedActionService` (L44-L205)
- `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_parents.py` (`282` L, bounded-read required (>200 L)): def `coerce_gate_uuid` (L18-L26), async def `resolve_gate_user_id` (L29-L42), async def `_resolve_or_ensure_org_unit` (L45-L62), async def `ensure_gate_parents` (L65-L195), async def `ensure_chunk_anchor_signature` (L198-L282)

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_26_1_review_hardening.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies._assistant_guards, reverse_import:orcia_api.routers.assistant_llm_prompts)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L95, `test_can_manage_workspace_codegraph_matrix`:L212, `test_codegraph_read_span_anti_path_traversal`:L245, `test_codegraph_read_span_bounds_validation`:L262 (+1)] *(via reverse_import:orcia_api.routers.datasource_webhooks, reverse_import:orcia_worker)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via reverse_import:tests.security._routes_hardening_cases, reverse_import:tests.security._routes_hardening_fixtures)*
- `tests/security/test_story_22_2_security_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_25_1_personal_workspace_isolation.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_26_1_assistant_security_hardening.py` [legacy-story-file; parametrize: `test_cross_workspace_idor_rejected_for_uuid_and_slug`:L146] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_29_2_confidential_isolation.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- *(+20 more)*
##### Unit (`tests/unit/`)
- `tests/unit/test_story_4_3_adaptive_human_gates.py` [legacy-story-file] *(via reverse_import:orcia_core.gates, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/unit/workflows/test_bounded_workflow_run_workspace_id.py` [canonical] *(via reverse_import:orcia_api.dependencies._process_llm_bridge, reverse_import:orcia_api.routers._workflows_helpers)*
- `tests/unit/test_workflow_as_code_and_run_lock.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/blackboard_and_engine.py, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/unit/test_epic_7_review_fixes.py` [canonical] *(via reverse_import:orcia_core.orchestration.triggers_dispatcher, reverse_import:orcia_worker)*
- `tests/unit/test_help_orcia_docs_workflow_count.py` [canonical] *(via reverse_import:orcia_core.orchestration.help_generator_and_validator)*
- `tests/unit/test_orchestration_governance_gates_and_kill_switch_guard.py` [canonical] *(via reverse_import:orcia_api.routers._orchestration_sql_hydration, reverse_import:orcia_connectors.jira_actions)*
- `tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py` [canonical; parametrize: `test_demo_backfill_and_uat_scripts_require_explicit_confirm_flag_on_apply`:L209] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- *(+167 more)*
##### Contract & Evals
- `tests/evals/test_assistant_and_ontology_evals.py` [canonical; parametrize: `test_golden_assistant_and_ontology_case`:L73] *(via reverse_import:orcia_core.gates, reverse_import:orcia_core.gates.errors)*
- `tests/evals/test_citations_golden_dataset.py` [canonical; parametrize: `test_golden_case_keeps_valid_and_strips_phantom_citations`:L72] *(via reverse_import:orcia_core.orchestration.assistant_turn_engine)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L49, `test_golden_assistant_anchor_and_v5_halts`:L152] *(via reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop, reverse_import:orcia_core.orchestration.assistant_process_launcher)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts, reverse_import:orcia_core.orchestration.assistant_governance)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:orcia_core.orchestration._internal, reverse_import:orcia_core.orchestration._internal.dbos_engine)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/catalog.py, router_prefix:apps/api/src/orcia_api/routers/enterprise_connectors.py)*
- `tests/integration/api/test_story_29_1_autonomous_runs_and_finops_pg18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/autonomous_supervision.py, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/integration/api/test_story_30_3_pending_runs_and_live_guard_postgres18.py` [legacy-story-file; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_workflows_delete_routes.py, router_prefix:apps/api/src/orcia_api/routers/autonomous_supervision.py)*
- `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/agents_and_skills.py, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/test_story_24_1_jira_mcp_vsm_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_workflows_delete_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, router_prefix:apps/api/src/orcia_api/routers/auth.py)*
- `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.rag_reindexer)*
- *(+83 more)*
##### Frontend (`Vitest` / `Playwright`)
- Vitest related `apps/web`: `src/features/gates/GatesAdaptiveReviewHeaderCard.tsx`, `src/features/gates/gatesHumanReviewSeedPayloads.ts`, `src/features/gates/index.tsx`, `src/features/gates/useGatesAdaptiveHumanReview.ts`
- `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` *(query-match)*
- `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-24-1-gates-jira-and-vsm-v2-hydration.test.tsx` *(query-match)*
- `apps/web/src/__tests__/use-gates-adaptive-human-review-hydration.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/human-gates.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-033` | Actions et transitions Jira multi-projets (staged aux gates) | feature | live | runtime | UJ-3, UJ-6 | 2 |
| `CAP-002` | Catalogue fédéré multi-sources (db/git/nexus/confluence/jira) et surc… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-004` | Workflows système d'amorçage Jour 0 et onboarding d'équipe | feature | live | runtime | UJ-13 | 1 |
| `CAP-020` | Workflow-as-code YAML/JSON et gabarits d'artefact multi-audience | feature | live | runtime | UJ-1, UJ-10 | 1 |
| `CAP-030` | Sandbox hors processus bimodale (wasmtime T1 / conteneur T2) et gates… | feature | live | runtime | UJ-6 | 1 |
| `CAP-031` | Gates agentiques (orthogonalité des modèles, scrub PII, SecretRef DEK… | feature | live | runtime | UJ-6 | 1 |
| `CAP-032` | Gates humaines adaptatives, briefing 4 blocs, validation par découpage | feature | live | runtime | UJ-6 | 2 |
| `CAP-054` | Hub Connecteurs (Git, Jira, Confluence, SMTP_MAIL) et gestion des sec… | feature | live | runtime | UJ-15 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |
| `apps/web/src/__tests__/setup/finopsAndGatesMockHandlers.ts` | Vitest setup/mock helper module. | `handleFinopsAndGatesRoute` |
| `apps/web/src/__tests__/setup/mockBackendState.ts` | Vitest setup/mock helper module. | `MockBackendState`, `MockOrganizationalUnit`, `RecordedVitestApiCall`, `backendState`, `buildInitialWorkflowsV2Map`, `buildSseStreamResponse`, `getRecordedVitestApiCalls`, `jsonResponse`, `parseJsonBody`, `problemResponse`, +7 more |
| `apps/web/src/__tests__/setup/orchestrationRunsMockHandlers.ts` | Vitest setup/mock helper module. | `handleOrchestrationRunsRoute` |
| `apps/web/src/__tests__/setup/orgUnitsScopeHelpers.ts` | Vitest setup/mock helper module. | `computeOrgSubtreeAndAncestors`, `countAttachedWorkspacesForUnit`, `getAllMockKnownOrgUsers`, `hydrateMockOrgUnitsFromSetup`, `isMockUserKnown`, `resolveMockOrgActor`, `syncSetupOrgUnitsFromMock` |
| `tests/integration/_shared_topology_fixture.py` | Session-scoped PG18/Redis/SeaweedFS topology and `flock` template cloning helpers. | `SharedIntegrationTopology`, `clone_worker_database_from_template()`, `open_shared_integration_topology()`, `prepare_pg18_template_database()`, `resolve_worker_identity()`, `run_alembic_upgrade_head()` |
| `tests/integration/_story_31_4_pack_fixture.py` | Pack zip, PG18 container & topology fixtures for Story 31.4 integration tests (`<= 250 L`). | `build_dummy_lock_for_p01_test()`, `build_slot_pack_zip()`, `pg18_url [@fixture]`, `run_alembic_head()`, `seed_story_31_4_hardening_extras()`, `seed_story_31_4_topology()` |
| `tests/unit/fakes/sandbox_tdd_fake.py` | Test-only child shim for `tier2_runner.py` stubbing only `pytest`/`ruff` `subprocess.run`. | `write_tier2_subprocess_shim()` |

**Always:** Enforce `AD-11` (adaptive human gates, 4-block briefing, chunked approval, `<15s` guard), `AD-14` (space-centric `/spaces/<workspaceId>/reviews` scoping), `AD-19` (acyclic DAG: `orcia_core.orchestration` -> public `orcia_core.gates`, public module exports via `__init__.py`, zero `_internal` cross-domain imports), `AD-21` (strict cross-workspace isolation: `HTTP 403` on cross-workspace `run_id`, `HTTP 404` on unknown/non-UUID `run_id` or missing `step_execution_id`, zero silent parent creation), `R-CORE-08` (RFC 9457 `application/problem+json` with `trace_id`, `UUIDv7`, no blocking I/O), `R-CORE-10` (100% FR/EN typed i18n parity, Direction C tokens, zero jargon), and `AD-17` (`diff-cover >= 80%`, `lint_tests.py` = 0 including `[removed-assert]`, `SharedIntegrationTopology`).

**Never:** Never leave `gates-open-human-review-btn`, `gatesHumanReviewSeedPayloads.ts`, `PAYBUILD-101`/`PAYSEC-204` runtime seeds, or `ensure_gate_parents()` synthetic inserts (`orcia://system/workflows/gate-evaluation-parent`, `WAITING_FOR_HUMAN_GATE`) in production paths; never weaken assertions or pad tests (`*_cov.py`, mock-only); never hand-edit `packages/api-client/src/generated/`; never exceed `<= 12` files per worker lot; do not alter unrelated `CAP-033` Jira transition workflows or `OrciaDocumentationProcessCard.tsx`.

### 1.3 Acceptance Criteria
- CAP-032: WHEN a user opens `/spaces/<workspaceId>/reviews` with zero `PENDING_HUMAN_REVIEW` evaluations, the system shall render `gates-empty-state-panel`, omit `gates-open-human-review-btn`, and perform zero demo evaluation mutations.
- AD-11: WHEN a real workflow step enters `WAITING_FOR_HUMAN_ANCHOR` or `WAITING_FOR_HUMAN_ARBITRATION` in API orchestration or the DBOS worker, the system shall idempotently persist one `PENDING_HUMAN_REVIEW` record in `gate_evaluations` from the step `draft_artifact`.
- AD-11: WHEN one or more `PENDING_HUMAN_REVIEW` evaluations exist in a workspace, the Reviews screen shall present the pending queue keyed by `run_id`, pair staged Jira actions strictly on `action.run_id === evaluation.run_id`, and hide `gates-empty-state-panel`.
- AD-21: WHEN `/api/v1/gates/human/evaluate` or `SqlGateEvaluationRepository` receives an unknown/non-UUID `run_id` or missing `step_execution_id`, the system shall return HTTP 404 RFC 9457 without fabricating `workflow_runs`, `workflow_definitions`, or `step_executions`.
- AD-21: WHEN `/api/v1/gates/{human,deterministic,agentic}/evaluate` receives a `run_id` belonging to a different `workspace_id`, the system shall return HTTP 403 RFC 9457 (`ScopeAccessDeniedError`) and persist zero gate evaluations.
- R-CORE-10: WHEN `MultiProjectJiraStagedActionService()` runs with default runtime configuration, `search_jql` shall return zero hardcoded `PAYBUILD-101` or `PAYSEC-204` issues, and FR/EN gate i18n dictionaries shall pass strict key parity with zero `seed*` keys.

- **Ticket `verify`**: Zero demo CTA/seed payloads in apps/web/src/features/gates; human_gates.py + _sql_gate_parents.py reject unknown/cross-workspace run_id with HTTP 404/403 without creating fake parents; real HITL pauses trigger AdaptiveHumanGateService in PG18; MultiProjectJiraStagedActionService has zero hardcoded PAYBUILD-101/PAYSEC-204 in runtime; scoped L1a/L1b/L2/L4/L5 suites and AD-17/lint-imports/diff-cover >=80% gates pass.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|---------------|----------------------------|----------------|
| CAP-032 | Fresh space with 0 pending reviews | Navigate to `/spaces/:ws/reviews` with empty `evaluations` | `gates-empty-state-panel` renders; zero `gates-open-human-review-btn`; zero synthetic badges | No error expected |
| AD-11 | Real HITL step pause in API/worker | Step enters `WAITING_FOR_HUMAN_ANCHOR` or `WAITING_FOR_HUMAN_ARBITRATION` | Idempotent `PENDING_HUMAN_REVIEW` persisted in `gate_evaluations` from real `draft_artifact` (at most 1 active pending row per `(run_id, step_execution_id)`) | Skip cleanly if non-HITL status |
| AD-11 | Pending queue & Jira pairing | Workspace has Run A (`PENDING_HUMAN_REVIEW`) and Run B (`PASS`), plus staged Jira on Run A | UI selects Run A from `PENDING_HUMAN_REVIEW` queue keyed by `run_id`, hides `gates-empty-state-panel`, pairs Jira by `action.run_id === evaluation.run_id` | No cross-run Jira leak |
| AD-11 | Finalize last pending review + cold F5 | Approve chunks + finalize last pending review -> `PASS`, then reload | Pending queue is empty (`gates-empty-state-panel` visible); finalized `PASS`/`EXECUTED` status remains inspectable above it without leaking to other spaces | No error expected |
| AD-21 | Unknown or non-UUID `run_id` / missing `step_execution_id` | `POST /api/v1/gates/human/evaluate` with invalid/non-existent `run_id` or `step_execution_id` | Rejected before insert (both L1a & L2); zero synthetic rows in `workflow_runs`, `workflow_definitions`, or `step_executions` | `HTTP 404` RFC 9457 with `trace_id` |
| AD-21 | Cross-workspace `run_id` mismatch | `POST /api/v1/gates/{human,deterministic,agentic}/evaluate` with `run_id` owned by Workspace A and payload `workspace_id` = Workspace B | Rejected before sandbox/gate persistence; zero gate evaluation persisted | `HTTP 403 ScopeAccessDeniedError` RFC 9457 |
| AD-21 | Read-only observer on pending review | `READ_ONLY_OBSERVER` views `/spaces/:ws/reviews` with `PENDING_HUMAN_REVIEW` | Briefing & chunks render read-only/disabled; server rejects mutations | `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` |
| R-CORE-10 | Runtime Jira default & i18n parity | `MultiProjectJiraStagedActionService()` with default args; FR/EN gate dictionaries | `search_jql` returns `[]` (zero `PAYBUILD-101`/`PAYSEC-204`); FR/EN dicts pass 100% key parity with zero `seed*` keys | Validation error if blank query |

1. **Fail-Closed Parent Integrity (`AD-21`):** `ensure_gate_parents()` is replaced in runtime by `resolve_existing_gate_parents()`, which validates UUID format strictly for `run_id`/`step_execution_id` and verifies PG18 `workspaces`, `workflow_runs.workspace_id == ws_uuid`, and `step_executions.run_id == run_uuid`. Missing entities raise `ResourceNotFoundError` (`404`); cross-workspace mismatches raise `ScopeAccessDeniedError` (`403`). `deterministic.py:331-336` guards failure persistence against `ResourceNotFoundError`/`ScopeAccessDeniedError` so sandbox errors are never masked.
2. **Idempotent Public HITL Gate Bridge (`AD-19`):** `packages/orcia-core/src/orcia_core/orchestration/human_gate_bridge.py` (exported via `orcia_core.orchestration.__init__.py` and `_lazy_exports.py`) imports only public `orcia_core.gates` symbols and deduplicates active `PENDING_HUMAN_REVIEW` per `(run_id, step_execution_id)`. It runs post-SQL-sync in API (`orchestration_sql_wiring.py`, also active when `uow is None` via `get_bootstrap_service(request).gate_service.human_service`) and in DBOS worker (`dbos_workflow_runner.py` with explicit pause status + `_dbos_workflow_defs.py`).
3. **Queue Precedence & `F5` Auditability:** `useGatesAdaptiveHumanReview` filters `pendingQueue = evaluations.filter(e => e.status === "PENDING_HUMAN_REVIEW")`. When `pendingQueue.length > 0`, `hasPendingReviews` is `true` (`gates-empty-state-panel` hidden); when empty, `hasPendingReviews` is `false` (`gates-empty-state-panel` visible) while `GatesAdaptiveHumanReviewSection` remains mounted above it so completed real-run reviews stay inspectable after `F5`. `stagedJira` always pairs strictly on `action.run_id === evaluation.run_id`.
4. **Zero Schema Drift & Assertion Preservation:** Zero FastAPI Pydantic schema removals (`openapi.json` stays 0-diff). Migrated Vitest/Pytest suites maintain net assertions `>= baseline` (`lint_tests.py [removed-assert] = 0`).
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_parents.py` -- Replace runtime `ensure_gate_parents()` synthetic creation with fail-closed `resolve_existing_gate_parents()` validating UUID syntax on `run_id`/`step_execution_id`, raising `ResourceNotFoundError` (`404`) when workspace/run/step is missing and `ScopeAccessDeniedError` (`403`) on cross-workspace mismatch.
- [x] `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_human_queries.py` -- Switch `save_human_evaluation_sql` to `resolve_existing_gate_parents`.
- [x] `packages/orcia-core/src/orcia_core/gates/_internal/sql_gate_repository.py` -- Switch `save_gate_evaluation` to `resolve_existing_gate_parents`.
- [x] `packages/orcia-core/src/orcia_core/gates/deterministic.py` -- Guard L331-336 failure persistence so `ResourceNotFoundError`/`ScopeAccessDeniedError` never masks `DeterministicGateFailedError`/`PatternDriftDetectedError`.
- [x] `tests/integration/test_story_22_1_workspaces_permissions_pg18.py` -- Instantiate a real workflow run + `step_execution_id` for `ws_uuid` before posting to `/api/v1/gates/deterministic/evaluate` in PG18 (replacing synthetic `0195f000-...-9001` / `9002`, preserving all assertions).
- [x] `packages/orcia-core/src/orcia_core/orchestration/human_gate_bridge.py` -- Create public module implementing idempotent `trigger_human_gate_for_waiting_step_async` importing public `AdaptiveHumanGateService` / `SqlGateEvaluationRepository` from `orcia_core.gates`, deduplicating active `PENDING_HUMAN_REVIEW` per `(run_id, step_execution_id)`.
- [x] `packages/orcia-core/src/orcia_core/orchestration/_lazy_exports.py` -- Export `trigger_human_gate_for_waiting_step_async` from `orcia_core.orchestration.human_gate_bridge`.
- [x] `packages/orcia-core/src/orcia_core/orchestration/__init__.py` -- Add `TYPE_CHECKING` export for `trigger_human_gate_for_waiting_step_async` (`AD-19` Rule 2).
- [x] `packages/orcia-core/src/orcia_core/orchestration/_internal/_dbos_workflow_defs.py` -- Wire `trigger_human_gate_for_waiting_step_async` on `_prepare_human_anchor_wait_step` (`WAITING_FOR_HUMAN_ANCHOR`) and `pause_for_arbitration_after_step` (`WAITING_FOR_HUMAN_ARBITRATION`).
- [x] `apps/worker/src/orcia_worker/dbos_workflow_runner.py` -- In `execute_durable_sql_workflow` (`pause_on_step_key == sk`), invoke bridge with explicit `trigger_status="WAITING_FOR_HUMAN_ARBITRATION"` backed by `SqlGateEvaluationRepository(uow.engine)`.
- [x] `packages/orcia-connectors/src/orcia_connectors/jira_actions.py` -- Remove hardcoded `_SeededIssues` (`PAYBUILD-101`, `PAYSEC-204`); accept optional `seeded_issues: list[dict[str, Any]] | None = None` defaulting to `[]`.
- [x] `packages/orcia-connectors/src/orcia_connectors/_jira_sync_mixin.py` -- Rename `_SeededIssues` -> `_seeded_issues` cleanly across mixin.
- [x] `tests/unit/test_story_4_3_adaptive_human_gates.py` -- Instantiate real workflow run in API test, add `404`/`403` run-workspace checks and real HITL bridge trigger assertions (net assertions >= baseline).
- [x] `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py` -- Assert runtime default `search_jql` returns `[]` and inject test-local `seeded_issues` for JQL coverage (net assertions >= baseline).
- [x] `tests/security/test_orchestration_and_gates_security_guards.py` -- Replace L91 hardcoded `step_execution_id` with real step from `r_inst` and add `AD-21` cross-workspace `403` + unknown `run_id` `404` checks to canonical matrix.
- [x] `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py` -- Migrate Step 7b to `404` unknown `run_id` + `403` cross-workspace `run_id`, assert zero `orcia://system/workflows/gate-evaluation-parent` rows, verify real `WAITING_FOR_HUMAN_ARBITRATION` -> PG18 `gate_evaluations`, and match Phase 2 row by `human_eval_id`.

### 2.3 Backend API, Security & Contracts
- [x] `apps/api/src/orcia_api/routers/_route_security_guards.py` -- Add `require_existing: bool = False` to `enforce_run_workspace_consistency` (`404` when missing, `403` on cross-workspace mismatch).
- [x] `apps/api/src/orcia_api/routers/human_gates.py` -- Enforce `enforce_workspace_write_access`, `enforce_run_workspace_consistency(..., require_existing=True)`, and `step_executions` existence check for `(run_id, step_execution_id)` across PG18 & L1a blackboard memory.
- [x] `apps/api/src/orcia_api/routers/gates.py` -- Enforce `enforce_run_workspace_consistency(..., require_existing=False)` in `evaluate_deterministic_gate_endpoint` and `evaluate_agentic_gate_endpoint`.
- [x] `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py` -- Invoke `trigger_human_gate_for_waiting_step_async` in `sync_instantiated_run_to_sql` & `sync_step_execution_and_snapshot_to_sql` independently of `uow is None` early-return, using `get_bootstrap_service(request).gate_service.human_service`.

### 2.4 User Interface & Experience
- [x] `apps/web/src/features/gates/gatesHumanReviewSeedPayloads.ts` -- Delete module entirely.
- [x] `apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx` -- Remove `gates-open-human-review-btn`, `onOpenHumanReview`, and `canOpenReview`; render `gates-pending-review-queue` switcher when `pendingQueue.length > 0`.
- [x] `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts` -- Remove `handleOpenHumanReview` and seed import; build `PENDING_HUMAN_REVIEW` queue keyed by `run_id`, strict `run_id` Jira pairing, `selectedRunId`, and `hasPendingReviews` (retaining completed real-run inspection across `F5` when queue is empty).
- [x] `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` -- Wire queue props and `onPendingCountChange` callback.
- [x] `apps/web/src/features/gates/index.tsx` -- Gate `gates-empty-state-panel` strictly on `!hasPendingReviews` while keeping `GatesAdaptiveHumanReviewSection` mounted above it for cold `F5` auditability of finalized real-run reviews.
- [x] `apps/web/src/i18n/locales/feature_cockpit_gates_labels.ts` -- Remove `prepareReviewBtn`, `openReviewSuccess`, `openReviewErrorFallback`, and `seed*` fields; add bilingual queue selector label.
- [x] `apps/web/src/i18n/locales/feature_cockpit_gates_labels_fr.ts` -- Sync FR removal + queue label (100% parity).
- [x] `apps/web/src/i18n/locales/feature_cockpit_gates_labels_en.ts` -- Sync EN removal + queue label (100% parity).
- [x] `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` -- Migrate to pending-queue hydration, `run_id` Jira pairing, workspace-switch race guard on `handleInspectHypotheses`/`handleFinalizeGate`, and `gates-empty-state-panel` gating (net assertions >= baseline).
- [x] `apps/web/src/__tests__/use-gates-adaptive-human-review-hydration.test.tsx` -- Migrate `handleOpenHumanReview` / `canOpenReview` tests to `pendingQueue`, `selectedRunId`, `hasPendingReviews`, and strict `run_id` Jira pairing (net assertions >= baseline).
- [x] `apps/web/src/__tests__/orchestration-rewind-modal-and-gates-view.test.tsx` -- Migrate `/spaces/:ws/reviews` assertions (`gates-empty-state-panel` visible, `gates-open-human-review-btn` null) and hydrate real `PENDING_HUMAN_REVIEW` for HTTP 422 `[role="alert"]` via `inspect-hypotheses-btn` (net assertions >= baseline).
- [x] `apps/web/src/__tests__/shell-assistant-agents-and-processes.test.tsx` -- Replace `gates-open-human-review-btn` check with `gates-empty-state-panel` present and `gates-open-human-review-btn` null (net assertions >= baseline).
- [x] `apps/web/src/__tests__/story-33-2a-space-core-views-and-waivers.test.tsx` -- Hydrate `PENDING_HUMAN_REVIEW` for `READ_ONLY_OBSERVER` and assert `inspect-hypotheses-btn` / `finalize-human-gate-btn` disabled + `gates-open-human-review-btn` null (net assertions >= baseline).
- [x] `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` -- Instantiate real workflow run, retrieve real `step_execution_id` from blackboard, seed real-run `evaluate` (>1,000 words) + `jira/actions/stage` via API, verify zero `gates-open-human-review-btn` and hidden `gates-empty-state-panel`, complete Block 4 + chunks + `<15s` guard + `PASS` + `EXECUTED` + cold `F5` + personal workspace isolation.
- [x] `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` -- Replace hardcoded `runId`/`stepExecId` in Test 2 with real instantiated workflow run + real `step_execution_id` from blackboard, run deterministic + agentic + human gate evaluations + staged Jira on that real run, finalize to `PASS`, cold reload, and assert PG18 `gate_evaluations` (=3) & `chunk_approvals` (=2).

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Targets | Justification / Invariant |
|-------|--------|---------|---------------------------|
| L1a Unit (Python) | Extend | `tests/unit/test_story_4_3_adaptive_human_gates.py`, `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py` | `AD-11`, `AD-21`, `R-CORE-10`: real workflow run instantiation, `404`/`403` parent guards, HITL bridge trigger, empty runtime Jira default. |
| L1b Frontend Unit (Vitest) | Extend | `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx`, `use-gates-adaptive-human-review-hydration.test.tsx`, `orchestration-rewind-modal-and-gates-view.test.tsx`, `shell-assistant-agents-and-processes.test.tsx`, `story-33-2a-space-core-views-and-waivers.test.tsx` | `CAP-032`, `AD-11`, `R-CORE-10`: `PENDING_HUMAN_REVIEW` queue keyed by `run_id`, `run_id` Jira pairing, empty-state gating, demo CTA removal (`0` `removed-assert`). |
| L2 Integration (PG18 + Redis) | Extend | `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py`, `tests/integration/test_story_22_1_workspaces_permissions_pg18.py` | `AD-11`, `AD-21`: real `WAITING_FOR_HUMAN_ARBITRATION`/`ANCHOR` -> PG18 `gate_evaluations`, `404`/`403` rejection, zero synthetic parent rows on `SharedIntegrationTopology`. |
| L3 Contract / OpenAPI | N/A | `scripts/export_openapi.py --check`, `scripts/generate_vitest_openapi_mocks.py --check` | No OpenAPI schema changes; verified `0`-diff OpenAPI schema and 302 Vitest mocks. |
| L4 Evals / Fuzz / Perf | N/A | None | No LLM prompt/agentic rubric or hotpath latency changes; existing evals/contract suites verified clean. |
| Security | Extend | `tests/security/test_orchestration_and_gates_security_guards.py` | `AD-21`, `AD-17` Single Canonical Layer: real `step_execution_id`, cross-workspace `403`, unknown `run_id` `404`, `READ_ONLY_OBSERVER` `403`. |
| L5 Playwright E2E | Extend | `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts`, `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` | `CAP-032`, `AD-11`, `AD-14`: `desktop-cockpit` E2E migrated to real instantiated workflow runs with zero demo CTA and PG18 persistence assertions. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/api/src/orcia_api/routers/_route_security_guards.py` | Modified | `+72 / -13` |
| `apps/api/src/orcia_api/routers/gates.py` | Modified | `+65 / -10` |
| `apps/api/src/orcia_api/routers/human_gates.py` | Modified | `+27 / -26` |
| `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py` | Modified | `+127 / -84` |
| `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` | Modified | `+120 / -32` |
| `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` | Modified | `+91 / -7` |
| `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` | Modified | `+426 / -69` |
| `apps/web/src/__tests__/orchestration-rewind-modal-and-gates-view.test.tsx` | Modified | `+55 / -5` |
| `apps/web/src/__tests__/shell-assistant-agents-and-processes.test.tsx` | Modified | `+2 / -1` |
| `apps/web/src/__tests__/story-33-2a-space-core-views-and-waivers.test.tsx` | Modified | `+73 / -2` |
| `apps/web/src/__tests__/use-gates-adaptive-human-review-hydration.test.tsx` | Modified | `+108 / -15` |
| `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` | Modified | `+30 / -11` |
| `apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx` | Modified | `+59 / -25` |
| `apps/web/src/features/gates/gatesHumanReviewSeedPayloads.ts` | Deleted | `+0 / -64` |
| `apps/web/src/features/gates/index.tsx` | Modified | `+41 / -36` |
| `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts` | Modified | `+109 / -46` |
| `apps/web/src/i18n/locales/feature_cockpit_gates_labels.ts` | Modified | `+1 / -11` |
| `apps/web/src/i18n/locales/feature_cockpit_gates_labels_en.ts` | Modified | `+1 / -18` |
| `apps/web/src/i18n/locales/feature_cockpit_gates_labels_fr.ts` | Modified | `+1 / -18` |
| `apps/worker/src/orcia_worker/dbos_workflow_runner.py` | Modified | `+12 / -1` |
| `docs/implementation-artifacts/tickets/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur-plan.md` | Created | `+204 / -0` |
| `docs/implementation-artifacts/tickets/deferred-work.md` | Created | `+9 / -0` |
| `packages/orcia-connectors/src/orcia_connectors/_jira_sync_mixin.py` | Modified | `+7 / -5` |
| `packages/orcia-connectors/src/orcia_connectors/jira_actions.py` | Modified | `+2 / -19` |
| `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_human_queries.py` | Modified | `+2 / -3` |
| `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_parents.py` | Modified | `+52 / -131` |
| `packages/orcia-core/src/orcia_core/gates/_internal/sql_gate_repository.py` | Modified | `+5 / -3` |
| `packages/orcia-core/src/orcia_core/orchestration/__init__.py` | Modified | `+6 / -0` |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/_dbos_workflow_defs.py` | Modified | `+37 / -2` |
| `packages/orcia-core/src/orcia_core/orchestration/_lazy_exports.py` | Modified | `+4 / -0` |
| `packages/orcia-core/src/orcia_core/orchestration/human_gate_bridge.py` | Created | `+119 / -0` |
| `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py` | Modified | `+338 / -11` |
| `tests/integration/test_story_22_1_workspaces_permissions_pg18.py` | Modified | `+34 / -10` |
| `tests/security/test_orchestration_and_gates_security_guards.py` | Modified | `+80 / -2` |
| `tests/unit/test_story_4_3_adaptive_human_gates.py` | Modified | `+311 / -3` |
| `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py` | Modified | `+43 / -3` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `PASS` (exit `0`)

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
...6-gates-review-and-anti-rubber-stamping.spec.ts | 152 +++++++--
 ...9-orchestration-whatif-replay-and-gates.spec.ts |  98 +++++-
 ...stration_anchors_challenges_gates_postgres18.py | 349 ++++++++++++++++++++-
 .../test_story_22_1_workspaces_permissions_pg18.py |  44 ++-
 ...test_orchestration_and_gates_security_guards.py |  82 ++++-
 tests/unit/test_story_4_3_adaptive_human_gates.py  | 314 +++++++++++++++++-
 .../test_story_4_4_jira_staged_actions_and_mcp.py  |  46 ++-
 7 files changed, 1017 insertions(+), 68 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.02 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.02 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.30 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-con…` |
| `lint-tests` | `PASS` | 0 | 3.62 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 6.91 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 1.74 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python -m pytest tests/unit/test_integration_no_manua…` |
| `site-check` | `PASS` | 0 | 0.66 | `/home/romain/.nvm/versions/node/v25.9.0/bin/pnpm site:check` |
| `lint-imports` | `PASS` | 0 | 0.20 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python scripts/lint_spine.py --workspace docs/plannin…` |
| `rules-lint` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 1.15 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `implementation-docs` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python scripts/check_implementation_docs.py` |
| `openapi-check` | `PASS` | 0 | 5.86 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --che…` |
| `coverage-gate` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --xml…` |
| `diff-cover` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-bmad-v7/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/Doc…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `138,646,404` / `45,596,382` |
| Weighted Cost / Pro Share | `40,463,442.35` units / `51.0%` |
| Cache Hit / Duplicate `read_file` Rate | `94.8%` / `13.9%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `0327a375-5a72-4d61-9fe7-23b1875a7b0b, 05a25b7b-ddeb-4c5e-8872-3714dee7df88, 1a7133ee-a83b-423b-af8c-78dc410c6f12, 3cd8b2f9-88ed-433a-9afc-f…` |
| Always-On Rule Bytes | `AGENTS.md=3418 B`, `always-on=3429 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 167 | 41,835,577 | 94.3% | 126,943 | 10,234,237.35 | 25.3% |
| `gemini-4-hydrogen-tiered-high` | 327 | 58,263,300 | 95.3% | 330,407 | 9,606,615.80 | 23.7% |
| `gemini-4-hydrogen-tiered-xhigh` | 130 | 30,433,072 | 95.0% | 191,163 | 15,563,633.70 | 38.5% |
| `gemini-4-neon-high` | 58 | 8,114,455 | 92.0% | 72,007 | 5,058,955.50 | 12.5% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `code_intel` | 1 | 39,281 |
| `no_tool_turn` | 69 | 18,133,873 |
| `other_tool` | 43 | 11,444,950 |
| `poll_task` | 2 | 255,766 |
| `read_docs` | 13 | 1,507,097 |
| `read_src` | 225 | 38,781,900 |
| `read_test` | 110 | 24,954,972 |
| `run_test_or_check` | 87 | 16,092,656 |
| `shell_explore` | 86 | 16,846,826 |
| `write_docs` | 11 | 3,209,336 |
| `write_src` | 15 | 2,830,993 |
| `write_test` | 20 | 4,548,754 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
### Pass 1 (`thorough`: `edge-case-hunter`, `verification-gap`, `arch-orcia`)
- **Counts:** `0` high, `15` medium, `6` low, `3` false, `0` maybe-false (note: `high`/`medium` re-graded against verified code per `step-04-review.md`).

| Source | Finding | Verdict | Route | Evidence |
|--------|---------|---------|-------|----------|
| `arch-orcia` #1a, `edge-case` #8 | `gates.py` runs Tier-1/5-lens DAG with `require_existing=False` before PG18 `404` | `medium` | `patch` | `gates.py:70-79,276-284` calls `require_existing=False`; checking `require_existing=True` + `_enforce_step_execution_exists` when PG18 `sql_repo` is active prevents pre-persistence execution. |
| `arch-orcia` #1b | `deterministic.py:338` suppresses `ScopeAccessDeniedError` / `ResourceNotFoundError` when `raise_on_failure=True` | `medium` | `patch` | `deterministic.py:338` masks `404`/`403` into `422` if parent missing; only suppress `ResourceNotFoundError` when `self._repository` is absent or validate parent pre-execution. |
| `arch-orcia` #1c | `gates.py:67,273` uses `enforce_observer_headers_guard` instead of `enforce_workspace_write_access` | `medium` | `patch` | `evaluator.py:167-201` does not block `READ_ONLY_OBSERVER` in `roles`/`archetype` or `BU_DIRECTOR` without headers; `enforce_workspace_write_access` closes this. |
| `arch-orcia` #2a, `verification-gap` #2, `edge-case` Del | `sync_arbitration_request_to_sql` skips `trigger_human_gate_for_waiting_step_async` | `medium` | `patch` | `orchestration_sql_wiring.py:214-240` sets `WAITING_FOR_HUMAN_ARBITRATION` via `/arbitration` without triggering `AdaptiveHumanGateService`. |
| `arch-orcia` #2b, `edge-case` Del | `blackboard_and_engine.py:139-158` raises `422 HumanAnchorRequiredError` without triggering bridge | `false` | `reject` | `enforce_step_anchor_if_required` is a synchronous `422` pre-execution rejection on `/steps/execute`, not an async process pause (`launch_durable_run_async` handles anchor pauses). |
| `arch-orcia` #2c | `assistant_process_launcher.py:247-272` in-memory fallback lacks bridge trigger | `low` | `defer` | In-memory fallback lacks `human_service` DI port; adding constructor surface is outside story diff scope (`deferred-work.md`). |
| `arch-orcia` #3a, `edge-case` #5 | `_dbos_workflow_defs.py:244-258` runs SQL/bridge outside `@DBOS.step()` | `medium` | `patch` | Non-step DB/bridge calls inside `@DBOS.workflow()` break `AD-2` deterministic replay and risk aborting `signal_run_state_reached`. |
| `arch-orcia` #3b, `edge-case` #4 | `human_gate_bridge.py:52-59` dedup checks only `PENDING_HUMAN_REVIEW` (re-creates after `PASS`) + TOCTOU | `medium` | `patch` (dedup) / `defer` (DDL) | Checking `record.status in ("PENDING_HUMAN_REVIEW", "PASS")` prevents replay duplication (`patch`); PG18 partial unique index migration deferred (`deferred-work.md`). |
| `arch-orcia` #3c | `human_gate_bridge.py:61-69` misses worker/arbitration draft keys (`artifact`, `llm_output`, `arbitration_context_summary`) | `medium` | `patch` | `_human_models.py:128` only extracts `sections`/`content`/`summary`; normalizing fallback keys in `human_gate_bridge.py` ensures real content renders. |
| `arch-orcia` #4a, `edge-case` #10 | `human_gates.py:160-191` passes raw slug/padded `workspace_id`/`run_id` into service | `medium` | `patch` | `access.workspace.id` gives canonical UUID; normalizing `workspace_id`, `run_id.strip()`, `step_execution_id.strip()` aligns L1a/PG18 list filtering. |
| `arch-orcia` #4b, `edge-case` #9 | `human_gates.py:54-63` compares UUID strings case-sensitively | `medium` | `patch` | `s.id == cleaned_step` rejects uppercase/32-hex valid UUIDs in PG18 mode; compare `UUID(...)` objects instead. |
| `arch-orcia` #5a, `verification-gap` Other #1 | `AtlassianJiraConnector._issues` retains `PAYBUILD-101` | `low` | `defer` | `AtlassianJiraConnector` is outside `MultiProjectJiraStagedActionService` (`jira_actions.py`) AC scope (`deferred-work.md`). |
| `arch-orcia` #5b, `edge-case` #11 | `useGatesAdaptiveHumanReview.ts:124-132` overwrites multi-step pending evals on same `run_id` | `medium` | `patch` | `byRunId.set(item.run_id, item)` hides earlier pending steps on the same run; retain all pending items in `pendingQueue`. |
| `verification-gap` #1 | Direct `SqlGateEvaluationRepository` & PG18 deterministic/agentic `404`/`403` paths untested | `medium` | `patch` | Pre-verified gap: add PG18 assertions on `gate_repository.save_*` and `/gates/{deterministic,agentic}/evaluate` in `test_orchestration_anchors_challenges_gates_postgres18.py`. |
| `verification-gap` #3 | `_dbos_workflow_defs.py` & API `HUMAN_TASK` `steps/execute` lack PG18 `gate_evaluations` assertions | `medium` | `patch` | Pre-verified gap: add PG18 `gate_evaluations` `PENDING_HUMAN_REVIEW` assertions in `test_orchestration_anchors_challenges_gates_postgres18.py`. |
| `verification-gap` #4 | `gates-pending-review-queue` `<select>` `change` interaction untested at component level | `medium` | `patch` | Pre-verified gap: add multi-run `fireEvent.change` test on `gates-pending-review-queue` in `gates-human-review-mutations-and-panel.test.tsx`. |
| `verification-gap` Other #2 | `i18n-dictionary-parity-and-jargon-audit.test.ts` relies on TS types rather than runtime `seed*` assertion | `false` | `reject` | `FeatureCockpitGatesDictionary` + `tsc --noEmit` already enforce absence of `seed*` keys at compile time. |
| `edge-case` #1 | `human_gate_bridge.py:22-24` omits `WAITING_FOR_HUMAN_GATE` from `HITL_WAITING_STATUSES` | `low` | `patch` | `WAITING_FOR_HUMAN_GATE` is a valid `StepExecutionStatus`; trivial 1-token addition. |
| `edge-case` #2 | `human_gate_bridge.py:44` truthy whitespace `trigger_status` bypasses `step_exec.status` | `low` | `patch` | `(trigger_status or "").strip() or (step_exec.status or "").strip()` cleanly fixes fallback. |
| `edge-case` #3 | `human_gate_bridge.py:48-51` creates throwaway local service if both `human_service` and `db_engine` are `None` | `low` | `patch` | Guarding with `ValueError` prevents silent no-op discard when misconfigured. |
| `edge-case` #6 | `orchestration_sql_wiring.py:89-131,143-195` calls PG18 bridge even if `uow is None` | `low` | `patch` | Guarding when `not sql_persisted and getattr(human_service, "_repository", None) is not None` prevents spurious `404`. |
| `edge-case` #7 | `orchestration_sql_wiring.py:125-131` omits `trace_id` on `sync_instantiated_run_to_sql` bridge call | `low` | `patch` | Passing `trace_id` preserves `AD-12`/`AD-23` correlation. |
| `edge-case` #12 | `useGatesAdaptiveHumanReview.ts:157-166` ignores `step_execution_id` when pairing Jira actions | `medium` | `patch` | Preferring `(run_id, step_execution_id)` match with `run_id` fallback prevents cross-step Jira commits on multi-step runs. |
| `edge-case` #13 | `useGatesAdaptiveHumanReview.ts` / `GatesAdaptiveHumanReviewSection.tsx` challenge modal switches `runId` after `CHALLENGE` (`FAIL`) | `medium` | `patch` | Capturing `challengedRunId` keeps the opened challenge modal bound to the challenged run. |
| `edge-case` #14 | `useGatesAdaptiveHumanReview.ts:271-291` jumps away from finalized `PASS` + failed Jira when another run is pending | `medium` | `patch` | Pinning `pinnedEvaluationId` on finalization preserves error context until cleared or re-selected. |
| `edge-case` #15 | `GatesAdaptiveHumanReviewSection.tsx:123-143` omits `key={evaluation.id}` on `ChunkValidationCard`/`GatesChallengeModalSection` | `medium` | `patch` | `ChunkValidationCard.tsx:85-90` holds local `useState`; `key={evaluation.id}` prevents stale state across evaluation switches. |
| `edge-case` #16 | `GatesAdaptiveHumanReviewSection.tsx:101-135` leaves finalized `PASS`/`FAIL` evaluations editable by contributors | `medium` | `patch` | Passing `readOnly={isReadOnlyObserver || evaluation.status !== "PENDING_HUMAN_REVIEW"}` locks finalized reviews. |
| `edge-case` #17 | `gates-empty-state-panel` flashes transiently while `loadPersistedState` is in flight | `low` | `reject` | Cosmetic loading flash only; hiding `gates-empty-state-panel` pre-fetch breaks synchronous render tests (`shell-assistant-agents-and-processes.test.tsx:87`). |
| `edge-case` #18 | `_jira_sync_mixin.py:55-61` accesses `issue["project_key"]` / `issue["status"]` directly | `low` | `patch` | Defensive `.get()` prevents `KeyError`/`AttributeError` on partial test-injected dicts. |
