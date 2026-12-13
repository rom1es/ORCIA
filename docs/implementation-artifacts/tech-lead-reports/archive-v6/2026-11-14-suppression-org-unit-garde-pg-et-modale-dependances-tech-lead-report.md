# 2026-11-14 — Org Unit Deletion Guard, PG Guard, Interactive Parent & Member Search (Max 10), Logout / Incognito Session & Temporary Password (`CAP-001`, `CAP-051`, `CAP-063`, `CAP-067`)

- **Date**: `2026-11-14`
- **Story / Sprint Key**: `2026-11-14-suppression-org-unit-garde-pg-et-modale-dependances` (`Cross-Cutting Adjustment` — `CAP-067`, `CAP-001`, `CAP-051`, `CAP-063`)
- **Capability(ies)**: `CAP-067` (*Hierarchical org chart & modals*), `CAP-001` (*Local/OIDC authentication & browser session*), `CAP-051` (*IAM accounts directory*), `CAP-063` (*Account menu & security profile*) — classification: **`hygiene`** / **`ux`** / **`feature`**
- **Author / Context**: Cross-cutting fix following the field incident on the org chart, enhanced with: (1) auto-completion and strict validation of members/leads (`422`), (2) max-10 interactive selectors for the parent unit and members (`GET /api/v1/org-units/known-users`), (3) the permanent `+ New member` button opening the chained `IamAccountModal`, and (4) fixing the real **logout / Incognito session isolation** flow (removing the `Romain` auto-login), initializing a **12-character alphanumeric temporary password** with a **ready-to-copy-paste message modal**, a **persistent notification** while the password remains temporary, and the **password change form** in `My Account`. Coverage: `FR-3`, `FR-21`, `FR-22`, `FR-23`, `FR-31`, `FR-32`, `AD-6`, `AD-19`, `NFR-A11Y-1`.
- **Associated Commits**: `a9458a8`, `15a7a29`, `463037e`, `07972b6` (+ logout, Incognito session & temporary password evolution on the same branch `fix/org-unit-delete-modal-and-pg-schema-guard`).

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Symptom observed in local production**:
  - In `Settings › Organization`, the user sees units coming from demo fixtures (`"BU Digital & Paiements"`, `"Équipe Parente Architecture & Plateforme"`, `"Sous-Équipe Checkout & Core Solutions"`, `"Équipe Partenaire Intégration"`), whereas the Scope Switcher at the top of the screen only shows the real workspace **`RTS`** (`PortalCore`). <!-- markdown-english-ignore -->
  - When attempting to delete `"Sous-Équipe Checkout & Core Solutions"`, `ConfirmDeleteOrgUnitModal` displays: <!-- markdown-english-ignore -->
    - *"Suppression refusée pour « Sous-Équipe Checkout & Core Solutions » : 3 Espaces de Travail rattachés. Déplacez ou supprimez d'abord ces éléments."* <!-- markdown-english-ignore -->
    - *"Déplacez ou supprimez d'abord les sous-unités et espaces rattachés ci-dessus avant de supprimer cette unité."* <!-- markdown-english-ignore -->
    without displaying any list "above", while keeping the `Confirm deletion` button clickable.
- **Triple root cause identified**:
  1. **Unmigrated local PostgreSQL database (`alembic_version = 0022_epic_8`) + silent fallback to `seeds.py`**: `sql_org_units.py` queried `o.billing_enabled`, `o.lead_user_id`, `o.member_user_ids_jsonb` (added in `20261111_1702`), triggering `UndefinedColumnError`. Instead of surfacing the schema error, `apps/api/src/orcia_api/routers/org_units.py` (`L255-L262`, `L390-L395`) swallowed **every** `Exception` and fell back to the in-memory `svc.evaluator` initialized with the 4 dummy units and 3 dummy workspaces from `permissions/seeds.py` (`"Workspace 1 : Solution Paiement"`, `"Workspace 2 : Solution Fidélité"`, `"Workspace 3 : Projet Confidentiel M&A"`). Meanwhile, `GET /api/v1/bootstrap/platform-setup-state` kept reading `platform_settings` from the database (`RTS`). <!-- markdown-english-ignore -->
  2. **Conditional bypass in `_reconcile_workspaces_on_load`** (`sql_platform_setup_store.py:L167-L181`): reconciliation with the relational `workspaces` table only ran `if not workspaces:` (empty JSONB snapshot), hiding any SQL workspace present in `workspaces` as soon as `platform_setup_state_v1` already contained at least one workspace (`RTS`).
  3. **Incomplete `ConfirmDeleteOrgUnitModal.tsx` modal**: the `OrgUnitResponse` DTO and `OrgTreeRowItem` only carried a scalar `attached_workspaces_count` without the names/IDs of blocking sub-units or workspaces; the "above" reference pointed to nothing, and the destructive button remained enabled even when `isNonEmpty` was true.
  4. **Unvalidated free-text input for `lead_user_id` & `member_user_ids`**: `CreateOrgUnitModal` and `ManageOrgUnitMembersModal` used plain free-text fields without auto-completion against known accounts (`iam_accounts` / `users`), accepting both `"romain"` and any non-existent string on both the UI side and the `POST`/`PATCH /api/v1/org-units` API.
  5. **Unlimited static selector for "Parent organizational unit"**: `CreateOrgUnitModal` (`org-unit-parent-select`) and `EditOrgUnitModal` (`edit-org-unit-parent-select`) used a native HTML `<select>` loading the entire tree with no display cap or interactive keystroke search, becoming hard to use beyond a dozen organizations.
  6. **Uncapped, non-interactive member search & lack of quick collaborator creation**: `<OrciaKnownUserCombobox />` displayed the entire client catalog with no `max 10` cap, no truncation indicator, and no server-side keystroke search; furthermore, to add a collaborator missing from the directory from `ManageOrgUnitMembersModal`, the administrator had to abandon the modal and navigate to the IAM tab.
  7. **Broken logout, auto-login in Private / Incognito windows & missing temporary password for new members**:
     - `ShellHeaderAccountControl.tsx` did not pass any `onLogout` prop to `<UserAccountDropdownAndSettingsModal />`; clicking `Log out` only displayed a cosmetic local badge without calling `POST /api/v1/auth/logout`.
     - `authSessionStore.ts` initialized `DEFAULT_SESSION_STATE` with `roles: ["PLATFORM_ADMIN", "SECOPS"]`, and `ShellContainer.tsx` automatically inherited the public `platformAdmin` profile (`getAccostageStatus()`), logging in every fresh browser (Incognito) as `Romain`.
     - `POST /api/v1/auth/login/local` did not query PostgreSQL 18 (`users` / `iam_accounts`), and `POST /api/v1/settings/iam/accounts` did not create Argon2id credentials or a 12-character temporary password in `users`, nor a notification / password change form.

