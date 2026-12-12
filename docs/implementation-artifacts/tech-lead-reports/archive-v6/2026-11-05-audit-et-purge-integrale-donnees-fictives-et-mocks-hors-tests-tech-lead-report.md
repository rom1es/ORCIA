# Tech Lead Implementation Report — Audit & Full Purge of Fictional Data and Mocks Outside Tests (`2026-11-05`)

- **Date**: `2026-11-05`
- **Scope**: `Production Audit & Purge "Zero Mock & Zero Fictional Data" outside tests/`
- **Author**: Tech Lead Agent / Production Integrity & Zero-Mock Auditor
- **Branch**: `feat/zero-mock-zero-fictional-data-production`
- **References**: `AD-10`, `AD-17`, `AD-19`, `DEC-SEED-01`, `Story 12.4`, `GEMINI.md`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business / Technical Context & Problem Statement

Although `Story 12.4` cleaned up the `i18n` dictionaries and the initial React configuration store (`platformSetupStore.tsx`, which starts with empty `[]` arrays), a layer-by-layer production integrity review (`Web/UI`, `API Composition Root`, `Core Domain`, `Maintenance & Seed SQL`) revealed **4 critical remnants of fictional data or test adapters wired by default outside `tests/`**:

1. **Layer 1 — Web Frontend (`apps/web/src/components/`)**:
   - [`ShellContainer.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/ShellContainer.tsx) hardcoded a `DEFAULT_SEARCH_HITS` constant containing 3 fictional results (`hit-folder-1` "Architecture & Integration Folder", `hit-proc-1` "Ticket-to-Tech-Spec Process", `hit-help-1` "Resolve a document freshness alert") statically injected into `<TopHeaderSearchCommand speed1Hits={DEFAULT_SEARCH_HITS} />`. Even on Day 0 with `0` spaces and `0` documents, the `⌘K` palette displayed these 3 fictional entries.
   - [`ontologyFixtures.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/ontologyFixtures.ts) kept orphaned fictional fixtures (`PAY-142`, `payment_order`, `fraud_score`, `tripartite_trace_edges`, `kb_stale_alerts`) in application code (`apps/web/src/`) (`0` imports across the monorepo).
2. **Layer 2 — FastAPI Composition Root (`apps/api/src/orcia_api/dependencies/core_and_lifespan.py`)**:
   - `initialize_app_services()` unconditionally instantiated `DeterministicCassetteLLM()` as the default `app.state.llm_gateway` instead of the production adapter [`LiteLLMAdapter`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py).
3. **Layer 3 — Core Domain (`packages/orcia-core/src/orcia_core/rag/two_speed_search.py`)**:
   - `TwoSpeedFederatedSearchService.__init__` pre-populated its index by default with `candidates: tuple[FederatedSearchCandidate, ...] = DEFAULT_SEARCH_CANDIDATES` (`ws-claims-alpha`, `cand-folder-arch-1`, `cand-proc-spec-1`, `cand-help-cockpit-1`), skewing `GET /api/v1/search` results on a fresh instance.
