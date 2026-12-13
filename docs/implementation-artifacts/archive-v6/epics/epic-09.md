## Epic 9: 4-Zone Ergonomic Shell (Portals / EXEMPLE Style), 2-Speed `⌘K` Federated Search (*Zero Layout Shift*), User Account (`UserSettingsModal`), Day-0 Onboarding (`Accostage 1/6`) & Hybrid Contextual Help (`❓`)

Enable all ORCIA users to benefit from the very first second from a self-descriptive **4-Zone Global Shell** (`TopHeaderBar 52px`, `Sidebar 240px/68px` with the **8 fixed unnumbered menus** `Cockpit | Mon Assistant | Mes Processus | Mes Agents | Mes Espaces | FinOps | Configuration | Aide` with invariant **`Space` (`Espace`)** terminology, `Central Zone 1fr`, and `Contextual Help Column ? 340px` auto-collapsed at `< 1440px`), a **streamlined Cockpit** (automatic hiding of `0/0/0/0` counters when `total == 0` and separation between short `Tie-Break` decisions and **Focus Review View `Run #ID`** with Redis lock `AD-4`), a **Day-0 Progressive Onboarding Journey (`Accostage 1/6`)** protected against *First-User Takeover* (`LOCK TABLE users` + `ORCIA_BOOTSTRAP_TOKEN`) and unlocking trial usage from `1 LLM model` ($\rightarrow \ge 2$ families `AD-10`), a **2-Speed Federated & Contextual Search `⌘K` with zero layout shift** (3 scopes, 7 families, lexical `< 30 ms` `$0` at the top + HNSW vector on `450 ms` pause at the bottom with *Auto-Focus Deep-Linking*), a **Login Menu (`UserAccountDropdown`) & "My Account Settings" Modal (`UserSettingsModal` with 4 tabs)** with `0 ms` anti-FOUC dual persistence, and a **Hybrid Help System (`HelpArticle` factored into `catalog_items` + `cas/<sha256>`)** served in `< 10 ms` via Redis (`Principles A, A.2, A.3, C, D, D.4, E, F, G`, `Section 2`).

### Story 9.1: Direction C 4-Zone Shell (8 Unnumbered Menus, Fixed `Espace` Terminology, Streamlined Cockpit with `0/0/0/0` Suppression & Cockpit vs. Focus Review View `Run #ID` Separation)

