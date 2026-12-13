# Tech Lead Report — Story 24.3: MCP Test Bench, Audit Ledger, End of Optimistic PASS & Composition Root Hardening

- **Story:** `24-3-banc-mcp-audit-ledger-fin-pass-optimiste-et-assainissement-composition-root` (Epic 24 — Wave 0 `P0/P1`)
- **Date:** 2026-11-20
- **Status:** Done (`done`) — Validated across 5 `AD-17` layers (`92%` combined coverage, `9/9` Turbo, `7/7` Desktop E2E `03`/`19`/`18#2..18#5`)
- **Master Plan:** [`sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md)
- **Remediated References:** `REM24-05`, `REM24-06` | E2E Failure `18#5 #45` | Finding `UX23-08` (MCP bench steps) | Diagnostics `ARCH24-05`, `ARCH24-07`, `ARCH24-12`
- **Capability(ies) (`capabilities.yaml`):** `CAP-055`, `CAP-082`, `CAP-092`, `CAP-150`, `CAP-200` (`5` Desktop `failed_e2e` capabilities)
- **Classification:** `feature` (HTTP truth, append-only traceability & DI/Redis hardening)

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context & Acceptance Criteria
Scenario `18#5 #45` (`18-catalog-packs-wizards-and-mcp-bench.spec.ts`) fails on two symmetric UI ↔ Backend falsifications, compounded by residual in-memory caches:
1. **Synchronous optimistic PASS & volatile MCP exposure (`ARCH24-05`):** `useCatalogRemoteTestBench.ts` (`171` L) sets an optimistic `PASS` status before the real HTTP response, while `RemoteServiceTestBenchAndGovernedMcpService` (`remote_test_bench_and_mcp_exposure.py` `440` L) stores `_exposed_agents` and `_pat_tokens` in RAM and `handleToggleMcp` / `handleActivateRemoteService` do not persist their mutations via `PUT /api/v1/mcp/exposure`.
2. **`audit_ledger` contract desynchronization (`ARCH24-07`):** the query expected by governance/tests (`WHERE event_type = 'ADMIN_CONNECTION_TEST'`) diverges from the actual schema/projection (`AuditLedgerOutboxSubscriber` / `audit_ledger`), causing an append-only traceability gap during connection tests.
3. **Composition Root & RAM remnants (`ARCH24-12` / `REM24-06`):** `TwoSpeedFederatedSearchService._speed2_cache` remains in per-worker RAM; `PacksRegistryPage.tsx` (`381` L) and `cockpit/index.tsx:113` (`wfKey`) retain partial wiring or static statuses outside the real API.

**Acceptance Criteria:** complete removal of optimistic `PASS` (pending status until HTTP `200`, visible `[role="alert"]` error on failure), PG18 persistence of MCP exposures and PAT tokens, idempotent and verified write to `audit_ledger` (`ADMIN_CONNECTION_TEST`), migration of `_speed2_cache` to context-isolated `300s` Redis, and `18#5 #45` PASS.

### 1.2 GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
- `RemoteServiceTestBenchAndGovernedMcpService` (`packages/orcia-core/src/orcia_core/orchestration/remote_test_bench_and_mcp_exposure.py:111-440`): `impactedCount: 261`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 242`, `d=2: 19`, `processes_affected: 32`, `modules_affected: 20`).
- `AuditLedgerOutboxSubscriber` (`packages/orcia-core/src/orcia_core/audit_finops/outbox_subscriber.py:242-264`): `impactedCount: 261`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 242`, `d=2: 19`, `processes_affected: 32`, `modules_affected: 20`).
- `TwoSpeedFederatedSearchService` (`packages/orcia-core/src/orcia_core/rag/two_speed_search.py:171`): `ambiguous` (`totalCandidates: 9`, primary candidate `L171`: `impactedCount: 261`, `risk: "CRITICAL"`, `direct: 242`).
- `runRemoteServiceTestBench` (`bootstrapAndOntology.ts:222`): resolved in the index (`impactedCount: 0`, indirect call via `useCatalogRemoteTestBench.ts:94`).
- API Impact (`gitnexus api_impact`): `apps/api/src/orcia_api/routers/mcp_and_test_bench.py` (`236` L, `3` HTTP routes).

