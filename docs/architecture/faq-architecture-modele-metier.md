---
title: "Architecture & Business Model FAQ — ORCIA (Winston)"
project: "ORCIA — Orchestration of Processes, Context, and Intelligent Agents"
author: "Winston (System Architect — BMAD)"
status: "final"
date: "2026-11-06"
architecture_ref: "docs/architecture/architecture.md"
migration_ref: "infra/migrations/versions/0002_story_1_2_auth_org_workspaces_permissions.py"
---

# Architecture & Business Model FAQ — ORCIA (Winston)

This reference document centralizes the architectural and business-modeling answers for ORCIA authored by **Winston (System Architect)**.

---

## Q1. What is the relationship between the Workspace object (what is its internal term in ORCIA?) and Organization entities?

### 1. Internal Terms in ORCIA (Data & Domain Model)

In ORCIA, **Organization Units** and the **Workspace** are modeled as two distinct objects to decouple the company's organizational chart from operational delivery environments:

| Business Concept (UI) | Internal Domain Term (`orcia_core`) | PostgreSQL 18 Table | Granularity & Levels | Core Role |
| :--- | :--- | :--- | :--- | :--- |
| **Organization Unit** *(Enterprise, Business Unit / BU, Tribe, Team, Sub-Team)* | **`OrgUnit`** | `org_units` | `unit_type IN ('ENTERPRISE', 'BU', 'TRIBE', 'TEAM', 'SUB_TEAM')` (hierarchical tree via `parent_id`) | **"Who we are"** *(the company org chart)*: structure to which users (`users.primary_org_unit_id`, multi-team attachments `memberTeamIds` / `workspace_memberships`) and FinOps budget allocation are attached. |
| **Workspace** *(Shared Project, Product, Initiative, or Personal Private Space)* | **`Workspace`** | `workspaces` | Operational unit (`visibility_mode IN ('STANDARD', 'PRIVATE_USER', 'CONFIDENTIAL_RESTRICTED')`) | **"What we work on"** *(the operational work environment)*: container where documentary sources (`workspace_datasources`: Git, Confluence, Jira, DB) are connected, processes execute (`workflow_runs`), context accumulates (`kb_documents`, `blackboard_snapshots`), and AI costs are charged (`finops_cost_usd`). |

---

### 2. The Two Relational Links Between `Workspace` and `OrgUnit` ([`0002_story_1_2_auth_org_workspaces_permissions.py`](../../infra/migrations/versions/0002_story_1_2_auth_org_workspaces_permissions.py))

1. **A. Ownership / Primary Billing Attachment (`owner_org_unit_id`: `N ➔ 1`)**:
   - Every `Workspace` (whether collective `STANDARD`, isolated `CONFIDENTIAL_RESTRICTED`, or personal private `PRIVATE_USER`) must belong to an owning `OrgUnit` (a `TEAM` or `BU`) via `owner_org_unit_id UUID NOT NULL REFERENCES org_units(id) ON DELETE RESTRICT`.
   - A single Team (`TEAM`) can own `0, 1`, or multiple Workspaces (`Workspace`).
   - The `ON DELETE RESTRICT` constraint prevents deleting a Business Unit or Team as long as a Workspace is attached to it.

2. **B. Cross-Team Collaboration / Invitation Link (`workspace_memberships`: `N ➔ N`)**:
   - Allows inviting into a `Workspace` either named users (`user_id`) or an entire other Organization Team (`invited_org_unit_id REFERENCES org_units(id)`), with an exclusivity constraint `CHECK (num_nonnulls(user_id, invited_org_unit_id) = 1)`.

---

### 3. Mermaid ER Diagram (`ORG_UNITS`, `USERS`, `WORKSPACES`, `WORKSPACE_MEMBERSHIPS`, `WORKSPACE_DATASOURCES`, `WORKFLOW_RUNS`)

