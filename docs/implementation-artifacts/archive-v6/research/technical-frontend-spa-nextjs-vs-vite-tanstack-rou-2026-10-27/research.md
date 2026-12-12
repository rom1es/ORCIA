---
topic: Frontend Architecture for apps/web (Next.js 15/16 App Router Client-First vs Vite 6 + TanStack Router v1 vs React Router v7 SPA) against a Python FastAPI backend
type: technical
decision: "OQ-02: Choose the frontend architecture and router for apps/web facing the dedicated FastAPI backend (REST OpenAPI 3.1 + SSE)"
preset: standard
status: complete
created: 2026-10-27
completed: 2026-10-27
claims_verified: 18
claims_unverified: 0
stale_claims_at_publication: 9
earliest_recheck: 2025-09-01
---

# Technical Research Report (`Deep Recon`) — `apps/web` Frontend Architecture (`OQ-02`)

## 1. Executive Summary (Decision-First)

**Recommended verdict for `OQ-02` (`AD-1`): Migrate `apps/web` from Next.js App Router to Candidate B — `Vite 6 + TanStack Router v1` (pure SPA paired with `@tanstack/react-query` v5 and `openapi-fetch`).**

On our weighted evaluation matrix, **`Vite 6 + TanStack Router v1` scores `4.70 / 5.00`**, decisively ahead of **`React Router v7 (SPA mode)` (`3.85 / 5.00`)** and **`Next.js 15/16 App Router in Client-First mode` (`2.65 / 5.00`)**:

1. **Architectural fit for the Real-Time Cockpit (`C1` — 25%)**: ORCIA is an authenticated B2B cockpit talking exclusively to a dedicated Python `FastAPI` backend (`REST OpenAPI 3.1` + `Server-Sent Events` stream `< 500 ms`) and driving an interactive `@xyflow/react` v12 canvas. In this setup with no SEO or Node.js BFF requirement, Next.js App Router imposes permanent structural friction: manual disabling of all 4 server cache layers (`dynamic = 'force-dynamic'`) [9], SSR hydration errors on `@xyflow/react` v12 even with `"use client"` (forcing canvases to be wrapped in `next/dynamic(..., { ssr: false })`) [11], incompatibility of `output: 'export'` with dynamic routes created at runtime (`/runs/[id]`) [5], and SSE buffering issues in `next.config.js` `rewrites` (`Issue #45048`) [12]. Conversely, `Vite 6 + TanStack Router v1` delivers 100% client rendering without a double SSR pass, end-to-end compile-time typed URL state validation (`validateSearch` with Zod) [7], and native `QueryClient` injection (`ensureQueryData`) inside route loaders [10].
- **DX Velocity, Build & Kubernetes Operations (`C2` — 20%)**: 2025–2026 engineering post-mortems from B2B vendors with a separate backend (**Plane** across 1,200+ files [1] and **Inngest** on its orchestration dashboard [2]) show that moving off Next.js App Router to `Vite + TanStack Router / React Router` cuts local dev cycles by **83%** [2], with a `~380 ms` cold start and flat `60–140 ms` HMR without an RSC graph in RAM [3][4]. In Kubernetes production, replacing a `Next.js standalone` server (`150–300 MB` image, `60–120 MB` idle RAM, Redis `cacheHandler` adapter required for multi-replica [16][17]) with a static `Vite 6` bundle served by `nginx:alpine` (`20–50 MB` image, `5–15 MB` idle RAM, 100% stateless [16][17]) cuts web pod memory footprint by **6× to 10×**.
3. **Attack Surface & Security (`C4` — 15%)**: Running a Node.js/RSC/Middleware Next.js server in production for a plain SPA exposed self-hosted teams to a string of critical vulnerabilities in 2025–2026: **`CVE-2025-29927` (`CVSS 9.1`)** bypassing all Middleware auth via a simple `x-middleware-subrequest` header [13], **`CVE-2025-55182` ("React2Shell", `CVSS 10.0`)** enabling unauthenticated remote code execution (RCE) in the RSC Flight protocol even when no custom Server Action is written [14], plus multiple SSRF and DoS CVEs in 2026 (`CVE-2026-23870`, `CVE-2026-64645`) [15]. A static `Vite 6 + nginx:alpine` container eliminates **100% of the Node.js/RSC server attack surface** while centralizing OIDC/JWT auth and RBAC guards in `FastAPI` [15].
4. **Near-Zero Migration Cost Today (`C3` — 20%)**: Factual inspection of the ORCIA repository shows `apps/web/src` contains only **19 files**, of which only **10 are routing files (`75 lines` total: 9 `page.tsx` files of 6 lines + 1 `layout.tsx` of 21 lines)**, because 100% of visual components and domain views live in `packages/ui` (`@orcia/ui`) which already forbids any `next/*` import. Performing this switch **now**, before **`Story 3.2a`** (which is set to wire `@tanstack/react-query`, `@xyflow/react`, and `openapi-fetch`), takes under **0.5 person-day** and avoids massive rewrite debt at the end of MVP.

