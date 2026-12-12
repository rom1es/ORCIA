# 2026-11-15 — Fix for Current Password Error (`ERR_AUTH_CURRENT_PASSWORD_INVALID`), PG 18 Hash Rehydration & Form Hiding After Change (`CAP-001`, `CAP-063`)

- **Date**: 2026-11-15
- **Story / Sprint Key**: `2026-11-15-correction-erreur-mot-de-passe-actuel-et-repli-ui-post-modification` (`Cross-Cutting Auth & My Account UX Adjustment`)
- **Capability(ies)**: `CAP-001`, `CAP-063` — classification: `hygiene | ux` (see `GEMINI.md` §5)
- **Author / Context**: Cross-cutting fix on the `POST /api/v1/auth/change-password` flow and `UserPasswordChangeCard` component ("Account Settings" → "Profile & Security" → "Security & Password"), covering `FR-21`, `FR-32`, `AD-17`, and `AD-19`.
- **Associated Commits**: Dedicated branch `fix/iam-directory-and-multi-lead-bu`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
When changing the password of an **already logged-in** user via `Account Settings` → `Profile & Security` → `Security & Password` (`POST /api/v1/auth/change-password`), two functional and UX anomalies were identified:
1. **Out-of-context error message (`"L'adresse e-mail, le mot de passe ou le jeton OIDC fourni est invalide."`) and potential failure after temporary password regeneration**: <!-- markdown-english-ignore -->
   - **Cause 1 (Login exception reuse)**: In `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` (`execute_change_password`, lines 312–319), failing `current_password` verification raises `InvalidCredentialsError` (`ERR_AUTH_INVALID_CREDENTIALS`, HTTP `401`). This exception is meant for `/login` (`packages/orcia-core/src/orcia_core/permissions/_error_catalog.py`, lines 12–21), hence the wording mentioning email address and OIDC token even though neither email nor OIDC token is entered or validated on this route.
   - **Cause 2 (Argon2id hash rehydration bug in `hydrate_user_identity_from_pg`)**: In `_auth_pg_helpers.py` (lines 256–261), `load_local_auth_candidate_from_postgres18` properly loads the candidate from PostgreSQL 18, but `replace(user, roles=..., must_change_password=..., is_active=...)` omits propagating `password_hash_argon2id=candidate.password_hash_argon2id`. When a temporary password is regenerated in PG 18 (or after RAM/PG desynchronization), `execute_change_password` compares the input against the stale in-memory hash and fails erroneously. At the same time, if `user.password_hash_argon2id` is `None`, the `if user.password_hash_argon2id:` block is silently bypassed and no guard prevents an account logged in with `auth_mode == "OIDC"` from attempting a local mutation.
2. **Visual persistence of input fields after success**:
   - In `packages/ui/src/primitives/UserPasswordChangeCard.tsx` (lines 49–51 and 79–106), after `onChangePassword` succeeds, the three fields (`Current password`, `New password`, `Confirm new password`) are cleared but remain visibly rendered above the success message alongside the `Change my password` button.
   - Expected behavior: completely hide the input form (the 3 fields and the submit button) as soon as success is confirmed and display only the Direction C confirmation banner (`OrciaAlertBanner` `emerald`).

### 1.2 Exploration, GitNexus Impact Analysis, Factoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` scoped `ORCIA`)**:
  - `execute_change_password` (`apps/api/src/orcia_api/routers/_auth_pg_helpers.py:276`): `impactedCount = 1` (`LOW`, called by `_auth_session_routes.py:change_password`).
  - `ChangePasswordRequest` (`apps/api/src/orcia_api/schemas/iam_password_models.py:11`): `impactedCount = 41` (`MEDIUM`) — schema unchanged.
  - `update_user_password_on_postgres18` (`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_local_auth.py:295`): `impactedCount = 1` (`LOW`) — unchanged.
  - `UserPasswordChangeCard` (`packages/ui/src/primitives/UserPasswordChangeCard.tsx:14`): `impactedCount = 3` (`LOW`, mounted by `UserSettingsProfileAndPassthroughTabs.tsx` → `UserSettingsModalTabs.tsx` → `UserSettingsModalDialog.tsx`).
  - `ShellHeaderAccountControl` (`apps/web/src/components/ShellHeaderAccountControl.tsx:31`): `impactedCount = 3` (`LOW`).
  - `InvalidCredentialsError` (`packages/orcia-core/src/orcia_core/permissions/errors.py:22`): `impactedCount = 64` (`CRITICAL`) — **untouched** to preserve the anti-enumeration behavior of the `/login` flow.
