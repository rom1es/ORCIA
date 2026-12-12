# 🏗️ Cross-Audit of Architecture, PostgreSQL 18 Truth & Direction C Boundaries — Epic 23 E2E Campaign (`23.7-winston`)

- **Auditor**: 🏗️ **Winston** (System Architect — `bmad-agent-architect`)
- **Date**: `2026-11-20`
- **Branch / Frozen Commit**: `feat/epic-23-remediation-pg18-sse-direction-c` (`dd2d382` post-`Story 23.6a` — zero application modifications)
- **Executed Scope**: `--project=desktop-cockpit` (`1440×900`, `24` `.spec.ts` files, `--retries=0 --max-failures=0 --timeout=35000`, `env -u ORCIA_E2E_SEED_FIXTURES`)
- **Applied References**:
  - [`ARCHITECTURE-SPINE.md`](../../planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md) & [`architecture.md`](../../planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md) (`AD-1`..`AD-24`)
  - [`sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md) (`Step 2a`, `23.6a`, exit criteria `23.7`/`23.8`)
  - [`bilan-execution-tests-e2e-epic-23.md`](./bilan-execution-tests-e2e-epic-23.md) & [`playwright-results.json`](./playwright-results.json)
  - [`notes-audit-sally-ux.md`](./notes-audit-sally-ux.md) (`58/58` PNGs inspected, `UX23-01`..`UX23-17`)
  - Epic 22 continuity: [`notes-audit-winston-architecture.md` (Epic 22)](../e2e-campaign-epic-22/notes-audit-winston-architecture.md) & [`GEMINI.md`](../../../GEMINI.md)

---

## 1. Executive Summary & PostgreSQL 18 Truth Figures

🏗️ The Desktop campaign frozen at commit `dd2d382` (`771,175.85 ms`, i.e., `12.85 min`, exit code `1`) achieves a decisive structural leap over Epic 22 (`a1bb059`):

- **The systemic blocker from Epic 22 is 100% resolved**: `0` failures in `resetDay0()` (`RestrictViolationError` eliminated) and `0` `HTTP 401` failures on `00-stack-smoke` (`#3`, `#4`) or `02-assistant` (`#7`). Out of `55` planned Desktop scenarios, **`44` are `passed`** (`18 / 24` specs 100% green), **`7` are `failed`**, **`1` is `timedOut`**, **`3` are `skipped`** (`mobile-only`: `#14`, `#25`, `#27`), **`0` are `flaky`**, yielding an **`84.6%` (`44 / 52`)** pass rate vs. `13.2%` (`7 / 53`) on Desktop in Epic 22 (**`+37` PASS scenarios**).
- **The blind spot of specs `04`–`21` is finally opened**: real execution against PostgreSQL 18 + Redis 7.4 without `ORCIA_E2E_SEED_FIXTURES` now precisely exposes **`5` application/SQL/API defects** (`6` scenarios), **`2` E2E harness/selector defects**, and **`1` structural CSS Tailwind v4 × `tokens.css` fracture** simultaneously explaining several major visual defects flagged by Sally (`UX23-02`, `UX23-04`, `UX23-14`).

| Campaign Metric | Epic 22 (`desktop-cockpit`) | Epic 23 (`dd2d382`, `desktop-cockpit`) | Delta |
| --- | ---: | ---: | ---: |
| Planned scenarios | `55` | `55` | `0` |
| `passed` | `7` | **`44`** | **`+37`** |
| `failed` + `timedOut` | `46` (`46` + `0`) | **`8`** (`7` + `1`) | **`-38`** |
| `skipped` (`mobile-only`) | `2` | `3` | `+1` |
| `flaky` | `0` | `0` | `0` |
| Pass rate (`passed / executed`) | `13.2%` (`7 / 53`) | **`84.6%` (`44 / 52`)** | **`+71.4 pts`** |
| PNG screenshots on disk (`< 450 KB`) | `55` Desktop (`110` total) | **`58`** (`55` + `3` milestones, max `276,950 B`) | `0` > `450 KB` |

### 1.1 Exit Gate Verdict `23.7` / `23.8` (`Case B`)

Per the [Epic 23 Master Plan](../../planning-artifacts/sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md), the direct-exit target (`Case A`) requires **`52 / 52` Desktop PASS (`0` failures, `0` timeouts) and `0` `P0`/`P1` gaps** in the Sally × Winston synthesis. Because the frozen campaign exhibits **`8` failed/timed-out Desktop scenarios**, **`1 P0`** (`UX23-01`), and **`9 P1`** (`UX23-02`..`UX23-10`), the formal verdict is **`Case B`: opening a targeted Epic 24 (`REM24-01`..`REM24-12`) is mandatory** before final Desktop remediation closure.

---

## 2. Cross-Cutting Architectural Audit (`AD-1`..`AD-24`, `AD-19`, PG18 Truth, Security, SSE, Observability)

### 2.1 Compliance with Decisions `AD-1`..`AD-24`

| AD Group | Decisions Covered | Observed State (`dd2d382`) | Evidence & Residual Gaps Identified |
| --- | --- | :---: | --- |
| **SPA Foundation & Hexagonal Monolith** | `AD-1`, `AD-19`, `AD-20`, `AD-22` | ⚠️ **Partial** | `pyproject.toml:103-179` enforces `5` `import-linter` contracts (`orcia_api/orcia_worker -> orcia_connectors -> orcia_core`, acyclic internal hierarchy, zero SDKs in `kernel`/`domain`/`ports`, `orcia_connectors` isolation, `docling` exclusion). However, **4 lazy factories outside Composition Root** remain in `routers/jira_and_mcp.py:36-51` and `routers/_workflows_helpers.py:80-102`, and CSS import order (`main.tsx:1-2`) + unlayered duplicates in `tokens.css:256-305` break Tailwind v4 responsive classes in `@orcia/ui` (`ARCH24-08`). |
| **Durable Orchestration, Anchors & Locks** | `AD-2`, `AD-3`, `AD-4`, `AD-13` | ✅ **Validated** *(caveats `20#2`, RAM)* | `03`, `04`, `12-epic16`, and `19#1` pass on PostgreSQL 18 (`workflow_runs`, `step_executions`, `blackboard_snapshots`, `human_anchor_signatures`, `upstream_challenges`, `task_notifications`). Only `tid[:8]` generation on `workflow_triggers` causes a 409 collision (`ARCH24-03`). |
| **URI Federation, Staged Jira Actions & CAS** | `AD-5`, `AD-11`, `AD-18` | ❌ **`P0` Gap (`06 #15`, `19#2 #47`, `17#3`)** | `MultiProjectJiraStagedActionService` (`jira_actions.py:180-408`) keeps `_staged_by_id` and `_draft_artifacts_by_step` in RAM only (no PG18 table in `infra/scripts/maintenance/_first_boot_reset_guards.py:56-79`). `workspace_exception_waivers` waivers suffer from an unawaited `void` UI call (`17#3 #40`). |
| **Authentication, RBAC & Permission Broker** | `AD-6`, `AD-21` | ⚠️ **Partial** | `00`, `14`, `15`, `16` pass (fail-closed `ORCIA_ENV="e2e"`, Argon2id, `platform_auth_settings`, `role_permission_grants`, `READ_ONLY_OBSERVER` `403`, `SecretInput`/`SecretStatus`, `permission_broker_tickets`). However, `RemoteServiceTestBenchAndGovernedMcpService` (`remote_test_bench_and_mcp_exposure.py:114-115`) and `GovernedMcpServerService` keep MCP exposure in RAM (`ARCH24-05`), and `PermissionBrokerCard` exposes raw Markdown + jargon (`UX23-08`). |
| **4-Level Ontology, Starlark DNA & RAG** | `AD-7`, `AD-8`, `AD-9`, `AD-10`, `AD-24` | ⚠️ **Partial** | `16` and `17#1/#2` prove `rag_reindexing_jobs`, `workspace_llm_tier_mappings`, SSRF guard (`is_safe_llm_endpoint_url`), L4→L3 promotion (`ontology_promotion_proposals`), and tripartite graph (`tripartite_trace_edges`). However, `dna_starlark_and_glossary_service` (`workspace_and_packs.py:47-57`) lacks a PG18 repository (`ARCH24-04`), and `⌘K` federated search (`sql_federated_search.py:81-121`) forgets to filter `HELP_ARTICLE` by active language (`UX23-05` / `ARCH24-10`). |
| **FinOps, Audit Ledger, Studio, Help & Observability** | `AD-12`, `AD-14`, `AD-15`, `AD-16`, `AD-17`, `AD-23` | ⚠️ **Partial** | SSE streaming (`02`), append-only `audit_ledger` (`12-finops`, `15`), shared `httpx.AsyncClient` (`assistant_llm_bridge.py:71-81`), and JSON/OTel `stdout` are in place. Remaining gaps: total lack of PG18 persistence for `vsm_definitions_v2` (`ARCH24-02`), mismatch `ADMIN_CONNECTION_TEST` vs. `AdminConnectionTested` (`ARCH24-05`), and `ACTIVE_WORKSPACE_TURNS` in RAM (`assistant_llm_bridge.py:15`). |

### 2.2 PG18 vs. Residual RAM State Mapping (`apps/api/src/orcia_api/routers/e2e_test_hooks.py`)

Cross-auditing `infra/scripts/maintenance/_first_boot_reset_guards.py:56-79`, `apps/api/src/orcia_api/dependencies/`, and `e2e_test_hooks.py:19-80` establishes the exact boundary between genuinely PostgreSQL 18-persisted states and residual RAM pockets that evaporate upon API restart or `reloadColdFromPg`:

| Service / Inspected State | Location | Existing PG18 Table? | Actual Observed Persistence | Verdict |
| --- | --- | :---: | --- | :---: |
| `MultiProjectJiraStagedActionService` (`_staged_by_id`, `_draft_artifacts_by_step`) | `orcia_connectors/jira_actions.py:191-192` + `routers/jira_and_mcp.py:36-43` | **No** *(absent from PG18 schema)* | **100% RAM** (`evict-memory-caches` line 69) | **`P0` (`ARCH24-01`)** |
| `GovernedMcpServerService` | `routers/jira_and_mcp.py:46-51` | **No** | **100% RAM** (`evict-memory-caches` line 70) | **`P1` (`ARCH24-01`)** |
| `vsm_v2_store` (`ValueStreamMapSpec`) | `routers/_workflows_helpers.py:80-91` + `routers/workflows.py:78-94` | **Yes (`vsm_definitions_v2`)** | **100% YAML/RAM** (`evict-memory-caches` line 72 — `vsm_definitions_v2` table empty) | **`P0` (`ARCH24-02`)** |
| `workflow_v2_runs_store` | `routers/_workflows_helpers.py:94-102` | Yes (`workflow_runs` / `reflexive_execution_sessions`) | Lazy RAM factory in router helper | **`P1` (`ARCH24-02`)** |
| `SqlWorkflowDefinitionsV2Store` (`strict_sql`) | `workflows/_internal/sql_workflows_v2.py:100-103,129-130` | Yes (`workflow_definitions_v2`) | Defaults to `strict_sql=False` with `_memory_fallback`; `strict_sql=True` only when `session_maker` resolved (`reflexive_execution.py:124-131`) | **`P1` (`ARCH24-07`)** |
| `RemoteServiceTestBenchAndGovernedMcpService` (`_exposed_agents`, `_pat_tokens`) | `orchestration/remote_test_bench_and_mcp_exposure.py:114-115` + `workspace_and_packs.py:60-70` | Partial (`user_mcp_tokens` only) | **100% RAM** (no PG18 repo injected, evicted line 55; `useCatalogRemoteTestBench.ts:141-160` in `useState`) | **`P0` (`ARCH24-05`)** |
| `DnaStarlarkAndGlossaryLifecycleService` | `dependencies/workspace_and_packs.py:47-57` | Yes (`ontology_relations`, `workspace_exception_waivers`) | Service without injected PG18 repo (evicted line 54); UI keeps local `fallbackMechanism` and `onSignAndActivate` (`WorkspaceDnaAndWaiversSection.tsx:171-235`) | **`P0` (`ARCH24-04`)** |
| `TwoSpeedFederatedSearchService._speed2_cache` | `rag/two_speed_search.py:181` + `portal_and_assistant.py:87-95` | No (should be Redis `300s`) | Speed-2 cache in per-worker Python `dict` RAM instead of Redis | **`P2` (`ARCH24-07`)** |
| `ACTIVE_WORKSPACE_TURNS` (assistant streaming) | `routers/assistant_background_turns.py:15` + `assistant_llm_bridge.py:15` | No | In-flight turn state in per-worker RAM (acceptable single-worker, fragile multi-worker) | **`P2` (`ARCH24-12`)** |
| `AssistantFourLevelGovernanceService`, `AssistantThreeSpeedRouterService`, `AssistantCitationAndV5GuardService` | `dependencies/portal_and_assistant.py:136-173` | Partial | Overrides/rules without direct PG18 injection | **`P2` (`ARCH24-07`)** |

### 2.3 Security, RBAC, SSE Streaming & Observability

- **SSRF & Async Transport (`AD-1`, `AD-24`)**: `assistant_llm_bridge.py:71-81` and `assistant_llm_providers.py:45,73-94` properly use `request.app.state.http_client` (shared `httpx.AsyncClient`) and enforce `is_safe_llm_endpoint_url` (blocking `169.254.169.254`, link-local, multicast, and cloud metadata while allowing `.local`/`.internal`), with zero blocking HTTP calls on the event loop (`ruff` `TID251` active in `pyproject.toml:197-200`).
- **RBAC & Fail-Closed (`AD-6`, `AD-21`)**: Specs `14`, `15`, and `16` prove `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection, scoped delegation, write-only secret masking (`SecretField`), and SSE stream authentication. Conversely, the lack of role filtering on onboarding milestone display (`UX23-07`) and the `/organization` breadcrumb pointing to hidden `Configuration` (`UX23-09`) degrade UI-side RBAC clarity.
- **Minor contract anti-patterns & fallbacks**: `cockpit/index.tsx:113` hardcodes `workflow_uri: "orcia://workflows/claims-engineering-delivery"` without respecting `wfKey`; `portal_and_help.py:79,94` and `two_speed_search.py:192` still default to `"ws-claims-alpha"`; `workspace_governance.py:129` and `WorkspaceDnaAndWaiversSection.tsx:45` use `"default-ws"`; `PacksRegistryPage.tsx:35,53-57` uses `"ws-[m]on-compte"` and a hardcoded MCP diagnostic.

---

## 3. Exact Root-Cause Cards for the `8` Desktop E2E Failures (`dd2d382`)

### Failures #1 & #6 (`06 #15` and `19#2 #47`) — Post-F5 Disappearance of the Staged Jira Action `EXECUTED` Status on `/gates` (`P0`)

- **Scenarios & Screenshots**:
  - `#15` (`06-gates-review-and-anti-rubber-stamping.spec.ts:145`, `19,552 ms`) — [`failed.png`](screenshots/06-gates-review-and-anti-rubber-stamping/desktop-cockpit--inspection-du-bloc-4-approbation-par-decoupage-garde-fou-15-s-action-jira-et-survie-f5--failed.png)
  - `#47` (`19-orchestration-whatif-replay-and-gates.spec.ts:191`, `21,557 ms`) — [`failed.png`](screenshots/19-orchestration-whatif-replay-and-gates/desktop-cockpit--validation-deterministe-sandbox-validation-agentique-orthogonale-revue-humaine-par-decou--failed.png)
- **Observed Playwright Error**: `getByTestId('gates-staged-jira-status-badge')` (`Expected: "EXECUTED"`) missing from the DOM after `reloadColdFromPg` / `reloadClearingStorage` (`timeout 5000ms`), whereas `gates-human-evaluation-status-badge` reappears as `PASS`.
- **Exact Causal Chain (Code + PG18)**:
  1. `MultiProjectJiraStagedActionService` (`packages/orcia-connectors/src/orcia_connectors/jira_actions.py:191-192,331-354,406`) stores `_staged_by_id: dict[str, StagedJiraActionItem]` and `_draft_artifacts_by_step: dict[str, dict[str, Any]]` **strictly in RAM**; no PG18 table exists in `infra/scripts/maintenance/_first_boot_reset_guards.py:56-79`.
  2. `apps/api/src/orcia_api/routers/jira_and_mcp.py:36-43` lazily instantiates this service on `request.app.state.jira_staged_action_service` via `_get_jira_service`, outside the Composition Root.
  3. On cold F5 (`reloadColdFromPg`), `POST /api/v1/_e2e/evict-memory-caches` (`apps/api/src/orcia_api/routers/e2e_test_hooks.py:69`) clears `jira_staged_action_service`.
  4. On `/gates` mount, `GatesAdaptiveHumanReviewSection.tsx:44-49,294-311` receives `gate_evaluations` from PG18 (hence `Point de contrôle : Validé` + `Section 1 Approuvé` visible in both PNGs), but `GET /api/v1/jira/actions/staged` returns `actions: []`, leaving `stagedJira = null` and completely unmounting `gates-staged-jira-status-badge` (`UX23-01`).
- **Remediation (`REM24-01`)**: Alembic migration creating `jira_staged_actions` + SQL repository `SqlJiraStagedActionsRepository` wired at the Composition Root + removal of lazy `_get_jira_service`.

---

### Failure #2 (`07 #16`) — Ambiguous Playwright Selector Capturing Hidden Sidebar `<select>` `<option>` (`P3`)

- **Scenario & Screenshot**: `#16` (`07-spaces-org-and-workspace-persistence.spec.ts:42`, `32,440 ms`) — [`failed.png`](screenshots/07-spaces-org-and-workspace-persistence/desktop-cockpit--bu-equipe-espace-crees-par-l-ui-sont-persistes-cote-api-et-survivent-a-un-f5--failed.png)
- **Observed Playwright Error**: `locator resolved to <option value="01a1f7a5-9ace-72e8-817d-6a0e28e5a900">📦 Espace E2E Comptabilité</option> - unexpected value "hidden"` (`timeout 20000ms`).
- **Exact Causal Chain**: In screenshot `#16`, the `Espace E2E Comptabilité` card (`Équipe de facturation : Equipe E2E`, `Phase : Construction`) is **fully persisted and displayed in `<main>`** (`org_units` and `workspaces` green in PG18). However, `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts:42` runs `page.getByText("Espace E2E Comptabilité").first()`, which first matches the `<option>` inside `<select data-testid="sidebar-workspace-selector">` (`FourZoneSidebarRail.tsx:167-190`), considered `hidden` by Playwright.
- **Remediation (`REM24-11`)**: Scope the assertion to `page.getByRole("main")` or the workspace card `data-testid`.

---

### Failure #3 (`17#3 #40`) — `workspace_exception_waivers` Waiver at `0` Rows After F5 (`P0`)

- **Scenario & Screenshot**: `#40` (`17-workspace-sources-codegraph-dna-and-ontology.spec.ts:200`, `14,958 ms`) — [`failed.png`](screenshots/17-workspace-sources-codegraph-dna-and-ontology/desktop-cockpit--chaine-adn-starlark-derogations-d-espace-et-graphe-tripartite-rag-persistent-en-base-apr--failed.png)
- **Observed Playwright Error**: `expectDbRowExists` on `SELECT waiver_id::text ... FROM workspace_exception_waivers WHERE workspace_id = :ws_id` returns `Expected >= 1, Received: 0` after clicking `[data-testid^="register-waiver-btn-"]` and `reloadColdFromPg(page)`.
- **Exact Causal Chain (Code + PG18)**:
  1. The `workspace_exception_waivers` table and its SQL repository (`sql_workspace_waivers.py`) exist in PG18, and `WorkspaceFiveTabsAndExternalRebaseView.tsx:180-188,213-226` emits `onRegisterWaiver(...)` on `register-waiver-btn-*` click.
  2. However, `apps/web/src/features/workspaces/WorkspaceDnaAndWaiversSection.tsx:96` executes an **unawaited fire-and-forget** call: `void client.registerWorkspaceExceptionWaiver(...)`!
  3. Moreover, `WorkspaceDnaAndWaiversSection.tsx:45` computes `targetWorkspace?.slug ?? targetWorkspace?.workspaceId ?? "default-ws"` (`UX23-06`), `L171-195` injects an optimistic `fallbackMechanism` before `compileDnaStarlark`, `L224-235` (`onSignAndActivate`) only mutates React state without persisting to PG18, and `dependencies/workspace_and_packs.py:47-57` instantiates `dna_starlark_and_glossary_service` without a PG18 repository (evicted in `e2e_test_hooks.py:54`).
  4. The test immediately proceeds to `reloadColdFromPg`, aborting or preceding SQL insertion into `workspace_exception_waivers`.
- **Remediation (`REM24-04`)**: Strict `await` on `registerWorkspaceExceptionWaiver` with visible server feedback before reset/navigation, removal of `"default-ws"` and optimistic `fallbackMechanism`, and PG18 persistence of signed DNA mechanisms (`AD-7`).

---

### Failure #4 (`18#1 #41`) — `35,275 ms` Timeout of Helper `openCatalogOrAgentsPage(..., { route: "/catalog" })` (`P1`)

- **Scenario & Screenshot**: `#41` (`18-catalog-packs-wizards-and-mcp-bench.spec.ts:19`, `35,275 ms` `timedOut`) — [`timedOut.png`](screenshots/18-catalog-packs-wizards-and-mcp-bench/desktop-cockpit--explorateur-du-catalogue-federe-droits-granulaires-et-definitions-persistent-en-base-apr--timedOut.png)
- **Observed Playwright Error**: `Test timeout of 35000ms exceeded` while waiting for `getByTestId('agents-and-skills-manager-view')` (`timeout 30000ms`).
- **Exact Causal Chain**:
  1. In `apps/web/e2e/support/workspaceAndCatalogHelpers.ts:126-130`, `openCatalogOrAgentsPage` navigates to `options.route ?? "/catalog"`, then waits for `agents-and-skills-manager-view`.
  2. However, `apps/web/src/features/catalog/index.tsx:103-135` only mounts `<AgentsAndSkillsManagerView />` on `catalogMode === "agents"` (`/agents`), whereas `/catalog` (`catalogMode === "catalog"`) mounts `<CatalogExplorerPanel />`.
  3. The screenshot confirms `/catalog` rendered properly — and simultaneously reveals `UX23-08` in `packages/ui/src/shell/CatalogExplorerPanel.tsx:96,138-151`: the empty-state box renders a bare literal **`0`** (`visibleItems.length === 0`) under technical pills `depth=0 : ...` and `depth=1 : ...`.
- **Remediation (`REM24-11` + `REM24-09`)**: Fix `openCatalogOrAgentsPage` to wait for `catalog-explorer-panel` on `/catalog` and `agents-and-skills-manager-view` on `/agents`; replace the bare `0` in `CatalogExplorerPanel.tsx:148` with a business empty-state sentence and purge `depth=0/1` and `(cache_hit=true, 0.4ms < 50ms)`.

---

### Failure #5 (`18#5 #45`) — MCP Test Bench Not Audited Under `ADMIN_CONNECTION_TEST`, Optimistic UI Race & RAM Silo (`P0`)

- **Scenario & Screenshot**: `#45` (`18-catalog-packs-wizards-and-mcp-bench.spec.ts:158`, `8,652 ms`) — [`failed.png`](screenshots/18-catalog-packs-wizards-and-mcp-bench/desktop-cockpit--banc-de-test-connecteur-distant-trace-audit-ledger-et-exposition-gouvernee-mcp-survivent--failed.png)
- **Observed Playwright Error**: `expectDbRowExists` on `SELECT id::text AS id, event_type FROM audit_ledger WHERE event_type = 'ADMIN_CONNECTION_TEST'` returns `Expected >= 1, Received: 0`.
- **Exact Causal Chain (Triple Frontend / API / Core Defect)**:
  1. **`audit_ledger` schema mismatch**: `apps/api/src/orcia_api/routers/mcp_and_test_bench.py:89-109` emits `AdminConnectionTested.create(...)` (`event_type = "AdminConnectionTested"`, `metadata.actor_type = "ADMIN_CONNECTION_TEST"`). `outbox_subscriber.py:139-145,191` therefore persists `event_type = 'AdminConnectionTested'` and `actor_type = 'ADMIN_CONNECTION_TEST'`, never `event_type = 'ADMIN_CONNECTION_TEST'`.
  2. **Optimistic UI race (`useCatalogRemoteTestBench.ts:44-139`)**: On `run-test-bench-btn` click, the hook **synchronously** populates a hardcoded `PASS` result in React (`L47-85`) and then fires an unawaited `void client.runRemoteServiceTestBench(...)` (`L93-138`), causing the test to query PostgreSQL before the API writes `audit_ledger`.
  3. **Lack of PG18 persistence for MCP exposure (`L141-160`)**: `handleActivateRemoteService` and `handleToggleMcp` only mutate local `useState` without calling the backend, and `RemoteServiceTestBenchAndGovernedMcpService` (`remote_test_bench_and_mcp_exposure.py:114-115`, `workspace_and_packs.py:60-70`) keeps `_exposed_agents` and `_pat_tokens` strictly in RAM (evicted at `e2e_test_hooks.py:55`), while exposing raw codes `1_NETWORK_TLS_ANTI_SSRF..4_HOT_DRY_RUN` + `PASS` (`UX23-08`).
- **Remediation (`REM24-05`)**: Remove the synchronous optimistic `PASS` (real `await` with banner confirmed after `200`), unify the `audit_ledger` contract (`event_type` / `actor_type`), persist MCP exposures & test-bench results in PG18, and translate the 4 steps into business French.

---

### Failure #7 (`20#1 #48`) — `vsm_definitions_v2` Table at `0` Rows (Value Stream Served from YAML/RAM Only) (`P0`)

- **Scenario & Screenshot**: `#48` (`20-process-studio-v2-finops-and-log-sink.spec.ts:88`, `21,315 ms`) — [`failed.png`](screenshots/20-process-studio-v2-finops-and-log-sink/desktop-cockpit--catalogue-agents-avec-pont-assistant-chaine-de-valeur-studio-cinq-blocs-tiroir-hitl-et-s--failed.png)
- **Observed Playwright Error**: `expectDbRowCount` on `SELECT COUNT(*)::int AS count FROM vsm_definitions_v2` returns `Expected >= 1, Received: 0`, whereas `workflow_definitions_v2` (line 83) is persisted in PG18.
- **Exact Causal Chain (Code + PG18)**: Although `vsm_definitions_v2` exists in the PG18 schema (`_first_boot_reset_guards.py:58`), `apps/api/src/orcia_api/routers/_workflows_helpers.py:80-91` (`get_vsm_store`) and `routers/workflows.py:78-94` (`GET /api/v1/vsm` and `/api/v1/vsm/{vsm_id}`) load `bundle.vsm_specs` exclusively from YAML into a RAM dictionary `request.app.state.vsm_v2_store` (evicted at `e2e_test_hooks.py:72`). No SQL store (`SqlVsmDefinitionsV2Store`) or PG18 seed populates `vsm_definitions_v2`. In parallel, `sql_workflows_v2.py:100-103,129-130` allows `strict_sql: bool = False` with silent `_memory_fallback`.
- **Remediation (`REM24-02`)**: Implement `SqlVsmDefinitionsV2Store` backed by `vsm_definitions_v2`, idempotently seed declarative-pack VSMs on bootstrap/pack-sync, wire `workflows.py` to the Composition Root (`dependencies/reflexive_execution.py`), and capture visual proof of VSM + HITL drawer (`UX23-17`).

---

### Failure #8 (`20#2 #49`) — `HTTP 409 ERR_TRIGGER_DUPLICATE_KEY` Conflict Caused by UUIDv7 `tid[:8]` on `workflow_triggers` (`P0`)

- **Scenario & Screenshot**: `#49` (`20-process-studio-v2-finops-and-log-sink.spec.ts:158`, `15,668 ms`) — [`failed.png`](screenshots/20-process-studio-v2-finops-and-log-sink/desktop-cockpit--contrat-d-autonomie-alerte-applicative-dedupliquee-arret-d-urgence-et-gouvernance-finops--failed.png)
- **Observed Playwright Error**: `POST /api/v1/workspaces/${ws.pgWorkspaceId}/workflows/wf-01-qualification-prd/triggers` returns **HTTP 409** instead of `201` (line 158) after creating an initial `LOG_SINK_ALERT` trigger via the UI modal (lines 135–140).
- **Exact Causal Chain (UUIDv7 Math + Code)**:
  1. `WorkflowTriggersModal.tsx:94-105` and `useWorkflowTriggers.ts:77-95` omit `trigger_key` in the `createWorkflowTrigger` payload.
  2. In `packages/orcia-core/src/orcia_core/orchestration/_triggers_lifecycle_ops.py:46-47`:
     ```python
     tid = new_uuid7_str()
     tkey = (cmd.trigger_key or "").strip() or f"trg-{cmd.trigger_type.lower()}-{tid[:8]}"
     ```
  3. In a UUIDv7 (`8-4-4-4-12` hex), the first `8` characters (`tid[:8]`) encode solely the **upper 32 bits of the 48-bit Unix millisecond timestamp** — a value that only changes every **$2^{16}\text{ ms} = 65,536\text{ ms} \approx 65.5\text{ s}$**!
  4. Creating two `LOG_SINK_ALERT` triggers without an explicit `trigger_key` within `< 65.5 s` (UI at lines 135–140, then API at line 146) generates **the exact same `tkey` string**, triggering `TriggerDuplicateKeyError` (`HTTP 409 ERR_TRIGGER_DUPLICATE_KEY`) in `sql_workflow_triggers.py:121-131` and `permissions/errors.py:313-316`.
- **Remediation (`REM24-03`)**: Generate the default key from the full UUIDv7 or its entropic bits (`tid` or `tid.replace("-", "")[-12:]`) and expose an optional `trigger_key` field in Studio.

---

## 4. Consolidated Architectural Diagnostics (`ARCH24-01`..`ARCH24-12`) & Bridge to `UX23-01`..`UX23-17`

The `8` E2E failures above and the `17` visual findings `UX23-*` in [`notes-audit-sally-ux.md`](./notes-audit-sally-ux.md) converge into **`12` distinct architectural diagnostics (`ARCH24-*`)**:

| Winston ID | Sev. | Domain / Architectural Fracture | Code Evidence & Mechanism | E2E Failures & `UX23-*` Explained |
| --- | :---: | --- | --- | --- |
| **`ARCH24-01`** | **`P0`** | Staged Jira Actions & MCP Server 100% RAM + router singletons | `jira_actions.py:191-192,331-354`, `routers/jira_and_mcp.py:36-51`, `e2e_test_hooks.py:69-70`, `GatesAdaptiveHumanReviewSection.tsx:44-49,294-311` | `06 #15`, `19#2 #47`, `UX23-01` |
| **`ARCH24-02`** | **`P0`** | `vsm_definitions_v2` never populated/read (YAML RAM only) | `routers/_workflows_helpers.py:80-102`, `routers/workflows.py:78-94`, `e2e_test_hooks.py:72`, `sql_workflows_v2.py:100-103` | `20#1 #48` |
| **`ARCH24-03`** | **`P0`** | UUIDv7 `tid[:8]` collision (`65.5 s` window) on `workflow_triggers` | `_triggers_lifecycle_ops.py:46-47`, `sql_workflow_triggers.py:121-131`, `permissions/errors.py:313-316`, `useWorkflowTriggers.ts:77-95` | `20#2 #49` |
| **`ARCH24-04`** | **`P0`** | `void` waivers, `default-ws` fallback & Starlark DNA in RAM | `WorkspaceDnaAndWaiversSection.tsx:45,96,171-235`, `workspaces/index.tsx:176-184`, `workspace_and_packs.py:47-57`, `workspace_governance.py:129` | `17#3 #40`, `UX23-06` |
| **`ARCH24-05`** | **`P0`** | MCP test bench: `audit_ledger` mismatch, optimistic `PASS` race & RAM | `mcp_and_test_bench.py:89-109`, `outbox_subscriber.py:139-145,191`, `useCatalogRemoteTestBench.ts:44-160`, `remote_test_bench_and_mcp_exposure.py:114-115` | `18#5 #45`, `UX23-08` (MCP steps) |
| **`ARCH24-06`** | **`P1`** | Misaligned E2E locators & helpers (`openCatalogOrAgentsPage`, `<option>`, captures) | `workspaceAndCatalogHelpers.ts:126-130`, `catalog/index.tsx:103-135`, `07-spaces...spec.ts:42`, splash captures `00`/`04` & `20#1` | `18#1 #41`, `07 #16`, `UX23-17` |
| **`ARCH24-07`** | **`P1`** | Residual RAM pockets, `strict_sql=False` & hardcoded URIs/WS | `_workflows_helpers.py:94-102`, `sql_workflows_v2.py:100-130`, `two_speed_search.py:181,192`, `portal_and_assistant.py:136-173`, `cockpit/index.tsx:113`, `portal_and_help.py:79,94`, `PacksRegistryPage.tsx:35,53-57` | Cross-cutting PG18 / `AD-19` / `AD-24` |
| **`ARCH24-08`** | **`P1`** | CSS import order (`main.tsx:1-2` + `tokens.css` overriding `md:`/`sm:`/`xl:`), dark contrast, `150ms` tab transition & `100vh` modal/shell | `main.tsx:1-2`, `viteTailwindV4Plugin.ts:62-123`, `tokens.css:184-191,262,293,548-577,752-755`, `UserSettingsModalDialog.tsx:197,219`, `FinopsKpiStrip.tsx:94`, `FinopsGovernanceDashboardView.tsx:163`, `AgentDetailAndSandboxModal.tsx:131-145`, `FourZoneDirectionCShell.tsx:185-193,254-257,282-293`, `FourZoneHelpAsideColumn.tsx:65-72` | `UX23-02`, `UX23-03`, `UX23-04`, `UX23-13`, `UX23-14` |
| **`ARCH24-09`** | **`P1`** | Onboarding identity (`authDisplayName` vs. `platformAdmin`), Zone 4 routing `/inbox`, Sidebar `/showcase`, `/organization` & Day 0 | `cockpit/index.tsx:204-213`, `platformSetupHydration.ts:195-204`, `bootstrap_accostage.py:97-98`, `_contextualHelpSections.ts:242`, `shellPresets.ts:80,89,103,110,256-260`, `FirstBootAdminSetupModal.tsx`, `FourZoneSidebarRail.tsx` | `UX23-07`, `UX23-09`, `UX23-15` |
| **`ARCH24-10`** | **`P1`** | `⌘K` search unfiltered by `lang`, red `❓` emoji, UI jargon, bare `0` & raw Markdown | `sql_federated_search.py:81-121`, `portal_and_help.py:72-124`, `TopHeaderSearchCommand.tsx`, `CatalogExplorerPanel.tsx:96,138-151`, `PermissionBrokerCard.tsx:77`, `ArbitrationTieBreakCard.tsx`, `PacksRegistryPage.tsx`, `docs/help/fr/` | `UX23-05`, `UX23-08`, `UX23-10`, `UX23-12` |
| **`ARCH24-11`** | **`P2`** | `1440×900` truncations, microcopy & `/finops` ergonomics (`Journal d'Activité →` & decimals) | `StudioCopilotSidebar`, `IamSecopsExceptionForm.tsx`, `apps/web/src/features/finops/index.tsx:344-353`, `FinopsKpiStrip.tsx:45-47`, `sql_finops_dashboard.py:68-94`, `apps/web/src/features/ontology/index.tsx` | `UX23-11`, `UX23-14` (FinOps), `UX23-16` |
| **`ARCH24-12`** | **`P2`** | `ACTION_ITEM-23.6` governance (`CAP-042` deferred out of Epic 23) & Epic 24 `Case B` gate | `sprint-status.yaml`, `sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md`, `bilan-execution-tests-e2e-epic-23.md` | `#14`, `#25`, `#27` (`mobile-only` skipped), `23.8` closure -> Epic 24 |

### 4.1 Deep Dive into the CSS Tailwind v4 × `tokens.css` Fracture (`ARCH24-08`)

Joint inspection of `apps/web/src/main.tsx:1-2`, `apps/web/viteTailwindV4Plugin.ts`, and `packages/ui/src/styles/tokens.css` **100%** explains why multiple responsive layouts written in `@orcia/ui` fail at `1440×900`:

1. `main.tsx:1-2` loads `virtual:orcia-tailwind.css` **before** `@orcia/ui/styles/tokens.css`.
2. `tokens.css:256-305` duplicates unlayered utilities (`.flex-col` line 262, `.grid-cols-1` line 293) **after** the compiled Tailwind stylesheet: due to equal specificity `(0,1,0)`, `.flex-col` overrides `md:flex-row` in `UserSettingsModalDialog.tsx:197` (`UX23-02`, creating the ~220 px vertical void) and `.grid-cols-1` overrides `sm:grid-cols-2 xl:grid-cols-4` in `FinopsKpiStrip.tsx:94` (`UX23-14`, stacking the 4 KPIs in 1 column).
3. On `/finops` (`12 #24`), `.orcia-ds-tab` (`tokens.css:559`) applies `transition: all 150ms ease;`: a screenshot taken immediately after `.click()` (`12-finops-and-audit-provenance.spec.ts:68-69`) captures the tab mid-interpolation between `#DBEAFE`/`#1E3A8A` and `#2563EB`/`#FFFFFF` (`UX23-04`). Simultaneously, `FinopsScopePills` (`FinopsGovernanceDashboardView.tsx:163`) applies the `.active` class instead of `[aria-selected="true"]`, and `[data-theme="dark"]` (`tokens.css:184,191,752-755`) pairs `#2563EB` on `#1E293B` (`2.86:1`).
4. On the Desktop shell (`FourZoneDirectionCShell.tsx:188-193,256`), `height: 100vh; overflow: hidden` clips Zone 1 and Zone 4 at `900 px` during `fullPage` captures up to `1563 px` (`UX23-13`).

---

## 5. `ACTION_ITEM-23.6` (`CAP-042`) Alignment & Epic 24 Topological Recommendation

1. **`ACTION_ITEM-23.6` / `CAP-042` (`Mobile Companion 390×844`)**: The `3` observed `skipped` scenarios (`#14` `05-mobile-companion`, `#25` `12-finops`, `#27` `13-epic-7`) comply with the frozen `--project=desktop-cockpit` scope. Capability `CAP-042` remains deferred outside Epic 23/24 under `ACTION_ITEM-23.6` as long as product prioritizes Desktop closure, unless explicitly re-included during sprint planning.
2. **Recommended Strict Ordering for Epic 24 (`Case B`)**:
   - **Wave 0 (PG18 Persistence & Blocking Contracts — Stories `24.1`–`24.3`)**: first resolve `ARCH24-01` (PG18 Staged Jira + MCP server), `ARCH24-02` (SQL `vsm_definitions_v2`), `ARCH24-03` (untruncated UUIDv7 `trigger_key`), `ARCH24-04` (`await` waivers + PG18 DNA + end of `default-ws`), `ARCH24-05` (MCP bench `audit_ledger` + end of optimistic `PASS`), and `ARCH24-07` (remove singletons outside Composition Root & enforce `strict_sql=True`).
   - **Wave 1 (CSS Foundation, Shell/Navigation, RGAA & Zero Jargon — Stories `24.4`–`24.6`)**: clean up Tailwind v4 vs. `tokens.css` CSS order (`UX23-02`, `UX23-04`, `UX23-13`, `UX23-14`), migrate `AgentDetailAndSandboxModal` to `OrciaDialog` (`UX23-03`), fix Onboarding identity/roles (`UX23-07`), align Breadcrumb/Zone 4 `/inbox`/`/showcase`/`/organization` (`UX23-09`, `UX23-15`), filter `⌘K` by language + `OrciaIcon` (`UX23-05`), purge 100% of UI jargon and fix truncations/microcopy (`UX23-08`, `UX23-10`, `UX23-11`, `UX23-12`, `UX23-16`).
   - **Wave 2 (E2E Reconciliation & Final Desktop Campaign — Story `24.7`)**: fix `openCatalogOrAgentsPage` (`#41`), scope `07 #16` to `<main>`, enrich milestone captures (`UX23-17`), then execute the final campaign **`52 / 52` Desktop PASS (`0` failures, `0` `P0`, `0` `P1`)** and promote `capabilities.yaml`.
