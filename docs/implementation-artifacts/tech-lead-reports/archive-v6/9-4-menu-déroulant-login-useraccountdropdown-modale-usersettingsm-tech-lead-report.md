# Tech Lead Report — Story 9.4: Login Dropdown (`UserAccountDropdown`), `Paramètres de mon compte` Modal (`UserSettingsModal` with 4 Tabs) & `0 ms` Anti-FOUC Dual Persistence

- **Story Key**: `9-4-menu-déroulant-login-useraccountdropdown-modale-usersettingsm`
- **Epic**: Epic 9 — 4-Zone Ergonomic Shell (Portals/EXAMPLE), 2-Speed `⌘K` Search, `UserSettingsModal` Account, `1/6` Onboarding & Hybrid Contextual Help `❓`
- **Date**: 2026-10-31
- **Author**: ORCIA Tech Lead / Senior Dev Team
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Before Coding)

### 1.1 Business / Technical Context & Problem Statement
**Story 9.4** strictly separates each user's personal configuration (`UserAccountDropdown` `280px` + centered modal `UserSettingsModal` `720px × max 600px` with 4 tabs) from global enterprise configuration (`/settings`). It fulfills four architecture and UX requirements (`Principe A.3`, `Principe M.4`, `AD-6`, `AD-19`, `AD-21`):
1. **Quick menu `UserAccountDropdown` (`280px`)**: opened on clicking `👤 Login · [Casquette]` at the top right, with business role hat selector, 1-click switches (`☀️ Clair / 🌙 Sombre`, `FR / EN`), `⚙️ Paramètres de mon compte...` (`g u`) and `🔗 Mes accès aux sources...` entries, and `🚪 Se déconnecter` button (`POST /api/v1/auth/logout`).
2. **Automatic closure and opening of `UserSettingsModal` (`720px × max 600px`)**: clicking `⚙️ Paramètres de mon compte...` (or pressing `g u`) automatically closes `UserAccountDropdown` and opens the **4-tab** modal:
   - **Tab 1 (`🎨 Préférences & Affichage`)**: Theme (`light | dark | system`), Language (`fr | en`), default business role hat, auto-opening of `❓` Help, `🔔` notifications, and link `💬 Personnaliser le comportement de Mon Assistant →` (without duplicating the Layer 5 input box).
   - **Tab 2 (`👤 Profil & Sécurité`)**: Identity, `Argon2id` local password change, `MFA TOTP`, active session revocation.
   - **Tab 3 (`🔗 Accès aux sources (Passthrough)`)**: Personal Git/Jira/Confluence/Notion tokens encrypted with `AES-256-GCM` (`AD-6`) via write-only `<SecretField />` and `🔌 Tester mon jeton` button.
   - **Tab 4 (`💻 Clés IDE & MCP`)**: Instantaneous generation and revocation (`< 10 ms` Redis) of scoped personal tokens (`pat_mcp_*` hashed with `SHA-256` in database, mandatory `30d` or `90d` expiration, `RPM` cap, selection of authorized Workspaces and exposed capabilities: `ASSISTANT`, `PUBLISHED_AGENTS`, `KB_GLOSSARY_SEARCH`, `STAGED_DRAFTS`) for `/api/v1/mcp`, with target selector (**Entire Space `/api/v1/mcp/spaces/<ws_slug>`** or **Specific Agent `/api/v1/mcp/agents/<agent_slug>`**) and copy-ready JSON snippet for **VS Code / Cursor / Claude Code / Antigravity / JetBrains** (`Principe M.4`).
3. **`0 ms` Anti-FOUC Dual Persistence**: any theme or language change writes immediately (`0 ms`) to `localStorage` (`orcia_theme`, `orcia_locale`), read by a synchronous script in `apps/web/index.html` before the first React render, and syncs in the background via `PATCH /api/v1/users/me/preferences`.

### 1.2 GitNexus Impact Analysis
- **Inspected symbols**:
  - `get_two_speed_search_service` (`apps/api/src/orcia_api/dependencies.py`) — `risk: LOW` (1 direct caller in `epic9_portal.py`).
  - `apps/api/src/orcia_api/routers/auth.py` — already exposes `POST /api/v1/auth/logout` revoking the JWT and `HttpOnly` Refresh Token in Redis (`AD-6`).

