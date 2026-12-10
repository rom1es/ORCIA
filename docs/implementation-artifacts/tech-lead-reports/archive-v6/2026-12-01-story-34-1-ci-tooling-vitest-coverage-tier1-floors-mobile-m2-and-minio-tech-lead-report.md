# Tech Lead Report — Story 34.1: CI Tooling, Vitest Coverage Baseline, Report-Only Tier-1 Floors, Mobile M2 Gating & MinIO Retirement

**Story:** `34-1-ci-tooling-vitest-coverage-tier1-floors-mobile-m2-and-minio`
**Date:** 2026-12-01
**Status:** Review

## 1. Needs Analysis

Story 34.1 establishes the Wave 1 CI and test-tooling prerequisites for Epic 34 without altering production application behavior:
- **Frontend V8 Coverage Baseline:** `vitest run --coverage` previously failed with `MISSING DEPENDENCY '@vitest/coverage-v8'`. Both `@orcia/web` and `@orcia/ui` require `@vitest/coverage-v8` (documented in `ARCHITECTURE-SPINE.md`), excluding `**/packages/api-client/src/generated/**` and capturing live baselines.
- **Report-Only Tier-1 Floors:** Wire Tier-1 per-module branch coverage reporting into `scripts/agent_check_lib/coverage_gate.py` and `.github/workflows/ci.yml` strictly in **report-only / ratchet mode** alongside blocking `diff-cover --fail-under=85` (hard-blocking Tier-1 `>= 85%` gates are deferred to Stories `34.6a1`–`34.6c`).
- **Playwright Option M2 (`ACTION_ITEM-23.6`):** Restrict `mobile-companion` in default PR runs via `testMatch: /05-mobile-companion-and-rgaa\.spec\.ts/` (`128 -> 66` listed tests), while enabling `ORCIA_E2E_FULL_MOBILE=1` on `schedule` and `workflow_dispatch` in `.github/workflows/e2e.yml`.
- **Container Hygiene:** Migrate deprecated `testcontainers.postgres` / `testcontainers.redis` imports in `infra/scripts/e2e/e2e_stack.py` to `testcontainers.community.*` + `LogMessageWaitStrategy`, and migrate `tests/integration/test_real_containers.py` from `minio/minio` to `chrislusf/seaweedfs:4.17` while keeping it a standalone container test.

## 2. Implementation Plan

1. **Vitest V8 Coverage & Spine (Files 1–6):**
   - Add `@vitest/coverage-v8` (`^3.2.0`) to `apps/web/package.json` and `packages/ui/package.json`, run `pnpm install` (`pnpm-lock.yaml`), and pin the resolved version in `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md`.
   - Configure `coverage` (`provider: "v8"`, `reporter: ["text", "json-summary"]`, excluding `**/packages/api-client/src/generated/**` and `src/__tests__/**`) in `apps/web/vitest.config.ts` and `packages/ui/vitest.config.ts`.
2. **Report-Only Tier-1 Floors (Files 7–8):**
   - Add `TIER1_DOMAIN_SPECS`, `evaluate_tier1_coverage_xml`, and a `--mode report-only` CLI in `scripts/agent_check_lib/coverage_gate.py`.
   - Invoke `.venv/bin/python -m scripts.agent_check_lib.coverage_gate --xml coverage-combined.xml --mode report-only` in `.github/workflows/ci.yml`.
3. **Playwright Option M2 (Files 9–10):**
   - Gate `mobile-companion` in `apps/web/playwright.config.ts` using `ORCIA_E2E_FULL_MOBILE`.
   - Wire `schedule` + `workflow_dispatch` (`full_mobile`) in `.github/workflows/e2e.yml`.
4. **Container Hygiene (Files 11–12):**
   - Update `infra/scripts/e2e/e2e_stack.py` to `testcontainers.community.*` and `LogMessageWaitStrategy`.
   - Replace `minio/minio` with `chrislusf/seaweedfs:4.17` and `SeaweedFsS3HttpBackend` in `tests/integration/test_real_containers.py`.

## 3. Summary of Changes

