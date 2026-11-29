# ORCIA Backend Layer Rules (`apps/api`, `apps/worker`, `packages/orcia-*`, `infra/migrations`)

Load before editing backend packages, workers, routers, or Alembic migrations.

- **[R-CORE-08]** Database & API invariants: use `UUIDv7` PKs; immutable raw-SQL Alembic migrations (`Expand -> Backfill -> Contract`, never import ORM models); preserve append-only `audit_ledger` & `blackboard_snapshots` triggers; return RFC 9457 `application/problem+json` with `trace_id`; enforce `RunAccessGuard`/`ScopeAccessGuard` (`403 ERR_OBSERVER_MODE_READ_ONLY`); keep DBOS/Dramatiq/Outbox steps idempotent with zero blocking I/O in ASGI or `N+1` SQL loops.
- **[R-CORE-09]** FastAPI, SSE & Security (`TID251`): zero sync HTTP/DB clients in routers (`app.state.http_client`, `AsyncSession`); SSE `/stream` must use real network `AsyncIterator` (no `.split(" ")`); keep LLM adapters, ontology (`OntologyGovernanceService`), and `locale` vendor/hat/language-agnostic; zero silent `except Exception:` blocks; validate external URLs with `is_safe_llm_endpoint_url`.

## Python Testing, Runtime Budgets & Contract Hygiene
- **Domain naming & canonical pytest markers**: Never embed Epic, Story, AC, or UJ identifiers in filenames (`test_story_*` is blocked by `scripts/lint_tests.py`), class names, or `def test_*` names; name tests by domain and invariant, and tag traceability only with `@pytest.mark.story("<id>")`. Use only registered markers: `unit`, `integration`, `security`, `contract`, `eval`, `perf`, `contract_fuzz`, `story("<id>")`.
- **Unit (`L1a`) mock cap, speed & zero repeated app boot**:
  - Target **`< 100 ms`** per unit test (**`<= 1.0 s`** hard cap via `scripts/agent_check.py budget`); run fast suites in parallel (`-n auto` / `-n 4 --dist loadfile`).
  - Target **`<= 5` mocks** per test; **`> 10` mocks is forbidden**. Never write white-box tests coupled to SQLAlchemy session/connection call sequences — use `tests/unit/fakes/` or promote the assertion to an `L2` PG18 test.
  - Never call `create_app()` or `app.openapi()` inside individual unit tests. Contract, OpenAPI, and route-audit tests MUST share a **read-only session-scoped `create_app()` fixture**.
  - Never write tests solely to cover declarative files (`apps/api/src/orcia_api/schemas/*`, `*_locales.py`, `*_error_catalog.py`, `ports/*.py`, `orcia_kernel/*.py`, `testing/*`, `e2e_test_hooks.py`); use `# pragma: no cover` only for unreachable defensive guards with an inline rationale.
- **Single canonical security matrix**: Keep one exhaustive parametrized matrix per security policy in `tests/security/` (SSRF, Codegraph RBAC, webhook HMAC, `READ_ONLY_OBSERVER`, tenant isolation, canary secrets). Entry-point tests outside `tests/security/` perform at most 1 thin wiring check confirming delegation to the guard.
- **Shared integration topology & Alembic catalog checks (`L2`)**:
  - Reuse `tests/integration/_shared_topology_fixture.py` (`SharedIntegrationTopology` with per-test template DB cloning). Dedicated standalone containers are permitted ONLY for crash/kill/restart scenarios explicitly approved in TLR `§1.2`.
  - Use standardized image tags only: `pgvector/pgvector:pg18`, `redis:7.4.2-alpine`, `chrislusf/seaweedfs:4.17`.
  - Alembic reversibility tests (`upgrade -> downgrade -> upgrade`) MUST assert PostgreSQL catalog state (`information_schema` / `pg_indexes` / triggers) — never only `subprocess.run(..., check=True)`.
- **Honest executable `diff-cover`, Tier-1 `mutmut` & `perf` isolation**:
  - Never combine the `pytest --cov` plugin with `testcontainers` (`R-CORE-03`). For executable `diff-cover` (`>= 85%`), run `.venv/bin/coverage run --parallel-mode -m pytest --no-cov -q --tb=short -m "not contract_fuzz and not perf" <targets>`, `.venv/bin/coverage combine`, `.venv/bin/coverage xml`, and `.venv/bin/python -m diff_cover.diff_cover_tool coverage.xml --compare-branch=main --fail-under=85`, then immediately `rm -f .coverage .coverage.* coverage.xml`.
  - **Tier-1 high-risk modules** (Auth/IAM/OIDC/2FA, LLM bridge & prompt sanitization, destructive ops & isolation, core pack closure/export) require `>= 85%` real branch coverage and `>= 75%` `mutmut` mutation score. When mutating `apps/api` (`orcia_api.*`), run `mutmut` from `apps/api` (`source_paths = ["src"]`) so module keys resolve cleanly, then delete `apps/api/mutants` and `mutants/`.
  - Tag latency benchmarks `@pytest.mark.perf`, exclude them from fast runs and ALL coverage instrumentation (`--no-cov`), and compute true `p95` over `>= 20` warm samples.
- **Contract parity**: Whenever FastAPI routes or Pydantic schemas change, regenerate and verify `0`-diff on `packages/api-client/openapi.json`, generated TS client, and Vitest mocks (`scripts/export_openapi.py --check` + `scripts/generate_vitest_openapi_mocks.py --check`).
