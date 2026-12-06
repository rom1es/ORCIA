---
title: 'OPT-07: Wire CI uv and Playwright caches, reuse single Vite build across 4 shards, and slim e2e-merge-and-check'
type: refactor
ticket: '2'
created: '2026-12-06'
status: done
baseline_revision: '7d041685e20d920822d8bbc34f66b83e001d1ed1'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: auto
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - .github/workflows/ci.yml
  - .github/workflows/e2e.yml
  - apps/web/playwright.config.ts
  - docs/testing-strategy.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-04, REQ-05, REQ-06, INV-2, OKR-2

**Problem:** Every CI job in `.github/workflows/ci.yml` and `.github/workflows/e2e.yml` runs `astral-sh/setup-uv@v5` without working cache invalidation (no `uv.lock` is tracked in git), all 4 Playwright shards re-download Chromium into `~/.cache/ms-playwright` and recompile the Vite SPA (`4×` builds), and `e2e-merge-and-check` wastes runner minutes on `uv sync`, `pnpm install`, and a duplicate `pnpm site:check`.

**Approach:** Enable `setup-uv@v5` caching with `cache-dependency-glob: "**/pyproject.toml"` across both workflows, add a single `build-web-e2e` job compiling and uploading `apps/web/dist` once per run, cache `~/.cache/ms-playwright` keyed by the exact installed `@playwright/test` version with conditional `install --with-deps` / `install-deps`, gate `apps/web/playwright.config.ts` on `ORCIA_E2E_SKIP_BUILD` (fail-closed if `dist/index.html` is absent), and strip redundant installs/`site:check` from `e2e-merge-and-check`.

## Boundaries & Constraints

**Always:**
- `INV-2`: Preserve `cov_hook`, `coverage run --parallel-mode --branch -m pytest ... --no-cov`, `coverage_gate --mode enforce`, and `diff-cover --fail-under=80` in `.github/workflows/ci.yml`.
- Keep `pnpm site:check` active as a blocking check in `static-and-contracts` (`.github/workflows/ci.yml`).
- Preserve default local `pnpm run build && node scripts/run-next.mjs start ...` behavior in `apps/web/playwright.config.ts` when `ORCIA_E2E_SKIP_BUILD` is unset.
- Keep `e2e-merge-and-check` job ID stable for status-check references.

**Never:**
- Never touch `OPT-08`–`OPT-13` (`apps/web/vitest.config.ts` jsdom split, Playwright `@mobile` tags / `.skip` allowlist / `--timeout=35000` override, `create_app()` unit migration, standalone PG18 containers, consolidations, Tier-1 coverage, or `docs/testing-strategy.md`).
- Never use `restore-keys` prefix fallback on `~/.cache/ms-playwright`.
- Never run `git commit` without explicit user instruction.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-04 | `uv` cache key resolution | All 4 `ci.yml` jobs + `playwright-e2e-sharded` in `e2e.yml` | `enable-cache: true` + `cache-dependency-glob: "**/pyproject.toml"` matches all 5 workspace `pyproject.toml` manifests | Zero unmatched-glob warnings; invalidates on any `pyproject.toml` edit |
| REQ-04 | Playwright cache miss vs. hit | Exact key `playwright-${{ runner.os }}-${{ steps.playwright-version.outputs.version }}` | Miss runs `playwright install --with-deps chromium`; hit skips download and runs `playwright install-deps chromium` | Exact version key prevents stale browser reuse |
| REQ-05 | Prebuilt `dist` present (`ORCIA_E2E_SKIP_BUILD=1`) | `apps/web/dist/index.html` exists | `webServer[1].command` runs `node scripts/run-next.mjs start --host ... --port ...` directly without `pnpm run build` | `00-stack-smoke.spec.ts` passes cleanly |
| REQ-05 | Prebuilt `dist` missing (`ORCIA_E2E_SKIP_BUILD=1`) | `apps/web/dist/index.html` absent | Fail closed immediately when loading `playwright.config.ts` with actionable `Error` | Prevents silent 60s `vite preview` timeout |
| REQ-05 | Default local run (`ORCIA_E2E_SKIP_BUILD` unset / `"0"`) | Standard local developer run | `webServer[1].command` preserves `pnpm run build && node scripts/run-next.mjs start --host ... --port ...` | Local workflow unchanged |
| REQ-06 | `build-web-e2e` fails vs. shard fails | `needs.playwright-e2e-sharded.result` is `skipped` vs. `failure` | `e2e-merge-and-check` skips when shards are `skipped`/`cancelled`, runs on `success`/`failure` using system `python3` | Preserves trace/screenshot consolidation without wasted minutes |

</frozen-after-approval>

## Code Map

- `.github/workflows/ci.yml` -- Add `enable-cache: true` + `cache-dependency-glob: "**/pyproject.toml"` to all 4 `astral-sh/setup-uv@v5` steps (`L21-23`, `L99-101`, `L138-140`, `L181-183`).
- `.github/workflows/e2e.yml` -- Add `build-web-e2e` job, wire `playwright-e2e-sharded` to download `orcia-web-e2e-dist`, cache `uv` (`**/pyproject.toml`) + `~/.cache/ms-playwright`, set `ORCIA_E2E_SKIP_BUILD: "1"`, and slim `e2e-merge-and-check`.
- `apps/web/playwright.config.ts` -- Support `ORCIA_E2E_SKIP_BUILD` (`"1"` / `"true"`) with fail-closed `dist/index.html` check while keeping default local `pnpm run build && ...` intact.

