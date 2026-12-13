# Tech Lead Analysis & Implementation Report — Story 11.5: Process 5 `generate-and-attach-help`, Deterministic Validator `validate_help_article` (Tier 1 `< 5 s`) & Hot Attachment / Git Export

> **Status**: `DONE`
> **Date**: `2026-10-31`
> **Author**: Tech Lead / Senior Dev Agent
> **References**: [`epics.md` (Story 11.5)](../../planning-artifacts/epics.md#L1350-L1369) · [`ARCHITECTURE-SPINE.md`](../../planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md) · [`DESIGN.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md) · [`EXPERIENCE.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md)

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Coding)

### 1.1 Functional Context & Problem Statement
To guarantee that no new feature or new Business Pack is ever shipped without up-to-date contextual help (`Principle D.4`, `AD-5`, `AD-9`, `AD-18`, `AD-19`, `AD-20`), **Story 11.5** implements **Process 5 (`orcia://pack-builder/workflows/generate-and-attach-help`)** in `packages/orcia-pack-builder`:
1. **Bilingual authoring (`fr`/`en`) by `@Rédacteur-Documentation-Orcia` (Step 2)**:
   - Generates the Markdown `HelpArticle` sheet in French and English with complete declarative YAML frontmatter (`id`, `version`, `bound_routes`, `pack_id`, `roles_allowed`, `glossary_terms`, `related_workflows`) and the 3 mandatory sections equipped with `#` anchors.
2. **Deterministic Gate `validate_help_article` in Tier 1 Sandbox `< 5 s` (Step 3)**:
   - Automatically verifies:
     1. That every route in `bound_routes` exists in the TanStack Router tree or in the Pack manifest;
     2. That no non-existent UI component in `@orcia/ui` is cited and that the **3 mandatory sections** (`## 1. À quoi sert cet écran ?` / `## 1. What is this screen for?`, `## 2. Comment faire (Pas-à-pas)` / `## 2. How to use (Step-by-step)`, `## 3. Questions fréquentes & Dépannage` / `## 3. Frequently Asked Questions & Troubleshooting`) as well as `#` anchors are present;
     3. That terms in `glossary_terms` align with the active Glossary and that **no secret or token** (`pat_mcp_*`, `sk-*`, `secret://`, PEM private keys, JWT tokens) appears in the text (`0` leaks).
3. **Hot Attachment `< 100 ms` & Git Export (Step 4)**:
   - Atomically persists the sheet into `catalog_items` (`item_type = "HELP_ARTICLE"`, `authority_role = "REFERENCE"`) + `cas/<sha256>` (`SeaweedFS` / S3 CAS);
   - Indexes its `halfvec(1024)` vector + `tsvector` in `document_chunks` with `authority_role = "REFERENCE"`;
   - Invalidates the Redis cache `help:route:*` for immediate display in `< 100 ms` in the `❓` Column (`340px`), the `Aide` menu, and `⌘K` search;
   - Exports the bilingual `.md` files to `docs/help/{fr,en}/` or `packages/orcia-pack-{slug}/help/{fr,en}/`.

### 1.2 GitNexus Impact Analysis
- **Query `gitnexus_query({query: "ContextualHelpResolutionService parse_declarative_help_markdown build_help_redis_cache_key validate_help_article", repo: "ORCIA"})`**:
  - Identifies `packages/orcia-core/src/orcia_core/catalog/contextual_help.py` (`Story 9.5`) and `packages/orcia-core/src/orcia_core/orchestration/pack_builder_processes.py` (`Story 11.4`).
- **Analysis `gitnexus_impact({target: "parse_declarative_help_markdown", direction: "upstream", repo: "ORCIA"})`**:
  - `LOW` risk (`2` callers in `ContextualHelpResolutionService`).

### 1.3 Refactoring Opportunities & Size Control
- Creation of a dedicated module `packages/orcia-core/src/orcia_core/orchestration/help_generator_and_validator.py` (`< 390` lines) reusing `build_help_redis_cache_key` from `orcia_core.catalog.contextual_help` and also exposed via `packages/orcia-pack-builder`.