4. **Layer 4 — Maintenance & SQL Seeding Scripts (`infra/scripts/maintenance/04_backfill_system_bootstrap.py`)**:
   - Script [`04_backfill_system_bootstrap.py`](file:///home/romain/Documents/Projects/ORCIA/infra/scripts/maintenance/04_backfill_system_bootstrap.py) (invoked by `pnpm db:seed`) inserted three fictional users into PostgreSQL 18 (`_REFERENCE_USERS`: `karim.admin@orcia.io`, `marc.lead@orcia.io`, `nadia.dev@orcia.io`), along with associated fictional org units (`DEFAULT_ORG_UNIT_SEEDS`), fictional workspaces (`DEFAULT_WORKSPACE_SEEDS`), bootstrap runs (`DEFAULT_SYSTEM_BOOTSTRAP_RUN_SEEDS`), and onboarding states (`DEFAULT_USER_ONBOARDING_STATE_SEEDS`). Inserting a fake administrator (`karim.admin@orcia.io`) into the `users` table bypassed the Day-0 check (`COUNT(*) FROM users == 0`) and prevented the 1st Administrator creation modal (`Story 9.2` / `Story 12.4`) from opening.

### 1.2 GitNexus Impact Analysis (Executed Pre-Coding)

Queries executed on the `repo: "ORCIA"` graph:
- `gitnexus_query({search_query: "DEFAULT_SEARCH_CANDIDATES TwoSpeedFederatedSearchService DeterministicCassetteLLM", repo: "ORCIA"})`
- `gitnexus_impact({target: "TwoSpeedFederatedSearchService", direction: "upstream", repo: "ORCIA"})`
- `gitnexus_impact({target: "DeterministicCassetteLLM", direction: "upstream", repo: "ORCIA"})`

| Target Symbol / File | Upstream Callers (`upstream`) | Risk Level | Tech Lead Decision |
| :--- | :--- | :--- | :--- |
| `TwoSpeedFederatedSearchService` (`orcia_core/rag/two_speed_search.py`) | `get_two_speed_search_service` (`portal_and_assistant.py`), `execute_two_speed_federated_search` (`routers/portal_and_help.py`), `tests/unit/test_epic_9_story_9_3_two_speed_search.py` | **LOW** (`d=1: 3`, `d=2: 1`) | Replace default `candidates = DEFAULT_SEARCH_CANDIDATES` with `candidates: Sequence[FederatedSearchCandidate] = ()`. Explicitly inject `DEFAULT_SEARCH_CANDIDATES` in HTTP unit test `test_story_9_3_get_api_v1_search_endpoint`. |
| `DeterministicCassetteLLM` (`orcia_core/testing/cassette_llm.py`) | `initialize_app_services` (`core_and_lifespan.py`), `LiteLLMAdapter` (`litellm_adapter.py`), `AgentStepExecutor` (`step_executors.py`), `AssistantAgentService` (`assistant_agent.py`), `AgenticGateService` (`gates/agentic.py`), + unit tests | **HIGH** (`d=1: 18`, 13 in `tests/`) | Wire `LiteLLMAdapter(fallback_cassette=DeterministicCassetteLLM())` by default in `initialize_app_services()` (unless `ORCIA_USE_CASSETTE_LLM=true`), and expose `register()` on `LiteLLMAdapter` (delegated to `fallback_cassette`) along with the `AD-19`-compliant public re-export `from orcia_core.bootstrap import LiteLLMAdapter`. |
| `DEFAULT_SEARCH_HITS` (`apps/web/src/components/ShellContainer.tsx`) | Local to `ShellContainer.tsx` (`speed1Hits`) | **LOW** | Remove `DEFAULT_SEARCH_HITS` and dynamically derive `speed1Hits` from user-created entities (`workspaces`, `catalogItems`, `ontologyConcepts`) in `usePlatformSetup()` (`[]` on Day 0). |
| `apps/web/src/components/ontologyFixtures.ts` | `0` callers across the monorepo | **LOW** | Delete this orphan fixture file containing `PAY-142` fictional data. |
| `04_backfill_system_bootstrap.py` | `pnpm db:seed`, `tests/unit/test_system_bootstrap.py`, `tests/integration/test_real_containers.py` (+ `3_2b`, `3_2c`, `3_2f`) | **MEDIUM** | Remove `_REFERENCE_USERS` (`karim`, `marc`, `nadia`), `DEFAULT_ORG_UNIT_SEEDS`, `DEFAULT_WORKSPACE_SEEDS`, `DEFAULT_SYSTEM_BOOTSTRAP_RUN_SEEDS`, and `DEFAULT_USER_ONBOARDING_STATE_SEEDS` from `04_backfill_system_bootstrap.py` so it only seeds system workflows (`orcia://system/bootstrap/*` + `orcia://system/workflows/assistant-agent`) and reference LLM endpoints (`0` users created). |

### 1.3 Full 5-Layer Audit (Exhaustive Inventory)

| Layer | Audited Scope | Detected Anomalies | Post-Purge Target Status |
| :--- | :--- | :--- | :--- |
| **1. Web & UI** | `apps/web/src/**`, `packages/ui/src/**` | Hardcoded `DEFAULT_SEARCH_HITS` in `ShellContainer.tsx`; orphan file `ontologyFixtures.ts` (`PAY-142`). All `features/*/index.tsx`, `routes/settings.tsx`, `routes/wizards.tsx`, and `platformSetupStore.tsx` screens already start empty (`[]`). | `0` hardcoded fictional data in `apps/web/src/` and `packages/ui/src/`. |
| **2. API Composition Root & Routers** | `apps/api/src/orcia_api/**` | `core_and_lifespan.py:L61` instantiates `DeterministicCassetteLLM()` instead of `LiteLLMAdapter`. | `LiteLLMAdapter` wired by default in `initialize_app_services()` (switches to `DeterministicCassetteLLM` only when `ORCIA_USE_CASSETTE_LLM=true`). |
| **3. Core Domain** | `packages/orcia-core/src/orcia_core/**` | `TwoSpeedFederatedSearchService.__init__` uses `DEFAULT_SEARCH_CANDIDATES` by default. `LiteLLMAdapter` confined to `bootstrap/_internal/litellm_adapter.py` without re-export in `bootstrap/__init__.py`. | `TwoSpeedFederatedSearchService()` starts with `candidates=()` (`0` fictional candidates); `LiteLLMAdapter` publicly re-exported by `orcia_core.bootstrap`. |
| **4. Maintenance & Seed SQL Scripts** | `infra/scripts/maintenance/*.py`, `package.json` | `04_backfill_system_bootstrap.py` (executed by `pnpm db:seed`) inserts 3 fictional users (`karim`, `marc`, `nadia`), fictional OrgUnits/Workspaces, and fictional runs. | `04_backfill_system_bootstrap.py` only inserts system workflows (`6` workflows) and LLM endpoints (`0` users, `0` fictional orgs/workspaces/runs). |
| **5. Workers & Sandbox** | `apps/worker/src/orcia_worker/**`, `infra/sandbox/**` | No fictional data persisted at startup; Dramatiq/DBOS roles exclusively consume PostgreSQL 18 and `domain_events_outbox`. | Compliant (`0` changes required). |

### 1.4 Refactoring Opportunities & File Size Control

- **Strict compliance with `AD-19` (`lint-imports`)**: `apps/api` must never import from `orcia_core.bootstrap._internal.litellm_adapter`. We re-export `LiteLLMAdapter` in `packages/orcia-core/src/orcia_core/bootstrap/__init__.py`.
- **Fallback cassette delegation on `LiteLLMAdapter`**: By adding a `register(prompt_substring, entry)` method on `LiteLLMAdapter` that delegates to its `fallback_cassette` (plus a `registered_keys` property), `LiteLLMAdapter` stays 100% compatible with tests registering deterministic offline entries when `ORCIA_LITELLM_LIVE` is disabled, while remaining the genuine production `LiteLLMAdapter` by default.
- **File size control**:
  - `ShellContainer.tsx`: removed 48 lines of `DEFAULT_SEARCH_HITS` and replaced with a concise `useMemo` deriving search items from configured entities (`workspaces`, `catalogItems`, `ontologyConcepts`).
  - `ontologyFixtures.ts`: complete deletion of dead file (`142` lines removed).
  - `04_backfill_system_bootstrap.py`: slimmed down by `~140` lines by removing `_REFERENCE_USERS` and fictional insertion loops.

---

## 2. Implementation Plan

### 2.1 Data Schema & SQL Maintenance Scripts (`infra/scripts/maintenance/`)

- No Alembic migration required (PostgreSQL 18 schema across the 27 revisions `0001` to `0027` is unchanged).
- In [`infra/scripts/maintenance/04_backfill_system_bootstrap.py`](file:///home/romain/Documents/Projects/ORCIA/infra/scripts/maintenance/04_backfill_system_bootstrap.py):
  - Remove `_REFERENCE_USERS` (`karim.admin@orcia.io`, `marc.lead@orcia.io`, `nadia.dev@orcia.io`).
  - Remove insertion of `DEFAULT_ORG_UNIT_SEEDS`, `_REFERENCE_USERS`, `DEFAULT_WORKSPACE_SEEDS`, `DEFAULT_SYSTEM_BOOTSTRAP_RUN_SEEDS`, and `DEFAULT_USER_ONBOARDING_STATE_SEEDS`.
  - Keep only idempotent seeding of system workflows (`DEFAULT_SYSTEM_BOOTSTRAP_WORKFLOW_SEEDS` + `orcia://system/workflows/assistant-agent` in `catalog_items` and `workflow_definitions`) and LLM endpoints (`DEFAULT_LLM_MODEL_ENDPOINT_SEEDS`), with `bootstrap_runs_count = 0` and `onboarding_states_count = 0` in `SystemBootstrapBackfillReport`.

### 2.2 Hexagonal Core (`packages/orcia-core/`)

- In [`packages/orcia-core/src/orcia_core/rag/two_speed_search.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/rag/two_speed_search.py):
  - Change `TwoSpeedFederatedSearchService.__init__` so `candidates: Sequence[FederatedSearchCandidate] = ()` defaults to empty (`0` pre-populated candidates in production).
- In [`packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py) and [`packages/orcia-core/src/orcia_core/bootstrap/__init__.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/__init__.py):
  - Add `register(prompt_substring: str, entry: CassetteEntry) -> None` and `registered_keys` on `LiteLLMAdapter` (delegating to `self._fallback_cassette`) so offline tests can register scenarios without swapping out `LiteLLMAdapter`.
  - Re-export `LiteLLMAdapter` in `orcia_core.bootstrap.__init__.__all__`.

### 2.3 FastAPI Backend Layer (`apps/api/`)

- In [`apps/api/src/orcia_api/dependencies/core_and_lifespan.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/dependencies/core_and_lifespan.py):
  - Import `LiteLLMAdapter` from `orcia_core.bootstrap`.
  - In `initialize_app_services(app)`: instantiate `LiteLLMAdapter()` by default, and instantiate `DeterministicCassetteLLM()` directly only when the explicit environment variable `ORCIA_USE_CASSETTE_LLM` equals `"1"`, `"true"`, or `"yes"`.

### 2.4 Vite + TanStack Router Direction C SPA Interface (`apps/web/`)

- In [`apps/web/src/components/ShellContainer.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/ShellContainer.tsx):
  - Remove `DEFAULT_SEARCH_HITS`.
  - Dynamically build `speed1Hits` via `useMemo` from actual entities present in `usePlatformSetup()` (`workspaces`, `catalogItems`, `ontologyConcepts`). On Day 0, `speed1Hits` equals `[]`.
- Delete unused file [`apps/web/src/components/ontologyFixtures.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/ontologyFixtures.ts).

### 2.5 Unit Tests & Non-Regression Guardrail (`tests/unit/`)

- Create [`tests/unit/test_zero_fictional_data_and_mocks_in_prod.py`](file:///home/romain/Documents/Projects/ORCIA/tests/unit/test_zero_fictional_data_and_mocks_in_prod.py) verifying:
  1. `0` fictional default results in `TwoSpeedFederatedSearchService()`.
  2. `LiteLLMAdapter` (and not `DeterministicCassetteLLM`) wired by default in `create_app()` / `initialize_app_services()` without `ORCIA_USE_CASSETTE_LLM`.
  3. `0` fictional users (`karim`, `marc`, `nadia`) in `04_backfill_system_bootstrap.py`.
  4. Absence of `DEFAULT_SEARCH_HITS` in `ShellContainer.tsx` and absence of `ontologyFixtures.ts`.
- Update `tests/unit/test_epic_9_story_9_3_two_speed_search.py` (`test_story_9_3_get_api_v1_search_endpoint`) to explicitly inject `DEFAULT_SEARCH_CANDIDATES` into `app.state.two_speed_search_service` when testing the `/api/v1/search` endpoint.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created or Modified Files

| File | Action | Role & Responsibility | Lines |
| :--- | :--- | :--- | :--- |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-05-audit-et-purge-integrale-donnees-fictives-et-mocks-hors-tests-tech-lead-report.md` | Created | Tech Lead report on the audit and full purge of mocks and fictional data outside `tests/` | 145 |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Indexed the Tech Lead report in the central index | 90 |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` | Modified | Wired `LiteLLMAdapter()` by default in production; `DeterministicCassetteLLM` restricted to `ORCIA_USE_CASSETTE_LLM=true` | 290 |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py` | Modified | `LLMGatewayPort` compatibility for `LiteLLMAdapter` in real execution | 85 |
| `packages/orcia-core/src/orcia_core/bootstrap/__init__.py` | Modified | Clean re-export of `LiteLLMAdapter` for the Composition Root (`AD-19`) | 78 |
| `packages/orcia-core/src/orcia_core/rag/two_speed_search.py` | Modified | Default initialization of `TwoSpeedFederatedSearchService(candidates=())` with `0` fictional candidates | 150 |
| `apps/web/src/components/ShellContainer.tsx` | Modified | Removed `DEFAULT_SEARCH_HITS` and dynamically derived `speed1Hits` from `usePlatformSetup()` | 345 |
| `apps/web/src/components/ontologyFixtures.ts` | Deleted | Deleted orphan file containing fictional concepts | 0 |
| `infra/scripts/maintenance/04_backfill_system_bootstrap.py` | Modified | Purged fictional users (`karim`, `marc`, `nadia`), fictional `Engineering` unit, and fictional workspace | 175 |
| `tests/unit/test_zero_fictional_data_and_mocks_in_prod.py` | Created | Unit test suite verifying total absence of fictional data and default mocks in production | 105 |
| `tests/unit/test_epic_9_story_9_3_two_speed_search.py` | Modified | Explicit injection of `DEFAULT_SEARCH_CANDIDATES` in the `/api/v1/search` endpoint test | 155 |
| `tests/integration/test_real_containers.py` | Modified | Aligned `04_backfill_system_bootstrap.py` backfill test with pure system foundation (`0` fictional users) | 380 |

### 3.2 Metrics & Test Coverage (`AD-17`)

- **Layer 1 — Python Unit Tests (`pytest`)**: `test_zero_fictional_data_and_mocks_in_prod.py` + `test_epic_9_story_9_3_two_speed_search.py` (`PASS`, coverage `>= 90%`).
- **Layer 2 — Integration Tests (`testcontainers` PostgreSQL 18)**: `test_real_containers.py` verifying that `04_backfill_system_bootstrap.py` only inserts the system foundation (`0` fictional users).
- **Layer 3 — OpenAPI 3.1 Contract (`0-diff`)**: No OpenAPI schema drift.
- **Layer 4 — Frontend Tests (`Vitest`)**: `pnpm turbo run lint typecheck test` (`PASS`).
- **Layer 5 — Architecture & Boundaries (`lint-imports` & `lint_spine.py`)**: `5 contracts kept, 0 broken`, `0 findings`.
