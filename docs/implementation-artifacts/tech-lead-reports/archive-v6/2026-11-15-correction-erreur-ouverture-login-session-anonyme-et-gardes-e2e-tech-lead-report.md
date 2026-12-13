# Tech Lead Report — Fix `/login` Opening Error (`ERR_RESOURCE_NOT_FOUND`), Eliminate `401 /api/v1/auth/refresh` Noise & Harden E2E Guards (`4xx`/`5xx`/Alerts)

- **Reference**: `2026-11-15-correction-erreur-ouverture-login-session-anonyme-et-gardes-e2e`
- **Date**: `2026-11-15`
- **Status**: `done` (Sections 1, 2, and 3 completed; backend, TypeScript/Vitest, Playwright E2E, GitNexus, and `:8000` daemon checks verified)
- **Capability(ies)**: `CAP-001` (Auth / `/login` & session), `CAP-058` (Shell / E2E smoke)
- **Classification**: `hygiène` + `ux`

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Findings and Root Causes
1. **Immediate opening of `/login` on a red error banner `Impossible de vous connecter · ERR_RESOURCE_NOT_FOUND`**:
   - **Stale local `uvicorn` daemon (`PID 9355` on `:8000`)**: `scripts/manage.py` launched `uvicorn` without `--reload` and without an `alembic upgrade head` check. After adding `GET /api/v1/auth/public-config`, Vite (`:3100`) served the new frontend code while `:8000` returned `404` -> `ERR_RESOURCE_NOT_FOUND` (confirmed in `.orcia-run/api.log`).
   - **UI state confusion on mount (`apps/web/src/components/LoginScreenView.tsx:L108-127`)**: the `catch` block of the technical `getPublicAuthConfig()` call invoked `setLoginError(toProblemError(err))`, displaying the "Unable to sign in" banner before any user input.
   - **Risk of `/api/api/v1/...` in `resolveWebApiBaseUrl()` (`apps/web/src/stores/authSessionStore.ts:L41-48`)**: a `VITE_ORCIA_API_BASE_URL=/api` setting concatenated with paths already prefixed with `/api/v1/...` would also produce a `404 ERR_RESOURCE_NOT_FOUND`.
2. **Server warning `[WebServer] {"error_code": "ERR_AUTH_INVALID_CREDENTIALS", "status": 401, "path": "/api/v1/auth/refresh"}` in E2E logs**:
   - On initial anonymous load (without an `orcia_refresh_token` HttpOnly cookie), `hydrateSession()` (`authSessionStore.ts:L225`) directly called `POST /api/v1/auth/refresh`, systematically triggering an `HTTP 401` logged as a `warning` (`api.problem_details`) by `trace_and_error.py`, whereas in Vitest tests this route was mocked to return `HTTP 200`.
3. **Why Playwright E2E tests did not catch these errors**:
   - None of the 13 `apps/web/e2e/*.spec.ts` files visited `/login` (`11-screens-smoke-without-server-errors.spec.ts` only tested 7 already-authenticated routes).
   - `watchApiServerErrors` (`apps/web/e2e/support/apiErrors.ts:L7`) only filtered `res.status() >= 500`, ignoring all `4xx` responses (`401`, `403`, `404`, `422`), and no global assertion checked for the absence of `pageerror` or error `[role="alert"]` banners on page load.
4. **Critical `/login` redirect race during deep-link hydration (`ShellContainer.tsx` + `firstAdmin.ts`)**:
   - When running the E2E smoke test on `/cockpit` after Day 0 admin creation, `ShellContainer.tsx` triggered `dispatchNavigation("/login")` inside `useEffect` as soon as `platformAdmin` was present in `localStorage` cache and `isAuthenticated === false`, **without waiting** for `!isHydrating && !(isInitialLoading && !isAuthenticated)`. Meanwhile, `createFirstAdminViaUi` returned before the `HTTP 200` (`Set-Cookie: orcia_refresh_token`) response from `POST /api/v1/bootstrap/welcome-setup/first-admin`.

### 1.2 Volume & Architecture Decisions
- Keep `POST /api/v1/auth/refresh` as a strict `401` for explicit token renewals, and expose **`GET /api/v1/auth/session`** (`AuthSessionBootstrapResponse`, `200 OK`) for silent browser bootstrap (returning `{ authenticated: false, session: null }` and clearing any stale post-`db:reset` cookie).
- Isolate `LoginScreenView.tsx` so that `getPublicAuthConfig()` falls back safely to `LOCAL` (`console.warn`) without triggering `setLoginError`, keeping `setLoginError` strictly scoped to user submissions.
- Normalize `resolveWebApiBaseUrl()` against a redundant `/api` suffix.
- Enable a strict E2E watcher on **`status >= 400` (`4xx` + `5xx`) + `pageerror` + UI `[role="alert"]` banners** in `shell.spec.ts` and `11-screens-smoke-without-server-errors.spec.ts` (adding `/login`), then enable `--reload` + `alembic upgrade head` in `scripts/manage.py` and restart the local `:8000` instance.
- Strict compliance with the `< 400`-line limit on modified modules (`auth_policy.py`, `_auth_session_routes.py`, `authAndShell.ts`, `authSessionStore.ts`, `LoginScreenView.tsx`, `apiErrors.ts`, `11-screens-smoke-without-server-errors.spec.ts`, `shell.spec.ts`).

