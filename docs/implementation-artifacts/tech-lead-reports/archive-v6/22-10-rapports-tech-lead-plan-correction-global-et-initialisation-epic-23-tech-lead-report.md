# Story 22.10 — Individual Tech Lead Reports for Failing Tests & Sally × Winston Plan, Global Remediation Plan & Epic 23 Initialization

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-19
- **Story / Sprint Key**: `22-10-rapports-tech-lead-plan-correction-global-et-initialisation-epic-23` (`Epic 22` — Closure & `Epic 23` Initialization)
- **Capability(ies)**: `none (documentary governance & Epic 23 planning — links the 62 residual failed_e2e capabilities and the 13 REM23-01..REM23-13 streams from e2e-campaign-epic-22)` — classification: `doc`
- **Author / Context**: `22.10-impl` (`bmad-architect-worker`) + `22.10-test` (`bmad-dev-worker`) — Post-Epic 22 campaign consolidation (`bilan-execution-tests-e2e-epic-22.md`, `synthese-remediation-sally-winston-epic-22.md`), GitNexus MCP impact analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`), authoring of the `6` individual Tech Lead reports (`23-1-...` through `23-6-...`), global remediation plan (`sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md`), full initialization of **Epic 23** in `epics.md`, `sprint-status.yaml`, and `capabilities.yaml`, `tests/unit/test_epic22_to_epic23_traceability.py` traceability suite, full `AD-17` pyramid validation, and closure of `Story 22.10` / `Epic 22`.
- **Associated Commits**: `feat/epic-22-remediation-pg18-direction-c` (following `20d6684`, `Story 22.10` / `Epic 22` closure commit)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Rigorous exploitation of `Story 22.9` findings**:
  - Once the full Epic 22 campaign has been executed (`docs/implementation-artifacts/e2e-campaign-epic-22/`) and the **Sally × Winston** cross-audit completed (`synthese-remediation-sally-winston-epic-22.md`), **100 % of remaining failing E2E tests** and **100 % of Sally × Winston UX/Architecture improvement items** must be systematically and traceably transformed into a structured action plan for **Epic 23**.
- **Tech Lead Protocol Obligations (`GEMINI.md`)**:
  - Every coherent remediation or improvement batch (`Story 23.1`..`Story 23.N`) must have, **before any coding**, its **individual pre-implementation Tech Lead Report** (`docs/implementation-artifacts/tech-lead-reports/23-k-...-tech-lead-report.md`) compliant with `TECH-LEAD-REPORT-TEMPLATE.md`, grounded in a real GitNexus impact study (`repo: "ORCIA"`).
  - A **Global Remediation Plan** (`docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md`) must explicitly link every failing test, every Sally × Winston item, and every residual `failed_e2e` capability to a `23.k` Story and its Tech Lead report.
  - No `failed_e2e` capability may retain a generic or obsolete `e2e_remediation_ref` (`"epic-22"` / closed `22-*` key): all residual references must point to an exact `23-k-...` key present in `sprint-status.yaml` with a Tech Lead report.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`, `staleness: "behind", commitsBehind: 2`)**:
  - `reset_database_to_first_boot` (`infra/scripts/maintenance/09_reset_db_first_boot.py:L124-225`): `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`); `reset_day0` not indexed as a callable symbol, E2E chain verified by direct inspection (`day0.ts:L12-18 -> reset_day0.py -> 09_reset_db_first_boot.py`).
  - `resolve_request_user`: `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`).
  - `useAssistantStreamingTurn` (`useAssistantStreamingTurn.ts`): `impactedCount: 549`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 340`, `d=2: 163`, `d=3: 46`, `processes_affected: 175`, `modules_affected: 20`).
  - `ContextualHelpResolutionService` (`contextual_help.py:L74-378`): `impactedCount: 7`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 4`: `_autonomous_supervision_ops.py`, `_sql_autonomous_rollback.py`, `autonomous_supervision.py`, `help_generator_and_validator.py`; `d=2: 3`: `orchestration/__init__.py`, `_help_orcia_docs_workflow.py`, `sql_autonomous_supervision.py`; `modules_affected: 6`).
  - `ShellContextualHelpColumn` (`ShellContextualHelpColumn.tsx:L23-154`): `impactedCount: 121`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 1`: `InnerShellContainer`; `d=2: 87`, `d=3: 33`, `processes_affected: 195`, `modules_affected: 20`).
  - `ProgressiveDay0AccostageService` (`progressive_accostage.py:L130-335`): `impactedCount: 590`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 3` incoming: `bootstrap/__init__.py`, `sql_first_user_guard.py`; `d=2: 404`, `d=3: 183`, `processes_affected: 195`, `modules_affected: 20`).
  - `ProgressiveDay0AccostageBanner` (`ProgressiveDay0AccostageBanner.tsx`): `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`).
  - `InnerShellContainer` (`ShellContainer.tsx`): `impactedCount: 131`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 91`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 20`; `ShellContainer` has `6` homonyms in the index, max `impactedCount: 562`).
  - `FourZoneTopHeaderSection` (`L32-291`): `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`).
  - `ModuleWorkspaceView` (`ModuleWorkspaceView.tsx:L23-120`): `impactedCount: 150`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 108`, `d=2: 35`, `d=3: 7`, `processes_affected: 143`, `modules_affected: 20`; context node affected by index lag, verified by direct read).
  - `CockpitFeaturePanel` (`features/cockpit/index.tsx`): `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`).
  - `streamAssistantTurnSse`, `createRequestJson`, `FirstBootAdminSetupModal`, `CockpitHumanLedGovernanceSection`, `useReflexiveExecutionController`, `useWorkspaceEventsSse`: affected by GitNexus index lag (`2 commitsBehind`, broken pointers / file-only nodes with `0` `UNKNOWN` callers), fully compensated via direct source inspection (`read_file`) and queued for refresh (`npx gitnexus analyze`) upon closure.
- **Coherent split into `6` Stories (`23.1`..`23.6` across `3` Waves)**:
  - **Wave 0 (`P0`)**: `23-1` (`REM23-01` / `ARCH23-01`, `87` `resetDay0()` cascading failures) + `23-2` (`REM23-02`, `REM23-03`, `REM23-04` / `ARCH23-02`, `ARCH23-03`, `P0-UX-1`, `3` direct `401` failures).
  - **Wave 1 (`P1`–`P3`)**: `23-3` (`REM23-05` faithful Zone 4 & `4` `DESIGN.md` blocks) + `23-4` (`REM23-06..08` `X/6` Accostage, removal of Day 0 ghosts, Admin Modal) + `23-5` (`REM23-09..12` Cockpit `<= 3` blocks, duplicate-free `TopHeaderBar`, `/assistant`, `/login`, `#10` captures).
  - **Wave 2 (`P0`)**: `23-6` (`REM23-13` full E2E campaign `110/110` Desktop + Mobile Companion closing the `0/55` & `04`–`21` blind spot, Sally audit, `62/62` `runtime` promotion).
