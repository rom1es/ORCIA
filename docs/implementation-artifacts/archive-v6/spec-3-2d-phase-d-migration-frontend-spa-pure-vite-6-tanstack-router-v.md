# Technical Specification — Story 3.2d: Phase D — Pure SPA Frontend Migration `Vite 6 + TanStack Router v1`, `TanStack Query v5` / `Tailwind v4` / `@xyflow/react v12` / `openapi-fetch` Integration & Feature-Based Splitting `features/<domain>/`

## 1. Context and Objectives

In parallel with `Story 3.2b` and `Story 3.2c` (`C7`, `depends_on: [ARCH-P3, ARCH-M3]`), this story migrates the `apps/web` web application from Next.js App Router to a pure **`Vite 6 + TanStack Router v1`** SPA (`P8`, `OQ-02`), integrates `@tanstack/react-query`, `tailwindcss`, `@xyflow/react`, and `openapi-fetch`, generates the domain-split OpenAPI 3.1 client in `packages/api-client/src/generated/`, and organizes `apps/web/src/` into thin routes (`src/routes/`) and isolated feature modules (`src/features/<domain>/`, `M11`, `AD-19`).

## 2. Technical Scope

1. **Pure SPA Migration `Vite 6 + TanStack Router v1` (`apps/web`)**:
   - Replacement of `next` in `apps/web/package.json` with `vite ^6.4.1`, `@vitejs/plugin-react ^4.5.2`, `@tanstack/react-router ^1.166.2`, `@tanstack/router-plugin ^1.166.2`, `@tanstack/react-query ^5.90.0`, `tailwindcss ^4.3.0`, `@xyflow/react ^12.12.0`, and `openapi-fetch ^0.17.0`.
   - Creation of `apps/web/index.html`, `apps/web/vite.config.ts`, `apps/web/src/main.tsx`, and `apps/web/src/router.tsx`.
   - Conversion of the 10 existing route files (`apps/web/src/app/`) to `apps/web/src/routes/` (`__root.tsx`, `index.tsx`, `cockpit.tsx`, `inbox.tsx`, `catalog.tsx`, `ontology.tsx`, `gates.tsx`, `finops.tsx`, `workspaces.tsx`, `bootstrap.tsx`) using `createRootRouteWithContext<{ queryClient: QueryClient }>()` with typed `validateSearch` and declarative `loader`.
2. **Modular Feature-Based Splitting (`apps/web/src/features/<domain>/`, `M11`, `AD-19`)**:
   - Creation of autonomous modules `cockpit`, `inbox`, `catalog`, `ontology`, `gates`, `finops`, `admin`, and `workspaces` under `apps/web/src/features/<domain>/`.
   - Refactoring of `apps/web/src/components/ShellContainer.tsx` via `apps/web/src/components/shellPresets.ts` and `apps/web/src/components/navigationAdapter.ts` (`< 220` lines per file).
   - Cross-feature isolation guardrail (lint/static verification rule forbidding any direct import between `features/<domain_A>/` and `features/<domain_B>/`) and strict verification of `@orcia/ui` (zero imports of `@tanstack/react-router`, `next/*`, or `@orcia/api-client`).
3. **Domain-Split OpenAPI 3.1 SDK (`packages/api-client`)**:
   - Enhancement of `scripts/export_openapi.py` to generate per-domain schema modules under `packages/api-client/src/generated/{auth,bootstrap,catalog,navigation,ontology,orchestration,permissions,workspaces}.ts` in addition to `schema.ts` (`0-diff` gate).
   - Integration of `openapi-fetch` (`createOrciaOpenApiFetchClient`) and splitting of `packages/api-client/src/index.ts` into per-domain submodules (`packages/api-client/src/domains/*.ts`).