---

## 2. Implementation Plan

### 2.1 Alembic Migrations
- No new table required (existing `20261115_1901_platform_auth_policy_and_email_otp.py`); verify and apply `alembic upgrade head` on the local PostgreSQL database.

### 2.2 Hexagonal Core & Local Runtime
- No business domain change; add `--reload` (`--reload-dir`) and `alembic upgrade head` pre-check in `scripts/manage.py` (`start_component("api")`, disableable via `ORCIA_API_NO_RELOAD=1`), then restart the API on `:8000`.

### 2.3 FastAPI Backend & OpenAPI SDK (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/auth_policy.py`: add `AuthSessionBootstrapResponse` (`authenticated`, `session`, `trace_id`).
- `apps/api/src/orcia_api/routers/_auth_session_routes.py`: extract a shared refresh-rotation helper and add `GET /api/v1/auth/session` (`200 { authenticated: false, session: null }` response with no cookie and no `401` noise; clear stale cookie on `InvalidCredentialsError`).
- `packages/api-client/`: regenerate OpenAPI 3.1 (`0-diff`) + `getSessionBootstrap()` method in `src/domains/authAndShell.ts`.

### 2.4 Direction C SPA Interface (`apps/web/`)
- `apps/web/src/stores/authSessionStore.ts`: strip redundant `/api` suffix in `resolveWebApiBaseUrl()` and switch `hydrateSession()` to `client.getSessionBootstrap()`.
- `apps/web/src/components/LoginScreenView.tsx`: remove `setLoginError(...)` in the `getPublicAuthConfig()` `catch` block on mount.
- `apps/web/src/components/ShellContainer.tsx`: add `!isHydrating && !(isInitialLoading && !isAuthenticated)` guard on automatic redirect to `/login` to preserve direct loads / `F5` on `/cockpit`.
- `apps/web/src/__tests__/vitest.setup.ts`: add mock support for `GET /api/v1/auth/session`.

### 2.5 Testing Strategy (`AD-17`) & Anti-Regression E2E Detection
- **Layer 1 (Python & Vitest Unit Tests)**: `tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py` (`GET /api/v1/auth/session` anonymous, stale cookie `path="/api/v1/auth"`, valid cookie vs `POST /refresh` `401`); `apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx` (`resolveWebApiBaseUrl`, `hydrateSession` via `/api/v1/auth/session`, `/login` without banner when `public-config` fails, no redirect away from `/cockpit` while `isHydrating: true`).
- **Layer 5 (Playwright E2E)**: harden `apps/web/e2e/support/apiErrors.ts` (`watchUnexpectedPageAndApiErrors` capturing all `/api/*` with `status >= 400`, all `pageerror` events, plus `expectZeroVisibleErrorBanners`), synchronize `createFirstAdminViaUi` on `POST /api/v1/bootstrap/welcome-setup/first-admin` (`HTTP 200` + `Set-Cookie`), integrate into `apps/web/e2e/shell.spec.ts` (`afterEach`) and `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` with a new dedicated `/login` scenario.

---

## 3. Summary of Changes & Results

### 3.1 Inventory of Created / Modified Files

