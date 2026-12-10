---
title: 'OPT-09: Enforce Playwright @mobile tags on PRs, remove 12 allowlisted skips, use API admin bootstrap, and align 90s timeout'
type: refactor
ticket: '4'
created: '2026-12-06'
status: done
baseline_revision: '6ab1242a850874d380e1b65565963c830d5021f4'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - apps/web/playwright.config.ts
  - .github/workflows/e2e.yml
  - scripts/lint_tests_ratchet.json
  - apps/web/e2e/support/firstAdmin.ts
  - apps/web/e2e/support/authAndOrgHelpers.ts
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-10, REQ-11, REQ-12, INV-4, INV-6, OKR-4, OKR-2

**Problem:** `apps/web/playwright.config.ts` restricts `mobile-companion` PR runs via hardcoded `testMatch: /05-mobile-companion-and-rgaa\.spec\.ts/` (hiding `12-finops` and `13-epic-7` mobile tests from PRs) while nightly (`ORCIA_E2E_FULL_MOBILE=1`) boots all `55` desktop tests on mobile (`110` listings) only to skip `12` allowlisted specs internally. Additionally, `17` non-Day-0 specs plus `bootstrapAdminSession()` execute `43` redundant `createFirstAdminViaUi()` browser onboardings, and `.github/workflows/e2e.yml` overrides `90000ms` with `--timeout=35000`.

**Approach:** Filter `mobile-companion` unconditionally on `grep: /@mobile/` and `desktop-cockpit` on `grepInvert: /@mobile/` in `apps/web/playwright.config.ts`, tag the `3` mobile tests (`05-mobile`, `12-finops`, `13-epic-7`) with `{ tag: "@mobile" }`, delete all `15` internal `test.skip` guards across the `12` allowlisted specs and empty `e2e_untracked_skip_allowlist`, add `createFirstAdminViaApi(page)` in `apps/web/e2e/support/firstAdmin.ts` and switch all non-Day-0 specs plus `bootstrapAdminSession()` to it (keeping `createFirstAdminViaUi()` solely in `01-day0-boot-and-f5-persistence.spec.ts`), and remove `--timeout=35000` plus obsolete `full_mobile` flags from `.github/workflows/e2e.yml`.

## Boundaries & Constraints

**Always:**
- `INV-4`: Zero untracked `.skip`/`.fixme`, zero `waitForTimeout`, zero weakened assertions (`scripts/lint_tests.py` exits `0` with `e2e_untracked_skip_allowlist: []`).
- `INV-6`: Execute in `2` bounded sequential worker lots of `<= 12` modified files (`Lot 1: 11`, `Lot 2: 12`).
- Preserve real Day-0 UI admin onboarding (`createFirstAdminViaUi(page)`) in `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts`.
- Preserve pre-admin Day-0 modal accessibility/disabled-nav checks in `apps/web/e2e/shell.spec.ts` (`L31-98`) and French Day-0 modal copy assertions in `apps/web/e2e/23-bilingual-fr-en-i18n-and-rfc9457.spec.ts` (`L34-40`).
- Preserve `ORCIA_E2E_SKIP_BUILD` (`OPT-07`) and `timeout: 90000` in `apps/web/playwright.config.ts`.
- Remove unused `testInfo` parameters where `test.skip` was their sole reference (`10` specs), keeping `testInfo` where `captureMilestoneScreenshot` uses it (`06-gates:L273`, `11-screens:L104`).

