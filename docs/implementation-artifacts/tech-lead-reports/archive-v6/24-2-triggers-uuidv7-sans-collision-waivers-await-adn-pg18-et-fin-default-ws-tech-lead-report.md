# Tech Lead Report — Story 24.2: Collision-Free UUIDv7 Triggers, `await` Waivers, PG18 Starlark DNA & `default-ws` Purge

- **Story:** `24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws` (Epic 24 — Wave 0 `P0/P1`)
- **Date:** 2026-11-20
- **Status:** Done (`done`) (implemented & validated across 5 `AD-17` layers)
- **Master Plan:** [`sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md)
- **Remediated References:** `REM24-03`, `REM24-04`, **`USER24-BUG-6`** | E2E Failures `20#2 #49`, `17#3 #40` | Finding `UX23-06` (`P1`) | Diagnostics `ARCH24-03`, `ARCH24-04`
- **Capability(ies) (`capabilities.yaml`):** `CAP-010`, `CAP-011`, `CAP-081`, `CAP-084`, `CAP-180`, `CAP-201` (`6` Desktop `failed_e2e` capabilities)
- **Classification:** `feature` (UUIDv7 integrity, PG18 persistence & Day 0 hygiene)

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context & Acceptance Criteria
Two structural failures block sequential automation creation and workspace governance:
1. **UUIDv7 collision on sequential triggers (`20#2 #49` / `ARCH24-03`):** in `packages/orcia-core/src/orcia_core/orchestration/_triggers_lifecycle_ops.py:46-47`, the auto-generated key evaluates to `f"trg-{tid[:8]}"`. However, the first `8` hexadecimal characters of a `UUIDv7` encode the `32` MSB timestamp bits (`65.5 s` granularity), causing an immediate collision during two sequential creations within the same time window. Furthermore, `WorkflowTriggersModal` does not support optional `trigger_key` input.
2. **Unawaited waivers, volatile Starlark DNA & `"default-ws"` remnants (`17#3 #40` / `ARCH24-04` / `UX23-06`):**
   - In `WorkspaceDnaAndWaiversSection.tsx` (`277` L), calls to `registerWorkspaceExceptionWaiver` and `compileDnaStarlark` are not properly awaited with a `submitting` state and PG18 refresh; when `0` workspaces exist, the section must never be mounted with fabricated IDs.
   - `DnaStarlarkAndGlossaryLifecycleService` retains signed Starlark mechanisms in RAM without durable persistence in PG18 (`dependencies/workspace_and_packs.py`).
   - Fabricated fallbacks `"default-ws"`, `"ws-claims-alpha"`, and `"ws-[m]on-compte"` persist in application/UI code, contradicting Day 0 ground truth (`workspaces/index.tsx:176-184` mounts `<WorkspaceDnaAndWaiversSection>` even when `targetWorkspace === null`, displaying `default-ws` at `0` workspaces — **`USER24-BUG-6`**).
   - Moreover, `packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx:148-276` never switches its main panel on `activeTab`, permanently displaying `2. DOCUMENTS & SOURCES` even when the `5. Membres & Équipe` tab is selected (`USER24-BUG-6`).

**Acceptance Criteria:** zero `trigger_key` collisions under burst creation (`< 1 s`), `await` + `submitting` + PG18 reload on waivers and Starlark DNA, PG18 persistence of signed mechanisms, `0` runtime occurrences of `"default-ws"` / `"ws-claims-alpha"` / `"ws-[m]on-compte"`, full non-mounting of the detail/DNA panel in `/spaces` when `0` workspaces exist, real content switching in `WorkspaceFiveTabsAndExternalRebaseView` across all 5 tabs (`activeTab`), and `20#2 #49` + `17#3 #40` E2E pass.

### 1.2 GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
- `TriggerDispatcherService` (`packages/orcia-core/src/orcia_core/orchestration/triggers_dispatcher.py`): `impactedCount: 261`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 242`, `d=2: 19`, `processes_affected: 32`, `modules_affected: 20`). Direct inspection of `_triggers_lifecycle_ops.py:36-67` (`261` L) confirmed `tid[:8]` at lines `46-47`.
- `DnaStarlarkAndGlossaryLifecycleService` (`packages/orcia-core/src/orcia_core/orchestration/dna_starlark_and_glossary_lifecycle.py:89-447`): `impactedCount: 400`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 376`, `d=2: 22`, `d=3: 2`, `processes_affected: 83`, `modules_affected: 20`).
- API Impact (`gitnexus api_impact`):
  - `apps/api/src/orcia_api/routers/workflow_triggers.py` (`8` HTTP routes).
  - `apps/api/src/orcia_api/routers/workspace_governance.py` (`7` HTTP routes) + `apps/api/src/orcia_api/dependencies/workspace_and_packs.py` (`189` L).