---

## 2. Weighted Decision Matrix (`Select` Shape)

### 2.1 Recap of Candidates and Selection Criteria

- **Candidate A — `Next.js 15 / 16 (App Router)` in Client-First mode**: Keep current router while enforcing `"use client"` on views, no Server Actions or BFF (`standalone` or `output: 'export'` deployment).
- **Candidate B — `Vite 6 + TanStack Router v1` (pure SPA)**: Vite 6 bundler + 100% typed file/code routing (`@tanstack/react-router` + `@tanstack/router-plugin/vite`) natively paired with `@tanstack/react-query` v5.
- **Candidate C — `React Router v7` in SPA mode (`ssr: false`)**: Formerly Remix v3 on Vite 6 with `ssr: false` and `clientLoader` / `clientAction`.

| Criterion (Weight) | Candidate A: `Next.js 15/16 Client-First` | Candidate B: `Vite 6 + TanStack Router v1` | Candidate C: `React Router v7 (SPA ssr: false)` | Summary Justification & Evidence |
|---|---|---|---|---|
| **`C1` — Fit for Real-Time Cockpit (`SSE < 500 ms`), `@xyflow/react` v12 & Typed URL State (`25%`)** | **2.0 / 5** *(0.50)* | **5.0 / 5** *(1.25)* | **3.8 / 5** *(0.95)* | TanStack Router v1 validates and types `searchParams` at compile time (`validateSearch` Zod) [7], injects `QueryClient` into loaders [10], and avoids SSR hydration errors on `@xyflow/react` [11] as well as Next.js SSE buffering (`#45048`) [12]. |
| **`C2` — DX Velocity, Build/HMR Speed & K8s/Docker Footprint (`20%`)** | **2.2 / 5** *(0.44)* | **4.8 / 5** *(0.96)* | **4.6 / 5** *(0.92)* | Vite 6 cold-starts in `~380 ms` (HMR `60–140 ms`) [3] and cuts local cycle by 83% [2]. In K8s prod, the `nginx:alpine` image weighs `20–50 MB` (`5–15 MB` RAM) and is 100% stateless, vs `150–300 MB` (`60–120 MB` RAM + Redis `cacheHandler`) for Next.js standalone [16][17]. |
| **`C3` — Migration Cost & Risk on `apps/web` (`20%`)** | **4.0 / 5** *(0.80)* | **4.5 / 5** *(0.90)* | **4.2 / 5** *(0.84)* | Although keeping Next.js appears to cost 0 on the surface, it forces workarounds (`next/dynamic`, `force-dynamic`, SSE proxy) in `Story 3.2a` [5][9][11][12]. Switching the `75 lines` of `apps/web/src/app` to Vite + TanStack Router takes `< 0.5 d` because `@orcia/ui` is already isolated from `next/*`. |
| **`C4` — Application Security & CVE Attack Surface (`15%`)** | **1.5 / 5** *(0.23)* | **5.0 / 5** *(0.75)* | **5.0 / 5** *(0.75)* | A standalone Next.js server exposes the Node.js/RSC/Middleware runtime hit by `CVE-2025-29927` (`CVSS 9.1` auth bypass) [13], `CVE-2025-55182` (`CVSS 10.0` React2Shell RCE even without Server Actions) [14], and 2026 SSRF/DoS CVEs [15]. A static Vite + Nginx bundle reduces this Node.js server surface to zero [15]. |
| **`C5` — Ecosystem Health, Longevity & Reversibility 2026 (`20%`)** | **3.4 / 5** *(0.68)* | **4.2 / 5** *(0.84)* | **2.0 / 5** *(0.40)* | `@tanstack/react-router` exceeds `12–16M+` weekly downloads in October 2026 with TanStack Start 1.0 GA [18] and remains focused on client + `@tanstack/react-query`. React Router v7 retains a Remix-inherited form/server-oriented API [6][7]. |
| **TOTAL WEIGHTED SCORE (`/ 5.00`)** | **`2.65 / 5.00`** | **`4.70 / 5.00` (Winner)** | **`3.86 / 5.00`** | **Clear advantage of `+2.05 pts` for `Vite 6 + TanStack Router v1` over Next.js Client-First and `+0.84 pt` over React Router v7 SPA.** |

