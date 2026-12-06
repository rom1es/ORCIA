---
id: 2
type: story
title: "OPT-07: Wire CI uv and Playwright caches, reuse single Vite build across 4 shards, and slim e2e-merge-and-check"
parent: epic-test-estate-optimization
covers: [REQ-04, REQ-05, REQ-06]
okrs: [OKR-2]
invariants: [INV-2]
context:
  - .github/workflows/ci.yml
  - .github/workflows/e2e.yml
  - apps/web/playwright.config.ts
  - docs/testing-strategy.md
after: [1]
refined: true
hitl: false
risk: medium
---

# OPT-07: Wire CI uv and Playwright caches, reuse single Vite build across 4 shards, and slim e2e-merge-and-check

## Description

Eliminate repeated `uv` installs, uncached Playwright Chromium downloads, `4×` redundant Vite SPA builds across E2E shards, and unnecessary `uv sync`/`pnpm install`/duplicate `site:check` inside `e2e-merge-and-check`.

## Requirements

- **REQ-04 — CI `uv` and Playwright Browser Caches:** WHEN CI jobs run in `.github/workflows/ci.yml` and `.github/workflows/e2e.yml`, `setup-uv` and Playwright Chromium shall restore version-keyed caches.
- **REQ-05 — Single Prebuilt E2E SPA Artifact:** WHEN `.github/workflows/e2e.yml` runs 4 E2E shards, a single build job shall compile `apps/web/dist` once for all shards.
- **REQ-06 (OKR-2) — Lean E2E Merge Job:** WHEN `e2e-merge-and-check` merges shard JSON reports, the job shall omit `uv sync`, `pnpm install`, and duplicate `pnpm site:check`.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Safe Integration Coverage — preserve CI `coverage_gate` & `cov_hook` steps).
- Must not change: `static-and-contracts` continues running `pnpm site:check` as a blocking PR check; `apps/web/playwright.config.ts` preserves default `pnpm run build` locally when prebuilt dist env flag is unset.

## Target Files & CI Changes

- **Target Files & CI Workflow Changes (`Step 2 Audit`):**
  - `.github/workflows/ci.yml`: add `enable-cache: true` (and `cache-dependency-glob: "uv.lock"`) on `astral-sh/setup-uv@v5` across `static-and-contracts`, `python-unit-evals-security`, `python-integration-pg18`, and `python-coverage-gate`.
  - `.github/workflows/e2e.yml`:
    - Add `enable-cache: true` on `setup-uv@v5` and cache `~/.cache/ms-playwright` keyed on `@playwright/test` version from `pnpm-lock.yaml` (`restore` + conditional `playwright install chromium` / `--with-deps` OS deps).
    - Add a `build-web-e2e` job (or pre-shard build job) compiling `apps/web/dist` once and uploading it as an artifact consumed by all 4 `playwright-e2e-sharded` runners (`4 -> 1` Vite builds per PR).
    - Strip `uv sync`, `pnpm install`, and duplicate `pnpm site:check` from `e2e-merge-and-check` (use system `python3` stdlib JSON merge).
  - `apps/web/playwright.config.ts` (`L88–101`): skip `pnpm run build &&` in the web `webServer` command when prebuilt artifact mode is signaled (e.g., `ORCIA_E2E_SKIP_BUILD=1`), running `node scripts/run-next.mjs start` directly against downloaded `apps/web/dist`.

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | N/A | — | N/A: no Python application or unit code modified |
| **L1b — TS / Vitest** | N/A | — | N/A: no React/TS source behavior modified |
| **L2 — PG18 / Redis / S3** | N/A | — | N/A: no persistence or integration test modified |
| **L3 — Contract & Conformance** | N/A | — | N/A: no OpenAPI or connector port change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no cognitive eval change |
| **Security / Red-Team** | N/A | — | N/A: no security boundary change |
| **L5 — Playwright E2E** | Extend | `apps/web/playwright.config.ts` (`ORCIA_E2E_SKIP_BUILD=1` local check) | Verify prebuilt `apps/web/dist` serves cleanly on single spec + YAML workflow syntax check |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-04 | Inspect `.github/workflows/{ci,e2e}.yml` | `enable-cache: true` on all `setup-uv@v5` steps; `actions/cache` on `~/.cache/ms-playwright` keyed by `@playwright/test` version | Workflow YAML parse & inspection |
| REQ-05 | `pnpm --filter @orcia/web build` then `ORCIA_E2E_SKIP_BUILD=1 npx playwright test e2e/00-stack-smoke.spec.ts --project=desktop-cockpit` | Single build reused cleanly; `00-stack-smoke.spec.ts` passes without invoking `vite build` inside `webServer` | Local Playwright smoke + `e2e.yml` job graph |
| REQ-06 (OKR-2) | `e2e-merge-and-check` job definition & PR runner timing | Zero `uv sync`, `pnpm install`, or `pnpm site:check` steps in `e2e-merge-and-check`; saves `>= 5` (target `7–9`) runner-minutes/PR | Workflow inspection + `pnpm site:check` |

Verify: Build `@orcia/web` once, run `ORCIA_E2E_SKIP_BUILD=1` against `e2e/00-stack-smoke.spec.ts --project=desktop-cockpit` cleanly, and validate CI YAML syntax.

## References

- parent — `docs/implementation-artifacts/bmad/epic-test-estate-optimization/epic-test-estate-optimization.md`, section Requirements
- strategy — `docs/testing-strategy.md`, section 8.4 (`CI Parallel Pipeline Topology`)
- audit (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step2-optimization-audit.md`, sections 2.2 & 3 (`OPT-07`)

## Notes

- Risk `medium`: CI workflow optimization touches all PR jobs; `after = [1]` sequences CI edits cleanly after `OPT-06` updates `ci.yml`.
