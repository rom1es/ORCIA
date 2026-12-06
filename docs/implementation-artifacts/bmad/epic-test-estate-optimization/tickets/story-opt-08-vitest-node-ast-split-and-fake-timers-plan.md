---
title: 'OPT-08: Split pure-Node TS AST audits out of jsdom and replace 5 raw setTimeout sleeps'
type: refactor
ticket: '3'
created: '2026-12-06'
status: done
baseline_revision: 'a40bc17e030163ee25569ec54433f087034fa0e7'  # pragma: allowlist secret
route: full
route_source: pinned
risk: low
review: quick
review_source: auto
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - apps/web/vitest.config.ts
  - apps/web/src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx
  - apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx
  - apps/web/src/__tests__/story-23-2-sse-auth-and-error-banner.test.tsx
  - packages/api-client/src/__tests__/request-sse.test.ts
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-07, REQ-08, REQ-09, INV-4, OKR-3

**Problem:** `apps/web/vitest.config.ts` runs all `117` test files (`423` tests) in `jsdom` with `setupFiles: ["./src/__tests__/vitest.setup.ts"]`, causing `225.8s` `setup + environment` CPU in Step 2 (`284.49s` measured on clean local `--coverage`: `177.92s` setup + `106.57s` environment, `209.83s` wall-time `Duration`, `113.91s` `collect`), because `14` pure-Node static/AST/unit files boot `jsdom` unnecessarily and `vitest.setup.ts` eagerly imports `155` local modules (`20` mock handlers + OpenAPI validator + `i18n` + `@orcia/ui`) before every test. Additionally, `5` raw `setTimeout` sleeps remain across `4` Vitest files.

**Approach:** Configure Vitest `test.projects` in `apps/web/vitest.config.ts` to run the `14` pure-Node files under `environment: "node"` with `setupFiles: []` and the `103` DOM/RTL files under `environment: "jsdom"` with a lightweight `vitestGlobalSetup.ts` (lazy dynamic `transportAndOpenApiValidator` import) while keeping `vitest.setup.ts` backward-compatible for all `86` importing files. Replace all `5` raw `setTimeout(` sleeps across the `4` Vitest files with `vi.useFakeTimers()` and strict `vi.useRealTimers()` teardown, and report `Duration`, `collect`, and `setup + environment` before/after to prove genuine wall-time speedup without `setup -> collect` bucket shift.

## Boundaries & Constraints

**Always:**
- `INV-4`: Zero raw `setTimeout` sleeps in `apps/web/src/__tests__`, `packages/ui/src/__tests__`, and `packages/api-client/src/__tests__`; zero weakened assertions; 100% of static audit and RTL checks preserved across all `117` `@orcia/web` files (`423` tests).
- Strict `vi.useRealTimers()` teardown in `try/finally` and `afterEach` so fake timers never leak across tests or deadlock RTL `waitFor()`.
- Preserve all named exports and fail-closed OpenAPI validation of `vitest.setup.ts` / `vitestFetchTransport`.
- `INV-6`: `<= 12` modified code/config/test files.

**Never:**
- Never touch `OPT-09`–`OPT-13` (Playwright `@mobile` tags / `.skip` allowlist / timeouts, `create_app()` unit migration, standalone PG18 containers, Story 4 consolidations, Tier-1 coverage, or `docs/testing-strategy.md`).
- Never modify production app code under `apps/web/src/{components,features,routes,stores,lib,i18n}`.
- Never run `git commit` without explicit user instruction.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-07 | Pure-Node `node` project | `14` pure-Node files (`9` AST audits + `5` pure units) | `typeof window === "undefined"`, `setupFiles: []`, `0ms` setup/env, `41` tests pass | Fails immediately if any file touches DOM |
| REQ-07 | `jsdom` project & RTL audits | `103` DOM/RTL files (`exclude: PURE_NODE_TEST_FILES`) | `117` total files / `423` tests collected; `runtime-env-guard-audit` asserts `isJsdomRuntime() === true` | Preserves fail-closed OpenAPI fetch errors |
| REQ-07 | Per-file isolation in shared workers | `95` `jsdom` files (`isolate: false`) + `8` `jsdom-isolated` (`isolate: true`) | `beforeAll`/`afterAll` reset module singletons & storage per file; `beforeEach` rebinds `screen` & `ResizeObserver` | Zero cross-test backend/auth/DOM leakage |
| REQ-08 | `action-item-32-4` (`L69`) & `shell-settings-packs` (`L205`) | Fake timers enabled only after `waitFor` / click | `act(() => vi.advanceTimersByTimeAsync(50))` flushes deferred work; `finally` restores real timers | No RTL `waitFor()` deadlock; `afterEach` restores real timers |
| REQ-08 | `story-23-2` (`L422`, `L561`) | `401`/`403` guard & token-refresh keepalive | `L422`: fake timers active before `render` in `act`, advance `100ms` + `5_000ms` (> `1_500ms` backoff) proving `0` reconnects; `L561`: advance `50ms` in `act` | `finally` + `afterEach` call `vi.useRealTimers()` |
| REQ-08 | `request-sse.test.ts` (`L342`) | Single-flight 401 refresh coalescing across 3 calls | `vi.useFakeTimers()` + `vi.advanceTimersByTimeAsync(10)` coalesces onto `refreshCount === 1` | `finally` + `afterEach` call `vi.useRealTimers()` |
| REQ-09 (OKR-3) | Full TS coverage run | `DEBUG_PRINT_LIMIT=1000 pnpm turbo run test --force -- --coverage` | All 3 TS packages pass (`rc=0`); `@orcia/web` `setup + environment <= 150s` and genuine `Duration` reduction | Regression above `150s` or missing wall-time gain fails gate |

