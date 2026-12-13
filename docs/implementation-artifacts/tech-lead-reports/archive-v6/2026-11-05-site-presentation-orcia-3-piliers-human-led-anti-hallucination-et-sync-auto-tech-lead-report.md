# 2026-11-05 — ORCIA Showcase & Living Documentation Website (3 Strictly Separated Pillars, Human-Led, Dual Anti-Hallucination Barrier & Automatic Synchronization)

- **Date** : 2026-11-05
- **Story / Sprint Key** : `2026-11-05-site-presentation-orcia-3-piliers-human-led-anti-hallucination-et-sync-auto` (`Post-Epic 12` / `Cross-Cutting Adjustment & Living Showcase`)
- **Author / Context** : **Sally (`bmad-agent-ux-designer`)** & **Winston (`bmad-agent-architect`)** pair — Creation of the ORCIA showcase and living documentation website embedded directly in the app (`/showcase`, reachable in 1 click from the UI) and paired with a standalone static HTML5/CSS/JS export (`docs/site-catalog/index.html` & `dist/orcia-site/index.html`), structured into 3 strictly separated spaces (Human-Led Macro Vision & Dual Anti-Hallucination Barrier / Functional Guide to the 6 Mechanisms & 9 Screens / Under-the-Hood Architecture & Technical Choices) + a 4th Living Changelog tab synchronized by `infra/scripts/sync_site_catalog.py` (`pnpm site:sync`).
- **Associated Commits** : *(completed in Section 3 after verification)*

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context, Sally & Winston Dialogue & Problem Statement
- **Design Dialogue between Sally (UX Designer) & Winston (System Architect)** :
  - **🎨 Sally (`bmad-agent-ux-designer`)** : *"Previously, to understand why ORCIA exists, how the **Human-Led** principle protects the human author, how the **Deterministic + Probabilistic Dual Barrier** stops the hallucination snowball effect, and what each of the 9 screens does, someone had to read dozens of Markdown files. Worse: mixing business vision intended for decision-makers/users with technical plumbing (`PostgreSQL 18`, `DBOS`, `Starlark`, `pgvector`) on the same page muddies the reading experience. We need to build a clear interactive showcase with **strict editorial separation**: Spaces 1 (`Vision & Human Steering`) and 2 (`Features & Screens`) speak exclusively human and business language (zero database, framework, or internal engine names), while Space 3 (`Architecture & Technical Choices`) opens the hood for architects and engineers to inspect every technical mechanism! And from the `❓ Help` screen or top bar, a 1-click button (`open-orcia-showcase-site-btn`) takes the user straight to `/showcase`."*
  - **🏗️ Winston (`bmad-agent-architect`)** : *"And so this site never goes stale as ORCIA evolves, it must not rely on hand-maintained numbers. We will create the deterministic generator `infra/scripts/sync_site_catalog.py` (`pnpm site:sync` / `pnpm site:check`) which introspects the repository live (`ARCHITECTURE-SPINE.md`, `apps/web/src/routes/*.tsx`, `packages/ui/src/index.ts`, `packages/orcia-pack-*/pyproject.toml`, `infra/migrations/versions/*.py`, and the full table in `docs/implementation-artifacts/tech-lead-reports/README.md`). It generates both the TypeScript manifest `apps/web/src/generated/orciaSiteManifest.ts` consumed by `/showcase` and the 100% standalone single-page HTML5 site `docs/site-catalog/index.html` (as well as `dist/orcia-site/index.html`). On the `@orcia/ui` side, `OrciaProductShowcaseSiteView.tsx` will obey all 4 golden invariants (`design-system-look-and-feel-isolation.test.tsx`): zero external imports, zero hardcoded hex colors outside `tokens.css`, exclusivity of `--color-human-led-violet` preserved for `HumanLedAnchorCard.tsx`, and complete anti-LastPass attributes on the filter input."*

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)** :
  - `resolveModuleFromPathname` (`apps/web/src/components/shellPresets.ts`) : risk `LOW`, called by `ShellContainer.tsx` and `i18n-and-shell.test.tsx`. Adding the `/showcase` $\rightarrow$ `"ontology"` resolution (and `"help"` in `resolveEightMenuKeyFromModule`) ensures the 4-zone shell highlights the `❓ Help` entry when visiting `/showcase`.
  - `createOrciaRouter` (`apps/web/src/router.tsx`) : risk `LOW` (`impactedCount: 2`, called by `OrciaSpaApp` in `main.tsx` and Vitest integration tests). Registering `showcaseRoute` (`/showcase`) extends the route tree without affecting existing routes.
  - `OntologyFeaturePanel` (`apps/web/src/features/ontology/index.tsx`) : risk `LOW`, mounted by `ModuleWorkspaceView` when `moduleKey === "ontology"` (`/help` and `/ontology`). We add a 1-click access banner (`data-testid="open-orcia-showcase-site-btn"`) to `/showcase`, also reachable from `FourZoneDirectionCShell.tsx` / `ShellContainer.tsx`.
