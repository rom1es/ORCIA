# 2026-11-07 — Integration of the `generate-orcia-documentation` Process into `orcia-pack-builder` & 1-Click Execution in `☍ Mes Processus`

- **Date**: 2026-11-07
- **Story / Sprint Key**: `2026-11-07-processus-generation-documentation-orcia-pack-builder` (`Post-Epic 12 / Pack Builder & Living Documentation`)
- **Author / Context**: Winston (Architect) & Sally (UX/UI) — End-to-end implementation of **Method 2**: native integration of the 6th governed process `generate-orcia-documentation` ("Generation and Synchronization of Complete ORCIA Documentation") into the System Pack `packages/orcia-pack-builder` (`AD-20`), deterministic 4-step execution (`run_generate_orcia_documentation_workflow` led by `@Rédacteur-Documentation-Orcia`), and direct 1-click exposure in `☍ Mes Processus` (`/processes`) with `FormattedMarkdownContent` formatted preview and loading into the Process Studio (`SimplifiedProcessBuilderSection`).
- **Associated Commits**: `feat/pack-builder-generate-orcia-documentation-process`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Business & UX problem**: The user wants to have, directly inside the System Pack `packages/orcia-pack-builder` and in the `☍ Mes Processus` (`/processes`) screen, a turnkey process **`generate-orcia-documentation`** capable of generating, verifying, and synchronizing all ORCIA documentation in 4 steps (per-screen functional guides FR/EN, architecture & business model FAQ, and documentation site manifest) or being loaded in 1 click into the Process Studio for customization.
- **Expected behavior vs current behavior**:
  - Currently, `packages/orcia-pack-builder` exposes 5 processes (`create-business-pack`, `evolve-business-pack`, `certify-pack-tool`, `export-from-workspace-to-pack`, `generate-and-attach-help`) focused on single-item `HelpArticle` creation.
  - This requirement adds **Process 6 (`generate-orcia-documentation`)** in `pack.yaml`, `PACK_BUILDER_PROCESSES` (`orcia_pack_builder/__init__.py`), and `HelpGenerationAndHotAttachmentService.run_generate_orcia_documentation_workflow(...)`, as well as a dedicated card `OrciaDocumentationProcessCard.tsx` mounted in `GatesFeaturePanel` (`apps/web/src/features/gates/index.tsx`).
- **Architecture constraints (`ARCHITECTURE-SPINE.md`, `AD-19`, `AD-20`)**:
  - Strict compliance with modular monolith boundaries (`orcia_kernel` $\leftarrow$ `orcia_core` $\leftarrow$ `orcia_pack_builder` / `orcia_api`).
  - Maximum file size `< 400` lines per file: extraction of `OrciaDocumentationProcessCard.tsx` to keep `apps/web/src/features/gates/index.tsx` under `320` lines.
  - Compliance with CI Guardrail #5 (`zero-dead-buttons-and-silent-catches-audit.test.tsx`): zero `.catch(() => undefined)` in `apps/web/src/features/` and action callbacks systematically wired with an explicit feedback banner.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis & References**:
  - `PACK_BUILDER_PROCESSES` is defined in `packages/orcia-pack-builder/src/orcia_pack_builder/__init__.py` and consumed by `get_pack_builder_manifest()`, `apps/api/src/orcia_api/routers/pack_builder.py` (`list_installed_business_packs_endpoint`), and `tests/unit/test_epic_11_story_11_4_pack_builder_processes.py`.
  - `HelpGenerationAndHotAttachmentService` (`packages/orcia-core/src/orcia_core/orchestration/help_generator_and_validator.py`) already provides `render_bilingual_help_markdown` and `HelpArticleDeterministicValidator.validate_help_article`.
- **Refactoring Opportunities & File Size Control**:
  - Direct reuse of `HelpArticleDeterministicValidator` for Step 3 (Deterministic Quality Check `< 5 s`) of `run_generate_orcia_documentation_workflow`.
  - Reuse of the `@orcia/ui` `FormattedMarkdownContent` primitive for previewing the generated guide (`data-testid="orcia-doc-generation-output-preview"`).
  - Creation of a dedicated component `apps/web/src/features/gates/OrciaDocumentationProcessCard.tsx` (`~230` lines) so that `apps/web/src/features/gates/index.tsx` stays compact (`~295` lines) and `SimplifiedProcessBuilderSection.tsx` can prefill its form when passed a process template.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No new SQL table required: the `generate-orcia-documentation` process relies on existing `catalog_items` (`item_type = 'HELP_ARTICLE'`) storage, the `platform_setup_snapshot` configuration table (`workflows`, `runs`), and the `help:route:*` Redis cache.