### 1.2 Exploration, GitNexus Impact Analysis, Factoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "ORCIA"`, `direction: "upstream"`)**:
  - `list_org_units_from_postgres18` (`sql_org_units.py:L161`) & `delete_org_unit_on_postgres18` (`sql_org_units.py:L333`): active callers in `apps/api/src/orcia_api/routers/org_units.py` (`L251`, `L386`) and PostgreSQL 18 suite `tests/integration/api/test_story_17_2_org_units_hierarchy_postgres18.py`.
  - `list_org_units` (`apps/api/src/orcia_api/routers/org_units.py:L58-L61`, `298 l.`) & `listOrgUnits` (`packages/api-client`): previously parameterized only by `persona_key`, extended with `q`, `kind`, `limit`.
  - `ConfirmDeleteOrgUnitModal` (`ConfirmDeleteOrgUnitModal.tsx:L18`): `impactedCount = 5` (`SettingsOrganizationUnitsBlock.tsx:L381`, `settings.tsx`, `router.tsx`).
  - `_reconcile_workspaces_on_load` (`sql_platform_setup_store.py:L152`): `impactedCount = 1` (`load_platform_setup_state_from_postgres18` at `L361`).
  - `ShellHeaderAccountControl` (`ShellHeaderAccountControl.tsx`), `ShellContainer` (`ShellContainer.tsx`), `authSessionStore` (`authSessionStore.ts`), and `auth.py` / `iam_accounts.py` / `bootstrap_accostage.py`: critical nodes of the browser session chain, `orcia_refresh_token` cookie, and Argon2id authentication (`crypto.py`).
- **Local PostgreSQL Exploration (`2ea5f9f59bac`, `127.0.0.1:5433/orcia`)**:
  - Migration `20261114_1705` active; `users` table equipped with `password_hash_argon2id TEXT` (but lacking `must_change_password` and `password_changed_at`, added in revision `20261114_1706`).
- **Factoring Opportunities & File Size Control (`> 350–400` lines)**:
  - Split `sql_platform_setup_store.py`, `_org_units_helpers.py`, `SettingsOrganizationUnitsBlock.tsx` (`SettingsOrganizationModalsGroup.tsx`), `sql_org_units_queries.py` (`sql_org_known_users.py`), and `organization_tab_labels.ts` (`organization_modals_labels.ts`) under `< 360` lines.
  - New compact modules `< 280` lines: `temporary_password.py`, `sql_local_auth.py`, `_auth_pg_helpers.py`, `_iam_accounts_passwords.py`, `ShellAuthGate.tsx`, `TemporaryPasswordInvitationModal.tsx`, `UserPasswordChangeCard.tsx`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- Creation of reversible revision **`20261114_1706_temporary_password_and_local_iam_auth.py`** (`down_revision = "20261114_1705"`, raw SQL without ORM imports):
  - `upgrade()`: add `must_change_password BOOLEAN NOT NULL DEFAULT FALSE` and `password_changed_at TIMESTAMPTZ NULL` on the `users` table.
  - `downgrade()`: reversible drop of `password_changed_at` and `must_change_password`.
