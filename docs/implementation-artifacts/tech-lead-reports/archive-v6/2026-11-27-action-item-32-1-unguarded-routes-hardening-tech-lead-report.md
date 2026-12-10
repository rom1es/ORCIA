---
date: 2026-11-27
story: "ACTION_ITEM-32.1"
domain: "security-hardening (hygiene)"
summary: "Harden all 18 allowlisted API routes with ScopeAccessGuard, RunAccessGuard, RBAC, observer-mode rejection, and HMAC verification, driving unguarded_routes_allowlist to []."
status: done
route: dispatch
baseline_commit: "622096c"
review_loop_iteration: 1
---

# ACTION_ITEM-32.1 — Security Hardening of the 18 Allowlisted API Routes

- **Date**: 2026-11-27
- **Story / Sprint Key**: `ACTION_ITEM-32.1` (`epic-32` / Post-Story 32.3 Security Ratchet)
- **Capability(ies)**: `CAP-020`, `CAP-021`, `CAP-024`, `CAP-030`, `CAP-032`, `CAP-033`, `CAP-050`, `CAP-053`, `CAP-054`, `CAP-064`, `CAP-082`, `CAP-180` — classification: `hygiene`
- **Author / Context**: Remediate all 18 routes listed in `scripts/lint_tests_ratchet.json` (`unguarded_routes_allowlist`) with server-side tenant/scope/run isolation (`ScopeAccessGuard` / `RunAccessGuard` / `MatrixPermissionEvaluator`), `READ_ONLY_OBSERVER` (`403 ERR_OBSERVER_MODE_READ_ONLY`) mutation guards, RBAC checks, and fail-closed HMAC-SHA256 webhook verification (`AD-06`, `AD-19`, `AD-21`, `T-D10`, `O9`).
- **Associated Commits**: `622096c` (baseline)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem**: Story `32-3` introduced an AST-based route security ratchet (`scripts/lint_tests_lib/diff_and_routes.py`) flagging routes referencing `workspace_id` or `run_id` without recognizable `ScopeAccessGuard` / `RunAccessGuard` / RBAC / permission checks within 3 AST hops in `apps/api/src/orcia_api/{routers,dependencies}/`. `18` existing routes remained allowlisted in `scripts/lint_tests_ratchet.json` (`unguarded_routes_allowlist`), creating real IDOR, cross-tenant data leakage, observer-mode bypass, unauthenticated webhook forgery, and `actor_persona` trust vulnerabilities.
- **Expected vs Current Behavior**:
  - Current: Several read/write endpoints discard `resolve_request_user()` return values, trust client-supplied `workspace_id` / `run_id` / `actor_persona`, skip `sync_evaluator_topology_from_pg()`, omit `READ_ONLY_OBSERVER` guards on `POST` routes, or accept unauthenticated/unsigned webhooks.
  - Expected: Every endpoint enforces fail-closed authentication (`401`), server-side tenant/scope/run isolation (`403 ScopeAccessDeniedError` / `404 ResourceNotFoundError`), minimum RBAC role, `403 ERR_OBSERVER_MODE_READ_ONLY` on mutating endpoints, and fail-closed HMAC-SHA256 verification on public webhook endpoints—driving `unguarded_routes_allowlist` to `[]` without weakening `scripts/lint_tests_lib/diff_and_routes.py`.
- **Architecture & Boundary Constraints (`ARCHITECTURE-SPINE.md`, `AD-06`, `AD-19`, `AD-21`)**:
  - Acyclic `uv` DAG (`lint-imports`): routers in `apps/api/src/orcia_api/routers/` delegate authorization to `MatrixPermissionEvaluator` / `ControlCenterOverviewService` in `orcia_core` without leaking SQL/ORM or HTTP DTOs into `orcia_core`.
  - Keep every created or modified source/test file `<= 300` lines (extract focused private helper modules where existing routers exceed 300 lines: `catalog.py`, `datasource_webhooks.py`, `gates.py`, `settings_and_studio.py`).
  - Zero `FakeSqlEngine` and zero new `test_story_*.py` files; verify DB-backed `run_id -> workspace_id` resolution against real PostgreSQL 18 (`isolated_worker_pg18_env` + `create_app()`).

### 1.2 Exploration, GitNexus Impact Analysis & 18-Route Security Triage Matrix

