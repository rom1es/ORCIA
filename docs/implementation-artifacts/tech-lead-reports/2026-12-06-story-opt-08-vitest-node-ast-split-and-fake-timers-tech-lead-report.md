---
date: 2026-12-06
story: "3"
domain: "Test Infrastructure & Frontend Vitest / Node AST Split & Fake Timers (refactor)"
summary: "Split 14 pure-Node audit/unit Vitest files out of jsdom, enable worker reuse with per-file setup isolation, and replace 5 raw setTimeout sleeps with vi.useFakeTimers()."
status: done
route: full
baseline_commit: "a40bc17e030163ee25569ec54433f087034fa0e7" # pragma: allowlist secret
review_loop_iteration: 0
---

# 3 (`OPT-08`) — Split pure-Node TS AST audits out of jsdom and replace 5 raw setTimeout sleeps

- **Date**: 2026-12-06
- **Story / Sprint Key**: `3` (`OPT-08`, `epic-test-estate-optimization`)
- **Capability(ies)**: N/A (Vitest runner configuration & test timer hygiene only)
- **Author / Context**: Eliminate unnecessary `jsdom` + `vitest.setup.ts` overhead on pure-Node static/AST audit tests, reuse warm `forks` workers across compatible `jsdom` suites, and replace all `5` raw `setTimeout` sleeps across `4` Vitest files. | Risk: `low`
- **Associated Commits**: Uncommitted working tree (baseline `a40bc17e030163ee25569ec54433f087034fa0e7`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `low` (test runner config, `vitest.setup.ts`, and `4` Vitest test files only; zero production runtime code modified)
**Traces:** REQ-07, REQ-08, REQ-09, INV-4, OKR-3

**Problem:** `apps/web/vitest.config.ts` runs all `117` test files (`423` tests) in `jsdom` with `setupFiles: ["./src/__tests__/vitest.setup.ts"]`. Clean local `--coverage` baseline measured `209.83s` wall-time (`Duration`), `113.91s` `collect`, `177.92s` `setup`, and `106.57s` `environment` (`284.49s` `setup + environment`; Step 2 baseline `225.8s`). `14` pure-Node files require zero DOM/fetch/mock state, while `vitest.setup.ts` eagerly imports `155` local modules (`20` mock route handlers + OpenAPI validator + `i18n` + `@orcia/ui`) across `117` isolated child forks. Additionally, `5` raw `setTimeout` sleeps remain across `4` Vitest files.

**Approach:** Split `apps/web/vitest.config.ts` using Vitest `test.projects` (`node` with `setupFiles: []` for the `14` pure-Node files; `jsdom-isolated` with `pool: "threads"` and `isolate: true` for the `8` files needing per-file module/env isolation; `jsdom` with `pool: "forks"` and `isolate: false` for the remaining `95` DOM/RTL files), harden `vitest.setup.ts` with `beforeAll`/`afterAll` per-file singleton resets + `screen` rebinding, and replace all `5` raw `setTimeout` sleeps with `vi.useFakeTimers()` + strict `vi.useRealTimers()` teardown (`finally` + `afterEach`).

### 1.2 Exploration, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack & Codebase Checks
- **BEFORE Baseline (`pnpm --filter @orcia/web exec vitest run --coverage`)**: `117 passed (117)` | `Duration 209.83s (transform 11.59s, setup 177.92s, collect 113.91s, tests 296.25s, environment 106.57s, prepare 21.53s)` | `setup + environment = 284.49s` | `All files: 90.17% stmts / 76.27% br / 75.73% fn`.
- **Audit File Classification (`16` `*audit*` files + `5` pure-Node units)**: `9` audits + `5` pure-Node unit files (`14` total, `41` tests) have zero RTL/DOM/`vitest.setup` dependencies; `7` audits (`epic-30`, `page-header`, `runtime-env-guard`, `shell-desktop-viewport`, `workspaces-en-contributor`, `workspaces-single-tabs`, `zero-dead-buttons`) genuinely call RTL `render()` or `isJsdomRuntime()` and remain in `jsdom`.
- **Raw `setTimeout(` Scan (`apps/web/src/__tests__`, `packages/ui/src/__tests__`, `packages/api-client/src/__tests__`)**: Exact `5` hits (`action-item-32-4`: `L69`; `shell-settings-packs`: `L205`; `story-23-2`: `L422`, `L561`; `request-sse.test.ts`: `L342`).

#### 1. Target Symbols & Line Ranges
- `apps/web/vitest.config.ts` (`L18-43`): `defineConfig` `test` configuration.
- `apps/web/src/__tests__/vitest.setup.ts` (`L1-58`): `VitestResizeObserverMock`, `beforeEach`, `globalThis.fetch`, named mock backend re-exports.
- `apps/web/src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx` (`L24-35`, `L66-70`).
- `apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx` (`L12-16`, `L204-206`).
- `apps/web/src/__tests__/story-23-2-sse-auth-and-error-banner.test.tsx` (`L204-210`, `L406-426`, `L556-566`).
- `packages/api-client/src/__tests__/request-sse.test.ts` (`L51-54`, `L341-344`).

#### 2. Existing Test Estate & Reuse Inventory
- **Vitest Suites:** `@orcia/web` (`117` files / `423` tests), `@orcia/ui` (`49` files / `167` tests), `@orcia/api-client` (`4` files / `23` tests).
- **Static & Governance Linters:** `scripts/agent_search.py`, `scripts/agent_check.py static`, `scripts/agent_check.py gate`, `pnpm site:check`.

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
- None matched (Vitest configuration & test hygiene optimization only).

**Always:** `INV-4` (zero raw `setTimeout` sleeps, zero weakened assertions, 100% of audit & RTL assertions preserved), `vi.useRealTimers()` in `finally` + `afterEach`, `INV-6` (`<= 12` files).

**Never:** Never touch `OPT-09`–`OPT-13`, production app code under `apps/web/src/{components,features,routes,stores,lib,i18n}`, or run `git commit` without explicit user instruction.

### 1.3 Acceptance Criteria
- REQ-07: WHEN Vitest runs `@orcia/web`, the `14` pure-Node files shall run in `node` environment with `setupFiles: []` without loading `jsdom` or `vitest.setup.ts`, while the `103` DOM/RTL files run in `jsdom` / `jsdom-isolated`.
- REQ-08: WHEN scanning `apps/web/src/__tests__`, `packages/ui/src/__tests__`, and `packages/api-client/src/__tests__` for `setTimeout(`, `0` matches shall exist and all `4` refactored files shall pass deterministically.
- REQ-09 (OKR-3): WHEN `pnpm turbo run test --force -- --coverage` runs, all 3 TS packages shall pass (`rc=0`), `@orcia/web` `setup + environment` shall be `<= 150s`, and total `Duration` + `collect` shall confirm a genuine wall-time speedup over the BEFORE baseline.

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-07 | Pure-Node `node` project | `14` pure-Node files (`9` audits + `5` units) | `typeof window === "undefined"`, `setupFiles: []`, `41` tests pass | Fails immediately if a file touches DOM |
| REQ-07 | `jsdom` & `jsdom-isolated` projects | `95` shared-worker + `8` isolated files | `117` files / `423` tests collected; `isJsdomRuntime() === true`; `screen` rebound per file | Zero cross-file leakage |
| REQ-08 | Fake timers (`4` files, `5` sites) | `vi.useFakeTimers()` scoped outside `waitFor()` | Deterministic timer advance + `vi.useRealTimers()` in `finally` & `afterEach` | Zero fake-timer leakage or `waitFor()` hang |
| REQ-09 | Full TS `--coverage` run | `pnpm turbo run test --force -- --coverage` | All 3 TS packages green; `@orcia/web` `setup + env <= 150s` & lower `Duration`/`collect` | Gate fails if `> 150s` or bucket-shifted only |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Vitest 3-Project Split & Shared-Worker Isolation
- [x] `apps/web/vitest.config.ts` -- Configure root `poolOptions` (`forks: { isolate: false }`, `threads: { isolate: true }`) and split `test.projects` (`node` for `14` pure-Node files with `setupFiles: []`; `jsdom-isolated` for `8` isolated files; `jsdom` for `95` DOM/RTL files).
- [x] `apps/web/src/__tests__/vitest.setup.ts` -- Keep static synchronous `vitestFetchTransport` + exports; add `bindEnvironmentGlobals()` (`screen` rebind via `within(document.body)`, `ResizeObserver`, `scrollTo`) and split per-file `beforeAll`/`afterAll` resets from per-test `beforeEach`/`afterEach` resets.

### 2.2 Deterministic Fake Timers (`4` Files, `5` Sites)
- [x] `apps/web/src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx` -- Replace `L69` `setTimeout` with `vi.useFakeTimers()` + `vi.useRealTimers()`.
- [x] `apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx` -- Replace `L205` `setTimeout` with `vi.useFakeTimers()` + `vi.useRealTimers()`.
- [x] `apps/web/src/__tests__/story-23-2-sse-auth-and-error-banner.test.tsx` -- Replace `L422` and `L561` `setTimeout` calls with `vi.useFakeTimers()` + `vi.useRealTimers()`.
- [x] `packages/api-client/src/__tests__/request-sse.test.ts` -- Replace `L342` `setTimeout` with `vi.useFakeTimers()` + `vi.useRealTimers()`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a Unit (Python) | N/A | None | No Python code modified |
| L1b Frontend Unit (Vitest) | Extend | `pnpm turbo run test --force -- --coverage`, `pnpm --filter @orcia/web exec vitest run --coverage`, `vitest run --project node`, `4` fake-timer files | Proves `117/117` `@orcia/web`, `@orcia/ui`, `@orcia/api-client` pass, `0` `setTimeout(`, `@orcia/web` `setup + env <= 150s`, genuine `Duration` + `collect` speedup |
| L2 Integration (PG18 + Redis + S3) | N/A | None | No persistence or backend change |
| L3 Contract / OpenAPI | N/A | None | No OpenAPI or connector change |
| L4 Evals / Fuzz / Perf | N/A | None | No LLM prompts or evals modified |
| Security | N/A | None | No auth/RBAC/SSRF boundary changes |
| L5 Playwright E2E | N/A | None | No E2E spec or runtime change |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Purpose |
| :--- | :--- | :--- |
| `apps/web/vitest.config.ts` | Modified | Configure root `poolOptions` (`forks.isolate: false`, `threads.isolate: true`) and 3-project split (`node` `14` files with `setupFiles: []`, `jsdom-isolated` `8` files, `jsdom` `95` files). |
| `apps/web/src/__tests__/vitest.setup.ts` | Modified | Keep synchronous `vitestFetchTransport` & exports; add `bindEnvironmentGlobals()` (`screen` rebind, `ResizeObserver`, `scrollTo`), `beforeAll`/`afterAll` per-file isolation, and `beforeEach`/`afterEach` per-test resets. |
| `apps/web/src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx` | Modified | Replace `L69` raw `setTimeout(resolve, 30)` with `vi.useFakeTimers()` + `vi.useRealTimers()` (`finally` + `afterEach`). |
| `apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx` | Modified | Replace `L205` raw `setTimeout(resolve, 50)` with `vi.useFakeTimers()` + `vi.useRealTimers()` (`finally` + `afterEach`). |
| `apps/web/src/__tests__/story-23-2-sse-auth-and-error-banner.test.tsx` | Modified | Replace `L422` & `L561` raw `setTimeout` calls with `vi.useFakeTimers()` + `vi.useRealTimers()` (`finally` + `afterEach`). |
| `packages/api-client/src/__tests__/request-sse.test.ts` | Modified | Replace `L342` raw `setTimeout(r, 10)` with `vi.useFakeTimers()` + `vi.useRealTimers()` (`finally` + `afterEach`). |

*(Total code/config/test files modified: `6`, well within `INV-6` `<= 12` cap; zero production runtime files modified.)*

### 3.2 Before / After `@orcia/web` Timing & Coverage Evidence (No `setup -> collect` Bucket Shift)

| Metric | BEFORE (`@orcia/web --coverage` standalone) | AFTER (`@orcia/web --coverage` standalone) | AFTER (`pnpm turbo run test --force -- --coverage`, `@orcia/web:test`) | Delta (Standalone vs. BEFORE) |
| :--- | :---: | :---: | :---: | :---: |
| **Test Files / Tests** | `117 passed` / `423 passed` | `117 passed` / `423 passed` | `117 passed` / `423 passed` | `0` missed, `0` failed |
| **Total Wall-Time (`Duration`)** | `209.83s` | **`93.53s`** | **`95.19s`** | **`-116.30s` (`-55.4%`, `2.24×` faster)** |
| **`collect` Time** | `113.91s` | **`57.33s`** | **`62.86s`** | **`-56.58s` (`-49.7%`, genuine speedup)** |
| **`setup` Time** | `177.92s` | **`79.02s`** | **`86.56s`** | **`-98.90s` (`-55.6%`)** |
| **`environment` Time** | `106.57s` | **`13.67s`** | **`15.87s`** | **`-92.90s` (`-87.2%`, `7.8×` faster)** |
| **`setup + environment` (`REQ-09 <= 150s`)** | `284.49s` | **`92.69s`** | **`102.43s`** | **`-191.80s` (`-67.4%`)** |
| **`tests` / `transform` / `prepare`** | `296.25s` / `11.59s` / `21.53s` | `231.37s` / `28.89s` / `3.57s` | `237.20s` / `31.19s` / `4.02s` | `prepare -83.4%`, `tests -21.9%` |
| **Coverage (`Stmts / Branch / Funcs`)** | `90.17% / 76.27% / 75.73%` | `90.2% / 80.1% / 76.16%` | `90.2% / 80.11% / 76.16%` | Preserved / improved |

- **Monorepo `pnpm turbo run test --force -- --coverage` (`5/5` tasks, `1m56.336s` total):**
  - `@orcia/web`: `117 passed (117)`, `423 passed (423)` (`90.2%` stmts / `80.11%` br / `76.16%` fn).
  - `@orcia/ui`: `49 passed (49)`, `167 passed (167)` in `50.97s` (`75.96%` stmts / `76.25%` br / `66.81%` fn).
  - `@orcia/api-client`: `4 passed (4)`, `23 passed (23)` in `2.70s` (`55.57%` stmts / `69.93%` br / `45.8%` fn).
- **Pure-Node Project (`pnpm --filter @orcia/web exec vitest run --project node`):** `14 passed (14)`, `41 passed (41)` in `9.39s` (`setup 0ms`, `environment 3ms`).

### 3.3 Hygiene, Review & Gate Results
- **Raw `setTimeout(` Scan (`apps/web/src/__tests__`, `packages/ui/src/__tests__`, `packages/api-client/src/__tests__`):** `0` matches (`rc=0`).
- **Typechecks:** `pnpm --filter @orcia/web typecheck` (`rc=0`), `pnpm --filter @orcia/api-client typecheck` (`rc=0`).
- **Quick Code Review (`research` / `flash` on staged diff `.agent_check/tmp/diff-a40bc17e0301.diff`):** `0` high, `2` medium (1 mitigated/false regarding `resetAuthSessionStore` + `beforeAll` file isolation; 1 plan/TLR sync completed in this update), `1` low (false/intentional `.tsx` naming in `node` project).
- **Governance & Static Gates:** `.venv/bin/python scripts/agent_check.py gate --profile post-worker` (`PASS 5/5 checks`), `.venv/bin/python scripts/agent_check.py static` (`PASS 15 gates in 52.71s`), `pnpm site:sync` + `pnpm site:check` (`rc=0`).
- **Transient Artifacts:** Removed `apps/web/coverage`, `packages/ui/coverage`, `packages/api-client/coverage`; all changes remain uncommitted in the working tree.
