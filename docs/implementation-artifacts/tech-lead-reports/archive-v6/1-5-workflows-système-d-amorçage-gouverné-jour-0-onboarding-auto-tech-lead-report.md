# Tech Lead Implementation Report — Story 1.5: Day-0 Governed Bootstrap System Workflows & Autonomous Team and Multi-Source Multi-Workspace Onboarding by the Team Lead (`init-organization`, `init-workspace`, `init-datasource`, `init-user`)

- **Story Key**: `1-5-workflows-système-d-amorçage-gouverné-jour-0-onboarding-auto`
- **Epic**: `Epic 1 — Governed Organization Bootstrap, Autonomous Team Onboarding (TEAM_LEAD), Federated Catalog & Jira-Connected Permission Broker`
- **Date**: `2026-10-25`
- **Author**: `Tech Lead / Senior Dev Agent (Antigravity)`
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1. Business / Technical Context & Problem Statement
An enterprise agent orchestration platform often fails on "Day 0" for three reasons:
1. **Ungoverned cold start**: the instance starts up without verifying authentication/RBAC or guaranteeing that at least **2 distinct LLM model families** are connected (a prerequisite for *Agentic Gates* orthogonality `AD-10`).
2. **Centralized bottleneck on team onboarding**: if only a global administrator can create workspaces and attach sources, Team Leads (`TEAM_LEAD`) cannot autonomously onboard their team, their sub-teams, and their multiple software solutions (`Workspaces` each aggregating `N × git://`, `N × jira://`, `N × confluence://`), nor trigger *Passthrough* pairing (`init-user`) upon members' first login.
3. **Orphan source publication**: connectors (`db://`, `git://`, `nexus://`, `confluence://`, `jira://`) are added without a human-signed *Permission Broker* card or freshness policy (`freshness_ttl_days`).

**Story 1.5** (`FR-28`, `AD-10`, `AD-14`, `AD-16`, `UX-DR3`) delivers the 6 pre-bundled system workflows (`orcia://system/bootstrap/{init-organization,init-workspace,init-datasource,init-existing-project,init-skill,init-user}`) locked by **blocking Deterministic Gates**, the **`ModelRouterService`** service verifying the orthogonality of at least 2 LLM model families, autonomous multi-workspace onboarding for `TEAM_LEAD`, automatic `init-user` triggering at first login, and validation via **Mandatory Human Anchor (`UX-DR3`, Violet `#6D28D9`)** of the *Permission Broker* card + `freshness_ttl_days` during `init-datasource`.

### 1.2. GitNexus Impact Analysis (Mandatory)
- **Queries executed (`repo: "ORCIA"`)**:
  - `gitnexus_query({repo: "ORCIA", search_query: "bootstrap seeder federated catalog permission broker"})`
  - `gitnexus_impact({repo: "ORCIA", target: "FederatedCatalogService", direction: "upstream"})` $\rightarrow$ **`risk: LOW`** (`impactedCount: 1`: `catalog/__init__.py` d=1).
  - `gitnexus_impact({repo: "ORCIA", target: "PermissionBrokerService", direction: "upstream"})` $\rightarrow$ **`risk: LOW`** (`impactedCount: 4`: `permissions/__init__.py` d=1, `schemas/permission_broker.py` d=1).
  - `gitnexus_impact({repo: "ORCIA", target: "AuthAndOrganizationService", direction: "upstream"})` $\rightarrow$ **`risk: LOW`** (`impactedCount: 2`: `permissions/__init__.py` d=1, `catalog/__init__.py` d=2).
  - `gitnexus_impact({repo: "ORCIA", target: "ModuleWorkspaceView", direction: "upstream"})` $\rightarrow$ **`risk: LOW`** (`impactedCount: 9`: Next.js routes `apps/web/src/app/*/page.tsx`).
- **Risk Assessment & Blast Radius**: **LOW** risk across all existing components. The bootstrap engine builds directly on the `AuthAndOrganizationService` (Story 1.2), `FederatedCatalogService` (Story 1.3), and `PermissionBrokerService` (Story 1.4) facades.