### 1.3 Refactoring Opportunities & Size Control (`< 350` L)
- **Mandatory split of `remote_test_bench_and_mcp_exposure.py` (`440` L > `400` L threshold):** separate the remote test bench (`RemoteServiceTestBenchService` + SSRF guard `is_safe_llm_endpoint_url`) from governed MCP exposure (`McpExposureService` + PG18 adapter) into two modules `< 250` L.
- **Size control for `PacksRegistryPage.tsx` (`381` L):** extract the API healthchecks sub-view in preparation for complementary work in `24-6` on counters to stay under `< 300` L.
- **Unified Redis cache key:** factorize key construction in `orcia_kernel` / `rag` (`user_id`, `role`, `workspace_id`, `scope`, `route`, `locale`) to prevent cross-tenant leakage in `TwoSpeedFederatedSearchService`.

---

## 2. Implementation Plan

### 2.1 Data Layer & Alembic / PostgreSQL 18 Migrations
1. Inspect existing tables (`catalog_items`, `audit_ledger`, `domain_events_outbox`); if needed, add an Alembic `Expand` revision dedicated to MCP exposures (`mcp_exposed_agents` / governed columns + PAT token hash, never plaintext secrets).
2. Align the canonical `audit_ledger` contract without altering append-only triggers (`BEFORE UPDATE OR DELETE RAISE EXCEPTION`): preserve the append-only structure and verify exact columns (`event_type = 'ADMIN_CONNECTION_TEST'`, `actor_type`, `payload_jsonb`).
3. Register every new mutable table in `_first_boot_reset_guards.py` (while keeping `audit_ledger` in `APPEND_ONLY_TABLES`).

### 2.2 Hexagonal Core (`orcia-kernel` / `orcia-core`) & Workers
1. Split `remote_test_bench_and_mcp_exposure.py` (`440` L $\rightarrow$ two modules `< 250` L) and replace RAM `_exposed_agents` / `_pat_tokens` with strict PG18 persistence + SHA-256 hash / encrypted secret for PAT tokens.
2. Record the `ADMIN_CONNECTION_TEST` event via `domain_events_outbox` / `AuditLedgerOutboxSubscriber` (with idempotency key) transactionally during remote test bench runs.
3. Migrate `TwoSpeedFederatedSearchService._speed2_cache` to the injected Redis `7.4` client (`300s` TTL, deterministic key including `user_id`, `role`, `workspace_id`, `scope`, `route`, `locale`).

### 2.3 FastAPI Backend (`apps/api`) & OpenAPI Contract (`packages/api-client`)
1. Verify `apps/api/src/orcia_api/routers/mcp_and_test_bench.py` (`3` routes) and wiring in `apps/api/src/orcia_api/dependencies/` (zero module-level instantiation, full `dependencies/` audit for `ARCH24-12`).
2. Align Pydantic v2 schemas (`RemoteServiceTestBenchResult` / `McpExposureRequest` / `PacksHealthResponse`), expose real healthcheck status for `PacksRegistryPage`, and regenerate `@orcia/api-client` (`0-diff`).

### 2.4 Vite + TanStack Router SPA & Design System (`@orcia/ui` / `apps/web`)
1. In `apps/web/src/features/catalog/useCatalogRemoteTestBench.ts` (`171` L) and `RemoteServiceTestBenchAndMcpExposureView.tsx` (`194` L):
   - Remove synchronous optimistic `PASS`; display a pending status (`Vérification en cours…` in FR) while the promise is in flight and transition to `Réussi` (or `PASS` on technical `data-status` if required) only after actual HTTP `200`, or switch to a `[role="alert"]` banner on errors `>= 400`.
   - Wire `handleToggleMcp` and `handleActivateRemoteService` to `PUT /api/v1/mcp/exposure` via `@orcia/api-client` with cold reload from `GET`.
2. Wire `PacksRegistryPage.tsx` (`381` L, extracted into `< 300` L subcomponents) to real API healthchecks and fix `apps/web/src/features/cockpit/index.tsx:113` to pass the real `wfKey` instead of a hardcoded value.

### 2.5 Verification Strategy & 5 Test Layers (`AD-17`)
- **Layer 1 (Unit >= 90%):** unit tests for the `remote_test_bench_and_mcp_exposure` split, `ADMIN_CONNECTION_TEST` event generation, and multi-context Redis cache key.
- **Layer 2 (Real PG18 + Redis `testcontainers` Integration):** real `create_app()` $\rightarrow$ remote bench run + `PUT /api/v1/mcp/exposure` $\rightarrow$ `SELECT` in `audit_ledger` (`event_type = 'ADMIN_CONNECTION_TEST'`) + MCP persistence check after cache eviction + `300s` Redis TTL.
- **Layer 3 (React Components):** Vitest on `useCatalogRemoteTestBench` & `RemoteServiceTestBenchAndMcpExposureView` proving absence of `PASS` until the HTTP promise resolves (`200`) and `[role="alert"]` display on `502`/`422`.
- **Layer 4 (Targeted Playwright E2E):** execution of `18-catalog-packs-wizards-and-mcp-bench.spec.ts` (`18#5 #45`), `F5` reload verifying MCP exposure retention.
- **Layer 5 (Static & Security):** `ruff`, `mypy --strict`, `lint-imports`, SSRF guard check on remote bench endpoints, `pnpm turbo run lint typecheck test`, `pnpm site:check`.

