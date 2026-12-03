# Tech Lead Report — Story 33.5: E2E & Governance Reconciliation, Mobile/RGAA Verification, `capabilities.yaml` Sync & Legacy Flat-Route Shim Retirement

- **Story**: Epic 33 — Story 33.5
- **Date**: 2026-12-02
- **Role**: Orchestrator / Developer Implementation Summary

## 1. Needs Analysis

Story 33.5 completes the Space-Centric Strangler Fig migration (Stories 33.1–33.4) with five hard gates:

1. **Retire all 15 temporary legacy flat-route shims** in `apps/web/src/router.tsx` (`/assistant`, `/inbox`, `/processes`, `/agents`, `/catalog`, `/gates`, `/workspaces`, `/spaces`, `/workspaces/$wsId`, `/workspaces/$wsId/sources`, `/ontology`, `/settings`, `/settings/packs`, `/settings/ai-models`, `/configuration`), remove dead legacy route files, and re-point any remaining internal UI links/navigation callbacks so live flows never hit 404.
2. **Reconcile Desktop (`1440×900`) and Mobile Companion (`390×844`) Playwright specs & Web unit tests** without weakening assertions (`scripts/lint_tests.py` zero net `[removed-assert]`, zero `waitForTimeout`), migrating from retired flat shims and `mobile-bottom-tab-bar` / `eight-menu-item-*` selectors to Space-Centric navigation (`platform-nav-item-*`, `space-nav-item-*`, `sidebar-space-switcher-trigger`, `mobile-menu-drawer-toggle`, `mobile-navigation-drawer`, `GuidanceDrawer`).
3. **Remediate `CAP-042` (`failed_e2e` → `runtime`)** including real `390×844` mobile horizontal overflow fixes in `@orcia/ui` CSS tokens (`.orcia-ds-page-header-actions`, `.orcia-ds-data-card-actions`, `.orcia-ds-tab-strip`) and verified RGAA checks in `05-mobile-companion-and-rgaa.spec.ts`.
4. **Reconcile `docs/product/capabilities.yaml`** (`CAP-042` status `runtime`, remove `e2e_remediation_ref: ACTION_ITEM-23.6`, align `CAP-002`/`CAP-040`/`CAP-043`/`CAP-082` `surfaces:` & `tests:`) and verify `infra/scripts/uj_e2e_coverage.py` + `pnpm site:sync && pnpm site:check`.
5. **Preserve Epic 34 Test-Estate & AGENTS.md invariants** across all Python, TypeScript, Vitest, and Playwright verification suites.

## 2. Implementation Plan

1. **Router & Internal Link Retirement**:
   - Remove `ontologyRoute`, `LegacyFlatRouteShims` import, and all `*ShimRoute` definitions/registrations in `apps/web/src/router.tsx`.
   - Remove the `/settings` route export in `apps/web/src/routes/settings.tsx` (preserving `SettingsHubView` and tab constants for `/admin`) and delete `LegacyFlatRouteShims.tsx`, `catalog.tsx`, `gates.tsx`, `inbox.tsx`, `ontology.tsx`, and `workspaces.tsx`.
   - Update internal navigation targets in `ShellContainer.tsx`, `shellZone4HelpWiring.tsx`, `platformSetupAccostage.ts`, `PackSlotUnboundInlineAlert.tsx`, `features/catalog/index.tsx`, `features/cockpit/index.tsx`, `routes/SettingsOrganizationUnitsBlock.tsx`, `routes/profile.tsx`, and `features/workspaces/sources/WorkspaceSourceAttachModal.tsx`.
2. **Mobile `390×844` Horizontal Overflow Remediation (`CAP-042`)**:
   - Allow `.orcia-ds-page-header-actions` and `.orcia-ds-data-card-actions` to shrink/wrap within `max-width: 100%` and wrap `.orcia-ds-tab-strip` under `@media (max-width: 767px)` in `packages/ui/src/styles/tokens-headers.css`.
3. **Capabilities & Site Catalog Sync**:
   - Update `CAP-042`, `CAP-002`, `CAP-040`, `CAP-043`, and `CAP-082` in `docs/product/capabilities.yaml`, then run `pnpm site:sync && pnpm site:check`.
4. **Unit & E2E Test Migration (Zero Assertion Weakening)**:
   - Update affected Playwright specs and shared support helpers (`firstAdmin.ts`, `authAndOrgHelpers.ts`, `orgAndWorkspace.ts`, `workspaceAndCatalogHelpers.ts`, `processAndAssistantHelpers.ts`, `directionCSobrietyAssertions.ts`, `bilingualI18nHelpers.ts`) and affected `apps/web/src/__tests__/*.test.ts*` files onto canonical Space-Centric routes.
   - Verify with `scripts/lint_tests.py`, `@orcia/ui` + `@orcia/web` typecheck & Vitest, Playwright Desktop + Mobile E2E suites, `pnpm site:sync && pnpm site:check`, and repo gates.

## 3. Summary of Changes

