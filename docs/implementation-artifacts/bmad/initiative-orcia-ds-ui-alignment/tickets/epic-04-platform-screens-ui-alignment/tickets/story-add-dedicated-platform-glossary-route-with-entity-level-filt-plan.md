---
title: "S4.1 — Dedicated Platform Glossary Route with Entity-Level Filters, Edit Modal, and Org Redirect"
type: feature
ticket: story-add-dedicated-platform-glossary-route-with-entity-level-filt
created: 2026-12-22
status: done
risk: high
baseline_revision: '6c18c19cc811456d37b4f8211eae2b68873232ae'  # pragma: allowlist secret
plan_conv_id: '6a3e5fd6-8b0b-4b36-a03d-703cc9a1e6b1'
context:
  - apps/web/src/routes/glossary.tsx
  - apps/web/src/router.tsx
  - apps/web/src/routes/organization.tsx
  - apps/web/src/features/ontology/index.tsx
  - apps/web/src/features/ontology/useOntologyFeatureController.ts
  - apps/web/src/features/ontology/platformGlossaryHelpers.ts
  - apps/web/src/features/ontology/PlatformGlossaryTermsSection.tsx
  - apps/web/src/features/ontology/OntologyPromotionProposalsTab.tsx
  - apps/web/src/i18n/locales/platform_glossary_labels.ts
  - docs/product/capabilities.yaml
  - apps/web/src/__tests__/story-s4-1-platform-glossary-route.test.tsx
---

# S4.1 Implementation Plan

## Goal & Scope

Promote the Platform Glossary (`Mon Glossaire`) to a dedicated `/glossary` route aligned with `ORCIA-DS@42855a5`'s `PlatformGlossaryView.tsx`, redirect `/organization?tab=glossary` to `/glossary`, preserve all RBAC / `ONTOLOGY_LEAD` / promotion collision / Doc-vs-Code tripartite audit behaviors, and synchronize `docs/product/capabilities.yaml` + showcase site manifests.

## Changes

1. **Route & Redirect (`E04-REQ-01`, `E04-REQ-02`)**
   - Add `apps/web/src/routes/glossary.tsx` registering `/glossary` and mounting `PlatformGlossaryPageView` (single `<h1>`).
   - Register `glossaryRoute` in `apps/web/src/router.tsx`.
   - Add TanStack Router `beforeLoad` redirect in `apps/web/src/routes/organization.tsx` so `/organization?tab=glossary` redirects cleanly (`replace: true`) to `/glossary`.
2. **Aligned UI (`E04-REQ-01`, `INV-1..INV-5`)**
   - Add split bilingual locale helper `apps/web/src/i18n/locales/platform_glossary_labels.ts` (FR/EN, reused existing keys from `ontology_glossary_labels.ts`).
   - Add pure helper module `apps/web/src/features/ontology/platformGlossaryHelpers.ts` (L1–L4 normalization, entity option builders from real `orgUnits` / `workspaces` / `concepts`, `<optgroup>` grouping, sibling-term lookup, level badge tones, and profile-translation merge on edit).
   - Add `apps/web/src/features/ontology/PlatformGlossaryTermsSection.tsx` (attached search + `<optgroup>` entity filter + L1–L4 pill filter toolbar, quick-add bar with `<optgroup>` `ontology-level-select` preserving value indices & deduplicated labels, and dense terms table with sibling-level badges and icon-only Edit / Pending / Promote actions).
   - Extend `apps/web/src/features/ontology/useOntologyFeatureController.ts` to support the `"TRIPARTITE"` 3rd tab and `handleUpdateConcept` (preserving all 6 profile translations via `upsertOntologyConceptToApi`).
   - Align `apps/web/src/features/ontology/OntologyPromotionProposalsTab.tsx` to a dense table while preserving all existing `data-testid`s, collision warnings, decision comment inputs, and approve/reject buttons.
   - Refactor `apps/web/src/features/ontology/index.tsx` around `OrciaIntegratedPageHeader` (`icon="vocabulary"`), 3 underline tabs (`ontology-tab-explorer`, `ontology-tab-proposals`, `ontology-tab-tripartite`), `organization-glossary-role-banner` for `ONTOLOGY_LEAD`, `OntologyTripartiteAndStaleSection` in the 3rd tab, and `@orcia/ui`'s `GlossaryTermEditDialog`.
   - Preserve all critical `data-testid`s used by Playwright specs `11` and `17` (`organization-glossary-tab-panel`, `ontology-kb-explorer-panel`, `ontology-tab-explorer`, `ontology-tab-proposals`, `ontology-level-select`, `ontology-concept-name-input`, `ontology-concept-def-input`, `ontology-create-concept-btn`, `ontology-card-<key>`, `promote-btn-<key>`, etc.).