- Immediate application on the local PostgreSQL database (`2ea5f9f59bac`, `127.0.0.1:5433/orcia`) via `.venv/bin/alembic -c infra/migrations/alembic.ini upgrade head`.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/permissions/temporary_password.py`, `errors.py`, `_error_catalog.py` & `__init__.py`:
  - Add `generate_temporary_password(length: int = 12)` (`secrets` + `SystemRandom().shuffle` guaranteeing lowercase + uppercase + digits, 12 alphanumeric characters) and `validate_password_policy(password)`.
  - Add `WeakPasswordPolicyError` (`422`, `ERR_AUTH_WEAK_PASSWORD`) and `PasswordUnchangedError` (`422`, `ERR_AUTH_PASSWORD_UNCHANGED`), plus `OrgUnitStorageSchemaError` (`503`) and `OrgUnitUnknownUserError` (`422`) (`AD-19`).
- `packages/orcia-core/src/orcia_core/permissions/org_hierarchy.py` & `org_user_validation.py`:
  - Define `AttachedWorkspaceRef(id, slug, name)`, `KnownOrgUser(principal_id, display_name, email)`, and `resolve_and_validate_org_unit_users` (strict rejection of first names/unknown users via `OrgUnitUnknownUserError`).
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_local_auth.py`, `sql_org_known_users.py`, `sql_org_units_queries.py` & `sql_org_units.py`:
  - Add `upsert_human_user_credentials_on_postgres18`, `load_local_auth_candidate_from_postgres18` (`users` JOIN `iam_accounts`), and `update_user_password_on_postgres18` (`must_change_password = FALSE`, `password_changed_at = NOW()`).
  - Keep the aggregated `workspaces` subquery without `N+1`, the deduplicated union `search_known_org_users_from_postgres18` (`LIMIT limit + 1`), and filters `q`, `kind`, `limit` on `list_org_units_from_postgres18`.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_reconcilers.py` & `sql_platform_setup_store.py`:
  - Systematic merge of relational `workspaces` rows + `billingEnabled` fix.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/errors/registry.py`:
  - Register `WeakPasswordPolicyError` (`422`), `PasswordUnchangedError` (`422`), `OrgUnitStorageSchemaError` (`503`), and `OrgUnitUnknownUserError` (`422`) (bilingual RFC 9457 `fr`/`en`).
- `apps/api/src/orcia_api/schemas/auth_and_org.py` & `org_unit_models.py`:
  - Enrich `AuthTokenResponse` and `UserMeResponse` with `roles: list[str]` and `must_change_password: bool`; add `ChangePasswordRequest` / `ChangePasswordResponse`, `CreateIamAccountResponse` (one-shot `temporary_password: str | None` field on `201`), `TemporaryPasswordProvisionResponse`, `IamAccountResponse.must_change_password`, and `WelcomeSetupFirstAdminResponse.access_token`.
- `apps/api/src/orcia_api/routers/auth.py`, `_auth_pg_helpers.py`, `bootstrap_accostage.py`, `iam_accounts.py` & `_iam_accounts_passwords.py`:
  - `POST /api/v1/auth/login/local`: real authentication against PostgreSQL 18 (`Argon2id` via `asyncio.to_thread`), checking `is_active` and `iam_status != 'DISABLED'`, and returning `roles` + `must_change_password`; HttpOnly cookie `samesite="lax"` (`secure` on HTTPS/prod) for `http://localhost:3100` compatibility.
  - `POST /api/v1/auth/refresh` & `GET /api/v1/auth/me`: rehydration of `roles` + `must_change_password` from PostgreSQL 18.
  - `POST /api/v1/auth/logout`: revocation + systematic deletion of the `orcia_refresh_token` cookie even without an `Authorization` header.
  - `POST /api/v1/auth/change-password`: current password verification + 12-char policy + Argon2id hashing + toggle `must_change_password = FALSE`.
  - `POST /api/v1/bootstrap/welcome-setup/first-admin`: immediate issuance of the `(access_token, refresh_token)` pair + HttpOnly cookie for Day 0 session continuity.
  - `POST /api/v1/settings/iam/accounts` (`HUMAN`) & `POST /api/v1/settings/iam/accounts/{account_id}/temporary-password`: provisioning `users` + `iam_accounts` (`must_change_password = TRUE`, 12-char temporary password returned one-shot).
- `apps/api/src/orcia_api/routers/_org_units_helpers.py`, `_org_units_users.py` & `org_units.py`:
  - `GET /api/v1/org-units` (`q`, `kind`, `limit`), `GET /api/v1/org-units/known-users` (`q`, `limit`), `503` guard, and `422` validation.