| Layer | File | Role of Change |
| --- | --- | --- |
| **Runtime CLI** | [`scripts/manage.py`](file:///home/romain/Documents/Projects/ORCIA/scripts/manage.py) | Enabled `--reload` (with `--reload-dir`, disableable via `ORCIA_API_NO_RELOAD=1`) and automatic `.venv/bin/alembic -c infra/migrations/alembic.ini upgrade head` pre-check on `api` startup. |
| **API Schemas** | [`apps/api/src/orcia_api/schemas/auth_policy.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/schemas/auth_policy.py) | Added `AuthSessionBootstrapResponse` (`authenticated`, `session`, `trace_id`). |
| **Auth Router** | [`apps/api/src/orcia_api/routers/_auth_session_routes.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/_auth_session_routes.py) | Extracted `_rotate_refresh_and_hydrate(...)` and exposed `GET /api/v1/auth/session` (`200 { authenticated: false, session: null }` without `401` noise, stale cookie purge `path="/api/v1/auth"`), while keeping `POST /api/v1/auth/refresh` at strict `401`. |
| **OpenAPI SDK** | [`packages/api-client/src/domains/authAndShell.ts`](file:///home/romain/Documents/Projects/ORCIA/packages/api-client/src/domains/authAndShell.ts) (+ `openapi.json`, `generated/`) | `0-diff` regeneration and addition of `getSessionBootstrap(): Promise<AuthSessionBootstrapResponse>`. |
| **SPA Auth Store** | [`apps/web/src/stores/authSessionStore.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/stores/authSessionStore.ts) | Anti-`/api`-suffix normalization in `resolveWebApiBaseUrl()` and switch of `hydrateSession()` to `client.getSessionBootstrap()`. |
| **Login UI** | [`apps/web/src/components/LoginScreenView.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/LoginScreenView.tsx) | `console.warn` fallback without `setLoginError` if `getPublicAuthConfig()` fails on mount. |
| **SPA Shell** | [`apps/web/src/components/ShellContainer.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/ShellContainer.tsx) | Added `!isHydrating && !(isInitialLoading && !isAuthenticated)` guard on the `/login` redirect `useEffect`. |
| **Python & SPA Tests** | [`tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py`](file:///home/romain/Documents/Projects/ORCIA/tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py), [`apps/web/src/__tests__/vitest.setup.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/vitest.setup.ts), [`apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx) | Unit coverage for `/api/v1/auth/session`, `/api` normalization, `/login` mounting without alert banner, and non-redirect from `/cockpit` during `isHydrating`. |
| **Playwright E2E Guards** | [`apps/web/e2e/support/apiErrors.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/e2e/support/apiErrors.ts), [`apps/web/e2e/support/firstAdmin.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/e2e/support/firstAdmin.ts), [`apps/web/e2e/shell.spec.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/e2e/shell.spec.ts), [`apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts) | Strict `HTTP >= 400` + `pageerror` capture, `expectZeroVisibleErrorBanners`, awaiting `200` `welcome-setup/first-admin` in `createFirstAdminViaUi`, and anonymous `/login` + admin re-login scenario. |
| **Capabilities Registry** | [`docs/product/capabilities.yaml`](file:///home/romain/Documents/Projects/ORCIA/docs/product/capabilities.yaml) | Updated `CAP-001` (`origin_ref` + added `e2e/11-screens-smoke-without-server-errors.spec.ts` to `tests`). |

### 3.2 Executed Checks & Observed Metrics

- **Python / Hygiene / Contracts**:
  - `.venv/bin/ruff format --check` (`504` files + `scripts/manage.py`): `OK`.
  - `.venv/bin/ruff check .`, `.venv/bin/mypy --strict` (`341` files), `.venv/bin/lint-imports` (`5/5` contracts kept), `lint_spine.py` (`0` alert): `OK`.
  - `.venv/bin/python scripts/export_openapi.py --check`: `OK` (`0-diff`).
  - Targeted Pytest (unit + security + PG18 `testcontainers` integration): **`93 passed`** (`test_platform_auth_policy_2fa_and_runtime_isolation.py`, `tests/security/`, `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py`) + **`2 passed`** in `tests/contract/`.
- **TypeScript (`pnpm turbo run lint typecheck test`)**:
  - **`9 successful, 9 total`**: `@orcia/ui` (`21` files / `91` tests), `@orcia/api-client` (`1` file / `8` tests), `@orcia/web` (`17` files / `92` tests).
- **Playwright E2E (`01-day0-boot-and-f5-persistence`, `shell`, `11-screens-smoke-without-server-errors`)**:
  - **`13 passed, 3 skipped (mobile-assistant project for desktop specs), 0 failed`** in `1.5m`, with **zero** `ERR_AUTH_INVALID_CREDENTIALS` warnings on `/api/v1/auth/refresh`, zero `4xx`/`5xx`, zero `pageerror`, and zero error banners across the 7 screens and `/login`.
- **GitNexus & Local Runtime**:
  - `npx gitnexus analyze` (`25,319` nodes, `44,013` edges, `1,286` flows); `impact` on `_rotate_refresh_and_hydrate` (`impactedCount: 234`, `direct: 195`, `20` processes) and `getSessionBootstrap` (`0` direct edge due to object-spread facade, caller verified in `authSessionStore.ts:L230`); `detect_changes(scope="all")`: `123` modified symbols, `71` files, `1,286` flows.
  - `.venv/bin/python scripts/manage.py restart api` on `127.0.0.1:8000` (`pid=160136`, `--reload`, `alembic upgrade head` -> `20261115_1901 (head)`).