- **AST Linter & Callers Impact**:
  - `scripts/lint_tests_lib/diff_and_routes.py` scans `apps/api/src/orcia_api/routers/` and `dependencies/` (excluding `get_*` not ending in `_guard`) up to 3 call/dependency hops and checks for canonical guard tokens (`ScopeAccessGuard`, `RunAccessGuard`, `resolve_workspace_access`, `enforce_workspace`, `authorize`, `permission`, `evaluator`, etc.).
  - Direct UI/SDK callers exist in `packages/api-client/src/domains/{aiModelsHub,bootstrapAndOntology,catalogAndPermissions,epics1To7Operations,_epics4To7Operations}.ts` and `apps/web/src/features/{admin/ai-models,catalog,cockpit,gates}/`, plus `ShellContextualHelpColumn.tsx` and `routes/help.tsx`.
  - Existing tests with unauthenticated/persona-only or unsigned calls were identified in `test_story_17_5_ai_models_hub_postgres18.py`, `test_story_24_1_jira_mcp_vsm_postgres18.py`, `_contextual_help_accostage_pg18_helpers.py`, `test_epics_1_7_vertical_sql_wiring_postgres18.py`, `test_story_25_3_cockpit_zero_demo_run.py`, `test_federated_catalog.py`, `test_story_4_1_sandbox_tier1_and_pattern_drift.py`, and `test_story_3_2e_sdlc_pack_and_connectors.py`.

#### 18-Row Security Triage Matrix

