# 2026-11-15 — Fix for "Chargement de la session..." Hang on Port 3100 & Login / Day-0 Routing <!-- markdown-english-ignore -->

- **Date**: 2026-11-15
- **Story / Sprint Key**: `2026-11-15-correction-blocage-chargement-session-port-3100` (`Cross-Cutting Adjustment` — `main` post-`ec88587`)
- **Capability(ies)**: `CAP-001` (existing in `docs/product/capabilities.yaml`, complemented by `CAP-058` / `CAP-004`) — classification: `hygiene | ux`
- **Author / Context**: Resolution of the blank-page hang displaying `"Chargement de la session..."` observed on browser startup at `http://localhost:3100` (normal or Incognito session) following the introduction of `isHydrating: true` without an application trigger, paired with removing the `FourZoneDirectionCShell` wrapper on `/login`, removing the hardcoded cross-origin `baseUrl` in `login.tsx`, and adding a single-flight React StrictMode guard on `POST /api/v1/auth/refresh` (`FR-21`, `FR-28`, `FR-32`). <!-- markdown-english-ignore -->
- **Associated Commits**: `in progress`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Observed symptom**: Opening `http://localhost:3100` in a real browser hangs indefinitely on a white screen displaying `"Chargement de la session..."`. <!-- markdown-english-ignore -->
- **Identified root causes**:
  1. **Complete absence of calls to `hydrateSession()`**: in `apps/web/src/stores/authSessionStore.ts`, `getInitialSessionState()` initializes `isHydrating: true` whenever `isVitest` is false (real browser). Yet no component (`ShellContainer.tsx`, `useShellContainerState.ts`, `__root.tsx`, `main.tsx`) calls `hydrateSession()`. `ShellContainer.tsx` therefore permanently renders `<div data-testid="auth-hydrating-loader">Chargement de la session...</div>`.
  2. **Risk of concurrent double call under React 19 `<StrictMode>`**: without single-flight deduplication in `hydrateSession()`, a double mount in development would trigger two simultaneous requests to `POST /api/v1/auth/refresh`, causing token rotation + revocation (`HTTP 401 ERR_AUTH_TOKEN_REVOKED`). Additionally, without a safety timeout, an unavailable backend would block the screen indefinitely.
  3. **Cross-origin `baseUrl` vs Vite proxy divergence**: `apps/web/src/routes/login.tsx` uses `baseUrl = "http://localhost:8000"` while `authSessionStore.ts` and `platformSetupStore.tsx` go through `baseUrl = ""` (Vite `/api` proxy to `127.0.0.1:8000`), creating a misalignment risk for the `HttpOnly` `orcia_refresh_token` cookie (`SameSite=Lax`).
  4. **Inconsistent wrapping and fallback in `ShellContainer.tsx` / `__root.tsx`**:
     - When `!isAuthenticated && !isAdminModalOpen && pathname !== "/login"`, `ShellContainer.tsx` rendered an intermediate card whose button merely performed `history.pushState` to `/login` while ignoring credentials.
     - On `/login`, `ShellContainer.tsx` rendered the entire `FourZoneDirectionCShell` (navigation rail, 8 menus, and header bar) around the login screen.
     - During asynchronous bootstrapping (`platformSetupStore`), the initial `getAccostageStatus()` check must complete before deciding between the login screen and the Day-0 admin modal, and Day-0 First-Admin submission must directly authenticate the session without requiring a second login.

### 1.2 Exploration, GitNexus Impact Analysis, Factoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `hydrateSession` (`apps/web/src/stores/authSessionStore.ts:L188-L226`): **0 callers (`impactedCount: 0`)** across the entire repository — confirming the complete lack of a mount trigger.
  - `useAuthSessionStore` (`apps/web/src/stores/authSessionStore.ts`): **`impactedCount: 15`, `risk: CRITICAL`** (`direct: 6`, `3` impacted processes including `InnerShellContainer`, `SettingsHubView`, `SettingsIamOrganizationSection`, `5` modules: `Components`, `Workspaces`, `Primitives`, `Iam`, `Routes`).
  - `ShellContainer` (`apps/web/src/components/ShellContainer.tsx:L336-L348`): called directly by `RootLayoutComponent` in `apps/web/src/routes/__root.tsx`, delegates to `PlatformSetupProvider` and `InnerShellContainer`.