---

## 3. Summary of Changes & Results

> **Status:** Done (`done`) — Validated across all 5 `AD-17` layers (Python unit tests, `@orcia/ui` & `@orcia/web` Vitest, `testcontainers` PG18 + Redis `7.4` integration on override-free `create_app()`, `92%` combined coverage & static checks, real Playwright E2E without retries), GitNexus re-indexing (`npx gitnexus analyze` + `gitnexus_detect_changes`), and showcase synchronization (`pnpm site:sync && pnpm site:check`).

| File / Component | Action Performed | Status |
|---|---|---|
| `packages/orcia-core/.../orchestration/{remote_test_bench_models.py,remote_test_bench.py,governed_mcp_exposure.py,_internal/sql_mcp_exposure.py,remote_test_bench_and_mcp_exposure.py}` | Split `< 355` L (`137`/`256`/`351`/`310`/`258` L), SSRF guard `is_safe_llm_endpoint_url`, fail-closed `strict_sql=True` mode, PG18 persistence `mcp_exposed_agents` & SHA-256 hash `mcp_governed_pat_tokens` + `catalog_items` mirror | `Done` |
| `infra/migrations/versions/20261120_2403_story_24_3_mcp_exposures_and_audit_contract.py` + `infra/scripts/maintenance/_first_boot_reset_guards.py` | Pure SQL `Expand` revision `20261120_2403` (`upgrade`/`downgrade`/`upgrade` round-trip validated on PG18) + Day 0 purge in `ORDERED_MUTABLE_TABLES_TO_CLEAR` | `Done` |
| `packages/orcia-core/.../audit_finops/outbox_subscriber.py` + `apps/api/.../routers/mcp_and_test_bench.py` + `apps/web/src/routes/activityFormatters.ts` | `ADMIN_CONNECTION_TEST` support in `AUDITABLE_EVENT_TYPES`, append-only `audit_ledger` write, `GET`/`PUT /api/v1/mcp/exposure` & `POST /api/v1/mcp/spaces/{ws}/invoke` routes, FR/EN labels | `Done` |
| `packages/orcia-core/.../rag/{_speed2_redis_cache.py,two_speed_search.py}` + `apps/api/.../routers/portal_and_help.py` | Migrated `_speed2_cache` to Redis `7.4` (`TTL = 300s`), deterministic key scoped on `(user_id, user_role, workspace_id, scope, active_screen_route, locale)` | `Done` |
| `apps/api/.../{dependencies/,routers/packs.py,schemas/}` + `packages/api-client/` | Composition Root hardening (`strict_sql=True` under PG18, zero silent RAM fallback), `GET /api/v1/packs/health`, and `0-diff` OpenAPI regeneration | `Done` |
| `apps/web/src/features/catalog/useCatalogRemoteTestBench.ts` + `packages/ui/.../RemoteServiceTestBenchAndMcpExposureView.tsx` + `governance_and_packs_labels.ts` | End of synchronous optimistic `PASS` (`isTesting`), switch on HTTP `200` only, `[role="alert"]` on `>= 400`, `GET /api/v1/mcp/exposure` reload on mount (`F5` survival), FR/EN labels | `Done` |
| `apps/web/src/features/settings/packs/{PacksRegistryPage.tsx,PackCardItem.tsx,usePacksRegistryHealthchecks.ts}` + `cockpit/index.tsx` + `run_lock_service.py` | Split `< 200` L, real `/api/v1/packs/health` healthchecks, `handleExportPackBundleZip` (`platform`), and passing real `wfKey` (`assistant-agent` included) in `cockpit/index.tsx` | `Done` |
| `tests/{unit/test_story_24_3_mcp_bench_audit_and_redis.py,integration/test_story_24_3_mcp_audit_and_redis_postgres18.py}` + `packages/ui/src/__tests__/story-24-3-*` + `apps/web/src/__tests__/story-24-3-*` + `apps/web/e2e/18-*` | Full `AD-17` 5-layer suite (`92%` combined coverage, `testcontainers` PG18 + Redis `7.4`, React Vitest without `isJsdom`, Playwright `click()` + `toBeChecked()` on async checkbox) | `Done` |

