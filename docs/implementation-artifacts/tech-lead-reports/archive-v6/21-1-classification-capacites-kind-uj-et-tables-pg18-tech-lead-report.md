# Story 21.1 — Classification of the 65 Capabilities (`kind: feature | foundation`, `e2e_exempt_reason`, `uj`, `db_tables`, `read_only_surface`) & Schema Validation in `capabilities_registry.py`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `21-1-classification-65-capacites-feature-foundation-et-schema-capabilities-yaml` (`Epic 21`)
- **Capability(ies)**: `none (registry hygiene/governance)` — classification: `hygiene` (`GEMINI.md` §5)
- **Author / Context**: Product Manager (`John`) & Tech Lead (`Amelia`) — Story 21.1 (`FR-1`..`FR-36`, `AD-17`, `NFR-TEST-1`). Exhaustively classify the `65` capabilities in `docs/product/capabilities.yaml` into `kind: feature` (`62`) vs `kind: foundation` (`3`) with `e2e_exempt_reason` justification, `uj: [UJ-1..UJ-20]` linkage, and real SQL targets `db_tables` (or `read_only_surface: true`), then enforce this schema in `infra/scripts/capabilities_registry.py`.
- **Associated Commits**: Branch `feat/epic-21-user-journeys-e2e-db-audit` (full verification performed by `21.1-test`, ready to commit)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem Statement**: `docs/product/capabilities.yaml` lists `65` capabilities (`CAP-001`..`CAP-203`) but does not yet distinguish end-to-end testable business capabilities (`kind: feature`) from cross-cutting architecture/hygiene/observability foundations (`kind: foundation`), nor does it declare User Journeys (`UJ-1`..`UJ-20`) and target PostgreSQL 18 tables for E2E ground truth.
- **Expected vs Current Behavior**:
  - Current: `validate_registry()` only validates `id`, `title`, `origin`, `origin_ref`, `status`, `tests` (existence on disk), `verification: runtime`, and `fr` (`FR-1`..`FR-36`).
  - Expected: each capability declares `kind: feature | foundation`; the `3` foundations (`CAP-006`, `CAP-100`, `CAP-202`) carry `e2e_exempt_reason`; the `62` `feature` capabilities declare `uj: [UJ-1..UJ-20]` and either `db_tables: [...]` (exact names from Alembic migrations) or `read_only_surface: true` for read-only surfaces.
- **Architectural Constraints**: `infra/scripts/capabilities_registry.py` must stay under `< 250` lines (currently `136` lines), preserving backward compatibility of signatures (`validate_registry`, `check_coverage`, `capability_test_stats`, `run_registry_check`) called by `infra/scripts/sync_site_catalog.py` and `tests/unit/test_capabilities_registry.py`. Note: exact cross-validation of `UJ` against `prd.md` is handled by Story 21.3 once Story 21.2 has authored `UJ-13`..`UJ-20`; in Story 21.1, `validate_registry()` validates the `UJ-1`..`UJ-99` format.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)**:
  - `node .gitnexus/run.cjs` failed in the `pnpm dlx` environment (`ERR_INVALID_ARG_TYPE`), so the analysis was conducted via the GitNexus MCP tools (`query`, `context`, `impact` with `repo: "/home/romain/Documents/Projects/ORCIA"`) supplemented by `grep` repository introspection.
  - Impacted files/symbols: `infra/scripts/capabilities_registry.py` (`validate_registry`, `run_registry_check`, `load_registry`, `capability_test_stats`) and `tests/unit/test_capabilities_registry.py`.
  - Direct callers (`upstream`): `infra/scripts/sync_site_catalog.py` (lines 250, 828, 831: `load_registry`, `run_registry_check`, `capability_test_stats`) and `tests/unit/test_capabilities_registry.py` (dynamic loading via `importlib.util`). Zero application impact risk (CI governance tool only); targeted breakage risk on the `_cap()` helper in `tests/unit/test_capabilities_registry.py`, which will need to provide the `kind`/`uj`/`db_tables` fields (handled by subagent `21.1-test`).