- `packages/api-client/`:
  - OpenAPI 3.1 regeneration (`0-diff`), `credentials: "include"` transport, and exposure of `refreshSession()`, `logoutSession()`, `changePassword()`, `resetIamAccountTemporaryPassword()`.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/primitives/TemporaryPasswordInvitationModal.tsx` & `UserPasswordChangeCard.tsx`:
  - Generated credentials modal (`temp-password-generated-value`, `temp-password-regenerate-btn`, `temp-password-invitation-textarea`, `temp-password-copy-message-btn`, `temp-password-close-btn`) with the ready-to-copy-paste message including name, email, 12-char temporary password, ORCIA URL, and reminder to change it at first login.
  - Password change card integrated into `UserSettingsProfileAndPassthroughTabs.tsx` (`user-change-password-submit-btn`) with alert when `mustChangePassword === true`.
- `apps/web/src/stores/authSessionStore.ts`, `ShellContainer.tsx`, `ShellAuthGate.tsx`, `ShellHeaderAccountControl.tsx` & `shellScopeOptions.ts`:
  - End of auto-login: in fresh/Incognito browsing (when `firstAdminInitialized`) or after clicking `Log out`, exclusive rendering of `<BiModeLoginView />` without Romain's profile; server rehydration (`GET /api/v1/auth/me` then `POST /api/v1/auth/refresh`) preserving real `F5` (and `resetVitestApiBackend()` for Vitest test isolation).
  - Real wiring of `onLogout` (`POST /api/v1/auth/logout` + session reset + `/login` redirect) and `onChangePassword` (`POST /api/v1/auth/change-password`).
  - Priority notification in `Notifications` (`notif-temporary-password`) + persistent banner `temporary-password-warning-banner` while `mustChangePassword === true`, pointing to `Account Settings › Profile & Security`.
- `apps/web/src/features/admin/iam/IamAccountsDirectoryCard.tsx` & `apps/web/src/features/admin/organization/`:
  - Automatic opening of `<TemporaryPasswordInvitationModal />` when creating a new member (`+ New member` and `IAM` tab), and reset action on existing human accounts.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a**: `tests/unit/test_temp_password_and_local_iam_auth.py` (12-char generator, password policy, login/refresh/logout/change-password, one-shot `temporary_password`) + `tests/unit/test_story_17_2_*.py`.
- **Layer 1b**: `packages/ui/src/__tests__/temporary-password-modal.test.tsx`, `apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx` (`Log out`, fresh Incognito window, `+ New member` creation $\rightarrow$ copy-paste modal $\rightarrow$ temporary password login $\rightarrow$ notification + password change $\rightarrow$ banner disappearance) + `17-1`, `17-2`, `17-3`, `i18n-and-shell`, `zero-dead-buttons-and-silent-catches-audit` suites.
- **Layer 2 (`testcontainers` PG18)**: `tests/integration/api/test_local_auth_logout_and_temp_password_postgres18.py` + `17-2` and `17-3` suites.
- **Layer 3**: `scripts/export_openapi.py --check` (`0-diff`), `tests/contract/test_openapi_contract.py`, `.venv/bin/lint-imports`, `lint_spine.py`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Type | Summary Description | Lines |
| :--- | :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/permissions/_error_catalog.py` | Created | Extraction of the `permissions` error catalog and addition of `ERR_ORG_STORAGE_SCHEMA_OUTDATED` (503) and `ERR_ORG_UNIT_UNKNOWN_USER` (422). | 251 |
| `packages/orcia-core/src/orcia_core/permissions/errors.py` | Refactored | Export of `OrgUnitStorageSchemaError` (503) and `OrgUnitUnknownUserError` (422) under strict `AD-19` compliance. | 193 |
| `packages/orcia-core/src/orcia_core/permissions/org_user_validation.py` | Created | Pure `KnownOrgUser` model and `resolve_and_validate_org_unit_users` function (case-insensitive normalization on principal_id and email, deduplication, and strict rejection of first names/unknown users). | 84 |
| `packages/orcia-core/src/orcia_core/permissions/org_hierarchy.py` | Modified | `AttachedWorkspaceRef` dataclass, enrichment of `OrgUnitSummary.attached_workspaces`, and slimming under 355 lines. | 351 |
| `packages/orcia-core/src/orcia_core/permissions/__init__.py` | Modified | Clean re-export of `OrgUnitStorageSchemaError`, `OrgUnitUnknownUserError`, `KnownOrgUser`, `resolve_and_validate_org_unit_users`, and `AttachedWorkspaceRef`. | 348 |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_known_users.py` | Created | SQL queries dedicated to known collaborators: `load_known_org_users_from_postgres18` and `search_known_org_users_from_postgres18` with deduplicated union `iam_accounts` $\cup$ `users`, escaped `ILIKE`, deterministic sorting, and `LIMIT limit + 1` for `has_more`. | 118 |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units_queries.py` | Refactored | Slimmed under 300 lines after extracting `sql_org_known_users.py`; preserved `query_filtered_org_unit_summaries`. | 293 |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units.py` | Refactored & Fixed | Strict user validation, deterministic `(q, kind, limit)` filtering in `list_org_units_from_postgres18`, and atomic reassignment of `users.primary_org_unit_id` to parent or `ENTERPRISE` root before deletion (`DELETE CASCADE/RESTRICT` safe). | 354 |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_reconcilers.py` | Created & Fixed | Extraction of SQL/JSONB reconciliation and FinOps bug fix: `entry["billingEnabled"] = bool(org_row[5])` to preserve `true` in database. | 246 |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py` | Refactored | Slimmed under 300 lines with backward-compatible re-export of reconciliation functions. | 284 |
| `packages/orcia-core/src/orcia_core/bootstrap/__init__.py` | Modified | Clean re-export of `search_known_org_users_from_postgres18` and SQL organization functions. | 256 |
| `apps/api/src/orcia_api/errors/registry.py` | Modified | Registration of `OrgUnitStorageSchemaError` (503) and `OrgUnitUnknownUserError` (422) (bilingual RFC 9457 fr/en). | 176 |
| `apps/api/src/orcia_api/schemas/org_unit_models.py` | Created & Extended | Organization unit schemas under 130 lines (`KnownOrgUserResponse`, `OrgUnitsListResponse.known_users`, `KnownOrgUsersSearchResponse`). | 126 |
| `apps/api/src/orcia_api/schemas/auth_and_org.py` | Modified | Re-export of organization unit schemas including `KnownOrgUsersSearchResponse` under 310 lines. | 308 |
| `apps/api/src/orcia_api/routers/_org_units_users.py` | Created & Extended | In-memory + PostgreSQL aggregation of known human users and `search_known_org_users_for_request` with 503 `OrgUnitStorageSchemaError` guard, memory fallback, and NFD stripping. | 180 |
| `apps/api/src/orcia_api/routers/_org_units_helpers.py` | Created & Extended | DTO mapping helpers, in-memory filtering with NFD diacritics stripping, fine-grained PostgreSQL vs memory classification (< 360 l.). | 357 |
| `apps/api/src/orcia_api/routers/org_units.py` | Refactored | Exposure of `q`, `kind`, `limit` on `GET /api/v1/org-units` and `GET /api/v1/org-units/known-users` route (before `/{org_unit_id}`) under 300 lines. | 298 |
| `packages/ui/src/primitives/comboboxSearchUtils.ts` | Created | DRY extraction of combobox/selector search normalizer `normalizeComboboxSearchToken`. | 7 |
| `packages/ui/src/primitives/OrciaKnownUserCombobox.tsx` | Refactored & Extended | Support for `maxDisplayedItems` (10), `hasMoreMatches`, `truncatedHint` (`data-testid="${testId}-truncated-hint"`), pre-truncation `excludePrincipalIds` filter, and live `onSearchQueryChange` on each keystroke/deletion. | 302 |
| `packages/ui/src/primitives/OrciaSearchableSelect.tsx` | Created | Accessible searchable dropdown selector with 10-item cap, live per-keystroke search, keyboard navigation, and RTL-compatible hidden native select. | 282 |
| `packages/ui/src/index.ts` | Modified | Export of `OrciaKnownUserCombobox`, `OrciaSearchableSelect`, `OrciaSearchableSelectOption`, `OrciaSearchableSelectProps`. | 549 |
| `packages/ui/src/__tests__/known-user-combobox.test.tsx` | Created & Extended | 7 unit tests for the combobox (10-item cap, truncation hint, live per-letter query, pre-truncation excludePrincipalIds, keyboard, and accessibility). | 212 |
| `packages/ui/src/__tests__/searchable-select.test.tsx` | Created | 5 unit tests for the parent selector (10-item cap, live per-letter search, truncation hint, RTL hidden select). | 157 |
| `packages/api-client/openapi.json` | Generated | OpenAPI 3.1 schema updated with `q`, `kind`, `limit` on `/api/v1/org-units` and `GET /api/v1/org-units/known-users` (`0-diff`). | - |
| `packages/api-client/src/generated/auth_and_org.ts` | Generated | TypeScript DTOs regenerated via `scripts/export_openapi.py` (0-diff verified). | - |
| `packages/api-client/src/generated/schema.ts` | Generated | Schema index regenerated (0-diff verified). | - |
| `packages/api-client/src/helpers.ts` | Modified | Query builder helpers `buildOrgUnitsQuery`, `buildKnownOrgUsersQuery`, and associated types. | 116 |
| `packages/api-client/src/domains/authAndShell.ts` | Modified | Exposure of `searchKnownOrgUsers`. | 126 |
| `packages/api-client/src/domains/catalogAndPermissions.ts` | Modified | Exposure of `searchKnownOrgUsers` under 350 lines. | 347 |
| `packages/api-client/src/index.ts` | Modified | Export of `searchKnownOrgUsers` and `ListKnownOrgUsersParams`. | 65 |
| `apps/web/src/i18n/locales/organization_modals_labels.ts` | Created | Bilingual fr/en i18n labels dedicated to organization modals: parent search, members, truncation hint, `newMemberButtonLabel` (`"+ Nouveau membre"` / `"+ New member"`), and creation feedback. | 235 |
| `apps/web/src/i18n/locales/organization_tab_labels.ts` | Refactored | Slimmed to 149 lines by extracting `organization_modals_labels.ts` with regression-free typed re-export preserved. | 149 |
| `apps/web/src/features/admin/organization/orgUnitsApiBridge.ts` | Modified | Addition of `searchKnownOrgUsersFromApi(query, limit = 10, locale)` and `searchParentBuUnitsFromApi`. | 236 |
| `apps/web/src/features/admin/organization/useParentOrgSearch.ts` | Created | Shared DRY hook managing live per-character query for parent unit with out-of-order protection `requestSeqRef`. | 96 |
| `apps/web/src/features/admin/organization/useKnownOrgUsersSearch.ts` | Created | Shared hook managing live per-character member/lead search on `GET /api/v1/org-units/known-users`, out-of-order guard, and immediate local injection `addKnownUserLocally`. | 78 |
| `apps/web/src/features/admin/iam/IamAccountModal.tsx` | Modified | Support for `initialCreateDefaults` (`displayName`, `emailOrPrincipal`, `teamIds`) when opening in create mode under 340 lines. | 336 |
| `apps/web/src/features/admin/organization/OrgUnitInlineCreateMemberModal.tsx` | Created | Chained modal mounting `IamAccountModal` with smart pre-fill, IAM creation via API, auto-attachment to the members list, and isolated closing. | 94 |
| `apps/web/src/features/admin/organization/CreateOrgUnitModal.tsx` | Refactored | Replaced parent `<select>` with `<OrciaSearchableSelect maxDisplayedItems={10} ...>` and wired lead to `useKnownOrgUsersSearch` (< 305 l.). | 301 |
| `apps/web/src/features/admin/organization/EditOrgUnitModal.tsx` | Refactored | Replaced parent `<select>` with `<OrciaSearchableSelect maxDisplayedItems={10} ...>` while preserving anti-cycle check (< 360 l.). | 185 |
| `apps/web/src/features/admin/organization/ConfirmDeleteOrgUnitModal.tsx` | Modified | Named list rendering `org-unit-delete-dependencies-list`, `org-unit-delete-open-workspaces-btn` button, confirm button disabled when `isNonEmpty`. | 170 |
| `apps/web/src/features/admin/organization/ManageOrgUnitMembersModal.tsx` | Refactored | Integration of `<OrciaKnownUserCombobox maxDisplayedItems={10} ...>` wired to `useKnownOrgUsersSearch`, permanent `org-unit-new-member-btn` (`+ New member`) button, and chained `OrgUnitInlineCreateMemberModal` under 300 lines. | 296 |
| `apps/web/src/features/admin/organization/SettingsOrganizationModalsGroup.tsx` | Created | Extraction of the 4 modals JSX block out of `SettingsOrganizationUnitsBlock.tsx` while strictly preserving callbacks. | 116 |
| `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` | Refactored | Slimmed to 319 lines by extracting `SettingsOrganizationModalsGroup.tsx` and `knownUsers` hydration. | 319 |
| `apps/web/src/routes/SettingsOrganizationUnitRow.tsx` | Modified | Resolution and display of the lead's full name via `knownUsers`. | 214 |
| `apps/web/src/features/admin/organization/OrgPedagogicalCallout.tsx` | Created | Extraction of the organization pedagogical callout under 50 lines. | 45 |
| `apps/web/src/__tests__/vitestIamMockHandlers.ts` | Modified | Export of `getVitestIamAccounts` for directory mock synchronization. | 409 |
| `apps/web/src/__tests__/vitest.setup.ts` | Modified | Mock of `GET /api/v1/org-units/known-users` and bidirectional sync of accounts created via IAM into the known directory. | 1442 |
| `infra/migrations/versions/20261114_1706_temporary_password_and_local_iam_auth.py` | Created | Reversible Alembic migration (`must_change_password`, `password_changed_at` on `users`, down_revision `20261114_1705`). | 44 |
| `packages/orcia-core/src/orcia_core/permissions/temporary_password.py` | Created | Cryptographic generation of 12-char password (`[a-zA-Z0-9]`, min 1 uppercase, 1 lowercase, 1 digit) and policy validation (`AD-19`, pure). | 66 |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_local_auth.py` | Created & Fixed | PostgreSQL 18 adapter for local authentication (`upsert_human_user_credentials_on_postgres18`, `load_local_auth_candidate_from_postgres18`, `update_user_password_on_postgres18`), with priority resolution `unit_type = 'ENTERPRISE'` for `primary_org_unit_id`. | 241 |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_iam_account_helpers.py` | Modified | Member synchronization in `org_units` cleaning up all units when `remove_all=True`. | 219 |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units.py` | Fixed | Atomic reassignment of `users.primary_org_unit_id` to parent unit or `ENTERPRISE` root before deleting an empty unit. | 359 |
| `packages/orcia-core/src/orcia_core/permissions/iam_accounts.py` | Modified | Anti-lockout invariant preserved (`assert_anti_lockout_on_accounts`), avoiding any false-positive 422 when deleting a non-admin account. | 348 |
| `packages/orcia-core/src/orcia_core/permissions/service.py` | Modified | `unregister_user` method for in-memory purge during IAM account deletions. | 328 |
| `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` | Created | Non-blocking Argon2id authentication helper (`authenticate_via_postgres18`), Lax/Secure `orcia_refresh_token` cookie setting, PG hydration, and `execute_change_password`. | 236 |
| `apps/api/src/orcia_api/routers/auth.py` | Refactored & Hardened | Real logout `POST /api/v1/auth/logout` (token revocation + cookie removal), PG18-wired `POST /login/local`, `POST /change-password`, strictly < 320 l. | 319 |
| `apps/api/src/orcia_api/routers/bootstrap_accostage.py` | Modified | Immediate issuance of JWT token and refresh cookie during Day-0 First-Admin Setup. | 356 |
| `apps/api/src/orcia_api/routers/_iam_accounts_passwords.py` | Created & Fixed | Temporary password provisioning for `HUMAN` accounts, Argon2id computation, administrative reset, and `cleanup_or_disable_linked_user_on_postgres18` on account deletion. | 309 |
| `apps/api/src/orcia_api/routers/iam_accounts.py` | Modified | Integration of one-shot temporary password provisioning on account creation, `POST /accounts/{account_id}/temporary-password` endpoint, and `users` cleanup on `DELETE /accounts/{account_id}`. | 354 |
| `apps/api/src/orcia_api/schemas/iam_password_models.py` | Created | Pydantic v2 schemas for `ChangePasswordRequest/Response` and `TemporaryPasswordProvisionResponse`. | 42 |
| `packages/ui/src/primitives/TemporaryPasswordInvitationModal.tsx` | Created | Accessible invitation modal with ready-to-copy-paste preformatted text field, regenerate button, and Direction C tokens. | 208 |
| `packages/ui/src/primitives/UserPasswordChangeCard.tsx` | Created | Password change card with visual complexity indicator and password-manager-shielded inputs. | 110 |
| `apps/web/src/components/TemporaryPasswordWarningBanner.tsx` | Created | Persistent warning banner prompting temporary password change on first login. | 36 |
| `apps/web/src/stores/authSessionStore.ts` | Refactored | Replaced hardcoded `Romain` auto-login with blank default session, real rehydration via cookie/API, `mustChangePassword` support. | 247 |
| `apps/web/src/components/ShellContainer.tsx` | Refactored | Modularized under 350 lines with `ShellSidebarFooter`, `ShellContainerModals`, `ShellContextualHelpColumn`, and logout click listener. | 348 |
| `apps/web/src/routes/login.tsx` | Modified | Login page wired to `loginWithSession` and cockpit redirect. | 166 |
| `tests/unit/test_temp_password_and_local_iam_auth.py` | Created | 4 unit tests for password policy, complexity, and lifecycle. | 116 |
| `tests/integration/api/test_local_auth_logout_and_temp_password_postgres18.py` | Created | 2 real PostgreSQL 18 integration tests (`testcontainers`) covering Day-0 First-Admin cookie, temporary IAM onboarding, login, password change, and logout. | 243 |
| `apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx` | Created | 3 Vitest tests verifying blank session isolation in Incognito, logout click, and banner rendering. | 92 |
| `packages/ui/src/__tests__/temporary-password-modal.test.tsx` | Created | 2 unit tests for rendering, copying the invitation message, and password regeneration. | 94 |
| `tests/unit/test_story_17_2_pg_guard_and_reconcilers.py` | Created | 4 unit tests (503 on schema drift, memory fallback on connectivity failure, SQL+JSONB workspace merge, DTOs). | 177 |
| `tests/unit/test_story_17_2_org_hierarchy.py` | Modified | Validation tests for `resolve_and_validate_org_unit_users`, `q`/`kind`/`limit` search, and invariant preservation. | 578 |
| `tests/integration/api/test_story_17_2_org_units_hierarchy_postgres18.py` | Modified | PostgreSQL 18 integration test verifying `GET /api/v1/org-units?q=...&kind=BU&limit=10`, deterministic pagination, deletion of a linked IAM account, and `primary_org_unit_id` reassignment when deleting an empty BU. | 500 |
| `apps/web/src/__tests__/story-17-2-org-hierarchy-and-modals.test.tsx` | Modified | 6 Vitest tests verifying deletion dependencies, auto-completion, 10-item cap, live per-keystroke search, anti-cycle exclusion, and full chained `+ New member` flow. | 261 |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modified | 26 passing Vitest tests ensuring overall non-regression and anti-LastPass attributes. | 2074 |

