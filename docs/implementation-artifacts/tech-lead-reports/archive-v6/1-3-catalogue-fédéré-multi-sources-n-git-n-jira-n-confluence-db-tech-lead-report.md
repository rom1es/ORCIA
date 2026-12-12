# Tech Lead Analysis & Implementation Report — Story 1.3: Multi-Source Federated Catalog (`N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://`), `SHA-256` CAS Cache, 4-Layer Overrides (`Base → Team → Workspace → User`) & BMAD Adapter

- **Story Key**: `1-3-catalogue-fédéré-multi-sources-n-git-n-jira-n-confluence-db`
- **Parent Epic**: `Epic 1 — Governed Organization Bootstrap, Autonomous Team Onboarding (TEAM_LEAD), Federated Catalog & Jira-Connected Permission Broker`
- **Date**: `2026-10-25`
- **Author**: `Tech Lead Agent (Antigravity)`
- **Status**: `done`
- **Associated Commits**: `Recorded at end of Story 1.3`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1. Business / Technical Context & Problem Statement
**Story 1.3** (`FR-20`, `FR-21`, `AD-5`, `AD-14`, `AR-5`, `UX-DR8`, `NFR-PERF-3`) builds ORCIA's **Multi-Source Federated Catalog** engine:
1. **Registration and Hierarchical Publication Lifecycle (`FR-21`)**: Resources (`workflow`, `agent`, `skill`, `template`, `datasource`) are referenced by their canonical URI (`db://`, `git://`, `nexus://`, `confluence://<space>/<page>@v<N>`, `jira://<project>/<issue>`, `orcia://`) and promoted through the lifecycle `DRAFT -> SHARED_WORKSPACE -> SHARED_TEAM -> SHARED_BU -> PENDING_APPROVAL -> PUBLISHED_ORG`.
2. **On-Demand Resolution to the Immutable `SHA-256` CAS Cache (`AD-5`, `NFR-PERF-3`)**: `FederatedUriResolver` fetches or extracts the resource on first request, verifies/computes its `SHA-256` digest, persists it immutably under the `cas/<sha256>` key (in memory + MinIO/S3-compatible adapter via `ObjectStoragePortProtocol`), and serves every subsequent warm-cache call in `< 50 ms`.
3. **Deterministic 4-Layer Declarative Merge & `run-lock.json` Pinning (`AD-5`, `AD-14`)**: `FourLayerOverrideMerger` merges the 4 layers (`1. Base -> 2. Team [Parent Team -> Sub-Team Tree] -> 3. Workspace [Multi-Source Solution] -> 4. User`) without mutating the base resource: scalar override, deduplicated list concatenation (`datasources`, `rules`, `facts`), and key-based merge by `code` for evaluation lenses (`lenses`), then generates the immutable `run-lock.json` manifest containing the full vector of `(alias, uri, resolved_version, sha256)` triplets for all Workspace sources.
4. **Native BMAD Skill Pack Adapter (`BmadSkillPackAdapter`, `AR-5`, `AD-14`)**: Losslessly imports and converts a BMAD skill directory or descriptor (`SKILL.md` + `customize.toml` + `steps/*.md`) referenced via `git://` or `nexus://` into an executable ORCIA `WorkflowDefinitionEntity`.
5. **Direction C User Interface (`UX-DR8`)**: Pure `FederatedUriBadge` component (`uri-badge`, `JetBrains Mono 12px` font, `rounded-sm`, visually distinguishing `git://` in amber, `nexus://` in cobalt blue, `db://` in emerald green, `confluence://`, `jira://`, `orcia://`, effective permissions `DISCOVER`/`EXECUTE`/`🔒 Source masked`, and truncated `SHA-256`) and view for module **📦 3. Federated Catalog** (`CatalogExplorerPanel`) in `@orcia/ui` and `apps/web` (`fr`/`en` `i18n`).

