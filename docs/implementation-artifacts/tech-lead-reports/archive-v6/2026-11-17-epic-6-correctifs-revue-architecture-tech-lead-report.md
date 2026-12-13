# 2026-11-17 — Architecture & UX Review Fixes (`VALIDATE`) for Epic 6

- **Date**: 2026-11-17
- **Story / Sprint Key**: `2026-11-17-epic-6-correctifs-revue-architecture` (`Epic 6` — Stories `6-1` to `6-4`)
- **Capability(ies)**: `CAP-065`, `CAP-200` — classification: `hygiene / feature / ux`
- **Author / Context**: Comprehensive resolution of the 5 `BLOCKING` findings (`BLOCKING-01..05`), 5 `MAJOR` findings (`MAJOR-01..05`), and 3 `MINOR` findings (`MINOR-01..03`) from the Winston & Sally `VALIDATE` review on branch `feat/epic-6-audit-ledger-finops-and-human-reversibility` (`FR-25`, `FR-26`, `FR-27`, `AD-17`, `AD-19`, `AD-21`, `DEC-SEC-01`).
- **Associated Commits**: *(implementation completed and verified on `feat/epic-6-audit-ledger-finops-and-human-reversibility`, ready for commit)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
The final architecture & UX review (`VALIDATE`) for Epic 6 returned a **`CHANGES_REQUIRED`** verdict, identifying:
1. **`BLOCKING-01` (SQL crash `wd.title` + Cartesian products + `BU`/`TEAM` scopes)**: `fetch_dashboard_processes_sql` queries a non-existent `wd.title` column on `workflow_definitions` (masked as `[]` by `except Exception: return []`), simultaneously joins `workflow_runs`, `audit_ledger`, `finops_budget_overrides`, and `finops_workflow_baselines` (multiplying sums and counts), and ignores the `org_units` (`BU`/`TEAM`) hierarchy in dashboard queries.
2. **`BLOCKING-02` (Broken UI -> API budget override)**: `FinopsProcessItemResponse` exposes neither `sample_paused_run_id` nor `paused_reason`, `finopsMappers.ts` leaves `samplePausedRunId: undefined`, and `FinopsProcessAndTiersTab.tsx` falls back to `p.workflowId` (sending a `workflow_definition_id` to `POST /runs/{run_id}/budget-override` -> FK violation) without `workspace_id`.
3. **`BLOCKING-03` (Raw `fetch()` + `HTTP 422` `"scope-global"` crash + desynchronized modal)**: `activityApiBridge.ts` bypasses `@orcia/api-client` using `globalThis.fetch` (without Bearer token or `X-Orcia-*` headers), `packages/api-client` does not export the `auditFinops` domain, `features/finops/index.tsx` sends `"scope-global"` to `WORKSPACE`/`TEAM` pills, and `FinopsBudgetPolicyModal` does not reset on `[open, currentScopeType, currentScopeId]`.
4. **`BLOCKING-04` (Outbox & `BudgetGuardService` runtime wiring)**: `OutboxEventBus` in `apps/worker/outbox_relay.py` does not inject `AuditLedgerOutboxSubscriber(SqlAuditLedgerService(engine))`, `BudgetGuardService` is not injected into `CognitiveModelRouterService` (`core_and_lifespan.py`), `evaluate_budget_allowance` does not aggregate monthly along `GLOBAL -> BU -> TEAM -> WORKSPACE` with `warning_threshold_pct`/`hard_stop_pct`, and `approve_budget_override` does not transactionally write to `domain_events_outbox` + `audit_ledger` or signal DBOS wakeup.
5. **`BLOCKING-05` (Read IDOR vulnerability & mutation guard bypasses + magic FK)**: routers `audit_ledger.py`, `finops.py`, `finops_cognitive.py`, and `finops_remote.py` do not filter/enforce the `user` scope on reads (`GET`), allow bypassing `enforce_scope_mutation_guard` when `workspace_id`/`scope_id` is omitted or outside `WORKSPACE`, and `sql_finops_accounting.py` uses a magic UUID `018d0000-...` for `requested_by` as well as a Cartesian join `step_executions × audit_ledger` in `fetch_run_finops_state_sql`.
6. **5 `MAJOR` findings (`MAJOR-01` to `MAJOR-05`)**:
   - `MAJOR-01`: Alembic migration `20261117_0605` to widen `workflow_definitions.adaptive_gate_policy` (`CHECK`), persistence on `workflow_definitions`, `ResourceNotFoundError` (`404`) for unknown recommendations, removal of `assert applied.applied_at is not None`.
   - `MAJOR-02`: True async loop `await asyncio.sleep` in `ConnectorInvoker.invoke_async` (zero blocking `time.sleep`) and unification via `ConnectorInvoker`.
   - `MAJOR-03`: `"actor_id": actor_id` in `AdminConnectionTested.create` and `CurrentUserDep` injection in `ai_models_hub.py` (zero hardcoded `"admin"`).
   - `MAJOR-04`: Removal of `assert engine is not None` in `get_finops_accounting_service`, synchronization of `_engine` for `finops_accounting_service` and `cognitive_impact_service` in `core_and_lifespan.py`, real SQL computation of `human_time_cost_usd` and `cache_savings_usd`, and structured logging `get_logger` replacing `contextlib.suppress(Exception)` and `logging.getLogger`.
   - `MAJOR-05`: Migration of `ActivityProvenanceModal` into `packages/ui` with RGAA-accessible `<OrciaDialog>`, enrichment of `apps/web/e2e/12-finops-and-audit-provenance.spec.ts` (mobile `scrollWidth <= innerWidth` assertion + desktop real-data/provenance scenario), reconciliation of `capabilities.yaml` (`CAP-065`, `CAP-200`), and `pnpm site:sync`.