- **Size Control & `@orcia/ui` Invariants** :
  - `apps/web/src/__tests__/i18n-and-shell.test.tsx` exceeds `1,400` lines: to avoid bloating that file further, we create a dedicated suite `apps/web/src/__tests__/orcia-showcase-site.test.tsx` in Vitest and `tests/unit/test_site_catalog_sync.py` in Pytest, while keeping a wiring test in `i18n-and-shell.test.tsx`.
  - Critical attention to Invariant 2 of `design-system-look-and-feel-isolation.test.tsx`:
    1. No hex code (`#[0-9a-fA-F]{3,8}`) may appear in any `.ts` or `.tsx` file under `packages/ui/src` or `apps/web/src` (including `orciaSiteManifest.ts` and descriptive copy: write "Violet visual identity" without hex literals in `.ts`/`.tsx`).
    2. The substring `--color-human-led-violet` is strictly reserved for `HumanLedAnchorCard.tsx`: `OrciaProductShowcaseSiteView.tsx` will use `--color-human-led-bg` and `--color-primary-dark` / `--color-action-primary` for its callout boxes.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- No new Alembic migration required: the showcase site and its manifest are statically generated via deterministic introspection of existing migrations (`0001` to `0027`) and repository artifacts.

### 2.2 Generator & Static Exporter (`infra/scripts/sync_site_catalog.py` & `package.json`)
- Created `infra/scripts/sync_site_catalog.py` runnable via `.venv/bin/python infra/scripts/sync_site_catalog.py` (`pnpm site:sync`) and `.venv/bin/python infra/scripts/sync_site_catalog.py --check` (`pnpm site:check`):
  - Deterministically introspects:
    1. `ARCHITECTURE-SPINE.md` (`## Stack` table + `### AD-*` decisions),
    2. `apps/web/src/routes/*.tsx` and `apps/web/src/router.tsx` (declared routes),
    3. `packages/ui/src/index.ts` (components exported by `@orcia/ui`),
    4. `packages/orcia-pack-*/pyproject.toml` (installed Business Packs),
    5. `infra/migrations/versions/*.py` (versioned Alembic migrations),
    6. `docs/implementation-artifacts/tech-lead-reports/README.md` (full parsing of the Markdown table of Tech Lead Reports: date, story/phase, file, domain, summary).
  - Generates:
    1. `apps/web/src/generated/orciaSiteManifest.ts` (zero `#...` hex literals to satisfy Design System isolation Invariant 2),
    2. `docs/site-catalog/index.html` (tracked in Git) and `dist/orcia-site/index.html`: 100% standalone single-page HTML5/CSS/JS site including Direction C CSS variables, interactive tab switcher (Spaces 1, 2, 3, 4), instant search, and Light/Dark toggle.
- Updated `package.json` (`site:sync`, `site:check`), `GEMINI.md`, and `CLAUDE.md`.

