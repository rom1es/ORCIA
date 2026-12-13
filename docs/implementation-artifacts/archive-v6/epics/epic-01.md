## Epic 1: Governed Organization Bootstrap, Autonomous Team Onboarding (`TEAM_LEAD`), Federated Catalog & Permission Broker Connected to Jira

Enable Platform Engineers, Team Leads (`TEAM_LEAD`), and Team Members (`Karim UJ-9`, `Marc UJ-5`, `Nadia UJ-4`, `Lucas UJ-7`) to establish ORCIA's operational foundation, initialize the organization on Day 0 and onboard each team and its software solutions (`Workspaces`) autonomously via governed system workflows, publish and resolve on-demand federated resources (`db://`, `git://`, `nexus://`, `confluence://`, `jira://`, BMAD packs) with a `SHA-256` CAS cache, 4-level overrides, and 5 split permissions, and unblock any access denial (`401/403`) via the *Permission Broker* connected to Jira.

### Story 1.1: Hybrid Monorepo Bootstrap, Direction C UI Shell (7 Modules) & 5-Layer Testing Foundation

As a Platform Engineer (`Karim, UJ-9`),
I want to initialize the hybrid TypeScript/Python monorepo, containerized infrastructure (PostgreSQL 18 + pgvector, Redis 7.4, MinIO), automatic OpenAPI 3.1 client generation, the 7-module Direction C visual shell, and the 5-layer test harness,
So that the entire team has an end-to-end typed, observable foundation unit-tested to $\ge 90\%$ before building business modules (`AR-1`, `AR-2`, `UX-DR1`, `UX-DR2`, `NFR-OBS-1`, `NFR-TEST-1`).

**Acceptance Criteria:**

**Given** a clean development environment with `Node.js 24.0`, `pnpm 10.6`, `Python 3.12.9`, `uv 0.13.5`, and `Docker Compose`
**When** the engineer runs the monorepo initialization and startup command (`pnpm install && uv sync && docker compose up -d`)
**Then** the workspace starts `apps/web` (Next.js `16.4`, React `19.1`, Tailwind `4.3`, `shadcn/ui`), `apps/api` (FastAPI `0.143`), `apps/worker` (Dramatiq `2.2`), `packages/orcia-core` (hexagonal skeleton of the 8 domains), and the **PostgreSQL `18.0` + `pgvector 0.8.7`**, **Redis `7.4.2`**, and **MinIO** containers
**And** `openapi-typescript` generation produces `packages/api-client` with `0 diff` from the Pydantic v2 schemas in `packages/orcia-core/schemas`, and every API error returns an **RFC 9457 Problem Details** envelope correlated by OpenTelemetry `trace_id` (`structlog` / `pino`).

**Given** a user opening `apps/web` on a Desktop (`>= 1280px`) or Laptop (`768px - 1279px`) screen
**When** the Direction C application shell renders
**Then** the CSS tokens (`#0F172A` Sidebar, `#F8FAFC` Surface, `#2563EB` Primary, `#6D28D9` Human-Led Violet, `#D97706` Arbitration Amber, `#059669` Gate Emerald, `#0284C7` Ontology Cyan, `#DC2626` Stale Crimson) and fonts (`Inter`, `Instrument Serif`, `JetBrains Mono`) are applied (`UX-DR1`)
**And** the 3-column grid displays the *Global Sidebar Navigation* (`235px` expanded / `68px` collapsed via `[`) with the 7 Global Menu entries, the *Central Area* (`1fr`), and the *Persistent Assistant Agent & Permission Broker Dock* (`360px`, collapsible via `]`) (`UX-DR2`)
**And** CI successfully executes all 5 test layers (`pytest` + `hypothesis`, `Vitest`, `testcontainers-python` on real PG18/Redis/MinIO, `Schemathesis`, and `@playwright/test`) with unit coverage $\ge 90\%$ (`AD-17`, `NFR-TEST-1`).

### Story 1.2: Dual-Mode Hybrid Authentication (OIDC & Local), Team Hierarchy Tree (`OrgUnit`) Decoupled from Multi-Source Solution Spaces (`Workspaces`), `TEAM_LEAD` Role & 5 Split Permissions