7. **3 `MINOR` findings (`MINOR-01` to `MINOR-03`)**:
   - `MINOR-01`: Splitting modified files under `350` lines (`ai_models_hub.py`, `contextualHelpCatalog.ts`, `core_and_lifespan.py`, `fr.ts`/`en.ts`).
   - `MINOR-02`: Eradication of hardcoded strings (`"Run:"`, FR fallbacks in `FinopsProcessAndTiersTab`, `HIGH_CRITICAL`/`STANDARD`/`simple`/`low` enums), reset of `FinopsBudgetOverrideModal`, removal of duplicate `/finops` header, and addition of `FinopsConnectorQuotaModal` in `zero-dead-buttons-and-silent-catches-audit.test.tsx`.
   - `MINOR-03`: Hardening `downgrade()` in `20261116_0601` / `20261116_0602` (respecting the migration immutability policy — hardening without breaking the chain), propagating `ProgrammingError` in `sql_connector_circuit.py`, `BU`/`TEAM` filtering in `list_connector_quotas_sql`, and explicit `has_declared_baseline` distinction without fabricating `-25 %` TTM.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)**:
  - `fetch_dashboard_processes_sql`: `impactedCount: 1` (`FinopsAccountingService`, `LOW` risk).
  - `BudgetGuardService`: `impactedCount: 1` (`LOW` risk, not yet wired in `core_and_lifespan.py`).
  - `OutboxEventBus`: `impactedCount: 1` (`LOW` risk, no default `audit_sink` in `apps/worker`).
  - `FinopsAccountingService`: `impactedCount: 1` (`LOW` risk).
  - `ConnectorInvoker`: `impactedCount: 9` (`2` direct, `4` depth 2, `3` depth 3, `LOW` risk).
  - `MatrixPermissionEvaluator.enforce_scope_mutation_guard`: `impactedCount: 34` (`5` direct, `15` affected processes, `CRITICAL` risk — do not alter existing signature; reuse as-is from Epic 6 routers).
  - `CognitiveModelRouterService`: `impactedCount: 4` (`LOW` risk).
  - `AdminConnectionTested`: `impactedCount: 37` (`6` direct, `11` depth 2, `20` depth 3, `MEDIUM` risk).
- **Refactoring & Technical Debt Resolution Opportunities**:
  - Factor out a shared SQL helper for hierarchical scope filtering (`GLOBAL | BU | TEAM | WORKSPACE` via `WITH RECURSIVE org_tree`) in `packages/orcia-core/src/orcia_core/audit_finops/_internal/_sql_scope_filter.py` reused by `sql_finops_dashboard.py`, `sql_connector_quotas.py`, `sql_audit_ledger_mappers.py`, and `sql_finops_accounting.py`.
  - Factor out a shared RBAC/ABAC guard for FinOps/Audit routers in `apps/api/src/orcia_api/routers/_finops_auth_guards.py` (resolving `workspace_id` from `workflow_runs` / `finops_connector_quotas` / `workflow_definitions`, read verification via `resolve_accessible_workspaces`, and mutation verification via `enforce_scope_mutation_guard` + governance roles `PLATFORM_ADMIN` / `BU_DIRECTOR` / `TEAM_LEAD` for `GLOBAL`/`BU`/`TEAM`).
  - Split oversized files (`MINOR-01`) into focused submodules `< 350` lines (`_ai_models_connection_helpers.py`, `_lifespan_bootstrap.py` or helper extraction, splitting `contextualHelpCatalog.ts` and locale files as needed).

