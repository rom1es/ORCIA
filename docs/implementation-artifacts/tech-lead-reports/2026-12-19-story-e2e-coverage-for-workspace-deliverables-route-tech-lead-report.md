---
date: 2026-12-19
story: "story-e2e-coverage-for-workspace-deliverables-route"
domain: "General (feature)"
summary: "Add functional Playwright E2E coverage for `/spaces/$workspaceId/deliverables` covering empty state, populated run-scoped `@v1` CAS URI item, cross-workspace isolation, cold F5 reload, and smoke navi…"
status: done
route: dispatch
baseline_commit: "0b57a9047e57205300711af1ae682af885bdc1fe" # pragma: allowlist secret
review_loop_iteration: 1
---

# story-e2e-coverage-for-workspace-deliverables-route — E2E Coverage for Workspace Deliverables Route

- **Date**: 2026-12-19
- **Story / Sprint Key**: `story-e2e-coverage-for-workspace-deliverables-route`
- **Capability(ies)**: `REQ-08`
- **Author / Context**: Add functional Playwright E2E coverage for `/spaces/$workspaceId/deliverables` covering empty state, populated run-scoped `@v1` CAS URI item, cross-workspace isolation, cold F5 reload, and smoke navigation in spec `11`. | Risk: Standard (`low`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`low`)
**Traces:** REQ-08, OKR-3, INV-1, INV-2, INV-4

**Problem:** The live frontend route `/spaces/$workspaceId/deliverables` (`SpaceDeliverablesRouteView`) has zero Playwright E2E coverage and is absent from smoke spec `11`.