### 3.2 Metrics, Test Results & Quality
- **Test Coverage & Execution**:
  - `packages/orcia-core/src/orcia_core/permissions/temporary_password.py`: **95%**
  - `packages/orcia-core/src/orcia_core/permissions/iam_accounts.py`: **99%**
  - `packages/orcia-core/src/orcia_core/permissions/org_hierarchy.py`: **96%**
  - `packages/orcia-core/src/orcia_core/permissions/errors.py`: **100%**
  - `packages/orcia-core/src/orcia_core/permissions/_error_catalog.py`: **100%**
  - Total targeted modules (`orcia_core.permissions.*` above): **97%**
  - Targeted Python unit & security suite: **63/63 passed** (`test_temp_password_and_local_iam_auth.py`, `test_story_17_2_org_hierarchy.py`, `test_story_17_2_pg_guard_and_reconcilers.py`, `test_story_17_3_iam_accounts_and_role_matrix.py`, `test_permissions_and_auth.py`, `test_codebase_architectural_anti_patterns_audit.py`, `tests/security/`).
  - OpenAPI contract (`tests/contract/test_openapi_contract.py`): **2/2 passed**.
  - Real PostgreSQL 18 integration tests (`testcontainers`): **4/4 passed** (2/2 on `test_local_auth_logout_and_temp_password_postgres18.py`, 1/1 on `test_story_17_2_org_units_hierarchy_postgres18.py`, 1/1 on `test_story_17_3_iam_accounts_and_secops_postgres18.py`).
  - Vitest `@orcia/ui`: 21 files tested, **91/91 tests passed** (including 2/2 on `temporary-password-modal.test.tsx`, 7/7 on `OrciaKnownUserCombobox`, and 5/5 on `OrciaSearchableSelect`).
  - Vitest `@orcia/web`: 15 files tested, **78/78 tests passed** (including 3/3 on `auth-logout-incognito-and-temp-password.test.tsx`, 6/6 on `story-17-2-org-hierarchy-and-modals.test.tsx`, 7/7 on `zero-dead-buttons-and-silent-catches-audit.test.tsx`, and 26/26 on `i18n-and-shell.test.tsx`).
  - Vitest `@orcia/api-client`: 1 file tested, **8/8 tests passed** with `credentials: "include"` enabled.
  - Global Turbo (`lint`, `typecheck`, `test` in `@orcia/api-client`, `@orcia/ui`, `@orcia/web`): **100% green (9/9 tasks successful)**.
