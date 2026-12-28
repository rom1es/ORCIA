# ORCIA — Orchestration of Processes, Context, and Intelligent Agents

**ORCIA** is an orchestration platform for AI agents, reusable skills (*Skills*), and human-governed business processes.

Designed for engineering and business teams (developers, architects, DevOps, project managers, and IT leadership), ORCIA integrates generative AI into enterprise workflows in a structured, traceable, and secure manner without ever turning AI into an uncontrolled autonomous "black box".

---

## 1. What Concrete Problems Does ORCIA Solve?

When an organization deploys AI across a team or department, it quickly runs into four major challenges that ORCIA addresses directly:

### 1.1. Avoiding the "Black Box" Effect Through Human Validation and Source Traceability
- **The problem**: AI assistants must not generate long documents or code without explaining their choices, citing their exact sources, or allowing humans to frame structural decisions before generation.
- **ORCIA's answer**:
  - Every AI response or deliverable includes **explicit, verifiable citations** pointing back to enterprise documents, tickets, or source files.
  - Strategic decisions (business objectives, architectural choices, trade-offs between options) remain **explicitly validated by a human**.
  - Each process step can run automated checks (format validation, test execution, cross-review by a second AI model) before being presented for human approval.

### 1.2. Organizing Work Around Workspaces Connected to Enterprise Tools
- **The problem**: Project context is scattered across multiple tools (code repositories, documentation wikis, issue trackers, databases), and teams waste time copying and pasting context into isolated AI chats.
- **ORCIA's answer**:
  - Work is organized into **Workspaces** dedicated to a product, project, or team.
  - Each Workspace connects directly to enterprise sources: **Git** repositories, **Confluence** spaces, **Jira** projects, **database** schemas, and external tools exposed via the **MCP** (*Model Context Protocol*) standard.
  - A shared business and technical glossary aligns terminology between business stakeholders and engineering teams, from the enterprise level down to each project workspace.

### 1.3. Clearly Structuring Usage: Assistant, Agents, Skills, and Processes
- **The problem**: In most tools, everything gets mixed into ad-hoc prompts copied from user to user—hard to maintain, test, and share.
- **ORCIA's answer**: ORCIA separates four complementary building blocks:

| Concept                      | Concrete Role for the Team                                                                                                                       | Example Usage                                                                                              |
| :--------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------- |
| **Conversational Assistant** | Everyday partner to explore workspace sources, ask questions with verified citations, draft notes, and collaborate in shared folders.            | "Summarize the impact of this Jira ticket on our billing API, citing the relevant documentation and code." |
| **Agents**                   | Specialized roles equipped with precise domain instructions, a defined action boundary, and controlled access to workspace tools.                | *Software Architect* Agent, *Business Analyst* Agent, *Security Auditor* Agent.                            |
| **Skills**                   | Atomic, testable, and reusable capabilities shared across multiple agents or processes (code analysis, business rule checks, schema generation). | *Verify OpenAPI Contract Compliance* Skill, *Extract Ticket Acceptance Criteria* Skill.                    |
| **Processes**                | Orchestrated step chains combining human work, agent runs, skill executions, and validation gates up to deliverable publication.                 | *Transform a Functional Ticket into a Validated Tech Spec* Process, *Release Readiness Review* Process.    |

### 1.4. Controlling Security and AI Model Costs
- **The problem**: Granting AI access to enterprise systems raises data-leakage risks, unauthorized writes to production tools, and runaway token spend.
- **ORCIA's answer**:
  - **Role- and scope-based access control**: Read, edit, execute, and admin permissions are managed granularly across the organizational hierarchy (Global Platform, Business Unit / Department, Team, Workspace). Users only see and query sources they are authorized to access.
  - **Protection of secrets and external writes**: API keys and access tokens are encrypted in the database. Any write to an external tool (such as updating a Jira ticket or publishing a document) is staged as a draft and requires approval before execution.
  - **Isolated execution (*Sandbox*)**: Technical checks, validation scripts, and test suites execute inside isolated environments with no unauthorized network access.
  - **Cost and quota tracking**: A dedicated dashboard tracks real-time AI model usage per workspace, team, and process, enforces budget caps, and routes sensitive data to locally hosted models.

---

## **2\. Functional Overview (The 9 Navigation Entries)**

The ORCIA web interface is organized around a 4-zone shell with **9 navigation entries**, paired with global quick search (⌘K / Ctrl+K), a unified workspace selector, and a bottom-left account menu:

1. **Cockpit**:
   * Summary view of pending actions for the signed-in user and their team: agent arbitration requests, mandatory human anchors, process steps ready for review, and live run tracking.
   * Supports one-click task claiming so two teammates never work on the same approval simultaneously.
