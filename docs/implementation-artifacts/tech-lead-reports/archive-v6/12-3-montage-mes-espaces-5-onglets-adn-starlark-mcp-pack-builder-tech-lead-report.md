# Tech Lead Analysis & Implementation Plan — `Story 12.3`: Mounting `Mes Espaces` (5 Sub-Tabs, Starlark DNA Chain, `✨ À valider` Glossary), MCP/A2A `🔌` Test Bench & `orcia-pack-builder` Studio in `apps/web` (`Epic 11`)

- **Story Key**: `12-3-montage-mes-espaces-5-onglets-adn-starlark-mcp-pack-builder`
- **Epic**: `Epic 12` — End-to-End SPA Portal Integration (`apps/web`)
- **Date**: `2026-10-31`
- **Author**: Tech Lead / Senior Dev Agent (Antigravity)
- **Status**: `done`
- **Architecture & UX References**: `AD-14`, `AD-16`, `AD-19`, `AD-20`, `AD-21`, `draft-ux-principes-et-architecture-2026-10-30.md` (Principles D.4, I, J, L, M.1, M.2, M.4, Sections 3 & 4)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business / Technical Context & Problem Statement
Epic 11 delivered the 5 UI primitives in `@orcia/ui` covering Workspace business governance, MCP/A2A services, and the `orcia-pack-builder` studio:
1. **`WorkspaceFiveTabsAndExternalRebaseView`** (Story 11.1): 5-sub-tab navigation (`Vue d'ensemble`, `Documents & Sources`, `Livrables & Artefacts`, `Glossaire & Règles`, `Membres & Équipe`), `workspace_exception_waivers` (`Verrou V1`), and `ExternalEditRebaser` reconciliation (`Verrou V2`).
2. **`DnaStarlarkCompilerAndGlossaryLifecycleView`** (Story 11.2): DNA causal chain (`DIRECTIVE ➔ NORME ➔ MÉCANISME`), Tier 1b `Text-to-Starlark` compiler (`< 2 ms`, `0` LLM tokens at runtime), and `✨ À valider` queue (`<= 15` FIFO + *In-Flow* `Top-3` promotion `Verrou V4`).
3. **`RemoteServiceTestBenchAndMcpExposureView`** (Story 11.3): 4-step live test bench (`🔌 Tester & Découvrir`), `READ_ONLY` vs `WRITE_STAGED_REQUIRED` qualification, and governed MCP exposure (`/api/v1/mcp` under the 7 hardware locks).
4. **`PackBuilderProcessesStudioView`** (Story 11.4): `packages/orcia-pack-builder` studio (Processes 1 to 4: creation with mandatory Violet Human Anchor, *What-If* simulation preserving `run-lock.json`, Tier 1b Starlark certification `< 2 ms`, promotion to Pack with scrubbing).
5. **`HelpArticleGeneratorAndValidatorView`** (Story 11.5): Process 5 `generate-and-attach-help`, deterministic validator `validate_help_article` (`< 5 s`), and hot attachment `< 100 ms`.

These 5 views had to be mounted into the `apps/web` feature panels corresponding to the 8-entry left sidebar menu:
- `/workspaces` & `/spaces` (`WorkspacesFeaturePanel`) $\rightarrow$ `WorkspaceFiveTabsAndExternalRebaseView` + `DnaStarlarkCompilerAndGlossaryLifecycleView`
- `/agents` & `/catalog` (`CatalogFeaturePanel`) $\rightarrow$ `RemoteServiceTestBenchAndMcpExposureView`
- `/processes` & `/gates` (`GatesFeaturePanel`) $\rightarrow$ `PackBuilderProcessesStudioView` + `HelpArticleGeneratorAndValidatorView`
- `/help` & `/ontology` (`OntologyFeaturePanel`) $\rightarrow$ `ContextualHelpColumnAndCenter` (`mode="HELP_MENU_CENTER"`) + `HelpArticleGeneratorAndValidatorView`