---

## 2. Implementation Plan

### 2.1 Database Schema & Alembic Migrations (`infra/migrations/versions/`)
- Create `infra/migrations/versions/20261117_0605_epic6_review_adaptive_gate_policy_check.py` (`down_revision = "20261116_0604"`):
  - `upgrade()`: replace `ck_workflow_definitions_adaptive_gate_policy` on `workflow_definitions.adaptive_gate_policy` to include `'STRICT'`, `'STANDARD'`, `'FAST_TRACK'`, `'RISK_OR_EXCEPTION_BASED'`, `'SAMPLING_20_PCT'`, and `'STRENGTHEN_ANCHORS'` in raw SQL.
  - `downgrade()`: reclassify extended values back to `'STANDARD'` before restoring the original `CHECK ('STRICT', 'STANDARD', 'FAST_TRACK')` constraint.
- Harden `downgrade()` in `20261116_0601` and `20261116_0602` (`MINOR-03`) by cleaning/reclassifying any Epic 6 rows before restoring previous `CHECK` constraints.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_finops_dashboard.py` & `sql_connector_quotas.py` & `sql_connector_circuit.py`:
  - Replace `wd.title` with `COALESCE(NULLIF(wd.steps_schema_jsonb->>'title', ''), NULLIF(split_part(wd.uri, '/', -1), ''), wd.uri)`.
  - Rewrite `fetch_dashboard_processes_sql` with anti-Cartesian CTEs (`scoped_workspaces`, `run_ledger`, `run_overrides`, `wf_baselines`) + `sample_paused_run_id` + `sample_paused_status`.
  - Apply hierarchical `BU`/`TEAM` filtering via `WITH RECURSIVE` on `org_units` across all dashboard queries (including `open_circuits` and `list_connector_quotas_sql`).
  - Compute real `human_time_cost_usd` and `cache_savings_usd` from PostgreSQL (`audit_ledger` + `finops_workflow_baselines` / cache savings).
  - Replace `logging.getLogger` with `orcia_core.observability.logging.get_logger`, remove `except Exception: return []` masking `UndefinedColumnError` / `ProgrammingError` (only tolerate a missing table in schema-less unit contexts, never in `reset_connector_circuit_sql`).
- `packages/orcia-core/src/orcia_core/audit_finops/finops_accounting_service.py` & `sql_finops_accounting.py` & `budget_guard_service.py`:
  - Expose `sample_paused_run_id`, `paused_reason`, and `has_declared_baseline` in FinOps domain models; stop fabricating `-25 %` TTM when no baseline is declared (`MINOR-03`).
  - Fix `insert_budget_override_sql` (remove magic UUID `018d0000-...`, validate against `users(id)` or raise `ValidationDomainError`) and `fetch_run_finops_state_sql` (remove Cartesian join `step_executions × audit_ledger`).
  - Fix `BudgetGuardService.evaluate_budget_allowance` to aggregate monthly along `GLOBAL -> BU -> TEAM -> WORKSPACE` with `warning_threshold_pct` and `hard_stop_pct`.
  - In `approve_budget_override`, transactionally persist `BudgetOverrideApproved` in `domain_events_outbox` + `audit_ledger` and trigger resumption of `PAUSED_*` steps -> `PENDING` + DBOS wakeup when applicable.
  - Replace SSE `contextlib.suppress(Exception)` with structured `get_logger` logging.
- `packages/orcia-core/src/orcia_core/audit_finops/cognitive_impact_service.py` & `_internal/sql_cognitive_recommendations.py`:
  - Update `workflow_definitions.adaptive_gate_policy` in `apply_policy_recommendation`, and raise `ResourceNotFoundError` (`404`) if `recommendation_id` is unknown.
- `packages/orcia-core/src/orcia_core/permissions/connector_invoker.py`:
  - True async loop with `await asyncio.sleep(wait_s)` in `invoke_async` (`MAJOR-02`).
- `packages/orcia-core/src/orcia_core/kernel/_finops_audit_events.py`:
  - Include `"actor_id": actor_id` in `AdminConnectionTested.create` (`MAJOR-03`).
- `apps/worker/src/orcia_worker/outbox_relay.py`:
  - Inject `AuditLedgerOutboxSubscriber(SqlAuditLedgerService(engine))` into `OutboxEventBus` (Dramatiq/DBOS/SQL batch relay).

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` & `orchestration_and_settings.py`:
  - Wire `BudgetGuardService` into `CognitiveModelRouterService(..., budget_guard=...)`.
  - Synchronize `_engine` on `finops_accounting_service` and `cognitive_impact_service` in `core_and_lifespan.py`.
  - Replace `assert engine is not None` in `get_finops_accounting_service` with resolution via `get_or_create_shared_db_engine(request)` / `OrciaDomainError` 503.
  - Split `core_and_lifespan.py` under `< 350` lines (`MINOR-01`).
