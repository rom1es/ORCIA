# 2026-11-18 — Epic 21 Anomalies RCA ("The Illusion of Green"), Story `22.8` Enrichment & Interleaved Story `22.8a` Creation

> **File Naming Convention (Mandatory — to be created BEFORE any code change)**:
> - Adjustment, fix, or out-of-story evolution request: `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-{short-description}-tech-lead-report.md`

- **Date**: `2026-11-18`
- **Story / Sprint Key**: `2026-11-18-rca-epic-21-enrichissement-22-8-et-story-22-8a` (`Cross-Cutting Governance & Epic 22 Planning Adjustment`)
- **Capability(ies)**: `CAP-100` (existing UI/CI hygiene foundation in `docs/product/capabilities.yaml`; `0` new `CAP-*` entries) — classification: `hygiene`
- **Author / Context**: Tech Lead (`Amelia`) & Architect (`Winston`) — Root cause analysis (`RC-1`..`RC-7`) explaining how the `47` E2E failures/timeouts (`14/24` specs) and UX/UI non-conformities in Epic 21 slipped past all 5 test layers prior to Epic 21, followed by enriching `Story 22.8` and creating `Story 22.8a` in Wave 3 (`AD-1`, `AD-17`, `AD-19`, `NFR-TEST-1`, `GEMINI.md`).
- **Associated Commits**: To be consolidated after documentation and CI validation on the current branch (`HEAD = 610ab7e`).

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement ("The Illusion of Green" Across the 5 `AD-17` Layers)
The Epic 21 End-to-End campaign (`bilan-execution-tests-e2e-epic-21.md`) uncovered **`47` `unexpected` scenarios** (`36` `failed` + `11` `timedOut`, `51/62` `feature` capabilities in `failed_e2e`) and major visual defects on tests that had previously `PASSED` (`notes-audit-sally-ux.md`). Each verification layer had a blind spot masking the system's true seams:
1. **Layer 1b (`Vitest` + `jsdom`)**: `apps/web/src/__tests__/vitest.setup.ts` (`2,951` lines) overrides `globalThis.fetch` via `vitestFetchTransport` (`L2951`) with a permissive in-memory JS `backendState` and a `return jsonResponse({})` fallback (`L2948`). It accepted `"ws-1"`, ignored `403 ERR_OBSERVER_MODE_READ_ONLY`, and did not validate `extra="forbid"` from Pydantic schemas. Moreover, `jsdom` computes no CSS stylesheets (hiding missing `@tailwindcss/vite`, `sticky` Zone 4 overlapping modals lacking `Portal`, and mobile overflows).
2. **Layer 2 (`tests/integration/` PostgreSQL 18)**: several suites instantiate `Sql*Repository` classes directly or insert raw SQL without calling `create_app()`, while `test_epics_1_7_vertical_sql_wiring_postgres18.py` (`L138-L145`) manually assigned `app.state.dbos_uow = uow` and used `dependency_overrides`, masking `dbos_uow = None` in `core_and_lifespan.py`. The "Zero Orphan SQL Adapter" rule remained manual.
3. **Layer 5 (Pre-Epic 21 Playwright E2E)**: `page.reload()` (`F5`) cleared the browser but not Python RAM (`:8100`); before Story `21.4` (`query_db.py`/`dbAssertions.ts`), no PG18 `SELECT` assertion existed; before Story `21.3`, `36/62` `feature` capabilities were marked `runtime` without a functional E2E spec (only `11-*` smoke); `ORCIA_E2E_SEED_FIXTURES="1"` (`e2e_stack_config.py:L76`) injected personas (`marc`) and RAM notifications; `overflow-x: hidden` on `html/body` neutralized `scrollWidth <= innerWidth` and no systematic PNG screenshots were inspected.
4. **Goodhart's Law Effect on Regex Static Audits**: `zero-dead-buttons-and-silent-catches-audit.test.tsx` (`L62-L197`) checked by regex that a component appeared in `apps/web/src/`, prompting 4 files to hide legacy panels via `style={{ display: "none" }}`. Python audits targeted a closed list without checking the Composition Root, `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`, or `i18n` dictionaries.
5. **Partial GitHub Actions CI & E2E Authoring Decoupled from Execution**: `.github/workflows/e2e.yml` only ran `pnpm e2e` (no `pytest`, no `pnpm test`, no `pnpm site:check`, nor global `orcia-core` coverage which dropped to `84.24 %` on `tests/unit` alone), and specs `21.5`–`21.7` were only checked with `tsc --noEmit` before `21.8`.