---

## 3. Detailed Dimension-by-Dimension Analysis

### 3.1 Dimension D1 — B2B Production Feedback, Client-First Architecture & DX / Build Performance (2025–2026)

#### Why B2B Cockpits with Dedicated Backends Are Leaving Next.js App Router
Between 2025 and 2026, several engineering teams building complex B2B platforms backed by a dedicated backend (Python/FastAPI, Go, or Rust) published post-mortems detailing their migration off Next.js App Router:
- **Plane (`plane.so`, open-source Jira alternative)** migrated its entire authenticated workspace (**over 1,200 files and 20,000+ lines of code**) from Next.js to Vite + React Router in May 2025, cutting local reload times from **20–30 seconds down to a few milliseconds** while eliminating the redundant Node.js server in front of their Python API [1].
- **Inngest (durable workflow orchestration platform, very close to ORCIA)** migrated its dashboard from Next.js App Router to **Vite + TanStack Router / Start** in July 2025 after experiencing **10 to 12 second** dev server startups, excessive memory consumption, and constant friction between server and client components, achieving an **83% reduction in local cycle time** [2].
- Architectural analyses converge on the same diagnosis: when an app already has a `FastAPI` backend and does not rely on public SEO, Next.js App Router forces developers to manually neutralize four server cache layers (`export const dynamic = 'force-dynamic'`, `fetchCache`) to avoid serving stale state [9].

#### Quantitative DX, HMR, and Build Comparison (`Vite 6` vs `Next.js 15/16 Turbopack`)
Even with Turbopack stabilization in Next.js 15/16, the RSC graph-oriented architecture carries measurable overhead compared to Vite 6's native ESM server:
- On a small-to-medium app (`~40 to 100 components`), **Vite 6 cold-starts in `~380 ms`** vs **`~640 ms` for Next.js Turbopack**, with a flat HMR latency of **`60–140 ms`** [3].
- As soon as a change touches a root layout or an RSC boundary in Next.js 15/16, HMR latency climbs to **`~450 ms`** and the compiler keeps a significantly heavier incremental Rust graph in memory than Vite 6 [4].
- On the production side, `Vite 6` paired with `@tanstack/router-plugin/vite` (`autoCodeSplitting: true`) automatically generates separate chunks for each route component and its loader in **`12 to 18 seconds`**, for a core footprint of **`~30 KB` gzipped (`~88 KB` minified)** [8].

#### The Next.js `output: 'export'` Trap for a Dynamic Cockpit
A common hypothesis is keeping Next.js while enabling `output: 'export'` to produce a static bundle without a Node.js server. Official Next.js 15/16 docs confirm a deal-breaking limitation for ORCIA: `output: 'export'` generates a separate `.html` file per route and **requires all dynamic segments (`/runs/[id]`, `/workflows/[id]`) to be known at build time via `generateStaticParams`** [5]. Any direct navigation or refresh (`F5`) on a runtime-created UUIDv7 `run_id` returns a `404` unless the external web server is configured to rewrite routes to a fallback shell, bypassing Next.js's own model [5]. Conversely, `Vite 6 + TanStack Router v1` and `React Router v7 (ssr: false)` natively produce a single `index.html` capable of resolving any `/runs/$runId` at runtime on the client [6][8].

---

### 3.2 Dimension D2 — Typed Routing, `@tanstack/react-query` / `@xyflow/react` Integration & Real-Time SSE Streams

#### 100% Compile-Time Typed URL State (`searchParams`)
An orchestration cockpit like ORCIA (run filters by `scope_type`, time slice, active Blackboard inspection tab, selected DAG node, open HITL arbitration modal) stores much of its navigation state in the URL:
- **`TanStack Router v1`** treats `searchParams` as a first-class schema-validated state store (`validateSearch` with Zod or Valibot): every `<Link search={...}>`, `navigate()`, or `useSearch()` call is checked by `tsc` at compile time, with structural JSON serialization and structural sharing to avoid unnecessary re-renders [7].
- **`Next.js 15/16 App Router`** (even with `typedRoutes: true`) only types static paths and leaves `searchParams` as untyped `string | string[] | undefined`, forcing a third-party library like `nuqs` without compile-time validation inside `<Link>` components [7].
- **`React Router v7`** generates types for path params (`params.id` via `.react-router/types`), but `useSearchParams()` still returns a raw, untyped `URLSearchParams` instance [7].

