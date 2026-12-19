---
title: 'E2E Coverage for Workspace Deliverables Route'
type: feature
ticket: '3'
created: '2026-12-19'
status: done
baseline_revision: '0b57a9047e57205300711af1ae682af885bdc1fe'  # pragma: allowlist secret
plan_conv_id: '53ebe3bd-dccb-4058-82ed-6050163d1722'
route: full
route_source: pinned
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 1
context:
  - apps/web/src/routes/SpaceSecondaryRouteViews.tsx
  - apps/web/src/routes/SpaceRoutesTree.tsx
  - apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts
  - apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts
  - docs/product/capabilities.yaml
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-08, OKR-3, INV-1, INV-2, INV-4

**Problem:** The live frontend route `/spaces/$workspaceId/deliverables` (`SpaceDeliverablesRouteView`) has zero Playwright E2E coverage and is absent from smoke spec `11`.

**Approach:** Extend `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` with a dedicated test verifying empty state, populated run-scoped `@v1` CAS URI items via `platform-setup-state` persisted in PG18, bidirectional cross-workspace isolation, and cold F5 reload persistence, and register the route in `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts`.

## Boundaries & Constraints

**Always:** `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity — preserve line-1 `@uj`/`@cap` headers on specs `07` and `11`), `INV-4` (File Size `<= 400` L, DAG & No-Padding Discipline).

**Never:** Modify production rendering logic in `SpaceDeliverablesRouteView` or `DeliverablesTabPanel`; add dependencies; split spec `07` or edit `capabilities.yaml` unless `07` exceeds `400` L; send extra keys beyond the 11 allowed collections to `PUT /api/v1/bootstrap/platform-setup-state`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-08a | Empty deliverables state | Freshly created Workspace A, navigate to `/spaces/$wsA/deliverables` | Renders `space-deliverables-route-view`, header/title/badge, default URI `orcia://workspaces/${wsA.slug}/deliverables`, and `workspace-deliverables-empty-state`; list count `0` | Zero visible error banners |
| REQ-08b | Populated run-scoped `@v1` CAS URIs & isolation | Append `run-deliv-alpha` (`wsA`) and `run-deliv-beta` (`wsB`) via `GET`/`PUT /api/v1/bootstrap/platform-setup-state` | Workspace A displays only `run-deliv-alpha` with `...@v1` CAS URI and `COMPLETED`; Workspace B displays only `run-deliv-beta` with `...@v1` CAS URI and `RUNNING` | `PUT` status `200`; zero cross-workspace leakage |
| REQ-08c | Cold F5 reload & smoke route | `reloadColdFromPg(page)` on `/spaces/$wsA/deliverables` + route added to spec `11` | Hydrates identically from PG18 (`platform_settings.platform_setup_state_v1`), zero console/API errors, zero HTTP 4xx/5xx | Checked by `watchUnexpectedPageAndApiErrors` & `expectDbRowExists` |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-e2e-coverage-for-workspace-deliverables-route.md`

- `apps/web/src/routes/SpaceRoutesTree.tsx:68-76` -- mounts `/spaces/$workspaceId/deliverables` -> `SpaceDeliverablesRouteView` (read-only).
- `apps/web/src/routes/SpaceSecondaryRouteViews.tsx:135-183` -- `SpaceDeliverablesRouteView` reading `usePlatformSetup().runs` (read-only).
- `packages/ui/src/primitives/WorkspaceFiveTabsDeliverablesAndMembersPanels.tsx:21-130` -- `DeliverablesTabPanel` DOM/testids (read-only).
- `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` -- extend with deliverables E2E test (`<= 400` L, preserve line-1 header).
- `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` -- add `/spaces/${wsId}/deliverables` smoke entry (`<= 400` L, preserve line-1 header).

## Tasks & Acceptance

**Execution:**
- [x] `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` -- add deliverables E2E test covering `REQ-08a`, `REQ-08b`, `REQ-08c` -- closes the sole uncovered route with PG18 persistence & cross-workspace isolation.
- [x] `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` -- add `/spaces/${encodeURIComponent(wsId)}/deliverables` entry to `screens` -- ensures smoke/layout/error-free coverage.

**Acceptance Criteria:**
- REQ-08: WHEN Playwright runs specs `07` and `11` against local PG18, `/spaces/$workspaceId/deliverables` passes empty state, populated `@v1` CAS URI, cross-workspace isolation, cold F5 reload, and smoke checks with zero console/API errors.

## Implementation Notes

- Extended `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` (`261` L, line-1 `@uj`/`@cap` header untouched) with a second test verifying empty state, populated run-scoped `@v1` CAS URIs via `GET`/`PUT /api/v1/bootstrap/platform-setup-state` (strict 11 allowed collection keys), bidirectional cross-workspace isolation, cold F5 reload persistence (`reloadColdFromPg`), and PG18 SQL assertions.
- Extended `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` (`122` L, line-1 `@uj`/`@cap` header untouched) with `/spaces/${encodeURIComponent(wsId)}/deliverables` (`space-deliverables-route-view`).
- Zero production files or `capabilities.yaml` entries modified; no spec split required.

## Plan Change Log

## Review Triage Log

- **Pass 1 (`quick`, `flash`)**: Verdict counts — `high: 0` | `medium: 0` | `low: 0` | `false: 0`.
  - `REQ-08a` (empty state): **PASS**.
  - `REQ-08b` (populated `@v1` CAS URIs & bidirectional isolation): **PASS**.
  - `REQ-08c` & `OKR-3` (cold F5 reload, PG18 SQL, smoke route): **PASS**.
  - `INV-1`, `INV-2`, `INV-4`, SQL & assertion hygiene: **PASS**.

## Verification

**Commands:**
- `timeout -k 10s 300s pnpm --filter @orcia/web exec playwright test e2e/07-spaces-org-and-workspace-persistence.spec.ts e2e/11-screens-smoke-without-server-errors.spec.ts --project=desktop-cockpit` -- exit `0` (`3 passed` in `1.3m`).
- `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_e2e_sql_coverage_audit.py -q` -- exit `0` (`11 passed`).
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id story-e2e-coverage-for-workspace-deliverables-route` -- exit `0` (`PASS [gate:post-worker]: 5/5 checks`).
- `wc -l apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` -- `261` L and `122` L (`<= 400` L).

- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev 0b57a9047e57205300711af1ae682af885bdc1fe --skip-coverage` -- exit `0` (`PASS [gate:pre-merge]: 15/15 checks`).
- Note on `close-story` step 4/11 (`budget`): halted solely on the same unrelated pre-existing test failure on `main` (`tests/unit/tooling/test_agent_rules_and_fixture_index.py:317`, `test_ad17_strategy_precision_and_governance_sync_contracts`, log `.agent_check/logs/budget-tests_unit-20261219T093930Z.log`). Untouched as out-of-scope for Story 3.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | N/A | `tests/unit/test_uj_e2e_coverage_gate.py`, `tests/unit/test_e2e_sql_coverage_audit.py` | N/A: no Python files changed; existing gate & SQL audit suites re-run and green (`11 passed`). |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI component code changed. |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no backend or schema changes (real PG18 exercised via L5 Playwright). |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: no LLM prompts or agent flows changed. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF runtime changes. |
| **L5 — Playwright E2E** | Extend | `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts`, `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` | Adds functional & smoke E2E coverage for `/spaces/$workspaceId/deliverables` (`REQ-08`). |