- **Exploration & Key Figures (PostgreSQL 18 Alembic Migrations)**:
  - Exhaustive extraction of `CREATE TABLE` across the `54` files in `infra/migrations/versions/*.py`: **`74` real PostgreSQL 18 tables** identified (`assistant_folder_shares`, `assistant_folders`, `assistant_threads`, `audit_ledger`, `auth_login_challenges`, `autonomous_post_hoc_audits`, `autonomy_contracts`, `blackboard_snapshots`, `catalog_acl_entries`, `catalog_items`, `chunk_approvals`, `claim_check_artifacts`, `code_graph_edges`, `connector_schemes`, `datasource_webhook_deliveries`, `declarative_pack_bundles`, `domain_events_outbox`, `enterprise_connectors`, `finops_budget_overrides`, `finops_connector_quotas`, `finops_scope_budgets`, `finops_workflow_baselines`, `gate_evaluations`, `human_anchor_signatures`, `human_arbitration_requests`, `iam_accounts`, `inference_attempts`, `kb_chunks`, `kb_documents`, `kb_stale_alerts`, `llm_model_endpoints`, `ontology_axioms`, `ontology_concepts`, `ontology_promotion_proposals`, `ontology_rejected_candidates`, `ontology_relations`, `org_units`, `permission_broker_policies`, `permission_broker_tickets`, `platform_auth_settings`, `platform_settings`, `rag_reindexing_jobs`, `rag_reindexing_pending_ingestions`, `reflexive_execution_sessions`, `resource_leases`, `role_permission_grants`, `run_lock_manifests`, `step_executions`, `system_bootstrap_runs`, `task_notifications`, `transverse_groups`, `trigger_webhook_deliveries`, `tripartite_trace_edges`, `upstream_challenges`, `user_connector_passthrough_tokens`, `user_mcp_tokens`, `user_onboarding_states`, `user_passthrough_credentials`, `user_preferences`, `user_transverse_groups`, `users`, `vsm_definitions_v2`, `wizard_sessions`, `workflow_definitions`, `workflow_definitions_v2`, `workflow_runs`, `workflow_triggers`, `workspace_customization_overrides`, `workspace_datasources`, `workspace_exception_waivers`, `workspace_invitations`, `workspace_llm_tier_mappings`, `workspace_memberships`, `workspaces`).
  - Inventory of `docs/product/capabilities.yaml`: `65` entries (`CAP-001`..`CAP-203`), including `3` foundations (`CAP-006`, `CAP-100`, `CAP-202`) and `62` business features (`kind: feature`).
- **Refactoring Opportunities & Emerging Technical Debt Mitigation**:
  - Extract a private helper `_validate_kind_fields(cap_id, cap)` in `infra/scripts/capabilities_registry.py` to keep `validate_registry()` readable (controlled McCabe complexity) and keep the module well below the `250`-line cap.
  - No new technical debt introduced; the size debt in `sync_site_catalog.py` (`883` lines) is already scheduled for Story 21.3.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- Not applicable: no PostgreSQL tables or columns modified in Story 21.1 (read-only audit of the `74` existing tables in `infra/migrations/versions/*.py`).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- Not applicable: the governance registry lives in `docs/product/capabilities.yaml` and `infra/scripts/capabilities_registry.py`.
- `infra/scripts/capabilities_registry.py` (`< 250` lines):
  - Add `KINDS = {"feature", "foundation"}` and `UJ_PATTERN = re.compile(r"UJ-[1-9]\d?")`.
  - Extend `validate_registry()` via `_validate_kind_fields()` to require `kind`, `e2e_exempt_reason` (if `foundation`), `uj` + (non-empty `db_tables` OR `read_only_surface: true`) (if `feature`).
  - Preserve public signatures identically (`validate_registry`, `check_coverage`, `capability_test_stats`, `run_registry_check`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Not applicable: no FastAPI routes or OpenAPI schemas modified.
- Update `docs/product/capabilities.yaml` (`65` capabilities) while keeping existing `tests:` and `verification:` fields intact:
  - `CAP-006`, `CAP-100`, `CAP-202` $\rightarrow$ `kind: foundation` + `e2e_exempt_reason`.
  - The other `62` capabilities $\rightarrow$ `kind: feature` + `uj: [...]` aligned with `UJ-1`..`UJ-20` + `db_tables: [...]` (strictly from the `74` verified PG18 tables) or `read_only_surface: true` (`CAP-066`, `CAP-068`).

### 2.4 User Interface & Experience (`apps/web/`)
- Not applicable: no React views or `@orcia/ui` components modified in Story 21.1.
- `/showcase` manifest synchronization (`pnpm site:sync`) will only be triggered after unit tests are updated by subagent `21.1-test`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python Unit Tests `tests/unit/`) & Layer 1b (TS Unit/Component Tests `Vitest`)**: `tests/unit/test_capabilities_registry.py` (updated and run by subagent `21.1-test` to adapt `_cap()` and cover all nominal and rejection cases for Story 21.1).
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18`)**: Not applicable (static CI script).
- **Layer 3 (OpenAPI 3.1 `0-diff` Contracts, Schemathesis & `lint-imports`)**: Check via `pnpm site:check` + `ruff check` + `mypy --strict infra/scripts/capabilities_registry.py` (run by `21.1-test`).
- **Layer 4 (AI Evals)**: Not applicable.
- **Security / Red-Team Layer**: Not applicable.
- **Layer 5 (Playwright E2E)**: Not directly applicable in 21.1 (Story 21.1 lays the classification foundation for Stories 21.4..21.8).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature (Created / Modified / Refactored) | Concise Description |
| :--- | :--- | :--- |
| `docs/product/capabilities.yaml` | Modified | Exhaustive classification of the `65` capabilities (`CAP-001`..`CAP-203`): `3` `kind: foundation` (`CAP-006`, `CAP-100`, `CAP-202`) with `e2e_exempt_reason` and `62` `kind: feature` with `uj` (`UJ-1`..`UJ-20`) and `db_tables` (among the `74` real PG18 tables) or `read_only_surface: true` (`CAP-066`, `CAP-068`). |
| `infra/scripts/capabilities_registry.py` | Modified / Refactored (`178` lines) | Added `KINDS`, `UJ_PATTERN`, and extracted `_validate_kind_fields()` called by `validate_registry()` while keeping public signatures intact. |
| `tests/unit/test_capabilities_registry.py` | Modified (`187` lines) | Updated the `_cap()` helper (`kind="feature"`, `uj=["UJ-1"]`, `db_tables=["users"]`) and added `5` unit tests compliant with `docs/testing-strategy.md` §6 (real case `65` = `3` + `62`, `kind` rejection, `e2e_exempt_reason`, `uj`, `db_tables`/`read_only_surface`). |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Moved `21-1-classification-65-capacites-feature-foundation-et-schema-capabilities-yaml` to `done` and updated `last_updated` (`11-18-2026 08:56`). |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Registered the Story `21.1` report in the Tech Lead reports index. |
| `docs/implementation-artifacts/tech-lead-reports/21-1-classification-capacites-kind-uj-et-tables-pg18-tech-lead-report.md` | Created | Complete Tech Lead report (Sections 1, 2, and 3). |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html` | Modified (generated) | Catalog artifacts synchronized via `pnpm site:sync`. |

