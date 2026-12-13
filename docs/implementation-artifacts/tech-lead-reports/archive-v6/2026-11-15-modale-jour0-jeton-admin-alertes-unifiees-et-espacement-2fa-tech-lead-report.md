# 2026-11-15 — Fix Day 0 Modal, Admin Bearer Token (`ERR_AUTH_REQUIRED`), Design System Alert Consolidation (`OrciaAlertBanner`), 2FA Spacing & Day 0 Cockpit Action Item

- **Date**: 2026-11-15
- **Story / Sprint Key**: `2026-11-15-modale-jour0-jeton-admin-alertes-unifiees-et-espacement-2fa` (`Cross-Cutting Auth / UX / Design System Adjustment`)
- **Capability(ies)**: `CAP-001`, `CAP-004`, `CAP-051`, `CAP-054`, `CAP-058`, `CAP-060` — classification: `ux | hygiène | feature`
- **Author / Context**: Post-merge `ef8e2bc` user requests (with UX Sally 🎨 and Tech Lead review):
  1. Fix the full-screen (`100%`) width of the Day 0 modal (`FirstBootAdminSetupModal`) after `pnpm db:reset` and avoid rendering the duplicate `/login` form behind it.
  2. Archive the Day 0 Cockpit reference screenshot and create a dedicated `action_item` (`UX-COCKPIT-DAY0-01`) for its later full redesign (without touching the Cockpit in this pass).
  3. Explain and fix the `Connectez-vous pour accéder à cette ressource.` (`ERR_AUTH_REQUIRED`) error visible in `Configuration` (`Organization`, `Accounts & Permissions`, `Authentication`, `Connectors`) and in `Cockpit` even when the user is already signed in as `PLATFORM_ADMIN` (`Romain Esnault`), then unify the 3 divergent alert styles around `<OrciaAlertBanner />` (`@orcia/ui`).
  4. Fix insufficient spacing on the `Code de vérification à 6 chiffres (mode Local)` group in the `Authentication` tab (`PlatformAuthSettingsCard`).
- **Associated Commits**: *Local uncommitted changes (ready for review/commit)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Point 1 — Overly wide Day 0 modal (`FirstBootAdminSetupModal`)**:
   - On `http://localhost:3100/login` after `pnpm db:reset`, the `first-boot-admin-setup-modal` spans `100%` of the viewport width.
   - Root cause: `apps/web/vite.config.ts` does not use a Tailwind JIT compiler; all utility classes are declared statically in `packages/ui/src/styles/tokens.css`. `FirstBootAdminSetupModal.tsx` applies `className="w-full max-w-md rounded-xl border p-6 shadow-xl space-y-4"`, yet `.max-w-md` (as well as `.max-w-lg`, `.p-6`) are absent from `tokens.css`. Only `.w-full { width: 100%; }` applies, stretching the box across the entire width. Furthermore, when landing on `/login` on Day 0, `LoginScreenView` renders the `/login` form behind the modal.
2. **Point 2 — Full review of the Day 0 Cockpit screen (to be scheduled later)**:
   - After creating the first Platform Administrator, the Day 0 Cockpit stacks more than 6 banners/cards (`Accostage 1/6` stuck on "Create the Administrator account", shortcuts, empty state, violet `HumanLedAnchorCard` and amber demo `ArbitrationTieBreakCard`, orange error banner), violating the Direction C sobriety in `DESIGN.md`.
   - User decision: immediately record an `action_item` (`UX-COCKPIT-DAY0-01`) in `docs/implementation-artifacts/sprint-status.yaml` with the reference screenshot stored under `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/screenshots/`, without modifying functional Cockpit code in this batch.
