# Story 23.1 — Unblocking `resetDay0()` (Isolated E2E `orcia_e2e` `TRUNCATE CASCADE`), `connector_schemes` Protection & Redis `FLUSHDB` Purge

- **Date**: 2026-11-19
- **Story / Sprint Key**: `23-1-reset-jour0-e2e-truncate-cascade-connector-schemes-et-redis` (`Epic 23` — Wave 0 `P0`)
- **Capability(ies)**: `CAP-003`, `CAP-011`, `CAP-020`, `CAP-021`, `CAP-022`, `CAP-024`, `CAP-030`, `CAP-031`, `CAP-032`, `CAP-033`, `CAP-054`, `CAP-065`, `CAP-082`, `CAP-140`, `CAP-200`, `CAP-201` *(and cross-cutting unblocking of the `87` `beforeEach` failures affecting the E2E campaign)* — classification: `feature` + `hygiene` (`REM23-01` / `ARCH23-01`)
- **Author / Context**: `22.10-impl` (Winston, BMAD Architect — Epic 23 pre-implementation). Resolves the PostgreSQL 18 maturity paradox revealed in `Story 22.9`: as soon as scenario `#10` (`03-human-led-anchor-and-arbitration.spec.ts`) actually persists rows into `step_executions` and `blackboard_snapshots`, all `87` subsequent E2E scenarios (`#11`–`#110`, excluding `13` skips) fail in `beforeEach` (`resetDay0()`) on `RestrictViolationError` (`blackboard_snapshots_step_execution_id_fkey`).
- **Associated Commits**: `fix(epic-23): story 23.1 - unblock e2e reset_day0 truncate cascade, protect connector_schemes and flush redis` (branch `feat/epic-23-remediation-pg18-sse-direction-c`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Observed E2E Evidence (`e2e-campaign-epic-22`)**:
  - In [`bilan-execution-tests-e2e-epic-22.md`](../e2e-campaign-epic-22/bilan-execution-tests-e2e-epic-22.md), scenarios `#8`, `#9` (`assistant_folders`) and `#10` (`human_anchor_signatures`, `step_executions`, `blackboard_snapshots`) now move from `FAIL` (Epic 21) to `PASS` thanks to the PostgreSQL 18 adapters wired in Epic 22.
  - Starting at scenario `#11` (`04-multi-actor-claim-sse.spec.ts`) through scenario `#110` (`shell.spec.ts` `mobile-companion`), **`87` consecutive scenarios (`43` `desktop-cockpit` + `44` `mobile-companion`)** fail in `~1 s` inside the `beforeEach` hook (`apps/web/e2e/support/day0.ts:L12-L18`) on:
    `sqlalchemy.exc.IntegrityError: (sqlalchemy.dialects.postgresql.asyncpg.RestrictViolationError) update or delete on table "step_executions" violates RESTRICT setting of foreign key constraint "blackboard_snapshots_step_execution_id_fkey" on table "blackboard_snapshots"`.
  - Failing during `resetDay0()`, `09_reset_db_first_boot.py` rolls back its transaction: `Alice Admin E2E` remains in the database, causing all scenarios `#11`–`#110` to redirect to `/login` (`Connexion à ORCIA`).
  - **Representative Associated Screenshots**:
    - `#11` [`04-multi-actor-claim-sse` desktop](../e2e-campaign-epic-22/screenshots/04-multi-actor-claim-sse/desktop-cockpit--a-prend-en-charge-une-tache-b-est-refuse-409-et-un-nouveau-flux-sse-rejoue-l-evenement-5--failed.png)
    - `#57` [`00-stack-smoke` mobile](../e2e-campaign-epic-22/screenshots/00-stack-smoke/mobile-companion--apres-reset-jour-0-la-modale-de-premier-administrateur-est-presentee--failed.png)
    - `#69` [`05-mobile-companion-and-rgaa` mobile](../e2e-campaign-epic-22/screenshots/05-mobile-companion-and-rgaa/mobile-companion--aucun-debordement-horizontal-sur-mobile-une-fois-la-plateforme-initialisee--failed.png)
    - `#85` [`14-auth-2fa-account-and-profile` mobile](../e2e-campaign-epic-22/screenshots/14-auth-2fa-account-and-profile/mobile-companion--popup-compte-utilisateur-parametres-5-onglets-cle-ide-mcp-et-page-profil-survivent-a-un-f5--failed.png)
- **Secondary Blind Spots Identified by Winston (`ARCH23-01`)**:
  1. **Unintended deletion of `connector_schemes`**: `09_reset_db_first_boot.py` declares `alembic_version`, `blackboard_snapshots`, and `audit_ledger` in `PROTECTED_TABLES` (`L38-L44`), but omits `connector_schemes`; the final dynamic loop (`L153-L158`) then executes `DELETE FROM connector_schemes`, breaking the reference table expected by `00-stack-smoke.spec.ts` and the `ON DELETE RESTRICT` FKs from `0013_story_3_2e_connector_schemes_expand.py#L89,L108,L127,L146`.
  2. **Residue outside `public` and outside PostgreSQL**: `09_reset_db_first_boot.py:L141` only iterates over `schemaname = 'public'` (ignoring `schema="dbos"` created in `dbos_engine.py:L89-109` / `uow.py:L70-93`), and `reset_day0.py` clears neither Redis (`help:*`, `speed2:*`, `lock:step:*` locks) nor `app.state` caches in the FastAPI process kept alive between E2E scenarios (`e2e_stack.py`).
- **Blocking `GEMINI.md` Constraint**:
  - The `audit_ledger` (`prevent_audit_ledger_mutation` — migration `20261116_0601:L145-153`) and `blackboard_snapshots` (`trg_blackboard_snapshots_append_only` — migration `0011:L138-142`) tables are strictly append-only. **Disabling these triggers (`DISABLE TRIGGER`) in migrations or maintenance scripts (`09_reset_db_first_boot.py`) is strictly forbidden.**

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `reset_database_to_first_boot` (`infra/scripts/maintenance/09_reset_db_first_boot.py:L124-L225`):
    - `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"`, depth `direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`.
  - `reset_day0` (`infra/scripts/e2e/reset_day0.py:L23-L39`): absent as a callable node from the current GitNexus index (`commitsBehind: 2`); call chain verified by direct inspection: `apps/web/e2e/support/day0.ts:L12-L18` → `infra/scripts/e2e/reset_day0.py` (`43` L) → `infra/scripts/maintenance/09_reset_db_first_boot.py` (`286` L).
- **Exploration & Key Figures**:
  - PG18 append-only triggers verified in migrations `0011#L138-L142` and `20261116_0601#L145-L153`: they are declared `BEFORE UPDATE OR DELETE ... FOR EACH ROW` (and **not** `BEFORE TRUNCATE`).
  - Exact PostgreSQL 18 consequence: on the isolated E2E database **`orcia_e2e` only**, `TRUNCATE TABLE <tables> RESTART IDENTITY CASCADE` atomically empties `step_executions`, `workflow_runs`, `blackboard_snapshots`, `audit_ledger`, `users`, and their dependent tables **without ever altering or disabling append-only triggers** or violating `ON DELETE RESTRICT`, while excluding `alembic_version` and `connector_schemes`.
- **Size & DRY Decision (`ARCH23-01`)**:
  - `infra/scripts/maintenance/09_reset_db_first_boot.py` (`286` L) and `infra/scripts/e2e/reset_day0.py` (`43` L) remain under `< 350` L.
  - Strict separation of responsibilities: **never** introduce `TRUNCATE` on append-only tables in the general maintenance script `09_reset_db_first_boot.py` (usable in dev/staging where immutable history must be preserved); confine `TRUNCATE ... RESTART IDENTITY CASCADE` exclusively to `infra/scripts/e2e/reset_day0.py` behind the blocking guard `is_isolated_e2e_database_url(state["database_url"])` (`e2e_stack_config.py#L28`: `dbname == "orcia_e2e"`, local host).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No new Alembic migration required (`ON DELETE RESTRICT` constraints and `BEFORE UPDATE OR DELETE FOR EACH ROW` triggers on `blackboard_snapshots` and `audit_ledger` remain **strictly intact and unchanged**).
- Non-regression verification on `connector_schemes` (`0013_story_3_2e_connector_schemes_expand.py`) and `platform_auth_settings` (`20261115_1901`).

### 2.2 Core Domain, E2E Scripts & Maintenance (`infra/scripts/maintenance/`, `infra/scripts/e2e/`)
1. **`infra/scripts/maintenance/09_reset_db_first_boot.py`**:
   - Add `"connector_schemes"` (and equivalent immutable system reference tables) to `PROTECTED_TABLES` (`L38-L44`) so `DELETE` at `L153-L158` never erases baseline connector schemas.
   - Add an explicit guard before `DELETE FROM step_executions` / `workflow_runs`: if rows exist in the referenced append-only tables (`blackboard_snapshots`, `audit_ledger`), fail explicitly with a clear message pointing to the isolated E2E harness instead of attempting `DISABLE TRIGGER`.
2. **`infra/scripts/e2e/reset_day0.py`**:
   - Keep the blocking `is_isolated_e2e_database_url(database_url)` check (immediate `RuntimeError` failure if `dbname != "orcia_e2e"` or non-local host).
   - Dynamically discover tables in the `public` schema **excluding** `alembic_version` and `connector_schemes`, execute `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` in an atomic transaction, and purge DBOS execution tables in `dbos.*` if the `dbos` schema exists (excluding structural metadata where applicable, revalidating DBOS boot).
   - Reset `platform_auth_settings` to Day 0 values and increment/regenerate `boot_epoch` to invalidate any prior token.
   - Execute `FLUSHDB` on Redis (`state["redis_url"]`) to purge `help:*`, `speed2:*`, `lock:step:*`, and session caches.
   - Call FastAPI in-memory cache invalidation (`POST /api/v1/_e2e/evict-memory-caches` if active), then re-run minimal Day 0 system seeding (`ensure_system_bootstrap_seed`, `0` users in the `users` table).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Verify that the strictly E2E endpoint `POST /api/v1/_e2e/evict-memory-caches` (introduced in `Story 22.8` under the `ORCIA_ENV == "e2e"` guard) cleanly clears any residual in-memory `platform_setup_snapshot` / onboarding cache during `resetDay0()`.
- No public OpenAPI schema changes (`openapi-typescript` remains `0-diff`).

### 2.4 UI & Experience (`apps/web/e2e/support/`)
- Verify in [`apps/web/e2e/support/day0.ts`](../../../apps/web/e2e/support/day0.ts#L12-L18) that `resetDay0(page)` completes the PG18 + Redis + API cache eviction reset + browser storage cleanup without ever reintroducing hidden fixtures (`ORCIA_E2E_SEED_FIXTURES` forbidden).

### 2.5 Impact Analysis on the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python Unit Tests `tests/unit/`)**:
  - Unit tests on `09_reset_db_first_boot.py` (`connector_schemes` in `PROTECTED_TABLES`) and `reset_day0.py` (strict refusal outside `orcia_e2e` via `is_isolated_e2e_database_url`).
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18` `tests/integration/`)**:
  - New `testcontainers` PostgreSQL 18 + Redis 7.4 test: *Alembic migration bootstrap → user creation + `workflow_runs` + `step_executions` + `blackboard_snapshots` + `audit_ledger` + Redis key → execute `reset_day0()` → assert `SELECT COUNT(*) == 0` on `users`, `step_executions`, `workflow_runs`, `blackboard_snapshots`, `audit_ledger`, `COUNT(*) >= 1` on `connector_schemes`, triggers `trg_blackboard_snapshots_append_only` and `prevent_audit_ledger_mutation` still active (`tgenabled = 'O'`), and `DBSIZE == 0` in Redis*.
- **Layer 3 (Contracts & Lint)**: `ruff`, `mypy --strict`, `lint-imports` (`5 contracts kept`), `lint_spine.py` (`0 findings`), `0` `DISABLE TRIGGER`.
- **Layer 5 (Targeted Post-Fix Playwright E2E)**:
  - Chained execution of `03-human-led-anchor-and-arbitration.spec.ts` immediately followed by `04-multi-actor-claim-sse.spec.ts` and `shell.spec.ts` (`desktop-cockpit` + `mobile-companion`), proving the absence of `RestrictViolationError` in `beforeEach`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `infra/scripts/maintenance/09_reset_db_first_boot.py` (`329` L) | Modification | Added `"connector_schemes"` to `PROTECTED_TABLES`, extracted reusable helper `reset_platform_auth_settings_and_system_seed()`, and added guard `_assert_no_append_only_restrict_refs()` explicitly rejecting via `RuntimeError` any deletion of `step_executions`/`workflow_runs` referenced by `blackboard_snapshots`/`audit_ledger` without ever disabling any trigger (`0` `DISABLE TRIGGER`). |
| `infra/scripts/e2e/reset_day0.py` (`214` L) | Modification | Atomic execution of `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` on `public` (excluding `alembic_version`, `connector_schemes`) and `dbos` (excluding `dbos_migrations`, `dbos_datasource_migrations`, `alembic_version`) behind the strict `is_isolated_e2e_database_url()` guard, `platform_auth_settings` reset (`LOCAL`/`NONE`, new `boot_epoch`) + baseline `connector_schemes` seed, Redis 7.4 `FLUSHDB`, and `POST /api/v1/_e2e/evict-memory-caches` (`ConnectError` non-blocking -> `False`, HTTP `>= 400` -> `RuntimeError`). |
| `apps/api/src/orcia_api/routers/e2e_test_hooks.py` (`116` L) | Modification | Updated `_E2E_EVICTABLE_STATE_ATTRS` and re-initialized Composition Root via `initialize_app_services(request.app)` without ever evicting critical infra handles (`db_engine`, `session_maker`, `reflexive_session_maker`, `http_client`, `redis_client`, `sse_broker`, `dbos_uow`, `dbos_datasource`). |
| `tests/unit/test_e2e_reset_day0_guard.py` (`313` L) | Creation | Layer 1a (`16` tests): `connector_schemes` protection, immediate refusal of non-`orcia_e2e`/non-local/port `5432`/`5433` URLs, `ConnectError` vs HTTP `>= 400` vs `200` behavior, absence of critical infra attributes in `_E2E_EVICTABLE_STATE_ATTRS`, `ON DELETE RESTRICT` guard, and `main()` CLI. |
| `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py` (`398` L) | Creation | Layer 2 (`testcontainers` `pgvector/pgvector:pg18` on `orcia_e2e` database ephemeral port + `redis:7.4-alpine` + real `create_app()` `ORCIA_ENV="e2e"` with no override or manual `app.state`): verifies `09_reset_db_first_boot.py` `RuntimeError`, execution of `reset_day0_environment()` + `POST /api/v1/_e2e/evict-memory-caches`, `COUNT(*) == 0` on `users`/`workflow_runs`/`step_executions`/`blackboard_snapshots`/`audit_ledger`, `COUNT(*) >= 7` on `connector_schemes`, `trg_blackboard_snapshots_append_only` & `prevent_audit_ledger_mutation` triggers still active (`tgenabled = 'O'`), `platform_auth_settings` reset (`LOCAL`/`NONE`), and Redis `DBSIZE == 0`. |

### 3.2 Metrics, Quantitative Results & Quality
- **Targeted Test Coverage (`coverage` across the 3 Story 23.1 modified modules)**: **`95 %`** (`232` statements, `3` missed, `64` branches, `11` partial):
  - `apps/api/src/orcia_api/routers/e2e_test_hooks.py`: **`100 %`** (`23/23` stmts, `6/6` branches)
  - `infra/scripts/e2e/reset_day0.py`: **`97 %`** (`101` stmts, `1` miss)
  - `infra/scripts/maintenance/09_reset_db_first_boot.py`: **`93 %`** (`108` stmts, `2` miss)
- **Static Quality & Architecture (Layer 3)**:
  - `.venv/bin/ruff check . && .venv/bin/ruff format --check .`: **`0` errors**, `1254` formatted files.
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **`0` errors** (`550` source files).
  - `MYPYPATH=infra/scripts/e2e .venv/bin/mypy --strict infra/scripts/maintenance/09_reset_db_first_boot.py infra/scripts/e2e/reset_day0.py`: **`0` errors** (`2` source files).
  - `.venv/bin/lint-imports`: **`5` contracts kept, `0` broken** (`596` files, `4279` dependencies).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **`0` findings** (`ok: true`).
  - **GitNexus (`npx gitnexus analyze .` + `detect_changes(scope="all")`)**: `37,416` nodes / `75,002` edges indexed; `changed_count: 2` (`PUBLIC_EXCLUDED_TABLES`, `_SAFE_IDENT_RE` in `infra/scripts/e2e/reset_day0.py`), `changed_files: 3`, `affected_count: 1724`, `risk_level: "critical"` (covered by the `is_isolated_e2e_database_url()` guard and Layer 1a + Layer 2 PG18/Redis tests).

### 3.3 Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a & AST Audits**:
  - `.venv/bin/pytest tests/unit/test_e2e_reset_day0_guard.py tests/unit/test_e2e_stack_config.py tests/unit/test_integration_no_manual_app_state_audit.py tests/unit/test_zero_orphan_sql_adapters_audit.py tests/unit/test_codebase_architectural_anti_patterns_audit.py -v`: **`35 passed` (`100 %`)**.
- **Layer 2 (PG18 + Redis Vertical Integration + `09_reset_db_first_boot.py` non-regression)**:
  - `.venv/bin/pytest tests/integration/test_e2e_reset_day0_postgres18_and_redis.py -v`: **`1 passed` (`19.90s`)**.
  - Full suite of existing tests invoking `09_reset_db_first_boot.py` (`test_story_6_4`, `test_story_9_2`, `test_platform_auth_modes_2fa_and_local_isolation`, `test_story_7_1`, `test_story_7_2`, `test_story_7_4`, `test_story_16_2`, `test_story_16_3`, `test_story_20_3`): **`11 passed` (`128.73s`)**.
- **Layer 5 (Chained Playwright Run `03 -> 04 -> shell`, `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-verify-23-1`)**:
  - `RestrictViolationError` in `beforeEach` (`resetDay0()`): **`0` occurrences** (`87` cascading failures from Epic 22 completely resolved).
  - `03-human-led-anchor-and-arbitration.spec.ts`: **`2/2 passed`** (`desktop-cockpit` `15.9s`, `mobile-companion` `12.7s`).
  - `04-multi-actor-claim-sse.spec.ts`: **`2/2 passed`** (`desktop-cockpit` `5.4s` & `5.0s` — previously blocked at `beforeEach` in Epic 22), **`2 skipped`** (expected `mobile-companion` skip).
  - `shell.spec.ts`: `resetDay0()` runs without error across all `8` cases (`4` desktop + `4` mobile), all of which reach the shell and only hit the pre-existing `HTTP 401` errors on `/api/v1/org-units`, `/api/v1/orchestration/state`, and `/api/v1/users/me/preferences` at Day 0 (scope of `Story 23.2` / `Story 23.4`).
