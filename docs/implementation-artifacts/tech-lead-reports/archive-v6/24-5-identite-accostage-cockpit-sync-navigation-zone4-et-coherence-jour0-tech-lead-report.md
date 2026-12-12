# Tech Lead Report — Story 24.5: Cockpit Accostage Identity, Zone 4 Navigation Sync & Day 0 Consistency

- **Story:** `24-5-identite-accostage-cockpit-sync-navigation-zone4-et-coherence-jour0` (Epic 24 — Wave 1 `P1/P2`)
- **Date:** 2026-11-20
- **Status:** Done (`done`)
- **Master Plan:** [`sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md)
- **Remediated References:** `REM24-08`, **`USER24-BUG-2`** | Findings `UX23-07` (`P1`), `UX23-09` (`P1`), `UX23-15` (`P2`) | Diagnostic `ARCH24-09`
- **Capability(ies) (`capabilities.yaml`):** `CAP-050`, `CAP-067` (`2` Desktop `failed_e2e` capabilities — plus non-regression protection on `CAP-005`, `CAP-060`, `CAP-061`, `CAP-064`, `CAP-068` already `runtime`)
- **Classification:** `ux` (Day 0 cockpit identity, Zone 4 routing, breadcrumbs & pre-admin lock)

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context & Acceptance Criteria
Several user orientation defects and Day 0 inconsistencies (`P1`/`P2`) persist in the Direction C shell and bootstrap guards:
1. **Incorrect `platformAdmin` identity in Accostage (`UX23-07`):** `apps/web/src/features/cockpit/index.tsx:207-209` passes `authDisplayName` as `platformAdmin` to `ProgressiveDay0AccostageService` / accostage component, attributing the platform administrator role to every non-admin user. Moreover, displayed accostage milestones are not filtered by the role's effective permissions.
2. **Desynchronized navigation, Zone 4 & breadcrumbs (`UX23-09`, `ARCH24-09`):**
   - `/inbox` has no dedicated entry in `_contextualHelpSections.ts:242` (`docs/help/{fr,en}/inbox.md` missing), preventing Zone 4 from accurately reflecting the route.
   - `/showcase` does not highlight `help` in the sidebar (`shellPresets.ts` `310` L).
   - `/organization` depends on a hidden parent `Configuration` in the breadcrumb, and `[Space]` is not dynamically injected into `buildShellBreadcrumbItems`; the `/spaces` breadcrumb is duplicated with a redundant active-pack footer; `/settings` overflows its `6` tabs onto two lines.
3. **Day 0 consistency & admin modal (`UX23-15`, `ARCH24-09`):** `Mes Espaces` is not uniformly locked at Day 0 before the initial administrator is configured, and `FirstBootAdminSetupModal.tsx` (`262` L) does not make its non-closable/blocking nature explicit enough during first boot.
4. **Broken link on `1. Compte Admin` milestone (`USER24-BUG-2`):** in `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py:55-61` and `apps/web/src/components/platformSetupAccostage.ts:91-97`, the `first-admin` milestone (`1. Compte Admin`) points to `"/welcome-setup"`, a non-existent route in `apps/web/src/router.tsx`, triggering `Not Found` when clicked from the Cockpit. This target must be fixed to `"/profile"` post-admin (`"/cockpit"` at pre-admin Day 0) and all 6 milestones must point to real routes in `router.tsx`.

**Acceptance Criteria:** exact display of the real platform administrator (never a standard user's `authDisplayName`), backend + UI filtering of Accostage milestones by permissions, valid navigation without `Not Found` when clicking `1. Compte Admin` and all 6 milestones (`USER24-BUG-2`), dedicated Zone 4 help for `/inbox` (`fr`/`en`), clean breadcrumbs on `/organization`, `/spaces`, and `[Space]`, `6` `/settings` tabs on `1` line, and uniform pre-admin locking of `Mes Espaces`.

### 1.2 GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
- `ProgressiveDay0AccostageService` (`packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py`): `impactedCount: 261`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 242`, `d=2: 19`, `processes_affected: 32`, `modules_affected: 20`).
- `ContextualHelpResolutionService` (`packages/orcia-core/src/orcia_core/catalog/contextual_help.py:74`): `ambiguous` (`totalCandidates: 4`, `maxImpactedCount: 261`, `maxRisk: "CRITICAL"`, `direct: 242`).
- Direct inspection: `apps/web/src/components/shellPresets.ts` (`310` L), `apps/web/src/components/_contextualHelpSections.ts` (`272` L), `apps/web/src/components/ShellContainer.tsx` (`378` L), `apps/web/src/features/cockpit/index.tsx` (`272` L), and `FirstBootAdminSetupModal.tsx` (`262` L).

