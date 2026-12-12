# Story 22.9 — Full PostgreSQL 18 Truth E2E Campaign, Final PNG Captures (Passes & Failures), Summary Report & Sally × Winston Cross-Audit

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-19
- **Story / Sprint Key**: `22-9-campagne-e2e-integrale-captures-png-bilan-et-audit-croise-sally-winston` (`Epic 22` — Wave 4 / Full Campaign & Cross-Audit)
- **Capability(ies)**: Real runtime verification of `100 %` of the `65` capabilities (`62` `feature` + `3` `foundation`, `CAP-001`..`CAP-203`) in `docs/product/capabilities.yaml` — classification: `hygiene`
- **Author / Context**: `22.0-init` → `22.9-impl` — Execution of the full Playwright campaign post-Epic 22 remediation (`22.1`..`22.8` + `22.8a`) without retries or window-dressing (`--retries=0 --max-failures=0 --timeout=35000`) and with `ORCIA_E2E_SEED_FIXTURES` purge + PG18 cold reload (`reloadColdFromPg`), archiving PNG captures in `docs/implementation-artifacts/e2e-campaign-epic-22/`, drafting the factual summary report, **Sally (UX) × Winston (Architecture)** cross-audit (`REM23-01`..`REM23-13`), and honest update of `docs/product/capabilities.yaml` (`AD-17`, `NFR-TEST-1`, `GEMINI.md` §5).
- **Associated Commits**: `feat/epic-22-remediation-pg18-direction-c` (campaign executed on `a1bb059`, closed by the `Story 22.9` commit)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Clean separation between CI tooling (`22.8`), Fail-Closed & CI sanitization (`22.8a`), and campaign execution / audit (`22.9`)**:
  - Upon completion of Stories `22.8` and `22.8a`, the `5` initial CI guards + the `4` anti-false-positive locks (`data-testid` sync, `typedApiRequest.ts`, `ORCIA_E2E_SEED_FIXTURES` purge + `reloadColdFromPg` via `/api/v1/_e2e/evict-memory-caches`, `<RouterProvider>` rewrite of `zero-dead-buttons` + `[role="alert"]` probe) are active, `vitest.setup.ts` is sanitized *Fail-Closed* against `openapi.json`, the `create_app()` Composition Root is verified without `dependency_overrides` on real PG18, all `55` `test(...)` blocks (`110` Desktop `1440×900` and Mobile `390×844` scenarios) have effective PostgreSQL 18 `SELECT` assertions (`test_e2e_sql_coverage_audit.py`), and `apps/web/e2e/support/e2eCaptureFixture.ts` supports `ORCIA_E2E_CAMPAIGN_DIR`.
  - The **full campaign without retries or early abort** must now be run against the real stack (`PostgreSQL 18 + pgvector`, `Redis 7.4`, Alembic `head`, FastAPI + `$0` LLM cassette, Vite SPA) and direct all outputs to a fresh directory **`docs/implementation-artifacts/e2e-campaign-epic-22/`** so historical `e2e-campaign-epic-21/` evidence remains intact.
- **Absolute truth without window-dressing or blind spots**:
  - No `test.skip` or `test.fixme` intended to hide a failure may remain.
  - Final-state PNG captures must be produced for **100 % of executed scenarios (passes and failures alike)**, accompanied by `manifest.jsonl` and `playwright-results.json`.
  - **Sally's visual audit (UX/UI Direction C)** and **Winston's architectural audit (`AD-1..AD-24`)** must inspect not only any failures but also `PASSED` captures to detect any residual degradation or improvement opportunity.
  - `docs/product/capabilities.yaml` may only promote capabilities to `verification: runtime` if **100 % of associated specs succeeded**; any capability still impacted by a failure stays/moves honestly to `verification: failed_e2e`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **Impacted harness and registry components**:
  - `apps/web/e2e/support/e2eCaptureFixture.ts`: driven by `ORCIA_E2E_CAMPAIGN_DIR=docs/implementation-artifacts/e2e-campaign-epic-22` (writes `manifest.jsonl` and `screenshots/<spec>/<project>--<test>--<status>.png`).
  - `infra/scripts/uj_e2e_coverage.py` (`PLAYWRIGHT_RESULTS_PATH`, `load_failed_e2e_specs`, `check_uj_e2e_coverage`): verifies consistency between `playwright-results.json` and `docs/product/capabilities.yaml` during `pnpm site:check`.
  - `docs/implementation-artifacts/e2e-campaign-epic-21/*`: preserved intact as comparative baseline (`47 passed / 47 failed+timedOut` $\rightarrow$ Epic 22 summary).
