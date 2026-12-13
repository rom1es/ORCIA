# Tech Lead Report — Story 17.2: Indented Hierarchical Org Chart, Edit / Members / Billing Modals & Safe Deletion

- **Story Key / Slug**: `17-2-organigramme-hierarchique-indente-modales-edition-membres-et-facturation`
- **Date**: `2026-11-11`
- **Epic**: `Epic 17 — Configuration, Identities & Permissions (IAM), Multi-Level Org Chart & Shell Redesign`
- **Capability(ies) (`docs/product/capabilities.yaml`)**: `CAP-051` (*Organizational governance & administration: BUs, Teams, RBAC Rules*), `CAP-067` (*Multi-level hierarchical org chart `BU → Sous-BU / Pôle → Équipe`, `/api/v1/org-units` CRUD, edit/members/billing modals & HTTP 409 safe deletion*) — classification: **`feature`**
- **Status**: `done` (Sections 1 & 2 authored prior to application code edits; Section 3 completed after passing all 5 `AD-17` layers)

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Critical User Story Summary & Product Scoping
**Story 17.2** completely overhauls org-chart management in **`Configuration › Organisation`** (`/settings`, `Organisation` tab) as well as its PostgreSQL 18 vertical persistence (`/api/v1/org-units`) per the locked product-scoping decisions (`FR22`, `FR23`, `UX-DR1`):
1. **CA-17.2.1 — Visual Indented Hierarchy Tree & BU / Department / Team / Workspace Education**:
   - Replace the legacy flat list with a multi-level indented hierarchy tree (`Direction / BU` root $\rightarrow$ child `Pôle / Sous-BU` $\rightarrow$ `Équipe` attached to a BU or Department), displaying on each node its type badge, short identifier (`slug`), lead (`lead_user_id` if set), member counter (`0 membre`, `1 membre`, `N membres`), attached workspace counter (`0 espace`, `1 espace`, `N espaces`), and FinOps billing status (`billing_enabled`).
   - Add a concise educational callout distinguishing **Division / BU & Department** (hierarchical steering structure), **Team** (human collective & FinOps cost attribution), and **Workspace** (business/product working environment attached to a team, administered in **`Mes Espaces`** with a direct link/button to `/workspaces`).
2. **CA-17.2.2 — Dedicated Create, Edit, and Members Modals & Purge of Personal Controls**:
   - Purge from global `Organisation` administration any personal control belonging to the signed-in account (`admin-team-membership-summary-badge`, `org-unit-attach-admin-checkbox`, buttons `Retirer mon rattachement / + Rattacher mon compte`), while retaining `toggleAdminTeamMembership` and `memberTeamIds` in `platformSetupStore.tsx` for Day-0 wizard compatibility.
   - Replace the inline form with **3 dedicated RGAA modals** (`RgaaModalDialog`):
     1. **`CreateOrgUnitModal`** (`+ Nouvelle unité`): type selector (`Direction / BU` or `Équipe`), wide `Nom` input, wide `Identifiant court (optionnel)` input on its own row/column (zero truncated placeholder), **`Unité parente` selector visible for all types** (for `Équipe`: automatically preselects the **first existing BU** whenever at least one BU exists; for `BU`: offers `Racine — Direction de premier niveau` or attachment under an existing BU to model a Department / Sub-Division), `Activer l'imputation FinOps` (`billing_enabled`) checkbox, and optional `Responsable` (`lead_user_id`) field.
     2. **`EditOrgUnitModal`** (`Modifier`): rename (`name`), change `Unité parente` (`parent_id` filtering out the node itself and its descendants to prevent cycles, and forbidding attaching a `BU` under a `TEAM`), and toggle `billing_enabled`, wired to `PATCH /api/v1/org-units/{id}`.
     3. **`ManageOrgUnitMembersModal`** (`Membres`): assign/update the lead (`lead_user_id`: `BU_LEAD` / `TEAM_LEAD`) and add/remove members (`member_user_ids`), wired to `PATCH /api/v1/org-units/{id}`.