2. **My Assistant**:
   * Conversational workspace connected to the active workspace's documentation, ontology, and code repositories (including surgical line-range inspection \#Lstart-end).
   * Offers three speed tiers, deterministic server-verified citations (with phantom citation purging), and private or team-shared **topic folders**.
3. **My Workspaces**:
   * End-to-end Workspace management: connecting multi-nature sources (Git, Confluence, Jira, databases), differential freshness tracking (SHA-256, webhooks, 24h probes), read-only **Code Graph MCP** (GitNexus), deliverable routing, and the workspace's business glossary/ontology.
4. **My Organization**:
   * Dedicated view of the multi-level organizational hierarchy (**Business Unit / Sub-BU / Team**) with strict subtree delegation, scoped user invitations, and Glossary Steward (ONTOLOGY\_LEAD) assignments.
5. **My Agents & Skills**:
   * Centralized studio (6-block governance editor) to browse, configure, and test specialized **Agents**, reusable **Skills**, and external **MCP** / remote **A2A** services via a built-in test bench.
6. **My Processes**:
   * **Process Studio v2** featuring an interactive Value Stream Map (VSM), a 5-block workflow editor, and dual orchestration modes: structured **Milestones** or goal-driven **Reflexive** execution.
   * Supports targeted step-N replay, *What-If* challenges, and **Autonomous Execution under Contract** (signed autonomy contracts, event triggers via webhooks/log alerts/cron, emergency *kill switch*, and post-hoc sampling audits).
7. **Control & Cost Center (FinOps & Activity)**:
   * Consolidated FinOps dashboard (hierarchical monthly budgets, per-connector quotas with circuit breakers, cognitive mastery & anti-rubber-stamping metrics) paired with an immutable, role-scoped **Audit Ledger** (/activity).
8. **Administration (Settings)**:
   * Reserved for Platform Administrators (PLATFORM\_ADMIN) and SECOPS: exclusive authentication policy (Local or OIDC SSO \+ configurable MFA via TOTP/Email OTP), 7-role RBAC/ABAC matrix, AI Models Hub (multi-provider routing & semantic embeddings), Enterprise Connectors, and Declarative Packs registry.
9. **Contextual Help**:
   * Integrated bilingual (FR/EN) documentation center, interactive Showcase, and contextual help drawer (ⓘ) aligned with the active screen.

---

## **3\. Technical Architecture**

ORCIA is built on a modular monolith architecture powered by proven industry-standard components and hardened for enterprise deployment (including **OpenShift restricted SCC**):

```
flowchart TD
    subgraph Client["Web Interface (Frontend)"]
        Web["React 19 / TypeScript / Vite App\n(apps/web)"]
        UI["UI Component Library\n(packages/ui)"]
        SDK["Typed OpenAPI 3.1 HTTP Client\n(packages/api-client)"]
    end

    subgraph Server["Python 3.12+ Application Services (Backend)"]
        API["FastAPI REST, SSE & MCP API\n(apps/api)"]
        Worker["Async Processing & Durable Workflows\n(apps/worker)"]
        Core["Modular Core & Kernel\n(packages/orcia-core)"]
        Connectors["Unified Enterprise Connectors\n(packages/orcia-connectors)"]
        Packs["100% Declarative Domain Packs\n(packs/sdlc, packs/orcia-docs)"]
    end

    subgraph Data["Infrastructure & Storage"]
        PG[("PostgreSQL 18 + pgvector\n(Relational data, ontology, hybrid RAG,\nworkflow state, immutable audit ledger)")]
        Redis[("Redis 7.4\n(Cache, turn locks, claim leases\n& SSE event streaming)")]
        S3[("SeaweedFS (S3-Compatible)\n(Versioned documents &\nclaim-check deliverables)")]
        Sandbox["Isolated Execution & Sidecars\n(Wasmtime T1, Containers T2,\nGitNexus Code Graph)"]
    end

    Web --> UI
    Web --> SDK
    SDK --> API
    API --> Core
    Worker --> Core
    Connectors --> Core
    Packs --> Core
    API --> Redis
    Worker --> PG
    Core --> PG
    Core --> S3
    Core --> Sandbox
```

### **Key Technology Choices**

