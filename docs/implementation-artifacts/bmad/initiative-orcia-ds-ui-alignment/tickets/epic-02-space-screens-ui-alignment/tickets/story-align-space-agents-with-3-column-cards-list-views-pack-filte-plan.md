---
title: "Align Space Agents with 3-Column Cards-List Views Pack Filter and Streamlined Cards"
type: feature
ticket: '2'
created: '2026-12-22'
status: done
baseline_revision: '2203bac1f625d956a9a6182b9457fb0564188d50'  # pragma: allowlist secret
risk: medium
context:
  - apps/web/src/features/catalog/index.tsx
  - packages/ui/src/components/AgentsAndSkillsManagerView.tsx
  - packages/ui/src/components/AgentsAndSkillsHeaderAndToolbar.tsx
  - packages/ui/src/components/AgentStudioCardItem.tsx
  - packages/ui/src/components/WorkspaceAssistantPinnedCard.tsx
  - apps/web/src/i18n/locales/fr.ts
  - apps/web/src/i18n/locales/en.ts
---

# S2.2 — Align Space Agents with 3-Column Cards-List Views Pack Filter and Streamlined Cards

<frozen-after-approval>

## Intent
Align `/spaces/$workspaceId/agents` (`AgentsAndSkillsManagerView`, `AgentsAndSkillsHeaderAndToolbar`, `AgentStudioCardItem`, and `CatalogFeaturePanel`) onto `OrciaIntegratedPageHeader` with `Agents`/`Compétences`/`Connexions` underline tabs, `Gérer les packs` header action, flush search/filter toolbar with pack filter pills, tabular active counter, 3-column `Cartes`/`Liste` view switcher (`AgentStudioTable`), and streamlined cards, while preserving 100% of `@assistant` pinned card, 6-block `AgentDetailAndSandboxModal`, `DRAFT`/`ACTIVE` lifecycle, `PACK` read-only protection, `AgentTestBenchSection`, `Skills` CRUD tab, `Connexions` MCP exposure card, `EntityUnlinkConfirmDialog`, and `writeAssistantPrefillPrompt` routing.

## Boundaries
- **In scope**:
  - Extend `AgentGovernanceStudioLabels` and `AgentsAndSkillsManagerViewProps` with optional labels/props for `Gérer les packs`, pack filter pills, view switcher, search clear, filtered active counter, and dense table headers.
  - Switch `AgentsAndSkillsHeaderAndToolbar` from floating `OrciaPageHeader` + `OrciaDataCard` to `OrciaIntegratedPageHeader` + flush toolbar (retaining all existing `data-testid`s and hiding KPI/filters on `CONNECTIONS` tab).
  - Add `AgentStudioTable.tsx` for the dense 5-column `Liste` view (`Agent`, `Origine / Pack`, `Statut`, `Compétences`, `Actions`) with `32x32` icon-only row actions and full `PACK` read-only & `DRAFT` guards.
  - Adapt `AgentsAndSkillsManagerView` to full-height integrated layout with 3-column responsive card grid (`grid-cols-1 md:grid-cols-2 xl:grid-cols-3`), pack token normalization/filtering, `Cartes`/`Liste` toggle, and semantic `OrciaAlertBanner` replacing raw `rose-*` inline error classes.
  - Streamline `AgentStudioCardItem` into a calm card suitable for 3-column grids while retaining every `data-testid`, badge, governance passport, skill summary, and action button.
  - Enable `integratedLayout` in `apps/web/src/routes/__root.tsx` for `/spaces/$workspaceId/agents`.
  - Wire `onManagePacks` (when `canManagePacks`) and `availablePacks` from `spacePacks.activePacks` in `CatalogFeaturePanel`.
  - Externalize all new FR/EN strings into `agents_and_skills_studio_labels_{fr,en}.ts` and update `story-29-5-core-screens-header-convergence.test.tsx` for the integrated header class.
