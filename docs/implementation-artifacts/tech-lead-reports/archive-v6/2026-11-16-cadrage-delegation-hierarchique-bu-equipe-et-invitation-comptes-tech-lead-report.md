# 2026-11-16 — Architecture & Product Framing: Hierarchical Org Chart Delegation (`BU_LEAD` / `TEAM_LEAD`), Scoped Account Invitation & Anti-Self-Eviction Guard

- **Date**: `2026-11-16`
- **Story / Sprint Key**: `2026-11-16-cadrage-delegation-hierarchique-bu-equipe-et-invitation-comptes` (`Architectural Framing & Backlog Planning — IAM-ORG-DELEGATION-01 & UX-AUTH-DOUBLE-ICON-01`)
- **Capability(ies)**: `CAP-050`, `CAP-051`, `CAP-058`, `CAP-067` (targets to be updated during implementation of `IAM-ORG-DELEGATION-01`) — classification: `doc` (preparing a `feature | ux | security` evolution)
- **Author / Context**: End-to-end analysis following the user finding and reference screenshot `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/screenshots/2026-11-16-bu-lead-settings-readonly-et-doubles-icones.png` (`Rouge Gorge · Responsable de Direction (BU)` blocked in read-only mode on `/settings`). Covers `FR-21`, `FR-22`, `FR-31`, `AD-6`, `AD-17`, `AD-19`, `AD-21`, `UX-DR1`.
- **Associated Commits**: *(framing and documentation planning phase — no application code changes at this stage)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context, Field Evidence & Diagnosis of the 3 Locks (UI, Domain, API)

When signing in with the `Rouge Gorge` account (`rouge.gorge@orcia.ia`), despite holding the **Business Unit Lead (`BU_LEAD`)** role, the user cannot manage their BU's organization (create sub-BUs, create teams, add/manage leads on their BU or on descendant units), just as a team lead (`TEAM_LEAD`) cannot manage their team.

The archived screenshot (`docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/screenshots/2026-11-16-bu-lead-settings-readonly-et-doubles-icones.png`) demonstrates the block on `/settings`: the screen displays solely the **"Read-only access to platform configuration"** banner with a single `Open My Account` button.

Codebase exploration confirms **3 layered structural locks**:

1. **Frontend (`apps/web`) — Complete blockage of navigation and `/settings`**:
   - **Hidden sidebar menu**: `apps/web/src/components/shellPresets.ts:L33-L52` (`evaluateScopeModuleVisibility`) gates the `Configuration` (`/settings`) entry on `bootstrap: role === "PLATFORM_ADMIN"`, hiding the entry for `BU_LEAD` and `TEAM_LEAD`.
   - **Emptied tabs and screen locked in read-only**: during the `2026-11-15-politique-authentification-exclusive-2fa-et-isolation-locale` workstream (which replaced the adaptive opening originally planned by `Story 17.1`), `apps/web/src/stores/settingsRbacResolver.ts:L34, L70-L101` froze `SCOPED_LEAD_SETTINGS_TABS: readonly SettingsTabKey[] = [] as const` and enforced `isPlatformAdministratorSession` (`session.roles.includes("PLATFORM_ADMIN") && session.activeHat === "PLATFORM_ADMIN"`). For any `BU_LEAD` or `TEAM_LEAD`, `resolveSettingsAccess` now returns `visibleTabs: []`, `canMutate: false`, and `isReadOnlyRestricted: true`.
   - **Locked `/settings` screen**: `apps/web/src/routes/settings.tsx:L158-L200` immediately switches to `settings-readonly-access-banner` whenever `isReadOnlyRestricted || effectiveTab === null`, and additionally wraps the org tree inside `<PermissionGuard scopePath="GLOBAL" verb="read">`.
   - **Lack of alternative screen and contextual filtering**: `/workspaces` (`apps/web/src/features/workspaces/CreateWorkspaceCard.tsx`) only allows creating *Workspaces*, never sub-BUs or teams. `SettingsOrganizationUnitsBlock.tsx`, `CreateOrgUnitModal.tsx`, `EditOrgUnitModal.tsx`, `ManageOrgUnitMembersModal.tsx`, and `ConfirmDeleteOrgUnitModal.tsx` have no ancestry filtering or editing bounded to the signed-in lead's subtree.