3. **CA-17.2.3 — Safe Deletion (`HTTP 409 ERR_ORG_UNIT_NOT_EMPTY`) & Red `.orcia-ds-btn-danger` Button**:
   - Replace the neutral text button with a `.orcia-ds-btn-danger` button opening **`ConfirmDeleteOrgUnitModal`**.
   - If the unit has at least one child sub-unit (`parent_id == org_unit_id`) or an attached workspace (`workspaces.owner_org_unit_id == org_unit_id`), block deletion in the UI with an explicit message **and** reject server-side `DELETE /api/v1/org-units/{id}` with **`HTTP 409 Conflict` (`ERR_ORG_UNIT_NOT_EMPTY`)** in RFC 9457 Problem Details format detailing the count of child units / workspaces to move or delete first.
   - If the unit is empty but has `billing_enabled == true`, display an explicit FinOps warning before final confirmation.
   - Every mutation (`POST`, `PATCH`, `DELETE`) enforces the `READ_ONLY_OBSERVER` / `OBSERVER` guard (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`) and UI RBAC lock (`canMutate`).

### 1.2 GitNexus Impact Analysis (Blast Radius)
Executed on the ORCIA index graph (`repo: "ORCIA"`):
- **`MatrixPermissionEvaluator`** (`packages/orcia-core/src/orcia_core/permissions/evaluator.py:L34-300`): `8` incoming modules in `orcia_core` (`catalog`, `orchestration`, `permissions/broker.py`, `permissions/service.py`). The `get_ancestor_org_unit_ids` and `get_descendant_org_unit_ids` methods already traverse `parent_id` recursively regardless of depth (`BU → Sous-BU → TEAM`). Enriching `OrgUnitNode` with backward-compatible defaults (`billing_enabled: bool = True`, `lead_user_id: str | None = None`, `member_user_ids: tuple[str, ...] = ()`) preserves `100%` of existing callers.
- **`sync_relational_tables_on_postgres18`** (`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py`): `impactedCount = 42`, risk `MEDIUM` (`5` affected processes). **Defect identified during audit**: sorting via `sorted(org_units, key=lambda u: 0 if level == "BU" else 1)` did not topologically sort a `Sous-BU` relative to its parent `BU` and silently fell back to `ROOT_ORG_UNIT_ID` when a child preceded its parent. Likewise, `_reconcile_org_units_on_load` in `sql_platform_setup_store.py` omitted `billingEnabled`, `leadUserId`, and `memberUserIds`. Both issues were fixed.
- **`SettingsOrganizationUnitsBlock`** (`apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx`): called by `apps/web/src/routes/settings.tsx` and covered by `story-17-1-settings-5-tabs-and-rbac.test.tsx`, `i18n-and-shell.test.tsx`, and `apps/web/e2e/support/orgAndWorkspace.ts` / `11-screens-smoke-without-server-errors.spec.ts`.

### 1.3 Refactoring Opportunities & Line-Count Control (`<= 400` lines)
- **Modular Frontend Split (`apps/web/src/features/admin/organization/`)**: rather than bloating `SettingsOrganizationUnitsBlock.tsx` (`399` lines) or `platformSetupStore.tsx`, the feature is split within the existing `admin` slice (`AD-19` feature-slice isolation) into `6` small dedicated modules (`138` to `243` lines each):
  1. `orgTreeHelpers.ts`: pure DFS indented tree builder (`depth`), descendant detection (anti-cycle), and counters.
  2. `orgUnitsApiBridge.ts`: typed `@orcia/api-client` bridge (`listOrgUnits`, `createOrgUnit`, `updateOrgUnit`, `deleteOrgUnit`) + `OrgUnitResponse` $\leftrightarrow$ `ConfiguredOrgUnit` normalization and clean RFC 9457 Problem Details message extraction.
  3. `CreateOrgUnitModal.tsx`: RGAA creation modal (`BU`, `Sous-BU`, `TEAM`).
  4. `EditOrgUnitModal.tsx`: RGAA edit modal (`name`, `parent_id`, `billing_enabled`).
  5. `ManageOrgUnitMembersModal.tsx`: RGAA lead and members governance modal (`lead_user_id`, `member_user_ids`).
  6. `ConfirmDeleteOrgUnitModal.tsx`: RGAA safe-deletion modal (`.orcia-ds-btn-danger`, non-empty guard, FinOps alert).
- **Backend Split & Hexagonal Purity (`AD-1` / `AD-19`)**:
  - `packages/orcia-core/src/orcia_core/permissions/org_hierarchy.py` (`289` lines, `0` framework/SQL imports): pure domain invariants (`BU`/`TEAM` parent validation, cycle detection on `parent_id` graph, multi-level topological sort, non-empty deletion guard).
  - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units.py` (`362` lines): asynchronous PostgreSQL 18 persistence without `N+1` queries (aggregated `LEFT JOIN` on `workspaces`) co-located with `sql_platform_setup_relational_sync.py` and re-exported via `orcia_core.bootstrap`, preserving `100%` purity with zero SQLAlchemy in `orcia_core.permissions`.
  - `apps/api/src/orcia_api/routers/org_units.py` (`396` lines): dedicated `/api/v1/org-units` FastAPI router.

---

## 2. Implementation Plan

### 2.1 PostgreSQL 18 Schema Migration (`infra/migrations/versions/`)
- Create reversible incremental revision `infra/migrations/versions/20261111_1702_story_17_2_org_units_billing_and_members.py` (`revision = "20261111_1702"`, `down_revision = "20261108_0910"`, raw SQL via `op.execute(sa.text(...))`, zero ORM imports) adding to `org_units`:
  - `billing_enabled BOOLEAN NOT NULL DEFAULT TRUE`
  - `lead_user_id VARCHAR(128) NULL`
  - `member_user_ids_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb`

### 2.2 Hexagonal Core (`packages/orcia-core`)
- **`orcia_core/permissions/errors.py` & `orcia_api/errors/registry.py`**: add and register `OrgUnitDuplicateSlugError` (`HTTP 409 ERR_ORG_UNIT_DUPLICATE_SLUG`), `OrgUnitInvalidParentKindError` (`HTTP 422 ERR_ORG_UNIT_INVALID_PARENT_KIND`), `OrgUnitHierarchyCycleError` (`HTTP 422 ERR_ORG_UNIT_HIERARCHY_CYCLE`), and `OrgUnitNotEmptyError` (`HTTP 409 ERR_ORG_UNIT_NOT_EMPTY`) with `fr` and `en` translations.
- **`orcia_core/permissions/models.py` & `org_hierarchy.py`**: enrich `OrgUnitNode` (`billing_enabled`, `lead_user_id`, `member_user_ids`), implement cycle validation, forbid attaching a `BU` under a `TEAM`, implement multi-level topological sort, and add in-memory CRUD methods in `MatrixPermissionEvaluator`.
- **`orcia_core/bootstrap/_internal/sql_org_units.py`**: implement `list_org_units_from_postgres18` (aggregated `LEFT JOIN` on `workspaces` without `N+1`), `create_org_unit_on_postgres18` (`UUIDv7`), `update_org_unit_on_postgres18`, and `delete_org_unit_on_postgres18` (`409 ERR_ORG_UNIT_NOT_EMPTY` if child units or attached workspaces exist), plus consistent synchronization of the `platform_setup_state_v1` snapshot.
- **`orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py` & `sql_platform_setup_store.py`**: replace the binary `BU/TEAM` sort with `sort_org_unit_dicts_topologically` (`BU → Sous-BU → TEAM`) and propagate `billing_enabled`, `lead_user_id`, and `member_user_ids_jsonb` bidirectionally.

### 2.3 FastAPI Backend & OpenAPI 3.1 SDK (`apps/api` & `packages/api-client`)
- **`apps/api/src/orcia_api/schemas/auth_and_org.py`**: define `OrgUnitResponse`, `OrgUnitsListResponse`, `OrgUnitCreateRequest`, `OrgUnitPatchRequest`, and `OrgUnitDeleteResponse`.
- **`apps/api/src/orcia_api/routers/org_units.py`** (included in `org_and_workspaces.py`): expose `GET /api/v1/org-units`, `POST /api/v1/org-units`, `PATCH /api/v1/org-units/{org_unit_id}`, and `DELETE /api/v1/org-units/{org_unit_id}` with `ObserverModeReadOnlyError` guard (`HTTP 403`), hierarchy validation (`HTTP 422`), non-empty protection (`HTTP 409`), and synchronized updates to `MatrixPermissionEvaluator` + PostgreSQL 18.
- **SDK Regeneration (`0-diff`)**: run `.venv/bin/python scripts/export_openapi.py` and expose `listOrgUnits`, `createOrgUnit`, `updateOrgUnit`, and `deleteOrgUnit` in `packages/api-client/src/domains/authAndShell.ts` and `catalogAndPermissions.ts`.

### 2.4 Direction C SPA Interface (`apps/web`)
- **`apps/web/src/i18n/locales/admin_and_studio_labels.ts`**: add complete bilingual `fr` / `en` section for the educational callout, hierarchy tree, and 4 modals (zero hardcoded strings in JSX).
- **`apps/web/src/features/admin/organization/*` & `SettingsOrganizationUnitsBlock.tsx` / `SettingsOrganizationUnitRow.tsx`**:
  - Educational callout distinguishing `Direction / BU & Pôle`, `Équipe`, and `Espace` + direct navigation button to `/workspaces`.
  - `GET /api/v1/org-units` hydration on mount (full `F5` reload survival) and synchronization with `platformSetupStore`.
  - Multi-level indented visual tree, Direction C badges (zero raw hex, zero `#6D28D9` violet), full purge of personal controls, and integration of the 4 RGAA modals (`CreateOrgUnitModal`, `EditOrgUnitModal`, `ManageOrgUnitMembersModal`, `ConfirmDeleteOrgUnitModal`) with anti-LastPass attributes on 100% of `<form>` and `<input>` elements.

---

## 3. Summary of Changes & Results

### 3.1 Created & Modified Files (Line Count Kept `<= 400` lines on Story 17.2 modules)

| File | Kind | Role & Responsibility |
|---|---|---|
| `infra/migrations/versions/20261111_1702_story_17_2_org_units_billing_and_members.py` | Created (`47` lines) | Reversible Alembic migration (`upgrade` / `downgrade`) adding `billing_enabled`, `lead_user_id`, and `member_user_ids_jsonb` to `org_units`. |
| `packages/orcia-core/src/orcia_core/permissions/org_hierarchy.py` | Created (`289` lines) | Pure domain invariants (`0` SQL/framework imports): slug/member normalization, UUIDv7, multi-level cycle detection, `BU`/`TEAM` validation, non-empty deletion guard, and DFS/topological sort. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units.py` | Created (`362` lines) | Async PostgreSQL 18 persistence without `N+1` (`LEFT JOIN` on `workspaces`) + atomic `platform_setup_state_v1` sync. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py` & `sql_platform_setup_store.py` | Modified | Multi-level topological sort `BU → Sous-BU → TEAM` and bidirectional reconciliation of `billing_enabled`, `lead_user_id`, `member_user_ids_jsonb`. |
| `packages/orcia-core/src/orcia_core/permissions/{models,evaluator,errors,__init__}.py` | Modified | `OrgUnitNode` enrichment, `MatrixPermissionEvaluator` in-memory CRUD, typed `ERR_ORG_UNIT_*` errors. |
| `apps/api/src/orcia_api/routers/org_units.py` & `schemas/auth_and_org.py` & `errors/registry.py` | Created (`396` lines) / Modified | `GET/POST/PATCH/DELETE /api/v1/org-units` endpoints, RBAC / `READ_ONLY_OBSERVER` (`403`) guards, and RFC 9457 mapping (`409` / `422` `fr`/`en`). |
| `packages/api-client/openapi.json` & `src/generated/*` & `src/domains/{authAndShell,catalogAndPermissions}.ts` | Generated / Modified | Regenerated OpenAPI 3.1 SDK (`0-diff`) exposing `listOrgUnits`, `createOrgUnit`, `updateOrgUnit`, `deleteOrgUnit`. |
| `apps/web/src/features/admin/organization/{orgTreeHelpers.ts,orgUnitsApiBridge.ts,CreateOrgUnitModal.tsx,EditOrgUnitModal.tsx,ManageOrgUnitMembersModal.tsx,ConfirmDeleteOrgUnitModal.tsx}` | Created (`6` files, `138`–`243` lines) | Indented DFS tree construction, `@orcia/api-client` bridge + RFC 9457 extraction, and 4 RGAA modals with full anti-LastPass attributes. |
| `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` (`399` lines) & `SettingsOrganizationUnitRow.tsx` (`218` lines) & `settings.tsx` | Modified | `BU / Équipe / Espace` educational callout + `/workspaces` CTA, multi-level indented tree, personal controls purge, and full wiring of the 4 modals + `F5`. |
| `tests/unit/test_story_17_2_org_hierarchy.py` (`386` lines), `tests/integration/api/test_story_17_2_org_units_hierarchy_postgres18.py` (`290` lines), `apps/web/src/__tests__/story-17-2-org-hierarchy-and-modals.test.tsx` (`382` lines) | Created | Python unit coverage, `testcontainers` PostgreSQL 18 vertical integration (with `upgrade` $\rightarrow$ `downgrade` $\rightarrow$ `upgrade`), and Vitest UI + `F5` survival tests. |

### 3.2 Validation of the 5 `AD-17` Test Layers & Anti-Regression Gates

1. **Static Analysis, Hexagonal Purity & `AD-19` Boundaries**:
   - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **`0` errors across `666` files**.
   - `.venv/bin/lint-imports`: **`5/5` contracts kept (`0` cycles, `0` forbidden imports across `306` modules)**.
   - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **`Success: no issues found in 271 source files`**.
   - `tests/unit/test_permissions_and_auth.py::test_hexagonal_purity_permissions_package` & `tests/unit/test_codebase_architectural_anti_patterns_audit.py`: **`100%` PASS (`0` `sqlalchemy`/`fastapi` imports in `orcia_core.permissions`)**.
2. **Layer 1 & Layer 2 (`AD-17`) — Unit Tests & HTTP $\rightarrow$ PostgreSQL 18 Vertical Integration (`testcontainers`)**:
   - `test_story_17_2_org_hierarchy.py` + `test_story_17_2_org_units_hierarchy_postgres18.py`: **PASS (`100%`)**, verifying against a real `pgvector/pgvector:pg18` container Alembic `20261111_1702` reversibility, the 3-level `BU → Sous-BU → TEAM` tree, direct SQL `SELECT` queries (`billing_enabled`, `lead_user_id`, `member_user_ids_jsonb`), `422` rejections (`ERR_ORG_UNIT_INVALID_PARENT_KIND`, `ERR_ORG_UNIT_HIERARCHY_CYCLE`), `409` rejections (`ERR_ORG_UNIT_DUPLICATE_SLUG`, `ERR_ORG_UNIT_NOT_EMPTY`), and `403` rejections (`ERR_OBSERVER_MODE_READ_ONLY`, `ERR_SCOPE_ACCESS_DENIED`).
   - **Measured coverage** (`--cov-fail-under=90`): **`94.76%`** overall (`org_hierarchy.py`: **`97%`**, `sql_org_units.py`: **`96%`**, `org_units.py`: **`91%`**).
3. **Layer 3 (`AD-17`) — `0-diff` OpenAPI 3.1 Contract & Schemathesis Fuzzing**:
   - `.venv/bin/python scripts/export_openapi.py`: **`0-diff`**.
   - `.venv/bin/pytest tests/contract/test_openapi_contract.py`: **`2/2` PASS**.
4. **Layer 4 (`AD-17`) — TypeScript Frontend, `@orcia/ui` Design System, Feature-Slice Isolation & `F5` Survival**:
   - `pnpm turbo run lint typecheck test`: **`9/9` Turbo tasks green, `11/11` Vitest files (`60/60` tests PASS)** including `story-17-2-org-hierarchy-and-modals.test.tsx`, `i18n-and-shell.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, and `design-system-look-and-feel-isolation.test.tsx`.
5. **Capability Registry, `/showcase` Sync & Spine Lint**:
   - `CAP-067` updated in `docs/product/capabilities.yaml`, `sprint-status.yaml` flipped to `done` for `17-2` (`ready-for-dev` for `17-3`), `pnpm site:sync && pnpm site:check` and `lint_spine.py` validated with **`0` issues**.
