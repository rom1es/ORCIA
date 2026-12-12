# Spine Context — Verbatim Sections

> Verbatim detail moved from `ARCHITECTURE-SPINE.md` on 2026-11-27 (baseline `bf44884`). The condensed binding form lives in the spine; this file is the full rationale.

## Design Paradigm

ORCIA adopts a **Hexagonal Modular Monolith (Ports & Adapters) paradigm coupled with a Transactional Durable Orchestration Engine on PostgreSQL 18 (`DBOS Transact`)**, structured inside a **TypeScript + Python Hybrid Monorepo**:

1. **Presentation Boundary (`apps/web` + `packages/ui`)**: **Pure SPA application `Vite 6 + TanStack Router v1` (TypeScript, React 19)** (`apps/web`) strictly confined to a **static reactive client UI role (served by `nginx:alpine` in production, zero Node.js/RSC/BFF server, zero direct DB access)** and organized by **feature (`apps/web/src/features/<domain>/`: `cockpit`, `inbox`, `workspaces`, `catalog`, `ontology`, `gates`, `finops`, `admin`, `M11`)** assembling typed routes (`validateSearch` Zod + `QueryClient` loaders), `i18n`, and state on top of the isolated Design System library **`packages/ui` (`@orcia/ui`)**, which exclusively hosts semantic CSS tokens and all **Direction C** UX/UI components (*Executive Slate Sidebar* `#0F172A` with 7 RBAC modules + *Crisp Light Workspace* `#F8FAFC` + *Agent Assistant Dock*). `apps/web` exclusively consumes `@orcia/ui`, the typed client `packages/api-client` (split by OpenAPI tag) generated from `apps/api`'s OpenAPI 3.1 schema, and a unified Server-Sent Events (SSE) stream; `packages/ui` remains pure (zero network calls, zero dependency on `@tanstack/react-router` or `@orcia/api-client`).
2. **Application Kernel & Modular Monolith (`packages/orcia-kernel`, `packages/orcia-core`, `apps/api` & `apps/worker` in a 4-package `uv` workspace)**: **Python 3.12+ backend (FastAPI + Pydantic v2 + SQLAlchemy 2.1 Asyncio)** structured as a strictly acyclic graph (`AD-19`): `orcia-kernel` (UUIDv7 identifiers, `OrciaDomainError`, FinOps primitives, clock) $\leftarrow$ 8 bounded domains in `orcia-core` (`permissions`, `catalog`, `ontology`, `rag`, `blackboard`, `gates`, `audit_finops`, `orchestration`, each equipped with its own `errors.py` and `seeds.py`, with zero cycles) $\leftarrow$ `apps/api` (which solely owns HTTP/OpenAPI schemas `orcia_api/schemas/` and the RFC 9457 mapping table) and `apps/worker`. Boundaries are enforced in CI by **`import-linter`**. A **single Composition Root** instantiates services (`lifespan` $\rightarrow$ `app.state` $\rightarrow$ `Depends()` in `apps/api`; `on_startup` in `apps/worker` — zero singletons instantiated on module import).
3. **Transactional Durable Execution, Event Outbox & Role-Based Deployment (`DBOS Transact` + `apps/worker`)**: The durable orchestration engine relies on **DBOS Transact (`dbos` on PostgreSQL 18)** to transactionally persist every step transition (`@DBOS.workflow`, `@DBOS.step`), handle multi-week human pauses (`DBOS.recv`), webhook wakeups, non-destructive *Replay* from step $N$ (`DBOS.fork_workflow`), scheduled triggers (`@DBOS.scheduled`), and sub-workflows (`SUB_WORKFLOW <= 3`). Cross-domain side effects (`audit_finops`, `ontology` extraction, SSE notifications, sub-workflows) flow through a **PostgreSQL transactional Outbox table** (`AD-19`), and a single image is deployed across **5 process roles** (`api`, `worker-orchestration`, `worker-indexing` dedicated to `Docling`, `trigger-dispatcher`, and `sandbox-runner` out-of-process via MCP/gRPC).