### 3.1 Legacy Flat-Route Shim Retirement & Internal Link Alignment
- **Deleted 6 obsolete route files**: `apps/web/src/routes/LegacyFlatRouteShims.tsx`, `catalog.tsx`, `gates.tsx`, `inbox.tsx`, `ontology.tsx`, `workspaces.tsx`.
- **Retired all 15 flat-route shims** in `apps/web/src/router.tsx` (`/assistant`, `/inbox`, `/processes`, `/agents`, `/catalog`, `/gates`, `/workspaces`, `/spaces`, `/workspaces/$wsId`, `/workspaces/$wsId/sources`, `/ontology`, `/settings`, `/settings/packs`, `/settings/ai-models`, `/configuration`) and removed the `/settings` route export in `apps/web/src/routes/settings.tsx` while preserving `SettingsHubView` and tab constants for `/admin`.
- **Re-pointed live UI navigation targets** onto canonical Space-Centric and `/admin?tab=...` / `/organization?tab=glossary` routes across `ShellContainer.tsx`, `shellZone4HelpWiring.tsx`, `platformSetupAccostage.ts`, `PackSlotUnboundInlineAlert.tsx`, `features/catalog/index.tsx`, `features/cockpit/index.tsx`, `features/inbox/AssistantNoEmbeddingBanner.tsx`, `features/inbox/AssistantReindexingBanner.tsx`, `features/workspaces/WorkspaceSourcesRagTab.tsx`, `features/workspaces/sources/WorkspaceSourceAttachModal.tsx`, `routes/SettingsOrganizationUnitsBlock.tsx`, and `routes/profile.tsx`, plus Day-0 admin redaction hardening in `LoginScreenView.tsx`.

### 3.2 Mobile `390×844` Horizontal Overflow Remediation (`CAP-042`)
- Updated `packages/ui/src/styles/tokens-headers.css` so `.orcia-ds-page-header-actions` and `.orcia-ds-data-card-actions` shrink/wrap within `max-width: 100%` and `.orcia-ds-tab-strip` wraps cleanly under `@media (max-width: 767px)`.

### 3.3 Capabilities, Site Catalog & Stack Config Sync
- Updated `docs/product/capabilities.yaml`: `CAP-042` promoted from `failed_e2e` to `verification: runtime` (`origin_ref: "5-3 + 33-5"`, removing `e2e_remediation_ref: ACTION_ITEM-23.6`), and reconciled `CAP-002`, `CAP-040`, `CAP-043`, and `CAP-082` `surfaces:`/`tests:`.
- Added HMAC webhook secret wiring (`E2E_WEBHOOK_SECRET` / `ORCIA_DEFAULT_WEBHOOK_SECRET`) in `infra/scripts/e2e/e2e_stack_config.py` for signed webhook push in `17-workspace-sources-codegraph-dna-and-ontology.spec.ts`.
- Verified `infra/scripts/uj_e2e_coverage.py --check-static` and `pnpm site:sync && pnpm site:check` (`66/66 live capabilities`, `63/63 functional E2E`, `20/20 UJs`, `296 reports`, `25 routes`, `142 UI primitives`).

### 3.4 Test Migration & Final Verification (Zero `[removed-assert]`, Zero `waitForTimeout`)
- Migrated 25 Playwright specs (`00`–`09`, `11`–`21`, `29`–`31`, `shell.spec.ts`), `helpers/bilingualI18nHelpers.ts`, shared `support/*.ts` helpers, and 52 Web Vitest suites in `apps/web/src/__tests__/` onto Space-Centric routes, Space-scoped Process/Pack workflows, Story 33.2a soft-pack slot bindings (`pack-export-workspace-select`, `"Sources à relier →"`), Story 33.3 reply/action bar selectors, and Mobile `mobile-navigation-drawer` interactions.
- **TypeScript / Vitest**: `pnpm --filter @orcia/ui typecheck && pnpm --filter @orcia/web typecheck && pnpm --filter @orcia/ui lint && pnpm --filter @orcia/web lint` (`exit 0`); `@orcia/ui` `43 passed (165 tests)`; `@orcia/api-client` `4 passed (23 tests)`; `@orcia/web` `117 passed (421 tests)`.
- **Python / Governance / Static Gates**:
  - `.venv/bin/python scripts/lint_tests.py`: `PASS` (`0` strict violations, `no_assert=0`, `e2e_sleep=0`, `unguarded_routes=0`).
  - `.venv/bin/pytest --no-cov -q --tb=short` on `test_i18n_backend_catalog_and_english_dev_audit.py`, `test_capabilities_registry.py`, `test_uj_e2e_coverage_gate.py`, `test_uj_prd_experience_consistency.py`, `test_e2e_stack_config.py`: `39 passed`; plus `test_contextual_help_route_resolution.py` & `test_story_26_10_epic_26_closure_ast_and_routes_audit.py`: `57 passed`.
  - `.venv/bin/ruff check .`: `All checks passed!`; `.venv/bin/ruff format --check infra/scripts/e2e/e2e_stack_config.py`: formatted; `.venv/bin/mypy --strict infra/scripts/uj_e2e_coverage.py infra/scripts/e2e/e2e_stack_config.py`: `Success: no issues found in 2 source files`.
  - `.venv/bin/lint-imports` (`5 kept, 0 broken`), `lint_spine.py` (`0` findings), `export_openapi.py --check` + `generate_vitest_openapi_mocks.py --check` (`0-diff`, `302` operations), `check_agent_rules.py`, and `detect-secrets-hook` all exit `0`. *(Note: repo-wide `scripts/agent_check.py static` flags pre-existing unformatted lines in two unmodified upstream files: `scripts/lint_tests.py` and `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py`, left untouched per lot scope.)*
- **Playwright E2E against PG18 + Redis + Cassette LLM**:
  - Desktop (`1440×900`) & Mobile (`390×844`) verified across batches (`20`–`23`: `7 passed`; `29`–`30`: `3 passed`; `31`: `2 passed`; `05`, `12-epic16`, `12-finops`, `14`, `16`, `shell`: all non-desktop-only cases passed; `13` desktop+mobile: `2 passed, 2 skipped`; earlier batches `00`–`19` desktop passed with `16` desktop re-verified in final `13/16/shell` run).