### 1.3 Refactoring Opportunities & Size Control (`< 350` L)
- **Mandatory split of `ShellContainer.tsx` (`378` L > `350` L):** extract breadcrumb construction (`buildShellBreadcrumbItems` + `[Space]` context) and Zone 4 wiring into dedicated modules/hooks under `apps/web/src/components/` to bring `ShellContainer.tsx` under `< 280` L.
- **Unification of Zone 4 help slugs:** align `_contextualHelpSections.ts` with `ContextualHelpResolutionService` to guarantee deterministic `route -> docs/help/{fr,en}/<route>.md` mapping.

---

## 2. Implementation Plan

### 2.1 Data Layer & Alembic / PostgreSQL 18 Migrations
- No PG18 schema migration needed; reuse existing identity/bootstrap tables and help article catalog (`catalog_items`). Verify that `ProgressiveDay0AccostageService` reads the initial administrator from PG18 and that the new `docs/help/{fr,en}/inbox.md` articles are properly indexed on seed/sync.

### 2.2 Hexagonal Core (`orcia-kernel` / `orcia-core`) & Workers
1. Extend `ProgressiveDay0AccostageService` (`progressive_accostage.py`) to distinctly return the actual configured `platform_admin` identity (never the current user by default) as well as the list of authorized milestones based on the current role's permissions.
2. Register the `/inbox` route in `ContextualHelpResolutionService` (`contextual_help.py`) and create `docs/help/fr/inbox.md` + `docs/help/en/inbox.md` compliant with the 4 `DESIGN.md` blocks.

### 2.3 FastAPI Backend (`apps/api`) & OpenAPI Contract (`packages/api-client`)
1. Verify accostage status and contextual help response fields (`platform_admin_display_name`, `visible_milestones`, `inbox` help key) in `apps/api/src/orcia_api/schemas/` and `portal_and_help.py`.
2. Regenerate `@orcia/api-client` (`0-diff`) if new typed fields are added to the Accostage response.

### 2.4 Vite + TanStack Router SPA & Design System (`@orcia/ui` / `apps/web`)
1. Fix `progressive_accostage.py:55-61`, `platformSetupAccostage.ts:91-97`, and `apps/web/src/features/cockpit/index.tsx:207-209`: replace the non-existent `"/welcome-setup"` route on `1. Compte Admin` with `"/profile"` post-admin (`"/cockpit"` at pre-admin Day 0) and validate that all `6` milestones correspond to `router.tsx` routes (`USER24-BUG-2`), pass `platformAdmin` from the API (never `authDisplayName`), and hide/filter accostage milestones incompatible with the logged-in role (`UX23-07`).
2. Add the dedicated `/inbox` entry in `apps/web/src/components/_contextualHelpSections.ts:242`, highlight `help` in `shellPresets.ts` (`310` L) on `/showcase`, detach `/organization` from the hidden `Configuration` parent, inject `[Space]` into `buildShellBreadcrumbItems`, and remove the duplicated `/spaces` breadcrumb and redundant active pack footer (`UX23-09`, `UX23-15`).
3. Standardize the `/settings` tab bar to display its `6` tabs on `1` single line at `1440×900`, lock `Mes Espaces` consistently before Day 0 admin creation, and make the mandatory non-closable status explicit in `FirstBootAdminSetupModal.tsx` (`262` L).
4. Split `ShellContainer.tsx` (`378` L $\rightarrow$ `< 280` L).

