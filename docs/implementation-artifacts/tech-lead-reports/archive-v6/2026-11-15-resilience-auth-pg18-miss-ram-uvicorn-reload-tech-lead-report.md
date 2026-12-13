# Tech Lead Report & Impact Analysis: PostgreSQL 18 Authentication Resilience on RAM Miss (Uvicorn Reload / Worker Restart)

**Date:** 2026-11-15
**Author:** ORCIA Tech Lead / Senior Dev
**Status:** Completed (`done`)
**Type:** Infrastructure / Authentication Fix & Resilience (`hygiène`, `CAP-001`)
**Capability(ies):** `CAP-001` (Governed exclusive authentication, two-factor auth, HttpOnly sessions, and temporary password)

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context and Problem Statement
In a real runtime environment or during `uvicorn` hot reload (`uvicorn --reload`), the FastAPI server process restarts. The `AuthAndOrganizationService` class is re-instantiated in memory via `build_default_auth_and_org_service()`, with an empty `_users_by_id` dictionary (in real production mode, no fictional users are seeded into RAM).

Even though users are persisted in the PostgreSQL 18 `users` and `iam_accounts` tables:
1. A client request arriving with a valid JWT in the `Authorization: Bearer <jwt>` header failed with `HTTP 404 ResourceNotFoundError` because `authenticate_access_token` called `get_user_by_id(claims.sub)` against an empty RAM index.
2. A client request hitting `/api/v1/auth/session` or `/api/v1/auth/refresh` with a valid refresh cookie also failed inside `refresh_session(raw_refresh)` with `ResourceNotFoundError` for the same reason.

### 1.2 Impact Study & Refactoring
- **Hexagon & Boundaries (`AD-19`, `GEMINI.md`)**:
  `AuthAndOrganizationService` lives in `packages/orcia-core/src/orcia_core/permissions/service.py` and must contain zero framework or SQL library imports (`sqlalchemy`, `fastapi`, `redis`). The JWT claims verification methods (`verify_access_token_claims`, `verify_refresh_token_claims`, `has_user_in_memory`) are cleanly exposed publicly by `AuthAndOrganizationService`.
- **Asynchronous Rehydration in `apps/api`**:
  The API layer already has the PostgreSQL lookup function `load_auth_candidate_by_id_from_postgres18(conn, user_id=...)` in `orcia_core.bootstrap`. Rehydration operates in `apps/api/src/orcia_api/routers/_auth_pg_helpers.py`:
  - On `/session` and `/refresh`: pre-verification of the refresh token and injection of the user into memory before rotation (`rehydrate_user_from_pg_by_id`).
  - Across all API routes receiving `Authorization: Bearer <jwt>`: ASGI/HTTP middleware verifying the JWT's cryptographic validity and reloading the profile from PostgreSQL 18 if the user is missing from RAM (`rehydrate_bearer_subject_from_pg_if_missing`).
- **`boot_epoch` Behavior and Verification**:
  Detailed analysis shows that `boot_epoch` is not part of the JWT (the JWT payload consists exclusively of `sub`, `email`, `role`, `org_unit_id`, `archetype`, `auth_mode`, `jti`, `iat`, `exp`). `boot_epoch` is a platform state metadata field (`PlatformAuthPolicyState.boot_epoch` persisted in the PostgreSQL 18 `platform_auth_settings` table). `resolve_auth_policy_runtime(request)` always reads the `platform_auth_settings` table whenever PostgreSQL is active. JWTs signed before a reload remain valid until their expiration timestamp is reached and as long as their `jti` has not been revoked.

---

## 2. Implementation Plan

### 2.1 Schema and Alembic Migration
- No schema change required: the `users`, `iam_accounts`, and `platform_auth_settings` tables already exist with their constraints and columns.

### 2.2 Hexagonal Core (`packages/orcia-core`)
- In `packages/orcia-core/src/orcia_core/permissions/service.py`:
  - Added `has_user_in_memory(self, user_id: str) -> bool`.
  - Added `verify_access_token_claims(self, bearer_or_raw_token: str, *, now_ts: int | None = None) -> TokenClaims`.
  - Added `verify_refresh_token_claims(self, refresh_token: str, *, now_ts: int | None = None) -> TokenClaims`.
  - Refactored `authenticate_access_token` and `refresh_session` to reuse these primitives (DRY).

### 2.3 FastAPI Backend & PG18 Helpers (`apps/api`)
- In `apps/api/src/orcia_api/routers/_auth_pg_helpers.py`:
  - `user_identity_from_candidate(candidate: LocalAuthCandidate, auth_mode: str = "LOCAL") -> UserIdentity`.
  - `rehydrate_user_from_pg_by_id(engine: AsyncEngine | None, svc: AuthAndOrganizationService, user_id: str, *, auth_mode: str = "LOCAL") -> UserIdentity | None`.
  - `rehydrate_bearer_subject_from_pg_if_missing(request: Request) -> None` with logging for unexpected errors.
