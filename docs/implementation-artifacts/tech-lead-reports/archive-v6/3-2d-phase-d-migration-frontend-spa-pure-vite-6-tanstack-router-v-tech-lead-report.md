# Tech Lead Report — Analysis & Implementation: `3-2d-phase-d-migration-frontend-spa-pure-vite-6-tanstack-router-v`

- **Story Key**: `3-2d-phase-d-migration-frontend-spa-pure-vite-6-tanstack-router-v`
- **US / Change Title**: Phase D — Pure SPA Frontend Migration `Vite 6 + TanStack Router v1`, `TanStack Query v5` / `Tailwind v4` / `@xyflow/react v12` / `openapi-fetch` Integration & Feature-Based Splitting `features/<domain>/`
- **Epic**: Epic 3: Cockpit Orchestration, Human Anchors, Gate Governance & Unified Notification Inbox (`ARCH-P8`, `M11`, `C7`)
- **Date**: `2026-10-28`
- **Author**: `Antigravity (Tech Lead / Senior Dev Agent)`
- **Status**: `DONE`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business Context & Problem Statement
Within the ORCIA hybrid architecture (`AD-1`, `AD-15`, `AD-19`, `P8`, `M11`, `OQ-02`, `C7`), the web UI (`apps/web`) is an authenticated B2B cockpit that communicates exclusively with the Python `FastAPI` REST API (`OpenAPI 3.1`) and `Server-Sent Events (SSE)`. The legacy Next.js App Router introduced an unnecessary Node.js/RSC server in production, SSE buffering risks, hydration friction on `@xyflow/react`, and no feature-based modular split (`src/features/<domain>/`).

### 1.2 Architectural & GitNexus Impact Analysis
- **Impacted symbols and flows (`gitnexus_context`, `gitnexus_impact`)**:
  - `ShellContainer` (`apps/web/src/components/ShellContainer.tsx`): risk `LOW` (`1` caller `RootLayout`), depended on `next/navigation` (`usePathname`, `useRouter`).
  - `ModuleWorkspaceView` (`apps/web/src/components/ModuleWorkspaceView.tsx`): risk `CRITICAL` (`9` route callers in `apps/web/src/app/*/page.tsx`).
- **Compliance with Architecture Decisions (`ARCHITECTURE-SPINE.md`)**:
  - `AD-1`: Pure SPA `Vite 6 + TanStack Router v1` (`createRootRouteWithContext<{ queryClient: QueryClient }>()`, typed `validateSearch`, declarative `loader`), OpenAPI 3.1 client split by domain (`packages/api-client/src/generated/<domain>.ts` + `openapi-fetch`).
  - `AD-19` & `M11`: Feature-based split `apps/web/src/features/<domain>/` (`cockpit`, `inbox`, `catalog`, `ontology`, `gates`, `finops`, `admin`, `workspaces`) with strict prohibition of cross-feature imports and isolation of `@orcia/ui`.
- **UX/UI Compliance (`DESIGN.md` & `EXPERIENCE.md` — Direction C)**:
  - Full preservation of the 11 core UX/UI rules, isolation of `@orcia/ui` (zero imports of `@tanstack/react-router`, `next/*`, or `@orcia/api-client`), French as default locale (`fr`), and zero hardcoded hex colors in `apps/web/src`.

### 1.3 Key Figures & Baseline Exploration (Before Modification)
- **Existing Next.js routes**: `10` files under `apps/web/src/app/` (`layout.tsx`, `page.tsx`, `cockpit/page.tsx`, `inbox/page.tsx`, `catalog/page.tsx`, `ontology/page.tsx`, `gates/page.tsx`, `finops/page.tsx`, `workspaces/page.tsx`, `bootstrap/page.tsx`).
- **Key file sizes before refactoring**:
  - `packages/api-client/src/index.ts`: `346` lines (exceeding the 300-line threshold).
  - `apps/web/src/components/ShellContainer.tsx`: `323` lines.
  - `apps/web/src/components/ModuleWorkspaceView.tsx`: `269` lines (concentrating rendering for all 8 modules).