### 1.3 Refactoring Opportunities & Size Control (`< 350` L)
- **Mandatory split of `dna_starlark_and_glossary_lifecycle.py` (`447` L > `400` L threshold):** separate glossary/ontology lifecycle from Starlark DNA compilation/persistence into two cohesive modules `< 250` L (with a dedicated SQL adapter under `_internal/`).
- **Common `uuid_utils` entropy suffix primitive:** use the random/trailing part of UUIDv7 (full `tid` or `tid.replace("-", "")[-12:]`) or a short ID generator in `orcia_kernel` to eliminate all MSB timestamp truncation across the codebase.

---

## 2. Implementation Plan

### 2.1 Data Layer & Alembic / PostgreSQL 18 Migrations
1. Inspect existing columns of `ontology_relations` (`mechanism_payload_jsonb` or a dedicated table for signed Starlark mechanisms) and workspace waiver tables; add an Alembic `Expand` revision in raw SQL if needed to guarantee durable PG18 persistence of the compiled and signed Starlark payload per workspace.
2. Verify the `trigger_key` uniqueness constraint in DB to support either user-supplied keys (explicit RFC 9457 `409` if already taken) or auto-generated keys without temporal collision.
3. Update `_first_boot_reset_guards.py` if any new mutable table is introduced.

### 2.2 Hexagonal Core (`orcia-kernel` / `orcia-core`) & Workers
1. Fix `_triggers_lifecycle_ops.py:46-47` (`execute_create_trigger`): generate `f"trg-{tid}"` or `f"trg-{tid.replace('-', '')[-12:]}"` (never `tid[:8]`).
2. Split `dna_starlark_and_glossary_lifecycle.py` (`447` L $\rightarrow$ `< 300` L per module) and persist compiled/signed Starlark mechanisms in PG18 via port + SQL adapter injected in `dependencies/workspace_and_packs.py` (`189` L).
3. Purge every reference or fallback to `"default-ws"`, `"ws-claims-alpha"`, and `"ws-[m]on-compte"` from the core, and verify strict RFC 9457 error handling (`ERR_WORKSPACE_REQUIRED` / `404` / `409`).

### 2.3 FastAPI Backend (`apps/api`) & OpenAPI Contract (`packages/api-client`)
1. Expose the optional `trigger_key` field on the trigger creation request schema in `apps/api/src/orcia_api/schemas/` (`workflow_triggers.py` `8` routes) and regenerate `@orcia/api-client` (`0-diff`).
2. Verify `workspace_governance.py` (`7` routes) endpoints to return waivers and Starlark state read directly from PG18 (`Depends(...)` injected from `dependencies/workspace_and_packs.py`).

### 2.4 Vite + TanStack Router SPA & Design System (`@orcia/ui` / `apps/web`)
1. Expose the optional `trigger_key` field in `WorkflowTriggersModal` with validation and visible error handling (`[role="alert"]`, `UX23-06`).
2. In `apps/web/src/features/workspaces/WorkspaceDnaAndWaiversSection.tsx` (`277` L), `workspaces/index.tsx` (`224` L), and `packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx` (`278` L):
   - Add `await` + `submitting` state + immediate PG18 reload on `registerWorkspaceExceptionWaiver` and `compileDnaStarlark`.
   - Remove all `"default-ws"` (`L45`, hardcoded UUID `L194`) / `"ws-claims-alpha"` / `"ws-[m]on-compte"` fallbacks; never mount `WorkspaceDnaAndWaiversSection` in `workspaces/index.tsx` when `targetWorkspace === null` (`0` workspaces — display only the empty state guiding toward workspace creation, **`USER24-BUG-6`**).
   - Switch the main panel rendering in `WorkspaceFiveTabsAndExternalRebaseView.tsx` based on `activeTab` (`OVERVIEW`, `DOCUMENTS_SOURCES`, `DELIVERABLES_ARTIFACTS`, `GLOSSARY_RULES`, `MEMBERS_TEAM`) so each tab displays its own content (instead of permanently showing `2. DOCUMENTS & SOURCES` under tab 5).

