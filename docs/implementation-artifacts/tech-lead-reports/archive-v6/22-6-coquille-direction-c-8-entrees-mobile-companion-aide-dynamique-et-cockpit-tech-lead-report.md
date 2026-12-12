# Story 22.6 — Direction C `8`-Entry Shell, Mobile Companion `< 768px`, Dynamic Route-Based Contextual Help (`docs/help/`) & Cockpit `<= 3` Blocks

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `22-6-coquille-direction-c-8-entrees-mobile-companion-aide-dynamique-et-cockpit` (`Epic 22` — Wave 2)
- **Capability(ies)**: `CAP-068` (primary `failed_e2e` anchor on `22-6`); Direction C & Mobile compliance restoration on `CAP-042`, `CAP-060`, `CAP-061`, `CAP-064`, `CAP-065`, `CAP-067`, `CAP-071`, `CAP-074`, `CAP-075`, `CAP-200`, `CAP-203` — classification: `ux`
- **Author / Context**: `bmad-architect-worker` (Story 21.9 pre-implementation initialization) — Resolves remediation streams **`REM-17`**, **`REM-18`**, **`REM-19`**, **`REM-20`**, and **`REM-21`** (`synthese-remediation-sally-winston-epic-21.md`, `UX-COCKPIT-DAY0-01`). Covers `FR-1`, `FR-3`, `FR-23`, `FR-28`, `FR-32`, `FR-33`, `UX-DR1`, `UX-DR2`, `UX-DR13`, `UX-DR16`, `NFR-A11Y-1`, `UJ-8`, `UJ-13`, `UJ-14`, `UJ-17`, `UJ-20`.
- **Associated Commits**: `Pending implementation (initialized on 575cf4a)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Unwired Mobile Companion `< 768 px` & overflows masked by `overflow-x: hidden` (`REM-17`, `REM-18`)**:
  - `MobileCompanionView.tsx` has **`0` imports in `apps/web/src/`**. At `390×844`, `FourZoneDirectionCShell` continues to render the icon sidebar (`~72 px`) and a `TopHeaderBar` broken across 4 lines.
  - `tokens.css:944-953` applies `overflow-x: hidden; max-width: 100vw;` on `html, body`, masking blatant overflows (`<select>` on `/activity`, clipped `Ouvrir Mon Assistant →` button on `/cockpit`, clipped admin card on `/configuration`) behind falsely green (`PASSED`) `05-mobile-companion` and `12-finops` tests.
  - On mobile `/assistant` (`02-assistant` falsely green `PASSED`), the generated assistant response is invisible in the viewport and the input area breaks across `4` stacked rows.
- **Right-hand Contextual Help frozen on `@1.1.0` + fake `Chef1` / `aqwZSX` examples (`REM-19`)**:
  - `ShellContextualHelpColumn.tsx:55` calls `pack="core"`; lacking a seeded record for each route, `contextual_help.py:675-681` falls back to `docs/help/fr/spaces-sources.md @1.1.0` (`Connecter et synchroniser...`) on almost every route (`/assistant`, `/processes`, `/finops`, `/profile`, `/ontology`, `/help`), and `_contextualHelpSections.ts:139,185` exposes `Chef1` and `aqwZSX`.
- **`11`-entry vs `8`-entry Sidebar drift (`DESIGN.md`), double selector & Breadcrumb (`REM-20`)**:
  - `FourZoneSidebarRail.tsx:107-198` and `ShellSidebarFooter.tsx:55-66` display `11` entries (`Coûts & Activité`, `Documentation`, `Glossaire`, `Mon Organisation`, `Journal d'Activité`) instead of the `8` entries from `DESIGN.md` (`Cockpit`, `Mon Assistant`, `Mes Processus`, `Mes Agents`, `Mes Espaces`, `FinOps`, `Configuration`, `Aide`).
  - `shellPresets.ts:88,96` leaves `Cockpit` active on `/profile` and `/help`. `TopHeaderBar` only has a flat dropdown with no breadcrumb trail and no stacked `Équipe / BU` + `Espace` double selector.
- **Cockpit Hick's Law `> 3` blocks, post-admin `Accostage` bug & `"LOCK TABLE users IN EXCLUSIVE MODE"` (`REM-21`)**:
  - `CockpitFeaturePanel` stacks `6` blocks; `ProgressiveDay0AccostageBanner.tsx:66,176-245` initializes `adminCreated = false` in `useState` (leaving *Step 1* open after admin creation), checks *Step 2* with `0` `org_units`, literally displays `"LOCK TABLE users IN EXCLUSIVE MODE"` (`L243`) and `1/5` without the word `Accostage`, while stacking long purple/amber cards directly onto the Cockpit.
