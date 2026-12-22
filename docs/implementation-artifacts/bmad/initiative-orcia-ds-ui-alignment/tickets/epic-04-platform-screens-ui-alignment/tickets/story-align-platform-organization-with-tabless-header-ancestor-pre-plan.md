---
title: "Align Platform Organization with Tabless Header Ancestor-Preserving Search and Icon-Action Cards"
type: feature
ticket: story-align-platform-organization-with-tabless-header-ancestor-pre
created: 2026-12-22
status: done
risk: medium
baseline_revision: '9b984b2c888e17aee05aaad32c9051568a181295'  # pragma: allowlist secret
plan_conv_id: 'c772dd88-2bf1-406d-a7fd-d7d8eaf25e3e'
context:
  - packages/ui/src/components/icons/iconRegistry.ts
  - packages/ui/src/components/icons/iconSvgPaths.ts
  - apps/web/src/i18n/locales/organization_tab_labels.ts
  - apps/web/src/features/admin/organization/orgTreeHelpers.ts
  - apps/web/src/routes/organization.tsx
  - apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx
  - apps/web/src/routes/SettingsOrganizationUnitRow.tsx
  - apps/web/src/__tests__/story-s4-3-organization-alignment.test.tsx
---

# S4.3 Plan — Platform Organization Alignment

## Intent & Scope
Align `/organization` to `ORCIA-DS@42855a5` (`OrganizationView`) while preserving all real backend RBAC, `capabilitiesById`, `ontologyLeadUserIds`, read-only ancestor/sibling dimming, and member/invite/delete/temporary-password modals:
- Remove the relocated Glossary tab strip and embedded `OntologyFeaturePanel` from `apps/web/src/routes/organization.tsx`; strictly keep `beforeLoad` redirect from `/organization?tab=glossary` to `/glossary`.
- Replace `OrciaPageHeader` with tabless `OrciaIntegratedPageHeader` (`Ouvrir Mes Espaces`, `Inviter`, `Nouvelle unité`) and flush full-height layout.
- Add attached search toolbar (`organization-search-toolbar`, `organization-search-input`, `organization-search-clear-btn`, `organization-search-count`) powered by `filterIndentedOrgTree` preserving ancestor BU/Sub-BU nodes.
- Add `cornerDownRight` and `userPlus` icons to `@orcia/ui` icon registry; align `SettingsOrganizationUnitRow` as indented cards with `cornerDownRight` connector icon and `32x32` (`h-8 w-8`) icon-only actions wrapped in `OrciaTooltip`. Disable the delete icon button when `childrenCount > 0` with explicit tooltip (`E04-REQ-05b`).
- Externalize all new strings to `apps/web/src/i18n/locales/organization_tab_labels.ts` (FR & EN). Keep all touched files `<= 400` L and total touched files `<= 15`.

## Invariants & Compatibility
- `INV-1`: Adapts existing ORCIA route/components; no copy-paste from `ORCIA-DS`.
- `INV-2`: Zero raw hex/`rgba()`/`text-white`, zero `lucide-react`, zero unapproved deps.
- `INV-3`: Bilingual FR/EN i18n keys; English Markdown.
- `INV-4`: Preserves `/organization?tab=glossary -> /glossary` redirect, all existing `data-testid`s (`settings-organization-section`, `organization-page-header`, `org-unit-row-*`, `org-unit-tree-connector-*`, `org-unit-name-*`, `org-unit-ontology-lead-badge-*`, `org-unit-readonly-badge-*`, `org-unit-active-perimeter-badge-*`, `edit/manage-members/delete-org-unit-btn-*`), Playwright specs `07, 11, 14, 15, 16, 21, 23, 29, 31`.
- `INV-5`: Every created/modified file `<= 400` L, `<= 15` touched files.
- Note on legacy tests: `story-17-2-org-hierarchy-and-modals.test.tsx` and `shell-settings-packs-and-activity.test.tsx` previously clicked delete on a parent BU with children; updated to assert `disabled === true` per `E04-REQ-05b` (leaf units with attached workspaces still open `ConfirmDeleteOrgUnitModal`, covered by `shell-org-and-workspaces-studio.test.tsx`).

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| `L1a` Unit / Component | `create` | `apps/web/src/__tests__/story-s4-3-organization-alignment.test.tsx`; updated `story-17-2-org-hierarchy-and-modals.test.tsx`, `shell-settings-packs-and-activity.test.tsx`; existing `story-29-6`, `story-20-1`, `story-s4-1`, `page-header-structure-and-visual-grammar-audit`, `day0-modal-and-settings-auth-token-wiring`, `shell-org-and-workspaces-studio`, `packages/ui/src/__tests__/icon-registry-centralization.test.tsx` | Verifies tabless `OrciaIntegratedPageHeader`, removed Glossary tab with preserved `/organization?tab=glossary -> /glossary` redirect, ancestor-preserving search + count, `cornerDownRight`/`userPlus` icons, `32x32` icon actions, disabled delete icon + tooltip on parent units, ontology lead badges, read-only dimming, and intact member/invite/delete modals (`E04-REQ-05`, `E04-REQ-05a`, `E04-REQ-05b`). |
| `L1b` Contract / Snapshot | `n/a` | None | Zero API schema, OpenAPI, or capability catalog route changes (`/organization` route and redirect unchanged). |
| `L2` API / DB Integration | `n/a` | None | Zero backend, API, or PG18 migration changes; reuses existing `/api/v1/org-units` endpoints. |
| `L3` Service / Workflow Integration | `n/a` | None | Zero worker, Dramatiq, or DBOS workflow changes; UI-only alignment. |
| `L4` E2E (Playwright) | `n/a` | Preserved specs `07, 11, 14, 15, 16, 21, 23, 29, 31` | Existing `data-testid`s and `/organization?tab=glossary` redirect preserved; full Playwright gate runs post-Epic 4 (`INV-7`). |
| `Security` RBAC / Authz | `extend` | `story-s4-3-organization-alignment.test.tsx`, `story-29-6-spaces-org-help-and-secondary-convergence.test.tsx`, `story-20-1-mon-organisation-and-scoped-activity.test.tsx` | Preserves `capabilitiesById`, `ontologyLeadUserIds`, read-only ancestor/sibling dimming, and hidden write icons for `TEAM_LEAD`/`OBSERVER` (`INV-4`). |
| `L5` Perf / Visual / Static | `extend` | `agent_check.py gate --profile post-worker --auto-format --story-id S4.3` | Static checks, typecheck (`@orcia/ui`, `@orcia/web`), Vitest UI audits, zero raw hex/`rgba()`/`text-white`/`lucide-react`, file size `<= 400` L, and `i18n` parity pass (`9/9`). |

**N:N Requirement Links**
- `E04-REQ-05` → `story-s4-3-organization-alignment.test.tsx` (tabless header, redirect preserved, modals intact), `story-29-6-spaces-org-help-and-secondary-convergence.test.tsx`, `story-20-1-mon-organisation-and-scoped-activity.test.tsx`, `shell-org-and-workspaces-studio.test.tsx`, `day0-modal-and-settings-auth-token-wiring.test.tsx`.
- `E04-REQ-05a` → `story-s4-3-organization-alignment.test.tsx` (ancestor-preserving tree search, count updates, empty search state, clear button, slug search).
- `E04-REQ-05b` → `story-s4-3-organization-alignment.test.tsx` (`cornerDownRight`, `32x32` icon actions, disabled delete icon with tooltip on parent unit, ontology lead badge), `story-17-2-org-hierarchy-and-modals.test.tsx`, `shell-settings-packs-and-activity.test.tsx`.
