# Tech Lead Report — Exclusive Authentication Policy (`LOCAL` vs `SSO`), Configurable Two-Factor Authentication (`NONE | EMAIL_OTP | TOTP`), `PLATFORM_ADMIN` Settings Visibility & Complete Local Instance / Test Isolation

- **Reference**: `2026-11-15-politique-authentification-exclusive-2fa-et-isolation-locale`
- **Date**: `2026-11-15`
- **Status**: `done`
- **Capability(ies)**: `CAP-001` (Auth / `/login`), `CAP-054` (Connectors / `SMTP_MAIL`), `CAP-058` (Settings Hub `/settings` & `Authentication` tab reserved for `PLATFORM_ADMIN`), `CAP-060`, `CAP-100`
- **Classification**: `feature` + `hygiène` + `ux`

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Findings and Root Cause
An audit of the login flow (`/login`), settings (`/settings`), and server bootstrap revealed 5 structural drifts:
1. **Hardcoded dual mode on `/login` (`BiModeLoginView`)**: The screen unconditionally displayed both the organizational SSO button AND the local login accordion, with the generic subtitle "Sign in with your organization's single account or with your local account".
2. **Fake SSO auto-login as "Marc"**: Clicking "Sign in with organization account (SSO)" in `apps/web/src/components/LoginScreenView.tsx` sent hardcoded `{ oidc_subject: "oidc|marc-lead" }`, served without any SQL query by the RAM singleton `AuthAndOrganizationService` (`build_default_auth_and_org_service()` in `core_and_lifespan.py`), which created 5 fictional personas (`Karim`, `Claire`, `Marc`, `Nadia`, `Partenaire`) when starting the real FastAPI server. Failure to propagate `platform_role` in `LoginScreenView.tsx` also downgraded `Marc` (`TEAM_LEAD`) to the UI label `Contributor`.
3. **Ambiguous and unguided "6-digit verification code" field**: Always shown in the local accordion without explaining its delivery channel (`EMAIL_OTP` vs `TOTP`), ignored by the real PostgreSQL 18 path (`authenticate_via_postgres18`), and only client-side filtered for `"000000"`.
4. **Platform Settings organization and visibility**: The tab was still named "Connectors & SSO", there was no dedicated **"Authentication"** tab, and the `Configuration` sidebar entry as well as `/settings` were not strictly restricted to `PLATFORM_ADMIN`.
5. **Risk of local instance pollution**: Even though integration tests (`testcontainers`) and Playwright E2E tests (`e2e_stack.py`, ports `8100`/`3101`) already run against an isolated database, standard local startup injected RAM personas and exposed seed scripts (`pnpm db:seed`) with no confirmation lock and no `localStorage` invalidation upon `pnpm db:reset`.

### 1.2 Architecture Decisions & Target Business Rules
1. **Exclusive authentication mode (`LOCAL` or `SSO`)**:
   - Persisted in PostgreSQL 18 in the singleton table `platform_auth_settings` (`singleton_key = 'GLOBAL'`, Day 0 default = `auth_mode = 'LOCAL'`, `two_factor_mode = 'NONE'`).
   - `/login` queries `GET /api/v1/auth/public-config` (anonymous, leaks no OIDC or SMTP secrets) and displays **only** the configured form with an adapted subtitle (`FR`/`EN`).
   - The backend strictly rejects any attempt on the disabled mode (`HTTP 403 ERR_LOCAL_AUTH_DISABLED` or `ERR_SSO_AUTH_DISABLED`). A Break-Glass CLI script (`infra/scripts/maintenance/10_reset_auth_mode_local.py`) allows reverting to `LOCAL + NONE` in case of SSO misconfiguration.