### Modified Files (12 Story 34.1 Files + Governance Closeout)
1. `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` — Added `@vitest/coverage-v8` (`3.2.7`) to the Stack table.
2. `apps/web/package.json` — Added `@vitest/coverage-v8: ^3.2.0` (`devDependencies`).
3. `packages/ui/package.json` — Added `@vitest/coverage-v8: ^3.2.0` (`devDependencies`).
4. `pnpm-lock.yaml` — Updated workspace lockfile for `@vitest/coverage-v8@3.2.7`.
5. `apps/web/vitest.config.ts` — Configured V8 coverage (`text`, `json-summary`), `include: ["src/**/*.{ts,tsx}"]`, excluded `**/packages/api-client/src/generated/**` and `src/__tests__/**`, and scoped `--coverage` runs (`testTimeout: 15000`, `maxWorkers: 4`) while keeping default `vitest run` strict at `5000ms`.
6. `packages/ui/vitest.config.ts` — Configured V8 coverage (`text`, `json-summary`) excluding `**/packages/api-client/src/generated/**` and `src/__tests__/**`.
7. `.github/workflows/ci.yml` — Added report-only Tier-1 branch coverage reporting (`.venv/bin/python -m scripts.agent_check_lib.coverage_gate --xml coverage-combined.xml --mode report-only`) alongside blocking `diff-cover --fail-under=85`.
8. `scripts/agent_check_lib/coverage_gate.py` — Added `TIER1_DOMAIN_SPECS`, `evaluate_tier1_coverage_xml` (report-only by default; exit `0`), and `main()` CLI; updated stale `90%` docstrings to `85%`.
9. `apps/web/playwright.config.ts` — Implemented Option M2 (`ACTION_ITEM-23.6`): `mobile-companion` uses `testMatch: /05-mobile-companion-and-rgaa\.spec\.ts/` by default unless `ORCIA_E2E_FULL_MOBILE` is `"1"` or `"true"`.
10. `.github/workflows/e2e.yml` — Added `schedule` (nightly `0 3 * * *`) and `workflow_dispatch.inputs.full_mobile`, setting `ORCIA_E2E_FULL_MOBILE=1` on scheduled/manual full runs and `0` on PR `workflow_call` runs.
11. `infra/scripts/e2e/e2e_stack.py` — Migrated `testcontainers.postgres` / `testcontainers.redis` imports to `testcontainers.community.*` (with `<4.10` fallback) and `LogMessageWaitStrategy`.
12. `tests/integration/test_real_containers.py` — Retired `minio/minio` & `_MinioContainerBucketBackend` in favor of `chrislusf/seaweedfs:4.17` & `SeaweedFsS3HttpBackend` (`test_redis7_atomic_presence_lock_and_seaweedfs_cas_storage`), keeping it a standalone container test.

### Governance, Generated Sync & Pre-Commit Hygiene
- `docs/implementation-artifacts/sprint-status.yaml` — Updated `epic-34: in-progress` and `34-1-...: review`.
- `docs/implementation-artifacts/tech-lead-reports/README.md` — Regenerated via `scripts/generate_tlr_index.py`.
- `apps/web/src/generated/orciaSiteManifest.ts` & `docs/site-catalog/index.html` — Regenerated via `pnpm site:sync` per `[R-CORE-11]` after updating `ARCHITECTURE-SPINE.md`.
- `.pre-commit-config.yaml` — Added `exclude: '^pnpm-lock\.yaml$'` to `detect-secrets` (user-approved fix for `detect-secrets` v1.5.0 missing `pnpm-lock.yaml` in `is_lock_file`).

### Live Vitest Coverage Baselines
| Package | Files / Tests | Statements | Branches | Functions | Lines |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `@orcia/web` | `115` files / `414` tests (`191.82s`) | `89.91%` (`52062/57901`) | `76.16%` (`6554/8605`) | `74.39%` (`1232/1656`) | `89.91%` (`52062/57901`) |
| `@orcia/ui` | `43` files / `165` tests (`23.30s`) | `76.18%` (`22828/29965`) | `76.38%` (`2905/3803`) | `66.81%` (`604/904`) | `76.18%` (`22828/29965`) |

### Verification Results
- `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: `ok: true`, `total_findings: 0`
- `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`
- `.venv/bin/ruff check` & `.venv/bin/ruff format --check` on touched Python files: passed
- `scripts/agent_check_lib/coverage_gate.py --mode report-only` synthetic XML smoke check: `rc=0`
- `pnpm --filter @orcia/web exec playwright test --list`: `Total: 66 tests in 29 files` (default M2) / `Total: 128 tests in 29 files` (`ORCIA_E2E_FULL_MOBILE=1`)
- `.venv/bin/pytest tests/integration/test_real_containers.py -q --tb=short --no-cov`: `2 passed` (PG18 + Redis 7.4 + SeaweedFS 4.17)