```mermaid
flowchart TD
    subgraph Web["apps/web (Vite 6 + TanStack Router v1 — Pure Feature-Based SPA)"]
        Routes["src/features/<domain> + Typed Routes + i18n (FR/EN)"]
        State["TanStack Query v5 + Zustand v5 + SSE Client"]
    end

    subgraph DesignSystem["packages/ui (@orcia/ui)"]
        DS["Direction C Design System (CSS Tokens + Shell + Cognitive Components)"]
    end

    subgraph Contracts["packages/api-client"]
        OAS["OpenAPI 3.1 TypeScript SDK (Split by OpenAPI Tag)"]
    end

    subgraph Backend["Python 3.12+ Modular Monolith (4 uv packages + import-linter + OpenTelemetry)"]
        API["apps/api (Composition Root lifespan/Depends + orcia_api/schemas + SSE + CAS Proxy)"]
        Worker["apps/worker (Roles: worker-orchestration DBOS | worker-indexing Docling | trigger-dispatcher)"]
        subgraph Core["packages/orcia-core (8 Acyclic Domains + Ports + entry_points Plugins)"]
            Orch["orchestration (DBOS Engine, JIT Step, Fork Replay & Outbox Publisher)"]
            BB["blackboard (Append-Only JSONB Snapshots, Memlog & BlackboardPort)"]
            Onto["ontology (4-Level Graph & Translator)"]
            Cat["catalog (URI Resolver Plugins, seeds.py, 4-Layer Overrides & BMAD)"]
            RAG["rag (Hybrid pgvector halfvec + PG18 tsvector RRF + Staleness)"]
            Gate["gates (2-Tier SandboxPort, Agentic Lens DAG, Human)"]
            Perm["permissions (RBAC/ABAC Port, seeds.py & Permission Broker)"]
            Fin["audit_finops (Outbox Subscriber: Token/Step Ledger & OTel Trace)"]
        end
        Kernel["packages/orcia-kernel (UUIDv7, OrciaDomainError + Transient/Functional Taxonomy, ConnectorPort, ClockPort)"]
        PackSDLC["packages/orcia-pack-sdlc (SDLC business pack: BMAD, git/jira/confluence connectors, FR-13 policy, code/Jira indexers — AD-20)"]
    end

    subgraph Infra["Infrastructure, Unified Storage & Sandbox Sidecar"]
        PG[("PostgreSQL 18 + pgvector 0.8 + DBOS Schema + Outbox Table")]
        Redis[("Redis 7 (SSE Pub/Sub + SET NX Presence Locks + Dramatiq Queues)")]
        CAS[("S3 / SeaweedFS Object Storage (CAS SHA-256 Apache-2.0)")]
        Sandbox["sandbox-runner Sidecar (MCP/gRPC — T1: wasmtime-py < 5s | T2: gVisor < 60s)"]
    end

    Routes --> DS
    Routes --> State
    State --> OAS
    OAS --> API
    API --> Core
    Worker --> Core
    Core --> Kernel
    PackSDLC -->|entry_points orcia.connectors / step_executors / workflow_policies / indexers| Core
    API --> Redis
    Worker --> PG
    Core --> PG
    Cat --> CAS
    API --> CAS
    Gate --> Sandbox
```

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| **Naming (Python Backend)** | Modules, files, and functions in `snake_case`; Pydantic/SQLAlchemy classes and Protocols in `PascalCase`; constants in `UPPER_SNAKE_CASE`. |
| **Naming (TypeScript Frontend)** | React components in `PascalCase` (`BriefingCard.tsx`); hooks in `camelCase` prefixed with `use` (`useRunStream.ts`); Zustand stores in `use<Domain>Store.ts`. |
| **Naming (Database)** | Plural tables in `snake_case` (`workflow_runs`, `blackboard_snapshots`, `ontology_concepts`); primary keys `id` in **UUIDv7** format generated application-side (`uuid-utils` in Python / `uuidv7` in TypeScript) and stored in a native PostgreSQL 18 `uuid` column. |
| **Naming (SSE Events)** | Lowercase `<domain>.<entity>.<past_verb>` format: `run.step.paused`, `task.claim.locked`, `gate.agentic.completed`, `ontology.term.extracted`. |
| **Data Formats & Dates** | All dates in UTC ISO-8601 (`YYYY-MM-DDTHH:mm:ss.sssZ`); FinOps amounts in `numeric(12, 6)` USD; content digests in hexadecimal `sha256:<64-hex>`. |
| **API Error Envelope** | **RFC 9457 Problem Details** format (`type`, `title`, `status`, `detail`, `instance`, `error_code`, `trace_id`, `permission_broker_hint`). |
| **State Management & Mutations** | Server state managed exclusively by **TanStack Query v5** (invalidated in real time by SSE events); Cockpit UI state (open panels, `READ_ONLY_OBSERVER` vs. `CONTRIBUTOR_ACTION_REQUIRED` mode, mobile tab) in **Zustand v5**. |
| **Observability & Logs** | Distributed **OpenTelemetry** traces (`W3C TraceContext traceparent` via OTLP exporter) and unified 12-factor JSON logging on `stdout` (**Structlog** unifying stdlib via `ProcessorFormatter`), correlated by `trace_id`, `span_id`, `workspace_id`, `run_id`, and `step_id`, queryable via `LogSinkQueryPort` (`AD-12`, `AD-23`). |
| **Testing & Verification (`AD-17`)** | Unit tests under `tests/unit/` ($\ge 90\%$ coverage on `orcia-kernel` and `orcia-core`), hexagonal guardrail `import-linter`, integration under `tests/integration/` (`testcontainers` PG18/Redis/SeaweedFS), contracts under `tests/contract/` (`schemathesis`), and E2E under `apps/web/e2e/` (`Playwright`). |