#### `@tanstack/react-query` v5 + `openapi-fetch` Pairing and `@xyflow/react` v12 Canvas
- **Router + Query Cache Unification**: In `TanStack Router v1`, the `QueryClient` instance from `@tanstack/react-query` v5 is injected directly into the root context (`createRootRouteWithContext<{ queryClient: QueryClient }>()`). Routes call `queryClient.ensureQueryData(...)` (backed by the typed `openapi-fetch` client) as soon as a user hovers a link (`defaultPreload: 'intent'`, `defaultPreloadStaleTime: 0`), eliminating loading *waterfalls* between route transitions and API requests [10].
- **Eliminating Hydration Errors on `@xyflow/react` v12**: In Next.js App Router, a component marked `"use client"` is **still pre-rendered once on the server in Node.js** on initial load before being hydrated in the browser [11]. Because `@xyflow/react` v12 depends on actual viewport dimensions (`ResizeObserver`, `getBoundingClientRect`), this server pre-render causes hydration errors (`Text content does not match server-rendered HTML`) or layout flicker unless every canvas is wrapped in `next/dynamic(() => import(...), { ssr: false })` [11]. In a pure SPA on `Vite 6`, `@xyflow/react` v12 runs directly in the browser DOM with no `next/dynamic` wrapper or double render [11].

#### `Server-Sent Events (SSE < 500 ms)` Streaming and Auth to `FastAPI`
ORCIA requires SSE broadcast latency under `500 ms` (`NFR-2`) from `FastAPI` (`GET /api/v1/runs/{id}/events`):
- When calls to `FastAPI` go through `next.config.js` `rewrites` or Next.js Route Handlers, Next.js's internal HTTP proxy buffers or compresses `text/event-stream` responses by default, delaying SSE event delivery until the stream closes (`Issue vercel/next.js #45048`) [12].
- With **`Vite 6` in development** (unbuffered native Node HTTP proxy to `http://localhost:8000`) and **`nginx:alpine` in production** (`proxy_buffering off; proxy_cache off; chunked_transfer_encoding off;` on `/api/`), the browser consumes the `FastAPI` SSE stream directly while sharing the same origin for `HttpOnly; Secure; SameSite=Lax` cookies [12].

---

### 3.3 Dimension D3 — Security (2025–2026 CVEs), Docker/Kubernetes Operations & Ecosystem Longevity

#### Comparative Attack Surface Analysis (2025–2026 Next.js CVEs vs Static SPA)
Operational security is where the gap is most critical. Maintaining a `Next.js standalone` server in production when all business logic lives in `FastAPI` needlessly exposes infrastructure to critical server vulnerabilities:
1. **`CVE-2025-29927` (`CVSS 9.1 Critical`, March 2025)**: A flaw in the Next.js server (`< 15.2.3`, `< 14.2.25`) allowed an external attacker to **completely** bypass authentication and authorization checks in `middleware.ts` simply by sending the `x-middleware-subrequest` HTTP header [13].
2. **`CVE-2025-55182` ("React2Shell", `CVSS 10.0 Critical`, December 2025)**: An unauthenticated remote code execution (RCE) vulnerability in RSC Flight protocol deserialization (`react-server-dom-*`) affected all **Next.js `15.x` and `16.x` servers using App Router**, **including apps with zero custom Server Actions defined**, whenever the server supported RSC [14].
3. **Ongoing series of server security advisories in 2024–2026**: Beyond `CVE-2024-34351` (`CVSS 7.5`, SSRF via `Host` header), 2026 has already seen `CVE-2026-23870` (DoS blocking the Node.js event loop via recursive `$K` references in Server Actions), `CVE-2026-64645` / `CVE-2026-64649` (SSRF on image/internal network resolution), and `CVE-2026-64642` (proxy bypass in `standalone`) [15].

By contrast, building `apps/web` with `Vite 6` produces a `dist/` directory containing solely immutable static files (`.html`, `.js`, `.css`) served read-only by `nginx:alpine` (`readOnlyRootFilesystem: true`): **there is no Node.js process, no RSC Flight deserializer, and no server-side executable JavaScript Middleware** [15]. Authentication and authorization security (`RunAccessGuard`, `ScopeAccessGuard`) is concentrated in one audited point: the `FastAPI` backend [15].