### 2.3 `@orcia/ui` Design System (`packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx`)
- Created pure primitive `OrciaProductShowcaseSiteView` exported in `packages/ui/src/index.ts`:
  - **4 strictly separated tabs**:
    - `data-testid="showcase-tab-macro"` $\rightarrow$ `data-testid="showcase-pillar-macro"` (*1. Vision & Human Steering*): Why ORCIA, Human-Led Founding Principle (Human Anchors, 4-Block Anti-Rubber-Stamping, Systematic Human Arbitration, No Wild Edits), Dual Anti-Hallucination & Anti-Error-Propagation Barrier (Snowball effect, Barrier #1 100% Deterministic / $0, Barrier #2 Cross-Family 5-Angle Probabilistic, Barrier #3 Upstream Challenge & Targeted Replay), Governance by Real Organization & Business Packs. **Zero internal implementation terms**.
    - `data-testid="showcase-tab-features"` $\rightarrow$ `data-testid="showcase-pillar-features"` (*2. Features & Screens*): Part A (the 6 Concrete Mechanisms for Human Steering and Reliability) + Part B (the 9 ORCIA Menu Screens explained one by one with direct access button `onNavigateToRoute`). **Zero SQL/Python/React implementation terms**.
    - `data-testid="showcase-tab-architecture"` $\rightarrow$ `data-testid="showcase-pillar-architecture"` (*3. Architecture & Technical Choices — Under the Hood*): 3.1 Hybrid Modular Monolith (`TypeScript` / `Python 3.12+`, `orcia-kernel`, `orcia-core`, `apps/api`, `apps/worker`, `lint-imports`), 3.2 Technical Implementation of Human-Led Guarantees (`SHA-256`, `human_anchor_signatures`, `AdaptiveHumanGateService`, `chunk_approvals`, Redis `SET lock:step:<id> NX EX 900`, `ExternalEditRebaser`), 3.3 Deterministic Mechanisms (`WorkflowYamlValidator`, `SubprocessTier1SandboxAdapter`, `Wasmtime`, `StarlarkMechanismSandbox` $O(n)$, `BimodalSandboxAdapter`, `AssistantCitationAndV5GuardService`), 3.4 Governed Probabilistic Mechanisms (`AgenticGateService`, `CognitiveRouterService`, `PostgreSQL 18`, `pgvector` `halfvec(1024)`, `ts_rank_cd`, `RRF (k=60)`, `DBOS Transact`, `blackboard_snapshots`, `UpstreamChallengeAndReplayService`), 3.5 Security, Cryptography & Design System (`OIDC PKCE`, `Argon2id`, `EnvelopeVaultSecretProvider`, `PiiReversibleScrubber`, `@orcia/ui` `tokens.css`, `@orcia/api-client` OpenAPI 3.1 `0-diff`).
    - `data-testid="showcase-tab-changelog"` $\rightarrow$ `data-testid="showcase-pillar-changelog"` (*4. 🔄 Evolution History & Live Statistics*): live repository counters, `ARCHITECTURE-SPINE.md` stack components, search filter (with full anti-LastPass attributes), and full chronology of Tech Lead Reports.

### 2.4 `/showcase` Route, 1-Click Access & Tests (`apps/web/src/routes/showcase.tsx`, `router.tsx`, `OntologyFeaturePanel.tsx`)
- Created `apps/web/src/routes/showcase.tsx` wiring `OrciaProductShowcaseSiteView` with `ORCIA_SITE_MANIFEST` (`apps/web/src/generated/orciaSiteManifest.ts`) and `useShellNavigation()`.
- Registered `/showcase` in `apps/web/src/router.tsx` and `apps/web/src/components/shellPresets.ts`.
- Added 1-click access button `data-testid="open-orcia-showcase-site-btn"` in `apps/web/src/features/ontology/index.tsx` (`❓ Help` screen) and in the top bar of `FourZoneDirectionCShell.tsx`.
- Created test suites `apps/web/src/__tests__/orcia-showcase-site.test.tsx` and `tests/unit/test_site_catalog_sync.py`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created or Modified Files

| File | Type | Role & Rationale |
| :--- | :--- | :--- |
| `infra/scripts/sync_site_catalog.py` | Created (`841` lines) | Zero-external-dependency deterministic generator (`pnpm site:sync` / `pnpm site:check`): introspects `ARCHITECTURE-SPINE.md`, `apps/web/src/routes/*.tsx`, `packages/ui/src/index.ts`, `packages/orcia-pack-*/pyproject.toml`, `infra/migrations/versions/*.py`, and `docs/implementation-artifacts/tech-lead-reports/README.md`, then generates `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, and `dist/orcia-site/index.html`. |
| `packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx` | Created (`1,384` lines) | Pure `@orcia/ui` primitive (Direction C) implementing the 4 strictly separated spaces (`showcase-pillar-macro`, `showcase-pillar-features`, `showcase-pillar-architecture`, `showcase-pillar-changelog`), compliant with the 4 golden invariants (`design-system-look-and-feel-isolation.test.tsx`). |
| `packages/ui/src/index.ts` | Modified | Public export of `OrciaProductShowcaseSiteView` and types `OrciaShowcaseManifestData`, `OrciaProductShowcaseSiteViewProps`, `OrciaShowcasePillarKey`. |
| `apps/web/src/generated/orciaSiteManifest.ts` | Created (generated) | TypeScript manifest generated by `pnpm site:sync` (`20` active routes, `66` `@orcia/ui` primitives, `2` business packs, `27` Alembic migrations, `21` AD decisions, `40` stack components, `71` Tech Lead reports). |
| `docs/site-catalog/index.html` & `dist/orcia-site/index.html` | Created (generated) | 100% standalone single-page HTML5/CSS/JS website (viewable via `file://` without a server) featuring Light/Dark toggle, tabbed navigation across the 4 spaces, and instant search over the evolution history. |
| `apps/web/src/routes/showcase.tsx` | Created (`63` lines) | TanStack Router `/showcase` route connecting `OrciaProductShowcaseSiteView` to `ORCIA_SITE_MANIFEST`, `useShellNavigation()`, and `useOrciaI18n()`. |
| `apps/web/src/router.tsx` & `apps/web/src/components/shellPresets.ts` | Modified | Registered `/showcase` in TanStack Router tree and resolved `/showcase` to the `"ontology"` (`❓ Help`) module. |
| `apps/web/src/features/ontology/index.tsx` & `apps/web/src/components/ShellContainer.tsx` | Modified | Added 1-click access button `data-testid="open-orcia-showcase-site-btn"` on the `❓ Help` (`/help`) screen and in the Direction C shell sidebar. |
| `apps/web/tsconfig.json` & `apps/web/vitest.config.ts` | Modified | Direct resolution to `../../packages/ui/src/index.ts` and `../../packages/api-client/src/index.ts` to guarantee compilation and tests in isolated worktrees. |
| `package.json`, `GEMINI.md` & `CLAUDE.md` | Modified | Added `pnpm site:sync` and `pnpm site:check` scripts and documented the mandatory auto-refresh rule in permanent project rules. |
| `apps/web/src/__tests__/orcia-showcase-site.test.tsx` | Created (`164` lines) | Dedicated Vitest suite validating 1-click `/help` $\rightarrow$ `/showcase` navigation, strict editorial separation between Spaces 1/2 (zero implementation terms) and Space 3 (all technical mechanisms), and search in Space 4. |
| `tests/unit/test_site_catalog_sync.py` | Created (`95` lines) | Dedicated Pytest suite validating deterministic introspection of `sync_site_catalog.py`, `--check` mode (`exit 0`), and structural parity + editorial separation of `docs/site-catalog/index.html`. |

### 3.2 Quality Gate Validation (`AD-17` & `@orcia/ui` Invariants)

1. **Site Synchronization & Parity (`pnpm site:sync` & `pnpm site:check`)** :
   - `.venv/bin/python infra/scripts/sync_site_catalog.py` & `.venv/bin/python infra/scripts/sync_site_catalog.py --check` $\rightarrow$ **`[site:check OK] Manifest (71 reports, 20 routes, 66 UI primitives) is in sync`** (`exit 0`).
2. **Python Unit Tests & Static Quality (`pytest`, `ruff`, `mypy`, `lint-imports`, `lint_spine.py`)** :
   - `.venv/bin/pytest tests/unit/test_site_catalog_sync.py -q` $\rightarrow$ **`3 passed`**.
   - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .` $\rightarrow$ **`All checks passed! 524 files already formatted`**.
   - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker` $\rightarrow$ **`Success: no issues found in 209 source files`**.
   - `.venv/bin/lint-imports` $\rightarrow$ **`5 kept, 0 broken`**.
   - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` $\rightarrow$ **`"ok": true, "total_findings": 0`**.
3. **TypeScript / Vitest Suite & Design System Isolation (`pnpm turbo run lint typecheck test --force`)** :
   - `9/9 tasks successful` (`@orcia/ui`, `@orcia/api-client`, `@orcia/web`).
   - `Test Files: 3 passed (3)` / `Tests: 28 passed (28)` including:
     - `design-system-look-and-feel-isolation.test.tsx` (`4/4` golden invariants validated),
     - `orcia-showcase-site.test.tsx` (`2/2` editorial separation and `/showcase` navigation tests validated),
     - `i18n-and-shell.test.tsx` (`22/22` shell integration and `F5` survival tests validated).
