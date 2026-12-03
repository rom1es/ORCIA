# Tech Lead Report — Story 34.5a: Playwright E2E Deduplication

## 1. Needs Analysis

- **Problem**: Several Playwright E2E spec files in `apps/web/e2e/` repeat identical Day-0 admin bootstraps (`resetDay0()` + `createFirstAdminViaUi()`), duplicate workspace creation, duplicate cold reloads (`reloadColdFromPg()`), and overlapping sub-journeys (Day-0 modal/health, assistant folder persistence, `/login` smoke, `/finops` budget modal, and Epic 30 negative guards repeated identically in EN). Additionally, `30-epic-30-ux-hardening-and-lifecycle.spec.ts` exceeds the 400-line file limit (`423` L).
- **Canonical Owners**: `01-day0-boot-and-f5-persistence.spec.ts`, `11-screens-smoke-without-server-errors.spec.ts`, `22-assistant-tool-loop-approval-and-reattach.spec.ts`, `20-process-studio-v2-finops-and-log-sink.spec.ts`, `30-epic-30-ux-hardening-and-lifecycle.spec.ts`, and `shell.spec.ts` (with `12-finops-and-audit-provenance.spec.ts` owning `/activity` + `/finops` budget modal/tabs and `02-assistant-streaming-and-folders.spec.ts` owning streaming + folders).
- **Constraints**:
  - Maintain `100%` `CAP-*` / `UJ-*` coverage (`66/66` live capabilities, `63/63` functional E2E, `20/20` UJs) and Space-Centric routes from Story `33.5`.
  - Maintain `0` `[removed-assert]` violations in `scripts/lint_tests.py` (`added >= removed` in every modified file).
  - Keep `0` `waitForTimeout`, `<= 400` lines per file, English-only added/modified comments, and `<= 90 s` per individual Playwright test.

## 2. Implementation Plan

- **`apps/web/e2e/00-stack-smoke.spec.ts`**: Consolidate 4 tests into 2 (Day-0 health + modal check; Story 16.1 + 16.2 reflexive harness sharing one admin creation and UI login), eliminating 2 `resetDay0()` cycles and 1 `loginLocalViaUi` cycle while keeping `added >= removed` assertions.
- **`apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts`**: Merge the post-admin `resetDay0()` modal-return check onto the end of the main Day-0 F5 persistence test, eliminating 1 `resetDay0()` + 1 `createFirstAdminViaUi` cycle.
- **`apps/web/e2e/02-assistant-streaming-and-folders.spec.ts`**: Consolidate the two identical folder-persistence tests (lines 74–148 both call `reloadColdFromPg` and query `assistant_folders`) into one test verifying folder ID, title, and `folders_count` from `/overview`, eliminating 1 full Day-0 + org/workspace + cold-reload cycle.
- **`apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts`**: Merge the `/login` anonymous context smoke check onto the end of the authenticated screens smoke test, eliminating 1 `resetDay0()` + 1 `createFirstAdminViaUi` cycle.
- **`apps/web/e2e/20-process-studio-v2-finops-and-log-sink.spec.ts`**: Prune the duplicate `/finops` budget-modal UI fill/save + extra `reloadClearingStorage` (canonically owned by `12-finops-and-audit-provenance.spec.ts`) while verifying the `jira-prod` connector quota directly on `/finops` external-services tab and keeping PG18 assertions.
- **`apps/web/e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts`**: Merge the Help Center / Zone 4 / Showcase test onto the same authenticated session as the citations/V5 test (and remove the unused `authHeaders` variable), eliminating 1 `resetDay0()` + 1 `bootstrapAdminSession` + 1 `createOrgAndWorkspaceWithId` cycle.
- **`apps/web/e2e/30-epic-30-ux-hardening-and-lifecycle.spec.ts`**: Parameterize redundant negative guards (`verifyNegativeGuards: locale === "fr"`) so the EN pass focuses on English bilingual UI/lifecycle checks without repeating redundant 422/API negative setup, and compact verbose multi-line calls to bring the file under `<= 400` lines.
- **`apps/web/e2e/shell.spec.ts`**: Consolidate the 4 tests (each previously running `resetDay0()` + `goto("/")`) into 1 comprehensive Day-0 pre-admin + post-admin 4-zone shell lifecycle test (preserving mobile-companion conditional branching and all assertions), saving 3 `resetDay0()` and 1 `createFirstAdminViaUi` cycles.
- **Unchanged Canonical Specs**: `08-agents-skills-persistence.spec.ts` (1 test, unique 6-block creation + MCP toggle), `12-finops-and-audit-provenance.spec.ts` (1 desktop + 1 mobile test, canonical `/finops` & `/activity` owner), `22-assistant-tool-loop-approval-and-reattach.spec.ts` (1 test, canonical Mode A cold F5 + tool loop + SSE re-attach), and `29-epic-29-canonical-headers-bilingual.spec.ts` (1 test, canonical 8-screen FR/EN header/monochrome audit) already run 1 session with zero internal boot duplication.
- **AD-17 Test Delta**: `L5` Playwright E2E (`Consolidate` across the 8 specs above); all other layers `N/A`.