As a Platform Administrator or Team Lead (`Karim UJ-9`, `Marc UJ-5`, `Nadia UJ-4`),
I want to authenticate users via Enterprise SSO (`OIDC / OAuth 2.1`) or standalone Local Auth (`Email + Argon2id + MFA TOTP`), model a hierarchical team tree (`org_units` with $N$ levels: `Enterprise -> BU -> Tribe/Parent Team -> Sub-Team`) decoupled from `Workspaces` each representing a software solution capable of aggregating **multiple `git://` repositories, multiple `jira://` projects, and multiple dedicated `confluence://` spaces**, and enforce the 5 split permissions (`DISCOVER`, `EXECUTE`, `READ_SOURCE`, `EDIT`, `ADMIN`),
So that each team's software solution has its multiple sources (`N × git://`, `N × jira://`, `N × confluence://`) and artifacts isolated, parent teams have consolidated supervision, and sub-teams inherit agents from their parent team while protecting black-box prompts/code (`FR-21`, `AD-6`, `AD-14`, `NFR-SEC-4`).

**Acceptance Criteria:**

**Given** the Alembic migration creating the `org_units` (self-referencing tree via `parent_id`), `workspaces` (`owner_org_unit_id`, `visibility_mode: STANDARD | CONFIDENTIAL_RESTRICTED`), `workspace_datasources` (`1..N` relation attaching to a Workspace its multiple `git://` repos, `jira://` projects, `confluence://` spaces, `db://` schemas, and `nexus://` registries qualified by `alias` and `role`), `users`, `transverse_groups`, `workspace_memberships`, `workspace_invitations`, `user_passthrough_credentials`, and `catalog_acl_entries` tables with `UUIDv7` primary keys
**When** a user authenticates either via **SSO `OIDC / OAuth 2.1`** or via the **standalone Local flow (`Email + Argon2id + optional TOTP`)** and calls `/api/v1/auth/me`
**Then** a short-lived JWT (`15 min`) + Redis-revocable `HttpOnly / Secure / SameSite=Strict` Refresh Token session is established, their complete *Human Profile* (Archetype, Role `PLATFORM_ADMIN` / `TEAM_LEAD` / `CONTRIBUTOR` / `GATE_REVIEWER` / `ONTOLOGY_STEWARD_L3` / `OBSERVER`, `org_units` team tree, list of accessible solution `Workspaces`) is displayed in the Sidebar footer (`UX-DR2`), and unauthorized Global Menu entries are hidden in the UI and protected with `HTTP 403` in the API.

**Given** a team (or sub-team) led by a **Team Lead (`TEAM_LEAD`)** maintaining multiple software solutions (e.g., `Workspace 1: Payment Solution` with 3 `git://` repos, 2 `jira://` projects, and 2 `confluence://` spaces, and `Workspace 2: Loyalty Solution` with its own sources)
**When** the `TEAM_LEAD` manages their team and `Workspaces`
**Then** all dedicated sources (`N × git://`, `N × jira://`, `N × confluence://`), *Workflow Runs*, and *Artifacts* of `Workspace 1` are strictly isolated from those of `Workspace 2`; the lead of a **Parent Team / Tribe / BU** automatically receives via upward inheritance (*Roll-up*) `READ_ONLY_OBSERVER` access and FinOps aggregation over child sub-team Workspaces (unless the Workspace is marked `CONFIDENTIAL_RESTRICTED`); and a partner team invited to `Workspace 1` has zero visibility into `Workspace 2` (`FR-21`, `AD-14`).

**Given** a Catalog resource published in `SHARED_TEAM` or `SHARED_BU` by a parent team with `DISCOVER` and `EXECUTE` but **without** `READ_SOURCE`
**When** a member of a child sub-team inspects the resource or executes it in one of their `Workspaces`
**Then** the resource is automatically discoverable and executable via downward inheritance in all child sub-team Workspaces, while its system prompt and source scripts remain hidden (`🔒 Source hidden`, `HTTP 403 ERR_READ_SOURCE_DENIED`), and any *Passthrough* secret (`user_passthrough_credentials`) is encrypted with **AES-256-GCM** (`NFR-SEC-4`), with $\ge 90\%$ coverage on `packages/orcia-core/permissions`.

### Story 1.3: Multi-Source Federated Catalog (`N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://`), `SHA-256` CAS Cache, 4-Level Overrides (`Base → Team → Workspace → User`) & BMAD Adapter

