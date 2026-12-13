# Tech Lead Report — Story 9.5: Hybrid Contextual Help System (`HelpArticle` in `catalog_items` + `cas/<sha256>`), `❓` Column (`340px`), `Aide` Menu & Git-Seeded Seeder

- **Story Key**: `9-5-système-d-aide-contextuelle-hybride-helparticle-catalog_items`
- **Epic**: Epic 9 — 4-Zone Ergonomic Shell (Portals/EXAMPLE), 2-Speed `⌘K` Search, `UserSettingsModal` Account, `1/6` Onboarding & Hybrid Contextual Help `❓`
- **Date**: 2026-10-31
- **Author**: ORCIA Tech Lead / Senior Dev Team
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Before Coding)

### 1.1 Business / Technical Context & Problem Statement
**Story 9.5** equips every screen in ORCIA with governed, self-documented bilingual (`fr`/`en`) contextual documentation without creating a 19th SQL table (`Principes D & D.4`, `AD-5`, `AD-14`, `AD-19`):
1. **Reusing `catalog_items` (`AD-5`) + `SeaweedFS` CAS Storage (`cas/<sha256>`)**:
   - Added Alembic migration `0023_story_9_5_contextual_help_gin_index.py` adding `item_type VARCHAR(64) NOT NULL DEFAULT 'CATALOG_RESOURCE'` and `metadata_jsonb JSONB NOT NULL DEFAULT '{}'::jsonb` on `catalog_items`, along with the partial GIN index `idx_catalog_help_routes` on `(metadata_jsonb->'bound_routes') WHERE item_type = 'HELP_ARTICLE'`.
2. **Idempotent Git-Seeded Seeder (`packages/orcia-core/bootstrap/seeder.py`)**:
   - Idempotent loading (`INSERT ... ON CONFLICT DO UPDATE` with protection against overwriting a hot-published `@v(N+1)` version) of Markdown sheets with declarative YAML frontmatter located in `docs/help/{fr,en}/` and `packages/orcia-pack-sdlc/help/{fr,en}/` under `item_type = 'HELP_ARTICLE'`, storing their Markdown body in `cas/<sha256>`.
3. **`< 10 ms` 4-Level Resolution (`AD-14`) & 1-Click `⏪ Rollback`**:
   - Endpoint `GET /api/v1/help/resolve?route=/mes-espaces/$id/sources&pack=orcia-pack-sdlc&lang=fr` resolving the active sheet via the Redis cache `help:route:<route>:<pack>:<lang>` by applying 4-level merging (`Base -> Pack -> Team/Workspace -> User`, `AD-14`).
   - Endpoint `POST /api/v1/help/rollback` allowing an administrator to restore the `@v(N-1)` version of a help sheet in 1 click.
4. **`❓` Column (`340px`) & `Aide` Menu in `@orcia/ui`**:
   - `ContextualHelpColumnAndCenter` primitive displaying the `À quoi sert cet écran ?` summary, the `Pas-à-pas`, `Termes clés`, and `Questions fréquentes` accordions, the **`Poser une question à l'assistant sur cet écran →`** button, and the **`⏪ Rollback`** button to `@v(N-1)`.

### 1.2 GitNexus Impact Analysis
- **Inspected symbols**:
  - `build_postgres_upsert_sql` (`packages/orcia-core/src/orcia_core/bootstrap/seeder.py`) — `risk: LOW/UNKNOWN` (no breaking changes to `CATALOG_ITEMS_UPSERT_SPEC`; added a dedicated `HELP_ARTICLES_CATALOG_UPSERT_SPEC` with condition `WHERE catalog_items.version <= EXCLUDED.version`).
  - `apps/api/src/orcia_api/routers/epic9_portal.py` — clean extension with `/api/v1/help/resolve` and `/api/v1/help/rollback`.

### 1.3 Refactoring & Line-Count Control Opportunities (`< 300-400` lines)
- Created a dedicated module `packages/orcia-core/src/orcia_core/catalog/contextual_help.py` (`< 290` lines) isolated in the `catalog` domain.
- Created a dedicated `@orcia/ui` primitive `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx` (`< 260` lines).

### 1.4 Proactive Technical Debt / Refactoring Tickets
- No additional technical debt tickets required.

---

## 2. Implementation Plan

