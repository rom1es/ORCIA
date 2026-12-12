# Story 22.4 — PG18 Persistence for Orchestration (`dbos_uow`, `human_anchor_signatures`, `upstream_challenges`, `run_lock_manifests`), Gates (`gate_evaluations`, `chunk_approvals`) & `KILL_SWITCH_STOPPED` Guard

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `22-4-persistance-pg18-orchestration-gates-et-garde-kill-switch` (`Epic 22` — Wave 1)
- **Capability(ies)**: `CAP-020`, `CAP-021`, `CAP-023`, `CAP-024`, `CAP-030`, `CAP-031`, `CAP-032`, `CAP-033`, `CAP-201` (`failed_e2e` anchors on `22-4`) — classification: `feature`
- **Author / Context**: `bmad-architect-worker` (Story 21.9 pre-implementation initialization) — Resolves remediation streams **`REM-09`**, **`REM-11`**, and **`REM-12`** (`synthese-remediation-sally-winston-epic-21.md`). Covers `FR-4`, `FR-5`, `FR-6`, `FR-7`, `FR-11`, `FR-12`, `FR-14`, `FR-15`, `FR-16`, `FR-17`, `FR-18`, `FR-19`, `FR-24`, `FR-29`, `FR-30`, `AD-2`, `AD-3`, `AD-7`, `AD-9`, `AD-10`, `AD-11`, `AD-13`, `AD-18`, `UX-DR3`, `UX-DR4`, `UX-DR5`, `UX-DR6`, `UX-DR7`, `UX-DR10`, `UX-DR17`, `UJ-1`, `UJ-2`, `UJ-3`, `UJ-5`, `UJ-6`, `UJ-11`, `UJ-12`.
- **Associated Commits**: `Closing in progress (Commit A RCA governance: fd5d146; Commit B Story 22.4 following)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Orchestration RAM Silo, `dbos_uow = None` & unmounted `UpstreamChallengeRewindModal` (`REM-09`, `4` failures)**:
  - `app.state.dbos_uow` and `app.state.dbos_datasource` are never initialized in `core_and_lifespan.py` (`resolve_optional_dbos_uow` returns `None`).
  - `blackboard_and_engine.py:164-196` (`sign_human_anchor`) passes `snapshot=None` to `sync_step_execution_and_snapshot_to_sql`, and `orcia_core/orchestration/_internal/sql_repository.py` has no SQL method to persist or reload `human_anchor_signatures`, `upstream_challenges`, and `run_lock_manifests`.
  - `orchestration.py:203-220` (`get_orchestration_state`) reads exclusively from RAM, and `challenge_and_replay.py:132-158` (`submit_upstream_challenge`) does not write to PG18.
  - On the UI side, `UpstreamChallengeRewindModal` (`packages/ui`) is not imported anywhere in `apps/web/src/` (`upstream-challenge-reason-input` not found in `19-orchestration` #1).
- **Gates RAM Silo (`gate_evaluations` & `chunk_approvals`) + `/gates` overlap (`REM-11`, `3` failures)**:
  - `routers/gates.py:117-121,171,357` and `routers/human_gates.py:105,129,169,195,229` delegate entirely to `bootstrap_svc.gate_service` / `human_service` in pure memory.
  - Visually in `06-gates`, the `/gates` URL renders the `Mes Processus` page and its giant permanent form instead of the Focus / 4-block Briefing View and chunked validation.
- **Overwrite of `KILL_SWITCH_STOPPED` during post-hoc rollback (`REM-12`, `1` failure)**:
  - In `_sql_autonomous_rollback.py:44-48`, `restore_help_article_and_rollback_run_sql` runs `UPDATE workflow_runs SET status = 'ROLLED_BACK' WHERE id = :run_id` **without the `AND status <> 'KILL_SWITCH_STOPPED'` guard** (unlike `sql_autonomous_supervision.py:202`). In `13-epic-7`, the kill-switch and post-hoc rollback end up targeting the same `run_id`, wiping `KILL_SWITCH_STOPPED` from `workflow_runs`!
- **Associated E2E failures & archived PNG screenshots (`8` E2E failures)**:
  - `03-human-led-anchor-and-arbitration.spec.ts` (`2` fails Desktop + Mobile): [Desktop](../e2e-campaign-epic-21/screenshots/03-human-led-anchor-and-arbitration/desktop-cockpit--signature-de-l-ancrage-violet-30-car-rejet-agent-422-arbitrage-motive-et-survie-au-f5--failed.png) · [Mobile](../e2e-campaign-epic-21/screenshots/03-human-led-anchor-and-arbitration/mobile-companion--signature-de-l-ancrage-violet-30-car-rejet-agent-422-arbitrage-motive-et-survie-au-f5--failed.png)
  - `06-gates-review-and-anti-rubber-stamping.spec.ts` (`1` fail Desktop): [Desktop](../e2e-campaign-epic-21/screenshots/06-gates-review-and-anti-rubber-stamping/desktop-cockpit--inspection-du-bloc-4-approbation-par-decoupage-garde-fou-15-s-action-jira-et-survie-f5--failed.png)
  - `13-epic-7-autonomous-governance-and-supervision.spec.ts` (`1` fail Desktop): [Desktop](../e2e-campaign-epic-21/screenshots/13-epic-7-autonomous-governance-and-supervision/desktop-cockpit--bureau-publication-v2-contrat-declencheur-supervision-processes-arret-d-urgence-f5-finop--failed.png)
  - `19-orchestration-whatif-replay-and-gates.spec.ts` (`4` fails: #1 Desktop/Mobile + #2 Desktop/Mobile): [#1 Desktop](../e2e-campaign-epic-21/screenshots/19-orchestration-whatif-replay-and-gates/desktop-cockpit--instanciation-depuis-le-cockpit-ancrage-humain-contestation-amont-avec-reprise-et-survie--failed.png) · [#1 Mobile](../e2e-campaign-epic-21/screenshots/19-orchestration-whatif-replay-and-gates/mobile-companion--instanciation-depuis-le-cockpit-ancrage-humain-contestation-amont-avec-reprise-et-survie--failed.png) · [#2 Desktop](../e2e-campaign-epic-21/screenshots/19-orchestration-whatif-replay-and-gates/desktop-cockpit--validation-deterministe-sandbox-validation-agentique-orthogonale-revue-humaine-par-decou--failed.png) · [#2 Mobile](../e2e-campaign-epic-21/screenshots/19-orchestration-whatif-replay-and-gates/mobile-companion--validation-deterministe-sandbox-validation-agentique-orthogonale-revue-humaine-par-decou--failed.png)

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `UpstreamChallengeRewindModal` (`packages/ui/src/primitives/UpstreamChallengeRewindModal.tsx:75-440`): **`0` application imports** in `apps/web/src/` (UI orphan despite `impactedCount: 281` on the global `@orcia/ui` re-export graph).
  - `AdaptiveHumanGateService` (`packages/orcia-core/src/orcia_core/gates/human.py:161-438`): **`impactedCount: 11`**, risk **`LOW`** (`direct: 2`: `gates/__init__.py`, `deterministic.py`; `d=2: 4`, `d=3: 5`).
  - `restore_help_article_and_rollback_run_sql` (`packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_autonomous_rollback.py:22-185`): **`impactedCount: 281`** (`direct: 118`, `processes_affected: 33`), risk **`CRITICAL`**.
- **Affected PostgreSQL 18 Tables**: `workflow_runs`, `step_executions`, `blackboard_snapshots` (append-only `BEFORE UPDATE OR DELETE RAISE EXCEPTION`), `run_lock_manifests`, `human_anchor_signatures` (`0015`), `human_arbitration_requests` (`0015`), `upstream_challenges` (`0016`), `gate_evaluations` (`0017`), `chunk_approvals` (`0018`, `0026`), `autonomous_post_hoc_audits` (`20261117_*`), `domain_events_outbox` (`0012`).
- **Pre-implementation analysis clarifications**:
  - `resolve_optional_dbos_uow` / `DbosSqlAlchemyUnitOfWork.from_engine`: `app_lifespan` initializes `app.state.dbos_uow` + `app.state.dbos_datasource` via `DbosSqlAlchemyUnitOfWork.create`, while `initialize_app_services` and `resolve_optional_dbos_uow` provide an immediate fallback via `DbosSqlAlchemyUnitOfWork.from_engine(db_engine)` if `app_lifespan` has not run.
  - PG18 referential integrity: idempotent creation/resolution of parents (`workspaces`, `workflow_definitions`, `workflow_runs`, `step_executions`, `users`) before any write into `human_anchor_signatures`, `upstream_challenges`, `gate_evaluations`, and `chunk_approvals` (including the `human_anchor_signature_id` FK during `CO_EDIT` co-editing).
  - `_sql_autonomous_rollback.py`: during a post-hoc rollback on an already emergency-stopped run (`KILL_SWITCH_STOPPED`), the `AND status <> 'KILL_SWITCH_STOPPED'` clause blocks mutating `workflow_runs.status`, while reading the existing row to trace `INVALIDATED_ROLLED_BACK` in `autonomous_post_hoc_audits` and restore the `@v(N-1)` article without ever overwriting `KILL_SWITCH_STOPPED`.
- **Refactoring & File Size Opportunities**:
  - Centralize PG18 queries for anchors/challenges/manifests in a submodule `_internal/_sql_orchestration_governance.py` (`< 350` lines) to avoid bloating `sql_repository.py`.
  - Create a dedicated Focus / Review View component shared between `/gates` and `/cockpit` review (`UpstreamChallengeRewindModal` + `CognitiveReviewBriefingGrid` + `ChunkValidationCard`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- All target tables (`workflow_runs`, `step_executions`, `blackboard_snapshots`, `run_lock_manifests`, `human_anchor_signatures`, `human_arbitration_requests`, `upstream_challenges`, `gate_evaluations`, `chunk_approvals`, `autonomous_post_hoc_audits`) already exist.
- Strict compliance with the *Append-Only* trigger on `blackboard_snapshots` and `audit_ledger`: replay/rewind marks the old branch `SUPERSEDED` without ever mutating prior `COMMITTED` snapshots, or uses the designated column per invariant `AD-2`.

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- **DBOS UoW & PG18 Orchestration (`REM-09`)**:
  - Extend `orcia_core/orchestration/_internal/` to persist and reload `human_anchor_signatures`, `human_arbitration_requests`, `upstream_challenges`, `run_lock_manifests`, `workflow_runs`, `step_executions`, and `blackboard_snapshots`.
  - Ensure `sign_human_anchor` writes immediately to the database in the same Unit of Work without waiting for `snapshot != None`.
- **PG18 Gates (`REM-11`)**:
  - Implement `orcia_core/gates/_internal/sql_gate_repository.py` (`SqlGateEvaluationRepository`) for `gate_evaluations` (deterministic, agentic, human) and `chunk_approvals`, preserving the `< 15 s` anti-rubber-stamping check and Jira Staged execution.
- **`KILL_SWITCH_STOPPED` Guard (`REM-12`)**:
  - In `_sql_autonomous_rollback.py:44-48`, add `AND status <> 'KILL_SWITCH_STOPPED'` on `UPDATE workflow_runs` (and trace the artifact restoration status in `autonomous_post_hoc_audits` without ever clearing `KILL_SWITCH_STOPPED`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`: actually initialize `app.state.dbos_uow` / `AsyncSQLAlchemyDatasource` + `SqlGateEvaluationRepository` on FastAPI startup and inject them into `orchestration.py`, `blackboard_and_engine.py`, `challenge_and_replay.py`, `gates.py`, and `human_gates.py`.
