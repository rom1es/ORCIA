# ORCIA: Technical Stack Re-evaluation (27/10/2026)

> Input document for `bmad-architecture` and `bmad-correct-course`. It complements [modularity-analysis-2026-10-27.md](./modularity-analysis-2026-10-27.md).

## 1. Gaps Between the Spine and the Code

| # | Finding | Evidence |
|---|---|---|
| E1 | No real infrastructure adapters: no imports of `sqlalchemy`, `asyncpg`, `litellm`, `docling`, `wasmtime`, or `opentelemetry` in `packages/` and `apps/` | Import search; `ports/llm_port.py` only defines the port |
| E2 | Business logic stored in memory: around 39 `InMemory…` stores or dictionaries in `orcia-core` | `packages/orcia-core/src` |
| E3 | 3 singletons created at module load time in `apps/api` | `routers/orchestration.py:L39` (`_DEFAULT_ORCHESTRATION_SERVICE`) |
| E4 | The 10 Alembic migrations exist, but no data access layer uses them | `infra/migrations/versions/0001…0010` |
| E5 | Versions that have drifted. Spine: Next `16.4.0`, Vitest `5.0.5`, Playwright `1.64.1`. `apps/web/package.json`: `^15.2`, `^3`, `^1.51`. `pyproject`: low minimum versions (`fastapi>=0.115`, `dramatiq>=1.17`, `pydantic>=2.9`) | `package.json`, `pyproject.toml` |
| E6 | TanStack Query, Tailwind, `@xyflow/react`, and `openapi-fetch` are missing from `apps/web/package.json` | `apps/web/package.json` |
| E7 | The spine announces a `uv 0.13.5` workspace. The repository uses a single setuptools `pyproject` for core, API, and worker. The hexagonal rule is not enforced by any tool. | `pyproject.toml` |
| E8 | OpenTelemetry is not instrumented | Import search |

Progress: 16 stories completed out of 39. Quantitative SLAs (SSE < 500 ms, sandbox < 5 s, cache < 50 ms) have never been verified on a real integration setup.

## 2. Layer-by-Layer Assessment

| Layer | Verdict | Key Point |
|---|---|---|
| TS + Python monorepo, OpenAPI contract (AD-1) | ✅ Keep | Boundaries must be enforced by tooling |
| FastAPI + Pydantic v2 + hexagonal core | ✅ Keep | No tool enforces the rule |
| **Dramatiq + in-house durable execution engine (AD-2, AD-13, AD-18)** | 🔴 Re-evaluate | Multi-week waits, timers, cron, deduplicated webhooks, sub-workflows ≤ 3, resume: everything is reimplemented by hand |
| PostgreSQL 18 + pgvector `halfvec` | ✅ Keep | No native BM25; cost of recursive queries for the tripartite graph |
| Redis 7.4 | 🟡 Keep | May become redundant depending on the durable engine selected |
| **MinIO** | 🟠 Re-evaluate | Community edition changes since 2025, AGPL license (to verify) |
| LiteLLM | 🟡 Keep behind port | Heavy, fast-moving dependency; supply-chain risk; pin the version |
| Docling | 🟡 Keep | Heavy: dedicated worker and queue |
| **Wasmtime + bubblewrap sandbox (AD-9)** | 🟠 Simplify | Two mechanisms; *user namespaces* often disabled on Kubernetes; compilers incompatible with WASM; 5 s unrealistic |
| Next.js App Router | 🟡 Keep, client-side mostly | Risk of dual backend with FastAPI (see `technical-frontend-spa-nextjs-vs-vite-tanstack-rou-2026-10-27` research) |
| Tailwind 4, shadcn/Radix, xyflow, TanStack Query, Zustand | ✅ Keep | — |
| 5-layer testing (AD-17) | ✅ Keep | Prioritize integration tests |

## 3. Recommendations

| ID | Recommendation | Affected ADs |
|---|---|---|
| **P1** | End-to-end walking skeleton: real SQLAlchemy and asyncpg adapters, service injection via FastAPI (`lifespan` and `Depends`) instead of singletons, LiteLLM and cassette adapters, one run persisted and resumed after restart (proposed in `Story 3.1a`) | AD-1, AD-2 |
| **P2** | Compare durable execution engines against the in-house engine: DBOS, Temporal, Hatchet. Criteria: AD-2, AD-13, and AD-18, compatibility with the append-only Blackboard, replay from a step (FR-16), pinned versions, operational cost, license, testability | AD-2, AD-13, AD-18 |
| **P3** | Realign versions: `uv` workspace with `uv.lock`, minimum versions matching the spine, frontend version upgrades, Renovate aligned with the spine | Versions table |
| **P4** | Enforce the hexagonal rule via tooling: one `uv` package per layer and `import-linter` in CI | AD-1, AGENTS.md |
| **P5** | Sandbox: WASM for deterministic rules; isolated container (gVisor or Firecracker) or separate Rust binary for linters and tests; one budget per check type | AD-9 |
| **P6** | Object storage: verify MinIO status and choose an alternative (SeaweedFS, Garage, S3) | Versions table |
| **P7** | BM25: choose explicitly between ParadeDB `pg_search` and `tsvector` | AD-8 |
| **P8** | Role of Next.js: thin UI without its own backend, or BFF; add missing libraries in the UI Epic | AD-1 |
| **P9** | OpenTelemetry instrumentation (API and worker) starting in P1 | AD-12, conventions |

## 4. Rust (Option)
- **Relevant candidates**: the sandbox-runner (separate binary embedding Wasmtime, with seccomp/landlock) and the **Cedar** authorization engine (existing Rust engine, with Python bindings), instead of `permissions/evaluator.py`.
- **Not relevant**: API, orchestration, ontology, RAG, CAS digests.
- **Rules**: measure first, always behind a port, preferably in a separate process (MCP or gRPC).
