# Story 22.7 — UX/UI Polish (`0` Counters/Modals, Actionable RFC 9457 Errors, Grids, Studio V2, Assistant/`⌘K`, `€` Currency/FR Dates, `(!)` Contrast) & Full Technical Jargon Purge

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `22-7-finitions-ux-ui-erreurs-rfc9457-grilles-devise-euro-et-purge-jargon` (`Epic 22` — Wave 2/3)
- **Capability(ies)**: Cross-cutting UX/UI improvement (classification `ux`) impacting `CAP-002`, `CAP-003`, `CAP-010`, `CAP-023`, `CAP-030`, `CAP-051`, `CAP-052`, `CAP-054`, `CAP-060`, `CAP-062`, `CAP-065`, `CAP-069`, `CAP-073`, `CAP-075`, `CAP-080`, `CAP-082`, `CAP-083`, `CAP-090`, `CAP-091`, `CAP-100`, `CAP-140`, `CAP-150`, `CAP-160`, `CAP-200`, `CAP-201`
- **Author / Context**: `bmad-architect-worker` (Story 21.9 pre-implementation initialization) — Resolves remediation streams **`REM-22`**, **`REM-23`**, **`REM-26`**, **`REM-27`**, **`REM-28`**, **`REM-29`**, **`REM-30`**, **`REM-31`**, and **`REM-32`** (`synthese-remediation-sally-winston-epic-21.md`, `notes-audit-sally-ux.md`). Covers `FR-25`, `FR-26`, `FR-32..FR-36`, `NFR-A11Y-1`, `NFR-OBS-1`, `UX-DR1`, `UX-DR11`, `UX-DR12`, `UJ-1`..`UJ-20`.
- **Associated Commits**: `fix(epic-22): story 22.7 - ux polish, actionable rfc9457 banners, euro currency, grids and jargon purge` (on `feat/epic-22-remediation-pg18-direction-c`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **`0` counters & permanently open forms (`REM-22`)**: `/processes`, `/gates`, `/agents`, `/spaces`, and `/profile` display `Publiés : 0`, `0 Sources`, `0.00 $`, `Total des tokens: 0` and keep large permanent forms expanded above lists (`06-gates`, `07-spaces`, `11-screens-smoke`, `18-catalog`, `19-orchestration` #2 screenshots).
- **Silent or generic HTTP errors (`REM-23`)**: `16-ai-models` #3 (`404`), `19-orchestration` #2 (`403`), and `20-process-studio` #2 (`422`) display no actionable error banner, and `17-workspace` #1 displays a generic 404 without naming the resource or suggesting remediation.
- **Massive leaks of technical jargon & internal constants (`REM-26`)**: `SYNTHESIS_READY` (`8×` in `12-epic16`), `OAUTH2_PASSTHROUGH`, `TECH_LEAD`, `IMMUTABLE`, `PAUSE_AND_ESCALATE`, `OPT_A_SPOT_15M`, `OPT_B_LOCK_48H`, `PENDING`, `⚡ Vitesse 2 (450 ms)`, `DeclarativePackLoader`, `orcia-connectors`, `WritePreviewCard`, `packs/<domaine>/`, `YAML + Markdown`, `Agents (.md)`, `Skills (.md)`, `generate-orcia-documentation`, `orcia-pack-builder`, `Tier cognitif`, `Guardrails`, `Anti-Prompt Injection`, `Dry-Run`, `DCP / PII`, `Bloc F`, `AES-256-GCM`, `1024-dim RAG`, `endpoint API`, `demande_source`, `(published)`/`(draft)`, `[STALE_WARNING]`, `human_authored_required`, `Staged`, and raw routes `/settings`, `/workspaces/$wsId/sources`.
- **Currency `$` / `USD` vs `€` & US date inconsistency (`REM-27`)**: `/spaces` displays `0.00 $` and `19-orchestration` displays `0.02 USD / run` while `/finops` uses `€`; `/activity` displays `mm/dd/yyyy` in French.
- **Asymmetric grids & Studio / Assistant / `⌘K` layouts (`REM-28`, `REM-29`, `REM-30`, `REM-31`)**:
  - `/finops` KPIs in `3+1` + 4th tab wrapping to a new line; `/profile` 4 KPIs in 1 column; `/ontology` `3+2` grid.
  - Studio V2 (`09-pack-builder`, `20-process-studio`): `Demander` button overflowing outside the left card and duplicated version (`v1.0.1 v1.0.1`). On `/agents` MCP tab: large blank space on the left.
  - `/assistant`: `+ Nouvelle conversation` looks like plain text; numbered explanatory block at the bottom of the view; `⌘K` displays empty category titles under `Aucun résultat trouvé`.
  - Manual numbered headings (`1. Annuaire...`, `2. Exceptions...`, `1..4`) and double blue border `||` + raw monospace Markdown in `12-epic16`.
- **Red `(!)` badges inside blue buttons & truncations (`REM-32`)**: `DisabledButtonAlertIndicator` renders a red `(!)` circle inside primary blue buttons (`00-stack-smoke`, `07-spaces`, `10-command-palette`, `18-catalog` #5 — WCAG AA contrast failure) and on the active sidebar tab; truncations `@agent-e2e-conformit` and `<select> Plateforme entière...`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `DisabledButtonAlertIndicator.tsx` (`packages/ui/src/components/`): `impactedCount=82` (`25` direct, `35` d=2, `22` d=3, `risk=CRITICAL`, `8` affected modules including `Primitives`, `Components`, `Inbox`, `Catalog`, `Shell`) — cross-cutting impact across all forms with disabled primary buttons.
  - `AssistantThinkingSubWindow.tsx` (`packages/ui/src/primitives/`): `impactedCount=5` (`2` direct, `risk=LOW`, modules `Primitives`, `Inbox`) — single filtering point for UI-side trace events (`REM-26`).
  - `WorkflowStudioHeaderBar.tsx` (`apps/web/src/features/processes/studio/`): `impactedCount=2` (`1` direct `WorkflowFiveBlocksCanvas`, `risk=LOW`).
  - `AgentExecutionTrace.tsx` (`packages/ui/src/components/`): `impactedCount=24` (`4` direct, `risk=CRITICAL`, `6` modules including `Routes`, `Primitives`, `Inbox`, `Studio`, `Catalog`, `Execution`).
  - `FinopsGovernanceDashboardView.tsx` (`packages/ui/src/primitives/finops/`): `impactedCount=16` (`1` direct, `risk=LOW`, modules `Routes`, `Primitives`).
  - Dictionaries `apps/web/src/i18n/locales/*.ts` (`finops_labels.ts`, `workflow_triggers_labels.ts`, `ai_models_hub_labels.ts`, `epic10_labels.ts`, `epic11_labels.ts`) & `packs/*/help/**/*.md`.
- **Refactoring & File Size Opportunities**:
  - Create a shared formatter `formatCurrency(amount, locale, currency = "EUR")` (`Intl.NumberFormat`) and `formatShortDate(iso, locale)` (`Intl.DateTimeFormat`) in `packages/ui` or `apps/web/src/lib/formatters.ts`.
  - Create a centralized helper `formatRfc9457ErrorToBanner(error, locale)` translating RFC 9457 codes (`ERR_*`) into actionable messages for `<OrciaAlertBanner>`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No schema migration required (UX/UI polish, formatting, `i18n` dictionaries, and error handling scope).

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- Verify on the orchestration SSE stream and reflexive trace (`orcia_core/agents/`) that a clean user-facing label accompanies every internal status or is mapped on the UI side without leaking `SYNTHESIS_READY`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Verify that every RFC 9457 code returned by routers (`403`, `404`, `422`, `409`, `503`) has a clear FR/EN entry in the localized error catalog (`Accept-Language`) including an actionable hint for the user (`REM-23`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- **`0` Counters & Modals (`REM-22`)**: hide every badge/counter while `total === 0` (`ProcessesHubPage`, `SpacesFeatureView`, `AgentsAndSkillsManagerView`, `UserProfileOverviewPage`) and move permanent process/workspace creation forms into `<OrciaDialog>` modals triggered by `+ Nouveau processus` / `+ Nouvel espace`.
- **RFC 9457 Errors (`REM-23`)**: connect all `@orcia/api-client` mutations to the `formatRfc9457ErrorToBanner` helper rendering `<OrciaAlertBanner>` (zero silent API failures).
- **Jargon Purge (`REM-26`)**: thoroughly clean `i18n/locales/*.ts`, `packs/*/help/**/*.md`, `WorkflowStudioHeaderBar.tsx`, and extend the state filter in `AssistantThinkingSubWindow.tsx` to translate `SYNTHESIS_READY`, `PENDING`, `TECH_LEAD`, `IMMUTABLE`, `PAUSE_AND_ESCALATE`, `OPT_A_*`/`OPT_B_*`, `OAUTH2_PASSTHROUGH`, etc.; remove raw paths `/settings`, `packs/<domaine>/`, `YAML + Markdown`, `Tier cognitif`, `Guardrails`, `Dry-Run`, `AES-256-GCM`, `1024-dim RAG`.
- **Currency & Dates (`REM-27`)**: unify on `€` (`EUR`) and `Intl.DateTimeFormat(locale)` (`dd/mm/yyyy` in FR) across `/spaces`, `/activity`, `/finops`, and arbitration.
- **Grids & Layouts (`REM-28`, `REM-29`, `REM-30`, `REM-31`)**:
  - `FinopsKpiStrip` & `UserProfileOverviewPage` in `grid-cols-1 sm:grid-cols-2 xl:grid-cols-4`; 4 `/finops` tabs in `flex-nowrap overflow-x-auto`; `/ontology` in `grid-cols-1 md:grid-cols-2`.
  - Studio V2: `min-w-0` + clean wrap on the `Demander` button in `StudioCopilotSidebar`, removal of duplicate `v1.0.1` in `WorkflowStudioHeaderBar.tsx`, full width for `RemoteServiceTestBenchAndMcpExposureView` on `/agents`.
  - `/assistant`: Direction C secondary button style for `+ Nouvelle conversation`, removal of the central explanatory block (moved to the `ⓘ` sheet), hiding empty categories in `CommandPaletteModal` (`⌘K`).
  - Removal of manual numeric prefixes (`/settings?tab=iam`, `/ontology`), removal of double bar `||` and typographic `FormattedMarkdownContent` rendering in `AgentExecutionTrace` (`12-epic16`).
- **`(!)` Contrast & RGAA (`REM-32`)**: remove the red `(!)` badge from inside primary buttons and the active sidebar tab (`DisabledButtonAlertIndicator.tsx` $\rightarrow$ understated helper text beneath the button or tooltip), and widen badge / `<select>` containers with full `title` tooltips.

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a / 1b**: Vitest tests verifying `€` / FR dates, hiding of `0` counters, status translation in `AssistantThinkingSubWindow`, absence of red `(!)` inside `.orcia-ds-btn-primary`, Markdown rendering in `AgentExecutionTrace`, and RFC 9457 banners on `403`/`404`/`422` errors.
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`)**: zero isolated `@orcia/ui` violations.
- **Layer 5 (Playwright E2E)**: non-regression visual verification across `00`, `02`, `06`, `07`, `08`, `09`, `10`, `12-epic16`, `12-finops`, `15-org`, `17-workspace`, `18-catalog`, `19-orchestration`, `20-process-studio`, `21-assistant`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `apps/web/src/lib/formatters.ts` | Creation | Shared formatters `formatCurrency` (`€`/`EUR`), `formatShortDate` (`dd/mm/yyyy` in FR), and `formatShortDateTime` (`REM-27`). |
| `apps/web/src/lib/formatRfc9457ErrorToBanner.ts` | Creation | Structured translation of all `OrciaProblemError` (`ERR_*`) and HTTP `401/403/404/409/422/503` into actionable FR/EN business messages + remediation (`REM-23`). |
| `apps/web/src/components/CreateProcessFormDialog.tsx` | Creation / Refactoring | Extracted `<OrciaDialog testId="create-process-modal">` modal from `SimplifiedProcessBuilderSection.tsx` (`REM-22`). |
| `apps/web/src/components/SimplifiedProcessBuilderSection.tsx`, `ProcessCatalogCardGrid.tsx`, `ProcessesHubPage.tsx` | Modification | Hid `0` counters, added `+ Nouveau processus` button opening `CreateProcessFormDialog`, and added `<OrciaAlertBanner role="alert">` on `/processes` (`REM-22`, `REM-23`). |
| `apps/web/src/features/workspaces/{index,WorkspaceStudioCardsAndDetailView,WorkspaceDnaAndWaiversSection}.tsx` | Modification | `<OrciaDialog testId="create-workspace-modal">` modal (`+ Nouvel espace`), hid `0` counters, `€` amounts, RFC 9457 banners (`REM-22`, `REM-23`, `REM-27`). |
| `apps/web/src/components/{ShellContainer,platformSetupStore,platformSetupGovernanceActions}.tsx/.ts` | Modification | RFC 9457 formatting of `lastSyncError` and `<OrciaAlertBanner role="alert" testId="platform-sync-error-banner">` display in the Shell (`REM-23`). |
| `apps/web/src/features/{catalog,finops,gates,ontology,cockpit,inbox,processes,shared}/*`, `apps/web/src/routes/SettingsPacksSection.tsx`, `activityFormatters.ts`, `ShellFederatedSearchModal.tsx` | Modification | RFC 9457 `<OrciaAlertBanner role="alert">` wiring on all mutations, `€` currency & FR dates, hiding `||` double border, `<FormattedMarkdownContent>`, removal of duplicate `v1.0.1`, and SSE trace humanization (`REM-23`, `REM-26`, `REM-27`, `REM-29`, `REM-30`, `REM-31`). |
| `apps/web/src/i18n/locales/*.ts` & `packs/sdlc/help/{fr,en}/spaces-sources.md` | Modification | Purged technical jargon (`TECH_LEAD`, `[STALE_WARNING]`, `human_authored_required`, `Staged`, `Dry-Run`, `Guardrails`, `Tier cognitif`, etc.) and removed manual numbering (`REM-26`, `REM-31`). |
| `packages/ui/src/{components,primitives,shell,styles}/*` | Modification | Removed red `(!)` badge in `DisabledButtonAlertIndicator` / `FourZoneSidebarRail`, widened badges/`<select>`, `xl:grid-cols-4` / `md:grid-cols-2` / `flex-nowrap` grids, hid `0`s on `/agents` and `/profile`, hid empty `⌘K` groups, added Markdown in `AgentExecutionTraceItems`, and humanized `AssistantThinkingSubWindow` (`REM-22`, `REM-26`, `REM-28`..`REM-32`). |
| `apps/web/src/__tests__/ux-polish-rfc9457-alerts-euro-and-jargon-purge.test.tsx`, `packages/ui/src/__tests__/*`, `apps/web/src/__tests__/*`, `apps/web/e2e/{support/orgAndWorkspace.ts,06-*,14-*,19-*}` | Creation / Realignment | New dedicated suite `ux-polish-rfc9457-alerts-euro-and-jargon-purge.test.tsx` (`5/5` tests), realignment of `4` `@orcia/ui` tests, `9` `@orcia/web` suites, and `4` Playwright E2E files (`toggle-create-workspace-form-btn`, `data-status` + jargon-free FR Gates labels, `Alerte d'obsolescence`, `profile-kpis-empty-state`). |

### 3.2 Quantitative Results, Metrics & Quality
- **TypeScript / Vitest tests (`pnpm turbo run lint typecheck test`)**: **`9/9` green tasks (`303/303` tests passed)**:
  - `@orcia/api-client`: **`2/2` files (`13/13` tests)**
  - `@orcia/ui`: **`26/26` files (`110/110` tests)**
  - `@orcia/web`: **`45/45` files (`180/180` tests)** including `ux-polish-rfc9457-alerts-euro-and-jargon-purge.test.tsx` (`5/5` tests).
  - `@orcia/web` production build (`vite build`): **OK (`✓ built in 6.05s`, 598 modules)** and `tsc --noEmit --strict` on the `4` modified E2E files: **OK (`0` errors)**.
- **Python tests (`timeout --kill-after=5s 300s .venv/bin/pytest tests/unit tests/security tests/evals -q`)**: **`878/878` passed tests (`0` failures, `100 %` green)**.
- **Static quality & Architecture**:
  - `.venv/bin/ruff check .`: **OK (`All checks passed!`)** & `.venv/bin/ruff format --check .`: **OK (`1231 files already formatted`)**.
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: **OK (`Success: no issues found in 511 source files`)**.
  - `.venv/bin/lint-imports`: **OK (`Contracts: 5 kept, 0 broken`)**.
  - `.venv/bin/python scripts/export_openapi.py --check`: **OK (`0-diff`)**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **OK (`total_findings: 0`, `ok: true`)**.
  - `pnpm site:sync && pnpm site:check`: **OK (`184` reports, `28` routes, `133` UI primitives, `65/65` live capabilities, `62/62` functional E2E, `20/20` UJ)**.
  - `.venv/bin/python scripts/check_implementation_docs.py`: **OK (`All 184 Tech Lead report(s) comply with standards and are indexed in README.md`)**.
  - `gitnexus_detect_changes({scope: "all", repo: "/home/romain/Documents/Projects/ORCIA"})`: `changed_count: 88`, `affected_count: 0`, `changed_files: 100`, `risk_level: "low"` (`36,434` nodes / `63,351` edges index).

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a / 1b (Unit & Vitest UI)**:
  - `pnpm turbo run lint typecheck test` (`9/9` tasks, `303/303` green JS/TS tests) including `ux-polish-rfc9457-alerts-euro-and-jargon-purge.test.tsx` (`formatRfc9457ErrorToBanner` on `403`/`404`/`409`/`422`/`503` + `ERR_*`, `<OrciaAlertBanner role="alert">` rendering on `/spaces`, `formatCurrency` `€`, `formatShortDate` `dd/mm/yyyy`, `<OrciaDialog>` modals, `0` hiding, `AssistantThinkingSubWindow` jargon purge, Markdown without `||` in `AgentExecutionTrace`, hiding empty `⌘K` groups, absence of `(!)` in `DisabledButtonAlertIndicator`, `xl:grid-cols-4` grid, Studio V2 version uniqueness) and `zero-dead-buttons-and-silent-catches-audit.test.tsx`.
- **Layer 2 (`HTTP ➔ PG18`)**: No new SQL contract or HTTP route in this purely UX/UI Story; non-regression verified by existing PG18 tests in `tests/unit` (`test_story_3_*`, `4_*`, `5_1_*`, `878/878` green).
- **Layer 3 (Contracts & Architecture)**: `export_openapi.py --check` (`0-diff`), `lint-imports` (`5/5 kept`), `ruff`, `mypy --strict`, `lint_spine.py` (`0 findings`), `tsc --noEmit` on `apps/web/e2e/{support/orgAndWorkspace.ts,06-*,14-*,19-*}` (`0` errors).
- **Layer 4 & Security**: Covered by `tests/unit tests/security tests/evals` (`878/878` green) and anti-leak checks for technical enums/codes (`ERR_*`, `READ_ONLY_OBSERVER`, `[STALE_WARNING]`) in `formatRfc9457ErrorToBanner` and `AssistantThinkingSubWindow`.
- **Layer 5 (Playwright E2E)**: Full realignment of `apps/web/e2e/support/orgAndWorkspace.ts` (`toggle-create-workspace-form-btn`), `06-gates-review-and-anti-rubber-stamping.spec.ts` (`data-status` + jargon-free FR labels), `19-orchestration-whatif-replay-and-gates.spec.ts` (`Alerte d'obsolescence` + `data-status`), and `14-auth-2fa-account-and-profile.spec.ts` (`profile-kpis-empty-state` vs KPIs after F5); full E2E campaign execution in Wave 4 in `Story 22.9`.