3. **Catalog & Site Sync (`E04-REQ-02`)**
   - Update `CAP-010` in `docs/product/capabilities.yaml` (`route: /glossary`, UI metadata).
   - Run `pnpm site:sync` then `pnpm site:check`.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| `L1a` Unit / Component | `create` | `apps/web/src/__tests__/story-s4-1-platform-glossary-route.test.tsx`; extend `story-33-2b`, `story-23-5`, `story-s2-6` | Verifies 3 tabs, `<optgroup>` entity filter, L1–L4 pills, search/reset, sibling badges, quick-add, edit dialog upsert preserving 6 profiles, collision warnings, tripartite tab, and `/organization?tab=glossary` redirect (`E04-REQ-01`, `E04-REQ-02`). |
| `L1b` Contract / Snapshot | `extend` | `pnpm site:sync`, `pnpm site:check`, `CAP-010` in `docs/product/capabilities.yaml` | Synchronizes catalog route metadata (`/glossary`) and showcase site manifests; verified by `site-check` and `e2e-testids-sync-audit`. |
| `L2` API / DB Integration | `n/a` | None | Zero backend, API, or migration changes; reuses existing `/api/v1/ontology-rag/*` endpoints. |
| `L3` Service / Workflow Integration | `n/a` | None | Zero worker, Dramatiq, or DBOS workflow changes; UI-only route promotion and alignment. |
| `L4` E2E (Playwright) | `n/a` | Preserved specs `07, 11, 14, 15, 16, 17, 21, 23, 29, 31` | Existing `data-testid`s and redirect compatibility preserved for all ontology/organization specs; full Playwright gate runs post-Epic 4 (`INV-7`). |
| `Security` RBAC / Authz | `extend` | `story-20-2-glossaire-ontology-and-promotions.test.tsx`, `story-s4-1-platform-glossary-route.test.tsx` | Preserves `writableScopes`, `ONTOLOGY_LEAD` exclusion from `1_ENTERPRISE`, and server-side RBAC invariants (`INV-1..INV-5`). |
| `L5` Perf / Visual / Static | `extend` | `agent_check.py gate --profile post-worker --auto-format --story-id S4.1` | Static checks, typecheck (`@orcia/ui`, `@orcia/web`), Vitest UI audits, `lint-tests`, and `site:check` all pass (`9/9`). |

**N:N Requirement Links**
- `E04-REQ-01` → `story-s4-1-platform-glossary-route.test.tsx` (3 tabs, `<optgroup>` entity filter, L1–L4 pill filters, search + clear + reset, sibling badges, quick-add, edit dialog upsert preserving 6 profiles, collision warnings & decision comments, tripartite audit tab), `story-20-2-glossaire-ontology-and-promotions.test.tsx`, `story-24-6-packs-counters-microcopy-and-finops.test.tsx`.
- `E04-REQ-02` → `story-s4-1-platform-glossary-route.test.tsx` (`/organization?tab=glossary` redirects to `/glossary`), updated `story-33-2b`, `story-23-5`, `story-s2-6`, `pnpm site:sync`, `pnpm site:check`.

## Untracked Baseline Note

Pre-existing untracked files `apps/web/playwright-results-shard-{0,1,2}.json` were present at baseline and will not be modified or staged.
