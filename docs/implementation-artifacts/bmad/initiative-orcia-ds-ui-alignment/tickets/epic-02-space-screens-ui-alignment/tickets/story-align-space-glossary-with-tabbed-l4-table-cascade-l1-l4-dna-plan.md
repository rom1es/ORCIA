---
title: "Align Space Glossary with Tabbed L4 Table Cascade L1-L4 DNA Governance and Edit Dialog"
type: feature
ticket: '6'
created: '2026-12-22'
status: done
baseline_revision: '4fad0d69b7d39b9dbe5710b41e6503e3482ebc9c'  # pragma: allowlist secret
risk: medium
context:
  - packages/ui/src/primitives/GlossaryTermEditDialog.tsx
  - packages/ui/src/index.ts
  - apps/web/src/routes/__root.tsx
  - apps/web/src/routes/SpaceSecondaryRouteViews.tsx
  - apps/web/src/features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx
  - apps/web/src/features/workspaces/WorkspaceGlossaryL4Table.tsx
  - apps/web/src/features/workspaces/WorkspaceGlossaryCascadeGrid.tsx
  - apps/web/src/i18n/locales/ontology_glossary_labels.ts
---

# S2.6 — Align Space Glossary with Tabbed L4 Table Cascade L1-L4 DNA Governance and Edit Dialog

<frozen-after-approval>

## Intent
Align `/spaces/$workspaceId/glossary` (`SpaceGlossaryRouteView` and `WorkspaceGlossaryAndOntologyTab`) onto `OrciaIntegratedPageHeader` with a Platform Glossary navigation link (`/organization?tab=glossary`), three underline tabs (`Termes L4`, `Cascade L1-L4`, `Validation & Règles DNA`), a flush search toolbar with live count and clear button, a compact quick-add bar, a dense L4 table with `32×32` icon actions (including upper-tier sibling badges), and a new `@orcia/ui` `GlossaryTermEditDialog` backed by `OrciaDialog` that preserves all 6 ontology translation profiles, while preserving `writableLevels`/`writableScopes` RBAC, personal-space L3 omission, `DnaStarlarkCompilerAndGlossaryLifecycleView` (Starlark compiler, Top-3 batch promote, FIFO `/15` queue), and embedded 5-tab compatibility (`WorkspaceDnaAndWaiversSection`).

## Boundaries
- **In scope**:
  - Create `packages/ui/src/primitives/GlossaryTermEditDialog.tsx` using `OrciaDialog` and export it from `packages/ui/src/index.ts`.
  - Add `glossary` to `INTEGRATED_LAYOUT_ROUTE_RE` in `apps/web/src/routes/__root.tsx`.
  - Create `apps/web/src/features/workspaces/WorkspaceGlossaryL4Table.tsx` with pure helpers (`filterWorkspaceL4Concepts`, `buildUpperLevelSiblingsMap`, `mergeProfileTranslationsOnEdit`), flush search toolbar, dense L4 table, upper-tier sibling badges, and `32×32` icon-only Edit/Promote/Pending actions (preserving `textContent` contracts via `sr-only` labels).
  - Upgrade `WorkspaceGlossaryAndOntologyTab` to support optional `layoutMode` (`"embedded" | "integrated"`, defaulting to `"embedded"`), `activeTab` (`"l4" | "cascade"`), `searchQuery`/`onSearchQueryChange`, `onCountsChange`, and term editing via `GlossaryTermEditDialog` + `upsertOntologyConceptToApi` with all 6 profile keys preserved.
  - Add optional `onEdit` action button on `WorkspaceGlossaryCascadeGrid` so editable concepts can also be edited from the Cascade tab.
  - Upgrade `SpaceGlossaryRouteView` in `apps/web/src/routes/SpaceSecondaryRouteViews.tsx` to render `OrciaIntegratedPageHeader` with Platform Glossary link CTA, 3-tab `OrciaTabStrip` (`l4`, `cascade`, `dna`), conditional `alertSlot`, `WorkspaceGlossaryAndOntologyTab layoutMode="integrated"`, and `DnaStarlarkCompilerAndGlossaryLifecycleView` on the `dna` tab.
  - Add FR/EN i18n keys in `apps/web/src/i18n/locales/ontology_glossary_labels.ts`.
  - Add targeted Vitest coverage in `apps/web/src/__tests__/story-s2-6-space-glossary-alignment.test.tsx`.
  - Update `shell-org-and-workspaces-studio.test.tsx` and `story-33-2a-space-core-views-and-waivers.test.tsx` to click the `Cascade L1-L4` tab before asserting `glossary-inheritance-cascade-bar`, `workspace-glossary-cascade-summary`, and `workspace-glossary-tier-team`.
