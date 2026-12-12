# Story 23.3 — Zone 4 (`Aide Contextuelle`) 100% Route-Fidelity, Restored `DESIGN.md` Blocks & Internal Plumbing Removal

- **Date**: 2026-11-19
- **Story / Sprint Key**: `23-3-zone-4-aide-contextuelle-fidele-a-la-route-et-4-blocs-design-md` (`Epic 23` — Wave 1 `P1`/`P2`)
- **Capability(ies)**: `CAP-064`, `CAP-068` — classification: `feature` + `ux` (`REM23-05` / `ARCH23-04`, `P1-UX-5`, `P2-UX-8`)
- **Author / Context**: `22.10-impl` (scoping) / `23.3-impl` & `23.3-test` / validated `APPROVED` by `23.3-validate`. Aligns Zone 4 (`Aide Contextuelle`) with the active screen (`/assistant` != `/cockpit`), natively restores the `4` blocks prescribed by `DESIGN.md` (`À quoi sert cet écran`, `EN N GESTES`, amber callout `UN EXEMPLE RÉEL`, `CE QUI COINCE SOUVENT`), hides internal plumbing (`@1.0.0`, `BASE → PACK → WORKSPACE (core)`), and clearly indicates bottom overflow scrolling.
- **Associated Commits**: `feat(epic-23): story 23.3 - align zone 4 route contextual help with 4 design.md blocks`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Visual Evidence Noted by Sally (`notes-audit-sally-ux.md`, `P1-UX-5`, `P2-UX-8`)**:
  - On [`#2` (`00-stack-smoke`)](../e2e-campaign-epic-22/screenshots/00-stack-smoke/desktop-cockpit--apres-reset-jour-0-la-modale-de-premier-administrateur-est-presentee--passed.png) and [`#5` (`01-day0-boot`)](../e2e-campaign-epic-22/screenshots/01-day0-boot-and-f5-persistence/desktop-cockpit--le-premier-administrateur-cree-survit-a-un-f5-sans-localstorage-rehydratation-postgresql--passed.png) (`/cockpit`), Zone 4 displays `Les 3 modes de réponse de Mon Assistant` whose names (`Réponse rapide`, `Avec un agent`, `Analyse approfondie`) also contradict the selector visible on screen (`Polyvalent · Standard`), and the bottom of the column is clipped sharply even at `1362 px`.
  - On [`#7` (`02-assistant` fail)](../e2e-campaign-epic-22/screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-tour-d-assistant-traverse-le-navigateur-l-api-et-la-cassette-llm-0-et-affiche-une-rep--failed.png), [`#8` (`02-assistant` F5)](../e2e-campaign-epic-22/screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-dossier-cree-dans-un-espace-est-rehydrate-depuis-l-api-apres-un-vrai-f5-cache-navigat--passed.png), and [`#9` (`02-assistant` PG)](../e2e-campaign-epic-22/screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-dossier-survit-au-redemarrage-de-l-api-persistance-postgresql--passed.png) (`/assistant`), Zone 4 still renders the **Cockpit** card (`ⓘ Décisions en attente et relectures : "Le Cockpit regroupe..."`) and exposes `@1.0.0` + `Sources du guide : BASE → PACK → WORKSPACE (core)`.