#### Grouping of the `34` Workstreams (`REM-01`..`REM-34`) by Root Cause
| Root Cause | Workstreams `REM-*` (`34/34`) | Root Mechanism & Epic 22 Stories |
| :--- | :--- | :--- |
| **`RC-1` Dual-Stack RAM/PG18 at Composition Root** | `REM-07` *(PG flag)*, `REM-08`, `REM-09`, `REM-10`, `REM-11`, `REM-13`, `REM-14`, `REM-15` | Services instantiated without `engine`/`dbos_uow=None`, `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`, `wizards.tsx` in `useState` (`22.1`, `22.3`..`22.5`). |
| **`RC-2` Identity Schism `"ws-1"` / `slug` / `"marc"` & RBAC** | `REM-01`, `REM-02`, `REM-07` *(auth)*, `REM-16` | Synthetic `"ws-1"` ID + `slug` loss, `PLATFORM_ADMIN` downgraded to `READ_ONLY_OBSERVER` `403`, invite button hidden (`22.1`, `22.2`). |
| **`RC-3` `display: none` Workaround & Route Collisions** | `REM-04`, `REM-05`, `REM-06` | `4` `display: none` wrappers, `/catalog` pointing to `/agents`, duplicate MCP and `/help` mounting in Zone 3+4 (`22.2`). |
| **`RC-4` Tailwind v4 CSS Pipeline, Portals & Mobile `< 768px`** | `REM-03`, `REM-17`, `REM-18`, `REM-28`, `REM-29`, `REM-33` | Missing `@tailwindcss/vite`, Portal-less modal clipped by Zone 4, unused `MobileCompanionView`, `overflow-x: hidden` (`22.2`, `22.6`..`22.8`). |
| **`RC-5` Internal Leaks, `i18n` Jargon, Silent Errors & UX** | `REM-08` *(tag)*, `REM-19`..`REM-23`, `REM-26`, `REM-27`, `REM-30`..`REM-32` | `[LAYER_5_*]`, `"LOCK TABLE..."`, `SYNTHESIS_READY`, `Chef1`/`aqwZSX`, sidebar `11` vs `8`, Cockpit `> 3` blocks, silent `4xx`, `$`/`€`, `(!)` (`22.3`, `22.6`, `22.7`). |
| **`RC-6` Unguarded Concurrent SQL Transition** | `REM-12` | `_sql_autonomous_rollback.py` overwriting `KILL_SWITCH_STOPPED` during a post-hoc rollback (`22.4`). |
| **`RC-7` Test Contracts (`data-testid`, Raw JSON) & CI** | `REM-24`, `REM-25`, `REM-34` | `local-ollama` vs `ollama`, `what_if` vs `whatif`, `value` vs `plaintext_value` outside SDK, missing CI guards (`22.2`, `22.8`, `22.8a`). |

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "ORCIA"`, `direction: "upstream"`)**:
  - `initialize_app_services` (`apps/api/src/orcia_api/dependencies/core_and_lifespan.py`): `impactedCount: 237`, **`CRITICAL`** risk (`direct: 24`, `d=2: 122`, `d=3: 91`, `processes_affected: 167`, `modules_affected: 9`).
  - `create_app` (`apps/api/src/orcia_api/main.py`): `impactedCount: 4`, **`LOW`** risk (`direct: 1`).
  - `is_isolated_e2e_database_url` (`infra/scripts/e2e/e2e_stack_config.py`): `impactedCount: 9`, **`LOW`** risk (`direct: 3`, `modules_affected: 1` `E2e`).
- **Splitting & Interleaved Ticket (`GEMINI.md` § Policy)**:
  - In order to preserve the sprint key `22-8-gardes-ci-anti-regression-campagne-e2e-110-vert-et-62-capacites-runtime` (locked in `tests/unit/test_epic21_to_epic22_traceability.py:L34`) while separating E2E/UI guard enrichment (`Story 22.8`) from the structural remediation of `vitest.setup.ts` (`2,951` L $\rightarrow$ `< 350` L modules), override-free Composition Root auditing, and full GitHub Actions CI overhaul, created the interleaved story **`Story 22.8a`** (`22-8a-assainissement-fail-closed-vitest-composition-root-sans-override-et-ci-complete`) sequenced `22.8 -> 22.8a -> 22.9 -> 22.10`.
  - Strictly maintained the `65` capabilities (`62` `feature` + `3` `foundation` including `CAP-100`) without adding any new `CAP-*` entry.

---

## 2. Implementation Plan

### 2.1 Database Schema & Alembic Migrations (`infra/migrations/versions/`)
- No Alembic migration modified in this documentation and planning adjustment; `0001` $\rightarrow$ `head` verification remains executed in `Story 22.8` and `Story 22.8a` CI.

### 2.2 Business Core, Backend Audits & CI (`Story 22.8` enriched + `Story 22.8a`)
- **`Story 22.8` (Wave 3 E2E/Backend additions)**:
  - Remove `ORCIA_E2E_SEED_FIXTURES="1"` in `infra/scripts/e2e/e2e_stack_config.py` and associated E2E RAM seeds in `core_and_lifespan.py` (pure Day-0 PG18 boot).
  - Endpoint strictly restricted to `ORCIA_ENV == "e2e"` (`POST /api/v1/_e2e/evict-memory-caches`, `HTTP 404` outside `e2e`) + Playwright helper `reloadColdFromPg(page)` verifying **cold SQL reload** on `F5`.
- **`Story 22.8a` (Workstreams 2 & 3 — Composition Root, Coverage & 5-Layer CI)**:
  - Eradicate residual implicit `session_factory=None -> RAM dict` fallbacks in `packages/orcia-core` (mandatory `RepositoryPort` ports; `Fake*` confined to `tests/unit/fakes/`).
  - Create `tests/integration/test_composition_root_zero_ram_silo_postgres18.py` booting `create_app()` on real PG18 + Redis **without `dependency_overrides` or manual `app.state.* = ...`**, clean up `test_epics_1_7_vertical_sql_wiring_postgres18.py`, plus `tests/unit/test_integration_no_manual_app_state_audit.py` and `tests/unit/test_zero_orphan_sql_adapters_audit.py`.
  - Full CI pipeline (`.github/workflows/ci.yml` + `.github/workflows/e2e.yml` sharded across `4` shards `--retries=0`) with `coverage combine` enforcing `--cov=packages/orcia-core --cov-fail-under=90` across the entire package.

### 2.3 Backend API, Contracts & Test Transport (`Story 22.8` & `Story 22.8a`)
- **`Story 22.8`**: create `apps/web/e2e/support/typedApiRequest.ts` enforcing `@orcia/api-client` OpenAPI schemas on direct Playwright requests (zero untyped raw JSON).
- **`Story 22.8a` (Workstream 1)**: split `apps/web/src/__tests__/vitest.setup.ts` `< 350` L (`apps/web/src/__tests__/setup/*.ts`), remove `return jsonResponse({})` (`fail-closed`), and automatically validate every request in `vitestFetchTransport` against `packages/api-client/openapi.json` (route, strict `format: "uuid"` blocking `"ws-1"` in `< 1 s`, `required` / `additionalProperties: false`) verified by `vitest-transport-fail-closed-openapi.test.ts`.

### 2.4 User Interface, Anti-Goodhart Audits & Governance (`Story 22.8` + `docs/`)
- **`Story 22.8`**:
  - `apps/web/src/__tests__/e2e-testids-sync-audit.test.ts` (`< 1 s` check that 100% of `getByTestId(...)` calls in `apps/web/e2e/` exist in `@orcia/ui` or `apps/web/src/`).
  - Anti-Goodhart overhaul of `zero-dead-buttons-and-silent-catches-audit.test.tsx` (mounting on a real `<RouterProvider>` with `toBeVisible()` and uniqueness `count === 1` instead of JSX regex over files).
  - Playwright "zero silent HTTP error" probe (`[role="alert"]` visible on `4xx`/`5xx`) and automated Direction C checks (`8` sidebar entries, route-dynamic help, WCAG AA contrast).
- **Planning & governance documents updated now**: `epics.md`, `sprint-status.yaml`, `sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md`, `docs/testing-strategy.md` (Shift-Left rule: run Playwright + inspect both PNGs within the Story), `GEMINI.md` (outside managed markers), and reports `22-8`, `22-8a`, `22-9`, `README.md`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a (`pytest`)**: `test_epic21_to_epic22_traceability.py`, `test_capabilities_registry.py`, `test_uj_e2e_coverage_gate.py`, `test_uj_prd_experience_consistency.py`, `test_site_catalog_sync.py`.
- **Layer 1b (`TypeScript`)**: `pnpm --filter @orcia/web typecheck`.
- **Layer 3 / Governance**: `scripts/check_implementation_docs.py`, `pnpm site:sync && pnpm site:check`, `lint_spine.py`.

---

## 3. Summary of Changes & Results (Post-Implementation)

> Documentation and governance scoping batch completed on base `610ab7e` (`Story 22.3` preserved as `done`; code implementation planned in `Story 22.8` and `Story 22.8a`).

### 3.1 Created & Modified Files
| File | Action | Summary Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-18-rca-epic-21-enrichissement-22-8-et-story-22-8a-tech-lead-report.md` | Created | Tech Lead RCA analysis report (`RC-1..RC-7`), `22.8` enrichment, and `22.8a` scoping. |
| `docs/implementation-artifacts/tech-lead-reports/22-8a-assainissement-fail-closed-vitest-composition-root-sans-override-et-ci-complete-tech-lead-report.md` | Created | Pre-implementation Tech Lead report for `Story 22.8a`. |
| `docs/implementation-artifacts/tech-lead-reports/22-8-gardes-ci-anti-regression-campagne-e2e-110-vert-et-62-capacites-runtime-tech-lead-report.md` & `22-9-...-tech-lead-report.md` | Modified | `22.8` enrichment (`4` anti-false-positive locks, `ORCIA_E2E_SEED_FIXTURES` purge, `reloadColdFromPg`) and `22.9` dependency update. |
| `docs/planning-artifacts/epics.md`, `sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md`, `docs/implementation-artifacts/sprint-status.yaml` | Modified | Enriched `Story 22.8`, inserted `Story 22.8a` (`ready-for-dev`), and updated Epic 22 master plan (`22-3-...: done` preserved). |
| `docs/testing-strategy.md`, `AGENTS.md` (via symlink `GEMINI.md`), `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Hardened Shift-Left / anti-false-positive testing rules, indexed reports (`22.3` `done` preserved), and `/showcase` synchronization. |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html` | Regenerated | Synchronized via `pnpm site:sync` (`184` Tech Lead reports indexed). |

### 3.2 Quantitative Results, Metrics & Quality
- **Showcase & Registry Sync (`pnpm site:sync` & `pnpm site:check`)**: `65/65` `live` capabilities referencing at least one test (`62/62` functional E2E, `20/20` UJs covered), `184` Tech Lead reports, `28` active routes, `133` UI primitives (`[site:check OK]`).
- **Tech Lead Reports Audit (`scripts/check_implementation_docs.py`)**: `184` compliant reports indexed in `README.md`.
- **Python Traceability (`pytest`)**: `test_epic21_to_epic22_traceability.py`, `test_capabilities_registry.py`, `test_uj_e2e_coverage_gate.py`, `test_uj_prd_experience_consistency.py`, `test_site_catalog_sync.py` executed (`34 passed`). *(Application code coverage unchanged in this documentation batch; the combined `>= 90 %` threshold will be verified during Stories `22.8` / `22.8a`.)*
- **Typecheck & Architecture Spine**: `pnpm --filter @orcia/web typecheck` (`0` errors) and `lint_spine.py` (`total_findings: 0`).

### 3.3 Full Pyramid Validation & Test Procedure (`AD-17`)
- Validated locally without application code modifications across the documentation/governance pyramid:
  1. `pnpm site:sync && pnpm site:check`
  2. `.venv/bin/python scripts/check_implementation_docs.py`
  3. `.venv/bin/pytest tests/unit/test_epic21_to_epic22_traceability.py tests/unit/test_capabilities_registry.py tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_uj_prd_experience_consistency.py tests/unit/test_site_catalog_sync.py`
  4. `pnpm --filter @orcia/web typecheck`
  5. `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`