- **File size & hygiene constraints**:
  - Zero application business code changes in `Story 22.9` (except updating `PLAYWRIGHT_RESULTS_PATH` in `uj_e2e_coverage.py` to point to `e2e-campaign-epic-22/playwright-results.json`, updating `capabilities.yaml`, and syncing the showcase).
  - Fixes for any failure or improvement discovered during `22.9` are planned and scoped in `Story 22.10` (`Epic 23`), with zero out-of-scope ad-hoc patching.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No Alembic migration in `Story 22.9`. Prior to launching the E2E campaign, the ephemeral `orcia_e2e` database is cleanly reset (`alembic upgrade head` + Day 0 state with `0` users).

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No business code modification in `Story 22.9`. Any `AD-1`..`AD-24` violations, RAM leaks, Outbox event inconsistencies, or SQL errors observed during the campaign are recorded in `notes-audit-winston-architecture.md` and `synthese-remediation-sally-winston-epic-22.md`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No endpoint modification in `Story 22.9`. The FastAPI server is launched with the real PG18/Redis configuration, and HTTP error logs/traces (`4xx`/`5xx`) are analyzed in `bilan-execution-tests-e2e-epic-22.md` and `notes-audit-winston-architecture.md`.

### 2.4 E2E Campaign Deliverables, Cross-Audit & Registry (`docs/`, `infra/scripts/`)
1. **Full Playwright Execution (`ORCIA_E2E_CAMPAIGN_DIR=docs/implementation-artifacts/e2e-campaign-epic-22`)**:
   - Run all `24` specs (`00..21` + `shell.spec.ts`) on `desktop-cockpit` (`1440×900`) and `mobile-companion` (`390×844`) with `--retries=0 --max-failures=0 --timeout=35000` and JSON reporter outputting to `docs/implementation-artifacts/e2e-campaign-epic-22/playwright-results.json`.
   - Archive `manifest.jsonl` (`110` entries) and all PNG captures under `docs/implementation-artifacts/e2e-campaign-epic-22/screenshots/**/*.png`.
2. **Factual Summary Report & Sally × Winston Cross-Audit**:
   - `docs/implementation-artifacts/e2e-campaign-epic-22/bilan-execution-tests-e2e-epic-22.md`: exact quantitative inventory (`passed`, `failed`, `timedOut`, `skipped`), comparison with Epic 21, `CAP ↔ UJ ↔ Spec ↔ UI/F5/SQL` matrix, root causes of any remaining failures, and links to captures.
   - `docs/implementation-artifacts/e2e-campaign-epic-22/notes-audit-sally-ux.md`: full visual review of Desktop and Mobile captures (Direction C, WCAG contrast, clutter, readability, FR language).
   - `docs/implementation-artifacts/e2e-campaign-epic-22/notes-audit-winston-architecture.md`: architectural review (`AD-1`..`AD-24`, PG18 SQL, latencies, API contract).
   - `docs/implementation-artifacts/e2e-campaign-epic-22/synthese-remediation-sally-winston-epic-22.md`: prioritized summary table (`P0`..`P3`) of all remaining failures and recommended improvements for Epic 23.