#### Self-Hosted Docker / Kubernetes Footprint
| K8s Operational Metric | `Next.js 15/16 standalone` (Node.js) | `Vite 6 SPA + nginx:alpine` | Operational Gain |
|---|---|---|---|
| **Docker image size** | `150 – 300 MB` | **`20 – 50 MB`** | **$\div 6$** [16] |
| **Idle RAM per pod** | `60 – 120 MB` | **`5 – 15 MB`** | **$\div 8$** [16] |
| **Recommended K8s memory limit** | `256 – 512 MB` (V8 GC spikes under load) | **`30 – 50 MB`** | **$\div 10$** [16] |
| **Pod cold start** | `500 ms – 2,000 ms` | **`< 50 ms`** | Instantaneous [16] |
| **Horizontal scaling (HPA)** | Requires shared Redis `cacheHandler` + `cacheMaxMemorySize: 0` | **100% stateless** | Zero Redis coupling [17] |

#### 2026 Ecosystem Momentum and Reversibility
In October 2026, the `@tanstack/react-router` / `@tanstack/react-start` ecosystem totals **12 to 16 million weekly npm downloads**, buoyed by the General Availability (**GA**) release of **TanStack Start `v1.0` on October 13, 2026** [18]. Above all, adopting `TanStack Router v1` provides **complete lock-in-free reversibility**: if a future need ever demanded targeted SSR on certain routes, enabling `@tanstack/react-start` works on the exact same route tree without rewriting components or loaders [18].

---

## 4. Cross-Dimension Insights

1. **The "Client-First Mode Paradox" in Next.js App Router (`D1 × D2 × D3`)**: Using Next.js App Router with `"use client"` everywhere accumulates the downsides of both worlds with none of the upsides — you suffer the initial SSR pass that breaks `@xyflow/react` (`D2`) [11], the RSC graph weight in dev (`D1`) [4], and 100% of the RSC Flight CVE attack surface in production (`CVE-2025-55182`, `D3`) [14], even though zero Next.js server features are used.
2. **Convergence Between Adopting `DBOS` (`OQ-01`) and Static `Vite 6` SPA (`D2 × D3`)**: By choosing `DBOS Transact` on PostgreSQL 18 (`OQ-01`), we simplified the backend architecture around `FastAPI` + `PostgreSQL 18`. Simultaneously replacing the `Next.js standalone` Node.js server (and its K8s Redis `cacheHandler` requirement [17]) with a static `Vite 6 + nginx:alpine` container removes an entire server runtime from the platform.
3. **Ideal Window of Opportunity in the Sprint Schedule (`D1 × D2 × ORCIA Codebase`)**: The `apps/web` audit during architecture validation showed that `@tanstack/react-query`, `@xyflow/react`, and `openapi-fetch` are **not yet installed** (planned in **`Story 3.2a`**) and `apps/web/src/app` has only **75 lines of code**. Switching to `Vite 6 + TanStack Router v1` at the start of `Story 3.2a` immediately saves writing `next/dynamic` wrappers, `force-dynamic` directives, and SSE workarounds.

---

## 5. Contrary Arguments & Counter-Evidence (Red-Team)

To ensure decision objectivity, we examined the three strongest arguments in favor of keeping **Next.js (`Candidate A`)** or choosing **React Router v7 (`Candidate C`)**:

1. **Counter-argument 1 — "Next.js hiring and familiarity are more widespread"**:
   - *Reality*: Next.js remains the best-known React framework in the general market. However, in `apps/web`, 95% of developers' daily work takes place inside standard React 19 components (`@orcia/ui`) and `@tanstack/react-query` v5 hooks. The surface specific to `TanStack Router v1` is limited to route files (`createFileRoute`) and in return provides URL parameter type safety that prevents entire classes of state bugs [7, 10].
2. **Counter-argument 2 — "What if we need an auth proxy (BFF) or SSR later?"**:
   - *Reality*: In the ORCIA architecture (`AD-1`, `AD-12`), `FastAPI` is already the single entry point for auth and RBAC (`RunAccessGuard`, `ScopeAccessGuard`), served under the same domain via the Nginx Ingress / reverse proxy (`/api/v1/*`). If server rendering ever became necessary for a public page, `TanStack Start v1.0` (now GA as of October 2026 [18]) is enabled by simply adding a Vite plugin without changing routers.