## 3. Summary of Changes

- **Modified Specs (`8` files)**:
  - `apps/web/e2e/00-stack-smoke.spec.ts` (`202` → `190` L; `4` → `2` tests): merged `/api/v1/health` + Day-0 modal check, and Story 16.1 + 16.2 reflexive harness sharing one admin creation and UI login.
  - `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` (`121` → `119` L; `2` → `1` test): merged post-admin `resetDay0()` modal recovery check onto the main Day-0 F5 persistence journey.
  - `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` (`149` → `120` L; `3` → `2` tests): consolidated duplicate folder PG18 persistence tests into one test verifying `folder_id`, `title`, and `folders_count` from `/overview`.
  - `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` (`129` → `122` L; `2` → `1` test): merged the anonymous `/login` check onto the authenticated screens smoke test.
  - `apps/web/e2e/20-process-studio-v2-finops-and-log-sink.spec.ts` (`267` → `258` L; `2` → `2` tests): pruned duplicate `/finops` budget-modal UI fill + `reloadClearingStorage` (owned by `12-finops-and-audit-provenance.spec.ts`) while asserting `jira-prod` quota visibility in `finops-remote-services-table`.
  - `apps/web/e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts` (`240` → `242` L; `2` → `1` test): merged Help Center, Zone 4 contextual help, and Showcase verification onto the same bootstrapped session and removed unused `authHeaders`.
  - `apps/web/e2e/30-epic-30-ux-hardening-and-lifecycle.spec.ts` (`423` → `387` L; `2` → `2` tests): scoped redundant negative guards (`datasources`, governance 422/Escape discard, 422 draft mention/MCP checks) to `fr` and compacted formatting under `<= 400` L.
  - `apps/web/e2e/shell.spec.ts` (`195` → `171` L; `4` → `1` test): consolidated Day-0 modal accessibility, disabled nav items, post-admin 4-zone shell, 5 `/admin` tabs, and `[` sidebar shortcut into one test.
- **Unchanged Canonical Specs (`4` files)**: `08-agents-skills-persistence.spec.ts` (`130` L), `12-finops-and-audit-provenance.spec.ts` (`112` L), `22-assistant-tool-loop-approval-and-reattach.spec.ts` (`206` L), and `29-epic-29-canonical-headers-bilingual.spec.ts` (`209` L).
- **Metrics & Verification**:
  - Playwright test count: `66` → `57` tests across `29` files; scoped E2E lines: `2,383` → `2,266` L.
  - Verified `.venv/bin/python scripts/lint_tests.py` (`0` strict violations), `.venv/bin/python infra/scripts/uj_e2e_coverage.py --check-static`, `pnpm site:sync && pnpm site:check` (`66/66` live capabilities, `63/63` functional E2E, `20/20` UJs), `pnpm --filter @orcia/web exec playwright test --list`, and `pnpm --filter @orcia/web run typecheck`.