### 1.4 Refactoring & Splitting Opportunities (Size Control)
- **Refactoring & splitting completed**:
  - Split `packages/api-client/src/index.ts` (`346` lines $\rightarrow$ `48` lines) into `3` domain submodules (`domains/authAndShell.ts`, `domains/catalogAndPermissions.ts`, `domains/bootstrapAndOntology.ts`) and auto-generated `9` per-domain OpenAPI shards in `packages/api-client/src/generated/`.
  - Split `apps/web/src/components/ShellContainer.tsx` (`323` lines $\rightarrow$ `228` lines) via `shellPresets.ts` (`115` lines) and `navigationAdapter.tsx` (`41` lines).
  - Split `apps/web/src/components/ModuleWorkspaceView.tsx` (`269` lines $\rightarrow$ `67` lines) into `8` standalone modules `apps/web/src/features/{cockpit,inbox,catalog,ontology,gates,finops,admin,workspaces}/index.tsx`.

### 1.5 Identified Technical Debt & Created Tickets
- Ticket `ARCH-P8` in `docs/implementation-artifacts/sprint-status.yaml` is closed (`done`).

---

## 2. Implementation Plan

### 2.1 Database & Alembic Migrations
- Not applicable (pure Frontend SPA & OpenAPI 3.1 SDK story; the PostgreSQL 18 database remains at revision `0012_story_3_2c`).

### 2.2 Domain Core (`packages/orcia-core`) & Workers (`apps/worker`)
- Not applicable.

### 2.3 Backend API (`apps/api`) & OpenAPI Contract (`packages/api-client`)
- Update of `scripts/export_openapi.py` to generate per-domain TypeScript shards (`auth_and_org.ts`, `blackboard.ts`, `bootstrap.ts`, `catalog.ts`, `ontology_and_rag.ts`, `orchestration.ts`, `permission_broker.ts`, `problem_details.ts`, `shell.ts`) in `packages/api-client/src/generated/` and verify them in `--check` mode (`0-diff` gate).
- Addition of `createOrciaOpenApiFetchClient` (`openapi-fetch ^0.17.0`) in `packages/api-client/src/index.ts`.

### 2.4 Web Interface (`apps/web`) & Design System (`packages/ui`)
- Replacement of Next.js with `vite ^6.4.1`, `@vitejs/plugin-react ^4.5.2`, `@tanstack/react-router ^1.166.2`, `@tanstack/router-plugin ^1.166.2`, `@tanstack/react-query ^5.90.0`, `tailwindcss ^4.3.0`, `@xyflow/react ^12.12.0`, and `openapi-fetch ^0.17.0`.
- Creation of `apps/web/index.html`, `apps/web/vite.config.ts`, `apps/web/src/main.tsx`, `apps/web/src/router.tsx`, and the `10` route files under `apps/web/src/routes/`.
- Creation of `apps/web/eslint.config.mjs` and `apps/web/scripts/check-feature-boundaries.mjs` prohibiting any cross-import between `src/features/<domain_A>/` and `src/features/<domain_B>/`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created, Modified, or Deleted Files