```mermaid
erDiagram
    ORG_UNITS ||--o{ ORG_UNITS : "parent_id (Hierarchical tree)"
    ORG_UNITS ||--o{ USERS : "primary_org_unit_id"
    ORG_UNITS ||--o{ WORKSPACES : "owner_org_unit_id (Ownership & Billing N -> 1)"
    ORG_UNITS ||--o{ WORKSPACE_MEMBERSHIPS : "invited_org_unit_id (Collaboration N -> N)"
    USERS ||--o{ WORKSPACE_MEMBERSHIPS : "user_id (Named member)"
    WORKSPACES ||--o{ WORKSPACE_MEMBERSHIPS : "workspace_id"
    WORKSPACES ||--o{ WORKSPACE_DATASOURCES : "workspace_id (Git, Confluence, Jira, DB)"
    WORKSPACES ||--o{ WORKFLOW_RUNS : "workspace_id (Executions & AI Costs)"

    ORG_UNITS {
        uuid id PK
        varchar slug UK
        varchar name
        varchar unit_type "ENTERPRISE | BU | TRIBE | TEAM | SUB_TEAM"
        uuid parent_id FK
    }
    USERS {
        uuid id PK
        varchar email UK
        varchar platform_role
        uuid primary_org_unit_id FK
    }
    WORKSPACES {
        uuid id PK
        varchar slug UK
        varchar name
        uuid owner_org_unit_id FK
        varchar visibility_mode "STANDARD | PRIVATE_USER | CONFIDENTIAL_RESTRICTED"
        numeric finops_cost_usd
    }
    WORKSPACE_MEMBERSHIPS {
        uuid id PK
        uuid workspace_id FK
        uuid user_id FK
        uuid invited_org_unit_id FK
        varchar role
        varchar access_mode
    }
    WORKSPACE_DATASOURCES {
        uuid id PK
        uuid workspace_id FK
        varchar alias
        varchar scheme
        text uri
    }
    WORKFLOW_RUNS {
        uuid id PK
        uuid workspace_id FK
        uuid workflow_def_id FK
        varchar status
        numeric budget_max_usd
    }
```

---

### 4. 4-Level Governance Inheritance Cascade and the 3 Visibility Modes (`STANDARD`, `PRIVATE_USER`, `CONFIDENTIAL_RESTRICTED`)

$$\text{GLOBAL (Platform)} \longrightarrow \text{BU (Business Unit)} \longrightarrow \text{TEAM (Team)} \longrightarrow \text{WORKSPACE (Workspace)}$$

- **The first 3 levels (`GLOBAL ➔ BU ➔ TEAM`)** form the **Organization (`org_units`)**.
- **The 4th level (`WORKSPACE`)** is the **Workspace (`workspaces`)**, which comes in **3 visibility regimes**:
  1. **`STANDARD` (Team Collective)**: automatically inherits rules, glossary, overrides, and permissions from its Team (`TEAM`) and Business Unit (`BU`).
  2. **`PRIVATE_USER` (Personal Private — Billed to Team, FinOps Option 2)**: personal workspace (ideation sandbox, drafts, agent experiments) whose content is strictly private to its creator (`ownerUserId`), yet **mandatorily attached to a billing Team (`owner_org_unit_id`)** so no AI token consumption is budgetarily orphaned.
  3. **`CONFIDENTIAL_RESTRICTED` (Confidential / Isolated)**: breaks downward observation inheritance (`INHERITANCE_BLOCK`) so only explicitly invited members of the Workspace can access business content and executions.

---

## Q2. Can a user belong to multiple Teams (`Multi-Team`), can a Team manage multiple Workspaces (`Multi-Workspace`), and how do Private Spaces work (`FinOps Option 2`)?

Yes, ORCIA's relational model natively supports all three dimensions:

1. **Multi-Team per User (`1 User ➔ N Teams`)**:
   - Beyond their primary HR attachment (`users.primary_org_unit_id`), any user (including the 1st Administrator) can belong to **multiple Teams (`TEAM`)** simultaneously (`memberTeamIds` in application state and `workspace_memberships` / `rbac_grants` in the database).
   - This enables a cross-cutting architect, Tech Lead, or administrator to work across and charge work to multiple business teams.
2. **Multi-Workspace per Team (`1 Team ➔ N Workspaces`)**:
   - A single Team (`TEAM`) can own as many Workspaces (`workspaces.owner_org_unit_id = team.id`) as needed: multiple products, collective initiatives (`STANDARD`), sensitive projects (`CONFIDENTIAL_RESTRICTED`), or personal member spaces (`PRIVATE_USER`).
