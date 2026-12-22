---
title: "Align Platform Help Center with Integrated Header and Quick Reference Shortcuts Cards"
type: feature
ticket: "story-align-platform-help-center-with-integrated-header-and-quick"
created: "2026-12-22"
status: done
risk: low
baseline_revision: '4d81f639667c9f0e5beacff44ea6b09fc8752ffb'  # pragma: allowlist secret
plan_conv_id: '164b8405-02a0-4dc8-8477-9cc633c464b8'
context:
  - apps/web/src/routes/help.tsx
  - apps/web/src/routes/__root.tsx
  - apps/web/src/components/shellNavigationContext.ts
  - apps/web/src/components/ShellContainer.tsx
  - apps/web/src/i18n/locales/ontology_glossary_labels.ts
  - apps/web/src/__tests__/story-s4-6-help-center-alignment.test.tsx
---

# S4.6 — Align Platform Help Center (`/help`)

## Scope

Implement `E04-REQ-08` against `../ORCIA-DS@42855a5` (`HelpPlatformView` in `src/components/views/PlatformViews.tsx`) by adapting existing ORCIA code without copy-pasting (`INV-1`):

- Opt `/help` into `integratedLayout` via `INTEGRATED_LAYOUT_ROUTE_RE` in `apps/web/src/routes/__root.tsx`.
- Expose optional `toggleHelpColumn` and `openCommandPalette` callbacks on `ShellNavigationContextValue` (`shellNavigationContext.ts`, wired in `ShellContainer.tsx`), preserving the invariant that Zone 4 (`four-zone-contextual-help-column`) remains suppressed on `/help` and `topbar-contextual-help-toggle` stays disabled with `aria-current="page"`.
- Externalize all new FR/EN strings in `apps/web/src/i18n/locales/ontology_glossary_labels.ts` (`INV-3`).
- Replace `OrciaPageHeader` in `apps/web/src/routes/help.tsx` with `OrciaIntegratedPageHeader` (`testId="help-page-header"`, `icon="help"`, single `<h1>` preserving `"Centre d'Aide"` / `"Help Center"`), secondary actions (`open-orcia-showcase-site-btn`, `help-toggle-drawer-btn` with `aria-pressed` + toast feedback), and single primary Cobalt action (`help-open-command-palette-btn`).
- Render a 2-column Quick Reference & Keyboard Shortcuts grid (`help-quick-reference-grid`) with `<kbd>[</kbd>` and `<kbd>⌘K</kbd>` above `ContextualHelpColumnAndCenter`, using `OrciaIcon` (`help`, `cmdkShortcut`, `globe`, `search`) and CSS variables only (`INV-2`).
- Preserve `apiClient.resolveContextualHelp("/help", locale, "core")`, admin Redis cache metadata (`showTechnicalMetadata`), rollback controls, accordions, and `help-showcase-site-banner` (`INV-4`).
- Keep every modified/created file `<= 400` L and total touched files `<= 15` (`INV-5`).

Note: Epic-level `E04-REQ-09` (`gate --profile pre-merge`, `pnpm site:check`, Playwright specs `07, 11, 14, 15, 16, 21, 23, 29, 31`) runs immediately after in Phase 2.

## Verification

### AD-17 Test Delta

| Layer | Action | Target(s) | Justification / Invariant |
| --- | --- | --- | --- |
| L1a Unit (TS / Vitest) | `create` | `apps/web/src/__tests__/story-s4-6-help-center-alignment.test.tsx` | Verifies `E04-REQ-08`: integrated header, 3 CTAs (`<= 1` primary), command palette modal open, help drawer preference toggle with Zone 4 suppressed, `/showcase` navigation, 2-column Quick Reference & `<kbd>` cards above dynamic article, zero raw `**`/backticks, EN/FR localization, intact `resolveContextualHelp`, admin Redis cache metadata, rollback controls, and banner. Plus full `pnpm --filter @orcia/web test`. |
| L1b Integration (PG18/Redis) | `n/a` | N/A | UI-only change; no backend/DB/Redis schema modifications. |
| L2 Contract / OpenAPI | `n/a` | N/A | Zero API schema changes (`@orcia/api-client` untouched). |
| L3 E2E (Playwright) | `n/a` | N/A (deferred to Phase 2 `E04-REQ-09`) | Existing specs `07, 11, 14, 15, 16, 21, 23, 29, 31` run in Phase 2 (`E04-REQ-09`). |
| L4 LLM / Cassette | `n/a` | N/A | No DB/Redis/LLM orchestration changes. |
| Security (RBAC / Audit) | `n/a` | N/A | Admin Redis cache metadata (`showTechnicalMetadata`), rollback controls, and Zone 4 suppression invariants preserved; static/DS/i18n checks enforced via `gate --profile post-worker`. |
| L5 Perf / Budget | `n/a` | N/A | Client-side layout and static shortcut reference rendering over existing `resolveContextualHelp` flow; no new network calls or queries. |
