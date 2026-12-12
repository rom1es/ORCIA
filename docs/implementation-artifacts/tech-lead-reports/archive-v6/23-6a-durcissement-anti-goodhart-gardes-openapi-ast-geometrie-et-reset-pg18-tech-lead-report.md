# Story 23.6a — Anti-Goodhart Hardening: OpenAPI `security` Guards, AST Audits (Silent `catch`, Phantom Constants, Domain SQL, Jargon), Direction C Geometry Contracts & Dynamic PG18 Reset

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-20
- **Story / Sprint Key**: `23-6a-durcissement-anti-goodhart-gardes-openapi-ast-geometrie-et-reset-pg18` (`Epic 23` — Intercalary Anti-Goodhart Hardening Story, blocking prerequisite for `Story 23.7`)
- **Capability(ies)**: `CAP-100` (hygiene — structural closure of CI/E2E guard bypasses, OpenAPI `security` transport, dynamic SQL introspection, and Direction C geometry contracts) — classification: `hygiene`
- **Author / Context**: `23.6a-impl` × `23.6a-test` × `23.6a-validate` (`da1450fc`, `pro` — verdict **`APPROVED`** Round 2), Epic 22 RCA scoping (`AD-17`, `AD-19`, `NFR-TEST-1`, `DESIGN.md`, `GEMINI.md` §3). Intercalary story inserted between `23.5` and `23.7` following the deferral of `Story 23.6` and the Mobile Companion scope (`--project=mobile-companion`, `390×844`, `CAP-042`) to `action_items:` (`ACTION_ITEM-23.6`).
- **Associated Commits**: `feat/epic-23-remediation-pg18-sse-direction-c` (atomic `Story 23.6a` commit)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Epic 22 RCA Lesson — Closing "Goodhart" Blind Spots Between the Local Pyramid (`AD-17`) and Desktop E2E Truth**:
  - Several major incidents observed in Epic 22 (`3` `HTTP 401` rejections on SSE without `Bearer`, Zone 4 overwrite via `GENERAL_SECTIONS_FR` + silent `catch {}`, `Accostage X/5` vs `X/6` duplicate, technical jargon, and `TopHeaderBar` / `Cockpit` visual overflows) slipped past existing guards (`vitestFetchTransport`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `test_e2e_sql_coverage_audit.py`, `anti-jargon-and-secrets-ui-audit.test.ts`, `layoutGeometryAssertions.ts`) due to targeted structural flaws:
    1. **Layer 2 (PG18 Day 0 Reset)**: `09_reset_db_first_boot.py` maintains a static `ORDERED_MUTABLE_TABLES_TO_CLEAR` list prone to desynchronization on new Alembic migrations, and `reset_day0.py` does not dynamically verify via `information_schema.tables` and `pg_constraint` that no orphan tables exist or check the full state of append-only triggers, `dbos.*` tables, Redis (`DBSIZE == 0`), and baseline seeds (`connector_schemes`, `catalog_items`).
    2. **Layer 1b (`vitestFetchTransport` & direct network calls)**: `openApiRequestValidator.ts` (`validateRequestAgainstOpenApi`) currently validates path, method, parameters, and `requestBody`, but ignores the `operation.security` field of `packages/api-client/openapi.json`, allowing authenticated calls missing `Authorization: Bearer <non-empty>` to pass silently in Vitest; meanwhile, no AST/ESLint lock prevents direct reuse of `fetch(` or `new EventSource(` in `apps/web/src/**` or `packages/api-client/src/domains/**` outside `createRequestJson` / `createRequestSse`.
    3. **Layer 1a/1b (Goodhart Bypasses on `catch`, Phantom Constants, Domain SQL, and Jargon)**:
       - Parameterless `catch {}` or empty-body catches or `.catch(() => ...)` can still slip past partial AST detection across `100 %` of `apps/web/src/**`;
       - Parallel fallback constants (`DEFAULT_HUMAN_PROFILE`, `GENERAL_SECTIONS_*`, parallel accostage counters) can reintroduce UI vs PG18 split-brain;
       - `tests/unit/test_e2e_sql_coverage_audit.py` currently only checks for the lexical presence of a token (`expectDbRowExists`, `expectDbRowCount`, `queryDbRows`) per `test(...)` block, tolerating trivial queries (`SELECT 1`) or out-of-domain tables (`users` / `connector_schemes` on specs unrelated to IAM or connectors);
       - `anti-jargon-and-secrets-ui-audit.test.ts` lists fixed terms (`FORBIDDEN_UI_TERMS`) without structural regexes catching raw HTTP codes (`HTTP 401`), package versions (`@1.2.3`), provenance chains (`BASE → PACK`), attached keyboard shortcuts (`(Esc)`), or multi-segment `SCREAMING_SNAKE_CASE` identifiers.
    4. **Layer 5 (Direction C Desktop `1440×900` Geometry & Sobriety Contracts)**: `apps/web/e2e/support/layoutGeometryAssertions.ts` already verifies horizontal overflow, `elementFromPoint`, and `[role="alert"]`, but does not yet verify `/cockpit <= 3` blocks sobriety, zero truncation in Zone 1 / Zone 2 / Accostage, workspace selector uniqueness (`<= 1` visible), cancel/close button uniqueness per dialog (`<= 1`), zero `placeholder` containing `•`, Zone 4 fidelity + `4` `DESIGN.md` blocks when navigating `/cockpit -> /assistant -> /spaces`, or `< 440 KB` milestone capture (`captureMilestoneScreenshot`).