| Layer                   | Standard Technologies Used                                                                                              | Role in the Platform                                                                                                                                   |
| :---------------------- | :---------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Web Frontend**        | **React 19**, **TypeScript 5.8**, **Vite 6**, **TanStack Router**, **TanStack Query**, **Tailwind CSS 4**, **Radix UI** | Responsive, end-to-end typed SPA available in English and French, with accessible primitives.                                                          |
| **API Client**          | **OpenAPI 3.1**, openapi-typescript, openapi-fetch                                                                      | TypeScript HTTP client auto-generated from the Python API schema to guarantee frontend/backend contract alignment.                                     |
| **Backend API**         | **Python 3.12+**, **FastAPI**, **Pydantic v2**, **Uvicorn**                                                             | REST routes, real-time *Server-Sent Events* streams, governed **MCP** / **A2A** endpoints, and OIDC/MFA authentication.                                |
| **Async & Workflows**   | **DBOS Transact**, **Dramatiq**, **Docling**                                                                            | Crash-resilient workflow execution (checkpoints, step-N replay, autonomous contracts), background indexing, and provider-agnostic async LLM streaming. |
| **Database**            | **PostgreSQL 18**, **pgvector**, **SQLAlchemy 2.1 (Asyncio)**, **Alembic**                                              | Transactional storage, 4-level ontology, hybrid search (pgvector \+ tsvector), and append-only audit\_ledger.                                          |
| **Cache & Real-Time**   | **Redis 7.4**                                                                                                           | Application caching, multi-worker turn locks, resource claim leases, and SSE pub/sub.                                                                  |
| **Object Storage**      | **SeaweedFS** (Amazon S3-compatible API)                                                                                | Versioned archival with cryptographic hash verification (SHA-256) for source documents and claim-check deliverables.                                   |
| **Isolated Execution**  | **Wasmtime**, **Starlark**, **Network-isolated containers**, **GitNexus**                                               | Bimodal out-of-process sandbox (Tier 1 / Tier 2\) for deterministic gates and isolated read-only Code Graph sidecar.                                   |
| **Observability & Ops** | **OpenTelemetry (OTLP)**, **12-Factor ECS JSON**, **Elasticsearch / Loki**, **OpenShift / Kustomize**                   | Distributed tracing, configurable log sinks (feeding autonomous LOG\_SINK\_ALERT triggers), and OpenShift restricted SCC compliance.                   |

---

## **4\. Repository Layout (Monorepo)**

The project is organized as a monorepo combining frontend and backend applications, shared libraries, 100% declarative domain packs, and deployment infrastructure:

```
ORCIA/
├── apps/
│   ├── web/                    # Web user interface (React 19, TypeScript, Vite)
│   ├── api/                    # REST API server, SSE real-time streams, and MCP endpoint (FastAPI)
│   └── worker/                 # Background workers (DBOS workflows, freshness probes, RAG indexing)
├── packages/
│   ├── ui/                     # Shared UI component library (@orcia/ui, Radix UI foundation)
│   ├── api-client/             # Auto-generated TypeScript client from the OpenAPI schema
│   ├── orcia-core/             # Core business logic & merged kernel (workspaces, RBAC, ontology, workflows, FinOps)
│   └── orcia-connectors/       # Unified enterprise connectors (Git, Jira, Confluence, SMTP, Code Graph MCP)
├── packs/
│   ├── sdlc/                   # 100% declarative Software Engineering (SDLC) domain pack
│   └── orcia-docs/             # 100% declarative documentation & pack-builder domain pack
├── infra/
│   ├── docker/                 # Hardened non-root Dockerfiles & Docker Compose (PG18, Redis, SeaweedFS, log sinks)
│   ├── k8s/                    # Kustomize base manifests & OpenShift restricted SCC overlays
│   ├── migrations/             # Database schema migrations (Alembic)
│   ├── sandbox/                # Isolated runners for rule validation and test execution
│   └── scripts/maintenance/    # Database initialization and reset scripts
├── scripts/
│   └── manage.py               # Local administration CLI invoked by ./manage.sh
├── tests/                      # 5-Layer + Security test suites (unit, integration, contract, evals, security)
└── docs/                       # Product capabilities registry, help guides (FR/EN), and architecture docs
```

---

## 5. Quickstart Guide

### 5.1. Prerequisites