- `apps/api/src/orcia_api/routers/{audit_ledger,finops,finops_cognitive,finops_remote}.py` & `_finops_auth_guards.py`:
  - Close IDOR gaps on all `GET` routes (filtering via `resolve_accessible_workspaces` / rejecting with `403 ScopeAccessDeniedError`).
  - On all mutations, resolve the true scope server-side from PostgreSQL, call `auth_svc.evaluator.enforce_scope_mutation_guard`, and verify `PLATFORM_ADMIN` / `BU_DIRECTOR` / `TEAM_LEAD` permissions on `GLOBAL`/`BU`/`TEAM`.
  - Remove `assert applied.applied_at is not None` in `finops_cognitive.py`.
- `apps/api/src/orcia_api/routers/ai_models_hub.py` & `mcp_and_test_bench.py`:
  - Inject `user: CurrentUserDep` in `ai_models_hub.py` for `AdminConnectionTested` (`MAJOR-03`) and split `ai_models_hub.py` under `< 350` lines (`MINOR-01`).
  - Unify remote invocation in `mcp_and_test_bench.py` via `ConnectorInvoker` where applicable (`MAJOR-02`).
- `apps/api/src/orcia_api/schemas/finops.py` & `packages/api-client/`:
  - Expose `sample_paused_run_id`, `paused_reason` (`"BUDGET" | "RETRIES"`), and `has_declared_baseline: bool` in Pydantic schemas.
  - Export `auditFinops` in `packages/api-client/src/domains/auditFinops.ts` and `packages/api-client/src/index.ts`.
  - Regenerate the OpenAPI SDK via `.venv/bin/python scripts/export_openapi.py` (`0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/primitives/ActivityProvenanceModal.tsx` (moved from `apps/web/src/routes/`) using RGAA-accessible `<OrciaDialog>` (`MAJOR-05`) and exported from `@orcia/ui`.
- `apps/web/src/routes/activityApiBridge.ts`: replace `globalThis.fetch` with the typed `@orcia/api-client` (`auditFinops`, Bearer + `X-Orcia-*`).
- `apps/web/src/features/finops/finopsMappers.ts`, `features/finops/index.tsx`, `FinopsProcessAndTiersTab.tsx`, `FinopsBudgetPolicyModal.tsx`, `FinopsBudgetOverrideModal.tsx`, `FinopsHumanMasteryTab.tsx`:
  - Map `sample_paused_run_id` and `paused_reason` without `workflowId` fallback, disable/hide the override button when absent, and pass `workspace_id` in `handleSubmitOverride`.
  - Fix `scopeId` UUID resolution in `features/finops/index.tsx` (never pass `"scope-global"` to `WORKSPACE`/`TEAM` pills).
  - Pass `currentScopeId` to `FinopsBudgetPolicyModal` + `useEffect` on `[open, currentScopeType, currentScopeId]`, and reset `FinopsBudgetOverrideModal` via `useEffect`.
  - Replace hardcoded labels (`"Run:"`, FR fallbacks, raw enums) via `i18n`, remove the duplicate `/finops` header, and split `contextualHelpCatalog.ts` and `fr.ts`/`en.ts` under `< 350` lines (`MINOR-01`, `MINOR-02`).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a & 1b**: Update/complete Python unit tests (`test_story_6_1..6_4_*.py`) and Vitest (`story-6-1..6-4-*.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **Layer 2 (`PG18`)**: Verify `test_story_6_*.py` with strict assertions on non-empty `processes`, Cartesian-free aggregation, `BU`/`TEAM` hierarchy, Outbox -> `audit_ledger`, `BudgetGuardService`, and RBAC/IDOR.
- **Layer 3 (`Contracts`)**: `export_openapi.py` `0-diff`, `lint-imports`, `lint_spine.py`, `tests/contract`.
- **Layer 4 (`Evals`)**: `tests/evals`.
- **Security Layer**: `tests/security` (read IDOR, `403` observer/out-of-scope on mutations, secret leaks).
- **Layer 5 (`Playwright E2E`)**: `11-screens-smoke-without-server-errors.spec.ts` and `12-finops-and-audit-provenance.spec.ts` (mobile `scrollWidth <= innerWidth` assertion + desktop real-data/provenance scenario).
- **Registry & Site**: Update `docs/product/capabilities.yaml` (`CAP-065`, `CAP-200`), `sprint-status.yaml` (`epic-6: done`), `pnpm site:sync && pnpm site:check`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created / Modified / Deleted Files Summary
| Layer / Module | Created (`C`), Modified (`M`), or Deleted (`D`) Files | Role & Traceability (`BLOCKING` / `MAJOR` / `MINOR`) |
| --- | --- | --- |
| **Alembic Migrations** | `M` `infra/migrations/versions/20261116_0601_story_6_1_audit_ledger_append_only.py`, `M` `20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py`, `C` `20261117_0605_epic6_review_adaptive_gate_policy_check.py` | `MINOR-03` (hardened `downgrade()` on `0601`/`0602`), `MAJOR-01` (widened `adaptive_gate_policy` `CHECK` on `workflow_definitions`, `head` = `20261117_0605`) |
| **`orcia_core` Core (`audit_finops`, `kernel`, `orchestration`, `permissions`)** | `C` `packages/orcia-core/src/orcia_core/audit_finops/_finops_accounting_helpers.py`, `_internal/_sql_finops_baselines.py`, `_internal/_sql_scope_filter.py`, `sql_finops_dashboard_processes.py`, `permissions/_connector_invoker_loops.py`; `M` `_internal/sql_audit_ledger.py`, `_internal/sql_audit_ledger_mappers.py`, `_internal/sql_cognitive_impact.py`, `_internal/sql_cognitive_recommendations.py`, `_internal/sql_connector_circuit.py`, `_internal/sql_connector_quotas.py`, `_internal/sql_finops_accounting.py`, `_internal/sql_finops_dashboard.py`, `budget_guard_service.py`, `cognitive_impact_service.py`, `connector_quota_service.py`, `finops_accounting_service.py`, `finops_models.py`, `models.py`, `outbox_subscriber.py`; `M` `kernel/_finops_audit_events.py`, `orchestration/_cognitive_budget_guard.py`, `permissions/connector_invoker.py`, `permissions/evaluator.py` | `BLOCKING-01..05`, `BLOCKING-RES-01` (`workspace_id` + `scope_path = WORKSPACE/{ws_id}` assignment and strict `fetch_applied_recommendations_sql` filtering), `BLOCKING-RES-02` (`list_workflow_baselines_sql` isolation on `?scope_type=GLOBAL` by `allowed_workspace_ids`), `MAJOR-01..04`, `MINOR-01`/`03` (replaced `contextlib.suppress` with `get_logger`, split `< 325` l. across `connector_invoker`, `sql_finops_accounting`, `finops_accounting_service`, `sql_cognitive_impact`, `sql_finops_dashboard`) |
| **Worker & FastAPI (`apps/worker`, `apps/api`)** | `C` `apps/api/src/orcia_api/dependencies/_core_providers.py`, `apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py`, `apps/api/src/orcia_api/routers/_finops_auth_guards.py`, `apps/api/src/orcia_api/routers/_finops_scope_guards.py`; `M` `apps/worker/src/orcia_worker/outbox_relay.py`, `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`, `orchestration_and_settings.py`, `routers/ai_models_hub.py`, `routers/audit_ledger.py`, `routers/finops.py`, `routers/finops_cognitive.py`, `routers/finops_remote.py`, `schemas/finops.py` | `BLOCKING-02` (`sample_paused_run_id`, `paused_reason`), `BLOCKING-04` (wired `AuditLedgerOutboxSubscriber` + `BudgetGuardService` + `run_resumer`), `BLOCKING-05` (read checks + `enforce_scope_mutation_guard`), `MAJOR-03` (`CurrentUserDep` in `ai_models_hub`), `MAJOR-04` (removed `assert`, SSE logging), `MINOR-01` (`< 320` lines across `core_and_lifespan.py`, `ai_models_hub.py`, `_finops_auth_guards.py`, and `_finops_scope_guards.py`) |
| **SDK `@orcia/api-client` & UI `@orcia/ui`** | `C` `packages/api-client/src/domains/auditFinops.ts`, `packages/ui/src/primitives/ActivityProvenanceModal.tsx`; `M` `packages/api-client/{openapi.json,src/generated/schema.ts,src/index.ts}`, `packages/ui/src/index.ts`, `ActivityLogExplorerView.tsx`, `FourZoneDirectionCShell.tsx`, `activityLogHelpers.ts`, `finops/{FinopsBudgetOverrideModal,FinopsBudgetPolicyModal,FinopsDashboardTypes,FinopsGovernanceDashboardView,FinopsHumanMasteryTab,FinopsProcessAndTiersTab}.tsx` | `BLOCKING-02`/`03` (`auditFinops`, removed `workflowId` fallback, `scopeId`), `MAJOR-05` (`ActivityProvenanceModal` on `OrciaDialog`, mobile shell collapse `< 768px`/`< 1024px`), `MINOR-02` (`i18n` enums/prefixes, modal resets) |
| **Frontend `apps/web` & E2E** | `C` `apps/web/src/components/_contextualHelpSections.ts`, `apps/web/src/i18n/locales/gates_and_inbox_labels.ts`; `D` `apps/web/src/routes/ActivityProvenanceModal.tsx`; `M` `apps/web/src/components/{ModuleWorkspaceView,ShellContainer,contextualHelpCatalog,useShellContainerState}.ts(x)`, `features/finops/{finopsMappers,index}.ts(x)`, `i18n/locales/{activity_labels,en,finops_human_mastery_labels,finops_labels,fr}.ts`, `routes/{activity.tsx,activityApiBridge.ts}`, `__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`, `e2e/12-finops-and-audit-provenance.spec.ts` | `BLOCKING-02`/`03` (zero raw `fetch` in `activityApiBridge.ts`, `scopeId` UUID without `"scope-global"`), `MAJOR-05` (mobile `scrollWidth <= innerWidth` & desktop E2E), `MINOR-01` (split `< 350` lines), `MINOR-02` (removed duplicate `/finops` header + `ActivityProvenanceModal` in dead-button audit) |
| **Tests & Governance / Catalog** | `M` `tests/unit/test_story_6_{2_budget_circuit_guards,2_finops_accounting_decimal,3_cognitive_governance_and_drift,4_sql_connector_quotas_unit}.py`, `tests/integration/api/test_story_6_{1_audit_ledger,2_finops,3_cognitive_impact,4_connector_quotas}_postgres18.py`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/sprint-status.yaml`, `docs/implementation-artifacts/tech-lead-reports/README.md`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`; `D` `docs/implementation-artifacts/epic-6-final-review.md` | Closed `epic-6: done`, `CAP-065`/`CAP-200`, permanently archived `epic-6-final-review.md` findings, regenerated `site:sync` (`145` reports) |

### 3.2 Metrics & Quality (Before / After)
- **Python Quality & Contracts (`ruff`, `mypy`, `lint-imports`, `lint_spine`, `OpenAPI`)**:
  - `.venv/bin/ruff format --check .`: **PASS** (`930` formatted files).
  - `.venv/bin/ruff check .`: **PASS** (`All checks passed!`).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **PASS** (`Success: no issues found in 407 source files`).
  - `.venv/bin/lint-imports`: **PASS** (`Contracts: 5 kept, 0 broken` across `450` files / `2984` dependencies).
  - `.venv/bin/python scripts/export_openapi.py --check`: **PASS** (`0-diff`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **PASS** (`total_findings: 0`).
- **Coverage & Test Suites**:
  - Full combined Python suite (`.venv/bin/pytest -q tests/unit tests/contract tests/evals tests/security tests/integration --cov=packages/orcia-core --cov-fail-under=90`): **674 passed, 0 failed, 0 skipped**, combined `packages/orcia-core` coverage = **91.41%** (`17235` Stmts / `1007` Miss / `3620` Branch / `611` BrPart, meeting `>= 90%`).
  - Epic 6 PostgreSQL 18 / Redis 7.4 `testcontainers` integration (included in the `674` passing tests, `test_story_6_2` & `test_story_6_3` enriched with `BLOCKING-RES-01` and `BLOCKING-RES-02`): cross-workspace isolation on applied recommendations and `?scope_type=GLOBAL` baselines, non-empty `processes` without Cartesian product, recursive `BU` filtering, Outbox + `audit_ledger` `BudgetOverrideApproved`, `workflow_definitions.adaptive_gate_policy == 'SAMPLING_20_PCT'`, `404`, and IDOR `403` rejections.
  - TypeScript suite (`pnpm turbo run lint typecheck test`): **9/9 tasks successful** (`@orcia/api-client`: `13` tests, `@orcia/ui`: `107` tests including `min={warningPct}` fix in `FinopsBudgetPolicyModal.tsx`, `@orcia/web`: `128` tests including the dead-button and silent-catch audit).
  - Playwright E2E (`e2e/11-screens-smoke-without-server-errors.spec.ts` and `e2e/12-finops-and-audit-provenance.spec.ts`): **4 passed, 4 skipped (project-scoped desktop/mobile), 0 failed**, `0` `wd.title` / `UndefinedColumn` SQL errors, mobile `scrollWidth <= innerWidth` verified on `/finops` and `/activity`.
- **File Sizing & GitNexus Analysis**:
  - Re-indexing `npx gitnexus analyze`: `28,854 nodes | 51,381 edges | 441 clusters | 1,325 flows`.
  - Anti-orphan SQL adapter check (upstream `gitnexus_impact` outside tests): `impactedCount >= 1` confirmed for all Epic 6 SQL adapters.
  - Files split below `< 325` lines: `_finops_auth_guards.py` (**180 l.**), `_finops_scope_guards.py` (**264 l.**), `_sql_scope_filter.py` (**271 l.**), `sql_finops_dashboard.py` (**264 l.**), `sql_finops_dashboard_processes.py` (**209 l.**), `connector_invoker.py` (**214 l.**), `_connector_invoker_loops.py` (**301 l.**), `sql_finops_accounting.py` (**322 l.**), `_sql_finops_baselines.py` (**190 l.**), `finops_accounting_service.py` (**307 l.**), `_finops_accounting_helpers.py` (**159 l.**), `sql_cognitive_impact.py` (**310 l.**), `sql_cognitive_recommendations.py` (**224 l.**), `_cognitive_budget_guard.py` (**297 l.**), `ai_models_hub.py`, `core_and_lifespan.py`, `contextualHelpCatalog.ts`, `fr.ts`, `en.ts`.

### 3.3 5-Layer Test Compliance & Closure (`AD-17`)
| `AD-17` Layer & Guardrail | Status | Evidence / Command |
| --- | --- | --- |
| **Layers 1, 2 & 5 — Full Python Pyramid + PG18 + Redis 7.4 + Evals + Security** | ✅ PASS | `.venv/bin/pytest -q tests/unit tests/contract tests/evals tests/security tests/integration --cov=packages/orcia-core --cov-fail-under=90` (**674 passed, 0 failed, 0 skipped**, combined coverage **91.41%**), `alembic heads` = `20261117_0605` |
| **Layer 3 — Contracts & OpenAPI SDK + Vitest UI** | ✅ PASS | `export_openapi.py --check` (`0-diff`) & `pnpm turbo run lint typecheck test` (**9/9 tasks**) |
| **Layer 4 — Playwright E2E (Desktop & Mobile)** | ✅ PASS | `playwright test e2e/11-... e2e/12-...` (`4 passed, 4 skipped (project-scoped), 0 failed`) |
| **Day-0 Ground Truth & `CAP-*` Catalog / Sprint** | ✅ PASS | `09_reset_db_first_boot.py --dry-run` (`cleared_tables=66, remaining_users=0`), `pnpm site:sync && pnpm site:check` (`60/60` live capabilities), `epic-6: done` (`sprint-status.yaml`), deleted `epic-6-final-review.md` |
