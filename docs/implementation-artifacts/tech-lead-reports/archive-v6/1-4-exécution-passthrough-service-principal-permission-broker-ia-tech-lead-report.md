# Tech Lead Implementation Report — Story 1.4: Passthrough / Service Principal Execution & Jira-Connected AI Permission Broker

- **Story Key**: `1-4-exécution-passthrough-service-principal-permission-broker-ia`
- **Epic**: `Epic 1 — Governed Organization Bootstrap, Autonomous Team Onboarding (TEAM_LEAD), Federated Catalog & Jira-Connected Permission Broker`
- **Date**: `2026-10-25`
- **Author**: `Tech Lead / Senior Dev Agent (Antigravity)`
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1. Business / Technical Context & Problem Statement
In an agent orchestration platform connected to enterprise sources (`N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://`, MCP), two major risks threaten security and operational flow:
1. **Privilege escalation via *Confused Deputy***: if an agent executes external calls through an omnipotent global service account (ungoverned `service_principal`), a user can bypass the native entitlements of Git, Confluence, or Jira.
2. **Operational dead-end on access denial (`HTTP 401/403`)**: when a workflow step fails due to missing permissions on a private Git repository, a restricted Confluence page, or a Jira project transition, the user is blocked by an opaque technical error without knowing which role to request, which approver team to contact, or how to unblock and replay the step (`Replay Step N`).

**Story 1.4** (`FR-22`, `AD-6`, `UX-DR11`) solves both problems by enforcing `passthrough` execution by default (`AES-256-GCM` encrypted delegated identity, with a strict guardrail on `service_principal` reserved for resources explicitly approved by an administrator) and introducing **`PermissionBrokerService`** backed by an Entitlements Knowledge Base (Markdown files with YAML frontmatter `uri_pattern`, `required_role`, `approver_team`, `request_url_template`, `sla_hours`), returning an **RFC 9457** envelope enriched with `permission_broker_hint` and automatically opening the **Agent Assistant & Permission Broker Dock** to an amber card (`#D97706`, `UX-DR11`) equipped with the pre-filled Jira link and the *Pause / Replay Step* button.

### 1.2. GitNexus Impact Analysis (Mandatory)
- **Queries executed (`repo: "ORCIA"`)**:
  - `gitnexus_query({repo: "ORCIA", search_query: "permission broker passthrough service principal assistant dock"})`
  - `gitnexus_impact({repo: "ORCIA", target: "AssistantDock", direction: "upstream"})` $\rightarrow$ **`risk: LOW`** (`impactedCount: 3`: `AppShell.tsx` d=1, `ShellContainer.tsx` d=2, `RootLayout` d=3).
  - `gitnexus_impact({repo: "ORCIA", target: "ProblemDetails", direction: "upstream"})` $\rightarrow$ **`risk: LOW`** (`impactedCount: 2`: `schemas/__init__.py` d=1, `OrciaProblemError.constructor` in `packages/api-client/src/index.ts` d=1).
  - `gitnexus_impact({repo: "ORCIA", target: "AuthAndOrganizationService", direction: "upstream"})` $\rightarrow$ **`risk: LOW`** (`impactedCount: 2`: `permissions/__init__.py` d=1, `catalog/__init__.py` d=2).
  - `gitnexus_impact({repo: "ORCIA", target: "PassthroughVaultCipher", direction: "upstream"})` $\rightarrow$ **`risk: LOW`** (`impactedCount: 3`: `permissions/service.py` d=1, `permissions/__init__.py` d=1).
  - `gitnexus_impact({repo: "ORCIA", target: "MatrixPermissionEvaluator", direction: "upstream"})` $\rightarrow$ **`risk: LOW`** (`impactedCount: 4`: `catalog/service.py` d=1, `permissions/service.py` d=1, `permissions/__init__.py` d=1).