3. **Registry Truth & Showcase**:
   - Update `infra/scripts/uj_e2e_coverage.py` (`PLAYWRIGHT_RESULTS_PATH`) if needed to point to the Epic 22 campaign.
   - Honestly update `docs/product/capabilities.yaml` (`verification: runtime` for 100% green capabilities; `verification: failed_e2e` for any capability still failing).
   - Run `pnpm site:sync && pnpm site:check`.

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17`)
- **Layer 1a (`pytest`)**: `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py` — strict consistency validation of `capabilities.yaml` ↔ `playwright-results.json` ↔ `prd.md`.
- **Layer 3 / Showcase**: `pnpm site:sync && pnpm site:check` — `0` errors across all `65` capabilities, `20/20` UJs, SPA routes, and FastAPI routers.
- **Layer 5 (Playwright E2E)**: Full execution of all `110` scenarios (`24` specs) against the PG18 + Redis 7.4 stack without retries or window-dressing.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/e2e-campaign-epic-22/playwright-results.json` | Creation | Full Playwright JSON report (`24` specs, `110` scenarios: `7` passed, `90` failed, `0` timedOut, `13` skipped; `378 KB < 450 KB`). |
| `docs/implementation-artifacts/e2e-campaign-epic-22/manifest.jsonl` | Creation | Full index of all `110/110` scenarios and captures (`121 KB < 450 KB`). |
| `docs/implementation-artifacts/e2e-campaign-epic-22/screenshots/**/*.png` | Creation | `110/110` final-state PNG captures (`24` spec directories, `desktop-cockpit` `1440×900` + `mobile-companion` `390×844`, all `<= 218 KB < 450 KB`). |
| `docs/implementation-artifacts/e2e-campaign-epic-22/bilan-execution-tests-e2e-epic-22.md` | Creation | Exhaustive factual summary of the `110` scenarios, Epic 21 → Epic 22 delta (`#8`/`#9`/`#10` FAIL → PASS, then `resetDay0()` cascade `#11`–`#110`), and links to all `110` PNGs. |
| `docs/implementation-artifacts/e2e-campaign-epic-22/notes-audit-sally-ux.md` | Creation | Sally's Direction C / WCAG visual audit across `24` representative captures (`7/7` passed, `3/3` direct `401`s, `14` `beforeEach` cascade): `P0-UX-1`..`P3-UX-12`. |
| `docs/implementation-artifacts/e2e-campaign-epic-22/notes-audit-winston-architecture.md` | Creation | Winston's architectural diagnosis (`ARCH23-01`..`ARCH23-10`), Sally × Winston cross-dialogue, and 3-wave Epic 23 scheduling (`23.1`..`23.6`). |
| `docs/implementation-artifacts/e2e-campaign-epic-22/synthese-remediation-sally-winston-epic-22.md` | Creation | Master Exhaustive Table `REM23-01`..`REM23-13` covering `100 %` of the `90` E2E failures, `12/12` Sally findings, and `10/10` Winston findings. |
| `infra/scripts/uj_e2e_coverage.py` | Modification | Switched default `PLAYWRIGHT_RESULTS_PATH` to `docs/implementation-artifacts/e2e-campaign-epic-22/playwright-results.json`. |
| `docs/product/capabilities.yaml` | Modification | Honest update (`0` window-dressing): `3` `foundation` (`CAP-006`, `CAP-100`, `CAP-202`) at `runtime` (`verified_at: "2026-11-19"`); `62` `feature` (`CAP-001`..`CAP-203`) at `failed_e2e` temporarily pointing to `22-10-rapports-tech-lead-plan-correction-global-et-initialisation-epic-23`. |
| `apps/web/src/generated/orciaSiteManifest.ts` & `docs/site-catalog/index.html` | Regeneration (`pnpm site:sync`) | Synchronized `/showcase` and standalone static site after `capabilities.yaml` update. |
| `docs/implementation-artifacts/sprint-status.yaml` & `docs/implementation-artifacts/tech-lead-reports/README.md` | Modification | Transitioned `22-9-*` to `done` and final indexing of Story `22.9` report. |