- **Out of scope**:
  - Modifying `DnaStarlarkCompilerAndGlossaryLifecycleView.tsx` or `WorkspaceDnaAndWaiversSection.tsx`.
  - Changing backend APIs, DB schemas, OpenAPI contracts, or `/organization?tab=glossary` routing (Epic 4 `S4.1`).
  - Adding `lucide-react` imports, raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`.
  - Mutating `../ORCIA-DS` or `main`.

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `GlossaryTermEditDialog` (`@orcia/ui`) | N/A (new) | Radix `OrciaDialog` modal editing `canonicalTerm` and `definitionText` with `glossary-term-edit-*` testids, anti-autofill attributes, and disabled guard on empty/submitting state. |
| `apps/web/src/routes/__root.tsx` | `packs\|agents\|sources\|deliverables\|settings` | Adds `glossary` to `INTEGRATED_LAYOUT_ROUTE_RE`. |
| `WorkspaceGlossaryL4Table` | N/A (new) | Flush search toolbar (input, clear, tabular count) and dense L4 table with upper-tier sibling badges, `StatusBadge` scope, `32×32` Edit/Promote/Pending controls preserving `glossary-concept-card-*`, `glossary-concept-level-badge-*`, `promoted-glossary-badge-*`, `promote-glossary-concept-btn-*` testids and `sr-only` text. |
| `WorkspaceGlossaryAndOntologyTab` | Stacked cascade + form | Adds `layoutMode`, `activeTab`, `searchQuery`/`onSearchQueryChange`, `onCountsChange`, and Edit flow calling `upsertOntologyConceptToApi` with all 6 `profileTranslations` keys (`EXECUTIVE`, `PM_BUSINESS`, `ARCHITECT`, `TECH_LEAD`, `DEVELOPER`, `SECOPS`). Embedded mode stays stacked. |
| `SpaceGlossaryRouteView` | Floating `OrciaPageHeader` + stacked cards | Full-height integrated view with `OrciaIntegratedPageHeader`, Platform Glossary link button (`space-glossary-platform-link-btn`), 3 underline tabs (`space-glossary-tab-{l4,cascade,dna}`), conditional `alertSlot`, and intact DNA Starlark/Top-3/FIFO `/15` tab. |

</frozen-after-approval>

## Code Map
- `packages/ui/src/primitives/GlossaryTermEditDialog.tsx` (new): reusable `OrciaDialog`-based glossary term editor.
- `packages/ui/src/index.ts`: export `GlossaryTermEditDialog` and types.
- `apps/web/src/routes/__root.tsx`: include `glossary` in `INTEGRATED_LAYOUT_ROUTE_RE`.
- `apps/web/src/features/workspaces/WorkspaceGlossaryL4Table.tsx` (new): pure filtering/sibling/6-profile merge helpers, flush search toolbar, and dense L4 table with `32×32` icon actions.
- `apps/web/src/features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx`: support `layoutMode`, `activeTab`, search props, Edit handler with 6-profile payload preservation, and `GlossaryTermEditDialog`.
- `apps/web/src/features/workspaces/WorkspaceGlossaryCascadeGrid.tsx`: optional `onEdit` action button on editable concept cards.
- `apps/web/src/routes/SpaceSecondaryRouteViews.tsx`: upgrade `SpaceGlossaryRouteView` to integrated 3-tab layout with Platform Glossary link and conditional `alertSlot`.
- `apps/web/src/i18n/locales/ontology_glossary_labels.ts`: add FR/EN labels for header link, 3 tabs, search toolbar, L4 table, edit dialog, and action tooltips.
- `apps/web/src/__tests__/story-s2-6-space-glossary-alignment.test.tsx` (new): L1a Vitest coverage for `E02-REQ-09a/b`, search/clear/count, tab switching, edit dialog 6-profile payload, promotion affordances, RBAC locks, personal-space L3 omission, Platform Glossary link, intact DNA Starlark/Top-3/FIFO `/15`, FR/EN i18n, and embedded compatibility.
- `apps/web/src/__tests__/shell-assistant-agents-and-processes.test.tsx`: switch to `Validation & Règles DNA` tab before asserting `dna-starlark-glossary-view`.
- `apps/web/src/__tests__/story-22-2-portals-tailwind-and-routes.test.tsx`: switch to `Validation & Règles DNA` tab before compiling/asserting Starlark panel.
- `apps/web/src/__tests__/story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx`: switch to `Validation & Règles DNA` tab before asserting `dna-starlark-glossary-view` / `starlark-compiler-panel`.
- `apps/web/src/__tests__/workspaces-en-contributor-and-alert-audit.test.tsx`: switch to `Validation & Règles DNA` tab before asserting EN `dna-starlark-glossary-view`.
- `apps/web/src/__tests__/shell-org-and-workspaces-studio.test.tsx`: switch to `Cascade L1-L4` tab before asserting `glossary-inheritance-cascade-bar`.
- `apps/web/src/__tests__/story-33-2a-space-core-views-and-waivers.test.tsx`: switch to `Cascade L1-L4` tab before asserting `workspace-glossary-cascade-summary` and `workspace-glossary-tier-team`.

## Tasks & Acceptance
1. Write failing TDD Vitest tests in `apps/web/src/__tests__/story-s2-6-space-glossary-alignment.test.tsx`.
2. Add FR/EN i18n labels in `apps/web/src/i18n/locales/ontology_glossary_labels.ts`.
3. Create `packages/ui/src/primitives/GlossaryTermEditDialog.tsx` and export from `packages/ui/src/index.ts`.
4. Create `apps/web/src/features/workspaces/WorkspaceGlossaryL4Table.tsx`, update `WorkspaceGlossaryAndOntologyTab.tsx`, `WorkspaceGlossaryCascadeGrid.tsx`, `SpaceSecondaryRouteViews.tsx`, and `apps/web/src/routes/__root.tsx`.
5. Update `shell-org-and-workspaces-studio.test.tsx` and `story-33-2a-space-core-views-and-waivers.test.tsx` for tabbed Cascade navigation.
6. Run targeted Vitest suites, `agent_check.py static`, `stage-diff` + quick flash review lens, `tickets.py mark ... done`, `agent_check.py close-story`, and commit cleanly.

## Verification
Targeted Vitest suites passed (`story-s2-6-space-glossary-alignment.test.tsx`, `shell-org-and-workspaces-studio.test.tsx`, `story-33-2a-space-core-views-and-waivers.test.tsx`, `story-29-2-glossary-single-alert.test.tsx`, `shell-assistant-agents-and-processes.test.tsx` — 5/5 files, 18/18 tests; prior runs also passed `page-header-structure-and-visual-grammar-audit.test.tsx`, `story-20-2-glossaire-ontology-and-promotions.test.tsx`, `story-28-2-canonical-five-tabs-and-tab1-sobriety.test.tsx`, `story-29-6-spaces-org-help-and-secondary-convergence.test.tsx`, `workspaces-single-tabs-anti-stacking-audit.test.tsx`, and `@orcia/ui` `workspace-governance-and-packs.test.tsx` 5/5 tests). All touched files are `<= 400` lines (`GlossaryTermEditDialog.tsx`: 153, `SpaceSecondaryRouteViews.tsx`: 366, `WorkspaceGlossaryAndOntologyTab.tsx`: 383, `WorkspaceGlossaryL4Table.tsx`: 287, `WorkspaceGlossaryCascadeGrid.tsx`: 245, `ontology_glossary_labels.ts`: 327, `story-s2-6-space-glossary-alignment.test.tsx`: 399). Quick flash review lens caught stale state across workspace switches (fixed via `key={resolvedId}`, `counts` reset, workspace-switch `useEffect`, and `mappedLevel === "4_WORKSPACE" ? "WORKSPACE" : selectedScopeTier`), duplicate promote button on `PENDING_REVIEW` terms (fixed with `!isPending &&` in both `WorkspaceGlossaryL4Table` and `WorkspaceGlossaryCascadeGrid`), missing `aria-label` on search input, and mid-save dialog close guard. The speculative auto-override of `selectedScopeTier` to `allowed[0]` was intentionally omitted because transient mock `writable_levels` lacking `4_WORKSPACE` during workspace creation silently redirected creates to `3_TEAM`. `pnpm site:sync` refreshed the manifest (`uiPrimitivesCount: 156`). `agent_check.py static` passed (16/16 gates in 54.29s). Full `@orcia/web` Vitest sweep caught `space-glossary-badge` E2E selector sync (`e2e/07-spaces-org-and-workspace-persistence.spec.ts`) and 3 pre-S2.6 route tests expecting `dna-starlark-glossary-view` / `compile-starlark-btn` before selecting the DNA tab; restored `contextBadge` (`space-glossary-badge`) on `SpaceGlossaryRouteView`, updated `story-22-2`, `story-24-2`, and `workspaces-en-contributor-and-alert-audit`, and re-verified 4/4 files (11/11 tests) green.

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `apps/web/src/__tests__/story-s2-6-space-glossary-alignment.test.tsx`, `shell-assistant-agents-and-processes.test.tsx`, `shell-org-and-workspaces-studio.test.tsx`, `story-33-2a-space-core-views-and-waivers.test.tsx` | Verifies `E02-REQ-09a/b`, `INV-2`, `INV-3`, `INV-4`: `OrciaIntegratedPageHeader`, Platform Glossary link, `Termes L4` / `Cascade L1-L4` / `Validation & Règles DNA` tabs, search/clear/count, dense L4 table with upper-tier siblings, `GlossaryTermEditDialog` 6-profile payload preservation, promotion affordances, `writableLevels` RBAC, personal-space L3 omission, intact `DnaStarlarkCompilerAndGlossaryLifecycleView` (`/15` FIFO + Top-3), FR/EN i18n, and embedded 5-tab compatibility. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; `writableLevels` edit gating and personal-space L3 omission verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 completion (`INV-7`); existing `space-glossary-*` and `workspace-glossary-*` `data-testid`s preserved. |