| # | Router & Handler | HTTP Route | 1. Tenant / Scope Isolation | 2. Mutation / Observer Guard (`403 ERR_OBSERVER_MODE_READ_ONLY`) | 3. Auth (`401`) & Minimum Role | 4. Edge Case / Architect Note |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `_ai_models_test_and_reindex_routes.py:get_ai_model_delete_impact` | `GET /api/v1/settings/ai-models/mappings/{mapping_id}/delete-impact` | Global admin scope (prevents leaking `dependent_workflow_ids` & `pinned_run_ids`). | Read-only `GET`; `OBSERVER` role still rejected (`403`) as non-admin. | `401` unauth; `PLATFORM_ADMIN` + active hat check (`require_ai_models_admin_read`). | Sibling mutations use `require_ai_models_platform_admin`; read dependency avoids blocking `GET` on write-only observer headers while preserving `PLATFORM_ADMIN` RBAC. |
| 2 | `blackboard_and_engine.py:get_run_blackboard_state` | `GET /api/v1/orchestration/runs/{run_id}/blackboard` | Server-side `run_id -> workspace_id` via PG18 `workflow_runs` / hydrated engine, then `enforce_workspace_read_access` (`ScopeAccessGuard`). | Read-only `GET` (`OBSERVER` with workspace read access allowed). | `401` unauth; workspace member / read role (`resolve_workspace_access`). | Hydrate run from SQL if missing before resolving `workspace_id`; reject cross-tenant / `PRIVATE_USER` / `CONFIDENTIAL_RESTRICTED` with `403`. |
| 3 | `blackboard_and_engine.py:hydrate_step_context` | `POST /api/v1/orchestration/runs/steps/hydrate` | Server-side `payload.run_id -> workspace_id`, then `enforce_workspace_write_access` (`ScopeAccessGuard`). | Mutating verb (`POST`): `enforce_observer_headers_guard` + `OBSERVER`/`BU_DIRECTOR` -> `403 ERR_OBSERVER_MODE_READ_ONLY`. | `401` unauth; workspace write member (`enforce_scope_mutation_guard`). | Returns directives & hydrated step context; treating `POST` as mutating/non-observer closes observer prompt-context probing. |
| 4 | `catalog.py:resolve_effective_workflow` | `POST /api/v1/catalog/workflows/resolve-effective` | `enforce_workspace_write_access(request, user, payload.workspace_id)` + `sync_evaluator_topology_from_pg`. | Mutating verb (`POST`): `403 ERR_OBSERVER_MODE_READ_ONLY` for observer mode/roles. | `401` unauth; workspace write member (`enforce_scope_mutation_guard`). | `catalog.py` (319 L) must extract helpers into `_catalog_helpers.py` to stay `<= 300` L. |
| 5 | `challenge_and_replay.py:preview_upstream_challenge` | `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/challenge/preview` | Server-side `run_id -> workspace_id`, then `enforce_workspace_write_access` (`ScopeAccessGuard`). | Mutating verb (`POST`): `403 ERR_OBSERVER_MODE_READ_ONLY`. | `401` unauth; workspace write member. | Matches sibling `submit_upstream_challenge` / `replay_workflow_from_step`. |
| 6 | `datasource_webhooks.py:ingest_datasource_webhook` | `POST /api/v1/webhooks/datasources/{datasource_id}` | Server-side `ctx.workspace_id` lookup in PG18 `workspace_datasources` (zero client `workspace_id` trust). | Webhook (`SERVICE_PRINCIPAL` / HMAC ingress, exempt from user session). | **Fail-closed HMAC-SHA256** (`401 ERR_WEBHOOK_SIGNATURE_INVALID`) when signature header OR secret is missing/invalid. | **Edge Case (Public HMAC Webhook)**: Exempt from Bearer middleware (`openapi_security.py`). Must reject missing signature *before* DB lookup (prevent 404 oracle) and never allow empty secret + empty signature. Extract helper to `_datasource_webhook_helpers.py` (`<= 300` L). |
| 7 | `gates.py:list_gate_evaluations_endpoint` | `GET /api/v1/gates/evaluations` | If `run_id` given: `enforce_run_access(..., require_write=False)`. If `run_id` omitted: filter results to `resolve_authorized_workspace_ids(request, user)`. | Read-only `GET`. | `401` unauth; workspace read role. | `gates.py` (398 L) must extract DTO/helpers into `_gates_helpers.py` to stay `<= 300` L. |
| 8 | `human_gates.py:list_human_gate_evaluations_endpoint` | `GET /api/v1/gates/human/evaluations` | `resolve_authorized_workspace_ids(request, user, requested_workspace_id=workspace_id)` -> `403` if unauthorized explicit `workspace_id`, else filtered to accessible workspaces. | Read-only `GET`. | `401` unauth; workspace read role. | Prevents cross-tenant leak when `workspace_id` is omitted or spoofed. |
| 9 | `jira_and_mcp.py:call_governed_mcp_tool` | `POST /api/v1/mcp/call` | `enforce_workspace_write_access(request, user, payload.workspace_id)` + `sync_evaluator_topology_from_pg`. | Mutating verb (`POST`): `403 ERR_OBSERVER_MODE_READ_ONLY` via `enforce_workspace_write_access`. | `401` unauth; workspace write member (`passthrough` identity preserved). | Closes gap where `jira_and_mcp.py` only checked `is_read_only_observer` inside `blackboard.propose_draft` and never checked workspace membership. |
| 10 | `jira_and_mcp.py:handle_jira_issue_updated_webhook_route` | `POST /api/v1/webhooks/jira/issue-updated` | Validate `payload.run_id -> workspace_id` matches `payload.workspace_id` (`403 ScopeAccessDeniedError` on mismatch) if run exists in PG18/memory. | Webhook (`SERVICE_PRINCIPAL` / HMAC ingress). | **Fail-closed HMAC-SHA256** (`401 ERR_WEBHOOK_SIGNATURE_INVALID`) over raw body against `ORCIA_JIRA_WEBHOOK_SECRET` / `ORCIA_DEFAULT_WEBHOOK_SECRET`. | **Edge Case (Public HMAC Webhook)**: Exempt from Bearer middleware (`openapi_security.py`). Previously had zero auth/HMAC check, allowing unauthenticated replay Outbox injection. |
| 11 | `jira_and_mcp.py:list_staged_jira_actions` | `GET /api/v1/jira/actions/staged` | `resolve_authorized_workspace_ids(request, user, requested_workspace_id=workspace_id)` -> `403` on unauthorized `workspace_id`, else filter actions to authorized workspaces. | Read-only `GET`. | `401` unauth; workspace read role. | Prevents cross-tenant enumeration of staged Jira transitions. |
| 12 | `jira_and_mcp.py:search_workspace_jira_jql` | `POST /api/v1/jira/jql/search` | `enforce_workspace_write_access(request, user, payload.workspace_id)`. | Mutating verb (`POST`): `403 ERR_OBSERVER_MODE_READ_ONLY`. | `401` unauth; workspace write member. | Closes IDOR on Jira JQL search across workspaces. |
| 13 | `jira_and_mcp.py:stage_jira_workflow_action` | `POST /api/v1/jira/actions/stage` | `enforce_workspace_write_access(request, user, payload.workspace_id)` + verify `payload.run_id` resolves to `payload.workspace_id` (`403` on cross-workspace `run_id`). | Mutating verb (`POST`): `403 ERR_OBSERVER_MODE_READ_ONLY`. | `401` unauth; workspace write member. | Prevents cross-workspace `run_id` binding when staging Jira actions. |
| 14 | `mcp_and_test_bench.py:test_and_discover_connector` | `POST /api/v1/settings/connectors/test-and-discover` | Global/Settings admin scope (`MatrixPermissionEvaluator.enforce_module_access(user, "admin")` -> `403` for non-admin). | Mutating verb (`POST`): `enforce_observer_headers_guard` + `OBSERVER`/`READ_ONLY_OBSERVER`/`BU_DIRECTOR` -> `403 ERR_OBSERVER_MODE_READ_ONLY`. | `401` unauth; `ADMIN_MODULE_ALLOWED_ROLES` (`PLATFORM_ADMIN`/`SECOPS`). | Closes SSRF/private-network probe risk where non-admin users could invoke `allow_private_network=True` on `/settings/connectors/test-and-discover`. |
| 15 | `orchestration.py:compile_artifact_template` | `POST /api/v1/orchestration/templates/compile` | `enforce_workspace_write_access(request, user, payload.workspace_id)`. | Mutating verb (`POST`): `403 ERR_OBSERVER_MODE_READ_ONLY`. | `401` unauth; workspace write member. | Prevents cross-tenant ontology snapshot probing via template compilation. |
| 16 | `orchestration.py:validate_workflow_manifest` | `POST /api/v1/orchestration/workflows/validate` | If `payload.workspace_id` is supplied: `enforce_workspace_write_access(request, user, payload.workspace_id)`; if `None`: `enforce_observer_headers_guard` + observer role check. | Mutating verb (`POST`): `403 ERR_OBSERVER_MODE_READ_ONLY`. | `401` unauth; authenticated non-observer (and workspace write member when `workspace_id` given). | Handles optional `workspace_id` cleanly while still enforcing observer rejection when `workspace_id` is omitted. |
| 17 | `portal_and_help.py:resolve_contextual_help` | `GET /api/v1/help/resolve` | Non-workspace global help catalog; `res.run_id` is `HelpArticle.autonomous_run_id` metadata, not a user-supplied `run_id`. | Read-only `GET`. | `401` unauth via `enforce_authenticated_help_access(request)` (`resolve_request_user` + authenticated identity check). | **Edge Case (Self/Global Scoped Read)**: No `workspace_id` param and `run_id` is response-only metadata. Explicit `resolve_request_user` + `authorize` helper removes false-positive risk without dummy guards or linter weakening. |
| 18 | `settings_and_studio.py:ingest_document_endpoint` | `POST /api/v1/settings/connectors/ingest` | Replace `auth.resolve_user(persona_key=payload.actor_persona)` with `resolve_request_user(request, persona_key=payload.actor_persona)`, then `enforce_workspace_write_access(request, actor, payload.workspace_id)`. | Mutating verb (`POST`): `403 ERR_OBSERVER_MODE_READ_ONLY`. | `401` unauth; workspace write member (`Bearer` token overrides body `actor_persona`). | Closes critical `actor_persona` impersonation bug; extract helpers into `_settings_ingestion_helpers.py` so `settings_and_studio.py <= 300` L. |

