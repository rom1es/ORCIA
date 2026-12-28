## Summary

<!-- Briefly describe what this PR changes and why. -->

## Linked Issue

<!-- e.g. Fixes #123 -->

## Type of Change

- [ ] Bug fix
- [ ] Feature
- [ ] Refactor / chore
- [ ] Documentation
- [ ] Security fix (if sensitive, use GitHub Security Advisories instead — see `SECURITY.md`)

## Verification Checklist

- [ ] `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- [ ] `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`
- [ ] `.venv/bin/lint-imports`
- [ ] `.venv/bin/python scripts/lint_spine.py --workspace docs/architecture`
- [ ] Relevant `pytest` suites passed (unit / contract / security / integration as applicable)
- [ ] `pnpm turbo run lint typecheck test`
- [ ] `pnpm site:check` and `pnpm ds:check` (if routes, capabilities, spine, or UI changed)
- [ ] OpenAPI client & mocks regenerated if API schemas changed (`scripts/export_openapi.py` / `scripts/generate_vitest_openapi_mocks.py`)
- [ ] `THIRD_PARTY_LICENSES` updated and verified if dependencies changed (`scripts/generate_third_party_licenses.py --check`)
- [ ] New dependencies (if any) are Apache-2.0 compatible
