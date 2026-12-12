# Story 1.1 — Hybrid Monorepo Bootstrap, Direction C UI Shell (7 Modules) & 5-Layer Test Foundation

- **Date**: 2026-10-25
- **Story / Sprint Key**: `1-1-amorçage-du-monorepo-hybride-coquille-ui-direction-c-7-modul` (`Epic 1`)
- **Author / Context**: Greenfield bootstrap of ORCIA's hybrid TypeScript/Python monorepo, containerized infrastructure (PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO), `0-diff` OpenAPI 3.1 generation pipeline, Direction C 3-column, 7-module application shell (`DESIGN.md`, `EXPERIENCE.md`), and 5-layer test harness (`AR-1`, `AR-2`, `AD-1`, `AD-17`, `UX-DR1`, `UX-DR2`, `NFR-OBS-1`, `NFR-TEST-1`).
- **Associated Commits**: _To be completed after validation and final commit_

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem Solved**: Before implementing dual-mode authentication (`Story 1.2`), the Federated Catalog (`Story 1.3`), or the 4-level Ontology (`Epic 2`), the engineering team needs a unified monorepo foundation guaranteeing by construction:
  1. strict hexagonal isolation of `packages/orcia-core` (zero framework coupling in `domain/` and `ports/`),
  2. drift-free (`0-diff`) automatic synchronization between Pydantic v2 schemas (`packages/orcia-core/schemas` + `apps/api`) and the TypeScript client (`packages/api-client`),
  3. end-to-end observability (`structlog` / `pino` with W3C `trace_id` propagation and **RFC 9457 Problem Details** error envelopes),
  4. the **Direction C ("Obsidian Cockpit & Daylight Studio")** visual shell with 3 adaptive columns, Hierarchical Scope Switcher (`⌘W`), and 7-module Global Menu,
  5. the 5-layer test harness (`AD-17`) with a blocking $\ge 90\%$ coverage threshold.