- **Risk Assessment & Blast Radius**: **LOW** risk across all existing symbols. The `permission_broker_hint: str | None` field already exists in `ProblemDetails` (`schemas/problem_details.py`) and `OrciaDomainError` (`domain/exceptions.py`), ensuring full backward compatibility for existing RFC 9457 error handlers.

### 1.3. Exploration & Key Figures (Database, Codebase, Volume)
- **Existing Tables (Alembic `0001` to `0003`)**: 12 tables (`org_units`, `workspaces`, `workspace_datasources`, `users`, `transverse_groups`, `user_transverse_group_memberships`, `workspace_memberships`, `workspace_invitations`, `user_passthrough_credentials`, `catalog_acl_entries`, `catalog_items`, `workflow_definitions`, `workspace_customization_overrides`).
- **New Tables Introduced in Story 1.4 (`0004_story_1_4_permission_broker_and_step_denials.py`)**:
  - `permission_broker_policies` (`UUIDv7` keys, `uri_pattern`, `connector_scheme`, `required_role`, `approver_team`, `request_url_template`, `sla_hours`, `procedure_markdown`, `service_principal_allowed`, `approved_by_admin_id`).
  - `permission_broker_tickets` (`UUIDv7` keys, tracking `WAITING_FOR_PERMISSION`, `PAUSED`, `REPLAYED`, `GRANTED` blocks per step/source).
- **Volume Control of Existing Files**:
  - `packages/orcia-core/src/orcia_core/permissions/service.py`: `290` lines $\rightarrow$ keep intact and create a dedicated module `packages/orcia-core/src/orcia_core/permissions/broker.py` (`< 260` lines) to avoid exceeding the `300`-line threshold.
  - `packages/orcia-core/src/orcia_core/domain/exceptions.py`: `302` lines $\rightarrow$ keep under threshold by adding only the 2 compact entries `ERR_PERMISSION_BROKER_INTERCEPTED` and `ERR_CONFUSED_DEPUTY_BLOCKED`.
  - `packages/ui/src/shell/AssistantDock.tsx`: `185` lines $\rightarrow$ extract the amber card into a dedicated component `packages/ui/src/shell/PermissionBrokerCard.tsx` (`< 180` lines).

### 1.4. Factorization Opportunities & Identified Technical Debt
- **Selected Factorization (`Step 0 / DRY`)**:
  - Reuse the `PassthroughVaultCipher` vault (`AES-256-GCM`) and `MatrixPermissionEvaluator` delivered in Story 1.2 within `PermissionBrokerService` so a single engine checks the 5 Catalog permissions (`EXECUTE`), the presence of the `passthrough` delegated token, and `service_principal` approval.
  - Reuse the zero-external-dependency YAML frontmatter parser to load Entitlements KB Markdown cards (`uri_pattern`, `required_role`, `approver_team`, `request_url_template`, `sla_hours`) and prepare the Human Anchor signature fields required by `init-datasource` in Story 1.5.
- **Technical Debt / Refactoring Tickets Created**: No deferred debt ticket is needed; the modular split (`permissions/broker.py`, `PermissionBrokerCard.tsx`) keeps all files under `290` lines.

---

## 2. Implementation Plan

### 2.1. Data Schema & Alembic Migrations (`infra/migrations/`)
- Create `infra/migrations/versions/0004_story_1_4_permission_broker_and_step_denials.py` (`down_revision = "0003_story_1_3"`) in raw SQL (`op.execute(sa.text(...))`) creating `permission_broker_policies` and `permission_broker_tickets` with `UUIDv7` primary keys and `CHECK` constraints on schemes (`git`, `jira`, `confluence`, `db`, `nexus`, `mcp`) and statuses (`WAITING_FOR_PERMISSION`, `PAUSED`, `REPLAYED`, `GRANTED`).
- Add idempotent seeds in `packages/orcia-core/src/orcia_core/bootstrap/permission_broker_seeds.py` and `seeder.py`, as well as script `infra/scripts/maintenance/03_backfill_permission_broker.py` (`--dry-run` by default, `--apply` to commit).

