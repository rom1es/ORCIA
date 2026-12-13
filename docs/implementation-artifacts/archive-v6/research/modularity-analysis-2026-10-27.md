# ORCIA: Where and How to Make the Codebase More Modular

> Analysis performed on the codebase of 27/10/2026 (16 stories completed out of 39, roughly 16,500 lines of Python, business logic stored in memory).
> Goal: keep **a single application** (a "modular monolith"), where each part is genuinely separated and replaceable. **No microservices.**

---

## 0. Current State

### 0.1 Three Pairs of Mutually Importing Modules

| Cycle | Where It Occurs | Cause |
|---|---|---|
| `blackboard` ↔ `orchestration` | [blackboard/models.py:L11](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/blackboard/models.py#L11) imports `orchestration.models`; [orchestration/engine.py:L10-L17](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/engine.py#L10-L17) imports `blackboard` | Both modules share their data classes instead of going through an interface |
| `catalog` ↔ `bootstrap` | [catalog/\_\_init\_\_.py:L8](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/catalog/__init__.py#L8) imports `bootstrap.seeder`; `bootstrap/models.py` and `engine.py` import `catalog.models` | **Initial data (seeds)** are placed in `bootstrap`, yet other modules need them |
| `permissions` ↔ `bootstrap` | [permissions/broker.py:L13](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/permissions/broker.py#L13) imports `bootstrap.permission_broker_seeds`; `bootstrap/__init__` imports `permissions` | Same cause |

### 0.2 Code Placed in the Wrong Location
- **`schemas/` (roughly 2,100 lines)**: these are API request and response formats (OpenAPI), yet they live inside the core. This directory imports nearly every core module.
- **`domain/exceptions.py` (377 lines)**: a single error file for the entire core. Every new error requires modifying it.
- **3 singletons created at module load time** in `apps/api` (for example [orchestration.py:L39](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/orchestration.py#L39)). Consequences: services hard to swap in tests, shared state across requests, and inability to wire the real database without modifying routers.
- **Packaging**: a single `pyproject` bundles core, API, and worker. No boundary is enforced by tooling.

---

## 1. Modularity Tracks

For each track: **what it is**, **what it means concretely in ORCIA**, the ✅ pros, ⚠️ cons, and a verdict.

### M1. Eliminate Mutual Imports (One-Way Dependency Direction)
**What it is.** Dependencies flow in one direction only. Initial data (`seeds`) moves back into its own module, and `bootstrap` becomes a simple **assembly module** that nothing imports.

**Concretely.**
- `catalog/seeds.py` and `permissions/seeds.py`: `bootstrap` imports them, never the reverse.
- `blackboard` no longer knows about `orchestration`. It exposes its own types, such as `SnapshotRef` or `StepKey` (generic identifiers), and `orchestration` drives it via a `BlackboardPort`.

✅ Pros
- Modules independently testable, no more circular import errors.
- Prerequisite for all other tracks.
- Short refactoring (a few hours to 1 day).

⚠️ Cons
- Requires a few intermediate types or identifiers instead of shared objects.
- `blackboard` touches 2 sensitive flows (restart from a step, pinned versions): execute with a GitNexus impact analysis and regression tests.

**Verdict: 🟢 Do immediately.**

---

### M2. One Package per Business Domain
**What it is.** Each business domain becomes a distinct `uv` package with an explicit **public API** (`__init__.py` or `api.py`). Everything else is private (`_internal/`).

**Proposed split, based on the current codebase.**

| Package | Contains | Depends On |
|---|---|---|
| `orcia-kernel` | `domain/identifiers`, base errors, FinOps types, clock port | nothing |
| `orcia-permissions` | authentication, RBAC/ABAC, Permission Broker | kernel |
| `orcia-catalog` | federated URI resolution, CAS cache, 4-level overrides | kernel, permissions (port) |
| `orcia-ontology` | 4 levels, impact simulation, promotion | kernel, permissions (port) |
| `orcia-rag` | indexing, RRF, tripartite graph, freshness check | kernel, ontology (port) |
| `orcia-blackboard` | append-only snapshots, drafts, versions | kernel |
| `orcia-gates` | deterministic, AI, and human checks | kernel, LLM and sandbox ports |
| `orcia-orchestration` | engine, YAML validation, run-lock, triggers, sub-workflows | all of the above, **via their ports** |
| `orcia-audit-finops` | audit ledger, costs, circuit breakers | kernel (event subscriber, see M6) |

✅ Pros
- **Physical** boundaries: importing anything undeclared is impossible.
- Clear responsibilities, easier for multiple developers (or AI agents) to work in parallel.
- Per-package tests and coverage, incremental CI (Turborepo for TS, `uv` filters for Python).
- **Prepares for an eventual split into services**, without forcing it.

⚠️ Cons
- More `pyproject.toml` files to maintain, and internal versions to manage (in a `uv` monorepo, everything stays `workspace = true`).
- Risk of **over-splitting**: 9 packages is the upper limit for a small team.
- Imports change everywhere: large diff, competing with in-flight stories.
- Strict mypy must resolve multiple packages.

**Verdict: 🟡 Yes, but incrementally.** Start with 4 packages (`kernel`, `core-domains`, `api`, `worker`), then extract a domain when its size or team justifies it.

---

### M3. Enforce Boundaries with Tooling (`import-linter`)
**What it is.** Architecture rules enforced in CI.
- **Layers**: `apps` → `orchestration` → domains → `kernel`.
- **Independence**: `ontology` and `rag` do not import each other without going through a port.
- **Forbidden**: `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, and `litellm` are forbidden inside `domain/` and `ports/`, exactly as AGENTS.md specifies.

✅ Pros
- Near-zero cost, immediate feedback.
- Automatically enforces the AGENTS.md rule, which is currently enforced by nothing.
- **Works even without M2**: can be enabled immediately on the current directory tree.

⚠️ Cons
- One more tooling dependency, to be recorded in the spine.
- Rules must evolve alongside the split.
- Current cycles will fail CI until M1 is done (known exceptions can be temporarily tolerated).

**Verdict: 🟢 Do immediately, right after M1.**

---

### M4. Put Everything in Its Proper Place (`schemas`, Errors)
**Concretely.**
- `schemas/` moves to `apps/api/src/orcia_api/schemas/`. The core must not know about the API format.
- `domain/exceptions.py` is split: each domain gets its own `errors.py`, and only the base `OrciaDomainError` class stays in `kernel`. Mapping errors to RFC 9457 responses (`error_code` → HTTP) happens in `apps/api` via a registry.

✅ Pros
- The core becomes reusable without HTTP (worker, CLI, MCP server).
- The API can evolve without touching the domain, and the OpenAPI SDK depends solely on `apps/api`.
- End of the shared error file that everyone edits.

⚠️ Cons
- Requires writing conversions between domain objects and API objects (some boilerplate).
- Must verify that SDK generation still produces **0 diff**.

**Verdict: 🟢 Do immediately.**

---

### M5. A Single Assembly Point (Dependency Injection)
**What it is.** No more `build_default_*()` executed at module load time. Services are assembled **once**:
- in `apps/api`: `lifespan`, then `app.state`, then `Depends()`;
- in `apps/worker`: broker `on_startup`.

Adapters (in-memory, SQLAlchemy, cassette, LiteLLM, local or remote sandbox) are **selected via configuration**.

✅ Pros
- It is **the prerequisite to wire real infrastructure** (P1) without modifying routers.
- Isolated tests, no global state.
- Same code in dev (in-memory), CI (testcontainers), and prod.
- Direct preparation for M10 (toggleable modules).

⚠️ Cons
- A bit of wiring code; resist the urge to add a DI framework (`Depends` plus a factory are enough).
- Existing tests relying on singletons will need updating.

**Verdict: 🟢 Do immediately, in `Story 3.1a`.**

---

### M6. Cross-Domain Communication via Events (Outbox Table)
**What it is.** Instead of calling one another directly, domains **publish domain events**, for example:
- `run.step.completed`, `gate.agentic.completed`, `ontology.term.extracted`, `trigger.fired`.

These events are written to a **PostgreSQL outbox table** in the same transaction as the state change. A relay then dispatches them to subscribers:
- `audit_finops` (audit ledger, costs);
- `ontology` (extraction of new concepts);
- real-time notifications (SSE);
- sub-workflow triggers.

✅ Pros
- **Minimal coupling**: orchestration knows nothing about audit, costs, or notifications.
- No lost events if the app crashes between the DB write and dispatch: that is the outbox's job.
- **Fits non-duplication requirements well** (deduplicated `audit_ledger`, Dramatiq workers retrying tasks).
- Adding a feature (a new metric, a Slack integration) no longer requires editing the engine.
- Event names already follow the spine's SSE convention (`<domain>.<entity>.<past_verb>`).

⚠️ Cons
- **Subscribers are updated with slight lag**: the UI or costs may trail by a few milliseconds.
- Harder to debug: requires tracing via `trace_id` and `run_id` (OpenTelemetry is indispensable).
- Event format evolution (`event_version`) must be managed.
- One more table, relay, and monitoring target.
- **Do not overuse**: checks and human arbitration remain **synchronous** calls, as they gate the rest of the run.

**Verdict: 🟡 Yes, before the "autonomy / triggers" Epic (AD-18)**, and only for side effects (audit, costs, notifications, concept extraction).
> If DBOS or Temporal is selected (P2), they already provide part of this mechanism: arbitrate at the same time.

---

### M7. Extension Points (`entry_points` Plugins)
**What it is.** Each extension type has a **stable interface** (a `Protocol`) and a **registry** populated by Python `entry_points`. A plugin is an installable package; modifying the core is no longer required.

| Extension Point | Interface | Examples |
|---|---|---|
| URI connectors | `UriResolverPlugin` | `git://`, `jira://`, `confluence://`, later `sharepoint://`, `gdrive://` (batches 2 and 3) |
| LLM adapters | `LlmGatewayPort` (already exists) | LiteLLM, cassette, direct SDK, sovereign model |
| AI check evaluation lenses | `EvaluationLensPlugin` | `fact_verification`, security, business compliance |
| Sandboxes | `SandboxRuntimePort` | WASM, isolated container, Rust binary |
| Triggers | `TriggerSourcePlugin` | Jira/Git webhook, cron, log sink |
| Step types | `StepExecutorPlugin` | `agent`, `skill`, `sub_workflow`, `human_task` |
| RAG indexers | `IndexerPlugin` | Docling, tree-sitter AST, DB schema |

✅ Pros
- **Matches ORCIA's "federated catalog" positioning**.
- Batches 2 and 3 (new connectors) no longer need to modify the core.
- Client teams can write their own connectors.
- Each plugin is tested standalone with shared **contract tests**.
- Enables selective deployment (without Docling, for example).

⚠️ Cons
- **Public interfaces become a commitment**: versioning, compatibility, deprecations.
- Security surface: a plugin runs in-process (restrict to trusted, signed, explicitly listed plugins).
- Dynamic loading slightly hinders static analysis (mypy; GitNexus sees calls less clearly).
- Risk of freezing an unstable interface too early.

**Verdict: 🟡 Yes, starting with 2 interfaces that already have multiple implementations** (URI connectors and LLM adapters). The others later, once a 2nd real implementation emerges (rule of three).

---

### M8. MCP and Sidecars for Out-of-Process Extensions
**What it is.** For anything **untrusted**, **non-Python** (Rust, Go…), or **heavy**: wire it **out-of-process**, as an MCP server or gRPC sidecar. ORCIA already has an MCP client and server (FR, AD-6).

✅ Pros
- **Real isolation**: a crash or compromise remains contained.
- **Any language**: the right way to introduce Rust (sandbox-runner).
- Independent scaling and deployment; standard protocol, also usable by IDEs.

⚠️ Cons
- Network latency and serialization; failure handling (timeouts, retries, circuit breaker).
- More components to deploy and monitor; inter-service auth to manage.
- Distributed debugging.

**Verdict: 🟡 Only for the sandbox-runner (AD-9)** and third-party tools. Do not apply to internal domains.

---

### M9. Role-Based Deployment (One Image, Multiple Processes)
**What it is.** A single build, multiple roles launched via environment variable:
- `api`;
- `worker-orchestration` (fast, numerous);
- `worker-indexing` (Docling: heavy, CPU/GPU, few);
- `trigger-dispatcher` (cron and webhooks);
- `sandbox-runner` (isolated, networkless).

One **Dramatiq queue per role**.

✅ Pros
- The right benefits of microservices (scaling and resource isolation) **without their complexity**: single codebase, single version.
- Heavy indexing no longer slows down run execution.
- Quantitative SLAs (SSE < 500 ms, cache < 50 ms) are protected.

⚠️ Cons
- A heavier single image (Docling): two variants `slim` and `full` can be built.
- More Compose or Kubernetes configurations, and per-role monitoring.

**Verdict: 🟢 Do as soon as real workers exist** (low cost, high operational payoff).

---

### M10. Config-Toggleable Modules
**What it is.**
- Enable or disable a module via configuration: `ontology`, `rag`, `finops`, `jira`, `confluence`, `autonomy`.
- Disabled modules are swapped for no-op adapters.
- The frontend hides the corresponding screens (module manifest exposed via `/api/v1/shell`).

✅ Pros
- Enables an **"ORCIA Lite"** deployment (pilot, small team, demo) and progressive adoption.
- Smaller production footprint.
- Facilitates onboarding and trials.

⚠️ Cons
- **Combinatorial testing explosion**: must restrict to a few profiles (`lite`, `standard`, `full`).
- Risk of surprising behavior if ontology is disabled, as the PRD places it at the heart of checks (FR-10).
- Debt if flags accumulate without cleanup.

**Verdict: 🟠 Later (post-MVP)**, with 2 to 3 fixed profiles, not arbitrary flags.

---

### M11. Feature-Organized Frontend
**What it is.**
- `apps/web/src/features/<domain>/` (cockpit, inbox, gates, ontology, catalog, finops), each with its own TanStack Query hooks, Zustand stores, and routes.
- `@orcia/ui` remains the shared component library (already isolated).
- `@orcia/api-client` SDK split by OpenAPI tag.

✅ Pros
- Mirrors backend domains; screens loaded on demand.
- Multiple people (or AI agents) can work in parallel on different screens.
- Isolated screens are simpler to test in E2E.

⚠️ Cons
- Requires an inter-feature import rule (ESLint `boundaries` or `dependency-cruiser`).
- Risk of duplicating hooks: share via `features/shared`.

**Verdict: 🟢 Establish starting in the UI Epic** (the current `app/` structure already lends itself to this).

---

### What **Not** to Do

| Track | Why Not |
|---|---|
| **Microservices per domain** | Distributed transactions, append-only Blackboard integrity, pinned versions, and replay from a step become very hard; operational cost wildly out of proportion for a small team. |
| **One database per domain** | Breaks joins needed by ontology, RAG, and permissions (recursive queries, RBAC filtering in RAG). Prefer **one PostgreSQL schema per domain** in the same database if separation is desired. |
| **A dependency injection framework** | `Depends` plus a factory are sufficient; it would just be extra magic. |
| **Plugins everywhere right now** | Interfaces frozen too early, compatibility cost. |

---

## 2. What Modularity Gains and What It Costs

| Dimension | Today | With M1 through M7 |
|---|---|---|
| Adding a connector (`sharepoint://`) | Modify `catalog` and `bootstrap` | One installed plugin |
| Wiring the real database | Modify all routers | Select adapter in configuration |
| Testing a domain standalone | Hard (cycles, singletons) | Native |
| Parallel work (humans or AI agents) | Frequent conflicts (`schemas/`, `exceptions.py`) | Per package or feature |
| Introducing Rust | No entry point | Port, plus sidecar or MCP |
| Mental or cognitive load | One large block | **Higher initially**: more packages, interfaces, and events |
| Debugging | Direct calls | Harder on the event side (OpenTelemetry indispensable) |

---

## 3. Recommendations and Implementation Order

| Phase | Tracks | Timing | Effort | Ticket |
|---|---|---|---|---|
| **A. Clean Up** | **M1** (cycles), **M4** (`schemas` and errors), **M5** (assembly point), **M3** (`import-linter`) | Immediately, in the end-to-end walking skeleton | ~3 to 5 days | `Story 3.1a` (Step 0, prior refactoring) |
| **B. Structure** | **M2** into 4 packages (`kernel`, `core`, `api`, `worker`), migration to `uv` | Alongside P3/P4 (stack alignment) | ~2 to 3 days | `action_item` |
| **C. Operate** | **M9** (roles and queues), **M11** (feature-based frontend) | As soon as real workers and UI Epic start | ~2 days each | Integrated into relevant stories |
| **D. Open Up** | **M6** (outbox events), **M7** (connector and LLM plugins) | Before Autonomy & Triggers Epic (AD-18), after durable engine choice (P2) | ~1 week | Dedicated `Story N.Ma` |
| **E. Isolate** | **M8** (sandbox-runner, possibly in Rust) | AD-9 rework | ~1 to 2 weeks | Dedicated `Story N.Ma` |
| **F. Package** | **M10** (`lite`, `standard`, `full` profiles) | Post-MVP | — | Backlog |

> [!IMPORTANT]
> Phases **A** and **B** have the best payoff-to-effort ratio and are **prerequisites** for everything else: they must happen before adding new features.

> [!WARNING]
> M1 touches `orchestration/engine.py` and `blackboard/` (critical flows: restart from a step, pinned versions). Run `gitnexus impact` upstream (`direction: upstream`) and **warn if risk is HIGH or CRITICAL**, as required by AGENTS.md.

## 4. Decisions to Make
1. Starting granularity: **4 packages** (recommended) or full split into 9?
2. Cross-domain events: **in-house outbox** or mechanism from the selected durable engine (DBOS or Temporal, see P2)?
3. Plugins: **in-process** (`entry_points`, trusted plugins) and **out-of-process** (MCP, third-party or non-Python plugins), as proposed?
4. Data separation: **one PostgreSQL schema per domain** in the same DB, or everything in `public`?