### 1.2 GitNexus Impact Analysis (Symbols, Call Sites & Risks)
- **`gitnexus_impact` queries (`WorkspacesFeaturePanel`, `CatalogFeaturePanel`, `direction: "upstream"`)**:
  - Direct caller: `ModuleWorkspaceView` (`apps/web/src/components/ModuleWorkspaceView.tsx`).
  - Preserved invariants: `workspace-topology-empty-state`, `create-workspace-panel`, `workspace-name-input`, `create-workspace-submit-btn`, `catalog-setup-guidance-card`, `catalog-explorer-empty-state`, `gates-empty-state-panel`, `ontology-create-concept-card`.

### 1.3 Refactoring Opportunities & Size Control (< 350 Lines)
- Creation of [`apps/web/src/i18n/locales/epic11_labels.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/i18n/locales/epic11_labels.ts) centralizing bilingual FR/EN labels for the 5 Epic 11 primitives with 100% recursive parity.

---

## 2. Implementation Plan

### 2.1 Bilingual i18n Dictionary (`apps/web/src/i18n/locales/epic11_labels.ts`)
- Defined `Epic11DictionarySection` (`workspaceFiveTabs`, `dnaStarlarkGlossary`, `remoteServiceTestBench`, `packBuilderStudio`, `helpArticleGenerator`) and integrated it into `types.ts`, `fr.ts`, and `en.ts`.

### 2.2 Mounting in the 4 Feature Panels (`apps/web/src/features/*`)
- **`apps/web/src/features/workspaces/index.tsx`**: Mounted `WorkspaceFiveTabsAndExternalRebaseView` (interactive navigation across the 5 sub-tabs) and `DnaStarlarkCompilerAndGlossaryLifecycleView` (Starlark compilation/signing and *In-Flow* glossary promotion).
- **`apps/web/src/features/catalog/index.tsx`**: Mounted `RemoteServiceTestBenchAndMcpExposureView` (4-step `🔌` test bench and `/api/v1/mcp` MCP exposure toggle).
- **`apps/web/src/features/gates/index.tsx`**: Mounted `PackBuilderProcessesStudioView` (Processes 1 to 4 of `orcia-pack-builder`) and `HelpArticleGeneratorAndValidatorView` (Process 5 `generate-and-attach-help`).
- **`apps/web/src/features/ontology/index.tsx`**: Mounted `ContextualHelpColumnAndCenter` (`mode="HELP_MENU_CENTER"`) at the top of `/help` to provide the complete Help Center (search by routes/packs, anchors, and `@v(N-1)` rollback).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created or Modified
| File | Type | Role |
|---|---|---|
| `apps/web/src/i18n/locales/epic11_labels.ts` | Created | Bilingual FR/EN labels for the 5 Epic 11 primitives |
| `apps/web/src/i18n/types.ts` | Modified | Extended `TranslationDictionary` with `Epic11DictionarySection` |
| `apps/web/src/i18n/locales/fr.ts` | Modified | Included `EPIC11_FR_LABELS` |
| `apps/web/src/i18n/locales/en.ts` | Modified | Included `EPIC11_EN_LABELS` |
| `apps/web/src/features/workspaces/index.tsx` | Modified | Mounted `WorkspaceFiveTabsAndExternalRebaseView` and `DnaStarlarkCompilerAndGlossaryLifecycleView` |
| `apps/web/src/features/catalog/index.tsx` | Modified | Mounted `RemoteServiceTestBenchAndMcpExposureView` |
| `apps/web/src/features/gates/index.tsx` | Modified | Mounted `PackBuilderProcessesStudioView` and `HelpArticleGeneratorAndValidatorView` |
| `apps/web/src/features/ontology/index.tsx` | Modified | Mounted `ContextualHelpColumnAndCenter` (`HELP_MENU_CENTER`) |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modified | Vitest integration test verifying `/workspaces`, `/agents`, `/processes`, and `/help` |

### 3.2 Test Layer Validation (`AD-17`) & Quality
- **FR/EN i18n parity**: `100%` (`collectNestedKeys`).
- **Zero hex colors & Feature-Sliced isolation (`M11`, `AD-19`)**: `PASS`.
- **`@orcia/ui` & `@orcia/web` suite**: `pnpm turbo run lint typecheck test` `0` errors.
