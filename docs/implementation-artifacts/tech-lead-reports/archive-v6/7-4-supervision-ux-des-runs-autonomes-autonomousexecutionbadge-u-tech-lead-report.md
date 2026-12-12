# Story 7.4 — UX Supervision of Autonomous Runs (`AutonomousExecutionBadge`, `UX-DR17`), Emergency Exits, Post-Hoc Sampling & `SM-A1..A3` Metrics

- **Date**: 2026-11-17
- **Story / Sprint Key**: `7-4-supervision-ux-des-runs-autonomes-autonomousexecutionbadge-u` (`Epic 7`)
- **Capability(ies)**: `CAP-201` (`status: partial -> live`, `verification: runtime`), `CAP-202` (`status: live`, `verification: runtime`) — classification: `ux`
- **Author / Context**: Enable BU Directors, Team Leads, and SecOps Auditors (`Claire UJ-8/UJ-11`, `Marc UJ-5`, `Sophie UJ-6`) to visually distinguish any run or help article executed without human intervention (`AutonomousExecutionBadge` Cyan/Cobalt `#0284C7` / `#F0F9FF`, never `#6D28D9`), view autonomous executions grouped by trigger in the `Notifications` drawer and on `/processes`, trigger in 1 click **Emergency stop** (`KILL_SWITCH_STOPPED`, effective at the `@DBOS.step` boundary `AD-21.5`) and **Cancel / restore previous version** (`@v(N-1)` in `catalog_items` + Redis cache invalidation `< 10 ms` including from `ShellContextualHelpColumn.tsx`), audit a fraction of autonomous runs via post-hoc sampling (`10–20%`), and track `SM-A1..A3` indicators inside the existing **"Human Mastery & Quality"** tab of `/finops` (`0` new tabs, hidden when `0` autonomous executions, strict isolation from `SM-C1/C2`) with 100% business-oriented FR/EN microcopy free of technical jargon (`FR-27`, `FR-29`, `AD-19`, `AD-21`, `AD-22`, `UX-DR17`, `Principle D.4`, `SM-C1..C2`, `SM-A1..A3`).
- **Associated Commits**: *(in progress — branch `feat/epic-7-observability-autonomous-contracts-and-supervision`)*

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
- Stories 7.1 and 7.2 delivered autonomy contracts (`autonomy_contracts`, single signature `TEAM_LEAD`/`BU_LEAD`/`PLATFORM_ADMIN`) and idempotent event triggers (`workflow_triggers`, `trigger_webhook_deliveries`, `trigger-dispatcher`, SSE circuit breaker).
- However, no operational supervision point or human emergency exit is yet exposed in the Direction C portal:
  - Operators cannot yet tell at a glance an automatically produced run or help article under contract (`UX-DR17`) from a step requiring human authoring (`#6D28D9`).
  - Emergency stopping of an in-flight autonomous run (`KILL_SWITCH_STOPPED`) and 1-click restoration `@v(N-1)` of an automatically generated artifact or `HELP_ARTICLE` exist neither in the PostgreSQL 18 schema nor in the API or UI.
  - Autonomous runs (`0 min` human time) risk polluting the interactive counter-metrics `SM-C1` (expedited validations) and `SM-C2` (active framing ratio) unless explicitly isolated (`execution_regime != 'AUTONOMOUS_CONTRACT'`).
  - No post-hoc sampling mechanism (`10–20%`) or `Decimal` calculation of the 3 autonomy indicators (`SM-A1`, `SM-A2` with `>= 1%` alert, `SM-A3`) is yet persisted or displayed in `/finops` ("Human Mastery & Quality").