### 1.3. Exploration & Key Figures (Database, Codebase, Volume)
- **Existing Tables (Alembic `0001` to `0004`)**: 14 tables (`org_units`, `workspaces`, `workspace_datasources`, `users`, `transverse_groups`, `user_transverse_group_memberships`, `workspace_memberships`, `workspace_invitations`, `user_passthrough_credentials`, `catalog_acl_entries`, `catalog_items`, `workflow_definitions`, `workspace_customization_overrides`, `permission_broker_policies`, `permission_broker_tickets`).
- **New Tables Introduced in Story 1.5 (`0005_story_1_5_system_bootstrap_workflows_and_onboarding.py`)**:
  - `llm_model_endpoints` (`UUIDv7` keys, `provider_slug`, `model_family`, `model_name`, `endpoint_uri`, `connectivity_verified`, `is_active`).
  - `system_bootstrap_runs` (`UUIDv7` keys, `workflow_uri`, `scope_level`, `target_org_unit_id`, `target_workspace_id`, `triggered_by_user_id`, `status`, `gate_passed`, `gate_report_jsonb`, `execution_payload_jsonb`).
  - `user_onboarding_states` (tracking automatic execution of `orcia://system/bootstrap/init-user` at first login: *Human Profile* confirmation and binding of `AES-256-GCM`-encrypted Git, Jira, and Confluence `passthrough` credentials).
- **Volume Control of Existing Files (Step 0 Pre-Story Refactoring)**:
  - `packages/orcia-core/src/orcia_core/bootstrap/catalog_seeds.py` (`358` lines) and `packages/ui/src/shell/CatalogExplorerPanel.tsx` (`364` lines) exceed `300` lines $\rightarrow$ compact them below **`285` lines** in Step 0 of Story 1.5.
  - `packages/orcia-core/src/orcia_core/bootstrap/seeder.py` (`291` lines) and `packages/api-client/src/index.ts` (`270` lines) $\rightarrow$ isolate Story 1.5 seeds in `packages/orcia-core/src/orcia_core/bootstrap/workflow_bootstrap_seeds.py` and keep all files under `290` lines.

### 1.4. Factorization Opportunities & Identified Technical Debt
- **Selected Factorization (`Step 0 / DRY`)**:
  - Reuse `parse_permission_kb_markdown` (`broker_models.py`, delivered in Story 1.4 with support for `human_anchor_author_id`, `human_anchor_signature`, `human_anchor_justification`, and `freshness_ttl_days`) directly in the Deterministic Gate of `orcia://system/bootstrap/init-datasource`.
  - Reuse `PassthroughVaultCipher` (`AES-256-GCM`) when running `orcia://system/bootstrap/init-user` to encrypt OAuth 3LO / PAT Git, Jira, and Confluence tokens and register them simultaneously in `AuthAndOrganizationService` and `PermissionBrokerService`.
- **Technical Debt / Refactoring Tickets Created**: Immediate compaction in Step 0 of `catalog_seeds.py` and `CatalogExplorerPanel.tsx` below `285` lines; no residual debt tickets.

---

## 2. Implementation Plan

### 2.1. Data Schema & Alembic Migrations (`infra/migrations/`)
- Create `infra/migrations/versions/0005_story_1_5_system_bootstrap_workflows_and_onboarding.py` (`down_revision = "0004_story_1_4"`) in raw SQL (`op.execute(sa.text(...))`) creating `llm_model_endpoints`, `system_bootstrap_runs`, and `user_onboarding_states` with `UUIDv7` primary keys and `CHECK` constraints.
- Create `packages/orcia-core/src/orcia_core/bootstrap/workflow_bootstrap_seeds.py`, update `seeder.py` (keeping `< 290` lines), and create `infra/scripts/maintenance/04_backfill_system_bootstrap.py` (`--dry-run` rollback by default, `--apply` commit).

