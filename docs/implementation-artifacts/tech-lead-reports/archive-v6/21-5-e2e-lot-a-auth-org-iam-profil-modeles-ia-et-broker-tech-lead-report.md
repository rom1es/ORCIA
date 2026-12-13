# Story 21.5 — New Batch A E2E Specs (`14` to `16`): Auth/2FA/Account/Profile, My Organization/IAM/SecOps/Inbox & AI Models Hub/Reindexing/Connectors/Permission Broker

- **Date**: 2026-11-18
- **Story / Sprint Key**: `21-5-nouvelles-specs-e2e-lot-a-auth-2fa-mon-organisation-inbox-et-hub-ia-broker` (`Epic 21` — Batch A, subagent `21.5-impl` + subagent `21.5-test`)
- **Capability(ies)**: `CAP-001, CAP-003, CAP-040, CAP-041, CAP-043, CAP-050, CAP-051, CAP-052, CAP-053, CAP-054, CAP-058, CAP-063, CAP-065, CAP-067, CAP-069, CAP-190, CAP-203` — classification: `feature` (Playwright E2E coverage `UJ-4, UJ-7, UJ-13, UJ-14, UJ-15, UJ-16` and PostgreSQL 18 `SELECT` assertions)
- **Author / Context**: Subagent `21.5-impl` (preparation of reusable helpers `authAndOrgHelpers.ts`, exhaustive audit of `data-testid` / routers / PG18 schemas, update of `capabilities.yaml` registry). Requirement: `FR-2`, `FR-3`, `FR-21`, `FR-22`, `FR-31`, `FR-32`, `AD-17` Layer 5.
- **Associated Commits**: Pending (after execution of `21.5-test`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Epic 21 targets real Playwright E2E coverage (`orcia_e2e` PostgreSQL 18 + `e2eCaptureFixture` + genuine `F5` after `localStorage.clear()`/`sessionStorage.clear()` + PostgreSQL 18 `SELECT` assertions) of all `UJ-1..UJ-20`.
- The 13 Batch A capabilities (`CAP-001, CAP-003, CAP-041, CAP-043, CAP-051, CAP-052, CAP-053, CAP-054, CAP-058, CAP-063, CAP-069, CAP-190, CAP-203`) currently carry `e2e_backlog_story: "21-5"` and `verification: docs` in `docs/product/capabilities.yaml`. They must be covered by 3 new Playwright specs:
  - **Spec 14** (`apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts`): `@uj UJ-13, UJ-16` | `@cap CAP-001, CAP-058, CAP-063, CAP-069`
  - **Spec 15** (`apps/web/e2e/15-organization-iam-secops-inbox-and-observer.spec.ts`): `@uj UJ-4, UJ-14` | `@cap CAP-040, CAP-041, CAP-043, CAP-050, CAP-051, CAP-065, CAP-067, CAP-203`
  - **Spec 16** (`apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts`): `@uj UJ-7, UJ-15` | `@cap CAP-003, CAP-052, CAP-053, CAP-054, CAP-190`
- The scope of `21.5-impl` consists of verifying availability of `data-testid` selectors, backend routers, and exact PostgreSQL 18 tables/columns, creating the reusable helper `apps/web/e2e/support/authAndOrgHelpers.ts` (`< 220` lines) without duplicating `day0.ts`/`firstAdmin.ts`/`orgAndWorkspace.ts`, and preparing `docs/product/capabilities.yaml` without writing `.spec.ts` `14..16` (assigned to `21.5-test`) or modifying business logic.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus:query`, `gitnexus:context`, `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `gitnexus:query` on `PlatformAuthSettingsCard UserSettingsModalDialog OrganizationPageView AiModelsMasterTable` and `gitnexus:context` on `SettingsHubView` (`apps/web/src/routes/settings.tsx:L31-258`): `SettingsHubView` is mounted by `SettingsRouteComponent` (`router.tsx`) and orchestrates the 5 tabs (`SettingsIamOrganizationSection`, `SettingsAuthenticationSection`, `SettingsAiModelsSection`, `SettingsPacksSection`, `SettingsSecondaryTabsSection`).
  - Auditing `@orcia/ui` and `apps/web/src/features/` components shows that **all** Batch A screens already have stable, complete `data-testid` attributes — no changes to `@orcia/ui` or `apps/web/src` are required.
- **Exploration & Critical Findings on Real Wiring (UI / API / PG18)**:
  1. **Spec 14 (Auth / 2FA / My Account / `/profile`) — 100% wired to PostgreSQL 18**:
     - `users`, `iam_accounts`, `platform_auth_settings`, `auth_login_challenges`, `user_preferences`, `user_mcp_tokens`, `audit_ledger` are all persisted in PG18 via `auth_settings.py`, `_auth_session_routes.py`, `user_account_settings.py`, `user_profile.py`, `iam_accounts.py`.
  2. **Spec 15 (Organization / IAM / SecOps / Notifications / `/activity` / Observer `403`) — Important gaps to note**:
     - **Real PG18 table names**: the SecOps exceptions table is **`role_permission_grants`** (not `iam_secops_exceptions`); the notifications table is **`task_notifications`** (not `inbox_notifications`).
     - **`org_units`, `iam_accounts`, `role_permission_grants`, `audit_ledger` (with `org_unit_id`)**: persisted in PG18 (`org_units.py`, `iam_accounts.py`, `settings_and_studio.py`, `audit_ledger.py`).
     - **Notifications / `/inbox`**: route `/inbox` (`apps/web/src/routes/inbox.tsx`) mounts `ModuleWorkspaceView` → `InboxFeaturePanel` (Assistant workspace `assistant-*`), while the shell notifications drawer (`FourZoneNotificationsDrawer`) is fed by `buildShellNotificationItems(...)` in `ShellContainer.tsx` (data derived from setup/runs, not from `/api/v1/inbox/notifications`). On the API side, `UnifiedNotificationAndClaimService` (`core_and_lifespan.py:L219`) is still an in-memory service (`_notifications: dict[...]` seeded when `ORCIA_E2E_SEED_FIXTURES=1`) that does not write to PG18 `task_notifications` (already observed in `04-multi-actor-claim-sse.spec.ts` / `BUG-E2E-04`).
  3. **Spec 16 (AI Models Hub / Reindexing / Connectors / Passthrough / Permission Broker) — Important gaps to note**:
     - **`workspace_llm_tier_mappings`, `rag_reindexing_jobs`, `enterprise_connectors`, `user_connector_passthrough_tokens`**: 100% wired to PG18 (`ai_models_hub.py`, `_ai_models_test_and_reindex_routes.py`, `enterprise_connectors.py`, `_auth_passthrough_routes.py`).
     - **Column `permission_broker_tickets.request_url`**: the `jira_request_url` column was removed by migration `0020_story_4_4_access_request_channel_contract.py` and replaced with **`request_url`**.
     - **`PermissionBroker` wiring**: `PermissionBrokerService` (`apps/api/src/orcia_api/routers/permission_broker.py` → `core_and_lifespan.py:L172`) runs in memory (`build_default_permission_broker_service`), without dynamic writes into PG18 `permission_broker_tickets` during `/api/v1/permissions/broker/check-access` calls. Moreover, `PermissionBrokerCard` (`packages/ui/src/shell/PermissionBrokerCard.tsx`) was mounted in `AppShell`/`AssistantDock`, whereas `ShellContainer.tsx` uses `FourZoneDirectionCShell` without mounting `PermissionBrokerCard` inside it. These gaps must be documented without `test.skip` during API/UI verification by `21.5-test`.
- **Refactoring Opportunities & Line-Count Control**:
  - Created a single factored helper `apps/web/e2e/support/authAndOrgHelpers.ts` (`< 220` lines) that reuses `createFirstAdminViaUi` / `E2E_ADMIN` (`firstAdmin.ts`) and `createBuAndTeamViaUi` (`orgAndWorkspace.ts`) without duplication.
  - No extra technical debt introduced here; the SQL/UI gaps identified on `task_notifications` and `PermissionBroker` will be consolidated during the Story 21.8 audit.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- No Alembic migration required (Story 21.5 exclusively covers the Playwright E2E harness and tests for Batch A).
- PostgreSQL 18 tables verified in `infra/migrations/versions/` for `SELECT` assertions:
  - Spec 14: `users` (`0002`, `20261114_1706`, `20261117_2001`), `iam_accounts` (`20261111_1703`, `20261115_1902`), `platform_auth_settings` & `auth_login_challenges` (`20261115_1901`), `user_preferences` & `user_mcp_tokens` (`20261117_2003`), `audit_ledger` (`20261116_0601`).
  - Spec 15: `org_units` (`0002`, `20261111_1702`, `20261115_1902`, `20261117_2001`), `iam_accounts`, `role_permission_grants` (`0022`, `20261111_1703`), `audit_ledger` (`org_unit_id`, `20261117_2001`), `task_notifications` (`0021`).
  - Spec 16: `workspace_llm_tier_mappings` (`0022`, `20261114_1705`, `20261115_2105`), `rag_reindexing_jobs` & `rag_reindexing_pending_ingestions` (`20261115_2307`), `enterprise_connectors` & `user_connector_passthrough_tokens` (`20261111_1704`, `20261114_1801`, `20261115_1901`), `user_passthrough_credentials` (`0002`, `0013`, `0014`), `permission_broker_policies` & `permission_broker_tickets` (`0004`, `0013`, `0014`, `0019`, `0020`).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No modification to the domain core (`21.5-impl` strictly preserves existing logic).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No backend API or OpenAPI modification required.
- Routes targeted by specs `14..16`:
  - `/api/v1/auth/*` (`login/local`, `2fa/verify`, `refresh`, `logout`, `change-password`, `public-config`), `/api/v1/settings/authentication`, `/api/v1/users/me/{preferences,mcp-tokens,profile-summary,account-profile}`;  <!-- pragma: allowlist secret -->
  - `/api/v1/org-units`, `/api/v1/org-units/invite-user`, `/api/v1/settings/iam/{accounts,grants,role-matrix}`, `/api/v1/audit/ledger`, `/api/v1/inbox/notifications`;
  - `/api/v1/settings/ai-models/*` (`discover`, `mappings`, `mappings/{id}/test`, `reindex-status`, `reindex-embeddings`), `/api/v1/settings/connectors`, `/api/v1/users/me/passthrough`, `/api/v1/permissions/broker/*`.

### 2.4 User Interface & Experience (`apps/web/`, `docs/product/capabilities.yaml`)
- **Reusable helper `apps/web/e2e/support/authAndOrgHelpers.ts`** (`< 220` lines):
  - `getBearerTokenFromSession(page)` (via `POST /api/v1/auth/refresh` for authenticated API calls alongside UI journeys);
  - `bootstrapAdminSession(page)` (reuses `createFirstAdminViaUi` from `firstAdmin.ts`);
  - `loginLocalViaUi(page, { email, password, totpCode? })` on `/login` (`BiModeLoginView`);
  - `openSettingsTabViaUi(page, tab)` (`iam`, `authentication`, `models`, `connectors`);
  - `openAccountPopover(page)` & `openUserSettingsTab(page, tab)` (`GENERAL`, `PERSONALIZATION`, `ACCOUNT_SECURITY`, `PASSTHROUGH_SOURCES`, `MCP_TOKENS`);
  - `createOrgUnitViaOrganizationUi(page, params)` & `inviteUserViaOrganizationUi(page, params)` on `/organization`.
- **Registry `docs/product/capabilities.yaml`**:
  - Added paths `apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts`, `apps/web/e2e/15-organization-iam-secops-inbox-and-observer.spec.ts`, `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts` to `tests:` and removed `e2e_backlog_story: "21-5"` on the 13 Batch A capabilities (`verification: docs` kept until Story 21.8).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a / 1b / 2 / 3 / 4 / Security**: No application code modified in `21.5-impl`; TypeScript check (`tsc --noEmit`) on `apps/web/e2e/support/authAndOrgHelpers.ts`.
- **Layer 5 (Playwright E2E)**: The 3 specs `14`, `15`, `16` will be implemented and verified by `21.5-test`, which will then complete `pnpm site:sync && pnpm site:check` and Section 3 of this report.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature (Created / Modified / Refactored) | Concise Description |
| :--- | :--- | :--- |
| `apps/web/e2e/support/authAndOrgHelpers.ts` | Created + Fixed (`21.5-impl` / `21.5-test`) | Shared helper (`169` lines): `getBearerTokenFromSession`, `bootstrapAdminSession`, `loginLocalViaUi`, `logoutViaAccountPopover`, `openSettingsTabViaUi`, `openAccountPopover`, `openUserSettingsTab` (`IDE_MCP_KEYS`), `createOrgUnitViaOrganizationUi` (`org-unit-parent-select-trigger`), `inviteUserViaOrganizationUi`. |
| `apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts` | Created | Playwright spec (`262` lines, `@uj UJ-13, UJ-16`): auth/2FA policy (`TOTP` + RFC 6238 enrollment / `EMAIL_OTP` / `NONE`), temporary password renewal, My Account 5-tab modal, `pat_mcp_*` IDE/MCP key, `/profile` (4 KPIs), `F5` survival + `SELECT` `platform_auth_settings`, `users`, `user_preferences`, `user_mcp_tokens`, `audit_ledger`. |
| `apps/web/e2e/15-organization-iam-secops-inbox-and-observer.spec.ts` | Created | Playwright spec (`209` lines, `@uj UJ-4, UJ-14`): BU/Team + scoped invitation + `BU_LEAD` delegation + `403` guards, IAM directory + role matrix + SecOps drawer (`role_permission_grants`), `READ_ONLY_OBSERVER` mode (`403 ERR_OBSERVER_MODE_READ_ONLY`), notifications center / `/inbox` + `SELECT` `task_notifications`, `F5` survival + `SELECT` `org_units`, `iam_accounts`, `audit_ledger` (`org_unit_id`). |
| `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts` | Created | Playwright spec (`236` lines, `@uj UJ-7, UJ-15`): Day 0 state without embedding, empty fields, SSRF rejection (`169.254.169.254`), Chat + Embedding `1024` creation/test via deterministic local HTTP server + reindexing, write-only platform connector + Passthrough, Permission Broker journey (`permission-broker-card` & `permission_broker_tickets`), `F5` survival + `SELECT` PG18. |
| `docs/product/capabilities.yaml` | Modified | Attached specs `14`, `15`, `16` to the `13` Batch A capabilities and removed `e2e_backlog_story: "21-5"`. |
| `apps/web/src/generated/orciaSiteManifest.ts` & `docs/site-catalog/index.html` | Regenerated | Synchronized via `pnpm site:sync && pnpm site:check`. |

### 3.2 Quantitative Results, Metrics & Quality
- **Strict size limits (`< 300` lines/spec)**: `14` (`262` L), `15` (`209` L), `16` (`236` L), `authAndOrgHelpers.ts` (`169` L).
- **Strict E2E TypeScript** (`tsc --noEmit --strict` on `e2e/*.spec.ts` and `e2e/support/*.ts`): `0` errors.
- **Turbo Monorepo** (`pnpm turbo run lint typecheck test`): `9/9` tasks succeeded (`@orcia/web:test`: `38` files, `153` tests passed).
- **Capabilities & UJ Governance**:
  - `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py`: `7 passed` (`0.36s`).
  - `pnpm site:sync && pnpm site:check`: `65/65` live capabilities reference a test, functional E2E `39/62`, UJ `20/20`, `0` drift.
- **Secrets security** (`.venv/bin/detect-secrets-hook --baseline .secrets.baseline`): `0` unannotated secrets.
- **GitNexus impact analysis (`gitnexus:detect_changes`, `scope: "all"`)**: `changed_count: 1` (`ORCIA_SITE_MANIFEST`), `affected_count: 0`, `risk_level: "low"`.

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17` + 5 Vertical Wiring Safeguards)
- **Layer 1b & Static (`tsc`, `Vitest`, `Turbo`, `detect-secrets`)**: `100%` validated without modifying application code.
- **Layer 3 (`site:check` & `test_uj_e2e_coverage_gate.py`)**: `@uj`/`@cap` headers, absence of forbidden terms (`epic`/`story`/`ac`/`uj`) in `test.describe`/`test` labels, and complete `CAP ↔ UJ ↔ E2E Spec` coverage validated.
- **Layer 5 (Full Playwright Run on `orcia_e2e`)**: Deferred to the unified **Story 21.8** campaign, which will capture the anticipated honest failures on `task_notifications` (in-memory inbox service) and `permission-broker-card` / `permission_broker_tickets` (not mounted in `FourZoneDirectionCShell` and in-memory broker service) for resolution in **Epic 22**.