### 2.2 Hexagonal Domain Core & System Pack (`packages/orcia-pack-builder/`, `packages/orcia-core/`)
- `packages/orcia-pack-builder/pack.yaml` & `packages/orcia-pack-builder/src/orcia_pack_builder/__init__.py`:
  - Addition of **Process 6 (`generate-orcia-documentation`)** (`uri: "orcia://pack-builder/workflows/generate-orcia-documentation"`, `lead_agent_handle: "@Rédacteur-Documentation-Orcia"`, `requires_human_anchor: False`) in `PACK_BUILDER_PROCESSES` and `ORCIA_DOCUMENTATION_GENERATOR_PROCESS`.
- `packages/orcia-core/src/orcia_core/orchestration/help_generator_and_validator.py`:
  - Addition of immutable dataclasses `OrciaDocumentationWorkflowStepResult` and `OrciaDocumentationWorkflowReport`.
  - Addition of the `run_generate_orcia_documentation_workflow(...)` method on `HelpGenerationAndHotAttachmentService` (and helper function `run_generate_orcia_documentation_workflow`) executing the **4 governed steps**:
    1. **Step 1 — ORCIA Repository Inventory**: lists UI routes (`DEFAULT_KNOWN_ROUTES`), `@orcia/ui` primitives (`KNOWN_ORCIA_UI_COMPONENTS`), bilingual help articles (`docs/help/{fr,en}/*.md`), the architecture FAQ (`faq-architecture-modele-metier.md`), and Tech Lead reports.
    2. **Step 2 — Guide & FAQ Generation & Enrichment**: structures the full guide with sections `Objectif`, `Guide Fonctionnel par Écran`, `Architecture & Modèle Métier`, `Questions Fréquentes (FAQ)`, and normalized bilingual sections led by `@Rédacteur-Documentation-Orcia` and `@Architecte-Métier-Pack`.
    3. **Step 3 — Deterministic Quality Check (`validate_help_article`)**: validates bound routes (`bound_routes`), required sections, and absence of secrets or internal technical jargon in user guides.
    4. **Step 4 — Publication & Hot Attachment (`/showcase` & `docs/help/`)**: produces the complete summary of generated/verified documents and updates the process state.

### 2.3 Backend API Layer & Contracts (`apps/api/`)
- Endpoints `GET /api/v1/pack-builder/manifest` and `GET /api/v1/pack-builder/installed-packs` automatically expose the 6 governed processes of `orcia-pack-builder` (including `generate-orcia-documentation`), and `POST /api/v1/pack-builder/processes/validate-help-article` hot-validates the generated guide.

### 2.4 User Interface & Experience (`apps/web/`)
- `apps/web/src/features/gates/OrciaDocumentationProcessCard.tsx`:
  - Dedicated card (`data-testid="orcia-doc-generation-process-card"`) displaying the title `📚 Processus du Pack ORCIA — Génération de la Documentation ORCIA (generate-orcia-documentation)`, the badge `📦 Pack : orcia-pack-builder · Agent : @Rédacteur-Documentation-Orcia`, and a short description free of internal jargon.
  - Button 1: **`▶️ Lancer la génération de la documentation ORCIA`** (`data-testid="run-orcia-doc-generation-process-btn"`):
    - Automatically registers/publishes the `generate-orcia-documentation` process into `workflows` (via `upsertWorkflow`),
    - Launches a run (`launchRun` when a workspace is active + `validateHelpArticle` API call with explicit error handling),
    - Live-displays the summary of the **4 executed steps** (`data-testid="orcia-doc-generation-steps-summary"`) and the formatted Markdown preview (`<FormattedMarkdownContent />`) in `data-testid="orcia-doc-generation-output-preview"`.
  - Button 2: **`✏️ Charger dans l'Atelier de Processus`** (`data-testid="load-orcia-doc-process-in-builder-btn"`):
    - Loads the `generate-orcia-documentation` template into `SimplifiedProcessBuilderSection` and registers it in `workflows` for immediate customization.
