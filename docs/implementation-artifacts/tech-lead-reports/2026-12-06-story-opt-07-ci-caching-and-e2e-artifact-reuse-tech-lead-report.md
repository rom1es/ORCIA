---
date: 2026-12-06
story: "2"
domain: "Test Infrastructure & CI / Caching & E2E Artifact Reuse (refactor)"
summary: "Enable setup-uv and Playwright Chromium caches across CI, build Vite SPA once across 4 E2E shards, and slim e2e-merge-and-check."
status: done
route: full
baseline_commit: "7d041685e20d920822d8bbc34f66b83e001d1ed1" # pragma: allowlist secret
review_loop_iteration: 0
---

# 2 (`OPT-07`) — Wire CI uv and Playwright caches, reuse single Vite build across 4 shards, and slim e2e-merge-and-check

- **Date**: 2026-12-06
- **Story / Sprint Key**: `2` (`OPT-07`, `epic-test-estate-optimization`)
- **Capability(ies)**: N/A (CI workflows & E2E runner configuration only)
- **Author / Context**: Eliminate unmatched `uv.lock` cache warnings in `setup-uv@v5`, uncached Chromium downloads, `4×` redundant Vite SPA builds across E2E shards, and duplicate `uv sync`/`pnpm install`/`pnpm site:check` inside `e2e-merge-and-check`. | Risk: `medium`
- **Associated Commits**: Uncommitted working tree (baseline `7d041685e20d920822d8bbc34f66b83e001d1ed1`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `medium` (modifies PR CI workflows `.github/workflows/ci.yml`, `.github/workflows/e2e.yml`, and `apps/web/playwright.config.ts`; zero application/domain/security runtime impact)
**Traces:** REQ-04, REQ-05, REQ-06, INV-2, OKR-2

**Problem:** GitHub Actions logs warn `No file matched to [**/uv.lock,**/requirements*.txt]. The cache will never get invalidated` because no `uv.lock` is tracked in git; all 4 Playwright E2E shards re-download Chromium and recompile `apps/web/dist` (`4×` builds); and `e2e-merge-and-check` runs full `checkout`, `uv sync`, `pnpm install`, and duplicate `pnpm site:check` only to merge shard JSON files.

**Approach:** Configure `enable-cache: true` and `cache-dependency-glob: "**/pyproject.toml"` on all 5 `setup-uv@v5` steps across `ci.yml` and `e2e.yml`, introduce a `build-web-e2e` pre-shard job compiling `apps/web/dist` once (`orcia-web-e2e-dist`), cache `~/.cache/ms-playwright` keyed by the exact `@playwright/test` version with conditional `install --with-deps` / `install-deps`, gate `apps/web/playwright.config.ts` on `ORCIA_E2E_SKIP_BUILD` with a fail-closed `dist/index.html` check, and strip redundant setup/`site:check` from `e2e-merge-and-check`.

### 1.2 Exploration, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack & Codebase Checks
- **Python Manifests Tracked (`git ls-files`)**: `pyproject.toml`, `apps/api/pyproject.toml`, `apps/worker/pyproject.toml`, `packages/orcia-core/pyproject.toml`, `packages/orcia-connectors/pyproject.toml` (no `uv.lock` or `requirements*.txt` tracked).
- **SPA Build Portability**: `apps/web/vite.config.ts` and `apps/web/scripts/run-next.mjs` resolve `ORCIA_WEB_HOST`, `ORCIA_WEB_PORT`, `ORCIA_API_HOST`, and `ORCIA_API_PORT` at runtime (`vite preview`), and `apps/web/src` contains `0` `import.meta.env` build-time references.
- **Playwright CLI**: `@playwright/test` resolved version `1.64.1` via `node -p "require('./apps/web/node_modules/@playwright/test/package.json').version"`; `playwright install-deps chromium` available for cache-hit OS library provisioning.

#### 1. Target Symbols & Line Ranges
- `.github/workflows/ci.yml` (`L21-23`, `L99-101`, `L138-140`, `L181-183`): `astral-sh/setup-uv@v5` across `static-and-contracts`, `python-unit-evals-security`, `python-integration-pg18`, and `python-coverage-gate`.
- `.github/workflows/e2e.yml` (`L20-140`): `playwright-e2e-sharded` and `e2e-merge-and-check`.
- `apps/web/playwright.config.ts` (`L38-41`, `L88-101`): `runFullMobile` and `webServer[1]` (`vite build` + `run-next.mjs start`).

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Playwright E2E (`apps/web/e2e/`):** `apps/web/e2e/00-stack-smoke.spec.ts` [canonical smoke]
- **Static & Governance Linters:** `scripts/agent_check.py static`, `pnpm site:check`, `scripts/lint_agent_governance.py`

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
- None matched (CI workflow & Playwright harness optimization only).

**Always:** Preserve `INV-2` (`cov_hook`, `coverage run --parallel-mode --branch -m pytest ... --no-cov`, `coverage_gate --mode enforce`, `diff-cover --fail-under=80`), keep `pnpm site:check` blocking in `static-and-contracts`, keep default local `pnpm run build && node scripts/run-next.mjs start` in `apps/web/playwright.config.ts`, and keep `e2e-merge-and-check` job ID stable.

**Never:** Never modify `OPT-08`–`OPT-13` targets, use `restore-keys` on `~/.cache/ms-playwright`, or run `git commit` without explicit user instruction.

### 1.3 Acceptance Criteria
- REQ-04: WHEN CI jobs run in `.github/workflows/ci.yml` and `.github/workflows/e2e.yml`, every `setup-uv@v5` step shall enable caching with `cache-dependency-glob: "**/pyproject.toml"` and `playwright-e2e-sharded` shall restore/save `~/.cache/ms-playwright` keyed by `playwright-${{ runner.os }}-<installed-@playwright/test-version>`.
- REQ-05: WHEN `.github/workflows/e2e.yml` runs 4 E2E shards, `build-web-e2e` shall compile `apps/web/dist` once (`orcia-web-e2e-dist`) and each shard shall download it and run with `ORCIA_E2E_SKIP_BUILD=1` without invoking `vite build`.
- REQ-06 (OKR-2): WHEN `e2e-merge-and-check` merges shard JSON reports, it shall omit `checkout`, `setup-uv`, `uv sync`, `setup-node`, `pnpm install`, and duplicate `pnpm site:check`, merging reports via system `python3` stdlib.

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-04 | `uv` cache key resolution | All 4 `ci.yml` jobs + `playwright-e2e-sharded` | `enable-cache: true` + `cache-dependency-glob: "**/pyproject.toml"` matches all 5 workspace `pyproject.toml` manifests | Zero unmatched-glob warnings; invalidates on any `pyproject.toml` edit |
| REQ-04 | Playwright cache miss vs. hit | Exact key `playwright-${{ runner.os }}-${{ steps.playwright-version.outputs.version }}` | Miss runs `playwright install --with-deps chromium`; hit runs `playwright install-deps chromium` | Exact version key prevents stale browser reuse |
| REQ-05 | Prebuilt `dist` present (`ORCIA_E2E_SKIP_BUILD=1`) | `apps/web/dist/index.html` exists | `webServer[1].command` runs `node scripts/run-next.mjs start --host ... --port ...` directly | `00-stack-smoke.spec.ts` passes without `vite build` |
| REQ-05 | Prebuilt `dist` missing (`ORCIA_E2E_SKIP_BUILD=1`) | `apps/web/dist/index.html` absent | Fail closed immediately with actionable `Error` on config load | Prevents silent 60s timeout |
| REQ-05 | Default local run (`ORCIA_E2E_SKIP_BUILD` unset) | Standard local run | Preserves `pnpm run build && node scripts/run-next.mjs start --host ... --port ...` | Local workflow unchanged |
| REQ-06 | `build-web-e2e` fails vs. shard fails | `needs.playwright-e2e-sharded.result` is `skipped` vs. `failure` | `e2e-merge-and-check` skips when `skipped`/`cancelled`, merges via `python3` on `success`/`failure` | Preserves failure reports without wasted runner minutes |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 CI Workflows & Playwright Harness
- [x] `.github/workflows/ci.yml` -- Add `enable-cache: true` and `cache-dependency-glob: "**/pyproject.toml"` to all 4 `astral-sh/setup-uv@v5` steps.
- [x] `.github/workflows/e2e.yml` -- Add `build-web-e2e` single SPA build job, enable `setup-uv@v5` (`**/pyproject.toml`) and `~/.cache/ms-playwright` caches, download `orcia-web-e2e-dist` + set `ORCIA_E2E_SKIP_BUILD=1` on shards, and slim `e2e-merge-and-check`.
- [x] `apps/web/playwright.config.ts` -- Gate `pnpm run build &&` on `ORCIA_E2E_SKIP_BUILD` with fail-closed `dist/index.html` verification.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a Unit (Python) | N/A | None | No Python code modified |
| L1b Frontend Unit (Vitest) | N/A | None | No React/TS application code modified |
| L2 Integration (PG18 + Redis + S3) | N/A | None | No persistence or integration test code modified |
| L3 Contract / OpenAPI | N/A | None | No OpenAPI or connector port change |
| L4 Evals / Fuzz / Perf | N/A | None | No LLM prompts or evals modified |
| Security | N/A | None | No auth/RBAC/SSRF boundary changes |
| L5 Playwright E2E | Extend | `apps/web/playwright.config.ts` (`ORCIA_E2E_SKIP_BUILD=1` on `e2e/00-stack-smoke.spec.ts --project=desktop-cockpit`) | Proves prebuilt `apps/web/dist` serves cleanly without `vite build`, plus fail-closed check & YAML validation |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Purpose |
| :--- | :--- | :--- |
| `.github/workflows/ci.yml` | Modified | Enable `setup-uv@v5` caching (`enable-cache: true`, `cache-dependency-glob: "**/pyproject.toml"`) across all 4 CI jobs (`REQ-04`), preserving `INV-2` coverage & `site:check` |
| `.github/workflows/e2e.yml` | Modified | Add `build-web-e2e` single SPA build (`orcia-web-e2e-dist`), wire `setup-uv@v5` & exact-version `~/.cache/ms-playwright` caches + `ORCIA_E2E_SKIP_BUILD: "1"` in `playwright-e2e-sharded`, and strip `checkout`/`uv sync`/`pnpm install`/`site:check` from `e2e-merge-and-check` (`REQ-04`, `REQ-05`, `REQ-06`, `OKR-2`) |
| `apps/web/playwright.config.ts` | Modified | Skip `pnpm run build &&` when `ORCIA_E2E_SKIP_BUILD` is `"1"`/`"true"` with fail-closed `dist/index.html` guard while preserving local default (`REQ-05`) |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Regenerated | Updated TLR index (`scripts/generate_tlr_index.py`) |
| `docs/product/capabilities-index.md` | Regenerated | Synced capabilities index (`pnpm site:sync`) |
| `apps/web/src/generated/orciaSiteManifest.ts` | Regenerated | Synced site manifest (`307` reports, `25` routes, `142` UI primitives) |
| `docs/site-catalog/index.html` | Regenerated | Synced static catalog (`pnpm site:sync`) |
| `docs/implementation-artifacts/bmad/epic-test-estate-optimization/tickets/story-opt-07-ci-caching-and-e2e-artifact-reuse-plan.md` | Created | BMAD execution plan (`status: done`, `lenses_ran: [quick]`) |
| `docs/implementation-artifacts/tech-lead-reports/2026-12-06-story-opt-07-ci-caching-and-e2e-artifact-reuse-tech-lead-report.md` | Created | Sole committed story TLR (§1–§3) |

### 3.2 Quantitative Metrics & Verification Results
- **Workflow YAML & Structural Validation (`yaml.safe_load`):** `YAML_STRUCTURAL_CHECKS_OK` (`rc=0`) — verified `5/5` `setup-uv@v5` steps use `enable-cache: true` + `cache-dependency-glob: "**/pyproject.toml"` matching all `5` tracked `pyproject.toml` manifests, `build-web-e2e` -> `playwright-e2e-sharded` (`needs`, artifact download, `~/.cache/ms-playwright` exact version `1.64.1`, conditional `install` / `install-deps`, `ORCIA_E2E_SKIP_BUILD=1`), slimmed `e2e-merge-and-check` (`python3` stdlib), and `INV-2` coverage / `site:check` preserved.
- **Prebuilt-`dist` Playwright Checks (`REQ-05`):**
  - **Fail-closed check (missing `apps/web/dist/index.html`):** `ORCIA_E2E_SKIP_BUILD=1 pnpm --filter @orcia/web exec playwright test --list` exited `rc=1` with `Error: ORCIA_E2E_SKIP_BUILD=1 requires prebuilt .../apps/web/dist/index.html`.
  - **Default local config (`ORCIA_E2E_SKIP_BUILD` unset):** `pnpm --filter @orcia/web exec playwright test --list` listed `57 tests in 29 files` (`rc=0`).
  - **Single build + live prebuilt smoke:** `pnpm --filter @orcia/web build` built in `9.56s` (`dist/index.html` mtime `1796574150`); `ORCIA_E2E_SKIP_BUILD=1 pnpm --filter @orcia/web exec playwright test e2e/00-stack-smoke.spec.ts --project=desktop-cockpit` exited `rc=0` (`2 passed` in `47.5s`) with `dist/index.html` mtime unchanged (`1796574150`).
- **Static & Site Gates:** `.venv/bin/python scripts/agent_check.py static` (`PASS [static]: 13 gates in 53.58s`) and `pnpm site:check` (`[site:check OK] Manifest (307 reports, 25 routes, 142 UI primitives) is in sync`).
- **Quick Review (`research` / `flash`):** `ZERO_FINDINGS` across all `REQ-04`/`REQ-05`/`REQ-06`/`INV-2` checks and scope boundaries.
- **Ticket State:** `OPT-07` (`id: 2`, `epic-test-estate-optimization`) closed as `done` via plan frontmatter and verified with `tickets.py find`; working tree left uncommitted per user instruction.
