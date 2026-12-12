# Story 21.8 — Comprehensive E2E Campaign, PNG Captures, Summary & Sally × Winston Cross-Analysis

- **Date**: 2026-11-18
- **Story / Sprint Key**: `21-8-campagne-e2e-integrale-captures-bilan-audit-sally-winston-et-capabilities` (`Epic 21`)
- **Capability(ies)**: `CAP-001`..`CAP-203` (exhaustive audit of the `65` capabilities in `docs/product/capabilities.yaml`) — classification: `hygiene`
- **Author / Context**: `21.8-impl` (Summary & Registry Truth — consolidation of `21.8-test`, `21.8-sally`, and `21.8-winston` deliverables on branch `feat/epic-21-user-journeys-e2e-db-audit`, `AD-17`, `GEMINI.md` §5)
- **Associated Commits**: `575cf4a` (E2E campaign run), Story `21.8` commit upcoming

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Story 21.8 Objective**: Following full execution without retries or early bailout (`--retries=0 --max-failures=0 --timeout=35000`) of the `24` Playwright files (`00..21` + `shell.spec.ts`) across both viewports (`desktop-cockpit` `1440×900` and `mobile-companion` `390×844`) against a real ephemeral stack (`PostgreSQL 18 + pgvector`, `Redis 7.4`, Alembic `head`, FastAPI + `$0` LLM cassette, Vite SPA), consolidate:
  1. The **Sally (UX)** × **Winston (Architecture)** cross-dialogue and exhaustive master remediation table (`REM-01`..`REM-NN`) in `docs/implementation-artifacts/e2e-campaign-epic-21/synthese-remediation-sally-winston-epic-21.md`.
  2. The honest update of `docs/product/capabilities.yaml` based on the measured truth in `playwright-results.json` and the strict rules of `infra/scripts/uj_e2e_coverage.py` (`load_failed_e2e_specs` / `check_uj_e2e_coverage`).
  3. Showcase site synchronization (`pnpm site:sync && pnpm site:check`) and closure of Story `21.8` in `sprint-status.yaml` and `tech-lead-reports/README.md`.
- **Observed Initial State**:
  - `playwright-results.json` (`405,164` bytes) and `manifest.jsonl` (`110` entries, `110/110` PNG captures present) record out of `110` scheduled scenarios: **`47` `passed`**, **`36` `failed`**, **`11` `timedOut`** (`47` failures/timeouts total, `26` Desktop / `21` Mobile), **`16` `skipped`** (viewport guards only), `0` `flaky`.
  - Out of `24` `.spec.ts` files: **`10`** are `100%` green (`00`, `01`, `05`, `08`, `09`, `10`, `11`, `12-epic16`, `12-finops`, `shell`) and **`14`** show at least one `failed` or `timedOut` (`02`, `03`, `04`, `06`, `07`, `13`, `14`, `15`, `16`, `17`, `18`, `19`, `20`, `21`).
  - Meanwhile, Sally's visual audit of **49 PNG captures** (including **21 captures of `PASSED` tests**) and Winston's architectural audit reveal cross-cutting defects invisible to current automated assertions (missing Mobile Companion, `Paramètres du compte` modal clipped by Zone 4, right-hand contextual help stuck on `@1.1.0`, `display: none` wrappers, RAM silos vs PostgreSQL 18, `"ws-1"` vs `UUID` schism, residual technical jargon).
  - In `docs/product/capabilities.yaml`, `15` `kind: feature` capabilities still carry `verification: runtime` even though at least one of their E2E specs failed in `playwright-results.json`, violating the blocking gate `check_uj_e2e_coverage` in `pnpm site:check`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `gitnexus_query({search_query: "capabilities_registry run_registry_check load_failed_e2e_specs", repo: "/home/romain/Documents/Projects/ORCIA"})` confirms linkage of the registry `infra/scripts/capabilities_registry.py` and reports an index lagging `10` commits behind `HEAD` (scripts added in `21.3` will require an index refresh before Epic 22 tracks begin).
  - Direct inspection of `infra/scripts/uj_e2e_coverage.py` and `infra/scripts/capabilities_registry.py` confirms that `run_registry_check()` calls `validate_registry()`, `check_coverage()`, and `check_uj_e2e_coverage()`, which loads `PLAYWRIGHT_RESULTS_PATH` via `load_failed_e2e_specs()`.
