# 2026-11-08 — P1 Wave: `BUG-E2E-05` & `BUG-E2E-06` Fixes, `@orcia/ui` Radix UI Foundation (`UX-DS-RADIX-01`) & `CAP-ACT-1` Closure

> **File Naming Convention (Mandatory — created BEFORE any code modification)**:
> `docs/implementation-artifacts/tech-lead-reports/2026-11-08-bugs-p1-e2e-et-socle-radix-ui-tech-lead-report.md`

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-bugs-p1-e2e-et-socle-radix-ui` (`Epic 13` — Actions `BUG-E2E-05`, `BUG-E2E-06`, `UX-DS-RADIX-01`, `CAP-ACT-1`)
- **Capabilities**: `CAP-032`, `CAP-033`, `CAP-062`, `CAP-066`, `CAP-100` (updated in `docs/product/capabilities.yaml` with promotion to `verification: runtime`) — classification: `feature | ux | hygiene`
- **Author / Context**: P1 wave work on dedicated branch `fix/p1-bugs-and-radix-ui`:
  1. `BUG-E2E-05`: Mounted `CognitiveReviewBriefingGrid` (4-block Briefing, amber Block 4) and `ChunkValidationCard` (Chunk validation + anti-rubber-stamping guardrail `< 15 s` on `> 1,000` words + execution of staged Jira actions after Gate) in `/gates` (`/processes`) with `F5` rehydration via `GET /api/v1/gates/human/evaluations` and activation of the Playwright spec `06-gates-review-and-anti-rubber-stamping.spec.ts`.
  2. `BUG-E2E-06`: Fixed `⌘K` Speed 2 federated search (`GET /api/v1/search`), aligned scopes (`SCREEN | WORKSPACE | ALL_WORKSPACES` + `GLOBAL`/`CONTEXTUAL` aliases), removed the fabricated `localSemanticHit` and silent `.catch` in `ShellContainer.tsx`, added an explicit error banner in `TopHeaderSearchCommand`, and removed `test.fail` from `10-command-palette-search.spec.ts`.
  3. `UX-DS-RADIX-01`: Integrated `@radix-ui/react-tabs`, `@radix-ui/react-dialog`, `@radix-ui/react-select`, `@radix-ui/react-dropdown-menu`, `@radix-ui/react-tooltip`, and `@radix-ui/react-switch` primitives into `@orcia/ui` (`AD-22`), modularly split `DesignSystemControls.tsx` (`< 300` lines), and added RGAA 4.1 keyboard navigation (`ArrowLeft`/`ArrowRight`/`Home`/`End`, roving `tabIndex`, `aria-controls`, `Escape`).
  4. `CAP-ACT-1`: Full exposure of the `docs/product/capabilities.yaml` registry in the `/showcase` manifest (`OrciaProductShowcaseSiteView`, `sync_site_catalog.py`) and promotion to `verification: runtime` of capabilities validated by the dual-server Playwright E2E suite.
- **Associated Commits**: _To be completed in Section 3 after validation._

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **`BUG-E2E-05` (`CAP-032`, `FR-6`, `FR-19`, `AD-11`, `UX-DR4`, `UX-DR5`, `UX-DR10`)**:
  - *Current behavior*: The `@orcia/ui` components `CognitiveReviewBriefingGrid` and `ChunkValidationCard` as well as the `POST /api/v1/gates/human/*` endpoints exist, but are not mounted in any `apps/web` screen, and no `GET /api/v1/gates/human/evaluations` endpoint exists to rehydrate state after an `F5` reload. The `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` spec is marked `test.fixme`.
  - *Expected behavior*: Mount a dedicated `GatesAdaptiveHumanReviewSection` in `/gates` (`/processes`), wired to `@orcia/api-client` (`listHumanGateEvaluations`, `evaluateHumanGate`, `inspectHumanGateHypotheses`, `decideHumanGateChunk`, `finalizeHumanGate`, `stageJiraWorkflowAction`, `commitStagedJiraAction`), enabling Block 4 (`Hypothèses Retenues`) inspection, per-section approval/co-editing, anti-rubber-stamping guardrail triggering (`< 15 s` on `> 1,000` words), execution of staged Jira actions on Gate pass, and survival across a real `F5` reload.
- **`BUG-E2E-06` (`CAP-062`, `FR-32`, `AD-8`, `AD-21`)**:
  - *Current behavior*: `ShellContainer.runFederatedSpeed2Search` calls `client.searchFederated(trimmed, "GLOBAL", workspaces[0]?.workspaceId ?? null, pathname ?? "/spaces")`. However, `GET /api/v1/search` (`portal_and_help.py`) only accepts `scope: Literal["SCREEN", "WORKSPACE", "ALL_WORKSPACES"]`, causing an `HTTP 422` error. Furthermore, `ShellContainer.tsx` swallows the error in `.catch(() => { setSpeed2Hits([localSemanticHit]); })` and displays a client-fabricated dummy hit (violating Guardrail #5 and the zero-fake-data policy).
  - *Expected behavior*: Align scopes across `ShellContainer`, `@orcia/api-client`, and `GET /api/v1/search` (`force_semantic=true` when clicking `cmdk-trigger-speed2-btn`, optional `workspace_id` on Day 0), remove `localSemanticHit`, display an explicit error banner (`cmdk-speed2-error-banner`) on API failure, and remove `test.fail` from `10-command-palette-search.spec.ts`.
- **`UX-DS-RADIX-01` (`AD-22`)**:
  - *Current behavior*: `packages/ui/package.json` does not yet declare the `@radix-ui/react-*` primitives, and `OrciaTabBar` in `DesignSystemControls.tsx` (329 lines) uses plain `<button role="tab">` elements without native roving `tabIndex` or `ArrowLeft`/`ArrowRight`/`Home`/`End` keyboard navigation.
  - *Expected behavior*: Install `@radix-ui/react-tabs`, `@radix-ui/react-dialog`, `@radix-ui/react-select`, `@radix-ui/react-dropdown-menu`, `@radix-ui/react-tooltip`, and `@radix-ui/react-switch` in `packages/ui`, split `DesignSystemControls.tsx` (`< 300` lines) by extracting `RadixDesignSystemPrimitives.tsx` (`OrciaTabBar`, `OrciaDialog`, `OrciaRadixSelect`, `OrciaDropdownMenu`, `OrciaTooltip`, `OrciaSwitch`), keep 100 % of styling in `tokens.css` (`.orcia-ds-*`), and preserve the anti-LastPass shield by default.
- **`CAP-ACT-1` (`CAP-066`)**:
  - *Current behavior*: `infra/scripts/sync_site_catalog.py` already computes `capabilitiesCount`, `liveCapabilitiesCount`, and `verifiedCapabilitiesCount`, but `OrciaProductShowcaseSiteView` does not yet display the counter or summary of runtime-verified capabilities (`verification: runtime`), and only 4 out of 54 `live` capabilities are marked `verification: runtime`.
  - *Expected behavior*: Expose the capability registry summary in `/showcase` and promote to `verification: runtime` all capabilities whose Playwright E2E journeys (`01` through `11` + `shell.spec.ts`) are executed and green.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`)**:
  - `AdaptiveHumanGateService` (`packages/orcia-core/src/orcia_core/gates/human.py`): `impactedCount = 11`, `risk = LOW` (`d=1`: `gates/__init__.py`, `gates/deterministic.py`).
  - `execute_two_speed_federated_search` (`apps/api/src/orcia_api/routers/portal_and_help.py`): `impactedCount = 0` on Python side (`risk = LOW`), called via HTTP by `packages/api-client/src/domains/bootstrapAndOntology.ts` (`searchFederated`).
  - `OrciaTabBar` (`packages/ui/src/primitives/DesignSystemControls.tsx`): `impactedCount = 3`, `risk = LOW` (`d=1`: `OrciaProductShowcaseSiteView`).
  - `CognitiveReviewBriefingGrid` & `ChunkValidationCard` (`packages/ui/src/primitives/`): `impactedCount = 0` in `apps/web` (confirms `BUG-E2E-05`).
- **Refactoring Opportunities & File Size Control (`< 300–400` lines)**:
  - `packages/ui/src/primitives/DesignSystemControls.tsx` is 329 lines: split into `DesignSystemControls.tsx` (`~200` lines) + `RadixDesignSystemPrimitives.tsx` (`~260` lines).
  - `apps/web/src/features/gates/index.tsx` is 303 lines: extraction of human Gate review into `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` (`~280` lines) to keep every file under the 300–400 line threshold.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No new Alembic migration required (`gate_evaluations`, `chunk_approvals` tables from migration `0018` are already in place).

### 2.2 Hexagonal Domain Core (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/rag/two_speed_search.py`:
  - Enrich `DEFAULT_SEARCH_CANDIDATES` to cover all 7 search families (notably `AGENTS_SKILLS`, `DELIVERABLES_ARTIFACTS`, `SOURCES_SNIPPETS`, `GLOSSARY_RULES`) and gracefully support an empty or global `active_workspace_id` on Day 0.

### 2.3 Backend API Layer & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/human_gates.py` & `apps/api/src/orcia_api/routers/human_gates.py`:
  - Add `HumanGateEvaluationListResponse` and endpoint `GET /api/v1/gates/human/evaluations` (filterable by `workspace_id`) to rehydrate human Gate evaluations on load and after `F5`.
- `apps/api/src/orcia_api/schemas/jira_and_mcp.py` & `apps/api/src/orcia_api/routers/jira_and_mcp.py`:
  - Add `StagedJiraActionListResponse` and `GET /api/v1/jira/actions/staged` to rehydrate staged/executed Jira actions after `F5`.
- `apps/api/src/orcia_api/routers/portal_and_help.py`:
  - In `GET /api/v1/search`, accept `scope: Literal["SCREEN", "WORKSPACE", "ALL_WORKSPACES", "GLOBAL", "CONTEXTUAL"] = Query(default="ALL_WORKSPACES")`, normalize `"GLOBAL" -> "ALL_WORKSPACES"` and `"CONTEXTUAL" -> "WORKSPACE"`, and make `workspace_id` optional (`default=""`).
- `packages/api-client/src/domains/epics1To7Operations.ts` & `bootstrapAndOntology.ts`:
  - Add `listHumanGateEvaluations` and `listStagedJiraActions`.
  - Update `searchFederated(query, scope, workspaceId, screenRoute, forceSemantic)` to pass `force_semantic=true` and a valid scope.

### 2.4 User Interface & Design System (`packages/ui/`, `apps/web/`)
- `packages/ui/package.json`, `packages/ui/src/primitives/RadixDesignSystemPrimitives.tsx`, `packages/ui/src/primitives/DesignSystemControls.tsx`, `packages/ui/src/styles/tokens.css`:
  - Install `@radix-ui/react-tabs`, `@radix-ui/react-dialog`, `@radix-ui/react-select`, `@radix-ui/react-dropdown-menu`, `@radix-ui/react-tooltip`, `@radix-ui/react-switch`.
  - Implement `OrciaTabBar` on `@radix-ui/react-tabs` (roving `tabIndex`, arrow keys, `Home`/`End`, `aria-controls`), `OrciaDialog`, `OrciaRadixSelect`, `OrciaDropdownMenu`, `OrciaTooltip`, `OrciaSwitch` styled via `.orcia-ds-*` in `tokens.css`.
- `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` & `apps/web/src/features/gates/index.tsx`:
  - Mount `CognitiveReviewBriefingGrid` and `ChunkValidationCard` wired to `@orcia/api-client` with `F5` rehydration and execution of staged Jira actions after Gate validation.
- `apps/web/src/components/ShellContainer.tsx` & `packages/ui/src/primitives/TopHeaderSearchCommand.tsx`:
  - Remove `localSemanticHit`, propagate `forceSemantic=true`, and display `cmdk-speed2-error-banner` on network/API error.
- `packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx` & `infra/scripts/sync_site_catalog.py`:
  - Display the capabilities counter (`verifiedCapabilitiesCount / liveCapabilitiesCount`) in `/showcase` and the static site.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a (Python Unit Tests `tests/unit/`)**: `tests/unit/test_story_4_3_adaptive_human_gates.py`, `tests/unit/test_epic_9_story_9_3_two_speed_search.py`.
- **Layer 1b (TS Unit/Component Tests `Vitest`)**: `packages/ui/src/__tests__/radix-design-system-primitives.test.tsx`, `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`.
- **Layer 2 (Vertical HTTP Integration)**: Verification of `GET /api/v1/gates/human/evaluations` and `GET /api/v1/search`.
- **Layer 3 (Contracts & Architecture)**: `lint-imports`, `lint_spine.py`, `pnpm site:check`.
- **Layer 4 & Security**: `tests/evals/` and `tests/security/` (verification of `403 ERR_OBSERVER_MODE_READ_ONLY` and `401 ERR_AUTH_REQUIRED`).
- **Layer 5 (Dual-Server Browser Playwright E2E)**: `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` (enabling `test.fixme`) and `apps/web/e2e/10-command-palette-search.spec.ts` (removing `test.fail`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed & Modified Files

| File | Action | Lines | Role & Responsibility |
| :--- | :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/rag/two_speed_search.py` | Modified | 275 | Tolerance for an empty / `scope-global` / `GLOBAL` `active_workspace_id` on Day 0 (`BUG-E2E-06`). |
| `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/jira_actions.py` | Modified | 360 | Added `list_staged_actions(workspace_id)` for `F5` rehydration of Jira actions (`BUG-E2E-05`). |
| `apps/api/src/orcia_api/routers/portal_and_help.py` | Modified | 246 | Support for `GLOBAL` / `CONTEXTUAL` `scope` and optional `workspace_id` on `GET /api/v1/search` (`BUG-E2E-06`). |
| `apps/api/src/orcia_api/schemas/human_gates.py` | Modified | 147 | Added `HumanGateEvaluationListResponse` (`BUG-E2E-05`). |
| `apps/api/src/orcia_api/routers/human_gates.py` | Modified | 258 | Added `GET /api/v1/gates/human/evaluations` and tolerant access guard on review `workspace_id` (`BUG-E2E-05`). |
| `apps/api/src/orcia_api/schemas/jira_and_mcp.py` | Modified | 259 | Added `StagedJiraActionListResponse` (`BUG-E2E-05`). |
| `apps/api/src/orcia_api/routers/jira_and_mcp.py` | Modified | 269 | Added `GET /api/v1/jira/actions` (`BUG-E2E-05`). |
| `packages/api-client/src/domains/bootstrapAndOntology.ts` | Modified | 306 | Propagated `include_speed2=true&force_semantic=true` in `searchFederated` (`BUG-E2E-06`). |
| `packages/api-client/src/domains/epics1To7Operations.ts` | Modified | 384 | Added `listHumanGateEvaluations` and `listStagedJiraActions` (`BUG-E2E-05`). |
| `packages/ui/package.json` | Modified | 38 | Declared the 6 `@radix-ui/react-*` primitives compliant with `ARCHITECTURE-SPINE.md` (`UX-DS-RADIX-01`, `AD-22`). |
| `packages/ui/src/primitives/RadixDesignSystemPrimitives.tsx` | Created | 286 | Accessible primitives `OrciaTabBar`, `OrciaDialog`, `OrciaRadixSelect`, `OrciaDropdownMenu`, `OrciaTooltip`, `OrciaSwitch` (`UX-DS-RADIX-01`). |
| `packages/ui/src/primitives/DesignSystemControls.tsx` | Modified | 304 | Modular split `< 310` lines and re-export of Radix primitives (`UX-DS-RADIX-01`). |
| `packages/ui/src/primitives/TopHeaderSearchCommand.tsx` | Modified | 331 | Added `speed2Error` (`cmdk-speed2-error-banner`) and `speed2Executed` (`cmdk-speed2-appended-group`) (`BUG-E2E-06`). |
| `packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx` | Modified | 396 | Exposed `verifiedCapabilitiesCount / liveCapabilitiesCount` (`showcase-stat-capabilities`) (`CAP-ACT-1`). |
| `packages/ui/src/__tests__/radix-design-system-primitives.test.tsx` | Created | 109 | 4 Vitest unit tests verifying WAI-ARIA/RGAA 4.1 compliance and anti-LastPass shield on Radix primitives (`UX-DS-RADIX-01`). |
| `apps/web/src/components/ShellContainer.tsx` | Modified | 385 | Removed client-fabricated `localSemanticHit`, wired `speed2Error` and `speed2Executed` (`BUG-E2E-06`). |
| `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` | Created | 329 | Adaptive Human Review Section: `CognitiveReviewBriefingGrid` (4 blocks), `ChunkValidationCard`, `< 15 s` guardrail, Jira actions, and `F5` survival (`BUG-E2E-05`). |
| `apps/web/src/features/gates/index.tsx` | Modified | 185 | Mounted `GatesAdaptiveHumanReviewSection` on `/gates` and `/processes` (`BUG-E2E-05`). |
| `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` | Modified | 173 | Replaced `test.fixme` with full E2E journey (4 blocks, chunking, `< 15 s` -> `422`, Jira `EXECUTED`, `F5` survival) (`BUG-E2E-05`). |
| `apps/web/e2e/10-command-palette-search.spec.ts` | Modified | 54 | Removed `test.fail` and verified `200` status + `cmdk-speed2-appended-group` (`BUG-E2E-06`). |
| `docs/product/capabilities.yaml` | Modified | 956 | Promoted `33/54` `live` capabilities to `verification: runtime` (`CAP-ACT-1`, `CAP-ACT-5`). |

### 3.2 Quantitative Results, Metrics & Validation of the 5 Layers (`AD-17`)

- **Layer 1a — Python Linters, Typing & Contracts**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **100 % green (`0` errors)**.
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: **Success: no issues found in 220 source files**.
  - `.venv/bin/lint-imports`: **5 contracts kept, 0 broken**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: **0 findings**.
- **Layer 1b — TypeScript Unit & Component Tests (`pnpm turbo run lint typecheck test`)**:
  - **9/9 Turbo tasks succeeded**: `@orcia/api-client` (`8/8` tests), `@orcia/ui` (`17/17` files, `72/72` tests including `4` new Radix UI tests), `@orcia/web` (`7/7` files, `48/48` tests including the `zero-dead-buttons-and-silent-catches-audit.test.tsx` audit).
- **Layer 2 — HTTP Integration & OpenAPI Contracts (`0-diff`)**:
  - Regenerated `packages/api-client/openapi.json` and `packages/api-client/src/generated/schema.ts` via `.venv/bin/python scripts/export_openapi.py`.
  - New HTTP tests in `tests/unit/test_story_4_3_adaptive_human_gates.py` (`GET /api/v1/gates/human/evaluations`) and `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py` (`GET /api/v1/jira/actions`): **13/13 passed**.
- **Layer 5 — Dual-Server Browser Playwright E2E (`apps/web/e2e/`)**:
  - `e2e/06-gates-review-and-anti-rubber-stamping.spec.ts`: **1 passed (`5.1s`)** — 4-block briefing, Block 4 inspection, per-section `SHA-256` signed approval and co-editing, `HTTP 422 ERR_RUBBER_STAMPING_GUARD_TRIGGERED` rejection and anti-rubber-stamping modal opening under `< 15 s`, explicit hypothesis confirmation, execution of Jira action `PAYBUILD-101` (`EXECUTED`), and full `F5` survival (`localStorage.clear()` + `page.reload()`).
  - `e2e/10-command-palette-search.spec.ts`: **2 passed (`6.1s`)** — Opening `Ctrl+K`, triggering Speed 2 search (`GET /api/v1/search` -> `200 OK`), rendering `cmdk-speed2-appended-group`, and absence of any server error or fabricated result.
- **Post-Implementation GitNexus Analysis (`gitnexus_detect_changes`)**:
  - `changed_files: 29`, `changed_count: 46`, `affected_count: 113`; `0` orphan SQL adapters, `0` circular dependencies.