### 2.5 Verification Strategy & 5 Test Layers (`AD-17`)
- **Layer 1 (Unit >= 90%):** non-collision test across `1,000` trigger creations in the same millisecond; unit tests for the `dna_starlark_and_glossary_lifecycle` split and AST/grep ban on `"default-ws"` in production.
- **Layer 2 (Real PG18 `testcontainers` Integration):** sequential trigger creation and waiver + Starlark DNA registration via real `create_app()` $\rightarrow$ PG18 `SELECT` $\rightarrow$ cold read.
- **Layer 3 (React Components):** Vitest tests on `WorkspaceDnaAndWaiversSection` (verifying `await`, `submitting` state, non-mounting at `0` workspaces, and `[role="alert"]` display without silent catches).
- **Layer 4 (Targeted Playwright E2E):** `20-process-studio-and-triggers.spec.ts` (`20#2 #49`) and `17-workspace-waivers-and-dna-starlark.spec.ts` (`17#3 #40`) with `F5` reload.
- **Layer 5 (Static & Security):** `ruff`, `mypy --strict`, `lint-imports`, `pnpm turbo run lint typecheck test`, `pnpm site:check`.

---

## 3. Summary of Changes & Results

> **Status:** Done (`done`) — Full implementation, 5 `AD-17` layers validated (unit + PG18/Redis 7.4 `testcontainers` without overrides + Vitest `<RouterProvider>` + Playwright E2E `5/5` `--retries=0`), GitNexus re-indexing (`npx gitnexus analyze` + `gitnexus_detect_changes`), and `pnpm site:sync && pnpm site:check` synchronization executed.

### 3.1 Created & Modified Files Table