2. **Configurable two-factor authentication in `LOCAL` mode (`NONE` | `EMAIL_OTP` | `TOTP`)**:
   - **`NONE`**: 1-step authentication (email + password only, 6-digit field hidden).
   - **`EMAIL_OTP`**: 2-step authentication. After a valid step 1, generates a 6-digit code (`secrets.randbelow`), stores it hashed (`SHA-256` + salt) in `auth_login_challenges` (`300s` TTL, max 5 attempts), and sends it via an active `enterprise_connectors` connector of type **`SMTP_MAIL`** (`asyncio.to_thread` + `smtplib` without blocking the ASGI event loop). Step 2 explicitly displays the masked recipient email address and offers a resend action. Activation is blocked (`HTTP 422 ERR_AUTH_SMTP_CONNECTOR_REQUIRED`) until an active `SMTP_MAIL` connector is configured.
   - **`TOTP`**: 2-step authentication (RFC 6238 via `TotpManager`). If `users.totp_enabled == FALSE`, step 2 enters `TOTP_ENROLL`: generates an encrypted ephemeral secret, displays the `otpauth://` link + formatted Base32 key + copy button + explanation of 30-second rotation in the authenticator app; the first valid code sets `users.totp_enabled = TRUE` and saves `totp_secret_encrypted` in the database. Subsequent logins enter the `TOTP` step.
3. **`/settings` reorganization & strict `PLATFORM_ADMIN` isolation**:
   - New **`Authentication`** tab (`?tab=authentication`) containing the exclusive `LOCAL` vs `SSO` selector, 2FA selector (`NONE | EMAIL_OTP | TOTP`) with channel explanation text, `SMTP_MAIL` status/link to `Connectors`, and OIDC form (`issuer_url`, `client_id`, `client_secret`, `scopes`, `redirect_uri`) protected by SSRF guardrail + `Test OIDC` button (`discover` via `request.app.state.http_client`).
   - Tab "Connectors & SSO" renamed **`Connectors`**, extended with `SMTP_MAIL` (`smtp://` / `smtps://` allowed only for `SMTP_MAIL` while maintaining metadata/link-local SSRF blocking).
   - The `Configuration` sidebar menu entry and admin access to `/settings` are visible and accessible exclusively to holders of the effective `PLATFORM_ADMIN` role (with strict `READ_ONLY_OBSERVER` `HTTP 403` rejection).
4. **Permanent Local Runtime vs Test Isolation**:
   - `build_default_auth_and_org_service(seed_reference_personas=should_seed_test_personas_in_memory())`: `0` fictional personas injected into RAM on standard FastAPI boot; personas preserved only under `PYTEST_CURRENT_TEST` or `ORCIA_E2E_SEED_FIXTURES=1` / `ORCIA_SEED_TEST_PERSONAS=1`.
   - Permanent removal of the `oidc|marc-lead` fallback and the fake `"000000"` block in `LoginScreenView.tsx`.
   - Renamed `pnpm db:seed` -> `pnpm db:seed:demo` and added `--confirm-demo-seed` lock on demo seed CLIs (without breaking Python functions imported by `test_real_containers.py`).
   - Propagated `boot_epoch` in `GET /api/v1/bootstrap/status` and `GET /api/v1/auth/public-config`, reset by `pnpm db:reset`, to automatically invalidate stale browser `localStorage` keys.

### 1.3 Volume & Planned Refactoring
- Extracted passthrough routes out of `apps/api/src/orcia_api/routers/auth.py` (`321` lines) into `_auth_passthrough_routes.py` to keep `auth.py < 260` lines.
- Created focused modules `< 300` lines (`auth_policy.py`, `sql_auth_policy_and_challenges.py`, `smtp_otp_delivery.py`, `auth_settings.py`, `LoginTwoFactorStepPanel.tsx`, `PlatformAuthSettingsCard.tsx`, `SettingsAuthenticationSection.tsx`).
- Strict compliance with hexagonal boundaries `AD-19` (`lint-imports`): zero `_internal` imports from `apps/api`, zero framework SDKs in `orcia_core/permissions`, zero router/api-client imports in `packages/ui`.

---

## 2. Implementation Plan

### 2.1 Alembic Migrations (`infra/migrations/versions/`)
- Revision `20261115_1901_platform_auth_policy_and_email_otp.py` (chained on `down_revision = "20261114_1706"`, reversible raw SQL `upgrade`/`downgrade`):
  - Created `platform_auth_settings` (singleton `UNIQUE` constraint, `CHECK auth_mode IN ('LOCAL', 'SSO')`, `CHECK two_factor_mode IN ('NONE', 'EMAIL_OTP', 'TOTP')`, OIDC config + encrypted secret, `boot_epoch UUID NOT NULL`) with idempotent insertion of the default `GLOBAL` row (`LOCAL`, `NONE`).
  - Created `auth_login_challenges` (`id UUID PRIMARY KEY`, `user_id` FK `users` `ON DELETE CASCADE`, `challenge_token_hash CHAR(64) UNIQUE`, `challenge_kind CHECK IN ('EMAIL_OTP', 'TOTP', 'TOTP_ENROLL')`, `otp_code_hash`, `pending_totp_secret_encrypted`, `masked_destination`, `attempts_count`, `max_attempts`, `expires_at`, `consumed_at`, indexes on `user_id` and `expires_at`).
  - Altered `CHECK` constraint on `enterprise_connectors.connector_kind` to add `'SMTP_MAIL'`.