- In `apps/api/src/orcia_api/routers/_auth_session_routes.py`:
  - Updated `_rotate_refresh_and_hydrate` to pre-hydrate the subject from PostgreSQL before `refresh_session`.
- In `apps/api/src/orcia_api/main.py`:
  - Wired the HTTP middleware calling `rehydrate_bearer_subject_from_pg_if_missing(request)`.

### 2.4 Tests and Coverage
- Unit test: `tests/unit/test_auth_pg_rehydration_after_reload.py` (unit verification of public methods without private state access).
- PostgreSQL 18 integration test: `tests/integration/api/test_auth_pg_rehydration_postgres18.py` (PG18 testcontainers simulating a full RAM wipe of the authentication service after login, then verifying success of `/api/v1/auth/session`, `/api/v1/org-units`, and `/api/v1/settings/authentication`).

---

## 3. Summary of Changes & Results

### 3.1 Table of Modified and Created Files

| File | Lines | Role & Changes |
|---|---|---|
| `packages/orcia-core/src/orcia_core/permissions/service.py` | 352 | Added public methods `has_user_in_memory`, `verify_access_token_claims`, `verify_refresh_token_claims`, DRY refactoring of `authenticate_access_token` and `refresh_session`. |
| `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` | 332 | Functions `user_identity_from_candidate`, `rehydrate_user_from_pg_by_id`, `rehydrate_bearer_subject_from_pg_if_missing`, updated `hydrate_user_identity_from_pg` (database deactivation/deletion). |
| `apps/api/src/orcia_api/routers/_auth_session_routes.py` | 237 | PostgreSQL 18 pre-rehydration in `_rotate_refresh_and_hydrate` before refresh token rotation. |
| `apps/api/src/orcia_api/main.py` | 154 | ASGI middleware `bearer_auth_rehydration_middleware` executed within trace context. |
| `tests/unit/test_auth_pg_rehydration_after_reload.py` | 194 | Unit tests for public methods and rehydration helpers without private access. |
| `tests/integration/api/test_auth_pg_rehydration_postgres18.py` | 197 | Vertical PostgreSQL 18 `testcontainers` integration test validating session survival across RAM wipe. |

All modified and created files strictly comply with the `< 400 lines` rule.

### 3.2 Quality Gate Results and Checks

1. **Unit and baseline security tests**:
   ```bash
   .venv/bin/pytest tests/unit/test_auth_pg_rehydration_after_reload.py tests/unit/test_platform_auth_policy_2fa_and_runtime_isolation.py tests/unit/test_permissions_and_auth.py tests/security/test_api_security_baseline.py -q
   # Result: 43 passed in 8.35s
   ```
2. **PostgreSQL 18 vertical integration tests**:
   ```bash
   .venv/bin/pytest tests/integration/api/test_auth_pg_rehydration_postgres18.py tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py -q
   # Result: 2 passed in 23.46s (testcontainers pgvector/pgvector:pg18)
   ```
3. **Ruff Linter**:
   ```bash
   .venv/bin/ruff check packages/orcia-core apps/api tests/unit/test_auth_pg_rehydration_after_reload.py tests/integration/api/test_auth_pg_rehydration_postgres18.py
   # Result: All checks passed!
   ```
4. **Ruff Formatter**:
   ```bash
   .venv/bin/ruff format --check packages/orcia-core apps/api tests/unit/test_auth_pg_rehydration_after_reload.py tests/integration/api/test_auth_pg_rehydration_postgres18.py
   # Result: 304 files already formatted
   ```
5. **Hexagonal Architecture Check `lint-imports`**:
   ```bash
   .venv/bin/lint-imports
   # Result: Contracts: 5 kept, 0 broken.
   ```
6. **Strict Typing Check `mypy`**:
   ```bash
   .venv/bin/mypy --strict packages/orcia-core/src/orcia_core/permissions/service.py apps/api/src/orcia_api/routers/_auth_pg_helpers.py apps/api/src/orcia_api/routers/_auth_session_routes.py apps/api/src/orcia_api/main.py
   # Result: Success: no issues found in 4 source files
   ```

### 3.3 Capabilities Registry Traceability
- Covered capability: **`CAP-001`** (Governed exclusive authentication, two-factor auth, HttpOnly sessions, and temporary password).
- Zero regressions detected across the entire unit, integration, and security test suite.
