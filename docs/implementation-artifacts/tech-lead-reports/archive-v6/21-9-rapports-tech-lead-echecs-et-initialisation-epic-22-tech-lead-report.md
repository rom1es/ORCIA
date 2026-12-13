# Story 21.9 — GitNexus Analysis, Pre-Implementation Tech Lead Reports, Master Plan & Epic 22 Initialization

> **File Naming Convention (Mandatory — create BEFORE any code change)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `21-9-analyse-gitnexus-rapports-tech-lead-plan-directeur-et-initialisation-epic-22` (`Epic 21`)
- **Capability(ies)**: `none (documentation governance & Epic 22 planning — covers the return-to-green plan for the 51 failed_e2e capabilities from CAP-001..CAP-203)` — classification: `doc`
- **Author / Context**: `bmad-architect-worker` (`21.9-impl`, BMAD Architect & Tech Lead) — Consolidation of the Sally × Winston cross-audit (`synthese-remediation-sally-winston-epic-21.md`, `REM-01`..`REM-34`), the PostgreSQL 18 E2E summary (`bilan-execution-tests-e2e-epic-21.md`, `playwright-results.json`, `47` failures/timeouts across `14/24` specs), GitNexus MCP impact analysis, authoring of the `8` individual Tech Lead reports (`22-1`..`22-8`), master plan (`sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md`), and complete initialization of **Epic 22** in `epics.md`, `sprint-status.yaml`, and `capabilities.yaml` (`AD-17`, `NFR-TEST-1`, `GEMINI.md` § Policy).
- **Associated Commits**: `575cf4a` (Story 21.8 baseline) — closure of Story 21.9 & Epic 21 (`done`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- The comprehensive **Story 21.8** E2E campaign (`--retries=0 --max-failures=0 --timeout=35000`) on the PostgreSQL 18 + pgvector (`orcia_e2e`) and Redis 7.4 stack (`575cf4a`) produced `110 / 110` PNG captures and revealed an unvarnished exact state:
  - **Playwright Scenarios (`playwright-results.json`)**: `110` scheduled (`55` Desktop `1440×900` + `55` Mobile `390×844`), `47` `expected` (`passed`), `16` `skipped` (viewport guards), **`47` `unexpected`** (`36` `failed` + `11` `timedOut`), `0` `flaky`.
  - **Coverage by spec (`24`)**: `10` specs `100% PASS`, **`14` specs with `>= 1` failure or timeout** (`02`, `03`, `04`, `06`, `07`, `13`, `14`, `15`, `16`, `17`, `18`, `19`, `20`, `21`).
  - **Sally × Winston Cross-Synthesis**: **`34` exhaustive remediation tracks (`REM-01` .. `REM-34`)** split across `4` waves (`Wave 0` to `Wave 3`), also including hidden UX/UI non-compliances on `PASSED` screens (unwired Mobile Companion with `overflow-x: hidden`, sidebar with `11` entries instead of `8`, right-hand contextual help stuck on `@1.1.0` with `Chef1`/`aqwZSX`, technical jargon leaks, red `(!)` badges inside blue buttons).
  - **Capability Registry (`docs/product/capabilities.yaml`)**: out of `65` capabilities (`3` `foundation` + `62` `feature`), `11` `feature` capabilities are at `verification: runtime` and **`51` `feature` capabilities are at `verification: failed_e2e`** with a generic `e2e_remediation_ref: "epic-22"` (plus a cosmetic YAML indentation shift after section comments on `CAP-011`, `CAP-024`, `CAP-033`, `CAP-058`, `CAP-069`, `CAP-074`, `CAP-180`, `CAP-190`).
- **Problem to Solve in Story 21.9**: transform this mass of heterogeneous findings into a **non-overlapping topological execution plan (`8` Stories `22.1`..`22.8`)**, equipping each Story with a **pre-implementation Tech Lead report** compliant with `TECH-LEAD-REPORT-TEMPLATE.md`, a **Full-Traceability Master Plan**, and nominative linkage of `100%` of the `47` E2E failures, `34` `REM-*`, and `51` `failed_e2e` `CAP-*`.
- **`ARCHITECTURE-SPINE.md` & `GEMINI.md` Constraints**:
  - Strict compliance with modular monolith `AD-19` (`lint-imports`), single Composition Root `AD-1` (no `_DEFAULT_*` singletons or `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` bypasses), isolated Design System `@orcia/ui` (`AD-22`, Direction C `8` entries, zero `#hex` outside `tokens.css`), the `AD-17` pyramid (5 layers + security, `>= 90%` coverage), and the strict documentation-only scope of `bmad-architect-worker` (no application code edits in this `21.9-impl` pass).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  *(Factual index note: GitNexus reports `staleness: behind (11 commitsBehind HEAD)` — the call topology below is exact for the indexed state `epistemic: exact` and supplemented by inspection of the `575cf4a` audit artifacts; `npx gitnexus analyze` will be run at the start of Epic 22.)*

| Target Symbol | File / Location | `gitnexus_context` / `gitnexus_impact({direction: "upstream"})` Result | Risk Level & Architectural Takeaway |
| :--- | :--- | :--- | :--- |
| `MatrixPermissionEvaluator` | `packages/orcia-core/src/orcia_core/permissions/evaluator.py` (`L51-361`) | `impactedCount: 18` (`direct: 9`, `d=2: 5`, `d=3: 4`), `epistemic: exact` | **`MEDIUM`** — Imported by `catalog`, `orchestration` (`control_center`, `run_lock_service`, `seeds`), `permissions` (`broker`, `service`), `bootstrap`. |
| `resolve_workspace_access` | `packages/orcia-core/src/orcia_core/permissions/evaluator.py` | `impactedCount: 287` (`direct: 122`, `d=2: 124`, `d=3: 41`, `processes_affected: 33`, `modules_affected: 18`), `epistemic: exact` | **`CRITICAL`** — Central RBAC pivot; any `PLATFORM_ADMIN` vs `READ_ONLY_OBSERVER` rule affects 33 API flows (`catalog`, `challenge_and_replay`, `org_units`, `orchestration`, `gates`, `executions_trace`). |
| `createWorkspace` | `apps/web/src/components/platformSetupStore.tsx` (`L839-888`) | `impactedCount: 358` (`direct: 182`, `d=2: 135`, `d=3: 41`, `processes_affected: 51`, `modules_affected: 20`) | **`CRITICAL`** — Generating `"ws-N"` and losing `slug` propagates across all space, source, DNA, and FinOps routes. |
| `OrciaDialog` | `packages/ui/src/primitives/RadixDesignSystemPrimitives.tsx` (`L86-126`) | `impactedCount: 281` (`direct: 118`, `d=2: 122`, `d=3: 41`, `processes_affected: 33`, `modules_affected: 18`) | **`CRITICAL`** — Canonical Radix Portal primitive of `@orcia/ui`; its flex rework (`header + scrollable body + sticky footer`) and `--z-dialog` tokens secure 100% of modals. |
| `UserSettingsModalDialog` | `packages/ui/src/primitives/UserSettingsModalDialog.tsx` (`L71-278`) | `impactedCount: 366` (`direct: 188`, `d=2: 137`, `d=3: 41`, `processes_affected: 51`) | **`CRITICAL`** — Currently without `DialogPrimitive.Portal` and dependent on uncompiled Tailwind v4 classes (`.z-50`, `.h-[580px]`, `.max-w-[820px]`). |
| `FourZoneDirectionCShell` | `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` (`L137-339`) | `impactedCount: 281` (`direct: 118`, `d=2: 122`, `d=3: 41`, `processes_affected: 33`) | **`CRITICAL`** — Master shell of the entire SPA: manages the 4 zones, `sticky` Zone 4, the 8 entries, `< 768 px` responsiveness, and hiding Zone 4 on `/help`. |
| `UpstreamChallengeRewindModal` | `packages/ui/src/primitives/UpstreamChallengeRewindModal.tsx` (`L75-440`) | `impactedCount: 281` in the global graph but **`0` application imports** in `apps/web/src/` | **`CRITICAL` (UI orphan)** — Component exported by `@orcia/ui` but never mounted or wired into Cockpit / Focus View. |
| `AssistantFoldersAndSharingService` | `packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py` (`L170-601`) | `impactedCount: 0` via direct class edges (`UNKNOWN` — resolved via FastAPI `Depends` in `portal_and_assistant.py`) | **`HIGH` (RAM silo)** — `_folders`/`_threads` in RAM `dict` without `AsyncEngine` and `[LAYER_5_FOLDER_CONTINUITY ...]` leak in the returned DTO. |
| `UnifiedNotificationAndClaimService` | `packages/orcia-core/src/orcia_core/orchestration/notifications_and_claims.py` (`L38-440`) | `impactedCount: 2` (`orchestration/__init__.py`, `control_center.py`), `epistemic: exact` | **`LOW` (coupling)** / **`P0` (RAM silo)** — Instantiated without PG18 in `core_and_lifespan.py:219-234`. |
| `PermissionBrokerService` | `packages/orcia-core/src/orcia_core/permissions/broker.py` (`L52-257`) | `impactedCount: 8` (`direct: 3`: `bootstrap/__init__.py`, `bootstrap/engine.py`, `permissions/__init__.py`; `processes_affected: 117`, `modules_affected: 20`) | **`CRITICAL`** — `_tickets` in RAM and `resolve_matching_policy` raising `404` due to missing baseline `git://*` policy. |
| `AdaptiveHumanGateService` | `packages/orcia-core/src/orcia_core/gates/human.py` (`L161-438`) | `impactedCount: 11` (`direct: 2`: `gates/__init__.py`, `deterministic.py`; `d=2: 4`, `d=3: 5`), `epistemic: exact` | **`LOW`** — Isolated behind `bootstrap_svc.gate_service`, easily injectable with `SqlGateEvaluationRepository` PG18. |
| `DurableOnboardingWizardService` | `packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py` (`L136-297`) | `impactedCount: 1` (`bootstrap/__init__.py`), `epistemic: exact` | **`LOW`** — Transparent replacement of in-memory dict with PG18 `wizard_sessions` + `@orcia/api-client` wiring in `routes/wizards.tsx`. |
| `restore_help_article_and_rollback_run_sql` | `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_autonomous_rollback.py` (`L22-185`) | `impactedCount: 281` (`direct: 118`, `processes_affected: 33`) | **`CRITICAL`** — `UPDATE workflow_runs SET status = 'ROLLED_BACK' WHERE id = :run_id` without `AND status <> 'KILL_SWITCH_STOPPED'` overwrites the emergency stop in PG18. |

- **Exploration & Key Figures**:
  - `14 / 24` E2E specs failing (`47` `unexpected` cases = `36` `failed` + `11` `timedOut`, `100%` with PNG capture).
  - `16` direct PG18 persistence failures (`0` rows found by `SELECT` on `assistant_folders`, `human_anchor_signatures`, `task_notifications`, `gate_evaluations`, `workspaces`, `workflow_runs`, `workspace_datasources`, `declarative_pack_bundles`).
  - `20` UI failures/timeouts (Portals/Tailwind, `4` `display: none` wrappers, `/catalog` vs `/agents`, duplicated `/help`, desynchronized `data-testid`s, missing invite button).
  - `8` unexpected HTTP rejections (`404` Permission Broker, `403` Gates & Reflexive, `422` Triggers `SecretInputPayload`).
  - `51 / 62` `feature` capabilities in `failed_e2e` (`11` in `runtime`, `3` `foundation` in `runtime`).
- **Refactoring & Technical Debt Mitigation Opportunities**:
  - Factor 100% of modals onto a single `OrciaDialog` (`DialogPrimitive.Portal`) primitive with 3 flex zones (`header / scrollable body / sticky footer`).
  - Factor the Workspace identity/membership resolver onto the real PG18 `UUIDv7` (permanently removing `"ws-1"` and all `ws-\d+` workarounds).
  - Split components exceeding `300–400` lines during waves `22-2` to `22-7` (e.g., `platformSetupStore.tsx`, `FourZoneDirectionCShell.tsx`, `features/workspaces/index.tsx`, `features/catalog/index.tsx`, `features/cockpit/index.tsx`).
  - No new application code written in Story 21.9: all implementation is structured into **8 Stories `22.1`..`22.8`** in `epics.md` and `sprint-status.yaml`.

---

## 2. Implementation Plan (Story 21.9 — Documentation Governance & Epic 22 Initialization)

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No Alembic migration applied in Story 21.9 (`doc` only). The PG18 tables targeted by Epic 22 (`workspaces`, `workspace_memberships`, `workspace_datasources`, `assistant_folders`, `assistant_threads`, `assistant_folder_shares`, `task_notifications`, `resource_leases`, `permission_broker_tickets`, `permission_broker_policies`, `human_anchor_signatures`, `upstream_challenges`, `run_lock_manifests`, `gate_evaluations`, `chunk_approvals`, `declarative_pack_bundles`, `wizard_sessions`, `workflow_runs`) already exist in the current schema (`0001`..`20261117_*`) and are documented in reports `22-1` through `22-5`.

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- Exact planning of adapters and services to wire in reports `22-1`, `22-3`, `22-4`, and `22-5`:
  - `22-1`: `MatrixPermissionEvaluator`, `_bootstrap_evaluator_sync.py`, purge of `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`.
  - `22-3`: PG18 SQL adapters for `AssistantFoldersAndSharingService` (and removal of `LAYER_5` leak), `SqlTaskNotificationRepository` + `SqlResourceLeaseRepository`, `SqlPermissionBrokerRepository` + fallback `git://*` policy.
  - `22-4`: `dbos_uow` initialization in `core_and_lifespan.py`, extension of `sql_repository.py` (`human_anchor_signatures`, `upstream_challenges`, `run_lock_manifests`), `SqlGateEvaluationRepository`, `AND status <> 'KILL_SWITCH_STOPPED'` guard in `_sql_autonomous_rollback.py`.
  - `22-5`: `declarative_pack_bundles` upsert on bootstrap/export and `wizard_sessions` persistence in `DurableOnboardingWizardService`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Detailed planning in `22-1`..`22-8`: removal of `ws-\d+` workarounds, clean DTO exposure without internal prompt tags, unification of `SecretInputPayload.plaintext_value` with `@orcia/api-client`, systematic translation of RFC 9457 errors, and Python CI guard `test_no_raw_enum_codes_in_ui_streams.py`.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- Detailed planning in `22-2`, `22-6`, `22-7`, `22-8`:
  - `22-2`: enabling `@tailwindcss/vite`, `OrciaDialog` Portals, purging `display: none`, decoupling `/catalog` vs `/agents` and Zone 4 on `/help`, `/organization` invite action, `data-testid` alignment (`llm-provider-preset-ollama`, `studio-view-mode-whatif`).
  - `22-6`: `8`-entry Sidebar (`DESIGN.md`), Double Selector + Breadcrumb, `< 768 px` Mobile Companion, dynamic per-route `docs/help/{fr,en}/*.md` catalog without `Chef1`/`aqwZSX`, Cockpit `<= 3` blocks without `LOCK TABLE...`.
  - `22-7`: hidden `0` counters, `+ Nouveau...` modals, actionable RFC 9457 banners, `4-col`/`2×2` grids, Studio V2, `€` currency / FR dates, removal of `(!)` from primary buttons, and complete purge of `i18n`/SSE jargon.

### 2.5 Test Pyramid Impact Analysis (`AD-17` & Story 21.9 Artifacts)
- **Documentation output (`21.9-impl`)**:
  1. `docs/implementation-artifacts/tech-lead-reports/21-9-rapports-tech-lead-echecs-et-initialisation-epic-22-tech-lead-report.md` (this report).
  2. `8` pre-implementation Tech Lead reports: `docs/implementation-artifacts/tech-lead-reports/22-1-*.md` .. `22-8-*.md`.
  3. Global Master Plan: `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md` (with `3` exhaustive traceability matrices: `14` specs / `47` cases $\rightarrow$ `REM-*` $\rightarrow$ `22.k`; `REM-01..REM-34` $\rightarrow$ `22.k`; `51 CAP-*` `failed_e2e` $\rightarrow$ `22.k`).
  4. Update of `docs/planning-artifacts/epics.md` (`Epic 22` + `Stories 22.1..22.8` with `Given/When/Then`), `docs/implementation-artifacts/sprint-status.yaml`, `docs/product/capabilities.yaml` (`0` residual generic `"epic-22"`), and `docs/implementation-artifacts/tech-lead-reports/README.md`.
- **Automated verification (`21.9-test`)**:
  - Creation of `tests/unit/test_epic21_to_epic22_traceability.py` checking `100%` absence of any orphan `REM-*`, failing spec, or `failed_e2e` `CAP-*`, presence of the `8` reports, and consistency `epics.md` ↔ `sprint-status.yaml` ↔ `capabilities.yaml`.
  - Execution of `.venv/bin/pytest tests/unit/test_epic21_to_epic22_traceability.py`, `.venv/bin/ruff check tests/unit/test_epic21_to_epic22_traceability.py`, `pnpm site:sync`, `pnpm site:check`, and completion of Section 3 below.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature | Concise Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/tech-lead-reports/21-9-rapports-tech-lead-echecs-et-initialisation-epic-22-tech-lead-report.md` | Created | Story 21.9 Tech Lead report (`21.9-impl` Sections 1–2; `21.9-test` Section 3) |
| `docs/implementation-artifacts/tech-lead-reports/22-1-*.md` .. `22-8-*.md` | Created (×8) | `8` individual Epic 22 pre-implementation Tech Lead reports |
| `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md` | Created | Wave-based master plan + 3 100%-verifiable traceability matrices |
| `docs/planning-artifacts/epics.md` | Modified | Added `Epic 22` and `Stories 22.1..22.8` (`Given/When/Then`) + `Epic List` & `FR Coverage Map` |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Added `epic-22` + `22-1..22-8` (`ready-for-dev`), then closed `21-9: done` and `epic-21: done` (`last_updated: 11-18-2026 11:18`) |
| `docs/product/capabilities.yaml` | Modified | Replaced the `51` `e2e_remediation_ref: "epic-22"` entries with exact keys `22-k-<slug>` (`0` residual `"epic-22"`) |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Indexed and updated reports `21-9` and `22-1`..`22-8` |
| `tests/unit/test_epic21_to_epic22_traceability.py` | Created (`21.9-test`) | Traceability suite (`168` lines, `5` unit tests without `epic`/`story`/`ac`/`uj` trace in `def test_*` names) verifying deliverables (`110` `manifest.jsonl` lines), `14/14` failing specs, `34/34` `REM-01..REM-34`, `51/51` `failed_e2e` `CAP-*`, and `8/8` `22-*` keys |
| `apps/web/src/generated/orciaSiteManifest.ts` & `docs/site-catalog/index.html` | Regenerated | Final `pnpm site:sync` synchronization (`180` reports, `28` routes, `133` UI primitives, `65/65` live capabilities) |

### 3.2 Quantitative Results, Metrics & Quality
- **Traceability & Registry (`pytest`)**: `.venv/bin/pytest tests/unit/test_epic21_to_epic22_traceability.py tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py tests/unit/test_uj_prd_experience_consistency.py tests/unit/test_e2e_query_db_readonly.py tests/unit/test_site_catalog_sync.py` $\rightarrow$ **`75 passed` in `3.14 s`** (`0` failures).
- **Site & Registry Synchronization (`pnpm site:sync && pnpm site:check`)**: **`0` errors** — `180` indexed Tech Lead reports, `28` active routes, `133` `@orcia/ui` primitives, `65/65` live capabilities (`14` verified `runtime` including `11` `feature` + `3` `foundation`, `51` in `failed_e2e` all linked to `22-*` keys), `62/62` functional E2E, `20/20` User Journeys covered.
- **Python Static Quality & Architecture**:
  - `.venv/bin/ruff check ...`: **`All checks passed!`** (`0` errors)
  - `.venv/bin/ruff format --check ...`: **`24 files already formatted`** (`0` drift)
  - `MYPYPATH=infra/scripts:infra/scripts/e2e .venv/bin/mypy --strict infra/scripts/*.py infra/scripts/e2e/query_db.py`: **`Success: no issues found in 8 source files`**
  - `.venv/bin/lint-imports`: **`Contracts: 5 kept, 0 broken`** (`561 files, 4002 dependencies`)
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **`"ok": true, "total_findings": 0`**
  - `.venv/bin/detect-secrets-hook --baseline .secrets.baseline tests/unit/test_epic21_to_epic22_traceability.py`: **`0` secrets detected** (exit code `0`)
  - `gitnexus:detect_changes(repo="/home/romain/Documents/Projects/ORCIA", scope="all")`: **`risk_level: "low"`, `changed_count: 0`, `affected_count: 0`, `changed_files: 4`**
- **TypeScript Monorepo (`pnpm turbo run lint typecheck test`)**: **`9 successful, 9 total`** in `30.523s` (including `@orcia/web`: `38` test files, `153 passed`; `@orcia/api-client`: `2` test files, `13 passed`; `@orcia/ui`: green cache hit).

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1 (Unit & Governance)**: `75 passed` on the `Epic 21 -> Epic 22` traceability suite, UJ/E2E coverage, capability registry, PRD/EXPERIENCE consistency, read-only `query_db`, and `/showcase` synchronization, complemented by `pnpm turbo run lint typecheck test` (`9/9` green tasks).
- **Layers 2, 3, 4 & Security**: no Python/TypeScript application code modified in Story 21.9 (`doc` + traceability unit test only); architecture/contract integrity validated at `0` defects via `lint-imports` (`5/5`), `lint_spine.py` (`0` findings), `mypy --strict` (`0` errors), and `detect-secrets-hook` (`0` findings).
- **Layer 5 (Playwright E2E)**: `Story 21.8` reference campaign archived (`playwright-results.json`, `manifest.jsonl` `110` entries, `110/110` PNGs, `47` failures/timeouts across `14` specs fully linked to Stories `22.1..22.8`). Official closure of `21-9` and `epic-21` as `done` in `sprint-status.yaml`, followed by `pnpm site:sync && pnpm site:check` (`0` errors).