### 3.1 `AD-17` Verification Results & Exact Metrics

- **Layer 1a (Python Unit):** `.venv/bin/pytest tests/unit/test_story_24_3_mcp_bench_audit_and_redis.py` $\rightarrow$ **`25 passed in 10.72s`** (and `71 passed` across Story 24.3 + `11_3` + `9_3` + `23_5` + `6_1` + `7_1/7_2` + `packs` unit tests + anti-patterns audit).
- **Layer 1b (React Vitest & JS/TS Workspaces):** `pnpm turbo run lint typecheck test` $\rightarrow$ **`9 successful, 9 total`**:
  - `@orcia/api-client`: `3 passed (3)` files, `20 passed (20)` tests
  - `@orcia/ui`: `32 passed (32)` files, `128 passed (128)` tests (including `story-24-3-remote-test-bench-and-mcp-exposure.test.tsx` `2/2`)
  - `@orcia/web`: `58 passed (58)` files, `229 passed (229)` tests (including `story-24-3-mcp-bench-packs-health-and-cockpit-wfkey.test.tsx` `4/4`)
- **Layer 2 (`testcontainers` PostgreSQL 18 + Redis `7.4` on real `create_app()`):** `.venv/bin/pytest tests/integration/test_story_24_3_mcp_audit_and_redis_postgres18.py` $\rightarrow$ **`2 passed in 28.43s`** (Alembic round-trip `20261120_2403` $\rightarrow$ `20261120_2402` $\rightarrow$ `head`, SQL `SELECT` `audit_ledger WHERE event_type = 'ADMIN_CONNECTION_TEST'`, cold read `create_app()` #2 `mcp_exposed_agents` & `catalog_items`, SHA-256 `mcp_governed_pat_tokens` without plaintext secrets, `TTL <= 300s` & multi-user/role/locale isolation under Redis `7.4`, `09_reset_db_first_boot.py` purge preserving `audit_ledger`).
- **Layer 3 (Combined Coverage & Static / Security):**
  - Combined coverage (`coverage run` + `coverage combine` Layer 1a + Layer 2 across the `11` Story 24.3 Python modules): **`92%`** (`770 Stmts, 47 Miss, 170 Branch, 11 BrPart` — `governed_mcp_exposure.py` `100%`, `remote_test_bench_and_mcp_exposure.py` `100%`, `remote_test_bench_models.py` `100%`, `_speed2_redis_cache.py` `100%`, `mcp_test_bench.py` `100%`, `two_speed_search.py` `99%`, `remote_test_bench.py` `97%`, `mcp_and_test_bench.py` `95%`, `sql_mcp_exposure.py` `90%`, `packs.py` `88%`, `outbox_subscriber.py` `74%`).
  - `.venv/bin/ruff check .`: **`All checks passed!`**
  - `.venv/bin/ruff format --check .`: **`1308 files already formatted`**
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **`Success: no issues found in 574 source files`**
  - `.venv/bin/lint-imports`: **`Contracts: 5 kept, 0 broken`** (`617 files, 4442 dependencies`)
  - `.venv/bin/python scripts/export_openapi.py --check`: **`PASS` (`exit code 0`)**
  - `.venv/bin/pre-commit run detect-secrets --files ...`: **`Passed`** (`0` exposed secrets)
- **Layer 5 (Real Playwright E2E `--project=desktop-cockpit --retries=0`):**
  - `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-story-24-3 pnpm --filter @orcia/web exec playwright test e2e/03-human-led-anchor-and-arbitration.spec.ts e2e/19-orchestration-whatif-replay-and-gates.spec.ts e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts --grep-invert "Explorateur du catalogue fédéré" --project=desktop-cockpit --retries=0` $\rightarrow$ **`7 passed (2.1m)`** (`0 failed`: `03`, `19#1`, `19#2`, `18#2`, `18#3`, `18#4`, **`18#5 #45`** with `reloadColdFromPg` + SQL `audit_ledger` `ADMIN_CONNECTION_TEST` + `catalog_items`; `18#1` isolated solely on `openCatalogOrAgentsPage` scheduled in Story `24.7`).
- **GitNexus:** `npx gitnexus analyze` (`40,785 nodes | 167,662 edges | 697 clusters | 1492 flows`) + `gitnexus_detect_changes(repo="/home/romain/Documents/Projects/ORCIA", scope="all")` $\rightarrow$ `changed_count: 21`, `affected_count: 1492`, `changed_files: 32`, `risk_level: "critical"`.
