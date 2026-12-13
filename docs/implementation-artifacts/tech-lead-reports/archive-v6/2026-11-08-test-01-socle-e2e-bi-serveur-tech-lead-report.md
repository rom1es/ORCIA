# 2026-11-08 — TEST-01: Dual-Server Playwright E2E Foundation (FastAPI + Vite + Ephemeral PG18/Redis)

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-test-01-socle-e2e-bi-serveur` (`Cross-Cutting Adjustment` — testing, `Epic 13`, ticket `TEST-01`)
- **Capability(ies)**: `none (hygiene/NFR)` — classification `hygiene`; unblocks `docs → runtime` promotion of capabilities (`CAP-ACT-5`, `TEST-04..06`)
- **Author / Context**: `AD-17` pyramid audit: only a single `webServer` (Vite) in `apps/web/playwright.config.ts`, no backend and no PostgreSQL 18 $\rightarrow$ no real `Browser → Vite → api-client → FastAPI → PG18` journey.
- **Dedicated branch**: `test/e2e-bi-server-foundation`
- **Associated commits**: to be filled in.

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- The Vite proxy (`/api` $\rightarrow$ `ORCIA_API_HOST:ORCIA_API_PORT`, default `127.0.0.1:8000`) already existed; the FastAPI server and a dedicated database were missing.
- **Critical risk**: `infra/scripts/maintenance/09_reset_db_first_boot.py --apply` truncates mutable tables in the database resolved by `resolve_database_url()`. Run with the dev `.env` (`POSTGRES_PORT=5433`), it would **wipe the dev database**. Therefore the foundation must: (a) never read the dev `.env` (`ORCIA_ENV_FILE` pointing to a non-existent file — `load_orcia_env` loads nothing and explicit environment takes precedence, `override=False`), (b) refuse any reset if the URL does not belong to an ephemeral E2E database (tested guardrail).
- Dev ports (API `8000`, web `3100`, PG `5433`, Redis `6380`) are occupied by the local environment: the foundation uses dedicated ports (API `8100`, web `3101`) and random container ports.
- Playwright parallelism (`fullyParallel`) is incompatible with a shared database being reset: `workers: 1`.

### 1.2 Exploration, GitNexus Impact, Factorization & Debt
- **GitNexus**: no `orcia_core` / `orcia_api` / `apps/web` symbols modified (`infra/` tooling + Playwright config + specs) $\rightarrow$ zero application impact.
- **Factorization**: reuse of `resolve_database_url`, existing `alembic.ini`, `09_reset_db_first_boot.py` (invoked as-is), and `DeterministicCassetteLLM` via `ORCIA_USE_CASSETTE_LLM=true`; container images identical to `tests/integration/` (`pgvector/pgvector:pg18`, `redis:7.4-alpine`).
- **Testable pure logic** (TDD) isolated in `infra/scripts/e2e/e2e_stack_config.py`: isolated environment construction, safety guardrail, state file; orchestration (containers, uvicorn) in `e2e_stack.py`.
- **Line count**: every file < 200 lines.
- **Debt / tickets**: CI integration of `pnpm e2e` — no `.github/workflows` in the repository $\rightarrow$ added to `TEST-01b` (open); `TEST-02` (obsolete `shell.spec`) remains separate.

---

## 2. Implementation Plan

### 2.1 Alembic — no new migration; `alembic upgrade head` run on the ephemeral database.
### 2.2 Hexagonal Core & Workers — not applicable.
### 2.3 Tooling
- `infra/scripts/e2e/e2e_stack_config.py`: `build_api_env`, `is_isolated_e2e_database_url`, `write_state`/`read_state`.
- `infra/scripts/e2e/e2e_stack.py`: starts PG18 + Redis (testcontainers), runs migrations, writes state, starts `uvicorn orcia_api.main:create_app --factory` on `127.0.0.1:8100`, cleans up on `SIGTERM`/`SIGINT`.
- `infra/scripts/e2e/reset_day0.py`: reads state, refuses if database is not isolated, executes `09_reset_db_first_boot.py --apply` with the isolated environment.
- Tests: `tests/unit/test_e2e_stack_config.py` (red $\rightarrow$ green).
### 2.4 Interface / E2E
- `apps/web/playwright.config.ts`: `webServer: [API stack, Vite]`, dedicated ports, `reuseExistingServer: false`, `workers: 1`, 180s timeout.
- `apps/web/e2e/support/day0.ts`: `resetDay0()` (calls `reset_day0.py`).
- `apps/web/e2e/00-stack-smoke.spec.ts`: API health via the Vite proxy + Day 0 modal after reset.
- `.gitignore`: `.orcia-run/` state file already ignored (reused).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files
| File | Kind | Description |
| :--- | :--- | :--- |
| `infra/scripts/e2e/e2e_stack_config.py` | Created | Isolated environment (dev `.env` never read, LLM cassette, test secrets), `is_isolated_e2e_database_url` guardrail, state file |
| `infra/scripts/e2e/e2e_stack.py` | Created | Ephemeral PG18 `pgvector` + Redis 7.4 (testcontainers), `alembic upgrade head`, FastAPI `:8100`, teardown on SIGTERM |
| `infra/scripts/e2e/reset_day0.py` | Created | Day 0 reset via `09_reset_db_first_boot.py --apply`, refused outside E2E database |
| `apps/web/playwright.config.ts` | Modified | `webServer[]` (stack + Vite `:3101`), `workers: 1`, `reuseExistingServer: false`, `gracefulShutdown: SIGTERM` |
| `apps/web/e2e/support/day0.ts` | Created | `resetDay0()` helper |
| `apps/web/e2e/00-stack-smoke.spec.ts` | Created | API health via Vite proxy + Day 0 modal after reset |
| `tests/unit/test_e2e_stack_config.py` | Created | 10 tests (TDD red $\rightarrow$ green) |

### 3.2 Results
- `pnpm e2e`: 4/4 smoke specs green (`desktop-cockpit` + `mobile-companion`), ~28s; `pytest` 10/10; `ruff` and `mypy --strict` green.
- **Verified isolation**: `orcia_e2e` database on a random port; containers and state file removed after the run; dev database (`orcia-postgres:5433`) is never touched.
- **Fixed incident**: without `gracefulShutdown`, Playwright kills the stack with SIGKILL $\rightarrow$ orphaned containers and state; fixed (`SIGTERM`, 30s) and re-verified.
- **Out of scope**: `e2e/shell.spec.ts` (obsolete, pre-Epic 12 selectors) still fails $\rightarrow$ `TEST-02`; CI (no `.github/workflows`) $\rightarrow$ `TEST-01b`.
- `gitnexus_detect_changes` not executed (no application symbols touched); 90% coverage not applicable (`infra/` tooling).
