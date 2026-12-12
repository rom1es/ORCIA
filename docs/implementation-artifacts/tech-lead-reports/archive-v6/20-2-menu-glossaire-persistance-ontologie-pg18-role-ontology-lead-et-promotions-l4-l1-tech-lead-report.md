# Story 20.2 — "Glossary" Menu (`/ontology`), PostgreSQL 18 Persistence of L1–L4 Ontology, `ONTOLOGY_LEAD` Role & Tier-by-Tier Promotions (`L4 → L3 → L2 → L1`)

- **Date**: 2026-11-17
- **Story / Sprint Key**: `20-2-menu-glossaire-persistance-ontologie-pg18-role-ontology-lead-et-promotions-l4-l1` (`Epic 20`)
- **Capability(ies)**: `CAP-010`, `CAP-060`, `CAP-064`, `CAP-081` (updated in `docs/product/capabilities.yaml`) — classification: `feature | ux | security`
- **Author / Context**: The left menu item `Aide` ("Help") currently points to `/help` while rendering `OntologyFeaturePanel` (L1–L4 ontology/glossary mixed with the `/showcase` banner and a static help block), while concepts/promotions rely on a purely in-memory service (`OntologyGovernanceService`) and a browser store (`platformSetupStore`) lost outside the browser. Moreover, `_assert_mutable_actor` wrongly blocks `BU_DIRECTOR` even on L2 and requires obsolete roles `SYSTEM_ADMIN` / `ONTOLOGY_STEWARD_L1_L2`. Covers `FR-8`, `FR-9`, `FR-31`, `FR-34`, `AD-17`, `AD-19`, `AD-21`.
- **Associated Commits**: *(in implementation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Navigation confusion between "Help" and "Glossary & Ontology"**:
   - `FourZoneDirectionCShell.tsx:L37` and `shellPresets.ts:L139-L140` map the left entry `help` (`Aide`) to `moduleKey: "ontology"` (`apps/web/src/features/ontology/index.tsx`), stacking `/showcase`, the L1–L4 glossary, and a `ContextualHelpColumnAndCenter(HELP_MENU_CENTER)` block.
   - The left entry must be renamed **`Glossaire`** (`/ontology`, React route preserved), stripped of the `/showcase` banner and help center, while `/help` becomes a true Help Center & Guides (+ `/showcase` link) again.
2. **Lack of real PostgreSQL 18 persistence for ontology and promotion workflow**:
   - The tables `ontology_concepts`, `ontology_relations`, `ontology_axioms` (`0006_story_2_1`), `ontology_promotion_proposals` (`0007_story_2_2`), and `ontology_rejected_candidates` (`0027_story_11_2`) already exist in the schema, but no `sql_ontology_repository.py` adapter exists: `ontology_and_rag.py` and `dna_and_glossary.py` use `OntologyGovernanceService` in memory, and the frontend writes to `platformSetupStore` (`localStorage` + JSON blob).
3. **L1–L4 permissions and tier-by-tier promotion workflow (`L4 → L3 → L2 → L1`)**:
   - `impact_and_promotion.py:L110-L112, L305-L314` wrongly forbids `BU_DIRECTOR` and relies on obsolete roles (`SYSTEM_ADMIN`, `ONTOLOGY_STEWARD_L1_L2`).
   - We must apply the governance matrix aligned with the org chart and the new 7th role `ONTOLOGY_LEAD` (introduced in Story 20.1 on BUs): direct write L1 `PLATFORM_ADMIN`, L2 `PLATFORM_ADMIN | BU_LEAD | ONTOLOGY_LEAD` (BU + sub-BUs), L3 `TEAM_LEAD` (team) + superior leads, L4 `CONTRIBUTOR` (workspace member) + superior leads; `403 ERR_OBSERVER_MODE_READ_ONLY` rejection for `OBSERVER`.
   - Any member with read access can propose a promotion **strictly to the immediately superior tier** (`4_WORKSPACE -> 3_TEAM`, `3_TEAM -> 2_DOMAIN`, `2_DOMAIN -> 1_ENTERPRISE`, with `4_WORKSPACE -> 2_DOMAIN` fallback if the workspace reports directly to a BU), with automatic collision detection and a `Propositions à valider (N)` tab (`Approuver` / `Refuser`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`, `direction: "upstream"`, `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `OntologyGovernanceService` (`packages/orcia-core/src/orcia_core/ontology/impact_and_promotion.py`): `impactedCount: 6`, `risk: LOW`, `epistemic: exact` (`ontology/__init__.py` → `run_lock_service.py`, `seeds.py` → `orchestration/__init__.py`, `assistant_agent.py`, `engine.py`).
  - `FourZoneDirectionCShell` (`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`): `impactedCount: 3`, `risk: LOW`.
- **Line-Count Control (`< 350` L per file)**:
  - `impact_and_promotion.py` reaches `356` L, `ontology_and_rag.py` `330` L, `WorkspaceGlossaryAndOntologyTab.tsx` `393` L, `ontology/index.tsx` `262` L.
  - Planned split:
    1. Create `packages/orcia-core/src/orcia_core/ontology/permissions.py` (`< 220 L`, zero framework dependencies) for L1–L4 write rules, immediately superior tier calculation, and promotion validation.
    2. Create `packages/orcia-core/src/orcia_core/ontology/_internal/sql_ontology_repository.py` (`< 320 L`) for PG18 persistence of `ontology_concepts` and `ontology_promotion_proposals` (zero orphan SQL adapters).
    3. Create dedicated router `apps/api/src/orcia_api/routers/ontology_promotions.py` (`< 240 L`) for read, direct creation, and promotion workflow endpoints (`/api/v1/ontology-rag/ontology/...`) without exceeding `350` L in `ontology_and_rag.py`.
    4. Split `apps/web/src/features/ontology/` (`OntologyFeaturePanel`, `OntologyPromotionProposalsTab`, `ontologyApiBridge`) and slim `WorkspaceGlossaryAndOntologyTab.tsx` below `340` L.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/20261117_2002_story_20_2_ontology_pg18_and_promotions.py`)
- `down_revision = "20261117_2001"` (raw SQL `op.execute(sa.text(...))`, zero ORM imports, reversible `upgrade()` and `downgrade()`):
  - Extend `CHECK` constraints of `ontology_concepts.level` and `ontology_promotion_proposals` (`source_level`, `target_level`) to support `'1_ENTERPRISE'`, `'2_DOMAIN'`, `'3_TEAM'`, `'4_WORKSPACE'` (while keeping `'3_WORKSPACE'` and `'4_RUN_EPHEMERAL'` for backward compatibility with existing data/tests).
  - Enrich `ontology_promotion_proposals` with `source_concept_id UUID NULL`, `term VARCHAR(255) NOT NULL DEFAULT ''`, `definition TEXT NOT NULL DEFAULT ''`, `source_scope_id VARCHAR(128) NULL`, `reviewed_by_user_id VARCHAR(128) NULL`, `review_comment TEXT NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`, `reviewed_at TIMESTAMPTZ NULL`, and create index `ix_ontology_promotions_status_target ON ontology_promotion_proposals (status, target_level, target_scope_id)`.

### 2.2 Hexagonal Domain Core (`packages/orcia-core/src/orcia_core/ontology/`)
- `ontology/permissions.py` (new, pure domain):
  - `can_write_ontology_level(user, level, scope_id, org_units, workspaces)` and `assert_can_write_ontology_level(...)` (`403 ERR_OBSERVER_MODE_READ_ONLY` for `OBSERVER`, confinement `PLATFORM_ADMIN` on `1_ENTERPRISE`, `BU_LEAD`/`ONTOLOGY_LEAD` on `2_DOMAIN` of their BU subtree, `TEAM_LEAD` on `3_TEAM` of their team, `CONTRIBUTOR` on `4_WORKSPACE` / `3_WORKSPACE` of their workspaces).
  - `resolve_next_promotion_target(source_level, source_scope_id, org_units, workspaces)`: computes the immediately superior tier (`4_WORKSPACE -> 3_TEAM` or `2_DOMAIN` if attached to BU; `3_TEAM -> 2_DOMAIN`; `2_DOMAIN -> 1_ENTERPRISE` or parent BU if sub-BU).
  - `can_review_promotion_target(...)` / `assert_can_review_promotion(...)`: `TEAM_LEAD` + hierarchy for `3_TEAM`, `ONTOLOGY_LEAD` / `BU_LEAD` (and `PLATFORM_ADMIN`) for `2_DOMAIN`, `PLATFORM_ADMIN` alone for `1_ENTERPRISE`.
- `ontology/impact_and_promotion.py`: aligned `_assert_mutable_actor` and `promote_concept` with the new matrix (removed `BU_DIRECTOR` block and legacy `SYSTEM_ADMIN` / `ONTOLOGY_STEWARD_L1_L2` roles).
- `ontology/_internal/sql_ontology_repository.py` (new): CRUD `ontology_concepts` (`list_concepts`, `upsert_concept`, `delete_concept`) and full `ontology_promotion_proposals` lifecycle (`create_proposal` with target-tier collision detection, `list_proposals`, `decide_proposal` executing atomic upsert at target tier on `APPROVE` + `audit_ledger` logging).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/ontology_promotions.py` & `routers/ontology_promotions.py`:
  - `GET /api/v1/ontology-rag/ontology/concepts` (filtered by readable scope + `can_edit` capability per level/scope and `can_propose_promotion`).
  - `POST /api/v1/ontology-rag/ontology/concepts` (real PG18 persistence + write check `assert_can_write_ontology_level` + `audit_ledger` logging).
  - `GET /api/v1/ontology-rag/ontology/promotions` (list of visible / pending-approval proposals according to actor rights).
  - `POST /api/v1/ontology-rag/ontology/promotions` (tier +1 proposal + collision detection).
  - `POST /api/v1/ontology-rag/ontology/promotions/{proposal_id}/decide` (`APPROVE` | `REJECT`, restricted to target-tier reviewer).
- Wired into `ontology_and_rag.py` (or `main.py` under `/api/v1/ontology-rag`) and regenerated `@orcia/api-client` (`export_openapi.py`, `0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `FourZoneDirectionCShell.tsx`, `shellPresets.ts`, `shell_and_search_labels.ts`, `router.tsx`:
  - Renamed left entry `help` to `glossary` (`Glossaire` / `"Glossary"`), route `/ontology` (keep `/help` as dedicated React route for Help Center & Guides + `/showcase`).
- `apps/web/src/features/ontology/` & `WorkspaceGlossaryAndOntologyTab.tsx`:
  - Purged `/showcase` banner and static `Centre d'Aide` block from `/ontology` (moved exclusively to `/help`).
  - Wired read, add (level list filtered by real write permissions), `↑ Proposer au niveau supérieur` action, and new **`Propositions à valider (N)`** tab (`Approuver` / `Refuser` with collision indicator) onto `@orcia/api-client` (zero local `platformSetupStore.addOntologyConcept` as primary write — `F5` survival).
- Adapted `e2e/shell.spec.ts`, `e2e/11-screens-smoke-without-server-errors.spec.ts`, `i18n-and-shell.test.tsx`, `orcia-showcase-site.test.tsx`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`pytest` >= 90%) & Layer 1b (`Vitest`)**: unit tests of `ontology/permissions.py` (L1–L4, `ONTOLOGY_LEAD`, `BU_LEAD`, `TEAM_LEAD`, `CONTRIBUTOR`, `OBSERVER`), strict single-tier jump, collision detection; Vitest on `/ontology` (`Glossaire` menu, separate `/help`, `Propositions à valider` tab, `F5` survival).
- **Layer 2 (`HTTP FastAPI ➔ PostgreSQL 18 SELECT` via `testcontainers`)**: reversible migration `20261117_2002` (`upgrade/downgrade/upgrade`), complete `L4 -> L3 -> L2 -> L1` scenario verified by `SELECT` on `ontology_concepts` and `ontology_promotion_proposals`, `ONTOLOGY_LEAD` approving L2 of their BU but rejected `403` on L1 and on another BU.
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`, `mypy --strict`, `ruff`) & Security Layer (`tests/security/`)**: `403` on illegitimate write/approval, `OBSERVER` 403, anti-tier-skip `422`.
- **Layer 5 (`Playwright E2E`)**: adapted `shell.spec.ts` (`eight-menu-item-glossary`), `11-screens-smoke` (`/ontology`, `/help`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created / Modified Files Table

| File | Action | Role / Split | Lines (`wc -l`) |
| :--- | :--- | :--- | :---: |
| `infra/migrations/versions/20261117_2002_story_20_2_ontology_pg18_and_promotions.py` | Created | Reversible migration widening `CHECK` constraints (`4_WORKSPACE`) and adding promotion columns + index on `ontology_promotion_proposals` | 233 |
| `infra/scripts/maintenance/09_reset_db_first_boot.py` | Modified | Added `ontology_rejected_candidates` before `ontology_promotion_proposals` in `ORDERED_MUTABLE_TABLES_TO_CLEAR` | 284 |
| `packages/orcia-core/src/orcia_core/ontology/permissions.py` | Created | Pure L1–L4 permissions governance module, `ONTOLOGY_LEAD`/`BU_LEAD` inheritance on sub-BUs, strict tier-by-tier promotions, and review rights | 302 |
| `packages/orcia-core/src/orcia_core/ontology/models.py`, `errors.py`, `resolver.py`, `impact_and_promotion.py`, `__init__.py` | Modified | `4_WORKSPACE` support, `PromotionLevelJumpError`, removed `BU_DIRECTOR` block and obsolete `SYSTEM_ADMIN` roles | 62–349 |
| `packages/orcia-core/src/orcia_core/ontology/_internal/sql_ontology_{mappers,queries,repository}.py` | Created | PostgreSQL 18 adapters (topology loading, concept upsert, proposals, collision detection, atomic decision, and `audit_ledger` logging with `trace_id`) | 119–321 |
| `apps/api/src/orcia_api/schemas/ontology_promotions.py` | Created | OpenAPI HTTP `*Request`/`*Response` contracts for concepts, write permissions, and promotions | 87 |
| `apps/api/src/orcia_api/routers/{ontology_promotions,_ontology_promotions_helpers,_ontology_promotions_handlers}.py` | Created | Split `/api/v1/ontology-rag/ontology/{concepts,promotions,promotions/{id}/decide}` router (`<= 345` L/file) | 91 / 235 / 345 |
| `apps/api/src/orcia_api/routers/ontology_and_rag.py` & `main.py` | Modified | Registered `ontology_promotions` router, enriched `GET /state` PG18, and delegated `promote` | 293 |
| `packages/api-client/src/domains/ontologyPromotions.ts` & generated OpenAPI | Created / Regenerated | Typed `@orcia/api-client` client (`0-diff` with `scripts/export_openapi.py`) | 65 |
| `packages/ui/src/primitives/{FourZoneDirectionCShell.tsx,OrciaProductShowcaseSiteView.tsx}` & `iconRegistry.ts` & `OntologyAndKbExplorerPanel.tsx` | Modified | Renamed `glossary` icon/entry (`Glossaire`) and `↑ Proposer au niveau supérieur` action in L1–L4 explorer | — |
| `apps/web/src/components/{shellPresets.ts,ShellContainer.tsx,ontologyApiBridge.ts}` & `routes/help.tsx` & `router.tsx` | Created / Modified | Left entry `Glossaire -> /ontology`, dedicated `/help` route (`HelpCenterRouteView`), `@orcia/api-client` bridge | 81–117 |
| `apps/web/src/features/ontology/{index.tsx,OntologyPromotionProposalsTab.tsx}` & `features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx` | Created / Modified | Stripped `/ontology` view (no `/showcase` or help), `Propositions à valider (N)` tab with collision alert, `F5` survival on `/ontology` and workspaces | 180–322 |
| `tests/{unit/test_story_20_2_ontology_permissions_and_promotions.py,security/test_story_20_2_ontology_rbac_isolation.py,integration/api/test_story_20_2_ontology_promotions_postgres18.py}` | Created | Unit tests, RBAC security tests (`403`/`422`), and real `testcontainers` PG18 integration (migration + `L4->L3->L2->L1` cycle + SQL `SELECT`) | 231–609 |
| `apps/web/src/__tests__/{story-20-2-glossaire-ontology-and-promotions.test.tsx,vitestOntologyMockHandlers.ts}` & adapted tests | Created / Modified | Vitest tests for `/ontology` vs `/help` separation, `ONTOLOGY_LEAD` cycle with collision, and `F5` survival (`unmount()` -> `render()`) | 209 |

### 3.2 Metrics & Validation Gates (`AD-17`)

- **`orcia_core/ontology` domain coverage**: **96.69%** (`498` statements, `166` branches, threshold `>= 90%` met).
- **`AD-19` Boundaries & Line-Count**: `lint-imports` (`5 kept, 0 broken`), zero framework imports in `orcia_core/ontology/*.py` outside `_internal/`, all new/modified production files `<= 349` lines.
- **Static Quality & SDK**: `ruff check` + `ruff format --check` OK, `mypy --strict` (`0` errors across `466` files), `scripts/export_openapi.py --check` (`0-diff`), `pnpm site:sync && pnpm site:check` (`64/64` live capabilities).
- **PostgreSQL 18 Integration (`testcontainers`)**: `test_story_20_2_ontology_promotions_postgres18.py` passed (`upgrade head -> downgrade 20261117_2001 -> upgrade head` + full HTTP `L4 -> L3 -> L2 -> L1` cycle with `ONTOLOGY_LEAD` Sophie and PG18 `SELECT` verification).
- **Frontend Turbo (`lint` / `typecheck` / `test`)**: `9/9` tasks succeeded, `36` files / `148` `@orcia/web` tests passing (including `F5` survival).