### 2.5 Verification Strategy & 5 Test Layers (`AD-17`)
- **Layer 1 (Unit >= 90%):** `ProgressiveDay0AccostageService` tests (non-admin role never receives its own name as `platform_admin` and milestones filtered by permissions) + `/inbox` resolution in `ContextualHelpResolutionService`.
- **Layer 2 (Real PG18 `testcontainers` Integration):** accostage endpoint check with standard user vs `platform_admin` and `GET` `/inbox` contextual help resolution (`fr`/`en`).
- **Layer 3 (React Components / Vitest):** tests for `ShellContainer` / `shellPresets` / `buildShellBreadcrumbItems` (`/organization`, deduplicated `/spaces`, `/showcase` `help` highlight, `[Space]`, `/settings` 6 tabs), Vitest test validating that all 6 `buildUnifiedAccostageMilestones` milestones point to existing routes in `router.tsx` (`USER24-BUG-2`), `FirstBootAdminSetupModal`, and pre-admin `Mes Espaces` lock.
- **Layer 4 (Targeted Playwright E2E):** `00-smoke`, `01` (explicit click on `1. Compte Admin` without `Not Found` `USER24-BUG-2`), `02` (Day 0), `04` (Accostage), `07-spaces-org-and-workspace-persistence.spec.ts` (coordinated with `24-7`), and `/inbox` Zone 4.
- **Layer 5 (Static & Security):** `ruff`, `mypy --strict`, `lint-imports`, `pnpm turbo run lint typecheck test`, `pnpm site:check`.

---

## 3. Summary of Changes & Results

> **Status:** Done (`done`) — Validated across all 5 `AD-17` layers with GitNexus re-indexing (`npx gitnexus analyze` + `gitnexus_detect_changes`), full Vitest suite, PG18/Redis `testcontainers` integration, Desktop Playwright (`--retries=0`), and `pnpm site:sync && pnpm site:check` synchronization.

### 3.1 Summary Table of Developed and Modified Files