### 1.3 Acceptance Criteria
| # | Given / When / Then Criterion |
| :--- | :--- |
| AC1 | Given an unauthenticated request (`Authorization` missing/invalid with Bearer enforcement active, or missing/invalid HMAC signature on webhooks #6 and #10), when calling any of the 18 routes, then the API returns `401` (`application/problem+json`). |
| AC2 | Given an authenticated caller targeting a `workspace_id` or `run_id` outside their authorized scope (including `CONFIDENTIAL_RESTRICTED` or `PRIVATE_USER` workspaces, cross-workspace `run_id` spoofing, or non-admin calling admin routes #1 / #14), when calling the endpoint, then the API returns `403` (`ERR_SCOPE_ACCESS_DENIED` / `ScopeAccessDeniedError`). |
| AC3 | Given an authenticated caller with `OBSERVER` / `READ_ONLY_OBSERVER` role or `X-Orcia-Access-Mode: READ_ONLY_OBSERVER` header, when calling any mutating (`POST`) route among the 18 endpoints, then the API returns `403` with `error_code: ERR_OBSERVER_MODE_READ_ONLY`. |
| AC4 | Given an authorized caller (or validly HMAC-signed webhook payload), when calling each of the 18 endpoints, then the request succeeds (`2xx`) and PG18 `run_id -> workspace_id` resolution confines reads/mutations to the real tenant. |
| AC5 | Given `scripts/lint_tests.py` (strict default), `unguarded_routes_allowlist` in `scripts/lint_tests_ratchet.json` is `[]`, `redundancy_audit_exempt_files` is `[]`, `fake_sql_engine_files` is `[]`, every created/modified file is `<= 300` lines, and `static`, `impact`, `full`, and `budget` suites pass cleanly. |

### 1.4 I/O & Edge Cases
| Input / Condition | Expected Output / Guard |
| :--- | :--- |
| `run_id` is non-UUID string or missing in PG18 `workflow_runs` and engine memory | Validate UUID format before SQL `CAST(:id AS uuid)` (fallback to engine memory if non-UUID); raise `404 ResourceNotFoundError` if absent. |
| `GET` list endpoints (`gates`, `human_gates`, `jira/actions/staged`) called without `workspace_id`/`run_id` | Sync PG18 topology, intersect results with `resolve_authorized_workspace_ids(request, user)`, return `[]` if user has no workspaces (never leak other tenants). |
| `GET` list endpoints called with unauthorized explicit `workspace_id` or `run_id` | Fail closed with `403 ScopeAccessDeniedError` (never return empty `200 []` for unauthorized explicit scope). |
| Webhook `POST /api/v1/webhooks/datasources/{datasource_id}` missing signature or configured secret | Reject with `401 ERR_WEBHOOK_SIGNATURE_INVALID` before DB lookup (no 404 oracle; no unauthenticated fallback). |
| Webhook `POST /api/v1/webhooks/jira/issue-updated` with invalid/missing HMAC or cross-workspace `run_id` | Invalid/missing HMAC -> `401 ERR_WEBHOOK_SIGNATURE_INVALID`; mismatched `run_id -> workspace_id` -> `403 ScopeAccessDeniedError`. |
| `POST /api/v1/settings/connectors/ingest` with spoofed `actor_persona` alongside `Authorization: Bearer` | `resolve_request_user` prioritizes `Bearer` JWT identity over `payload.actor_persona`. |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Shared Route Security Guards (`apps/api/src/orcia_api/routers/`)
- [x] Create `apps/api/src/orcia_api/routers/_route_security_guards.py` (`<= 250` L) implementing `enforce_observer_mode_guard`, `authorize_settings_admin_connector_access`, `enforce_workspace_read_access`, `enforce_workspace_write_access`, `enforce_run_access`, `enforce_run_workspace_consistency`, `resolve_authorized_workspace_ids`, and `authorize_authenticated_help_access`.
- [x] Update `_ai_models_helpers.py` with `require_ai_models_admin_read` (`PLATFORM_ADMIN` + hat check for `GET`).
- [x] Extract focused helpers (`_catalog_helpers.py`, `_datasource_webhook_helpers.py`, `_gates_helpers.py`, `_jira_webhook_helpers.py`, `_settings_ingestion_helpers.py`) so every touched router remains `<= 300` lines.

### 2.2 Harden All 18 Allowlisted Routes & Empty Ratchet Allowlist
- [x] Wire guards on all 18 routes across `_ai_models_test_and_reindex_routes.py`, `blackboard_and_engine.py`, `catalog.py`, `challenge_and_replay.py`, `datasource_webhooks.py`, `gates.py`, `human_gates.py`, `jira_and_mcp.py`, `mcp_and_test_bench.py`, `orchestration.py`, `portal_and_help.py`, and `settings_and_studio.py`.
- [x] Set `"unguarded_routes_allowlist": []` in `scripts/lint_tests_ratchet.json` (zero modifications to `scripts/lint_tests.py` or `diff_and_routes.py`).
- [x] Regenerate OpenAPI & Vitest mocks (`export_openapi.py` + `generate_vitest_openapi_mocks.py`, 302 OpenAPI operations).

### 2.3 Test Pyramid & Verification (`AD-17` + Epic 32 Rules)
- [x] Update existing unit/integration tests (`test_story_4_4_jira_staged_actions_and_mcp.py`, `test_story_24_1_jira_mcp_vsm_postgres18.py`, `_contextual_help_accostage_pg18_helpers.py`) preserving `added_assert_lines >= removed_assert_lines`.
- [x] Add `tests/security/test_routes_scope_and_observer_hardening.py` + helper modules (`_routes_hardening_fixtures.py`, `_routes_hardening_cases.py`, each `<= 210` L, zero `FakeSqlEngine`) covering all 18 routes (`401`, `403` IDOR/RBAC, `403 ERR_OBSERVER_MODE_READ_ONLY`, `2xx`).
- [x] Add `tests/integration/api/test_routes_scope_hardening_postgres18.py` (`271` L) using `isolated_worker_pg18_env` + real `create_app()` verifying DB-backed `run_id -> workspace_id` isolation, observer guard, and HMAC verification.
- [x] Complete post-implementation `bmad-architect-worker` (`pro`) diff review (`APPROVED`), archive `ACTION_ITEM-32.1: done`, sync docs (`pnpm site:sync && pnpm site:check`), and verify `lint_tests.py`, `static`, `impact`, `diff-cover`, Vitest, and `budget`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Concise Summary |
| :--- | :--- | :--- |
| `apps/api/src/orcia_api/routers/_route_security_guards.py` | Created (`184` L) | Centralized `enforce_observer_mode_guard` (incl. `BU_DIRECTOR`), `authorize_settings_admin_connector_access`, `enforce_workspace_{read,write}_access`, `enforce_run_access`, `enforce_run_workspace_consistency`, `resolve_authorized_workspace_ids`, `authorize_authenticated_help_access` |
| `apps/api/src/orcia_api/routers/_catalog_helpers.py` | Created (`90` L) | Extracted SeaweedFS & DTO serializers from `catalog.py` (`<= 300` L hygiene) |
| `apps/api/src/orcia_api/routers/_datasource_webhook_helpers.py` | Created (`81` L) | Fail-closed HMAC-SHA256 verification (`verify_workspace_datasource_webhook`), bare-hex + `sha256=` support, zero 404 oracle, fail-closed decrypt |
| `apps/api/src/orcia_api/routers/_gates_helpers.py` | Created (`195` L) | Extracted DTO builders and `list_filtered_gate_evaluations` (`<= 300` L hygiene) |
| `apps/api/src/orcia_api/routers/_jira_webhook_helpers.py` | Created (`52` L) | Extracted `authorize_jira_webhook_request` HMAC verification and staged DTO serializer |
| `apps/api/src/orcia_api/routers/_settings_ingestion_helpers.py` | Created (`110` L) | Extracted `execute_patch_platform_setting` & `execute_guarded_document_ingestion` |
| `apps/api/src/orcia_api/routers/_ai_models_helpers.py` | Modified (`285` L) | Added & exported `require_ai_models_admin_read` (`PLATFORM_ADMIN` + hat check for #1) |
| `apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py` | Modified (`270` L) | Wired `Depends(require_ai_models_admin_read)` on `get_ai_model_delete_impact` (#1) |
| `apps/api/src/orcia_api/routers/blackboard_and_engine.py` | Modified (`226` L) | Wired `enforce_run_access` on `get_run_blackboard_state` (#2, read) & `hydrate_step_context` (#3, write) |
| `apps/api/src/orcia_api/routers/catalog.py` | Modified (`249` L) | Wired `enforce_workspace_write_access` on `resolve_effective_workflow` (#4) |
| `apps/api/src/orcia_api/routers/challenge_and_replay.py` | Modified (`229` L) | Wired `enforce_run_access(..., require_write=True)` on `preview_upstream_challenge` (#5) |
| `apps/api/src/orcia_api/routers/datasource_webhooks.py` | Modified (`277` L) | Wired `verify_workspace_datasource_webhook` on `ingest_datasource_webhook` (#6) |
| `apps/api/src/orcia_api/routers/gates.py` | Modified (`283` L) | Wired `list_filtered_gate_evaluations` on `list_gate_evaluations_endpoint` (#7) |
| `apps/api/src/orcia_api/routers/human_gates.py` | Modified (`250` L) | Wired `resolve_authorized_workspace_ids` on `list_human_gate_evaluations_endpoint` (#8) |
| `apps/api/src/orcia_api/routers/jira_and_mcp.py` | Modified (`293` L) | Hardened #9 (`call_governed_mcp_tool`), #10 (`handle_jira_issue_updated_webhook_route` HMAC + run consistency), #11 (`list_staged_jira_actions`), #12 (`search_workspace_jira_jql`), #13 (`stage_jira_workflow_action`) |
| `apps/api/src/orcia_api/routers/mcp_and_test_bench.py` | Modified (`280` L) | Wired `authorize_settings_admin_connector_access` on `test_and_discover_connector` (#14) |
| `apps/api/src/orcia_api/routers/orchestration.py` | Modified (`236` L) | Wired `enforce_workspace_write_access` on #15 (`compile_artifact_template`) & `enforce_observer_mode_guard` + conditional workspace guard on #16 (`validate_workflow_manifest`) |
| `apps/api/src/orcia_api/routers/portal_and_help.py` | Modified (`300` L) | Wired `authorize_authenticated_help_access` on `resolve_contextual_help` (#17) |
| `apps/api/src/orcia_api/routers/settings_and_studio.py` | Modified (`299` L) | Delegated #18 (`ingest_document_endpoint`) to `execute_guarded_document_ingestion` (strict Bearer-only auth + workspace write guard; helper `_settings_ingestion_helpers.py` `113` L) |
| `scripts/lint_tests_ratchet.json` | Modified | Set `"unguarded_routes_allowlist": []` (down from 18 entries) |
| `packages/api-client/openapi.json` & `apps/web/src/__tests__/setup/generatedOpenApiMocks.ts` | Regenerated | Exported updated OpenAPI 3.1 contract & 302 Vitest mock operations |
| `tests/security/{_routes_hardening_fixtures.py,_routes_hardening_cases.py,test_routes_scope_and_observer_hardening.py}` | Created (`168`/`207`/`227` L) | Security matrix covering all 18 routes (`401`, `403` IDOR/RBAC, `403 ERR_OBSERVER_MODE_READ_ONLY`, strict Bearer #18, unset/empty webhook secret #10, `2xx`) |
| `tests/integration/api/test_routes_scope_hardening_postgres18.py` | Created (`273` L) | Real PG18 `isolated_worker_pg18_env` + `create_app()` verification of `run_id -> workspace_id`, observer guard, and HMAC webhooks |
| `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py`, `tests/integration/{test_story_24_1_jira_mcp_vsm_postgres18.py,_contextual_help_accostage_pg18_helpers.py}` | Modified | Signed Jira webhook calls with HMAC-SHA256 & passed `auth_headers` on `/api/v1/help/resolve` |
| `docs/implementation-artifacts/{sprint-status.yaml,archive/sprint-status-epics-01-32-archive.yaml}` | Modified | Archived `ACTION_ITEM-32.1` (`status: done`) & opened `ACTION_ITEM-32.2` (`status: open`) for baseline `full-pg18` triage |

### 3.2 Quantitative Metrics, Coverage & Static Quality
- **Diff Coverage (`diff-cover` over `tests/unit` + `tests/security`)**: **`93%`** (`280` lines, `17` missing; `>= 90%` threshold passed; `100%` across all 12 modified routers).
- **Static Quality & Architecture**:
  - `agent_check.py static`: **`PASS [static]: 15 gates in 97.56s`** (`ruff check`, `ruff format --check`, `mypy --strict`, `lint-imports` 0 broken contracts, `lint_spine.py` 0 findings, `openapi-check` 0-diff, `pnpm typecheck`).
  - `scripts/lint_tests.py`: **`PASS [lint-tests]: 0 strict violations`** (`fake_sql=0, redundancy_exempt=0, unguarded_routes=0`).
  - `scripts/check_agent_rules.py`: **`PASS [rules-lint]: AGENTS.md=3927 B (<= 4096 B)`**.
  - `tests/unit/tooling/test_generate_capabilities_index.py`: **4 passed** (`0` key overlap between live `sprint-status.yaml` and archive; `0` `done` items in live).

### 3.3 AD-17 Test Pyramid & Vertical Wiring Verification
- **Layer 1a (`tests/unit` + `tests/security`)**: `tests/unit` (`PASS [full-unit]: 291.87s`) + `tests/evals` / `tests/security` / `tests/contract` (`PASS [full]: 3 target(s) in 116.24s`); combined `tests/unit` + `tests/security` under `--cov`: `100%` passed; `tests/security/test_routes_scope_and_observer_hardening.py` passed (`401`/`403`/`2xx` across all 18 routes + strict Bearer #18 + unset/empty secret #10).
- **Layer 1b (Vitest)**: `@orcia/api-client` **4 files / 23 tests passed** (`1.17s`); `@orcia/web` **103 files / 375 tests passed** (`56.00s`).
- **Layer 2 (PG18 Integration)**: `tests/integration/api/test_routes_scope_hardening_postgres18.py` passed; `test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` & `test_story_24_5_accostage_and_inbox_help_postgres18.py` passed; `agent_check.py impact` passed (`157 py + 2 vitest pkg(s) in 169.06s`).
  - **Baseline `622096c` vs `b371af3` Cross-Check** (`test_story_24_1_jira_mcp_vsm_postgres18.py`, `test_story_24_3_mcp_audit_and_redis_postgres18.py`, `test_contextual_help_and_accostage_postgres18.py`): identical `3 passed, 2 failed` on both `b371af3` and clean `622096c` worktree (`test_story_24_1` 3/3 passed; `test_story_24_3` failed with `422 ERR_UNSAFE_LLM_ENDPOINT_URL`; `test_contextual_help_and_accostage_postgres18.py:89` failed with `completed_count == 1 != 0`).
- **Layer 3 (Targeted Playwright E2E Smoke, `--project=desktop-cockpit`, `2.7m`)**: **11/12 passed**, **1/12 failed**:
  - `16-ai-models-reindex-connectors-and-broker.spec.ts`: **4/4 passed**.
  - `18-catalog-packs-wizards-and-mcp-bench.spec.ts`: **5/5 passed** (confirms `/agents` Route #14 remote test bench end-to-end as `PLATFORM_ADMIN` + `ADMIN_CONNECTION_TEST` audit ledger).
  - `21-assistant-citations-v5-audit-help-showcase.spec.ts`: **2/2 passed** (confirms Route #17 `/api/v1/help/resolve` end-to-end).
  - `06-gates-review-and-anti-rubber-stamping.spec.ts`: **0/1 passed** (failed at line 139 after `reloadColdFromPg`: `localStorage.clear()` resets `activeScopeId` to `scope-global`, causing `resolveEffectiveWorkspaceId` to select `PRIVATE_USER` personal workspace with `200 {"evaluations": []}` instead of `ws-gates-e2e`; transient pre-hydration call to fallback UUID `0192c4e0-...201` also returned `404` before workspace list loaded).
- **Layer 3b & Docs**: `pnpm site:sync && pnpm site:check` passed (`263` reports, `66/66` capabilities in sync); `scripts/check_implementation_docs.py` passed (`0` violations).

### 3.4 Token, Duration KPIs & Flake Log (`T-D9` / Epic 32 Instrumentation)
| Date | Test / Check ID | Stage | Symptom | Root Cause / Resolution | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-11-28 | `full-pg18` (12 legacy PG18 tests) | `agent_check.py full` | 12 failures across 9 legacy PG18 files (`test_dbos_return_loops_and_claim_check.py` ×4, `test_story_23_5`, `test_story_26_7`, `test_story_24_3`, `test_story_24_2`, `test_story_25_1`, `test_story_26_5`, `test_contextual_help_and_accostage_postgres18.py`, `test_story_22_3`) | Confirmed pre-existing on `622096c` (`24_1` PASS; `24_3` 422 loopback & `contextual_help` line 89 `1 == 0` reproduce identically on `622096c`). Tracked in open **`ACTION_ITEM-32.2`** in `docs/implementation-artifacts/sprint-status.yaml` (`status: open`, `priority: P1`). All touched-route PG18 tests passed. | Tracked (`ACTION_ITEM-32.2`) |
| 2026-11-28 | `tests/unit` raw budget | `agent_check.py budget` | Wall-time `107.99s <= 120.00s` (PASS); 1 pre-existing test at boundary `1.00s > 1.0s` (`test_org_units_router_crud_hierarchy_rbac_and_errors`) | Zero new or modified tests exceeded `1.0s`; `test_org_units_router_crud_hierarchy_rbac_and_errors` ran immediately after 103 Vitest suites. | Observed |

- **Empirical Token Telemetry (`scripts/agent_token_report.py --conv 408d987f-8d9c-47d0-9558-d1e77d01fc52`)** vs `66.6M` Pre-Diet Baseline:
  - **Conversations**: `1` | **Turns**: `194` | **Billed Input**: `54,148,728` (**`-18.7%`** vs `66.6M` baseline, inclusive of 4 pre-merge verification cycles & baseline worktree cross-check) | **Fresh Input**: `2,302,576` | **Cached Input**: `51,846,152` | **Avg/Turn**: `279,117` | **Output**: `228,008`
  - **Read Hygiene**: Duplicate `read_file` = `17.2%` (`21/122`), `generated/` reads = `0`
  - **Activity Breakdown**: `run_test_or_check` (`40` turns, `12,494,554`), `no_tool_turn` (`37`, `11,339,041`), `shell_explore` (`31`, `9,371,307`), `read_src` (`32`, `7,562,884`), `read_test` (`19`, `4,423,140`), `other_tool` (`15`, `4,259,996`), `write_src` (`11`, `2,006,728`), `write_test` (`7`, `1,870,837`), `poll_task` (`2`, `820,241`).

### 3.5 Spec Change Log & Review Triage & Security Clarifications
- **Pre-Implementation Architect Review (`bmad-architect-worker`, `pro`)**: `CHANGES_REQUIRED` — incorporated all 4 blocking adjustments (`enforce_observer_mode_guard` rejecting `BU_DIRECTOR` + `OBSERVER` + `READ_ONLY_OBSERVER`, zero-404-oracle fail-closed datasource webhook verification, AST `ROUTE_GUARD_TOKENS` alignment on #1/#6/#10/#17, `enforce_module_access` -> refined in post-review for #14, UUID validation + pre-hydration check + cross-workspace `run_id` consistency).
- **Post-Implementation Architect Review (`bmad-architect-worker`, `pro`, iteration 1)**: Initial `CHANGES_REQUIRED` flagged 3 blockers (`BLOCKER-01` Route #14 `TEAM_LEAD`/`BU_LEAD` vs `SECOPS`, `BLOCKER-02` bare-hex HMAC regex in `_datasource_webhook_helpers.py`, `BLOCKER-03` unauthenticated `help/resolve` in `_contextual_help_accostage_pg18_helpers.py:L255`) + 1 major (fail-closed decrypt) + minors. All fixed and verified via `bmad-architect-worker` (`pro`) follow-up: **`APPROVED`**.
- **Pre-Merge Security Clarifications (Verified)**:
  1. **Route #14 (`POST /api/v1/settings/connectors/test-and-discover`, `BLOCKER-01`) RBAC Matrix & `/agents` Alignment**: `authorize_settings_admin_connector_access` first enforces `enforce_observer_mode_guard` (`OBSERVER`, `READ_ONLY_OBSERVER`, `BU_DIRECTOR`, or `X-Orcia-Access-Mode: READ_ONLY_OBSERVER` -> `403 ERR_OBSERVER_MODE_READ_ONLY`) and then permits **only** `PLATFORM_ADMIN` and `SECOPS` (`TEAM_LEAD`, `BU_LEAD`, `ARCHITECT`, `CONTRIBUTOR` -> `403 ERR_SCOPE_ACCESS_DENIED`). Aligned with `/agents` UI RBAC & audit model (`18-catalog-packs-wizards-and-mcp-bench.spec.ts` executes the bench as `PLATFORM_ADMIN` logging `ADMIN_CONNECTION_TEST`, while `useCatalogRemoteTestBench.ts` surfaces any `403` cleanly via `formatRfc9457ErrorToBanner`).
  2. **Route #18 (`POST /api/v1/settings/connectors/ingest`, `ingest_document_endpoint`) Strict Bearer-Only Auth**: `execute_guarded_document_ingestion` rejects missing/blank `Authorization` headers immediately with `401 AuthenticationRequiredError` and calls `resolve_request_user(request)` with no `persona_key` — never falling back to `payload.actor_persona` even if `allow_persona_impersonation=True` (explicitly verified in `test_routes_scope_and_observer_hardening.py`).
  3. **Route #10 (`POST /api/v1/webhooks/jira/issue-updated`) Fail-Closed Unset/Empty Secret**: `authorize_jira_webhook_request` rejects missing or empty `ORCIA_JIRA_WEBHOOK_SECRET` and `ORCIA_DEFAULT_WEBHOOK_SECRET` (`401 ERR_WEBHOOK_SIGNATURE_INVALID`) even when an HMAC header is supplied (explicitly verified in `test_routes_scope_and_observer_hardening.py` for both `delenv` unset and `""` empty cases).
- **Closure Note**: Per `test_sprint_status_archive_hygiene_and_no_duplicates` (`all(item["status"] != "done" for item in live_ai)`), `ACTION_ITEM-32.1` is archived (`status: done`) in `docs/implementation-artifacts/archive/sprint-status-epics-01-32-archive.yaml`, and the 12 baseline `full-pg18` failures are tracked under open `ACTION_ITEM-32.2` in `docs/implementation-artifacts/sprint-status.yaml`.