### 2.2 Hexagonal Core & Workers (`packages/orcia-core/`)
- Business errors in `orcia_core/permissions/errors.py` & `_error_catalog.py` (+ RFC 9457 mapping in `apps/api/src/orcia_api/errors/registry.py`): `LocalAuthDisabledByPolicyError` (`403`), `SsoAuthDisabledByPolicyError` (`403`), `SsoConfigurationIncompleteError` (`422`), `SmtpConnectorRequiredForEmailOtpError` (`422`), `InvalidOrExpiredLoginChallengeError` (`401`).
- Extended `enterprise_connectors.py`: added `SMTP_MAIL` kind and `allow_smtp_schemes=True` in `validate_safe_connector_base_url` while keeping SSRF blocking (`169.254.0.0/16`, `fe80::/10`, `metadata.google.internal`, `100.100.100.200`).
- New module `orcia_core/permissions/auth_policy.py`: policy/challenge models, consistency validation (`SSO` requires `issuer_url` + `client_id` + `redirect_uri`; `EMAIL_OTP` requires an active `SMTP_MAIL` connector), constant-time HMAC/SHA-256 `EMAIL_OTP` generation/verification, email masking, Base32 formatting & `otpauth://` URI, `InMemoryPlatformAuthPolicyStore`, re-exported in `orcia_core/permissions/__init__.py`.
- New modules `orcia_core/bootstrap/_internal/sql_auth_policy_and_challenges.py` & `smtp_otp_delivery.py` (cleanly re-exported by `orcia_core/bootstrap/__init__.py` for zero `lint-imports` violations): asynchronous SQL CRUD for auth policy + atomic challenges (anti-replay consumption) + user TOTP activation + non-blocking SMTP delivery and injectable test sink.
- `_default_service.py` & maintenance scripts: `seed_reference_personas` parameter, `09_reset_db_first_boot.py` resetting `platform_auth_settings` and purging `auth_login_challenges`, new script `10_reset_auth_mode_local.py`, and `--confirm-demo-seed` lock on demo seed scripts (`01`, `02`, `03`, `08`).

### 2.3 FastAPI Backend & OpenAPI SDK (`apps/api/`, `packages/api-client/`)
- `core_and_lifespan.py`: conditional injection of `seed_reference_personas=should_seed_test_personas_in_memory()` and `app.state.otp_email_sink = None`.
- `schemas/auth_policy.py`, `schemas/auth_and_org.py`, `schemas/enterprise_connectors.py`, `schemas/bootstrap_accostage.py` + registration in `scripts/export_openapi.py`.
- `routers/auth_settings.py` (mounted in `main.py`): `GET /api/v1/settings/authentication`, `PUT /api/v1/settings/authentication`, `POST /api/v1/settings/authentication/test-oidc` strictly restricted to `PLATFORM_ADMIN` (with `READ_ONLY_OBSERVER` rejection).
- `routers/auth.py` + `_auth_pg_helpers.py` + extracted `_auth_passthrough_routes.py`:
  - `GET /api/v1/auth/public-config` (returns `auth_mode`, `two_factor_mode`, `oidc_enabled`, `sso_label`, `boot_epoch`, without secrets).
  - `POST /api/v1/auth/login/local`: checks `auth_mode == 'LOCAL'`, verifies password + depending on `two_factor_mode` issues either final tokens or an `EMAIL_OTP` / `TOTP` / `TOTP_ENROLL` challenge (`requires_two_factor = True`, no premature `access_token`).
  - `POST /api/v1/auth/login/verify-2fa` and `POST /api/v1/auth/login/resend-2fa`: atomic challenge validation, `totp_enabled` activation on initial enrollment, security logging, and final JWT issuance.
  - `GET /api/v1/auth/oidc/authorize` and `POST /api/v1/auth/oidc/callback` + `ERR_SSO_AUTH_DISABLED` guard on `/login/oidc`.