**Never:**
- Never touch `OPT-10`–`OPT-13` (`create_app()` unit migration, standalone PG18 containers, Story 4 consolidations, Tier-1 coverage, or `docs/testing-strategy.md`), production app code under `apps/web/src/` or `apps/api/src/`, or unrelated files.
- Never allow `ORCIA_E2E_FULL_MOBILE=1` to drop `grep: /@mobile/` (doing so after removing `test.skip` guards would run desktop-only specs on 390×844 mobile).
- Never run `git commit` without explicit user instruction.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-10 | PR default listing | `playwright test --list` | `55` tests in `29` files: `52` `[desktop-cockpit]` (`grepInvert: /@mobile/`) + `3` `[mobile-companion]` (`05-mobile:38`, `12-finops:75`, `13-epic-7:194`) | Zero mobile tests on desktop; zero desktop tests on mobile |
| REQ-10 | Nightly listing | `ORCIA_E2E_FULL_MOBILE=1 playwright test --list` | Exact same `55` tests (`52` desktop + `3` `@mobile`); zero desktop duplication on mobile | Unconditional `grep: /@mobile/` blocks desktop specs on mobile |
| REQ-11 | `createFirstAdminViaApi(page)` | Fresh `resetDay0()` or post-Day-0 modal check | Posts `/api/v1/bootstrap/welcome-setup/first-admin` via `page.request` (stores HttpOnly `orcia_refresh_token` cookie on `page.context()`), runs `page.goto("/")` and awaits shell mount (`sidebar-open-my-account-btn` / `mobile-menu-drawer-toggle`), returns `access_token` | Fails immediately on non-200 status, empty token, or unhydrated shell |
| REQ-11 | `bootstrapAdminSession(page)` | Called by specs `14`–`22` (`22` tests) | Calls `createFirstAdminViaApi(page)` and returns `{ email: E2E_ADMIN.email, accessToken }` with rotated cookie committed | Avoids unrotated refresh-cookie race with `reloadColdFromPg()` |
| REQ-11 | Zero allowlisted skips | `.venv/bin/python scripts/lint_tests.py` | `e2e_untracked_skip_allowlist` is `[]` (`0` entries); `0` `test.skip` calls in `apps/web/e2e/` | `lint_tests.py` fails closed on any re-introduced untracked `.skip` |
| REQ-11 | Day-0 UI onboarding | `01-day0-boot-and-f5-persistence.spec.ts` | Sole caller of `createFirstAdminViaUi(page)` (`1` call); verifies UI form, PG18 row, and cold F5 | Fails if Day-0 UI onboarding flow regresses |
| REQ-12 | Canonical 90s timeout | `.github/workflows/e2e.yml` + `playwright.config.ts` | `--timeout=35000` absent from `e2e.yml`; `timeout: 90000` governs all `4` CI shards | Search + YAML validation fail if `--timeout=35000` remains |

</frozen-after-approval>

## Code Map

- `apps/web/playwright.config.ts` -- `runFullMobile` (`L38-40`), `timeout: 90000` (`L60`), `projects` (`L70-86` replace `testMatch` with `grepInvert: /@mobile/` and `grep: /@mobile/`). Keep `ORCIA_E2E_SKIP_BUILD` (`L41-52`).
- `.github/workflows/e2e.yml` -- `workflow_dispatch.inputs.full_mobile` (`L7-11`), nightly comment (`L13`), `ORCIA_E2E_FULL_MOBILE` (`L112`), `--timeout=35000` (`L121`). Verified `.github/workflows/ci.yml:235` (`uses: ./.github/workflows/e2e.yml`) passes no `with: full_mobile:`, so removing `full_mobile` cannot break `workflow_call`.
- `apps/web/e2e/support/firstAdmin.ts` -- Export `createFirstAdminViaApi` alongside `createFirstAdminAndGetBearerToken` (`L11-30`) and `createFirstAdminViaUi` (`L33-58`).
- `apps/web/e2e/support/authAndOrgHelpers.ts` -- `bootstrapAdminSession` (`L48-55`) delegates to `createFirstAdminViaApi` instead of `createFirstAdminViaUi` (covers `14`–`22` in `1` file).
- `apps/web/e2e/{05,12-finops,13-epic-7}.spec.ts` -- Tag the `3` mobile tests with `{ tag: "@mobile" }`, remove `5` `test.skip` guards + unused `testInfo`, switch `5` `createFirstAdminViaUi` -> `createFirstAdminViaApi`.
- `apps/web/e2e/{04,06,07,08,09,10,11,29,30}.spec.ts` -- Remove `10` `test.skip` guards (keep `testInfo` in `06:L273` and `11:L104`; remove unused `testInfo` in the others) and switch `createFirstAdminViaUi` -> `createFirstAdminViaApi` (`04` has no admin call).
- `scripts/lint_tests_ratchet.json` -- Empty `e2e_untracked_skip_allowlist` (`L3-16`) to `[]`.
- `apps/web/e2e/{02,03,12-epic16,23,31,shell}.spec.ts` -- Switch remaining non-Day-0 `createFirstAdminViaUi` -> `createFirstAdminViaApi` (preserve pre-admin modal checks in `shell:L31-98` and `23:L34-40`).
- `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` -- Untouched; sole `createFirstAdminViaUi(page)` caller.