- **Associated Execution Governance (Epic 22 RCA)**:
  - Explicit deprioritization of `Story 23.6` and the `mobile-companion` scope (`390×844`, `CAP-042`) to `ACTION_ITEM-23.6` (`sprint-status.yaml`) to focus Epic 23 on Desktop truth (`--project=desktop-cockpit`, `1440×900`, `24` specs / `55` Desktop scenarios of which `52` executed and `3` `mobile-only` skipped).
  - Systematic application of **Step 0 E2E ↔ `DESIGN.md` Reconciliation**, the **Mandatory Desktop Canary Chain** after each batch (`23.3`..`23.6a`), and the **Desktop V0 Reconnaissance Run** before `Story 23.7`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `createRequestSse` (`packages/api-client/src/helpers.ts`): **`impactedCount: 130`**, **`CRITICAL`** risk (`direct: 117`, `d=2: 11`, `d=3: 2`, `processes_affected: 65`, `modules_affected: 16`) — proving how critical it is to forbid any `fetch(` / `new EventSource(` bypass outside `packages/api-client/src/helpers.ts`.
  - `gitnexus_context` / `gitnexus_impact` probes on `vitestFetchTransport` (`apps/web/src/__tests__/setup/transportAndOpenApiValidator.ts`), `validateRequestAgainstOpenApi` (`apps/web/src/__tests__/setup/openApiRequestValidator.ts`), `captureFinalState` (`apps/web/e2e/support/e2eCaptureFixture.ts`), and `reset_day0_database` / `reset_db_first_boot` confirm that `__tests__/setup/`, `e2e/support/`, and `infra/scripts/` harnesses are not indexed as callable nodes in the GitNexus graph. Impact analysis was completed by direct file inspection:
    - `apps/web/src/__tests__/setup/transportAndOpenApiValidator.ts` (`L21-L172`) & `openApiRequestValidator.ts` (`L223-L318`): single entry point for fail-closed Vitest transport, completed with `op.security` + header verification.
    - `apps/web/e2e/support/layoutGeometryAssertions.ts` (`L1-L223`) & `e2eCaptureFixture.ts` (`L1-L144`): shared E2E assertion foundation (DRY) ready to host Direction C geometry contracts and `captureMilestoneScreenshot` (`< 440 KB`).
    - `infra/scripts/e2e/reset_day0.py` (`L1-L214`) & `infra/scripts/maintenance/09_reset_db_first_boot.py` (`L1-L329`): Day 0 Reset governance under the strict zero `DISABLE TRIGGER` constraint.
    - `tests/unit/test_e2e_sql_coverage_audit.py` (`L1-L39`), `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` (`L1-L253`), & `anti-jargon-and-secrets-ui-audit.test.ts` (`L1-L130`): targeted static/AST guards to harden.
