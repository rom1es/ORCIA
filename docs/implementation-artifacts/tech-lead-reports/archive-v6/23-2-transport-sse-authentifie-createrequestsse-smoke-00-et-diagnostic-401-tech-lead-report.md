# Story 23.2 — Unified Authenticated SSE Transport (`createRequestSse`), `00-stack-smoke` Alignment (#3/#4) & Expired Session `401` Diagnostic (`P0-UX-1`)

- **Date**: 2026-11-19
- **Story / Sprint Key**: `23-2-transport-sse-authentifie-createrequestsse-smoke-00-et-diagnostic-401` (`Epic 23` — Wave 0 `P0`)
- **Capability(ies)**: `CAP-004`, `CAP-040`, `CAP-071`, `CAP-074`, `CAP-075`, `CAP-160` — classification: `feature` + `ux` + `hygiene` (`REM23-02`, `REM23-03`, `REM23-04` / `ARCH23-02`, `ARCH23-03`, `P0-UX-1`, `P2-UX-11`)
- **Author / Context**: `22.10-impl` (Winston × Sally — Epic 23 pre-implementation). Fixes the **`3` direct `HTTP 401` failures** measured before the `resetDay0()` cascade (`00-stack-smoke` #3/#4, `02-assistant` #7), eliminates the two sibling flaws on `/trace-stream` (`12-epic16`) and `/events/stream` (`04-multi-actor`), and replaces the misleading error blaming the AI model on `HTTP 401` with an actionable critical banner (`Se reconnecter →`).
- **Associated Commits**: `Pending implementation (initialized by Story 22.10)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **E2E Evidence & Screenshots (`e2e-campaign-epic-22`)**:
  1. **`00-stack-smoke.spec.ts` #3 & #4 (`REM23-02` / `ARCH23-02`)**: under `ORCIA_ENV="e2e"` (`e2e_stack_config.py#L76`), `PERSONA_IMPERSONATION_ENVIRONMENTS` forbids impersonation; direct requests `apiGet(request, "/api/v1/sources/inspect-lines...")` (`L34-L70`) and `apiPost(request, "/api/v1/executions/reflexive")` (`L72-L141`) fired right after `resetDay0()` (`0` users, no Bearer `token`) legitimately receive **`HTTP 401`** instead of `200`.
     - Screenshots: [`#3 failed.png`](../e2e-campaign-epic-22/screenshots/00-stack-smoke/desktop-cockpit--story-16-1-l-inspection-chirurgicale-l1-40-retourne-40-lignes-badge-y-et-bloque-en-rfc-9--failed.png), [`#4 failed.png`](../e2e-campaign-epic-22/screenshots/00-stack-smoke/desktop-cockpit--story-16-2-moteur-reflexif-asyncio-survie-f5-waiting-write-preview-approbation-writeprev--failed.png).
  2. **`02-assistant-streaming-and-folders.spec.ts` #7 (`REM23-03` / `ARCH23-03`)**: while `#8` and `#9` (REST via `createRequestJson`) succeed with `Authorization: Bearer`, `streamAssistantTurnSse` (`packages/api-client/src/domains/bootstrapAndOntology.ts#L358-L370`) calls `fetch` directly without `defaultAccessTokenProvider?.()`, triggering **`HTTP 401`** on `POST /api/v1/assistant/three-speed/stream` (`assistant_workspace.py#L230-L245`, `CurrentUserDep`).
     - Sibling bug identified in static audit: `apps/web/src/features/shared/useReflexiveExecutionController.ts#L127-L131` also calls `fetch(streamUrl)` without `Bearer` on `GET /api/v1/executions/{execution_id}/trace-stream` (`executions_trace.py#L212`, `resolve_request_user`).
     - Symmetric flaw: `apps/web/src/components/useWorkspaceEventsSse.ts#L31-L32` (`79` L) uses `new EventSource("/api/v1/events/stream?...")` (without a `Bearer` header) against `apps/api/src/orcia_api/routers/inbox_and_leases.py#L267-L286`, which omits `resolve_request_user` and `_enforce_inbox_workspace_guard`.
  3. **Critical UX Diagnostic (`REM23-04` / `P0-UX-1`, `P2-UX-11`)**: on `HTTP 401` in `#7`, `useAssistantStreamingTurn.ts#L315-L328` displays in an amber banner:
     `⚠ Impossible d'obtenir une réponse de Mon Assistant (HTTP 401 Unauthorized). Vérifiez que le modèle IA configuré est bien démarré.`
     — wrongly blaming the AI provider, exposing a raw HTTP code, offering no `Se reconnecter →` button, and exhibiting low amber contrast ([`#7 failed.png`](../e2e-campaign-epic-22/screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-tour-d-assistant-traverse-le-navigateur-l-api-et-la-cassette-llm-0-et-affiche-une-rep--failed.png)).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `useAssistantStreamingTurn` (`apps/web/src/features/inbox/useAssistantStreamingTurn.ts`): `impactedCount: 549`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 340`, `d=2: 163`, `d=3: 46`, `processes_affected: 175`, `modules_affected: 20`.
  - `resolve_request_user` (`apps/api/src/orcia_api/dependencies.py` / auth helpers): `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`.
  - `streamAssistantTurnSse`, `createRequestJson`, `useReflexiveExecutionController`, `useWorkspaceEventsSse`: affected by GitNexus index drift (`commitsBehind: 2`, file nodes / pointers with `0` callers `UNKNOWN`); full tracing performed via direct inspection (`read_file`) of call sites in `packages/api-client/src/helpers.ts`, `bootstrapAndOntology.ts`, `useReflexiveExecutionController.ts`, `useWorkspaceEventsSse.ts`, and `inbox_and_leases.py`.
- **DRY Refactoring & File Size Control (`> 300–400` L)**:
  - **Mandatory split of `packages/api-client/src/domains/bootstrapAndOntology.ts` (`472` lines > `400` L)**: extract the assistant SSE / streaming domain into `packages/api-client/src/domains/assistantStreaming.ts` (`< 200` L) and re-export from `domains/index.ts` without breaking the public surface of `@orcia/api-client`.
  - **Single `createRequestSse(options)` helper in `packages/api-client/src/helpers.ts`**: replicate the exact mechanics of `createRequestJson` (`L78-L130`: `defaultAccessTokenProvider?.()` injection, `options.baseUrl`, `credentials: "include"`, `Accept-Language`, single-flight refresh on `401` if a `refresh` cookie exists, `application/problem+json` parsing → `OrciaProblemError`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No PostgreSQL 18 migration required in Story 23.2.

### 2.2 Core Domain, Auth & SSE Guardrails (`packages/orcia-core/`)
- Keep `ORCIA_ENV="e2e"` strictly fail-closed in `packages/orcia-core/src/orcia_core/permissions/service.py#L100-L109,L197-L202` (`PERSONA_IMPERSONATION_ENVIRONMENTS = frozenset({"local", "test"})`) — **zero** relaxation or security bypass.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
1. **`apps/api/src/orcia_api/routers/inbox_and_leases.py#L267-L295` (`GET /api/v1/events/stream`)**:
   - Protect the SSE endpoint with `resolve_request_user` and `_enforce_inbox_workspace_guard` (`HTTP 401` rejection without a valid Bearer token under `ORCIA_ENV="e2e"` / prod, and `403` workspace membership check if out of scope).
   - Verify `< 500 ms` responsiveness for SSE events published after mutation / claim.
2. **`packages/api-client/src/helpers.ts` (`createRequestSse`)**:
   - Create `createRequestSse(options)` (`method`, `path`, `body`, `headers`, `signal`, `token`) injecting `Authorization: Bearer ...` via `defaultAccessTokenProvider?.()` (or `options.token`), `credentials: "include"`, `Accept: "text/event-stream"`, `Accept-Language`.
   - On `!response.ok`, parse the RFC 9457 envelope (`application/problem+json`) into `OrciaProblemError` (with a single session refresh attempt on `401` consistent with `createRequestJson`), without ever hiding errors behind a silent `catch`.
   - Add `streamReflexiveExecutionTraceSse` for `GET /api/v1/executions/{execution_id}/trace-stream` and migrate `streamAssistantTurnSse` into the split file `domains/assistantStreaming.ts` (bringing `bootstrapAndOntology.ts` below `< 350` L).
   - Sync `pnpm --filter @orcia/api-client generate` (`0-diff` OpenAPI).

### 2.4 UI & Experience (`apps/web/`, `packages/ui/`)
1. **SSE Migration in `apps/web`**:
   - [`apps/web/src/features/shared/useReflexiveExecutionController.ts#L127-L131`](../../../apps/web/src/features/shared/useReflexiveExecutionController.ts#L127-L131): replace raw `fetch(streamUrl)` with `streamReflexiveExecutionTraceSse` (`@orcia/api-client`).
   - [`apps/web/src/components/useWorkspaceEventsSse.ts#L31-L32`](../../../apps/web/src/components/useWorkspaceEventsSse.ts#L31-L32): replace `new EventSource(...)` with a `fetch` + `ReadableStream` stream via `createRequestSse` (`AbortController`, bounded reconnection with backoff on transient errors, stop and alert on `401`/`403`).
2. **UX Fix `P0-UX-1` / `P2-UX-11` in `useAssistantStreamingTurn.ts#L315-L328` & `fr.ts`/`en.ts`**:
   - Inspect `OrciaProblemError` (`status` / `error_code`):
     - If `status === 401 || status === 403`: display a critical alert (`role="alert"`, error variant `stale-danger` with WCAG AA contrast `>= 4.5:1`) in business French without raw HTTP codes (`Votre session a expiré ou doit être renouvelée pour continuer la conversation.`) + action button **`Se reconnecter →`** pointing to `/login`.
     - Reserve the AI service unavailability message for `502`/`503`/`504` codes or provider network failures, with an appropriate contextual action.
3. **E2E Alignment `apps/web/e2e/00-stack-smoke.spec.ts#L34-L141` (`#3` & `#4`)**:
   - In `#3` (`Story 16.1`) and `#4` (`Story 16.2`), explicitly verify that the Day 0 anonymous call receives **`HTTP 401`** (`ORCIA_ENV="e2e"` fail-closed proof), then create/authenticate the first administrator (`createFirstAdminAndGetBearerToken` / `createFirstAdminViaUi`) and pass `{ token }` to authenticated `apiGet` / `apiPost` + SSE stream calls.

### 2.5 Impact Analysis on the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python) & Layer 1b (TS Vitest)**:
  - `@orcia/api-client` tests on `createRequestSse` (`Bearer` injection, `Accept-Language`, `401` refresh, throwing `OrciaProblemError`).
  - `@orcia/web` tests (`useAssistantStreamingTurn`, `useReflexiveExecutionController`, `useWorkspaceEventsSse`) verifying `role="alert"` rendering with the `Se reconnecter →` button on `401` (zero AI model blame, zero raw HTTP code) and `503` on AI failure.
- **Layer 2 (PG18 Vertical Integration `tests/integration/`)**:
  - Composition Root `create_app()` test: `GET /api/v1/events/stream` rejects `401` without `Bearer`, `403` outside workspace, and streams events `< 500 ms` with a valid token; `POST /api/v1/assistant/three-speed/stream` with `DeterministicCassetteLLM`.
- **Security Layer (`tests/security/`)**:
  - Fail-closed verification of `/api/v1/events/stream`, `/api/v1/sources/inspect-lines`, and `/api/v1/executions/reflexive` under `ORCIA_ENV="e2e"`.
- **Layer 5 (Targeted Playwright E2E)**:
  - `00-stack-smoke.spec.ts` (`#1`–`#4`), `02-assistant-streaming-and-folders.spec.ts` (`#7`–`#9`), `04-multi-actor-claim-sse.spec.ts`, and `12-epic16-reflexive-trace-and-line-inspector.spec.ts` 100% green on Desktop + Mobile (`> 0` verified with `23.1`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/api-client/src/helpers.ts` | Modification | Added `createRequestSse`, `registerDefaultAccessTokenRefreshedHandler`, and a shared single-flight lock on `POST /api/v1/auth/refresh` (`createRequestJson` / `createRequestBinary` / `createRequestSse`): injection of `Authorization: Bearer`, `Accept-Language`, `Accept: text/event-stream`, `credentials: "include"`, single session refresh attempt on `401` with no infinite loop or concurrent storm, RFC 9457 parsing (`OrciaProblemError`). |
| `packages/api-client/src/domains/bootstrapAndOntology.ts` + `assistantStreaming.ts` + `index.ts` + `openapi.json` | Refactoring / Creation | Extracted SSE/streaming domain into `assistantStreaming.ts` (`streamAssistantTurnSse`, `streamReflexiveExecutionTraceSse`, `streamWorkspaceEventsSse`); public export via `index.ts` and OpenAPI resync. |
| `apps/api/src/orcia_api/routers/inbox_and_leases.py` + `workspace_leases.py` | Refactoring / Modification | Extracted `/resource-leases/*` endpoints into `workspace_leases.py`; protected `GET /api/v1/events/stream` with `resolve_request_user`, `sync_evaluator_topology_from_pg`, and `_enforce_inbox_workspace_guard` (`401` anonymous under `ORCIA_ENV="e2e"`, `403` out of scope). |
| `apps/web/src/components/{useWorkspaceEventsSse.ts,OrciaRootErrorBoundary.tsx,useShellAutonomousSupervision.ts,platformSetupGovernanceActions.ts}`, `main.tsx`, `stores/authSessionStore.ts` | Modification / Creation | Replaced `EventSource` with `streamWorkspaceEventsSse` (`createRequestSse` + Bearer + bounded backoff + stop on `401`/`403`) without aborting on `accessToken` rotation, wired `registerDefaultAccessTokenRefreshedHandler`, added `platformSetupGovernanceActions` guard, and extracted `OrciaRootErrorBoundary` (`role="alert"`, `data-testid="orcia-root-error-boundary"`). |
| `apps/web/src/features/shared/useReflexiveExecutionController.ts` | Modification | Replaced raw `fetch(streamUrl)` with `streamReflexiveExecutionTraceSse` (`createRequestSse` + Bearer). |
| `apps/web/src/features/inbox/{assistantBackgroundStreamStore.ts,useAssistantStreamingTurn.ts,useInboxPanelController.ts,index.tsx}` + `i18n/locales/assistant_labels.ts` | Modification | `classifyAssistantStreamError` classification (`401`/`403` → `auth_expired` without raw HTTP code or LLM blame; `502`/`503`/`504`/network → `ai_unavailable`) and `onReconnect` wiring (session reset + navigation to `/login`). |
| `packages/ui/src/{index.ts,primitives/AssistantActiveStreamContent.tsx,AssistantSpeedSelectorAndStreamView.tsx,AssistantSpeedSelectorTypes.ts}` | Modification | Critical banner `role="alert"` (`data-testid="assistant-error-banner"`, `.orcia-ds-alert-error`) and `assistant-error-reconnect-btn` button (`Se reconnecter →`). |
| `apps/web/e2e/{00-stack-smoke.spec.ts,04-multi-actor-claim-sse.spec.ts,support/firstAdmin.ts}` + `src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Modification | Fail-closed alignment in `00-stack-smoke` (anonymous `401` verified before admin creation + Bearer calls) and `04-multi-actor-claim-sse` (Bearer-authenticated `openSseStream` + anonymous `401` proof) + `docs/product/capabilities.yaml`. |
| `packages/api-client/src/__tests__/request-sse.test.ts`, `packages/ui/src/__tests__/story-23-2-assistant-error-banner.test.tsx`, `apps/web/src/__tests__/{story-23-2-sse-auth-and-error-banner.test.tsx,i18n-and-shell.test.tsx}` | Creation / Modification | Layer 1b: `createRequestSse` tests (Bearer, `Accept-Language`, shared single-flight lock `/auth/refresh` on `401` + failure reset, `OrciaProblemError`), UI alert `401`/`503`, `useWorkspaceEventsSse` survival across token refresh, `OrciaRootErrorBoundary`, `useReflexiveExecutionController`, and `/login` navigation. |
| `tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py`, `tests/security/test_story_23_2_sse_e2e_fail_closed.py`, `tests/unit/test_story_5_1_notifications_claim_and_resource_leases.py` | Creation / Modification | Layer 2 (`testcontainers` PG18 + Redis + real `create_app()` with no override under `ORCIA_ENV="e2e"`) & Security Layer & Layer 1a: `401`/`403`/`200 text/event-stream` on `/events/stream` (including `live=True` mode and sync fallback) and `/assistant/three-speed/stream` (`DeterministicCassetteLLM`), `READ_ONLY_OBSERVER` guards (`X-Orcia-Access-Mode` & `ROLLUP_PARENT`), `POST /tasks/{id}/release` + PG18 SQL proofs. |

### 3.2 Metrics, Quantitative Results & Quality
- **TS Pyramid (`pnpm turbo run lint typecheck test --concurrency=2`)**: **`9/9` tasks green** (`329` tests / `82` files):
  - `@orcia/api-client`: **`20/20` passed** (`3` files including `request-sse.test.ts` `7/7`).
  - `@orcia/ui`: **`112/112` passed** (`27` files including `story-23-2-assistant-error-banner.test.tsx` `2/2`).
  - `@orcia/web`: **`197/197` passed** (`52` files including `story-23-2-sse-auth-and-error-banner.test.tsx` `7/7` and the 5 audits `zero-dead-buttons-and-silent-catches-audit`, `e2e-testids-sync-audit`, `anti-jargon-and-secrets-ui-audit`, `css-class-integrity-audit`, `vitest-transport-fail-closed-openapi`).
- **Python Static Quality & Architecture (`AD-19`)**:
  - `.venv/bin/ruff check . && .venv/bin/ruff format --check .`: **`0` errors**, `1257` formatted files.
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **`0` errors** (`551` source files).
  - `.venv/bin/lint-imports`: **`5` contracts kept, `0` broken** (`597` files, `4289` dependencies).
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff`** (`openapi.json` synchronized).
- **Targeted Coverage (`COVERAGE_CORE=ctrace`, `test_story_5_1` `-k "not test_alembic_0021"` + `test_story_23_2_sse_auth_and_streams_pg18.py`)**:
  - `apps/api/src/orcia_api/routers/inbox_and_leases.py`: **`100 %`** (`108` stmts, `0` miss, `20` branches, `0` partial).
  - `apps/api/src/orcia_api/routers/workspace_leases.py`: **`100 %`** (`28` stmts, `0` miss).
  - Combined total: **`100.00 %`** (`136` stmts, `0` miss; `--cov-fail-under=90` green, `5 passed, 1 deselected` — pre-existing `test_alembic_0021_story_5_1_migration_on_real_postgres18` remains excluded under Python 3.12 / SQLAlchemy `2.1` `_cache_key_cy.py:196` instrumentation).
- **Python Traceability & Registry**:
  - `tests/unit/test_epic22_to_epic23_traceability.py`, `tests/unit/test_capabilities_registry.py`, `tests/security/test_story_23_2_sse_e2e_fail_closed.py`: **`21/21` passed**.

### 3.3 Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a & Python AST Audits**:
  - `tests/unit/test_codebase_architectural_anti_patterns_audit.py` + `test_assistant_and_rag_routes_require_rag_guard_audit.py`: **`7/7` passed**.
  - `tests/unit/test_integration_no_manual_app_state_audit.py` + `test_zero_orphan_sql_adapters_audit.py` + `test_e2e_sql_coverage_audit.py`: **`4/4` passed**.
- **Layer 2 (PG18/Redis Composition Root Integration without override) & Security Layer (`ORCIA_ENV="e2e"`)**:
  - `tests/integration/test_story_23_2_sse_auth_and_streams_pg18.py` + `tests/security/test_story_23_2_sse_e2e_fail_closed.py` + `tests/unit/test_story_5_1_notifications_claim_and_resource_leases.py -k "not test_alembic_0021"`: **`5/5` passed** (`100.00 %` cov.); with `tests/security/test_story_22_3_security_guards.py`: **`6/6` passed** on the combined run.
- **Layer 5 — Mandatory E2E Canary Chain (`ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-canary-23-2`, `--retries=0 --timeout=35000`, `0` hidden fixtures)**:
  - `00-stack-smoke.spec.ts` (`#1`–`#4`, `desktop-cockpit` + `mobile-companion`): **`8/8` passed**.
  - `01-day0-boot-and-f5-persistence.spec.ts` (`desktop-cockpit` + `mobile-companion`): **`4/4` passed**.
  - `02-assistant-streaming-and-folders.spec.ts` (`desktop-cockpit` + `mobile-companion`): **`6/6` passed** (including `DeterministicCassetteLLM` `#7` assistant turn SSE, zero blank screen after single-flight token refresh).
  - `03-human-led-anchor-and-arbitration.spec.ts` (`desktop-cockpit` + `mobile-companion`): **`2/2` passed**.
  - `04-multi-actor-claim-sse.spec.ts`: **`2/2` passed** (`desktop-cockpit`), **`2` skipped** (expected `mobile-companion` skip).
  - `12-epic16-reflexive-trace-and-line-inspector.spec.ts`: **`1/1` passed** (`desktop-cockpit`); **`1` pre-existing `failed`** (`timedOut` on `35s` budget, `36.1s`) in `mobile-companion` at `L28-29` (`ensureCentralWorkspaceVisibleOnMobile` waits for `getByTestId('four-zone-sidebar')` whereas `FourZoneSidebarRail` (`four-zone-sidebar`) is only mounted under `!isMobile` in `FourZoneDirectionCShell.tsx:L254` — outside `23.2` SSE scope, deferred for later prioritization in `Story 23.6`).
  - Canary Chain Total (`26` cases): **`23 passed`, `2 skipped`, `1 failed` (`mobile-companion` `12-epic16`)**, `26` PNG screenshots generated in `/tmp/orcia-e2e-canary-23-2/screenshots/` (`23` `passed`, `2` `skipped`, `1` `timedOut`).