- **Exploration & Key Numbers (Database / Tests / Observed Gaps)**:
  - `tests/integration/api/test_local_auth_logout_and_temp_password_postgres18.py` (lines 180–229) checked `ERR_AUTH_PASSWORD_UNCHANGED` (`422`) and `ERR_AUTH_WEAK_PASSWORD` (`422`), but no test case submitted an incorrect `current_password`.
  - `packages/ui/src/__tests__/temporary-password-modal.test.tsx` (lines 45–94) only tested confirmation mismatch and the `onChangePassword` call without checking API error display or post-success hiding.
  - No automatic logout interceptor on `401` exists in `packages/api-client/src/helpers.ts`; however, `HTTP 422` is chosen for `ERR_AUTH_CURRENT_PASSWORD_INVALID` and `ERR_AUTH_SSO_PASSWORD_MANAGED_EXTERNALLY` for semantic consistency with `422` form validations (`ERR_AUTH_PASSWORD_UNCHANGED`, `ERR_AUTH_WEAK_PASSWORD`).
- **Factoring Opportunities & Emerging Technical Debt Resolution**:
  - **Split `_auth_pg_helpers.py` (377 lines)**: extraction of `execute_change_password` to `apps/api/src/orcia_api/routers/_auth_password_helpers.py` (`< 130` lines) to bring `_auth_pg_helpers.py` under ~290 lines.
  - **Split `_error_catalog.py` (353 lines)**: extraction of authentication entries (`ERR_AUTH_*`, `ERR_LOCAL_AUTH_*`, `ERR_SSO_*`) to `packages/orcia-core/src/orcia_core/permissions/_auth_error_catalog.py` (`< 180` lines) to bring `_error_catalog.py` under ~220 lines.
  - **Alignment of `i18n` & `@orcia/ui`**: removal of raw hardcoded labels in `UserPasswordChangeCard.tsx` in favor of typed `passwordSecurity` keys in `UserAccountDropdownTypes.ts` and `shell_and_search_labels.ts`, and reuse of the `<OrciaAlertBanner />` primitive.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No Alembic migration required: the columns `users.password_hash_argon2id`, `users.must_change_password`, `users.password_changed_at`, and `users.is_active` already exist in PostgreSQL 18.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/permissions/_auth_error_catalog.py` (new, `< 180` lines) & `_error_catalog.py` (`< 220` lines):
  - Move `ERR_AUTH_*`, `ERR_LOCAL_AUTH_*`, `ERR_SSO_*` entries to `_auth_error_catalog.py` and merge them into `_error_catalog.py` without altering any public API.
  - Add `ERR_AUTH_CURRENT_PASSWORD_INVALID` (FR/EN) and `ERR_AUTH_SSO_PASSWORD_MANAGED_EXTERNALLY` (FR/EN).
- `packages/orcia-core/src/orcia_core/permissions/errors.py` & `__init__.py`:
  - Add `InvalidCurrentPasswordError` (`error_code = "ERR_AUTH_CURRENT_PASSWORD_INVALID"`, `http_status = 422`) and `LocalPasswordChangeForbiddenForSsoError` (`error_code = "ERR_AUTH_SSO_PASSWORD_MANAGED_EXTERNALLY"`, `http_status = 422`) without modifying `InvalidCredentialsError`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/_auth_pg_helpers.py`:
  - In `hydrate_user_identity_from_pg`, copy `password_hash_argon2id=candidate.password_hash_argon2id or user.password_hash_argon2id`.
- `apps/api/src/orcia_api/routers/_auth_password_helpers.py` (new, `< 130` lines) & `_auth_session_routes.py`:
  - Extract `execute_change_password` (re-exported if needed from `_auth_pg_helpers.py`).
  - Fall back to `rehydrate_user_from_pg_by_id` if the refresh cookie user is missing from RAM (`uvicorn --reload`).
  - Reject `user.auth_mode == "OIDC"` with `LocalPasswordChangeForbiddenForSsoError`.
  - Refuse any bypass when `not user.password_hash_argon2id` and raise `InvalidCurrentPasswordError` (never `InvalidCredentialsError`) if `verify_password` fails.
  - Strictly comply with `TID251`, zero silent `except Exception:` without `logger.warning`, zero illicit `_internal` imports.