## Tasks & Acceptance

**Execution — Lot 1 (`11` files `<= 12` per `INV-6`):**
- [x] `apps/web/playwright.config.ts` -- Remove `runFullMobile` and `testMatch`; add `grepInvert: /@mobile/` to `desktop-cockpit` and `grep: /@mobile/` to `mobile-companion` -- Enforces `@mobile` parity on PR and nightly (`REQ-10`, `REQ-12`).
- [x] `.github/workflows/e2e.yml` -- Remove `--timeout=35000`, `ORCIA_E2E_FULL_MOBILE`, and `full_mobile` input (caller `ci.yml:235` verified clean) -- Restores canonical `90000ms` timeout (`REQ-10`, `REQ-12`).
- [x] `apps/web/e2e/support/firstAdmin.ts` -- Add `createFirstAdminViaApi(page, options?)` calling `createFirstAdminAndGetBearerToken(page.request)` + `page.goto("/")` shell wait -- Fast API Day-0 bootstrap (`REQ-11`).
- [x] `apps/web/e2e/support/authAndOrgHelpers.ts` -- Switch `bootstrapAdminSession(page)` from `createFirstAdminViaUi` to `createFirstAdminViaApi` -- Converts `22` tests across `14`–`22` in `1` file (`REQ-11`).
- [x] `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` -- Add `{ tag: "@mobile" }` at `L38`, remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi` -- Mobile PR parity (`REQ-10`, `REQ-11`).
- [x] `apps/web/e2e/12-finops-and-audit-provenance.spec.ts` -- Add `{ tag: "@mobile" }` at `L75`, remove both `test.skip` + unused `testInfo`, switch both to `createFirstAdminViaApi` -- Mobile PR parity (`REQ-10`, `REQ-11`).
- [x] `apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts` -- Add `{ tag: "@mobile" }` at `L194`, remove both `test.skip` + unused `testInfo`, switch both to `createFirstAdminViaApi` -- Mobile PR parity (`REQ-10`, `REQ-11`).
- [x] `apps/web/e2e/04-multi-actor-claim-sse.spec.ts` -- Remove `test.skip` + unused `testInfo` at `L178-179` -- Skip cleanup batch A (`REQ-11`).
- [x] `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` -- Remove `test.skip` (keep `testInfo` for `L273`), switch to `createFirstAdminViaApi` -- Skip cleanup batch A (`REQ-11`).
- [x] `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi` -- Skip cleanup batch A (`REQ-11`).
- [x] `apps/web/e2e/08-agents-skills-persistence.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi` -- Skip cleanup batch A (`REQ-11`).

**Execution — Lot 2 (`12` files `<= 12` per `INV-6`):**
- [x] `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi` -- Skip cleanup batch B (`REQ-11`).
- [x] `apps/web/e2e/10-command-palette-search.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi` -- Skip cleanup batch B (`REQ-11`).
- [x] `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` -- Remove `test.skip` (keep `testInfo` for `L104`), switch to `createFirstAdminViaApi` -- Skip cleanup batch B (`REQ-11`).
- [x] `apps/web/e2e/29-epic-29-canonical-headers-bilingual.spec.ts` -- Remove `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi` -- Skip cleanup batch B (`REQ-11`).
- [x] `apps/web/e2e/30-epic-30-ux-hardening-and-lifecycle.spec.ts` -- Remove both `test.skip` + unused `testInfo`, switch to `createFirstAdminViaApi` -- Skip cleanup batch B (`REQ-11`).
- [x] `scripts/lint_tests_ratchet.json` -- Empty `e2e_untracked_skip_allowlist` to `[]` -- Zero allowlisted skips (`REQ-11`, `INV-4`).
- [x] `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` -- Switch `createFirstAdminViaUi` to `createFirstAdminViaApi` -- API bootstrap (`REQ-11`).
- [x] `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` -- Switch `createFirstAdminViaUi` to `createFirstAdminViaApi` -- API bootstrap (`REQ-11`).
- [x] `apps/web/e2e/12-epic16-reflexive-trace-and-line-inspector.spec.ts` -- Switch `createFirstAdminViaUi` to `createFirstAdminViaApi` -- API bootstrap (`REQ-11`).
- [x] `apps/web/e2e/23-bilingual-fr-en-i18n-and-rfc9457.spec.ts` -- Switch both `createFirstAdminViaUi` to `createFirstAdminViaApi` (keep `L34-40` modal copy checks) -- API bootstrap (`REQ-11`).
- [x] `apps/web/e2e/31-epic-31-declarative-apm-packs-roundtrip.spec.ts` -- Switch both `createFirstAdminViaUi` to `createFirstAdminViaApi` -- API bootstrap (`REQ-11`).
- [x] `apps/web/e2e/shell.spec.ts` -- Switch `createFirstAdminViaUi` to `createFirstAdminViaApi` (keep `L31-98` pre-admin modal checks) -- API bootstrap (`REQ-11`).

**Acceptance Criteria:**
- REQ-10: WHEN `pnpm --filter @orcia/web exec playwright test --list` runs in default PR mode OR with `ORCIA_E2E_FULL_MOBILE=1`, `desktop-cockpit` shall list `52` non-`@mobile` tests and `mobile-companion` shall list the `3` `@mobile` tests (`05-mobile`, `12-finops`, `13-epic-7`), totaling `55` tests in `29` files.
- REQ-11: WHEN non-Day-0 E2E specs provision an admin, they shall use `createFirstAdminViaApi(page)` (directly or via `bootstrapAdminSession(page)`), leaving `createFirstAdminViaUi(page)` solely in `01-day0-boot-and-f5-persistence.spec.ts` (`1` call), with `0` `test.skip` calls in `apps/web/e2e/` and `e2e_untracked_skip_allowlist: []` passing `scripts/lint_tests.py`.
- REQ-12 (OKR-4, OKR-2): WHEN `.github/workflows/e2e.yml` runs Playwright shards, `--timeout=35000` shall be absent so `playwright.config.ts` `timeout: 90000` governs CI, and targeted `@mobile`, API-bootstrapped, and Day-0 UI Playwright runs plus `agent_check.py static` and `pnpm site:check` shall pass.

## Implementation Notes

- Executed in worktree `/home/romain/.gemini/antigravity/worktrees/ORCIA/opt-09-playwright-mobile-tags` on branch `feat/opt-09-playwright-mobile-tags` (branched from `main` `354d34cdb0c046e2481f205f208c5b2c8d1cd022`), strictly in 2 bounded `INV-6` lots (`Lot 1: 11 files`, `Lot 2: 12 files`; total `23` modified code/config/spec files).
- Shared shell-visibility assertion `expectAdminShellVisible(page)` extracted in `apps/web/e2e/support/firstAdmin.ts` for reuse by both `createFirstAdminViaApi` and `createFirstAdminViaUi`; initial `gate --profile post-worker` failure on a French JSDoc at `firstAdmin.ts:L42` (`english-dev-audit`) was fixed with an English JSDoc and re-verified (`post-fixer` 5/5 + `post-worker` 5/5).

## Plan Change Log

## Review Triage Log

- **`[quick]` Finding 1 (`docs/implementation-artifacts/tech-lead-reports/README.md` out of sync on `pnpm site:check`)** — Verdict: `false` (pre-Step-5 state: `pnpm site:sync` + `pnpm site:check` execute in Step 5 closure after TLR §3 completion; zero code/test defect).
- **`[quick]` Finding 2 (`2026-12-06-story-opt-09-...-tech-lead-report.md` missing §3 closure & still `status: ready-for-dev`)** — Verdict: `false` (pre-Step-5 state: TLR §3 and `status: done` are intentionally populated in Step 5 closure after review).
- **`[quick]` Finding 3 (`story-opt-09-...-plan.md` task checkboxes unchecked & `Implementation Notes` blank)** — Verdict: `false` (plan-tracking artifact prior to Step 5 mark-built; zero code/test defect, checkboxes and notes updated in Step 5 closure).
- **Zero code/test defects found** across `REQ-10`, `REQ-11`, `REQ-12`, `INV-4`, `INV-6`, `tsc --noEmit`, `lint_tests.py`, and targeted Playwright runs.

## Design Notes

1. **Unconditional `@mobile` Grep Filtering:** Removing `runFullMobile` / `testMatch` and applying `grepInvert: /@mobile/` + `grep: /@mobile/` ensures `ORCIA_E2E_FULL_MOBILE=1` never boots desktop-only specs on mobile after internal `test.skip` guards are deleted.
2. **`createFirstAdminViaApi(page)` & `bootstrapAdminSession(page)`:** `POST /api/v1/bootstrap/welcome-setup/first-admin` sets the HttpOnly `orcia_refresh_token` cookie (`path="/api/v1/auth"` in `_auth_pg_helpers.py:44-55`) on `page.context().request`. Navigating `page.goto("/")` and waiting for `sidebar-open-my-account-btn` (desktop) or `mobile-menu-drawer-toggle` (mobile) guarantees session hydration and rotated cookie commit before tests proceed or call `reloadColdFromPg()`. Updating `bootstrapAdminSession(page)` converts `9` specs (`14`–`22`, `22` calls) in `1` file.
3. **`INV-6` 2-Lot Execution & Preflight:** Splitting `23` modified files into `Lot 1 (11) + Lot 2 (12)` keeps every worker lot `<= 12` files; full-plan preflight uses `--allow-oversize` per `epic-test-estate-optimization.md` Decision 4.
4. **`workflow_call` Caller Check:** `.github/workflows/ci.yml:235` (`uses: ./.github/workflows/e2e.yml`) passes no `with: full_mobile:`, so removing `workflow_dispatch.inputs.full_mobile` from `e2e.yml` is safe.

## Verification

### AD-17 Test Delta
- **L1a Python Unit:** N/A (no Python app or unit code modified).
- **L1b TS / Vitest:** N/A (no React component or TS package unit code modified).
- **L2 PG18 / Redis / S3:** N/A (no backend persistence code modified).
- **L3 Contract / OpenAPI:** N/A (no OpenAPI schema or connector change).
- **L4 Cognitive Evals ($0):** N/A (no LLM eval or prompt change).
- **Security / Red-Team:** N/A (no auth/RBAC/SSRF policy change).
- **L5 Playwright E2E:** Extend — verify `52 + 3 = 55` listing in PR & nightly modes, `0` skips (`lint_tests.py`), `1` `createFirstAdminViaUi` caller (`01-day0`), and green targeted Playwright runs across `@mobile`, API-bootstrapped, and Day-0 UI specs.

**Commands:**
- `pnpm --filter @orcia/web exec playwright test --list` -- expected: `52` `[desktop-cockpit]` + `3` `[mobile-companion]` = `55` tests in `29` files.
- `ORCIA_E2E_FULL_MOBILE=1 pnpm --filter @orcia/web exec playwright test --list` -- expected: exact same `55` tests (`52` desktop + `3` `@mobile`).
- `.venv/bin/python scripts/lint_tests.py` -- expected: `rc=0`, `e2e_skip=0` (`e2e_untracked_skip_allowlist` is `[]`).
- `.venv/bin/python scripts/agent_search.py --pattern "test.skip" --path apps/web/e2e` -- expected: `0` hits; `--pattern "createFirstAdminViaUi" --path apps/web/e2e` -- expected: solely `01-day0-boot-and-f5-persistence.spec.ts` + `support/firstAdmin.ts`; `--pattern "--timeout=35000" --path .github` -- expected: `0` hits.
- `pnpm --filter @orcia/web build` + `ORCIA_E2E_SKIP_BUILD=1 pnpm --filter @orcia/web exec playwright test e2e/05-mobile-companion-and-rgaa.spec.ts e2e/12-finops-and-audit-provenance.spec.ts e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts --retries=0` -- expected: all desktop & `@mobile` tests pass (`rc=0`).
- `ORCIA_E2E_SKIP_BUILD=1 pnpm --filter @orcia/web exec playwright test e2e/01-day0-boot-and-f5-persistence.spec.ts e2e/04-multi-actor-claim-sse.spec.ts e2e/14-auth-2fa-account-and-profile.spec.ts e2e/23-bilingual-fr-en-i18n-and-rfc9457.spec.ts e2e/shell.spec.ts --retries=0` -- expected: all Day-0 UI, skip-removed, `bootstrapAdminSession`, and API-bootstrapped specs pass (`rc=0`).
- `.venv/bin/python scripts/agent_check.py static` -- expected: `rc=0`.
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker` -- expected: `rc=0`.
- `pnpm site:sync && pnpm site:check` -- expected: `rc=0`.