- **Refactoring Opportunities & File Size Control (`<= 350` L)**:
  - Keep every module under `apps/web/src/__tests__/setup/` and `apps/web/e2e/support/` strictly under `350` lines (extract a dedicated module if `layoutGeometryAssertions.ts` or `openApiRequestValidator.ts` exceeds `320`–`350` lines).
  - Share the TypeScript AST parser (or Babel/TypeScript Compiler API already available in the workspace) across `apps/web/src/__tests__/` audits instead of fragile regexes.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No new Alembic migration required.
- **Layer 2 Lock — Dynamic SQL Introspection `information_schema.tables` & `pg_constraint` on Day 0 Reset**:
  - In `infra/scripts/maintenance/09_reset_db_first_boot.py` and `infra/scripts/e2e/reset_day0.py`, dynamically check against `information_schema.tables` (`table_schema = 'public'`) and `pg_constraint` that no table created by Alembic is missing from the purge/protection strategy (zero orphan Alembic tables), that `ON DELETE RESTRICT` FK chains and append-only triggers (`audit_ledger`, `blackboard_snapshots`) remain active (`0` `DISABLE TRIGGER`), that `dbos.*` is cleaned, that Redis reaches `DBSIZE == 0`, and that baseline seeds `connector_schemes` & `catalog_items` remain intact.
  - Add corresponding unit + PG18 + Redis `testcontainers` integration tests in `tests/unit/test_e2e_reset_day0_guard.py` and `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py`.

### 2.2 Hexagonal Core Domain, Python AST Audits & Domain SQL Guard (`tests/unit/`)
- **Layer 1a Lock — AST Hardening of `tests/unit/test_e2e_sql_coverage_audit.py`**:
  - Replace purely lexical checks with structured analysis of `expectDbRowExists(...)`, `expectDbRowCount(...)`, and `queryDbRows(...)` calls across all `55` `test(...)` blocks spanning the `24` E2E specs (`apps/web/e2e/*.spec.ts`).
  - Explicitly forbid trivial queries (`SELECT 1`, `SELECT COUNT(*) FROM connector_schemes` outside connector specs) and out-of-domain tables (`users` / `connector_schemes` used as alibis on non-IAM/non-connector specs), requiring at least one query targeting a real PostgreSQL 18 table from the spec's business domain in every `test(...)` block.
  - Upgrade any E2E spec (`00`..`21`, `shell`) still containing an alibi SQL assertion.

### 2.3 Backend API Layer, OpenAPI Contracts & Vitest Transport (`packages/api-client/`, `apps/web/src/__tests__/`)
- **Layer 1b Lock — Enforcing `operation.security` & AST Ban on `fetch(` / `new EventSource(`**:
  - Extend `openApiRequestValidator.ts` / `transportAndOpenApiValidator.ts` to read `operation.security` (and global security) in `packages/api-client/openapi.json`: any protected route called without an `Authorization: Bearer <non-empty-token>` header immediately returns an `HTTP 401` error in `application/problem+json` (RFC 9457) format instead of silently passing.
  - Expand `apps/web/src/__tests__/vitest-transport-fail-closed-openapi.test.ts` to prove `HTTP 401 application/problem+json` rejection without `Bearer` and acceptance with valid `Bearer`.
  - Add an AST audit (and/or ESLint rule) forbidding any direct call to `fetch(` and `new EventSource(` in `apps/web/src/**` (outside `__tests__/`) as well as in `packages/api-client/src/domains/**` (only `packages/api-client/src/helpers.ts` being allowed to wrap transport).

