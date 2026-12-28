# Contributing to ORCIA

Thank you for your interest in contributing to **ORCIA**. This guide covers standard local setup, verification checks, licensing requirements, and pull request workflows.

## Prerequisites

- **Docker** and **Docker Compose v2**
- **Python** `>= 3.12` and [**uv**](https://docs.astral.sh/uv/)
- **Node.js** `>= 22.0.0` and **pnpm** `>= 10.6.0` (`corepack enable && corepack prepare pnpm@10.6.0 --activate`)
- **Git**

## 5-Minute Contributor Setup

```bash
# 1. Configure local environment and encryption keys
cp .env.example .env
./manage.sh init-secrets

# 2. Install Python and TypeScript dependencies from locked manifests
uv sync --frozen --all-packages --extra dev
pnpm install --frozen-lockfile

# 3. Start PostgreSQL 18 (+pgvector), Redis, and SeaweedFS, then migrate
pnpm db:up
pnpm db:migrate
```

Optional demo seed and local runtime:

```bash
pnpm db:seed:demo
./manage.sh start all
```

## Standard Local Verification

Run the same checks enforced by Tier A pull request CI before opening a PR:

```bash
# Static analysis, formatting, strict typing & architecture boundaries
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker
.venv/bin/lint-imports
.venv/bin/python scripts/lint_spine.py --workspace docs/architecture

# Contract, index & design-system sync checks
.venv/bin/python scripts/export_openapi.py --check
.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check
.venv/bin/python scripts/generate_test_fixture_index.py --check
.venv/bin/python scripts/generate_capabilities_index.py --check
pnpm site:check
pnpm ds:check

# Frontend lint, typecheck & unit tests
pnpm turbo run lint typecheck test

# Backend fast suites ($0 deterministic cassette LLM)
ORCIA_USE_CASSETTE_LLM=true .venv/bin/pytest \
  tests/unit tests/contract tests/conformance tests/evals tests/security \
  -n auto --dist loadfile --no-cov -m "not contract_fuzz and not perf and not eval_live" -q
```

Integration tests run against real ephemeral PostgreSQL 18, Redis, and SeaweedFS containers via `testcontainers`:

```bash
ORCIA_USE_CASSETTE_LLM=true .venv/bin/pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q
```

## Licensing & Attribution (Apache-2.0)

ORCIA is licensed under the [Apache License 2.0](LICENSE).

- All contributions are submitted under the same Apache-2.0 license.
- Preserve existing copyright, patent, trademark, and attribution notices in [`NOTICE`](NOTICE) and [`THIRD_PARTY_LICENSES`](THIRD_PARTY_LICENSES).
- When adding, removing, or upgrading Python or Node dependencies, regenerate and verify third-party notices:

```bash
.venv/bin/python scripts/generate_third_party_licenses.py
.venv/bin/python scripts/generate_third_party_licenses.py --check
```

### Supply-Chain & License Gates (Tier A PR CI)

Every pull request runs:

- `uvx deptry .` for Python dependency hygiene
- `uvx pip-audit` on exported locked runtime dependencies
- `pnpm audit --audit-level=high` for Node dependencies
- Automated Apache-2.0 compatible license allowlist check across Python and Node packages

## Pull Request & Fork E2E Policy

- Keep PRs focused and include tests covering behavioral changes.
- Update `docs/architecture/ARCHITECTURE-SPINE.md` when introducing new core dependencies or architectural boundaries.
- Regenerate OpenAPI client/mocks and run `pnpm site:sync` when changing API routes, UI routes, or `docs/product/capabilities.yaml`.
- **Playwright E2E policy:** E2E suites run automatically on `main`, nightly schedules, and non-fork PRs. For **external fork PRs**, CI defers Playwright E2E until a maintainer reviews the diff and applies the `run-e2e` label.

## Code of Conduct

All participants are expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md). For security issues, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

## Optional: AI-Assisted & Maintainer Tooling (`uvx eng-guardrails`)

ORCIA has **no dependency** on `eng-guardrails` in `pyproject.toml`, `uv.lock`, or Tier A contributor workflows. Maintainers and contributors using optional AI-assisted guardrails, coverage gates, or test-budget checks can run the standalone CLI directly via a pinned `uvx` invocation:

```bash
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-check budget --max-unit-test-s 2.5
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 python -m eng_guardrails.stacks.python.coverage_gate --repo-root . --xml coverage-combined.xml --mode enforce
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-search --pattern "def main" --path apps
```

For a visual walkthrough of how ORCIA, `eng-guardrails`, and optional BMAD workflows interact (including CI tiers, `.guardrails.toml`, and troubleshooting), see [docs/contributor-workflow-bmad-guardrails.md](docs/contributor-workflow-bmad-guardrails.md).