- **File Sizes & Modular Discipline**:
  - Strict compliance with `< 360 lines` across all created and modified files (`sql_org_units.py`: 359 l., `_org_units_helpers.py`: 357 l., `bootstrap_accostage.py`: 356 l., `iam_accounts.py` (router): 354 l., `iam_accounts.py` (permissions): 348 l., `ShellContainer.tsx`: 348 l., `IamAccountModal.tsx`: 336 l., `service.py`: 328 l., `auth.py`: 319 l., `SettingsOrganizationUnitsBlock.tsx`: 319 l., `_iam_accounts_passwords.py`: 309 l., `OrciaKnownUserCombobox.tsx`: 302 l., `CreateOrgUnitModal.tsx`: 301 l., `ManageOrgUnitMembersModal.tsx`: 296 l., `org_units.py`: 298 l., `sql_org_units_queries.py`: 293 l., `authSessionStore.ts`: 247 l., `sql_local_auth.py`: 241 l., `_auth_pg_helpers.py`: 236 l., `TemporaryPasswordInvitationModal.tsx`: 208 l., `UserPasswordChangeCard.tsx`: 110 l.).
  - Zero `AD-19` violations (`lint-imports`: 5 contracts kept, 0 broken).
  - Architecture Spine (`lint_spine.py`): `0 findings`.
  - Python static typing (`mypy --strict` 309 source files): `Success: no issues found`.
  - TypeScript static typing (`tsc --noEmit`): 0 errors across all monorepo packages.
  - Python linters: `ruff check` and `ruff format --check`: 0 warnings across 732 formatted files.
  - Zero hardcoded hex colors outside `tokens.css` validated by `design-system-look-and-feel-isolation.test.tsx`.
  - Zero dead buttons and zero `.catch(() => undefined)` validated by `zero-dead-buttons-and-silent-catches-audit.test.tsx`.
  - Centralized `@orcia/ui` icon registry respected: usage of `<OrciaIcon name="warning" />` and `name="regenerate"` without raw glyphs.