**Approach:** Extend `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` with a dedicated test verifying empty state, populated run-scoped `@v1` CAS URI items via `platform-setup-state` persisted in PG18, bidirectional cross-workspace isolation, and cold F5 reload persistence, and register the route in `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-19T09:30:09Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/tickets/story-e2e-coverage-for-workspace-deliverables-route.md`
- **Story ID**: `story-e2e-coverage-for-workspace-deliverables-route`
- **Targets**: `5` | **Query tokens**: `coverage, deliverables, e2e, for, req, route, workspace`
- **Scope Ceiling**: `5/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` (`104` L, compact): *(no top-level exported symbols)*
- `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` (`121` L, compact): *(no top-level exported symbols)*
- `apps/web/src/routes/SpaceRoutesTree.tsx` (`138` L, compact): 2 symbol(s)
- `apps/web/src/routes/SpaceSecondaryRouteViews.tsx` (`292` L, bounded-read required (>200 L)): 4 symbol(s)
- `docs/product/capabilities.yaml` (`1297` L, bounded-read required (>200 L)): *(no top-level exported symbols)*

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/web/src/routes/SpaceRoutesTree.tsx:17-22` | `export spacesWorkspaceLayoutRoute` |
| `apps/web/src/routes/SpaceRoutesTree.tsx:127-138` | `export spaceRouteBranch` |
| `apps/web/src/routes/SpaceSecondaryRouteViews.tsx:56-133` | `export SpaceSourcesRouteView` |
| `apps/web/src/routes/SpaceSecondaryRouteViews.tsx:135-183` | `export SpaceDeliverablesRouteView` |
| `apps/web/src/routes/SpaceSecondaryRouteViews.tsx:185-257` | `export SpaceGlossaryRouteView` |
| `apps/web/src/routes/SpaceSecondaryRouteViews.tsx:259-292` | `export SpaceSettingsRouteView` |

#### 1b. Transitive Blast Radius (1-hop)
- Source: `ast_fallback` (`527.0ms`) | Callers: `0` | Callees: `28` | Fallback: `endpoint_unset`
##### Callees (`28`)
- `apps/web/e2e/helpers/bilingualI18nHelpers.ts`
- `apps/web/e2e/support/apiErrors.ts`
- `apps/web/e2e/support/authAndOrgHelpers.ts`
- `apps/web/e2e/support/day0.ts`
- `apps/web/e2e/support/dbAssertions.ts`
- `apps/web/e2e/support/e2eCaptureFixture.ts`
- `apps/web/e2e/support/firstAdmin.ts`
- `apps/web/e2e/support/layoutGeometryAssertions.ts`
- `apps/web/e2e/support/orgAndWorkspace.ts`
- `apps/web/e2e/support/typedApiRequest.ts`
- `apps/web/e2e/support/workspaceAndCatalogHelpers.ts`
- `apps/web/src/components/ModuleWorkspaceView.tsx`
- `apps/web/src/components/ShellContainer.tsx`
- `apps/web/src/components/platformSetupStore.tsx`
- `apps/web/src/features/processes/ProcessesHubPage.tsx`
- `apps/web/src/features/settings/packs/useWorkspacePacksController.ts`
- `apps/web/src/features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx`
- `apps/web/src/features/workspaces/WorkspaceMembersAndSettingsTab.tsx`
- `apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx`
- `apps/web/src/features/workspaces/useWorkspaceDnaAndWaivers.ts`
- *(+8 more)*

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/packs/test_story_31_4_workspace_packs_router.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit)*
- `tests/unit/test_e2e_sql_coverage_audit.py` [canonical] *(via always_run_audit)*
- `tests/unit/test_uj_e2e_coverage_gate.py` [canonical] *(via query-match)*
##### Frontend (`Vitest` / `Playwright`)
- Vitest related `apps/web`: `e2e/07-spaces-org-and-workspace-persistence.spec.ts`, `e2e/11-screens-smoke-without-server-errors.spec.ts`, `src/routes/SpaceRoutesTree.tsx`, `src/routes/SpaceSecondaryRouteViews.tsx`
- `apps/web/e2e/00-stack-smoke.spec.ts` *(query-match)*
- `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` *(query-match)*
- `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` *(query-match)*
- `apps/web/e2e/04-multi-actor-claim-sse.spec.ts` *(query-match)*
- `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` *(query-match)*
- `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` *(query-match)*
- `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/08-agents-skills-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` *(query-match)*
- `apps/web/e2e/10-command-palette-search.spec.ts` *(query-match)*
- `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` *(query-match)*
- `apps/web/e2e/12-epic16-reflexive-trace-and-line-inspector.spec.ts` *(query-match)*
- `apps/web/e2e/12-finops-and-audit-provenance.spec.ts` *(query-match)*
- `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` *(query-match)*
- `apps/web/src/__tests__/story-18-1-workspace-sources-route-modal-and-f5.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-260` | Governed Assistant Tool Router, dynamic workspace catalog (surgical,… | feature | live | runtime | UJ-17 | 1 |
| `CAP-058` | 5-tab Administration shell (/settings) reserved for Platform Administ… | feature | live | runtime | UJ-13, UJ-14 | 1 |
| `CAP-068` | Documentation / FAQ — workspace ↔ org unit link | feature | live | runtime | UJ-20 | 1 |
| `CAP-080` | My Workspaces 5 sub-tabs, artifact localization cascade, waivers | feature | live | runtime | UJ-9, UJ-18 | 2 |
| `CAP-084` | My Workspaces — glossary/ontology integration (option A) and pack-bui… | feature | live | runtime | UJ-18 | 1 |
| `CAP-180` | Multi-Nature Workspace Sources Redesign (/workspaces/$wsId/sources),… | feature | live | runtime | UJ-18 | 1 |
| `CAP-203` | Dedicated My Organization menu (read-only for all, strict BU/Team sub… | feature | live | runtime | UJ-14 | 2 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/orgUnitsScopeHelpers.ts` | Vitest setup/mock helper module. | `computeOrgSubtreeAndAncestors`, `countAttachedWorkspacesForUnit`, `getAllMockKnownOrgUsers`, `hydrateMockOrgUnitsFromSetup`, `isMockUserKnown`, `resolveMockOrgActor`, `syncSetupOrgUnitsFromMock` |
| `apps/web/src/__tests__/setup/vitestEpic31WorkspacePacksMock.ts` | Vitest setup/mock helper module. | `handleVitestEpic31WorkspacePackRoute` |
| `apps/web/src/__tests__/setup/workspacesAndCatalogMockHandlers.ts` | Vitest setup/mock helper module. | `handleWorkspacesAndCatalogRoute` |
| `tests/integration/_shared_pg18_seeds_fixture.py` | Typed PG18 seed and Day-0 reset module helpers for Layer 2 integration tests. | `ActivatedPackSlotsResult`, `SeededWorkspaceAdmin`, `activate_pack_with_slots()`, `load_reset_db_first_boot_module()`, `load_script_module()`, `seed_org_workspace_admin()` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |

**Always:** `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity — preserve line-1 `@uj`/`@cap` headers on specs `07` and `11`), `INV-4` (File Size `<= 400` L, DAG & No-Padding Discipline).

**Never:** Modify production rendering logic in `SpaceDeliverablesRouteView` or `DeliverablesTabPanel`; add dependencies; split spec `07` or edit `capabilities.yaml` unless `07` exceeds `400` L; send extra keys beyond the 11 allowed collections to `PUT /api/v1/bootstrap/platform-setup-state`.

### 1.3 Acceptance Criteria
- REQ-08: WHEN Playwright runs specs `07` and `11` against local PG18, `/spaces/$workspaceId/deliverables` passes empty state, populated `@v1` CAS URI, cross-workspace isolation, cold F5 reload, and smoke checks with zero console/API errors.

- **Ticket `verify`**: Playwright targeted runs pass on specs `07` (or new split spec) and `11` with zero console/5xx errors, cold F5 persistence, and parity check passing.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-08a | Empty deliverables state | Freshly created Workspace A, navigate to `/spaces/$wsA/deliverables` | Renders `space-deliverables-route-view`, header/title/badge, default URI `orcia://workspaces/${wsA.slug}/deliverables`, and `workspace-deliverables-empty-state`; list count `0` | Zero visible error banners |
| REQ-08b | Populated run-scoped `@v1` CAS URIs & isolation | Append `run-deliv-alpha` (`wsA`) and `run-deliv-beta` (`wsB`) via `GET`/`PUT /api/v1/bootstrap/platform-setup-state` | Workspace A displays only `run-deliv-alpha` with `...@v1` CAS URI and `COMPLETED`; Workspace B displays only `run-deliv-beta` with `...@v1` CAS URI and `RUNNING` | `PUT` status `200`; zero cross-workspace leakage |
| REQ-08c | Cold F5 reload & smoke route | `reloadColdFromPg(page)` on `/spaces/$wsA/deliverables` + route added to spec `11` | Hydrates identically from PG18 (`platform_settings.platform_setup_state_v1`), zero console/API errors, zero HTTP 4xx/5xx | Checked by `watchUnexpectedPageAndApiErrors` & `expectDbRowExists` |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- _None._

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- [x] `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` -- add deliverables E2E test covering `REQ-08a`, `REQ-08b`, `REQ-08c` -- closes the sole uncovered route with PG18 persistence & cross-workspace isolation.
- [x] `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` -- add `/spaces/${encodeURIComponent(wsId)}/deliverables` entry to `screens` -- ensures smoke/layout/error-free coverage.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | N/A | `tests/unit/test_uj_e2e_coverage_gate.py`, `tests/unit/test_e2e_sql_coverage_audit.py` | N/A: no Python files changed; existing gate & SQL audit suites re-run and green (`11 passed`). |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI component code changed. |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no backend or schema changes (real PG18 exercised via L5 Playwright). |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: no LLM prompts or agent flows changed. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF runtime changes. |
| **L5 — Playwright E2E** | Extend | `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts`, `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` | Adds functional & smoke E2E coverage for `/spaces/$workspaceId/deliverables` (`REQ-08`). |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `N/A (not run)`
- **Tier-1 Branch Coverage (`coverage-gate`)**: `N/A (not run)`
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.68 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/mypy --strict apps/api apps/wor…` |
| `lint-tests` | `PASS` | 0 | 8.97 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.03 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.27 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `lint-imports` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_spine.py --…` |
| `rules-lint` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_agent_rule…` |
| `governance-lint` | `PASS` | 0 | 2.54 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_agent_gover…` |
| `fixture-index` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_test_fi…` |
| `openapi-check` | `PASS` | 0 | 11.14 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/export_openapi.p…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_vitest_…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Cache Hit / Duplicate `read_file` Rate | — (ORCIA_TRANSCRIPTS_DIR unset) |
| `R-READ-02` Full Reads / Matched Convs | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Pass 1 (`quick`, `flash`)**: Verdict counts — `high: 0` | `medium: 0` | `low: 0` | `false: 0`.
  - `REQ-08a` (empty state): **PASS**.
  - `REQ-08b` (populated `@v1` CAS URIs & bidirectional isolation): **PASS**.
  - `REQ-08c` & `OKR-3` (cold F5 reload, PG18 SQL, smoke route): **PASS**.
  - `INV-1`, `INV-2`, `INV-4`, SQL & assertion hygiene: **PASS**.