- **Specific `ARCHITECTURE-SPINE.md` & `GEMINI.md` Constraints**:
  - Strict Alembic chaining from `head = "20261117_0702"` preserving **100%** of existing `CHECK` values on `workflow_runs.status` and `domain_events_outbox.event_type`, plus updating `09_reset_db_first_boot.py`.
  - `AD-19` boundaries (`lint-imports` 5 contracts preserved), zero framework imports in `orcia_kernel`, zero synchronous HTTP/DB clients in FastAPI routers (`TID251`), OpenAPI `0-diff`, and strict separation between `@orcia/ui` and `apps/web` (`0` hex outside `tokens.css`, `<OrciaIcon />`, `0` internal jargon, `0` dead buttons / `.catch(() => undefined)`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `ProcessesHubPage` (`apps/web/src/features/processes/ProcessesHubPage.tsx`, `438` L): `risk: LOW`, `impactedCount: 1` (`d=1`: `processesRoute.component` in `apps/web/src/router.tsx`).
  - `InteractiveRunDrawer` (`apps/web/src/features/processes/execution/InteractiveRunDrawer.tsx`, `599` L): `risk: LOW`, `impactedCount: 4` (`d=1`: `ProcessesHubPage`, `WorkflowFiveBlocksCanvas`; `d=2`: `processesRoute.component`, `processesStudioRoute.component`).
  - `FourZoneNotificationsDrawer` (`packages/ui/src/primitives/FourZoneNotificationsDrawer.tsx`, `173` L): `risk: LOW`, `impactedCount: 3` (`d=1`: `FourZoneDirectionCShell`; `d=2`: `InnerShellContainer`; `d=3`: `ShellContainer`).
  - `ShellContextualHelpColumn` (`apps/web/src/components/ShellContextualHelpColumn.tsx`, `40` L): `risk: LOW`, `impactedCount: 3` (`d=1`: `InnerShellContainer`; `d=2`: `ShellContainer`; `d=3`: `RootLayoutComponent`).
  - `FinopsHumanMasteryTab` (`packages/ui/src/primitives/finops/FinopsHumanMasteryTab.tsx`, `337` L): `risk: HIGH`, `impactedCount: 3` (`d=1`: `FinopsGovernanceDashboardView`; `d=2`: `FinopsFeaturePanel`; `d=3`: `ModuleWorkspaceView`).
  - `get_cognitive_impact` (`apps/api/src/orcia_api/routers/finops_cognitive.py`, `148` L): `gitnexus_context` shows outgoing calls to `resolve_finops_read_scope` and `validate_uuid` and participation in 5 access-control flows (`Has_org_unit`, `Get_ancestor_org_unit_ids`, `_user_is_member_of_node`, `_user_leads_node`, `Get_workspace`).
  - `sql_cognitive_impact.py` (`packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_cognitive_impact.py`, `310` L): hosts `fetch_cognitive_mastery_overview_sql` and `fetch_workflow_cognitive_breakdown_sql`, which must filter `wr.execution_regime != 'AUTONOMOUS_CONTRACT'` to isolate `SM-C1` and `SM-C2`.
  - `portal_and_help.py` (`apps/api/src/orcia_api/routers/portal_and_help.py`, `322` L): `resolve_contextual_help` and `rollback_contextual_help` participate in flows `Resolve_contextual_help -> Build_help_redis_cache_key` and `Rollback_contextual_help` on `ContextualHelpResolutionService`.
- **Exploration & Key Figures (File Sizes & Database)**:
  - `InteractiveRunDrawer.tsx` (`599` L), `ProcessesHubPage.tsx` (`438` L), `FinopsHumanMasteryTab.tsx` (`337` L), and `sql_cognitive_impact.py` (`310` L) reach or exceed the `300–400` line threshold.
  - Existing constraints in `20261117_0701` and `20261117_0702` define `ck_workflow_runs_status` (12 statuses including `PAUSED_AUTONOMOUS_ESCALATION`, `COMMITTED_AUTONOMOUS`, `ROLLED_BACK`) and `domain_events_outbox_event_type_check` (26 event types including `WorkflowPublished`, `TriggerCircuitOpened`, `AutonomousEscalated`).
- **Refactoring & Emerging Technical Debt Mitigation Opportunities**:
  - **Systematic modular extraction (`< 350` L/file)**:
    - Backend: isolate post-hoc and emergency-exit logic into `packages/orcia-core/src/orcia_core/audit_finops/post_hoc_audit.py` (`< 280` L) and `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_autonomous_metrics.py` (`< 280` L), as well as the execution supervision/emergency-exit service into `packages/orcia-core/src/orcia_core/orchestration/autonomous_supervision.py` (`< 280` L) and `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_autonomous_supervision.py` (`< 280` L), plus a dedicated router `apps/api/src/orcia_api/routers/autonomous_supervision.py` (`< 280` L).
    - Frontend `@orcia/ui`: create `AutonomousExecutionBadge.tsx` (`< 220` L) and `FinopsAutonomousGovernanceSection.tsx` (`< 280` L) so as not to bloat `FinopsHumanMasteryTab.tsx`.
    - Frontend `apps/web`: create `AutonomousRunsSupervisionPanel.tsx` (`< 280` L) and `useAutonomousRunsSupervision.ts` (`< 200` L) wired to `ProcessesHubPage.tsx` (trimmed under `350` L by extracting the VSM/cards block if needed), and extract the grouped autonomous notifications section into `FourZoneAutonomousNotificationsGroup.tsx` (`< 180` L) to keep `FourZoneNotificationsDrawer.tsx` concise.
    - `DRY` reuse of existing guards `enforce_scope_level_mutation` / `enforce_observer_headers_guard` (`_finops_auth_guards.py`), `SqlAuditLedgerService`, `InMemorySseBrokerAdapter` / `SseBroadcastPort`, and `ContextualHelpResolutionService` (`rollback_to_previous_version` + `help:route:*` invalidation).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/20261117_0704_story_7_4_post_hoc_audit_and_kill_switch.py`)
- **`down_revision = "20261117_0702"`** (reversible raw SQL in `upgrade()` and `downgrade()`):
  1. Creation of `autonomous_post_hoc_audits` table:
     - `id UUID PRIMARY KEY` (`UUIDv7`)
     - `run_id UUID NOT NULL UNIQUE REFERENCES workflow_runs(id) ON DELETE CASCADE`
     - `workspace_id UUID NOT NULL`
     - `contract_id UUID NOT NULL REFERENCES autonomy_contracts(id) ON DELETE CASCADE`
     - `review_status VARCHAR(48) NOT NULL DEFAULT 'PENDING_SAMPLE' CHECK (review_status IN ('PENDING_SAMPLE', 'VALIDATED', 'INVALIDATED_ROLLED_BACK'))`
     - `reviewer_user_id UUID NULL`
     - `review_comment TEXT NULL`
     - `sampled_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`
     - `reviewed_at TIMESTAMPTZ NULL`
     - Index `idx_post_hoc_audits_ws_status ON autonomous_post_hoc_audits (workspace_id, review_status)`.
  2. Expansion of `workflow_runs.status` `CHECK` (`ck_workflow_runs_status`) preserving 100% of the 12 existing statuses (`20261117_0701`) and adding `'KILL_SWITCH_STOPPED'`.
  3. Expansion of `domain_events_outbox.event_type` `CHECK` (`domain_events_outbox_event_type_check`) preserving 100% of the 26 existing types (`20261117_0702`) and adding `'PostHocSampleSelected'`, `'KillSwitchActivated'`, `'AutonomousArtifactRolledBack'`.
- Update of `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `infra/scripts/maintenance/09_reset_db_first_boot.py` inserting `"autonomous_post_hoc_audits"` before `"workflow_runs"` and `"autonomy_contracts"`.

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `packages/orcia-connectors/`)
- **Kernel Events (`orcia_core.kernel._governance_events` & `events.py`)**:
  - Addition of the 3 immutable `DomainEvent` types: `PostHocSampleSelected`, `KillSwitchActivated`, `AutonomousArtifactRolledBack`.
  - Registration in `AUDITABLE_EVENT_TYPES` + `_build_event_summary` (`audit_finops/outbox_subscriber.py`) with business summaries free of secrets and jargon.