| File | Action (`Created` / `Modified` / `Deleted`) | Lines (After) | Role & Justification |
| --- | --- | --- | --- |
| `scripts/export_openapi.py` | `Modified` | `211` | Deterministic generation of the `9` per-domain OpenAPI shards (`0-diff`). |
| `packages/api-client/src/index.ts` | `Modified` | `48` | `openapi-fetch` client + per-domain facade. |
| `packages/api-client/src/domains/*.ts` | `Created` | `72 + 123 + 121` | Per-domain client SDK split (`authAndShell`, `catalogAndPermissions`, `bootstrapAndOntology`). |
| `packages/api-client/src/generated/*.ts` | `Created` | `9` shards | TypeScript shards generated from `apps/api/src/orcia_api/schemas/`. |
| `apps/web/vite.config.ts` & `apps/web/index.html` | `Created` | `32 + 16` | Vite 6 SPA configuration and HTML entry point. |
| `apps/web/src/router.tsx` & `apps/web/src/main.tsx` | `Created` | `51 + 26` | TanStack Router v1 route tree + `QueryClient` context. |
| `apps/web/src/routes/*.tsx` & `searchSchema.ts` | `Created` | `11` files | Typed routes (`__root`, `index`, `cockpit`, `inbox`, `catalog`, `ontology`, `gates`, `finops`, `workspaces`, `bootstrap`). |
| `apps/web/src/features/<domain>/index.tsx` | `Created` | `8` files | Isolated feature modules (`cockpit`, `inbox`, `catalog`, `ontology`, `gates`, `finops`, `admin`, `workspaces`). |
| `apps/web/src/components/ShellContainer.tsx` | `Modified` | `228` | Shell container decoupled from Next.js (`shellPresets.ts` + `navigationAdapter.tsx`). |
| `apps/web/src/components/ModuleWorkspaceView.tsx` | `Modified` | `67` | Thin dispatcher to the 8 `src/features/<domain>/` modules. |
| `apps/web/scripts/check-feature-boundaries.mjs` | `Created` | `67` | Static cross-feature isolation check in CI (`pnpm turbo run lint`). |
| `apps/web/src/app/**`, `next.config.ts`, `next-env.d.ts` | `Deleted` | `0` | Complete removal of the Next.js App Router server runtime. |

### 3.2 Key Figures & Quality Metrics (Post-Implementation)
- **Python unit test coverage (`orcia-kernel` + `orcia-core`)**: **`92.86%`** (target $\ge 90\%$).
- **Frontend Tests (`Vitest` on `@orcia/ui`, `@orcia/api-client`, `@orcia/web`)**: **`100%` passing** (`10/10` Turborepo tasks green: `lint`, `typecheck`, `test`, `build`).
- **Multi-Actor E2E Tests (`Playwright` Desktop `1440x900` + Mobile Companion `390x844`)**: **`2 passed` (`100%`)** on the Vite 6 + TanStack Router v1 server.
- **Files $> 350$ lines**: **`0`**.

### 3.3 5-Layer Test Validation (`AD-17`) & CI Gates
- [x] **Layer 1 — Unit Tests (`pytest` + `Vitest`)**: `100%` passing (`92.86% >= 90%`).
- [x] **Layer 2 — Integration Tests (`testcontainers`)**: `100%` passing.
- [x] **Layer 3 — OpenAPI 3.1 Contract Tests (`0-diff` SDK + `Schemathesis`)**: `export_openapi.py --check` (`0 diff` on `openapi.json`, `schema.ts`, and the `9` domain shards).
- [x] **Layer 4 — Multi-Actor E2E Tests (`Playwright` Desktop `1440x900` + Mobile `390x844`)**: `2 passed` on Vite 6 + TanStack Router v1.
- [x] **Layer 5 — Deterministic Gate & Sandbox Evaluation**: `0` regressions.
- [x] **Linters & Strict Typing (`ruff`, `mypy --strict`, `lint-imports`, `pnpm turbo run lint typecheck`)**: `0` errors.
- [x] **Post-Change GitNexus Verification (`gitnexus_detect_changes`)**: executed and validated before commit.

### 3.4 Technical Decisions Made During Implementation & Points of Attention
- The `OrciaNavigationProvider` adapter (`apps/web/src/components/navigationAdapter.tsx`) enables `ShellContainer` to natively use TanStack Router v1's `useLocation` and `router.navigate` when mounted inside `<RouterProvider>`, while still supporting isolated rendering in component unit tests with no server or router.
