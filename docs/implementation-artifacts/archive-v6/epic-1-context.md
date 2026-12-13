# Epic 1 Context: Governed Organization Bootstrap, Autonomous Team Onboarding (`TEAM_LEAD`), Federated Catalog & Jira-Connected Permission Broker

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Provide Platform Engineers, Team Leads (`TEAM_LEAD`), and Team Members with ORCIA's operational foundation (hybrid TypeScript/Python monorepo, containerized PostgreSQL 18 + `pgvector`, Redis 7.4, and MinIO infrastructure, dual-mode hybrid authentication OIDC + Local Argon2id/TOTP, hierarchical `OrgUnit` team tree decoupled from multi-source software solution `Workspaces`, and Direction C 7-module UI shell), in order to initialize the organization from Day 0, autonomously onboard each team and its software solutions via governed system workflows (`init-organization`, `init-workspace`, `init-datasource`, `init-user`), publish and resolve federated resources on the fly (`db://`, `N × git://`, `nexus://`, `N × confluence://`, `N × jira://`, BMAD packs) with `SHA-256` CAS caching, 4-level overrides, and 5 decoupled permissions, and unblock any access denial (`401/403`) via the Jira-connected *Permission Broker*.

## Stories

- Story 1.1: Hybrid Monorepo Bootstrap, Direction C UI Shell (7 Modules) & 5-Layer Test Foundation
- Story 1.2: Dual-Mode Hybrid Authentication (OIDC & Local), Hierarchical Team Tree (`OrgUnit`) Decoupled from Multi-Source Solution Spaces (`Workspaces`), `TEAM_LEAD` Role & 5 Decoupled Permissions
- Story 1.3: Multi-Source Federated Catalog (`N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://`), `SHA-256` CAS Cache, 4-Level Overrides (`Base → Team → Workspace → User`) & BMAD Adapter
- Story 1.4: Passthrough / Service Principal Execution & Jira-Connected AI Permission Broker
- Story 1.5: Day-0 Governed Bootstrap System Workflows & Autonomous Team and Multi-Source Multi-Workspace Onboarding by Team Lead (`init-organization`, `init-workspace`, `init-datasource`, `init-user`)

## Requirements & Constraints

- **Hybrid Monorepo & Typed Contracts**: `pnpm 10.6` + `Turborepo 2.4` orchestration on the TypeScript side (`Node.js 24+`) and `.venv` Python virtual environment (`Python 3.12+`) for `packages/ui` (`@orcia/ui` — isolated Direction C Design System library: semantic CSS tokens and pure UX/UI components), `apps/web` (Next.js `16.4`, React `19.1`, Tailwind CSS `4.3`, typed `fr`/`en` `i18n` dictionary consuming `@orcia/ui`), `apps/api` (FastAPI `0.143`), `apps/worker` (Dramatiq `2.2`), `packages/orcia-core` (hexagonal core with 8 bounded domains: `orchestration`, `blackboard`, `catalog`, `ontology`, `rag`, `gates`, `permissions`, `audit_finops`), and `packages/api-client` (SDK auto-generated from Pydantic v2 / OpenAPI 3.1 with `0-diff`).
- **Observability & Single Error Envelope**: Structured JSON logging (`structlog` in Python, `pino` in Node.js) propagating W3C OpenTelemetry `trace_id`, `workspace_id`, `run_id`, and `step_id`. Every API error returns an **RFC 9457 Problem Details** (`application/problem+json`) envelope localized according to `Accept-Language` (`fr` by default, `en` supported) with an invariant `error_code`.
- **Dual-Mode Primary Authentication & Organizational Model**: Simultaneous support for enterprise SSO (`OIDC / OAuth 2.1`) and standalone local authentication (`Email + Argon2id + optional TOTP MFA`) on `15 min` JWT sessions + revocable `HttpOnly` Refresh Token in Redis. Decoupling between the hierarchical team tree `org_units` (`Enterprise -> BU -> Parent Team -> Sub-Team`) and `workspaces` (each representing a software solution able to attach `N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://` via `workspace_datasources`).
- **Federated Catalog, 4-Level Overrides & 5 Decoupled Permissions**: On-the-fly URI resolution against the MinIO content-addressable cache (`cas/<sha256>`, `< 50 ms` on warm cache), deterministic 4-level declarative merge (`1. Base -> 2. Team Standards TEAM -> 3. Solution WORKSPACE -> 4. User USER`), lossless BMAD pack import (`BmadSkillPackAdapter`), and separation of the 5 permissions (`DISCOVER`, `EXECUTE`, `READ_SOURCE`, `EDIT`, `ADMIN`) protecting black-box prompts/code (`HTTP 403 ERR_READ_SOURCE_DENIED`).
- **Passthrough Execution & Permission Broker**: Default execution using the triggering user's delegated identity (secrets encrypted with `AES-256-GCM`), interception of any `HTTP 401/403` by `PermissionBrokerService`, which queries the permissions KB and provides the required role, approver, and pre-filled Jira access request link.
- **5-Layer Test Strategy & Coverage $\ge 90\%$**: Minimum `>= 90%` unit test coverage on `packages/orcia-core`, integration tests against real ephemeral containers (`testcontainers-python`: PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO — zero SQLite/Redis mocks), `0-diff` OpenAPI contract + `Schemathesis`, `DeterministicCassetteLLM` AI cassettes, and `@playwright/test` E2E tests.