### 2.4 UI, Frontend AST Audits & Direction C Geometry Contracts (`apps/web/src/__tests__/`, `apps/web/e2e/`)
- **Layer 1b Lock — Closing Frontend Goodhart Bypasses**:
  1. **Silent `catch` & Phantom Constants AST (`apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`)**: scan `100 %` of `apps/web/src/**` (outside `__tests__/`) via the TypeScript AST to reject any parameterless or empty/comment-only `catch {}`, any silent `.catch(() => ...)` without propagation/logging/UI alert, as well as any reintroduction of phantom constants (`DEFAULT_HUMAN_PROFILE`, `GENERAL_SECTIONS_*`, parallel accostage counters).
  2. **Structural Anti-Jargon Regexes (`apps/web/src/__tests__/anti-jargon-and-secrets-ui-audit.test.ts`)**: add structural regular expressions detecting `\bHTTP\s+[45]\d\d\b`, `@\d+\.\d+\.\d+`, `\b[A-Z]{3,}\s*→\s*[A-Z]{3,}\b`, `\(Esc\)`, and multi-segment `SCREAMING_SNAKE_CASE` in visible UI strings (`i18n/locales`, `docs/help/`, help components).
- **Layer 5 Lock — Direction C Desktop (`1440×900`) Geometry & Sobriety Contracts**:
  - Enrich `apps/web/e2e/support/layoutGeometryAssertions.ts` (or a re-exported `< 350` L sibling module) and `e2eCaptureFixture.ts`:
    - Check `/cockpit <= 3` distinct visual blocks;
    - Zero truncation (`scrollWidth <= clientWidth` / unintended `ellipsis`) on Zone 1 (`four-zone-sidebar`), Zone 2 (`four-zone-top-header-bar`), and the `Accostage X/6` banner;
    - `<= 1` visible workspace selector on Desktop;
    - `<= 1` cancel/close button per open dialog;
    - Zero `input[placeholder]` containing `•`;
    - Check effective Zone 4 (`four-zone-help-aside`) content change + presence of the `4` `DESIGN.md` blocks when navigating `/cockpit -> /assistant -> /spaces`;
    - `captureMilestoneScreenshot(page, testInfo, stepName)` helper strictly respecting the `< 440 KB` (`MAX_SCREENSHOT_BYTES`) limit.
  - Wire these geometry and sobriety assertions into `apps/web/e2e/shell.spec.ts` and `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts`.
  - **Step 0 E2E ↔ `DESIGN.md` Reconciliation & Mandatory Desktop Canary Chain (`--project=desktop-cockpit`)**:
    - Run the Desktop Canary Chain (`00`, `01`, `02`, `03`, `04`, `11`, `12-epic16`, `shell.spec.ts` under `--project=desktop-cockpit`) + the **Desktop V0 Reconnaissance Run** across the `24` specs / `55` Desktop scenarios (`--project=desktop-cockpit`) to verify the entire stack prior to `Story 23.7`.