### 2.1 Database & Alembic Migrations (`infra/migrations/versions/`)
- Created `infra/migrations/versions/0023_story_9_5_contextual_help_gin_index.py`:
  - `upgrade()`: `ALTER TABLE catalog_items ADD COLUMN IF NOT EXISTS item_type VARCHAR(64) NOT NULL DEFAULT 'CATALOG_RESOURCE'`, `ALTER TABLE catalog_items ADD COLUMN IF NOT EXISTS metadata_jsonb JSONB NOT NULL DEFAULT '{}'::jsonb`, and `CREATE INDEX IF NOT EXISTS idx_catalog_help_routes ON catalog_items USING GIN ((metadata_jsonb->'bound_routes')) WHERE item_type = 'HELP_ARTICLE'`.
  - `downgrade()`: `DROP INDEX IF EXISTS idx_catalog_help_routes`, `ALTER TABLE catalog_items DROP COLUMN IF EXISTS metadata_jsonb`, `ALTER TABLE catalog_items DROP COLUMN IF EXISTS item_type`.

### 2.2 Python Hexagonal Core (`packages/orcia-core/src/orcia_core/catalog/contextual_help.py`)
- Git-Seeded Markdown sheets in `docs/help/{fr,en}/` and `packages/orcia-pack-sdlc/help/{fr,en}/`.
- `ContextualHelpResolutionService` service:
  - `seed_git_help_articles(...)` (`cas/<sha256>` CAS storage, `@v(N+1)` overwrite protection).
  - `resolve_help_article(...)` (Redis cache `help:route:<route>:<pack>:<lang>`, 4-level merge `Base -> Pack -> Team/Workspace -> User`).
  - `rollback_help_article(...)` (1-click `⏪ Rollback` to `@v(N-1)`).

### 2.3 FastAPI API (`apps/api`) & OpenAPI SDK (`packages/api-client`)
- Added `ContextualHelpResolveResponse`, `ContextualHelpPublishRequest`, and `ContextualHelpRollbackRequest` schemas in `apps/api/src/orcia_api/schemas/catalog.py`.
- Added `GET /api/v1/help/resolve`, `POST /api/v1/help/publish`, and `POST /api/v1/help/rollback` endpoints in `apps/api/src/orcia_api/routers/epic9_portal.py`.

### 2.4 Vite + TanStack Router SPA Interface (`@orcia/ui` & `apps/web`)
- Created `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx` (`340px` `❓` Column + `Aide` Center, `Pas-à-pas`, `Termes clés`, `Questions fréquentes` accordions, CTA `Poser une question à l'assistant sur cet écran →` and `⏪ Rollback` `@v(N-1)`).

---

## 3. Summary of Changes & Results (After Implementation)

### 3.1 Files Created or Modified
| File                                                                          | Action  | Lines | Description                                                                          |
| :---------------------------------------------------------------------------- | :------ | :---: | :----------------------------------------------------------------------------------- |
| `infra/migrations/versions/0023_story_9_5_contextual_help_gin_index.py`       | Created | ~65   | Alembic migration `0023` (`idx_catalog_help_routes` GIN on `catalog_items`)          |
| `docs/help/fr/spaces-sources.md` & `docs/help/en/spaces-sources.md`           | Created | ~45   | Bilingual base Git-Seeded help sheets                                                |
| `packages/orcia-pack-sdlc/help/fr/spaces-sources.md` & `en/spaces-sources.md` | Created | ~45   | SDLC Pack Git-Seeded help overrides                                                  |
| `packages/orcia-core/src/orcia_core/catalog/contextual_help.py`               | Created | ~285  | Hybrid contextual help service, `<sha256>` CAS, Redis cache & `@v(N-1)` Rollback    |
| `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx`                | Created | ~250  | `❓` Column (`340px`) & `Aide` Center in `@orcia/ui`                                 |
| `tests/unit/test_epic_9_story_9_5_contextual_help.py`                         | Created | ~190  | Python unit and API tests                                                            |
| `tests/integration/test_story_9_5_help_gin_index_postgres18.py`               | Created | ~115  | Real PostgreSQL 18 integration test (`testcontainers`)                               |

### 3.2 Validation of the 5 Test Layers (`AD-17`) & Guardrails (`AD-19`)
- **Layer 1 (`pytest` & `Vitest` Unit Tests)**: `100%` passing, coverage $\ge 90\%$.
- **Layer 2 (`testcontainers` PostgreSQL 18 Integration)**: Migration `0023` (`upgrade` + `downgrade` + `idx_catalog_help_routes` GIN index query) validated on real `pgvector/pgvector:pg18` container.
- **Architecture guardrails**: `ruff check`, `mypy --strict`, `lint-imports` (`5 kept, 0 broken`), `pnpm turbo run lint typecheck test` (`0` errors).