### 3.2 Quantitative Results, Metrics & Quality
- **Epic 22 E2E Campaign (`playwright-results.json` & `manifest.jsonl`, `--retries=0 --max-failures=0 --timeout=35000`)**:
  - **Total**: `110` scheduled scenarios across `24` specs (`55` `desktop-cockpit` + `55` `mobile-companion`), total duration **`432,047 ms`** (**`7.20 min`**).
  - **Verdicts**: **`7` `passed`** (`desktop-cockpit`: `#1`, `#2`, `#5`, `#6`, `#8`, `#9`, `#10`), **`90` `failed`** (`46` desktop + `44` mobile), **`0` `timedOut`**, **`13` `skipped`** (expected viewport guards: `2` desktop + `11` mobile), pass rate **`7.2 %`** (`7 / 97` executed).
  - **Positive delta vs Epic 21**: Epic 22 fixes turned **3 PG18 failures into real passes** (`#8` and `#9` `assistant_folders`, `#10` `human_anchor_signatures` + `step_executions` + `blackboard_snapshots`).
  - **Root causes of the `90` failures**:
    - **`3` direct `HTTP 401` failures**: `00-stack-smoke` #3/#4 (anonymous Day 0 calls on *fail-closed* `ORCIA_ENV="e2e"`) and `02-assistant` #7 (`streamAssistantTurnSse` omitting `Authorization: Bearer`).
    - **`87` cascading failures (`#11`–`#110` excluding skips)**: because pass `#10` wrote to `step_executions` and `blackboard_snapshots`, `09_reset_db_first_boot.py` failed from `#11` onward in `beforeEach` (`RestrictViolationError` on `blackboard_snapshots_step_execution_id_fkey` FK), blocking specs `04`–`21`, `shell.spec.ts`, and **`100 %` (`0 / 55`) of the `mobile-companion` project**.
- **PNG Captures (`110 / 110`)**:
  - `110 / 110` PNG files archived in `docs/implementation-artifacts/e2e-campaign-epic-22/screenshots/<spec>/<project>--<test>--<status>.png` (`0` missing, max size `218 KB < 450 KB`; `0` files `> 450 KB` in `e2e-campaign-epic-22/`).
  - Visual coverage inspected by Sally (`24` captures): `7/7` `passed` + `3/3` direct `401`s + `14` `beforeEach` (`/login`) captures.
- **Sally × Winston Cross-Synthesis (`synthese-remediation-sally-winston-epic-22.md`)**:
  - **`13` remediation streams (`REM23-01`..`REM23-13`)** distributed across **3 waves** (`Wave 0`: `REM23-01`..`REM23-04`; `Wave 1`: `REM23-05`..`REM23-12`; `Wave 2`: `REM23-13`), covering `100 %` of the `90` E2E failures, `12/12` Sally items (`P0-UX-1`..`P3-UX-12`), and `10/10` Winston items (`ARCH23-01`..`ARCH23-10`).
- **Exact State of `docs/product/capabilities.yaml` (`65` capabilities)**:
  - **`3` `foundation` at `verification: runtime`** (`verified_at: "2026-11-19"`): `CAP-006`, `CAP-100`, `CAP-202`.
  - **`62` `feature` at `verification: failed_e2e`** (`e2e_remediation_ref: "22-10-rapports-tech-lead-plan-correction-global-et-initialisation-epic-23"`), as all `24` E2E specs had at least one failure in `e2e-campaign-epic-22/playwright-results.json` (including the `11` previously `runtime` capabilities honestly downgraded following the `mobile-companion` / `401` / cascade failures).

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a (`pytest` registry & traceability)**: `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py tests/unit/test_epic21_to_epic22_traceability.py -q` → **`27 passed` (`100 %`)**.
- **Python Quality & Documentation**:
  - `.venv/bin/ruff check infra/scripts/uj_e2e_coverage.py` & `.venv/bin/ruff format --check infra/scripts/uj_e2e_coverage.py` → **`0` errors**.
  - `MYPYPATH=infra/scripts .venv/bin/mypy --strict infra/scripts/uj_e2e_coverage.py` → **Success: no issues found**.
  - `.venv/bin/python scripts/check_implementation_docs.py` → **`0` errors**.
  - `find docs/implementation-artifacts/e2e-campaign-epic-22 -type f -size +450k` → **no files `> 450 KB`**.
- **Showcase Sync & `CAP ↔ UJ ↔ E2E` Lock**: `pnpm site:sync && pnpm site:check` → **`0` errors** (`65/65` valid capabilities, `20/20` covered UJs, `0` unverified runtime).
- **Layer 5 (Playwright E2E PG18 + Redis 7.4 without `ORCIA_E2E_SEED_FIXTURES`)**: full campaign `24` specs / `110` scenarios archived in `docs/implementation-artifacts/e2e-campaign-epic-22/` (`7` passed, `90` failed, `0` timedOut, `13` skipped). Follow-up planned in `Story 22.10` for full `Epic 23` initialization.
