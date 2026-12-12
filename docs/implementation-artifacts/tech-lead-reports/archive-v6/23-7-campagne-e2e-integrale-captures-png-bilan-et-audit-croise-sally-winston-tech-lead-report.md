# Story 23.7 — Full Epic 23 Desktop Playwright E2E Campaign (`--project=desktop-cockpit`), Final-State PNG Captures (`55/55`), Exhaustive Summary & Sally × Winston Cross-Audit

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-20 (initialized 2026-11-19)
- **Story / Sprint Key**: `23-7-campagne-e2e-integrale-captures-png-bilan-et-audit-croise-sally-winston` (`Epic 23` — Wave 3 / Frozen Desktop Full Campaign & Cross-Audit)
- **Capability(ies)**: Real Desktop runtime verification of `36 / 62` `feature` capabilities (+ `3 / 3` `foundation` = `39` `runtime`) and honest retention in `failed_e2e` of `26` capabilities (`25` tied to the `6` failing Desktop specs + `CAP-042` Mobile Companion kept `failed_e2e` toward `ACTION_ITEM-23.6`) in `docs/product/capabilities.yaml` — classification: `hygiene`
- **Author / Context**: `23.0-impl` (Step 0 Epic 23 initialization), updated `23.6a-doc-init` (2026-11-19 — Epic 22 RCA Desktop rescoping), closed `23.7-impl` (2026-11-20). Execution without application code edits of the full **`--project=desktop-cockpit`** Playwright E2E campaign (`1440×900`, `24` specs / `55` Desktop scenarios of which `52` executed and `3` `mobile-only` skipped) on the frozen `dd2d382` state post-`23.1`..`23.5` + `23.6a` (`--retries=0 --max-failures=0 --timeout=35000`, `0` `ORCIA_E2E_SEED_FIXTURES`), archiving of `58` PNG captures (`55` final states + `3` milestones) in `docs/implementation-artifacts/e2e-campaign-epic-23/`, authoring of the exhaustive summary `bilan-execution-tests-e2e-epic-23.md`, **Sally (UX) × Winston (Architecture)** cross-audit (`Case B -> Epic 24`), `PLAYWRIGHT_RESULTS_PATH` switch in `infra/scripts/uj_e2e_coverage.py`, and honest update of `docs/product/capabilities.yaml` (`CAP-042` kept `failed_e2e` toward `ACTION_ITEM-23.6`, `AD-17`, `NFR-TEST-1`, `GEMINI.md` §5).
- **Associated Commits**: `dd2d382` (frozen post-`Story 23.6a` state executed in campaign) + atomic `Story 23.7` closure commit on `feat/epic-23-remediation-pg18-sse-direction-c`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Strict Separation Between Anti-Goodhart Hardening (`23.6a`), Frozen Desktop Campaign & Cross-Audit (`23.7`), and Closure / Potential Epic 24 (`23.8`)**:
  - Following Stories `23.1`..`23.5` and `Story 23.6a` (prerequisite **`100 %` green across all 5 `AD-17` layers** + **Mandatory Desktop Canary Chain** + **Desktop V0 Reconnaissance Run**), `Story 23.6` and the Mobile Companion scope (`--project=mobile-companion`, `390×844`, `CAP-042`) were deferred to **`ACTION_ITEM-23.6`**.
  - A **frozen full Desktop campaign (`--project=desktop-cockpit`, `1440×900`, `24` specs / `55` Desktop scenarios) must now be executed without any application code edits** against the real stack (`PostgreSQL 18 + pgvector`, `Redis 7.4`, Alembic `head`, FastAPI + `DeterministicCassetteLLM` `$0`, Vite SPA), directing outputs to the fresh **`docs/implementation-artifacts/e2e-campaign-epic-23/`** directory so `e2e-campaign-epic-21/` and `e2e-campaign-epic-22/` remain completely preserved.