| File / Component | Action Performed | Status |
|---|---|---|
| `infra/migrations/versions/20261120_2402_story_24_2_workspace_dna_mechanisms_pg18.py`, `infra/scripts/maintenance/_first_boot_reset_guards.py` | Alembic revision `20261120_2402` (`workspace_dna_mechanisms` PG18 with `UNIQUE (workspace_id, rule_id)`, index & reversible `downgrade()`) + Day 0 purge in `ORDERED_MUTABLE_TABLES_TO_CLEAR` | `Done` |
| `packages/orcia-core/src/orcia_core/orchestration/_triggers_lifecycle_ops.py`, `triggers_dispatcher.py` | Fixed collision `tid[:8]` $\rightarrow$ `tid.replace("-", "")[-12:]` (random UUIDv7 bits, zero burst collisions) + `record_alert_delivery_async` (`trigger_webhook_deliveries`) | `Done` |
| `packages/orcia-core/src/orcia_core/orchestration/{_dna_starlark_models.py,_dna_starlark_compiler.py,_dna_glossary_ops.py,_internal/sql_dna_mechanisms.py,dna_starlark_and_glossary_lifecycle.py}` | Split `< 300` L of `dna_starlark_and_glossary_lifecycle.py` (`447` L $\rightarrow$ `5` modules) + `StarlarkMechanismRepositoryPort` + `SqlStarlarkMechanismRepository` PG18 + `strict_sql` | `Done` |
| `packages/orcia-core/src/orcia_core/orchestration/{workspace_governance_and_rebaser.py,pack_builder_processes.py}`, `bootstrap/rag_seeds.py`, `rag/{__init__.py,two_speed_search.py}` | `strict_sql=False` waivers + complete purge of `"default-ws"`, `"ws-claims-alpha"`, `"ws-[m]on-compte"` in production (`0` runtime occurrences) | `Done` |
| `packages/orcia-core/src/orcia_core/rag/_internal/{sql_state_queries.py,sql_rag_writes.py,sql_tripartite_writes.py,sql_repository.py}` | Round 3 PG18 RAG & Tripartite: `list_documents_pg`/`list_tripartite_edges_pg`/`list_stale_alerts_pg` reads + `upsert_document_bundle_pg` (`AD-24.7` `NULL` vectors when no active model), `upsert_tripartite_edges_pg` & `upsert_stale_alert_pg` writes | `Done` |
| `apps/api/src/orcia_api/dependencies/workspace_and_packs.py`, `routers/{dna_and_glossary.py,workspace_governance.py,workflow_triggers.py,ontology_and_rag.py,ontology_rag_helpers.py,_ontology_promotions_helpers.py,settings_and_studio.py,workspace_datasources.py,portal_and_help.py,assistant_workspace_governance.py,assistant_llm_bridge.py}`, `schemas/{auth_and_org.py,ontology_and_rag.py}`, `packages/api-client/` | DI wiring `SqlStarlarkMechanismRepository` + `strict_sql=True`, `GET/POST /dna-mechanisms/{compile,activate}` routes, dynamic `five-tabs` slug, `POST /triggers/alerts` dedup, PG18 persistence for `rag/index-db-ddl`, `tripartite/audit-doc-vs-code`, `settings/connectors/ingest`, `datasources/{id}/sync`, phantom workspace purge in PG18 `load_ontology_topology`, and OpenAPI 3.1 SDK `0-diff` | `Done` |
| `packages/ui/src/primitives/{WorkspaceFiveTabsPanels.tsx,WorkspaceFiveTabsAndExternalRebaseView.tsx,DnaStarlarkCompilerAndGlossaryLifecycleView.tsx,WorkflowTriggersTypes.ts,WorkflowTriggersModal.tsx,WorkflowTriggerCard.tsx}`, `packages/ui/src/shell/{OntologyTripartiteAndStaleSection.tsx,OntologyAndKbExplorerPanel.tsx,types.ts}` | `USER24-BUG-6` fix (`280` L split + real switching across all 5 tabs including `MEMBERS_TEAM` $\rightarrow$ `workspace-members-panel`), waiver/DNA `submitting`, `trigger-create-key-input` & key badge, anti-LastPass `tripartite-audit-form` visible at `0` concepts | `Done` |
| `apps/web/src/features/workspaces/{index.tsx,WorkspaceDnaAndWaiversSection.tsx}`, `features/ontology/index.tsx`, `components/ontologyApiBridge.ts`, `features/processes/studio/{useWorkflowTriggers.ts,WorkflowFiveBlocksCanvas.tsx}`, `features/settings/packs/PacksRegistryPage.tsx`, `i18n/locales/{fr.ts,en.ts,workflow_triggers_labels.ts,governance_and_packs_labels.ts}`, `lib/formatRfc9457ErrorToBanner.ts` | Non-mounting `WorkspaceDnaAndWaiversSection` at `0` workspaces + `await`/`submitting`/PG18 reload + end of `"default-ws"`/`"ws-[m]on-compte"`, `ERR_TRIGGER_DUPLICATE_KEY` (`[role="alert"]`), `handleAuditDocVsCode` wired to real workspace + `GET /ontology-rag/state`, `"PAY-142"` removed | `Done` |
| `tests/unit/test_story_24_2_triggers_dna_pg18.py`, `tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py`, `packages/ui/src/__tests__/story-24-2-five-tabs-and-triggers-modal.test.tsx`, `apps/web/src/__tests__/{story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx,vitestOntologyMockHandlers.ts,epics-14-15-process-studio-v2-and-declarative-packs.test.tsx,declarative-packs-and-durable-wizards-f5.test.tsx,i18n-and-shell.test.tsx,setup/*}`, `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` | `AD-17` 5-layer suite: `1,000` triggers/ms, `"default-ws"` static audit, Vitest handlers `dna-mechanisms`/`trigger_key 409`/`ontology-rag/state`/`audit-doc-vs-code`, `RouterProvider` & PG18 `testcontainers` tests, and `17#3` E2E (`SOURCE_CODE` + `tripartite-audit-form` + `reloadColdFromPg` + PG18 SQL) | `Done` |

### 3.2 `AD-17` (5 Layers) & GitNexus Verification Summary
- **Layer 1a (Python Unit & Audits):**
  - `tests/unit/test_story_24_2_triggers_dna_pg18.py` + related suites (`test_story_7_2_triggers_and_self_trigger_guard.py`, `test_story_7_2_triggers_coverage.py`, `test_epic_11_story_11_2_dna_starlark_and_glossary.py`, `test_story_22_2_waivers_and_root_invitations.py`): **`28 passed in 29.65s`** (`1,000` same-ms trigger creations with `0` collisions, `409 TriggerDuplicateKeyError`, Starlark & 2-Pass glossary split, `strict_sql=True` fail-closed, static audit `0` runtime occurrences of `"default-ws"`/`"ws-claims-alpha"`/`"ws-[m]on-compte"` in prod, `record_alert_delivery_async` dedup, `sql_rag_writes` / `sql_tripartite_writes` helpers).
