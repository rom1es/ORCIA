## ORCIA

Monorepo: TS (`pnpm`, Turborepo, Vite, React 19, TanStack Router/Query, Tailwind CSS 4) + Python (`uv`, FastAPI, DBOS, Dramatiq, SQLAlchemy 2, PostgreSQL 18 + pgvector, Redis 7.4, SeaweedFS).

## Architecture Invariants

- Use `.venv/bin/*` (`python`, `pytest`, `ruff`, `mypy`, `alembic`, `lint-imports`) — never global Python tools.
- Enforce the unidirectional DAG (`lint-imports`): `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api / orcia_worker`. No cycles, no cross-domain `_internal` imports, no framework/SDK imports in `kernel`/`domain`/`ports`.
- Place HTTP/SSE DTOs in `orcia_api/schemas/`, domain errors in `<domain>/errors.py`, DI wiring in the composition root, and unit fakes in `tests/unit/fakes/`.
- Keep `docs/architecture/ARCHITECTURE-SPINE.md` in sync with any new core dependency or architectural boundary (`scripts/lint_spine.py` = 0 findings).
- Keep unit tests (`tests/unit`) socket- and DB-hermetic; run integration tests (`tests/integration`) against real ephemeral PG18/Redis/SeaweedFS containers via `testcontainers`.
- Never pass `pytest --cov` with `testcontainers` — use `coverage run --parallel-mode --branch -m pytest ... --no-cov`.
- Keep OpenAPI 3.1 generated client/mocks in sync (`scripts/export_openapi.py --check`, `scripts/generate_vitest_openapi_mocks.py --check`).
- When modifying API routes, UI routes, or `docs/product/capabilities.yaml`, run `pnpm site:sync` then `pnpm site:check`.
- Keep source files modular (`<= 400` lines; split by subdomain when needed).

## Standard Commands

```bash
uv sync --frozen --all-packages --extra dev
pnpm install --frozen-lockfile
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker
.venv/bin/lint-imports
.venv/bin/python scripts/lint_spine.py --workspace docs/architecture
pnpm turbo run lint typecheck test
pnpm site:check && pnpm ds:check
ORCIA_USE_CASSETTE_LLM=true .venv/bin/pytest tests/unit tests/contract tests/conformance tests/evals tests/security -n auto --dist loadfile --no-cov -m "not contract_fuzz and not perf and not eval_live" -q
```

## Key Paths

- Architecture spine & ADRs: `docs/architecture/`
- Capabilities compact index: `docs/product/capabilities-index.md`
- Test fixture index: `tests/README.md`
- Contribution & Apache-2.0 policy: `CONTRIBUTING.md`
- Security reporting: `SECURITY.md`

## Optional Maintainer Tooling

No guardrail tooling is required in `pyproject.toml` or `uv.lock`. Maintainers may optionally run pinned out-of-band checks via `uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 ...` (see `CONTRIBUTING.md` and `docs/contributor-workflow-bmad-guardrails.md`).