## Hybrid Monorepo Directory Tree (`orcia/`)

```text
orcia/
  apps/
    web/                          # Vite 6 + TanStack Router v1 (pure SPA) — Assembly, Typed Routing, Features, i18n (FR/EN) & State
      src/
        routes/                   # Lightweight typed route wiring (__root.tsx, cockpit, inbox, workspaces, catalog, ontology, gates, finops, admin)
        features/                 # Autonomous business modules (cockpit/, inbox/, workspaces/, catalog/, ontology/, gates/, finops/, admin/)
        i18n/                     # Zero-debt typed dictionary (locales/fr.ts, locales/en.ts, I18nProvider)
        hooks/                    # useSseStream, useClaimLock, useAdaptiveGate
        stores/                   # Global Zustand stores (presenceStore, scopeStore)
    api/                          # uv Package #3: FastAPI HTTP (lifespan + Depends) + Server-Sent Events (/api/v1/events/stream)
      src/orcia_api/
        main.py                   # Single Composition Root (lifespan -> app.state, zero import-time singletons)
        schemas/                  # Per-domain Pydantic v2 HTTP/OpenAPI contracts (moved out of orcia-core)
        routers/                  # Per-domain REST endpoints + CAS proxy + OpenAPI 3.1 export
        middleware/               # OIDC Auth, RBAC Guard, Presence Lock Guard, OpenTelemetry & RFC 9457 registry
        sse/                      # SSE broker backed by Redis Pub/Sub
    worker/                       # uv Package #4: DBOS durable workflows, Outbox Relay & heavy Docling workers
      src/orcia_worker/
        main.py                   # Single worker Composition Root (roles: worker-orchestration, worker-indexing, trigger-dispatcher)
        actors/                   # step_runner, agent_executor, gate_evaluator, outbox_relay, docling_indexer, trigger_dispatcher
  packages/
    ui/                           # Dedicated Design System (@orcia/ui) — Direction C CSS Tokens & pure UX/UI Components
      src/
        styles/                   # tokens.css (Exclusive Direction C semantic tokens)
        primitives/               # Accessible primitives (StatusBadge, HumanLedAnchorCard, AutonomousExecutionBadge, buttons, panels)
        shell/                    # Direction C Shell (AppShell, GlobalSidebar, ScopeSwitcher ⌘W, AssistantDock)
        cockpit/                  # Tri-pane Cockpit, Blackboard Canvas
        cognitive/                # BriefingCard (4 blocks), ChunkedArtifactReviewer, TieBreakMatrixModal
        inbox/                    # UnifiedNotificationInbox, PresenceLockBadge (< 500ms)
        workspaces/               # WorkspaceControlCenter (4 tabs: Runs, Sources, Workflows/Agents, Team)
        ontology/                 # OntologyGraphViewer (4 levels), TermPromotionDrawer
    orcia-kernel/                 # uv Package #1: Pure fundamental kernel (0 external dependencies, verified by import-linter)
      src/orcia_kernel/
        ids.py                    # UUIDv7 primitives, ScopeLevel, SHA-256 digests
        enums.py                  # Shared enums (WorkflowExecutionRegime, WorkflowStepType, WorkflowCriticality)
        errors.py                 # OrciaDomainError base class (without domain-coupled subclasses)
        events.py                 # DomainEvent envelope & TransactionalOutboxPort contract
        ports.py                  # Cross-cutting Protocol interfaces (BlackboardPort, LLMPort, ObjectStoragePort, SandboxPort, ClockPort, ConnectorPort, SecretProviderPort, ResourceLeasePort, ContextSourcePort)
    orcia-core/                   # uv Package #2: Encapsulated business domains (public __init__.py + private _internal/) & Adapters
      src/orcia_core/
        orchestration/            # Run state machine (DBOS), JIT Step Hydrator, Tri-Modal, Sub-Workflows, Fork Replay, errors.py
        blackboard/               # Immutable JSONB snapshots, Step Memlog, human anchors, errors.py
        catalog/                  # URI resolver via entry_points (db://, git://, nexus://, orcia://), 4-Layer Overrides, seeds.py, errors.py
        ontology/                 # 4-level engine (recursive CTEs, Outbox event extractor, profile translator), errors.py
        rag/                      # Hybrid pgvector halfvec(1024) + PG18 tsvector (RRF) search & [STALE_WARNING] detector, errors.py
        gates/                    # 2-Tier Sandbox client (MCP/subprocess), LiteLLM Orthogonal Lens DAG, human gates, errors.py
        permissions/              # Granular RBAC/ABAC & Permission Broker (YAML/Markdown KB), seeds.py, errors.py
        audit_finops/             # Append-only Outbox Ledger subscriber, token cost calculation, circuit-breaker & OpenTelemetry, errors.py
        bootstrap/                # Governed bootstrap orchestrator aggregating catalog/seeds.py and permissions/seeds.py
        db/                       # SQLAlchemy 2.1 async session (asyncpg), domain_events_outbox table & shared repositories
    orcia-pack-sdlc/              # uv Package #5 (AD-20): SDLC business pack — git/jira/confluence/nexus connectors, BmadSkillPackAdapter, FR-13 policy, sdlc.* markers, code/Jira indexers, tripartite graph
    api-client/                   # TypeScript package auto-generated from OpenAPI 3.1 (apps/api/src/orcia_api/schemas)
  infra/
    docker/                       # Dev Docker Compose (PostgreSQL 18 + pgvector, Redis 7, SeaweedFS S3, 5 container roles)
    sandbox/                      # Python sandbox-runner (Tier 1 Wasmtime-py < 5s & Tier 2 gVisor/Podman < 60s)
  docs/                           # BMAD Documentation (Brief, PRD, UX, Architecture Spine, Architecture Doc)
  pyproject.toml                  # Multi-package uv Python workspace (orcia-kernel, orcia-core, orcia-api, orcia-worker) + import-linter
  pnpm-workspace.yaml             # TypeScript workspace managed by pnpm + Turborepo
  turbo.json
```

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
| --- | --- | --- |
| **FR-1** — Dynamic Workflow Instantiation and Execution (JIT & Bimodal) | `packages/orcia-core/orchestration` + `apps/worker` | `AD-2`, `AD-5`, `AD-13`, `AD-14`, `AD-19` |
| **FR-2** — Mandatory Prior Human Input (*Human Anchors*) | `packages/orcia-core/blackboard` + `packages/ui/src/cockpit` | `AD-1`, `AD-3`, `AD-19` |
| **FR-3** — Prohibition of Silent Arbitrary Choices & *Human Arbitration* | `packages/orcia-core/orchestration` + `TieBreakMatrixModal` | `AD-2`, `AD-3`, `AD-13` |
| **FR-4** — Mandatory 4-Part *Review Briefing* (fed by Step Memlog) | `packages/orcia-core/gates` + `BriefingCard` | `AD-10`, `AD-11`, `AD-13` |
| **FR-5** — *Chunked Approval* and Granular Co-Editing | `packages/orcia-core/blackboard` + `ChunkedArtifactReviewer` | `AD-2`, `AD-3`, `AD-11` |
| **FR-6** — *Upstream Challenge*, Tripartite Arbitration, and Targeted *Replay* | `packages/orcia-core/orchestration` + `packages/orcia-core/blackboard` | `AD-2`, `AD-8`, `AD-19` |
| **FR-7** — *Unified Notifications Inbox* and `< 500ms` Locking (*Claim*) | `apps/api/src/orcia_api/sse` + `packages/ui/src/inbox` | `AD-4`, `AD-19` |
| **FR-8** — Strict Separation `READ_ONLY_OBSERVER` vs. `CONTRIBUTOR_ACTION_REQUIRED` | `apps/api/src/orcia_api/middleware` + `packages/orcia-core/permissions` | `AD-4`, `AD-6`, `AD-19` |
| **FR-9** — Cross-Role and Cross-Agent Question Routing | `packages/orcia-core/orchestration` + `apps/api/src/orcia_api/sse` | `AD-2`, `AD-4`, `AD-19` |
| **FR-10** — Federated URI Resolution (`db://`, `git://`, `nexus://`, `orcia://`) & BMAD Packs | `packages/orcia-core/catalog` | `AD-5`, `AD-6`, `AD-14`, `AD-19` |
| **FR-11** — Version Pinning (`run-lock.json`), 4-Level Overrides, and `SHA-256` CAS Cache | `packages/orcia-core/catalog` | `AD-5`, `AD-14`, `AD-19` |
| **FR-12** — 4-Level *Ontology* Hierarchy and Conflict Detection | `packages/orcia-core/ontology` | `AD-7`, `AD-19` |
| **FR-13** — Streaming Ontological Extraction and Promotion Governance | `packages/orcia-core/ontology` + `packages/ui/src/ontology` | `AD-7`, `AD-19` |
| **FR-14** — Ontology-Driven Typing of the *Blackboard* and *Artifact Templates* | `packages/orcia-core/blackboard` + `packages/orcia-core/ontology` | `AD-2`, `AD-7`, `AD-19` |
| **FR-15** — Profile Semantic Translation (*Human Profile*) | `packages/orcia-core/ontology` + `packages/ui/src/cockpit` | `AD-7`, `AD-19` |
| **FR-16** — Multi-Source RAG Querying with Version Traceability | `packages/orcia-core/rag` | `AD-5`, `AD-8`, `AD-19` |
| **FR-17** — Documentary Staleness Detection (`[STALE_WARNING]`) | `packages/orcia-core/rag` + `apps/worker` | `AD-8`, `AD-19` |
| **FR-18** — *Deterministic Gates* in 2-Tier Isolated Sandbox (`< 5s` / `< 60s`) | `packages/orcia-core/gates` + `infra/sandbox` | `AD-9`, `AD-19` |
| **FR-19** — *Agentic Gates* with *Model Orthogonality* and Lens DAG | `packages/orcia-core/gates` (via LiteLLM) | `AD-10`, `AD-19` |
| **FR-20** — Cross-Cutting Alignment Check (Step $N$ vs. Step 1) and *Pattern Drift* | `packages/orcia-core/gates` | `AD-9`, `AD-10`, `AD-19` |
| **FR-21** — *Human Gates* with Adaptive Policies (`mandatory`, `risk`, `sampling`) | `packages/orcia-core/gates` | `AD-11`, `AD-19` |
| **FR-22** — Anti-Mechanical-Approval Guardrail (*Rubber-Stamping* `< 15s`) | `packages/orcia-core/gates` + `packages/ui/src/cognitive` | `AD-11`, `AD-12`, `AD-19` |
| **FR-23** — End-to-End Immutable Audit Ledger & OpenTelemetry | `packages/orcia-core/audit_finops` | `AD-12`, `AD-19`, `AD-23` |
| **FR-24** — *FinOps* Dashboard and Budget Circuit Breaker | `packages/orcia-core/audit_finops` + `apps/web/src/features/finops` | `AD-12`, `AD-19` |
| **FR-25** — Discovery and Controlled Invocation of *Skills*, *MCP*, and BMAD Packs | `packages/orcia-core/catalog` + `packages/orcia-core/gates` | `AD-5`, `AD-9`, `AD-10`, `AD-14`, `AD-19` |
| **FR-26** — Conversational Workflow Creation Assistant | `packages/orcia-core/orchestration` + `packages/ui/src/cockpit` | `AD-1`, `AD-2`, `AD-19` |
| **FR-27** — Granular Catalog RBAC and *Permission Broker* | `packages/orcia-core/permissions` + `apps/web/src/features/gates` | `AD-6`, `AD-12`, `AD-15`, `AD-19` |
| **FR-28** — Initialization & Governed Self-Bootstrapping System Workflows (`orcia://system/bootstrap/*`) | `packages/orcia-core/bootstrap` + `packages/orcia-core/orchestration` + `packages/orcia-core/catalog` | `AD-6`, `AD-8`, `AD-9`, `AD-10`, `AD-16`, `AD-19` |
| **FR-29** — Autonomous Execution Under Contract, Idempotent Event Triggers (`SetWorkflowID`, Webhooks, Log Sink, Cron), Post-Action Closed Loop & Post-Hoc Audit | `packages/orcia-core/orchestration` + `apps/api/src/orcia_api/routers/triggers` + `apps/worker` | `AD-3`, `AD-5`, `AD-6`, `AD-11`, `AD-12`, `AD-13`, `AD-18`, `AD-19`, `AD-23` |
| **FR-30** — Fractal Workflow Nesting (`Sub-Workflows` & `Workflow-as-Agent`, depth $\le 3$) | `packages/orcia-core/orchestration` + `packages/orcia-core/blackboard` + `packages/orcia-core/catalog` | `AD-2`, `AD-5`, `AD-12`, `AD-18`, `AD-19` |
| **PRD FR-13** — `Intention -> Code` Discipline (SDLC pack, `orcia.workflow_policies` plugin) | `packages/orcia-pack-sdlc` | `AD-18`, `AD-19`, `AD-20` |
| **NFR-EXT-1 / NFR-ISO-1** — Connector added without modifying Core; Core runnable without SDLC pack | `packages/orcia-kernel` (`ConnectorPort`) + `entry_points` registries + CI job `core-without-sdlc` | `AD-5`, `AD-19`, `AD-20` |
| **NFR-SEC-4** — Zero secrets in tables or logs (canary secret) | `packages/orcia-kernel` (`SecretRef`, `SecretProviderPort`) + `orcia_core/observability` | `AD-6`, `AD-12`, `AD-23` |
| **NFR-OBS-1** — 12-factor JSON stdout logging, configurable log sink, and OTel OTLP traces | `packages/orcia-core/observability` + `apps/api` + `apps/worker` | `AD-12`, `AD-23` |
| **CAP-190** — Reliable AI Models Hub, 0-token discovery, real connectivity test, and real embeddings (`EmbeddingPort`) | `packages/orcia-core/rag` + `apps/api/src/orcia_api/routers/ai_models_hub.py` + `apps/web/src/features/admin/ai-models` | `AD-8`, `AD-16`, `AD-21`, `AD-24` |
| **FR-33 / CAP-070..076, CAP-260** — Unified `"Mon Assistant"` Turn Engine (`AssistantTurnEngine`), fixed `N1–N5` phases, single-process Redis Streams turn hosting, 2-dialect governed tool loop, Mode A 3-level governance, server `EvidenceTable`/`CitationGuard`, `assistant.ask` MCP & DNS-pinned SSRF | `packages/orcia-core/orchestration` + `packages/orcia-core/agents` + `packages/orcia-core/ports` + `apps/api/src/orcia_api/routers/assistant*` + `apps/web/src/features/inbox` | `AD-2`, `AD-3`, `AD-15`, `AD-19`, `AD-21`, `AD-24`, `AD-25` |