- **Factoring Opportunities & File Size Control**:
  - Extract a shared `resolveWebApiBaseUrl()` helper in `apps/web/src/stores/authSessionStore.ts` (reused by `login.tsx` and `authSessionStore.ts`) to unify `import.meta.env?.VITE_ORCIA_API_BASE_URL ?? ""` through the Vite `/api` proxy.
  - Strictly stay `< 360` lines on `ShellContainer.tsx` (currently `348` lines) and all modified files, relying on `ShellContainerModals.tsx` / `useShellContainerState.ts` if needed.
  - No new debt ticket required; the action remains targeted and hygienic on the frontend bootstrap stack.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- No schema evolution required (migrations `20261114_1802` and `20261114_1706` remain unchanged).

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No backend/core changes needed: `POST /api/v1/auth/refresh`, `POST /api/v1/auth/login/local`, `GET /api/v1/auth/me`, and `POST /api/v1/bootstrap/first-admin` already issue JWT tokens and the `orcia_refresh_token` cookie.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No API or OpenAPI schema changes; keep `@orcia/api-client` with `credentials: "include"` on `baseUrl: ""` (same-origin via Vite `/api` proxy).

### 2.4 User Interface & Experience (`apps/web/`)
- **`apps/web/src/stores/authSessionStore.ts`**:
  - Export `resolveWebApiBaseUrl()` returning `""` by default (`import.meta.env?.VITE_ORCIA_API_BASE_URL ?? ""`).
  - Add a single-flight lock `activeHydrationPromise` in `hydrateSession(options?: { force?: boolean })` to absorb `React.StrictMode` double mounts and prevent race conditions on token rotation.
  - Add a `5000 ms` safety timeout guaranteeing `isHydrating` systematically transitions to `false` in `finally` / `catch`.
- **`apps/web/src/components/platformSetupStore.tsx`**:
  - Expose an `isInitialLoading` flag (active during the initial asynchronous `getAccostageStatus()` query outside synchronous Vitest) to avoid briefly flashing `/login` instead of the Day-0 First-Admin modal.
  - Immediately authenticate `useAuthSessionStore` upon a successful `POST /api/v1/bootstrap/first-admin` if the API returns an `access_token` (or via `hydrateSession({ force: true })`).
- **`apps/web/src/routes/login.tsx`**:
  - Replace the `"http://localhost:8000"` fallback with `resolveWebApiBaseUrl()`.
  - Export a reusable standalone login component for direct mounting without the 4-zone shell.
