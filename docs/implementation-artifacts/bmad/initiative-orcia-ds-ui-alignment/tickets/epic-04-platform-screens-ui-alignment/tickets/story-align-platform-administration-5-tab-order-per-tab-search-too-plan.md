---
title: "Align Platform Administration 5-Tab Order Per-Tab Search Toolbars and Dense Tables"
type: feature
ticket: docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/tickets/story-align-platform-administration-5-tab-order-per-tab-search-too.md
created: 2026-12-22
status: done
risk: high
baseline_revision: 'fd6d5f5c6fcd95f810126e139567e54932610523'  # pragma: allowlist secret
plan_conv_id: '4ab8edf7-f6ce-4a8c-85f7-6ad889d8595b'
context:
  - apps/web/src/routes/settings.tsx
  - apps/web/src/routes/SettingsIamOrganizationSection.tsx
  - apps/web/src/features/admin/iam/IamAccountsDirectoryCard.tsx
  - apps/web/src/features/admin/iam/iamAccountTopology.ts
  - apps/web/src/routes/SettingsSecondaryTabsSection.tsx
  - apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx
  - apps/web/src/routes/SettingsPacksSection.tsx
  - apps/web/src/routes/SettingsPacksCatalogCard.tsx
  - apps/web/src/i18n/locales/routes_and_wizards_labels.ts
  - apps/web/src/i18n/locales/routes_and_wizards_labels_fr.ts
  - apps/web/src/i18n/locales/routes_and_wizards_labels_en.ts
  - apps/web/src/__tests__/story-s4-5-administration-alignment.test.tsx
---

# S4.5 Plan — Align Platform Administration (`/settings` / `/admin`)

## Intent

Align `/admin` (`Administration`) with `ORCIA-DS@42855a5`'s `AdminView`:
- Replace `OrciaPageHeader` with `OrciaIntegratedPageHeader` (`icon="shield"`, Cobalt role `contextBadge` for `Administrateur`/`SecOps`).
- Keep canonical 5-tab order `iam`, `authentication`, `models`, `connectors`, `packs` in both `VALID_SETTINGS_TABS` and `ALL_SETTINGS_TABS` while preserving exact tab labels (`textContent`) and `settings-tab-*` testids.
- Add attached per-tab search toolbar directly beneath the header on `iam`, `connectors`, and `packs` (with clear button and live filtered count). Reset search query on tab switch.
- Convert Accounts, Connectors, and Installed Packs lists into dense tables with 32x32 icon-only action buttons wrapped in `OrciaTooltip` with accessible `aria-label`s, preserving all existing `data-testid`s and `.orcia-ds-btn-danger` classes.
- Make Packs sub-sections (`PacksRegistryPage`, `Tier2PluginGovernancePanel`, `EmbeddedCatalogExplorerSection`) collapsible with accessible `aria-expanded` toggles defaulting to expanded so existing E2E and unit tests stay green.
- Remove the 2 pre-existing `rgba(...)` literals in `EnterpriseConnectorsSettingsSection.tsx` in favor of `StatusBadge`.
- Extract `resolveAccountTopology` into `iamAccountTopology.ts` so every modified/created file remains `<= 400` lines and total touched files stays `<= 15`.
- Leave `apps/web/src/routes/__root.tsx` untouched so `four-zone-central-workspace` keeps `overflowY === "auto"` as asserted by existing shell tests.

## Verification

### AD-17 Test Delta

| Layer | Action | Target(s) | Justification / Invariant |
| --- | --- | --- | --- |
| L1a Unit (TS / Vitest) | `create` | `apps/web/src/__tests__/story-s4-5-administration-alignment.test.tsx` | Covers `E04-REQ-07a` (header, badge, 5-tab order, per-tab search toolbars & filtering, RBAC & `?tab=organization` redirect) and `E04-REQ-07b` (dense tables, icon-only actions, SecOps drawer toggle, collapsible Packs sub-sections, Tier-2 governance, AI models & MCP continuity); full `@orcia/web` Vitest suite run for regressions. |
| L1b Integration (PG18/Redis) | `n/a` | N/A | UI-only alignment story; zero backend, schema, or `@orcia/api-client` changes. |
| L2 Contract / OpenAPI | `n/a` | N/A | Zero API schema changes (`@orcia/api-client` untouched). |
| L3 E2E (Playwright) | `n/a` | N/A (deferred to S4.6 Epic gate) | Existing `data-testid`s, routes, and `.orcia-ds-btn-danger` classes preserved for specs `07, 11, 14, 15, 16, 21, 23, 29, 31, 35` (`INV-7`). |
| L4 LLM / Cassette | `n/a` | N/A | No LLM workflow changes. |
| Security (RBAC / Audit) | `n/a` | N/A | Existing RBAC, `?tab=organization` redirect, SecOps drawer, and audit invariants preserved without new auth surfaces; static/DS/i18n checks enforced via `gate --profile post-worker`. |
| L5 Perf / Budget | `n/a` | N/A | Client-side search filtering and dense table rendering over existing admin data; no new network calls or queries. |

## Verification Plan

1. Write failing/targeted Vitest coverage in `story-s4-5-administration-alignment.test.tsx` (TDD red -> green).
2. Implement changes across the 11 production files listed in `context`.
3. Run `pnpm --filter @orcia/web test`.
4. Run `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id S4.5`.
5. Run `.venv/bin/python scripts/agent_check.py stage-diff --base fd6d5f5c6fcd95f810126e139567e54932610523` and run one `quick` flash diff review.
6. Update plan `status: done` and hand off closure (`needs_closure_handoff: true`).