- OpenAPI 3.1 SDK regeneration (`scripts/export_openapi.py`) and typed wrappers in `packages/api-client/src/domains/authAndShell.ts`, `catalogAndPermissions.ts`, `index.ts`.

### 2.4 Direction C SPA & Design System Interface (`packages/ui/`, `apps/web/`)
- `@orcia/ui` (`packages/ui`):
  - `FourZoneSidebarRail` / `FourZoneDirectionCShell`: `hiddenMenuKeys` prop enabling complete hiding of `configuration` from non-`PLATFORM_ADMIN` users.
  - `LoginTwoFactorStepPanel` + refactored `BiModeLoginView`: exclusive `LOCAL` or `SSO` rendering (never both simultaneously), mode-specific subtitles, and dedicated step 2 `EMAIL_OTP` / `TOTP` / `TOTP_ENROLL` without artificially blocking `"000000"` or hardcoding any persona.
  - `PlatformAuthSettingsCard`: Direction C card for exclusive `LOCAL | SSO` choice, `NONE | EMAIL_OTP | TOTP` 2FA choice with delivery/generation explanation, `SMTP_MAIL` connector indicator/link, OIDC configuration, and `Test OIDC` button.
- `apps/web`:
  - `settingsRbacResolver.ts` & `shellPresets.ts` & `authSessionStore.ts` & `ShellContainer.tsx`: strict `PLATFORM_ADMIN` isolation for the `configuration` menu, the `authentication` tab, and platform settings (non-admins without `Configuration` menu and without access to `PLATFORM_ADMIN` role switching).
  - `i18n` FR/EN: new `auth_settings_labels.ts` file, renamed Connectors & SSO -> Connectors, added Authentication tab, new per-mode `/login` labels.
  - `SettingsAuthenticationSection.tsx`, `routes/settings.tsx` (`?tab=authentication`), `EnterpriseConnectorsSettingsSection.tsx` & `EnterpriseConnectorModal.tsx` (`SMTP_MAIL`, "Connectors" title).
  - `LoginScreenView.tsx` & `platformSetupStorageHelpers.ts`: loads `/api/v1/auth/public-config`, permanently purged `oidc|marc-lead`, full handling of the 2-step workflow (`EMAIL_OTP`, `TOTP`, `TOTP_ENROLL`), real OIDC flow, and automatic `localStorage` invalidation when `boot_epoch` changes (`pnpm db:reset`).

### 2.5 Testing Strategy (`AD-17` 5 Layers & Security)
- **Layer 1 (Unit Tests ≥ 90%)**: `tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py` + `apps/web/src/__tests__/platform-auth-modes-2fa-and-settings-f5.test.tsx` + updated `story-17-1-settings-5-tabs-and-rbac.test.tsx` (with `F5` reload survival test / `unmount` + `render`).
- **Layer 2 (PostgreSQL 18 `testcontainers` Integration)**: `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` verifying SQL persistence of `platform_auth_settings`, `auth_login_challenges`, `users.totp_enabled`, `403`/`422` rejections, TOTP enrollment, `EMAIL_OTP` flow via SMTP sink, and `0` fictional personas in real runtime.
- **Layer 3 (OpenAPI Contract)**: `0-diff` on `packages/api-client` + `tests/contract/`.
- **Layer 4 & 5 (Playwright E2E & Anti-Regression)**: verified `01-day0-boot-and-f5-persistence.spec.ts`, `shell.spec.ts`, `11-screens-smoke-without-server-errors.spec.ts`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, and SSRF / RBAC / Observer / cross-mode isolation security tests in `tests/security/test_api_security_baseline.py`.

---

## 3. Summary of Changes & Results