- **Post-Hoc Sampling & `SM-A1..A3` Metrics (`orcia_core/audit_finops/post_hoc_audit.py`, `_internal/sql_autonomous_metrics.py`)**:
  - Stratified/deterministic sampling (`10–20%`, default `0.15` per `contract.post_hoc_sampling_rate`) on every run closed as `COMMITTED_AUTONOMOUS`: idempotent insertion (`ON CONFLICT (run_id) DO NOTHING`) into `autonomous_post_hoc_audits`, publication of `PostHocSampleSelected` to `domain_events_outbox` + `audit_ledger`, and creation of a priority notification `POST_HOC_AUDIT_SAMPLE`.
  - Strict calculation in `Decimal` / `NUMERIC(12,6)`:
    - `SM-A1` (`autonomous_escalation_rate`) = `PAUSED_AUTONOMOUS_ESCALATION / total_autonomous_runs`.
    - `SM-A2` (`post_hoc_invalidation_rate`) = `INVALIDATED_ROLLED_BACK / sampled_or_reviewed_runs` (alert `invalidation_alert = True` as soon as `SM-A2 >= Decimal("0.01")`).
    - `SM-A3` (`avg_autonomous_cost_usd`, `avg_ttm_gain_minutes`).
- **Strict Isolation of `SM-C1` and `SM-C2` (`sql_cognitive_impact.py`, `cognitive_impact_service.py`)**:
  - Explicit exclusion of runs with `execution_regime = 'AUTONOMOUS_CONTRACT'` in SQL aggregation queries for `SM-C1` (expedited validations) and `SM-C2` (active framing ratio) to ensure autonomous runs (`0 min` human time) never skew `SM-C1` or `SM-C2`.
