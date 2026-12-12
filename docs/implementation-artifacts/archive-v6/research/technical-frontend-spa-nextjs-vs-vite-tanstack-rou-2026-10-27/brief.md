# Requirements Framework & Research Plan (OQ-02: `apps/web` Frontend Architecture)

## 1. Decision Under Review (`OQ-02`)
Select the frontend architecture and framework for `apps/web` in the hybrid **ORCIA** monorepo (`Next.js 15/16 App Router in Client-First UI/SPA mode` vs `Vite 6 + TanStack Router` vs `React Router v7 in SPA/Framework mode`), given that:
- The **FastAPI (`apps/api`)** backend already carries 100% of the business logic, OIDC/Local authentication, RBAC enforcement (`RunAccessGuard`), the CAS proxy (`/api/v1/cas/*`), the **OpenAPI 3.1** contract (`openapi-typescript` + `openapi-fetch`), and the real-time **Server-Sent Events (`/api/v1/events/stream`)** stream.
- The `@orcia/ui` (`packages/ui`) foundation is already isolated from `next/*` and `@orcia/api-client`.
- **16 items / 12 stories** are already delivered with `apps/web` on `Next.js ^15.2.0` (`App Router`, `React 19.1.0`, `Vitest ^3.0.0`, `Playwright ^1.51.0`), where route pages (`apps/web/src/app/...`) are thin shells mounting client components (`"use client"`, `ModuleWorkspaceView`).

## 2. Requirements & Selection Matrix (`Select` Shape)

### Eliminatory Gates (Hard Gates)
1. **Compatibility with React 19.1 + TypeScript 5.8 + Tailwind CSS 4 + `@xyflow/react` 12 + TanStack Query v5 + Zustand v5**.
2. **Zero dual backend / zero business logic duplication**: direct consumption of `openapi-fetch` and the FastAPI SSE stream (`/api/v1/events/stream` `< 500ms`).
3. **Strict isolation of the `@orcia/ui` Design System** (`packages/ui`) and support for **Direction C** (Desktop Cockpit `1440x900` + Mobile Companion `390x844`).
4. **Simple self-hosted / containerized deployment** (Docker / Kubernetes on-prem or cloud, with no proprietary Vercel dependency).

### Weighted Criteria (Total = 100%)
| Criterion | Weight | Description |
| :--- | :---: | :--- |
| **C1. Fit for the Client-First / Real-Time Cockpit Pattern (SSE + `@xyflow/react` Canvas + TanStack Query)** | **25%** | Absence of unnecessary RSC/SSR friction, deterministic client-side routing behavior, typed URL state management (`/workspaces` Control Center filters, tabs, Run/Step selection), and navigation latency across the 7 modules. |
| **C2. DX Velocity, Build/HMR Times & Operational Simplicity in Monorepo (`Turborepo` + `pnpm`)** | **20%** | Cold start time, HMR, CI build speed, server memory/CPU footprint in a Docker container (or simple static file serving), absence of server cache pitfalls. |
| **C3. Migration Cost & Risk on Existing Code (`apps/web` at mid-project)** | **20%** | Actual effort to migrate (or keep) existing `apps/web` routes, `Vitest` unit tests, and `Playwright` E2E tests already in place after 16 delivered items. |
| **C4. Application Security & Attack Surface** | **15%** | CVE exposure surface (e.g., server-side middleware/RSC vulnerabilities vs static SPA bundle + FastAPI API), `HttpOnly` cookie handling / CORS / proxy to FastAPI. |
| **C5. Ecosystem Health & 3–5 Year Longevity (2025–2026)** | **20%** | Production maturity in 2025–2026, community momentum, open-source governance, and exit cost. |

## 3. Finalist Candidates Evaluated
1. **Candidate A — `Next.js 15/16 App Router` in strictly *Client-First UI/SPA* mode** (constrained status quo: RSC limited to layouts/shells, zero mutating Server Actions, `output: "standalone"` or static/SPA export).
2. **Candidate B — `Vite 6 + TanStack Router v1`** (pure SPA 100% type-safe on URL and search params, natively paired with `@tanstack/react-query`).
3. **Candidate C — `React Router v7` (formerly Remix) in SPA mode (`ssr: false`)** with Vite 6.

## 4. Fan-Out Topology (`preset = standard`, `subagents = 3`)
- **Subagent 1 (`d1-architecture-dx-performance`)**: 2025–2026 technical comparison of Next.js 15/16 (App Router for SPA cockpits/dashboards with an external Python/FastAPI backend) vs Vite 6 + TanStack Router vs React Router v7 SPA (build, HMR, memory, RSC friction, 6–12 month post-adoption feedback).
- **Subagent 2 (`d2-routing-state-realtime-sse`)**: Typed routing capabilities (search params, loaders paired with TanStack Query, `@xyflow/react`, real-time SSE stream, OIDC/cookie auth handling with a separate FastAPI backend).
- **Subagent 3 (`d3-security-ops-migration-ecosystem`)**: Security surface (Next.js 2025 CVEs vs Vite SPA), self-hosted Docker/K8s hosting cost, 2025–2026 ecosystem health, and migration cost of a Client-First Next.js App Router application to Vite + TanStack Router.