- **Truthfulness Requirement Without Masking or Desktop Blind Spots**:
  - Zero `test.skip` or `test.fixme` intended to hide a failure (only the `3` planned `mobile-only` skips in `05`, `12-finops`, and `13-epic-7` under `--project=desktop-cockpit` remain allowed, yielding **`52` executed scenarios + `3` skipped = `55` Desktop scenarios**).
  - Final-state PNG captures (`55/55` Desktop) must cover **100 % of Desktop scenarios (both passes and failures)**, accompanied by `manifest.jsonl` (`55` entries) and `playwright-results.json`, with every file strictly respecting the `< 450 KB` (`460,800` bytes) `pre-commit` hook limit.
  - **Sally's visual audit (Direction C UX/UI)** and **Winston's architectural audit (`AD-1`..`AD-24`)** inspect Desktop captures (`1440×900`) across `00`–`21` + `shell.spec.ts` to verify zero `P0`/`P1` gaps.
  - `docs/product/capabilities.yaml` promotes to `verification: runtime` the Desktop capabilities proven at `100 %`; **`CAP-042` (Mobile Companion `390×844`) honestly remains in `verification: failed_e2e` with `e2e_remediation_ref: "ACTION_ITEM-23.6"`**, and any other failing capability remains `failed_e2e`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis & Direct Inspection (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - The MCP `gitnexus_context` / `gitnexus_impact` probe on `load_failed_e2e_specs` (`infra/scripts/uj_e2e_coverage.py`), `check_uj_e2e_coverage` (`infra/scripts/uj_e2e_coverage.py`), and `captureFinalState` (`apps/web/e2e/support/e2eCaptureFixture.ts`) confirms these non-application CI/E2E tooling scripts are not indexed as callable symbols in the GitNexus graph. Impact analysis was therefore completed by direct file inspection:
    - `docs/implementation-artifacts/tech-lead-reports/23-6a-durcissement-anti-goodhart-gardes-openapi-ast-geometrie-et-reset-pg18-tech-lead-report.md`: defines the `23.1`..`23.5` + `23.6a` `100 %` green preconditions across all 5 `AD-17` layers and the Desktop V0 Reconnaissance Run before launching the frozen campaign.
    - `apps/web/e2e/support/e2eCaptureFixture.ts` (`L8-16`, `L80-112`): driven by `ORCIA_E2E_CAMPAIGN_DIR=docs/implementation-artifacts/e2e-campaign-epic-23`; captures `fullPage: true` then falls back to `fullPage: false` if size exceeds `MAX_SCREENSHOT_BYTES` (`440 * 1024`), guaranteeing `< 450 KB` per PNG capture.
    - `infra/scripts/uj_e2e_coverage.py` (`L14-29`, `L112-261`): reads `PLAYWRIGHT_RESULTS_PATH` (currently `docs/implementation-artifacts/e2e-campaign-epic-22/playwright-results.json`, overridable via `ORCIA_PLAYWRIGHT_RESULTS_PATH`) and blocks `pnpm site:check` if a `verification: runtime` capability points to a failing E2E spec in `playwright-results.json`.
    - `docs/implementation-artifacts/tech-lead-reports/22-9-campagne-e2e-integrale-captures-png-bilan-et-audit-croise-sally-winston-tech-lead-report.md`: reference model for deliverables and audit methodology.
- **File Size Constraints & Separation of Roles**:
  - Zero application business code edits in `Story 23.7` (only `PLAYWRIGHT_RESULTS_PATH` in `infra/scripts/uj_e2e_coverage.py`, `docs/product/capabilities.yaml`, and artifacts regenerated by `pnpm site:sync` are updated alongside campaign deliverables).
  - Any residual failure or `P0`/`P1` gap identified during `23.7` is logged in `synthese-remediation-sally-winston-epic-23.md` for handling in `Story 23.8` (`52/52` Desktop PASS and `0` `P0`/`P1` gaps $\rightarrow$ direct closure of Epic 23 without creating an artificial empty Epic 24).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No Alembic migration in `Story 23.7`. Before launching the Desktop E2E campaign, the isolated `orcia_e2e` database is brought to `alembic upgrade head` and reset to Day 0 state (`0` users) by the `resetDay0()` harness.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No business code changes in `Story 23.7` (campaign frozen on the state stabilized in `Stories 23.1`–`23.5` + `23.6a`). Any `AD-1`..`AD-24` anomaly, PG18 SQL divergence, or latency observed during the campaign is logged in `notes-audit-winston-architecture.md` and `synthese-remediation-sally-winston-epic-23.md`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No endpoint or OpenAPI schema changes in `Story 23.7`. Any unexpected `4xx`/`5xx` statuses or contract discrepancies observed during the Playwright run are documented in `bilan-execution-tests-e2e-epic-23.md` and `notes-audit-winston-architecture.md`.

### 2.4 Desktop E2E Campaign Deliverables, Cross-Audit & Registry (`docs/`, `infra/scripts/`)
1. **Frozen Full Desktop Playwright Run (`ORCIA_E2E_CAMPAIGN_DIR=docs/implementation-artifacts/e2e-campaign-epic-23`)**:
   - Target command: `CI=1 ORCIA_E2E_CAMPAIGN_DIR=docs/implementation-artifacts/e2e-campaign-epic-23 PLAYWRIGHT_JSON_OUTPUT_NAME=docs/implementation-artifacts/e2e-campaign-epic-23/playwright-results.json timeout --kill-after=30s 2400s pnpm --filter @orcia/web exec playwright test --project=desktop-cockpit --retries=0 --max-failures=0 --timeout=35000 --reporter=list,json`.
   - Archiving `playwright-results.json`, `manifest.jsonl` (`55` Desktop entries), and `55/55` PNG screenshots under `docs/implementation-artifacts/e2e-campaign-epic-23/screenshots/**/*.png` (all files `< 450 KB`).
2. **Factual Summary & Sally × Winston Cross-Audit**:
   - `docs/implementation-artifacts/e2e-campaign-epic-23/bilan-execution-tests-e2e-epic-23.md`: exact Desktop tally (expected `52` passed, `0` failed, `0` timedOut, `3` `mobile-only` skipped), Epic 22 → Epic 23 comparison, `CAP ↔ UJ ↔ Spec ↔ F5/SQL` matrix, and links to screenshots.
   - `docs/implementation-artifacts/e2e-campaign-epic-23/notes-audit-sally-ux.md`: exhaustive visual inspection of Desktop screenshots (`1440×900`) across screens `00`–`21` + `shell.spec.ts` (Direction C, WCAG AA contrast, sobriety, FR language).
   - `docs/implementation-artifacts/e2e-campaign-epic-23/notes-audit-winston-architecture.md`: architectural audit (`AD-1`..`AD-24`, PG18 persistence, SSE streams, latencies).
   - `docs/implementation-artifacts/e2e-campaign-epic-23/synthese-remediation-sally-winston-epic-23.md`: prioritized synthesis table (`P0`..`P3`) or confirmation of `0` `P0`/`P1` gaps (Mobile Companion `CAP-042` traced to `ACTION_ITEM-23.6`).
3. **Registry & Showcase Truth**:
   - Switch `PLAYWRIGHT_RESULTS_PATH` in `infra/scripts/uj_e2e_coverage.py` to `docs/implementation-artifacts/e2e-campaign-epic-23/playwright-results.json`.
   - Honest update of `docs/product/capabilities.yaml` (`verification: runtime` + `verified_at` for each Desktop capability whose specs are `100 %` green; **`CAP-042` kept in `verification: failed_e2e` with `e2e_remediation_ref: "ACTION_ITEM-23.6"`**; any other failing capability kept `failed_e2e`).
   - Run `pnpm site:sync && pnpm site:check` (`0` errors).

### 2.5 Impact Analysis on the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Blocking prerequisite**: `23.1`..`23.5` + `23.6a` `100 %` green across all 5 `AD-17` layers.
- **Layer 1a (`pytest`)**: `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py tests/unit/test_e2e_sql_coverage_audit.py` — strict consistency `capabilities.yaml` ↔ `playwright-results.json` ↔ `prd.md` ↔ `55/55` domain PG18 SQL assertions.
- **Layer 3 / Showcase**: `pnpm site:sync && pnpm site:check`, `.venv/bin/python scripts/check_implementation_docs.py` — `0` errors across the `65` capabilities, `20/20` UJs, and the Tech Lead Reports registry.
- **Layer 5 (Playwright E2E Desktop `--project=desktop-cockpit`)**: full execution of the `55` Desktop scenarios (`24` specs `1440×900`: `52` executed + `3` `mobile-only` skipped) on real PG18 + Redis 7.4 stack without `ORCIA_E2E_SEED_FIXTURES` or retries.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/e2e-campaign-epic-23/playwright-results.json`, `manifest.jsonl`, `screenshots/**/*.png` | Creation | Raw artifacts from the frozen `--project=desktop-cockpit` campaign on `dd2d382` (`55` `manifest.jsonl` entries, `58` PNG captures including `55` final states and `3` `milestone-*.png` milestones, `64` total files all `< 450 KB`). |
| `docs/implementation-artifacts/e2e-campaign-epic-23/{bilan-execution-tests-e2e-epic-23,notes-audit-sally-ux,notes-audit-winston-architecture,synthese-remediation-sally-winston-epic-23}.md` | Creation | Factual summary of the `55` scenarios (`18` specs `100 % PASS`, `6` failing/timed-out specs), Sally visual audit (`58/58` PNGs, `17` `UX23-*` findings), Winston diagnostic (`12` `ARCH24-*`), and cross-synthesis (`12` `REM24-*` across `3` waves, verdict `Case B -> Epic 24`). |
| `infra/scripts/uj_e2e_coverage.py` | Modification | Switched `PLAYWRIGHT_RESULTS_PATH` to `docs/implementation-artifacts/e2e-campaign-epic-23/playwright-results.json`. |
| `docs/product/capabilities.yaml` | Modification | Honest promotion to `verification: runtime` (`verified_at: "2026-11-20"`) of the `36` `100 % PASS` Desktop `feature` capabilities (+ `3` `foundation` = `39` `runtime`); kept `25` capabilities tied to the `6` failing specs (`06`, `07`, `17`, `18`, `19`, `20`) in `verification: failed_e2e` toward `23-8-rapports-tech-lead-plan-correction-global-et-initialisation-epic-24` and `CAP-042` toward `ACTION_ITEM-23.6` (`26` `failed_e2e`). |
| `tests/unit/test_epic22_to_epic23_traceability.py` | Modification | Strengthened post-`23.7` (`done`) assertions: presence and `< 450 KB` integrity of `e2e-campaign-epic-23/`, `CAP-042 -> ACTION_ITEM-23.6`, prohibition on promoting failing capabilities, and exact count `39 runtime / 26 failed_e2e`. |
| `docs/implementation-artifacts/sprint-status.yaml`, `docs/implementation-artifacts/tech-lead-reports/{23-7-...,README}.md` | Modification | Transitioned `23-7-campagne-e2e-integrale-captures-png-bilan-et-audit-croise-sally-winston: done`, wrote Section 3, and updated the Tech Lead index. |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html` | Regeneration (`pnpm site:sync`) | Synchronized the product showcase (`65` capabilities, `39` verified `runtime`, `193` Tech Lead reports, `0` raw hex). |

### 3.2 Metrics, Quantitative Results & Quality
- **Frozen Desktop E2E Campaign (`--project=desktop-cockpit`, `dd2d382`, without `ORCIA_E2E_SEED_FIXTURES`, `--retries=0 --max-failures=0 --timeout=35000`, duration `771,175.85 ms` = `12.85 min`)**:
  - **`44 passed / 7 failed / 1 timedOut / 3 skipped / 0 flaky`** across `55` planned scenarios (`24` specs: **`18` `100 % PASS`**, **`6` with ≥ 1 failure/timeout** `06`, `07`, `17`, `18`, `19`, `20`; pass rate **`84.6 %`** `44 / 52`, gain of **`+37` PASS scenarios** vs `7 / 53` in Epic 22).
  - **`58` PNGs `< 450 KB`** (`55` `manifest.jsonl` final states + `3` `milestone-*.png` milestone captures, largest capture `276,950` bytes; all `64` files under `e2e-campaign-epic-23/` `< 450 KB`).
- **Sally × Winston Cross-Audit (`e2e-campaign-epic-23/`)**:
  - **`17` `UX23-*` findings** (`UX23-01`..`UX23-17`: `1 P0`, `9 P1`, `5 P2`, `2 P3`);
  - **`12` `ARCH24-*` diagnostics** (`ARCH24-01`..`ARCH24-12`);
  - **`12` consolidated `REM24-*` workstreams** (`REM24-01`..`REM24-12` split across `3` waves);
  - **Epic 23 Exit Gate Verdict**: **`Case B -> Epic 24`** (`Stories 24.1`..`24.7` to be initialized and planned in `Story 23.8`).
- **Registry `docs/product/capabilities.yaml` (`65` `live` capabilities)**:
  - **`39` `verification: runtime`** (`36` `feature` Desktop `100 % PASS` verified on `2026-11-20` + `3` `foundation` `CAP-006`, `CAP-100`, `CAP-202`);
  - **`26` `verification: failed_e2e`** (`25` `feature` tied to the `6` failing specs toward `23-8-rapports-tech-lead-plan-correction-global-et-initialisation-epic-24` + `CAP-042` Mobile Companion kept toward `ACTION_ITEM-23.6`).

### 3.3 Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- `pnpm site:sync && pnpm site:check`: **OK** (`0` errors; `65/65` live capabilities with tests, `62/62` functional E2E, `20/20` UJs, `39` `runtime`, `193` reports, `28` routes, `136` UI primitives).
- `.venv/bin/python scripts/check_implementation_docs.py`: **OK** (`193/193` Tech Lead reports compliant and indexed in `README.md`).
- `.venv/bin/ruff check infra/scripts tests/unit/` & `.venv/bin/ruff format --check infra/scripts tests/unit/`: **OK** (`0` errors, `156` compliant files).
- `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py tests/unit/test_e2e_sql_coverage_audit.py tests/unit/test_epic22_to_epic23_traceability.py tests/unit/test_site_catalog_sync.py -q`: **`34 passed`** (`0` failures, `0` skips).
- `pre-commit` file size check on `docs/implementation-artifacts/e2e-campaign-epic-23/`: `64 / 64` files strictly `< 450 KB` (`0` violations); `docs/implementation-artifacts/e2e-campaign-epic-21/` and `e2e-campaign-epic-22/` untouched.