3. **Point 3 — `ERR_AUTH_REQUIRED` while already logged in as `PLATFORM_ADMIN` + 3 incompatible alert styles**:
   - **Dual root cause of `ERR_AUTH_REQUIRED`**:
     - *Frontend*: `packages/api-client/src/helpers.ts` only adds the `Authorization: Bearer ...` header if `options.accessToken` is supplied. Before hardening `36299c5`, dev impersonation masked the missing token by silently falling back to the fictional persona `marc`. Now (`0` fictional personas), 8 `apps/web` bridges/components (`orgUnitsApiBridge.ts`, `iamApiBridge.ts`, `SettingsAuthenticationSection.tsx`, `EnterpriseConnectorsSettingsSection.tsx`, `aiModelsApiBridge.ts`, `platformSetupStore.tsx`, `CockpitHumanLedGovernanceSection.tsx`, `GatesAdaptiveHumanReviewSection.tsx`) call `createOrciaApiClient(...)` without passing `accessToken` from `useAuthSessionStore`, systematically triggering `HTTP 401 ERR_AUTH_REQUIRED`; a mount race can also happen before `hydrateSession()` completes during an `F5` reload.
     - *Backend*: `AuthAndOrganizationService` stores users in `self._users_by_id` in RAM. With `uvicorn --reload` (or multi-worker), every reload resets `_users_by_id` to `{}` even though the account (`Romain Esnault`) is persisted in PostgreSQL `users` and the browser holds a valid JWT (`access_token` / `orcia_refresh_token` cookie), causing `404 ResourceNotFoundError` / silent logout.
   - **Alert heterogeneity**: `SettingsOrganizationUnitsBlock` renders an `amber` (orange) tone with a manual icon for a blocking error; `IamAccountsDirectoryCard` renders `<OrciaAlertBanner tone="crimson">` without an icon; `PlatformAuthSettingsCard` uses a custom white `<div>` with a red border and an appended technical suffix `(ERR_AUTH_REQUIRED)`; `EnterpriseConnectorsSettingsSection` injects inline `rgba(...)`; `BiModeLoginView` uses another ad-hoc `<div>`.
4. **Point 4 — Spacing of `Code de vérification à 6 chiffres (mode Local)` (Sally 🎨)**:
   - In `PlatformAuthSettingsCard.tsx`, the `space-y-5` class on the container and `border-t pt-4` on `auth-local-2fa-config` are missing from the static `tokens.css` stylesheet (`margin-top: 0`, `padding-top: 0`), sticking the divider line and uppercase heading directly beneath the `LOCAL` / `SSO` cards.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "ORCIA"`, `direction: "upstream"`)**:
  - `OrciaAlertBanner` (`packages/ui/src/primitives/DesignSystemControls.tsx:L287`): `195` direct callers (`d=1`), `234` total impacted (`CRITICAL`, `20` processes / `16` modules). Strictly backward-compatible prop update.
  - `createOrciaApiClient` (`packages/api-client/src/index.ts:L56`) & `createRequestJson` (`packages/api-client/src/helpers.ts:L69`): `195` / `234` (`CRITICAL`). Adding `registerDefaultAccessTokenProvider` centrally secures 100% of `apps/web` calls without duplicating store wiring in every component.
  - `resolve_request_user` (`apps/api/src/orcia_api/routers/_auth_token_issuer.py:L29`): `195` / `234` (`CRITICAL`). Enhanced without breaking its synchronous signature via an upstream PostgreSQL rehydration middleware/guard for valid JWTs missing from RAM.
- **Exploration & Line-Count Check of Targeted Files (`< 350–400` lines)**:
  - `ShellContainer.tsx` (`365` L): minor targeted change (zero massive inline additions; keeps `four-zone-direction-c-shell` on Day 0 for `e2e/shell.spec.ts` compliance).
  - `PlatformAuthSettingsCard.tsx` (`388` L): replacing custom alert `<div>` elements with `<OrciaAlertBanner>` slims down the file while staying `< 400` lines.
  - `EnterpriseConnectorsSettingsSection.tsx` (`394` L): removing the two `rgba(...)` `<div>` blocks in favor of `<OrciaAlertBanner>` brings the file under `385` lines and removes inline colors outside `tokens.css`.
  - All other targeted files (`FirstBootAdminSetupModal.tsx` `266` L, `DesignSystemControls.tsx` `304` L, `BiModeLoginView.tsx` `304` L, `helpers.ts` `116` L, `authSessionStore.ts` `299` L) are under `320` lines.
- **Refactoring Opportunities & Technical Debt**:
  - **DRY Auth Client**: `registerDefaultAccessTokenProvider` in `@orcia/api-client` + `!isHydrating` guard in consuming sections permanently eliminates the entire class of forgotten `accessToken` bugs.
  - **DRY Design System Alerts**: Unification of all alerts onto `<OrciaAlertBanner />` (`tokens.css` + `DesignSystemControls.tsx`) with automatic semantic icon, Direction C `3px solid` side accent, `title` slot, optional monospace `code`, and `action`.
  - **Debt ticket created**: `UX-COCKPIT-DAY0-01` (`P1`) in `docs/implementation-artifacts/sprint-status.yaml` with visual archive `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/screenshots/2026-11-15-cockpit-jour0-revue-ux-reference.jpg`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No Alembic migration required: the `users`, `platform_auth_settings`, `org_units`, `iam_accounts`, and `enterprise_connectors` tables already exist and contain the necessary columns (`load_auth_candidate_by_id_from_postgres18` is already available in `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_local_auth.py`).

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`)
- Added clean public methods to `AuthAndOrganizationService` (`packages/orcia-core/src/orcia_core/permissions/service.py`) (`has_user_in_memory(user_id: str) -> bool`, `verify_access_token_claims(bearer_token: str) -> TokenClaims`) to prevent any external access to private `_users_by_id` / `_jwt_manager` attributes during PostgreSQL rehydration, while maintaining `0` framework dependencies in `orcia_core`.