- **Planned file size control (`> 300–400` L) & DRY opportunities**:
  - Planned splits in individual reports: `packages/api-client/src/domains/bootstrapAndOntology.ts` (`472` L, `Story 23.2` → extract `assistantStreaming.ts`), `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx` (`394` L, `Story 23.3`), `apps/web/src/components/platformSetupStore.tsx` (`521` L, `Story 23.4`) & `ShellContainer.tsx` (`403` L, `Story 23.4` + purge `5` dead props), `apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx` (`383` L, `Story 23.5`).
  - DRY refactorings: `createRequestSse` in `packages/api-client/src/helpers.ts` (`Story 23.2`), shared `@orcia/ui` eye-toggle password field between `FirstBootAdminSetupModal` (`23.4`) and `BiModeLoginView` (`23.5`).
- **Automated traceability lock**:
  - `tests/unit/test_epic22_to_epic23_traceability.py` (to be created and executed by `22.10-test` modeled on `test_epic21_to_epic22_traceability.py`) ensuring `100 %` of the `24` specs / `90` E2E failures, `13/13` `REM23-*` (`12` Sally + `10` Winston), and `62/62` `failed_e2e` `CAP-*` are covered with zero orphans.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No Alembic migration applied in Story `22.10` (`doc` + traceability unit test only). Any potential schema need arising from `22.9` is specified in Section 2.1 of the Tech Lead reports `23-1`..`23-N`.

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No application code modification in `Story 22.10`. Backend/domain/persistence batches identified in `22.9` are specified with their hexagonal contracts and `AD-1`..`AD-24` invariants in the `23-k-*` reports.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No endpoint modification in `Story 22.10`. Necessary API/content/OpenAPI contract adjustments are detailed in the `23-k-*` reports.