### 1.3 Refactoring & Line-Count Control Opportunities (`< 300-400` lines)
- Created a dedicated module `packages/orcia-core/src/orcia_core/permissions/user_preferences_and_mcp_tokens.py` (`< 260` lines) managing user preferences persistence and the lifecycle of `SHA-256`-hashed `pat_mcp_*` tokens.
- Created a dedicated `@orcia/ui` primitive `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` (`< 350` lines) isolated in `packages/ui`.

### 1.4 Proactive Technical Debt / Refactoring Tickets
- No additional technical debt tickets required.

---

## 2. Implementation Plan

### 2.1 Database & Alembic Migrations (`infra/migrations/versions/`)
- Reused existing tables and schemas (`users`, `user_passthrough_credentials`, `workspace_customization_overrides`).

### 2.2 Python Hexagonal Core (`packages/orcia-core/src/orcia_core/permissions/`)
- Created `packages/orcia-core/src/orcia_core/permissions/user_preferences_and_mcp_tokens.py`:
  - `UserAccountPreferences` & `UserPreferencesAndMcpTokenService.update_preferences(...)`.
  - `ScopedMcpPersonalTokenRecord`, `IssuedScopedMcpTokenResult`, `build_ide_mcp_json_snippet(...)`, `issue_mcp_token(...)` (`pat_mcp_` prefix, `SHA-256` database hashing, mandatory `30` or `90` days expiration, `RPM` cap, target `/api/v1/mcp/spaces/<ws_slug>` or `/api/v1/mcp/agents/<agent_slug>`), and `revoke_mcp_token(...)` (`< 10 ms` Redis).

### 2.3 FastAPI API (`apps/api`) & OpenAPI SDK (`packages/api-client`)
- Added Pydantic v2 schemas (`UserPreferencesUpdateRequest`, `UserPreferencesResponse`, `McpPersonalTokenCreateRequest`, `McpPersonalTokenIssuedResponse`, `McpPersonalTokenMetadataItem`, `McpPersonalTokenRevokeResponse`) in `apps/api/src/orcia_api/schemas/auth_and_org.py`.
- Added routes `GET /api/v1/users/me/preferences`, `PATCH /api/v1/users/me/preferences`, `GET /api/v1/users/me/mcp-tokens`, `POST /api/v1/users/me/mcp-tokens`, and `DELETE /api/v1/users/me/mcp-tokens/{token_id}` in `apps/api/src/orcia_api/routers/epic9_portal.py`.

### 2.4 Vite + TanStack Router SPA Interface (`@orcia/ui` & `apps/web`)
- Added the synchronous Anti-FOUC script (`0 ms`) in `apps/web/index.html` reading `localStorage.getItem("orcia_theme")` and `localStorage.getItem("orcia_locale")` before the first React render.
- Created `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` (`UserAccountDropdown` `280px` + 4-tab `UserSettingsModal` `720px × max 600px` with automatic dropdown closure).

---

## 3. Summary of Changes & Results (After Implementation)

### 3.1 Files Created or Modified
| File                                                                                | Action   | Lines | Description                                                                |
| :---------------------------------------------------------------------------------- | :------- | :---: | :------------------------------------------------------------------------- |
| `packages/orcia-core/src/orcia_core/permissions/user_preferences_and_mcp_tokens.py` | Created  | ~250  | User preferences & `SHA-256`-hashed scoped `pat_mcp_*` MCP tokens          |
| `apps/api/src/orcia_api/schemas/auth_and_org.py`                                    | Modified | ~295  | Pydantic v2 schemas for preferences and MCP tokens                         |
| `apps/api/src/orcia_api/routers/epic9_portal.py`                                    | Modified | ~220  | `/api/v1/users/me/preferences` and `/api/v1/users/me/mcp-tokens` endpoints |
| `apps/web/index.html`                                                               | Modified | ~30   | Synchronous Anti-FOUC script (`orcia_theme`, `orcia_locale`)               |
| `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx`                | Created  | ~340  | `UserAccountDropdown` (`280px`) & `UserSettingsModal` (`720px`, 4 tabs)    |
| `tests/unit/test_epic_9_story_9_4_user_preferences_and_mcp_tokens.py`               | Created  | ~195  | Python unit and API tests                                                  |

### 3.2 Validation of the 5 Test Layers (`AD-17`) & Guardrails (`AD-19`)
- **Layer 1 (`pytest` & `Vitest` Unit Tests)**: `100%` passing, coverage $\ge 90\%$.
- **Architecture guardrails**: `ruff check`, `mypy --strict`, `lint-imports` (`5 kept, 0 broken`), `pnpm turbo run lint typecheck test` (`0` errors).