### 2.5 Impact Analysis on the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (`pytest`)**: `test_e2e_reset_day0_guard.py`, `test_e2e_sql_coverage_audit.py`, `test_epic22_to_epic23_traceability.py`, coverage `>= 90 %`.
- **Layer 1b (`Vitest`)**: `vitest-transport-fail-closed-openapi.test.ts`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `anti-jargon-and-secrets-ui-audit.test.ts`, `fetch(`/`new EventSource(` AST audit.
- **Layer 2 (`testcontainers` PG18 + Redis)**: `test_e2e_reset_day0_postgres18_and_redis.py` proving dynamic `information_schema.tables` & `pg_constraint` introspection, active append-only triggers, `dbos.*`, Redis `DBSIZE == 0`, and intact `connector_schemes` / `catalog_items` seeds.
- **Layer 3 (`lint-imports`, `openapi`, `site:check`)**: `ruff`, `mypy --strict`, `lint-imports`, `export_openapi.py --check`, `check_implementation_docs.py`, `pnpm turbo run lint typecheck test`, `pnpm site:sync && pnpm site:check`.
- **Layer 5 (Playwright Desktop `--project=desktop-cockpit`)**: Desktop Canary Chain + `shell.spec.ts` + `11-screens-smoke-without-server-errors.spec.ts` + Desktop V0 Reconnaissance Run (`24` specs / `55` Desktop scenarios).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `infra/scripts/maintenance/_first_boot_reset_guards.py` | Creation | DRY foundation of protected/mutable tables (`ORDERED_MUTABLE_TABLES_TO_CLEAR`), `quote_sql_ident`, `assert_no_append_only_restrict_refs`, and `inspect_append_only_guards` (`tgenabled == 'O'`, `pg_constraint`). |
| `infra/scripts/maintenance/09_reset_db_first_boot.py` & `infra/scripts/e2e/reset_day0.py` | Modification | Dynamic `information_schema.tables` introspection (orphan Alembic table rejection -> `RuntimeError`), `pg_constraint`, `dbos.* == 0`, Redis `DBSIZE == 0`, seeds `connector_schemes >= 7` & `declarative_pack_bundles >= 1`. |
| `apps/api/src/orcia_api/openapi_security.py`, `apps/api/src/orcia_api/main.py` & `apps/api/src/orcia_api/routers/iam_accounts.py` | Creation / Modification | `BearerAuth` scheme on `253` protected routes vs `20` explicit public operations, fail-closed Bearer middleware (`401 application/problem+json` on protected `/api/*` routes), `resolve_request_user` on `GET /settings/iam/role-matrix`, and regeneration of `packages/api-client/openapi.json` (`0-diff`). |
| `packages/api-client/src/helpers.ts`, `packages/api-client/src/sseAndQueryHelpers.ts` & `packages/api-client/src/index.ts` | Creation / Modification | `< 350` L modular split and single `fetch` / SSE encapsulation inside `@orcia/api-client`. |
| `apps/web/src/__tests__/setup/{openApiRequestValidator.ts,transportAndOpenApiValidator.ts,astSilentCatchAndPhantomAudit.ts}` | Creation / Modification | `operation.security` validation (`401 application/problem+json` without Bearer), AST parser for `catch {}`/`.catch(() => ...)` (including `ParenthesizedExpression`) & phantom constants. |
| `apps/web/src/__tests__/{no-direct-fetch-or-eventsource-audit.test.ts,vitest-transport-fail-closed-openapi.test.ts,zero-dead-buttons-and-silent-catches-audit.test.tsx,anti-jargon-and-secrets-ui-audit.test.ts}` | Creation / Modification | Anti-`fetch`/`EventSource` AST locks, anti-silent-`catch`, anti-phantom-constants, `5` structural anti-jargon regexes (`HTTP_4XX_5XX`, `AT_SEMVER`, `UPPER_ARROW_CHAIN`, `ESC_SHORTCUT`, `SCREAMING_SNAKE_3SEG`), and explicit negative self-tests. |
| `apps/web/src/**` & `packages/ui/src/**` (`benignBrowserError.ts`, `RgaaModalDialog.tsx`, `18` deduplicated modals, `< 350` L splits) | Creation / Modification | Removed silent `catch` blocks, deduplicated `Fermer`/`Annuler` buttons across `18` modals (including `UserSettingsModalDialog`, `CommandPaletteModal`, `AutonomyContractModal`, `WorkflowTriggersModal`), modular `< 350` L splits (`AgentAndSkillCreateForms`, `FormattedMarkdownContent`, `TopHeaderSearchCommand`, `UpstreamChallengeRewindModal`, `AssistantGovernanceModalAndStudio`, `CreateProcessFormDialogHelpers`). |
| `apps/web/e2e/support/{directionCSobrietyAssertions.ts,layoutGeometryAssertions.ts,e2eCaptureFixture.ts,authAndOrgHelpers.ts,workspaceAndCatalogHelpers.ts}` & E2E specs (`00`, `02`, `05`, `07`, `10`–`15`, `19`, `shell`) | Creation / Modification | Direction C geometry contracts (`<= 3` cockpit blocks, zero Zone 1/2/Accostage truncation excluding `.sr-only`, `<= 1` Desktop workspace selector, `<= 1` close/cancel button per modal, `0` `•` placeholder, Zone 4 `4`-block fidelity), `captureMilestoneScreenshot` (`< 440 KB`), domain SQL & Bearer token upgrades on `07`/`workspaceAndCatalogHelpers`. |
| `tests/unit/{test_openapi_security.py,test_first_boot_reset_guards.py,test_e2e_reset_day0_guard.py,test_e2e_sql_coverage_audit.py,test_story_6_4_connector_quota_isolation.py}` & `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py` | Creation / Modification | Unit tests for OpenAPI `BearerAuth` + `401` middleware, negative domain SQL self-tests (`SELECT 1`, alibi `users` table, block without SQL), and PG18 + Redis `testcontainers` test on real `create_app()` without override (dynamic orphan table -> `RuntimeError`, `'O'` triggers, `pg_constraint`, `dbos.* == 0`, Redis `DBSIZE == 0`, `--apply`). |