---

## 2. Implementation Plan

### 2.1 Hexagonal Core (`packages/orcia-core` & `packages/orcia-pack-builder`)
- Module [`help_generator_and_validator.py`](../../../../packages/orcia-core/src/orcia_core/orchestration/help_generator_and_validator.py):
  - `HelpArticleDeterministicValidator` (`validate_help_article`) running the 3 deterministic checks in `< 5 s` (known routes, valid `@orcia/ui` components + 3 mandatory sections + `#` anchors, `glossary_terms` alignment + `0` secret/token scan).
  - `HelpGenerationAndHotAttachmentService` (`generate_and_attach_help`) generating the bilingual pair (`fr`/`en`), validating via `validate_help_article`, persisting into `catalog_items` + `cas/<sha256>`, invalidating `help:route:*` in `< 100 ms`, and exporting `.md` files to `docs/help/{fr,en}/` or `packages/orcia-pack-{slug}/help/{fr,en}/`.

### 2.2 FastAPI Backend (`apps/api`)
- Extension of [`epic11_pack_builder.py` (schemas)](../../../../apps/api/src/orcia_api/schemas/epic11_pack_builder.py) and [`epic11_pack_builder.py` (router)](../../../../apps/api/src/orcia_api/routers/epic11_pack_builder.py) with:
  - `POST /api/v1/pack-builder/processes/validate-help-article`
  - `POST /api/v1/pack-builder/processes/generate-and-attach-help`

### 2.3 Direction C SPA Interface (`@orcia/ui`)
- Primitive [`HelpArticleGeneratorAndValidatorView.tsx`](../../../../packages/ui/src/primitives/HelpArticleGeneratorAndValidatorView.tsx) displaying the status of the 3 deterministic checks (`Routes`, `@orcia/ui Components & 3 Sections`, `Glossary & 0 Secrets`), the bilingual `FR`/`EN` preview, the `< 100 ms` attachment latency, and the exported Git paths.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created / Modified Files
| File | Kind | Role |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/help_generator_and_validator.py` | Created | Process 5 `generate-and-attach-help` & `validate_help_article` Gate (`< 5 s`) |
| `packages/orcia-pack-builder/src/orcia_pack_builder/__init__.py` | Modified | Re-export of Process 5 and `validate_help_article` |
| `apps/api/src/orcia_api/schemas/epic11_pack_builder.py` | Modified | Story 11.5 Pydantic v2 HTTP/OpenAPI schemas |
| `apps/api/src/orcia_api/routers/epic11_pack_builder.py` | Modified | Process 5 FastAPI endpoints (`validate-help-article`, `generate-and-attach-help`) |
| `packages/ui/src/primitives/HelpArticleGeneratorAndValidatorView.tsx` | Created | Direction C primitive for Process 5 (`HelpArticle` & `validate_help_article`) |
| `tests/unit/test_epic_11_story_11_5_help_generator_and_validator.py` | Created | Unit tests for Process 5, deterministic validator & API |
| `tests/integration/test_story_11_5_help_hot_attach_postgres18_redis_s3.py` | Created | Real PostgreSQL 18 + Redis 7.4 + S3 CAS (`testcontainers`) integration test |

### 3.2 5-Layer Test Validation (`AD-17`) & Boundaries (`AD-19` / `AD-20`)
- `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0` errors.
- `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core packages/orcia-pack-sdlc packages/orcia-pack-builder apps/api apps/worker`: `0` errors.
- `.venv/bin/lint-imports`: `5 contracts kept, 0 broken`.
- `.venv/bin/pytest tests/unit/test_epic_11_story_11_5_help_generator_and_validator.py tests/integration/test_story_11_5_help_hot_attach_postgres18_redis_s3.py`: 100% green.
- `pnpm turbo run lint typecheck test`: 100% green.