</frozen-after-approval>

## Code Map

- `apps/web/vitest.config.ts` -- 3-project split (`node` with `pool: "forks"`, `environment: "node"`, `setupFiles: []` for `14` `PURE_NODE_TEST_FILES`; `jsdom-isolated` with `pool: "threads"` for `8` `ISOLATED_JSDOM_TEST_FILES`; `jsdom` with `pool: "forks"` for remaining `95` DOM/RTL files) and root `poolOptions: { forks: { isolate: false }, threads: { isolate: true } }`.
- `apps/web/src/__tests__/vitest.setup.ts` -- Keeps static synchronous `vitestFetchTransport` and all named exports; adds `bindEnvironmentGlobals()` (`screen` rebind via `within(document.body)`, `ResizeObserver`, `scrollTo`), `beforeAll`/`afterAll` per-file isolation resets (stores, `clearPlatformSetupStorage()`, `localStorage`, `innerWidth`, `history`), and `beforeEach`/`afterEach` per-test resets (`resetVitestApiBackend()`, `sessionStorage`, `cleanup()`, `vi.useRealTimers()`).
- `apps/web/src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx` (`L69`) -- Replace raw `setTimeout(resolve, 30)` with `vi.useFakeTimers()` + `vi.useRealTimers()` (`finally` + `afterEach`).
- `apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx` (`L205`) -- Replace raw `setTimeout(resolve, 50)` with `vi.useFakeTimers()` + `vi.useRealTimers()` (`finally` + `afterEach`).
- `apps/web/src/__tests__/story-23-2-sse-auth-and-error-banner.test.tsx` (`L422`, `L561`) -- Replace both raw `setTimeout` calls with `vi.useFakeTimers()` + `vi.useRealTimers()` (`finally` + `afterEach`).
- `packages/api-client/src/__tests__/request-sse.test.ts` (`L342`) -- Replace raw `setTimeout(r, 10)` with `vi.useFakeTimers()` + `vi.useRealTimers()` (`finally` + `afterEach`).

## Tasks & Acceptance

**Execution:**
- [x] `apps/web/vitest.config.ts` -- Configure root `poolOptions` and 3-project split (`node` `14` files, `jsdom-isolated` `8` files, `jsdom` `95` files) -- Eliminates `jsdom` + setup overhead on pure-Node files and shares warm `forks` workers across compatible `jsdom` files (`REQ-07`, `REQ-09`).
- [x] `apps/web/src/__tests__/vitest.setup.ts` -- Keep static synchronous `vitestFetchTransport` + exports and add `beforeAll`/`afterAll` per-file singleton/DOM resets + `screen` rebind in `bindEnvironmentGlobals()` -- Prevents cross-file leakage under `isolate: false` without breaking within-file `localStorage` sequences (`REQ-07`, `REQ-09`).
- [x] `apps/web/src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx` -- Replace `L69` `setTimeout` with fake timers + `afterEach` reset (`REQ-08`).
- [x] `apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx` -- Replace `L205` `setTimeout` with fake timers + `afterEach` reset (`REQ-08`).
- [x] `apps/web/src/__tests__/story-23-2-sse-auth-and-error-banner.test.tsx` -- Replace `L422` & `L561` `setTimeout` sleeps with fake timers + `afterEach` reset (`REQ-08`).
- [x] `packages/api-client/src/__tests__/request-sse.test.ts` -- Replace `L342` `setTimeout` with fake timers + `afterEach` reset (`REQ-08`).