On Linux, macOS, or Windows (via WSL2), ensure you have installed:
- **Docker** and **Docker Compose v2**
- **Python** `>= 3.12` and the [**uv**](https://docs.astral.sh/uv/) package manager
- **Node.js** `>= 22.0.0` and **pnpm** `>= 10.6.0` (`corepack enable && corepack prepare pnpm@10.6.0 --activate`)
- **Git**

### 5.2. Step-by-Step Setup and First Launch

#### Step 1 — Clone the Repository and Prepare Local Configuration

```bash
git clone <repo-url> ORCIA
cd ORCIA

# Create local configuration from the provided template
cp .env.example .env

# Auto-generate local encryption keys in .env
./manage.sh init-secrets
```

#### Step 2 — Install Python and TypeScript Dependencies

```bash
# Create .venv and install locked Python packages (including dev extras)
uv sync --frozen --all-packages --extra dev

# Install locked JavaScript / TypeScript monorepo dependencies
pnpm install --frozen-lockfile
```

#### Step 3 — Start Docker Infrastructure and Initialize the Database

```bash
# 1. Start PostgreSQL (port 5433), Redis (port 6380), and SeaweedFS S3 (port 9000)
pnpm db:up

# 2. Apply schema migrations on PostgreSQL
pnpm db:migrate

# 3. Optional: load initial demo seed data
pnpm db:seed:demo
```

#### Step 4 — Launch the Platform

You can start all services in the background with the unified management script:

```bash
./manage.sh start all
```

Or launch the API and frontend in two separate terminals for development:

```bash
# Terminal 1 — FastAPI Backend API
pnpm dev:api

# Terminal 2 — React / Vite Web UI
pnpm dev:web
```

Once services are running:
- **ORCIA Web Application**: [http://localhost:3100](http://localhost:3100)
- **Interactive API Docs (Swagger / OpenAPI)**: [http://localhost:8000/docs](http://localhost:8000/docs)

#### Step 5 — Create the First Administrator Account on First Boot

When you open [http://localhost:3100](http://localhost:3100) for the very first time against a blank database (no registered users), ORCIA automatically displays an onboarding screen prompting you to **create the first Administrator account** for the platform:
1. Enter your full name, email address, and administrator password.
2. Upon submission, the account is securely persisted in PostgreSQL (password hashed with `Argon2id`) and you are immediately signed in.
3. You can then configure your first AI model provider and create your first Workspace from the UI.

## **6\. Everyday Useful Commands**

### **Local Service Management (./manage.sh and pnpm)**

| Action                                                     | Command                                                     |
| :--------------------------------------------------------- | :---------------------------------------------------------- |
| Start the entire platform (Docker \+ API \+ Worker \+ Web) | ./manage.sh start all                                       |
| Check service status and active ports                      | ./manage.sh status                                          |
| View execution logs (all services or a single service)     | ./manage.sh logs all \-n 50 or ./manage.sh logs api \-n 100 |
| Restart a specific service (api, worker, web, infra)       | ./manage.sh restart api                                     |
| Stop all services                                          | ./manage.sh stop all                                        |
| Reset the database to first-boot state                     | pnpm db:reset                                               |

### **Code Quality and Verification Pyramid**

ORCIA applies a **5-Layer \+ Security** verification strategy (see docs/testing-strategy.md for the full breakdown). All Python commands run via the root .venv/bin/ environment:

```sh
# 1. Static analysis, formatting, strict typing & module boundaries
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker
.venv/bin/lint-imports
pnpm turbo run lint typecheck test

# 2. Backend unit tests (coverage >= 90%) & vertical integration on real PG18 / Redis / SeaweedFS containers
.venv/bin/pytest tests/unit --cov=packages/orcia-core --cov-fail-under=90
.venv/bin/pytest tests/integration -q

# 3. Contracts (OpenAPI / RFC 9457), cognitive evals ($0), and security / red-team baseline
.venv/bin/pytest tests/contract tests/conformance tests/evals tests/security -q

# 4. Playwright E2E tests on an isolated ephemeral stack & capability registry consistency check
pnpm e2e
pnpm site:check
pnpm ds:check
```

---

## 7. Further Documentation

To learn more about how the platform works or to contribute:
- **Testing strategy & anti-test-debt governance**: [`docs/testing-strategy.md`](docs/testing-strategy.md)
- **Delivered functional capabilities registry**: [`docs/product/capabilities.yaml`](docs/product/capabilities.yaml)
- **Built-in help guides (FR / EN)**: [`docs/help/`](docs/help/)
- **Architecture spine & ADRs**: [`docs/architecture/`](docs/architecture/)
- **ORCIA & ORCIA-DS design system workflow** (architecture, bidirectional sync & drift guardrails): [`docs/design-system/orcia-ds-sync-workflow.md`](docs/design-system/orcia-ds-sync-workflow.md)
- **Contributing guide & standard setup**: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- **Security policy & private disclosure**: [`SECURITY.md`](SECURITY.md)
- **Code of Conduct**: [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)
- **License (Apache-2.0)**: [`LICENSE`](LICENSE)
- **Repository development conventions**: [`AGENTS.md`](AGENTS.md)