| File / Component | Change Made | Status |
|---|---|---|
| `packages/orcia-core/src/orcia_core/bootstrap/{progressive_accostage.py,__init__.py,_internal/sql_first_user_guard.py}` | Replaced `"/welcome-setup"` $\rightarrow$ `"/profile"` on `first-admin` (`ACCOSTAGE_SIX_MILESTONES`, `USER24-BUG-2`), added `AccostageVisibleMilestone` & `is_accostage_milestone_accessible`, exposed `platform_admin_display_name` & role-filtered `visible_milestones`, strict filter `AND platform_role = 'PLATFORM_ADMIN'` in `get_first_platform_admin_from_postgres18` | `Done` |
| `apps/api/src/orcia_api/{schemas/bootstrap.py,routers/bootstrap_accostage.py}` & `packages/api-client/` | Added `AccostageMilestoneItem`, `platform_admin_display_name`, and `visible_milestones` on `AccostageStatusResponse`, optional `_resolve_optional_caller_role` resolution, OpenAPI (`0-diff`) & TypeScript client regeneration | `Done` |
| `packages/orcia-core/src/orcia_core/catalog/{contextual_help.py,contextual_help_resolver.py}` & `docs/help/{fr,en}/{inbox,assistant}.md` | Dedicated `/inbox` help sheets (`help-base-inbox-{fr,en}` compliant with 4 `DESIGN.md` blocks), removed `- /inbox` from `docs/help/{fr,en}/assistant.md`, strict priority `/inbox` $\rightarrow$ `help-base-inbox-*` (excluding `help-base-assistant-*`) | `Done` |
| `apps/web/src/components/{_contextualHelpSections.ts,_contextualHelpSectionsEn.ts,contextualHelpCatalog.ts}` | Standalone `/inbox` FR/EN mapping in `SECTIONS_BY_ROUTE_{FR,EN}`, `normalizeCanonicalHelpRoute`, and `contextualHelpCatalog.ts` | `Done` |
| `apps/web/src/components/{platformSetupHydration.ts,platformSetupAccostage.ts}`, `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` & `apps/web/src/features/cockpit/index.tsx` | Target route `first-admin` $\rightarrow$ `summary.adminCreated ? "/profile" : "/cockpit"`, UI milestone filtering by `roles`, `readOnlyObserver`, and `visibleMilestoneKeys`, added `canConfigurePlatform` (hides Step 2 for non-admins), strict forwarding of real `platformAdmin` (`accostageCounts?.platformAdminDisplayName ?? platformAdmin?.displayName ?? null`, never `authDisplayName`) | `Done` |
| `apps/web/src/components/{ShellContainer.tsx,shellPresets.ts,shellBreadcrumbBuilders.ts,shellBreadcrumbAndScope.ts,ShellSidebarFooter.tsx,shellZone4HelpWiring.tsx}` | Split `ShellContainer.tsx` (`378` L $\rightarrow$ `269` L) via `shellBreadcrumbBuilders.ts` (`179` L), `shellBreadcrumbAndScope.ts` (`199` L), `shellZone4HelpWiring.tsx` (`106` L), and `ShellSidebarFooter.tsx` (`89` L); `/showcase` activates `help`, `/organization` detached when `Configuration` is hidden, `[Space]` injected on scoped routes, dedicated `/inbox` Zone 4 | `Done` |
| `apps/web/src/features/workspaces/WorkspaceStudioCardsAndDetailView.tsx`, `apps/web/src/routes/{SettingsPacksSection.tsx,settings.tsx}`, `FirstBootAdminSetupModal.tsx`, `FourZoneSidebarRail.tsx`, `tokens-shell.css` | Removed duplicated `workspace-sources-breadcrumb` and `pack-row-*` footer; `6` `/settings` buttons with `flexWrap: "nowrap"` on `1` line; `FirstBootAdminSetupModal` without `Fermer` button (`hideHeaderCloseButton={true}`) + `first-boot-admin-mandatory-badge`; uniform locking of `Mes Espaces` & disabled entries at Day 0 | `Done` |
| 5-layer QA suites (`tests/unit/test_story_24_5_accostage_and_inbox_help.py`, `tests/integration/test_story_24_5_accostage_and_inbox_help_postgres18.py`, `apps/web/src/__tests__/story-24-5-accostage-routes-navigation-and-day0.test.tsx`, `day0-modal-*`, `story-18-1-*`, `i18n-and-shell.test.tsx`, `four-zone-shell-and-cockpit.test.tsx`, `apps/web/e2e/{01,15,21,shell}.spec.ts`) | Verified 6-milestone contract vs `router.tsx` (`USER24-BUG-2`), `platformAdmin` identity & per-role permission filtering (`PLATFORM_ADMIN`, `BU_LEAD`, `TEAM_LEAD`, `CONTRIBUTOR`, `SECOPS`, `READ_ONLY_OBSERVER`), PG18 `/inbox` resolution, `/showcase`, `/organization`, `[Space]`, `/settings` 1-line navigation, and Day 0 locking | `Done` |

### 3.2 Metrics, Coverage & `AD-17` 5-Layer Validation