- **`apps/web/src/components/ShellContainer.tsx`** (kept `< 360` lines):
  - Automatically call `hydrateSession()` on mount when `isHydrating` is true (`useEffect`).
  - Keep standalone rendering for `/showcase`.
  - Wait cleanly on `auth-hydrating-loader` while `isHydrating` or the initial unauthenticated accostage state is in flight.
  - Prioritize the Day-0 First-Admin flow when `!adminConfigured` (`isAdminModalOpen`).
  - For any unauthenticated user (outside Day 0), render `<LoginRouteComponent />` directly and standalone without `FourZoneDirectionCShell` (removing the silent intermediate screen) and sync URL to `/login`; if authenticated on `/login`, redirect cleanly to `/`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` + 5 Guardrails)
- **Layer 1b (`Vitest` `@orcia/web` without `isJsdom` bypass)**:
  - Extend `apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx` with explicit simulation of a real browser boot (`isHydrating: true`, `UNAUTHENTICATED_SESSION_STATE`):
    1. Incognito boot (`refresh` ➔ `401`, `adminConfigured: true`): initial presence of loader, automatic call to `/api/v1/auth/refresh`, disappearance of loader, total absence of 4-zone shell / `Romain`, real login form submission to `/api/v1/auth/login/local` (same-origin) opening the Cockpit.
    2. Authenticated reload under `<React.StrictMode>` (`refresh` ➔ `200`): single call to `POST /api/v1/auth/refresh` (single-flight verified), exit from loader, and session restoration.
    3. Logout (`Log out`): immediate return to the standalone login screen without sidebar or 4-zone header.
  - Full regression check on all 26 tests in `i18n-and-shell.test.tsx` and the rest of `@orcia/ui`, `@orcia/api-client`, `@orcia/web` + Python anti-patterns audit (`test_codebase_architectural_anti_patterns_audit.py`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Type | Summary Description | Lines |
| :--- | :--- | :--- | :---: |
| `apps/web/src/stores/authSessionStore.ts` | Modified | Export of `resolveWebApiBaseUrl()`, single-flight `activeHydrationPromise` lock against React `StrictMode`, 5s timeout, and `isHydrating = false` guarantee in `finally`. | 285 |
| `apps/web/src/components/LoginScreenView.tsx` | Created | Reusable standalone login view decoupled from root routing (`onAuthenticated`, same-origin `/api` requests via Vite proxy). | 133 |
| `apps/web/src/routes/login.tsx` | Modified | Clean re-export of `LoginRouteComponent` / `LoginScreenView` with no circular dependency. | 17 |
| `apps/web/src/components/ShellAuthFallbackView.tsx` | Created | Dedicated `ShellHydratingLoaderView` (`auth-hydrating-loader`) components and standalone login screen rendering. | 26 |
| `apps/web/src/components/ShellContainer.tsx` | Modified | Automatic trigger of `hydrateSession()` on mount if `isHydrating`, `/showcase` bypass, Day-0 priority, standalone rendering without 4-zone shell for unauthenticated & `/login`, redirect `/` after authentication. | 343 |
| `apps/web/src/components/platformSetupStore.tsx` | Modified | Exposure of `isInitialLoading` (5s timeout) coordinated with `ShellContainer`, and automatic authentication of Day-0 First-Admin after `POST /api/v1/bootstrap/first-admin`. | 1282 (legacy) |
| `apps/web/src/__tests__/vitest.setup.ts` | Modified | `setVitestMockRefreshFails` helper allowing simulation of a missing session or 401 on `/api/v1/auth/refresh`. | 1530 |
| `apps/web/src/__tests__/auth-logout-incognito-and-temp-password.test.tsx` | Modified | 3 regression tests simulating real browser startup (`isHydrating: true`), `React.StrictMode` single-flight, and logout to standalone login screen. | 237 |
| `docs/product/capabilities.yaml` | Modified | Linked report to `CAP-001` (`origin_ref`). | — |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Indexed this Tech Lead report. | — |

### 3.2 Metrics, Test Results & Quality
- **Vitest `@orcia/web` Tests**: `16 passed (16 files)` | **`84 passed (84 tests)`**, including:
  - `auth-logout-incognito-and-temp-password.test.tsx`: **6/6 passed** (real browser boot from `isHydrating: true`, single `StrictMode` single-flight call, same-origin login, logout without 4-zone shell)
  - `i18n-and-shell.test.tsx`: **26/26 passed**
  - `orcia-showcase-site.test.tsx`: **2/2 passed**
  - `zero-dead-buttons-and-silent-catches-audit.test.tsx`: **7/7 passed**
- **Turborepo Monorepo (`pnpm turbo run lint typecheck test`)**: **9/9 tasks successful**.
- **Python Quality & Architecture Checks**:
  - `.venv/bin/pytest tests/unit/test_codebase_architectural_anti_patterns_audit.py -q`: **4/4 passed**.
  - `.venv/bin/ruff check . && .venv/bin/ruff format --check .`: **All checks passed** (`766` formatted files).
  - `.venv/bin/lint-imports`: **5/5 contracts kept, 0 broken**.
  - `pnpm site:sync && pnpm site:check`: Manifest synchronized and validated.
- **File Sizes**: all created or refactored application files (`authSessionStore.ts` 285 l., `LoginScreenView.tsx` 133 l., `login.tsx` 17 l., `ShellAuthFallbackView.tsx` 26 l., `ShellContainer.tsx` 343 l.) strictly respect `< 360` lines (progressive splitting of legacy store `platformSetupStore.tsx` remains a future hygiene item).

### 3.3 Validation & Test Procedure Across the Full Pyramid (`AD-17` + 5 Guardrails)
- **Layer 1b — Vitest without `isJsdom` bypass (`auth-logout-incognito-and-temp-password.test.tsx`)**:
  - Simulation of a non-Vitest browser load (`isHydrating: true`, `UNAUTHENTICATED_SESSION_STATE`): verification of initial rendering of the `"Chargement de la session..."` loader, automatic call to `POST /api/v1/auth/refresh`, loader disappearance after `401` failure, absence of 4-zone rail / hardcoded identity, then login via `/api/v1/auth/login/local` unlocking the Cockpit. <!-- markdown-english-ignore -->
  - Simulation of a reload under `<React.StrictMode>` with valid cookie (`200`): verification that a single `POST /api/v1/auth/refresh` call is issued (`activeHydrationPromise`) and that the user session is restored.
  - Simulation of clicking `Log out`: `POST /api/v1/auth/logout` call and immediate return to the standalone login screen.
- **Anti-patterns & catalog audit**:
  - Zero hardcoded `http://localhost:8000` on the frontend (`resolveWebApiBaseUrl()` points to `""` + Vite `/api` proxy).
  - `pnpm site:sync && pnpm site:check` synchronization validated after updating reports and capabilities.