- **Layer 1b (React Vitest Components without `isJsdom`, real `RouterProvider`):**
  - `pnpm turbo run lint typecheck test`: **`9 successful, 9 total`** (`@orcia/web:test` **`57 passed (57)`, `225 passed (225)`**, `@orcia/ui:test` **`31` files**, `@orcia/api-client:test` **`3` files** — covering `story-24-2-five-tabs-and-triggers-modal.test.tsx`, `story-24-2-spaces-day0-dna-waivers-and-triggers.test.tsx`, and `i18n-and-shell.test.tsx`).
- **Layer 2 (`testcontainers` PG18 + Redis 7.4 Integration on Composition Root `create_app()` without overrides):**
  - `tests/integration/test_story_24_2_triggers_dna_waivers_postgres18.py`: **`2 passed in 58.81s`** (`alembic upgrade 20261120_2402 -> downgrade 20261120_2401 -> upgrade head`, sequential `LOG_SINK_ALERT` triggers + `409 ERR_TRIGGER_DUPLICATE_KEY`, `POST /api/v1/triggers/alerts` `trigger_webhook_deliveries`, Starlark DNA compilation/activation/evaluation `workspace_dna_mechanisms`, `workspace_exception_waivers`, `SOURCE_CODE` sync `AD-24.7` `COUNT(embedding) == 0`, `rag/index-db-ddl`, `tripartite/audit-doc-vs-code`, `evict-memory-caches`, direct PG18 `SELECT`, cold read on 2nd `create_app()` instance, and `09_reset_db_first_boot.py` purge).
  - Story 24.2 targeted combined coverage (`unit` `28 passed` + `integration PG18` `2 passed`, `coverage combine --fail-under=90`): **`90%`** (`574` stmts, `44` miss, `138` branches — `_dna_starlark_models.py` `100%`, `sql_state_queries.py` `100%`, `_dna_glossary_ops.py` `99%`, `dna_starlark_and_glossary_lifecycle.py` `99%`, `sql_dna_mechanisms.py` `94%`, `_dna_starlark_compiler.py` `93%`, `_triggers_lifecycle_ops.py` `93%`, `sql_tripartite_writes.py` `91%`, `sql_rag_writes.py` `90%`, `dna_and_glossary.py` `82%`, `_ontology_promotions_helpers.py` `47%` on Story 24.2 subset).
- **Layer 3 (Static, Contracts & Governance):**
  - `.venv/bin/ruff check .` (`All checks passed!`), `.venv/bin/ruff format --check .` (`1300 files already formatted`), `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker` (`Success: no issues found in 569 source files`), `.venv/bin/lint-imports` (`Contracts: 5 kept, 0 broken` across `612` files / `4406` dependencies), `.venv/bin/python scripts/export_openapi.py --check` (`0-diff`).
- **Layer 5 (Real Playwright E2E `--project=desktop-cockpit --retries=0`):**
  - `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-story-24-2 pnpm --filter @orcia/web exec playwright test e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts e2e/20-process-studio-v2-finops-and-log-sink.spec.ts --project=desktop-cockpit --retries=0`: **`5 passed (2.4m)` (`0 failed`)** — `17#1` (`21.0s`), `17#2` (`21.0s`), `17#3` (`25.0s`, `workspace_dna_mechanisms >= 1`, `workspace_exception_waivers`, `kb_documents >= 1`, `tripartite_trace_edges >= 1` & `reloadColdFromPg` survival), `20#1` (`25.1s`), `20#2` (`26.9s`, collision-free `LOG_SINK_ALERT` burst + dedup).
- **GitNexus:** `npx gitnexus analyze` (`40,432` nodes, `156,165` edges, `686` clusters, `1488` flows) & `gitnexus_detect_changes` (`repo: "/home/romain/Documents/Projects/ORCIA"`, `scope: "all"`) $\rightarrow$ `changed_count: 16`, `changed_files: 58`, `affected_count: 1488`, `risk_level: "critical"`.