### 3.2 Metrics, Quantitative Results & Quality
- **Python `--branch` Coverage (`>= 90 %`, `57` unit tests + PG18/Redis `testcontainers`)**: **96 % overall** (`openapi_security.py`: **100 %**, `reset_day0.py`: **96 %**, `09_reset_db_first_boot.py`: **95 %**, `_first_boot_reset_guards.py`: **97 %**).
- **Python Pyramid (`unit + security + conformance + contract`)**: **`953` tests passed** (`0` failures, including `Schemathesis` fuzzing `0` `IgnoredAuth` errors / `0` 5xx).
- **Static Quality & Architecture**:
  - `ruff check` & `ruff format --check`: **`0` errors** (`857` formatted files);
  - `mypy --strict`: **`0` errors** (`553` `packages/`+`apps/` files & `3` `infra/scripts/` scripts);
  - E2E TypeScript (`tsc --noEmit --strict --noUncheckedIndexedAccess` on `e2e/*.spec.ts` & `e2e/support/*.ts`): **`0` errors**;
  - `lint-imports`: **`5/5` contracts KEPT** (`599` files, `4,302` dependencies);
  - `scripts/export_openapi.py --check`: **`0-diff`**; `lint_spine.py`: **`0` findings**; `pnpm site:sync && pnpm site:check`: **OK** (`65/65` capabilities, `62/62` E2E, `20/20` UJ); `scripts/check_implementation_docs.py`: **OK**.
- **Turborepo JS/TS Suite (`pnpm turbo run lint typecheck test --force --concurrency=2`)**: **`9/9` tasks green** (`@orcia/api-client`: `20` tests; `@orcia/ui`: `30` files / `109` tests; `@orcia/web`: `55` files / `218` tests).

### 3.3 Pyramid Validation & Test Procedure (`AD-17` + Round 2 `23.6a-validate`)
- **Playwright Desktop Campaign (`24` specs / `55` scenarios, `--project=desktop-cockpit --retries=0 --max-failures=0 --timeout=35000`, without `ORCIA_E2E_SEED_FIXTURES`)**:
  - Exact tally: **`44 passed / 7 failed / 1 timedOut / 3 skipped`** (`flaky: 0`, `13.0m`, `58` PNG screenshots `< 450 KB` verified).
  - **Desktop Canary Chain (`shell`, `00`, `01`, `02`, `03`, `04`, `05` desktop, `10`, `11`, `12-epic16`, `12-finops` desktop, `13` desktop, `14`)**: **100 % PASS** (`0` regressions following `[B1]`–`[B5]` fixes, Direction C geometry assertions & `four-zone-sidebar` included); `08`, `09`, `15`, `16`, `17` (`2/3`), `19` (`1/2`), `21` (`2/2`) also green.
  - The `8` failures (`06:23`, `07:16`, `17:181`, `18:19 timedOut`, `18:146`, `19:103`, `20:22`, `20:102`) correspond exclusively to pre-existing Cluster B/C gaps outside `23.6a` scope, handled in `Story 23.7` / `Epic 24`.
- **Architect Verdict (`23.6a-validate`, `da1450fc`, `pro`)**: **`APPROVED`** in Round 2 after auditing `[B1]`–`[B5]` fixes, `playwright-results.json`, `manifest.jsonl`, and visual inspection of Desktop PNG captures.