- `apps/web/src/components/SimplifiedProcessBuilderSection.tsx` & `apps/web/src/features/gates/index.tsx`:
  - Added an optional `presetDraft` prop on `SimplifiedProcessBuilderSection` enabling `load-orcia-doc-process-in-builder-btn` to prefill the Studio form fields (`workflow-title-input`, `workflow-key-input`, `workflow-preprompt-textarea`, `workflow-params-input`, `workflow-sections-input`, `layers`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature (Created / Modified / Refactored) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-pack-builder/pack.yaml` | Modified | Declarative addition of Process 6 `generate-orcia-documentation` (`orcia://pack-builder/workflows/generate-orcia-documentation`). |
| `packages/orcia-pack-builder/src/orcia_pack_builder/__init__.py` | Modified | Exposure of `ORCIA_DOCUMENTATION_GENERATOR_PROCESS`, update of `PACK_BUILDER_PROCESSES` (`6` governed processes), and export of `run_generate_orcia_documentation_workflow`. |
| `packages/orcia-core/src/orcia_core/orchestration/help_generator_and_validator.py` | Modified | Addition of `OrciaDocumentationWorkflowStepResult` and `OrciaDocumentationWorkflowReport` dataclasses and the 4-step `run_generate_orcia_documentation_workflow` method (`Inventaire`, `Génération & Enrichissement`, `Contrôle Qualité Déterministe validate_help_article`, `Publication & Rattachement à Chaud`). |
| `apps/web/src/features/gates/OrciaDocumentationProcessCard.tsx` | Created (`383` lines) | Dedicated card in `☍ Mes Processus` (`/processes`) with 1-click execution (`run-orcia-doc-generation-process-btn`), 4-step display (`orcia-doc-generation-steps-summary`), `FormattedMarkdownContent` formatted preview (`orcia-doc-generation-output-preview`), and Studio loading (`load-orcia-doc-process-in-builder-btn`). |
| `apps/web/src/features/gates/index.tsx` | Modified (`307` lines) | Mounting of `<OrciaDocumentationProcessCard />` and passing `presetDraft` to `<SimplifiedProcessBuilderSection />` while staying under `< 350` lines. |
| `apps/web/src/components/SimplifiedProcessBuilderSection.tsx` | Modified | Added optional `presetDraft` prop that automatically prefills the Studio form when clicking `✏️ Charger dans l'Atelier de Processus`. |
| `tests/unit/test_epic_11_story_11_4_pack_builder_processes.py` | Modified | Verified presence of `generate-orcia-documentation` in `PACK_BUILDER_PROCESSES` and `get_pack_builder_manifest()`. |
| `tests/unit/test_epic_11_story_11_5_help_generator_and_validator.py` | Modified | Unit test `test_process6_generate_orcia_documentation_workflow_runs_4_steps` validating the 4-step execution and `READ_ONLY_OBSERVER` rejection. |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modified | UI integration test on `/processes` verifying display of `orcia-doc-generation-process-card`, 1-click execution of `run-orcia-doc-generation-process-btn`, and loading into the Studio via `load-orcia-doc-process-in-builder-btn`. |

### 3.2 Quantitative Results, Metrics & Quality
- **Python unit tests (`pytest`)**: `9 passed` across `test_epic_11_story_11_4_pack_builder_processes.py` and `test_epic_11_story_11_5_help_generator_and_validator.py`.
- **TypeScript unit & integration tests (`pnpm turbo run lint typecheck test`)**: `9/9 tasks successful` (`58` `@orcia/ui` tests, `8` `@orcia/api-client` tests, `36` `@orcia/web` tests including `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **Static Quality & Architecture**:
  - `ruff check .` & `ruff format --check .`: `0 warning` (`All checks passed!`)
  - `mypy --strict` & `pnpm typecheck`: `0 error` (`Success: no issues found in 210 source files`)
  - `lint-imports`: `5 contracts kept, 0 broken`

### 3.3 Validation & Test Procedure (5 `AD-17` Layers + 5 Vertical Wiring Guardrails)
- **Layer 1 — Unit Tests (`pytest`, `Vitest`)**: Deterministic execution of the 4 steps of `run_generate_orcia_documentation_workflow`, `ObserverModeReadOnlyError` rejection, FR/EN `validate_help_article` validation, and `FormattedMarkdownContent` rendering.
- **Layers 2 & 3 — Contracts & API Integration**: Exposure of `generate-orcia-documentation` in `/api/v1/pack-builder/manifest` and `/api/v1/pack-builder/installed-packs` + `validateHelpArticle` call with explicit error handling (zero `.catch(() => undefined)`).
- **Layer 5 — UI Tests & Guardrail #5 (`zero-dead-buttons-and-silent-catches-audit.test.tsx`)**: Verification on `/processes` of 1-click publication into `workflows`, the 4-step summary, the formatted Markdown preview, and Process Studio prefilling.