2. **Domain (`packages/orcia-core/src/orcia_core/permissions/`) — Lack of downward governance on unit mutations and invitations**:
   - **Existing foundation**: the SQL/domain layer already supports unbounded multi-level hierarchy (`ENTERPRISE -> BU -> Sub-BU -> TEAM` in `0002`, `20261111_1702`, `20261115_1902`, and `org_hierarchy.py:L148-L150` which only forbids a `BU` under a `TEAM`), multiple co-leads (`lead_user_ids_jsonb`), prohibition of direct members on a BU (`chk_org_units_bu_no_members`), and transactional B1 bidirectional synchronization `lead_user_ids ↔ BU_LEAD / TEAM_LEAD` (`sql_org_iam_role_sync.py:L108-L150`).
   - **Observed gap**: although the native role matrix (`packages/orcia-core/src/orcia_core/permissions/role_matrix.py:L159-L184`) grants `BU_LEAD` the verbs `("create", "read", "update", "delete")` at `BU` scope and `TEAM_LEAD` the verbs `("read", "update")` at `TEAM` scope on `org_units`, `MatrixPermissionEvaluator` (`packages/orcia-core/src/orcia_core/permissions/evaluator.py:L121-L209`) uses `is_ancestor_of` / `get_descendant_org_unit_ids` **only** for `resolve_workspace_access` and FinOps roll-up. No business rules govern downward delegation of unit management or new account invitations.

3. **Backend API (`apps/api`) — Flat global RBAC guard & missing delegated invitation guard**:
   - **Lateral isolation gap and matrix drift on `/api/v1/org-units`**: in `apps/api/src/orcia_api/routers/_org_units_helpers.py:L83-L102`, `enforce_org_unit_mutation_access` merely checks that `active_hat` / `platform_role` belongs to `ADMIN_MODULE_ALLOWED_ROLES` (`PLATFORM_ADMIN`, `BU_DIRECTOR`/`BU_LEAD`, `TEAM_LEAD` — `evaluator.py:L26-L28`) on `org_units.py:L134-L310`, **without ever verifying** whether `org_unit_id` or `parent_id` belongs to the subtree led by the actor:
     - via direct HTTP call, a `BU_LEAD` of BU `A` could mutate BU `B` or create a root BU (`parent_id = None`);
     - a `TEAM_LEAD` currently passes the guard on `POST /api/v1/org-units` and `DELETE /api/v1/org-units/{id}`, directly contradicting `role_matrix.py:L175-L182`.
   - **Missing delegated IAM account invitation / creation**: `apps/api/src/orcia_api/routers/iam_accounts.py:L114-L148` and `_iam_accounts_passwords.py:L43-L66` apply a flat global guard without a delegated-scope policy allowing a `BU_LEAD` or `TEAM_LEAD` to create new human accounts confined to their subtree while blocking any escalation to `PLATFORM_ADMIN`, `SECOPS`, or `SERVICE_PRINCIPAL`.

4. **Related visual anomaly spotted on the screenshot (`UX-AUTH-DOUBLE-ICON-01`)**:
   - Coexistence of an `<OrciaIcon />` SVG icon and a hardcoded emoji/glyph creating a visible double icon (`⚠️ ⚠️` on `TemporaryPasswordWarningBanner`, and `⚙️ ⚙️` / `🔗 🔗` in the `UserAccountDropdownMenu`).

---

### 1.2 Validated Product & Security Decisions (Decisions D1, D2, D3)

Three explicit decisions were validated with the sponsor on `2026-11-16` to frame the target implementation:

