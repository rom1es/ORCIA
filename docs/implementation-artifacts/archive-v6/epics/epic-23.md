## Epic 23: Unblocking PG18/Redis Reset, Authenticated SSE Transport, Zone 4 & Onboarding `X/6`, Direction C Restraint, Anti-Goodhart Hardening, Desktop `52/52` Campaign & Conditional Closure

Definitively and verifiably resolve via PostgreSQL 18 the E2E failures (`3` direct `HTTP 401` rejections + `87` `resetDay0()` cascades) spread across `24` specs as well as the `13` workstreams `REM23-01`..`REM23-13` (`12` Sally UX/UI defects `P0-UX-1`..`P3-UX-12` + `10` Winston architectural defects `ARCH23-01`..`ARCH23-10`) over the sequence **`23.1`..`23.5` $\rightarrow$ `23.6a` $\rightarrow$ `23.7` $\rightarrow$ `23.8`**, with explicit deferral of **`Story 23.6` and Mobile Companion compatibility (`--project=mobile-companion`, `390×844`, `CAP-042`) to `ACTION_ITEM-23.6`** for later prioritization. During Epic 23, every batch applies **Step 0 E2E ↔ `DESIGN.md` Reconciliation** and the **Mandatory Desktop Canary Chain**, followed by the **Desktop V0 Reconnaissance Run** exiting `23.6a`, the frozen `--project=desktop-cockpit` campaign (`24` specs / `55` Desktop scenarios) in `23.7`, and direct closure without an empty `Epic 24` if `52/52` Desktop PASS and `0` `P0`/`P1` gaps in `23.8`.

### Story 23.1: Unblocking `resetDay0()` (Isolated E2E `orcia_e2e` `TRUNCATE CASCADE`), `connector_schemes` Protection & Redis `FLUSHDB` Purge (`REM23-01` / `ARCH23-01`)

As a Platform Engineer & E2E Harness Maintainer (`Winston`),
I want to protect `connector_schemes` in `09_reset_db_first_boot.py` without weakening any append-only trigger, and implement in `infra/scripts/e2e/reset_day0.py` (under a blocking `is_isolated_e2e_database_url` `orcia_e2e`-only guard) a `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` excluding `alembic_version` and `connector_schemes` complemented by `dbos.*` cleanup, `platform_auth_settings` (`boot_epoch`) reset, API cache eviction, and Redis `FLUSHDB` (`state["redis_url"]`),
So that real insertion of `step_executions`, `blackboard_snapshots`, and `audit_ledger` rows by E2E tests (such as `#10`) never again causes a cascading `RestrictViolationError` (`87` failures `#11`–`#110`) while strictly honoring the `GEMINI.md` policy forbidding `DISABLE TRIGGER`.

**Dependencies:** Closure of `Story 22.10`. Wave 0 (`P0`), blocks `Story 23.3`–`23.6`.
**CAPs covered:** `CAP-003`, `CAP-011`, `CAP-020`, `CAP-021`, `CAP-022`, `CAP-024`, `CAP-030`, `CAP-031`, `CAP-032`, `CAP-033`, `CAP-054`, `CAP-065`, `CAP-082`, `CAP-140`, `CAP-200`, `CAP-201` (and unblocking of the `87` `beforeEach` failures `#11`–`#110`).
**Impacted files:** `infra/scripts/maintenance/09_reset_db_first_boot.py`, `infra/scripts/e2e/reset_day0.py`, `apps/web/e2e/support/day0.ts`, `tests/unit/`, `tests/integration/`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/23-1-reset-jour0-e2e-truncate-cascade-connector-schemes-et-redis-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** an `orcia_e2e` database containing rows in `users`, `workflow_runs`, `step_executions`, `blackboard_snapshots` (protected `BEFORE UPDATE OR DELETE ... FOR EACH ROW` + FK `ON DELETE RESTRICT`), `audit_ledger`, `connector_schemes`, and active keys in Redis (`help:*`, `lock:step:*`)
**When** `reset_day0.py` runs after validation of `is_isolated_e2e_database_url(database_url)`
**Then** all application and append-only tables (excluding `alembic_version` and `connector_schemes`) are cleared via `TRUNCATE TABLE ... RESTART IDENTITY CASCADE`, `connector_schemes` remains populated, triggers `trg_blackboard_snapshots_append_only` and `prevent_audit_ledger_mutation` remain active (`0` `DISABLE TRIGGER`), Redis is cleared via `FLUSHDB`, and a PG18 + Redis `testcontainers` test proves `COUNT(*) == 0` on `users`/`step_executions`/`blackboard_snapshots` and green chaining `03-human-led` → `04-multi-actor` → `shell.spec.ts`.