- **Exploration & Key Figures (`playwright-results.json` × `capabilities.yaml` Analysis)**:
  - Total capabilities in `docs/product/capabilities.yaml`: **`65`** (`3` `kind: foundation` + `62` `kind: feature`).
  - `3` `kind: foundation` capabilities keep `verification: runtime`: `CAP-006`, `CAP-100`, `CAP-202`.
  - `11` `kind: feature` capabilities have **100%** of their E2E specs green in `playwright-results.json`: `CAP-004`, `CAP-005`, `CAP-042`, `CAP-060`, `CAP-061`, `CAP-062`, `CAP-065`, `CAP-083`, `CAP-090`, `CAP-091`, `CAP-160`.
  - `51` `kind: feature` capabilities reference at least one failing/timed-out E2E spec (`load_failed_e2e_specs`) and must honestly switch to `verification: failed_e2e` with `e2e_remediation_ref: "epic-22"`.
- **Refactoring Opportunities & Emerging Technical Debt Mitigation**:
  - Group the `47` E2E failures, Sally's UX/UI findings (including on `PASSED` screens), and Winston's architectural defects into a canonical `REM-01..REM-NN` table structured into **4 ordered execution waves** (`Wave 0` through `Wave 3`) to directly prepare Epic 22 initialization in Story `21.9`.
  - No Python/TypeScript application code is modified in this audit and registry-truth story: zero additional debt introduced.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- Not applicable for Story `21.8` (no schema modifications; identified SQL persistence needs are inventoried under `REM-xx` for Epic 22).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- Not applicable for Story `21.8` (no application code changes; RAM/DBOS/Broker defects are tracked in `synthese-remediation-sally-winston-epic-21.md`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Not applicable for Story `21.8` (no endpoint changes; Composition Root, RBAC `403`, Broker `404`, and `422` schema defects are tracked in `REM-xx`).

### 2.4 User Interface, Registry & Documentation (`apps/web/`, `docs/`)
1. Author `docs/implementation-artifacts/e2e-campaign-epic-21/synthese-remediation-sally-winston-epic-21.md`:
   - Sally × Winston cross-dialogue, resolution of the `5` architectural & UX questions, ordering into `4` waves (`Wave 0` → `Wave 3`).
   - Exhaustive master table `REM-01`..`REM-NN` covering **100% of the `47` E2E failures/timeouts**, **100% of Sally's UX/UI findings** (`FAILED`/`TIMEDOUT` and `PASSED` screens), and **100% of Winston's architectural defects**, with for each row: `ID`, `Severity`, `Epic 22 Wave`, `Title & Root Cause`, `Associated E2E Specs & PNG Captures`, `Impacted PG18 Tables / API Routes / UI Components`, `CAP-* & UJ-*`, `Concrete Fix Action`.
2. Update `docs/product/capabilities.yaml`:
   - Keep `verification: runtime` on the `3` `foundation` capabilities (`CAP-006`, `CAP-100`, `CAP-202`).
   - Keep/set `verification: runtime` and `verified_at: "2026-11-18"` (without `e2e_remediation_ref`) on the `11` `feature` capabilities whose E2E specs are all green.
   - Set `verification: failed_e2e` and `e2e_remediation_ref: "epic-22"` on the `51` `feature` capabilities impacted by at least one failing spec.
3. Synchronize the catalog (`pnpm site:sync && pnpm site:check`), run registry tests, complete Section 3, and close Story `21.8` in `tech-lead-reports/README.md` and `sprint-status.yaml`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`pytest`)**: `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py` — validation of strict alignment `capabilities.yaml` ↔ `playwright-results.json` ↔ `prd.md`.
- **Layer 3 / Registry & Showcase Consistency**: `pnpm site:sync && pnpm site:check` — `0`-error verification across the `65` capabilities, `20/20` UJs, SPA routes, and FastAPI routers, plus synchronization of `orciaSiteManifest.ts` / `docs/site-catalog/index.html`.
- **Layer 5 (E2E)**: Direct use of `playwright-results.json` (`110` cases, `24` specs) as truth evidence for `capabilities.yaml`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature (Created / Modified / Refactored) | Concise Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/e2e-campaign-epic-21/synthese-remediation-sally-winston-epic-21.md` | Created | Synthesis of the Sally × Winston cross-dialogue, ordering into `4` waves (`Wave 0` → `Wave 3`), and exhaustive master table `REM-01`..`REM-34` covering `47/47` E2E failures, `49` Sally PNG captures (including `PASSED` screens), and Winston's findings. |
| `docs/product/capabilities.yaml` | Modified | Honest `verification` update from `playwright-results.json` (`load_failed_e2e_specs`): `3` `foundation` + `11` `feature` in `runtime` (`verified_at: "2026-11-18"`), `51` `feature` in `failed_e2e` (`e2e_remediation_ref: "epic-22"`). |
| `docs/implementation-artifacts/tech-lead-reports/21-8-campagne-e2e-captures-bilan-et-analyse-croisee-sally-winston-tech-lead-report.md` | Created | Permanent Tech Lead report for Story `21.8` (Sections 1, 2, and 3). |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Registered `Story 21.8` in the index (`171` reports). |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Closed `21-8-campagne-e2e-integrale-captures-bilan-audit-sally-winston-et-capabilities: done` and updated `last_updated: 11-18-2026 11:00`. |
| `apps/web/src/generated/orciaSiteManifest.ts` | Regenerated (`pnpm site:sync`) | Synchronized manifest (`verifiedCapabilitiesCount: 14`, `techLeadReportsCount: 171`). |
| `docs/site-catalog/index.html` & `dist/orcia-site/index.html` | Regenerated (`pnpm site:sync`) | Synchronized standalone static showcase site. |

### 3.2 Quantitative Results, Metrics & Quality
- **Epic 21 E2E Campaign (`playwright-results.json` & `manifest.jsonl`)**:
  - `110` scenarios scheduled across `24` specs (`10` specs `100%` green / `14` specs with `>= 1` failure or timeout): **`47` `passed`**, **`36` `failed`**, **`11` `timedOut`**, **`16` `skipped`** (viewport guards), `0` `flaky`.
  - `110 / 110` PNG captures archived (`0` files `> 450 KB`).
- **Final `docs/product/capabilities.yaml` breakdown (`65` capabilities)**:
  - `3` `kind: foundation` kept at `verification: runtime` (`CAP-006`, `CAP-100`, `CAP-202`).
  - `11` `kind: feature` at `verification: runtime` (`verified_at: "2026-11-18"`): `CAP-004`, `CAP-005`, `CAP-042`, `CAP-060`, `CAP-061`, `CAP-062`, `CAP-065`, `CAP-083`, `CAP-090`, `CAP-091`, `CAP-160`.
  - `51` `kind: feature` at `verification: failed_e2e` (`e2e_remediation_ref: "epic-22"`): `CAP-001`, `CAP-002`, `CAP-003`, `CAP-010`, `CAP-011`, `CAP-020`, `CAP-021`, `CAP-022`, `CAP-023`, `CAP-024`, `CAP-030`, `CAP-031`, `CAP-032`, `CAP-033`, `CAP-040`, `CAP-041`, `CAP-043`, `CAP-050`, `CAP-051`, `CAP-052`, `CAP-053`, `CAP-054`, `CAP-055`, `CAP-056`, `CAP-057`, `CAP-058`, `CAP-063`, `CAP-064`, `CAP-066`, `CAP-067`, `CAP-068`, `CAP-069`, `CAP-070`, `CAP-071`, `CAP-072`, `CAP-073`, `CAP-074`, `CAP-075`, `CAP-076`, `CAP-080`, `CAP-081`, `CAP-082`, `CAP-084`, `CAP-092`, `CAP-140`, `CAP-150`, `CAP-180`, `CAP-190`, `CAP-200`, `CAP-201`, `CAP-203`.
- **Remediation synthesis (`REM-01` .. `REM-34`)**: `34` structured tracks across `4` waves (`Wave 0`: `7`, `Wave 1`: `9`, `Wave 2`: `7`, `Wave 3`: `11`).
- **Static Quality & Architecture**:
  - `pnpm site:sync && pnpm site:check`: `0` errors (`[capabilities] 65/65 capacités live référencent au moins un test (0 sans test) · E2E fonctionnels: 62/62 · UJ: 20/20. [site:check OK] Manifest (171 reports, 28 routes, 133 UI primitives) is in sync.`).
  - `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py`: **`22 passed in 0.88s`**.
  - `gitnexus:detect_changes({repo: "/home/romain/Documents/Projects/ORCIA", scope: "all"})`: `changed_count: 1` (`ORCIA_SITE_MANIFEST` in `apps/web/src/generated/orciaSiteManifest.ts`), `affected_count: 0`, `risk_level: "low"`.

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a — Registry & CI Gate Unit Tests (`pytest`)**: `22 passed in 0.88s` on `test_uj_e2e_coverage_gate.py` and `test_capabilities_registry.py` (`check_uj_e2e_coverage` verifies strict consistency with `playwright-results.json`).
- **Layer 3 — Showcase & Registry Consistency (`pnpm site:sync && pnpm site:check`)**: `0` errors across the `65` capabilities, `20/20` UJs, `28` SPA routes, and all FastAPI routers.
- **Layer 5 — Dual-Server Playwright E2E Campaign (`playwright-results.json`)**: Direct evidence base used to update `capabilities.yaml` (`14` `runtime` capabilities, `51` `failed_e2e`).