#### Decision D1 — Effective delegation of inviting / creating new human accounts by Leads within their scope
`PLATFORM_ADMIN` is **not** the only role authorized to create new accounts in ORCIA. A `BU_LEAD` or `TEAM_LEAD` must be able both to attach existing accounts (`GET /api/v1/org-units/known-users`) **and** to invite/create new human accounts (`account_kind = "HUMAN"`, with 12-char temporary password modal `TemporaryPasswordInvitationModal` in `LOCAL` mode or pre-provisioned `OIDC_FEDERATED` account in `SSO` mode) as long as the operation remains strictly confined to their directed scope:

| Actor Role | Allowed Target Scope | Assignable Roles on Creation / Invitation | Strict Anti-Escalation Restrictions (`HTTP 403`) |
| :--- | :--- | :--- | :--- |
| **`BU_LEAD`** | Their led BU(s) `B` and the entire descendant subtree `B*` (sub-BUs and teams under `B`) | `CONTRIBUTOR` / `OBSERVER` (member of at least one team in `B*`), `TEAM_LEAD` (co-lead of at least one team in `B*`), `BU_LEAD` (co-lead of `B` or a sub-BU in `B*`) | Forbidden to create a `SERVICE_PRINCIPAL`, assign `PLATFORM_ADMIN` or `SECOPS`, modify an account holding `PLATFORM_ADMIN`/`SECOPS`, or invite without assignment to `B*` / outside `B*` (`ERR_IAM_DELEGATION_SCOPE_EXCEEDED` / `ERR_GRANT_ESCALATION_FORBIDDEN`) |
| **`TEAM_LEAD`** | Exclusively the team(s) `T` of which they are themselves `TEAM_LEAD` | `CONTRIBUTOR` / `OBSERVER` (member of `T`), `TEAM_LEAD` (co-lead of `T`) | Forbidden to create a `SERVICE_PRINCIPAL`, assign `PLATFORM_ADMIN`, `SECOPS`, or `BU_LEAD`, modify an account outside `T` or holding higher privileges, or invite without assignment to `T` |

#### Decision D2 — Subtree org-chart management matrix & Anti-self-eviction guardrail
Hierarchical org-chart management applies the following matrix, paired with an explicit guardrail preventing a unit from being left without any lead:

| Action on `org_units` | `PLATFORM_ADMIN` | `BU_LEAD` (on led BU `B` and descendant subtree `B*`) | `TEAM_LEAD` (on led team `T`) |
| :--- | :--- | :--- | :--- |
| **View org chart** | Entire enterprise | Editable subtree(s) `B*` + ancestor chain displayed read-only for context | Editable team(s) `T` + BU ancestor chain displayed read-only |
| **Create a root BU (`parent_id = None`)** | Yes | **No** (`HTTP 403 ERR_ORG_UNIT_OUTSIDE_DELEGATED_SCOPE`) | **No** (`403`) |
| **Create a Sub-BU (`kind="BU"`, `parent_id ∈ B*`)** | Yes | **Yes** (under `B` or any sub-BU in `B*`) | **No** (`403`) |
| **Create a Team (`kind="TEAM"`, `parent_id ∈ B*`)** | Yes | **Yes** (under `B` or any sub-BU in `B*`) | **No** (`403`) |
| **Edit own delegated root unit (`B` or `T`)** | Yes | **Yes**: name, `billing_enabled`, co-leads `lead_user_ids` — without moving `parent_id` to a parent outside their led BUs | **Yes**: name, members `member_user_ids`, co-leads `lead_user_ids` — **without changing `parent_id` or `billing_enabled`** |
| **Edit a descendant sub-BU or team (`⊂ B*`)** | Yes | **Yes**: name, `parent_id` (confined within `B*`), co-leads `lead_user_ids`, team members `member_user_ids`, `billing_enabled` | N/A (no sub-unit under `TEAM`) |
| **Delete a unit (`DELETE`)** | Yes (if empty `409`) | **Yes only on sub-BUs and teams strictly descending from `B`** (forbidden to delete their own root BU `B`) | **No** (`403`) |