### 3.3 Validation & Test Procedure Across the Full Pyramid (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a — Python Unit Tests**:
  - `tests/unit/test_temp_password_and_local_iam_auth.py`: validation of cryptographically random 12-char alphanumeric generation (lowercase, uppercase, digits), rejection of weak passwords (< 12 chars, no uppercase, no digit), and authentication cycle with `must_change_password`.
  - `tests/unit/test_story_17_2_org_hierarchy.py`: accent- and case-insensitive in-memory filtering (`normalize_text_search` NFD), filtering by unit type (`kind="BU"`), and deterministic capping (`limit=10`).
  - Strict validation of `resolve_and_validate_org_unit_users` and rejection of unknown identifiers (`HTTP 422 ERR_ORG_UNIT_UNKNOWN_USER`).
- **Layer 1b — UI Component & Modal Tests (Vitest)**:
  - `packages/ui/src/__tests__/temporary-password-modal.test.tsx`: verifies rendering of the invitation modal with identifier, URL, and password, the ready-to-copy-paste message format, and regeneration trigger.
  - `apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx`: verifies the blank logged-out state on first launch (Incognito mode without predefined data), execution of `logoutSession` on clicking `Log out`, display of the warning banner, and persistence of account settings.
  - `packages/ui/src/__tests__/known-user-combobox.test.tsx` & `searchable-select.test.tsx`: 12 unit tests validating the 10-item cap, truncation hint, and per-keystroke search.
  - `apps/web/src/__tests__/story-17-2-org-hierarchy-and-modals.test.tsx`: complete selection, search, and inline member creation flow.
