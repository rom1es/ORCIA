# 2026-11-08 — TEST-01b: GitHub Actions CI Workflow for `pnpm e2e`

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-test-01b-workflow-ci-e2e` (`Cross-Cutting Adjustment` — tests/CI, `Epic 13`, ticket `TEST-01b`)
- **Capability(ies)**: `none (hygiene/NFR)` — classification `hygiene`
- **Dedicated branch**: `test/e2e-coverage-plan`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)
- No `.github/workflows` in the repository: the E2E suite (`TEST-01…06`) only ran locally.
- The E2E stack starts its containers via testcontainers (`infra/scripts/e2e/e2e_stack.py`): the runner must provide Docker (`ubuntu-latest` provides it).
- GitNexus impact: zero (CI file). No application code touched.

## 2. Implementation Plan
- `.github/workflows/e2e.yml`: checkout, `uv sync --all-packages --extra dev` (creates `.venv/` expected by the stack), pnpm/Node 22, `playwright install --with-deps chromium`, pre-pull `pgvector/pgvector:pg18` + `redis:7.4-alpine`, `pnpm e2e`, upload `playwright-report` / `test-results`.

## 3. Summary of Changes & Results (Post-Implementation)
- File created, valid YAML (`yaml.safe_load`).
- **Not verified under live conditions**: a GitHub Actions workflow cannot be executed from this environment; first execution to be observed on the next PR (risks: `uv sync` missing the expected extra, duration > 30 min, `--with-deps`). Ticket left in `review`.
- Other jobs (lint, pytest, `site:check`) not included — out of ticket scope.