### 3.1 Summary of Created & Modified Files
| Layer | Main Files (all new modules `< 400` lines) | Type & Purpose |
| :--- | :--- | :--- |
| **SQL Migration** | `infra/migrations/versions/20261115_1901_platform_auth_policy_and_email_otp.py` (184 L) | Created `platform_auth_settings`, `auth_login_challenges`, and extended `'SMTP_MAIL'` on `enterprise_connectors` (`upgrade`/`downgrade` tested) |
| **Core & Ports** | `orcia_core/permissions/{auth_policy.py (336), errors.py (253), _error_catalog.py (353), enterprise_connectors.py (363), enterprise_connectors_crypto.py, _default_service.py (217), service.py (332), __init__.py}` | Exclusive `LOCAL \| SSO` policy, `NONE \| EMAIL_OTP \| TOTP` rules, SSRF guard (`smtp://` / `smtps://` restricted to `SMTP_MAIL`), `seed_reference_personas` |
| **PG18 & SMTP Adapters** | `orcia_core/bootstrap/{__init__.py (310), _internal/sql_auth_policy.py (278), _internal/sql_login_challenges.py (242), _internal/smtp_otp_delivery.py (236), _internal/sql_enterprise_connectors.py, _internal/sql_local_auth.py (298)}` | `platform_auth_settings` singleton persistence, atomic 2FA challenges with TTL/anti-replay, `users.totp_enabled` enrollment, non-blocking SMTP delivery |
| **FastAPI API & OpenAPI** | `apps/api/src/orcia_api/{dependencies/core_and_lifespan.py (394), main.py (140), errors/registry.py (202), schemas/auth_policy.py, routers/auth.py (261), routers/auth_settings.py (145), routers/_auth_*.py, routers/enterprise_connectors.py, routers/bootstrap_accostage.py (371)}` + `packages/api-client/` | `/auth/public-config`, `/login/local`, `/login/verify-2fa`, `/login/resend-2fa`, `/oidc/*`, `/settings/authentication*` endpoints, `403` disabled-mode rejection & strict `PLATFORM_ADMIN`, `0-diff` SDK |
| **Design System `@orcia/ui`** | `packages/ui/src/primitives/{BiModeLoginView.tsx (304), LoginTwoFactorStepPanel.tsx (250), PlatformAuthSettingsCard.tsx (388), FourZoneDirectionCShell.tsx (325), FourZoneSidebarRail.tsx (222), UserAccountDropdown*.tsx}` | Exclusive `LOCAL \| SSO` rendering, explicit 2FA screen (`EMAIL_OTP`, `TOTP`, `TOTP_ENROLL`), `Authentication` admin panel, `hiddenMenuKeys` |
| **SPA `@orcia/web`** | `apps/web/src/{components/LoginScreenView.tsx (285), components/ShellContainer.tsx (351), components/platformSetupStorageHelpers.ts (363), features/admin/auth/SettingsAuthenticationSection.tsx (214), features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx (394), routes/settings.tsx (272), stores/authSessionStore.ts (293), stores/settingsRbacResolver.ts, i18n/locales/auth_settings_labels.ts}` | Removed `oidc\|marc-lead` and `"000000"`, `Authentication` & `Connectors` tabs, `Configuration` hidden outside `PLATFORM_ADMIN`, `localStorage` invalidation on `boot_epoch` |
| **Maintenance & Governance** | `infra/scripts/maintenance/{01,02,03,08,09,10_reset_auth_mode_local.py (139)}`, `infra/scripts/sync_site_catalog.py`, `package.json`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/sprint-status.yaml` | `--confirm-demo-seed` lock (`pnpm db:seed:demo`), Break-Glass `pnpm db:auth:reset-local`, closure of `SITE-SYNC-PACKS-01` & tracking of `DEBT-ORCH-VOCAB-01` |

### 3.2 Coverage Metrics & Validation of the 5 `AD-17` Layers + Security
- **Static Quality & Architectural Boundaries**:
  - `.venv/bin/ruff format --check` (`503` formatted files) & `.venv/bin/ruff check`: `All checks passed!`.
  - `.venv/bin/mypy --strict` (`341` source files): `Success: no issues found`.
  - `.venv/bin/lint-imports`: `Contracts: 5 kept, 0 broken`.
  - `lint_spine.py`: `{"ok": true, "total_findings": 0}`; `scripts/export_openapi.py --check`: exit `0` (`0-diff`).
- **Layer 1 — Python & TypeScript Unit Tests**:
  - **Targeted unit coverage on new auth/SMTP modules**: **`94.92%`** (`smtp_otp_delivery.py` `96%`, `sql_auth_policy.py` `97%`, `sql_login_challenges.py` `100%`, `auth_policy.py` `92%`, `10 passed`).
  - **`tests/unit/` suite**: green across the entire scope except **2 pre-existing out-of-scope failures** tracked in `sprint-status.yaml` under **`DEBT-ORCH-VOCAB-01`** (`test_story_3_2e_sdlc_pack_and_connectors.py:56` and `test_story_3_2f_step_executors_invoker_and_finance.py:93`, tied to historically frozen strings in unmodified `packages/api-client/openapi.json`). Confirmed resolution of `SITE-SYNC-PACKS-01` (`installedPacksCount: 2`).
  - **Vitest (`pnpm turbo run lint typecheck test`)**: `9/9` tasks green — `@orcia/ui` (`21` files, `91` tests), `@orcia/api-client` (`1` file, `8` tests), `@orcia/web` (`17` files, `90` tests including `platform-auth-modes-2fa-and-settings-f5.test.tsx` with `F5` `unmount/render` survival test and `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **Layer 2 — PostgreSQL 18 Vertical Integration (`testcontainers`)**:
  - `test_platform_auth_modes_2fa_and_local_isolation_postgres18.py`, `test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py`, `test_local_auth_logout_and_temp_password_postgres18.py`, `tests/integration/` — `HTTP -> SQL SELECT` checks and runtime isolation (`0` fictional personas outside `pytest`). **Combined unit + PG18 integration coverage: `90.07%`** (`--cov-fail-under=90` validated); followed by dedicated re-run `101 passed` (`test_story_17_4*` + `tests/security/`).
