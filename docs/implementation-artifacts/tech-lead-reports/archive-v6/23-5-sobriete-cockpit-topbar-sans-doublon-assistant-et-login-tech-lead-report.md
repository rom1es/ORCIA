# Story 23.5 — Cockpit Sobriety (`<= 3` Blocks), Duplicate/Truncation-Free `TopHeaderBar`, `/assistant` & `/login` Streamlining and `#10` Captures

- **Date**: 2026-11-19 (closed 2026-11-20)
- **Story / Sprint Key**: `23-5-sobriete-cockpit-topbar-sans-doublon-assistant-et-login` (`Epic 23` — Wave 1 `P1`–`P3`)
- **Capability(ies)**: `CAP-001`, `CAP-023`, `CAP-041`, `CAP-062`, `CAP-070`, `CAP-072`, `CAP-073`, `CAP-190` — classification: `feature` + `ux` (`REM23-09`, `REM23-10`, `REM23-11`, `REM23-12` / `ARCH23-06`..`ARCH23-09`, `P1-UX-3`, `P2-UX-8`..`P2-UX-11`, `P3-UX-12`)
- **Author / Context**: `22.10-impl` (pre-implementation) $\rightarrow$ `23.5-impl` / `23.5-test` / `23.5-validate` (`APPROVED` Round 2). Aligns Direction C visual hierarchy: reduces `/cockpit` to `<= 3` visual blocks, removes the duplicate workspace selector in `TopHeaderBar` (cause of truncations at `1440px`), places the `ORCIA` logo in Zone 1 (`DESIGN.md` §2.1), secures multi-tenant federated search + Speed 2 cache, streamlines `/assistant` and `/login`, and guarantees milestone captures on `/login`, `HumanLedAnchorCard` (`#6D28D9`), and `ArbitrationTieBreakCard` (`#D97706`).
- **Associated Commits**: `feat/epic-23-remediation-pg18-sse-direction-c` (atomic Story 23.5 commit — `done`, validated `APPROVED` by `23.5-validate`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **E2E Evidence & Visual Findings (`notes-audit-sally-ux.md`, `notes-audit-winston-architecture.md`)**:
  1. **Cockpit Overload (`REM23-09` / `P1-UX-3`, `ARCH23-06`)**:
     - On [`#5` (`01-day0-boot`)](../e2e-campaign-epic-22/screenshots/01-day0-boot-and-f5-persistence/desktop-cockpit--le-premier-administrateur-cree-survit-a-un-f5-sans-localstorage-rehydratation-postgresql--passed.png) and [`#10` (`03-human-led`)](../e2e-campaign-epic-22/screenshots/03-human-led-anchor-and-arbitration/desktop-cockpit--signature-de-l-ancrage-violet-30-car-rejet-agent-422-arbitrage-motive-et-survie-au-f5--passed.png), `/cockpit` stacks `6` to `7` cards (`1303px`–`1362px` height > `900px`) across `cockpit/index.tsx#L186-L293`, `StreamlinedCockpitView.tsx#L150-L258`, `CockpitRunsSection.tsx#L41-L235`, and `CockpitHumanLedGovernanceSection.tsx#L233-L383` (mounted empty below the fold, anonymous quick-launch form at the very bottom in `#10`, redundant links to `Mon Assistant`).
  2. **`TopHeaderBar` Duplicate, `1440px` Truncations, Zone 1 Logo, Loader & `/login` (`REM23-10` / `P2-UX-9`, `P2-UX-10`, `ARCH23-07`)**:
     - In [`FourZoneTopHeaderSection.tsx#L85-L153`](../../../packages/ui/src/primitives/FourZoneTopHeaderSection.tsx#L85-L153), the `topbar-fixed-workspace-selector` button (`max-w-[240px]`, `L128-L153`) duplicates the Dual Selector in `Zone 1` (`FourZoneSidebarRail.tsx#L112-L173`), causing the truncations `Espace : Plateforme Globale O...` and `Rechercher dans cet Espace ou partout (... ⌘K` on `#5`, `#8`, `#9`, `#10`.
     - The `ORCIA` logo resides in Zone 2 (`L85`) instead of the top of Zone 1 (`DESIGN.md` §2.1); `buildShellBreadcrumbItems` (`shellPresets.ts#L178-L200`) omits the `Équipe / Direction` unit; the loading screen [`#1`](../e2e-campaign-epic-22/screenshots/00-stack-smoke/desktop-cockpit--l-api-fastapi-repond-via-le-proxy-vite-navigateur-vite-fastapi--passed.png) (`ShellHydratingLoaderView`, `ShellContainer.tsx#L180-L182`) only displays plain text; and the `/login` screen ([`#11` cascade](../e2e-campaign-epic-22/screenshots/04-multi-actor-claim-sse/desktop-cockpit--a-prend-en-charge-une-tache-b-est-refuse-409-et-un-nouveau-flux-sse-rejoue-l-evenement-5--failed.png)) lacks the ORCIA logo and a show/hide password eye button.
  3. **`/assistant` Streamlining & Jargon (`REM23-11` / `P2-UX-8`, `P2-UX-11`, `ARCH23-08`)**:
     - On [`#8`](../e2e-campaign-epic-22/screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-dossier-cree-dans-un-espace-est-rehydrate-depuis-l-api-apres-un-vrai-f5-cache-navigat--passed.png) and [`#9`](../e2e-campaign-epic-22/screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-dossier-survit-au-redemarrage-de-l-api-persistance-postgresql--passed.png), `ModuleWorkspaceView.tsx#L60-L101` already excludes `cockpit`, `catalog`, and `finops` from its header card, but **not** `inbox` (`/assistant`); `SavedConversationsAndThreadView.tsx#L44-L100` displays `(0)` counters and mixes `orcia-ds-btn` with raw Tailwind classes; `fr.ts` exposes `embedding` (`Modèle d'embedding sémantique requis`) and `Assistant ORCIA (Processus standard)`; and the send button `➤` has low contrast.
  4. **Intermediate Visual Proofs `03-human-led-anchor-and-arbitration.spec.ts` (`REM23-12` / `P3-UX-12`, `ARCH23-09`)**:
     - Test `#10` ([`final PNG`](../e2e-campaign-epic-22/screenshots/03-human-led-anchor-and-arbitration/desktop-cockpit--signature-de-l-ancrage-violet-30-car-rejet-agent-422-arbitrage-motive-et-survie-au-f5--passed.png)) navigates back to `/cockpit` before the `afterEach` capture, hiding `HumanLedAnchorCard` (`#6D28D9`) and `ArbitrationTieBreakCard` (`#D97706`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `FourZoneTopHeaderSection` (`packages/ui/src/primitives/FourZoneTopHeaderSection.tsx:L32-L291`): `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`.
  - `ModuleWorkspaceView` (`apps/web/src/components/ModuleWorkspaceView.tsx:L23-L120`): `impactedCount: 150`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 108`, `d=2: 35`, `d=3: 7`, `processes_affected: 143`, `modules_affected: 20` *(GitNexus index note: the context node uid showed `2 commitsBehind` drift; file directly inspected across `L1-L120`)*.
  - `CockpitFeaturePanel` (`apps/web/src/features/cockpit/index.tsx`): `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`.
  - `CockpitHumanLedGovernanceSection` (`apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx:L1-L383`): node affected by index drift; verified by direct read (`L230-L383`).
- **File Size & Splitting (`> 300–400` L)**:
  - `apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx` is **`383` lines**: when integrating it into the strict 3 blocks of `/cockpit` / Focus View, separate sub-views (`HumanLedAnchorBlock` / `ArbitrationBlock`) to stay below `< 300` L.
  - Extract a shared password field component with eye toggle in `packages/ui` to avoid duplication between `FirstBootAdminSetupModal` (`Story 23.4`) and `BiModeLoginView` (`Story 23.5`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No PostgreSQL 18 migration required in Story 23.5.

### 2.2 Hexagonal Core Domain (`packages/orcia-core/`)
- Verify that no system catalog or seed label re-injects `"embedding"` or `"Processus standard"` as visible UI technical jargon; adjust `i18n` translations and UI presentations.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No OpenAPI breaking changes: all existing routes remain unchanged (`0-diff` OpenAPI).

### 2.4 UI & Experience (`apps/web/`, `packages/ui/`)
1. **Cockpit Strict `<= 3` Visual Blocks (`cockpit/index.tsx`, `StreamlinedCockpitView.tsx`, `CockpitRunsSection.tsx`, `CockpitHumanLedGovernanceSection.tsx`)**:
   - Block 1: **`Accostage X/6`** (hidden at `6/6` or collapsible).
   - Block 2: **Human decisions queue** (calm banner when `0` decisions; targeted display of `HumanLedAnchorCard` / `ArbitrationTieBreakCard` **only** when an active run or decision requires it, or upon opening a run — while preserving the mount points expected by `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts#L41-L42` whenever a workspace is active).
   - Block 3: **Consolidated launch & quick access** with a clear title (`ⓘ`), merging the assistant / process / workspace access bar without duplicating multiple buttons to `Mon Assistant` or leaving an anonymous form at the very bottom.
2. **`TopHeaderBar`, Zone 1 Logo, Breadcrumb, Loader & `/login` (`FourZoneTopHeaderSection.tsx`, `FourZoneSidebarRail.tsx`, `shellPresets.ts`, `ShellAuthFallbackView.tsx`, `BiModeLoginView.tsx`)**:
   - Remove `topbar-fixed-workspace-selector` (`L128-L153`) on Desktop `>= 768px` (the Dual Selector in Zone 1 is authoritative; keep compact access only on mobile `< 768px` if needed).
   - Move the clickable `ORCIA` brand/logo to the top of `Zone 1` (`FourZoneSidebarRail.tsx`, `DESIGN.md` §2.1).
   - Enrich `buildShellBreadcrumbItems` (`shellPresets.ts#L178-L200`) with the active team / department (`ORCIA > [Team] > Module`).
   - Shorten the search placeholder to `Rechercher… (⌘K)`, widen the role block at the bottom of the sidebar to prevent truncation, enhance `ShellHydratingLoaderView` (`ShellAuthFallbackView.tsx`) with a logo + discrete spinner, and add the `ORCIA` logo + password eye toggle button on `BiModeLoginView.tsx` (`/login`).
3. **`/assistant` Streamlining & Microcopy (`ModuleWorkspaceView.tsx`, `SavedConversationsAndThreadView.tsx`, `AssistantSpeedSelectorAndStreamView.tsx`, `fr.ts`)**:
   - Exclude `"inbox"` in `ModuleWorkspaceView.tsx#L60-L62` (housing `ⓘ` directly inside `AssistantTopToolbar`).
   - Hide `(0)` counters when empty in `SavedConversationsAndThreadView.tsx` — **E2E note**: update the 4 `/^Dossiers \(\d+\)$/` selectors in `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts#L66,L81,L95,L105` to target the stable `data-testid` or `/^Dossiers/` (with optional count).
   - Standardize all assistant toolbar buttons on `orcia-ds-btn`, boost contrast of the send button `➤` (`>= 4.5:1` WCAG AA), and replace `"embedding"` with `"indexation sémantique"` as well as `"Processus standard"` with a clear business label in `fr.ts`.
4. **Intermediate `#10` Proofs (`apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts`)**:
   - Attach two `testInfo.attach(...)` screenshots (violet anchor `#6D28D9` `HumanLedAnchorCard` and arbitration `#D97706` `ArbitrationTieBreakCard`) during the scenario flow without extending the `< 35 s` time budget.

### 2.5 Impact Analysis on the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1b (`Vitest`)**: update and add assertions in `packages/ui/src/__tests__/` and `apps/web/src/__tests__/` (`cockpit <= 3 blocks`, absence of `topbar-fixed-workspace-selector` at `1440px`, `/login` eye button, `ModuleWorkspaceView` header exclusion on `inbox`, zero `(0)`, zero `"embedding"` in `fr.ts`).
- **Layer 5 (Playwright E2E)**: `02-assistant-streaming-and-folders.spec.ts`, `03-human-led-anchor-and-arbitration.spec.ts` (with attached `HumanLedAnchorCard` + `ArbitrationTieBreakCard` captures), `10-command-palette-search.spec.ts`, `11-screens-smoke-without-server-errors.spec.ts`, and `shell.spec.ts` green on Desktop + Mobile.

---

## 3. Summary of Changes & Results (Post-Implementation)

> **Status**: `done` — Validated **`APPROVED`** (Round 2) by `23.5-validate` (code, multi-tenant security / Speed 2 cache, and `10` regenerated Desktop PNG captures including the `3` milestones `/login`, `#6D28D9`, and `#D97706`). Minor non-blocking technical debt recorded under `ACTION_ITEM-23.5` (`P3`) in `docs/implementation-artifacts/sprint-status.yaml`.

### 3.1 Developed & Modified Files (Round 1 + Round 2)
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_federated_search.py`, `two_speed_search.py`, `__init__.py` | Creation / Modification | Multi-source federated PG18 SQL loader (`catalog_items`, `workflow_definitions_v2`, `declarative_pack_bundles`, `workspaces`, `assistant_folders`) with multi-tenant filtering (`user_id`, `user_role`, `primary_org_unit_id`), anonymous fail-closed mode, and Speed 2 cache (`_speed2_cache`) isolation by `user_id`/`user_role`. |
| `apps/api/src/orcia_api/routers/portal_and_help.py` | Modification | Propagated `user.id`, `user.platform_role`, and `user.primary_org_unit_id` to `load_federated_search_candidates_pg18` and `TwoSpeedFederatedSearchService.execute_search` (`0-diff` OpenAPI). |
| `packages/ui/src/primitives/{CockpitOrientationCards,CockpitDecisionsCard}.tsx` & `StreamlinedCockpitView.tsx` | Creation / Refactoring | Modular split of the Cockpit into `<= 3` strict visual blocks (`Accostage`, `Décisions`, `Accès rapides`). |
| `packages/ui/src/primitives/{FourZoneSidebarRail,FourZoneTopHeaderSection,FourZoneDirectionCShell,SidebarAccountPopover,BiModeLoginView,UserProfileOverviewPage}.tsx` | Modification | `ORCIA` logo (`sidebar-brand-logo`) at top of Zone 1, Desktop hiding of `topbar-fixed-workspace-selector` when sidebar is open (`isMobile \|\| railCollapsed`), `login-brand-header` + `OrciaPasswordInput` (`maskMode="password"`, eye button) on `/login`, and `profile-kpis-loading` state on `/profile`. |
| `apps/web/src/features/cockpit/{useCockpitGovernanceController.ts,index.tsx,CockpitHumanLedGovernanceSection.tsx,CockpitRunsSection.tsx}` | Creation / Refactoring | Extracted `useCockpitGovernanceController` and conditional mounting of `cockpit-human-led-governance-section` (hidden at `0` runs, displayed as soon as a run/governance state exists). |
| `apps/web/src/components/{ModuleWorkspaceView,ShellContainer,ShellContainerModals,ShellAuthFallbackView,ShellContextualHelpColumn,ShellFederatedSearchModal}.tsx`, `shellPresets.ts`, `agentsAndSkillsBridgeStore.ts` | Modification | Header exclusion on `"inbox"`, full breadcrumb `ORCIA > [Équipe] > Module` (`buildShellBreadcrumbItems`), preventing Day 0 modal from opening on `/showcase`, enriched `ShellHydratingLoaderView` loader, and `orcia:assistant-prefill` bridge. |
| `apps/web/src/features/inbox/{InboxDisabledBanner.tsx,inboxCitationHelpers.ts,index.tsx,InboxAuxiliaryPanels.tsx,SavedConversationsAndThreadView.tsx,useInboxPanelController.ts}` | Creation / Modification | Hid `(0)` counters, `orcia:assistant-prefill` pre-filling, `citationCardPreview` pass-through, hid redundant `@draft`, standardized `orcia-ds-btn` buttons, and WCAG AA contrast on send button. |
| `apps/web/src/i18n/locales/{assistant_labels,inbox_and_cockpit_labels,shell_and_search_labels}.ts` & `docs/help/{fr,en}/{assistant,showcase}.md` | Modification | Replaced `"embedding"` / `"Processus standard"`, short placeholder `Rechercher… (⌘K)`, and updated FR/EN help sheets. |
| `tests/integration/api/test_story_23_5_federated_search_postgres18.py`, `tests/unit/test_story_23_5_search_coverage.py` | Creation | `testcontainers` `pgvector/pgvector:pg18` tests on real `create_app()` without `dependency_overrides` (5 PG18 tables, Speed 1/Speed 2, negative multi-user isolation test `PRIVATE` / `PRIVATE_USER` / `_speed2_cache`) and unit coverage of visibility branches. |
| `packages/ui/src/__tests__/{story-23-5-sobriety-and-login-brand,four-zone-shell-and-cockpit}.test.tsx` & `apps/web/src/__tests__/{story-23-5-sobriety-and-citations-wiring,direction-c-shell-mobile-companion-and-dynamic-help,i18n-and-shell,orchestration-rewind-modal-and-gates-view,story-19-6-*,story-20-1-*,story-22-3-*}.test.tsx` | Creation / Modification | Full Vitest coverage (`BiModeLoginView`, `FourZoneSidebarRail`, `FourZoneTopHeaderSection`, `CockpitFeaturePanel`, `ModuleWorkspaceView`, `orcia:assistant-prefill`, breadcrumb `ORCIA > [Équipe] > Module`, `story-20-1` non-regression). |
| `apps/web/e2e/{02-assistant-streaming-and-folders,03-human-led-anchor-and-arbitration,11-screens-smoke-without-server-errors,14-auth-2fa-account-and-profile}.spec.ts`, `apps/web/e2e/support/e2eCaptureFixture.ts` | Modification | Support for `captureMilestoneScreenshot` and milestone captures `/login` (`milestone-login-screen-and-password-eye.png`), violet anchor `#6D28D9` (`milestone-human-led-anchor-violet.png`), and amber arbitration `#D97706` (`milestone-arbitration-tiebreak-amber.png`), profile KPI sync, and folder selectors. |

### 3.2 Metrics, Quantitative Results & Quality
- **Python Unit Tests (Layer 1)**: `.venv/bin/pytest tests/unit/ -q` $\rightarrow$ **`794 passed`** (`100 %`, exit 0).
- **Federated Search Coverage & Real PG18 Integration (`test_story_23_5_federated_search_postgres18.py`, `test_contextual_help_and_accostage_postgres18.py` + RAG unit tests)**: **`14 passed`** on real `create_app()` Composition Root (`pgvector/pgvector:pg18`, without `dependency_overrides`, including multi-user isolation):
  - `packages/orcia-core/src/orcia_core/rag/_internal/sql_federated_search.py`: **`100 %`** (`14 stmts, 0 miss, 6 branches, 0 brpart`).
  - `packages/orcia-core/src/orcia_core/rag/two_speed_search.py`: **`100 %`** (`59 stmts, 0 miss`).
  - `apps/api/src/orcia_api/routers/portal_and_help.py`: **`98 %`** (`55 stmts, 0 miss, 6 branches, 1 brpart: 104->113`).
- **JS/TS Turbo (Lint + Typecheck + Vitest)**: `pnpm turbo run lint typecheck test --force --concurrency=2` $\rightarrow$ **`9/9` tasks passed** (`@orcia/api-client` **`20 passed`**, `@orcia/ui` **`124 passed`**, `@orcia/web` **`210 passed`**).
- **Static, Architecture & Catalog Gates**:
  - `.venv/bin/ruff check` (`All checks passed!`) & `.venv/bin/ruff format --check` (`853 files already formatted`).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker` (`Success: no issues found in 552 source files`).
  - `.venv/bin/lint-imports` (`Contracts: 5 kept, 0 broken.` — `598` files, `4295` dependencies).
  - `.venv/bin/python scripts/export_openapi.py --check` (`0-diff`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py` (`0` findings).
  - `pnpm site:sync && pnpm site:check` & `scripts/check_implementation_docs.py` green (`docs/product/capabilities.yaml` kept intact until `Story 23.7`).

### 3.3 Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Desktop Canary Chain (`--project=desktop-cockpit --retries=0 --timeout=35000`, without `ORCIA_E2E_SEED_FIXTURES`)** across the `10` Story 23.5 specs (`00`, `01`, `02`, `03`, `09`, `10`, `11`, `14`, `21`, `shell`): **`24 passed, 0 failed, 0 skipped`** (`4.8m`), with `26` verified PNGs including the `3` milestones `/login` (`milestone-login-screen-and-password-eye.png`), `#6D28D9` (`milestone-human-led-anchor-violet.png`), and `#D97706` (`milestone-arbitration-tiebreak-amber.png`).
- **`23.5-validate` Review (Round 2)**: verdict **`APPROVED`** (code, multi-tenant security / Speed 2 cache, and visual inspection of the `10` regenerated Desktop PNGs).
- **GitNexus Synchronization**: `npx gitnexus analyze` run after atomic commit on `feat/epic-23-remediation-pg18-sse-direction-c`.