- **Anti-self-eviction / anti-orphan-unit guardrail (`HTTP 422 ERR_ORG_UNIT_LAST_LEAD_REMOVAL_FORBIDDEN`)**: a `BU_LEAD` or `TEAM_LEAD` acting via delegation (excluding `PLATFORM_ADMIN` and excluding a `BU_LEAD` acting from a strictly higher ancestor BU on a child sub-BU/team) cannot empty `lead_user_ids` (`0` remaining leads) nor remove themselves when they are the sole lead of the unit.

#### Decision D3 — Dedicated UX ticket for double icons (`UX-AUTH-DOUBLE-ICON-01`)
The double icons observed on the screenshot (`⚠️ ⚠️` in the temporary password banner and `⚙️ ⚙️` / `🔗 🔗` in the My Account menu) are isolated in a separate ticket `UX-AUTH-DOUBLE-ICON-01` (`P3`) to keep `IAM-ORG-DELEGATION-01` strictly focused on the RBAC/IAM/Organization scope.

---

### 1.3 Exploration, Line-Count Analysis & Planned Refactoring (`<= 350` lines)

- **Line-count audit of impacted modules**:
  - `packages/orcia-core/src/orcia_core/permissions/hierarchical_rbac.py`: `485` lines (`DEBT-RBAC-SPLIT-01` already open).
  - `packages/orcia-core/src/orcia_core/permissions/evaluator.py`: `354` lines.
  - `packages/orcia-core/src/orcia_core/permissions/iam_accounts.py`: `369` lines.
  - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units_queries.py`: `383` lines.
  - `apps/api/src/orcia_api/routers/_org_units_helpers.py`: `378` lines.
  - `apps/api/src/orcia_api/routers/iam_accounts.py`: `360` lines.
- **Splitting & refactoring mandated during `IAM-ORG-DELEGATION-01` implementation**:
  1. Isolate pure downward-scope and anti-self-eviction guard logic into a dedicated module `< 250` lines: `packages/orcia-core/src/orcia_core/permissions/org_delegation.py` (zero SQL/framework imports).
  2. Isolate pure delegated human account invitation/creation rules and anti-escalation checks into `packages/orcia-core/src/orcia_core/permissions/iam_delegated_invitation.py` (`< 220` lines).
  3. Split `_org_units_helpers.py` (`378` L) and `routers/iam_accounts.py` (`360` L) before wiring delegation checks so every file stays under `300–350` lines.
- **Alignment with `capabilities.yaml` & `sprint-status.yaml`**:
  - No overlap with `backlog` stories in Epics 6 and 7.
  - During `IAM-ORG-DELEGATION-01` implementation, update the surfaces/notes/tests of **`CAP-050`**, **`CAP-051`**, **`CAP-058`** (role-adaptive `/settings` shell), and **`CAP-067`**.

---

## 2. Target Implementation Plan (For Later Execution of `IAM-ORG-DELEGATION-01`)

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/`)
- **No DDL migration required**: the existing PostgreSQL 18 schema (`org_units` with `parent_id`, `lead_user_ids_jsonb`, `member_user_ids_jsonb`, `chk_org_units_bu_no_members` and `iam_accounts` with `roles_jsonb`, `account_kind`, `auth_source`) already fully supports the multi-level tree, multiple co-leads, and human accounts created by delegation.

### 2.2 Hexagonal Business Core (`packages/orcia-core/src/orcia_core/permissions/`)
- **`org_delegation.py`** (pure `AD-19` module, zero SQL/FastAPI imports):
  - `resolve_delegated_org_scope(actor, units)`: computes the set of led BUs (`led_bu_ids`), their transitive downward closure (`managed_bu_subtree_ids`, `managed_team_ids`), and directly led teams (`led_team_ids`).
  - `compute_org_unit_actor_capabilities(actor, unit, scope)`: computes effective per-node permissions (`can_edit`, `can_manage_members`, `can_create_child`, `can_delete`, `can_move_parent`, `can_toggle_billing`).
  - `assert_can_create_org_unit(...)`, `assert_can_update_org_unit(...)`, `assert_can_delete_org_unit(...)`: strict enforcement of matrix D2 and the anti-self-eviction guardrail (`LastOrgUnitLeadRemovalForbiddenError`, HTTP `422 ERR_ORG_UNIT_LAST_LEAD_REMOVAL_FORBIDDEN`).
