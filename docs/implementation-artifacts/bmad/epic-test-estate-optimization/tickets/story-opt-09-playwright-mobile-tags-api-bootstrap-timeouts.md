---
id: 4
type: story
title: "OPT-09: Enforce Playwright @mobile tags on PRs, remove 12 allowlisted skips, use API admin bootstrap, and align 90s timeout"
parent: epic-test-estate-optimization
covers: [REQ-10, REQ-11, REQ-12]
okrs: [OKR-4, OKR-2]
invariants: [INV-4]
context:
  - apps/web/playwright.config.ts
  - .github/workflows/e2e.yml
  - scripts/lint_tests_ratchet.json
  - apps/web/e2e/support/firstAdmin.ts
after: [2]
refined: true
hitl: false
risk: medium
---

# OPT-09: Enforce Playwright @mobile tags on PRs, remove 12 allowlisted skips, use API admin bootstrap, and align 90s timeout

## Description

Replace hardcoded `testMatch` mobile selection with explicit `@mobile` tags so all `3` mobile journeys run on PRs while nightly skips desktop duplicates, delete all `12` `e2e_untracked_skip_allowlist` skips, provision first admin via API in non-Day-0 specs, and remove the `35s` CI timeout override.

## Requirements

- **REQ-10 — Explicit Playwright `@mobile` Tags:** WHEN Playwright classifies mobile companion journeys, `05-mobile`, `12-finops`, and `13-epic-7` shall carry `@mobile` tags and run on PRs via `grep`.
- **REQ-11 — API Admin Bootstrap & Zero Allowlisted Skips:** WHEN non-Day-0 E2E specs provision an admin, specs shall call the API bootstrap helper and empty `e2e_untracked_skip_allowlist`.
- **REQ-12 (OKR-4) — Canonical 90s E2E Timeout Alignment:** WHEN `.github/workflows/e2e.yml` runs Playwright shards, the workflow shall honor `playwright.config.ts` `90000ms` timeout without a `--timeout=35000` override.

## Invariants & Boundaries

- Binding invariants: `INV-4` (Strict Test Hygiene — zero untracked `.skip`, zero `waitForTimeout`).
- Must not change: `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` preserves real UI admin onboarding coverage (`createFirstAdminViaUi()`).

## Target Files & CI Changes

- **Target Files (`Step 2 Audit`, execute in bounded `<= 12`-file lots per `INV-6`):**
  - `apps/web/playwright.config.ts` (`L58–74`: replace `testMatch: /05-mobile-companion-and-rgaa\.spec\.ts/` with `grep: /@mobile/` on `mobile-companion` and `grepInvert: /@mobile/` on `desktop-cockpit` or equivalent nightly toggle; keep `timeout: 90000`).
  - `apps/web/e2e/support/firstAdmin.ts` (add API-only admin bootstrap helper alongside existing `createFirstAdminViaUi()`).
  - Non-Day-0 specs calling `createFirstAdminViaUi()` (`16+` feature specs incl. `02`, `03`, `05`, `06`, `07`, `08`, `09`, `10`, `11`, `12-epic16`, `12-finops`, `13-epic-7`, `23`, `29`, `30`, `31`, `shell` — keeping UI onboarding in `01-day0-boot-and-f5-persistence.spec.ts`).
  - `12` specs in `scripts/lint_tests_ratchet.json` (`e2e_untracked_skip_allowlist`: `04`, `05`, `06`, `07`, `08`, `09`, `10`, `11`, `12-finops`, `13-epic-7`, `29`, `30`) — remove internal `test.skip` guards (`15` guards) and empty `e2e_untracked_skip_allowlist` (`12 -> 0`).
  - Tag mobile tests in `05-mobile-companion-and-rgaa.spec.ts`, `12-finops-and-audit-provenance.spec.ts`, `13-epic-7-autonomous-governance-and-supervision.spec.ts` with `@mobile`.
- **CI Workflow Changes:**
  - `.github/workflows/e2e.yml` (`L59–68`): remove `--timeout=35000` override so `playwright.config.ts` `90000ms` governs CI shards; align `ORCIA_E2E_FULL_MOBILE` handling with `@mobile` project filtering.

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | N/A | — | N/A: no Python unit behavior changed |
| **L1b — TS / Vitest** | N/A | — | N/A: no React component or TS package unit change |
| **L2 — PG18 / Redis / S3** | N/A | — | N/A: no backend persistence test changed |
| **L3 — Contract & Conformance** | N/A | — | N/A: no OpenAPI or connector change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no eval change |
| **Security / Red-Team** | N/A | — | N/A: no security matrix changed |
| **L5 — Playwright E2E** | Extend | `pnpm --filter @orcia/web exec playwright test --list` + `.venv/bin/python scripts/agent_check.py e2e-shards` | Confirms `3` `@mobile` tests on PRs, `0` allowlisted skips, API bootstrap green across all `4` shards |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-10 | `pnpm --filter @orcia/web exec playwright test --list` | `mobile-companion` lists all `3` `@mobile` tests (`05`, `12-finops`, `13-epic-7`) on PR default and nightly does not duplicate desktop specs | `playwright test --list` |
| REQ-11 | `.venv/bin/python scripts/lint_tests.py` + inspect `scripts/lint_tests_ratchet.json` | `e2e_untracked_skip_allowlist` is `[]` (`0` entries); `createFirstAdminViaUi()` reduced from `19` calls to `<= 2` (`01-day0`) | `scripts/lint_tests.py` + `scripts/agent_search.py` |
| REQ-12 (OKR-4) | `.github/workflows/e2e.yml` + full 4-shard E2E run | `--timeout=35000` absent from `e2e.yml`; all `4` shards pass (`0` fail) with faster non-Day-0 setup (`~45–70s` saved) | `.venv/bin/python scripts/agent_check.py e2e-shards` |

Verify: Run `scripts/lint_tests.py`, `playwright test --list`, and `scripts/agent_check.py e2e-shards` and confirm `0` skips, `3/3` `@mobile` tests on PRs, and all `4` shards green.

## References

- parent — `docs/implementation-artifacts/bmad/epic-test-estate-optimization/epic-test-estate-optimization.md`, section Requirements
- strategy — `docs/testing-strategy.md`, section 4.4 (`Playwright E2E L5`)
- audit (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step2-optimization-audit.md`, sections 2.2 & 3 (`OPT-09`)

## Notes

- Risk `medium`: Touches `> 12` E2E specs; execute in bounded `<= 12`-file lots (`Lot 1`: config/CI/helper + `@mobile` & skip cleanup batch A; `Lot 2`: remaining skip & API admin bootstrap specs) per `INV-6`.