- **Emergency Exits & `@DBOS.step` Boundary (`orcia_core/orchestration/autonomous_supervision.py`, `_internal/sql_autonomous_supervision.py`, `orcia_connectors/autonomous_runner.py`, `orcia_core/orchestration/_internal/dbos_engine.py`)**:
  - Check for emergency stop (`KILL_SWITCH_STOPPED`) at every `@DBOS.step` boundary (`AD-21.5`) in `execute_autonomous_contract_run` and `_orcia_durable_run_workflow`.
  - `emergency_stop(run_id, actor, suspend_trigger=...)`: transitions the run to `KILL_SWITCH_STOPPED`, optionally suspends the associated trigger (`CIRCUIT_OPEN`), emits `KillSwitchActivated` (`domain_events_outbox` + `audit_ledger`), and broadcasts the SSE event `< 500 ms` on `channel:workspace:{ws_id}`.
  - `invalidate_and_restore(run_id, actor, comment, help_resource_id=...)`: for a `HELP_ARTICLE` item, restores `@v(N-1)` in `catalog_items` and immediately invalidates Redis cache `help:route:*` (`< 10 ms`); transitions the sample/run to `INVALIDATED_ROLLED_BACK` / `ROLLED_BACK`, logs to `audit_ledger`, and publishes `AutonomousArtifactRolledBack` to `domain_events_outbox` + SSE `< 500 ms`.
  - `review_post_hoc_sample(run_id, actor, decision, comment)`: validates (`VALIDATED`) or invalidates with `@v(N-1)` restoration (`INVALIDATED_ROLLED_BACK`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- **Pydantic v2 Schemas**:
  - Enrichment of `apps/api/src/orcia_api/schemas/finops.py` (`AutonomousGovernanceMetricsSchema`, optional `autonomous_governance` field on `CognitiveImpactDashboardResponse`).
  - New module `apps/api/src/orcia_api/schemas/autonomous_supervision.py` registered in `SCHEMA_DOMAIN_MODULES` of `scripts/export_openapi.py`.
  - Enrichment of `ContextualHelpResolveResponse` (`apps/api/src/orcia_api/schemas/catalog.py`) and `portal_and_help.py` with optional metadata `is_autonomous_generated`, `autonomous_run_id`, `contract_label`, `trigger_label`, `previous_version_available`.
- **FastAPI Endpoints** (`apps/api/src/orcia_api/routers/autonomous_supervision.py` & `finops_cognitive.py`):
  - Protected by `resolve_request_user`, `resolve_finops_read_scope` / `enforce_scope_level_mutation`, and `READ_ONLY_OBSERVER` guard (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`):
    - `GET /api/v1/workspaces/{workspace_id}/autonomous-runs`
    - `POST /api/v1/runs/{run_id}/emergency-stop`
    - `POST /api/v1/runs/{run_id}/invalidate-and-restore`
    - `POST /api/v1/runs/{run_id}/post-hoc-review`
- **`@orcia/api-client` SDK**:
  - OpenAPI 3.1 regeneration via `.venv/bin/python scripts/export_openapi.py` (`--check` `0-diff`), addition of typed client `packages/api-client/src/domains/autonomousSupervision.ts` and export in `packages/api-client/src/index.ts`.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- **Direction C Tokens (`packages/ui/src/styles/tokens.css`)**:
  - Addition of `--color-autonomous-badge-bg: #F0F9FF`, `--color-autonomous-badge-fg: #0284C7`, `--color-autonomous-badge-border: #BAE6FD` (zero `#hex` outside `tokens.css`, zero `--color-human-led-violet` on autonomy badges).
- **`@orcia/ui` Primitives**:
  - `AutonomousExecutionBadge.tsx` (`< 220` L): Cyan/Cobalt badge (`UX-DR17`), business label *"Automated under contract"*, trigger/contract mention, optional buttons *"Emergency stop"* (`onEmergencyStop`) and *"Cancel and restore previous version"* (`onInvalidateAndRestore`), exclusively via `<OrciaIcon />`.
  - `FinopsAutonomousGovernanceSection.tsx` (`< 280` L): mounted **inside** `FinopsHumanMasteryTab.tsx` (`0` new tabs in `/finops`), hidden when `totalAutonomousRuns === 0`, displaying the 3 autonomy indicators, visual alert when invalidation rate `>= 1%`, and the queue of items sampled for post-hoc quality control (`Validate` / `Cancel and restore previous version`), with `<ContextualInfoTriggerButton />`.
  - `FourZoneNotificationsDrawer.tsx` + `FourZoneAutonomousNotificationsGroup.tsx`: grouping of nominal autonomous executions by trigger in a collapsed-by-default block (`<details>` / expandable button), while escalations, suspended triggers, and quality-control samples surface at top priority.
- **Mounting `apps/web`**:
  - `/processes`: `AutonomousRunsSupervisionPanel.tsx` (`< 280` L) + `useAutonomousRunsSupervision.ts` in `ProcessesHubPage.tsx` (with `ProcessesHubPage.tsx` trimmed under `350` L) and `UX-DR17` badge on autonomous items.
  - `ShellContextualHelpColumn.tsx` + `ContextualHelpColumnAndCenter.tsx`: display of `AutonomousExecutionBadge` when the active article was auto-generated (`isAutonomousGenerated`), with 1-click button *"Cancel and restore previous version"* invalidating the cache and refreshing the article (`F5` survival).
  - `apps/web/src/i18n/locales/{fr,en}.ts` & `autonomous_supervision_labels.ts`: 100% business-oriented FR/EN microcopy, zero technical jargon (`Kill-Switch`, `Rollback`, `Tie-Break`, `Service Principal`, `CIRCUIT_OPEN`, `POST_HOC_AUDIT_SAMPLE`, `AUTONOMOUS_CONTRACT`, `SM-A1..A3`, `DBOS`, `PostgreSQL`, `Redis`, `Outbox` banned in UI).

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a (`tests/unit/test_story_7_4_post_hoc_audit_and_autonomous_metrics.py`)**: `Decimal` calculations `SM-A1..A3`, `>= 1%` alert threshold, `SM-C1/C2` isolation, `10–20%` sampling, emergency stop at step boundary, `@v(N-1)` restoration + Redis invalidation `< 10 ms`.
- **Layer 1b (`apps/web/src/__tests__/story-7-4-autonomous-supervision-and-finops.test.tsx`)**: Cyan/Cobalt `AutonomousExecutionBadge` rendering (`0` violet), Notifications drawer grouping, `/finops` empty hiding, emergency stop / restoration + `F5` survival (`unmount()` -> `render()`), passing `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `design-system-look-and-feel-isolation.test.tsx`, `icon-registry-centralization.test.tsx`, and explicit check confirming zero banned jargon in FR/EN dictionaries.
- **Layer 2 (`tests/integration/api/test_story_7_4_supervision_rollback_postgres18.py`)**: migration `20261117_0704` reversibility, FastAPI `AsyncClient` HTTP calls -> PostgreSQL 18 + direct `SELECT` verifying `KILL_SWITCH_STOPPED`, `autonomous_post_hoc_audits`, `@v(N-1)` restoration in `catalog_items` + real Redis `testcontainers`, `SM-C1/C2` vs `SM-A1..A3` isolation, and real execution of `pnpm db:reset`.
- **Layer 3 (Contracts)**: `export_openapi.py --check` (`0-diff`), `lint-imports`, `mypy --strict`, `ruff`.
- **Security Layer (`tests/security/test_story_7_4_observer_and_rbac_guards.py`)**: `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection on `/emergency-stop`, `/invalidate-and-restore`, `/post-hoc-review`, and scope check.
- **Layer 5 (`apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts`)**: Desktop `1440×900` + Mobile `390×844` covering Studio V2 (contract + trigger + autonomous execution), badge in `/processes` and `Notifications` drawer, emergency stop / `@v(N-1)` restoration, `/finops` "Human Mastery & Quality" tab.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Table of Created & Modified Files

| Layer | Created Files | Modified Files |
| :--- | :--- | :--- |
| **Alembic & Maintenance** | `infra/migrations/versions/20261117_0704_story_7_4_post_hoc_audit_and_kill_switch.py` | `infra/scripts/maintenance/09_reset_db_first_boot.py` |
| **Kernel & Hexagonal Core (`orcia_core` / `orcia_connectors`)** | `packages/orcia-core/src/orcia_core/kernel/_autonomous_supervision_events.py`, `packages/orcia-core/src/orcia_core/audit_finops/post_hoc_audit_models.py`, `packages/orcia-core/src/orcia_core/audit_finops/post_hoc_audit.py`, `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_autonomous_metrics.py`, `packages/orcia-core/src/orcia_core/orchestration/_autonomous_supervision_models.py`, `packages/orcia-core/src/orcia_core/orchestration/autonomous_supervision.py`, `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_autonomous_supervision.py`, `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_autonomous_rollback.py` | `packages/orcia-core/src/orcia_core/kernel/events.py`, `packages/orcia-core/src/orcia_core/audit_finops/__init__.py`, `packages/orcia-core/src/orcia_core/audit_finops/cognitive_impact_models.py`, `packages/orcia-core/src/orcia_core/audit_finops/cognitive_impact_service.py`, `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_cognitive_impact.py`, `packages/orcia-core/src/orcia_core/audit_finops/outbox_subscriber.py`, `packages/orcia-core/src/orcia_core/catalog/contextual_help.py`, `packages/orcia-core/src/orcia_core/orchestration/__init__.py`, `packages/orcia-core/src/orcia_core/orchestration/models.py`, `packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_engine.py`, `packages/orcia-connectors/src/orcia_connectors/autonomous_runner.py` |
| **FastAPI Backend & SDK (`apps/api`, `@orcia/api-client`)** | `apps/api/src/orcia_api/schemas/autonomous_supervision.py`, `apps/api/src/orcia_api/dependencies/autonomous_supervision.py`, `apps/api/src/orcia_api/routers/autonomous_supervision.py`, `packages/api-client/src/domains/autonomousSupervision.ts`, `packages/api-client/src/generated/autonomous_supervision.ts` | `apps/api/src/orcia_api/main.py`, `apps/api/src/orcia_api/dependencies/__init__.py`, `apps/api/src/orcia_api/dependencies/orchestration_and_settings.py`, `apps/api/src/orcia_api/routers/_finops_scope_guards.py`, `apps/api/src/orcia_api/routers/autonomy_contracts.py`, `apps/api/src/orcia_api/routers/workflow_triggers.py`, `apps/api/src/orcia_api/routers/finops_cognitive.py`, `apps/api/src/orcia_api/routers/portal_and_help.py`, `apps/api/src/orcia_api/schemas/{autonomy_contracts,catalog,finops}.py`, `scripts/export_openapi.py`, `packages/api-client/{openapi.json,src/index.ts,src/domains/finops.ts,src/generated/finops.ts,src/generated/schema.ts}` |
| **Design System & SPA (`@orcia/ui`, `@orcia/web`)** | `packages/ui/src/primitives/AutonomousExecutionBadge.tsx`, `packages/ui/src/primitives/FourZoneAutonomousNotificationsGroup.tsx`, `packages/ui/src/primitives/finops/FinopsAutonomousGovernanceSection.tsx`, `packages/ui/src/primitives/finops/FinopsHumanMasteryWorkflowsTable.tsx`, `apps/web/src/i18n/locales/autonomous_supervision_labels.ts`, `apps/web/src/components/useShellAutonomousSupervision.ts`, `apps/web/src/features/processes/AutonomousRunsSupervisionPanel.tsx`, `apps/web/src/features/processes/ProcessesValueStreamOverviewCard.tsx` | `packages/ui/src/styles/tokens.css`, `packages/ui/src/index.ts`, `packages/ui/src/primitives/{ContextualHelpColumnAndCenter,FourZoneDirectionCShell,FourZoneNotificationsDrawer}.tsx`, `packages/ui/src/primitives/finops/{FinopsGovernanceDashboardView,FinopsHumanMasteryTab}.tsx`, `apps/web/src/i18n/{types.ts,locales/fr.ts,locales/en.ts,locales/shell_and_search_labels.ts}`, `apps/web/src/components/{ShellContainer,ShellContextualHelpColumn,_contextualHelpSections,shellScopeOptions,useWorkspaceEventsSse}.ts*`, `apps/web/src/features/finops/{finopsMappers.ts,index.tsx}`, `apps/web/src/features/processes/ProcessesHubPage.tsx` |
| **Tests & Governance (`AD-17`, `site:sync`)** | `tests/unit/test_story_7_4_post_hoc_audit_and_autonomous_metrics.py`, `tests/security/test_story_7_4_observer_and_rbac_guards.py`, `tests/integration/api/test_story_7_4_supervision_rollback_postgres18.py`, `apps/web/src/__tests__/vitestAutonomousSupervisionMockHandlers.ts`, `apps/web/src/__tests__/story-7-4-autonomous-supervision-and-f5.test.tsx`, `apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts` | `apps/web/src/__tests__/{vitest.setup.ts,zero-dead-buttons-and-silent-catches-audit.test.tsx}`, `docs/implementation-artifacts/sprint-status.yaml`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/tech-lead-reports/README.md`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html` |

### 3.2 Achieved File-Size Splitting & Refactoring
- **`autonomous_supervision.py`**: extraction of projections, item construction, and context resolution into `_autonomous_supervision_models.py` (`196` L), keeping `autonomous_supervision.py` under `400` L.
- **`FinopsHumanMasteryTab.tsx`**: extraction of the workflows table into `FinopsHumanMasteryWorkflowsTable.tsx` (`105` L), reducing `FinopsHumanMasteryTab.tsx` to `299` L.
- **`ProcessesHubPage.tsx`**: extraction of `ProcessesValueStreamOverviewCard.tsx` and `AutonomousRunsSupervisionPanel.tsx` (`210` L), reducing `ProcessesHubPage.tsx` to `333` L.
- **`ShellContainer.tsx`**: extraction of the `useShellAutonomousSupervision.ts` hook (`62` L) and standardization of the shared `resolve_workspace_uuid_or_setup_key` helper across `autonomy_contracts.py`, `workflow_triggers.py`, and `autonomous_supervision.py` (also resolving PostgreSQL 18 compatibility upfront for `ws-*` workspace keys from Studio V2 / E2E).

### 3.3 Test Pyramid Validation (`AD-17`) & Quality Metrics
- **Static Quality & Contracts**: `.venv/bin/ruff check .` (`All checks passed!`), `.venv/bin/ruff format --check .` (`999 files already formatted`), `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker` (`0` errors across `446` files), `.venv/bin/lint-imports` (`5/5` `AD-19`/`AD-20` contracts respected), `.venv/bin/python scripts/export_openapi.py --check` (`0-diff`), `.venv/bin/detect-secrets-hook` (`0` alerts), trailing `\n` (`0` missing).
- **Layer 1a & Combined Coverage Story 7.4**: `.venv/bin/pytest tests/unit tests/contract tests/conformance tests/security -q` **100% green**; combined coverage (`unit` + `security` + `PG18 integration`) of the 12 Story 7.4 modules at **`91%`** (`>= 90%`, including `100%` on `post_hoc_audit_models.py`, `_autonomous_supervision_events.py`, `sql_cognitive_impact.py`, `schemas/autonomous_supervision.py`; `96%` on `_autonomous_supervision_models.py`; `93%` on `autonomous_supervision.py`; `92%` on `routers/autonomous_supervision.py`).
- **Layer 1b (`@orcia/ui`, `@orcia/api-client`, `@orcia/web`)**: `pnpm turbo run lint typecheck test` **`9/9` green tasks** (`25/25` `@orcia/ui` files, `2/2` `@orcia/api-client`, `32/32` files / `135/135` `@orcia/web` tests, including `story-7-4-autonomous-supervision-and-f5.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `design-system-look-and-feel-isolation.test.tsx`, `icon-registry-centralization.test.tsx`, `F5` survival, zero `#hex`, and zero banned jargon).
- **Layer 2 (`testcontainers` PG18 + Redis 7.4)**: `tests/integration/api/test_story_7_4_supervision_rollback_postgres18.py` **green** (`alembic upgrade head -> downgrade -1 -> upgrade head`, `KILL_SWITCH_STOPPED` persistence, `CIRCUIT_OPEN` suspension, `@v(N-1)` rollback on `catalog_items`, real Redis invalidation `< 10 ms`, `SM-C1/C2` vs `SM-A1..A3` isolation, and `09_reset_db_first_boot.py` reset).
- **Security Layer**: `tests/security/test_story_7_4_observer_and_rbac_guards.py` **green** (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` + scope check).
- **Layer 5 (Playwright E2E)**: `e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts` **green (`2 passed`, `50.1s`)** on Desktop `1440×900` and Mobile `390×844`, plus real `pnpm db:reset` (`cleared_tables=66, remaining_users=0`).
- **Capabilities Registry & GitNexus**: `CAP-201` promoted `status: live`, `verification: runtime`; `pnpm site:sync && pnpm site:check` **`62/62` live**, `0` without tests; `npx gitnexus@latest analyze --index-only && detect-changes` (`30,823` nodes, `53,379` edges, `54` files, `184` symbols, `99` impacted flows, `0` unhandled blockers).