- **`iam_delegated_invitation.py`** (pure `AD-19` module):
  - `assert_can_delegate_invite_account(actor, request, units)`: validates that the actor is `PLATFORM_ADMIN` or a `BU_LEAD`/`TEAM_LEAD` acting exclusively on a `HUMAN` account, without privileged roles (`PLATFORM_ADMIN`, `SECOPS`, nor `BU_LEAD` for a `TEAM_LEAD`), and with at least one attachment (`led_bu_ids`, `led_team_ids`, `team_ids`) entirely contained within the actor's directed scope.
- **`errors.py` & `_error_catalog.py`**: add bilingual FR/EN RFC 9457 errors `OrgUnitOutsideDelegatedScopeError` (`403 ERR_ORG_UNIT_OUTSIDE_DELEGATED_SCOPE`), `LastOrgUnitLeadRemovalForbiddenError` (`422 ERR_ORG_UNIT_LAST_LEAD_REMOVAL_FORBIDDEN`), and `IamDelegationScopeExceededError` (`403 ERR_IAM_DELEGATION_SCOPE_EXCEEDED`).

### 2.3 Backend API, Security & Contracts Layer (`apps/api/`, `packages/api-client/`)
- **`schemas/org_unit_models.py` & `schemas/iam_accounts.py`**:
  - Add per-node computed capabilities to `OrgUnitResponse` (`can_edit`, `can_manage_members`, `can_create_child`, `can_delete`, `can_move_parent`, `can_toggle_billing`) and expose delegated invitation metadata if needed.
- **`routers/org_units.py` & `_org_units_helpers.py` (split)**:
  - On `GET /api/v1/org-units`: return the contextualized visible tree (read-only ancestors + managed subtree/teams with their `can_*` booleans).
  - On `POST /api/v1/org-units`, `PATCH /api/v1/org-units/{id}`, `DELETE /api/v1/org-units/{id}`: replace the current flat guard with `assert_can_create_org_unit`, `assert_can_update_org_unit`, `assert_can_delete_org_unit` and reject `READ_ONLY_OBSERVER` (`403 ERR_OBSERVER_MODE_READ_ONLY`).
- **`routers/iam_accounts.py` & `_iam_accounts_passwords.py`**:
  - Allow `POST /api/v1/settings/iam/accounts` (or dedicated scoped route `/api/v1/org-units/invite-member` + unified guard) for `BU_LEAD` and `TEAM_LEAD` under strict control of `assert_can_delegate_invite_account`, reusing 12-char temporary password generation (in `LOCAL` mode) and B1 transactional synchronization (`sql_org_iam_role_sync.py`), while keeping global directory `GET/PATCH/DELETE` strictly locked outside `PLATFORM_ADMIN` / `SECOPS`.
- **`packages/api-client/`**: regenerate the OpenAPI 3.1 SDK (`scripts/export_openapi.py`, `0-diff` gate).

### 2.4 User Interface & Experience (`apps/web/`, `packages/ui/`)
- **Navigation & RBAC Resolver (`shellPresets.ts`, `settingsRbacResolver.ts`, `routes/settings.tsx`)**:
  - Restore `Configuration` visibility for `BU_LEAD` and `TEAM_LEAD` (`evaluateScopeModuleVisibility`).
  - Set `SCOPED_LEAD_SETTINGS_TABS = ["organization"] as const`: `BU_LEAD` and `TEAM_LEAD` access only the **`Organization`** tab (`/settings?tab=organization`), while `iam` (Global Directory & SecOps Exceptions), `authentication`, `models`, `connectors`, and `packs` remain strictly hidden and blocked outside `PLATFORM_ADMIN` / `SECOPS`.
  - Replace `<PermissionGuard scopePath="GLOBAL" verb="read">` on the `organization` tab with a scoped check aligned with `resolveSettingsAccess`.
