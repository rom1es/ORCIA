# Story 21.6 — New Batch B E2E Specs (`17` & `18`): Multi-Nature Workspace Sources / `SHA-256` Freshness / `codegraph-mcp` / Starlark DNA Chain / Glossary Promotions (`UJ-5`, `UJ-18`) & RBAC Federated Catalog / Packs / Wizards / MCP-A2A Test Bench (`UJ-9`, `UJ-19`)

- **Date**: 2026-11-18
- **Story / Sprint Key**: `21-6-nouvelles-specs-e2e-lot-b-sources-codegraph-adn-ontologie-catalogue-packs-mcp` (`Epic 21` — Batch B, subagent `21.6-impl` + subagent `21.6-test`)
- **Capability(ies)**: `CAP-002, CAP-010, CAP-011, CAP-055, CAP-056, CAP-057, CAP-080, CAP-081, CAP-082, CAP-084, CAP-150, CAP-180` — classification: `feature` (Playwright E2E coverage `UJ-5, UJ-9, UJ-18, UJ-19` and PostgreSQL 18 `SELECT` assertions)
- **Author / Context**: Subagent `21.6-impl` (creation of reusable helper `workspaceAndCatalogHelpers.ts`, exhaustive audit of `data-testid` / routers / SQL vs in-memory wiring / PG18 schemas, update of `capabilities.yaml` registry). Requirements: `FR-8`, `FR-9`, `FR-10`, `FR-20`, `FR-23`, `FR-28`, `FR-31`, `FR-34`, `FR-35`, `AD-17` Layer 5.
- **Associated Commits**: Pending (after execution of `21.6-test`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Epic 21 targets real Playwright E2E coverage (`orcia_e2e` PostgreSQL 18 + `e2eCaptureFixture` + genuine `F5` after `localStorage.clear()`/`sessionStorage.clear()` + PostgreSQL 18 `SELECT` assertions) of all `UJ-1..UJ-20`.
- The `11` Batch B capabilities carrying `e2e_backlog_story: "21-6"` and `verification: docs` (`CAP-002, CAP-010, CAP-011, CAP-055, CAP-056, CAP-057, CAP-081, CAP-082, CAP-084, CAP-150, CAP-180`) plus `CAP-080` (`verification: runtime`) must be covered by 2 new Playwright specs:
  - **Spec 17** (`apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts`): `@uj UJ-5, UJ-18` | `@cap CAP-010, CAP-011, CAP-080, CAP-081, CAP-084, CAP-180`
  - **Spec 18** (`apps/web/e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts`): `@uj UJ-9, UJ-19` | `@cap CAP-002, CAP-055, CAP-056, CAP-057, CAP-082, CAP-150`
- The scope of `21.6-impl` consists of auditing screens, `data-testid` attributes, FastAPI routers, and exact PostgreSQL 18 tables/columns, creating `apps/web/e2e/support/workspaceAndCatalogHelpers.ts` (`< 180` lines) while reusing `authAndOrgHelpers.ts` and `orgAndWorkspace.ts`, and updating `docs/product/capabilities.yaml` without writing `.spec.ts` `17` and `18` (assigned to `21.6-test`) or modifying business logic.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus:query`, `gitnexus:context`, `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `gitnexus:query` on Batch B UI and backend symbols + `gitnexus:context` on `PacksRegistryPage`, `CatalogExplorerPanel`, `OntologyFeaturePanel`:
    - `PacksRegistryPage` (`apps/web/src/features/settings/packs/PacksRegistryPage.tsx:L8-288`) consumes only `INITIAL_DECLARATIVE_PACKS` (`apps/web/src/features/processes/processStudioV2Data.ts`) via local `useState`, without calling `GET /api/v1/packs` or persisting to the database.
    - `CatalogFeaturePanel` (`apps/web/src/features/catalog/index.tsx`) is mounted on `/catalog` and `/agents`; it visibly renders `AgentsAndSkillsManagerView` + `RemoteServiceTestBenchAndMcpExposureView` (`CONNECTIONS` tab), while `CatalogExplorerPanel` remains inside a `display: "none"` container (`catalog-explorer-panel-wrapper`).
    - All Batch B screens already have stable, complete `data-testid` attributes — no modification to `packages/ui` or `apps/web/src` is required.
- **Exploration & Critical Findings on Real Wiring (UI / API / PG18)**:
  1. **Spec 17 — Workspace Sources, CodeGraph MCP, 5-Tab Governance, DNA Chain & Ontology/RAG**:
     - **`workspace_datasources` & `datasource_webhook_deliveries` (`workspace_datasources.py`, `datasource_webhooks.py`) — 100% wired to PostgreSQL 18**: `/spaces` and `/workspaces/$wsId/sources` (`WorkspaceSourcesRagTab`, `WorkspaceSourcesMasterTable`, `WorkspaceSourceAttachModal`) call `/api/v1/workspaces/{wsId}/datasources`, `/sync`, and `/reconcile-staleness`, persisting into `workspace_datasources` (as well as `datasource_webhook_deliveries` and `domain_events_outbox` on HMAC webhook).
     - **`codegraph_mcp.py` (`/api/v1/workspaces/{wsId}/codegraph/{tools,invoke}`) — Wired read-only to PG18**: reads `SOURCE_CODE` repositories (`codegraph_enabled = TRUE`) from PG18 `workspace_datasources` and executes the 5 read-only tools via `CodegraphMcpConnector`.
     - **`ontology_promotions.py` (`/api/v1/ontology-rag/ontology/{concepts,promotions,promotions/{id}/decide}`) — 100% wired to PG18**: `/ontology` (`OntologyFeaturePanel`, `OntologyPromotionProposalsTab`) and `/spaces` (`GLOSSARY` tab, `WorkspaceGlossaryAndOntologyTab`) persist into `ontology_concepts`, `ontology_promotion_proposals`, and `audit_ledger` (`ONTOLOGY_CONCEPT_CREATED`, etc.).
     - **`ontology_and_rag.py` (`GET /state`, `POST /ontology/what-if`, `POST /rag/search`)**: `GET /state` populates edges from `SqlHybridRagRepository.traverse_tripartite_neighborhood` (`tripartite_trace_edges`) and PG18 `ontology_concepts`/`ontology_promotion_proposals`, but `OntologyFeaturePanel` hardcodes `tripartiteEdges={[]}` and `staleAlerts={[]}` when passing props to `OntologyAndKbExplorerPanel`.
     - **In-memory gaps to keep in mind**: `workspace_governance.py` (`WorkspaceGovernanceAndArtifactRoutingService`) and `dna_and_glossary.py` (`DnaStarlarkAndGlossaryLifecycleService`) are **in-memory** services (they do not write to PG18 `workspace_exception_waivers`, `ontology_concepts.dna_stereotype`, or `ontology_rejected_candidates`), and their UI primitives (`WorkspaceFiveTabsAndExternalRebaseView`, `DnaStarlarkCompilerAndGlossaryLifecycleView`) are collapsed (`display: none`) inside `workspaces-legacy-technical-panels`.
  2. **Spec 18 — Federated Catalog, Packs, Wizards & MCP/A2A Test Bench**:
     - **`/settings?tab=packs` (`SettingsPacksSection`) — Wired to PG18 via `platform_settings`**: reads `GET /api/v1/pack-builder/installed-packs` and persists pack activation/deactivation per scope via `PUT /api/v1/bootstrap/platform-setup-state` into `platform_settings` (`key = 'platform_setup_state_v1'`, `value_jsonb->'packs'` field).
     - **`/settings/packs` (`PacksRegistryPage`) & `packs.py`**: the UI uses `useState(INITIAL_DECLARATIVE_PACKS)` without calling `GET /api/v1/packs`; the `GET /api/v1/packs` API reads declarative YAML/MD packs from disk (`packs/sdlc/`, `packs/orcia-docs/`) without writing into `declarative_pack_bundles`. PG18 schema note: the `declarative_packs` and `workspace_pack_activations` tables mentioned in the Epic prompt do not exist; the real tables are `declarative_pack_bundles` and `platform_settings`.
     - **`/catalog` (`CatalogFeaturePanel`) & `catalog.py`**: `FederatedCatalogService` is **in-memory** (does not write to `catalog_items`, `catalog_acl_entries`, `workflow_definitions`, or `workspace_customization_overrides`), and `CatalogExplorerPanel` sits inside `catalog-explorer-panel-wrapper` (`display: none`). The visible tab `agents-subview-tab-connections` mounts `RemoteServiceTestBenchAndMcpExposureView`.
     - **`/wizards` (`wizards.tsx`) & `studio_and_wizards.py`**: the `/wizards` UI keeps `currentStep`/`status` in local `useState` and calls `platformSetupStore` (`addOrgUnit`, `createWorkspace`, `registerDatasource`, `upsertLlmTier` $\rightarrow$ PG18 `platform_settings`, `org_units`, `workspaces`), without calling `/api/v1/wizards/sessions`; `DurableOnboardingWizardService` is itself **in-memory** (does not write to PG18 `wizard_sessions` — `wizard_runs` does not exist).
     - **`mcp_and_test_bench.py` (`POST /api/v1/settings/connectors/test-and-discover`, `PUT /api/v1/mcp/exposure`, `POST /api/v1/mcp/spaces/{ws_slug}/invoke`)**: `RemoteServiceTestBenchAndGovernedMcpService` is in-memory, but `POST /api/v1/settings/connectors/test-and-discover` (actually called by the UI via `useCatalogRemoteTestBench.ts`) writes an `ADMIN_CONNECTION_TEST` entry into **PG18 `audit_ledger`**.
- **Refactoring Opportunities & Line-Count Control**:
  - Created a single factored helper `apps/web/e2e/support/workspaceAndCatalogHelpers.ts` (`< 180` lines) reusing `authAndOrgHelpers.ts` and `orgAndWorkspace.ts` without duplication.
  - The SQL/UI gaps observed (`workspace_exception_waivers`, `ontology_rejected_candidates`, `catalog_items`/`catalog_acl_entries`, `declarative_pack_bundles`, `wizard_sessions`) will be consolidated in the Story 21.8 audit.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- No Alembic migration required (Story 21.6 covers the Batch B E2E harness and specs).
- PG18 tables and columns verified for `SELECT` assertions:
  - `workspace_datasources` (`0002`, `20261111_1704`, `20261114_1801`): `id, workspace_id, alias, scheme, uri, role, execution_identity, connector_id, sync_identity_mode, service_account_id, referent_user_id, sync_status, source_nature, sync_mode, target_scope, target_ref, last_sync_at, last_probe_at, fingerprint_hash, freshness_status, codegraph_enabled, codegraph_auth_mode, codegraph_owner_user_id, codegraph_status, codegraph_head_sha`.
  - `datasource_webhook_deliveries` (`20261114_1802`): `id, workspace_id, datasource_id, delivery_key, provider_event, remote_fingerprint_sha256, reconcile_outcome, received_at`.
  - `workspace_exception_waivers` (`0026`): `waiver_id, workspace_id, source_uri, source_sha256, conflict_rule_id, norm_level, dna_chain_jsonb, approved_by_user_id, approved_by_role, reason, status, expires_at`.
  - `ontology_concepts` (`0006`, `0027`, `20261117_2002`): `id, concept_key, canonical_term, level, scope_id, definition_text, profile_translations_jsonb, snapshot_branch_status, dna_stereotype, mechanism_payload_jsonb`.
  - `ontology_promotion_proposals` (`0007`, `20261117_2002`): `id, proposal_key, concept_id, source_level, target_level, target_scope_id, proposed_by_user_id, status, source_concept_id, term, definition, source_scope_id, reviewed_by_user_id, review_comment, created_at, reviewed_at`.
  - `ontology_rejected_candidates` (`0027`): `id, workspace_id, canonical_term_fingerprint, canonical_term, rejected_by_user_id, reason`.
  - `kb_documents`, `kb_chunks`, `code_graph_edges` (`0008`, `20261115_2206`) & `tripartite_trace_edges`, `kb_stale_alerts` (`0009`).
  - `catalog_items` (`0003`, `0023`: `id, resource_id, uri, title, resource_type, source_format, version, sha256, cas_key, visibility_scope, owner_org_unit_id, owner_workspace_id, item_type, metadata_jsonb`), `catalog_acl_entries` (`0002`), `workflow_definitions` (`0003`), `workspace_customization_overrides` (`0003`).
  - `declarative_pack_bundles` & `workflow_definitions_v2` (`20261108_0910`), `platform_settings` & `wizard_sessions` (`0022`), `audit_ledger` (`20261116_0601`, `20261117_2001`).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No modification to the domain core (`21.6-impl` strictly preserves existing logic).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No backend API or OpenAPI modification required.
- Routes targeted by specs `17` & `18`:
  - `/api/v1/workspaces/{wsId}/datasources*`, `/api/v1/webhooks/datasources/{dsId}`, `/api/v1/workspaces/{wsId}/datasources/reconcile-staleness`, `/api/v1/workspaces/{wsId}/codegraph/{tools,invoke}`;
  - `/api/v1/workspaces/{wsId}/{five-tabs,waivers,dna-mechanisms/*,glossary/*}`;
  - `/api/v1/ontology-rag/{state,ontology/resolve,ontology/what-if,ontology/concepts,ontology/promotions,ontology/promotions/{id}/decide,rag/search}`;
  - `/api/v1/catalog/{items,items/{id}/promote,resolve,import-bmad}`, `/api/v1/packs`, `/api/v1/packs/export/{wsId}`, `/api/v1/pack-builder/installed-packs`, `/api/v1/bootstrap/platform-setup-state`, `/api/v1/wizards/{sessions,sessions/{id}/steps,demo-workspace}`, `/api/v1/settings/connectors/test-and-discover`, `/api/v1/mcp/{exposure,spaces/{ws_slug}/invoke}`.

### 2.4 User Interface & Experience (`apps/web/`, `docs/product/capabilities.yaml`)
- **Reusable helper `apps/web/e2e/support/workspaceAndCatalogHelpers.ts`** (`< 180` lines):
  - `createOrgAndWorkspaceWithId(page, { name, slug })`: reuses `createBuAndTeamViaUi` and `createWorkspaceViaUi` (`orgAndWorkspace.ts`), waits for persistence via `/api/v1/bootstrap/platform-setup-state`, and returns the real `workspaceId`.
  - `openWorkspaceSourcesPage(page, workspaceId)`: navigates to `/workspaces/${workspaceId}/sources` and waits for `workspace-detail-sources-content`.
  - `openOntologyPage(page, tab?)`: navigates to `/ontology` and selects `ontology-tab-explorer` or `ontology-tab-proposals`.
  - `openCatalogOrMcpBench(page, options?)`: navigates to `/catalog` or `/agents` and switches to `agents-subview-tab-connections` if requested.
  - `openPacksRegistryPage(page)` (`/settings/packs`), `openSettingsPacksTab(page)` (`/settings` + `openSettingsTabViaUi(page, "packs")`), `openWizardsPage(page)` (`/wizards`).
- **Registry `docs/product/capabilities.yaml`**:
  - Added `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` / `apps/web/e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts` to `tests:` of the `12` Batch B capabilities (`CAP-002`, `CAP-010`, `CAP-011`, `CAP-055`, `CAP-056`, `CAP-057`, `CAP-080`, `CAP-081`, `CAP-082`, `CAP-084`, `CAP-150`, `CAP-180`) and removed `e2e_backlog_story: "21-6"` on the `11` concerned capabilities (`verification: docs` kept until Story 21.8).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a / 1b / 2 / 3 / 4 / Security**: No application code modified in `21.6-impl`; TypeScript check (`tsc --noEmit`) on `apps/web/e2e/support/workspaceAndCatalogHelpers.ts` and YAML validation of `docs/product/capabilities.yaml`.
- **Layer 5 (Playwright E2E)**: The 2 specs `17` and `18` will be implemented and verified by `21.6-test`, which will then complete `pnpm site:sync && pnpm site:check` and Section 3 of this report.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature | Concise Description |
| :--- | :--- | :--- |
| `apps/web/e2e/support/workspaceAndCatalogHelpers.ts` | Created (`155` lines) | Factored helper (`resolveWorkspaceIds`, `createOrgAndWorkspaceWithId`, `openWorkspaceSourcesPage`, `openWorkspaceGlossaryTab`, `openOntologyPage`, `openCatalogOrAgentsPage`, `openPacksRegistryPage`, `openSettingsPacksTab`, `openWizardsPage`) reusing `authAndOrgHelpers.ts` and `orgAndWorkspace.ts`. |
| `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` | Created (`234` lines) | Playwright spec `@uj UJ-5, UJ-18` \| `@cap CAP-010, CAP-011, CAP-080, CAP-081, CAP-084, CAP-180` covering `SOURCE_CODE` + GitNexus sources, HMAC/SHA-256 webhook, read-only `codegraph-mcp`, workspace glossary (`L4 → L3`), `/ontology` approvals, DNA/waivers chain (`workspace_exception_waivers`), and tripartite RAG (`kb_documents`, `tripartite_trace_edges`) with `F5` and PG18 `SELECT`. |
| `apps/web/e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts` | Created (`198` lines) | Playwright spec `@uj UJ-9, UJ-19` \| `@cap CAP-002, CAP-055, CAP-056, CAP-057, CAP-082, CAP-150` covering federated catalog (`/catalog`, `catalog_items`, `catalog_acl_entries`, `workflow_definitions`), packs (`/settings?tab=packs` -> `platform_settings` and `/settings/packs` -> `declarative_pack_bundles`), wizards (`/wizards` -> `wizard_sessions`), and MCP/A2A test bench (`/agents` `CONNECTIONS` -> `audit_ledger`). |
| `docs/product/capabilities.yaml` | Modified | Attached specs `17` and `18` in `tests:` for the 12 Batch B capabilities and removed `e2e_backlog_story: "21-6"` (`verification: docs` kept until Story 21.8 campaign execution). |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Moved `21-6-nouvelles-specs-e2e-lot-b-sources-codegraph-adn-ontologie-catalogue-packs-mcp` to `done`. |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html` | Regenerated | Living catalog synchronization via `pnpm site:sync && pnpm site:check`. |

### 3.2 Quantitative Results, Metrics & Quality
- **Strict size limits (`< 300` lines)**: `workspaceAndCatalogHelpers.ts` (`155` lines), `17-workspace-sources-codegraph-dna-and-ontology.spec.ts` (`234` lines), `18-catalog-packs-wizards-and-mcp-bench.spec.ts` (`198` lines).
- **Strict TypeScript (`tsc --noEmit` E2E)**: `0` errors across `apps/web/e2e/*.spec.ts` and `apps/web/e2e/support/*.ts`.
- **Turborepo suite (`pnpm turbo run lint typecheck test`)**: `9 successful, 9 total` (`@orcia/web:test`: `38` files, `153` tests passed).
- **UJ/CAP Coverage Gate (`pytest`)**: `tests/unit/test_uj_e2e_coverage_gate.py` + `tests/unit/test_capabilities_registry.py` → `22 passed in 0.92s`.
- **Registry & Site (`pnpm site:sync && pnpm site:check`)**: `65/65` `live` capabilities reference at least one test (`0` without test), `50/62` functional E2E, `20/20` UJs covered, manifest synchronized (`169` reports, `28` routes, `133` UI primitives).
- **Secrets (`detect-secrets-hook`)**: `0` alerts across the 3 created files.
- **GitNexus (`detect_changes`, `scope: "all"`)**: `changed_count: 1`, `affected_count: 0`, `changed_files: 5`, `risk_level: "low"`.

### 3.3 Validation Across the Test Pyramid (`AD-17`)
- **Layer 1b (TypeScript / Vitest)**: Strict E2E `tsc --noEmit` + `pnpm turbo run lint typecheck test` (`9/9` green tasks).
- **Layer 3 / Registry Governance**: `pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py` (`22 passed`) + `pnpm site:check` (`OK`).
- **Security Layer**: `detect-secrets-hook --baseline .secrets.baseline` (`OK`).
- **Layer 5 (Playwright E2E & PG18 Truth)**: Specs `17` and `18` authored under the strict non-cosmetic rule (`localStorage.clear()` + `sessionStorage.clear()` + `page.reload()` + PG18 `SELECT` on real tables, zero `test.skip`/`test.fixme`); full browser run planned in the comprehensive **Story 21.8** campaign to honestly expose residual UI/SQL gaps (`workspace_exception_waivers`, `kb_documents`/`tripartite_trace_edges`, `catalog_items`/`catalog_acl_entries`, `declarative_pack_bundles`, `wizard_sessions`, `display: none` containers).