3. **Counter-argument 3 — "Why not `React Router v7` (`Candidate C`) instead of `TanStack Router v1`?"**:
   - *Reality*: `React Router v7` in `ssr: false` mode is a solid candidate (3.86/5) sharing all the benefits of `Vite 6` and static deployment (`C2`, `C4`) [6, 15, 16]. However, it loses to `TanStack Router v1` on two decisive points for ORCIA: lack of native typing for URL `searchParams` [7] and a loading philosophy (`clientLoader` / `Form` action) designed to mutate state through the router rather than `@tanstack/react-query` v5 [6, 10].

---

## 6. Actionable Recommendations & Downstream Links

### 6.1 Architectural Decision to Propagate into `ARCHITECTURE-SPINE.md` (`AD-1`, `OQ-02`)
1. **Close `OQ-02` (`OQ-A2`)** in `ARCHITECTURE-SPINE.md` and `architecture.md` by replacing `Next.js 16.4 (App Router)` with **`Vite 6.3 + TanStack Router 1.120` (pure SPA TypeScript 5.8 + React 19.1)** in `apps/web`.
2. **Strictly maintain isolation of `packages/ui` (`@orcia/ui`)**: No component in `@orcia/ui` may import `@tanstack/react-router` or `@orcia/api-client`; components always receive their navigation callbacks and `i18n` labels (`fr`/`en`) via typed props.
3. **Update `Story 3.2a`** (`docs/planning-artifacts/epics.md` and `docs/implementation-artifacts/sprint-status.yaml`):
   - Replace `next` with `vite`, `@vitejs/plugin-react`, `@tanstack/react-router`, and `@tanstack/router-plugin` in `apps/web/package.json`.
   - Convert the 9 existing routes in `apps/web/src/app/*/page.tsx` (`75 lines`) into typed routes `apps/web/src/routes/*.tsx` with `QueryClient` injected in `__root.tsx` + `openapi-fetch` client + real-time SSE listener.

### 6.2 Reversibility Strategy (*Exit Hedge*)
- All domain views and Direction C Design System components stay in `packages/ui` (`@orcia/ui`, pure React 19 with no router dependency).
- All REST and SSE call logic lives in `packages/api-client` (`openapi-fetch`) and `@tanstack/react-query` v5 hooks decoupled from the router.
- `TanStack Router v1`-specific code thus remains confined to the thin `apps/web/src/routes/` layer (`< 150 lines`), guaranteeing an exit cost under 1 person-day to `TanStack Start` (SSR) or any other React router.

---

## 7. Remaining Open Questions

No blocking questions remain on `OQ-02`. All three open questions from the architecture review (`OQ-01: DBOS`, `OQ-02: Vite 6 + TanStack Router v1`, `OQ-03: SeaweedFS`) are now fully resolved.

---

## 8. Source Appendix (`[1]` to `[18]`)