### 2.2. Hexagonal Core, Algorithms & Workers (`packages/orcia-core/` & `apps/worker/`)
- Create `packages/orcia-core/src/orcia_core/bootstrap/models.py` (`< 240` lines) and `packages/orcia-core/src/orcia_core/bootstrap/engine.py` (`< 280` lines):
  - `ModelRouterService`: registry of LLM endpoints by family (`anthropic`, `openai`, `mistral`, etc.), connectivity verification, and deterministic orthogonality Gate requiring **at least 2 distinct active and verified model families** (`AD-10`, raises `ModelOrthogonalityViolationError` `HTTP 422 ERR_MODEL_ORTHOGONALITY_VIOLATION` if $< 2$ families).
  - `SystemBootstrapWorkflowService` implementing the governed system workflows `orcia://system/bootstrap/*`:
    1. `execute_init_organization` (`orcia://system/bootstrap/init-organization`, reserved for `PLATFORM_ADMIN`): Deterministic Gate blocking as long as (a) the authentication configuration (`OIDC` and/or `LOCAL Argon2id`) and RBAC mapping are invalid and (b) `ModelRouterService` has not verified $\ge 2$ distinct LLM families; then seeds the base catalog.
    2. `execute_init_workspace` (`orcia://system/bootstrap/init-workspace`, self-service accessible to `TEAM_LEAD` and `PLATFORM_ADMIN`): configures the team and its sub-teams, defines `TEAM` standards and `3_TEAM` Ontology, creates `1..N` solution Workspaces with their `WORKSPACE` overrides (`AD-14`) and `3_WORKSPACE` Ontology (Deterministic Gate rejecting any ontology term conflict with N1/N2/`3_TEAM`), pre-assigns invited members (`human_profile_archetype` + roles), and prepares their `init-user` trigger.
    3. `execute_init_user` (`orcia://system/bootstrap/init-user`, triggered automatically on a member's first login or via explicit call): confirms the member's *Human Profile* and links their **Jira**, **Confluence**, and **Git** accounts in `passthrough` mode (`AES-256-GCM`).
    4. `execute_init_datasource` (`orcia://system/bootstrap/init-datasource`, repeatable by a `TEAM_LEAD` or `PLATFORM_ADMIN` to attach `N × git://`, `N × confluence://` with `space_key`/label CQL filters, `N × jira://` with JQL filters, `db://`, `nexus://`): Deterministic Gate rejecting publication (`HTTP 422`) until (a) the *Permission Broker* YAML/Markdown card is authored and signed as a **Human Anchor** (`human_anchor_justification` $\ge 30$ chars + `human_anchor_signature` + `human_anchor_author_id`, otherwise `HumanAnchorRequiredError` `HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED`) and (b) `freshness_ttl_days` is provided (`1 <= freshness_ttl_days <= 3650`, otherwise `ValidationDomainError` `HTTP 422 ERR_VALIDATION_FAILED`).

### 2.3. FastAPI Backend Layer & OpenAPI Contracts (`apps/api/` & `packages/api-client/`)
- Create `packages/orcia-core/src/orcia_core/schemas/bootstrap.py` and `apps/api/src/orcia_api/routers/bootstrap.py`:
  - `GET /api/v1/bootstrap/state`
  - `POST /api/v1/bootstrap/init-organization`
  - `POST /api/v1/bootstrap/init-workspace`
  - `POST /api/v1/bootstrap/init-datasource`
  - `POST /api/v1/bootstrap/init-user`
- Regenerate `packages/api-client` (`openapi.json`, `src/generated/schema.ts`, `src/index.ts`) with `0-diff`.

### 2.4. Design System (`packages/ui`) & Direction C Next.js UI (`apps/web/`)
- Create in `@orcia/ui` (`packages/ui/src/shell/BootstrapOnboardingPanel.tsx`) the Day-0 bootstrap & Autonomous Team Onboarding panel (`UX-DR3`, `FR-28`) including the **`Human-Led Anchor Card` (`human-led-anchor-card`)** in Violet `#6D28D9` (`--color-human-led-violet` / `--color-human-led-violet-bg` `#F5F3FF`, exclusively reserved for Human Anchors) which locks `init-datasource` publication until a human justification $\ge 30$ characters and the author's signature are entered, with zero AI auto-completion button.
- Integrate `BootstrapOnboardingPanel` into module **⚙️ 7. Administration & Workspace Steering** (`ModuleWorkspaceView.tsx`) with `100%` parity across `fr.ts` and `en.ts` dictionaries.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1. Files Created & Modified
| File | Action | Role & Responsibility | Lines |
| :--- | :--- | :--- | :---: |
| `infra/migrations/versions/0005_story_1_5_system_bootstrap_workflows_and_onboarding.py` | Created | Alembic migration `0005` (`llm_model_endpoints`, `system_bootstrap_runs`, `user_onboarding_states`, `UUIDv7`). | 100 |
| `packages/orcia-core/src/orcia_core/bootstrap/workflow_bootstrap_seeds.py` | Created | Seeds for the 6 `orcia://system/bootstrap/*` workflows, the 3 orthogonal LLM families, and initial runs. | 221 |
| `infra/scripts/maintenance/04_backfill_system_bootstrap.py` | Created | Idempotent maintenance script (`--dry-run` / `--apply`) for system bootstrap. | 283 |
| `packages/orcia-core/src/orcia_core/bootstrap/models.py` | Created | Pure models `LlmModelEndpoint`, `SystemBootstrapWorkflowSpec`, `SystemBootstrapRunRecord`, `UserOnboardingState`. | 266 |
| `packages/orcia-core/src/orcia_core/bootstrap/engine.py` | Created | `ModelRouterService` ($\ge 2$ LLM families `AD-10`) and `SystemBootstrapWorkflowService` (`init-organization`, `init-workspace`, `init-datasource`, `init-user`). | 282 |
| `packages/orcia-core/src/orcia_core/schemas/bootstrap.py` | Created | Pydantic v2 schemas (`extra="forbid"`) for `/api/v1/bootstrap/*`. | 257 |
| `apps/api/src/orcia_api/routers/bootstrap.py` | Created | FastAPI router `/api/v1/bootstrap/*` with Deterministic Gates and RBAC guardrails. | 266 |
| `packages/ui/src/shell/BootstrapOnboardingPanel.tsx` | Created | Pure `@orcia/ui` component for Day-0 bootstrap, `TEAM_LEAD` onboarding, and `Human-Led Anchor Card` (`#6D28D9`, `UX-DR3`). | 279 |
| `apps/web/src/components/ModuleWorkspaceView.tsx` & `fr.ts`/`en.ts` | Modified | Integration into **⚙️ 7. Administration** and `fr`/`en` translations. | 236 / 221 |
| `tests/unit/test_system_bootstrap.py` & `tests/integration/test_real_containers.py` | Created / Modified | Unit tests (`pytest` + `hypothesis`) and `testcontainers` integration tests (migration `0005` + backfill `04`). | 280 / 277 |

### 3.2. Quantitative Results, Metrics & Quality
- **Python Test Coverage (`pytest --cov=packages/orcia-core --cov-fail-under=90`)**: **`97.74%`** overall on `packages/orcia-core` (`32 passed`), including **`100%`** on `bootstrap/models.py`, `bootstrap/seeder.py`, `bootstrap/workflow_bootstrap_seeds.py`, `schemas/bootstrap.py`, and **`92%`** on `bootstrap/engine.py`.
- **TypeScript Coverage & Tests (`pnpm turbo run lint typecheck test`)**: **`9/9` Turborepo tasks succeeded**.
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0 errors`
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: `0 errors` (`58 source files`)
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: `{"ok": true, "total_findings": 0}`
  - `npx gitnexus analyze` & `gitnexus_detect_changes()`: impact graph verified with no regression.

### 3.3. Validation & Test Procedure (5 Layers `AD-17`)
- **Layer 1 — Unit & Property-Based Tests (`pytest` + `hypothesis`, `Vitest`)**: Validation of the `init-organization` Deterministic Gate ($\ge 2$ distinct LLM families via `ModelRouterService` + Auth/RBAC), autonomous `init-workspace` onboarding by a `TEAM_LEAD` (multi-workspace, `TEAM`/`WORKSPACE` overrides, `3_TEAM`/`3_WORKSPACE` ontology conflict detection), `init-user` trigger at first login (`AES-256-GCM`-encrypted Git/Jira/Confluence `passthrough` binding), `init-datasource` Deterministic Gate (`HTTP 422` rejection if *Permission Broker* card lacks a Human Anchor signature $\ge 30$ chars or misses `freshness_ttl_days`, multi-source attachment `N × git://`, `N × confluence://` CQL, `N × jira://` JQL), and the `@orcia/ui` `BootstrapOnboardingPanel` component.
- **Layer 2 — Integration Tests (`testcontainers-python`: PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO)**: Verification of the full cycle `alembic upgrade head -> downgrade 0004_story_1_4 -> downgrade base -> upgrade head` and idempotency of `04_backfill_system_bootstrap.py` (`--dry-run` rollback then `--apply` commit).
- **Layer 3 — API Contract Tests (`openapi-typescript` 0-diff + `Schemathesis`)**: `0 diff` on `packages/api-client` and OpenAPI 3.1 + RFC 9457 compliance validated by `Schemathesis`.
- **Layer 4 — AI Orchestration Tests (`DeterministicCassetteLLM`)**: Deterministic validation with no external LLM calls (`$0`).
- **Layer 5 — E2E & Accessibility Tests (`@playwright/test` Desktop `1600x1000` & Mobile `390x844`)**: Verification in **⚙️ 7. Administration** of `BootstrapOnboardingPanel`, `Human-Led Anchor Card` (`#6D28D9`, locking $< 30$ characters then unlocking after human signature), and `0` WCAG 2.1 AA violations (`@axe-core/playwright`).