**Given** a connection string pointing outside the isolated `orcia_e2e` database or an invocation of `09_reset_db_first_boot.py`
**When** `reset_day0.py` or `09_reset_db_first_boot.py` executes
**Then** `reset_day0.py` immediately refuses execution with `RuntimeError` outside `orcia_e2e`, and `09_reset_db_first_boot.py` preserves `connector_schemes` in `PROTECTED_TABLES` without ever using `TRUNCATE` on append-only tables or `DISABLE TRIGGER`.

---

### Story 23.2: Authenticated SSE Transport `createRequestSse`, *Fail-Closed* Alignment `00-stack-smoke` (#3/#4) & Expired Session `401` Diagnostic (`REM23-02`, `REM23-03`, `REM23-04`)

As a `My Assistant` User & Security Architect (`Sally` × `Winston`),
I want to extract a `createRequestSse` primitive in `packages/api-client/src/helpers.ts` (injecting `Authorization: Bearer`, `credentials: "include"`, `Accept-Language`, `401` refresh, and RFC 9457 `OrciaProblemError` parsing, while splitting `bootstrapAndOntology.ts` > 400 L), migrate `streamAssistantTurnSse`, `useReflexiveExecutionController` (`/trace-stream`), and `useWorkspaceEventsSse` (`/events/stream`, server-protected by `resolve_request_user` + `_enforce_inbox_workspace_guard`), align `00-stack-smoke.spec.ts` #3/#4 with `ORCIA_ENV="e2e"`, and fix the `401` error message in `useAssistantStreamingTurn.ts` (`P0-UX-1`),
So that the `3` direct `HTTP 401` failures disappear without relaxing server security, `/trace-stream` and `/events/stream` streams are authenticated, and an expired session displays a clear alert with a `Sign in again →` action instead of blaming the AI model.