- **Layer 3 (OpenAPI 3.1 Contracts) & Layer 4 (Evals / Security)**:
  - `tests/contract/` (`2 passed`), `tests/evals/` & `tests/security/` (`HTTP 403` disabled-mode blocking, exclusive `PLATFORM_ADMIN`, `SMTP_MAIL`/OIDC anti-SSRF, `0` regressions).
- **Layer 5 — Playwright Browser E2E & Day 0 Ground Truth**:
  - `pnpm --filter @orcia/web exec playwright test e2e/01-day0-boot-and-f5-persistence.spec.ts e2e/shell.spec.ts` (isolated ephemeral instance `e2e_stack.py` `:8100`/`:3101`): **`11 passed, 1 skipped`** (standard mobile skip on desktop keyboard shortcut `[`), proving strict hiding of `Configuration` whenever no `PLATFORM_ADMIN` is signed in and its display after admin creation.
  - `pnpm db:reset`: `cleared_tables=60, remaining_users=0` (Day 0 `LOCAL + NONE` state restored); `10_reset_auth_mode_local.py --dry-run` validated.

### 3.3 GitNexus Audit (`impact` & `detect_changes`), Capabilities & Catalog (`/showcase`)
- **Indexing (`npx gitnexus analyze`)**: `25,275` nodes, `43,886` edges, `384` clusters, `1,276` flows (explicitly targeted on the `ORCIA` repository).
- **`detect_changes(scope="all")`**: `changed_count: 196`, `affected_count: 726`, `changed_files: 66`.
- **Anti-orphan audit (`impact` upstream + caller verification)**:
  - `resolve_auth_policy_runtime`: `impactedCount: 10` (`CRITICAL`, `10` direct routes `auth.py`, `auth_settings.py`, `bootstrap_accostage.py`); `validate_platform_auth_policy_update`: `impactedCount: 3`.
  - Since GitNexus `impact` does not traverse Python re-exports through `orcia_core/bootstrap/__init__.py` (identical behavior verified on historical adapters `list_enterprise_connectors_from_postgres18`), a `grep` check and PG18 execution confirm that none of the new `_internal` adapters are orphaned: `load_platform_auth_policy_from_postgres18` (`_auth_policy_runtime.py:93`), `update_platform_auth_policy_on_postgres18` (`auth_settings.py:72`), `create_login_second_factor_challenge_on_postgres18` (`_auth_2fa_helpers.py:137,171,189`), and `send_login_email_otp` (`_auth_2fa_helpers.py:145,321`).
- **Registry & Site**: `CAP-001`, `CAP-054`, `CAP-058`, `CAP-060`, `CAP-100` updated in `docs/product/capabilities.yaml`; report indexed in `README.md`; `pnpm site:sync && pnpm site:check` run successfully (exit `0`).