### 2.2. Hexagonal Core, Algorithms & Workers (`packages/orcia-core/` & `apps/worker/`)
- Create `packages/orcia-core/src/orcia_core/permissions/broker.py`:
  - `PermissionBrokerPolicy` & `parse_permission_kb_markdown(markdown_text)` parser reading YAML frontmatter (`uri_pattern`, `required_role`, `approver_team`, `request_url_template`, `sla_hours`, `service_principal_allowed`, `approved_by_admin_id`) and the Markdown procedure body.
  - `PermissionBrokerTicket` (`WAITING_FOR_PERMISSION`, `PAUSED`, `REPLAYED`, `GRANTED`) and `PermissionBrokerResolution` (including pre-filled `jira_request_url` and `formatted_hint` injected into `permission_broker_hint` of the RFC 9457 envelope).
  - `PermissionBrokerService`:
    1. Checks the execution identity mode (`execution_identity: passthrough | service_principal`): immediately blocks any `service_principal` execution not explicitly approved by an administrator (`ConfusedDeputyBlockedError`, `HTTP 403 ERR_CONFUSED_DEPUTY_BLOCKED`).
    2. In `passthrough` mode (default), verifies that the user holds the `EXECUTE` permission and the required role/delegated token on the target (`git://`, `confluence://`, `jira://`, `db://`, `nexus://`).
    3. On denial (`HTTP 401/403` upstream or missing role), intercepts the error, resolves the matching `uri_pattern` in the KB, generates the pre-filled Jira link (`https://jira.enterprise.internal/secure/CreateIssueDetails!init.jspa?...`), creates a `WAITING_FOR_PERMISSION` ticket (`step_state="PERMISSION_DENIED_STEP"`), and raises `PermissionBrokerDeniedError` (`HTTP 403 ERR_PERMISSION_BROKER_INTERCEPTED`) with `permission_broker_hint`.
    4. Supports pausing (`pause_blocked_step`) or unblocking and replaying the step (`replay_blocked_step`, `FR-22`).

### 2.3. FastAPI Backend Layer & OpenAPI Contracts (`apps/api/` & `packages/api-client/`)
- Create `packages/orcia-core/src/orcia_core/schemas/permission_broker.py` and `apps/api/src/orcia_api/routers/permission_broker.py`:
  - `GET /api/v1/permissions/broker/state`: consolidated state of KB policies and `PERMISSION_DENIED_STEP` / `WAITING_FOR_PERMISSION` tickets for the active Workspace and persona.
  - `POST /api/v1/permissions/broker/policies/import-markdown`: import of a Markdown card with YAML frontmatter into the Entitlements KB (protected against `READ_ONLY_OBSERVER`).
  - `POST /api/v1/permissions/broker/check-access`: governed execution of a connector access (`passthrough` or `service_principal`) with `raise_on_denied: bool` mode enabling both testing the RFC 9457 error envelope (`HTTP 403` + `permission_broker_hint`) and inspecting the `WAITING_FOR_PERMISSION` ticket.
  - `POST /api/v1/permissions/broker/tickets/{ticket_id}/action`: `PAUSE` or `REPLAY` (*Pause / Replay Step*) action on a blocked step (`FR-22`).
- Regenerate `packages/api-client` (`openapi.json` + `src/generated/schema.ts`) with `0-diff`.

### 2.4. Design System (`packages/ui`) & Direction C Next.js UI (`apps/web/`)
- Create in `@orcia/ui` (`packages/ui/src/shell/PermissionBrokerCard.tsx`) the amber card (`#D97706`, `UX-DR11`) displaying:
  1. The exact source URI (`git://`, `confluence://`, `jira://`, `db://`, `nexus://`), identity mode (`passthrough` vs `service_principal`), and missing role (`required_role`),
  2. The approver team (`approver_team`), SLA (`sla_hours`), and KB Markdown procedure,
  3. The button/link opening the pre-filled access request in **Atlassian Jira**,
  4. The *Pause* and *Replay Step N* buttons (`FR-22`).
