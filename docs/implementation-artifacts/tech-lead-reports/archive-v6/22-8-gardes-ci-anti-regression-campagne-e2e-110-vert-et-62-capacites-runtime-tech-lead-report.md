# Story 22.8 — Activation of the 5 Anti-Regression CI Guards, `100 %` PG18 SQL Assertion Coverage Across `55` E2E `test(...)` Blocks, `ORCIA_E2E_CAMPAIGN_DIR` Configuration & `< 35s` Budget

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `22-8-gardes-ci-anti-regression-campagne-e2e-110-vert-et-62-capacites-runtime` (`Epic 22` — Wave 3 / Technical Closure & Guards) *(sprint key retained for traceability with `capabilities.yaml` and `test_epic21_to_epic22_traceability.py`; Fail-Closed sanitization of `vitest.setup.ts`, override-free Composition Root test, and full GitHub Actions CI are carried by intercalary Story `22.8a`, the full E2E campaign + PNG captures + Sally × Winston cross-audit + `capabilities.yaml` update by `Story 22.9`, and Tech Lead reports + Epic 23 initialization by `Story 22.10`)*
- **Capability(ies)**: `CAP-100` (cross-cutting CI hygiene, anti-false-positive E2E/Vitest locks, `ORCIA_E2E_SEED_FIXTURES` purge + PG18 cold reload and `100 %` E2E SQL coverage preparing `Story 22.8a` then `Story 22.9`) — classification: `hygiene`
- **Author / Context**: `bmad-architect-worker` (Story 21.9 initialization, recalibrated Story 22.0, enriched after Epic 21 RCA on 2026-11-18) — Resolves remediation streams **`REM-33`** and **`REM-34`** (`synthese-remediation-sally-winston-epic-21.md`, `notes-audit-winston-architecture.md` § 3.5, `2026-11-18-rca-epic-21-enrichissement-22-8-et-story-22-8a-tech-lead-report.md`). Covers `AD-17`, `NFR-TEST-1`, `NFR-PERF-1`, `NFR-A11Y-1`, `GEMINI.md` §5.
- **Associated Commits**: `Pending implementation (initialized on 575cf4a)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **E2E time budget on multi-step journeys (`REM-33`)**:
  - `14-auth` #2 (Desktop + Mobile) and `16-ai-models` #2 (Desktop) were hitting the `35 000 ms` ceiling primarily due to Zone 4 obstructing `UserSettingsModalDialog` and cumulative wait sequences. After `REM-03` (`22-2`), journeys must be re-measured and optimized under `< 35 s` with comfortable margin (`< 20 s` target).
- **Missing 5 automated anti-regression guards (`REM-34`)**:
  - The Epic 21 audit showed that several major defects (falsely green `PASSED`) slipped past the existing CI:
    1. Technical jargon leaks in `i18n` dictionaries, `_contextualHelpSections.ts`, and `docs/help/`.
    2. Toxic mounting of hidden panels via `style={{ display: "none" }}` (allowing `zero-dead-buttons` to stay green despite empty/duplicated screens).
    3. Usage of uncompiled Tailwind v4 classes (`tokens.css` without `@tailwindcss/vite`).
    4. Internal `[LAYER_5_*]` tag leaks in UI schemas/streams and retention of the `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` flag.
    5. Mobile overflows masked by `overflow-x: hidden` on `html/body` (false positives `scrollWidth <= innerWidth` on `05-mobile-companion` and `12-finops`) and Zone 4 overlapping modals.
- **Generalization of PostgreSQL 18 SQL assertions to `100 %` of the `55` E2E `test(...)` blocks & Campaign Configuration (`Story 22.8`)**:
  - Some legacy E2E specs did not yet verify via PostgreSQL 18 `SELECT` (`queryPgCount`/`queryPgRows`) that persisted state exists in the database. Story `22.8` completes PG18 assertions across **100 % of the `55` `test(...)` blocks (`110` Desktop + Mobile scenarios)** and enforces this requirement via a static test `tests/unit/test_e2e_sql_coverage_audit.py`.
  - `apps/web/e2e/support/e2eCaptureFixture.ts` is parameterized via `ORCIA_E2E_CAMPAIGN_DIR` (targeting `docs/implementation-artifacts/e2e-campaign-epic-22` without overwriting historical `e2e-campaign-epic-21` evidence).
- **Clear separation `22.8` → `22.8a` → `22.9` → `22.10`**:
  - **`Story 22.8`**: activation of the `5` initial CI guards + **`4` anti-false-positive locks** (`data-testid` E2E↔UI sync, OpenAPI-typed Playwright helper, `ORCIA_E2E_SEED_FIXTURES="1"` purge + PG18 cold reload `reloadColdFromPg` via `/api/v1/_e2e/evict-memory-caches`, `<RouterProvider>` rewrite of `zero-dead-buttons` + `[role="alert"]` probe + Direction C / WCAG AA), `100 %` PG18 SQL assertion coverage across all `55` E2E `test(...)` blocks + `test_e2e_sql_coverage_audit.py`, `ORCIA_E2E_CAMPAIGN_DIR` parameterization, and `< 35 s` optimization.
  - **`Story 22.8a` (intercalary)**: *Fail-Closed* sanitization of `apps/web/src/__tests__/vitest.setup.ts` (`< 350` L, validation against `openapi.json`, removal of `return jsonResponse({})`), elimination of residual RAM fallbacks + `create_app()` Composition Root test without `dependency_overrides` or `app.state.*` injection, and full `5`-layer GitHub Actions CI pipeline (`AD-17`).
  - **`Story 22.9`**: full execution of the Playwright E2E campaign (`110` scenarios), PNG archiving (`e2e-campaign-epic-22`), summary report, **Sally × Winston** cross-audit, and honest update of `docs/product/capabilities.yaml`.
  - **`Story 22.10`**: individual Tech Lead reports (`23-1..23-N`), global remediation plan, and full initialization of **Epic 23**.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **Scope of the `5` CI Guards + E2E SQL Coverage Guard + `4` Anti-False-Positive Locks**:
  1. `apps/web/src/__tests__/anti-jargon-and-secrets-ui-audit.test.ts` (scans `i18n/locales/*.ts`, `_contextualHelpSections.ts`, `packages/ui/src/**`, `docs/help/**/*.md`, `packs/**/help/**/*.md`).
  2. `apps/web/src/__tests__/no-hidden-legacy-panels-audit.test.ts` (forbids `display: none` / `className="hidden"` on business panels + verifies every `role="dialog"` goes through `Portal`).
  3. `apps/web/src/__tests__/css-class-integrity-audit.test.ts` (verifies `@tailwindcss/vite` + `tokens.css` class consistency + Direction C tokens / WCAG AA contrast without hardcoded hex colors).
  4. `tests/unit/test_no_raw_enum_codes_in_ui_streams.py` (zero `[LAYER_5_*]` or raw codes in UI schema/stream fields + ban on `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` outside unit tests).
  5. `apps/web/e2e/support/layoutGeometryAssertions.ts` (Playwright geometry helper `rect.right <= window.innerWidth + 1` & `elementFromPoint` on open modals + text overflow / WCAG AA check).
  6. `tests/unit/test_e2e_sql_coverage_audit.py` (static audit ensuring `100 %` of the `55` `test(...)` blocks in `apps/web/e2e/*.spec.ts` include a PostgreSQL 18 SQL assertion via `dbAssertions.ts`).
  7. `apps/web/src/__tests__/e2e-testids-sync-audit.test.ts` (**Lock 1** — verifies `100 %` of `data-testid` queried in `apps/web/e2e/*.spec.ts` exist in `apps/web/src/` or `packages/ui/src/`).
  8. `apps/web/e2e/support/typedApiRequest.ts` + `apps/web/src/__tests__/e2e-openapi-helper-audit.test.ts` (**Lock 2** — Playwright helper typed via `@orcia/api-client` / OpenAPI `paths` and ban on raw untyped `page.request.post/put/patch` in `apps/web/e2e/*.spec.ts`).
  9. Complete purge of `ORCIA_E2E_SEED_FIXTURES="1"` in `apps/web/playwright.config.ts` / `apps/web/e2e/` + `reloadColdFromPg()` helper backed by `POST /api/v1/_e2e/evict-memory-caches` (`ORCIA_ENV == "e2e"` only) (**Lock 3** — proof of cold persistence in PG18 without RAM cache or pre-injected fixture).
  10. Anti-Goodhart rewrite of `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` (mounting via real `<RouterProvider>` instead of a neutral dummy) + `[role="alert"]` probe on HTTP `>= 400` responses in `apps/web/e2e/support/` (**Lock 4**).
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`) & Pre-Implementation Inventory**:
  - `gitnexus_query` (`ORCIA_E2E_SEED_FIXTURES e2eCaptureFixture build_api_env initialize_app_services`) and `gitnexus_context` (`list_inbox_notifications` in `apps/api/src/orcia_api/routers/inbox_and_leases.py:L135-170`): confirm that `inbox_and_leases.py` and `core_and_lifespan.py` are the only two application points injecting fake notifications/personas under `ORCIA_E2E_SEED_FIXTURES=1`, fed by `infra/scripts/e2e/e2e_stack_config.py:L76`.
  - `gitnexus_impact({target: "create_app", direction: "upstream"})`: `impactedCount: 235` (`CRITICAL`, `77` processes, `14` modules), requiring `create_app()` to remain lightweight, exposing the `_e2e` router as `APIRouter(prefix="/api/v1/_e2e")` with `ResourceNotFoundError` (RFC 9457 `404`) when `ORCIA_ENV != "e2e"` to preserve `Schemathesis` compliance (`tests/contract/test_openapi_contract.py`), and declaring `e2e_test_hooks.py` under `CAP-100` in `docs/product/capabilities.yaml`.
  - **`ORCIA_E2E_SEED_FIXTURES` & impersonation audit**: `infra/scripts/e2e/e2e_stack_config.py` passes `ORCIA_ENV="e2e"` (disabling all `persona_key` impersonation since `persona_impersonation_allowed("e2e") == False`) without `ORCIA_E2E_SEED_FIXTURES`. Specs `04-multi-actor-claim-sse.spec.ts` and `15-organization-iam-secops-inbox-and-observer.spec.ts` (#4) create their actors and notifications via real authenticated APIs (`POST /api/v1/bootstrap/welcome-setup/first-admin`, `POST /api/v1/settings/iam/accounts`, `POST /api/v1/auth/login/local`, `POST /api/v1/runs/{run_id}/steps/{step_id}/claim` + `release`).
  - **PG18 SQL coverage audit (`55` `test(...)` blocks across `24` specs)**: `17` blocks without direct SQL assertions identified (`00` #1/#2/#3, `04` #2, `05` #1/#2, `10` #1/#2, `11` #1/#2, `12-finops` #2, `13` #2, `15` #3, `shell.spec.ts` #1/#2/#3/#4) + strengthening `02` #1 (`assistant_threads` / `audit_ledger`).
- **Key success factor**: execute this Story **only after completion and validation of Stories `22.1` through `22.7`** so guards and locks pass immediately without false positives and prepare `Story 22.8a` then full campaign execution in `Story 22.9`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- Final verification of the Alembic `0001` $\rightarrow$ `head` chain (`upgrade()` / `downgrade()` test + `pnpm db:reset` Day 0 to `0` users).

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- Python CI guard `tests/unit/test_no_raw_enum_codes_in_ui_streams.py` verifying:
  - Total absence of `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` occurrences in `apps/` and `packages/`;
  - Absence of `[LAYER_5_*]` markers in UI DTOs / schemas of `apps/api/src/orcia_api/schemas/` and SSE streaming adapters.
- Static guard `tests/unit/test_e2e_sql_coverage_audit.py` verifying the actual presence of PostgreSQL 18 `SELECT` assertions (`queryPgCount` / `queryPgRows`) in `55/55` E2E `test(...)` blocks.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Conditional exposure (`ORCIA_ENV == "e2e"` only, `HTTP 404` refusal in `dev`/`prod`) of `POST /api/v1/_e2e/evict-memory-caches` in `apps/api` to allow Playwright tests (`reloadColdFromPg`) to evict all in-memory application caches and prove cold reload from PostgreSQL 18.
- Verification of the complete absence of `ORCIA_E2E_SEED_FIXTURES` in `apps/web/playwright.config.ts` and E2E bootstrapping: all E2E test data creates its entities via real authenticated APIs (`typedApiRequest.ts`).
- Full execution of Layer 3 (`openapi-typescript` `0-diff`, `Schemathesis`, `lint-imports` `5 contracts kept, 0 broken`) and the Security Layer (`tests/security/`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- Activation of the `3` Vitest static audits (`anti-jargon-and-secrets-ui-audit.test.ts`, `no-hidden-legacy-panels-audit.test.ts`, `css-class-integrity-audit.test.ts`) + `2` new static locks (`e2e-testids-sync-audit.test.ts`, `e2e-openapi-helper-audit.test.ts`) and anti-Goodhart rewrite of `zero-dead-buttons-and-silent-catches-audit.test.tsx` with `<RouterProvider>`.
- Deployment of the Playwright helper `layoutGeometryAssertions.ts` in `05-mobile-companion`, `12-finops`, `14-auth`, `16-ai-models`, and modal/mobile specs (`rect.right <= window.innerWidth + 1`, `elementFromPoint`, Direction C / WCAG AA contrast check), plus `[role="alert"]` probe on any API `>= 400` response in E2E.
- Configuration of `ORCIA_E2E_CAMPAIGN_DIR` in `apps/web/e2e/support/e2eCaptureFixture.ts` (default or override pointing to `docs/implementation-artifacts/e2e-campaign-epic-22`) and mandatory usage of `typedApiRequest.ts` + `reloadColdFromPg()`.
- Completion of PostgreSQL 18 `SELECT` assertions across all `55` `test(...)` blocks of the `24` Playwright specs.
- Optimization of E2E sequences `14-auth` #2 and `16-ai-models` #2 under `< 35 s` (`REM-33`).

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a / 1b**: `.venv/bin/pytest --cov=packages/orcia-kernel --cov=packages/orcia-core --cov-fail-under=90` (including `test_no_raw_enum_codes_in_ui_streams.py`, `test_e2e_sql_coverage_audit.py`, and test of the `_e2e/evict-memory-caches` endpoint active only in `ORCIA_ENV=e2e`) + `pnpm turbo run lint typecheck test`.
- **Layer 2 (`testcontainers` PG18 / Redis / SeaweedFS)**: full green integration suite.
- **Layer 3 (`OpenAPI 0-diff`, `Schemathesis`, `lint-imports`, `lint_spine.py`)**: `0` anomalies.
- **Layer 4 (`$0` Evals) & Security Layer (`tests/security/`)**: `100 %` green.
- **Layer 5 (`Story 22.9` Campaign Preparation after `Story 22.8a`)**: targeted `tsc --noEmit` tests, optimized `14-auth` and `16-ai-models` specs under `< 35 s`, confirmed purge of `ORCIA_E2E_SEED_FIXTURES`, and validation of the `ORCIA_E2E_CAMPAIGN_DIR` harness before `Story 22.8a` then `Story 22.9`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/anti-jargon-and-secrets-ui-audit.test.ts` | Creation | Anti-jargon & anti-leak guard (`SYNTHESIS_READY`, `Chef1`, `[LAYER_5_`, `ORCIA_BOOTSTRAP_TOKEN`, etc.) across i18n dictionaries, contextual help, `docs/help/**`, `packs/**/help/**`, and `packages/ui/src/**`. |
| `apps/web/src/__tests__/no-hidden-legacy-panels-audit.test.ts` | Creation | Guard ensuring `0` `display: none` in `apps/web/src` & `packages/ui/src` and `100 %` of `role="dialog"` portalized via `OrciaDialog` / `DialogPrimitive.Portal`. |
| `apps/web/src/__tests__/css-class-integrity-audit.test.ts` | Creation | Guard verifying `@theme inline` (`viteTailwindV4Plugin.ts`), compilation of critical classes (`.z-50`, `.h-[580px]`, `.max-w-[820px]`, `.pl-5`, `.grid-cols-1`), `--z-overlay`/`--z-dialog` tokens, absence of `#hex` outside `tokens.css`, and `#6D28D9` exclusivity for `HumanLedAnchorCard`. |
| `apps/web/src/__tests__/e2e-testids-sync-audit.test.ts` | Creation | **Lock 1**: extraction of `100 %` of E2E `getByTestId(...)` and `[data-testid=...]` queries and verification of their actual presence (or explicit dynamic prefix) in `apps/web/src` & `packages/ui/src`. |
| `apps/web/src/__tests__/e2e-openapi-helper-audit.test.ts` & `apps/web/e2e/support/typedApiRequest.ts` | Creation | **Lock 2** + typed `@orcia/api-client` (`openapi-fetch`) client forbidding any raw `page.request.*` / `request.*` call and any reference to `ORCIA_E2E_SEED_FIXTURES` in `apps/web/e2e/**`. |
| `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` | Modification (Refactoring) | **Lock 4**: anti-Goodhart rewrite under real `<RouterProvider>` (`createMemoryHistory` across 10 routes), `0` silent buttons, `0` `.catch(() => undefined)`, `count === 1`, and `[role="alert"]` verification on simulated HTTP error. |
| `tests/unit/test_no_raw_enum_codes_in_ui_streams.py` & `tests/unit/test_e2e_sql_coverage_audit.py` | Creation | Python guards: `0` `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`, `0` `ORCIA_E2E_SEED_FIXTURES`, `0` exposed `[LAYER_5_*]`, `_e2e/evict-memory-caches` check (`404` outside `e2e` / `200` in `e2e`), and PG18 SQL coverage across **`55/55` `test(...)` blocks** (`24` specs). |
| `apps/api/src/orcia_api/routers/e2e_test_hooks.py`, `schemas/e2e_test_hooks.py`, `main.py`, `dependencies/core_and_lifespan.py`, `packages/api-client/src/generated/e2e_test_hooks.ts` | Creation / Modification | `POST /api/v1/_e2e/evict-memory-caches` endpoint mounted only when `ORCIA_ENV == "e2e"` + OpenAPI `0-diff` regeneration (`export_openapi.py`). |
| `apps/web/e2e/support/{coldReload.ts,layoutGeometryAssertions.ts,authAndOrgHelpers.ts,firstAdmin.ts,dbAssertions.ts,e2eCaptureFixture.ts}` & `apps/web/e2e/*.spec.ts` (`24` specs) | Creation / Modification | **Lock 3** (`reloadColdFromPg` without `ORCIA_E2E_SEED_FIXTURES`), geometry/visibility assertions, PG18 SQL assertions on `55/55` tests, `ORCIA_E2E_CAMPAIGN_DIR`, and optimization of `14-auth` / `16-ai-models` under `< 35 s`. |
| `packages/ui/src/primitives/{AssistantGovernanceModalAndStudio,ChunkValidationCard,FourZoneDirectionCShell,FourZoneNotificationsDrawer,FourZoneShellTypes,MobileCompanionBottomBar,SidebarAccountPopover,TopHeaderSearchCommand}.tsx` & `apps/web/src/...` | Modification / Refactoring | Radix portalization of the remaining `6` modals/drawers, auto-closing mobile drawer on navigation/modal, removal of `2` `display: none` in `WorkspaceSourcesMasterTable.tsx`, root mounting of `ShellUserSettingsModal.tsx`, `@theme inline` (`viteTailwindV4Plugin.ts` / `main.tsx`), SSRF `[role="alert"]` display (`SettingsAiModelsSection.tsx`), and mobile wrap (`EnterpriseConnectorsSettingsSection.tsx`). |

### 3.2 Quantitative Results, Metrics & Quality
- **Python Pyramid (`tests/unit`, `tests/security`, `tests/evals`)**: **`883 passed`** (`0` failures, `0` skipped) after the final modifications, including `test_no_raw_enum_codes_in_ui_streams.py` & `test_e2e_sql_coverage_audit.py` (`24` specs, **`55/55` `test(...)` blocks** with PG18 SQL assertion).
- **TypeScript Suite (`pnpm turbo run lint typecheck test --force`)**: **`9/9` succeeded tasks** (`0` `tsc --noEmit` / ESLint errors):
  - `@orcia/ui`: `26` files, **`110 passed`**
  - `@orcia/api-client`: `2` files, **`13 passed`**
  - `@orcia/web`: `50` files, **`185 passed`** (including the `6` CI guard and lock files).
- **Targeted Playwright Validation Run (`--retries=0 --timeout=35000`, real PG18 + Redis, without `ORCIA_E2E_SEED_FIXTURES`, `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-22-8-check` then cleaned)**: **`17 passed, 3 skipped (3.1m), 0 failed`** on `04-multi-actor-claim-sse`, `05-mobile-companion-and-rgaa`, `14-auth-2fa-account-and-profile`, and `16-ai-models-reindex-connectors-and-broker` (skips only on expected desktop-only / mobile-only guards in `04` and `05`):
  - `14-auth` #1: `13.1 s` (desktop) / `11.2 s` (mobile)
  - **`14-auth` #2 (`REM-33`): `11.4 s` (desktop) / `10.9 s` (mobile)** (`< 35 000 ms`)
  - `14-auth` #3: `10.9 s` (desktop) / `11.1 s` (mobile)
  - `16-ai-models` #1: `14.7 s` (desktop) / `12.5 s` (mobile)
  - **`16-ai-models` #2 (`REM-33`): `11.1 s` (desktop) / `10.7 s` (mobile)** (`< 35 000 ms`)
  - `16-ai-models` #3: `6.1 s` (desktop) / `5.7 s` (mobile)
  - Full `110`-case E2E campaign (`e2e-campaign-epic-22`) & `62/62` `runtime` promotion: carried by `Story 22.9` after `Story 22.8a`.
- **Static quality & Architecture**: `ruff check .` (`0` errors), `ruff format --check .` (`1235` compliant files), `mypy --strict` (`513` files, `0` errors), `lint-imports` (`5 contracts kept, 0 broken`), `export_openapi.py --check` (`0-diff`), `lint_spine.py` (`0 findings`), `pnpm site:sync && pnpm site:check`, `scripts/check_implementation_docs.py`, and `gitnexus_detect_changes()`.

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
1. **Layer 1 (Unit & CI Guards)**: `pnpm turbo run lint typecheck test --force` (`9/9` green tasks, `110` UI + `13` API-Client + `185` Web) and `pytest tests/unit` (`883 passed` across `unit + security + evals`), including the `6` TS guards/locks and `2` Python guards.
2. **Layer 2 (PG18 / Redis Integration)**: `POST /api/v1/_e2e/evict-memory-caches` validated (`404` outside `e2e`, `200` in `e2e`) and `reloadColdFromPg` cold reload verified on the real `testcontainers` PG18 + Redis stack during the targeted E2E run.
3. **Layer 3 (Contracts & Architecture)**: `export_openapi.py --check` (`0-diff`), `lint-imports` (`5/5` AD-19/AD-20 contracts), `mypy --strict` (`513` files), `ruff`, `lint_spine.py` (`0` findings).
4. **Layer 4 (Security & Evals)**: included in `pytest tests/unit tests/security tests/evals -q` (`883 passed`, `0` secret/jargon leaks, `_e2e` guard isolated by `ORCIA_ENV`).
5. **Layer 5 (Targeted Playwright E2E `< 35 s`)**: `17 passed, 3 skipped (0 failed)` across the `4` critical specs (`04`, `05`, `14`, `16`) desktop & mobile (`max 14.7 s < 35 s`), with the full `110`-scenario campaign dedicated to `Story 22.9` after `Story 22.8a`.