- **PNG screenshots illustrating these defects (including on `PASSED` screens)**:
  - `01-day0-boot` Mobile (broken `TopHeaderBar`, left sidebar, clipped button): [PNG](../e2e-campaign-epic-21/screenshots/01-day0-boot-and-f5-persistence/mobile-companion--le-premier-administrateur-cree-survit-a-un-f5-sans-localstorage-rehydratation-postgresql--passed.png)
  - `02-assistant` Mobile (invisible response + 4-row input): [PNG](../e2e-campaign-epic-21/screenshots/02-assistant-streaming-and-folders/mobile-companion--un-tour-d-assistant-traverse-le-navigateur-l-api-et-la-cassette-llm-0-et-affiche-une-rep--passed.png)
  - `05-mobile-companion` Mobile (`/configuration` open without Desktop-only banner): [PNG](../e2e-campaign-epic-21/screenshots/05-mobile-companion-and-rgaa/mobile-companion--aucun-debordement-horizontal-sur-mobile-une-fois-la-plateforme-initialisee--passed.png)
  - `12-finops` Mobile (`<select>` overflowing right on `/activity`): [PNG](../e2e-campaign-epic-21/screenshots/12-finops-and-audit-provenance/mobile-companion--mobile-finops-et-activity-s-affichent-sans-debordement-horizontal-ni-erreur-serveur--passed.png)
  - `14-auth` #1 (`/organization` `Chef1`/`aqwZSX`): [PNG](../e2e-campaign-epic-21/screenshots/14-auth-2fa-account-and-profile/desktop-cockpit--mot-de-passe-temporaire-d-un-compte-invite-force-le-renouvellement-et-persiste-dans-user--timedOut.png)
  - `11-screens-smoke` #1 (`/profile` with `Cockpit` active): [PNG](../e2e-campaign-epic-21/screenshots/11-screens-smoke-without-server-errors/desktop-cockpit--chaque-ecran-authentifie-se-charge-au-jour-0-sans-erreur-http-4xx-5xx-ni-banniere-d-erre--passed.png)
  - `shell` #1 Desktop (11 menus + 6 Cockpit blocks): [PNG](../e2e-campaign-epic-21/screenshots/shell/desktop-cockpit--presente-les-4-zones-masque-parametres-tant-qu-aucun-platform-admin-n-est-connecte-et-l---passed.png)

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `FourZoneDirectionCShell` (`packages/ui/src/primitives/FourZoneDirectionCShell.tsx:137-339`): **`impactedCount: 281`**, risk **`CRITICAL`** (`direct: 118`, `d=2: 122`, `d=3: 41`, `processes_affected: 33`).
  - `MobileCompanionView` (`packages/ui/src/primitives/MobileCompanionView.tsx`): **`0` imports in `apps/web/src/`** (component ready in `@orcia/ui` but never wired).