## Deferred

1. **Multi-Region Kubernetes Topology & Active-Active High Availability**: Deferred post-MVP. The MVP targets a standard containerized deployment (Docker Compose / single-region Kubernetes cluster with 5 container roles `api`, `worker-orchestration`, `worker-indexing`, `trigger-dispatcher`, `sandbox-runner` on managed PostgreSQL 18, Redis 7, and SeaweedFS).
2. **Native Bidirectional API Connectors to ServiceNow / Jira IAM (`OQ-2`)**: Deferred to V1.1. For the MVP, the *Permission Broker* relies on the declarative Permissions Knowledge Base (Markdown + YAML Frontmatter) and generates pre-filled links and traceable instructions.
3. **External Dedicated Graph Engine (Neo4j / Memgraph)**: Deferred until Ontology volume exceeds `1,000,000` concepts/relations, as indexed PostgreSQL 18 recursive CTEs deliver `< 15ms` latency without operational overhead.
4. **Character-by-Character Real-Time Collaborative Editing (CRDT / Yjs)**: Not required for MVP (see PRD §5 Non-Goals). Per-task/section atomic locking (`AD-4`) and *Chunked Approval* (`AD-11`) suffice and guarantee unambiguous author attribution for auditing.
5. **ParadeDB `pg_search` Extension (Tantivy BM25 with global IDF)**: Deferred until a Workspace's RAG corpus exceeds `5,000,000` chunks with measured lexical Recall@10 degradation; for MVP, native PostgreSQL 18 (`tsvector` weighted via `setweight` A/B/C/D + `GIN` index + `ts_rank_cd`) fused by RRF (`k=60`) with `pgvector` `halfvec(1024)` avoids the AGPL-3.0 license, physical read-replica restrictions, and maintaining a custom PostgreSQL image.
6. **Dynamic Module Activation Profiles (`M10`: `lite`, `standard`, `full`)**: Deferred to Phase F (post-MVP) unless a lightweight edition or segmented commercial offering is needed; separation into Outbox events (`M6`) and plugins (`M7`) prepares for this evolution without inflating the MVP CI test matrix.
7. **Rust Acceleration and Isolation Components (`orcia-sandbox-runner`, `jsonschema-rs`, `cedarpy`)**: Deferred and logged as an `action_item` for later evaluation; for MVP, Tier 1 sandbox relies on `wasmtime-py` and RBAC validators/evaluators remain in pure Python behind their respective ports (`SandboxPort`, `AuthorizationEnginePort`).
8. **Graphical Mode B Studio for `"Mon Assistant"` (`ACTION_ITEM-26.1`, `R2`):** Deferred outside Epic 26. Mode A 3-level declarative text overrides (`TEAM -> WORKSPACE -> USER`) govern `N2–N5` within the fixed `N1–N5` constitutional topology; a graphical `@xyflow/react` editor with dedicated persistence may be revisited if demand is confirmed (amending `FR-33` / `UJ-17` via `bmad-correct-course`).
9. **Legacy `/three-speed/*` Compatibility Strangler Facade (`ACTION_ITEM-26.2`, `R4`):** Deferred unless an external non-SPA consumer emerges. `apps/web` is the sole consumer and cuts over atomically to `/api/v1/assistant/turns*` in Story `26.7` while obsolete routes are deleted directly per story.
10. **Redis Assembled-Prompt Cache & Outbox Invalidation Consumer (`ACTION_ITEM-26.3`, `R6`):** Deferred under the measure-first policy (`FR-33` / Story `10.2` amendment). SQL prompt-assembly `p95` and Speed 1 `TTFT p95 < 1.2 s` are measured directly first; Redis prompt caching is restored only if measured SQL assembly `p95 > 50 ms`.
11. **Native Gemini REST `functionCall` & Non-`/v1` Ollama Tool-Calling Parsers (`ACTION_ITEM-26.4`, `R7`):** Deferred outside Epic 26. All 3 text/reasoning streaming adapters remain active (`CAP-076`), while native tool calling covers `openai_compatible` (`/v1`) and `anthropic`; native Gemini REST and non-`/v1` Ollama default to `supports_tools=false`.
12. **PG18 & Admin UI Dynamic SSRF Allowlist Management (`ACTION_ITEM-26.5`, `R8`):** Deferred outside Epic 26. Private/on-prem LLM host allowlisting relies on ops-managed environment variable `ORCIA_LLM_ALLOWED_PRIVATE_HOSTS` plus DNS resolution pinning (`AD-21` Rule 7).
