---
title: "System Architecture Document — ORCIA (MVP)"
project: "ORCIA — Orchestration of Processes, Context, and Intelligent Agents"
author: "Winston (System Architect — BMAD)"
status: "final"
date: "2026-10-24"
spine_ref: "docs/architecture/ARCHITECTURE-SPINE.md"
prd_ref: "docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md"
ux_design_ref: "docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md"
ux_experience_ref: "docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md"
visual_blueprint_ref: "docs/planning-artifacts/visuals/orcia-blueprint.html"
---

# System Architecture Document — ORCIA (MVP)

## 1. Overview & Guiding Principles

**ORCIA** (*Orchestration of Processes, Context, and Intelligent Agents*) is a platform for executing complex AI-agent-assisted processes applying the **"Human-Led, Agent-Accelerated"** paradigm.

ORCIA's system architecture is designed to guarantee simultaneously:
1. **Human Cognitive Sovereignty**: Server-side strict enforcement of *Human Anchors* (`human_authored_required: true`), *Human Arbitration* on any ambiguity (`WAITING_FOR_HUMAN_ARBITRATION`), bimodal execution (interactive *Coaching* or *Fast-Path* with automatic conversion of `[ASSUMPTION]` markers into human arbitrations), the 4-block *Review Briefing*, and *Chunked Approval* (`AD-3`, `AD-11`, `AD-13`).
2. **Deterministic Reproducibility and Auditability**: Pure URI federation (`db://`, `git://`, `nexus://`, internal `orcia://` URIs, and native BMAD pack import) with 3-level declarative overrides (`Base → Workspace → User`), cryptographic pinning in `run-lock.json`, local *Content-Addressable* cache (`CAS SHA-256`), separation between step draft (`step_executions.draft_artifact_jsonb`), structured decision memory (`step_memlog_jsonb`), and immutable `JSONB` snapshots of the *Blackboard* (`blackboard_snapshots`) enabling targeted *Replay* without losing history, plus an append-only audit ledger (`AD-2`, `AD-5`, `AD-12`, `AD-14`).
3. **Epistemic and Semantic Rigor**: 4-level dynamic *Ontology* resolved in PostgreSQL (with isolation of L4 ephemeral terms by active snapshot lineage), hybrid RAG (`pgvector` + BM25) filtered by version fingerprint with `[STALE_WARNING]` staleness detection, and *Model Orthogonality* + *Evaluation Lens DAG* at *Agentic Gates* (`AD-7`, `AD-8`, `AD-10`).
4. **Real-Time Multi-User Responsiveness (`< 500ms`)**: *Unified Notifications Inbox* (personal and team), unified atomic locks per step execution (`lock:step:<step_execution_id>`) via Redis and Server-Sent Events (SSE), and strict separation between *Read-only Observer* (`READ_ONLY_OBSERVER`) and *Contributor* (`CONTRIBUTOR_ACTION_REQUIRED`) (`AD-4`).

---

## 2. Architectural Paradigm & C4 Topology

### 2.1. Hexagonal Modular Monolith in a Hybrid Monorepo (`AD-1`, `AD-19`)

To combine the ergonomic excellence of the modern React ecosystem with the native power of the Python AI/Data ecosystem, ORCIA relies on a **TypeScript + Python Hybrid Monorepo** governed by a **`uv 0.13.5`** workspace with **4 packages** (`packages/orcia-kernel`, `packages/orcia-core`, `apps/api`, `apps/worker`) and an acyclic dependency graph (`apps -> orchestration -> domains -> kernel`) enforced in CI by **`import-linter 2.3.0`**:

- **Pure SPA Frontend (`apps/web`)**: **Vite 6.3.5 + TanStack Router 1.120.4 (pure SPA served by `nginx:alpine`, React 19.1.0, TypeScript 5.9.3)** + **Tailwind CSS 4.3.0** + **shadcn/ui (Radix 1.1.2)** + **TanStack Query 5.69.0** + **Zustand 5.0.3** + **`@xyflow/react` 12.12.0**, organized by business feature (`apps/web/src/features/<domain>/` — `M11`). No Node.js/RSC/Middleware server is exposed in production: `apps/web` acts exclusively as a static rendering and typed routing bundle (`validateSearch` Zod + `QueryClient` loaders) consuming `apps/api`. Implements Direction C (*Executive Slate Sidebar* `#0F172A` with 7 RBAC modules + *Crisp Light Workspace* `#F8FAFC` + *Agent Assistant Dock*) on Desktop and the restricted Mobile companion.
- **Interface Contract (`packages/api-client`)**: Automatically generated from the **OpenAPI 3.1** schema exposed by `apps/api/src/orcia_api/schemas/` via `openapi-typescript` (`7.6.1`) and consumed with `openapi-fetch` (`0.13.4`). Zero manual DTO definitions are allowed on the frontend (`0-diff` gate in CI).
- **Synchronous & Real-Time Backend (`apps/api` — `uv` Package #3)**: **FastAPI 0.162.0 (Python 3.12.9, Pydantic 2.14.1, SQLAlchemy 2.1.6 + `asyncpg` 0.30.0, orjson 3.13.0)** with a single Composition Root (`lifespan` $\rightarrow$ `app.state` + `Depends()`, zero in-memory singletons instantiated on module import — `M5`), HTTP contracts in `orcia_api/schemas/` (`M4`), and a declarative `error_code -> HTTP RFC 9457` registry. Handles REST requests, OIDC/Local authentication, RBAC/ABAC enforcement, secure streaming access to CAS objects (`/api/v1/cas/<sha256>`), atomic presence locks, and the **Server-Sent Events (SSE)** stream `/api/v1/events/stream`, instrumented by **OpenTelemetry 1.31.0**.
- **Transactional Durable Orchestration, Outbox Relay & Async Workers (`apps/worker` — `uv` Package #4)**:
  - **DBOS Transact (`dbos 2.14.0`, MIT license)** natively backed by **PostgreSQL 18** (`@DBOS.workflow()`, `@DBOS.step()`, `DBOS.recv()`, `DBOS.sleep()`, `@DBOS.scheduled()`, `DBOS.fork_workflow()`, `SetWorkflowID`) for durable execution, multi-week human arbitration waits, transactional trigger deduplication, nested sub-workflows (`nesting_depth <= 3`), and deterministic *Replay* from step $N$.
  - **Dramatiq (`2.2.1`)** backed by **Redis 7.4.2** for heavy asynchronous offloading off the critical path (`Docling 2.142.1` in the `worker-indexing` role, bulk RAG indexing).
- **Pure Fundamental Kernel (`packages/orcia-kernel` — `uv` Package #1) & Encapsulated Business Domains (`packages/orcia-core` — `uv` Package #2)**:
  - `packages/orcia-kernel` contains UUIDv7 identifiers (`uuid-utils 1.1.0`), shared enums (`WorkflowExecutionRegime`, `WorkflowStepType`), the `OrciaDomainError` base class, the `DomainEvent` envelope, and cross-cutting `Protocol` ports (`BlackboardPort`, `LLMPort`, `ObjectStoragePort`, `SandboxPort`), with **zero external dependencies**.
  - `packages/orcia-core` groups the business domains (`orchestration`, `blackboard`, `catalog` with `entry_points` plugins, `ontology`, `rag`, `gates`, `permissions`, `audit_finops`, `bootstrap`). Each domain exposes only its public facade in `__init__.py`, declares its errors in `<domain>/errors.py`, and isolates its implementation in `_internal/`, under strict **`import-linter 2.3.0`** enforcement (`AD-19`).

### 2.2. Container C4 Diagram (5 Operational Roles — `AD-19`)

```mermaid
flowchart TB
    subgraph Clients["User Clients"]
        Desktop["Desktop Browser (Full 7-Module Cockpit)"]
        Mobile["Mobile Companion Browser (Triage, Briefing, Arbitration)"]
    end

    subgraph Monorepo["ORCIA Platform (Hybrid Monorepo — uv 4 packages + pnpm)"]
        Web["apps/web\nVite 6.3 + TanStack Router 1.120 SPA + React 19.1 + Tailwind 4.3"]
        API["apps/api (Role 1: api)\nFastAPI + lifespan/Depends + orcia_api/schemas + SSE + OTel\n(Python 3.12.9)"]
        WorkerOrch["apps/worker (Roles 2 & 4: worker-orchestration & trigger-dispatcher)\nDBOS Transact 2.14 (PG18 Durable Workflows) + Outbox Relay"]
        WorkerIdx["apps/worker (Role 3: worker-indexing)\nDramatiq 2.2 + Docling 2.142 + tree-sitter 0.24 (isolated CPU/RAM)"]
        Sandbox["infra/sandbox (Role 5: sandbox-runner — AD-9 & AD-19)\nMCP isolated process: Tier 1 Wasmtime-py 27.0 (< 5s / 256MB)\nTier 2 gVisor runsc / Rootless Podman (< 60s / 1024MB, --network=none)"]
    end

    subgraph DataStores["Unified Persistence Layer (Single public schema)"]
        PG[("PostgreSQL 18.0 + pgvector 0.8.7\nRelational + DBOS Checkpoints + Outbox + JSONB + Ontology CTE\n+ HNSW halfvec(1024) + BM25 tsvector GIN + Audit")]
        Redis[("Redis 7.4.2\nSET NX Locks (< 500ms)\n+ SSE Pub/Sub + Dramatiq Queues")]
        CAS[("S3 v4 Object Storage (ObjectStoragePort)\nSeaweedFS 3.85 (Apache-2.0) / Managed S3\nImmutable CAS Cache (cas/<sha256>)")]
    end

    subgraph External["Federated Systems & LLM Providers"]
        Git["git:// Repositories (GitLab / GitHub / BMAD Packs)"]
        Nexus["nexus:// Registries (Artifacts / Skills)"]
        ExtDB["db:// Databases (Schemas & Business Views)"]
        LLMs["LiteLLM 1.106.2 Gateway\n(Orthogonal Model Families A, B, C)"]
        IdP["OIDC / SSO Identity Provider"]
    end

    Desktop -->|HTTPS + SSE| Web
    Mobile -->|HTTPS + SSE| Web
    Web -->|OpenAPI 3.1 REST + SSE| API
    API -->|OIDC Auth| IdP
    API -->|SQLAlchemy Async + DBOS Client| PG
    API -->|Secure streaming /api/v1/cas/*| CAS
    API -->|SET NX Locks + Pub/Sub + Enqueue| Redis
    Redis -->|Dequeue Heavy Indexing Jobs| WorkerIdx
    PG <-->|DBOS Checkpoints & Outbox| WorkerOrch
    PG <-->|RAG Chunks & Vectors| WorkerIdx
    WorkerOrch -->|Publishes SSE events| Redis
    WorkerOrch -->|S3 v4 CAS Read/Write| CAS
    WorkerOrch -->|Local MCP / gRPC| Sandbox
    WorkerOrch -->|Federated Resolution (entry_points)| Git
    WorkerOrch -->|Federated Resolution (entry_points)| Nexus
    WorkerOrch -->|Federated Resolution (entry_points)| ExtDB
    WorkerOrch -->|Executor != Evaluator| LLMs
```

---

## 3. Detailed Design of the 8 Domains (`packages/orcia-core`)

### 3.1. Transactional Durable Orchestration Engine (`DBOS Transact`), JIT Hydration, Bimodal Execution & *Replay* (`orchestration` & `blackboard` — `AD-2`, `AD-3`, `AD-13`)

ORCIA rejects both the operational overhead of a dedicated external cluster (Temporal) and the fragility of a hand-rolled workflow engine built on top of Dramatiq, opting instead for **DBOS Transact (`dbos 2.18.0`, MIT license)** natively backed by **PostgreSQL 18**, complemented by **Dramatiq** for off-critical-path background jobs:

1. **Transactional Durable Execution on PostgreSQL 18 (`DBOS Transact`, `AD-2`)**:
   - Each *Workflow Run* runs as a durable `@DBOS.workflow()` workflow and each step as a logged `@DBOS.step()` transaction.
   - Human arbitration waits (`WAITING_FOR_HUMAN_ARBITRATION`), human anchor waits (`PENDING_HUMAN_ANCHOR`), or permission waits (`WAITING_FOR_PERMISSION`) use `DBOS.recv(topic, timeout_seconds)` without consuming an active thread or worker, even across several weeks.
   - Scheduled triggers use `@DBOS.scheduled()`, trigger idempotency relies on `SetWorkflowID("<trigger_id>:<idempotency_key>")`, and *Rewind / Replay* (`FR-16`) uses `DBOS.fork_workflow(workflow_id, start_step)` coupled with marking downstream `blackboard_snapshots` as `SUPERSEDED`.

2. **Per-Step *Just-In-Time* Hydration and *Step Memlog* (`AD-13`)**:
   - **Isolation against *Context Rot***: When executing step $k$, `JitStepHydrator` provides the *Executor Agent* with only the instruction contract of step $k$ and explicitly declared upstream artifacts (`orcia://...`), never the instructions for future steps $k+1 \dots N$.
   - **Deliverable / Decision Memory Separation (`step_memlog_jsonb`)**: Each step maintains an append-only structured log (rejected hypotheses, evaluated trade-offs, selected decisions) separate from the deliverable itself (`draft_artifact_jsonb`). This *Step Memlog* enables resuming an interrupted step without losing context and directly feeds generation of the **4-block Review Briefing** (`FR-4`).

3. **Bimodal Execution (*Coaching Path* vs. *Fast-Path / Background Task*) (`AD-13`, `UJ-10`)**:
   - Once the initial `human_authored_required: true` sections are signed (`PENDING_HUMAN_ANCHOR` $\rightarrow$ `READY_FOR_EXECUTION`), the contributor selects the execution mode:
     - **Coaching Mode (Interactive)**: The agent progresses in short passes and immediately pauses the step in `WAITING_FOR_HUMAN_ARBITRATION` (`DBOS.recv`) whenever an open decision ($\ge 2$ options) arises.
     - **Fast-Path / Background Task Mode (`BACKGROUND_AUDIT`)**: Ideal for heavy background audits (such as Arthur's Documentation vs. Codebase comparison in `UJ-10`). Durable DBOS steps chain without blocking on intermediate ambiguities: each unresolved choice or detected discrepancy is recorded in `step_memlog_jsonb` with a structured tag (`[ASSUMPTION]`, `[BUG_CODE_SUSPECTED]`, `[DOC_OBSOLETE_SUSPECTED]`). At the end of the *Run*, all such points are consolidated into the final report as units of **Chunked Approval** and **Human Arbitration (`FR-5`)**, and the user receives a real-time SSE notification (`< 500ms`) to decide.

4. **Immutable Snapshot Tree and Targeted *Replay* (`FR-6`, `AD-2`)**:
   - While a step is in progress, the draft lives in `step_executions.draft_artifact_jsonb`. Only on reaching `COMMITTED` is a new immutable `BlackboardSnapshot` sealed in `blackboard_snapshots`.
   - On a *Rewind* from Step 3 back to Step 1 followed by a *Replay* (`DBOS.fork_workflow`), snapshots `#101`, `#102`, `#103` transition to `SUPERSEDED` (preserved in full for the `FR-23` audit trail), and a new `ACTIVE` branch `#104 -> #105 -> #106` is created with diff calculation so intermediate steps only re-validate impacted sections.

```mermaid
stateDiagram-v2
    [*] --> PENDING_HUMAN_ANCHOR: Step has human_authored_required
    [*] --> READY_FOR_EXECUTION: No prior human anchor required
    PENDING_HUMAN_ANCHOR --> READY_FOR_EXECUTION: Human submits signed anchors (FR-2)
    READY_FOR_EXECUTION --> EXECUTING_AGENT: Worker claims job (Coaching or Fast-Path)
    EXECUTING_AGENT --> WAITING_FOR_HUMAN_ARBITRATION: Ambiguity >= 2 options or Fast-Path [ASSUMPTION] extracted (FR-3, AD-13)
    WAITING_FOR_HUMAN_ARBITRATION --> EXECUTING_AGENT: Human selects option in Tie-Break Matrix
    EXECUTING_AGENT --> WAITING_FOR_PERMISSION: 401/403 intercepted by Permission Broker (FR-27)
    WAITING_FOR_PERMISSION --> EXECUTING_AGENT: Permission granted + Replay Step clicked
    EXECUTING_AGENT --> PAUSED_BUDGET_EXCEEDED: Step or Run max_cost_usd reached (AD-12)
    PAUSED_BUDGET_EXCEEDED --> EXECUTING_AGENT: Budget override approved
    EXECUTING_AGENT --> EVALUATING_GATES: Draft saved in draft_artifact_jsonb + step_memlog_jsonb
    EVALUATING_GATES --> EXECUTING_AGENT: Gate rejected (retry <= max_agent_retries)
    EVALUATING_GATES --> PAUSED_MAX_RETRIES: Retries > max_agent_retries (AD-12)
    PAUSED_MAX_RETRIES --> EXECUTING_AGENT: Human guidance or manual edit
    EVALUATING_GATES --> WAITING_FOR_UPSTREAM_RESOLUTION: Upstream Challenge raised (FR-6)
    WAITING_FOR_UPSTREAM_RESOLUTION --> READY_FOR_EXECUTION: Tripartite arbitration + Rewind/Replay
    EVALUATING_GATES --> COMMITTED: All Gates PASS + Sealed in blackboard_snapshots
    COMMITTED --> [*]
```

---

### 3.2. Real-Time (`< 500ms`), Unified Inbox & Unified Presence Locks (`sse` & `inbox` — `AD-4`)

To support journey `UJ-4` (Nadia and her team managing multiple concurrent workflows), ORCIA implements a lightweight real-time architecture resilient to enterprise proxies:

1. **Unified Atomic Locking on `step_execution_id` (*Claim / Lock*)**:
   - The canonical lock key in Redis is `lock:step:{step_execution_id}`.
   - When a team member clicks **"Claim"** in the *Unified Notifications Inbox* (`POST /api/v1/tasks/{task_id}/claim`) or opens the step directly in the *Cockpit* (`POST /api/v1/runs/{run_id}/steps/{step_id}/claim`), FastAPI atomically executes `SET lock:step:{step_execution_id} {user_id} NX EX 900`, updates `claimed_by_user_id` in PostgreSQL, and immediately publishes the `task.claim.locked` event on Redis Pub/Sub (`channel:workspace:{ws_id}`).
   - All clients connected to the `/api/v1/events/stream` SSE stream receive the event in `< 100ms` (NFR budget `< 500ms`), updating the `🔒 In progress: Nadia K.` badge without a page reload.
   - The `RunAccessGuard` middleware checks ownership of `lock:step:{step_execution_id}` in $O(1)$ without an extra SQL join.

2. **Strict Separation `READ_ONLY_OBSERVER` vs. `CONTRIBUTOR_ACTION_REQUIRED` (`FR-8`)**:
   - The FastAPI `RunAccessGuard` middleware computes effective permissions `(user_id, run_id, step_execution_id)`.
   - If the mode is `READ_ONLY_OBSERVER`, any `POST/PUT/PATCH/DELETE` mutation call on the step or artifact is rejected with `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`, and the web UI disables editing and *Gate* controls while displaying the amber observer banner.

---

### 3.3. Federated Catalog, Connectors (`confluence://`, `jira://`), 3-Level Overrides, BMAD Adapter & *Permission Broker* (`catalog` & `permissions` — `AD-5`, `AD-6`, `AD-14`)

#### 3.3.1. External/Internal URI Resolution, Gate-Staged Jira Actions, Declarative Overrides & `run-lock.json` Pinning
ORCIA never duplicates third-party sources in its definition database: it acts as a **federated control plane**.
- **External Resources (`db://`, `git://`, `nexus://`, `confluence://`, `jira://`) & `ObjectStoragePort` (`AD-5`)**: At *Run* startup, `FederatedUriResolver` resolves the symbolic reference (e.g., `@v2.1.0`, the `page.version.number` revision of a Confluence page `confluence://<space_key>/<page_id>`, or the current state of a Jira issue/filter `jira://<project_key>/<issue_key>`) to its immutable revision, downloads the content, computes its `SHA-256` digest, and stores it via the hexagonal `ObjectStoragePort` (S3 v4 compatible, backed by default by **SeaweedFS 4.17 `Apache-2.0`** in dev/CI/on-prem and AWS S3 / GCS / Scaleway S3 in managed cloud, replacing MinIO AGPL-3.0 archived in 2026) under the immutable key `cas/<sha256>`.
- **Gate-Staged Jira Actions and Workflow Transitions (`AD-5`, `AD-6`)**: Executor agents can create issues (`create_issue`), update them (`update_issue`), comment (`add_comment`), and advance Jira workflows (`transition_issue` after querying `GET /rest/api/3/issue/{key}/transitions` to validate allowed transitions and required transition screen fields). To prevent hallucinated backlog pollution, these mutations are prepared as **Staged Actions** in `step_executions.draft_artifact_jsonb` (individually reviewable via *Chunked Approval* `FR-6`) and executed against Jira only once the step's *Gate* is approved (`AD-11`), recording the `run-lock.json` provenance link in the Jira issue. Conversely, **Jira Webhooks (`jira:issue_updated`)** can trigger a *Run* or wake a paused step (`UJ-3`).
- **3-Level Declarative Overrides (`AD-14`)**: Inspired by BMAD's `customize.toml`, any catalog workflow or agent is resolved by merging **`1. Base (Catalog URI) → 2. Workspace/Team Override → 3. User Profile Preferences`** without ever duplicating the base workflow.
- **Native BMAD Pack Adapter (`BmadSkillPackAdapter`, `AD-14`)**: ORCIA can directly import a BMAD skill directory (`SKILL.md` + `customize.toml` + `steps/*.md`) from `git://` or `nexus://` and execute it as a native ORCIA workflow equipped with *Gates*, *Ontology*, and *Blackboard*.
- **Bidirectional MCP Protocol — Client & Governed IDE Server (`/api/v1/mcp`, `FR-24`, `AD-6`)**: Beyond the MCP client allowing workers to invoke external MCP servers, ORCIA exposes a **governed MCP Server (`/api/v1/mcp`)** for IDEs (VS Code, Cursor, Claude Code, Antigravity). Developers and architects can query the *active Ontology (N1..N4)*, *Knowledge Base*, *Federated Catalog*, and *current Run Blackboard* from their editor in *Passthrough* mode, under *Permission Broker* control and with hardware blocking of any AI write to *Human Anchors* (`AD-3`).
- **Inter-Step Internal Resources (`orcia://`)**: When step $N$ consumes a deliverable produced by an upstream step $M < N$, it references it via the canonical URI `orcia://runs/{run_id}/steps/{step_key}/artifacts/{artifact_key}`, deterministically resolved from the `ACTIVE` branch of `blackboard_snapshots`.

#### 3.3.2. Resolution of `OQ-1` (Passthrough Authentication vs. Service Principal) and `OQ-2` (*Permission Broker*)

```mermaid
sequenceDiagram
    autonumber
    actor User as User (e.g., Yanis)
    participant Web as apps/web (Cockpit)
    participant API as apps/api (FastAPI + SSE)
    participant PG as PostgreSQL 18 (DBOS Transact)
    participant Worker as apps/worker (DBOS Step)
    participant Broker as PermissionBrokerService
    participant Git as External Repo (git://)
    participant CAS as S3 CAS Cache (SeaweedFS / S3)

    User->>Web: Launches Workflow Step 2
    Web->>API: POST /api/v1/runs/{id}/steps/{step}/execute
    API->>PG: Starts/Resumes @DBOS.workflow (with User Context)
    PG->>Worker: Executes @DBOS.step
    Worker->>Git: Resolves URI git://corp/sec-templates@v1 (Passthrough Mode)
    alt Access Granted (200 OK)
        Git-->>Worker: Resource payload
        Worker->>CAS: Immutable write cas/<sha256> + Updates run-lock.json
        Worker-->>API: Publishes SSE event (run.step.progress)
        API-->>Web: SSE run.step.progress (Agent Execution)
    else Access Denied (401/403 or Missing EXECUTE Right)
        Git-->>Worker: HTTP 403 Forbidden
        Worker->>Broker: intercept_access_denied(user, uri, error)
        Broker->>Broker: Matches URI pattern in Permissions KB (YAML/MD)
        Broker->>PG: Persists WAITING_FOR_PERMISSION (DBOS.recv) + Publishes run.step.paused
        API-->>Web: SSE run.step.paused (Permission Broker Card)
        Web-->>User: Displays: Required role, Approver, Pre-filled IAM link & "Replay Step" button
    end
```

---

### 3.4. 4-Level Dynamic Ontology, Impact Simulation (*What-If*) & Hybrid RAG (`ontology` & `rag` — `AD-7`, `AD-8`)

#### 3.4.1. 4-Level Relational-Graph Model and Impact Simulation (`ImpactSimulatorService`) in PostgreSQL 18
Concepts (`ontology_concepts`), typed relations (`ontology_relations`), and formal axioms (`ontology_axioms`) are stored in PostgreSQL with 4 visibility levels (`1_ENTERPRISE`, `2_DOMAIN`, `3_WORKSPACE`, `4_RUN_EPHEMERAL`).
- Resolving the active ontology of a *Run* uses an SQL CTE query taking priority order `4 -> 3 -> 2 -> 1`, filtering `4_RUN_EPHEMERAL` concepts to include only those belonging to the `ACTIVE` snapshot lineage of the current step (`introduced_in_snapshot_id`).
- During an **Upstream Challenge (`FR-7`)** or promotion/modification of an ontology concept (`FR-9`), `ImpactSimulatorService` runs a graph traversal (CTE over `ontology_relations` and `orcia://` dependencies in `blackboard_snapshots`) to display a **What-If Impact Preview** listing the exact impacted *Steps*, *Artifacts*, and *Workflows* before approval.

#### 3.4.2. Multi-Source Incremental Differentiated Indexing, Real `halfvec(1024)` Vectors (`EmbeddingPort`, `AD-24`) + Native PostgreSQL 18 Lexical Search (`tsvector` + `GIN` + `ts_rank_cd` + RRF `k=60`) & `[STALE_WARNING]` Alert (`FR-23`, `AD-8`, `AD-24`)
To guarantee `< 50ms` responses without duplicating the entire IT estate, without AGPL-3.0 dependencies, and without read-replica restrictions (ParadeDB `pg_search` is explicitly excluded for the MVP in favor of PostgreSQL 18's native engine), `packages/orcia-core/rag` applies **3 incremental indexing regimes** backed by the hexagonal real-embeddings port **`EmbeddingPort` (`AD-24`)** (zero SHA-256 hashing in production, strict dimension 1024). Vectors are stored as **`halfvec(1024)` (FP16)** in `pgvector 0.8.7` HNSW and fused via *Reciprocal Rank Fusion (`RRF`, `k=60`)* with PostgreSQL 18's native lexical index **`tsvector` + `GIN` index + weighted `ts_rank_cd` (`A`: title/ID/Jira key/AST symbol, `B`: contextual header, `C`: body, `D`: metadata)** complemented by `pg_trgm`:
1. **Reference Documentation, Multi-Space Confluence & Multi-Project Jira (`1..N confluence://`, `1..N jira://`, Markdown, PDF, OpenAPI via `Docling`)**: Selective Confluence ingestion across each dedicated space in the *Workspace* governed by `space_key`, root page, and labels (`orcia-kb`, excluding `draft`/`archived` pages), and **hybrid indexing across each Jira project in the *Workspace*** (only durable-knowledge issues — *Epics, User Stories, Resolved Bugs with Root Cause, Post-mortems* filtered via JQL in `init-datasource` — are vectorized into **1 unified chunk (`256-1024` tokens)** prefixed by its *Contextual Header* `[Project > Epic > Key | Type | Status | Components | Versions]`, while real-time multi-project operational tracking is queried live via the JQL API in *Passthrough* mode). Hierarchical *Parent-Child* chunking for long documents (**child chunk `256-512` tokens** carrying the `halfvec(1024)` vector $\rightarrow$ **parent chunk `1024-2048` tokens** injected into the agent). `EmbeddingPort` HTTPX adapters support `gemini_native` (`:batchEmbedContents` + `output_dimensionality=1024`), `openai_compatible` (`dimensions=1024` when supported), and Ollama (`/v1/embeddings` or `/api/embed`; legacy `/api/embeddings` banned), with Anthropic excluded. When no active `GLOBAL` embedding model is configured in the Hub (`AD-24` as amended by Epic 25, including on Day 0 after `pnpm db:reset`), adding (`POST /datasources`), updating (`PATCH /datasources`), and ingesting documentary/RAG sources (`source_nature != 'SOURCE_CODE'`) are blocked at validation time with harmonized code `ERR_NO_ACTIVE_EMBEDDING_MODEL` (`HTTP 422`, zero vector chunks or BM25 index entries inserted), and direct RAG search/indexing is blocked with `ERR_NO_ACTIVE_EMBEDDING_MODEL`; by contrast, `My Assistant` remains operational as soon as an active `chat` model is configured (conversational mode + Role/Persona + SQL Glossary/Ontology without `pgvector`, with a non-blocking notice indicating document search is inactive and linking to `/settings/ai-models`). Any update to the global embedding model triggers asynchronous re-indexing (`rag_reindexing_jobs`, hidden in UI while `0` documents are indexed) during which direct RAG search returns `HTTP 503 ERR_RAG_REINDEX_IN_PROGRESS` with progress without any lexical or Speed 1 fallback, and new document ingestions are queued, while `My Assistant` remains available in conversational mode with a non-blocking re-indexing banner.
2. **Multi-Codebases (`1..N git://` via `tree-sitter 0.24.0`) & Multi-Source Tripartite Graph (`Confluence ↔ Jira ↔ Git`)**: Strict syntactic chunking by AST symbol (**`150-800` tokens** per function/class/Pydantic model) across all `git://` repositories dedicated to the *Workspace*, coupled with extraction of a cross-repo *Code Property Graph* (`DEFINES`, `CALLS`, `IMPORTS`, `IMPLEMENTS_CONCEPT`, `TESTED_BY`) and automatic detection of keys from all linked Jira projects (`[A-Z][A-Z0-9]+-[0-9]+`) in commits/PRs, pages across all Confluence spaces, and issue links to feed a **unified Workspace-wide Tripartite Traceability Graph (`DOCUMENTS`, `SPECIFIES`, `FIXES`, `IMPLEMENTS_ISSUE`, `BLOCKS`, `AFFECTS_CONCEPT`)** with bounded CTE traversal (`depth <= 2`). Code Graph chunks (Epic 18, GitNexus) remain out of scope for embeddings (`embedding = NULL`) and are never blocked by the absence of an embedding model.
3. **Databases (`db://`)**: Indexing **exclusively of the DDL schema and its Ontological mapping** (zero transactional rows in RAG).
Every query is filtered on `run-lock.json`'s `kb_snapshot_hash`, with an explicit `data-freshness` block and automatic injection of `[STALE_WARNING]` when `freshness_ttl_days` is exceeded or contradicted by code.

---

### 3.5. Tri-Modal Gate Pipeline, 2-Tier Bimodal Sandbox (`AD-9`), Reversible PII Pseudonymization, Orthogonality & Lens DAG (`gates` — `AD-9`, `AD-10`, `AD-11`)

1. **2-Tier Budget-Bounded Deterministic Sandbox (`AD-9`)**:
   - **Tier 1 — Fast Schema & Pure Rule Validation (`Wasmtime 27.0.0`, `< 5s`, `256 MB RAM`, zero network)**: Runs JSON Schema, OpenAPI, ontology axiom validators, and *Pattern Drift* rules compiled to WASM without relying on Linux *user namespaces* on the Kubernetes host.
   - **Tier 2 — Static Analysis, Linters, Compilers & Self-Remediation Unit Tests (`gVisor runsc` on Kubernetes / Ephemeral Rootless Container `Podman/Docker --network=none --read-only`, `< 60s`, `1024 MB RAM`)**: Runs native tools (`ruff`, `mypy`, `tsc`, `eslint`, `pytest`, `vitest`) and the `Red -> Green` TDD loop from `UJ-12` in an isolated ephemeral container mounted solely on the read-only CAS snapshot and a `tmpfs` `/tmp`.

2. **Reversible PII Pseudonymization, Orthogonality & Lens DAG (`AD-10`, `AD-11`)**:
   - **Reversible PII Pseudonymization (`PiiReversibleScrubber`, `NFR-SEC-2`)**: Before any call to an external Cloud LLM provider, identified personal data or business secrets are replaced by deterministic reversible tokens (stored in Redis for the duration of `run_id`) and re-hydrated locally on return.
   - **Orthogonality & Evaluation Lens DAG** (via **LiteLLM** on a model family distinct from the executor and without its *Chain-of-Thought*):
     1. **Parallel Independent Lenses**:
        - *Lens 1 — Cross-Cutting Step 1 Alignment* (verifies direct compliance with the foundational PRD / Architecture).
        - *Lens 2 — Atomic Fact Verification (`fact_verification`)*: decomposes the artifact into atomic factual claims and checks them against the *Ontology (N1..N4)* and pinned *Knowledge Bases* with a per-claim confidence score (`0..1`).
        - *Lens 3 — Adversarial & Edge-Case Attack* (searches for interface contradictions and omitted edge cases).
        - *Lens 4 — Domain & Security Compliance* (verifies business rules and GDPR).
     2. **Dependent Lens (`after`)**:
        - *Lens 5 — Synthesis & Briefing*: consolidates findings from the parallel lenses (`lens_findings_jsonb`), integrates `step_memlog_jsonb`, computes the overall `agentic_score`, and structures the **4-block Review Briefing** for the *Adaptive Human Gate* (`AD-11`).

---

### 3.6. Assistant Agent Architecture: n8n-Style Node Workflow, `AssistantHarness` & 5-Layer Prompt (`AD-15`)

The *Assistant Agent* is designed as a **System Workflow of directed nodes (n8n-style DAG)** registered in the *Federated Catalog* (`orcia://system/workflows/assistant-agent`) and visually editable in the UI via **`@xyflow/react` (`12.12.0`)** or as a YAML manifest:

1. **Assistant Node Graph (Real-time execution visible via SSE)**:
   - **Node 1 — Intent Router & Disambiguation**: Analyzes the human's question and the active Ontology (Levels 1 to 4). If intent is ambiguous, requests immediate clarification; otherwise, routes to the planner.
   - **Node 2 — Search Planner (`Query Planner & Ontology Expander`)**: Decomposes the question into typed sub-queries and expands terms using Ontology synonyms.
   - **Node 3 — Parallel Search Fan-Out**: Simultaneously executes relevant branches: (3A) *Hybrid RAG + `[STALE_WARNING]` check*, (3B) *RBAC-filtered Federated Catalog*, (3C) *Inspection of the active Run's Blackboard & Step Memlog*, and (3D) *Permission Broker*.
   - **Node 4 — Critical Triage & Axiom Verification**: Discards off-topic results, verifies consistency with Ontology axioms, and prepares cited evidence.
   - **Node 5 — *Human Profile*-Adaptive Synthesizer & Workflow Composer**: Formats the response according to the user's profile (`FR-15`), generates interactive Dock action cards, and enables conversationally assembling or adjusting a **Workflow-as-Code** manifest from *Federated Catalog* building blocks, then saving and launching it as a background task (`UJ-10`, `FR-11`).

2. **Encapsulation by `AssistantHarness` and 5-Layer Modular Prompt**:
   - `AssistantHarness` deterministically injects the active screen context (`active_module`, `run_id`, `step_id`, `access_mode`, `human_profile`), enforces the user's `passthrough` identity, and hardware-blocks any direct write attempt on a *Human Anchor* (`human_authored_required: true`).
   - For each node, the Harness compiles a structured **5-layer** prompt:
     1. **Layer 1 — Immutable Harness Constitution** *(locked in Python code, cannot be modified by overrides)*: *Human-Led* philosophy, prohibition on pre-filling *Human Anchors*, mandatory `[STALE_WARNING]` reporting, respect for `READ_ONLY_OBSERVER` mode.
     2. **Layer 2 — Active Node Directive & Pydantic Contract**.
     3. **Layer 3 — Declarative Overrides (`Base → Team → Workspace → User`, `AD-14`)**.
     4. **Layer 4 — Human Profile (`FR-15`) & Active Ontology (`AD-7`)**.
     5. **Layer 5 — Ephemeral Cockpit Context & Upstream Node Outputs**.

#### 3.6.3. Unified Assistant Turn Engine, Canonical REST v2 & SSE v2 Contract (`AD-25`, Epic 26)

Per `AD-25`, the three historical assistant execution paths converge into a single `AssistantTurnEngine` in `packages/orcia-core` executing fixed, non-overridable constitutional phases (`N1 IntentGuard -> N2 Planner & Ontology -> N3 Pre-fetch / Tool Loop -> N4 Server EvidenceTable -> N5 Synthesis (AssistantPromptBuilder) -> CitationGuard`):

- **Dual Execution Speeds & "Deepen" Flow (`D1`, `R3`):**
  - **Speed 1 (`SPEED_1_FAST`):** Single-shot fast-path with bounded `< 50 ms` hybrid RAG pre-fetch (preserving `AD-24.6` optional embedding decoupling when `0` active `embedding` models are configured), direct SSE streaming, and post-first-byte PG18 session persistence (`TTFT p95 < 1.2 s`). Emits deterministic `low_evidence: bool` on `turn_completed` when the server `EvidenceTable` is empty; zero pre-LLM auto-escalation. The UI exposes a **"Deepen"** action after Speed 1 (when `supports_tools=true`, highlighted on `low_evidence=true`) that launches a linked Speed 2 turn carrying `parent_turn_id`.
  - **Speed 2 / Speed 3 (`SPEED_2_AGENT_TOOLS`, `SPEED_3_DEEP_AUDIT`):** Run on the `ASSISTANT` profile of `NonDeterministicReflexiveRuntime` with bounded iteration/token/wall-clock budgets, tool invocations routed exclusively through `GovernedAssistantToolRouter` (`PermissionBroker -> V5/human-anchor guard -> sandboxed executor (asyncio.wait_for) -> secret scrubber -> audit_ledger + domain_events_outbox`), `ConnectorReflexiveWriteGateAdapter` barred, and `PROCESS` profile defaults left unchanged.
- **Single-Process Hosting & Redis Streams Reattachment (`D2`, `R1`):**
  - All speeds (`1`, `2`, `3`) execute inside `apps/api` in bounded, tracked `asyncio.Task` handles (`add_done_callback`) with `SIGTERM` graceful drain capped by the profile wall-clock budget; **no Dramatiq worker** handles assistant turns.
  - Redis backs the `(workspace_id, user_id, turn_id)` registry, cursor-reattachable Redis Streams event buffer, `stop` coordination signals, thread turn locks (`SET lock:thread:{thread_id} NX EX ...`), sliding-window rate limits & per-user concurrency semaphores, and a refreshed task liveness key (`TTL`). On reattach after a brutal pod crash, expired liveness emits terminal `stream_error` with `ERR_ASSISTANT_TURN_INTERRUPTED` (RFC 9457 + `trace_id`, no automatic retry).
- **3 Preserved Text Adapters & 2 Native Tool Dialects (`D5`, `R7`) + SSRF (`D3`, `R8`):**
  - `LlmStreamingPort` (`orcia_core/ports/`) preserves all 3 `httpx` text/reasoning streaming adapters (`openai_compatible`, `anthropic`, `gemini_native` `CAP-076` with strict `thinking`/`content` separation). Native `tool_calls` streaming/non-streaming parsing and re-injection is scoped strictly to `openai_compatible` (`delta.tool_calls`) and `anthropic` (`tool_use` / `input_json_delta`); `gemini_native` REST and non-`/v1` Ollama default to `supports_tools=false` (`HTTP 422 ERR_MODEL_TOOLS_UNSUPPORTED` on Speed 2/3, UI disabled, `ACTION_ITEM-26.4`).
  - Ops env var `ORCIA_LLM_ALLOWED_PRIVATE_HOSTS` (`localhost` allowed only in `local`/`test`) + connection-time `getaddrinfo` DNS pinning protect all Hub save/discovery/test/runtime calls (`AD-21` Rule 7). Public Day-0 `GET /api/v1/bootstrap/platform-setup-state` returns only `{is_initialized, step}`.
- **Direct Cutover & Deferred Scope (`R2`, `R4`, `R5`, `R6`):**
  - Mode B graphical studio is deferred (`ACTION_ITEM-26.1`); only Mode A 3-level overrides (`TEAM -> WORKSPACE -> USER` in `workspace_customization_overrides`) are active. No Redis assembled-prompt cache is built upfront (`R6`, measure-first under `ACTION_ITEM-26.3`). Atomic cutover in `26.7` switches backend, `apps/web`, and E2E specs directly to `/api/v1/assistant/turns*` with zero `/three-speed/*` facade (`ACTION_ITEM-26.2`, `R4`).

1. **Canonical REST v2 Contract (`/api/v1/assistant/*` & MCP `assistant.ask`):**

   | Method & Path | Pre-Stream Guards & Status | Request / Response Semantics |
   | :--- | :--- | :--- |
   | `POST /api/v1/assistant/turns` | `ScopeAccessGuard` (UUID + slug), `403 ERR_OBSERVER_MODE_READ_ONLY`, `422 ERR_MODEL_TOOLS_UNSUPPORTED` (when `supports_tools=false` on Speed 2/3), `429` Redis rate-limit/concurrency, `409` Redis thread turn lock (`ERR_THREAD_TURN_LOCK_HELD`) | Returns `202 Accepted` `{turn_id, thread_id, workspace_id, parent_turn_id, speed, status, stream_url}`. Server resolves `READ_SOURCE` & `CONFIDENTIAL_RESTRICTED` masking (`reader_allowed_source_uris` removed), enforces immutable Layer 1, accepts optional `parent_turn_id` for **"Deepen"** (Speed 1 -> Speed 2), and starts bounded `asyncio.Task` writing to Redis Streams. |
   | `GET /api/v1/assistant/turns/{turn_id}/stream?after=<cursor>` | Authenticated user + `ScopeAccessGuard` matching turn owner/workspace | Returns `200 OK` `text/event-stream`. Replays and live-tails Redis Streams entries strictly after `<cursor>` (`F5` & multi-worker safe). Checks Redis liveness key; emits `stream_error` `ERR_ASSISTANT_TURN_INTERRUPTED` if pod died mid-turn. |
   | `GET /api/v1/assistant/turns/active` | Authenticated user + `ScopeAccessGuard` | Returns `200 OK` list of active turns for `(workspace_id, user_id)` from the Redis turn registry for `F5` stream reattachment. |
   | `POST /api/v1/assistant/turns/{turn_id}/stop` | `ScopeAccessGuard` + `403 ERR_OBSERVER_MODE_READ_ONLY` | Publishes Redis `stop` signal across workers, drains bounded cancellation, flushes partial FinOps usage to `audit_ledger` / `domain_events_outbox` in `finally`, releases thread lock, and emits `turn_stopped`. |
   | `POST /api/v1/assistant/turns/{turn_id}/approve` | `ScopeAccessGuard` + `403 ERR_OBSERVER_MODE_READ_ONLY` | Approves an `approval_required` proposal via `CONTINUE_IN_PROCESS` into durable DBOS + PG18 (`AD-2`), enforcing `WAITING_FOR_HUMAN_ANCHOR` (`AD-3`, `HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED`). |
   | `POST /api/v1/assistant/turns/{turn_id}/synthesize-now` | `ScopeAccessGuard` + `403 ERR_OBSERVER_MODE_READ_ONLY` | Signals Speed 2/3 `NonDeterministicReflexiveRuntime` (`ASSISTANT` profile) to halt `N3` tool iterations and transition immediately to `N4 Server EvidenceTable -> N5 Synthesis -> CitationGuard` (`202 Accepted`). |
   | `POST /api/v1/assistant/turns/{turn_id}/feedback` | `ScopeAccessGuard` + `403 ERR_OBSERVER_MODE_READ_ONLY` | Idempotent `UNIQUE (turn_id, user_id)` upsert into `assistant_turn_feedback` (`rating IN ('up', 'down')`, optional `reason_code`, `comment`). |
   | `GET /api/v1/assistant/threads/{thread_id}/messages` | `ScopeAccessGuard` + `READ_SOURCE` membership | Returns `200 OK` ordered `assistant_thread_messages` (`role IN ('user', 'assistant')`, `citation_map`, `turn_id`, `parent_turn_id`, `token_count`, `created_at`). Zero `role: "tool"` messages exposed or re-injected. |
   | `POST /api/v1/mcp/spaces/{workspace_slug}/invoke` (`assistant.ask`) | 7 MCP hardware locks, `QuotaGuard`, `ScopeAccessGuard`, server-side `READ_SOURCE` / `CONFIDENTIAL_RESTRICTED` | Executes synchronously via `AssistantTurnEngine` Speed 1 read-only governed mode (`AssistantPromptBuilder` + `CitationGuard`; zero SI writes, zero recursive tool loop). |

2. **Canonical SSE v2 Wire Format & 9 Event Types:**
   Every SSE frame emits `id: <redis_stream_id>`, `event: <type>`, and `data: <JSON>` where `data` always includes `turn_id`, `seq` (monotonically increasing per turn), `timestamp` (UTC ISO-8601), and `trace_id` (W3C OpenTelemetry):

   | Event Type | Phase | Required Payload Fields & Semantics |
   | :--- | :---: | :--- |
   | `thinking_delta` | `N3` / `N5` | `delta_text` — Incremental reasoning tokens from separated thinking channel (`thinking` / `reasoning_content` / `<think>`), never merged into `content`. |
   | `tool_call` | `N3` | `tool_call_id`, `tool_name`, `sanitized_args`, `iteration` — Emitted when `GovernedAssistantToolRouter` begins a governed tool call (`OpenAI-compatible` or `Anthropic` native dialect). |
   | `tool_result` | `N3` | `tool_call_id`, `tool_name`, `status` (`ok \| denied \| error`), `summary`, `evidence_refs`, `audit_event_id` — Secret-scrubbed result summary recorded after `audit_ledger` persistence. |
   | `approval_required` | `N1` / `N3` | `proposal_id`, `action_kind`, `target_uri`, `workflow_ref`, `requires_human_anchor: true` — Emitted when an action requires `CONTINUE_IN_PROCESS` via DBOS + PG18 Gate instead of direct SI write (`V5` / `AD-3`). |
   | `token_delta` | `N5` | `delta_text` — Incremental answer markdown tokens emitted verbatim from real `aiter_lines()` streaming (newlines and code indentation preserved). |
   | `citation_map` | `CitationGuard` | `citations` (`[S1]/[G1]/[O1]` -> `{label, source_uri, authority_tier, freshness, stale_warning, excerpt_verified}`), `purged_phantom_count` — Emitted by server `CitationGuard` strictly **before** `turn_completed`; purged phantom labels are logged to `audit_ledger` (`ASSISTANT_PHANTOM_CITATION_PURGED`). |
   | `turn_completed` | Terminal | `message_id`, `low_evidence` (`bool`, true when server `EvidenceTable` is empty), `supports_tools` (`bool`), `usage` (`{input_tokens, output_tokens, cost_usd, usage_source}`) — Signals clean completion and drives UI **"Deepen"** highlight. |
   | `turn_stopped` | Terminal | `stopped_by_user_id`, `partial_usage` (`{input_tokens, output_tokens, cost_usd}`) — Signals graceful cancellation after partial FinOps ledger write. |
   | `stream_error` | Terminal | RFC 9457 Problem Details envelope (`type`, `title`, `status`, `detail`, `instance`, `error_code`, `trace_id`) plus `turn_id`, `seq`, `timestamp` — Explicitly covers `ERR_ASSISTANT_TURN_INTERRUPTED` (expired pod liveness key) and `HTTP 422 ERR_MODEL_TOOLS_UNSUPPORTED` (`supports_tools=false` on Speed 2/3). |

---

### 3.7. Initialization & Governed Self-Bootstrapping Workflows (`orcia://system/bootstrap/*` — `AD-16`, `FR-28`)

To eliminate the Day-0 cold-start problem and prevent incomplete production setups, ORCIA bootstraps itself through **6 pre-bundled System Workflows (`orcia://system/bootstrap/*`)** executed under *Deterministic Gates*:

1. **`init-organization` (Organization / Tenant Initialization — Day 0)**:
   - Configures dual-mode primary authentication (**Enterprise SSO `OIDC / OAuth 2.1`** and/or **Autonomous Local Authentication `Argon2id + TOTP`**) and group-to-RBAC-role mapping.
   - **Deterministic Orthogonality Gate (`AD-10`, `AD-24` amended Epic 25)**: Refuses to validate complete initialization until at least **2 distinct model families** (chat/reasoning) pass a real connectivity test (`AD-10`); the **semantic embedding model** (`EmbeddingPort`, dim 1024, `AD-24`) remains strictly required before attaching or syncing any documentary/RAG source (`source_nature != 'SOURCE_CODE'`, `FR-23`) and before direct vector search (`FR-18`, `FR-31`), without blocking `My Assistant` in conversational-only mode.
   - Bootstraps Level 1 (Enterprise) *Ontology* via assisted extraction over foundational documents and Steward chunked approval, then loads the core catalog (Assistant Agent + BMAD pack).
2. **`init-workspace` (Autonomous Team & Solution Workspace Onboarding by `TEAM_LEAD`)**:
   - Executable autonomously by a **Team Lead (`TEAM_LEAD` / `Workspace Admin`)** without requesting a Platform Administrator.
   - Allows structuring the team (and any sub-teams in the `org_units` tree), inviting or assigning members (via OIDC lookup or signed invite link in local mode), pre-assigning each member's **Human Profile** (`PM/Business`, `Architect`, `Tech Lead`, `Developer`, `SecOps`, `Leadership`) and execution roles (`CONTRIBUTOR`, `GATE_REVIEWER`, `ONTOLOGY_STEWARD_L3`, `OBSERVER`), defining team standards (`TEAM`) and `3_TEAM` *Ontology*, and creating **one or more `Workspaces` (software solutions)** attached to the team with their `WORKSPACE` override (`AD-14`), *Notifications Inbox* (`FR-2`), and `3_WORKSPACE` *Ontology*.
3. **`init-datasource` (Multi-Source Enrollment `N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://`, or KB)**:
   - Repeatable by a Platform Administrator or by the **Team Lead (`TEAM_LEAD`)** within a solution `Workspace` (or `SHARED_TEAM` scope) to connect **multiple `git://` repositories, multiple `jira://` projects/filters, and multiple `confluence://` spaces/trees** dedicated to the software solution (each qualified by an `alias` and logical `role`, e.g., `git:backend`, `git:frontend`, `jira:product`, `jira:secops`, `confluence:specs`, `confluence:adr`).
   - Tests URI resolution and `SHA-256` hashing into the CAS cache (`ObjectStoragePort`).
   - **Deterministic *Permission Broker* (`AD-6`) & Freshness (`AD-8`) Gate**: Blocks publishing each source in the catalog until the owner signs as a *Human Anchor* its YAML/Markdown authorization sheet (required IAM group or Jira role, approver, request link, SLA) and defines its `freshness_ttl_days`.
4. **`init-existing-project` (Existing Project Adoption — *Brownfield Onboarding*)**:
   - Analyzes all existing `git://` repositories attached to a `Workspace` to extract the stack, conventions, and implicit architecture in order to generate an initial `ARCHITECTURE-SPINE.md` (`[ADOPTED]`) serving as the baseline for *Pattern Drift* checks (`FR-17`).
5. **`init-skill` (New *Skill* or MCP Enrollment & Certification)**:
   - Executes the candidate *Skill* in the isolated sandbox (`AD-9`, Tier 1 `< 5s / 256MB` or Tier 2 `< 60s / 1024MB`, `--network=none`) against a test suite before pinning it to the catalog.
6. **`init-user` (Express New-User Onboarding on First Login)**:
   - Automatically triggered on the first login of a member invited by their **Team Lead (`TEAM_LEAD`)**: confirms or refines the pre-assigned *Human Profile* (`FR-1`), links external accounts (**Atlassian Jira/Confluence** and **GitLab/GitHub** via OAuth 2.0 `3LO` or AES-256-GCM-encrypted `PAT`) for *Passthrough* mode, verifies access, and subscribes them to their team's Workspaces and streams.

---

### 3.8. Autonomous Execution Under Contract, Idempotent Event Triggers, Closed-Loop Self-Remediation & Fractal Nesting (`AD-18`, `FR-29`, `FR-30`, `UJ-11`, `UJ-12`)

1. **Autonomous Under Contract Regime (`AUTONOMOUS_CONTRACT`) & Criticality Classification**:
   - Each *Workflow* declares its criticality (`LOW_NON_CRITICAL | STANDARD | HIGH_CRITICAL`), execution regime (`INTERACTIVE_COACHING | BACKGROUND_FAST_PATH | AUTONOMOUS_CONTRACT`), and human-free tie-break policy (`tie_break_policy: ONTOLOGY_AXIOM_FIRST | DEFER_AND_CONTINUE_WITH_ASSUMPTION | PAUSE_AND_ESCALATE`).
   - `HIGH_CRITICAL` workflows are strictly barred from end-to-end autonomous execution (`HTTP 422 ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE`).
   - Any transition to `AUTONOMOUS_CONTRACT` requires an **Autonomy Contract** signed in `human_anchor_signatures` by the `TEAM_LEAD` (and by a `SECOPS` user when a `service_principal` is used).

2. **Idempotent Event Triggers (`workflow_triggers` + `DBOS SetWorkflowID`) & Anti-Loop Protection (*Self-Trigger Guard*)**:
   - Autonomous *Workflow Runs* can be instantiated by a human in *Fire-and-Forget* mode (`MANUAL_AUTONOMOUS`), by an **incoming Webhook** (`WEBHOOK`: Jira, Git, Confluence, or generic HMAC-SHA256-signed), by a **Log Sink Alert** (`LOG_SINK_ALERT`, `UJ-12`, where anomaly detection, `error_fingerprint_sha256` calculation, and temporal deduplication are performed by ORCIA via the decoupled `LogSinkQueryPort`, `AD-23`), or by a **Scheduled Task** (`CRON` via `@DBOS.scheduled`, `UJ-11`).
   - The PostgreSQL `UNIQUE (trigger_id, trigger_idempotency_key)` constraint combined with `DBOS SetWorkflowID("<trigger_id>:<idempotency_key>")` and Redis lock `SET lock:trigger:{trigger_id}:{idempotency_key} NX EX 86400` guarantees that an identical event (or *retry*) never creates two concurrent *Runs*.
   - The **Self-Trigger Guard** filter ignores any event emitted by ORCIA's `service_principal` or carrying the `x-orcia-origin-run-id` header.

3. **Closed-Loop Self-Remediation (`UJ-12`) & Post-Action Verification (`POST_ACTION_VERIFICATION`)**:
   - When an autonomous workflow fixes an application or infrastructure anomaly following a log alert (`LOG_SINK_ALERT`), the engine enforces: (a) diagnosis with `root_cause_confidence >= 0.90` (otherwise escalates to a Jira ticket), (b) prior generation of a *Remediation Intent* (`FR-13`), (c) bug reproduction with a unit test that fails before the fix and passes after in Tier 2 Sandbox (`AD-9`, `< 60s`), (d) non-regression testing in a *staging / prod-like* environment, and (e) a final `POST_ACTION_VERIFICATION` step observing the log sink via `LogSinkQueryPort` (`AD-23`) for `verification_window_seconds` after deployment. If the error persists, ORCIA automatically triggers **Rollback**, opens the circuit breaker (`CIRCUIT_OPEN`), and alerts on-call in `< 500 ms`.

4. **Fractal Workflow Nesting (`SUB_WORKFLOW` & `Workflow-as-Agent`, depth $\le 3$, `FR-30`)**:
   - A `step_type: SUB_WORKFLOW` step invokes a target workflow by instantiating a child DBOS `workflow_run` linked via `parent_run_id`, `parent_step_execution_id`, and `root_run_id` (`nesting_depth <= 3`, acyclic).
   - The parent's `run-lock.json` recursively pins the sub-workflow tree (`sub_workflow_locks`), each sub-workflow owns a lexically isolated *Blackboard* (`input_mapping` / `output_mapping`), and the `root_run_id`'s `max_cost_usd` budget is atomically shared across the entire hierarchy.

---

### 3.9. Modular Monolith Architecture, Acyclic `uv` Package Graph, Single Composition Root, Transactional Outbox, Plugins & 5 Operational Roles (`AD-19`)

1. **One-Way Dependency Direction & Elimination of the 3 Cycles (`M1`, `M3`, `P4`)**:
   - Strict ordering enforced by `import-linter 2.3.0` (`lint-imports`): `apps (api, worker) -> orchestration / bootstrap -> domains (blackboard, catalog, ontology, rag, gates, permissions, audit_finops) -> orcia-kernel`.
   - Cycle breaking: `WorkflowExecutionRegime` and `WorkflowStepType` move to `orcia_kernel.enums` and `BlackboardPort` moves to `orcia_kernel.ports` (`blackboard` never imports `orchestration`); reference data lives in `catalog/seeds.py` and `permissions/seeds.py` and is aggregated by `bootstrap`.
2. **4 `uv` Packages, Public `__init__.py` Facade & Private `_internal/` Implementation (`M2`, `P3`)**:
   - `uv 0.13.5` workspace split into 4 packages: `packages/orcia-kernel` (0 external dependencies), `packages/orcia-core` (business domains), `apps/api`, `apps/worker`.
   - Each domain in `orcia-core` exposes only its public contracts in `__init__.py` and places its SQLAlchemy models, repositories, and adapters inside `_internal/` (protected by `import-linter`).
3. **HTTP Schema Separation (`orcia_api/schemas/`) & Error Decentralization (`<domain>/errors.py`) (`M4`)**:
   - The `2,060` lines of HTTP/OpenAPI DTOs move out of `orcia-core` into `apps/api/src/orcia_api/schemas/<domain>.py`.
   - `domain/exceptions.py` (`377` lines, critical blast radius of `59` dependents) is split: only the `OrciaDomainError` base class lives in `orcia_kernel.errors`, each domain declares its exceptions in `<domain>/errors.py`, and `apps/api` translates them into **RFC 9457** envelopes.
4. **Single Composition Root & Zero Import-Time Singletons (`M5`, `P1`)**:
   - Removal of import-time `_DEFAULT_*_SERVICE = build_default_*()` singletons in `routers/auth.py`, `routers/catalog.py`, and `routers/orchestration.py`.
   - Single assembly in `lifespan` (`apps/api/src/orcia_api/main.py` $\rightarrow$ `app.state` + `Depends()`) and `on_startup` (`apps/worker/src/orcia_worker/main.py`). `InMemory*` adapters move to `tests/unit/fakes/`.
5. **Domain Events & Transactional Outbox Table (`domain_events_outbox`, `M6`)**:
   - Non-blocking cross-cutting side effects (`audit_finops`, `ontology` extraction, SSE notifications, trigger wakeups) are published as immutable events (`StepCompleted`, `ArtifactProduced`, `GateEvaluated`, `RunTerminated`) inserted into `domain_events_outbox` within the same SQL transaction as the Run state transition, then relayed idempotently. *Gates* and human arbitration remain synchronous.
6. **`entry_points` Plugins & MCP Sidecar (`sandbox-runner`, `M7`, `M8`, `P5`)**:
   - Python `entry_points` plugins (`pyproject.toml`) applied per the *Rule of Three* to URI resolvers (`orcia.uri_resolvers`) and LLM gateways (`orcia.llm_gateways`).
   - Out-of-process execution via MCP/subprocess for third-party tools and the **`sandbox-runner`** role (`wasmtime-py 27.0.0` Tier 1 `< 5s` and `gVisor/Podman` Tier 2 `< 60s`).
7. **Single Container Image Deployed in 5 Roles & Feature-Based Frontend (`M9`, `M11`)**:
   - Single PostgreSQL 18 database (single `public` schema guaranteeing foreign keys and cross-table ACID transactions).
   - 5 operational roles: `api`, `worker-orchestration`, `worker-indexing` (isolating Docling), `trigger-dispatcher`, `sandbox-runner`.
   - Frontend organized by business feature under `apps/web/src/features/<domain>/`.

### 3.10. Domain-Agnostic Core, SDLC Pack, Unified Connector Interface, Real Execution & Error Taxonomy (`AD-20`, Amendment A2 of 2026-10-28)

1. **Core / Packs Boundary**: `orcia_kernel` and `orcia_core` are free of business-domain vocabulary. SDLC capabilities ship in `packages/orcia-pack-sdlc` (`git`, `jira`, `confluence`, `nexus` connectors; `BmadSkillPackAdapter`; FR-13 policy; `sdlc.*` markers; AST code and Jira indexers; tripartite graph). `import-linter` contract: `orcia_kernel` / `orcia_core` ↛ `orcia_pack_*`. CI job `core-without-sdlc` (Finance "Invoice Reconciliation" workflow + mock ERP connector, pack uninstalled).
2. **`entry_points` Registries**: `orcia.connectors`, `orcia.step_executors`, `orcia.workflow_policies`, `orcia.indexers` (absorbs `orcia.uri_resolvers`).
3. **`ConnectorPort`** (`orcia_kernel.ports`): `capabilities()`, `fetch(uri)`, `invoke(action, payload, idempotency_key)`, `health()`, `map_error(exc)`; shared compliance test kit; `FederatedUriResolver` delegates to the registry without changing `parse_federated_uri`'s signature (GitNexus CRITICAL risk, 7 flows).
4. **Real Execution**: a single DBOS engine injected by the *Composition Root*; each `@DBOS.step()` calls the resolved executor (`AGENT`, `SKILL`, `SUB_WORKFLOW`, `HUMAN_TASK`, `HTTP_ACTION`); removal of the in-memory simulated engine, `_ACTIVE_ENGINE`, and any calls to private `dbos._*` APIs.
5. **Error Taxonomy & `ConnectorInvoker`**: `TransientInfraError(retry_after_s)`, `RateLimitedError`, `UpstreamTimeoutError` (retryable); `FunctionalConnectorError`, `PolicyDeniedError`, `PermanentInfraError` (non-retryable → human arbitration); retries bounded by the `AD-12` budget, `Retry-After`, per-connector circuit breaker, `idempotency_key`.
6. **Secrets**: non-serializable `SecretRef` + `SecretProviderPort`; structlog redaction; serialization allowlist for outbox, audit, `step_executions`, and `dbos.*`; canary secret test (`NFR-SEC-4`).
7. **Concurrency**: `ResourceLeasePort` (PostgreSQL lease + fencing token), canonical acquisition order, per-resource-class DBOS queues.

---

## 4. Core Data Schema (PostgreSQL 18 + `pgvector`)

| Table | Primary Role | Key Columns & Indexes |
| --- | --- | --- |
| `workspaces` (and `org_units`, `workspace_datasources`) | Decoupling between hierarchical team tree (`org_units` with `parent_id`), solution spaces (`workspaces`), and their multiple dedicated sources (`workspace_datasources`: `N × git://`, `N × jira://`, `N × confluence://`) | `id (uuid PK)`, `slug`, `owner_org_unit_id`, `visibility_mode (STANDARD\|CONFIDENTIAL_RESTRICTED)`, `settings_jsonb` |
| `workflow_definitions` | Catalog workflow definitions (native or BMAD packs) | `id`, `workspace_id`, `uri`, `version`, `source_format (ORCIA\|BMAD_PACK)`, `criticality`, `execution_regime`, `tie_break_policy`, `steps_schema_jsonb`, `adaptive_gate_policy` |
| `workflow_triggers` | Governed autonomous triggers (`WEBHOOK`, `LOG_SINK_ALERT`, `CRON`, `MANUAL_AUTONOMOUS`, `AD-18`, `FR-29`) | `id`, `workspace_id`, `workflow_def_id`, `trigger_type`, `cron_expr`, `webhook_secret_vault_ref`, `event_filter_jsonb`, `cooldown_window_seconds`, `service_principal_id`, `max_runs_per_hour`, `max_daily_cost_usd`, `max_consecutive_failures`, `post_hoc_sampling_rate`, `contract_signature_id`, `status (ACTIVE\|PAUSED\|CIRCUIT_OPEN)` |
| `workspace_customization_overrides` | 4-level declarative overrides (`Base -> Team -> Workspace -> User`, `AD-14`) | `id`, `org_unit_id (nullable)`, `workspace_id (nullable)`, `target_uri`, `user_id (nullable)`, `override_layer (TEAM\|WORKSPACE\|USER)`, `override_manifest_jsonb`, `sha256` |
| `workflow_runs` | Execution instances (*Runs* and nested *Sub-Workflows*) isolated by *Workspace* (`AD-2`, `AD-18`, `FR-29`, `FR-30`) | `id`, `workspace_id`, `workflow_def_id`, `parent_run_id (nullable)`, `parent_step_execution_id (nullable)`, `root_run_id`, `nesting_depth (int <= 3)`, `execution_regime`, `criticality`, `trigger_id (nullable)`, `trigger_idempotency_key (nullable)`, `status`, `initiated_by_user_id`, `execution_identity_mode`, `budget_max_usd` (`UNIQUE (trigger_id, trigger_idempotency_key)`) |
| `run_lock_manifests` | Immutable `run-lock.json` pinning including recursive `sub_workflow_locks` and *Workspace*-resolved `active_packs` / `slot_bindings` (`AD-5`, `AD-14`, `AD-18`, `Epic 31`) | `run_id (PK/FK)`, `manifest_jsonb` (`active_packs`, `slot_bindings`, `archive_sha256`), `overrides_sha256`, `manifest_sha256`, `locked_at` |
| `step_executions` | Execution state, draft, and memlog for each step (`AD-2`, `AD-13`) | `id`, `run_id`, `step_key`, `step_type (AGENT\|SKILL\|SUB_WORKFLOW\|POST_ACTION_VERIFICATION)`, `execution_mode (COACHING\|FAST_PATH\|AUTONOMOUS_CONTRACT)`, `status`, `draft_artifact_jsonb`, `draft_cas_key`, `step_memlog_jsonb`, `executor_model_id`, `evaluator_model_id`, `retry_count`, `claimed_by_user_id` |
| `blackboard_snapshots` | Append-only history of validated *Blackboard* states (`AD-2`) | `id`, `run_id`, `parent_snapshot_id`, `step_execution_id`, `branch_status (ACTIVE\|SUPERSEDED)`, `state_jsonb`, `sha256` |
| `domain_events_outbox` | Transactional Outbox table guaranteeing idempotent side-effect publication (`AD-19`, `M6`) | `id (uuid PK)`, `event_type`, `aggregate_type`, `aggregate_id`, `run_id (nullable)`, `step_execution_id (nullable)`, `payload_jsonb`, `trace_id`, `status (PENDING\|PUBLISHED\|FAILED)`, `attempts`, `created_at`, `published_at` |
| `human_anchor_signatures` | Cryptographic proofs of human authoring, amendment, or *Autonomy Contract* (`AD-3`, `AD-18`) | `id`, `step_execution_id`, `section_key`, `authored_by_user_id`, `content_sha256`, `signed_at` |
| `gate_evaluations` | Results of *Gates* and the lens DAG (`AD-9..11`) | `id`, `step_execution_id`, `gate_type`, `status`, `score`, `lens_findings_jsonb`, `briefing_4blocks_jsonb`, `evaluator_model_id`, `review_duration_ms`, `fast_approval_warning` |
| `chunk_approvals` | State and co-editing for *Chunked Approval* (`FR-5`) | `id`, `gate_evaluation_id`, `chunk_index`, `section_title`, `status (APPROVED\|AMENDED\|CHALLENGED)`, `amended_content (text nullable)`, `reviewer_user_id` |
| `task_notifications` | Unified personal, team & post-hoc audit notifications inbox (`FR-2`, `FR-29`) | `id`, `workspace_id`, `target_team_id`, `target_user_id`, `run_id`, `step_execution_id`, `type`, `claimed_by_user_id`, `claimed_at` |
| `ontology_concepts` | Concepts across the 4 *Ontology* levels (`1_ENTERPRISE`, `2_DOMAIN`, `3_TEAM`, `3_WORKSPACE`, `4_RUN_EPHEMERAL`, `AD-7`) | `id`, `level`, `scope_id`, `introduced_in_snapshot_id (nullable)`, `canonical_term`, `definition`, `synonyms_array`, `profile_translations_jsonb` |
| `ontology_relations` | Directed typed relations between concepts (`AD-7`) | `id`, `source_concept_id`, `target_concept_id`, `relation_type`, `cardinality`, `level` |
| `ontology_axioms` | Semantic integrity rules and invariants (`AD-7`) | `id`, `concept_id`, `axiom_expression_jsonb`, `immutable (bool)`, `level` |
| `kb_documents` & `kb_chunks` | Hybrid RAG index & document freshness isolated by *Workspace* and `datasource_id` (`AD-8`) | `id`, `workspace_id`, `datasource_id`, `kb_id`, `kb_snapshot_hash`, `embedding halfvec(1024)` (HNSW Index), `search_tsv tsvector` (GIN Index), `freshness_ttl_days`, `last_verified_at` |
| `audit_ledger` | Append-only audit and FinOps telemetry ledger (`AD-12`) | `id`, `run_id`, `step_execution_id`, `actor_type`, `actor_id`, `event_type`, `model_id`, `input_tokens`, `output_tokens`, `cost_usd`, `created_at` (Trigger `BEFORE UPDATE OR DELETE RAISE EXCEPTION`) |
| `connector_schemes` | Single source of truth for source types (Amendment A2, `AD-5`, `AD-20`) — replaces the 4 `CHECK` constraints (migrations `0013` Expand / `0014` Contract) | `id (uuid PK UUIDv7)`, `scheme (varchar UNIQUE)`, `provided_by_package`, `capabilities_jsonb`, `enabled`, `registered_at`; FK to `connector_schemes(scheme)` from `workspace_datasources.scheme`, `user_passthrough_credentials.connector_scheme`, `permission_broker_policies.connector_scheme`, `permission_broker_tickets.connector_scheme` |
| `resource_leases` | Shared resource leases with fencing (Amendment A2, `AD-4`, `DEC-CONC-01`) | `id (uuid PK UUIDv7)`, `resource_uri (UNIQUE)`, `holder_run_id`, `holder_step_execution_id`, `fencing_token (monotone bigint)`, `expires_at` |
| `assistant_thread_messages` | Persistent `"Mon Assistant"` conversational turn history separated from reflexive tool execution traces (`AD-25`, `D4`) | `id (uuid PK UUIDv7)`, `thread_id (uuid FK -> assistant_threads.thread_id ON DELETE CASCADE)`, `workspace_id (uuid FK -> workspaces.id ON DELETE CASCADE)`, `turn_id (uuid NOT NULL)`, `parent_turn_id (uuid NULL)`, `role VARCHAR(16) CHECK (role IN ('user', 'assistant'))`, `content TEXT`, `citation_map JSONB`, `token_count INTEGER`, `created_at TIMESTAMPTZ`, index `(thread_id, created_at)` (detailed tool traces remain isolated in `reflexive_execution_sessions` keyed by `turn_id`, never re-injected as `role: 'tool'`) |
| `assistant_turn_feedback` | Idempotent per-user conversational turn feedback persistence (`AD-25`, `R5`) | `id (uuid PK UUIDv7)`, `turn_id (uuid NOT NULL)`, `workspace_id (uuid FK -> workspaces.id ON DELETE CASCADE)`, `user_id (uuid FK -> users.id ON DELETE CASCADE)`, `rating VARCHAR(8) CHECK (rating IN ('up', 'down'))`, `reason_code VARCHAR(64) NULL`, `comment TEXT NULL`, `created_at TIMESTAMPTZ`, `updated_at TIMESTAMPTZ`, `UNIQUE (turn_id, user_id)` upsert constraint |
| `declarative_pack_bundles` | v2 registry for APM-Superset declarative packs (`SYSTEM`, `IMPORTED`, `CUSTOM`, `DRAFT`/`PUBLISHED`/`DEPRECATED` lifecycle) (`Epic 31`) | `id (uuid PK UUIDv7)`, `pack_id`, `slug`, `version`, `rbac_namespace`, `bundle_kind`, `scope_type`, `scope_id`, `status`, `source_origin`, `archive_sha256`, `cas_object_key`, `manifest_jsonb`, `declared_slots_jsonb`, `UNIQUE (scope_type, scope_id, slug, version)`; nullable `pack_bundle_id` (`ON DELETE CASCADE`) on `catalog_items`, `workflow_definitions_v2`, `vsm_definitions_v2`, `ontology_*`, `permission_broker_policies`; `'pack'` scheme in `connector_schemes` |
| `pack_dna_mechanisms` | Governed Starlark guard mechanisms belonging to a declarative pack and validated in Tier 1b Sandbox (`Epic 31`) | `id (uuid PK UUIDv7)`, `pack_bundle_id (FK -> declarative_pack_bundles ON DELETE CASCADE)`, `mechanism_key`, `mechanism_kind`, `starlark_source`, `ast_sha256`, `passing_test_payload_jsonb`, `failing_test_payload_jsonb`, `UNIQUE (pack_bundle_id, mechanism_key)` |
| `pack_draft_memberships` | Typed membership of `CUSTOM` draft entities with anti-hostage `ON DELETE RESTRICT` protection (`Epic 31`) | `id (uuid PK UUIDv7)`, `draft_bundle_id (FK -> declarative_pack_bundles ON DELETE CASCADE)`, `entity_type`, `entity_id`, `entity_slug`, 8 typed FK columns (`catalog_item_id`, `workflow_def_v2_id`, `vsm_def_v2_id`, `ontology_concept_id`, `ontology_relation_id`, `ontology_axiom_id`, `broker_policy_id`, `dna_mechanism_id` `ON DELETE RESTRICT`) |
| `workspace_pack_activations` | `WORKSPACE`-scoped exclusive activations with atomically reorderable priority (`Epic 31`) | `id (uuid PK UUIDv7)`, `workspace_id (FK -> workspaces ON DELETE CASCADE)`, `pack_bundle_id (FK -> declarative_pack_bundles ON DELETE RESTRICT)`, `pack_slug`, `is_active`, `priority_order`, trigger `trg_workspace_pack_activations_scope_guard`, `uq_workspace_pack_priority DEFERRABLE INITIALLY DEFERRED` |
| `workspace_pack_slot_bindings` | Explicit bindings from a pack's declared connector slots to a *Workspace* datasource or enterprise connector (`Epic 31`) | `id (uuid PK UUIDv7)`, `workspace_id (FK -> workspaces ON DELETE CASCADE)`, `pack_bundle_id (FK -> declarative_pack_bundles ON DELETE CASCADE)`, `slot_key`, `target_kind (UNBOUND\|WORKSPACE_DATASOURCE\|ENTERPRISE_CONNECTOR\|INTERNAL)`, `bound_datasource_id`, `bound_connector_id`, `connector_scheme`, `UNIQUE (workspace_id, pack_bundle_id, slot_key)` |

> **Architectural Scope Note (`AD-25`, `R2`, `R5`):** Neither `assistant_studio_graphs` (Mode B graphical studio deferred to `ACTION_ITEM-26.1`) nor `assistant_citation_drafts` (draft card actions deleted in `26.7` alongside `_saved_drafts`) exists in the PostgreSQL 18 schema. Phantom citations stripped by server `CitationGuard` and per-tool execution records are persisted directly in append-only `audit_ledger` (`ASSISTANT_PHANTOM_CITATION_PURGED`, `ASSISTANT_TOOL_INVOKED`, `ASSISTANT_TOOL_DENIED`).

---

## 5. Mapping of the 7 Global Menu Modules to the Backend API

| Global Menu Module (UX Direction C + `⌘W` Switcher) | Routes (`apps/web/src/routes`) & Features (`apps/web/src/features`) | FastAPI Router & Schemas (`apps/api/src/orcia_api`) | Primary Domain (`orcia-core`) |
| --- | --- | --- | --- |
| **1. Cockpit & Chat** | `/cockpit`, `/runs/$runId` (`features/cockpit/`) | `/api/v1/runs/*`, `/api/v1/chat/*`, `/api/v1/cas/*` (`schemas/orchestration.py`, `schemas/blackboard.py`) | `orchestration`, `blackboard` |
| **2. Inbox, Runs & Workspaces (4-Tab Control Center)** | `/inbox`, `/runs`, `/workspaces`, `/workspaces/$workspaceId` (`features/inbox/`, `features/workspaces/`) | `/api/v1/inbox/*`, `/api/v1/tasks/*/claim`, `/api/v1/workspaces/*`, `/api/v1/org-units/*`, `/api/v1/events/stream` | `orchestration`, `catalog`, `rag`, `permissions`, `sse` |
| **3. Federated Catalog** | `/catalog/$type` (`features/catalog/`) | `/api/v1/catalog/*`, `/api/v1/resolver/*`, `/api/v1/overrides/*` (`schemas/catalog.py`) | `catalog` |
| **4. Ontology & KB** | `/ontology`, `/kb` (`features/ontology/`) | `/api/v1/ontology/*`, `/api/v1/kb/*` (`schemas/ontology.py`, `schemas/rag.py`) | `ontology`, `rag` |
| **5. Gates & Permissions** | `/gates`, `/permissions` (`features/gates/`) | `/api/v1/gates/*`, `/api/v1/permissions/broker/*` (`schemas/gates.py`, `schemas/permissions.py`) | `gates`, `permissions` |
| **6. FinOps & Audit** | `/finops`, `/audit` (`features/finops/`) | `/api/v1/finops/*`, `/api/v1/audit/ledger/*` (`schemas/audit_finops.py`) | `audit_finops` |
| **7. Administration** | `/admin/*`, `/settings`, `/settings/packs` (`features/admin/`, `features/settings/packs/`) | `/api/v1/admin/*`, `/api/v1/org-units/*`, `/api/v1/workspaces/*`, `/api/v1/workspaces/*/packs/*`, `/api/v1/packs/*`, `/api/v1/packs/composer/*` (`schemas/auth.py`, `schemas/bootstrap.py`, `schemas/packs.py`) | `permissions`, `gates`, `catalog`, `packs`, `bootstrap` |

---

## 6. Security, Resilience & Observability

1. **Dual-Mode Primary Authentication, Team Tree vs. Multi-Source Workspaces, Multi-Level Control Center, `TEAM_LEAD` Role & Matrix Authorization (`AD-6`, `AD-14`, `FR-3`, `FR-21`)**:
   - **Mode 1 — Enterprise SSO (`OIDC / OAuth 2.1`)**: Native federation with Keycloak, Microsoft Entra ID, Okta, or Google Workspace, extracting JWT claims (`sub`, `email`, `groups`, `bu`, `team`).
   - **Mode 2 — Autonomous Local Authentication (`Argon2id + TOTP`)**: Enables personal deployment or immediate pilot-team launch without depending on central IT, using `Argon2id` hashing, optional TOTP MFA, and time-limited signed invite links.
   - **Sessions & Revocation**: Short-lived access JWTs (`15 min`) + Refresh Tokens in `HttpOnly / Secure / SameSite=Strict` cookies instantly revocable in Redis.
   - **Team Tree (`org_units`) & Multi-Source Solution Spaces (`workspaces` + `workspace_datasources`) Decoupling**: A team (or sub-team in an $N$-level hierarchical tree) can maintain **multiple `Workspaces`** corresponding to its various software solutions, and **each `Workspace` can attach multiple dedicated `git://` repositories, multiple `jira://` projects, and multiple `confluence://` spaces** (alongside its *Runs* and *Artifacts*).
   - **Unified Multi-Level Control Center (`/workspaces` & `⌘W` Switcher)**: Consolidates on a single **4-tab** screen (*1. `Workflow Runs` & Artifacts*, *2. Dedicated & Shared Sources*, *3. Workflows, Agents & Overrides*, *4. Teams, Members & Governance*) all management of a scope following fractal logic (*Roll-up* / *Drill-down*):
     - **Global Level (`PLATFORM_ADMIN`)**: inspection and administration of 100% of BUs, teams, Workspaces, sources, agents, workflows, and *Runs* across the platform (technical/FinOps metadata of `CONFIDENTIAL_RESTRICTED` Workspaces is visible for operations while their business content stays masked unless explicitly authorized).
     - **BU / Organization Level (`BU_DIRECTOR` / Parent Team Lead)**: consolidated view (*Roll-up*) of all teams, sub-teams, and Workspaces in their organization (supervision of *Runs* as `READ_ONLY_OBSERVER` excluding `CONFIDENTIAL_RESTRICTED`, tracking sources and `[STALE_WARNING]`, management of `SHARED_BU` / `SHARED_TEAM` assets and team overrides).
     - **Team Level (`TEAM_LEAD`) & Solution Level (`Workspace`)**: full operational steering by the Team Lead and contributors (`init-workspace`, `init-user` invitations, `init-datasource` multi-source enrollment, `WORKSPACE` overrides, and *Run* execution).
   - **Matrix Authorization (`AuthorizationEnginePort`)**: Combines position in the `org_units` tree, role on the *Workspace*, the 5 dissociated permissions on the *Federated Catalog* (`DISCOVER`, `EXECUTE`, `READ_SOURCE`, `EDIT`, `ADMIN`), and the access mode on each *Run* (`CONTRIBUTOR_ACTION_REQUIRED` vs. `READ_ONLY_OBSERVER`).
2. **Delegated Identity Vault (*Passthrough Identity Vault* — `NFR-SEC-4`)**:
   - OAuth 2.0 (`3LO`) tokens or personal access tokens (`PAT`) registered by a user during `init-user` for *Passthrough* mode on `git://`, `nexus://`, `confluence://`, and `jira://` are encrypted at rest with **AES-256-GCM** using a per-user derived key (KMS / Vault) and decrypted only in memory inside the worker for the duration of URI resolution.
3. **End-to-End OpenTelemetry Observability, 12-Factor Logging & Decoupled Log Sink (`AD-12`, `AD-23`)**:
   - **W3C OTLP Distributed Traces**: Every HTTP request, SSE event, DBOS workflow/step, Outbox relay, Dramatiq job, SQLAlchemy query, LiteLLM call, and sandbox execution propagates a shared W3C OpenTelemetry `trace_id` (`opentelemetry-sdk 1.31.0`, `opentelemetry-exporter-otlp 1.31.0`, `opentelemetry-instrumentation-fastapi 0.52b0`, `opentelemetry-instrumentation-sqlalchemy 0.52b0`, `opentelemetry-instrumentation-httpx 0.52b0`), systematically included in **RFC 9457** error envelopes.
   - **Unified 12-Factor Logging (JSON stdout)**: All Python processes (API, workers, triggers, scripts, Uvicorn, Dramatiq, DBOS) write exclusively to `stdout` formatted as **1 line = 1 serialized JSON event** (`structlog 26.1.0` unifying stdlib via `ProcessorFormatter`). The level is configurable via `LOG_LEVEL` (default `INFO`) and secrets are systematically redacted (`NFR-SEC-4`).
   - **Decoupled Query Port (`LogSinkQueryPort`)**: Application code is unaware of the log sink at emission time. For monitoring and self-remediation (`LOG_SINK_ALERT`, `POST_ACTION_VERIFICATION`), querying goes through `LogSinkQueryPort`, with the production adapter `ElasticsearchLogSinkAdapter` (`opensearch-py / elasticsearch-py` compatible) and local dev alternative `LokiLogSinkAdapter` (Compose profiles `logs-loki`, `logs-elastic`).
   - **4 Reversibility Invariants & OpenShift Target**: Pure `stdout` emission, standard OTLP traces, business rules (SHA-256, deduplication, cooldown) 100% inside ORCIA, and port-isolated reads. On OpenShift (`restricted` SCC, non-root UID, `readOnlyRootFilesystem: true` containers), collection is delegated to the platform `ClusterLogForwarder` with native JSON parsing (`structuredTypeKey`) and zero log files on pod disk.

---

## 7. 5-Layer Testing Strategy & Platform Unit Coverage (`AD-17`)

Deduplicated: see the source of truth [`docs/testing-strategy.md`](../testing-strategy.md) and [`ARCHITECTURE-SPINE.md#ad-17--5-layer-tests--90-cov-adopted`](./ARCHITECTURE-SPINE.md).

---

## 8. Architecture & Business Model FAQ (Winston)

Deduplicated: see [`faq-architecture-modele-metier.md`](./faq-architecture-modele-metier.md).