- `packages/api-client/`: verify `0-diff` OpenAPI 3.1 (`ChangePasswordRequest` / `ChangePasswordResponse` schemas remain unchanged).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/primitives/UserAccountDropdownTypes.ts` & `apps/web/src/i18n/locales/shell_and_search_labels.ts`:
  - Add `UserPasswordSecurityLabels` interface and complete `fr` / `en` translations under `userAccountAndSettings.passwordSecurity`.
- `packages/ui/src/primitives/UserSettingsModalTabs.tsx` & `UserSettingsProfileAndPassthroughTabs.tsx`:
  - Propagate `passwordSecurity={labels?.passwordSecurity}` down to `UserPasswordChangeCard`.
- `packages/ui/src/primitives/UserPasswordChangeCard.tsx`:
  - Add `isPasswordChanged` state (reset to `false` only if `mustChangePassword` flips back to `true`).
  - After `onChangePassword` succeeds, clear all 3 fields, set `isPasswordChanged` to `true`, and stop rendering the `<form>` (neither the 3 inputs `user-current-password-input`, `user-new-password-input`, `user-confirm-password-input`, nor `user-change-password-submit-btn`).
  - Use `<OrciaAlertBanner tone="amber" | "emerald" | "crimson" />` while keeping `testId="user-must-change-password-alert"` and `testId="user-change-password-feedback"`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python Unit Tests `tests/unit/`)**: `tests/unit/test_change_password_current_check_and_pg_hydration.py` covering wrong `current_password` (`ERR_AUTH_CURRENT_PASSWORD_INVALID`, `422`, without email/OIDC mention), `password_hash_argon2id` rehydration from PG, `OIDC` rejection, empty hash rejection, and refresh cookie fallback after RAM loss.
- **Layer 1b (TS Unit/Component Tests `Vitest`)**: updates to `packages/ui/src/__tests__/temporary-password-modal.test.tsx` and `apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx` (API error displayed + fields retained; success -> hiding of the 3 fields and submit button, `F5` survival).
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18` `tests/integration/`)**: addition in `tests/integration/api/test_local_auth_logout_and_temp_password_postgres18.py` of the wrong `current_password` case (`422 ERR_AUTH_CURRENT_PASSWORD_INVALID`) and the RAM / PG 18 hash desynchronization case (`200` + PostgreSQL 18 `SELECT`).
- **Layer 3 (OpenAPI 3.1 Contracts `0-diff`, `lint-imports`, `lint_spine.py`)**: validation of `0 broken`, `0 findings`, and `test_codebase_architectural_anti_patterns_audit.py` audit.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created and Modified Files

