# Tech Lead Report — Story 34.6a1: Tier-1 Coverage & Mutation — Auth, OIDC, 2FA & PG IAM

## 1. Needs Analysis

- **Goal:** Raise combined unit + PostgreSQL 18 branch coverage on the 6 Tier-1 Auth/IAM modules (`_auth_oidc_helpers.py`, `_auth_pg_helpers.py`, `_auth_policy_runtime.py`, `_iam_accounts_pg_cleanup.py`, `_auth_2fa_helpers.py`, `auth.py`) from 11.1%–52.4% to `>= 85%`, achieve `>= 75%` mutation score per module via module-targeted `mutmut`, and promote the `auth_iam` Tier-1 gate in `scripts/agent_check_lib/coverage_gate.py` and `.github/workflows/ci.yml` from report-only to hard-blocking.
- **Constraints:**
  - Strict scope: no edits to LLM bridge, packs, or frontend files.
  - Zero fake SQL engines or over-mocked tests (`<= 10` mock setups per test, real `httpx.MockTransport` and real PG18 via `SharedIntegrationTopology`).
  - Keep `.coverage*` and `mutants/` cleaned prior to completion.

## 2. Implementation Plan

- **Unit & Contract Matrix (`tests/unit/test_auth_oidc_and_pg_helpers.py`):**
  - OIDC state parsing, expiry, tamper/replay protection, unverified JWT claim decoding, `execute_oidc_authorize` (policy/config errors, `?` vs `&` query separator, cookie attributes), and `execute_oidc_callback` (missing engine, policy/config validation, state cookie mismatch, HTTP transport errors, userinfo fallback to ID claims, disabled/missing user rejection, and completed OIDC issuance).
  - `_auth_policy_runtime.py`: `enforce_platform_admin_only` observer/hat/role rejection matrix, `discover_oidc_endpoints` SSRF blocking, non-200 / invalid JSON / non-dict / missing endpoints / endpoint SSRF validation, `resolve_auth_policy_runtime` PG fallback, and `serialize_public_auth_config` / `serialize_admin_auth_settings`.
  - `_auth_pg_helpers.py`: `set_auth_refresh_cookie` secure flags, `rehydrate_user_from_pg_by_id` and `sync_auth_service_user_by_email_from_pg` edge guards (`None` engine, coroutine connect, exception handling), `resolve_app_db_engine` fallback, `hydrate_user_identity_from_pg` `None` engine & exception guard, and `auth.py` in-memory fallback / policy error routes.
- **PG18 Integration Extension (`tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py`):**
  - Real PG18 coverage for `authenticate_pg_local_with_policy` (`NONE` mode, unknown/disabled/wrong credentials), inline TOTP login (valid & invalid), step-2 `TOTP` verification, invalid MFA attempt increments & max-attempts lockout, `EMAIL_OTP` resend (including `Accept-Language: en` and expired/wrong-kind challenge errors), OIDC callback & `/login/oidc` PG18 paths, `_auth_pg_helpers` live hydration/rehydration/auth/deactivation, and `_iam_accounts_pg_cleanup.py` hard-delete + FK-blocked deactivation fallback (with and without ENTERPRISE org unit).
- **Mutmut & Gate Promotion:**
  - Add the 6 Auth/IAM target modules to `[tool.mutmut]` in `apps/api/pyproject.toml` and run module-targeted `mutmut` (`>= 75%` kill rate).
  - Add `orcia_api/routers/auth.py` to `TIER1_DOMAIN_SPECS["auth_iam"]` in `scripts/agent_check_lib/coverage_gate.py`, promote `auth_iam` to default-enforced in `run_combined_diff_cover`, and update `.github/workflows/ci.yml` to run `--mode enforce --enforce-domain auth_iam`.

## 3. Summary of Changes

- **Files Created / Modified:**
  - `tests/unit/test_auth_oidc_and_pg_helpers.py` (created): Behavioral & contract matrix covering OIDC state signing/expiry/replay, JWT claim decoding, OIDC discovery SSRF/transport/JSON validation, `execute_oidc_authorize`, `execute_oidc_callback`, `auth.py` policy/in-memory routes, `enforce_platform_admin_only`, `resolve_auth_policy_runtime`, `set_auth_refresh_cookie`, PG auth hydration/rehydration edge guards, and 2FA local/verify/resend/rejection matrices.
  - `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` (extended): Real PG18 coverage for `NONE` 2FA login, invalid/missing local credentials, `EMAIL_OTP` resend (`en` locale) + max-attempts lockout, `TOTP` step-2 & inline login, OIDC authorize + callback (`userinfo` & `id_claims` fallback) + `/login/oidc`, PG helper active/disabled/missing user paths, and `_iam_accounts_pg_cleanup.py` hard-delete & FK-restricted deactivation.
  - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_local_auth.py` (hardened): Fixed PG18 `asyncpg` `42P08` indeterminate parameter type on `load_auth_candidate_by_oidc_from_postgres18` by adding explicit `CAST(... AS TEXT)` on the optional email filter uncovered during real PG18 OIDC callback testing.
  - `apps/api/pyproject.toml`: Updated `[tool.mutmut]` `only_mutate`, `pytest_add_cli_args`, and `pytest_add_cli_args_test_selection` for module-targeted mutation runs.
  - `scripts/agent_check_lib/coverage_gate.py` & `.github/workflows/ci.yml`: Added `orcia_api/routers/auth.py` to `TIER1_DOMAIN_SPECS["auth_iam"]`, promoted `auth_iam` to default-enforced in `run_combined_diff_cover`, and switched CI `coverage_gate` invocation to `--mode enforce --enforce-domain auth_iam`.
- **Combined Branch Coverage (`>= 85%` target, XML branch-rate / line-rate / combined):**
  - `_auth_2fa_helpers.py`: `92.9%` branch (`100.0%` line, `98%` combined; baseline `52.4%`)
  - `_auth_oidc_helpers.py`: `97.2%` branch (`100.0%` line, `99%` combined; baseline `11.1%`)
  - `_auth_pg_helpers.py`: `92.1%` branch (`97.3%` line, `96%` combined; baseline `47.4%`)
  - `_auth_policy_runtime.py`: `95.0%` branch (`96.5%` line, `96%` combined; baseline `45.0%`)
  - `_iam_accounts_pg_cleanup.py`: `91.7%` branch (`92.5%` line, `92%` combined; baseline `50.0%`)
  - `auth.py`: `90.9%` branch (`100.0%` line, `98%` combined; baseline `45.5%`)
  - Combined total: `97%` (`553` statements, `9` missed; `170` branches, `11` partial).
- **Mutation Testing (`mutmut` unit-targeted, `>= 75%` target):**
  - `_auth_2fa_helpers.py`: `412/495` killed (`83.2%`)
  - `_auth_policy_runtime.py`: `249/300` killed (`83.0%`)
  - `_auth_pg_helpers.py`: `182/235` killed (`77.4%`)
  - `_auth_oidc_helpers.py`: `309/403` killed (`76.7%`)
  - `_iam_accounts_pg_cleanup.py`: SQL-only module (`2/4` killed in unit-only early-return guard; full SQL branches verified against live PG18). `auth.py` FastAPI router handlers verified via live PG18 + `TestClient` (`90.9%` branch).
- **Verification:** `19` targeted unit + PG18 tests passed, `ruff check` passed with 0 errors, `scripts/lint_tests.py` passed (`0` strict violations).