### 3.2 Quantitative Results, Metrics & Quality
- **Capability registry (`docs/product/capabilities.yaml`)**: `65` validated capabilities (`3` `foundation` + `62` `feature`, `65/65` `live` with at least one referenced test, `0` errors).
- **Controlled file sizes**: `infra/scripts/capabilities_registry.py` (`178` lines `< 250`) and `tests/unit/test_capabilities_registry.py` (`187` lines `< 300`).
- **Python unit tests (`pytest`)**:
  - `.venv/bin/pytest tests/unit/test_capabilities_registry.py tests/unit/test_site_catalog_sync.py`: `17 passed` (`14` tests in `test_capabilities_registry.py`, `3` tests in `test_site_catalog_sync.py`).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check infra/scripts/capabilities_registry.py tests/unit/test_capabilities_registry.py`: `All checks passed!`
  - `.venv/bin/ruff format --check infra/scripts/capabilities_registry.py tests/unit/test_capabilities_registry.py`: `2 files already formatted`
  - `.venv/bin/mypy --strict infra/scripts/capabilities_registry.py`: `Success: no issues found in 1 source file`
  - `pnpm site:sync && pnpm site:check`: OK (`65/65` `live` capabilities, `0` schema or route/router coverage errors)
  - `node .gitnexus/run.cjs analyze --index-only && node .gitnexus/run.cjs detect-changes --scope all --repo .`: failed with `ERR_INVALID_ARG_TYPE` in the `pnpm dlx` wrapper (`node:v25.9.0`), supplemented by MCP tool `gitnexus:detect_changes` (`repo: "/home/romain/Documents/Projects/ORCIA"`, `scope: "all"`): `risk_level: "low"`, `changed_count: 0`, `affected_count: 0`.

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a — Python Unit Tests (`pytest`)**: `17 passed` on `tests/unit/test_capabilities_registry.py` and `tests/unit/test_site_catalog_sync.py` (real validation of the `65` capabilities `3 + 62` and all rejection cases for `kind`, `e2e_exempt_reason`, `uj`, `db_tables`/`read_only_surface`).
- **Layer 2 — Vertical Integration `HTTP ➔ PostgreSQL 18`**: Not applicable (static CI governance tooling).
- **Layer 3 — Contracts, Schemas & Static Governance**: `ruff check`, `ruff format --check`, `mypy --strict`, and `pnpm site:sync && pnpm site:check` passed with `0` errors.
- **Layer 4 — AI Orchestration & Golden Dataset Evals**: Not applicable.
- **Security / Red-Team Layer**: Not applicable.
- **Layer 5 — Playwright Browser E2E**: Not directly applicable in Story 21.1 (the `kind`, `uj`, and `db_tables` fields lay the foundation for Stories 21.3..21.8).