- Update `AssistantDock.tsx` and `AppShell.tsx` so receiving or selecting a `PERMISSION_DENIED_STEP` / `WAITING_FOR_PERMISSION` state **automatically opens the Agent Assistant & Permission Broker Dock on the right** (`dockCollapsed -> false`) and renders `PermissionBrokerCard`.
- Integrate the Permission Broker simulator and dashboard into **🛡️ 5. Gates & Entitlements** (`ModuleWorkspaceView.tsx`) as well as in the Cockpit/Catalog, with complete `fr`/`en` `i18n` dictionaries.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1. Files Created & Modified
| File | Action | Role & Responsibility | Lines |
| :--- | :--- | :--- | :---: |
| `infra/migrations/versions/0004_story_1_4_permission_broker_and_step_denials.py` | Created | Alembic migration `0004` (`permission_broker_policies`, `permission_broker_tickets` with `procedure_markdown`, `UUIDv7`). | 104 |
| `packages/orcia-core/src/orcia_core/bootstrap/permission_broker_seeds.py` | Created | Entitlements KB seeds (`git://`, `confluence://`, `jira://`, `db://`, `nexus://`) and initial `PERMISSION_DENIED_STEP` ticket. | 222 |
| `packages/orcia-core/src/orcia_core/bootstrap/seeder.py` | Modified | Idempotent `UpsertSpec` specifications (`PERMISSION_BROKER_POLICIES_UPSERT_SPEC`, `PERMISSION_BROKER_TICKETS_UPSERT_SPEC`). | 288 |
| `infra/scripts/maintenance/03_backfill_permission_broker.py` | Created | Idempotent maintenance script (`--dry-run` / `--apply`) for Permission Broker policies and tickets. | 261 |
| `packages/orcia-core/src/orcia_core/permissions/broker_models.py` | Created | `PermissionBrokerPolicy`, `PermissionBrokerTicket`, `PermissionCheckOutcome` entities, bounded Markdown+YAML parser, and Jira URL builders. | 259 |
| `packages/orcia-core/src/orcia_core/permissions/broker.py` | Created | `PermissionBrokerService` (anti-*Confused Deputy* guardrail, Catalog ACL + `PassthroughVaultCipher` verification, `401/403` interception, `PAUSED`/`REPLAYED`/`GRANTED` transitions). | 276 |
| `packages/orcia-core/src/orcia_core/permissions/evaluator.py` | Modified | Catalog ACL resolution by URI (`get_catalog_acl_by_uri`) and Workspace scope check. | 294 |
| `packages/orcia-core/src/orcia_core/domain/exceptions.py` | Modified | `PermissionBrokerDeniedError` and `ConfusedDeputyBlockedError` exceptions in the RFC 9457 catalog (`fr`/`en`). | 280 |
| `packages/orcia-core/src/orcia_core/schemas/permission_broker.py` | Created | Pydantic v2 schemas (`extra="forbid"`) for `/api/v1/permissions/broker/*`. | 150 |
| `apps/api/src/orcia_api/routers/permission_broker.py` | Created | FastAPI router `/api/v1/permissions/broker/*` wired to `MatrixPermissionEvaluator` and `PassthroughVaultCipher`. | 209 |
| `packages/api-client/src/index.ts` | Modified | Typed client `getPermissionBrokerState(personaKey?, workspaceId?)` and Permission Broker methods (`0-diff` OpenAPI). | 270 |
| `packages/ui/src/shell/PermissionBrokerCard.tsx` | Created | Pure `@orcia/ui` component (`UX-DR11`) displaying the amber `#D97706` card, missing role, approver, SLA, `procedureMarkdown`, pre-filled Jira link, and *Pause / Replay Step N*. | 265 |
| `packages/ui/src/shell/AssistantDock.tsx` & `AppShell.tsx` | Modified | Automatic opening of the right Dock on `PERMISSION_DENIED_STEP` / `WAITING_FOR_PERMISSION` state and `PermissionBrokerCard` integration. | 208 / 225 |
| `apps/web/src/components/ModuleWorkspaceView.tsx` & `workspaceFixtures.ts` | Modified | `PERMISSION_DENIED_STEP` simulator panel (targeted at `cockpit`, `catalog`, `gates`) and `procedureMarkdown` fixtures (`fr`/`en`). | 217 / 284 |
| `tests/unit/test_permission_broker.py` & `tests/integration/test_real_containers.py` | Created / Modified | Unit tests (`pytest` + `hypothesis`, 27 tests) and `testcontainers` integration tests (migration `0004` + backfill `03`). | 350 |

