## Epic 20: Delegated Governance ("My Organization" & Scoped Audit), PG18 Glossary & `ONTOLOGY_LEAD` Role, "My Account" Consolidation (ChatGPT-Style) and "Profile" Page

Fix the hierarchical delegation blockers and navigation fractures observed in operations: provide a dedicated **"My Organization"** menu (`/organization`, placed under `My Spaces`) for `PLATFORM_ADMIN`, `BU_LEAD` (e.g., Martin Pecheur), and `TEAM_LEAD` (e.g., Pascal Lacdap) with strict subtree confinement and scoped IAM invitation (`+ Invite a user` without escalation to `PLATFORM_ADMIN`/`SECOPS`), filter the **Activity Log** (`/activity` & `audit_ledger`) according to each role's actual scope (including `org_unit_id` and removing `Entire Platform` outside `PLATFORM_ADMIN`/`SECOPS`), rename the left entry `Help` to **"Glossary"** (`/ontology`) backed by PostgreSQL 18 with the new 7th official role **`ONTOLOGY_LEAD`** (designated per BU) and a step-by-step promotion pipeline (`L4 → L3 → L2 → L1`) featuring a `Proposals to validate` tab, remove the redundant top-right login control as well as the fake `Role` selector in favor of a consolidated **"My Account"** popup at the bottom-left (ChatGPT-style) and a unified **Settings** modal persisted in PostgreSQL 18, and deliver the dedicated **"My Profile"** page (`/profile`) displaying identity, memberships, 4 token/streak KPIs, and top used agents/processes/tools fed by `My Assistant` turns (`CAP-010`, `CAP-050`, `CAP-051`, `CAP-058`, `CAP-060`, `CAP-063`, `CAP-064`, `CAP-065`, `CAP-067`, `CAP-069`, `FR-8`, `FR-9`, `FR-21`, `FR-25`, `FR-31`, `FR-32`).

### Story 20.1: "My Organization" Menu (`/organization`), `BU_LEAD` / `TEAM_LEAD` Delegation, Scoped IAM Invitation & Scope-Filtered Activity Log

As a Business Unit Lead (`BU_LEAD`), Team Lead (`TEAM_LEAD`), or Platform Administrator (`PLATFORM_ADMIN`),
I want to directly manage the org chart, sub-BUs, teams, co-leads, glossary leads, and user invitations from a dedicated "My Organization" menu under "My Spaces", and consult an Activity Log strictly filtered to my authorized scope,
So that each lead administers their scope autonomously without being blocked on `/settings` or seeing events outside their permissions (`FR-21`, `FR-25`, `FR-31`, `FR-32`, `IAM-ORG-DELEGATION-01`).

**Acceptance Criteria:**

**Given** a logged-in user with role `PLATFORM_ADMIN`, `BU_LEAD` (e.g., Martin Pecheur), or `TEAM_LEAD` (e.g., Pascal Lacdap)
**When** they inspect the left sidebar and navigate to `/organization`
**Then** the **"My Organization"** entry appears right below "My Spaces" (while the `organisation` tab is removed from `/settings`, which keeps 5 tabs: `iam`, `authentication`, `models`, `connectors`, `packs`); the `BU_LEAD` can create sub-BUs and teams in their subtree, edit their led units (co-leads `lead_user_ids`, glossary leads `ontology_lead_user_ids`), delete only their child units (`403 ERR_ORG_UNIT_ROOT_DELETE_FORBIDDEN` rejected on their led root BU), and invite a human account into their subtree via `POST /api/v1/org-units/invite-user` (`403` rejected on `PLATFORM_ADMIN` / `SECOPS` / outside subtree); the `TEAM_LEAD` can edit the name, co-leads, and members of their own teams only (without creating or deleting units).

**Given** organization and IAM account mutations (`ORG_UNIT_*`, `IAM_ACCOUNT_*`) as well as `/activity` viewing
**When** a user lists the Activity Log via `GET /api/v1/audit/ledger` or opens `/activity`
**Then** mutations are logged in `audit_ledger` with `org_unit_id`, `PLATFORM_ADMIN`/`SECOPS` retain global access (`Entire Platform`), `BU_LEAD` accesses events for their BUs/sub-BUs/teams/spaces (including `workspace_id IS NULL AND org_unit_id IN (...)`), `TEAM_LEAD` accesses their teams and spaces, and `CONTRIBUTOR`/`OBSERVER` only spaces of which they are members — without ever offering or selecting `Entire Platform` in the UI for non-admins/non-SecOps.

---

### Story 20.2: "Glossary" Menu (`/ontology`), PostgreSQL 18 Persistence of L1–L4 Ontology, `ONTOLOGY_LEAD` Role & Step-by-Step Promotions (`L4 → L3 → L2 → L1`)

As a Space Member, Glossary Lead (`ONTOLOGY_LEAD`), Team/BU Lead, or Platform Administrator,
I want to access Glossary & Ontology from the left menu renamed "Glossary" (`/ontology`) genuinely persisted in PostgreSQL 18, with delegation of L2 BU validation to the official `ONTOLOGY_LEAD` role and step-by-step promotion (`L4 → L3 → L2 → L1`),
So that business vocabulary and organizational rules are durably governed without confusion with the Help Center (`/help`) or loss upon refresh (`F5`) (`FR-8`, `FR-9`, `FR-31`, `FR-34`).