3. **Private Spaces Attached to a Billing Team (`FinOps Option 2 — PRIVATE_USER`)**:
   - In ORCIA, a **Private Space (`PRIVATE_USER`)** is never an "off-budget floating account." When a user creates a Private Space, they select the **billing Team (`TEAM`)** to which that space is attached (`owner_org_unit_id`).
   - **Content confidentiality**: only the creator of the private space accesses its documents, drafts, and working sessions.
   - **FinOps traceability**: every execution or LLM call triggered inside this private space is charged against the parent billing Team's budget cap (`owner_org_unit_id`), guaranteeing **zero orphaned AI costs**.

---

## Q3. Why is the 1st Administrator (Day 0) created in 2 steps (`Option 1`), and what is the LLM call gating chain?

### 1. Day-0 Journey of the 1st Administrator in 2 Steps (`Option 1`)
On the very first boot of a blank ORCIA instance (`0` users, `0` organization units, `0` workspaces):
- **Step A — Administrator Account Creation (`first-boot-admin-setup-modal`)**: the bootstrap modal asks only for the administrator's identity (**Full name, Email address, Password**). It does not force artificial team creation in the same screen and initializes the account with `0` attached billing teams (`memberTeamIds: []`).
- **Step B — Org Chart Creation and 1-Click Attachment (`/settings` ➔ `Organization & Permissions`)**:
  - As long as the administrator is not attached to any Team (`TEAM`), a warning badge (`admin-team-membership-summary-badge`) and dedicated notification (`setup-billing-team-missing`) inform them that no LLM call can be billed without a team.
  - When they create an organization unit at the **`Team`** level, the **"Attach my account to this team (billing & access)"** (`org-unit-attach-admin-checkbox`) checkbox is checked by default. They can also attach or detach from any existing team at any time in 1 click (`toggle-team-membership-btn-{id}`).

### 2. Strict FinOps Gating Chain ("Zero LLM calls without Billing Team + Workspace + AI Model")
ORCIA enforces an absolute governance invariant: **no LLM call or process execution can be launched until all 3 links below are in place**:

$$\text{1. Billing Team (TEAM)} \;\longrightarrow\; \text{2. Workspace (STANDARD | PRIVATE\_USER | CONFIDENTIAL)} \;\longrightarrow\; \text{3. Active AI Model}$$

If any of these three prerequisites is missing, sidebar execution entries (*Runs & Sessions*, *AI Agents*, *Processes*) remain locked with a clear explanatory tooltip and an actionable item in the Notifications Center (`🔔`).

---

## Q4. How does the 3-group Context Switcher (`TopHeaderBar`) work?

The context switcher in the top header bar (`topbar-workspace-selector-btn` / `topbar-workspace-dropdown-menu`) lets the user instantly switch their working and observation scope (`activeScopeId`). Its options are organized into **3 explicit groups**:

| Switcher Group (`TopHeaderBar`) | Displayed Items | Click Behavior (`activeScopeId`) |
| :--- | :--- | :--- |
| **1. `🔒 My Private Spaces`** | All `PRIVATE_USER` Workspaces belonging to the user, reminding their billing team (`{Space Name} · {Team Name}`). | Directly targets the selected private space in *Runs & Sessions* (`/cockpit`), *My Spaces* (`/workspaces`), *Processes* (`/processes`), and *Activity Log* (`/activity`). |
| **2. `👥 My Teams & Spaces`** | The Teams (`TEAM`) to which the user belongs as well as their collective Workspaces (`STANDARD` and `CONFIDENTIAL_RESTRICTED`). | If a **Team (`TEAM`)** is selected, filters screens across all spaces and runs of that team. If a **Workspace** is selected, targets that space. |
| **3. `🏢 Organization Supervision`** | Business Units (`BU`), other teams in the org chart, and the **ORCIA Global Platform** (`scope-global`). | Activates the consolidated multi-team / multi-workspace supervision view over the chosen hierarchical scope. |
