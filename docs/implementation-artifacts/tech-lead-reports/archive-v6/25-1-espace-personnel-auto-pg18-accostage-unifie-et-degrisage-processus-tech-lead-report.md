# Story 25.1 — Automatic Personal Workspace Provisioning (`PRIVATE_USER` PG18), Unified Accostage Guide & `Mes Processus` Unblocking

- **Date:** 2026-11-20
- **Story / Sprint Key:** `25-1-espace-personnel-auto-pg18-accostage-unifie-et-degrisage-processus` (`Epic 25`)
- **Capability(ies):** `CAP-004`, `CAP-005`, `CAP-061`, `CAP-067`, `CAP-020` — classification: `feature`
- **Author / Context:** Story 25.1 implementation (`FR-21`, `FR-28`, `FR-32`, `AD-6`, `AD-14`, `AD-16` amended Epic 25, `AD-19`, `AD-21`, `DESIGN.md`). Automatically and idempotently provision an isolated private personal workspace in PostgreSQL 18 for every user (without breaking Day 0 ground truth `0` users / `0` workspaces after `pnpm db:reset`), unify the 6-milestone Accostage Guide (`4. Premier Espace d'équipe`, non-collapsible while `< 6/6`, green checkmarks & vertically aligned arrows), and un-grey `Mes Processus` as soon as `1` active AI model exists thanks to the Personal Workspace.
- **Associated Commits:** *(implementation in progress — uncommitted prior to QA validation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Missing automatic Personal Workspace & potential cross-admin leakage:**
   - After initializing the 1st `PLATFORM_ADMIN` or creating an IAM user, no private personal workspace was created in PG18. Users first had to create a team and a shared workspace before being able to run `Mes Processus`.
   - Furthermore, previously created `PRIVATE_USER` workspaces lacked strict owner isolation in `MatrixPermissionEvaluator` and in `reconcile_workspaces_on_load` (global `platform_settings`), and `sql_platform_setup_relational_sync.py` automatically attached all `PLATFORM_ADMIN`s or risked purging workspaces missing from the global snapshot.
2. **Duplicate rendering and visual instability of the Accostage Guide (`ProgressiveDay0AccostageBanner.tsx`, 400 L):**
   - The component rendered redundant sub-blocks (`Step 1: Platform Administrator Account`, `Step 2: Connect AI Models`, `Step 3: 6-step setup path`) in addition to the milestone list, allowed collapsing (`Réduire`) while accostage was `< 6/6`, hardcoded `Réduire` / `Déplier le guide` labels, and used `justify-between` alignment pushing the checkmark/arrow away from the text without semantic green coloring.
   - Milestone 4 carried the ambiguous label `4. Premier Espace` and counted all `workspaces` (which would have falsely marked milestone 4 as complete upon automatic Personal Workspace creation).
3. **Unjustified blocking of `Mes Processus` (Bug 9):**
   - `CockpitOrientationCards` did not receive `disabledMenuKeys`, remaining visually active even at `0` AI models while the sidebar greyed it out; conversely, as soon as `1` active AI model exists, `Mes Processus` must activate both in the sidebar and in Cockpit cards thanks to the Personal Workspace.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`):**
  - `MatrixPermissionEvaluator.resolve_workspace_access` (`packages/orcia-core/src/orcia_core/permissions/evaluator.py`): risk `CRITICAL` (`211` upstream impacted symbols, `196` processes, `20` modules) — direct callers in `org_and_workspaces.py`, `_finops_scope_guards.py`, `_auth_session_routes.py`, `permission_broker.py`. The `personal_owner_user_id` guard rule at the top of `resolve_workspace_access` is backward-compatible for all shared workspaces (`personal_owner_user_id is None`).
  - `CockpitOrientationCards` (`packages/ui/src/primitives/CockpitOrientationCards.tsx`): risk `CRITICAL` (`209` indirect symbols via the `@orcia/ui` barrel, `1` direct caller `StreamlinedCockpitView`). Added optional prop `disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>` without breaking existing calls.
  - Complementary reference searches (`create_first_platform_admin_on_postgres18`, `create_iam_account_on_postgres18`, `get_accostage_pg18_counts`, `ProgressiveDay0AccostageBanner`, `buildShellDisabledMenuKeys`): targeted callers in `bootstrap_accostage.py`, `_iam_accounts_routes_helpers.py`, `org_unit_invitations.py`, `shellBreadcrumbAndScope.ts`, `cockpit/index.tsx`.
- **Exploration & Key Figures (Database & Constraints):**
  - Constraint `workspaces.visibility_mode CHECK (visibility_mode IN ('STANDARD', 'CONFIDENTIAL_RESTRICTED'))` in `0002_story_1_2_auth_org_workspaces_permissions.py:83-85`: using `'CONFIDENTIAL_RESTRICTED'` in the SQL column + `settings_jsonb.ui_visibility_mode = 'PRIVATE_USER'` + `settings_jsonb.personal_owner_user_id` avoids any destructive migration.
  - FK constraint `workspace_memberships.user_id REFERENCES users(id) ON DELETE CASCADE`: membership insertion for an IAM user created via `/settings/iam/accounts` or `/org-units/invite-user` must happen as soon as the `users` row exists (in `upsert_human_user_credentials_on_postgres18` and during `create_iam_account_on_postgres18` if `users` already exists, then on login / `GET /workspaces`).
  - `sql_platform_setup_reconcilers.py` & `sql_platform_setup_relational_sync.py`: identified as potential leak/purge points if the global `platform_settings` snapshot reconciled or purged personal workspaces — explicitly protected in the plan.
- **Refactoring Opportunities & Size Control:**
  - `sql_personal_workspace.py` (`< 180` L): single transactional SQL building block reused by `sql_first_user_guard.py`, `sql_iam_accounts.py`, `sql_local_auth.py`, and `_personal_workspace_sync.py`.
  - Split of `sql_iam_accounts.py` (`378` L $\rightarrow$ `< 300` L) by extracting directory/deletion operations to `sql_iam_account_mutations.py` (`< 160` L) with transparent re-export.
  - Overhaul of `ProgressiveDay0AccostageBanner.tsx` (`400` L $\rightarrow$ `< 220` L) by removing the 3 redundant sub-blocks.
  - No additional `Story N.Ma` ticket required: both size overruns are resolved directly within `Story 25.1`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- **No new Alembic migration required:** the existing relational model (`workspaces.visibility_mode = 'CONFIDENTIAL_RESTRICTED'`, `workspaces.settings_jsonb`, `workspace_memberships`, `chk_workspace_memberships_role` constraint widened in `20261117_2001`) fully supports isolation and `PRIVATE_USER` / `is_personal_workspace` / `personal_owner_user_id` metadata.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_personal_workspace.py` (**Created**, `< 180` L):
  - Exposes `ensure_personal_workspace_on_postgres18(conn, *, user_id: str, display_name: str, locale: str = "fr") -> str`.
  - Deterministic slug `f"personal-{user_id}"`, `owner_org_unit_id = ensure_root_org_unit(conn)`.
  - `visibility_mode = 'CONFIDENTIAL_RESTRICTED'` + `settings_jsonb` merged with `{"ui_visibility_mode": "PRIVATE_USER", "is_personal_workspace": True, "personal_owner_user_id": str(user_id), "lifecycle_phase": "BUILD"}`.
  - Upsert `ON CONFLICT (slug) DO UPDATE SET settings_jsonb = workspaces.settings_jsonb || EXCLUDED.settings_jsonb RETURNING id` with `UUIDv7`.
  - Idempotent insertion into `workspace_memberships` (`WHERE NOT EXISTS (...)`) **exclusively** for `user_id` (`role` validated against `chk_workspace_memberships_role`, `access_mode = 'CONTRIBUTOR_ACTION_REQUIRED'`), never adding other `PLATFORM_ADMIN`s.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_first_user_guard.py`, `sql_iam_accounts.py` (`< 300` L after extraction to `sql_iam_account_mutations.py`), `sql_local_auth.py`:
  - Transactional call to `ensure_personal_workspace_on_postgres18` upon 1st admin creation, human credentials (`users`) upsert, and IAM creation if the `users` row exists. Never called when `0` users exist (`pnpm db:reset`).
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_reconcilers.py` & `sql_platform_setup_relational_sync.py`:
  - Exclude personal workspaces (`is_personal_workspace` / `personal_owner_user_id`) from global JSONB reconciliation and `_purge_removed_workspaces` to prevent cross-user leaks or accidental deletion.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_accostage_counts.py` & `progressive_accostage.py`:
  - Count only shared workspaces for `workspaces_count` (`COALESCE(settings_jsonb->>'ui_visibility_mode', 'STANDARD') <> 'PRIVATE_USER'`).
  - Rename milestone 4 to `"4. Premier Espace d'équipe"` (FR) / `"4. First Team Space"` (EN).
- `packages/orcia-core/src/orcia_core/permissions/models.py` & `evaluator.py`:
  - Add `personal_owner_user_id: str | None = None` and `ui_visibility_mode: str | None = None` on `WorkspaceEntity`.
  - In `MatrixPermissionEvaluator.resolve_workspace_access`, if `workspace.personal_owner_user_id is not None`, deny (`None`) for any `user.id != personal_owner_user_id` (even `PLATFORM_ADMIN` or shared `root_org_unit_id`).

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/auth_and_org.py`:
  - Widen `WorkspaceSummaryItem.visibility_mode` to `Literal["STANDARD", "CONFIDENTIAL_RESTRICTED", "PRIVATE_USER"]` and add `is_personal: bool = False`.
- `apps/api/src/orcia_api/routers/_personal_workspace_sync.py` (**Created**) & hooks in `_auth_pg_helpers.py`, `_auth_2fa_helpers.py`, `_auth_oidc_helpers.py`, `auth.py`, `_auth_session_routes.py`, `org_unit_invitations.py`, `org_and_workspaces.py`:
  - Idempotently rehydrate the personal workspace in PG18 upon authentication / refresh / `/me` / `GET /api/v1/workspaces` (if the user has an active row in `users`).
- `apps/api/src/orcia_api/routers/_finops_scope_guards.py` & `_auth_pg_helpers.py`:
  - Read `settings_jsonb` in `sync_evaluator_topology_from_pg` to hydrate `ui_visibility_mode` and `personal_owner_user_id`.
  - Expose `visibility_mode = "PRIVATE_USER"` and `is_personal = True` in `serialize_workspace_summary`.
- `packages/api-client/`:
  - Regenerate OpenAPI SDK via `.venv/bin/python scripts/export_openapi.py` (`0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `apps/web/src/components/platformSetupHydration.ts` & `platformSetupAccostage.ts`:
  - Hydrate `workspaces` from `GET /api/v1/workspaces` (`client.listWorkspaces()`), exclude personal workspaces (`slug.startsWith("personal-")`) from the global `PUT /platform-setup-state` snapshot, exclude `visibilityMode === "PRIVATE_USER"` from milestone 4 calculation, and rename milestone 4 to `4. Premier Espace d'équipe` / `4. First Team Space`.
- `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` (`< 240` L) & `apps/web/src/i18n/locales/shell_and_search_labels.ts`:
  - Remove `Step 1 / Step 2 / Step 3` sub-blocks to display only a single unified list of visible milestones (`1..6`).
  - Progress pill via `labels` (`{completed} / {total} complétées` in FR, `{completed} of {total} completed` in EN).
  - Lock expanded (`isCompact = false`, total absence of `accostage-compact-toggle-btn`) while `completedCount < totalCount`, and use `i18n` keys when `completedCount === totalCount`.
  - Completed milestones in green tokens `bg-[var(--color-gate-pass-bg)] border-[var(--color-gate-pass)] text-[var(--color-gate-pass)]` with aligned grid `grid grid-cols-[minmax(220px,280px)_24px_1fr] items-center gap-3`.
- `apps/web/src/components/shellScopeOptions.ts`, `shellBreadcrumbAndScope.ts`, `shellNavigationContext.ts`, `ShellContainer.tsx`, `apps/web/src/features/cockpit/index.tsx`, `packages/ui/src/primitives/StreamlinedCockpitView.tsx`, `packages/ui/src/primitives/CockpitOrientationCards.tsx`:
  - Propagate `disabledMenuKeys` (with `effectiveHasWorkspaces = workspaces.length > 0 || Boolean(hasWorkspaces)`) down to `CockpitOrientationCards` to disable/grey out identically to the sidebar at `0` AI models and un-grey `Mes Processus` as soon as `1` active AI model + Personal Workspace exist.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — handled by the independent QA subagent)
- **Layers 1a & 1b (Python & Vitest Unit):** tests for `ensure_personal_workspace_on_postgres18`, `MatrixPermissionEvaluator` isolation on `personal_owner_user_id`, `PRIVATE_USER` filtering on `sql_accostage_counts` & `platformSetupAccostage`, unified `ProgressiveDay0AccostageBanner` rendering, `disabledMenuKeys` propagation to `CockpitOrientationCards`.
- **Layer 2 (PG18 Integration):** verify `0` workspaces after `db:reset`, automatic creation on 1st admin / IAM / login, strict cross-admin isolation (`User A` vs `Admin B`), `GET /api/v1/workspaces` returning `PRIVATE_USER` + `is_personal: true`.
- **Layer 3 (OpenAPI `0-diff` & `lint-imports`):** `export_openapi.py --check` and `AD-19` hexagonal boundaries validation.
- **Security Layer:** zero leakage of personal workspace to another `PLATFORM_ADMIN` (even via `/workspaces`, `/platform-setup-state`, or FinOps).
- **Layer 5 (Playwright E2E):** Day 0 -> 1st AI model -> un-greying `Mes Processus` flow, `4. Premier Espace d'équipe` milestone, non-collapsible lock `< 6/6`, and vertical alignment of green checkmarks.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Size (`wc -l`) | Summary Description |
| :--- | :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_personal_workspace.py` | Created | `128` L | Idempotent SQL provisioning of the Personal Workspace (`PRIVATE_USER` / `CONFIDENTIAL_RESTRICTED`, `personal_owner_user_id`), fallback team attachment, and exclusion from team counts. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_iam_account_sync_delete.py` | Created (DRY Split) | — | Extracted IAM sync/delete SQL operations to keep `sql_iam_accounts.py` under `300` L (`294` L). |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_accostage_counts.py` | Modified | `81` L | Excluded personal workspaces (`PRIVATE_USER`) from `4. Premier Espace d'équipe` count. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_first_user_guard.py` & `sql_local_auth.py` & `sql_iam_accounts.py` | Modified | `142` L / — / — | Idempotent call to `ensure_personal_workspace_on_postgres18` on 1st Admin, local accounts, and IAM creation. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_reconcilers.py` & `sql_platform_setup_relational_sync.py` | Modified | `249` L / `408` L | Preserved personal workspaces during `PUT /platform-setup-state` reconciliation (`NOT is_personal`). |
| `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py` & `__init__.py` | Modified | `448` L / — | Milestone label `4. Premier Espace d'équipe` / `4. First Team Space` and filtering to team workspaces only. |
| `packages/orcia-core/src/orcia_core/permissions/models.py` & `evaluator.py` | Modified | `229` L / `384` L | `personal_owner_user_id` & `ui_visibility_mode` fields on `WorkspaceEntity`, `replace_workspaces` method, and strict owner lock in `MatrixPermissionEvaluator` (including between two `PLATFORM_ADMIN`s). |
| `apps/api/src/orcia_api/routers/_personal_workspace_sync.py` | Created | `154` L | FastAPI helper for idempotent PG18 rehydration of the Personal Workspace across session/auth/workspaces. |
| `apps/api/src/orcia_api/routers/_auth_pg_helpers.py`, `_auth_2fa_helpers.py`, `_auth_oidc_helpers.py`, `_auth_session_routes.py`, `auth.py`, `org_unit_invitations.py` | Modified | `365` L (`_auth_pg_helpers.py`) | Wired PG18 Personal Workspace sync and exposed `is_personal` / `visibility_mode: PRIVATE_USER` in `serialize_workspace_summary`. |
| `apps/api/src/orcia_api/routers/_finops_scope_guards.py` & `org_and_workspaces.py` & `schemas/auth_and_org.py` | Modified | `338` L / `278` L | Synchronized real PG18 topology in `MatrixPermissionEvaluator` (`replace_workspaces`), deterministic ordering of team workspaces before personal ones, `WorkspaceSummaryItem` contract (`PRIVATE_USER`, `is_personal`). |
| `packages/api-client/openapi.json` & `src/generated/schema.ts` | Regenerated | — | OpenAPI 3.1 regeneration (`0-diff` verified by `export_openapi.py --check`). |
| `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` | Modified (Split/Slimmed) | `244` L | Unified 6-milestone list without `Step 1..3` sub-blocks, vertical grid alignment `✓`/`→`, `--color-gate-pass` green tokens, `accostage-compact-toggle-btn` lock when `< 6/6`, restored `welcome-setup-admin-identity-name` (`UX23-07`). |
| `packages/ui/src/primitives/CockpitOrientationCards.tsx` & `StreamlinedCockpitView.tsx` | Modified | `205` L / — | Accepted `disabledMenuKeys` to disable/grey out Cockpit cards identically to the sidebar menu. |
| `apps/web/src/components/platformSetupHydration.ts`, `platformSetupAccostage.ts`, `ShellContainer.tsx`, `shellScopeOptions.ts`, `shellNavigationContext.ts`, `i18n/locales/shell_and_search_labels.ts` | Modified | `360` L / `217` L | Hydrated `workspaces` via `client.listWorkspaces()`, excluded `PRIVATE_USER` from milestone 4, `effectiveHasWorkspaces` to un-grey `Mes Processus` from `1` active AI model + Personal Workspace, i18n keys `{completed} / {total} complétées` / `{completed} of {total} completed`. |
| `apps/web/src/features/cockpit/index.tsx` & `useCockpitGovernanceController.ts` | Modified | `315` L / `207` L | Forwarded `disabledMenuKeys` to Cockpit and deterministic fallback `governanceWorkspaceId` to `availableWorkspaces[0]` in global scope. |
| `apps/web/src/routes/useOrgUnitsBlockActions.ts` | Modified (QA Fix) | `328` L | Replaced `void hydrateSession({ force: true })` with `await hydrateSession({ force: true })` before closing modals to eliminate concurrent refresh-cookie rotation during immediate navigation (`createBuAndTeamViaUi` → `/spaces`). |
| `tests/unit/test_story_25_1_personal_workspace_and_accostage.py`, `test_epic_9_story_9_2_accostage_and_first_user.py`, `tests/integration/api/test_story_25_1_personal_workspace_postgres18.py`, `tests/security/test_story_25_1_personal_workspace_isolation.py` | Created / Modified | — | Python Layer 1a, 2 (real `create_app()` PG18+Redis without `dependency_overrides`), and Security suites. |
| `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx`, `apps/web/src/__tests__/story-25-1-personal-workspace-accostage-and-processes.test.tsx`, `day0-modal-and-settings-auth-token-wiring.test.tsx`, `direction-c-shell-mobile-companion-and-dynamic-help.test.tsx`, `i18n-and-shell.test.tsx`, `shell-desktop-viewport-scroll-lock-audit.test.tsx`, `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts`, `03-human-led-anchor-and-arbitration.spec.ts` | Created / Modified | — | Vitest (`@orcia/ui` + `@orcia/web` under `<RouterProvider>`) and Playwright E2E (`desktop-cockpit`) suites. |

### 3.2 Metrics, Figures & Quality
- **Story 25.1 Targeted Coverage (`pytest --cov-... --cov-fail-under=90`, 46 unit, security, and PG18 integration tests):** **`92.41%`** (`819` statements / `222` branches, including `100%` on `sql_personal_workspace.py`, `sql_accostage_counts.py`, and `permissions/models.py`, `99%` on `progressive_accostage.py`, `97%` on `sql_platform_setup_relational_sync.py`, `96%` on `sql_first_user_guard.py`, `90%` on `permissions/evaluator.py`).
- **Global Python Suite (`tests/unit tests/security tests/evals`):** **`1036 passed`** (`0` failed, `0` skipped).
- **Real PG18 Integration (`tests/integration/api/test_story_25_1_personal_workspace_postgres18.py`):** **`1 passed`** (`21.22s`, real `create_app()` + `lifespan` on `pgvector/pgvector:pg18` + `redis:7.4.2-alpine`, `0` overrides).
- **JS/TS Suite (`pnpm turbo run lint typecheck test`):** **`9 successful, 9 total`** (`@orcia/api-client`: `20/20`, `@orcia/ui`: `136/136` across `34` files, `@orcia/web`: `244/244` across `62` files, ESLint + `tsc --noEmit` with `0` errors).
- **Static Quality & Architecture:**
  - `.venv/bin/ruff check . && .venv/bin/ruff format --check .`: `All checks passed!`, `1326 files already formatted` (`0` warnings).
  - `.venv/bin/mypy --strict` (`orcia_kernel`, `orcia_core`, `orcia_api`, `orcia_worker`): `Success: no issues found in 534 source files`.
  - `.venv/bin/lint-imports`: `Contracts: 5 kept, 0 broken` (`620` files, `4481` dependencies).
  - `.venv/bin/python scripts/export_openapi.py --check`: exit `0` (`0-diff`).
  - `lint_spine.py`: `ok: true, total_findings: 0`.
  - `gitnexus_detect_changes({repo: "/home/romain/Documents/Projects/ORCIA", scope: "all"})`: `changed_count: 12`, `changed_files: 42`, `affected_count: 1491`, `risk_level: "critical"` (consistent with the cross-cutting auth/bootstrap/permissions/shell scope).

### 3.3 Full-Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guards)
- **Layer 1a — Python Unit (`pytest`):** `test_story_25_1_personal_workspace_and_accostage.py` (`5/5`) + `test_epic_9_story_9_2_accostage_and_first_user.py` validate PG18 idempotence, `MatrixPermissionEvaluator` owner lock even between `PLATFORM_ADMIN`s, `PRIVATE_USER` exclusion from `4. Premier Espace d'équipe`, and reconciliation without wiping personal workspaces.
- **Layer 1b — Frontend Components (`Vitest` without `isJsdom`):** `four-zone-shell-and-cockpit.test.tsx` and `story-25-1-personal-workspace-accostage-and-processes.test.tsx` (under real `<RouterProvider>`) validate absence of `Step 1..3` sub-blocks, the 6 unified milestones including `4. Premier Espace d'équipe`, FR/EN badges, `accostage-compact-toggle-btn` lock below `6/6`, `--color-gate-pass` classes, preservation of `UX23-07`, and synchronized greying/un-greying of `Mes Processus` in the sidebar and Cockpit.
- **Layer 2 — Vertical Integration `HTTP ➔ PostgreSQL 18`:** `test_story_25_1_personal_workspace_postgres18.py` starts real `create_app()` + `lifespan` and proves: `0` workspaces at Day 0 (`SELECT`), automatic creation of an isolated personal workspace upon initialization of the 1st Admin then the 2nd user, accostage at `1/6` (`first-workspace = False`), transition to `2/6` after 1st AI model, then `first-workspace = True` only after creating a team workspace.
- **Layer 3 — Contracts & Boundaries:** `export_openapi.py --check` (`0-diff`), `lint-imports` (`5/5`), `lint_spine.py` (`0 findings`).
- **Security Layer (`tests/security/test_story_25_1_personal_workspace_isolation.py`):** proves Alice (`PLATFORM_ADMIN`), Bob (`PLATFORM_ADMIN`), and Claire (`SECOPS`) with real Bearer JWTs never see each other's personal workspaces in `/api/v1/workspaces` and receive `HTTP 403` on `/mutations/check` and `/assistant/workspaces/{id}/overview`.
- **Layer 5 — Playwright E2E (`desktop-cockpit`):** grouped run of the 5 specs `shell.spec.ts`, `00-stack-smoke.spec.ts`, `01-day0-boot-and-f5-persistence.spec.ts`, `03-human-led-anchor-and-arbitration.spec.ts`, and `07-spaces-org-and-workspace-persistence.spec.ts` $\rightarrow$ **`12 passed (2.4m)`**, `0 failed`, `0 skipped` (with real Day 0 Admin creation, PG18 `personal-` verification, `1/6` $\rightarrow$ `2/6` banner and `Mes Processus` un-greying after AI model setup, `F5` survival, and `BU -> Équipe -> Espace` flow without session cookie loss).