**Acceptance Criteria:**
- REQ-07: WHEN Vitest runs `@orcia/web`, the `14` `PURE_NODE_TEST_FILES` shall execute in the `node` project with `setupFiles: []` and `0ms` setup/`3ms` env overhead, while all `103` DOM/RTL files run in `jsdom` / `jsdom-isolated`.
- REQ-08: WHEN scanning `apps/web/src/__tests__`, `packages/ui/src/__tests__`, and `packages/api-client/src/__tests__` for `setTimeout(`, `0` matches shall exist and all `4` refactored files shall pass deterministically.
- REQ-09 (OKR-3): WHEN `pnpm turbo run test --force -- --coverage` runs, all 3 TS packages shall pass (`rc=0`), `@orcia/web` `setup + environment` shall be `<= 150s`, and total wall-time (`Duration`) + `collect` shall prove a real speedup over the BEFORE baseline.

## Implementation Notes

- **Clean BEFORE Baseline (`pnpm --filter @orcia/web exec vitest run --coverage`):**
  - `117 passed (117)`, `423 passed (423)` | `Duration 209.83s` (`transform 11.59s, setup 177.92s, collect 113.91s, tests 296.25s, environment 106.57s, prepare 21.53s`) -> `setup + environment = 284.49s` | `All files: 90.17% stmts / 76.27% br / 75.73% fn`.
- **Clean AFTER Standalone (`pnpm --filter @orcia/web exec vitest run --coverage`):**
  - `117 passed (117)`, `423 passed (423)` | `Duration 93.53s` (`transform 28.89s, setup 79.02s, collect 57.33s, tests 231.37s, environment 13.67s, prepare 3.57s`) -> `setup + environment = 92.69s` (`-67.4%`, `Duration -55.4%`, `collect -49.7%`) | `All files: 90.2% stmts / 80.1% br / 76.16% fn`.
- **Full Monorepo AFTER (`pnpm turbo run test --force -- --coverage`):**
  - `5/5` tasks passed in `1m56.336s`:
    - `@orcia/web:test`: `117 passed (117)`, `423 passed (423)` | `Duration 95.19s` (`transform 31.19s, setup 86.56s, collect 62.86s, tests 237.20s, environment 15.87s, prepare 4.02s`) -> `setup + environment = 102.43s <= 150s` (`90.2%` stmts / `80.11%` br / `76.16%` fn).
    - `@orcia/ui:test`: `49 passed (49)`, `167 passed (167)` | `Duration 50.97s` (`75.96%` stmts / `76.25%` br / `66.81%` fn).
    - `@orcia/api-client:test`: `4 passed (4)`, `23 passed (23)` | `Duration 2.70s` (`55.57%` stmts / `69.93%` br / `45.8%` fn).
- **Targeted checks:** `setTimeout(` scan = `0` hits; `--project node` `14/14` (`41/41`) in `9.39s` (`setup 0ms, environment 3ms`); `@orcia/web` & `@orcia/api-client` `typecheck` = `rc=0`; `gate --profile post-worker` = `PASS (5/5)`; `agent_check.py static` = `PASS (15 gates in 52.71s)`.

## Plan Change Log

1. **Re-plan 1 (Lazy `fetch` Removal & Worker Reuse):** Replaced initial `vitestGlobalSetup.ts` + `lazyVitestFetchTransport` dynamic import (which added ~300ms latency breaking 10 microtask-sensitive jsdom tests and shifted `147s` from `setup` into `collect` with `Duration 203.45s`) with static synchronous `vitestFetchTransport` + 3-project `node` / `jsdom-isolated` / `jsdom` split. KEEP: `4` fake-timer test refactors and `14` `PURE_NODE_TEST_FILES`.
2. **Re-plan 2 (Vitest `3.2.7` Root `poolOptions` & `screen` Rebind):** Vitest `3.2.7` `Tinypool` reads `isolate` from root `poolOptions` rather than per-project `isolate`, and `withEnv` creates a fresh `document.body` per file under `isolate: false`. Moved `isolate` to root `poolOptions: { forks: { isolate: false }, threads: { isolate: true } }` and added `Object.assign(screen, within(document.body))` + `ResizeObserver`/`scrollTo` rebinding inside `bindEnvironmentGlobals()`, cutting `Duration` from `209.83s -> 93.53s` and `setup + env` from `284.49s -> 92.69s`.
3. **Re-plan 3 (Per-File `beforeAll`/`afterAll` vs Per-Test `beforeEach`/`afterEach`):** Moved `clearPlatformSetupStorage()`, `localStorage.clear()`, store singletons, `innerWidth`, and `history` resets from `beforeEach` to `beforeAll`/`afterAll` (so within-file tests like `story-29-1` preserve `localStorage` sequences) and added `story-7-1` to `ISOLATED_JSDOM_TEST_FILES`, yielding `117/117` green.

