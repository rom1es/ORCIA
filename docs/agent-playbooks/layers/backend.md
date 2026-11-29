# ORCIA Backend Layer Rules (`apps/api`, `apps/worker`, `packages/orcia-*`, `infra/migrations`)

Load before editing backend packages, workers, routers, or Alembic migrations.

- **[R-CORE-08]** Database & API invariants: use `UUIDv7` PKs; immutable raw-SQL Alembic migrations (`Expand -> Backfill -> Contract`, never import ORM models); preserve append-only `audit_ledger` & `blackboard_snapshots` triggers; return RFC 9457 `application/problem+json` with `trace_id`; enforce `RunAccessGuard`/`ScopeAccessGuard` (`403 ERR_OBSERVER_MODE_READ_ONLY`); keep DBOS/Dramatiq/Outbox steps idempotent with zero blocking I/O in ASGI or `N+1` SQL loops.
- **[R-CORE-09]** FastAPI, SSE & Security (`TID251`): zero sync HTTP/DB clients in routers (`app.state.http_client`, `AsyncSession`); SSE `/stream` must use real network `AsyncIterator` (no `.split(" ")`); keep LLM adapters, ontology (`OntologyGovernanceService`), and `locale` vendor/hat/language-agnostic; zero silent `except Exception:` blocks; validate external URLs with `is_safe_llm_endpoint_url`.

## Python Testing & Contract Hygiene
- **Domain-named test files**: Never name a new Python test file `test_story_*` (`scripts/lint_tests.py` enforces a frozen `story_files` allowlist); name new files by domain and tag them with `@pytest.mark.story("<id>")`.
- **Unit diff-cover without greenlet stalls**: For unit coverage gates (`>= 90%`), run `.venv/bin/coverage run -m pytest -q --tb=short <targets>`, `.venv/bin/coverage combine`, `.venv/bin/coverage xml`, and `.venv/bin/python -m diff_cover.diff_cover_tool coverage.xml --compare-branch=main --fail-under=90`, then immediately delete `.coverage*` and `coverage.xml`. Never combine coverage with PG18 `testcontainers` (`--no-cov`, `R-CORE-03`).
- **Contract parity**: Whenever FastAPI routes or Pydantic schemas change, regenerate and verify `0`-diff on `packages/api-client/openapi.json`, generated TS client, and Vitest mocks (`scripts/export_openapi.py --check` + `scripts/generate_vitest_openapi_mocks.py --check`).
