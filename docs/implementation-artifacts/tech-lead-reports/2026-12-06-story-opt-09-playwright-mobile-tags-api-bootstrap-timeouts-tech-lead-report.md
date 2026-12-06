---
date: 2026-12-06
story: "4"
domain: "Frontend E2E Playwright Mobile Tags, Skip Hygiene, API Admin Bootstrap & CI Timeout Alignment (refactor)"
summary: "Switch Playwright mobile selection to @mobile tags (52 desktop + 3 @mobile = 55), remove all 12 allowlisted E2E skips, bootstrap non-Day-0 admins via API, and align CI with 90000ms timeout."
status: done
route: full
baseline_commit: "6ab1242a850874d380e1b65565963c830d5021f4" # pragma: allowlist secret
review_loop_iteration: 0
---

# 4 (`OPT-09`) — Enforce Playwright @mobile tags on PRs, remove 12 allowlisted skips, use API admin bootstrap, and align 90s timeout

- **Date**: 2026-12-06
- **Story / Sprint Key**: `4` (`OPT-09`, `epic-test-estate-optimization`)
- **Capability(ies)**: N/A (Playwright E2E configuration, CI workflow, test hygiene & bootstrap helper only)
- **Author / Context**: Eliminate PR/nightly `@mobile` parity drift, delete all `12` allowlisted `.skip` specs (`15` guards), switch non-Day-0 admin setup from UI modal form fills to `createFirstAdminViaApi(page)`, and remove `--timeout=35000` in `.github/workflows/e2e.yml`. | Risk: `medium`
- **Associated Commits**: Uncommitted working tree (baseline `6ab1242a850874d380e1b65565963c830d5021f4`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `medium` (touches `23` E2E/config/CI/ratchet files across `2` bounded `INV-6` lots; zero production app code modified)
**Traces:** `REQ-10`, `REQ-11`, `REQ-12`, `INV-4`, `INV-6`, `OKR-4`, `OKR-2`

**Problem:** `apps/web/playwright.config.ts` selects mobile PR tests via hardcoded `testMatch: /05-mobile-companion-and-rgaa\.spec\.ts/`, hiding `2/3` mobile journeys (`12-finops`, `13-epic-7`) from PR runs while nightly (`ORCIA_E2E_FULL_MOBILE=1`) boots all `55` desktop tests on mobile (`110` listings) only to hit internal `test.skip` guards across `12` allowlisted specs. Meanwhile, `17` non-Day-0 specs plus `bootstrapAdminSession()` execute `43` redundant `createFirstAdminViaUi()` browser onboardings, and `.github/workflows/e2e.yml` overrides `playwright.config.ts`'s `90000ms` timeout with `--timeout=35000`.

**Approach:** Apply unconditional `grep: /@mobile/` (`mobile-companion`) and `grepInvert: /@mobile/` (`desktop-cockpit`) in `apps/web/playwright.config.ts`, tag the `3` mobile tests (`05-mobile`, `12-finops`, `13-epic-7`) with `{ tag: "@mobile" }`, delete all `15` internal `test.skip` guards across the `12` allowlisted specs and empty `e2e_untracked_skip_allowlist`, add `createFirstAdminViaApi(page)` in `apps/web/e2e/support/firstAdmin.ts` and switch all non-Day-0 specs plus `bootstrapAdminSession()` to it (keeping `createFirstAdminViaUi()` solely in `01-day0-boot-and-f5-persistence.spec.ts`), and remove `--timeout=35000` plus obsolete `full_mobile` flags from `.github/workflows/e2e.yml`.

### 1.2 Exploration, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack & Codebase Checks
- **BEFORE Listing (`playwright test --list`)**: PR default = `57` tests in `29` files (`55` `desktop-cockpit` + `2` `mobile-companion` in `05-mobile`). Nightly (`ORCIA_E2E_FULL_MOBILE=1`) = `110` tests in `29` files (`55` desktop + `55` mobile).
- **Allowlisted Skips (`scripts/lint_tests_ratchet.json:3-16`)**: `12` files / `15` `test.skip(...)` calls (`04`, `05`, `06`, `07`, `08`, `09`, `10`, `11`, `12-finops` ×2, `13-epic-7` ×2, `29`, `30` ×2). `10` specs drop unused `testInfo`; `06-gates` (`L273`) and `11-screens` (`L104`) retain `testInfo` for `captureMilestoneScreenshot`.
- **UI Admin Bootstrap Calls**: `22` direct `createFirstAdminViaUi()` calls across `18` specs + `1` wrapper call in `bootstrapAdminSession(page)` (`authAndOrgHelpers.ts:52`, called `22`× across `14`–`22`) = `44` runtime UI boots (`43` non-Day-0).
- **Workflow Caller Verification**: `.github/workflows/ci.yml:235` (`uses: ./.github/workflows/e2e.yml`) passes no `with: full_mobile:`, confirming `full_mobile` removal in `e2e.yml` cannot break `workflow_call`.

#### 1. Target Symbols & Line Ranges
- `apps/web/playwright.config.ts` (`L38-40`, `L60`, `L70-86`): `runFullMobile`, `timeout: 90000`, `projects`.
- `.github/workflows/e2e.yml` (`L7-14`, `L110-123`): `full_mobile`, `ORCIA_E2E_FULL_MOBILE`, `--timeout=35000`.
- `apps/web/e2e/support/firstAdmin.ts` (`L11-58`): `createFirstAdminAndGetBearerToken`, `createFirstAdminViaUi`, new `createFirstAdminViaApi`.
- `apps/web/e2e/support/authAndOrgHelpers.ts` (`L48-55`): `bootstrapAdminSession`.
- `scripts/lint_tests_ratchet.json` (`L3-16`): `e2e_untracked_skip_allowlist`.

#### 2. Existing Test Estate & Reuse Inventory
- **E2E Suite:** `29` Playwright `.spec.ts` files (`52` desktop + `3` mobile = `55` unique tests).
- **Static & Governance Linters:** `scripts/lint_tests.py`, `scripts/agent_search.py`, `scripts/agent_check.py static`, `scripts/agent_check.py gate`, `pnpm site:check`.

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
- None matched (Playwright runner configuration, E2E test hygiene, and bootstrap refactoring only).

**Always:** `INV-4` (`0` untracked `.skip`, `0` `waitForTimeout`, `0` weakened assertions), `INV-6` (`<= 12` files/lot across `2` lots: `11 + 12`), preserve `createFirstAdminViaUi(page)` in `01-day0-boot-and-f5-persistence.spec.ts`, preserve pre-admin Day-0 modal checks in `shell.spec.ts` (`L31-98`) and `23-bilingual-fr-en-i18n-and-rfc9457.spec.ts` (`L34-40`), preserve `ORCIA_E2E_SKIP_BUILD` and `timeout: 90000`.

**Never:** Never touch `OPT-10`–`OPT-13`, production code under `apps/web/src/` or `apps/api/src/`, let `ORCIA_E2E_FULL_MOBILE=1` drop `grep: /@mobile/`, or run `git commit` without explicit user instruction.

### 1.3 Acceptance Criteria
- `REQ-10`: WHEN `playwright test --list` runs in default PR mode OR with `ORCIA_E2E_FULL_MOBILE=1`, `desktop-cockpit` shall list `52` non-`@mobile` tests and `mobile-companion` shall list the `3` `@mobile` tests (`05-mobile`, `12-finops`, `13-epic-7`) totaling `55` tests in `29` files.
- `REQ-11`: WHEN non-Day-0 E2E specs provision an admin, they shall call `createFirstAdminViaApi(page)` (directly or via `bootstrapAdminSession(page)`), leaving `createFirstAdminViaUi(page)` solely in `01-day0-boot-and-f5-persistence.spec.ts` (`1` call), with `0` `test.skip` calls in `apps/web/e2e/` and `e2e_untracked_skip_allowlist: []` passing `scripts/lint_tests.py`.
- `REQ-12` (`OKR-4`, `OKR-2`): WHEN `.github/workflows/e2e.yml` runs Playwright shards, `--timeout=35000` shall be absent so `playwright.config.ts` `timeout: 90000` governs CI, and targeted `@mobile`, API-bootstrapped, and Day-0 UI Playwright runs plus `agent_check.py static` and `pnpm site:check` shall pass.

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-10 | PR default listing | `playwright test --list` | `52` `[desktop-cockpit]` + `3` `[mobile-companion]` = `55` tests in `29` files | Zero desktop/mobile cross-leakage |
| REQ-10 | Nightly listing | `ORCIA_E2E_FULL_MOBILE=1 playwright test --list` | Exact same `55` tests (`52` desktop + `3` `@mobile`) | Unconditional `grep: /@mobile/` prevents desktop duplication |
| REQ-11 | `createFirstAdminViaApi(page)` | Fresh `resetDay0()` or post-Day-0 modal inspection | Posts `/api/v1/bootstrap/welcome-setup/first-admin` via `page.request` (HttpOnly cookie), loads `/`, awaits shell mount, returns token | Fails closed on non-200, empty token, or missing shell |
| REQ-11 | `bootstrapAdminSession(page)` | Specs `14`–`22` (`22` tests) | Delegates to `createFirstAdminViaApi(page)` | Eliminates `22` UI boots with cookie rotation intact |
| REQ-11 | Zero allowlisted skips | `scripts/lint_tests.py` | `e2e_untracked_skip_allowlist` is `[]`; `0` `test.skip` calls | Fails closed on any untracked `.skip` |
| REQ-12 | Canonical 90s timeout | `.github/workflows/e2e.yml` | `--timeout=35000` removed; `90000ms` canonical | Fails if `--timeout=35000` remains |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Lot 1 — Core Config, CI, API Bootstrap Helpers, `3` `@mobile` Specs & Skip Batch A (`11` files `<= 12`)
- [x] `apps/web/playwright.config.ts` -- Remove `runFullMobile` / `testMatch`; set `grepInvert: /@mobile/` on `desktop-cockpit` and `grep: /@mobile/` on `mobile-companion`; retain `timeout: 90000` and `ORCIA_E2E_SKIP_BUILD`.
- [x] `.github/workflows/e2e.yml` -- Remove `--timeout=35000`, `ORCIA_E2E_FULL_MOBILE`, and `full_mobile` input (verified `.github/workflows/ci.yml:235` passes no `with: full_mobile:`).
- [x] `apps/web/e2e/support/firstAdmin.ts` -- Add `createFirstAdminViaApi(page: Page, options?: { readonly navigate?: boolean }): Promise<string>`.
- [x] `apps/web/e2e/support/authAndOrgHelpers.ts` -- Switch `bootstrapAdminSession(page)` to `createFirstAdminViaApi(page)`.
- [x] `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` -- Tag mobile test with `{ tag: "@mobile" }`, remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/12-finops-and-audit-provenance.spec.ts` -- Tag mobile test with `{ tag: "@mobile" }`, remove both `test.skip` + unused `testInfo`, switch both to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts` -- Tag mobile test with `{ tag: "@mobile" }`, remove both `test.skip` + unused `testInfo`, switch both to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/04-multi-actor-claim-sse.spec.ts` -- Remove `test.skip` + unused `testInfo`.
- [x] `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` -- Remove `test.skip` (keep `testInfo` at `L273`), switch to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/08-agents-skills-persistence.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi`.

### 2.2 Lot 2 — Remaining `.skip` Specs, Empty Ratchet & Remaining Non-Day-0 API Bootstrap Specs (`12` files `<= 12`)
- [x] `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/10-command-palette-search.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` -- Remove `test.skip` (keep `testInfo` at `L104`), switch to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/29-epic-29-canonical-headers-bilingual.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/30-epic-30-ux-hardening-and-lifecycle.spec.ts` -- Remove both `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi`.
- [x] `scripts/lint_tests_ratchet.json` -- Empty `e2e_untracked_skip_allowlist` to `[]`.
- [x] `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` -- Switch `createFirstAdminViaUi` to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` -- Switch `createFirstAdminViaUi` to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/12-epic16-reflexive-trace-and-line-inspector.spec.ts` -- Switch `createFirstAdminViaUi` to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/23-bilingual-fr-en-i18n-and-rfc9457.spec.ts` -- Switch both `createFirstAdminViaUi` to `createFirstAdminViaApi` (preserve `L34-40` modal copy assertions).
- [x] `apps/web/e2e/31-epic-31-declarative-apm-packs-roundtrip.spec.ts` -- Switch both `createFirstAdminViaUi` to `createFirstAdminViaApi`.
- [x] `apps/web/e2e/shell.spec.ts` -- Switch `createFirstAdminViaUi` to `createFirstAdminViaApi` (preserve `L31-98` pre-admin modal checks).

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a Unit (Python) | N/A | None | No Python app or unit code modified |
| L1b Frontend Unit (Vitest) | N/A | None | No React component or TS package unit code modified |
| L2 Integration (PG18 + Redis + S3) | N/A | None | No backend persistence code modified |
| L3 Contract / OpenAPI | N/A | None | No OpenAPI schema or connector change |
| L4 Evals / Fuzz / Perf | N/A | None | No LLM eval or prompt change |
| Security | N/A | None | No auth/RBAC/SSRF boundary change |
| L5 Playwright E2E | Extend | `playwright test --list` (PR + `ORCIA_E2E_FULL_MOBILE=1`), `scripts/lint_tests.py`, `agent_search.py`, targeted Playwright runs (`05`, `12-finops`, `13-epic-7`, `shell`, `23`, `14`, `04`, `01-day0`), `agent_check.py static`, `pnpm site:sync && pnpm site:check` | Proves `52 + 3 = 55` tests in PR & nightly, `0` skips, `1` Day-0 UI admin spec, and green E2E execution |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Delivered Scope (Worktree & 2 Bounded `INV-6` Lots)
- **Worktree & Branch:** `/home/romain/.gemini/antigravity/worktrees/ORCIA/opt-09-playwright-mobile-tags` on `feat/opt-09-playwright-mobile-tags` (branched from `main` `354d34cdb0c046e2481f205f208c5b2c8d1cd022`; **uncommitted working tree** per `no git commit` instruction).
- **Lot 1 (`11` files):** Updated `apps/web/playwright.config.ts` (`grepInvert: /@mobile/` on `desktop-cockpit`, `grep: /@mobile/` on `mobile-companion`; preserved `timeout: 90000` and `ORCIA_E2E_SKIP_BUILD`), `.github/workflows/e2e.yml` (removed `full_mobile` input, `ORCIA_E2E_FULL_MOBILE`, and `--timeout=35000`), `apps/web/e2e/support/firstAdmin.ts` (added `createFirstAdminViaApi(page, options?)` + shared `expectAdminShellVisible(page)`), `apps/web/e2e/support/authAndOrgHelpers.ts` (`bootstrapAdminSession(page)` -> `createFirstAdminViaApi(page)`), tagged/cleaned `@mobile` specs (`05`, `12-finops`, `13-epic-7`), and removed `test.skip` guards + switched non-Day-0 specs (`04`, `06` keeping `testInfo`, `07`, `08`).
- **Lot 2 (`12` files):** Removed remaining `test.skip` guards across `09`, `10`, `11` (keeping `testInfo`), `29`, `30`; emptied `e2e_untracked_skip_allowlist` to `[]` in `scripts/lint_tests_ratchet.json`; switched `02`, `03`, `12-epic16`, `23` (preserving `L34-40` modal copy checks), `31`, and `shell.spec.ts` (preserving `L31-98` pre-admin modal checks) to `createFirstAdminViaApi(page)`.
- **Preserved Invariants:** `01-day0-boot-and-f5-persistence.spec.ts` untouched (`createFirstAdminViaUi(page)` sole UI caller); zero edits under `apps/web/src/`, `apps/api/src/`, or `OPT-10`–`OPT-13`.

### 3.2 Verification & Review Results
- **Playwright Listings:**
  - `pnpm --filter @orcia/web exec playwright test --list` -> `55 tests in 29 files` (`52` `[desktop-cockpit]` + `3` `[mobile-companion]` at `05-mobile:38`, `12-finops:74`, `13-epic-7:193`).
  - `ORCIA_E2E_FULL_MOBILE=1 pnpm --filter @orcia/web exec playwright test --list` -> `55 tests in 29 files` (`52` `[desktop-cockpit]` + `3` `[mobile-companion]`; zero desktop duplication on mobile).
- **Hygiene & Search Audits:**
  - `.venv/bin/python scripts/lint_tests.py` -> `PASS [lint-tests]: 0 strict violations` (`e2e_skip=0`, `e2e_sleep=0`, `e2e_untracked_skip_allowlist: []`).
  - `.venv/bin/python scripts/agent_search.py --pattern "test.skip" --path apps/web/e2e` -> `0` hits.
  - `.venv/bin/python scripts/agent_search.py --pattern "createFirstAdminViaUi" --path apps/web/e2e` -> solely `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` (`L6`, `L19`) and `apps/web/e2e/support/firstAdmin.ts` (`L56`).
  - `.venv/bin/python scripts/agent_search.py --pattern=--timeout=35000 --fixed-strings --path .github` -> `0` hits.
- **Targeted Playwright E2E Runs (`ORCIA_E2E_SKIP_BUILD=1 --retries=0` after `pnpm --filter @orcia/web build` in `9.28s`):**
  - Run A (`05-mobile-companion-and-rgaa.spec.ts`, `12-finops-and-audit-provenance.spec.ts`, `13-epic-7-autonomous-governance-and-supervision.spec.ts`): `6 passed (1.5m)` (`3` desktop + `3` `@mobile`).
  - Run B (`01-day0-boot-and-f5-persistence.spec.ts`, `04-multi-actor-claim-sse.spec.ts`, `14-auth-2fa-account-and-profile.spec.ts`, `23-bilingual-fr-en-i18n-and-rfc9457.spec.ts`, `shell.spec.ts`): `9 passed (2.0m)`.
- **Static & Deterministic Gates:**
  - `.venv/bin/python scripts/agent_check.py static` -> `PASS [static]: 13 gates in 66.00s`.
  - `.venv/bin/python scripts/agent_check.py gate --profile post-worker` -> initially failed `4/5` on `english-dev-audit` (French JSDoc at `firstAdmin.ts:L42`); repaired to English (`test_i18n_backend_catalog_and_english_dev_audit.py` `3 passed`), then `gate --profile post-fixer` (`5/5 checks`) and `gate --profile post-worker` (`5/5 checks`) passed.
- **Quick Review (`quick`, `flash`):** Zero code/test defects found; all 3 pre-closure findings (README index sync, TLR §3 completion, plan task ticks) resolved in Step 5 closure.