As a Tech Lead or Platform Engineer (`Marc UJ-5`, `Karim UJ-9`),
I want to register resources by their canonical URI in the Federated Catalog, resolve them on demand to the immutable MinIO cache (`cas/<sha256>`), apply 4-level declarative overrides (`1. Base -> 2. Hierarchical TEAM Standards -> 3. Multi-Source WORKSPACE Solution -> 4. USER`), and natively import BMAD skill packs,
So that a team shares its conventions across all its software solutions at the `TEAM` level while configuring the multiple `git://` repos, `jira://` projects, and `confluence://` spaces specific to each solution at the `WORKSPACE` level with `< 50 ms` resolution (`FR-20`, `FR-21`, `AD-5`, `AD-14`, `AR-5`, `UX-DR8`, `NFR-PERF-3`).

**Acceptance Criteria:**

**Given** the Alembic migration creating `workflow_definitions` (and `catalog_items`) and `workspace_customization_overrides` (`override_layer: TEAM | WORKSPACE | USER`), as well as module **📦 3. Federated Catalog** in `apps/web`
**When** a user publishes or promotes a resource through the lifecycle `DRAFT` $\rightarrow$ `SHARED_WORKSPACE` $\rightarrow$ `SHARED_TEAM` $\rightarrow$ `SHARED_BU` $\rightarrow$ `PENDING_APPROVAL` $\rightarrow$ `PUBLISHED_ORG` with a `db://`, `git://`, `nexus://` (`.tar.gz`/`.zip`), `confluence://<space>/<page>@v<N>`, or `jira://<project>/<issue>` URI
**Then** `FederatedUriResolver` downloads the resource on first request, verifies or computes its `SHA-256` digest, stores it immutably in MinIO under `cas/<sha256>`, and any subsequent resolution of the same hash responds in `< 50 ms` (`NFR-PERF-3`)
**And** each Catalog card renders the monospace **`Federated URI & RBAC Badge` (`uri-badge`, `UX-DR8`)** distinguishing by color and icon the source (`git://`, `nexus://`, `db://`, `confluence://`, `jira://`), effective rights, and truncated `SHA-256` hash.

**Given** a base workflow from the catalog and declarative overrides recorded in `workspace_customization_overrides` at levels `TEAM` (parent team / sub-team), `WORKSPACE` (mapping of the `1..N` `git://` repos, `1..N` `jira://` projects, and `1..N` `confluence://` spaces dedicated to the software solution), and/or `USER`
**When** the engine resolves the effective workflow definition for a *Run* launched in a given *Workspace*
**Then** it applies the deterministic **4-level merge (`1. Base -> 2. Team [Parent Team -> Sub-Team Tree] -> 3. Workspace [Multi-Source Solution] -> 4. User`)**: scalars overridden, lists of sources/rules/facts concatenated, lenses merged by `code`, without modifying the base resource (`AD-14`), and pins in `run-lock.json` the full vector of `(alias, uri, resolved_version, sha256)` tuples for all sources in the Workspace (`AD-5`)
**And** `BmadSkillPackAdapter` imports and losslessly converts a BMAD skill directory (`SKILL.md` + `customize.toml` + `steps/*.md`) referenced via `git://` or `nexus://` into an executable ORCIA definition (`AR-5`), with $\ge 90\%$ coverage (`hypothesis` + `testcontainers` MinIO/PG18) on `packages/orcia-core/catalog`.

### Story 1.4: Passthrough / Service Principal Execution & AI Permission Broker Connected to Jira

As a Developer or Business Contributor (`Lucas UJ-7`, `Yanis UJ-3`),
I want every external resource resolution to execute by default with my delegated identity (`Passthrough`) and, upon an access denial (`401/403`), for the Permission Broker to intercept the error and display the procedure to obtain access along with a pre-filled access request link in Jira,
So that no privilege escalation (*Confused Deputy*) is possible and no permission blocker ever leaves the user at a dead end (`FR-22`, `AD-6`, `UX-DR11`).

**Acceptance Criteria:**

**Given** an external connector (`git://`, `nexus://`, `confluence://`, `jira://`, `db://`, or MCP client) configured by default as `execution_identity: passthrough` (or `service_principal` only when explicitly approved by an Administrator)
**When** a step or action attempts to access one of the Workspace's private Git repositories, restricted Confluence pages, or Jira projects/workflow transitions for which the current user lacks the required role (`HTTP 401/403`) or the `EXECUTE` permission
**Then** `PermissionBrokerService` intercepts the exception, looks up the matching URI pattern in the Permissions Knowledge Base (Markdown files with YAML frontmatter `uri_pattern`, `required_role`, `approver_team`, `request_url_template`, `sla_hours`), and returns an RFC 9457 envelope enriched with the `permission_broker_hint` field.