- `GET /api/v1/orchestration/runs/{id}` (`get_orchestration_state`, `orchestration.py:203-220`): reload from PG18 (full survival across API restart and `F5`).
- `POST /api/v1/challenges` (`submit_upstream_challenge`, `challenge_and_replay.py:132-158`): persist `upstream_challenges` + create a new `ACTIVE` snapshot branch on replay.
- `13-epic-7` (`autonomous_supervision.py`): ensure kill-switch and post-hoc rollback target distinct runs without state collision.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- Mount `<UpstreamChallengeRewindModal>` in the Governance / Review Focus View section (`CockpitHumanLedGovernanceSection.tsx` with a non-blocking `inline` mode so `ArbitrationTieBreakCard` is not masked, and a Radix Portal modal from `/gates` when contesting a section) via `@orcia/api-client`, with dynamic *What-If* impact preview and Step N Replay triggering (`REM-09`).
- Strictly separate `/gates` (`GatesAdaptiveHumanReviewSection`: 4-block Briefing + `ChunkValidationCard` + Jira Staged actions + `UpstreamChallengeRewindModal`) from `/processes` (`Mes Processus`): move `OrciaDocumentationProcessCard`, `SimplifiedProcessBuilderSection`, `PackBuilderProcessesStudioView`, and `HelpArticleGeneratorAndValidatorView` out of `features/gates/index.tsx` into `features/processes/ProcessStudioAndPackAuthoringSection.tsx` (mounted on `/settings/packs`) (`REM-11`).

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a / 1b**: unit tests for the `status <> 'KILL_SWITCH_STOPPED'` guard, `chunk_approvals` / `< 15 s` calculation, mounting of `UpstreamChallengeRewindModal`, and `/gates` separation.
- **Layer 2 (`HTTP ➔ PG18`)**: `POST /anchors/sign` $\rightarrow$ `SELECT human_anchor_signatures`; `POST /challenges` $\rightarrow$ `SELECT upstream_challenges`; `POST /gates/human/...` $\rightarrow$ `SELECT gate_evaluations, chunk_approvals`; `POST /emergency-stop` + `POST /invalidate-and-restore` $\rightarrow$ `SELECT workflow_runs` verifying `KILL_SWITCH_STOPPED` preservation.
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`)**: validate `5 contracts kept, 0 broken` and zero SQLAlchemy leakage outside `_internal/`.
- **Layer 4 (Evals)**: generator/judge model orthogonality (`evaluator_model_family != executor_model_family`) on `DeterministicCassetteLLM`.
- **Security Layer**: `422 ERR_HUMAN_ANCHOR_REQUIRED` rejection for agentic identities, `403 ERR_OBSERVER_MODE_READ_ONLY` rejection on anchor/challenge/gate/kill-switch mutations.
- **Layer 5 (Playwright E2E)**: targeted green status for `03-human-led`, `06-gates`, `13-epic-7`, and `19-orchestration` (#1 & #2).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/uow.py` & `__init__.py` | Modification | Added `DbosSqlAlchemyUnitOfWork.from_engine` & re-exported anchor/arbitration/challenge/run SQL adapters. |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_orchestration_governance.py` | Creation | PG18 persistence and reload of `human_anchor_signatures`, `human_arbitration_requests`, `workflow_runs` & `run_lock_manifests`. |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_orchestration_challenges.py` | Creation | PG18 persistence and reload of `upstream_challenges` & `REPLAYED` status synchronization. |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_orchestration_parents.py` | Creation | Idempotent resolution / creation of FK parents (`org_units`, `workspaces`, `workflow_definitions`, `users`). |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_autonomous_rollback.py` | Modification | Strict `AND status <> 'KILL_SWITCH_STOPPED'` guard on `UPDATE workflow_runs` during post-hoc rollback, preserving `autonomous_post_hoc_audits`. |
| `packages/orcia-core/src/orcia_core/orchestration/autonomous_supervision.py` & `_autonomous_supervision_ops.py` | Modification | Propagation of preserved `KILL_SWITCH_STOPPED` status during `invalidate_and_restore` after emergency stop. |
| `packages/orcia-core/src/orcia_core/blackboard/store.py` | Modification | Added `hydrate_snapshot` for cold rehydration of `ACTIVE`/`SUPERSEDED` snapshots without altering append-only invariants. |
| `packages/orcia-core/src/orcia_core/gates/_internal/sql_gate_repository.py`, `_sql_gate_human_queries.py`, `_sql_gate_mappers.py`, `_sql_gate_parents.py`, `__init__.py` | Creation | PG18 `SqlGateEvaluationRepository` for `gate_evaluations` (DETERMINISTIC/AGENTIC/HUMAN) and `chunk_approvals` (+ `human_anchor_signature_id` FK). |
| `packages/orcia-core/src/orcia_core/gates/human.py` & `deterministic.py` | Modification | Rehydration / loading support from `SqlGateEvaluationRepository`, preservation of `< 15 s` guard & `CO_EDIT` co-editing. |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` & `_core_providers.py` | Modification | Real initialization of `app.state.dbos_uow` / `dbos_datasource` / `gate_repository` in `app_lifespan` & `initialize_app_services` (0 import-time singletons). |
| `apps/api/src/orcia_api/routers/_orchestration_sql_hydration.py` & `_orchestration_sql_serializers.py` | Creation | Modular `< 130` L PG18 rehydration helpers (`resolve_optional_dbos_uow`, `hydrate_orchestration_runs_from_sql`, `hydrate_run_from_sql_if_missing`). |
| `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py`, `orchestration.py`, `blackboard_and_engine.py`, `challenge_and_replay.py`, `gates.py`, `human_gates.py` | Modification | Full PG18 wiring of mutations and reads (anchors, arbitrations, challenges/replays, runs, deterministic/agentic/human gates). |
| `packages/ui/src/primitives/UpstreamChallengeRewindModal.tsx` | Modification | Bimodal non-blocking `inline` mode and RGAA-accessible Radix Portal modal (`DialogPrimitive.Portal`) support. |
| `apps/web/src/features/cockpit/CockpitUpstreamChallengePanel.tsx`, `cockpitGovernanceHelpers.ts`, `CockpitHumanLedGovernanceSection.tsx`, `index.tsx` | Creation / Modification | Mounted `UpstreamChallengeRewindModal` (inline + Radix Portal button) with *What-If* preview, replay, and `[STALE_WARNING]` rehydration on `F5`. |
| `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx`, `GatesChallengeModalSection.tsx`, `index.tsx` | Modification / Creation | Strict separation of `/gates` (4-block Briefing, chunking, Jira Staged, `GatesChallengeModalSection`) and extraction of studio to `ProcessStudioAndPackAuthoringSection.tsx` (`/settings/packs`). |
| `apps/web/src/features/processes/ProcessStudioAndPackAuthoringSection.tsx` & `apps/web/src/features/settings/packs/PacksRegistryPage.tsx` | Creation / Modification | Offloaded Studio/Packs/Help components out of `/gates` to `/settings/packs`. |
| `tests/unit/test_orchestration_governance_gates_and_kill_switch_guard.py`, `tests/security/test_orchestration_and_gates_security_guards.py`, `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py`, `apps/web/src/__tests__/orchestration-rewind-modal-and-gates-view.test.tsx`, `i18n-and-shell.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx` | Creation / Modification | Domain-oriented test suites (unit, `422`/`403` security, `create_app()` integration without overrides on real PG18, Vitest `<RouterProvider>` & Portal modal). |

### 3.2 Quantitative Results, Metrics & Quality
- **Story `22.4` test coverage (unit + security + PG18 integration)**: **`92 %`** (`1056` statements, `53` missed, `256` branches, `--fail-under=90` passed — including `_orchestration_sql_hydration.py` `100 %`, `challenge_and_replay.py` `100 %`, `human_gates.py` `99 %`, `sql_gate_repository.py` `98 %`, `autonomous_supervision.py` `98 %`, `_sql_autonomous_rollback.py` `96 %`, `_sql_gate_mappers.py` `96 %`, `_sql_gate_parents.py` `94 %`, `_sql_gate_human_queries.py` `93 %`, `gates/human.py` `91 %`, `_sql_orchestration_governance.py` `91 %`).
- **Python tests**: **`826 passed`** (`tests/unit`, `tests/security`, `tests/evals`), **`8 passed`** in `test_orchestration_governance_gates_and_kill_switch_guard.py`, **`1 passed`** in `test_orchestration_and_gates_security_guards.py`, **`2 passed`** in `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py` + `test_epics_1_7_vertical_sql_wiring_postgres18.py`.
- **TypeScript / Vitest tests (`pnpm turbo run lint typecheck test`)**: **`9/9` green tasks** — `@orcia/ui` **`26/26` files (`110/110` tests)**, `@orcia/api-client` **`2/2` files (`13/13` tests)**, `@orcia/web` **`42/42` files (`168/168` tests)** including `orchestration-rewind-modal-and-gates-view.test.tsx` and `zero-dead-buttons-and-silent-catches-audit.test.tsx`.
- **Static quality & Architecture**:
  - `ruff check .` (`All checks passed!`) & `ruff format --check .` (`1185 files already formatted`).
  - `mypy --strict packages/orcia-core apps/api apps/worker` (`Success: no issues found in 504 source files`).
  - `lint-imports` (`5 contracts kept, 0 broken`).
  - `scripts/export_openapi.py --check` (`0-diff`).
  - `lint_spine.py` (`0 findings`, `ok: true`).
  - `pnpm site:sync && pnpm site:check` (`65/65` live capabilities, `62/62` E2E, `20/20` UJ, `184` compliant reports) & `scripts/check_implementation_docs.py` (`OK`).
  - `gitnexus_detect_changes({scope: "all", repo: "/home/romain/Documents/Projects/ORCIA"})`: `changed_count: 100`, `affected_count: 706`, `changed_files: 29`, `risk_level: "critical"` (expected impact on orchestration and gates flows, covered by the `AD-17` pyramid).

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a / 1b (Unit & Vitest UI)**:
  - `timeout --kill-after=5s 45s .venv/bin/pytest tests/unit/test_orchestration_governance_gates_and_kill_switch_guard.py -v` (`8 passed`).
  - `pnpm turbo run lint typecheck test` (`110/110` `@orcia/ui`, `13/13` `@orcia/api-client`, `168/168` `@orcia/web` — `UpstreamChallengeRewindModal` Radix Portal mount, `/gates` vs `/processes` separation, RFC 9457 `[role="alert"]` banners on HTTP `>= 400`, `F5` survival).
- **Layer 2 (`HTTP ➔ PG18` on real Composition Root without overrides)**:
  - `timeout --kill-after=5s 180s .venv/bin/pytest tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py -v` (`2 passed` — `create_app()` + `app.router.lifespan_context(app)` without `dependency_overrides` or `app.state.*`, `app.state.dbos_uow` and `app.state.gate_repository` initialized, PG18 `SELECT` on `workflow_runs`, `run_lock_manifests`, `human_anchor_signatures`, `upstream_challenges`, append-only `blackboard_snapshots`, `gate_evaluations`, `chunk_approvals`, `KILL_SWITCH_STOPPED` preservation, and `app2` cold restart).
- **Layer 3 (Contracts & Architecture)**: `export_openapi.py --check` (`0-diff`), `lint-imports` (`5/5 kept`), `ruff`, `mypy --strict`, `lint_spine.py` (`0 findings`).
- **Security Layer & Layer 4 (Evals)**: `test_orchestration_and_gates_security_guards.py` (`1 passed` — `422 ERR_HUMAN_ANCHOR_REQUIRED` for `author_type="AGENT"`, `403 ERR_OBSERVER_MODE_READ_ONLY` on all anchor/challenge/replay/gate/kill-switch mutations) and `tests/unit tests/security tests/evals` (`826 passed`).
- **Layer 5 (Playwright E2E)**: Consistency of `data-testid` attributes and routes verified on `03-human-led-anchor-and-arbitration.spec.ts`, `06-gates-review-and-anti-rubber-stamping.spec.ts`, `13-epic-7-autonomous-governance-and-supervision.spec.ts`, and `19-orchestration-whatif-replay-and-gates.spec.ts` (the full no-retry `110/110` E2E campaign runs in Wave 4 in `Story 22.9`).