- **Layers 1a & 2 (Python unit + PG18/Redis `testcontainers` integration on `create_app()` without `dependency_overrides`):**
  - `.venv/bin/pytest -o addopts="" --import-mode=importlib tests/unit/test_story_24_5_accostage_and_inbox_help.py tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py tests/unit/test_contextual_help_route_resolution.py tests/unit/test_epic_9_story_9_5_contextual_help.py tests/unit/test_gemini_argon_provider_adapter.py tests/integration/test_story_24_5_accostage_and_inbox_help_postgres18.py tests/integration/test_contextual_help_and_accostage_postgres18.py --cov=orcia_core.bootstrap.progressive_accostage --cov=orcia_core.bootstrap._internal.sql_first_user_guard --cov=orcia_core.catalog.contextual_help --cov=orcia_core.catalog.contextual_help_resolver --cov=orcia_api.routers.bootstrap_accostage --cov-report=term-missing --cov-fail-under=90` $\rightarrow$ **`82 passed`**, combined coverage **`91.17%`** (`progressive_accostage.py` `99%`, `sql_first_user_guard.py` `98%`, `contextual_help_resolver.py` `98%`, `contextual_help.py` `95%`, `bootstrap_accostage.py` `78%`).
  - Post-secrets-annotations unit rerun: `.venv/bin/pytest tests/unit/test_story_24_5_accostage_and_inbox_help.py -q` $\rightarrow$ **`14 passed`**.
- **Python Static, Architecture & Security:**
  - `.venv/bin/ruff check .`: **PASS** (`All checks passed!`); `.venv/bin/ruff format --check .`: **PASS** (`1313 files already formatted`).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **PASS** (`Success: no issues found in 574 source files`).
  - `.venv/bin/lint-imports`: **PASS** (`Contracts: 5 kept, 0 broken`, `617 files`).
  - `.venv/bin/python scripts/export_openapi.py --check`: **PASS** (`0-diff`).
  - `.venv/bin/pre-commit run detect-secrets --files ...` (all Story 24.5 files): **Passed**.
- **Layer 1b (Vitest & Monorepo TypeScript):**
  - `pnpm turbo run lint typecheck test`: **PASS (`9 successful, 9 total`)** — `@orcia/api-client`: `3 files / 20 tests`; `@orcia/ui`: `33 files / 131 tests`; `@orcia/web`: `60 files / 237 tests` (including `story-24-5-accostage-routes-navigation-and-day0.test.tsx`, `e2e-testids-sync-audit.test.ts`, and the 4 adjusted suites).
- **Layer 5 (Real Playwright E2E `--project=desktop-cockpit --retries=0`, `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-story-24-5`):**
  - `pnpm --filter @orcia/web exec playwright test shell.spec.ts 00-stack-smoke.spec.ts 01-day0-boot-and-f5-persistence.spec.ts 02-assistant-streaming-and-folders.spec.ts 04-multi-actor-claim-sse.spec.ts 15-organization-iam-secops-inbox-and-observer.spec.ts 21-assistant-citations-v5-audit-help-showcase.spec.ts --project=desktop-cockpit --retries=0` $\rightarrow$ **`21 passed` (`0 failed`, `4.0m`)** — includes real click on `accostage-milestone-first-admin` to `/profile` (`USER24-BUG-2`), `Mes Espaces` locked at Day 0, non-closable admin modal, dedicated `/inbox` Zone 4, `/showcase` $\rightarrow$ `eight-menu-item-help` active, and 6 `/settings` tabs on 1 line.
- **GitNexus & Documentation / Governance:**
  - `npx gitnexus analyze`: `41,172 nodes | 186,753 edges | 704 clusters | 1492 flows`.
  - `gitnexus_detect_changes(repo: "/home/romain/Documents/Projects/ORCIA", scope: "all")`: `changed_count: 20`, `changed_files: 37`, `affected_count: 1492`, `risk_level: "critical"`.
  - `scripts/check_implementation_docs.py`, `lint_spine.py`, `pnpm site:sync && pnpm site:check`, and `tests/unit/test_epic23_to_epic24_traceability.py` validated.