- **Organization Components & `+ New member` Modal (`apps/web/src/features/admin/organization/` & `SettingsOrganizationUnitsBlock.tsx`)**:
  - Drive row-by-row action buttons (`Edit`, `Members`, `+ New unit`, `Delete`) via the `can_*` booleans returned by the API.
  - Filter parent unit selectors in `CreateOrgUnitModal` and `EditOrgUnitModal` to propose only BUs/sub-BUs within the directed subtree (no *Root* option for a `BU_LEAD`).
  - Enable the chained `+ New member` button in unit modals for `BU_LEAD` and `TEAM_LEAD`, pre-filling and bounding assignable roles and units to their scope (zero `PLATFORM_ADMIN` / `SECOPS` checkboxes, zero `SERVICE_PRINCIPAL`), and displaying `TemporaryPasswordInvitationModal` after creation in `LOCAL` mode.
  - Display explicit feedback if the user attempts to remove the last lead (`422`) and optionally add a quick link to organization management from `/workspaces`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a & 1b (`pytest` $\ge 90\%$ & `Vitest`)**: exhaustive unit tests for `org_delegation.py` and `iam_delegated_invitation.py` (`BU_LEAD` on BU/sub-BU/team, `TEAM_LEAD` on team, anti-self-eviction guard, anti-escalation) + Vitest tests on `settingsRbacResolver.ts`, `SettingsOrganizationUnitsBlock`, modals, and `F5` survival (`unmount()` + `render()`).
- **Layer 2 (`HTTP FastAPI ➔ PostgreSQL 18 SELECT` via `testcontainers`)**: sub-BU/team creation and `HUMAN` account invitation by `BU_LEAD` and `TEAM_LEAD` verified via `SELECT` on `org_units`, `iam_accounts`, and `users`, plus `403` cross-BU / escalation rejections and `422` last-lead rejection.
- **Layer 3 (`OpenAPI 0-diff`, `Schemathesis`, `lint-imports`, `ruff`, `mypy --strict`, `pnpm turbo run lint typecheck test`)**.
- **Security Layer (`tests/security/`)**: Red-Team cross-BU lateral isolation tests (`BU_LEAD A` cannot mutate `BU B`), privilege elevation prohibition (`PLATFORM_ADMIN`, `SECOPS`, `SERVICE_PRINCIPAL`), and `403 ERR_OBSERVER_MODE_READ_ONLY` rejection.
- **Layer 5 (`Playwright E2E`)**: full browser scenario with a `BU_LEAD` account (`Rouge Gorge`) creating a sub-BU, a team, and inviting a contributor, then verifying persistence after `F5`.

---

## 3. Summary of Changes & Results (Framing & Backlog Phase)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/screenshots/2026-11-16-bu-lead-settings-readonly-et-doubles-icones.png` | Archived | Reference screenshot demonstrating `Rouge Gorge` (`BU_LEAD`) blocked in read-only mode on `/settings` as well as the double icons. |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-16-cadrage-delegation-hierarchique-bu-equipe-et-invitation-comptes-tech-lead-report.md` | Created | Long-lived technical diagnostic report (UI, Domain, API), D1/D2/D3 decisions, and full `IAM-ORG-DELEGATION-01` implementation plan. |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Indexed the new framing report in the Tech Lead report registry. |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Recorded `IAM-ORG-DELEGATION-01` (`P1`) and `UX-AUTH-DOUBLE-ICON-01` (`P3`) `action_items` with links to the report and screenshot. |

### 3.2 & 3.3 Framing Controls & Validation
- **Application code isolation**: `0` lines of application code modified at this stage (work bounded to framing, evidence archiving, and `sprint-status.yaml` backlog).
- **Syntactic & registry validation**: `sprint-status.yaml` YAML checked via `.venv/bin/python`, site catalog sync validated (`pnpm site:sync && pnpm site:check`), and Spine check (`lint_spine.py`) passed with zero errors.
