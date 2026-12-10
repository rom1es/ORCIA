---
id: 3
type: story
title: "OPT-08: Split pure-Node TS AST audits out of jsdom and replace 5 raw setTimeout sleeps"
parent: epic-test-estate-optimization
covers: [REQ-07, REQ-08, REQ-09]
okrs: [OKR-3]
invariants: [INV-4]
context:
  - apps/web/vitest.config.ts
  - apps/web/src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx
  - apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx
  - apps/web/src/__tests__/story-23-2-sse-auth-and-error-banner.test.tsx
  - packages/api-client/src/__tests__/request-sse.test.ts
after: []
refined: true
hitl: false
risk: low
---

# OPT-08: Split pure-Node TS AST audits out of jsdom and replace 5 raw setTimeout sleeps

## Description

Move the pure-Node TypeScript static/AST audit files out of `jsdom` and `vitest.setup.ts` to eliminate unnecessary DOM/OpenAPI mock setup overhead, and replace all `5` raw `setTimeout` sleeps across `4` Vitest files with deterministic fake timers.

## Requirements

- **REQ-07 — Pure-Node Vitest Audit Project:** WHEN `apps/web/vitest.config.ts` executes pure-Node static audit tests, Vitest shall run them in `node` environment without loading `jsdom` or `vitest.setup.ts`.
- **REQ-08 — Deterministic Fake Timers:** WHEN `@orcia/web` and `@orcia/api-client` test async delays or SSE backoff, Vitest tests shall use `vi.useFakeTimers()` instead of raw `setTimeout` sleeps.
- **REQ-09 (OKR-3) — Vitest Setup Overhead Reduction:** WHEN `pnpm --filter @orcia/web exec vitest run --coverage` finishes, setup plus environment CPU time shall remain at or below `150` seconds.

## Invariants & Boundaries

- Binding invariants: `INV-4` (Strict Test Hygiene — zero sleeps, zero weakened assertions).
- Must not change: Every static audit invariant (anti-jargon, `data-testid` sync, i18n parity, runtimeEnv guard, zero-dead-buttons) preserves 100% of its AST/file checks.

## Target Files & CI Changes

- **Target Files (`Step 2 Audit`):**
  - `apps/web/vitest.config.ts` (configure Vitest `projects` / `environment` split so pure-Node `*-audit.test.ts` files run under `environment: "node"` with `setupFiles: []`, while DOM/RTL tests keep `jsdom` + `vitest.setup.ts`).
  - The `16` audit files in `apps/web/src/__tests__/` (verify which are pure-Node AST/file readers vs RTL `render()` tests; convert any accidental DOM dependency where pure-Node suffices or keep genuine RTL audits in the `jsdom` project):
    - `anti-jargon-and-secrets-ui-audit.test.ts`, `client-error-code-contract-audit.test.ts`, `css-class-integrity-audit.test.ts`, `e2e-openapi-helper-audit.test.ts`, `e2e-testids-sync-audit.test.ts`, `epic-30-ux-hardening-audit.test.ts`, `i18n-dictionary-parity-and-jargon-audit.test.ts`, `i18n-hardcoded-locale-ast-audit.test.ts`, `no-direct-fetch-or-eventsource-audit.test.ts`, `no-hidden-legacy-panels-audit.test.ts`, `page-header-structure-and-visual-grammar-audit.test.tsx`, `runtime-env-guard-audit.test.ts`, `shell-desktop-viewport-scroll-lock-audit.test.tsx`, `workspaces-en-contributor-and-alert-audit.test.tsx`, `workspaces-single-tabs-anti-stacking-audit.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`.
  - The `4` Vitest files holding `5` raw `setTimeout` sleeps:
    - `apps/web/src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx` (`L69`)
    - `apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx` (`L205`)
    - `apps/web/src/__tests__/story-23-2-sse-auth-and-error-banner.test.tsx` (`L422`, `L561`)
    - `packages/api-client/src/__tests__/request-sse.test.ts` (`L342`)
- **CI Workflow Changes:** None (`ci.yml` already runs `pnpm turbo run lint typecheck test`).

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | N/A | — | N/A: TypeScript Vitest configuration & test hygiene only |
| **L1b — TS / Vitest** | Extend | `pnpm turbo run test -- --coverage` + `pnpm --filter @orcia/web exec vitest run --coverage` | Verifies all `3` TS packages pass with `0` `setTimeout` sleeps and lower setup+env CPU |
| **L2 — PG18 / Redis / S3** | N/A | — | N/A: no persistence or backend change |
| **L3 — Contract & Conformance** | N/A | — | N/A: no OpenAPI or connector change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no eval change |
| **Security / Red-Team** | N/A | — | N/A: no security boundary change |
| **L5 — Playwright E2E** | N/A | — | N/A: no E2E spec or app runtime change |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-07 | Run `@orcia/web` pure-Node audit tests in Vitest | Pure-Node audit suite passes in `node` environment without loading `jsdom` or `vitest.setup.ts` | `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run` |
| REQ-08 | Search `apps/web/src/__tests__`, `packages/ui/src/__tests__`, `packages/api-client/src/__tests__` for `setTimeout(` | `0` raw `setTimeout(` sleep calls remain; all 4 refactored files pass deterministically | Static scan + `vitest run` on all 4 files |
| REQ-09 (OKR-3) | Full TS coverage run (`DEBUG_PRINT_LIMIT=1000 pnpm turbo run test -- --coverage`) | All `@orcia/web`, `@orcia/ui`, `@orcia/api-client` tests pass (`rc=0`); `@orcia/web` setup+env CPU `<= 150s` (target `<= 120s`) | `pnpm --filter @orcia/web exec vitest run --coverage` timing summary |

Verify: Run `DEBUG_PRINT_LIMIT=1000 pnpm turbo run test -- --coverage` and confirm `0` failures, `0` raw `setTimeout` sleeps, and `@orcia/web` setup+env CPU `<= 150s`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-test-estate-optimization/epic-test-estate-optimization.md`, section Requirements
- strategy — `docs/testing-strategy.md`, section 4.4 (`Frontend L1b`)
- audit (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step2-optimization-audit.md`, sections 2.2 & 3 (`OPT-08`)

## Notes

- Risk `low`: Pure-Node test project separation is reversible in `apps/web/vitest.config.ts`. Note from Step 2 inspection: 8 of the 16 `*audit*.test.ts` files are strictly `uses_dom=False`, while 8 `.tsx`/`.ts` audits currently import RTL/DOM (`epic-30`, `no-direct-fetch`, `page-header`, `runtime-env`, `shell-desktop-viewport`, `workspaces-en-contributor`, `workspaces-single-tabs`, `zero-dead-buttons`); keep DOM-rendering audits in `jsdom` or refactor pure-AST checks cleanly without dropping assertions.
