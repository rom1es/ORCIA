# Story 17.4 — `Connecteurs & SSO` Tab (Platform Foundation), `👤 Mon Compte` Enrichment (`Passthrough` per Connector) & RAG Sync in `Mes Espaces › Sources` with Referent Member Fallback

- **Date**: `2026-11-11`
- **Story / Sprint Key**: `17-4-connecteurs-sso-socle-compte-utilisateur-passthrough-et-repli-referent-rag` (`Epic 17` — final User Story closing Epic 17)
- **Capability(ies)**: `CAP-003`, `CAP-054`, `CAP-063`, `CAP-080` — classification: `feature`
- **Author / Context**: Complete resolution of the structural confusion between **Platform Foundation Enterprise Connectors & SSO** (`/settings` › tab 4 `Connecteurs & SSO`), **Personal `Passthrough` Tokens per Tool** (`👤 Mon Compte` › `Mes Connexions Outils`) ensuring nominative attribution of Jira/Git actions, and **Workspace Document Sources** (`Mes Espaces › Sources`) equipped with an explicit read-only RAG sync identity choice (`SERVICE_ACCOUNT` vs `TEAM_REFERENT_USER` with automatic pause fallback `PAUSED_REFERENT_RENEWAL_REQUIRED`). Covered requirements: `FR-21`, `FR-22`, `FR-31`, `FR-32`, `FR-34`, `AD-6`, `AD-19`, `AD-21`, `NFR-SEC-4`.
- **Associated Commits**: _To be completed in Section 3 after CI gate validation_

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Structural anomalies identified during the Epic 17 audit (Decisions #8, #9, #10, #11)**:
  1. **`workspaces[0]` pollution and fake secret in `/settings`**: `SettingsSecondaryTabsSection.tsx` used a purely ephemeral `<SecretField />` in `useState` (lost on `F5`) and called `registerDatasource({ workspaceName: workspaces[0]?.name })`, injecting a stray project source into the first workspace instead of registering a Platform Foundation enterprise tool instance.
  2. **Incomplete `👤 Mon Compte` modal**: `UserSettingsModalTabs.tsx` displayed only two static lines in `Profil & Sécurité` (without read-only FinOps billing teams) and a simple local `Tester ma connexion` button in `Mes Connexions aux Outils` instead of a personal `AES-256-GCM` encrypted token per enterprise Connector (once per Jira/GitLab/Confluence tool, never once per source) or direct opening to a target tab from the *Cold-Start* banner.
  3. **No pragmatic fallback for RAG indexing without an IT Service Account**: `WorkspaceDetailTabsPanel.tsx` did not distinguish the read-only indexing identity (`Compte de service` vs `Membre référent de l'équipe`) and did not detect team departure, account deactivation, or referent token revocation (`PAUSED_REFERENT_RENEWAL_REQUIRED`).
- **Non-negotiable invariants (`ARCHITECTURE-SPINE.md` & `GEMINI.md`)**:
  - **`AD-21` Write-Only Isolation + `AES-256-GCM`** (`PassthroughVaultCipher`): no admin secret (`encrypted_admin_secret`) or user token (`encrypted_token`) is ever returned in plaintext; only `SecretStatus` (`{ configured, fingerprint: "sha256:<8-hex>", updated_at }`) is exposed.
  - **Mandatory anti-SSRF guardrail**: strict `base_url` validation rejecting `169.254.169.254`, `169.254.0.0/16`, `fe80::/10`, `metadata.google.internal`, `100.100.100.200` with `HTTP 422 ERR_UNSAFE_CONNECTOR_ENDPOINT_URL` (RFC 9457) while allowing `.local` and `.internal` (`https://gitlab.corp.internal`).
  - **`@orcia/ui` & `orcia_core.permissions` purity**: zero `@orcia/api-client` / `@tanstack/react-router` imports in `packages/ui`, zero SQL/FastAPI imports in `orcia_core.permissions`, and zero files `> 350–400` lines.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `gitnexus_impact({target: "UserAccountDropdownAndSettingsModal", direction: "upstream"})`: `impactedCount: 3`, risk `LOW` (`InnerShellContainer` $\rightarrow$ `ShellContainer` $\rightarrow$ `RootLayoutComponent`). Adding optional controlled props (`activeTab` / `onActiveTabChange`, `accountProfile`, `passthroughConnectors`, `onSavePassthroughToken`, `onRevokePassthroughToken`) maintains `100%` backward compatibility with existing `@orcia/ui` unit tests.
  - `gitnexus_context({name: "WorkspaceDetailTabsPanel"})`: `1` direct caller (`WorkspaceStudioCardsAndDetailView.tsx`), process `proc_207_workspacestudiocards`.
  - `gitnexus_impact({target: "PassthroughVaultCipher", direction: "upstream"})`: reused by `AuthAndOrganizationService`, `PermissionBrokerService`, and `EnvelopeVaultSecretProvider` — proven canonical `AES-256-GCM` HKDF-SHA256 cryptographic primitive.
- **PostgreSQL 18 Schema Exploration (`0002` & `0013`)**:
  - The `workspace_datasources` table (`0002`) has `id UUID PK`, `workspace_id UUID FK workspaces(id)`, `alias VARCHAR(128)`, `scheme VARCHAR(32) FK connector_schemes(scheme)` (`0013`), `uri TEXT`, `role VARCHAR(64)`, `execution_identity VARCHAR(32)` (`passthrough | service_principal`), `freshness_ttl_days INT`, and `UNIQUE (workspace_id, alias)`.
  - Migration `20261111_1704` additively and reversibly extends `workspace_datasources` with `connector_id UUID NULL REFERENCES enterprise_connectors(id) ON DELETE SET NULL`, `sync_identity_mode VARCHAR(32) NOT NULL DEFAULT 'SERVICE_ACCOUNT'`, `service_account_id VARCHAR(128) NULL`, `referent_user_id VARCHAR(128) NULL`.
- **Refactoring Opportunities & Line-Count Control (`< 350` lines)**:
  - Proactive split of files near the limit before feature additions:
    - `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` (`393` lines) $\rightarrow$ extract types/constants to `UserAccountDropdownTypes.ts` (`~135` lines) + main component (`~270` lines).
    - `packages/ui/src/primitives/UserSettingsModalTabs.tsx` (`304` lines) $\rightarrow$ extract Profile & Passthrough tabs into `UserSettingsProfileAndPassthroughTabs.tsx` (`~220` lines) + `UserSettingsModalTabs.tsx` (`~195` lines).
    - `apps/web/src/components/ShellContainer.tsx` (`384` lines) $\rightarrow$ extract the header control connected to `@orcia/api-client` into `ShellHeaderAccountControl.tsx` (`~170` lines), bringing `ShellContainer.tsx` under `355` lines.
    - `apps/web/src/features/workspaces/WorkspaceDetailTabsPanel.tsx` (`375` lines) $\rightarrow$ extract the `SOURCES` tab into `WorkspaceSourcesRagTab.tsx` (`~310` lines), bringing `WorkspaceDetailTabsPanel.tsx` under `190` lines.
    - `SettingsSecondaryTabsSection.tsx` delegates to `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx` + `EnterpriseConnectorModal.tsx` (`< 320` lines each).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/20261111_1704_story_17_4_connectors_passthrough_and_rag_referent.py`)
- Revision `20261111_1704` (`down_revision = "20261111_1703"`), pure raw SQL (`op.execute(sa.text(...))`), zero ORM imports:
  1. Create `enterprise_connectors` (`UUIDv7` PK, `connector_kind` `GITLAB | JIRA | CONFLUENCE | OIDC_SSO | S3_OBJECT_STORE`, `name`, `base_url`, `auth_mode` `OAUTH2_PASSTHROUGH | PERSONAL_ACCESS_TOKEN | OIDC_FEDERATION | SERVICE_SECRET`, `encrypted_admin_secret`, `admin_secret_fingerprint`, `admin_secret_updated_at`, `enabled`, `created_at`, `updated_at`) + index `idx_enterprise_connectors_kind_enabled`.
  2. Create `user_connector_passthrough_tokens` (`UUIDv7` PK, `user_id`, `connector_id FK ON DELETE CASCADE`, `external_author_login`, `encrypted_token`, `secret_fingerprint`, `status`, `updated_at`, `UNIQUE (user_id, connector_id)`) + index `idx_user_connector_passthrough_user`.
  3. Extend `workspace_datasources` (`connector_id`, `sync_identity_mode`, `service_account_id`, `referent_user_id`) + index `idx_workspace_datasources_connector_id`.
  4. Full `downgrade()` dropping indexes/columns from `workspace_datasources`, `user_connector_passthrough_tokens`, and `enterprise_connectors` in reverse order.

### 2.2 Hexagonal Core (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/permissions/errors.py`: add bilingual FR/EN `UnsafeConnectorEndpointUrlError` (`HTTP 422 ERR_UNSAFE_CONNECTOR_ENDPOINT_URL`) registered in `PERMISSIONS_ERROR_CATALOG` and `apps/api/src/orcia_api/errors/registry.py`.
- `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py` (pure domain `0` SQL / `0` FastAPI):
  - `validate_safe_connector_base_url` (strict anti-SSRF on Cloud/link-local metadata, allows `.local` / `.internal`).
  - `compute_secret_fingerprint`, `pack_encrypted_secret` / `unpack_encrypted_secret` via `PassthroughVaultCipher` (`AES-256-GCM`).
  - `evaluate_datasource_sync_health` deterministically computing `ACTIVE` vs `PAUSED_REFERENT_RENEWAL_REQUIRED` (`REFERENT_LEFT_TEAM` | `REFERENT_ACCOUNT_DISABLED` | `REFERENT_TOKEN_MISSING`).
  - `EnterpriseConnectorsGovernanceService` for non-PG in-memory mode (`ORCIA_DISABLE_PG_BOOTSTRAP_SYNC=1`) and fast unit tests.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py` & `sql_workspace_datasources.py`:
  - Async PostgreSQL 18 adapters without `N+1` queries, encrypting secrets via `PassthroughVaultCipher` prior to `INSERT/UPDATE`, resolving billing teams (`org_units`) for `/users/me/account-profile`, and dynamically computing `sync_status` + `sync_status_reason` on workspace source read/write.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/enterprise_connectors.py` (registered in `SCHEMA_DOMAIN_MODULES` of `scripts/export_openapi.py`).
- `apps/api/src/orcia_api/routers/enterprise_connectors.py`:
  - `GET / POST / PATCH / DELETE /api/v1/settings/connectors` (mutations restricted to `PLATFORM_ADMIN` / `SECOPS`, `403 ERR_OBSERVER_MODE_READ_ONLY` in observer mode).
  - `GET /api/v1/users/me/account-profile`
  - `GET /api/v1/users/me/passthrough-tokens`
  - `PUT / DELETE /api/v1/users/me/passthrough-tokens/{connector_id}` (`403 ERR_OBSERVER_MODE_READ_ONLY` in observer mode).
- `apps/api/src/orcia_api/routers/workspace_datasources.py`:
  - `GET / POST /api/v1/workspaces/{workspace_id}/datasources`
  - `PATCH /api/v1/workspaces/{workspace_id}/datasources/{datasource_id}`
- `0-diff` regeneration of `packages/api-client/openapi.json` and `packages/api-client/src/generated/` + typed methods in `packages/api-client/src/domains/catalogAndPermissions.ts`.

### 2.4 UI & User Experience (`packages/ui/` & `apps/web/`)
- **`Connecteurs & SSO` Tab** (`apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx` + `EnterpriseConnectorModal.tsx`): permanent removal of `workspaces[0]` pollution, full PostgreSQL 18 CRUD (`F5` survival), Write-Only `SecretStatus` badge (`sha256:<8-hex>` or Passthrough notice without admin secret), `.orcia-ds-btn-danger` delete button, and explicit display of RFC 9457 errors (`422` SSRF / `403` Observer).
- **`👤 Mon Compte` Modal** (`packages/ui/src/primitives/UserSettingsProfileAndPassthroughTabs.tsx` + `apps/web/src/components/ShellHeaderAccountControl.tsx` + `authSessionStore.ts` `openUserSettingsModalAtTab`):
  - `Profil & Sécurité` tab: real identity, active role badges, and read-only section `Mes équipes & rattachements FinOps`.
  - `Mes Connexions aux Outils` tab: platform enterprise connectors, explanation of Jira/Git nominative attribution, external `@login` input + Write-Only personal token (`PUT`) and revocation (`DELETE`) persisted across `F5`.
- **`Mes Espaces › Sources`** (`apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx`):
  - Soft 1-click *Cold-Start* banner opening directly `👤 Mon Compte › Mes Connexions aux Outils` (`PASSTHROUGH_SOURCES`).
  - Explicit RAG sync identity choice between `Compte de service (recommandé)` (`SERVICE_ACCOUNT`) and `Membre référent de l'équipe (repli sans compte de service)` (`TEAM_REFERENT_USER`).
  - `Synchronisation active` badge vs amber badge `Synchronisation en pause — Référent à renouveler` (`PAUSED_REFERENT_RENEWAL_REQUIRED`) + quick action `Renouveler le référent` (`PATCH`) and reminder of current reader `Passthrough` filtering on `[S1]`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a (Python Unit Tests)**: `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py` (anti-SSRF, `AES-256-GCM` & canary secret absent from DTOs, `sync_status` state machine on team departure / disabled account / revoked token).
- **Layer 1b (TS Unit/Component Tests `Vitest`)**: `apps/web/src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx` + `zero-dead-buttons-and-silent-catches-audit.test.tsx` + `design-system-look-and-feel-isolation.test.tsx`.
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18`)**: `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` (`upgrade -> downgrade 20261111_1703 -> upgrade`, `0` `workspaces` pollution, SSRF `422`, Observer `403`, `AES-256-GCM` encryption in SQL, `ACTIVE -> PAUSED_REFERENT_RENEWAL_REQUIRED -> ACTIVE` cycle).
- **Layer 3 (`0-diff` OpenAPI 3.1 Contracts & `lint-imports`)**: `scripts/export_openapi.py --check`, `tests/contract/test_openapi_contract.py`, `.venv/bin/lint-imports`.
- **Security Layer**: `tests/security/test_api_security_baseline.py` + canary secret and anti-SSRF assertions.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Kind | Concise Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/20261111_1704_story_17_4_connectors_passthrough_and_rag_referent.py` | Created | Bidirectional Alembic migration creating `enterprise_connectors`, `user_connector_credentials`, and extending `workspace_datasources` with `sync_identity_type`, `referent_user_id`, `sync_status`, `sync_status_reason`. |
| `packages/orcia-core/src/orcia_core/permissions/errors.py` | Modified | Added `UnsafeConnectorEndpointUrlError` (`HTTP 422 ERR_UNSAFE_CONNECTOR_ENDPOINT_URL`). |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py` | Created | Pure domain model, `PassthroughVaultCipher` encryption (AES-256-GCM), `validate_safe_connector_base_url` anti-SSRF validation, `evaluate_datasource_sync_health` RAG state machine. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py` | Created | Async PostgreSQL 18 adapter for enterprise connectors, passthrough tokens, and user profile. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources.py` | Created | PostgreSQL 18 adapter for workspace sources with dynamic RAG referent health computation. |
| `packages/orcia-core/src/orcia_core/bootstrap/__init__.py` | Modified | Exported SQL adapters and associated types. |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py` | Created | Pydantic v2 transport schemas for connectors, user passthrough, and workspace datasources. |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py` | Created | FastAPI routers for `/api/v1/settings/connectors`, `/api/v1/users/me/account-profile`, and `/api/v1/users/me/passthrough-tokens`. |
| `apps/api/src/orcia_api/routers/workspace_datasources.py` | Created | FastAPI router for `/api/v1/workspaces/{workspace_id}/datasources`. |
| `apps/api/src/orcia_api/errors/registry.py` | Modified | Registered `UnsafeConnectorEndpointUrlError`. |
| `apps/api/src/orcia_api/main.py` | Modified | Mounted `enterprise_connectors` and `workspace_datasources` routers. |
| `scripts/export_openapi.py` | Modified | Added `enterprise_connectors` domain to OpenAPI schema modules. |
| `packages/api-client/openapi.json` | Modified | Synchronized OpenAPI 3.1 schema (`0-diff`). |
| `packages/api-client/src/generated/schema.ts` | Modified | Regenerated OpenAPI TypeScript types. |
| `packages/api-client/src/generated/enterprise_connectors.ts` | Created | Generated OpenAPI client for the `enterprise_connectors` domain. |
| `packages/api-client/src/domains/catalogAndPermissions.ts` | Modified | Typed API client methods for enterprise connectors, passthrough, and workspace sources. |
| `packages/ui/src/primitives/UserAccountDropdownTypes.ts` | Created | Types and enum for `Mon Compte` tabs (`PROFILE_FINOPS`, `PASSTHROUGH_SOURCES`). |
| `packages/ui/src/primitives/UserSettingsProfileAndPassthroughTabs.tsx` | Created | `Mon Compte` tab components with FinOps attachments and anti-LastPass Write-Only tokens. |
| `packages/ui/src/primitives/UserSettingsModalDialog.tsx` | Modified | Integrated `Mon Compte` tabs and removed obsolete tabs. |
| `packages/ui/src/primitives/UserSettingsModalTabs.tsx` | Modified | Adapted user profile tabs. |
| `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` | Modified | Support for deep-linking to a specific tab (`initialTab`). |
| `packages/ui/src/index.ts` | Modified | Exported new user account components and types. |
| `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx` | Created | Platform connector management view in `/settings` (full PostgreSQL 18 CRUD, Write-Only badges, anti-SSRF). |
| `apps/web/src/features/admin/connectors/EnterpriseConnectorModal.tsx` | Created | Creation/edit modal for an enterprise connector. |
| `apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx` | Created | RAG Sources tab with identity choice (Service Account vs Referent Member) and `PAUSED_REFERENT_RENEWAL_REQUIRED` fallback alert. |
| `apps/web/src/features/workspaces/WorkspaceDetailTabsPanel.tsx` | Modified | Wired `WorkspaceSourcesRagTab` into the workspace detail view. |
| `apps/web/src/components/ShellHeaderAccountControl.tsx` | Created | Header user account control with direct open button for the `Mon Compte` modal. |
| `apps/web/src/components/ShellContainer.tsx` | Modified | Integrated user account component and centralized state management. |
| `apps/web/src/stores/authSessionStore.ts` | Modified | Added `openUserSettingsModalAtTab` action for cross-screen deep-linking. |
| `apps/web/src/routes/SettingsSecondaryTabsSection.tsx` | Modified | Integrated `EnterpriseConnectorsSettingsSection` into the `Connecteurs & SSO` tab. |
| `apps/web/src/routes/SettingsOrganizationUnitRow.tsx` | Modified | Replaced `aria-hidden` with `role="presentation"` on tree structure glyphs. |
| `apps/web/src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx` | Created | 3 dedicated Vitest tests (`F5` survival, Write-Only passthrough, RAG referent alert). |
| `apps/web/src/__tests__/vitestConnectorsMockHandlers.ts` | Created | MSW/fetch mock handlers for connectors, passthrough, and workspace sources routes. |
| `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py` | Created | Python unit tests (anti-SSRF, AES-256-GCM, referent health state machine). |
| `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` | Created | Vertical `HTTP ➔ PostgreSQL 18` integration tests (Alembic migration cycle, persistence, security). |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**:
  - Python (unit + integration + anti-patterns): 21 tests passed, 100% green.
  - Vitest (@orcia/ui + @orcia/web): 100% of tests passed (77 UI tests, 66 Web tests including the 3 tests for 17.4 and the 26 tests of `i18n-and-shell.test.tsx`).
- **Static quality & Architecture**:
  - `ruff check .`: `All checks passed!`
  - `ruff format --check .`: `688 files already formatted`
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 285 source files`
  - `lint-imports`: `5 contracts kept, 0 broken`
  - `test_openapi_contract.py`: `2 passed` (0-diff guaranteed)
  - `turbo run lint typecheck test`: `Tasks: 9 successful, 9 total` (100% green)

### 3.3 Full-Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a — Python Unit Tests**:
  - `validate_safe_connector_base_url`: blocks link-local / cloud metadata addresses (`169.254.169.254`, `metadata.google.internal`) and validates legitimate internal URIs.
  - `PassthroughVaultCipher`: verifies AES-256-GCM encryption, absence of plaintext secrets in logs or DTOs, and truncated SHA-256 fingerprint computation.
  - `evaluate_datasource_sync_health`: verifies deterministic transition to `PAUSED_REFERENT_RENEWAL_REQUIRED` upon team departure, account deactivation, or revoked token.
- **Layer 1b — TS Component Tests (`Vitest`)**:
  - `story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx`: verifies F5 refresh survival (`unmount` + `render`), anti-LastPass Write-Only token entry and masking, and display of the RAG alert with renewal button.
  - `zero-dead-buttons-and-silent-catches-audit.test.tsx`: verifies absence of dead buttons or silent callbacks.
- **Layer 2 — Vertical Integration `HTTP ➔ PostgreSQL 18`**:
  - `test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py`: tests full Alembic migration round-trip `upgrade -> downgrade -> upgrade`, absence of `workspaces` pollution, SSRF rejection with HTTP 422, observer rejection with HTTP 403, and actual persistence in PostgreSQL 18.
- **Layer 3 — API Contracts & Monolithic Boundaries**:
  - OpenAPI 3.1 schema validated with 0 drift via `test_openapi_contract.py`.
  - Unilateral import rules `AD-19` and `AD-20` verified by `lint-imports`.
- **Security Layer**:
  - Strict anti-SSRF on connector URLs.
  - Complete secret masking (zero `type="password"` outside `BiModeLoginView.tsx`, full anti-password-manager attributes).
  - RBAC access control and observer read-only mode (`ERR_OBSERVER_MODE_READ_ONLY`).