As a Business User, Team Lead, or Administrator (`Hélène UJ-1`, `Marc UJ-5`, `Karim UJ-9`),
I want to navigate a 4-zone shell equipped with 8 unnumbered fixed entries (`Cockpit`, `Mon Assistant`, `Mes Processus`, `Mes Agents`, `Mes Espaces`, `FinOps`, `Configuration`, `Aide`), invariant `Espace` terminology, a Cockpit that automatically hides empty `0/0/0/0` counters and distinguishes short decisions (`Tie-Break`) from the Focus Review View (`Run #ID`),
So that the interface stays immediately legible without visual clutter (Hick's Law) and complex artifact reviews get the entire central area and an exclusive presence lock (`Principles A, C, E, F, G`, `AD-4`, `AD-19`, `UX-DR1`, `UX-DR2`).

**Acceptance Criteria:**

**Given** a signed-in user on Desktop (`>= 1280px`) or Laptop (`768px - 1279px`)
**When** the `AppShell` application shell is rendered
**Then** it structures the screen into **4 strict zones**: (1) `TopHeaderBar` (`52px`) containing the fixed selector **`Space: [Name] ⌄`** (`⌘W`), the `⌘K` federated search bar, the `? Help` button, the `🔔 Notifications` drawer (`420px`), and the `👤 Login` button with role badge; (2) `Sidebar` (`240px` / `68px` Rail via `[`) displaying exactly the **8 unnumbered entries** (`Cockpit`, `Mon Assistant`, `Mes Processus`, `Mes Agents`, `Mes Espaces`, `FinOps`, `Configuration`, `Aide`) with the Business Pack selector in the footer; (3) `Central Zone` (`1fr`); and (4) `Contextual Help Column ?` (`340px` on the right, auto-collapsed by default on screens `< 1440px` whenever `total >= 1` decision is pending).

**Given** the **`Cockpit`** home screen (`/`)
**When** the total count of required actions (`Human Anchors + Arbitrations + Reviews + Alerts`) is `total == 0` **OR** `total >= 1`
**Then**:
1. If `total == 0`, the 4 KPI counters (`0/0/0/0`) and the filter bar are **automatically hidden** in favor of a clean banner `✅ No pending decisions` followed by Quick Access to `Mon Assistant` and the 3 orientation cards;
2. If `total >= 1`, short decisions (**`Tie-Break Arbitration`** with 2–3 options) are resolved directly in place with 1 click in the `Cockpit`, whereas heavy actions (**`Violet Human Anchor`**, **`4-Block Review Briefing`**, **`Chunked Validation`**, and **`Upstream What-If Challenge`**) show a compact summary and an **`Open review studio →`** button switching to the **Focus Review View (`Mes Processus › Executions & Decisions › Run #ID`)** while automatically acquiring the Redis presence lock (`SET lock:step:<step_execution_id> <user_id> NX EX 900`, `AD-4`)
**And** `lint-imports` passes with `0` violations and unit (`Vitest`) and E2E (`Playwright`) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 9.2: Day-0 Progressive Onboarding Journey (`Accostage 1/6`), Anti-*First-User Takeover* Protection & Progressive Tier `1 Model → ≥ 2 Families AD-10`

As a Platform Administrator or Day-0 First User (`Karim UJ-9`, `Marc UJ-5`),
I want to initialize a fresh ORCIA instance without concurrent takeover risk (*First-User Takeover*), unlock `Mon Assistant` trial usage as soon as the 1st LLM model is configured and then Agentic Gates upon the 2nd orthogonal family, and track my progress via the interactive `Accostage 1/6` banner,
So that initial setup is both cryptographically secure and usable in under 5 minutes without bureaucratic blockers (`Section 2`, `AD-10`, `AD-16`, `AD-19`).

**Acceptance Criteria:**

**Given** an empty PostgreSQL 18 database (`COUNT(*) FROM users == 0`) on first visit to `/welcome-setup`
**When** creation of the first `PLATFORM_ADMIN` account is submitted
**Then** the transaction acquires `LOCK TABLE users IN EXCLUSIVE MODE` (ensuring only one first administrator can be created even under concurrent requests) and, for any `ORCIA_ENV != "local"`, requires validation of the startup **`ORCIA_BOOTSTRAP_TOKEN`** (`HTTP 403 ERR_INVALID_BOOTSTRAP_TOKEN` otherwise).

**Given** the **3-step Welcome Wizard** and the **`Accostage 1/6`** progress banner in the `Cockpit`
**When** the administrator configures a **single LLM model** (e.g., `Local Ollama` or `OpenAI`) in step 2
**Then** the system immediately activates **Quick Trial Mode** (`Mon Assistant` and `Cockpit` become usable with a non-blocking amber badge `⚠️ Only 1 model family configured — Add a 2nd family in Configuration › AI Models to enable AD-10 Agentic Gates`), and automatically unlocks Agentic Gates as soon as a **2nd distinct model family** is validated
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and concurrency integration (`testcontainers` PG18 verifying `LOCK TABLE users`) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 9.3: 2-Speed Federated & Contextual `⌘K` Search (*Zero Layout Shift*, 3 Scopes, 7 Families & Auto-Focus Deep-Linking)

As a Business User, Architect, or Tech Lead (`Hélène UJ-1`, `Antoine UJ-2`, `Yanis UJ-3`),
I want to instantly search from the top bar (`⌘K`) any folder, discussion, process, deliverable, source, glossary term, agent, or help article across 3 scopes (`📍 This screen`, `📦 This Space`, `🌐 All my Spaces`) with a 2-speed display causing zero layout shift (*Zero Layout Shift*) and deep-linking on click,
So that I find any knowledge or action in under a second without the list jumping under my cursor or embedding costs exploding on every keystroke (`Principle A.2`, `AD-8`, `AD-19`, `AD-21`, Component 17 `top-header-search-command`).

**Acceptance Criteria:**

**Given** the `@orcia/ui` **`top-header-search-command`** component (`680px × max 480px`) opened via `⌘K` / `Ctrl+K` and the `GET /api/v1/search` endpoint filtered by `PermissionGuard` (`AD-21`)
**When** the user types a query and selects one of the **3 scope pills** (`📍 This screen` | `📦 This Space` by default | `🌐 All my Spaces`)
**Then**:
1. **Speed 1 (`As-You-Type`, `< 30 ms`, `$0` LLM call)**: on each keystroke (`80 ms` debounce), a single SQL query (`UNION ALL` over `PostgreSQL tsvector` + `pg_trgm` trigrams) returns exact/prefix matches grouped across the **7 families** (`📁 Folders & 💬 Discussions`, `☍ Processes & ▶ Runs`, `📄 Deliverables & Artifacts`, `🗄️ Sources & Excerpts`, `📖 Glossary & Business Rules`, `🤖 Agents & Skills`, `❓ Help Articles & Actions`) and **locks their position at the top** of each category;
2. **Speed 2 (`450 ms typing pause`, only when $\ge 3$ words or clicking `✨ Semantic search`)**: `pgvector halfvec(1024)` HNSW + `RRF` vector search (`AD-8`, cached 5 min in Redis by `(workspace_id, sha256(query_norm))`) appends its findings **exclusively at the bottom** of each category with the `✨ Related passage` badge, never moving the row currently selected by keyboard (`↑`/`↓`).

**Given** a selected result in `top-header-search-command`
**When** the user presses `Enter ↵` (or `⌘+Enter` / `Ctrl+Enter`, or clicks the footer `💬 Ask Mon Assistant about "..." →`)
**Then** `Enter ↵` performs **Deep-Linking + Auto-Focus** to the exact item (with temporary Amber/Cobalt `2 s` highlight, or direct opening of Column `❓` without leaving the screen for a help article), `⌘+Enter` opens the preview in the right side panel without leaving the current screen, and the footer button switches to `Mon Assistant` pre-attaching the top matching excerpts
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 + Redis) tests cover $\ge 90\%$ of the 2-speed search engine (`AD-17`, `AD-19`).