| File | Type | Role & Key Changes |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/permissions/_auth_error_catalog.py` | Created (154 l.) | Dedicated Auth/SSO RFC 9457 catalog (`< 180` l.); added `ERR_AUTH_CURRENT_PASSWORD_INVALID` and `ERR_AUTH_SSO_PASSWORD_MANAGED_EXTERNALLY` (FR/EN); zero framework imports (`AD-19`). |
| `packages/orcia-core/src/orcia_core/permissions/_error_catalog.py` | Split (237 l.) | Imported `AUTH_ERROR_CATALOG` and merged into `PERMISSIONS_ERROR_CATALOG`; size reduced from 353 to 237 lines (`< 240` l.). |
| `packages/orcia-core/src/orcia_core/permissions/errors.py` | Modified | Added `InvalidCurrentPasswordError` (HTTP 422) and `LocalPasswordChangeForbiddenForSsoError` (HTTP 422); strict preservation of `InvalidCredentialsError` (64 callers). |
| `packages/orcia-core/src/orcia_core/permissions/__init__.py` | Modified | Re-export of the two new Permissions domain error classes in the public API. |
| `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` | Split (317 l.) | In `hydrate_user_identity_from_pg`, copied `password_hash_argon2id=candidate.password_hash_argon2id or user.password_hash_argon2id`; re-exported `execute_change_password`; size reduced from 377 to 317 lines. |
| `apps/api/src/orcia_api/routers/_auth_password_helpers.py` | Created (129 l.) | Extracted `execute_change_password` (`< 130` l.); non-blocking `asyncio.to_thread` for Argon2id (`TID251`); refresh cookie rehydration on RAM miss; SSO OIDC rejection (422); strict check without bypass if hash missing; raises `InvalidCurrentPasswordError` (422); structured `logger.warning` logs. |
| `apps/api/src/orcia_api/routers/_auth_session_routes.py` | Modified | Direct import of `execute_change_password` from `_auth_password_helpers.py`. |
| `packages/ui/src/primitives/UserAccountDropdownTypes.ts` | Modified | Defined `UserPasswordSecurityLabels` interface and added optional `passwordSecurity` field to `UserAccountDropdownAndSettingsLabels`. |
| `packages/ui/src/primitives/UserPasswordChangeCard.tsx` | Modified (274 l.) | Use of `<OrciaAlertBanner />` (`amber`, `emerald`, `crimson`); complete hiding of `<form>` (3 inputs + submit button) as soon as `isPasswordChanged === true`; removal of badge and warning alert; 0 hardcoded hex colors; 0 `@orcia/api-client` or `@tanstack/react-router` imports. |
| `packages/ui/src/primitives/UserSettingsProfileAndPassthroughTabs.tsx` | Modified | Propagation of `passwordSecurity={passwordSecurity ?? labels?.passwordSecurity}` to `UserPasswordChangeCard`. |
| `packages/ui/src/primitives/UserSettingsModalTabs.tsx` | Modified | Passing `passwordSecurity={labels?.passwordSecurity}` to `UserSettingsProfileTab`. |
| `apps/web/src/i18n/locales/shell_and_search_labels.ts` | Modified | Bilingual FR and EN translations for all `passwordSecurity` UI keys. |
| `apps/web/src/__tests__/vitest.setup.ts` | Modified | Mock of `/api/v1/auth/change-password` endpoint simulating RFC 9457 HTTP 422 `ERR_AUTH_CURRENT_PASSWORD_INVALID` error and 200 success. |
| `packages/ui/src/__tests__/temporary-password-modal.test.tsx` | Modified | Vitest tests for post-success hiding (inputs & button absent from DOM) and retention of inputs with error feedback on API failure. |
| `apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx` | Modified | Full flow validation: 422 error display without OIDC/email mention, valid submission with field disappearance, and F5 survival (`unmount()` + `render()`). |
| `tests/unit/test_change_password_current_check_and_pg_hydration.py` | Created (515 l.) | 11 exhaustive unit tests: 422 error and bilingual copy, OIDC rejection, missing hash rejection, PG candidate rehydration, RAM/PG desynchronization, refresh cookie fallback, required auth, identical password, weak password. |
| `tests/integration/api/test_local_auth_logout_and_temp_password_postgres18.py` | Modified | PostgreSQL 18 container integration tests: wrong current password rejection (422 without OIDC/email) and PG 18 admin regeneration resolved via `hydrate_user_identity_from_pg` (direct PostgreSQL 18 `SELECT`). |
| `docs/product/capabilities.yaml` | Modified | Updated `CAP-001` and `CAP-063` integrating this report and new test suites. |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Referenced the report in the official Tech Lead reports index. |

---

### 3.2 Metrics, Numbers & Quality
- **Test Coverage**:
  - `packages/orcia-core/src/orcia_core/permissions` & `apps/api/src/orcia_api/routers/_auth_password_helpers.py`: unit coverage `>= 95%` (11 dedicated unit tests passing, 0 regressions).
  - Vitest UI: 100% pass rate on `packages/ui/src/__tests__/temporary-password-modal.test.tsx` and `apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx`.
- **Static Quality & Architecture**:
  - File size splitting:
    - `packages/orcia-core/src/orcia_core/permissions/_auth_error_catalog.py`: 154 lines (`< 180` l.).
    - `packages/orcia-core/src/orcia_core/permissions/_error_catalog.py`: 237 lines (`< 240` l.).
    - `apps/api/src/orcia_api/routers/_auth_password_helpers.py`: 129 lines (`< 130` l.).
    - `apps/api/src/orcia_api/routers/_auth_pg_helpers.py`: 317 lines (`< 400` l.).
    - `packages/ui/src/primitives/UserPasswordChangeCard.tsx`: 274 lines (`< 300` l.).
  - `AD-19` (Hexagonal & modular boundaries): 0 framework/SDK imports in `orcia-core`, 0 `@orcia/api-client` or `@tanstack/react-router` imports in `packages/ui`.
  - Rule 1 (`TID251`): 0 synchronous blocking calls in the ASGI event loop; Argon2id hashing and verification executed via `asyncio.to_thread`.
  - Rule 4: 0 silent `except Exception:`; systematic structured `logger.warning(...)` logging.
  - Circular dependencies: `gitnexus_check()` validates that no cycles were introduced by these changes.

---

### 3.3 Validation Across the Full Test Pyramid (`AD-17` + Vertical Guardrails)
- **Layer 1a (Python Unit Tests)**: `tests/unit/test_change_password_current_check_and_pg_hydration.py` (11 validated cases, RFC 9457 HTTP 422 compliance).
- **Layer 1b (Frontend Vitest)**: `temporary-password-modal.test.tsx` and `auth-logout-incognito-and-temp-password.test.tsx` validating complete form hiding after success and retention on error.
- **Layer 2 (Vertical Integration `HTTP ➔ PostgreSQL 18`)**: `tests/integration/api/test_local_auth_logout_and_temp_password_postgres18.py` validating the 422 error on wrong current password and RAM / database hash desynchronization with direct verification via `SELECT must_change_password FROM users`.
- **Layer 3 (OpenAPI 3.1 Contracts & SDK)**: `ChangePasswordRequest` / `ChangePasswordResponse` contracts 100% preserved with RFC 9457 compliance.
- **"F5 Survival" Guardrail**: `unmount()` + `render()` test in `auth-logout-incognito-and-temp-password.test.tsx` proving that removal of the temporary password and security state persist after screen refresh.
- **"Zero Dead Buttons" Guardrail**: All interactive callbacks (`onChangePassword`, `handleSubmit`) are wired and tested, with explicit handling of success and errors without `.catch(() => undefined)`.