### 2.4 Planning Documentation, Tech Lead Reports & Epic 23 Initialization (`docs/`)
1. **Individual Tech Lead Reports (`23-1-...`..`23-N-...`)**:
   - Authoring of `N` reports compliant with `TECH-LEAD-REPORT-TEMPLATE.md` (complete Sections 1 & 2, Section 3 prepared with the 3 mandatory headings verified by `scripts/check_implementation_docs.py`).
   - Registration of all `23-*` reports (and completion of Section 3 of `22.10`) in `docs/implementation-artifacts/tech-lead-reports/README.md`.
2. **Global Remediation Plan (`docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md`)**:
   - Executive summary, Mermaid topological scheduling graph by wave (`23.1` $\rightarrow$ `23.N`), exhaustive traceability matrices (Epic 22 E2E Failures $\rightarrow$ `23.k`, Sally × Winston Items $\rightarrow$ `23.k`, `failed_e2e` `CAP-*` $\rightarrow$ `23.k`).
3. **`Epic 23` Initialization & `Epic 22` Closure**:
   - `docs/planning-artifacts/epics.md`: addition of `Epic 23` in `FR Coverage Map`, `Epic List`, and detailed `## Epic 23:` section with `### Story 23.1:`..`### Story 23.N:` (`Given/When/Then`).
   - `docs/implementation-artifacts/sprint-status.yaml`: addition of `epic-23: backlog` + `23-1-...`..`23-N-...: ready-for-dev`, transitioning `22-10-...: done` and `epic-22: done`.
   - `docs/product/capabilities.yaml`: update of all residual `e2e_remediation_ref` fields to the exact `23-k-...` keys.

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17`)
- **Layer 1a (`pytest`)**: creation and execution of `tests/unit/test_epic22_to_epic23_traceability.py` proving `100 %` that every E2E failure in `e2e-campaign-epic-22/playwright-results.json`, every improvement item in `synthese-remediation-sally-winston-epic-22.md`, and every `failed_e2e` `CAP-*` is linked to a Story `23.k` in `epics.md`, `sprint-status.yaml`, and its Tech Lead report indexed in `README.md`.
- **Documentary Governance & Showcase**: `.venv/bin/python scripts/check_implementation_docs.py`, `pnpm site:sync && pnpm site:check`, `.venv/bin/ruff check/format`, `.venv/bin/lint-imports`, `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/tech-lead-reports/23-1-reset-jour0-e2e-truncate-cascade-connector-schemes-et-redis-tech-lead-report.md` | Creation (`22.10-impl`) | Pre-implementation report Story 23.1 (`REM23-01` / `ARCH23-01`, `87` `resetDay0()` cascades) |
| `docs/implementation-artifacts/tech-lead-reports/23-2-transport-sse-authentifie-createrequestsse-smoke-00-et-diagnostic-401-tech-lead-report.md` | Creation (`22.10-impl`) | Pre-implementation report Story 23.2 (`REM23-02..04` / `ARCH23-02..03`, `P0-UX-1`, `3` direct `401`s) |
| `docs/implementation-artifacts/tech-lead-reports/23-3-zone-4-aide-contextuelle-fidele-a-la-route-et-4-blocs-design-md-tech-lead-report.md` | Creation (`22.10-impl`) | Pre-implementation report Story 23.3 (`REM23-05` / `ARCH23-04`, `P1-UX-5`, `P2-UX-8`) |
| `docs/implementation-artifacts/tech-lead-reports/23-4-unification-accostage-x-sur-6-fin-fantomes-jour0-et-modale-admin-tech-lead-report.md` | Creation (`22.10-impl`) | Pre-implementation report Story 23.4 (`REM23-06..08` / `ARCH23-05`, `P1-UX-4,6,7`) |
| `docs/implementation-artifacts/tech-lead-reports/23-5-sobriete-cockpit-topbar-sans-doublon-assistant-et-login-tech-lead-report.md` | Creation (`22.10-impl`) | Pre-implementation report Story 23.5 (`REM23-09..12` / `ARCH23-06..09`, `P1-UX-3`, `P2-UX-8..11`, `P3-UX-12`) |
| `docs/implementation-artifacts/tech-lead-reports/23-6-campagne-e2e-integrale-mobile-companion-audit-et-62-capacites-runtime-tech-lead-report.md` | Creation (`22.10-impl`) | Pre-implementation report Story 23.6 (`REM23-13` / `ARCH23-10`, `P0-UX-2`, `110/110` campaign & `62/62` `runtime`) |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modification (`22.10-impl` / `22.10-test`) | Registered the `6` `23-1..23-6` reports and closed the `Story 22.10` entry (`190` indexed reports) |
| `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md` | Creation (`22.10-impl`) | Global Epic 23 master plan (`3` waves, Mermaid diagram, `3` exhaustive matrices `24` specs / `90` failures / `13` `REM23` / `62` `CAP-*`) |
| `docs/planning-artifacts/epics.md` | Modification (`22.10-impl`) | Updated `FR Coverage Map`, `Epic List`, and added `Epic 23` (`Stories 23.1`..`23.6` `Given/When/Then`) |
| `docs/implementation-artifacts/sprint-status.yaml` | Modification (`22.10-impl` / `22.10-test`) | Transitioned `22-10-...: done` + `epic-22: done` and kept `epic-23: backlog`, `23-1..23-6: ready-for-dev`, `epic-23-retrospective: optional` |
| `docs/product/capabilities.yaml` | Modification (`22.10-impl`) | Exact replacement of the `62` `e2e_remediation_ref` references (`"22-10-..."` → exact `"23-1-..."`..`"23-6-..."` keys, `0` remnants) |
| `tests/unit/test_epic22_to_epic23_traceability.py` | Creation (`22.10-test`) | Automated suite (`5/5`) verifying `e2e-campaign-epic-22` deliverables, `110` PNGs `< 450 KB`, `24/24` failing specs, `13/13` `REM23-*`, `12/12` `P*-UX-*`, `10/10` `ARCH23-*`, `62/62` `failed_e2e` `CAP-*`, `epics.md`, `23-1..23-6`, and `README.md` |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html` | Regeneration (`pnpm site:sync`) | Synchronized product/architecture manifest (`190` reports, `28` routes, `133` UI primitives, `65` live capabilities) |