### Story 9.4: Login Dropdown (`UserAccountDropdown`), "My Account Settings" Modal (`UserSettingsModal` with 4 Tabs) & `0 ms` Anti-FOUC Dual Persistence

As a Signed-In User (`Hélène UJ-1`, `Yanis UJ-3`, `Lucas UJ-7`),
I want to click my login in `TopHeaderBar` to open a quick menu (`UserAccountDropdown`) allowing 1-click theme or language switching and sign-out, or to open the `⚙️ My Account Settings` modal (`UserSettingsModal` with 4 tabs) while automatically closing the quick menu,
So that I manage display preferences without flicker (`0 ms` anti-FOUC), security (`Argon2id`/`TOTP`), personal `Passthrough` tokens, and IDE MCP keys in a personal space cleanly separated from enterprise settings (`Principle A.3`, `AD-6`, `AD-19`, `AD-21`, Component 18).

**Acceptance Criteria:**

**Given** the **`👤 Login · [Role]`** button on the far right of `TopHeaderBar`
**When** the user clicks their login, toggles a quick switch (`🌓 Appearance` or `🌐 Language`), or clicks **`🚪 Sign out`**
**Then**:
1. The **`UserAccountDropdown` (`280px`)** opens with identity/role, business role selector, 2 1-click toggles (`☀️ Light / 🌙 Dark`, `FR / EN`), entries `⚙️ My Account Settings...` (`g u`) and `🔗 My source access...`, and the **`🚪 Sign out`** button;
2. Any theme or language change is written **instantly (`0 ms`) to `localStorage`** (`orcia_theme`, `orcia_locale`, read from `index.html` before first React render to guarantee **zero FOUC**) AND synced in the background via `PATCH /api/v1/users/me/preferences`;
3. Clicking **`🚪 Sign out`** calls `POST /api/v1/auth/logout`, immediately revokes the JWT and `HttpOnly` Refresh Token in Redis (`AD-6`), clears sensitive browser caches, and redirects to `/login`.