## Tasks & Acceptance

**Execution:**
- [x] `.github/workflows/ci.yml` -- Enable `setup-uv@v5` caching with `cache-dependency-glob: "**/pyproject.toml"` across all 4 jobs -- Fixes unmatched `uv.lock` warning (`REQ-04`).
- [x] `.github/workflows/e2e.yml` -- Add `build-web-e2e` single SPA build job, enable `setup-uv@v5` & `~/.cache/ms-playwright` caches, download prebuilt `dist` + set `ORCIA_E2E_SKIP_BUILD=1` on shards, and slim `e2e-merge-and-check` -- Eliminates redundant installs, Chromium downloads, `4×` builds, and duplicate `site:check` (`REQ-04`, `REQ-05`, `REQ-06`, `OKR-2`).
- [x] `apps/web/playwright.config.ts` -- Skip `pnpm run build &&` when `ORCIA_E2E_SKIP_BUILD` is `"1"`/`"true"` with fail-closed `dist/index.html` check -- Reuses prebuilt SPA safely while preserving local default (`REQ-05`).

**Acceptance Criteria:**
- REQ-04: WHEN CI jobs run in `.github/workflows/ci.yml` and `.github/workflows/e2e.yml`, every `setup-uv@v5` step shall enable caching with `cache-dependency-glob: "**/pyproject.toml"` and `playwright-e2e-sharded` shall cache `~/.cache/ms-playwright` by exact `@playwright/test` version.
- REQ-05: WHEN `.github/workflows/e2e.yml` runs 4 E2E shards, `build-web-e2e` shall compile `apps/web/dist` once, upload `orcia-web-e2e-dist`, and each shard shall serve it with `ORCIA_E2E_SKIP_BUILD=1` without invoking `vite build`.
- REQ-06 (OKR-2): WHEN `e2e-merge-and-check` merges shard JSON reports, it shall omit `checkout`, `setup-uv`, `uv sync`, `setup-node`, `pnpm install`, and duplicate `pnpm site:check`, using system `python3` stdlib instead.

## Implementation Notes

- Verified `apps/web/dist/index.html` mtime remained unchanged (`1796574150` before and after) during `ORCIA_E2E_SKIP_BUILD=1 pnpm --filter @orcia/web exec playwright test e2e/00-stack-smoke.spec.ts --project=desktop-cockpit` (`2 passed` in `47.5s`), proving `vite build` was not re-invoked.
- Verified fail-closed error (`ORCIA_E2E_SKIP_BUILD=1 requires prebuilt ...`) when `apps/web/dist/index.html` is absent.

## Plan Change Log

## Review Triage Log

### Pass 1 (`quick`: `research` / `flash`)
- **Verdict counts:** `0` high, `0` medium, `0` low (`ZERO_FINDINGS`).
- Confirmed all `5` `setup-uv@v5` steps use `enable-cache: true` + `cache-dependency-glob: "**/pyproject.toml"`, `build-web-e2e` + `orcia-web-e2e-dist` + `ORCIA_E2E_SKIP_BUILD=1` + `~/.cache/ms-playwright` exact version cache (`1.64.1`), slimmed `e2e-merge-and-check` (`python3` stdlib), `INV-2` coverage steps intact, and zero `OPT-08`–`OPT-13` leakage.

## Design Notes

1. **Dependency Glob `**/pyproject.toml`:** No `uv.lock` or `requirements*.txt` is tracked in git; matching all 5 workspace `pyproject.toml` files ensures `setup-uv@v5` invalidates cache on any dependency edit.
2. **Exact Playwright Cache Key:** Keying on `playwright-${{ runner.os }}-${{ steps.playwright-version.outputs.version }}` without `restore-keys` avoids stale Chromium revision mismatches while running `playwright install-deps chromium` on cache hit so OS libraries are present.

## Verification

### AD-17 Test Delta
- **L1a Python Unit:** N/A (no Python application or unit code modified).
- **L1b TS / Vitest:** N/A (no React/TS source behavior modified).
- **L2 PG18 / Redis / S3:** N/A (no persistence or integration test code modified).
- **L3 Contract / OpenAPI:** N/A (no OpenAPI or connector port change).
- **L4 Cognitive Evals ($0):** N/A (no cognitive eval or LLM prompt change).
- **Security / Red-Team:** N/A (no auth/RBAC/SSRF boundary change).
- **L5 Playwright E2E:** Extend `apps/web/playwright.config.ts` verification via `ORCIA_E2E_SKIP_BUILD=1` on `e2e/00-stack-smoke.spec.ts --project=desktop-cockpit` + fail-closed missing-`dist` check + workflow YAML structural validation.

**Commands:**
- `.venv/bin/python -c ...` (YAML structural assertions on `.github/workflows/{ci,e2e}.yml`) -- expected: `rc=0`.
- `ORCIA_E2E_SKIP_BUILD=1 pnpm --filter @orcia/web exec playwright test --list` (with `dist/index.html` absent) -- expected: non-zero exit with `ORCIA_E2E_SKIP_BUILD=1 requires prebuilt`.
- `pnpm --filter @orcia/web build` + `ORCIA_E2E_SKIP_BUILD=1 pnpm --filter @orcia/web exec playwright test e2e/00-stack-smoke.spec.ts --project=desktop-cockpit` -- expected: `rc=0` and `apps/web/dist/index.html` mtime unchanged.
- `.venv/bin/python scripts/agent_check.py static` -- expected: `rc=0`.
- `pnpm site:check` -- expected: `rc=0`.