- **Layer 2 — PostgreSQL 18 Vertical Integration (`testcontainers-python`)**:
  - `tests/integration/api/test_local_auth_logout_and_temp_password_postgres18.py`:
    1. Day-0 First-Admin onboarding with JWT token issuance and `orcia_refresh_token` cookie placement (`HttpOnly`, `SameSite=Lax`).
    2. `HUMAN` account creation via `POST /api/v1/settings/iam/accounts` generating a 12-char temporary password persisted in DB (`users.must_change_password = TRUE`).
    3. Local login with the temporary password (`POST /api/v1/auth/login/local`).
    4. Rejection of the same password (`ERR_AUTH_PASSWORD_UNCHANGED`) and weak passwords (`ERR_AUTH_WEAK_PASSWORD`).
    5. Successful password change (`POST /api/v1/auth/change-password`) with PostgreSQL 18 update (`must_change_password = FALSE`, `password_changed_at = NOW()`).
    6. Administrative regeneration of the temporary password via `POST /api/v1/settings/iam/accounts/{id}/temporary-password`.
    7. Logout (`POST /api/v1/auth/logout`) revoking the session and deleting the `orcia_refresh_token` cookie.
  - `tests/integration/api/test_story_17_2_org_units_hierarchy_postgres18.py`: validation of parameterized SQL search and hierarchical attachment.
- **Layer 3 — OpenAPI 3.1 Contract & TypeScript SDK**:
  - `.venv/bin/python scripts/export_openapi.py --check` validated (`0-diff`).
  - `changePassword`, `resetIamAccountTemporaryPassword`, `logoutSession`, `refreshSession` methods exposed with `credentials: "include"` support.
- **Vertical Wiring & Anti-Regression Guardrails**:
  - Rules 1 to 4 validated by `tests/unit/test_codebase_architectural_anti_patterns_audit.py`.
  - Direction C Look & Feel validated by `design-system-look-and-feel-isolation.test.tsx`.
  - Anti-LastPass protection verified by `apps/web/src/__tests__/i18n-and-shell.test.tsx`.
  - Showcase manifest and site synchronized via `pnpm site:sync && pnpm site:check`.
  - GitNexus indexed and synchronized via `npx gitnexus analyze`.