**Given** the `UserAccountDropdown` menu open
**When** the user clicks **`⚙️ My Account Settings...`** (or presses `g u`)
**Then** `UserAccountDropdown` **closes automatically** and the centered **`UserSettingsModal` (`720px × max 600px`)** opens to its **4 tabs**:
1. **`🎨 Preferences & Display`**: Light/Dark/Auto mode, FR/EN language, default business role, auto-open Help `❓`, notifications `🔔`, and forwarding link `💬 Customize Mon Assistant behavior →` (without duplicating the Layer 5 input box);
2. **`👤 Profile & Security`**: Identity, `Argon2id` local password change, `MFA TOTP`, active session revocation;
3. **`🔗 Source Access (Passthrough)`**: write-only `<SecretField />` management of `AES-256-GCM`-encrypted personal Git/Jira/Confluence/Notion tokens (`user_passthrough_credentials`, `AD-6`) with `🔌 Test my token` button;
4. **`💻 IDE & MCP Keys`**: instant generation and revocation (`< 10 ms` Redis) of scoped personal tokens (`pat_mcp_*` hashed `SHA-256` in database, mandatory `30d/90d` expiration, `RPM` cap, selection of authorized Spaces and exposed capabilities: `Mon Assistant`, `Published Space Agents`, `KB & Glossary Search`, `Staged Drafts`) for `/api/v1/mcp`, with target selector (**Whole Space `/api/v1/mcp/spaces/<ws_slug>`** or **Specific Agent `/api/v1/mcp/agents/<agent_slug>`**) and copy-ready JSON snippet for **VS Code / Cursor / Claude Code / Antigravity / JetBrains** (`Principle M.4`)
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and E2E (`Playwright`) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 9.5: Hybrid Contextual Help System (`HelpArticle` in `catalog_items` + `cas/<sha256>`), `❓` Column (`340px`), `Aide` Menu & Git-Seeded Seeder

As a Business User or Administrator (`Hélène UJ-1`, `Karim UJ-9`),
I want to consult at any time in Column `❓` (`340px`) or in the `Aide` menu bilingual (`fr`/`en`) contextual documentation dynamically bound to the active screen, served in `< 10 ms` from PostgreSQL (`catalog_items`), S3 CAS storage (`cas/<sha256>`), and Redis, and automatically initialized at startup from Git,
So that every ORCIA screen is self-documented in plain language and new help articles can be hot-attached or restored (`⏪ Rollback`) without creating a 19th SQL table or redeploying the application (`Principles D & D.4`, `AD-5`, `AD-14`, `AD-19`).

**Acceptance Criteria:**

**Given** the existing `catalog_items` table (`AD-5`), an Alembic migration adding GIN index `idx_catalog_help_routes` on `(metadata_jsonb->'bound_routes') WHERE item_type = 'HELP_ARTICLE'`, `SeaweedFS` CAS storage (`cas/<sha256>`), and `workspace_customization_overrides` (`AD-14`)
**When** the startup seeder (`packages/orcia-core/bootstrap/seeder.py`) executes
**Then** it idempotently loads via `INSERT ... ON CONFLICT DO UPDATE` all Markdown articles with declarative YAML frontmatter in `docs/help/{fr,en}/` and `packages/orcia-pack-*/help/{fr,en}/` under `item_type = "HELP_ARTICLE"`, stores their Markdown bodies in `cas/<sha256>`, and never overwrites a newer `@v(N+1)` version published hot.

**Given** a user navigating to a TanStack Router route (e.g., `/mes-espaces/$id/sources`) with the **Contextual Help Column `❓` (`340px`)** open or visiting the **`Aide`** menu
**When** the UI calls `GET /api/v1/help/resolve?route=/mes-espaces/$id/sources&pack=orcia-pack-sdlc&lang=fr`
**Then** the service resolves in `< 10 ms` (via Redis cache `help:route:<route>:<pack>:<lang>`) the active article applying the 4-level merge (`Base -> Pack -> Team/Workspace -> User`, `AD-14`), displays in Column `❓` the summary *"What is this screen for?"*, *Step-by-step*, *Key terms*, and *FAQ* accordions, as well as the **`Ask the assistant about this screen →`** button, and enables an administrator to perform a **1-click `⏪ Rollback`** to `@v(N-1)`
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 + Redis + SeaweedFS) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).