### 3.2 Quantitative Results, Metrics & Quality
- **`Epic 22 -> Epic 23` traceability (`100 %`)**:
  - `docs/implementation-artifacts/e2e-campaign-epic-22/` deliverables: `6/6` documents present and non-empty + `110/110` `manifest.jsonl` entries + `110/110` PNG captures present and `< 450 KB` (`max = 223,386 B`).
  - `24/24` failing E2E specs (`90/90` `failed` cases), `13/13` `REM23-01..REM23-13` streams (`12/12` Sally items `P0-UX-1..P3-UX-12` + `10/10` Winston items `ARCH23-01..ARCH23-10`), and `62/62` `failed_e2e` capabilities (`3/3` `foundation` at `runtime`) linked to `23-1..23-6` in `sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md`, `sprint-status.yaml`, `epics.md`, and `tech-lead-reports/23-*-tech-lead-report.md` (`README.md`).
- **Python Coverage & Pyramid (`AD-17`)**:
  - Unit tests (`tests/unit`): **`763 passed`** (including `32 passed` on traceability/UJ coverage/registry; note: executed in two batches under `--cov` then confirmed targeted `4/4` on `test_permission_broker.py` and `5/5` on `test_story_7_0c_openshift_scc_kustomize_and_ready.py`).
  - Contract (`2`), conformance (`11`), evals (`16`) & security (`108`) layers: **`137 passed`**.
  - Integration layer (`tests/integration`, PG18 + Redis + S3/OpenSearch containers): **`104 passed`** (`22 + 25 + 19 + 38` across 4 batches).
  - **Combined `packages/orcia-core` coverage**: **`92.31 %`** (`23,410` statements, `1,217` missed, `5,302` branches, `798` partial, `132` files at `100 %`, `--cov-fail-under=90` threshold met).