- **Root Causes Identified by Winston (`ARCH23-04`)**:
  1. [`ShellContextualHelpColumn.tsx#L71`](../../../apps/web/src/components/ShellContextualHelpColumn.tsx#L71) systematically **overwrites** the sections returned by `GET /api/v1/help/resolve` with `contextualHelpArticle.sections` coming from [`_contextualHelpSections.ts#L269-L301`](../../../apps/web/src/components/_contextualHelpSections.ts#L269-L301) (`GENERAL_SECTIONS_FR`, which injects `"cockpit-decisions"` and `"assistant-modes"` on every route except `/configuration`).
  2. [`ShellContextualHelpColumn.tsx#L40-L48`](../../../apps/web/src/components/ShellContextualHelpColumn.tsx#L40-L48) optimistically pre-populates `resolvedLayers = ["BASE", "PACK", "WORKSPACE"]` and `rollbackAvailable = true` before resolution, and `L86-L88` silently swallows errors (`catch {}` — explaining the drift between `#7` and `#8`).
  3. [`contextual_help_loader.py#L17-L32,L75-L123`](../../../packages/orcia-core/src/orcia_core/catalog/contextual_help_loader.py#L17-L32) folds existing `docs/help/fr/*.md` sections (`## Un exemple réel` and `## Ce qui coince souvent`) into generic accordions (`key_terms_items` and `faq_items` with `openFaq = false` in `ContextualHelpColumnAndCenter.tsx#L93`), preventing the 4 `DESIGN.md` blocks from being displayed.
  4. [`FourZoneHelpAsideColumn.tsx#L31-L32`](../../../packages/ui/src/primitives/FourZoneHelpAsideColumn.tsx#L31-L32) applies `maxHeight: "calc(100vh - 52px)"` with `overflowY: auto` without any visual scroll indicator at the bottom of the panel.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `ContextualHelpResolutionService` (`packages/orcia-core/src/orcia_core/catalog/contextual_help.py:L74-L378`):
    - `impactedCount: 7`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 4` (`_autonomous_supervision_ops.py`, `_sql_autonomous_rollback.py`, `autonomous_supervision.py`, `help_generator_and_validator.py`), `d=2: 3` (`orchestration/__init__.py`, `_help_orcia_docs_workflow.py`, `sql_autonomous_supervision.py`), `modules_affected: 6`.
  - `ShellContextualHelpColumn` (`apps/web/src/components/ShellContextualHelpColumn.tsx:L23-L154`):
    - `impactedCount: 121`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 1` (`InnerShellContainer`), `d=2: 87`, `d=3: 33`, `processes_affected: 195`, `modules_affected: 20`.
- **File Size & Refactoring (`> 300–400` L)**:
  - `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx` is **`394` lines** (at the `400` L threshold). Adding structured blocks `EN N GESTES`, amber callout `UN EXEMPLE RÉEL`, and `CE QUI COINCE SOUVENT` would push it past `450` L: it must be split into two primitives (`ContextualHelpColumnView.tsx` and `HelpCenterCatalogView.tsx`, `< 260` L each) re-exported from `@orcia/ui`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No PostgreSQL migration required: `catalog_items` (`HELP_ARTICLE`) already stores the JSON / Markdown payload; enriching the DTO fields extracted on read (`real_example_text`, `common_pitfalls_items`) is done backward-compatibly from `docs/help/{fr,en}/*.md` and persisted articles.

### 2.2 Hexagonal Core Domain (`packages/orcia-core/`)
1. **`packages/orcia-core/src/orcia_core/catalog/contextual_help_loader.py`**:
   - Extend `parse_declarative_help_markdown` (`L17-L32`, `L75-L123`) to explicitly extract dedicated sections:
     - `purpose_summary` (`## À quoi sert cet écran`)
     - `steps_items` (`## En N gestes` / numbered list)
     - `real_example_text` (`## Un exemple réel` — distinct from `key_terms_items`)
     - `common_pitfalls_items` (`## Ce qui coince souvent` — distinct from `faq_items`)
   - Preserve backward compatibility on any article already stored in the database that does not yet contain these dedicated sections (clean structured fallback without cross-route re-injection).
2. **`docs/help/fr/assistant.md` & `docs/help/fr/cockpit.md` (+ `en/`)**:
   - Synchronize `/assistant` selector terminology (`Standard` / `Approfondi`) and verify strict absence of any vocabulary from another route in each guide.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
1. **`apps/api/src/orcia_api/schemas/catalog.py` & `routers/portal_and_help.py#L121-L151`**:
   - Enrich `HelpArticleSchemaItem` with `real_example_text: str | None = None` and `common_pitfalls_items: list[str] = []` (in addition to typed sections of the resolved article).
   - Verify that `GET /api/v1/help/resolve` returns the sections and blocks exclusive to the requested route (`route=/assistant` != `/cockpit`).
   - Regenerate `@orcia/api-client` (`openapi-typescript` `0-diff`).

### 2.4 UI & Experience (`apps/web/`, `packages/ui/`)
1. **`apps/web/src/components/contextualHelpCatalog.ts` & `_contextualHelpSections.ts`**:
   - Remove the catch-all `GENERAL_SECTIONS_FR/EN` export mixed across all routes; organize local fallbacks by exact route (`SECTIONS_BY_ROUTE["/cockpit"]`, `SECTIONS_BY_ROUTE["/assistant"]`, etc.) aligned with `docs/help/`.
2. **`apps/web/src/components/ShellContextualHelpColumn.tsx` (`154` L)**:
   - Remove the `L71` overwrite (`sections: contextualHelpArticle.sections`) when `/api/v1/help/resolve` provides route data; stop optimistically initializing `resolvedLayers = ["BASE", "PACK", "WORKSPACE"]` or `rollbackAvailable = true` (`L40-L48`) — use the loading state followed by the actual returned layers.
   - Replace the silent `catch {}` (`L86-L88`) with structured logging + a discrete non-blocking error state if help loading fails.
3. **`packages/ui/src/primitives/ContextualHelpColumnView.tsx` (split from `ContextualHelpColumnAndCenter.tsx`) & `FourZoneHelpAsideColumn.tsx`**:
   - Natively render in Zone 4 the `4` `DESIGN.md` blocks:
     1. `À quoi sert cet écran`
     2. `EN N GESTES` (readable numbered steps)
     3. Dedicated amber callout `UN EXEMPLE RÉEL` (accessible, WCAG AA contrast `>= 4.5:1`)
     4. `CE QUI COINCE SOUVENT` (expanded / directly readable without having to guess a collapsed accordion)
   - Hide technical plumbing (`@1.0.0`, `Sources du guide : BASE → PACK → WORKSPACE (core)`) behind a `Détails techniques` drawer visible only to users with the admin role (`showTechnicalMetadata`), or collapsed by default outside admin inspection.
   - In `FourZoneHelpAsideColumn.tsx#L31-L32`, add a visual scroll indicator at the bottom of the column (subtle gradient + discrete label `Défiler pour voir la suite ↓` automatically hidden once the bottom is reached).

### 2.5 Impact Analysis on the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python `pytest`)**: unit tests for `parse_declarative_help_markdown` (`real_example_text`, `common_pitfalls_items`, preserving `assistant.md` != `cockpit.md` content).
- **Layer 1b (`Vitest`)**: `@orcia/ui` + `@orcia/web` tests verifying on `/assistant` the total absence of `"Le Cockpit regroupe..."` cards and display of the 4 `DESIGN.md` blocks, absence of `@1.0.0` / `BASE → PACK → WORKSPACE` in standard user mode, and a clean error state if `/api/v1/help/resolve` fails.
- **Layer 2 (`testcontainers` PG18)**: extension of `test_contextual_help_and_accostage_postgres18.py` verifying the new OpenAPI fields on `GET /api/v1/help/resolve?route=/assistant` and `?route=/cockpit`.
- **Layer 3**: `openapi-typescript` `0-diff`, `Schemathesis`, `ruff`, `mypy --strict`, `pnpm turbo run lint typecheck test`.
- **Layer 5 (E2E)**: `09-pack-builder-and-contextual-help.spec.ts` and `21-assistant-citations-v5-audit-help-showcase.spec.ts` verifying route-by-route fidelity of Zone 4 after `F5`.

---

## 3. Summary of Changes & Results (Post-Implementation)

> *Validated (`APPROVED`) by `23.3-validate`; `CAP-064` & `CAP-068` remain `failed_e2e` in `docs/product/capabilities.yaml` until the full `Story 23.7` campaign.*

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/catalog/contextual_help_models.py` (`121` L), `contextual_help_loader.py` (`263` L), `contextual_help_resolver.py` (`101` L), `contextual_help.py` (`384` L), `_internal/sql_contextual_help.py` (`363` L) | Modification | Added dedicated fields `real_example_text` (`## Un exemple réel` / `## A real example`) and `common_pitfalls_items` (`## Ce qui coince souvent` / `## Common pitfalls`), strict separation from `key_terms_items`/`faq_items`, backward-compatible backfill in `dict_to_help_article`, `pack="core"` default, and persistence/hydration in `catalog_items.metadata_jsonb`. |
| `docs/help/fr/assistant.md`, `docs/help/en/assistant.md` & `packs/sdlc/help/{fr,en}/spaces-sources.md` | Modification | Aligned terminology with the active selector (`/assistant`: `Polyvalent · Standard` / `Approfondi`, `Versatile · Standard` / `In-Depth`), removed old contradictory labels, and removed `- /spaces` binding on `packs/sdlc` (confined to `/spaces/.../sources`). |
| `apps/api/src/orcia_api/schemas/catalog.py` (`339` L), `apps/api/src/orcia_api/routers/portal_and_help.py` (`194` L), `packages/api-client/{openapi.json,src/generated/schema.ts}` | Modification / Generation | Exposed `real_example_text` and `common_pitfalls_items` on `HelpArticleSchemaItem`, defaulted `pack="core"` on `GET /api/v1/help/resolve`, and regenerated OpenAPI 3.1 `0-diff`. |
| `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx` (`27` L), `ContextualHelpTypes.ts` (`75` L), `ContextualHelpSharedBlocks.tsx` (`187` L), `ContextualHelpSectionsAndFooter.tsx` (`193` L), `ContextualHelpColumnView.tsx` (`154` L), `HelpCenterCatalogView.tsx` (`114` L), `packages/ui/src/index.ts`, `styles/tokens.css` | Refactoring / Creation / Modification | Modular `< 200` L split, native rendering of the **4 `DESIGN.md` blocks**, non-duplication in `HelpCenterCatalogView` when `keyTermsItems`/`faqItems` are empty, i18n support for `askAssistantPrefillTemplate` & `targetedHelpBadgeLabel` (`0` FR text in EN), hiding `@version`/`Sources du guide` outside `PLATFORM_ADMIN`, `<details>` guard on non-empty metadata and collapsed by default for `PLATFORM_ADMIN`. |
| `packages/ui/src/primitives/FourZoneHelpAsideColumn.tsx` (`115` L) & `FourZoneShellTypes.ts` | Modification | Added opaque sticky indicator (`backgroundColor: "var(--color-bg-surface)"`) `data-testid="contextual-help-scroll-indicator"` (`Défiler pour voir la suite ↓`) shown only upon vertical overflow. |
| `apps/web/src/components/ShellContextualHelpColumn.tsx` (`168` L), `_contextualHelpSections.ts` (`272` L), `_contextualHelpSectionsEn.ts` (`231` L), `contextualHelpCatalog.ts` (`211` L), `apps/web/src/routes/help.tsx` (`165` L), `apps/web/src/features/workspaces/WorkspaceStudioCardsAndDetailView.tsx` (`491` L), `apps/web/src/i18n/locales/{ontology_glossary_labels,shell_and_search_labels}.ts` | Modification / Refactoring | Removed `GENERAL_SECTIONS_FR/EN` and optimistic overwrite in `ShellContextualHelpColumn`, strict per-route resolution, `!isAuthenticated` guard preventing `/api/v1/help/resolve` calls at Day 0 / `/login`, structured `console.warn` logging without silent `catch {}`, `version: ""` on `/help` fallback, and `contextual-info-trigger-workspace-sources` trigger on `/spaces` even with `0` workspaces. |
| `tests/unit/test_contextual_help_route_resolution.py` (`699` L) & `tests/integration/test_contextual_help_and_accostage_postgres18.py` (`273` L) | Modification / Extension | Covered `parse_declarative_help_markdown`, `dict_to_help_article` backward compatibility, FR/EN `assistant.md`, `pack="core"` default + `packs/sdlc`, `seed_help_articles_to_pg18_sql`/`row_to_help_dict`, and HTTP $\rightarrow$ PG18 verification (`create_app()` with no override) of `GET /api/v1/help/resolve?route=/assistant` != `?route=/cockpit`. |
| `packages/ui/src/__tests__/story-23-3-contextual-help-design-blocks.test.tsx`, `apps/web/src/__tests__/story-23-3-zone4-route-fidelity-and-no-unauth-resolve.test.tsx`, `apps/web/src/__tests__/{anti-jargon-and-secrets-ui-audit.test.ts,vitestAutonomousSupervisionMockHandlers.ts}` | Creation / Modification | Layer 1b suites verifying the 4 `DESIGN.md` blocks, `askAssistantPrefillTemplate` / `targetedHelpBadgeLabel`, `HelpCenterCatalogView` non-duplication, scroll indicator, `GENERAL_SECTIONS_*` removal, `/assistant` != `/cockpit` fidelity, admin hiding/collapsing, `0` unauthenticated calls (`/login` / Day 0), clean error fallback, and `/spaces` trigger at `0` workspaces. |

### 3.2 Metrics, Quantitative Results & Quality
- **Test Coverage (`COVERAGE_CORE=ctrace`, unit + PG18 integration `contextual_help*`)**: **`94.32 %`** (`458` statements, `158` branches, `--cov-fail-under=90` met) — `contextual_help_models.py` (`100 %`), `contextual_help_resolver.py` (`98 %`), `contextual_help.py` (`95 %`), `contextual_help_loader.py` (`93 %`), `sql_contextual_help.py` (`92 %`).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **`0` errors** (`1,258` formatted files).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **`0` errors** (`551` verified files).
  - `.venv/bin/lint-imports`: **`5 kept, 0 broken`** (`AD-19` & `AD-20`).
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff`**.
  - `pnpm turbo run lint typecheck test --concurrency=2`: **`9/9` tasks passed** (**`338/338` tests**: `@orcia/api-client` `3` files / `20` tests; `@orcia/ui` `28` files / `117` tests; `@orcia/web` `53` files / `201` tests, including `anti-jargon-and-secrets-ui-audit.test.ts` and `zero-dead-buttons-and-silent-catches-audit.test.tsx` at `100 %`).
  - `npx gitnexus analyze` (`37,981` nodes, `94,193` edges) + `gitnexus_detect_changes({repo: "/home/romain/Documents/Projects/ORCIA", scope: "all"})`: `changed_count: 30`, `changed_files: 32`, `affected_count: 0`, `risk_level: "low"`.

### 3.3 Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a & Layer 2 (Python + PG18 `testcontainers` without override)**: `.venv/bin/pytest tests/unit/test_contextual_help_route_resolution.py tests/unit/test_epic_9_story_9_5_contextual_help.py tests/integration/test_contextual_help_and_accostage_postgres18.py tests/unit/test_epic22_to_epic23_traceability.py tests/unit/test_capabilities_registry.py` $\rightarrow$ **`77 passed`**.
- **Layer 1b (TS/JS Vitest)**: `338/338` tests green (`@orcia/api-client` `20`, `@orcia/ui` `117`, `@orcia/web` `201`).
- **Layer 5 (Playwright Desktop Canary Chain `--project=desktop-cockpit --retries=0 --timeout=35000`, `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-canary-23-3`)**: **`11 passed / 2 failed`** out of `13` tests:
  - `00-stack-smoke.spec.ts` (`4/4` **PASS**)
  - `01-day0-boot-and-f5-persistence.spec.ts` (`2/2` **PASS**)
  - `02-assistant-streaming-and-folders.spec.ts` (`3/3` **PASS** — Zone 4 properly displays `Mon Assistant : questions, dossiers et citations vérifiées`, `Polyvalent · Standard`, the amber `UN EXEMPLE RÉEL` callout, `Défiler pour voir la suite ↓`, and `▶ Détails techniques` collapsed by default)
  - `03-human-led-anchor-and-arbitration.spec.ts` (`1/1` **PASS**)
  - `09-pack-builder-and-contextual-help.spec.ts` (`1/1` **PASS**)
  - `21-assistant-citations-v5-audit-help-showcase.spec.ts` #1 (`L22`, known `Story 23.5` **FAIL**: `L131` `assistant-citation-pills-and-artifact-card` missing)
  - `21-assistant-citations-v5-audit-help-showcase.spec.ts` #2 (`L166`, **assertions on `/help`, `/spaces`, `contextual-info-trigger-workspace-sources`, Zone 4 `"unité d'organisation"`, `/showcase`, and `reloadClearingStorage` all PASS**, then **FAIL** only at `L223` `expect(errors).toEqual([])` due to `23` `HTTP 401` responses outside `23.3` scope on `/api/v1/org-units`, `/api/v1/orchestration/state`, and `/api/v1/users/me/preferences` during Day 0 boot / reload; `0` errors on `/api/v1/help/resolve`, all returning `200`).