- **Expected vs. Current Behavior**: The repository currently contains only planning artifacts (`docs/`), BMad configuration (`_bmad/`, `.agent/`), `AGENTS.md`, and `.venv/`. The goal is to establish the entire executable and tested directory tree.
- **`ARCHITECTURE-SPINE.md` Constraints**: Strict adherence to `AD-1` through `AD-17` versions and boundaries, `UUIDv7` primary keys, zero hardcoded hex colors in TSX components, and files kept under `300–400` lines.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query` on `repo: "ORCIA"`)**:
  - The initial index (`541 nodes | 699 edges`) covers only documentation and `_bmad` scripts. No existing application code symbols are impacted upstream (`blast radius = 0` on existing code; Greenfield creation).
- **Factorization Opportunities from the Foundation (`DRY` / Shared Primitives)**:
  1. **`UUIDv7` Generator & Typed Identifier Types (`packages/orcia-core/src/orcia_core/domain/identifiers.py`)**: Factor out monotonic `UUIDv7` identifier generation and validation starting in `Story 1.1` so that each domain (`permissions`, `catalog`, `ontology`, `orchestration`) does not reimplement its own ID logic.
  2. **RFC 9457 Problem Details Envelope & Domain Exceptions (`packages/orcia-core/src/orcia_core/schemas/problem_details.py` & `domain/exceptions.py`)**: Centralize the business exception hierarchy (`OrciaDomainError`, `ObserverModeReadOnlyError`, `HumanAnchorRequiredError`, `ReadSourceDeniedError`) and its RFC 9457 serialization correlated with the OpenTelemetry W3C `trace_id`.
  3. **`DeterministicCassetteLLM` Harness (`packages/orcia-core/src/orcia_core/ports/llm_port.py` & `testing/cassette_llm.py`)**: Provide the `LlmGatewayPort` port and its deterministic JSON/SHA-256 cassette implementation starting in `Story 1.1` so all Stories in Epics 1 to 6 can test their AI interactions at `$0` in CI.
  4. **PostgreSQL *Append-Only* Trigger Function (`infra/migrations/versions/0001_story_1_1_foundation_extensions.py`)**: Create in Alembic revision `0001` the `vector` (`pgvector`) extension and the reusable PL/pgSQL function `orcia_prevent_append_only_mutation()` that `blackboard_snapshots` (`Story 3.2`) and `audit_ledger` (`Story 6.1`) will attach in one line.
  5. **End-to-End Typed *Zero-Debt* `i18n` Architecture (`apps/web/src/i18n/` & `packages/orcia-core/src/orcia_core/domain/exceptions.py`)**: Structure starting in `Story 1.1` a strictly typed TypeScript dictionary (`locales/fr.ts` by default + `locales/en.ts`, zero external dependencies outside Spine, zero hardcoded UI literal strings in JSX) and a localizable RFC 9457 error catalog (`Accept-Language: fr|en` with invariant machine `error_code`).
  6. **Dedicated Design System Library `packages/ui` (`@orcia/ui`)**: Isolate all Direction C semantic CSS Design Tokens (`packages/ui/src/styles/tokens.css`), accessible primitives (`StatusBadge`, `HumanLedAnchorCard`), and UX/UI shell components (`AppShell`, `GlobalSidebar`, `ScopeSwitcher`, `AssistantDock`) in a standalone `@orcia/ui` package decoupled from `next/*`, `zustand`, and `@orcia/api-client`. This is the exact frontend counterpart to `packages/orcia-core`'s hexagonal architecture.
- **Volume Control & Splitting**:
  - Clean separation between `packages/ui` (controlled visual components `< 150` lines each + CSS tokens + dedicated Vitest unit tests) and `apps/web` (App Router routing, `i18n`, store and API wiring).
- **Technical Debt / Refactoring Tickets Created**:
  - No technical debt tickets (`0` debt at this Greenfield stage; potential `i18n` and UI/App coupling debt neutralized preventively starting in Story 1.1).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/`)
- `infra/docker/docker-compose.yml`:
  - `postgres` (`pgvector/pgvector:pg18`), `redis` (`redis:7.4.2-alpine`), and `minio` (`minio/minio:latest`) services with healthchecks and named volumes.
- `infra/migrations/env.py` & `infra/migrations/versions/0001_story_1_1_foundation_extensions.py`:
  - Activation of `CREATE EXTENSION IF NOT EXISTS vector;`
  - Creation of the immutable PostgreSQL trigger function `orcia_prevent_append_only_mutation()` (`RAISE EXCEPTION 'ERR_APPEND_ONLY_VIOLATION: table % is strictly append-only', TG_TABLE_NAME`).
  - Full `upgrade()` and `downgrade()` support.
- `infra/scripts/maintenance/00_verify_db_invariants.py`:
  - Reference maintenance script supporting `--dry-run` (rollback by default) and `--apply`.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/`:
  - Skeleton of the 8 bounded domains (`orchestration`, `blackboard`, `catalog`, `ontology`, `rag`, `gates`, `permissions`, `audit_finops`).
  - `domain/identifiers.py`: `new_uuid7()` generation, version/monotonicity validation.
  - `domain/exceptions.py`: Typed domain exceptions with invariant canonical `error_code`, target HTTP status, and localized `fr`/`en` message catalog.
  - `ports/llm_port.py` & `testing/cassette_llm.py`: `LlmGatewayPort` port and `DeterministicCassetteLLM` adapter for test layer 4 (`AD-17`).
  - `observability/logging.py`: `structlog` JSON configuration and OpenTelemetry W3C `trace_id` context manager (`workspace_id`, `run_id`, `step_id`).
  - `bootstrap/seeder.py`: Idempotent seeder foundation (`UpsertSpec`).
- `apps/worker/src/orcia_worker/broker.py`:
  - Dramatiq Redis broker configuration and idempotent `system_ping_actor`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/`:
  - `main.py`: FastAPI `0.143` application, OpenTelemetry `TraceContextMiddleware` (injecting `trace_id` into `request.state` and the `X-Trace-Id` header), and global exception handler returning an **RFC 9457 Problem Details** envelope (`application/problem+json`) localized per `Accept-Language` (`fr` by default, `en` supported, with `Content-Language` header).
  - `routers/health.py` & `routers/shell.py`: `GET /api/v1/health` and `GET /api/v1/navigation/shell` endpoints (returning the 7 Global Menu modules, the `⌘W` scope tree, and the *Human Profile* summary).
  - `scripts/export_openapi.py`: Deterministic OpenAPI 3.1 contract export to `packages/api-client/openapi.json` and TypeScript generation to `packages/api-client/src/generated/schema.d.ts` + typed client `packages/api-client/src/index.ts`.

### 2.4 Design System Library (`packages/ui`) & Application UI (`apps/web/`)
- `packages/ui/` (`@orcia/ui`):
  - `src/styles/tokens.css`: Single source of Direction C semantic CSS tokens (`--color-sidebar-bg: #0F172A`, `--color-surface-bg: #F8FAFC`, `--color-dock-bg: #F1F5F9`, `--color-primary-cobalt: #2563EB`, `--color-human-led-violet: #6D28D9`, `--color-arbitration-amber: #D97706`, `--color-gate-emerald: #059669`, `--color-ontology-cyan: #0284C7`, `--color-stale-crimson: #DC2626`) and fonts `--font-sans` (`Inter`), `--font-serif` (`Instrument Serif`), `--font-mono` (`JetBrains Mono`).
  - `src/primitives/`: `StatusBadge.tsx`, `HumanLedAnchorCard.tsx` (the only component allowed to consume `--color-human-led-violet`).
  - `src/shell/`:
    - `AppShell.tsx`: Adaptive 3-column Desktop grid (`Sidebar 235px/68px` + `Central Canvas 1fr` + `Agent Assistant & Permission Broker Dock 360px`), keyboard listeners `[` (Sidebar collapse), `]` (AI Dock collapse), and `⌘W` / `Ctrl+W` (open scope switcher), and `aria-live="polite"` regions.
    - `GlobalSidebar.tsx`: Controlled component displaying the 7 modules with icons, labels injected via `labels` props, amber *Contributor* action counter badge, red `!` badge (`[STALE_WARNING]`), and *Human Profile* badge.
    - `ScopeSwitcher.tsx`: Hierarchical selector (`🌐 Global Platform → 🏢 BU / Tribe → 👥 Team → 🗂️ Solution Workspace`).
    - `AssistantDock.tsx`: Persistent Agent Assistant & Permission Broker Dock.
- `apps/web/` (`@orcia/web`):
  - `src/i18n/` (`types.ts`, `locales/fr.ts`, `locales/en.ts`, `index.tsx`): Typed `i18n` dictionary (`TranslationDictionary`), `I18nProvider` (default `'fr'`), and `useI18n()` hook.
  - `src/app/`: Root layout importing `@orcia/ui/styles/tokens.css`, wiring `AppShell` (`@orcia/ui`) with `useI18n()`, and exposing the 7 module routes.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `pyproject.toml`, `package.json`, `pnpm-workspace.yaml`, `turbo.json`, `tsconfig.base.json` | Created | Root manifests for the hybrid monorepo (`pnpm 10.6` + `Turborepo` and Python 3.12+ `.venv` with `ruff`, `mypy --strict`, `pytest`, `coverage >= 90%`). |
| `infra/docker/docker-compose.yml` | Created | Containerized topology for PostgreSQL 18 + `pgvector`, Redis 7.4.2, and MinIO with healthchecks and named volumes. |
| `infra/migrations/alembic.ini`, `infra/migrations/env.py`, `infra/migrations/versions/0001_story_1_1_foundation_extensions.py` | Created | Asyncio Alembic foundation, activation of `vector` (`pgvector`), and *Append-Only* PostgreSQL trigger function `orcia_prevent_append_only_mutation()`. |
| `infra/scripts/maintenance/00_verify_db_invariants.py` | Created | Reference maintenance script with `--dry-run` (rollback by default) and `--apply` modes. |
| `packages/orcia-core/src/orcia_core/**` | Created | Hexagonal core of the 8 bounded domains, `domain/identifiers.py` (`UUIDv7`), `domain/exceptions.py` (`fr`/`en` `i18n` catalog), `ports/llm_port.py`, `testing/cassette_llm.py`, `schemas/problem_details.py`, `schemas/shell.py`, `observability/logging.py`, `bootstrap/seeder.py`. |
| `apps/api/src/orcia_api/**`, `scripts/export_openapi.py` | Created | FastAPI application (`/api/v1/health`, `/api/v1/navigation/shell`), `TraceContextMiddleware`, localized RFC 9457 global handler (`Accept-Language: fr\|en`), and deterministic OpenAPI 3.1 exporter (`0-diff`). |
| `apps/worker/src/orcia_worker/broker.py` | Created | Dramatiq Redis broker and idempotent `system_ping_actor` (`ProcessedPingRegistry`). |
| `packages/api-client/**` | Created | `openapi.json` schema, generated types `src/generated/schema.ts`, typed client `createOrciaApiClient`, and `OrciaProblemError`. |
| `packages/ui/**` (`@orcia/ui`) | Created | Isolated Direction C Design System library (`src/styles/tokens.css`, `StatusBadge.tsx`, `HumanLedAnchorCard.tsx`, `AppShell.tsx`, `GlobalSidebar.tsx`, `ScopeSwitcher.tsx`, `AssistantDock.tsx`, and Vitest tests). |
| `apps/web/**` (`@orcia/web`) | Created | Next.js App Router application wiring `@orcia/ui`, typed `i18n` dictionary (`locales/fr.ts`, `locales/en.ts`, `I18nProvider`), the 7 module routes (`/cockpit`, `/inbox`, `/catalog`, `/ontology`, `/gates`, `/finops`, `/workspaces`), and Vitest + Playwright E2E tests. |
| `tests/unit/**`, `tests/integration/**`, `tests/contract/**` | Created | Python test suite covering layers 1, 2 (`testcontainers`), 3 (`0-diff` + `Schemathesis`), and 4 (`DeterministicCassetteLLM`). |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**:
  - `packages/orcia-core` (`pytest-cov`): **`99.27%`** (`349` statements, `1` miss — minimum threshold required: `>= 90%`, `14` `pytest` tests passed).
  - TypeScript tests (`Vitest` across `@orcia/api-client`, `@orcia/ui`, `@orcia/web`): **`13/13` unit tests passed** (`4` test files).
- **Measured Performance**:
  - Full `pytest` suite (including startup of the 3 real containers PostgreSQL 18 + `pgvector`, Redis 7.4, and MinIO): `9.14 s`.
  - `pnpm turbo run lint typecheck test` pipeline: `3.69 s`.
  - Playwright E2E suite (`desktop-cockpit` + `mobile-companion`): `5.1 s`.
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0 error / 96 files formatted`
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: `Success: no issues found in 33 source files`
  - `pnpm turbo run lint typecheck test`: `9/9 tasks successful`
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: `"ok": true, "total_findings": 0`
  - `gitnexus` (`analyze --index-only` + `detect_changes`): Index refreshed (`1,175 nodes | 1,595 edges | 30 clusters | 38 flows`), `risk_level: "low"`, `affected_count: 0`.

### 3.3 Validation & Test Procedure (5 Layers `AD-17`)
- **Layer 1 — Unit & Property-Based Tests (`pytest` + `hypothesis`, `Vitest`)**:
  - AST hexagonal purity (`domain/` and `ports/` import no framework), `UUIDv7` generation/monotonicity (`hypothesis`), `i18n` error catalog (`fr`/`en`), `structlog` + W3C `trace_id`, `seeder.py`, FastAPI endpoints, Dramatiq idempotency, `@orcia/ui` isolation (zero `next/*`/`zustand`/`@orcia/api-client` imports, zero hex outside `tokens.css`, exclusivity of `--color-human-led-violet` on `HumanLedAnchorCard.tsx`), and recursive `fr.ts`/`en.ts` parity.
- **Layer 2 — Integration Tests (`testcontainers-python`: PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO)**:
  - Real execution of Alembic `0001_story_1_1` (`upgrade` $\rightarrow$ verification of `vector(3)` extension and effective blocking of `UPDATE`/`DELETE` by `orcia_prevent_append_only_mutation()` raising `ERR_APPEND_ONLY_VIOLATION` $\rightarrow$ `downgrade` $\rightarrow$ `upgrade`), validation of `00_verify_db_invariants.py` (`--dry-run` and `--apply`), Redis atomic lock `SET NX EX 900`, and MinIO startup.
- **Layer 3 — API Contract Tests (`export_openapi.py --check` 0-diff + `Schemathesis`)**:
  - `0-diff` synchronization verified between FastAPI OpenAPI 3.1, `packages/api-client/openapi.json`, and `packages/api-client/src/generated/schema.ts`, and `Schemathesis` fuzzing validating RFC 9457 compliance (`application/problem+json` + `trace_id`).
- **Layer 4 — AI Orchestration Tests (`DeterministicCassetteLLM`)**:
  - Deterministic replay (`$0` in CI) by `sha256:<64-hex>` fingerprint, `WAITING_FOR_HUMAN_ARBITRATION` pause in `COACHING` mode, `[ASSUMPTION]` tag in `FAST_PATH` mode, and `ModelOrthogonalityViolationError` rejection (`AD-10`) when `evaluator_model_family == executor_model_family`.
- **Layer 5 — E2E & Multi-Viewport Tests (`@playwright/test` Desktop `1440x900` & Mobile `390x844`)**:
  - Rendering of the Direction C 3-column, 7-module shell in French by default, Sidebar collapse via `[`, Assistant Dock collapse via `]`, dynamic `FR -> EN` switching, and Mobile Companion tab bar.
