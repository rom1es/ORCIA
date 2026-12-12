# 2026-11-04 — Exhaustive Vertical Wiring & End-to-End Persistence Audit for Epics 1 to 7 (`UI ➔ SDK ➔ API ➔ SQL PostgreSQL 18 / Outbox / SeaweedFS / RAG`)

> **File Naming Convention (Mandatory — created BEFORE any code modification)**:
> - `docs/implementation-artifacts/tech-lead-reports/2026-11-04-audit-et-cablage-vertical-epics-1-a-7-tech-lead-report.md`

- **Date**: 2026-11-04
- **Story / Sprint Key**: `2026-11-04-audit-et-cablage-vertical-epics-1-a-7` (`Epics 1 to 7` / `Anti-Silo Governance`)
- **Author / Context**: Exhaustive vertical audit and end-to-end wiring (`apps/web` $\rightarrow$ `@orcia/api-client` $\rightarrow$ `apps/api` / `apps/worker` $\rightarrow$ `packages/orcia-core` $\rightarrow$ PostgreSQL 18 / Outbox / SeaweedFS S3 / Hybrid RAG) covering Stories `1.1` through `5.4` as well as the supervision and FinOps views (`Epics 1 to 7`, `AD-1` to `AD-19`, `FR-1` to `FR-33`).
- **Associated Commits**: `feat/epics-1-7-vertical-persistence-wiring`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Identified Issue**: During the successive implementations of Epics 1 to 7 (IAM/Catalog/Broker foundations, Ontology & Hybrid RAG, DBOS Durable Orchestration & Append-Only Blackboard, Tier 1/2/Agentic/Human Gates & Jira/MCP, Notifications/Leases & Control Center, FinOps Roll-Up), several real infrastructure adapters built in `Story 3.2b` and `Story 3.2c` under `packages/orcia-core/src/orcia_core/*/_internal/` remained **orphaned from FastAPI HTTP routers (`apps/api`) and workers (`apps/worker`)**, while several `@orcia/api-client` SDK methods and React views (`apps/web`) were not yet calling the corresponding backend routes.
- **Requirements of the 4 Anti-Silo Guardrails (`GEMINI.md`)**:
  1. **Zero Orphan SQL/S3/RAG/DBOS Adapters (GitNexus Gate)**: every class in `_internal/` (`SqlOrchestrationRepository`, `SqlDomainEventsOutboxRepository`, `DbosSqlAlchemyUnitOfWork`, `DbosDurableWorkflowEngine`, `SqlHybridRagRepository`, `SeaweedFsObjectStorageAdapter`, `LiteLLMAdapter`) must be cleanly re-exported by the public facade of its domain (`AD-19`) and have $\ge 1$ active caller in `apps/api` or `apps/worker`.
  2. **Vertical Integration Test `HTTP ➔ PostgreSQL 18` (`AD-17` Layer 2)**: FastAPI routes must actually persist to and read back from PostgreSQL 18 (`workflow_runs`, `step_executions`, `blackboard_snapshots`, `domain_events_outbox`, `kb_documents`, `kb_chunks`, `tripartite_trace_edges`) when `session_maker` / `dbos_uow` is attached to `app.state`.
  3. **SDK Coverage `@orcia/api-client` & `F5` Survival (`apps/web`)**: expose all typed client operations for Epics 1 to 7 in `@orcia/api-client` and wire the `/login` and `/finops` screens with `GET` hydration on mount and persistence surviving unmount/remount (`unmount()` + `render()`).
  4. **Strict compliance with `lint-imports` contracts (`AD-19`) and file size limit (`< 350–400` lines)**.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`, `repo: "ORCIA"`, `direction: "upstream"`) before changes**:
  - `SqlOrchestrationRepository` (`packages/orcia-core/src/orcia_core/orchestration/_internal/sql_repository.py`): `impactedCount = 2` (`orchestration/_internal/__init__.py`, `dbos_engine.py`) — **`0` callers in `apps/api` or `apps/worker`**.
  - `SqlDomainEventsOutboxRepository` (`packages/orcia-core/src/orcia_core/orchestration/_internal/outbox_repository.py`): `impactedCount = 3` (`orchestration/_internal/*`) — **`0` callers in `apps/api` or `apps/worker`**.
  - `DbosSqlAlchemyUnitOfWork` (`packages/orcia-core/src/orcia_core/orchestration/_internal/uow.py`): `impactedCount = 5` (`orchestration/_internal/*`) — **`0` callers in `apps/api` or `apps/worker`**.
  - `DbosDurableWorkflowEngine` (`packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_engine.py`): `impactedCount = 1` (`orchestration/_internal/__init__.py`) — **`0` callers in `apps/api` or `apps/worker`**.
  - `SqlHybridRagRepository` (`packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py`): `impactedCount = 1` (`rag/_internal/__init__.py`) — **`0` callers in `apps/api`**.
  - `SeaweedFsObjectStorageAdapter` (`packages/orcia-core/src/orcia_core/catalog/_internal/seaweedfs_adapter.py`): `impactedCount = 0` (`risk: UNKNOWN`) — **completely orphaned**.
  - `LiteLLMAdapter` (`packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py`): `impactedCount = 2` (`bootstrap/plugin_registry.py`, `bootstrap/__init__.py`) — **`0` callers in `apps/api`**.

- **Exhaustive Layer-by-Layer Audit Matrix (Epics 1 to 7)**:

| Epic / Story | Domain & Capability | UI (`apps/web`) | SDK (`@orcia/api-client`) | FastAPI Router (`apps/api/routers/`) | SQL / S3 / Outbox Persistence (`orcia_core`) | Pre-Fix Verdict & Action |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Epic 1 — Story 1.1** | Direction C Shell, i18n, Health `/api/v1/health` | `ShellContainer.tsx` | `getHealth()`, `getShellSummary()` | `health.py`, `shell.py` | PostgreSQL 18 probe (`SELECT 1`) | 🟢 Compliant |
| **Epic 1 — Story 1.2** | Bi-Mode Auth (`OIDC` + `Argon2id/TOTP`), `OrgUnit` Tree, Workspaces & 5-Permission Matrix | `routes/login.tsx` (local validation only), `/settings` IAM | `loginLocal()`, `loginOidc()` present in `authAndShell.ts` | `auth.py`, `org_and_workspaces.py` | `DualModeAuthenticationService`, `PermissionMatrixEvaluator` | 🟠 Wire `routes/login.tsx` to `loginLocal` / `loginOidc` from SDK |
| **Epic 1 — Story 1.3** | Multi-Source Federated Catalog, `SHA-256` CAS Cache, 4-Layer Merge & `run-lock.json` | `features/catalog/index.tsx` | `catalogAndPermissions.ts` (`getCatalogState`, `resolveFederatedUri`, `getCasObject`, `mergeFourLayers`) | `catalog.py` (in-memory only, `SeaweedFsObjectStorageAdapter` not called) | `SeaweedFsObjectStorageAdapter` **orphaned** (`impactedCount = 0`) | 🔴 Re-export `SeaweedFsObjectStorageAdapter` in `orcia_core.catalog` and wire it into `routers/catalog.py` (`resolve_federated_uri` + `get_cas_object`) |
| **Epic 1 — Story 1.4** | Passthrough/SP Execution & IAM Permission Broker | Permission Broker Dock | `catalogAndPermissions.ts` (`evaluatePermissionBrokerAccess`, `replayPermissionBrokerStep`) | `permission_broker.py` | `PermissionBrokerService` | 🟢 Compliant |
| **Epic 1 — Story 1.5** | Day-0 System Workflows, `ModelRouterService` & `LiteLLMAdapter` | `/settings`, `/wizards` | `bootstrapAndOnboarding.ts` | `bootstrap.py`, `dependencies/core_and_lifespan.py` | `LiteLLMAdapter` / `build_litellm_gateway_plugin` not resolved at API startup | 🟠 Wire `build_litellm_gateway_plugin` / `LiteLLMAdapter` into `dependencies/core_and_lifespan.py` |
| **Epic 2 — Stories 2.1 & 2.2** | 4-Layer Ontology, Per-Branch L4 Extraction & *What-If* Simulator | `features/ontology/index.tsx` | `ontology.ts` (`resolveOntology`, `extractOntologyL4`, `simulateOntologyImpact`, `promoteOntologyConcept`) | `ontology_and_rag.py` | `OntologyFourLayerGoalService` | 🟢 Compliant |
| **Epic 2 — Stories 2.3 & 2.4** | 3-Regime Indexing, Hybrid RAG `halfvec(1024)` + BM25 RRF & Tripartite Graph | `features/ontology/index.tsx` | `searchHybridRag`, `indexKnowledgeDocument`, `registerTripartiteEdge`, `recordGitPushFreshness` missing from unified domain client | `ontology_and_rag.py` (`SqlHybridRagRepository` not called by `/rag/search` or `/state`) | `SqlHybridRagRepository` **orphaned** (`impactedCount = 1`) | 🔴 Re-export `SqlHybridRagRepository` in `orcia_core.rag`, wire it into `routers/ontology_and_rag.py`, and expose methods in `@orcia/api-client` |
| **Epic 3 — Stories 3.1, 3.2, 3.2b, 3.2c** | Workflow-as-Code, DBOS Durable Engine, Append-Only Blackboard & Transactional Outbox | `features/cockpit/index.tsx` | Orchestration and blackboard methods missing from domain clients | `orchestration.py`, `blackboard_and_engine.py` (in-memory only, `SqlOrchestrationRepository` & `SqlDomainEventsOutboxRepository` not called) | `SqlOrchestrationRepository`, `SqlDomainEventsOutboxRepository`, `DbosSqlAlchemyUnitOfWork`, `DbosDurableWorkflowEngine` **orphaned** | 🔴 Re-export in `orcia_core.orchestration`, wire into `routers/orchestration.py`, `blackboard_and_engine.py`, `challenge_and_replay.py`, and `apps/worker` (`outbox_relay.py`, `dbos_workflow_runner.py`) |
| **Epic 3 — Stories 3.3, 3.4, 3.5** | 5-Node DAG Assistant, Human Anchors (`#6D28D9`), Tie-Break Arbitration & Upstream Challenge / Replay Step $N$ | `features/inbox/index.tsx`, `features/cockpit/index.tsx` | Methods `signHumanAnchor`, `requestHumanArbitration`, `resolveHumanArbitration`, `previewUpstreamChallenge`, `submitUpstreamChallenge`, `replayWorkflowFromStep` to expose | `blackboard_and_engine.py`, `challenge_and_replay.py`, `assistant.py` | Outbox events `HumanArbitrationRequested`, `StepCompleted`, `ArtifactProduced` to persist in `domain_events_outbox` | 🔴 Wire SQL/Outbox persistence via `orchestration_sql_wiring.py` and expose all methods in `epics1To7Operations.ts` |
| **Epic 4 — Stories 4.1, 4.1a, 4.2, 4.3, 4.4** | Tier 1/2 Sandbox, 5-Lens Agentic Gates, Adaptive Human Gates & Staged Jira / MCP Actions | `features/gates/index.tsx`, `features/catalog/index.tsx` | Gate methods (`evaluateDeterministicGate`, `verifyTier2Tdd`, `evaluateAgenticGate`, `evaluateHumanGate`, `decideHumanGateChunk`, `finalizeHumanGate`, Jira/MCP) to expose | `gates.py`, `human_gates.py`, `jira_and_mcp.py` | `DeterministicGateService`, `AgenticGateService`, `AdaptiveHumanGateService`, `MultiProjectJiraStagedActionService` + Outbox `GateEvaluated` | 🟠 Expose all typed methods in `epics1To7Operations.ts` and relay `GateEvaluated` events to `SqlDomainEventsOutboxRepository` when SQL is active |
| **Epics 5, 6 & 7 — Stories 5.1 to 5.4 & FinOps** | Unified Inbox, Atomic Claim, Fencing Leases, Control Center `< 1s` & FinOps Roll-Up | `features/finops/index.tsx` (static by default, no API hydration or `F5` survival) | Methods `listInboxNotifications`, `claimTaskNotification`, `acquireResourceLeases`, `getControlCenterOverview`, `searchCommandPalette` to expose | `inbox_and_leases.py`, `control_center.py` | `UnifiedNotificationAndClaimService`, `ResourceLeaseService`, `ControlCenterAndRunSupervisionService` | 🔴 Expose methods in `epics1To7Operations.ts` and wire `features/finops/index.tsx` to `@orcia/api-client` with `F5` reload survival |

- **Refactoring Opportunities & Line Count Control (`< 350–400` lines)**:
  - `apps/api/src/orcia_api/routers/blackboard_and_engine.py` currently has **446 lines** (exceeding the 400-line threshold). We will extract serialization and SQL/Outbox synchronization logic into a dedicated module `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py`, bringing `blackboard_and_engine.py` under **340 lines** while sharing the transactional bridge `FastAPI ➔ SqlOrchestrationRepository / SqlDomainEventsOutboxRepository / DbosDurableWorkflowEngine` across `orchestration.py`, `blackboard_and_engine.py`, and `challenge_and_replay.py`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No new Alembic revision is required: tables `workflow_runs` (`0010`), `step_executions` and `blackboard_snapshots` (`0011`), `domain_events_outbox` (`0012`), `kb_documents`, `kb_chunks`, `code_graph_edges` (`0008`), and `tripartite_trace_edges` (`0009`) already exist and are protected by their integrity constraints and PostgreSQL 18 triggers (`BEFORE UPDATE OR DELETE RAISE EXCEPTION` on `blackboard_snapshots` and `audit_ledger`).
- The `orchestration_sql_wiring.py` module ensures that prerequisite foreign keys (`organizations`, `org_units`, `workspaces`, `workflow_definitions`) exist (or are created idempotently with `ON CONFLICT DO NOTHING`) before invoking `SqlOrchestrationRepository.upsert_workflow_run`, `upsert_step_execution`, `append_snapshot`, and `SqlDomainEventsOutboxRepository.enqueue_event`.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- **Public re-exports compliant with `AD-19` (`lint-imports`)**:
  - `packages/orcia-core/src/orcia_core/catalog/__init__.py`: re-export `SeaweedFsObjectStorageAdapter`, `SeaweedFsS3HttpBackend`, `build_s3_sigv4_headers`.
  - `packages/orcia-core/src/orcia_core/rag/__init__.py`: re-export `SqlHybridRagRepository`.
  - `packages/orcia-core/src/orcia_core/orchestration/__init__.py`: re-export `DbosSqlAlchemyUnitOfWork`, `SqlOrchestrationRepository`, `SqlDomainEventsOutboxRepository`, `AsyncSubscriberCallback`, `DbosDurableWorkflowEngine`, `DurableWorkflowRunSummary`.
- **Workers (`apps/worker/src/orcia_worker/`)**:
  - `outbox_relay.py`: add async method `DramatiqOutboxRelay.relay_sql_pending_batch(uow: DbosSqlAlchemyUnitOfWork, batch_size: int = 50) -> int` which instantiates `SqlDomainEventsOutboxRepository(uow)` and invokes `claim_and_relay_pending_batch(batch_size=batch_size, subscriber_fn=self.event_bus.publish_idempotent_async)`.
  - `dbos_workflow_runner.py`: add `DbosWorkflowRunner.execute_durable_sql_workflow(uow: DbosSqlAlchemyUnitOfWork, ...)` which instantiates and delegates to `DbosDurableWorkflowEngine(uow)`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- **Composition Root & FastAPI Routers (`apps/api/src/orcia_api/`)**:
  - `dependencies/core_and_lifespan.py`: wire `build_litellm_gateway_plugin` / `LiteLLMAdapter` in `lifespan` and helper `get_optional_dbos_uow(request)` managing a shared `DbosSqlAlchemyUnitOfWork` or building one from `request.app.state.session_maker`.
  - `routers/catalog.py`: wire `SeaweedFsObjectStorageAdapter` into `resolve_federated_uri` (`put_cas_artifact` when the S3 adapter is attached to `request.app.state.seaweedfs_storage_adapter`) and `get_cas_object` (`get_cas_artifact` as CAS fallback/verification).
  - `routers/ontology_and_rag.py`: wire `SqlHybridRagRepository` into `search_hybrid_rag` (`search_hybrid_rrf` on PostgreSQL 18 `pgvector halfvec(1024)` + `ts_rank_cd`) and `get_ontology_and_rag_state` (`traverse_tripartite_neighborhood` on `tripartite_trace_edges`).
  - `routers/orchestration_sql_wiring.py` + `routers/orchestration.py`, `routers/blackboard_and_engine.py`, `routers/challenge_and_replay.py`: transactional synchronization to `SqlOrchestrationRepository` (`upsert_workflow_run`, `upsert_step_execution`, `append_snapshot`, `update_run_status`, `list_step_executions`, `list_snapshots`) and `SqlDomainEventsOutboxRepository` (`enqueue_event`, `list_events_by_run`), as well as `DbosDurableWorkflowEngine` on durable launch or replay.
- **TypeScript SDK (`packages/api-client/`)**:
  - Create `packages/api-client/src/domains/epics1To7Operations.ts` exposing typed methods covering all Epics 2 to 7 routes (RAG/Tripartite, Orchestration, Blackboard, Anchors/Arbitration, Challenge/Replay, Assistant, Deterministic/Tier-2/Agentic/Human Gates, Jira/MCP, Inbox/Leases, Control Center/FinOps).
  - Register `createEpics1To7OperationsDomainClient` in `packages/api-client/src/index.ts`.

### 2.4 User Interface & Experience (`apps/web/`)
- `apps/web/src/routes/login.tsx`: wire `onSubmitLocal` and `onTriggerOidc` to `apiClient.loginLocal(...)` and `apiClient.loginOidc(...)` via `@orcia/api-client`, with session token persistence for `F5` survival and deterministic offline fallback for unit tests.
- `apps/web/src/features/finops/index.tsx`: automatic hydration on mount via `apiClient.getControlCenterOverview(...)` and persistent synchronization so multi-run FinOps roll-up by scope (`GLOBAL | BU | TEAM | WORKSPACE`) renders and survives page reload (`F5`: `unmount()` + `render()`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created or Modified Files
| File | Type | Role & Responsibility |
|---|---|---|
| `packages/orcia-core/src/orcia_core/bootstrap/__init__.py` | Modified | Public re-export of `LiteLLMAdapter` and `build_litellm_gateway_plugin` (`AD-19`). |
| `packages/orcia-core/src/orcia_core/catalog/__init__.py` | Modified | Public re-export of `SeaweedFsObjectStorageAdapter`, `SeaweedFsS3HttpBackend`, `build_s3_sigv4_headers` (`AD-19`). |
| `packages/orcia-core/src/orcia_core/rag/__init__.py` | Modified | Public re-export of `SqlHybridRagRepository` (`AD-19`). |
| `packages/orcia-core/src/orcia_core/orchestration/__init__.py` | Modified | Public re-export of `DbosSqlAlchemyUnitOfWork`, `SqlOrchestrationRepository`, `SqlDomainEventsOutboxRepository`, `AsyncSubscriberCallback`, `DbosDurableWorkflowEngine`, `DurableWorkflowRunSummary` (`AD-19`). |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` | Modified | Wiring of `LiteLLMAdapter` and `build_litellm_gateway_plugin` in `_resolve_default_llm_gateway()` (`ORCIA_LLM_GATEWAY=litellm`). |
| `apps/api/src/orcia_api/routers/catalog.py` | Modified | Wiring of `SeaweedFsObjectStorageAdapter` (`put_bytes`, `get_bytes`) and `SeaweedFsS3HttpBackend` in `resolve_federated_uri` and `get_cas_object`. |
| `apps/api/src/orcia_api/routers/ontology_and_rag.py` | Modified | Wiring of `SqlHybridRagRepository` (`search_hybrid_rrf`, `traverse_tripartite_neighborhood`) in `search_hybrid_rag` and `get_ontology_and_rag_state`. |
| `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py` | Created | Transactional SQL/Outbox/DBOS bridge (`SqlOrchestrationRepository`, `SqlDomainEventsOutboxRepository`, `DbosSqlAlchemyUnitOfWork`, `DbosDurableWorkflowEngine`) and serializers extracted from `blackboard_and_engine.py`. |
| `apps/api/src/orcia_api/routers/orchestration.py` | Modified | Wiring of `sync_instantiated_run_to_sql` on `POST /api/v1/orchestration/runs/instantiate`. |
| `apps/api/src/orcia_api/routers/blackboard_and_engine.py` | Modified | Reduced from **446 to 316 lines** (`< 350` lines) and wired `read_sql_blackboard_if_available`, `sync_step_execution_and_snapshot_to_sql`, and `sync_arbitration_request_to_sql`. |
| `apps/api/src/orcia_api/routers/challenge_and_replay.py` | Modified | Wiring of `sync_replay_fork_to_sql` (`DbosDurableWorkflowEngine.persist_step_and_commit_snapshot`) on `POST /api/v1/orchestration/runs/replay`. |
| `apps/worker/src/orcia_worker/outbox_relay.py` | Modified | Added `DramatiqOutboxRelay.relay_sql_pending_batch` and `DbosOutboxRelay.relay_sql_pending_batch` consuming `SqlDomainEventsOutboxRepository.claim_and_relay_pending_batch` (`FOR UPDATE SKIP LOCKED`). |
| `apps/worker/src/orcia_worker/dbos_workflow_runner.py` | Modified | Added `execute_durable_sql_workflow` orchestrating `DbosDurableWorkflowEngine` and `SqlOrchestrationRepository`. |
| `packages/api-client/src/helpers.ts` | Modified | Extended `createRequestJson` to HTTP verbs `"GET" | "POST" | "PUT" | "PATCH" | "DELETE"`. |
| `packages/api-client/src/domains/epics1To7Operations.ts` | Created | 44 typed SDK methods covering all Epics 2 to 7 routes (`ontology-rag`, `orchestration`, `assistant`, `gates`, `jira-mcp`, `inbox`, `resource-leases`, `control-center`). |
| `packages/api-client/src/index.ts` | Modified | Registered `createEpics1To7OperationsDomainClient` in `createOrciaApiClient`. |
| `packages/api-client/src/__tests__/client.test.ts` | Modified | Added unit test covering the 44 Epics 2 to 7 operations. |
| `apps/web/src/routes/login.tsx` | Modified | Wired `@orcia/api-client` (`getMe`, `loginOidc`, `loginLocal`) and `localStorage` persistence for `F5` survival. |
| `apps/web/src/features/finops/index.tsx` | Modified | Hydration via `apiClient.getControlCenterOverview({ scopeType: "GLOBAL" })` and `localStorage` persistence for `F5` survival. |
| `tests/unit/test_epics_1_7_vertical_wiring.py` | Created | Unit tests verifying `AD-19` re-exports, `SeaweedFsObjectStorageAdapter` wiring on `/api/v1/catalog/resolve` & `/api/v1/cas/{sha256}`, and `LiteLLMAdapter`. |
| `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py` | Created | Vertical integration test `HTTP FastAPI ➔ PostgreSQL 18 (testcontainers pgvector:pg18)` validating run instantiation, step execution, Blackboard snapshots, SQL Outbox relay (`SKIP LOCKED`), hybrid RAG search `halfvec(1024)` + `ts_rank_cd` RRF, and recursive tripartite traversal. |

### 3.2 Quantitative Metrics & 5-Layer Test Validation (`AD-17`)
- **Python Static Quality**:
  - `.venv/bin/ruff check .`: **0 errors** (`All checks passed!`)
  - `.venv/bin/ruff format --check .`: **499 formatted files** (`0 diff`)
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: **0 errors** across **204 source files**
  - `.venv/bin/lint-imports`: **5 contracts kept, 0 broken** (`257 files, 1469 dependencies`)
  - `lint_spine.py`: `{"ok": true, "total_findings": 0}`
- **Layer 1 (`AD-17`) — Python & TypeScript Unit Tests**:
  - `tests/unit/test_epics_1_7_vertical_wiring.py`: **2 passed**
  - `pnpm turbo run lint typecheck test --force`: **9/9 tasks succeeded** (`@orcia/api-client`: **9 tests passed**, `@orcia/ui`: **13 files / 41 tests passed**, `@orcia/web`: **14 tests passed**).
- **Layer 2 (`AD-17`) — Vertical Integration Test `HTTP FastAPI ➔ PostgreSQL 18` (`testcontainers`)**:
  - `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py`: **1 passed** on real `pgvector/pgvector:pg18` container (27 Alembic migrations `0001` $\rightarrow$ `0027`, backfill scripts `00` $\rightarrow$ `06`, HTTP requests `/api/v1/orchestration/runs/instantiate`, `/anchors/sign`, `/steps/execute`, `/blackboard`, `/api/v1/ontology-rag/rag/search`, `/state` and direct `SELECT` verification on `workflow_runs`, `blackboard_snapshots`, and `domain_events_outbox` + `DramatiqOutboxRelay.relay_sql_pending_batch`).

### 3.3 Post-Implementation GitNexus Impact Summary (`npx gitnexus analyze`)
- Refreshed index: **15,340 nodes | 25,608 edges | 229 clusters | 964 flows**.
- **Proof of elimination of orphan SQL/S3/LLM adapters (`direction: "upstream"`, outside `tests/`)**:
  - `SqlOrchestrationRepository` (`upsert_workflow_run`, `upsert_step_execution`, `append_snapshot`, `list_snapshots`): called by `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py` and `apps/worker/src/orcia_worker/dbos_workflow_runner.py` (`impactedCount: 3` classes + active methods in `apps/api` and `apps/worker`).
  - `SqlDomainEventsOutboxRepository.claim_and_relay_pending_batch`: called by `DramatiqOutboxRelay.relay_sql_pending_batch` and `DbosOutboxRelay.relay_sql_pending_batch` in `apps/worker/src/orcia_worker/outbox_relay.py` (`impactedCount: 2`).
  - `DbosSqlAlchemyUnitOfWork`: `impactedCount: 6` (including `orcia_core.orchestration`, `orchestration_sql_wiring.py`, `outbox_relay.py`, `dbos_workflow_runner.py`).
  - `DbosDurableWorkflowEngine.persist_step_and_commit_snapshot`: called by `sync_replay_fork_to_sql` (`apps/api/src/orcia_api/routers/orchestration_sql_wiring.py`) and `execute_durable_sql_workflow` (`apps/worker/src/orcia_worker/dbos_workflow_runner.py`).
  - `SqlHybridRagRepository.search_hybrid_rrf` & `traverse_tripartite_neighborhood`: called by `search_hybrid_rag` and `get_ontology_and_rag_state` in `apps/api/src/orcia_api/routers/ontology_and_rag.py` (`impactedCount: 1` each in `Routers`).
  - `SeaweedFsObjectStorageAdapter` (`put_bytes`, `get_bytes`): called by `_get_optional_seaweedfs_adapter`, `resolve_federated_uri`, and `get_cas_object` in `apps/api/src/orcia_api/routers/catalog.py`.
  - `LiteLLMAdapter` & `build_litellm_gateway_plugin`: called by `_resolve_default_llm_gateway` in `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`.
- `gitnexus_detect_changes({scope: "all"})`: **18 modified files, 54 symbols touched**, `0` circular dependencies.
