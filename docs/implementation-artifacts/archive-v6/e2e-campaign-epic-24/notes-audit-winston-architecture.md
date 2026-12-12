# 🏗️ Cross-Audit of Architecture, PostgreSQL 18 Truth & Direction C Boundaries — Epic 24 E2E Campaign (`24.7-winston`)

- **Auditor**: 🏗️ **Winston** (System Architect — `bmad-architect-worker`)
- **Date**: `2026-11-20`
- **Branch / Audited State**: `feat/epic-24-remediation-pg18-ux-and-cockpit` (base `303ba27` + `Story 24.7` reconciliations)
- **Executed Scope**: `--project=desktop-cockpit` (`1440×900`, `24` `.spec.ts` files, `--retries=0 --max-failures=0`, `env -u ORCIA_E2E_SEED_FIXTURES`, post-`pnpm db:reset`)
- **Applied References**:
  - [`ARCHITECTURE-SPINE.md`](../../planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md) (`AD-1`..`AD-24`)
  - [`sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md) (`ARCH24-01`..`ARCH24-12`, `REM24-01`..`REM24-12`, `USER24-BUG-1`..`6`)
  - [`bilan-execution-tests-e2e-epic-24.md`](./bilan-execution-tests-e2e-epic-24.md), [`playwright-results.json`](./playwright-results.json), [`manifest.jsonl`](./manifest.jsonl)
  - Stories `24.1`..`24.6` Tech Lead Reports ([`docs/implementation-artifacts/tech-lead-reports/`](../tech-lead-reports/README.md))
  - Visual counter-audit: [`notes-audit-sally-ux.md`](./notes-audit-sally-ux.md) (`61/61` PNGs inspected: `0 P0`, `0 P1`, `3 P2`, `4 P3`)

---

## 1. Executive Summary & PostgreSQL 18 Truth Figures

🏗️ The frozen Epic 24 campaign (`719,690.61 ms` = `11.99 min`, exit code `0`) confirms the eradication of all `8` Desktop failures/timeouts that triggered `Case B` in Epic 23 (`dd2d382`):

| Campaign Metric (`desktop-cockpit`) | Epic 22 (`a1bb059`) | Epic 23 (`dd2d382`) | Epic 24 (`Story 24.7`) | Delta vs. Epic 23 |
| --- | ---: | ---: | ---: | ---: |
| `.spec.ts` files `100%` Desktop PASS | `0 / 24` | `18 / 24` | **`24 / 24`** | **`+6` specs** |
| Planned scenarios | `55` | `55` | `55` | `0` |
| `passed` (`expected`) | `7` | `44` | **`52`** | **`+8`** |
| `failed` + `timedOut` (`unexpected`) | `46` (`46` + `0`) | `8` (`7` + `1`) | **`0`** (`0` + `0`) | **`-8`** |
| `skipped` (`mobile-only` `#14`, `#25`, `#27`) | `2` | `3` | `3` | `0` (`ACTION_ITEM-23.6`) |
| `flaky` | `0` | `0` | **`0`** | `0` |
| Pass rate (`passed / executed`) | `13.2%` | `84.6%` | **`100.0%` (`52 / 52`)** | **`+15.4 pts`** |
| PNG screenshots on disk (`< 450 KB`) | `55` | `58` | **`61`** (max `274,576 B`) | `+3` milestones (`0` > `450 KB`) |

### 1.1 Epic 24 Exit Gate Verdict (`Case A` without Epic 25)

In accordance with Section 7 of the [Epic 24 Master Plan](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md):
1. **`52 / 52` Desktop PASS (`0` failures, `0` timeouts, `0` retries, `0` flaky, `0` hidden fixtures)**: **MET ✅**.
2. **`0 P0 / 0 P1` in Sally's visual counter-audit** (`61/61` PNGs inspected: `0 P0`, `0 P1`, `3 P2`, `4 P3`): **MET ✅**.
3. **`ACTION_ITEM-23.6` (`CAP-042` Mobile Companion `390×844`)**: `3` `mobile-only` skips compliant with separately tracked deferral: **COMPLIANT ✅**.

**Formal Architectural Verdict:** **`Case A — Epic 24 closure authorized without Epic 25`**, subject to applying in Phase 3 of `Story 24.7` the trivial unit-test drift fix in `tests/unit/test_hybrid_rag_and_tripartite.py:305` (`"ws-claims-alpha"` $\rightarrow$ `"scope-global"`), followed by promoting `capabilities.yaml` (`64/65` `runtime`) and setting `epic-24: done`.

---

## 2. Verification of Architectural Evidence (`AD-1`..`AD-24`, `AD-19`, PG18 & Redis 7.4)

### 2.1 Direct Verification of the `12` Diagnostics `ARCH24-01..ARCH24-12`

| ID | Initial Epic 23 Diagnostic | Epic 24 Code & Artifact Verification (Direct Read) | E2E / PG18 Evidence | Status |
| --- | --- | --- | --- | :---: |
| **`ARCH24-01`** | Staged Jira Actions & MCP Server 100% RAM + router singletons (`jira_and_mcp.py`) | Alembic revision `20261120_2401` (`jira_staged_actions`, `mcp_governed_proposals`) in raw SQL + UUIDv7; `SqlJiraStagedActionsRepository` & `SqlMcpProposalsRepository` wired in `apps/api/src/orcia_api/dependencies/jira_and_mcp.py:17-54` with `strict_sql`; singletons removed from `routers/jira_and_mcp.py`; tables added to `_first_boot_reset_guards.py:58`. | `06 #15`, `19#2 #47` (`EXECUTED` survives `reloadColdFromPg`) + `test_story_24_1_jira_mcp_vsm_postgres18.py` | ✅ **Resolved** |
| **`ARCH24-02`** | `vsm_definitions_v2` never populated/read (YAML RAM) & `strict_sql=False` | `SqlVsmDefinitionsV2Store` + `load_vsm_definitions_from_pg18` (`_workflows_helpers.py:74-105`), idempotent seed, `get_vsm_v2_sql_store` in `dependencies/reflexive_execution.py:139-153`, `SqlWorkflowDefinitionsV2Store` (`sql_workflows_v2.py:42-46,136-139`) strict under PG18. *(Note `P3`: `get_workflow_v2_runs_store` L156-164 remains an in-memory inspection map, while durable runs reside in `reflexive_execution_sessions`).* | `20#1 #48` (`vsm_definitions_v2 >= 1` after `reloadClearingStorage`, `milestone-vsm-11-steps.png`) | ✅ **Resolved** |
| **`ARCH24-03`** | UUIDv7 `tid[:8]` collision (`65.5 s`) on `workflow_triggers` | `_triggers_lifecycle_ops.py:46-48` uses `entropy_suffix = tid.replace("-", "")[-12:]` (48 random UUIDv7 bits instead of 32 MSB timestamp bits) + `trigger-create-key-input` in `WorkflowTriggersModal`. | `20#2 #49` (`0` `409` errors in burst) + `test_story_24_2_triggers_dna_pg18.py` (`1,000` creations/ms) | ✅ **Resolved** |
| **`ARCH24-04`** | `void` waivers, `default-ws` fallback & Starlark DNA in RAM | Revision `20261120_2402` (`workspace_dna_mechanisms`); `SqlStarlarkMechanismRepository` injected in `dependencies/workspace_and_packs.py:62-84` (`strict_sql`); `WorkspaceDnaAndWaiversSection` strict `await` + unmounted at `0` workspaces; `WorkspaceFiveTabsPanels` switches all 5 tabs; `"default-ws"`, `"ws-claims-alpha"`, `"ws-[m]on-compte"` purged from app code (`rag_seeds.py:24` $\rightarrow$ `"scope-global"`). | `17#3 #40` (`workspace_dna_mechanisms >= 1`, `workspace_exception_waivers`, `kb_documents`, `tripartite_trace_edges`), `11 #21` (`0` `default-ws`) | ✅ **Resolved** |
| **`ARCH24-05`** | MCP bench: `audit_ledger` mismatch, optimistic `PASS` race & RAM | Revision `20261120_2403` (`mcp_exposed_agents`, `mcp_governed_pat_tokens` SHA-256 only, `ADMIN_CONNECTION_TEST` in `domain_events_outbox_event_type_check`); `SqlMcpExposureRepository` in `dependencies/workspace_and_packs.py:87-112`; optimistic `PASS` removed in `useCatalogRemoteTestBench.ts` (`await` HTTP `200`). | `18#5 #45` (`SELECT ... FROM audit_ledger WHERE event_type = 'ADMIN_CONNECTION_TEST'`) + `test_story_24_3_mcp_audit_and_redis_postgres18.py` | ✅ **Resolved** |
| **`ARCH24-06`** | E2E locators & helpers (`openCatalogOrAgentsPage`, `<option>`, captures) | Distinction `catalog-explorer-panel` (`/catalog`) vs. `agents-and-skills-manager-view` (`/agents`); `07-spaces` scoped to `main`; `ensureNonBlankPage` (`e2eCaptureFixture.ts:69-72`) waits for `auth-hydrating-loader` hidden; `3` new milestones `< 450 KB`. | `18#1 #41` (`10.2 s` vs. `35 s` timeout), `07 #16` (`15.0 s`), `00 #3/#4`, `04 #12`, `61` PNGs | ✅ **Resolved** |
| **`ARCH24-07`** | Residual RAM pockets (`_speed2_cache`, `wfKey`, `PacksRegistryPage`) | `TwoSpeedFederatedSearchService` (`two_speed_search.py:181-199`) backed by Redis 7.4 (`_speed2_redis_cache.py`, `300 s` TTL, `(user_id, user_role, workspace_id, scope, route, locale)` key) and unit-cache bypass whenever `redis_client is not None`; `PacksRegistryPage` on `/api/v1/packs/health`; real `wfKey` in `cockpit/index.tsx`. *(Note `P3`: `AgentsAndSkillsManagementService` L167-179 keeps a router sync `persist_*_to_postgres18` rather than an injected repository port with `strict_sql=True`, though PG18 persistence works in `08`.)* | `10 #20`, `18 #43`, `24-3` Redis integration `TTL <= 300s` | ✅ **Resolved** |
| **`ARCH24-08`** | CSS import order (`main.tsx:1-2`), Tailwind v4 overridden, contrasts, `100dvh`, `USER24-BUG-1,4A,4B,5` | `main.tsx:1-2` loads `tokens.css` before `virtual:orcia-tailwind.css`; `tokens*.css` split into `6` partials `< 280` L without unlayered `.flex-col`/`.grid-cols-1`; `tokens-dark.css:13` `#93C5FD` on `#1E293B` (`8.45:1`); `tokens-shell.css:22-32` (`height: 100dvh; overflow: hidden`); `AgentDetailAndSandboxModal` (`204` L) on `OrciaDialog`; `UserSettingsModalDialog` horizontal tabs; duplicate `Paramètres` removed; PAT secret reset. | `61/61` PNGs without `#EAF2FB`, `12 #24`, `13 #26`, `14 #30`, `08 #17`, `shell #52..55` | ✅ **Resolved** *(except `UX24-01` `P2`)* |
| **`ARCH24-09`** | Onboarding identity, Zone 4 `/inbox`, `/showcase`, `/organization`, Day 0, `USER24-BUG-2` | `first-admin` $\rightarrow$ `/profile` (`01 #5`); `platform_admin_display_name` & `visible_milestones` filtered (`14 #29`); dedicated `/inbox` Zone 4 (`04 #12`, `15 #34`); `/showcase` $\rightarrow$ `"help"` (`shellPresets.ts:113`); standalone `/organization` (`15 #33`); `ShellContainer.tsx` split (`378` $\rightarrow$ `269` L); `FirstBootAdminSetupModal` without `Fermer` button. | `01 #5`, `04 #12`, `14 #29`, `15 #33`, `15 #34`, `shell #53/#55` | ✅ **Resolved** *(except `UX24-02` `P2`)* |
| **`ARCH24-10`** | `⌘K` search unfiltered by `lang`, `❓` emoji, UI jargon, `USER24-BUG-3` | `sql_federated_search.py:51-154` filters `HELP_ARTICLE` on `:locale`; white `OrciaIcon` in `⌘K` (`10 #20`); `renderInlineMarkdownNodes` in `ContextualHelpSharedBlocks.tsx` (`USER24-BUG-3`); `<FormattedMarkdownContent />` + `safeDecodeUri` in `PermissionBrokerCard` (`16 #37`); 100% translation of enums/steps (`03`, `06`, `15 #34`, `16 #35`, `18 #41`, `18 #43`). | `10 #20`, `16 #37`, `18 #41`, `18 #43`, `21 #51` | ✅ **Resolved** *(except `UX24-03` `P2`, `UX24-04` `P3`)* |
| **`ARCH24-11`** | `1440×900` truncations & microcopy | `IamSecopsExceptionForm.tsx` split (`403` $\rightarrow$ `203` L, full `Plateforme entière (Global)`), full Studio & Workspaces placeholders, aligned `Journal d'Activité →`, `4 espaces` `/showcase`, `4 paliers cognitifs`, capitalized cassette. | `02 #7`, `07 #16`, `09 #18`, `12 #24`, `15 #32`, `16 #35`, `21 #51` | ✅ **Resolved** |
| **`ARCH24-12`** | `ACTION_ITEM-23.6` (`CAP-042`) governance & Epic 24 `Case A` gate | `52 / 52` Desktop PASS (`0` failures, `0` timeouts, `0` flaky), `3` `mobile-only` skips (`#14`, `#25`, `#27`) under `ACTION_ITEM-23.6`, counter-audit `0 P0 / 0 P1` ready for `64/65` `capabilities.yaml` promotion. | `playwright-results.json`, `manifest.jsonl`, `bilan-execution-tests-e2e-epic-24.md` | ✅ **Resolved** |

### 2.2 Static Invariants, Modular Monolith (`AD-19`) & PG18 Migrations

- **`import-linter` contracts (`pyproject.toml:103-179`)**: The `5` `AD-19` / `AD-20` contracts remain strictly defined and preserved (`api/worker -> connectors -> core`, acyclic intra-`orcia_core` hierarchy, zero frameworks/SDKs in `kernel/domain/ports`, `orcia_core` $\nrightarrow$ `orcia_connectors` isolation, `docling` excluded outside `worker.docling_indexer`), verified `5/5` (`0 broken`) across Stories `24.1..24.6` and the Phase 1 pass.
- **`TID251` rule & ASGI Event Loop (`pyproject.toml:194-200`)**: `httpx.Client`, `requests`, and `urllib.request` remain banned from ASGI routers/services; `ruff`, `mypy --strict`, `lint_spine.py` (`0` findings), and OpenAPI `0-diff` (`packages/api-client`) were maintained throughout remediation `24.1..24.6` and verified in Phase 1.
- **PG18 Schema Integrity & Day-0 Reset**: All `3` new Alembic revisions (`20261120_2401`, `20261120_2402`, `20261120_2403`) use raw SQL exclusively (`op.execute(sa.text(...))`), `UUIDv7` primary keys without plaintext secrets, reversible `downgrade()`, and every new mutable table (`jira_staged_actions`, `mcp_governed_proposals`, `workspace_dna_mechanisms`, `mcp_exposed_agents`, `mcp_governed_pat_tokens`) is registered in `ORDERED_MUTABLE_TABLES_TO_CLEAR` (`_first_boot_reset_guards.py:57-58`) — proven by the pre-campaign Day-0 reset (`cleared_tables=71, deleted_rows=272, remaining_users=0`).
- **Real `testcontainers` PG18 + Redis 7.4 Integration Proofs (Phase 1 & Stories `24.1..24.6`)**:
  - Full integration suite re-run in Phase 1: **`92 / 92` `testcontainers` integration tests PASS** and **`92.17%` combined coverage** (`>= 90%` required), confirming cold `create_app()` writes/readbacks without overrides across all `24.1..24.6` flows.
  - **Minor unit-test drift identified in Phase 1 (to fix before final Phase 3 closure)**: in [`tests/unit/test_hybrid_rag_and_tripartite.py:305`](../../../tests/unit/test_hybrid_rag_and_tripartite.py#L305), the test still sends `"workspace_id": "ws-claims-alpha"` to `POST /api/v1/ontology-rag/rag/search?fixture=true`, whereas the `"ws-claims-alpha"` purge delivered in `Story 24.2` inside [`packages/orcia-core/src/orcia_core/bootstrap/rag_seeds.py:24`](../../../packages/orcia-core/src/orcia_core/bootstrap/rag_seeds.py#L24) replaced the default value with `"scope-global"`. Updating `"ws-claims-alpha"` $\rightarrow$ `"scope-global"` in that unit test (without touching application code) is required in Phase 3 to close `24.7` with `100%` of the unit suite green.

---

## 3. Minor Architectural Observations (Non-Blocking)

1. **`AgentsAndSkillsManagementService` (`dependencies/workspace_and_packs.py:167-179`)** (`P3`): PG18 persistence goes through router helpers (`_sync_from_postgres18_if_enabled` in `routers/agents_and_skills.py:93-100`) rather than an injected repository port with `strict_sql=True`. Functional and verified by E2E `08`, but a good candidate for harmonization in a future hygiene batch.
2. **`get_workflow_v2_runs_store` (`dependencies/reflexive_execution.py:156-164`)** (`P3`): Retains an in-memory inspection table for `BoundedWorkflowRunState`, while durable reflexive executions properly rely on `SqlReflexiveSessionStore` (`reflexive_execution_sessions`).
3. **`PlatformSetupProvider` hydration on standalone `/showcase` route (`ShellContainer.tsx:82,127`)** (`P2` on UX side `UX24-02`): On a cold reload with cleared `localStorage`, the shell renders before `getAccostageStatus()` resolves, causing a transient `adminCreated = false` state while the call is in flight.

---

## 4. Final Architectural Decision (`Case A`)

**Winston Verdict:** **`Case A — Epic 24 closure authorized without Epic 25`**.
Final Phase 3 of `Story 24.7` is authorized to:
1. Fix the unit-test drift in `tests/unit/test_hybrid_rag_and_tripartite.py:305` (`"ws-claims-alpha"` $\rightarrow$ `"scope-global"`) and validate full execution of `pytest` (`>= 90%`), `lint-imports`, `ruff`, `mypy --strict`, `lint_spine.py`, OpenAPI `0-diff`, and `pnpm turbo run lint typecheck test`;
2. Promote the **`25` Desktop `failed_e2e` capabilities** to `verification: runtime` (`verified_at: "2026-11-20"`) in [`docs/product/capabilities.yaml`](../../product/capabilities.yaml) (`64 / 65` `runtime`, `CAP-042` unchanged under `ACTION_ITEM-23.6`);
3. Track the `3 P2` / `4 P3` UX/hygiene items in a bounded `action_items:` ticket (without Epic 25), complete the [`24.7` Tech Lead Report](../tech-lead-reports/24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24-tech-lead-report.md), close `24-7` and `epic-24: done` in `sprint-status.yaml`, then run `pnpm site:sync && pnpm site:check` and `npx gitnexus analyze`.