- **Static Quality, Architecture & TypeScript**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **`0` errors** (`1,250` compliant files).
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: **`0` errors** (`513` source files).
  - `.venv/bin/lint-imports`: **`5 contracts kept, 0 broken`** (`596` files, `4,279` dependencies).
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff`**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: **`0 findings`**.
  - `.venv/bin/python scripts/check_implementation_docs.py`: **`190 / 190` compliant and indexed reports**.
  - `pnpm site:sync && pnpm site:check`: **`0` errors** (`65/65` live capabilities, `62/62` E2E covered, `20/20` UJs).
  - `pnpm turbo run lint typecheck test`: **`9/9` green tasks** (`@orcia/api-client`: `13/13`, `@orcia/ui`: `110/110`, `@orcia/web`: `190/190` = **`313/313` JS/TS tests**, `vite build` OK).

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Executed commands & results**:
  1. `timeout --kill-after=5s 60s .venv/bin/pytest tests/unit/test_epic22_to_epic23_traceability.py tests/unit/test_epic21_to_epic22_traceability.py tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py -v` $\rightarrow$ **`32 passed`** (`2.46s`).
  2. `.venv/bin/ruff check . && .venv/bin/ruff format --check .`, `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`, `.venv/bin/lint-imports`, `scripts/export_openapi.py --check`, `lint_spine.py` $\rightarrow$ **`100 %` PASS**.
  3. Full Python pyramid with `--cov=packages/orcia-core --cov-append --cov-fail-under=90`: `763` unit + `137` contract/conformance/evals/security + `104` PG18/Redis/S3 integration = **`1,004` Python tests PASS**, combined coverage **`92.31 %`** (`.coverage*` artifacts cleaned).
  4. `pnpm turbo run lint typecheck test` $\rightarrow$ **`9/9` green Turbo tasks** (`313/313` JS/TS tests).
  5. `.venv/bin/python scripts/check_implementation_docs.py` & `pnpm site:sync && pnpm site:check` $\rightarrow$ **`190/190` reports**, **`0` errors**.
  6. **GitNexus (`npx --yes gitnexus analyze --index-only` + `gitnexus_detect_changes({scope: "all", repo: "/home/romain/Documents/Projects/ORCIA"})`)**: refreshed index (`22,829` symbols / `37,304` nodes, `69,962` edges, `652` clusters, `1,725` flows); `summary: {changed_count: 1, affected_count: 0, changed_files: 7, risk_level: "low"}`, single touched symbol `ORCIA_SITE_MANIFEST` (`apps/web/src/generated/orciaSiteManifest.ts`), `0` impacted processes.
- **Closure**: `22-10-rapports-tech-lead-plan-correction-global-et-initialisation-epic-23: done` and `epic-22: done` recorded in `sprint-status.yaml` (`epic-23: backlog`, `23-1..23-6: ready-for-dev`).