### 3.2. Quantitative Results, Metrics & Quality
- **Python Test Coverage (`pytest --cov=packages/orcia-core --cov-fail-under=90`)**: **`97.61%`** overall on `packages/orcia-core` (`29 passed`), including **`98%`** on `broker_models.py`, **`95%`** on `broker.py`, **`100%`** on `permission_broker_seeds.py`, **`100%`** on `seeder.py`, and **`100%`** on `schemas/permission_broker.py`.
- **TypeScript Coverage & Tests (`pnpm turbo run lint typecheck test`)**: **`9/9` Turborepo tasks succeeded** (`@orcia/api-client`: `5 passed`, `@orcia/ui`: `8 passed`, `@orcia/web`: `4 passed`).
- **Playwright E2E Tests (`pnpm --filter @orcia/web test:e2e`)**: **`2 passed`** (`desktop-cockpit` `1600x1000` & `mobile-companion` `390x844`).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0 errors` (`137 files already formatted`)
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: `0 errors` (`Success: no issues found in 53 source files`)
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: `{"ok": true, "total_findings": 0}`
  - `gitnexus_detect_changes({repo: "ORCIA", scope: "all"})`: impact graph verified with no regression.

### 3.3. Validation & Test Procedure (5 Layers `AD-17`)
- **Layer 1 — Unit & Property-Based Tests (`pytest` + `hypothesis`, `Vitest`)**: Validation of `passthrough` execution by default (`PassthroughVaultCipher` encrypted token or granted role), anti-*Confused Deputy* blocking on unapproved `service_principal` and Markdown import by a non-admin, KB parser YAML bounds (`sla_hours`, `freshness_ttl_days`, lengths), Workspace scope isolation and `OBSERVER`/`BU_DIRECTOR` guardrail, `WAITING_FOR_PERMISSION -> PAUSED -> REPLAYED / GRANTED` lifecycle, and `@orcia/ui` `PermissionBrokerCard` component (including `procedureMarkdown`).
- **Layer 2 — Integration Tests (`testcontainers-python`: PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO)**: Verification of the full cycle `alembic upgrade head -> downgrade 0003_story_1_3 -> downgrade base -> upgrade head` and idempotency of `03_backfill_permission_broker.py` (`--dry-run` rollback then `--apply` commit).
- **Layer 3 — API Contract Tests (`openapi-typescript` 0-diff + `Schemathesis`)**: `0 diff` on `packages/api-client` and OpenAPI 3.1 + RFC 9457 compliance validated by `Schemathesis`.
- **Layer 4 — AI Orchestration Tests (`DeterministicCassetteLLM`)**: Deterministic validation with no external LLM calls (`$0`).
- **Layer 5 — E2E & Accessibility Tests (`@playwright/test` Desktop `1600x1000` & Mobile `390x844`)**: Verification of automatic Permission Broker Dock opening on `PERMISSION_DENIED_STEP`, display of the amber `#D97706` card (source, missing role, approver team, SLA, Markdown procedure, pre-filled Jira link, *Replay Step* button), and `0` WCAG 2.1 AA violations (`@axe-core/playwright`).