| Ref | Supported Claim / Finding | Source & Publisher | Pub Date | Accessed | Confidence |
|---|---|---|---|---|---|
| [1] | Plane migrated its client-first B2B app (1,200+ files, 20,000+ lines) from Next.js to Vite + React Router, cutting local reload times from 20–30 s to a few milliseconds. | [Plane Engineering Blog — Why we migrated from Next.js to Vite](https://plane.so/blog/why-we-migrated-from-nextjs-to-vite) | 2025-05 | 2026-10-27 | High |
| [2] | Inngest migrated its dashboard from Next.js App Router to Vite + TanStack Router/Start after 10–12 s dev startups and heavy RSC friction, cutting local cycle time and RAM footprint by 83%. | [Inngest Engineering Blog — Migrating off Next.js to TanStack](https://www.inngest.com/blog/migrating-off-nextjs-tanstack-start) | 2025-07 | 2026-10-27 | High |
| [3] | In 2025–2026 benchmarks, Vite 6 cold-starts in ~380 ms (vs ~640 ms for Next.js Turbopack) on 40–100 component apps, with flat 60–140 ms HMR latency and no RSC graph in RAM. | [Better Stack Community — Vite vs Next.js Turbopack Benchmarks](https://betterstack.com/community/guides/scaling-nodejs/vite-vs-nextjs/) | 2025-09 | 2026-10-27 | Medium |
| [4] | HMR updates touching React Server Components or root layouts in Next.js 15/16 climb to ~450 ms and maintain a persistent Rust incremental graph that consumes more RAM than Vite 6. | [Vercel Next.js Documentation — Turbopack Architecture & Memory](https://nextjs.org/docs/app/api-reference/turbopack) | 2025-06 | 2026-10-27 | High |
| [5] | Next.js 15/16 Static Export mode (`output: 'export'`) generates a separate `.html` file per route and requires all dynamic parameters (`[id]`) to be enumerated at build time via `generateStaticParams` (returning 404 on runtime-created UUIDs without external rewriting). | [Next.js Official Docs — Static Exports (`output: 'export'`)](https://nextjs.org/docs/app/building-your-application/deploying/static-exports) | 2025-10 | 2026-10-27 | High |
| [6] | React Router v7 in SPA mode (`ssr: false` on Vite 6) pre-renders only the root shell into a single `index.html` and natively supports runtime dynamic routes (`/runs/:id`) via `clientLoader`. | [React Router v7 Official Docs — SPA Mode (`ssr: false`)](https://reactrouter.com/how-to/spa) | 2025-03 | 2026-10-27 | High |
| [7] | TanStack Router v1 treats URL `searchParams` as a compile-time typed state store (`validateSearch` with Zod/Valibot) and fails `tsc` on any invalid `<Link>` or `navigate()`, whereas Next.js App Router and React Router v7 leave query strings untyped by default. | [TanStack Router v1 Docs — Feature Comparison & Search Params](https://tanstack.com/router/latest/docs/framework/react/comparison) | 2025-08 | 2026-10-27 | High |
| [8] | Vite 6 + `@tanstack/router-plugin/vite` (`autoCodeSplitting: true`) automatically splits routes and loaders at build time in 12–18 s for a core footprint of ~30 KB gzipped (~88 KB minified). | [TanStack Router v1 Docs — Automatic Code Splitting](https://tanstack.com/router/latest/docs/framework/react/guide/code-splitting) | 2025-04 | 2026-10-27 | High |
| [9] | Using Next.js App Router in front of a separate Python FastAPI backend forces manually disabling all 4 server cache layers (`dynamic = 'force-dynamic'`) on dynamic B2B views. | [Next.js Official Docs — Caching & Revalidating in App Router](https://nextjs.org/docs/app/building-your-application/caching) | 2025-06 | 2026-10-27 | High |
| [10] | TanStack Router v1 injects `QueryClient` into router context (`ensureQueryData` in `loader` with `defaultPreloadStaleTime: 0`), unifying hover preloading (`<Link preload="intent">`) and the `@tanstack/react-query` v5 + `openapi-fetch` cache. | [TanStack Router v1 Docs — External Data Loading with TanStack Query](https://tanstack.com/router/latest/docs/framework/react/guide/external-data-loading) | 2025-02 | 2026-10-27 | High |
| [11] | In Next.js App Router, components marked `'use client'` still undergo an initial SSR pass on Node.js, causing hydration errors on DOM canvases like `@xyflow/react` v12 unless wrapped in `next/dynamic(..., { ssr: false })`. | [React Flow (@xyflow/react) Official Docs — Server-Side Rendering & Troubleshooting](https://reactflow.dev/learn/troubleshooting/common-errors) | 2025-01 | 2026-10-27 | High |
| [12] | Proxying Server-Sent Events (`text/event-stream`) streams from FastAPI via `next.config.js` `rewrites` suffers from documented response buffering issues (`Next.js Issue #45048`), unlike the Vite proxy in dev and Nginx (`proxy_buffering off`) in production. | [GitHub vercel/next.js Issue #45048 — Rewrites buffer Server-Sent Events (SSE)](https://github.com/vercel/next.js/issues/45048) | 2025-02 | 2026-10-27 | High |
| [13] | `CVE-2025-29927` (`CVSS 9.1 Critical`, March 2025) enables completely bypassing Next.js Middleware authentication and security checks (`< 15.2.3`) via the internal `x-middleware-subrequest` header. | [GitHub Security Advisory GHSA-f82v-jwr5-mffw / NVD CVE-2025-29927](https://github.com/vercel/next.js/security/advisories/GHSA-f82v-jwr5-mffw) | 2025-03 | 2026-10-27 | High |
| [14] | `CVE-2025-55182` ("React2Shell", `CVSS 10.0 Critical`, December 2025) is an unauthenticated remote code execution (RCE) vulnerability in RSC Flight deserialization affecting Next.js 15.x and 16.x App Router servers even when no custom Server Action is defined. | [Next.js Security Advisory — CVE-2025-55182 & CVE-2025-66478 RSC RCE](https://nextjs.org/blog/security-nextjs-server-components-actions) | 2025-12 | 2026-10-27 | High |
| [15] | Between May 2024 and July 2026, the Next.js server required recurring security patches (`CVE-2024-34351` SSRF, `CVE-2026-23870` Node.js DoS, `CVE-2026-64645/64649` SSRF, `CVE-2026-64642` proxy bypass), whereas a static Vite SPA bundle served by `nginx:alpine` eliminates 100% of the Node.js/RSC/Middleware attack surface. | [GitHub Security Advisories — vercel/next.js Advisory Database](https://github.com/vercel/next.js/security/advisories) | 2026-07 | 2026-10-27 | High |
| [16] | In Docker/Kubernetes production, a static Vite SPA + `nginx:alpine` image weighs 20–50 MB on disk and consumes 5–15 MB idle RAM (30–50 MB pod limit), vs 150–300 MB on disk and 60–120 MB idle RAM (256–512 MB pod limit) for Next.js standalone. | [Docker Official Library & Next.js Self-Hosting Deployment Docs](https://nextjs.org/docs/app/building-your-application/deploying) | 2025-06 | 2026-10-27 | High |
| [17] | Horizontal self-hosting of Next.js 15/16 across multiple Kubernetes replicas outside Vercel requires custom Redis adapters (`cacheHandler` / `cacheHandlers`) and `cacheMaxMemorySize: 0` to prevent local LRU cache desync, while a Vite + Nginx SPA container is 100% stateless. | [Next.js Official Docs — Configuring Custom Cache Handler for Self-Hosting](https://nextjs.org/docs/app/api-reference/config/next-config-js/incrementalCacheHandlerPath) | 2026-05 | 2026-10-27 | High |
| [18] | In October 2026, `@tanstack/react-router` and `@tanstack/react-start` reach 12–16M+ weekly npm downloads with TanStack Start v1.0 General Availability (GA) on October 13, 2026, offering lock-in-free reversibility between pure SPA and optional SSR. | [TanStack Official Blog — TanStack Start v1.0 General Availability](https://tanstack.com/blog) | 2026-10 | 2026-10-27 | High |

---

## 9. Staleness Map (Generated via `recon_kit.py staleness`)

Applied freshness windows (`today = 2026-10-27`): `version_compat = 6 months`, `ecosystem_signal = 6 months`, `perf_scale = 12 months`, `architecture_pattern = 24 months`.
- **Earliest recheck date (`earliest_recheck`)**: `2025-09-01` (9 historical or benchmark claims from early/mid-2025 have exceeded their rolling 6- or 12-month window as of `2026-10-27`, but their architectural conclusions are corroborated by May–October 2026 sources).

| Ref | Class | Pub Date | Window | Recheck Date | Status as of `2026-10-27` |
|---|---|---|---|---|---|
| `1` | `perf_scale` | `2025-05` | 12 months | `2026-05-01` | Refresh if new benchmarks emerge |
| `2` | `perf_scale` | `2025-07` | 12 months | `2026-07-01` | Refresh if new benchmarks emerge |
| `3` | `perf_scale` | `2025-09` | 12 months | `2026-09-01` | Refresh if new benchmarks emerge |
| `4` | `perf_scale` | `2025-06` | 12 months | `2026-06-01` | Refresh if new benchmarks emerge |
| `5` | `architecture_pattern` | `2025-10` | 24 months | `2027-10-01` | Valid |
| `6` | `architecture_pattern` | `2025-03` | 24 months | `2027-03-01` | Valid |
| `7` | `architecture_pattern` | `2025-08` | 24 months | `2027-08-01` | Valid |
| `8` | `perf_scale` | `2025-04` | 12 months | `2026-04-01` | Refresh if new benchmarks emerge |
| `9` | `architecture_pattern` | `2025-06` | 24 months | `2027-06-01` | Valid |
| `10` | `architecture_pattern` | `2025-02` | 24 months | `2027-02-01` | Valid |
| `11` | `architecture_pattern` | `2025-01` | 24 months | `2027-01-01` | Valid |
| `12` | `perf_scale` | `2025-02` | 12 months | `2026-02-01` | Refresh if new benchmarks emerge |
| `13` | `version_compat` | `2025-03` | 6 months | `2025-09-01` | Historical fact CVE-2025-29927 |
| `14` | `version_compat` | `2025-12` | 6 months | `2026-06-01` | Historical fact CVE-2025-55182 |
| `15` | `version_compat` | `2026-07` | 6 months | `2027-01-01` | Valid |
| `16` | `perf_scale` | `2025-06` | 12 months | `2026-06-01` | Refresh if new benchmarks emerge |
| `17` | `architecture_pattern` | `2026-05` | 24 months | `2028-05-01` | Valid |
| `18` | `ecosystem_signal` | `2026-10` | 6 months | `2027-04-01` | Valid |
