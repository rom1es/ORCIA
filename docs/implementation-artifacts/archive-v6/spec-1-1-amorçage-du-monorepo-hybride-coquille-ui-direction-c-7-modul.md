---
title: 'Story 1.1: Hybrid Monorepo Bootstrap, Direction C UI Shell (7 Modules) & 5-Layer Test Foundation'
type: 'feature'
created: '2026-10-25'
status: 'done'
route: 'dispatch'
baseline_commit: 'cf02b63358e933e77a641f26262410a39c0bc840' # pragma: allowlist secret
review_loop_iteration: 0
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/docs/implementation-artifacts/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The ORCIA repository currently contains only planning artifacts; the team does not yet have the executable TypeScript/Python hybrid monorepo, containerized infrastructure, automatic OpenAPI 3.1 client generation, 7-module Direction C visual shell, or 5-layer test harness.

**Approach:** Initialize the hybrid monorepo (`pnpm` + `Turborepo` on the TypeScript side and `.venv` on the Python side) comprising `packages/orcia-core` (hexagonal core of the 8 domains, `UUIDv7`, `structlog`, `DeterministicCassetteLLM`), `apps/api` (FastAPI `0.143` with localized RFC 9457 error envelope and `trace_id` propagation), `apps/worker` (Dramatiq `2.2`), `packages/api-client` (SDK generated with `0-diff` from OpenAPI 3.1), `packages/ui` (`@orcia/ui` — dedicated Design System library grouping Direction C CSS Design Tokens and all pure UX/UI components: `AppShell`, `GlobalSidebar`, `ScopeSwitcher`, `AssistantDock`, primitives), `apps/web` (Next.js App Router assembling the 7 routes, the `fr`/`en` `i18n` dictionary, and `@orcia/ui`), `infra/docker/docker-compose.yml` (PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO), Alembic revision `0001`, and the 5-layer test suite ($\ge 90\%$ coverage).

## Boundaries & Constraints

