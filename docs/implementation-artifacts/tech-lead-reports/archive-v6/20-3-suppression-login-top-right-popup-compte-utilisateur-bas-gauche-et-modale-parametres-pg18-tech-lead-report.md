# Story 20.3 — Removal of Top-Right Login, Bottom-Left "My Account" Popover (ChatGPT Style) & Unified "Settings" Modal Persisted in PG18

- **Date**: 2026-11-17
- **Story / Sprint Key**: `20-3-suppression-login-top-right-popup-compte-utilisateur-bas-gauche-et-modale-parametres-pg18` (`Epic 20`, resolves `UX-AUTH-DOUBLE-ICON-01`)
- **Capability(ies)**: `CAP-060`, `CAP-063`, `CAP-064`, `CAP-100` (updated in `docs/product/capabilities.yaml`) — classification: `feature | ux | security`
- **Author / Context**: Simplification of the global shell following visual feedback on the duplicate between the top-right user control (`ShellHeaderAccountControl`) and the bottom-left `Mon Compte` entry (`ShellSidebarFooter`), the fake `Rôle` selector (`dropdown-hat-selector`) that caused confusion between RBAC role and AI business hat (e.g., Martin Pecheur displayed as `Responsable d'Équipe`), and the lack of PostgreSQL 18 persistence for user preferences and IDE/MCP keys (`UserPreferencesAndMcpTokenService` in RAM, hardcoded `"pat_mcp_9a8b7c6d5e4f3a2b1c0d"` token). Aligned with the bottom-left ChatGPT ergonomic pattern. Covers `FR-32`, `AD-17`, `AD-19`, `UX-DR1`, `UX-DR2`.
- **Associated Commits**: *(in implementation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Top-Right / Bottom-Left redundancy & fake `Rôle` selector (`dropdown-hat-selector`)**:
   - `FourZoneTopHeaderSection.tsx:L162-L241` and `ShellHeaderAccountControl.tsx` render a Login/Account button and its dropdown menu in the top-right, duplicating `ShellSidebarFooter.tsx` (`sidebar-open-my-account-btn`).
   - `UserAccountDropdownMenu.tsx:L60-L81` exposes a `Rôle` selector that mixes RBAC roles and business hats (`activeHat`) and mutates `authSessionStore.activeHat`, visually altering the displayed role and RBAC permissions (`settingsRbacResolver.ts`).
   - Furthermore, `UserAccountDropdownMenu` and `TemporaryPasswordWarningBanner` show residual emoji prefixes next to SVG icons (`UX-AUTH-DOUBLE-ICON-01`).
2. **Partially wired Settings modal not persisted in PostgreSQL 18**:
   - `UserPreferencesAndMcpTokenService` (`packages/orcia-core/src/orcia_core/permissions/user_preferences_and_mcp_tokens.py:L121-L261`) stores all preferences (`theme`, `locale`, `default_hat`, `auto_open_help`, `notifications_enabled`) and MCP tokens exclusively in RAM (`_preferences_by_user`, `_tokens_by_id`), lost on every restart.
   - `ShellHeaderAccountControl.tsx:L181-L188` does not call `PATCH /api/v1/users/me/preferences`, and `UserAccountDropdownAndSettingsModal.tsx` emits a hardcoded `"pat_mcp_9a8b7c6d5e4f3a2b1c0d"` token in local `useState` instead of `/api/v1/users/me/mcp-tokens`.
   - Personal assistant settings (default AI hat, tone, personal instructions) were scattered outside the account modal.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`, `direction: "upstream"`, `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `FourZoneDirectionCShell` (`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`): `impactedCount: 3`, `risk: LOW`.
  - `ShellHeaderAccountControl` / `UserAccountDropdownAndSettingsModal`: direct impact on `ShellContainer.tsx`, `story-17-4`, `story-17-1`, `i18n-and-shell`, `rgaa-modals-escape-unsaved-guard`, `e2e/support/firstAdmin.ts`.
- **Line-Count Control (`< 350` L per file)**:
  - `ShellContainer.tsx` (`403` L) will drop below `350` L thanks to removing `ShellHeaderAccountControl` from the header.
  - `UserAccountDropdownAndSettingsModal.tsx` (`358` L) and `portal_and_help.py` (`327` L) must not exceed `350` L:
    1. Create pure `@orcia/ui` component `SidebarAccountPopover.tsx` (`< 240 L`) for the bottom-left button and ChatGPT-style popover.
    2. Split the unified 5-tab modal in `packages/ui/src/primitives/` (`UserSettingsModalDialog.tsx`, `UserSettingsGeneralTab.tsx`, `UserSettingsPersonalizationTab.tsx`, `UserSettingsMcpTokensTab.tsx` `< 220 L` each).
    3. Create `packages/orcia-core/src/orcia_core/permissions/_internal/sql_user_preferences.py` (`< 260 L`) and `apps/api/src/orcia_api/routers/user_account_settings.py` (`< 220 L`) for PG18 wiring without bloating `portal_and_help.py`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/20261117_2003_story_20_3_user_preferences_and_mcp_tokens_pg18.py`)
- `down_revision = "20261117_2002"` (raw SQL `op.execute(sa.text(...))`, zero ORM imports, reversible `upgrade()` and `downgrade()`):
  - `user_preferences` table:
    - `user_id VARCHAR(128) PRIMARY KEY`, `theme VARCHAR(16) NOT NULL DEFAULT 'light' CHECK (theme IN ('light','dark','system'))`, `locale VARCHAR(8) NOT NULL DEFAULT 'fr' CHECK (locale IN ('fr','en'))`, `default_assistant_hat VARCHAR(64) NOT NULL DEFAULT 'ANALYST_PM_PO'`, `assistant_tone VARCHAR(32) NOT NULL DEFAULT 'balanced'`, `personal_instructions TEXT NOT NULL DEFAULT ''`, `auto_open_help BOOLEAN NOT NULL DEFAULT TRUE`, `notifications_enabled BOOLEAN NOT NULL DEFAULT TRUE`, `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
  - `user_mcp_tokens` table:
    - `id UUID PRIMARY KEY`, `user_id VARCHAR(128) NOT NULL`, `label VARCHAR(128) NOT NULL`, `token_prefix VARCHAR(24) NOT NULL`, `token_sha256 VARCHAR(64) NOT NULL UNIQUE`, `scopes_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb`, `expires_at TIMESTAMPTZ NULL`, `revoked_at TIMESTAMPTZ NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
    - Index `ix_user_mcp_tokens_user_id ON user_mcp_tokens (user_id, created_at DESC)`.
  - Added `user_mcp_tokens` and `user_preferences` to `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `infra/scripts/maintenance/09_reset_db_first_boot.py`.

### 2.2 Hexagonal Domain Core (`packages/orcia-core/`)
- `permissions/user_preferences_and_mcp_tokens.py`: extended `UserPreferences` model (`default_assistant_hat`, `assistant_tone`, `personal_instructions`) and cryptographic generation of `pat_mcp_` tokens (`secrets.token_urlsafe(24)` + `SHA-256` hashing).
- `permissions/_internal/sql_user_preferences.py` (new): PostgreSQL 18 adapter `SqlUserPreferencesAndMcpService` (`get_preferences`, `upsert_preferences`, `list_mcp_tokens`, `create_mcp_token`, `revoke_mcp_token`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/portal_and_help.py` (or `user_account.py`) & `routers/user_account_settings.py` (or `portal_and_help.py` delegating to the PG18 service):
  - `GET /api/v1/users/me/preferences` & `PATCH /api/v1/users/me/preferences` persisted in PG18 (`OBSERVER` allowed for own UI preferences, or properly gated on MCP tokens).
  - `GET /api/v1/users/me/mcp-tokens`, `POST /api/v1/users/me/mcp-tokens` (returns plaintext token once at creation), `DELETE /api/v1/users/me/mcp-tokens/{token_id}` (revocation scoped to authenticated `user_id` — `403/404` rejection on someone else's token, `403` rejection if `OBSERVER` tries to create a write MCP key).
- Regenerated `@orcia/api-client` SDK (`scripts/export_openapi.py`, `0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- **Clean Top-Right (`FourZoneTopHeaderSection.tsx`, `ShellContainer.tsx`)**: complete removal of Login/Account control and its dropdown menu from the top-right (preserving `[❓ Aide]` and `[🔔 Notifications]`), and permanent removal of the fake `Rôle` selector (`dropdown-hat-selector`). `authSessionStore.ts` and `settingsRbacResolver.ts` rely solely on the full union `session.roles`.
- **Sidebar Footer & ChatGPT-style "My Account" Popover (`SidebarAccountPopover.tsx` + `ShellSidebarFooter.tsx`)**:
  - Sidebar footer: Initials avatar + Full name + readable primary role (Avatar only in collapsed `72px` mode).
  - Floating popover above footer: Clickable identity header (→ `/profile`), `Personnalisation` (→ Settings modal `Personalization` tab), `Profil` (→ `/profile`), `Paramètres` (→ Settings modal `General` tab), `Aide ›` (access to `/help` and `/showcase`), `Se déconnecter`. Zero double icons/emojis (`UX-AUTH-DOUBLE-ICON-01` also fixed on `TemporaryPasswordWarningBanner`).
- **Unified 5-tab "Account Settings" modal** (`Général`, `Personnalisation`, `Compte & Sécurité`, `Connexions aux outils`, `Clés IDE & MCP`): 100% wired to `/api/v1/users/me/preferences`, `/api/v1/users/me/passthrough-tokens`, `/api/v1/users/me/mcp-tokens`, and `/api/v1/auth/change-password` — removed hardcoded string `pat_mcp_9a8b7c6d5e4f3a2b1c0d` and `F5` survival.
- Adapted `story-17-1`, `story-17-4`, `i18n-and-shell`, `rgaa-modals-escape-unsaved-guard`, `e2e/support/firstAdmin.ts`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a & 1b (`pytest` >= 90% & `Vitest`)**: unit tests of `SqlUserPreferencesAndMcpService` / `UserPreferencesAndMcpTokenService`, random `pat_mcp_*` generation; Vitest on `SidebarAccountPopover`, removal of top-right login and `dropdown-hat-selector`, 5 Settings modal tabs + `F5` survival (`unmount()` + `render()`).
- **Layer 2 (`HTTP FastAPI ➔ PostgreSQL 18 SELECT` via `testcontainers`)**: reversibility of migration `20261117_2003`, `PATCH /users/me/preferences` + `POST/DELETE /users/me/mcp-tokens` verified in PG18 SQL + `pnpm db:reset` verification.
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`, `mypy --strict`, `ruff`) & Security Layer**: cross-user isolation on MCP keys (one user cannot revoke another's token) + `403` `OBSERVER` on MCP token creation.
- **Layer 5 (`Playwright E2E`)**: updated `e2e/support/firstAdmin.ts` to the new bottom-left trigger `sidebar-open-my-account-btn`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created & Modified Files

| Layer | File | Action | Lines (`wc -l`) | Detail / Responsibility |
| :--- | :--- | :--- | :---: | :--- |
| **Alembic & Maintenance** | [`infra/migrations/versions/20261117_2003_story_20_3_user_preferences_and_mcp_tokens_pg18.py`](../../../infra/migrations/versions/20261117_2003_story_20_3_user_preferences_and_mcp_tokens_pg18.py) | Created | `85` | Reversible raw SQL migration (`user_preferences`, `user_mcp_tokens`, index `ix_user_mcp_tokens_user_id`), `down_revision = "20261117_2002"`. |
| **Day-0 Maintenance** | [`infra/scripts/maintenance/09_reset_db_first_boot.py`](../../../infra/scripts/maintenance/09_reset_db_first_boot.py) | Modified | `286` | Added `user_mcp_tokens` and `user_preferences` to `ORDERED_MUTABLE_TABLES_TO_CLEAR`. |
| **Hexagonal Core** | [`packages/orcia-core/src/orcia_core/permissions/user_preferences_and_mcp_tokens.py`](../../../packages/orcia-core/src/orcia_core/permissions/user_preferences_and_mcp_tokens.py) | Modified | `250` | Extended `UserAccountPreferences` (`default_assistant_hat`, `assistant_tone`, `personal_instructions`), `ResourceNotFoundError` isolation. |
| **Hexagonal Core** | [`packages/orcia-core/src/orcia_core/permissions/_mcp_token_helpers.py`](../../../packages/orcia-core/src/orcia_core/permissions/_mcp_token_helpers.py) | Created | `152` | Cryptographic generation `pat_mcp_<secrets.token_urlsafe(24)>`, `SHA-256` hashing, and JSONB scopes encoding. |
| **PG18 Adapter** | [`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_user_preferences.py`](../../../packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_user_preferences.py) | Created | `219` | Async PG18 `SqlUserPreferencesAndMcpService` (placed under `bootstrap/_internal/` to respect 0-SQLAlchemy hexagonal purity of `permissions/`). |
| **PG18 Adapter** | [`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_user_preferences_queries.py`](../../../packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_user_preferences_queries.py) | Created | `149` | Parameterized raw SQL queries and row mappers for `user_preferences` / `user_mcp_tokens`. |
| **FastAPI API & SDK** | [`apps/api/src/orcia_api/routers/user_account_settings.py`](../../../apps/api/src/orcia_api/routers/user_account_settings.py) | Created | `181` | `GET/PATCH /users/me/preferences` and `GET/POST(201)/DELETE /users/me/mcp-tokens` endpoints with `403 ERR_OBSERVER_MODE_READ_ONLY` guard and `user_id` isolation. |
| **FastAPI API & SDK** | [`apps/api/src/orcia_api/routers/portal_and_help.py`](../../../apps/api/src/orcia_api/routers/portal_and_help.py) | Modified | `192` | Extracted account routes into `user_account_settings.py` (`< 200` L). |
| **API & Composition Root** | [`apps/api/src/orcia_api/schemas/auth_and_org.py`](../../../apps/api/src/orcia_api/schemas/auth_and_org.py), [`dependencies/portal_and_assistant.py`](../../../apps/api/src/orcia_api/dependencies/portal_and_assistant.py), [`main.py`](../../../apps/api/src/orcia_api/main.py) | Modified | — | Updated OpenAPI schemas + wired `SqlUserPreferencesAndMcpService` in Composition Root + regenerated `@orcia/api-client` (`0-diff` + `listMcpTokens`/`createMcpToken`/`revokeMcpToken`). |
| **`@orcia/ui` Design System** | [`FourZoneTopHeaderSection.tsx`](../../../packages/ui/src/primitives/FourZoneTopHeaderSection.tsx), [`FourZoneDirectionCShell.tsx`](../../../packages/ui/src/primitives/FourZoneDirectionCShell.tsx) | Modified | — | Complete removal of Login/Account control and `topbar-hat-badge` from top-right (exclusive preservation of `[❓ Aide]` and `[🔔 Notifications]`). |
| **`@orcia/ui` Design System** | [`SidebarAccountPopover.tsx`](../../../packages/ui/src/primitives/SidebarAccountPopover.tsx), [`UserRoleDisplayLabels.ts`](../../../packages/ui/src/primitives/UserRoleDisplayLabels.ts) | Created | `250` / `51` | ChatGPT-style bottom-left popover (`@radix-ui/react-dropdown-menu`), initials + name + role, `/profile` header, `Personnalisation`, `Profil`, `Paramètres`, `Aide ›` (`/help`, `/showcase`), `Se déconnecter` (0 double icons/emojis). |
| **`@orcia/ui` Design System** | [`UserSettingsModalDialog.tsx`](../../../packages/ui/src/primitives/UserSettingsModalDialog.tsx), [`UserSettingsGeneralTab.tsx`](../../../packages/ui/src/primitives/UserSettingsGeneralTab.tsx), [`UserSettingsPersonalizationTab.tsx`](../../../packages/ui/src/primitives/UserSettingsPersonalizationTab.tsx), [`UserSettingsMcpTokensTab.tsx`](../../../packages/ui/src/primitives/UserSettingsMcpTokensTab.tsx), [`UserSettingsProfileAndPassthroughTabs.tsx`](../../../packages/ui/src/primitives/UserSettingsProfileAndPassthroughTabs.tsx) | Created / Modified | `282` / `178` / `183` / `278` / `186` | Unified 5-vertical-tab modal (`GENERAL`, `PERSONALIZATION`, `ACCOUNT_SECURITY`, `PASSTHROUGH_SOURCES`, `IDE_MCP_KEYS`), complete removal of `dropdown-hat-selector` and fake `"pat_mcp_9a8b7c6d5e4f3a2b1c0d"` token. |
| **`apps/web/` SPA** | [`ShellContainer.tsx`](../../../apps/web/src/components/ShellContainer.tsx), [`ShellSidebarFooter.tsx`](../../../apps/web/src/components/ShellSidebarFooter.tsx), [`ShellSidebarAccountControl.tsx`](../../../apps/web/src/components/ShellSidebarAccountControl.tsx), [`useSidebarAccountSettings.ts`](../../../apps/web/src/components/useSidebarAccountSettings.ts), [`sidebarAccountMappers.ts`](../../../apps/web/src/components/sidebarAccountMappers.ts) | Created / Modified | `317` / `70` / `112` / `289` / `109` | Full vertical wiring to `@orcia/api-client`, Anti-FOUC `localStorage` sync + `assistantFoldersAndPrefsStore`, removed `ShellHeaderAccountControl.tsx`. |
| **`apps/web/` SPA** | [`authSessionStore.ts`](../../../apps/web/src/stores/authSessionStore.ts), [`settingsRbacResolver.ts`](../../../apps/web/src/stores/settingsRbacResolver.ts), [`TemporaryPasswordWarningBanner.tsx`](../../../apps/web/src/components/TemporaryPasswordWarningBanner.tsx), [`routes/profile.tsx`](../../../apps/web/src/routes/profile.tsx), [`router.tsx`](../../../apps/web/src/router.tsx) | Created / Modified | — | RBAC evaluation strictly on `session.roles` union (removed `setActiveHat`), removed duplicate SVG icon in `TemporaryPasswordWarningBanner`, `/profile` stub for Story 20.4. |

### 3.2 Test Coverage, Metrics & Validation of the 5 Layers (`AD-17`)

- **Layer 1a & 1b (Python Unit Tests >= 90% & Vitest)**:
  - `tests/unit/test_story_20_3_user_preferences_and_mcp_tokens.py` + `tests/unit/test_epic_9_story_9_4_user_preferences_and_mcp_tokens.py` + `tests/security/test_story_20_3_mcp_tokens_isolation.py` + `tests/integration/api/test_story_20_3_user_preferences_and_mcp_postgres18.py`: **97%** combined coverage (`user_preferences_and_mcp_tokens.py`: `100%`, `_mcp_token_helpers.py`: `100%`, `sql_user_preferences.py`: `97%`, `sql_user_preferences_queries.py`: `88%`).
  - `@orcia/ui` (`26` files, `110` tests), `@orcia/api-client` (`2` files), `@orcia/web` (`37` files, `151` tests including `story-20-3-sidebar-account-popover-and-settings-f5.test.tsx` with `F5` survival `unmount()` + `render()` and zero dead buttons / zero `.catch(() => undefined)`).
- **Layer 2 (`HTTP FastAPI ➔ PostgreSQL 18 SELECT` via `testcontainers`)**:
  - `tests/integration/api/test_story_20_3_user_preferences_and_mcp_postgres18.py`: Alembic `20261117_2003` reversibility (`upgrade head` → `downgrade 20261117_2002` → `upgrade head`), `PATCH/GET /users/me/preferences` and `POST/GET/DELETE /users/me/mcp-tokens` verified via direct PG18 `SELECT`, and full reset via `09_reset_db_first_boot.py`.
- **Layer 3 (Static Quality & Contracts)**:
  - `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .`, `.venv/bin/mypy --strict` (`471` Python files, `0` errors), `.venv/bin/lint-imports` (`5/5` `AD-19` contracts kept), `.venv/bin/python scripts/export_openapi.py --check` (`0-diff`), `pnpm site:sync` & `pnpm site:check` (`0` errors).
- **Security Layer**:
  - Cross-user isolation on `DELETE /users/me/mcp-tokens/{id}` (`404`), `OBSERVER` / `READ_ONLY_OBSERVER` rejection (`403 ERR_OBSERVER_MODE_READ_ONLY`), zero plaintext secrets exposed in `GET /users/me/mcp-tokens`, complete removal of hardcoded `"pat_mcp_9a8b7c6d5e4f3a2b1c0d"` token.
- **Layer 5 (Playwright E2E)**:
  - `apps/web/e2e/support/firstAdmin.ts` updated to `sidebar-open-my-account-btn`.