### 2.3 Backend API, Security & Contracts Layer (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` & `apps/api/src/orcia_api/main.py`:
  - Added an asynchronous ASGI rehydration-on-RAM-miss middleware (`rehydrate_authenticated_user_from_pg_middleware`): if a request carries `Authorization: Bearer <jwt>`, the JWT passes signature + `boot_epoch`, the user is not in memory (`not auth_svc.has_user_in_memory(claims.sub)`), and a PostgreSQL engine is attached (`app.state.db_engine`), load via `load_auth_candidate_by_id_from_postgres18` and register if `candidate.is_active`; structured `get_logger` logging with no silent `except Exception: pass`.
- `packages/api-client/src/helpers.ts` & `packages/api-client/src/index.ts`:
  - Added `getAccessToken?: () => string | null | undefined` to `OrciaApiClientOptions` and exported `registerDefaultAccessTokenProvider(...)`.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/styles/tokens.css`:
  - Declared missing static utilities (`.max-w-sm`, `.max-w-md`, `.max-w-lg`, `.max-w-xl`, `.max-w-2xl`, `.space-y-5`, `.space-y-6`, `.pt-3`, `.pt-4`, `.pt-5`, `.pt-6`, `.mt-5`, `.mt-6`, `.mb-4`, `.p-5`, `.p-6`, `.gap-5`, `.gap-6`) and uniform redesign of `.orcia-ds-alert*` (`1px` border + `3px` Direction C side bar, light/dark theme contrast).
- `packages/ui/src/primitives/DesignSystemControls.tsx`:
  - Backward-compatible enhancement of `<OrciaAlertBanner>` (automatic `role` `"alert"` for `"crimson"` and `"status"` otherwise, automatic semantic `<OrciaIcon />` unless `hideIcon`, `title`, `code`, `action`).
- `apps/web/src/components/FirstBootAdminSetupModal.tsx` & `apps/web/src/features/auth/LoginScreenView.tsx`:
  - Width constraint `max-w-lg` + centered `maxWidth: "min(520px, calc(100vw - 2rem))"`; on `/login` on Day 0 (`platformAdmin === null`), removed the duplicate login form behind the modal (while keeping `FourZoneDirectionCShell` mounted for `e2e/shell.spec.ts` invariants).
- `apps/web/src/stores/authSessionStore.ts` & Settings / Cockpit / Gates screens:
  - Wired `registerDefaultAccessTokenProvider(() => useAuthSessionStore.getState().accessToken)`; wait for hydration completion (`!isHydrating`) and cleanly re-fetch when `accessToken` becomes available on `F5`.
  - Replaced all heterogeneous alert styles (`SettingsOrganizationUnitsBlock.tsx` in `crimson`, `IamAccountsDirectoryCard.tsx`, `PlatformAuthSettingsCard.tsx`, `SettingsAuthenticationSection.tsx` without raw concatenated `(ERR_...)` suffix, `EnterpriseConnectorsSettingsSection.tsx` without `rgba(...)`, `BiModeLoginView.tsx` preserving `data-testid="login-rfc9457-error"`).
  - In `PlatformAuthSettingsCard.tsx`, vertical breathing room (`space-y-6`, `mt-6 pt-5 border-t space-y-3`, spaced title `mb-3`) for `Code de vérification à 6 chiffres (mode Local)`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a & 1b (`pytest` / `Vitest`)**:
  - `@orcia/api-client` unit tests (`registerDefaultAccessTokenProvider`), `@orcia/ui` (`OrciaAlertBanner` 4 tones/roles/icons + `PlatformAuthSettingsCard` spacing and alerts), `@orcia/web` (bounded `FirstBootAdminSetupModal` width + automatic `Bearer` header and `F5` survival on Settings without `ERR_AUTH_REQUIRED`), and Python unit tests on `has_user_in_memory` / `verify_access_token_claims`.
- **Layer 2 (`HTTP FastAPI ➔ PostgreSQL 18` `testcontainers`)**:
  - Integration test proving that after clearing `auth_svc` RAM (simulating `uvicorn --reload`), a valid JWT for an admin present in the `users` table automatically rehydrates the user and returns `HTTP 200` on `/api/v1/org-units` and `/api/v1/settings/authentication`.
- **Layer 3 (`OpenAPI 3.1`, `lint-imports`, `lint_spine.py`)** & **Security Layer (`tests/security/`)**:
  - Zero regression on anti-spoofing / revocation / `boot_epoch` tests.
- **Layer 5 (`Playwright E2E`)**:
  - Execution of `e2e/shell.spec.ts`, `e2e/01-day0-boot-and-f5-persistence.spec.ts`, `e2e/11-screens-smoke-without-server-errors.spec.ts` on the isolated stack without touching local user data.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Table of Created and Modified Files

| File | Type | Lines | Description of Changes |
| :--- | :--- | :---: | :--- |
| `packages/ui/src/styles/tokens.css` | Modified | 1014 | Added missing static utilities (`.max-w-sm` to `2xl`, `.space-y-5/6`, `.gap-6`, `.px-5/6`, `.py-5/6`, `.pt-3/4/5/6`, `.mt-5/6`, `.mb-4`) + uniform `.orcia-ds-alert*` redesign (Direction C with `3px solid` side accent and light/dark compatibility). |
| `packages/ui/src/primitives/DesignSystemControls.tsx` | Modified | 344 | 100% backward-compatible enhancement of `OrciaAlertBanner` (4 tones, automatic `check`/`warning`/`cross`/`infoSymbol` icons, auto `"alert"` vs `"status"` role, `title`, `code`, `action` slots). |
| `packages/ui/src/primitives/PlatformAuthSettingsCard.tsx` | Modified | 377 | Unified alerts (`auth-smtp-status-badge`, `auth-save-feedback`), `space-y-6` container, 2FA spacing `mt-6 pt-5 border-t space-y-3` with `block mb-3` title. Controlled size (< 390 L). |
| `packages/ui/src/primitives/BiModeLoginView.tsx` | Modified | 299 | Migrated custom RFC 9457 error banner to `<OrciaAlertBanner tone="crimson" role="alert">` preserving `data-testid="login-rfc9457-error"`. |
| `packages/api-client/src/helpers.ts` | Modified | 129 | Added `getAccessToken?: () => string | null | undefined`, `registerDefaultAccessTokenProvider`, and dynamic `Authorization: Bearer <token>` header injection. |
| `packages/api-client/src/index.ts` | Modified | 71 | Exported `registerDefaultAccessTokenProvider`. |
| `apps/web/src/stores/authSessionStore.ts` | Modified | 301 | Registered `registerDefaultAccessTokenProvider(() => useAuthSessionStore.getState().accessToken)` on load. |
| `apps/web/src/components/FirstBootAdminSetupModal.tsx` | Modified | 268 | Bounded width constraint `max-w-lg` and centered `maxWidth: "min(520px, calc(100vw - 2rem))"`. |
| `apps/web/src/components/LoginScreenView.tsx` | Modified | 309 | Hid duplicate `/login` form when `platformAdmin === null` on Day 0. |
| `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` | Modified | 323 | `!isHydrating` guard and alert migration to `<OrciaAlertBanner tone="crimson" role="alert">`. |
| `apps/web/src/routes/SettingsIamOrganizationSection.tsx` | Modified | 331 | `!isHydrating` guard and access token reactivity on F5. |
| `apps/web/src/features/admin/auth/SettingsAuthenticationSection.tsx` | Modified | 221 | `!isHydrating` guard, removed raw concatenated `(${errorCode})` suffix. |
| `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx` | Modified | 383 | `!isHydrating` guard and replacement of `rgba(...)` banners with `<OrciaAlertBanner>`. Reduced to 383 L (< 390 L). |
| `apps/web/src/routes/SettingsAiModelsSection.tsx` | Modified | 364 | `!isHydrating` guard and JWT reactivity on reload. |
| `apps/web/src/routes/SettingsAiModelsQuickForm.tsx` | Modified | 365 | Migrated test result to `<OrciaAlertBanner>` preserving `data-testid="llm-connection-test-result"` and `data-ok`. |
| `apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx` | Modified | 379 | `!isHydrating` guard and consolidated error banner on `<OrciaAlertBanner tone="crimson">`. |
| `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` | Modified | 337 | `!isHydrating` guard and JWT reactivity. |
| `packages/api-client/src/__tests__/default-access-token-provider.test.ts` | Created | 134 | 5 unit tests verifying automatic Bearer injection, `options.accessToken` precedence, and deactivation. |
| `packages/ui/src/__tests__/alert-banner-and-auth-spacing.test.tsx` | Created | 178 | 3 unit tests verifying the 4 tones, ARIA roles, automatic icons, action slot, and Direction C `PlatformAuthSettingsCard` spacing. |
| `apps/web/src/__tests__/day0-modal-and-settings-auth-token-wiring.test.tsx` | Created | 209 | 3 tests verifying bounded Day 0 width, absence of duplicate `/login` form, and automatic `Authorization: Bearer` sending on Settings. |
| `packages/orcia-core/src/orcia_core/permissions/service.py` | Modified | 352 | Public methods `has_user_in_memory`, `verify_access_token_claims`, `verify_refresh_token_claims` and DRY refactoring without private access. |
| `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` | Modified | 336 | `user_identity_from_candidate`, `rehydrate_user_from_pg_by_id` (via `engine.connect()` + coroutine guard), `rehydrate_bearer_subject_from_pg_if_missing`. |
| `apps/api/src/orcia_api/routers/_auth_session_routes.py` | Modified | 237 | PostgreSQL 18 pre-rehydration in `_rotate_refresh_and_hydrate` before `svc.refresh_session` (`/session` and `/refresh`). |
| `apps/api/src/orcia_api/main.py` | Modified | 154 | HTTP middleware `bearer_auth_rehydration_middleware` within the W3C trace context. |
| `tests/unit/test_auth_pg_rehydration_after_reload.py` | Created | 218 | Unit tests (3 tests) for JWT claims verification on empty RAM cache and PG 18 rehydration/deactivation. |
| `tests/integration/api/test_auth_pg_rehydration_postgres18.py` | Created | 197 | PostgreSQL 18 `testcontainers` vertical test verifying survival of `/auth/session`, `/org-units`, and `/settings/authentication` after RAM wipe. |
| `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/screenshots/2026-11-15-cockpit-jour0-revue-ux-reference.jpg` | Created | — | Reference visual archive for the future Day 0 Cockpit UX review (`UX-COCKPIT-DAY0-01`). |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | — | Added `UX-COCKPIT-DAY0-01` `action_item` (`P1`, `status: open`) without modifying Cockpit code. |
| `docs/product/capabilities.yaml` & `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | — | Updated `CAP-001`, `CAP-058`, `CAP-060` and indexed the report. |