**Always:**
- Run all Python commands via `.venv/bin/` (`python`, `pytest`, `ruff`, `mypy`, `alembic`).
- Preserve the hexagonal purity of `packages/orcia-core/src/orcia_core/domain` and `ports` (no `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, or `litellm` imports).
- Place **all** UX/UI components and Direction C CSS tokens in the dedicated Design System library `packages/ui` (`@orcia/ui`), strictly decoupled from `next/*` and `@orcia/api-client` (controlled components receiving their `i18n` labels and callbacks via typed props).
- Return an **RFC 9457 Problem Details** envelope (`application/problem+json`) including an invariant machine `error_code`, W3C OpenTelemetry `trace_id`, and localized `title`/`detail` messages (`fr` by default, `en` supported via `Accept-Language`).
- Use exclusively the Direction C semantic CSS tokens defined in `packages/ui/src/styles/tokens.css` (zero hardcoded hex colors in `.tsx` components; reserve `#6D28D9` `human-led-violet` for `HumanLedAnchorCard`) and the typed `i18n` dictionary (`apps/web/src/i18n/locales/{fr,en}.ts`, French by default, zero hardcoded UI string literals in JSX).
- Keep each source file under `300–400` lines and guarantee unit test coverage $\ge 90\%$.

**Never:**
- Never manually edit `packages/api-client/src/generated/`.
- Never import `next/*`, `zustand`, or `@orcia/api-client` inside `packages/ui`.
- Never use SQLite or Redis mocks for database integration tests (use `testcontainers-python`).
- Never add a third-party dependency absent from `ARCHITECTURE-SPINE.md` (`lint_spine.py` must return `0 findings`).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| API Health & `trace_id` Propagation | `GET /api/v1/health` with or without `traceparent` / `X-Trace-Id` header | `HTTP 200` with `status: "ok"`, `version`, and valid `X-Trace-Id` header (32 hex) | N/A |
| RFC 9457 Error Envelope & `i18n` Localization | Request on non-existent route or `OrciaDomainError` exception with `Accept-Language: fr` or `en` | `HTTP 403/404/422` `application/problem+json` containing `type`, localized `title`/`detail` (`Content-Language: fr\|en`), `status`, invariant `error_code`, and `trace_id` | Automatic `structlog` correlation with `trace_id`; fallback to `fr` if locale is unknown |
| `@orcia/ui` Design System, `i18n` & Shortcuts | Render `AppShell` (`@orcia/ui`) in `apps/web` Desktop (`1440x900`), toggle `fr`/`en` locale, and press keys `[`, `]`, and `Ctrl+W`/`⌘W` | Displays the 3 columns (`Sidebar 235px`, `Canvas 1fr`, `Dock 360px`), the 7 modules via the `i18n` dictionary (`fr` by default), Sidebar collapse to `68px` via `[`, Dock collapse via `]`, and Scope Switcher opening via `⌘W` | Ignore `[` and `]` when focus is inside an `input`/`textarea` field |
| `0-diff` OpenAPI Contract | Run `scripts/export_openapi.py` then check for drift | `packages/api-client/openapi.json` and `src/generated/schema.ts` synchronized (`0 diff`) | Contract test fails if schema diverges |

</frozen-after-approval>

## Code Map

- `package.json`, `pnpm-workspace.yaml`, `turbo.json`, `tsconfig.base.json` -- Root configuration for the TypeScript monorepo (`pnpm` + `Turborepo`).
- `pyproject.toml` -- Root Python configuration (`.venv`, `ruff`, `mypy --strict`, `pytest`, `coverage >= 90%`).
- `infra/docker/docker-compose.yml` -- PostgreSQL 18 + `pgvector 0.8.7`, Redis `7.4.2`, and MinIO containers.
- `infra/migrations/alembic.ini`, `infra/migrations/env.py`, `infra/migrations/versions/0001_story_1_1_foundation_extensions.py` -- Asyncio Alembic foundation, `vector` extension, and PostgreSQL *Append-Only* trigger `orcia_prevent_append_only_mutation()`.
- `infra/scripts/maintenance/00_verify_db_invariants.py` -- Reference maintenance script with mandatory `--dry-run` mode.
- `packages/orcia-core/src/orcia_core/` -- Hexagonal core (8 bounded domains, `domain/identifiers.py` `UUIDv7`, `domain/exceptions.py` with `fr`/`en` `i18n` catalog, `schemas/problem_details.py`, `schemas/shell.py`, `ports/llm_port.py`, `testing/cassette_llm.py`, `observability/logging.py`, `bootstrap/seeder.py`).
- `apps/api/src/orcia_api/` -- FastAPI application (`main.py`, `trace_id` middleware, `Accept-Language`-localized RFC 9457 handler, `/api/v1/health` and `/api/v1/navigation/shell` routes, OpenAPI 3.1 export).
- `apps/worker/src/orcia_worker/broker.py` -- Redis Dramatiq worker and idempotent `system_ping_actor`.
- `packages/api-client/` -- TypeScript client generated from OpenAPI 3.1 (`openapi.json`, `src/generated/schema.ts`, `src/index.ts`).
- `packages/ui/` (`@orcia/ui`) -- Dedicated Design System library (`src/styles/tokens.css`, `src/primitives/StatusBadge.tsx`, `src/primitives/HumanLedAnchorCard.tsx`, `src/shell/AppShell.tsx`, `src/shell/GlobalSidebar.tsx`, `src/shell/ScopeSwitcher.tsx`, `src/shell/AssistantDock.tsx`, `src/index.ts`, Vitest isolation and component unit tests).
- `apps/web/` -- Next.js 16 application assembling `@orcia/ui`, the `i18n` dictionary (`src/i18n/{types.ts,index.tsx,locales/fr.ts,locales/en.ts}`), and the 7 module routes (`src/app/`), with Vitest & Playwright E2E tests.
- `docs/implementation-artifacts/tech-lead-reports/1-1-amorçage-du-monorepo-hybride-coquille-ui-direction-c-7-modul-tech-lead-report.md` -- Persistent Tech Lead report (Sections 1 & 2 drafted, Section 3 to be finalized after tests).

## Tasks & Acceptance

**Execution:**
- [x] `pyproject.toml`, `package.json`, `pnpm-workspace.yaml`, `turbo.json`, `tsconfig.base.json` -- Create the root manifests of the hybrid monorepo and install dependencies in `.venv` and `pnpm` -- Establish execution and verification tooling (`AR-1`).
- [x] `infra/docker/docker-compose.yml`, `infra/migrations/`, `infra/scripts/maintenance/00_verify_db_invariants.py` -- Configure PostgreSQL 18 + `pgvector`, Redis 7.4, MinIO, Alembic migration `0001` (`vector` extension + *Append-Only* trigger), and `--dry-run` maintenance script -- Provide persistent infrastructure and migration foundation (`AR-2`).
- [x] `packages/orcia-core/src/orcia_core/` -- Implement the hexagonal skeleton of the 8 domains, `UUIDv7`, business exceptions with `fr`/`en` `i18n` catalog, Pydantic v2 contracts (`ProblemDetails`, `ShellNavigationResponse`), `structlog` + `trace_id`, `DeterministicCassetteLLM`, and `seeder.py` -- Guarantee domain purity and observability (`AD-1`, `AD-17`, `NFR-OBS-1`).
- [x] `apps/api/src/orcia_api/`, `apps/worker/src/orcia_worker/`, `packages/api-client/` -- Implement FastAPI (`/api/v1/health`, `/api/v1/navigation/shell`, `trace_id` middleware, `Accept-Language`-localized RFC 9457 handler), the Dramatiq worker, and the `0-diff` SDK generator for `packages/api-client` -- Ensure end-to-end typed contract (`AD-1`, `NFR-OBS-1`).
- [x] `packages/ui/` (`@orcia/ui`) & `apps/web/` -- Implement the isolated Design System library `packages/ui` (Direction C `tokens.css`, `AppShell`, `GlobalSidebar`, `ScopeSwitcher` `⌘W`, `AssistantDock`, `StatusBadge`, `HumanLedAnchorCard`, `[` and `]` shortcuts) then integrate it into `apps/web` with the typed `i18n` dictionary (`fr`/`en`, default `fr`) and the 7 routes -- Deliver the decoupled Direction C Design System and web application (`UX-DR1`, `UX-DR2`).
- [x] `tests/`, `packages/ui/src/__tests__/` & `apps/web/src/__tests__/` -- Implement and run the 5 test layers (`pytest` + `hypothesis` $\ge 90\%$, `testcontainers` PG18/Redis/MinIO, `0-diff` OpenAPI contract + `Schemathesis`, `DeterministicCassetteLLM`, `Vitest` on `@orcia/ui` + `apps/web` including isolation audit and `fr`/`en` `i18n` parity & `@playwright/test`), refresh GitNexus, and complete Section 3 of the Tech Lead report -- Validate the foundation 100% (`AD-17`, `NFR-TEST-1`).

**Acceptance Criteria:**
- Given the initialized monorepo, when running `.venv/bin/ruff check .`, `.venv/bin/mypy --strict`, and `.venv/bin/pytest --cov=packages/orcia-core --cov-fail-under=90`, then all checks pass with `0` errors and coverage $\ge 90\%$.
- Given the Pydantic v2 schemas of `apps/api`, when the OpenAPI generation script is executed, then `packages/api-client` is generated with `0 diff` and every API error returns an RFC 9457 envelope equipped with an invariant `error_code`, a W3C OpenTelemetry `trace_id`, and localized messages (`fr` by default or `en` via `Accept-Language`).
- Given the Design System library `packages/ui` (`@orcia/ui`) and the `apps/web` application, when the Direction C shell is rendered on Desktop (`1440x900`) and Mobile (`390x844`), then `packages/ui` contains no `next/*` or `@orcia/api-client` imports and no hex colors outside `tokens.css`, and the typed `i18n` dictionary (`fr`/`en` with French default), Scope Switcher `⌘W`, 7 Global Menu modules, and side panel collapsing (`[`, `]`) function in compliance with `UX-DR1` and `UX-DR2`.

## Implementation Notes

- Unit coverage `packages/orcia-core`: `99.22%` (`14/14` `pytest` tests passed including `hypothesis`, `testcontainers` PG18 + `pgvector` / Redis 7.4 / MinIO, `Schemathesis`, and `DeterministicCassetteLLM`).
- TypeScript checks (`pnpm turbo run lint typecheck test`): `9/9` Turborepo tasks succeeded (`10/10` `Vitest` tests on `@orcia/api-client`, `@orcia/ui`, `@orcia/web`).
- Playwright E2E tests (`pnpm --filter @orcia/web test:e2e`): `2/2` projects succeeded (`desktop-cockpit` `1440x900` and `mobile-companion` `390x844`).

## Spec Change Log

## Review Triage Log

| ID | Layer | Location | Verdict | Route | Evidence & Triage Decision |
|---|---|---|---|---|---|
| VG-1 | `verification-gap` | `packages/ui/src/__tests__/shell.test.tsx`, `apps/web/src/__tests__/i18n-and-shell.test.tsx` | `medium` | `patch` | Pre-verified gap: `onSelectModule` click and non-`/cockpit` pathname resolution (`resolveModuleFromPathname`) were not asserted in unit/E2E tests. |
| VG-2 | `verification-gap` | `apps/web/src/components/ShellContainer.tsx`, `apps/web/src/__tests__/i18n-and-shell.test.tsx` | `medium` | `patch` | Pre-verified gap: selecting a `READ_ONLY_OBSERVER` scope via `ScopeSwitcher` (`⌘W`) inside `ShellContainer` and verifying `sidebar-access-mode-badge` updates was not asserted. |
| VG-3 | `verification-gap` | `packages/api-client/src/__tests__/client.test.ts` | `medium` | `patch` | Pre-verified gap: `getShellNavigation` URL/query construction (`?scope_id=...` vs no query) and `200 OK` payload resolution were not asserted on `mockFetch`. |
| VG-4 | `verification-gap` | `packages/ui/src/__tests__/shell.test.tsx` | `medium` | `patch` | Pre-verified gap: `AssistantDock` prompt submission (`onSubmitAssistantPrompt` + input reset) and `mobile-tab-*` click state switching were not asserted. |
| VG-5 | `verification-gap` | `tests/unit/test_orcia_core_and_api.py` | `high` | `patch` | Pre-verified gap: `TraceContextMiddleware` extraction of W3C `traceparent` and `X-Workspace-Id` headers was unit-tested on helper functions but not via an HTTP request to `/api/v1/health`. |
| VG-6 | `verification-gap` | `tests/unit/test_orcia_core_and_api.py` | `medium` | `patch` | Pre-verified gap: `system_ping_actor` invocation did not assert state mutation on `default_ping_registry` and `configure_broker(use_stub=False)` was not exercised. |
| VG-7 | `verification-gap` | `tests/contract/test_openapi_contract.py`, `apps/api/src/orcia_api/routers/{health,shell}.py` | `high` | `patch` | Pre-verified gap: `_check_operation` in `test_schemathesis_openapi_contract_compliance` did not call `case.validate_response(response)`. |
| BH-1 / EC-3 | `blind-hunter`, `edge-case-hunter` | `packages/orcia-core/src/orcia_core/domain/exceptions.py:108-122` | `medium` | `patch` | Verified: `resolve_locale` iterated `Accept-Language` tokens without sorting by `;q=` quality weight or skipping `q=0`. |
| BH-2 / EC-1 / VG-O1 | `all` | `apps/api/src/orcia_api/middleware/trace_and_error.py:61-83,106-115` | `medium` | `patch` | Verified: `handle_domain_error` did not forward `exc.instance` to `build_problem_response`, overwriting custom domain error `instance` values with `request.url.path`. |
| BH-3 / EC-2 | `blind-hunter`, `edge-case-hunter` | `apps/api/src/orcia_api/middleware/trace_and_error.py:117-133` | `medium` | `patch` | Verified: `handle_http_exception` mapped non-403/404 4xx `StarletteHTTPException` to `ERR_INTERNAL_SERVER_ERROR` instead of a 4xx validation/client error code and dropped string `exc.detail`. |
| BH-4 | `blind-hunter` | `apps/api/src/orcia_api/middleware/trace_and_error.py:147-154` | `low` | `patch` | Verified: `handle_unexpected_error` did not log the underlying exception type/message before returning the 500 ProblemDetails response. |
| BH-5 / EC-5 / VG-O2 | `all` | `apps/web/src/components/ShellContainer.tsx:55-58` | `medium` | `patch` | Verified: `selectedModuleOverride` was not reset when `pathname` changed, which would leave `activeModuleKey` stale on browser Back/Forward navigation. |
| BH-6 / EC-6 | `blind-hunter`, `edge-case-hunter` | `apps/web/src/components/ModuleWorkspaceView.tsx:10` | `low` | `patch` | Verified: `useState(dictionary.humanAnchor.defaultValue)` kept the initial French default string when switching locale to English unless derived from `customAnchorText ?? dictionary.humanAnchor.defaultValue`. |
| BH-7 | `blind-hunter` | `apps/web/src/components/ShellContainer.tsx` | `false` | `reject` | Refuted: `apps/web` renders standalone in `next dev` / Playwright without requiring a separate live FastAPI process on port 8000; `@orcia/api-client` is verified by contract and client unit tests. |
| BH-8 / EC-8 / VG-O3 | `all` | `packages/ui/src/shell/AppShell.tsx`, `packages/ui/src/styles/tokens.css` | `medium` | `patch` | Verified: responsive CSS classes for `.orcia-app-shell` on `@media (max-width: 768px)` and `data-active-mobile-tab` attribute on `AppShell` prevent mobile horizontal overflow. |
| BH-9 | `blind-hunter` | `packages/ui/src/shell/AppShell.tsx:63-81` | `low` | `patch` | Verified: pressing `Escape` when `ScopeSwitcher` dialog is open did not close `scopeSwitcherOpen`. |
| BH-10 / EC-7 | `blind-hunter`, `edge-case-hunter` | `packages/api-client/src/index.ts:50-54` | `medium` | `patch` | Verified: `await response.json()` on a non-JSON error body throws `SyntaxError` instead of falling back to a synthetic `ProblemDetails` inside `OrciaProblemError`. |
| BH-11 | `blind-hunter` | `apps/web/playwright.config.ts:6-10` | `false` | `reject` | Refuted: `fs.existsSync(cachedChromePath) ? cachedChromePath : undefined` already falls back to `undefined` (Playwright default) when the local Linux cache path is absent. |
| BH-12 | `blind-hunter` | `apps/worker/src/orcia_worker/broker.py:65` | `low` | `patch` | Verified: defaulting `ORCIA_WORKER_STUB_BROKER` to `"0"` when `REDIS_URL` is set ensures production workers use `RedisBroker` automatically while unit tests without `REDIS_URL` use `StubBroker`. |
| BH-13 | `blind-hunter` | `packages/orcia-core/src/orcia_core/bootstrap/seeder.py:55-82` | `low` | `reject` | Rejected per low-severity rule: `UpsertSpec` explicitly separates `conflict_columns` and `value_columns` by contract. |
| EC-4 | `edge-case-hunter` | `packages/orcia-core/src/orcia_core/observability/logging.py:42-48` | `low` | `patch` | Verified: `resolve_or_create_trace_id` checked `trace_id != '0'*32` but did not reject all-zero `parent-id` (`match.group(2) != '0'*16`) per W3C Trace Context. |

## Verification

**Commands:**
- `.venv/bin/ruff check . && .venv/bin/ruff format --check .` -- expected: `0 errors`
- `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker` -- expected: `Success: no issues found`
- `.venv/bin/pytest --cov=packages/orcia-core --cov-fail-under=90` -- expected: `all tests pass, coverage >= 90%`
- `pnpm turbo run lint typecheck test` -- expected: `all packages (@orcia/api-client, @orcia/ui, @orcia/web) pass`
- `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` -- expected: `"ok": true, "total_findings": 0`