**Given** receipt of the `PERMISSION_DENIED_STEP` / `WAITING_FOR_PERMISSION` state in the web interface
**When** the user views the blocked step in the Cockpit or Catalog
**Then** the **Assistant Agent & Permission Broker Dock** opens automatically on the right with an amber card (`#D97706`, `UX-DR11`) showing: (1) the exact source (`git://`, `confluence://`, or `jira://`) and missing Jira project role or right, (2) the identified approving team or owner and SLA, (3) the button/link opening the pre-filled access request in **Atlassian Jira**, and (4) the *Pause / Replay step* button (`FR-22`)
**And** unit and integration tests cover $\ge 90\%$ of `PermissionBrokerService` and verify the UI component rendering via Vitest / Playwright.

### Story 1.5: Day-0 Governed Bootstrap System Workflows & Autonomous Team and Multi-Source Multi-Workspace Onboarding by the Team Lead (`init-organization`, `init-workspace`, `init-datasource`, `init-user`)

As a Platform Engineer or Team Lead (`Karim UJ-9`, `Marc UJ-5`, `Nadia UJ-4`),
I want to execute the pre-bundled system workflows (`orcia://system/bootstrap/*`) guided by the Assistant Agent and locked by blocking Deterministic Gates, enabling a Team Lead (`TEAM_LEAD`) to onboard their team, sub-teams, and each of their software solutions (`Workspaces`) with multiple dedicated sources (`N × git://`, `N × jira://`, `N × confluence://`) fully autonomously,
So that no organization cold-starts without orthogonal LLM models configured, a team can configure its standards once and open as many Workspaces as it has software solutions, and no source (`db://`, `git://`, `nexus://`, `confluence://`, `jira://`) is published without a Permission Broker sheet and freshness policy (`FR-28`, `AD-16`).

**Acceptance Criteria:**

**Given** a fresh ORCIA instance in **⚙️ 7. Administration**
**When** the administrator launches `orcia://system/bootstrap/init-organization`
**Then** the Deterministic Gate blocks organization validation until (1) the authentication configuration (OIDC and/or Local Argon2id Auth) and RBAC mapping are valid and (2) `ModelRouterService` (LiteLLM) has successfully verified connectivity to at least **2 distinct LLM model families** (required for Agentic Gate orthogonality `AD-10`), then bootstraps the base catalog.

**Given** a **Team Lead (`TEAM_LEAD`)** executing `orcia://system/bootstrap/init-workspace` in self-service mode
**When** they configure their team (and any sub-teams), invite members, and create one or more **Workspaces (software solutions)**
**Then** they define the team's shared `TEAM` standards and `3_TEAM` *Ontology*, create each solution *Workspace* with its `WORKSPACE` override (`AD-14`), notification inbox, and `3_WORKSPACE` *Ontology* (without conflicting with L1/L2/`3_TEAM`), and pre-assign each invited member their **Human Profile** archetype and execution roles; on each member's first login, `orcia://system/bootstrap/init-user` triggers automatically to confirm their *Human Profile* and link their **Jira**, **Confluence**, and **Git** accounts in *Passthrough* mode (OAuth 3LO / AES-256-GCM encrypted PAT).

**Given** an Administrator or a **Team Lead (`TEAM_LEAD`, within a solution Workspace or `SHARED_TEAM` scope)** executing `orcia://system/bootstrap/init-datasource` multiple times to attach to a single Workspace **multiple `git://` repositories** (e.g., `git:backend`, `git:frontend`, `git:infra`), **multiple `confluence://` spaces** (with CQL `space_key`/label filters, e.g., `confluence:specs`, `confluence:adr`), and **multiple `jira://` projects** (with JQL filters, e.g., `jira:product`, `jira:secops`) dedicated to the solution
**When** they submit each source for publication and binding (`workspace_datasources`)
**Then** the Deterministic Gate rejects publication (`HTTP 422`) until (a) the YAML/Markdown *Permission Broker* authorization sheet has been authored and signed as a **Human Anchor** by the source owner and (b) `freshness_ttl_days` is provided (`FR-28`, `AD-16`), with $\ge 90\%$ test coverage.