## Review Triage Log

### Pass 1 (`quick`: `research` / `flash`)
- **Verdict counts:** `0` high, `2` medium, `1` low (`0` blocking code defects; 1 doc-sync finding resolved in final Plan/TLR update).
- **Finding 1 (`medium` — `forks: { isolate: false }` cross-file pollution risk / `useAuthSessionStore` & `localStorage`):** *Triage: False / Mitigated.* `resetAuthSessionStore()` is already invoked inside `resetVitestApiBackend()` (`mockBackendState.ts:289`); `localStorage` / `fallbackMemoryStorage` is intentionally reset per-file in `beforeAll` rather than per-test in `beforeEach` to match `isolate: true` file semantics (`story-29-1`); and `ISOLATED_JSDOM_TEST_FILES` (`pool: "threads"`, `isolate: true`) isolates the `8` files with `vi.mock`, `vi.stubEnv`, `localStorage` stubs, or cross-file sensitivity (`117/117` green on both standalone and Turbo `--coverage` runs).
- **Finding 2 (`medium` — Plan/TLR vs implementation divergence):** *Triage: Valid doc sync.* Plan `Code Map`, `Tasks & Acceptance`, `Plan Change Log`, and TLR §2–§3 updated to reflect the final 6-file architecture and re-plan history.
- **Finding 3 (`low` — `scope-switcher-and-org-sync.test.tsx` `.tsx` extension in `node` project):** *Triage: False / Intentional.* File uses zero JSX/DOM (`4ms` in `--project node`); renaming avoided to keep diff scoped and preserve test path history.

## Design Notes

1. **Vitest `3.2.7` `test.projects` + Root `poolOptions`:** Root `test` keeps `globals`, `maxWorkers`, `poolOptions: { forks: { isolate: false }, threads: { isolate: true } }`, `testTimeout`, and `coverage` only; `environment`, `setupFiles`, `include`, and `exclude` live exclusively inside each project entry so Vite's `mergeConfig` never leaks `vitest.setup.ts` into `node`.
2. **`bindEnvironmentGlobals()` + `beforeAll`/`beforeEach` Split:** Under `forks: { isolate: false }`, Vitest re-creates `jsdom` `window`/`document` per file while keeping `@testing-library/dom`'s `screen` cached. Rebinding `Object.assign(screen, within(document.body))` and isolating per-file storage/singleton resets in `beforeAll` preserves exact `isolate: true` semantics at `2.24x` faster wall-time.

## Verification

### AD-17 Test Delta
- **L1a Python Unit:** N/A (no Python code modified).
- **L1b TS / Vitest:** Extend (`pnpm turbo run test --force -- --coverage`, `pnpm --filter @orcia/web exec vitest run --coverage`, `vitest run --project node`, and targeted runs on the `4` timer-refactored files; `0` raw `setTimeout(` sleeps).
- **L2 PG18 / Redis / S3:** N/A (no persistence or backend change).
- **L3 Contract / OpenAPI:** N/A (no OpenAPI or connector change).
- **L4 Cognitive Evals ($0):** N/A (no eval change).
- **Security / Red-Team:** N/A (no security boundary change).
- **L5 Playwright E2E:** N/A (no E2E spec or runtime change).

**Commands:**
- `.venv/bin/python scripts/agent_search.py --pattern "setTimeout(" --fixed-strings --path apps/web/src/__tests__ packages/ui/src/__tests__ packages/api-client/src/__tests__` -- `0` matches (`rc=0`).
- `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run --project node` -- `14/14` files, `41/41` tests (`Duration 9.39s`, `setup 0ms`, `environment 3ms`).
- `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run --coverage` -- `117/117` files, `423/423` tests (`Duration 93.53s`, `collect 57.33s`, `setup 79.02s`, `environment 13.67s`, `setup+env 92.69s`).
- `DEBUG_PRINT_LIMIT=1000 pnpm turbo run test --force -- --coverage` -- `5/5` tasks passed in `1m56.336s` (`@orcia/web`: `Duration 95.19s`, `collect 62.86s`, `setup 86.56s`, `environment 15.87s`, `setup+env 102.43s`).
- `pnpm --filter @orcia/web typecheck` & `pnpm --filter @orcia/api-client typecheck` -- `rc=0`.
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker` (`PASS 5/5`), `.venv/bin/python scripts/agent_check.py static` (`PASS 15 gates in 52.71s`), `pnpm site:sync` + `pnpm site:check` (`rc=0`).