**Dependencies:** No blocking prerequisite outside Wave 0 (parallelizable/sequential with `Story 23.1`, before Wave 1).
**CAPs covered:** `CAP-004`, `CAP-040`, `CAP-071`, `CAP-074`, `CAP-075`, `CAP-160`.
**Impacted files:** `packages/api-client/src/helpers.ts`, `packages/api-client/src/domains/bootstrapAndOntology.ts` (+ `assistantStreaming.ts`), `apps/api/src/orcia_api/routers/inbox_and_leases.py`, `apps/web/src/features/shared/useReflexiveExecutionController.ts`, `apps/web/src/components/useWorkspaceEventsSse.ts`, `apps/web/src/features/inbox/useAssistantStreamingTurn.ts`, `apps/web/src/i18n/locales/{fr,en}.ts`, `apps/web/e2e/00-stack-smoke.spec.ts`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/23-2-transport-sse-authentifie-createrequestsse-smoke-00-et-diagnostic-401-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** an authenticated user sending a message in `My Assistant` or following a `/trace-stream` reflexive trace / `/events/stream` stream
**When** the `@orcia/api-client` client opens the SSE stream via `createRequestSse`
**Then** the `Authorization: Bearer` and `Accept-Language` headers are automatically sent (test `02-assistant` #7 green with `DeterministicCassetteLLM`), `GET /api/v1/events/stream` rejects with `401` without a token and `403` outside workspace scope, and `00-stack-smoke.spec.ts` #3/#4 explicitly verify anonymous `401` rejection and then succeed with a first-admin token.

**Given** a `My Assistant` stream receiving an `OrciaProblemError` with status `401` or `403` vs `502`/`503`/`504`
**When** `useAssistantStreamingTurn` displays the error banner (`role="alert"`)
**Then** a `401`/`403` rejection displays an FR/EN business message ("Your session has expired or must be renewed to continue the conversation.", zero `HTTP 401` code, zero blaming of the AI model, WCAG AA contrast `>= 4.5:1`) accompanied by a **`Sign in again →`** CTA to `/login`, while AI unavailability diagnostics remain reserved for `502`/`503`/`504` / network outages.

---

### Story 23.3: Zone 4 (`Contextual Help`) 100% Faithful to Route, `DESIGN.md` Blocks Restored & Removal of Internal Plumbing (`REM23-05`)

As a User discovering ORCIA on `/cockpit`, `/assistant`, or domain screens (`Sally`),
I want to remove the global `GENERAL_SECTIONS_FR` override in `ShellContextualHelpColumn.tsx:L71` (and the silent `catch {}` + optimistic init `["BASE","PACK","WORKSPACE"]`), extend `contextual_help_loader.py` & `HelpArticleSchemaItem` (`real_example_text`, `common_pitfalls_items`) to natively render the `4` blocks prescribed by `DESIGN.md` (`What this screen is for`, `IN N STEPS`, amber box `A REAL EXAMPLE`, `WHAT OFTEN GOES WRONG`), split `ContextualHelpColumnAndCenter.tsx` (`394` L), hide `@version` / `Guide sources` plumbing from non-admins, and add a visual scroll indicator on `FourZoneHelpAsideColumn.tsx`,
So that Zone 4 never again displays Cockpit sheets on `/assistant` or raw internal metadata, and presents the structured help expected by `DESIGN.md`.

**Dependencies:** Wave 0 (`Story 23.1`, `Story 23.2`).
**CAPs covered:** `CAP-064`, `CAP-068`.
**Impacted files:** `packages/orcia-core/src/orcia_core/catalog/contextual_help_loader.py`, `docs/help/{fr,en}/*.md`, `apps/api/src/orcia_api/schemas/catalog.py`, `apps/api/src/orcia_api/routers/portal_and_help.py`, `packages/api-client`, `apps/web/src/components/{ShellContextualHelpColumn,contextualHelpCatalog,_contextualHelpSections}.ts*`, `packages/ui/src/primitives/{ContextualHelpColumnAndCenter,FourZoneHelpAsideColumn}.tsx`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/23-3-zone-4-aide-contextuelle-fidele-a-la-route-et-4-blocs-design-md-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** a user navigating to `/assistant` then `/cockpit` with the Zone 4 panel open
**When** `/api/v1/help/resolve` returns the active route's Markdown guide
**Then** Zone 4 displays exclusively the sections for the active route (zero `"Le Cockpit regroupe..."` card on `/assistant`, zero mismatch with `General-purpose · Standard`), natively renders `What this screen is for`, `IN N STEPS`, the amber `A REAL EXAMPLE` box, and `WHAT OFTEN GOES WRONG`, hides `@version` / `Guide sources: BASE...` outside the admin technical drawer, properly logs any network error without silent `catch {}`, and displays a scroll indicator if content exceeds height.

---

### Story 23.4: PG18 `Onboarding X/6` Unification, Removal of Day 0 Phantoms (`AP`, `Notifications 4`) & First Admin Modal Ergonomics (`REM23-06`, `REM23-07`, `REM23-08`)

As a First Administrator bootstrapping ORCIA on Day 0 (`Sally` × `Winston`),
I want to eliminate the backend (`{"first-admin"}` hardcoded in `progressive_accostage.py:L146`) vs frontend (`/5` without `adminCreated` in `platformSetupStore.tsx`, `521` L to split) split-brain to align the entire stack on a single PG18 source **`Onboarding X/6`** (including `workspace_llm_tier_mappings`), remove the phantom `AP` profile and `Notifications 4` when `platformAdmin === null` (`0` users in database), standardize Day 0 locked entries while purging the `5` dead props of `ShellContainer.tsx` (`403` L), and fix `FirstBootAdminSetupModal.tsx` (zero duplicate `Cancel (Esc)`, empty placeholder + eye button, `#2563EB` CTA hierarchy),
So that the Day 0 journey matches PostgreSQL 18 reality with no phantom identity, no duplicate counter or truncation, and an impeccable first-boot modal.

**Dependencies:** Wave 0 (`Story 23.1`, `Story 23.2`).
**CAPs covered:** `CAP-005`, `CAP-060`, `CAP-061`.
**Impacted files:** `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py`, `apps/web/src/components/{platformSetupStore,platformSetupAccostage,platformSetupHydration,ShellContainer,shellPresets,shellScopeOptions,FirstBootAdminSetupModal}.ts*`, `apps/web/src/features/cockpit/index.tsx`, `packages/ui/src/primitives/{ProgressiveDay0AccostageBanner,FourZoneSidebarRail,RadixDesignSystemPrimitives}.tsx`, `apps/web/src/i18n/locales/{fr,en}.ts`, `apps/web/e2e/shell.spec.ts`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/23-4-unification-accostage-x-sur-6-fin-fantomes-jour0-et-modale-admin-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** a platform freshly reset to Day 0 (`0` users in `users`)
**When** the SPA starts and displays the mandatory `FirstBootAdminSetupModal` modal
**Then** no phantom `AP` profile or `Notifications 4` counter appears in the shell, locked entries carry a uniform, explicit disabled state (while respecting the `Settings` RBAC guard verified by `shell.spec.ts`), the modal has neither duplicate `Cancel (Esc)` buttons nor pre-filled `••••••••••••` dots, features an eye button and a crisp `#2563EB` primary CTA, and after creating the first admin + `F5`, a single **`Onboarding 1/6`** badge (then `2/6` after an AI model in `workspace_llm_tier_mappings`) appears without duplicate `1. AI Models` or truncated label.

---

### Story 23.5: Cockpit Restraint (`<= 3` Blocks), Duplicate/Truncation-Free `TopHeaderBar`, Zone 1 Logo, `/assistant` & `/login` Cleanup and `#10` Captures (`REM23-09`..`REM23-12`)

As a daily Desktop (`1440×900`) ORCIA User & UX Auditor (`Sally`),
I want to reduce `/cockpit` to **`<= 3` visual blocks** (conditional mounting of `CockpitHumanLedGovernanceSection` when a decision/run requires it), remove duplicate `topbar-fixed-workspace-selector` on Desktop `>= 768px`, move the `ORCIA` logo to the top of Zone 1 (`DESIGN.md` §2.1), include the team in `buildShellBreadcrumbItems`, shorten the search placeholder to `Search… (⌘K)`, equip the initial loader and `/login` with the ORCIA logo + eye button, exclude `/assistant` (`inbox`) from the `ModuleWorkspaceView` header card, hide `(0)` counters (updating `02-assistant.spec.ts`), unify `orcia-ds-btn` + `➤` contrast, replace `"embedding"` with `indexation sémantique` in `fr.ts`, and add intermediate captures on `HumanLedAnchorCard`/`ArbitrationTieBreakCard` in `03-human-led-anchor-and-arbitration.spec.ts`,
So that the main screen obeys Hick's Law with zero truncation at `1440px`, the `/assistant` space is purged of all jargon, and the `#6D28D9`/`#D97706` identity cards are visually auditable.

**Dependencies:** Wave 0 (`Story 23.1`, `Story 23.2`).
**CAPs covered:** `CAP-001`, `CAP-023`, `CAP-041`, `CAP-062`, `CAP-070`, `CAP-072`, `CAP-073`, `CAP-190`.
**Impacted files:** `apps/web/src/features/cockpit/{index,CockpitRunsSection,CockpitHumanLedGovernanceSection}.tsx`, `packages/ui/src/primitives/{StreamlinedCockpitView,FourZoneTopHeaderSection,FourZoneSidebarRail,BiModeLoginView,AssistantSpeedSelectorAndStreamView}.tsx`, `apps/web/src/components/{shellPresets,ShellAuthFallbackView,ModuleWorkspaceView}.ts*`, `apps/web/src/features/inbox/{index,SavedConversationsAndThreadView}.tsx`, `apps/web/src/i18n/locales/fr.ts`, `apps/web/e2e/{02-assistant-streaming-and-folders,03-human-led-anchor-and-arbitration}.spec.ts`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/23-5-sobriete-cockpit-topbar-sans-doublon-assistant-et-login-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** a logged-in user navigating `/cockpit`, `/assistant`, and `/login` at Desktop resolution `1440×900`
**When** updated Direction C components render
**Then** `/cockpit` presents at most `3` distinct visual blocks with no empty mount at the bottom of the page, `TopHeaderBar` no longer contains `topbar-fixed-workspace-selector` or any truncation on the breadcrumb or `Search… (⌘K)` search, the `ORCIA` logo appears at the top of Zone 1 and on `/login` (with eye button), `/assistant` displays neither a double header card nor `(0)` counter nor the term `"embedding"` (`02-assistant.spec.ts` selectors synced), and `03-human-led-anchor-and-arbitration.spec.ts` attaches proof screenshots of `HumanLedAnchorCard` (`#6D28D9`) and `ArbitrationTieBreakCard` (`#D97706`).

---

### Story 23.6: Stabilization of Specs `04`–`21` & Mobile Companion (`390×844`) & Audit of `100%` Effective PostgreSQL 18 SQL Assertions (`55/55` E2E Blocks) (`REM23-13` / `ARCH23-10`) *(Deferred to `ACTION_ITEM-23.6`)*

> **Deferral decision (`Step 2a Epic 23`, 2026-11-19):** **Story `23.6`** as well as the entire Mobile compatibility/functionality scope (`--project=mobile-companion`, `390×844`, `CAP-042`, and mobile responsive assertions) are **moved to `action_items:` (`ACTION_ITEM-23.6` in `docs/implementation-artifacts/sprint-status.yaml`)** for later prioritization. Effective PG18 SQL hardening (`55/55` E2E blocks without `SELECT 1` or alibi table) is taken up in **`Story 23.6a`**, and Desktop E2E execution (`--project=desktop-cockpit`, `1440×900`, `24` specs / `55` Desktop scenarios) in **`Story 23.7`**.

As an Architect (`Winston`), UX Designer (`Sally`) & Tech Lead (`Amelia`),
I want to stabilize all `04`–`21` journeys, `shell.spec.ts`, and `mobile-companion` (`390×844`) uncovered after unblocking `resetDay0()` (`23.1`–`23.5`), and audit then strengthen each of the `55` E2E `test(...)` blocks (`55/55` across `24` specs) so that every block runs effective PostgreSQL 18 database checks (`expectDbRowExists`, `expectDbRowCount`, `queryDbRows` targeting real tables of the tested domain — zero memory-only assertions, zero `SELECT 1` or dummy queries),
So that all `24` specs are green on both Desktop and Mobile Companion and PostgreSQL 18 SQL evidence is irrefutable before application freeze for the full campaign in `Story 23.7` (`P0-UX-2`, `AD-17`, `GEMINI.md` §3).

**Sprint Status:** Moved to `action_items:` (`ACTION_ITEM-23.6`, `status: open`, `priority: P2`).
**Dependencies:** Closure of `Stories 23.1`..`23.5` (deferred off Epic 23 critical path via `ACTION_ITEM-23.6`).
**CAPs covered:** `CAP-042` *(retained as `failed_e2e` toward `ACTION_ITEM-23.6`)*; other Desktop `CAP-*` are verified in `Story 23.7`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/23-6-campagne-e2e-integrale-mobile-companion-audit-et-62-capacites-runtime-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** the explicit deferral of the Mobile Companion scope (`--project=mobile-companion`, `390×844`, `CAP-042`) to `ACTION_ITEM-23.6`
**When** later prioritization resumes this Mobile Companion workstream
**Then** specs `04`–`21`, `shell.spec.ts`, and `05-mobile-companion-and-rgaa.spec.ts` will be stabilized at `390×844` (3-tab bottom bar, zero horizontal overflow, desktop-only banner on `/configuration` and `/organization`) without `ORCIA_E2E_SEED_FIXTURES` or `test.skip` masking a failure.

---

### Story 23.6a: Anti-Goodhart Hardening: OpenAPI `security` Guards, AST Audits (Silent `catch`, Phantom Constants, Domain SQL, Jargon), Direction C Geometry Contracts & Dynamic PG18 Reset (`CAP-100`, `hygiene`)

As an Architect (`Winston`), Tech Lead (`Amelia`) & UX Designer (`Sally`),
I want to close the `4` "Goodhart's Law"-style loopholes identified by the Epic 22 RCA (1. dynamic SQL introspection `information_schema.tables` & `pg_constraint` in `reset_day0.py` & `09_reset_db_first_boot.py`; 2. enforcement of `operation.security` in `vitestFetchTransport` + AST/ESLint ban of `fetch(` and `new EventSource(` outside `packages/api-client/src/helpers.ts`; 3. AST detection of silent `catch` and phantom constants across `100%` of `apps/web/src/**`, AST hardening of `test_e2e_sql_coverage_audit.py` banning `SELECT 1` and out-of-domain tables across the `55` E2E `test(...)` blocks, and structural anti-jargon regexes; 4. Direction C Desktop `1440×900` geometry & restraint contracts in `layoutGeometryAssertions.ts` wired into `shell.spec.ts` and `11-screens-smoke-without-server-errors.spec.ts` + `captureMilestoneScreenshot` helper), then validate the **Mandatory Desktop Canary Chain** and the **Desktop V0 Reconnaissance Run** (`24` specs / `55` Desktop scenarios under `--project=desktop-cockpit`),
So that no unit test, Vitest test, AST check, or Desktop E2E journey can ever produce a false positive before freezing the locked `Story 23.7` campaign (`AD-17`, `AD-19`, `NFR-TEST-1`, `DESIGN.md`, `CAP-100`).

**Dependencies:** Closure of `Stories 23.1`..`23.5` (and **Step 0 E2E ↔ `DESIGN.md` Reconciliation**). Precedes and blocks `Story 23.7`.
**CAPs covered:** `CAP-100` (`hygiene`).
**Impacted files:** `infra/scripts/e2e/reset_day0.py`, `infra/scripts/maintenance/09_reset_db_first_boot.py`, `tests/unit/test_e2e_reset_day0_guard.py`, `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py`, `apps/web/src/__tests__/setup/{transportAndOpenApiValidator,openApiRequestValidator}.ts`, `apps/web/src/__tests__/{vitest-transport-fail-closed-openapi.test.ts,zero-dead-buttons-and-silent-catches-audit.test.tsx,anti-jargon-and-secrets-ui-audit.test.ts}`, `tests/unit/test_e2e_sql_coverage_audit.py`, `apps/web/e2e/support/{layoutGeometryAssertions,e2eCaptureFixture}.ts`, `apps/web/e2e/{shell,11-screens-smoke-without-server-errors}.spec.ts` (and upgrading any E2E spec exhibiting an alibi SQL query).
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/23-6a-durcissement-anti-goodhart-gardes-openapi-ast-geometrie-et-reset-pg18-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** the Day 0 Reset harness (`reset_day0.py` & `09_reset_db_first_boot.py`) executed against a PostgreSQL 18 (`testcontainers`) + Redis 7.4 database
**When** dynamic SQL introspection queries `information_schema.tables` (`public`, `dbos`) and `pg_constraint`
**Then** no Alembic-created table is orphaned from the purge/protection strategy, zero `DISABLE TRIGGER` is used, `ON DELETE RESTRICT` constraints and append-only triggers (`audit_ledger`, `blackboard_snapshots`) remain intact, Redis reaches `DBSIZE == 0`, and core seeds `connector_schemes` & `catalog_items` remain intact.

**Given** the Vitest transport (`vitestFetchTransport` / `openApiRequestValidator.ts`) validated against `packages/api-client/openapi.json` and source code `apps/web/src/**` + `packages/api-client/src/domains/**`
**When** a request is issued without a non-empty `Authorization: Bearer <non-empty>` header to an operation declaring `security` in `openapi.json`, or when an application file directly calls `fetch(` or `new EventSource(`
**Then** `vitestFetchTransport` immediately rejects the call with `HTTP 401 application/problem+json` (proven in `vitest-transport-fail-closed-openapi.test.ts`), and the AST / ESLint audit immediately fails on any `fetch(` / `new EventSource(` bypass outside `packages/api-client/src/helpers.ts`.

**Given** the frontend (`apps/web/src/__tests__/`) and Python (`tests/unit/test_e2e_sql_coverage_audit.py`) AST guards
**When** audits run across `100%` of `apps/web/src/**`, `apps/web/src/i18n/locales/`, `docs/help/`, and the `55` `test(...)` blocks of the `24` `apps/web/e2e/*.spec.ts` specs
**Then** any silent `catch {}` / `.catch(() => ...)`, any phantom constant (`DEFAULT_HUMAN_PROFILE`, `GENERAL_SECTIONS_*`, parallel onboarding counter), any structured jargon string (`\bHTTP\s+[45]\d\d\b`, `@\d+\.\d+\.\d+`, `\b[A-Z]{3,}\s*→\s*[A-Z]{3,}\b`, `\(Esc\)`, multi-segment `SCREAMING_SNAKE_CASE`), and any alibi SQL query (`SELECT 1` or out-of-domain table) is automatically rejected, and `100%` of the `55` E2E blocks check at least one business-domain PostgreSQL 18 table.

**Given** the Direction C geometry contracts (`layoutGeometryAssertions.ts`) and `captureMilestoneScreenshot` (`< 440 KB`) wired into `shell.spec.ts` and `11-screens-smoke-without-server-errors.spec.ts` under `--project=desktop-cockpit` (`1440×900`)
**When** the **Mandatory Desktop Canary Chain** and then the **Desktop V0 Reconnaissance Run** (`24` specs / `55` Desktop scenarios) execute
**Then** `/cockpit` renders `<= 3` blocks, Zone 1 / Zone 2 / Onboarding have zero truncation, `<= 1` visible space selector exists on Desktop, `<= 1` cancel/close button appears per dialog, `0` `placeholder` contains `•`, Zone 4 genuinely updates with its `4` `DESIGN.md` blocks across `/cockpit -> /assistant -> /spaces`, and all 5 `AD-17` layers are `100%` green before `Story 23.7`.

---

### Story 23.7: Full Desktop Playwright E2E Campaign Epic 23 (`--project=desktop-cockpit`), Final-State PNG Captures (`55/55`), Exhaustive Summary & Sally × Winston Cross-Audit

As a UX Designer (`Sally`), Architect (`Winston`) & Tech Lead (`Amelia`),
I want to run without application code tweaks the entire **Desktop** Playwright E2E campaign (`--project=desktop-cockpit`, `1440×900`, `24` specs, `55` Desktop scenarios of which `52` execute and `3` `mobile-only` are skipped, `--retries=0 --max-failures=0 --timeout=35000`, `0` `ORCIA_E2E_SEED_FIXTURES`) after `100%` green validation of `23.1`..`23.5` + `23.6a` across the 5 `AD-17` layers and the Desktop V0 Reconnaissance Run into `docs/implementation-artifacts/e2e-campaign-epic-23/`, archive `playwright-results.json`, `manifest.jsonl`, and `100%` of final-state PNG captures (`55/55` Desktop, `< 450 KB` per file), write the exhaustive summary `bilan-execution-tests-e2e-epic-23.md`, conduct the **Sally (UX) × Winston (Architecture)** cross-audit (`notes-audit-sally-ux.md`, `notes-audit-winston-architecture.md`, `synthese-remediation-sally-winston-epic-23.md`), switch `PLAYWRIGHT_RESULTS_PATH` in `infra/scripts/uj_e2e_coverage.py`, and honestly update `docs/product/capabilities.yaml` (keeping `CAP-042` Mobile Companion `failed_e2e` with `e2e_remediation_ref: "ACTION_ITEM-23.6"`),
So that 100% of User Journeys (`UJ-1`..`UJ-20`) and Desktop capabilities (`61/62` `feature` + `3/3` `foundation`) have irrefutable runtime and visual evidence with zero cosmetic masking (`P0-UX-2`, `AD-17`, `NFR-TEST-1`, `GEMINI.md` §5).

**Dependencies:** Complete `100%` green closure across the 5 `AD-17` layers of `Stories 23.1`..`23.5` and `Story 23.6a`. Precedes `Story 23.8`.
**CAPs covered:** Real Desktop runtime verification of `61 / 62` `feature` capabilities + `3 / 3` `foundation` (`CAP-001`..`CAP-203`), with `CAP-042` remaining `failed_e2e` toward `ACTION_ITEM-23.6`.
**Impacted files:** `docs/implementation-artifacts/e2e-campaign-epic-23/playwright-results.json`, `docs/implementation-artifacts/e2e-campaign-epic-23/manifest.jsonl`, `docs/implementation-artifacts/e2e-campaign-epic-23/screenshots/**/*.png`, `docs/implementation-artifacts/e2e-campaign-epic-23/bilan-execution-tests-e2e-epic-23.md`, `docs/implementation-artifacts/e2e-campaign-epic-23/notes-audit-sally-ux.md`, `docs/implementation-artifacts/e2e-campaign-epic-23/notes-audit-winston-architecture.md`, `docs/implementation-artifacts/e2e-campaign-epic-23/synthese-remediation-sally-winston-epic-23.md`, `infra/scripts/uj_e2e_coverage.py`, `docs/product/capabilities.yaml`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/23-7-campagne-e2e-integrale-captures-png-bilan-et-audit-croise-sally-winston-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** `Stories 23.1`..`23.5` and `23.6a` closed `100%` green across the 5 `AD-17` layers and the `orcia_e2e` stack (PostgreSQL 18 + `pgvector`, Redis 7.4, FastAPI, Vite SPA, `DeterministicCassetteLLM` `$0`, without `ORCIA_E2E_SEED_FIXTURES`) ready for a frozen campaign
**When** the full Desktop Playwright campaign (`--project=desktop-cockpit`, `24` specs, `55` Desktop `1440×900` scenarios, `--retries=0 --max-failures=0 --timeout=35000`) runs without any code changes into `docs/implementation-artifacts/e2e-campaign-epic-23/`
**Then** all raw artifacts are archived (`playwright-results.json`, `manifest.jsonl` with `55` Desktop entries, `55/55` final-state PNG captures under `screenshots/**/*.png` sized `< 450 KB` per file), and `e2e-campaign-epic-22/` remains intact as a historical archive.

**Given** the raw artifacts of `e2e-campaign-epic-23/`
**When** the factual summary and **Sally × Winston** cross-audit are conducted on the `55` Desktop scenarios (`52` executed + `3` `mobile-only` skipped)
**Then** `bilan-execution-tests-e2e-epic-23.md` inventories exact results (expected `52` `passed`, `0` `failed`, `0` `timedOut`, `3` `skipped` `mobile-only`, delta vs Epic 22), `notes-audit-sally-ux.md` evaluates the Desktop PNG captures (Direction C, WCAG contrasts, legibility, FR language), `notes-audit-winston-architecture.md` checks `AD-1`..`AD-24` & PG18 SQL compliance, and `synthese-remediation-sally-winston-epic-23.md` logs any residual failure or `P0`/`P1` gap (or confirms `0` `P0`/`P1` gaps, tracing `CAP-042` to `ACTION_ITEM-23.6`).

**Given** the real results of `docs/implementation-artifacts/e2e-campaign-epic-23/playwright-results.json`
**When** `PLAYWRIGHT_RESULTS_PATH` in `infra/scripts/uj_e2e_coverage.py` switches to `e2e-campaign-epic-23/playwright-results.json`, `docs/product/capabilities.yaml` is updated, and `pnpm site:sync && pnpm site:check` runs
**Then** every Desktop capability whose associated specs are `100%` green transitions to `verification: runtime` (updated `verified_at`, `e2e_remediation_ref` removed), **`CAP-042` honestly remains `verification: failed_e2e` with `e2e_remediation_ref: "ACTION_ITEM-23.6"`**, any other still-failing capability remains `failed_e2e`, and `pnpm site:check` as well as `tests/unit/test_uj_e2e_coverage_gate.py` pass with `0` errors.

---

### Story 23.8: Epic 23 Closure, Conditional Outcome (`52/52` Desktop PASS & `0` `P0`/`P1` $\rightarrow$ Without Empty Epic 24) & Optional Epic 24 Initialization

As a Tech Lead (`Amelia`) & Architect (`Winston`),
I want to evaluate the `Story 23.7` exit condition on `--project=desktop-cockpit` (`52/52` Desktop PASS and `0` `P0`/`P1` gaps in `synthese-remediation-sally-winston-epic-23.md`) so as to directly close Epic 23 (`epic-23: done`) **without creating an artificial empty Epic 24** when the nominal target is met (with `CAP-042` linked to `ACTION_ITEM-23.6`), and activate the **Epic 24** initialization workflow (Tech Lead reports `24-1..24-K`, `sprint-change-proposal-2026-11-19-epic-24-remediation-plan.md`, `tests/unit/test_epic23_to_epic24_traceability.py`) **only if** a Desktop failure (`> 0`) or a `P0`/`P1` gap (`> 0`) remains in `Story 23.7`,
So that Epic 23 closes cleanly without bureaucratic debt while guaranteeing `100%` traceability if a real remnant must be handled in Epic 24 (`GEMINI.md` § Policy, `AD-17`).

**Dependencies:** Depends on `Story 23.7`. Closes Epic 23.
**CAPs covered:** `none (documentation governance & Epic 23 closure — links CAP-042 to ACTION_ITEM-23.6 and, only if residual Desktop failure or P0/P1 gap exists, initializes Epic 24)` — classification: `doc`.
**Impacted files:** `docs/implementation-artifacts/sprint-status.yaml` (`23-8-...: done`, `epic-23: done`), `docs/implementation-artifacts/tech-lead-reports/23-8-...-tech-lead-report.md` (+ `README.md`), `docs/product/capabilities.yaml`, `tests/unit/test_epic22_to_epic23_traceability.py` *(and only if `P0`/`P1` remnant or Desktop failure > 0: `24-1..24-K`, `sprint-change-proposal-2026-11-19-epic-24-remediation-plan.md`, `epics.md` `Epic 24`, `test_epic23_to_epic24_traceability.py`)*.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/23-8-rapports-tech-lead-plan-correction-global-et-initialisation-epic-24-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** `Story 23.7` completed with **`52/52` Desktop PASS (`0` failed, `0` timedOut, `3` skipped `mobile-only`)** and **`0` `P0`/`P1` gaps** in `synthese-remediation-sally-winston-epic-23.md`
**When** `Story 23.8` verifies final traceability and closes Epic 23
**Then** `epic-23` transitions to `done`, `CAP-042` remains cleanly linked to `ACTION_ITEM-23.6`, **no artificial empty Epic 24 is created**, and `test_epic22_to_epic23_traceability.py`, `check_implementation_docs.py`, as well as `pnpm site:sync && pnpm site:check` pass with `0` errors.

**Given** a potential Desktop failure (`> 0`) or `P0`/`P1` gap (`> 0`) noted in `bilan-execution-tests-e2e-epic-23.md` or `synthese-remediation-sally-winston-epic-23.md`
**When** the Tech Lead runs GitNexus impact analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`) on the affected symbols
**Then** all findings are grouped into `K` coherent batches (`Story 24.1`..`Story 24.K`), each equipped with a pre-implementation Tech Lead report (`24-1..24-K`), the master plan `sprint-change-proposal-2026-11-19-epic-24-remediation-plan.md`, full initialization in `epics.md`/`sprint-status.yaml`/`capabilities.yaml`, and `tests/unit/test_epic23_to_epic24_traceability.py`, with `100%` bidirectional traceability before setting `epic-23: done`.

---