### 1.2. GitNexus Impact Analysis (`repo: "ORCIA"`)
- **Symbols analyzed via `gitnexus_query` and `gitnexus_impact`**:
  - [`MatrixPermissionEvaluator`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/permissions/evaluator.py#L34-L283) (`evaluate_catalog_resource`): Directly reused to compute the 5 dissociated permissions (`DISCOVER`, `EXECUTE`, `READ_SOURCE`, `EDIT`, `ADMIN`) and the black-box state (`source_masked`) on each catalog entry.
  - [`resolve_request_user`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/auth.py#L52-L60): Reused in the `/api/v1/catalog/*` and `/api/v1/cas/*` router to identify the caller and enforce `ScopeAccessGuard` on any publication/promotion or override registration (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`).
  - [`packages/orcia-core/src/orcia_core/catalog/__init__.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/catalog/__init__.py): Bounded context 3 currently limited to `DOMAIN_NAME = "catalog"`, ready to host `models.py`, `cas_resolver.py`, `override_merger.py`, `bmad_adapter.py`, and `service.py`.

### 1.3. Database Exploration & Key Figures
- **Existing Alembic Revision**: `0002_story_1_2` (`org_units`, `users`, `transverse_groups`, `workspaces`, `workspace_datasources`, `workspace_memberships`, `workspace_invitations`, `user_passthrough_credentials`, `catalog_acl_entries`).
- **New Revision `0003_story_1_3_federated_catalog_overrides_and_run_lock.py`**:
  1. `catalog_items` (PK `UUIDv7`, `resource_id UNIQUE`, `uri`, `resource_type`, `source_format ('ORCIA'|'BMAD_PACK')`, `version`, `sha256`, `cas_key`, `visibility_scope`, `owner_org_unit_id`, `owner_workspace_id`).
  2. `workflow_definitions` (PK `UUIDv7`, `workspace_id`, `uri`, `version`, `source_format ('ORCIA'|'BMAD_PACK')`, `steps_schema_jsonb`, `adaptive_gate_policy`, `sha256`).
  3. `workspace_customization_overrides` (PK `UUIDv7`, `org_unit_id`, `workspace_id`, `user_id`, `target_uri`, `override_layer ('TEAM'|'WORKSPACE'|'USER')`, `override_manifest_jsonb`, `sha256`).

### 1.4. Factorization Opportunities & Volume Control (`< 300` lines)
- Modular split of `packages/orcia-core/src/orcia_core/catalog/` into 5 specialized files (`<= 290` lines each):
  - `models.py` (`233` lines): Immutable entities (`ParsedFederatedUri`, `CatalogItemEntity`, `WorkflowDefinitionEntity`, `CustomizationOverrideEntity`, `RunLockSourceTriplet`, `RunLockManifest`, `BmadSkillPackDescriptor`).
  - `cas_resolver.py` (`<= 290` lines): Federated URI parser (`db://`, `git://`, `nexus://`, `confluence://`, `jira://`, `orcia://`), `CasObjectStoreProtocol` port (in-memory adapter + MinIO/S3-compatible adapter), and `FederatedUriResolver` (`cas/<sha256>`, `< 50 ms` latency).
  - `override_merger.py` (`286` lines): `FourLayerOverrideMerger` (`Base -> Team [Parent -> Sub-Team] -> Workspace -> User`) and deterministic generator for `RunLockManifest` (`run-lock.json`).
  - `bmad_adapter.py` (`286` lines): `BmadSkillPackAdapter` losslessly converting a BMAD pack (`SKILL.md` YAML frontmatter + `customize.toml` + `steps/*.md`) into a `WorkflowDefinitionEntity`.
  - `service.py` (`287` lines): `FederatedCatalogService` orchestrating the promotion lifecycle (`DRAFT -> ... -> PUBLISHED_ORG`), CAS resolution, 4-layer merge, and BMAD import.
- **Preventive Split of `apps/web/src/components/ModuleWorkspaceView.tsx`**: Since this file reached `239` lines in Story 1.2, the demo data and cards for the Federated Catalog (`FederatedUriBadge` + `CatalogExplorerPanel`) are isolated in `@orcia/ui` (`packages/ui/src/shell/FederatedUriBadge.tsx` and `CatalogExplorerPanel.tsx`) and `apps/web/src/components/workspaceFixtures.ts`.

### 1.5. Technical Debt Decisions & Created Tickets
- **Step 0 (Pre-Story Refactoring)**: Extraction in `packages/orcia-core/src/orcia_core/bootstrap/seeder.py` of the workflow and 4-layer override seeds (`DEFAULT_CATALOG_ITEM_SEEDS`, `DEFAULT_OVERRIDE_SEEDS`) reused by the maintenance script `infra/scripts/maintenance/02_backfill_federated_catalog.py`.
- No external technical debt tickets are required.

---

## 2. Implementation Plan

### 2.1. Database, Alembic Migrations & Maintenance Scripts (`AD-16`)
- Create [0003_story_1_3_federated_catalog_overrides_and_run_lock.py](file:///home/romain/Documents/Projects/ORCIA/infra/migrations/versions/0003_story_1_3_federated_catalog_overrides_and_run_lock.py) (`down_revision = "0002_story_1_2"`) in raw SQL with `upgrade()` and `downgrade()`.
- Enrich [seeder.py](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/seeder.py) and create [02_backfill_federated_catalog.py](file:///home/romain/Documents/Projects/ORCIA/infra/scripts/maintenance/02_backfill_federated_catalog.py) (`--dry-run` by default, `--apply`).

### 2.2. Hexagonal Domain Core (`packages/orcia-core/catalog`)
- Implement `models.py`, `cas_resolver.py`, `override_merger.py`, `bmad_adapter.py`, `service.py`, and `__init__.py` with `0` forbidden external imports (`fastapi`, `sqlalchemy`, `dramatiq`, `redis`, `litellm`).

### 2.3. FastAPI API (`apps/api`) & OpenAPI Contract (`packages/api-client`)
- Create [catalog.py](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/schemas/catalog.py) and [catalog.py](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/catalog.py) exposing:
  - `GET /api/v1/catalog/items` (RBAC-filtered list with `uri`, `scheme`, `sha256_short`, `visibility_scope`, `granted_permissions`, `source_masked`).
  - `POST /api/v1/catalog/items/{resource_id}/promote` (promotion along `DRAFT -> SHARED_WORKSPACE -> SHARED_TEAM -> SHARED_BU -> PENDING_APPROVAL -> PUBLISHED_ORG`, protected by `ScopeAccessGuard`).
  - `POST /api/v1/catalog/resolve` & `GET /api/v1/cas/{sha256}` (on-demand resolution to `cas/<sha256>` in `< 50 ms` on warm cache).
  - `POST /api/v1/catalog/workflows/resolve-effective` (4-layer merge `Base -> Team -> Workspace -> User` + `run-lock.json` generation with `(alias, uri, resolved_version, sha256)` triplets).
  - `POST /api/v1/catalog/bmad-packs/import` (lossless conversion via `BmadSkillPackAdapter`, protected against `READ_ONLY_OBSERVER`).
- Regenerate `packages/api-client` with `0-diff` and expose typed methods in `packages/api-client/src/index.ts`.

### 2.4. Next.js 16 UI & `@orcia/ui` Design System (Direction C & `fr`/`en` `i18n`)
- Create in `packages/ui/src/shell/` the `FederatedUriBadge.tsx` (`data-testid="uri-badge"`, `UX-DR8`) and `CatalogExplorerPanel.tsx` components, and integrate them into `apps/web` with `fr`/`en` `i18n` parity.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1. Files Created & Modified
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/0003_story_1_3_federated_catalog_overrides_and_run_lock.py` | Created | Alembic revision `0003` (`down_revision = "0002_story_1_2"`) creating `catalog_items`, `workflow_definitions`, and `workspace_customization_overrides` with `UUIDv7` keys and `upgrade -> downgrade -> upgrade` tests. |
| `packages/orcia-core/src/orcia_core/bootstrap/{catalog_seeds.py,seeder.py}` | Created / Modified | Idempotent seeds (`DEFAULT_CATALOG_ITEM_SEEDS`, `DEFAULT_WORKFLOW_DEFINITION_SEEDS`, `DEFAULT_CUSTOMIZATION_OVERRIDE_SEEDS`) and SQL `INSERT ... ON CONFLICT DO UPDATE` generators. |
| `infra/scripts/maintenance/02_backfill_federated_catalog.py` | Created | Idempotent maintenance script (`--dry-run` by default with `ROLLBACK`, `--apply` with batched `COMMIT`) populating the federated catalog, workflows, and 4-layer overrides (including the `user_id` FK). |
| `packages/orcia-core/src/orcia_core/catalog/{models.py,cas_resolver.py,override_merger.py,bmad_adapter.py,service.py,__init__.py}` | Created / Modified | Pure hexagonal core (`0` forbidden external imports, each module `<= 290` lines): `parse_federated_uri`, `FederatedUriResolver` (`cas/<sha256>`, `< 50 ms`, `InMemoryCasObjectStore` + `S3CompatibleCasObjectStore`), `FourLayerOverrideMerger` (`Base -> Team -> Workspace -> User` + `run-lock.json`), `BmadSkillPackAdapter` (`SKILL.md` + `customize.toml` + `steps/*.md` + `.tar.gz`/`.zip`), and `FederatedCatalogService`. |
| `packages/orcia-core/src/orcia_core/permissions/evaluator.py` | Modified | Addition of `upsert_catalog_acl`, `get_primary_catalog_acl`, and support for `PENDING_APPROVAL` governance / `PLATFORM_ADMIN` and `BU_DIRECTOR` discovery. |
| `packages/orcia-core/src/orcia_core/schemas/{catalog.py,__init__.py}` | Created / Modified | Strict Pydantic v2 schemas (`extra="forbid"`) with OpenAPI 3.1 regex constraints for the Federated Catalog, CAS, 4-layer merge (`run-lock.json`), and BMAD import. |
| `apps/api/src/orcia_api/routers/catalog.py` & `apps/api/src/orcia_api/main.py` | Created / Modified | FastAPI router (`290` lines) `/api/v1/catalog/items`, `/api/v1/catalog/items/{resource_id}/promote`, `/api/v1/catalog/resolve`, `/api/v1/cas/{sha256}`, `/api/v1/catalog/workflows/resolve-effective`, `/api/v1/catalog/bmad-packs/import` protected by `ScopeAccessGuard`. |
| `packages/api-client/{openapi.json,src/generated/schema.ts,src/index.ts,src/__tests__/client.test.ts}` | Modified | `0-diff` regeneration of the OpenAPI 3.1 schema and addition of typed methods `listCatalogItems`, `promoteCatalogItem`, `resolveCatalogUri`, `getCasObject`, `resolveEffectiveWorkflow`, `importBmadSkillPack`. |
| `packages/ui/src/shell/{FederatedUriBadge.tsx,CatalogExplorerPanel.tsx,types.ts}`, `packages/ui/src/index.ts` & `packages/ui/src/__tests__/shell.test.tsx` | Created / Modified | Direction C components `FederatedUriBadge` (`data-testid="uri-badge"`, `UX-DR8`, `JetBrains Mono 12px` monospace, color-coded schemes `git://` amber, `nexus://` cobalt blue, `db://` emerald) and `CatalogExplorerPanel` isolated in `@orcia/ui`. |
| `apps/web/src/{i18n/types.ts,i18n/locales/fr.ts,i18n/locales/en.ts,components/workspaceFixtures.ts,components/ModuleWorkspaceView.tsx,__tests__/i18n-and-shell.test.tsx}` & `apps/web/e2e/shell.spec.ts` | Created / Modified | Integration of module **📦 3. Federated Catalog** into `apps/web` with `100%` parity of the `i18n` dictionary (`fr`/`en`) and extraction of `workspaceFixtures.ts`. |
| `tests/unit/test_federated_catalog.py` & `tests/integration/test_real_containers.py` | Created / Modified | Unit and property-based tests (`hypothesis`) + `testcontainers` integration tests (migration `0003` on PostgreSQL 18 and real `cas/<sha256>` read/write in MinIO). |

### 3.2. Quantitative Results, Metrics & Quality
- **Python Test Coverage (`pytest --cov=packages/orcia-core --cov-fail-under=90`)**: **`>= 97%`** overall on `packages/orcia-core` (`25 passed`), including `100%` on `catalog/models.py`, `100%` on `catalog/override_merger.py`, `100%` on `catalog/__init__.py`, `>= 97%` on `catalog/bmad_adapter.py`, `>= 95%` on `catalog/cas_resolver.py`, `100%` on `bootstrap/catalog_seeds.py`, and `100%` on `bootstrap/seeder.py`.
- **TypeScript Coverage & Tests (`pnpm turbo run lint typecheck test`)**: **`9/9` Turborepo tasks succeeded** (`@orcia/api-client` 5 tests, `@orcia/ui` 7 tests, `@orcia/web` 4 tests).
- **Measured Performance (`NFR-PERF-3`)**: Warm-cache resolution `cas/<sha256>` measured at **`< 1 ms`** (requirement `< 50 ms`).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0 errors, 127 files formatted`
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: `Success: no issues found in 48 source files`
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: `{"ok": true, "total_findings": 0}`
  - `npx gitnexus analyze` & `gitnexus_detect_changes()`: `2,449 nodes | 3,676 edges | 44 clusters | 143 flows`, `changed_files: 21`, `changed_count: 102`, `partial: false`.

### 3.3. Validation & Test Procedure (5 Layers `AD-17`)
- **Layer 1 — Unit & Property-Based Tests (`pytest` + `hypothesis`, `Vitest`)**: Validation of the URI parser (`git://`, `nexus://`, `db://`, `confluence://`, `jira://`, `orcia://`), `cas/<sha256>` cache (`< 50 ms`), deterministic 4-layer merge order (`1. Base -> 2. Team [Parent -> Sub-Team] -> 3. Workspace -> 4. User`) via `hypothesis`, non-mutation of the base resource, `BmadSkillPackAdapter` (`SKILL.md` + `customize.toml` + `steps/*.md` + `.tar.gz`/`.zip`), and `@orcia/ui` components (`FederatedUriBadge`, `CatalogExplorerPanel`).
- **Layer 2 — Integration Tests (`testcontainers-python`: PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO)**: Verification of the full cycle `alembic upgrade head -> downgrade 0002_story_1_2 -> downgrade base -> upgrade head`, idempotency of `02_backfill_federated_catalog.py` (`--dry-run` rollback then `--apply` commit of 6 catalog items, 1 workflow, and 4 overrides), and real read/write of a `cas/<sha256>` object in the ephemeral MinIO container.
- **Layer 3 — API Contract Tests (`openapi-typescript` 0-diff + `Schemathesis`)**: `test_openapi_client_zero_diff_gate` (`0 diff`) and ASGI `Schemathesis` fuzzing (`test_schemathesis_openapi_contract_compliance`) validating all OpenAPI 3.1 operations and RFC 9457 envelopes (`application/problem+json` + `trace_id`).
- **Layer 4 — AI Orchestration Tests (`DeterministicCassetteLLM`)**: Deterministic validation with no external LLM calls (`$0`).
- **Layer 5 — E2E & Accessibility Tests (`@playwright/test` Desktop `1600x1000` & Mobile `390x844`)**: `2 passed (6.3s)` validating navigation to **📦 3. Federated Catalog**, display of the 6 `uri-badge` badges (`UX-DR8`), filtering by `BMAD_PACK` source, `< 50 ms` CAS resolution, 4-layer merge + `run-lock.json`, `FR`/`EN` switching, and `0` WCAG 2.1 AA violations (`@axe-core/playwright`).