**Acceptance Criteria:**

**Given** the main navigation of the left sidebar and the `/ontology` and `/help` routes
**When** the user clicks "Glossary" in the left sidebar
**Then** the `/ontology` route opens with the L1–L4 ontology/glossary explorer and the **`Proposals to validate (N)`** tab without any `/showcase` banner or static help center (those being reserved for `/help`), while the 7th official role `ONTOLOGY_LEAD` ("Glossary Lead") is bidirectionally synchronized between `org_units.ontology_lead_user_ids_jsonb` (BU) and `iam_accounts.roles_jsonb`.

**Given** a term or rule persisted in PostgreSQL 18 (`ontology_concepts`, `ontology_promotion_proposals`)
**When** a member proposes a promotion (`POST /api/v1/ontology-rag/ontology/promotions`) or an authorized validator decides (`POST /api/v1/ontology-rag/ontology/promotions/{id}/decide`)
**Then** the author can only propose to the immediately higher tier (`4_WORKSPACE` $\rightarrow$ `3_TEAM`, `3_TEAM` $\rightarrow$ `2_DOMAIN`, `2_DOMAIN` $\rightarrow$ `1_ENTERPRISE`) with collision detection, and only authorized validation (`TEAM_LEAD`/`ONTOLOGY_LEAD`/`BU_LEAD` for `3_TEAM`, `ONTOLOGY_LEAD` of the BU / `BU_LEAD` for `2_DOMAIN`, `PLATFORM_ADMIN` for `1_ENTERPRISE`) approves or rejects with full survival across `F5`.

---

### Story 20.3: Removal of Top-Right Login, Bottom-Left "My Account" Popup (ChatGPT-Style) & Unified "Settings" Modal Persisted in PG18

As an authenticated ORCIA User,
I want a clean header without a redundant login button or fake RBAC role switcher, a ChatGPT-inspired "My Account" popup at the bottom-left, and a unified 5-tab "Settings" modal persisted in PostgreSQL 18,
So that my preferences (theme, language, AI hat, instructions, tool connections, MCP keys) survive reload without ever altering my real RBAC permissions (`FR-32`, `CAP-060`, `CAP-063`, `UX-AUTH-DOUBLE-ICON-01`).

**Acceptance Criteria:**

**Given** the 4-zone shell (`FourZoneDirectionCShell`)
**When** the user observes the top-right and clicks their account block at the bottom-left
**Then** the top-right area no longer contains the Login/Account control (only `[❓ Help]` and `[🔔 Notifications]`), the fake `Role` selector (`dropdown-hat-selector`) is removed (`settingsRbacResolver` evaluates the full union `session.roles`), and clicking the footer of the left rail opens a ChatGPT-style popup offering: clickable header to `/profile`, `Personalization`, `Profile`, `Settings`, `Help ›` (`/help`, `/showcase`), and `Log out` (zero duplicate icon/emoji).

**Given** the unified 5-tab "Settings" modal (`General`, `Personalization`, `Account & Security`, `Tool Connections`, `IDE & MCP Keys`)
**When** the user changes their theme, language, AI hat, or generates/revokes an MCP key
**Then** settings are persisted in PostgreSQL 18 (`user_preferences`, `user_mcp_tokens` SHA-256 hashed with zero hardcoded keys) via `/api/v1/users/me/preferences` and `/api/v1/users/me/mcp-tokens`, survive `F5` (`unmount()` + `render()`), and are cleanly reset by `pnpm db:reset`.

---

### Story 20.4: Dedicated "My Profile" Page (`/profile`, ChatGPT-Style: Identity, 4 Token/Streak KPIs & Popular Items) & `My Assistant` Token Telemetry

As an authenticated ORCIA User,
I want to view my personal `/profile` page showing my identity, BU/Team/Role memberships, 4 token consumption and activity streak indicators, and most used agents/processes/tools,
So that I have a clear summary view of my real activity on the platform, fed by both `My Assistant` and workflows (`FR-25`, `FR-32`, `CAP-069`).

**Acceptance Criteria:**

**Given** a completed turn in `My Assistant` (`assistant_workspace.py` / `assistant_background_turns.py`)
**When** execution completes (SSE streaming or non-streaming)
**Then** tokens (`input_tokens`, `output_tokens`, real via `usage` or traced deterministic estimate) are recorded in `audit_ledger` with `event_type = "ASSISTANT_TURN_COMPLETED"`, `actor_id`, `actor_email`, `model_id`, and `workspace_id`.

**Given** the authenticated user opening `/profile` (via the `Profile` entry or the `My Account` popup header)
**When** `GET /api/v1/users/me/profile-summary` executes
**Then** SQL aggregation strictly confined to the user returns their identity, BUs/teams/roles, 4 KPIs (`total_tokens`, `peak_daily_tokens`, `longest_streak_days`, `current_streak_days`), and `popular_items` (Top 5 used agents/processes/skills/tools, empty `[]` on Day 0), rendered in `UserProfileOverviewPage` with an `Edit` button opening the Settings modal (`Account & Security`), while the 12-month Heatmap and detailed Statistics table remain deferred in `ACTION_ITEM-20.1`.

---