- **Out of scope**:
  - Modifying `WorkspaceAssistantPinnedCard`, `AgentStudioCardBadgesAndPassport`, `AgentDetailAndSandboxModal`, `AgentTestBenchSection`, `AgentsAndSkillsSkillsPanel`, `EntityUnlinkConfirmDialog`, `useManagedAgentsAndSkills`, `../ORCIA-DS`, or `main`.
  - Raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/` or `lucide-react` imports.
  - Modifying Space screens for `S2.3`–`S2.7`.

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `AgentsAndSkillsHeaderAndToolbar` | Floating `OrciaPageHeader` + `OrciaDataCard` | Renders `OrciaIntegratedPageHeader` (`agents-page-header`, class `orcia-ds-integrated-page-header`) with underline `OrciaTabStrip`, optional `manage-packs-btn`, `load-pack-agents-templates-btn`, and flush toolbar (`agents-kpi-and-filters-card`) with search + clear button, visibility filter pills, pack filter pills (`agents-pack-filter-group` when >1 pack), tabular active count (`agents-filtered-count`), and `Cartes`/`Liste` toggle (`agents-view-cards`, `agents-view-list`). Hidden on `CONNECTIONS` tab. |
| `AgentsAndSkillsManagerView` | Stacked vertical list of cards | Full-height flex container (`orcia-ds-page`); derives/normalizes pack filter options; renders `@assistant` pinned card plus either 3-col grid (`agents-cards-grid`) or `AgentStudioTable` (`agents-list-table`); preserves `agents-empty-state` / `emptyAgentsSlot`, filtered empty state (`agents-filtered-empty-state`), `AgentDetailAndSandboxModal`, `Skills` tab, and `Connexions` tab. |
| `AgentStudioCardItem` | Legacy bento card | Calm `rounded-xl` token-backed card with icon badge, mission excerpt, compact governance passport, skills summary, and separated footer actions preserving all `data-testid`s, `DRAFT`/`ACTIVE` activation, and `PACK` read-only protection. |
| `AgentsAndSkillsManagerViewProps` | existing props | Adds optional `onManagePacks?: () => void` and `availablePacks?: readonly { key: string; label: string }[]`. |
| `AgentGovernanceStudioLabels` | existing fields | Adds optional bilingual fields for `Gérer les packs`, view toggle, pack filter, clear search, active counter singular/plural, table columns, and filtered empty message. |
| `apps/web/src/routes/__root.tsx` | `/spaces/:id/packs` only | Matches `/^\/spaces\/[^/]+\/(?:packs|agents)\/?$/` for `integratedLayout`. |

</frozen-after-approval>

## Code Map
- `packages/ui/src/components/AgentGovernanceStudioLabels.ts`: add optional integrated toolbar, pack filter, view mode, and table labels.
- `packages/ui/src/components/AgentsAndSkillsTypes.ts`: add optional `onManagePacks` and `availablePacks` props on `AgentsAndSkillsManagerViewProps`.
- `packages/ui/src/components/AgentsAndSkillsHeaderAndToolbar.tsx`: switch to `OrciaIntegratedPageHeader`, flush toolbar, search clear, pack filter pills, active count, and `Cartes`/`Liste` toggle.
- `packages/ui/src/components/AgentStudioTable.tsx` (new): dense 5-column `Liste` view with `32x32` icon-only actions and read-only/draft guards.
- `packages/ui/src/components/AgentStudioCardItem.tsx`: calm card layout tuned for 3-column grid preserving all `data-testid`s and actions.
- `packages/ui/src/components/AgentsAndSkillsManagerView.tsx`: full-height integrated layout, pack filtering, `viewMode` state, 3-column grid / table switch, `OrciaAlertBanner` inline error.
- `apps/web/src/routes/__root.tsx`: enable `integratedLayout` on `/spaces/$workspaceId/agents`.
- `apps/web/src/features/catalog/index.tsx`: full-height agents wrapper, pass `onManagePacks` and `availablePacks`.
- `apps/web/src/i18n/locales/agents_and_skills_studio_labels_fr.ts`: FR labels.
- `apps/web/src/i18n/locales/agents_and_skills_studio_labels_en.ts`: EN labels.
- `packages/ui/src/__tests__/agentsAndSkillsLabelsFixture.ts`: test fixture labels.
- `apps/web/src/__tests__/story-29-5-core-screens-header-convergence.test.tsx`: assert `orcia-ds-integrated-page-header` on `agents-page-header`.
- `packages/ui/src/__tests__/story-s2-2-space-agents-alignment.test.tsx` (new): L1a primitive tests.
- `apps/web/src/__tests__/story-s2-2-space-agents-route.test.tsx` (new): L1a route tests.

## Tasks & Acceptance
1. Write failing TDD Vitest tests for `E02-REQ-03` and `E02-REQ-04` in `@orcia/ui` and `@orcia/web`.
2. Update `AgentGovernanceStudioLabels.ts`, `AgentsAndSkillsTypes.ts`, FR/EN studio locales, and test fixture.
3. Implement `AgentStudioTable.tsx`, update `AgentsAndSkillsHeaderAndToolbar.tsx`, `AgentStudioCardItem.tsx`, and `AgentsAndSkillsManagerView.tsx`.
4. Wire `integratedLayout` in `__root.tsx`, pass `onManagePacks`/`availablePacks` in `CatalogFeaturePanel`, and update `story-29-5` header class assertion.
5. Run targeted Vitest suites, `agent_check.py static`, quick flash diff review on `stage-diff`, `tickets.py mark ... done`, `agent_check.py close-story`, and commit cleanly.

## Verification
Targeted Vitest suites passed (`packages/ui/src/__tests__/story-s2-2-space-agents-alignment.test.tsx`, `agents-and-skills.test.tsx`, `agents-and-skills-studio-and-governance.test.tsx`, `story-30-5-agent-modal-save-and-status.test.tsx` — 10/10; `apps/web/src/__tests__/story-s2-2-space-agents-route.test.tsx`, `story-29-5-core-screens-header-convergence.test.tsx`, `story-16-4-reflexive-trace-wiring-and-f5.test.tsx`, `story-30-5-agent-lifecycle-and-errors.test.tsx`, `shell-assistant-agents-and-processes.test.tsx`, `story-31-6-composer-unlink-and-autocomplete.test.tsx` — 22/22); `agent_check.py static` passed (16 gates); quick flash review lens returned `LGTM` (non-blocking polish applied: `catch` guard and `scope="col"` on `AgentStudioTable`, empty `alertSlot` omission in `CatalogFeaturePanel`, `packSlug || sourcePackKey` normalization, `aria-label` on dismiss and view-mode buttons).

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `packages/ui/src/__tests__/story-s2-2-space-agents-alignment.test.tsx`, `apps/web/src/__tests__/story-s2-2-space-agents-route.test.tsx` | Verifies `E02-REQ-03/04`: `OrciaIntegratedPageHeader`, `Gérer les packs` navigation, pack filter pills, search + clear, 3-column `Cartes`/`Liste` toggle, `@assistant` pinned card, `DRAFT`/`ACTIVE` lifecycle, `PACK` read-only protection in cards & table, 6-block `AgentDetailAndSandboxModal`, and `AgentTestBenchSection` trace wiring. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; `PACK` read-only and `canManagePacks` gating tested in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); existing `data-testid`s preserved. |