- **Affected PostgreSQL 18 Tables**: `catalog_items` (`HELP_ARTICLE`), `kb_chunks`, `platform_settings`, `users`, `org_units`, `workspaces`, `user_preferences`.
- **Refactoring & File Size Opportunities**:
  - Extract `useResponsiveBreakpoint()` in `@orcia/ui` to unify `DESKTOP >= 1280px` / `LAPTOP 768..1279px` / `MOBILE < 768px`.
  - Keep `FourZoneDirectionCShell.tsx` under `< 350` lines by delegating Mobile `< 768px` rendering to `MobileCompanionView` + `MobileBottomTabBar`.
  - Manage the `docs/help/{fr,en}/*.md` help article seeder via `bootstrap/seeder.py` + `ContextualHelpResolutionService` without duplicating per-route resolvers.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No new table required (`catalog_items` with `idx_catalog_help_routes` from `0023` already exists). Update the Markdown seeds/articles `docs/help/{fr,en}/*.md` loaded idempotently into PG18 (`item_type = 'HELP_ARTICLE'`).

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/catalog/contextual_help.py` (`REM-19`):
  - Remove the arbitrary fallback to the first pool article (`spaces-sources.md @1.1.0`) when the route does not match.
  - Resolve by exact route match (`/cockpit`, `/assistant`, `/processes`, `/agents`, `/spaces`, `/workspaces`, `/finops`, `/activity`, `/settings`, `/organization`, `/profile`, `/ontology`, `/gates`, `/help`) or return a dedicated contextualized `module-overview` article.
- Enrich `docs/help/{fr,en}/*.md` to cover **100 % of canonical routes** in the strict format (*What this screen does / In N steps / A real example / Common pitfalls*), without ever containing `Chef1` or `aqwZSX`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/portal_and_help.py` & `bootstrap_accostage.py`:
  - Expose the contextualized help sheet via `GET /api/v1/help/resolve?route=...&lang=...` (with Redis invalidation `help:route:*`).
  - Return real accostage status from PostgreSQL 18 (`admin_created: users_count > 0`, `org_units_count`, `workspaces_count`, `models_count`) to drive `ProgressiveDay0AccostageBanner`.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- **Mobile Companion `< 768 px` (`REM-17`, `REM-18`)**:
  - Wire `useResponsiveBreakpoint()` in `FourZoneDirectionCShell.tsx`: below `< 768 px`, hide `FourZoneSidebarRail`, condense `FourZoneTopHeaderSection` onto 1 line (`min-w-0`), mount `MobileCompanionView` with a fixed 3-tab bottom bar (`Cockpit`, `Assistant / Arbitrage`, `Décisions`), and display the `Fonctionnalité réservée au poste Desktop` banner on `/settings`, `/organization`, and `/processes/studio/*`.
  - Fix `tokens.css` (`max-width: 100%` on `<select>`, buttons, cards) to eliminate overflows masked by `overflow-x: hidden`.
  - In mobile `/assistant` (`AssistantSpeedSelectorAndStreamView.tsx`), ensure automatic scrolling to the SSE response (`min-h-0 flex-1 overflow-y-auto`) and align the mobile composer cleanly onto 2 lines.
- **Dynamic Help (`REM-19`)**:
  - In `ShellContextualHelpColumn.tsx`, pass the current `route` and `sectionId` to the resolver; purge `Chef1` and `aqwZSX` from `_contextualHelpSections.ts`; make every click on `ⓘ` focus the target section.
- **`8`-entry Sidebar, Double Selector & Breadcrumb (`REM-20`)**:
  - Align `FourZoneSidebarRail.tsx`, `ShellSidebarFooter.tsx`, and `shellPresets.ts` to the **8 `DESIGN.md` entries** (`Cockpit`, `Mon Assistant`, `Mes Processus`, `Mes Agents`, `Mes Espaces`, `FinOps`, `Configuration`, `Aide`).
  - House `Glossaire` under `Mes Espaces` (with a dedicated route reachable via sub-tab/link), `Mon Organisation` under `Configuration` / scoped sub-view, and `Journal d'Activité` as a `FinOps` tab + link from `🔔 Notifications`.
  - Place the stacked Double Selector (`Équipe / BU` + `Espace`) at the top of the sidebar and the clickable Breadcrumb in `FourZoneTopHeaderSection`; stop highlighting `Cockpit` on `/profile` or `/help`.
- **Cockpit `<= 3` blocks & real Accostage (`REM-21`)**:
  - Drive `ProgressiveDay0AccostageBanner.tsx` from PG18 state (`platformAdmin !== null` $\rightarrow$ Step 1 validated/collapsed; `orgUnits.length > 0` $\rightarrow$ Step 2), remove `"LOCK TABLE users IN EXCLUSIVE MODE"` (`L243`), explicitly display `Accostage X/5`, reduce the Cockpit to `<= 3` blocks, and offload long reviews/arbitrations to the dedicated Focus View.

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a / 1b**: `docs/help/` route resolution tests across all routes, `useResponsiveBreakpoint` tests (`< 768px` 3-tab bar, Desktop-only redirect), post-admin `ProgressiveDay0AccostageBanner` tests, `8`-entry Sidebar test without erroneous highlight on `/profile`.
- **Layer 2 (`HTTP ➔ PG18`)**: `GET /api/v1/help/resolve` across all canonical routes; Day 0 vs post-admin accostage status from PG18.
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`)**: SDK compliance and `0` hardcoded hex colors outside `tokens.css`.
- **Layer 5 (Playwright E2E)**: visual and geometric checks on `shell.spec.ts`, `01-day0-boot`, `02-assistant` mobile, `05-mobile-companion`, `11-screens-smoke`, `12-finops` mobile, `21-assistant` #2.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `docs/help/{fr,en}/*.md` (`17` new FR sheets + `17` EN + `spaces-sources.md` update) | Creation / Modification | Full bilingual coverage of canonical routes (`/cockpit`, `/assistant`, `/processes`, `/agents`, `/spaces`, `/workspaces`, `/finops`, `/activity`, `/settings`, `/organization`, `/profile`, `/ontology`, `/gates`, `/catalog`, `/wizards`, `/help`, `/showcase`) in strict `4`-section format, zero `Chef1`/`aqwZSX`. |
| `packages/orcia-core/src/orcia_core/catalog/{contextual_help.py,contextual_help_loader.py,contextual_help_models.py,contextual_help_redis.py,contextual_help_resolver.py,_internal/sql_contextual_help.py}` | Creation / Refactoring | Modular split (`contextual_help.py` `378` L, 4 submodules `< 225` L), exact route matching + explicit fallback to `/help` or `/cockpit` (never `spaces-sources.md @1.1.0`), and PostgreSQL 18 / Redis sync. |
| `packages/orcia-core/src/orcia_core/bootstrap/{__init__.py,_internal/sql_accostage_counts.py}` & `apps/api/src/orcia_api/{dependencies/core_and_lifespan.py,routers/bootstrap_accostage.py,schemas/bootstrap.py}` | Creation / Modification | Real PostgreSQL 18 `AccostagePg18Counts` (`users_count`, `admin_created`, `org_units_count`, `workspaces_count`, `models_count`, `sources_count`) exposed via `GET /api/v1/bootstrap/accostage-status` + regenerated OpenAPI SDK `packages/api-client/{openapi.json,src/generated/schema.ts}` (`0-diff`). |
| `packages/ui/src/hooks/useResponsiveBreakpoint.ts`, `packages/ui/src/primitives/{FourZoneDirectionCShell.tsx,FourZoneShellTypes.ts,FourZoneSidebarRail.tsx,FourZoneTopHeaderSection.tsx,FourZoneHelpAsideColumn.tsx,MobileCompanionBottomBar.tsx,ProgressiveDay0AccostageBanner.tsx,AssistantStickyPromptFooter.tsx,AssistantSpeedSelectorAndStreamView.tsx,ContextualHelpColumnAndCenter.tsx,StreamlinedCockpitView.tsx}` & `packages/ui/src/styles/tokens.css` | Creation / Refactoring | `useResponsiveBreakpoint()` hook (`< 768px` hides Desktop rail, condenses `TopHeaderBar` to 1 line, mounts 3-tab `MobileCompanionBottomBar` and `mobile-desktop-recommended-banner`), sidebar trimmed to the `8` `DESIGN.md` entries (`help` replaces `glossary`) + stacked Double Selector + clickable Breadcrumb, complete removal of `overflow-x: hidden` false positives in `tokens.css`, and removal of `"LOCK TABLE users IN EXCLUSIVE MODE"` in `ProgressiveDay0AccostageBanner.tsx`. |
| `apps/web/src/components/{ShellContainer.tsx,ShellContextualHelpColumn.tsx,ShellSidebarFooter.tsx,_contextualHelpSections.ts,contextualHelpCatalog.ts,platformSetupHydration.ts,platformSetupStore.tsx,shellPresets.ts,shellScopeOptions.ts,useShellContainerState.ts}` & `apps/web/src/features/{cockpit,finops,workspaces}/*`, `apps/web/src/routes/settings.tsx`, `apps/web/src/i18n/locales/shell_and_search_labels.ts` | Modification | Wired `GET /api/v1/help/resolve?route=...`, purged `Chef1`/`aqwZSX` in `_contextualHelpSections.ts`, removed erroneous `Cockpit` highlight on `/profile`/`/help`/`/showcase`, added navigation links `/organization` (from `Configuration`), `/ontology` (from `Mes Espaces`), and `/activity` (from `FinOps` & `🔔 Notifications`), Cockpit structured into `3` blocks (`cockpit-block-accostage`, `cockpit-block-decisions`, `cockpit-block-governance`) with `Accostage X/5` driven by PG18. |
| `tests/unit/test_contextual_help_route_resolution.py`, `tests/integration/test_contextual_help_and_accostage_postgres18.py`, `apps/web/src/__tests__/direction-c-shell-mobile-companion-and-dynamic-help.test.tsx`, realignment of `packages/ui/src/__tests__/*`, `apps/web/src/__tests__/*` & `apps/web/e2e/{shell.spec.ts,05-mobile-companion-and-rgaa.spec.ts}` | Creation / Modification | 5-layer `AD-17` validation (combined coverage `93.44 %`, `878` Python unit/security/eval tests, `create_app()` integration test without overrides on real PG18 + Redis, `298` JS/TS Vitest tests, Desktop/Mobile E2E realignment). |

### 3.2 Quantitative Results, Metrics & Quality
- **Story `22.6` combined test coverage (`unit + PG18 integration`)**: **`93.44 %`** (`482` statements, `12` missed, `158` branches, `30` partial — `--cov-fail-under=90` exceeded: `sql_accostage_counts.py` `100 %`, `contextual_help_models.py` `100 %`, `contextual_help_resolver.py` `98 %`, `contextual_help.py` `94 %`, `sql_contextual_help.py` `92 %`, `contextual_help_redis.py` `91 %`, `contextual_help_loader.py` `90 %`).
- **Python tests**: **`878` tests** (`tests/unit`, `tests/security`, `tests/evals`, including `49` new tests in `test_contextual_help_route_resolution.py` covering all canonical FR/EN routes and the `34+` `docs/help/` sheets) + **`1 passed`** on `tests/integration/test_contextual_help_and_accostage_postgres18.py` (`testcontainers` PG18 + Redis).
- **TypeScript / Vitest tests (`pnpm turbo run lint typecheck test`)**: **`9/9` green tasks** — `@orcia/api-client` **`2/2` files (`13/13` tests)**, `@orcia/ui` **`26/26` files (`110/110` tests)**, `@orcia/web` **`44/44` files (`175/175` tests)** including `direction-c-shell-mobile-companion-and-dynamic-help.test.tsx` (`4/4`).
- **Static quality & Architecture**:
  - `.venv/bin/ruff check .` (`All checks passed!`) & `.venv/bin/ruff format --check .` (`1231 files already formatted`).
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker` (`Success: no issues found in 511 source files`).
  - `.venv/bin/lint-imports` (`Contracts: 5 kept, 0 broken`).
  - `.venv/bin/python scripts/export_openapi.py --check` (`0-diff`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` (`0 findings`, `ok: true`).
  - `gitnexus_detect_changes({scope: "all", repo: "/home/romain/Documents/Projects/ORCIA"})`: `changed_count: 161`, `affected_count: 622`, `changed_files: 55`, `risk_level: "critical"` (post-indexing analysis `36,344` nodes / `63,096` edges).

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a / 1b (Unit & Vitest UI)**:
  - `timeout --kill-after=5s 300s .venv/bin/pytest tests/unit tests/security tests/evals -W ignore -q` (`878` passed tests) and `tests/unit/test_contextual_help_route_resolution.py` (`49` cases covering `/cockpit`..`/showcase` in `fr`/`en`, `0` `Chef1`/`aqwZSX`, `sql_accostage_counts`).
  - `pnpm turbo run lint typecheck test` (`9/9` green tasks, `298/298` JS/TS tests including `direction-c-shell-mobile-companion-and-dynamic-help.test.tsx` `4/4` and `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **Layer 2 (`HTTP ➔ PG18` on real Composition Root without overrides)**:
  - `timeout --kill-after=5s 180s .venv/bin/pytest tests/integration/test_contextual_help_and_accostage_postgres18.py -v` (`1 passed in 20.25s` — `create_app()` via `app.router.lifespan_context(app)` without `dependency_overrides` or manual `app.state.*`, verification of `GET /api/v1/bootstrap/accostage-status` Day 0 `0` users -> post-admin -> `org_units` -> `workspaces` consistent with PG18 `SELECT`, `/api/v1/help/resolve` resolution on `/finops`, `/assistant`, `/profile` verified against `catalog_items` `item_type = 'HELP_ARTICLE'`, Redis cache, and `publish` / `rollback` cycle).
- **Layer 3 (Contracts & Architecture)**: `export_openapi.py --check` (`0-diff`), `lint-imports` (`5/5 kept`), `ruff`, `mypy --strict`, `lint_spine.py` (`0 findings`), `tsc --noEmit` on `apps/web/e2e/{shell,05-mobile-companion-and-rgaa}.spec.ts` (`0` errors).
- **Layer 4 & Security**: Included in `tests/unit tests/security tests/evals` (`878` green tests) + static guard `0` `Chef1`/`aqwZSX` in `docs/help/` and `_contextualHelpSections.ts`.
- **Layer 5 (Playwright E2E)**: Realigned `apps/web/e2e/shell.spec.ts` (`help` instead of `glossary`, verification of mobile bottom bar `mobile-bottom-tab-bar` + drawer `mobile-menu-drawer-toggle` on `mobile-companion`) and `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` (verification of `mobile-desktop-recommended-banner` on `/configuration` and absence of `four-zone-sidebar` below `768 px`; full campaign execution in Wave 4 in `Story 22.9`).