## Technical Decisions

- **Backend Hexagonal Purity (`AD-1`) & Frontend Design System Isolation (`packages/ui`)**: No imports of `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, or `litellm` are allowed in `packages/orcia-core/domain` or `packages/orcia-core/ports`. Symmetrically on the frontend, all UX/UI components and Direction C CSS tokens live in `packages/ui` (`@orcia/ui`) and never import `next/*`, `zustand`, or `@orcia/api-client`.
- **Primary Keys & Migrations (`Structural Seed`)**: All `SQLAlchemy 2.1` Asyncio tables use `UUIDv7` primary keys (`uuid-utils`). Alembic migrations (`infra/migrations/versions/`) are created incrementally per Story (*Just-In-Time*) with tested `upgrade()` and `downgrade()`.
- **Encryption & Security (`AD-6`, `AD-14`)**: *Passthrough* tokens are encrypted at rest with `AES-256-GCM`. Upward inheritance (*Roll-up*) grants parent team leads `READ_ONLY_OBSERVER` access on child sub-team Workspaces (unless `visibility_mode: CONFIDENTIAL_RESTRICTED`).

## UX & Interaction Patterns

- **Direction C ("Obsidian Cockpit & Daylight Studio" in `packages/ui`)**: Mandatory semantic CSS tokens in `packages/ui/src/styles/tokens.css` (`#0F172A` Sidebar, `#F8FAFC` Surface, `#2563EB` Primary Cobalt, `#6D28D9` Human-Led Violet reserved for human anchors, `#D97706` Arbitration Amber, `#059669` Gate Emerald, `#0284C7` Ontology Cyan, `#DC2626` Stale Crimson) and fonts `Inter`, `Instrument Serif`, and `JetBrains Mono`.
- **3-Column Adaptive Spatial Architecture (`@orcia/ui`)**:
  1. *Global Sidebar Navigation* (`235px` expanded / `68px` collapsed via `[`) integrating at the top the **Hierarchical Scope Selector (`⌘W`: `🌐 Global Platform → 🏢 BU → 👥 Team → 🗂️ Workspace`)**, the 7 RBAC-filtered Global Menu entries (*1. 💬 Cockpit & Chat*, *2. 🔔 Inbox & My Runs*, *3. 📦 Federated Catalog*, *4. 🧬 Ontology & KB*, *5. 🛡️ Gates & Permissions*, *6. 📊 FinOps & Audit*, *7. ⚙️ Administration & Workspace Management*), and the *Human Profile* badge at the bottom of the sidebar.
  2. *Central Space / Canvas* (`1fr`, min `640px`).
  3. *Persistent Assistant Agent & Permission Broker Dock* (`360px` on the right, collapsible via `]`).
- **Epic 1 Specific Components**: Monospace `Federated URI & RBAC Badge` (`uri-badge`) and amber permission alert card in the Permission Broker Dock. The entire UI is served through the typed `i18n` dictionary (`fr` by default, `en` supported).

## Cross-Story Dependencies

- `Story 1.1` establishes the monorepo, Docker Compose containers, OpenAPI pipeline, Direction C UI shell, and 5-layer test harness required by all subsequent Stories.
- `Story 1.2` provides authentication, the `org_units` / `workspaces` / `workspace_datasources` model, and the 5 catalog permissions consumed by `Story 1.3`, `1.4`, and `1.5`.
- `Story 1.3` and `Story 1.4` provide the federated URI resolver (`cas/<sha256>`), 4-level override merge, and `PermissionBrokerService` orchestrated by the bootstrap system workflows in `Story 1.5`.