### 3.2 Automated Verification Results (5 `AD-17` Layers)

- **Turbo Typecheck & Linter** (`pnpm turbo run lint typecheck`):
  - `Tasks: 9 successful, 9 total` (`@orcia/api-client`, `@orcia/ui`, `@orcia/web` — 0 errors, 0 boundary violations).
- **Monorepo Vitest Tests** (`pnpm turbo run test`):
  - `@orcia/api-client`: 2 files, 13/13 tests passed (**100%**)
  - `@orcia/ui`: 22 files, 94/94 tests passed (**100%**)
  - `@orcia/web`: 18 files, 95/95 tests passed (**100%**)
  - Total: **42 test files, 202 tests passed successfully**.
- **Python Static Quality, Architecture & Typing**:
  - `.venv/bin/ruff check packages apps tests infra`: `All checks passed!` (note: out-of-scope `scripts/audit_code.py` is untracked)
  - `.venv/bin/ruff format --check packages apps tests infra`: `505 files already formatted`
  - `.venv/bin/lint-imports`: `Contracts: 5 kept, 0 broken` (`384 files, 2399 dependencies`)
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 341 source files`
  - `lint_spine.py`: `{"ok": true, "total_findings": 0}`
- **Python Tests (Unit, Security & Vertical PG18 `testcontainers` Integration)**:
  - 9 auth / security / PG18 rehydration suites (`test_auth_pg_rehydration_after_reload.py`, `test_platform_auth_policy_2fa_and_runtime_isolation.py`, `test_permissions_and_auth.py`, `test_smtp_otp_and_sql_auth_adapters.py`, `test_temp_password_and_local_iam_auth.py`, `test_api_security_baseline.py`, `test_auth_pg_rehydration_postgres18.py`, `test_platform_auth_modes_2fa_and_local_isolation_postgres18.py`, `test_local_auth_logout_and_temp_password_postgres18.py`): **54 tests passed (100%, `0` coroutine warnings)**; targeted coverage: `main.py` **100%**, `orcia_core/permissions/service.py` **95%**.
  - On global run `tests/unit tests/security tests/evals`: the only 2 observed failures relate to pre-existing documented debt `DEBT-ORCH-VOCAB-01` (`test_ac_e2`, `test_ac_f2`; overall `orcia-core` coverage at `85.35%` without `tests/integration/`).
- **Playwright E2E Tests (Isolated Ephemeral Stack Ports `3101`/`8100`)**:
  - `e2e/shell.spec.ts`, `e2e/01-day0-boot-and-f5-persistence.spec.ts`, `e2e/11-screens-smoke-without-server-errors.spec.ts`: **13 passed, 3 skipped** (desktop-only tests skipped on mobile-companion), `0` HTTP `4xx`/`5xx` errors, `0` unexpected error banners.
- **GitNexus & Showcase Catalog**:
  - `npx gitnexus analyze` (`25,426` nodes, `44,317` edges, `389` clusters, `1,290` flows) and `gitnexus detect_changes` (`36` modified symbols across `32` files, `1,290` impacted processes).
  - `pnpm site:sync && pnpm site:check`: `57/57` live capabilities reference at least one test, manifest and catalog synchronized.
- **Line Count & Design System Rules**:
  - `EnterpriseConnectorsSettingsSection.tsx` (`383` L) and `PlatformAuthSettingsCard.tsx` (`377` L) both $< 390$ L.
  - Zero `@tanstack/react-router` or `@orcia/api-client` imports in `packages/ui`, zero hex/rgba colors outside `tokens.css`, violet `#6D28D9` exclusively reserved for `HumanLedAnchorCard`, 100% of `data-testid` attributes preserved.
