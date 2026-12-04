---
status: done
date: 2026-12-04
slug: fix-test-hermeticity-defects
scope: P0 — Test Hermeticity (fast-suite socket guard & PG18 leak fix, unconditional Vitest maxWorkers cap, confidentiality scrub unstaged-deletion fix)
---

# Tech Lead Report — P0 Test Hermeticity: Fast-Suite Socket Isolation, Vitest Worker Caps & Unstaged Deletion Resilience

**Story:** `fix-test-hermeticity-defects` (P0 — Test Hermeticity)
**Date:** 2026-12-04
**Branch / HEAD audited:** `fix_test_hermeticity_defects` @ `3a83a5f5`
**Status:** `Done` (`§1–§3` complete; implemented and verified across Python fast-suite, Vitest, static gates, and `diff-cover`)

> [!NOTE]
> `.venv` and `node_modules` were bootstrapped in this worktree via `bash scripts/init_worktree.sh` and `pnpm install --frozen-lockfile --offline`.

---

## 1. Needs Analysis

### 1.1 Empirical Reconnaissance Summary on `HEAD` (`3a83a5f5`)

All three defects from the Epic 33 / Epic 34 Wave 1 operational audits were inspected read-only across `tests/`, `apps/`, `packages/`, `scripts/`, and `.github/workflows/`:

| # | Defect / Audit Area | Status on `3a83a5f5` | Key Empirical Finding |
| :-: | :--- | :--- | :--- |
| 1 | PG18 TCP socket leak (`tests/security/test_routes_scope_and_observer_hardening.py`) | **Confirmed defect** | `build_hardened_ctx` sets obsolete `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC="1"` without isolating `.env`/`DATABASE_URL`, and route `r06` (`datasource_webhooks.py:98`) unconditionally calls `get_or_create_shared_db_engine(request)`, poisoning `app.state.db_engine` (`127.0.0.1:5433`) for `resolve_run_workspace_server_side`, `sync_evaluator_topology_from_pg`, and `hydrate_run_from_sql_if_missing`. |
| 1b | Fast-suite network hermeticity guard (`tests/conftest.py`) | **Confirmed gap** | No global fast-suite socket guard exists. Sibling scan found 2 fast-suite tests intentionally using `127.0.0.1` TCP sockets (`test_story_7_0c_openshift_scc_kustomize_and_ready.py` and `test_epic_18_sources_and_codegraph_security.py:326`), plus `tests/integration/api/test_routes_scope_hardening_postgres18.py` lacking `@pytest.mark.integration` (requiring path-based exclusion for `tests/integration/`). |
| 2 | Vitest CPU contention outside `--coverage` (`apps/web/vitest.config.ts`, `packages/ui/vitest.config.ts`) | **Confirmed defect (+ sibling)** | `apps/web/vitest.config.ts:4,18` gates `maxWorkers: 4` behind `isCoverageRun = process.argv.includes("--coverage")`. **Bonus finding:** `rgaa-modals-escape-unsaved-guard.test.tsx` actually lives in `packages/ui/src/__tests__/`, where `packages/ui/vitest.config.ts` sets **no `maxWorkers` cap at all**. |
| 3 | `FileNotFoundError` on unstaged deletions (`tests/unit/tooling/test_confidentiality_scrub_hygiene.py`) | **Confirmed defect** | `_tracked_files()` (`L20-22`) runs `git ls-files -z` (which still lists unstaged working-tree deletions), and `test_tracked_text_files_contain_zero_forbidden_legacy_tokens()` (`L35`) calls `(REPO_ROOT / rel).read_bytes()` without checking `.is_file()`. |
| 3b | Sibling `git ls-files` callers (`tests/`, `scripts/`) | **Verified clean** | All 4 sibling callers (`changes.py:49`, `receipts.py:46`, `diff_and_routes.py:66`, `test_i18n_backend_catalog_and_english_dev_audit.py:193`) either guard `.is_file()` or only read index metadata. |

---

### 1.2 Detailed Root-Cause Breakdown

#### Defect 1 — PG18 TCP Socket Leak in Fast-Suite & Missing Socket Guard

1. **Obsolete Env Flag & Unisolated `.env` in `build_hardened_ctx` (`tests/security/_routes_hardening_fixtures.py:39-48`)**
   - `build_hardened_ctx` sets `("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")`, which is a dead env var already purged from `packages/` and `apps/` (enforced by `tests/unit/test_story_22_1_workspaces_permissions_and_bootstrap.py:182-202`).
   - Unlike `shared_readonly_fastapi_app` in `tests/conftest.py:21-24`, `build_hardened_ctx` does **not** set `ORCIA_ENV_FILE="/nonexistent/.env"` or delete `DATABASE_URL` and `ORCIA_ENABLE_PG_SESSION_MAKER`. If a developer `.env` defines `DATABASE_URL`, `create_app()` loads it via `load_orcia_env()`, making `should_auto_init_infra("DATABASE_URL")` return `True`.
2. **Unconditional App-State `db_engine` Poisoning at `r06` (`apps/api/src/orcia_api/routers/datasource_webhooks.py:98,217`)**
   - Even with `DATABASE_URL` unset, `test_all_18_routes_401_403_observer_and_2xx` (`tests/security/test_routes_scope_and_observer_hardening.py:42-53`) only monkeypatches `get_datasource_webhook_context_from_postgres18`, `record_webhook_delivery_and_outbox`, and `update_datasource_freshness_state`.
   - When the test reaches `r06` (`POST /api/v1/webhooks/datasources/{DS_UUID}`), `ingest_datasource_webhook` (`datasource_webhooks.py:98`) unconditionally calls `get_or_create_shared_db_engine(request)` (`apps/api/src/orcia_api/dependencies/_core_providers.py:44-59`).
   - `get_or_create_shared_db_engine` bypasses `should_auto_init_infra("DATABASE_URL")`, calls `resolve_database_url()` (defaulting to `127.0.0.1:5433` per `packages/orcia-core/src/orcia_core/config.py:106-116`), instantiates an `AsyncEngine`, and **mutates `request.app.state.db_engine = engine`**.
   - Every other router in `apps/api/src/orcia_api/routers/` already guards `get_or_create_shared_db_engine` behind `is_pg_runtime_active()` / `_pg_enabled()` / `get_configured_db_engine(request)`; `datasource_webhooks.py` (`L98` and `L217` `reconcile_workspace_staleness`) are the only unguarded callers.
3. **Downstream PG18 TCP Cascade (`r07`..`r18` + `build_idor_cases`)**
   - Once `c.app.state.db_engine` is non-`None` after `r06`, subsequent route calls execute raw `async with engine.connect() as conn:` without checking `should_auto_init_infra`:
     - `resolve_run_workspace_server_side(request, run_id)` (`apps/api/src/orcia_api/routers/_finops_scope_guards.py:133-150`, called from `_route_security_guards.py:108`, `finops.py:252`, `autonomous_supervision.py:62`) on `r07`, `r10`, `r13`, and IDOR probes (`blackboard`, `steps/hydrate`, `challenge/preview`, `gates/evaluations`, `jira/actions/stage`).
     - `sync_evaluator_topology_from_pg` (`apps/api/src/orcia_api/dependencies/_topology_sync.py:128-148`) via `get_configured_db_engine(request)` on `r08`, `r09`, `r11`, `r12`, `r15`, `r16`, `r18`, and IDOR probes.
     - `hydrate_run_from_sql_if_missing` (`apps/api/src/orcia_api/routers/_orchestration_sql_hydration.py:130-165`).
4. **Null-Safety Requirement When Switching `datasource_webhooks.py` to `get_configured_db_engine`**
   - In `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:50-87+`, `get_datasource_webhook_context_from_postgres18` (as well as `record_webhook_delivery_and_outbox` and `update_datasource_freshness_state`) types `engine: AsyncEngine` and calls `async with engine.connect() as conn:` with no `None` check.
   - Similarly, `list_workspace_datasources_from_postgres18` (`sql_workspace_datasources_queries.py:268-278`) executes `async with engine.begin() as conn:` without checking for `None`.
   - Switching `datasource_webhooks.py:98,217` from `get_or_create_shared_db_engine(request)` to `get_configured_db_engine(request)` (which is behaviorally identical in production because `should_auto_init_infra("DATABASE_URL")` is `True` outside pytest, and returns `None` in non-PG pytest runs) therefore requires explicit `engine is None` handling:
     - In `get_datasource_webhook_context_from_postgres18`: accept `engine: AsyncEngine | None` and return `None` when `engine is None` (causing `verify_workspace_datasource_webhook` at `_datasource_webhook_helpers.py:45-47` to fail closed with `401 WebhookSignatureInvalidError` even when unmocked).
     - In `reconcile_workspace_staleness` (`datasource_webhooks.py:217-220`): guard `datasources = await list_workspace_datasources_from_postgres18(engine, workspace_id=workspace_id) if engine is not None else []` (matching `workspace_datasources.py:67-73`).
5. **Architectural Placement of `test_routes_scope_and_observer_hardening.py` (`InMemory*` / DI vs PG18 Tier)**
   - A real PG18 counterpart **already exists**: `tests/integration/api/test_routes_scope_hardening_postgres18.py` exercises live PG18 `run_id -> workspace_id` resolution, `blackboard`, `steps/hydrate`, `challenge/preview`, `gates/evaluations`, `jira`, and `datasource_webhooks` using `SharedIntegrationTopology`.
   - Moving `test_routes_scope_and_observer_hardening.py` to PG18 would duplicate the integration suite and reduce fast-suite security matrix coverage in CI `python-unit-evals-security`. Fixing `datasource_webhooks.py` (`get_configured_db_engine`) + env isolation in `_routes_hardening_fixtures.py` preserves fast-suite 100% offline hermeticity with zero weakened assertions.
6. **Critical Pitfalls for the Stdlib `socket` Guard (`tests/conftest.py`)**
   - **Exclusions (`tests/integration/` path + markers):** Fast-suite runs target `tests/unit`, `tests/contract`, `tests/conformance`, `tests/evals`, and `tests/security` (`pyproject.toml:258`, `stages.py:158-176`, `.github/workflows/ci.yml:111-112`). Because `tests/integration/api/test_routes_scope_hardening_postgres18.py` does **not** carry `@pytest.mark.integration`, the guard must skip any node whose path includes `tests/integration/` as well as items marked `integration`, `pg18`, `e2e`, `perf`, or `contract_fuzz`.
   - **Never block `AF_UNIX` or `socket.socketpair()`:** Required by `asyncio` event-loop self-pipes, `pytest-xdist` (`execnet`), and `SharedIntegrationTopology` Unix sockets. Intercept only `socket.socket.connect` and `socket.socket.connect_ex` when `sock.family in (socket.AF_INET, socket.AF_INET6)`.
   - **ASGI `TestClient` / `httpx.ASGITransport`:** Use in-memory ASGI transport (zero TCP sockets), so blocking `AF_INET`/`AF_INET6` `connect`/`connect_ex` does not break them.
   - **Two fast-suite loopback tests discovered by scan:**
     1. `tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py:71-186` binds an in-process ephemeral server `SandboxDaemonServer(host="127.0.0.1", port=0)` and probes `http://127.0.0.1:{server.port}`.
     2. `tests/security/test_epic_18_sources_and_codegraph_security.py:326-341` (`test_zero_canary_secret_in_provider_http_error_log`) dials `http://127.0.0.1:59999/unreachable` and relies on `providers.py:136` catching `except httpx.HTTPError` (if blocked by a `RuntimeError`, it will crash instead of returning `{"status": "unavailable"}`).
     - Marking legitimate local-socket tests with `@pytest.mark.allow_local_socket` (while **still** unconditionally blocking external non-loopback hosts and reserved infra ports `{5432, 5433, 6379, 6380, 8333, 9000, 9200, 9333}`) solves this cleanly without weakening PG18/Redis/SeaweedFS protection.
   - **Fixture Index Synchronization (`[R-CORE-12]` / Stage 1):** Adding an `@pytest.fixture` in `tests/conftest.py` requires regenerating `tests/README.md` via `.venv/bin/python scripts/generate_test_fixture_index.py` (otherwise Stage 1 `fixture-index` fails).

---

#### Defect 2 — Vitest CPU Contention Outside `--coverage`

1. **`apps/web/vitest.config.ts:4,18`**:
   - Line 4 defines `const isCoverageRun = process.argv.includes("--coverage");`.
   - Line 18 applies `...(isCoverageRun ? { testTimeout: 15000, maxWorkers: 4 } : {}),`.
   - Any non-coverage invocation (`pnpm test`, `pnpm --filter @orcia/web test`, `vitest run`, `runner_exec.py:104-130`, CI `pnpm turbo run lint typecheck test`) omits `maxWorkers`, allowing Vitest to spawn workers across all host CPU cores while `testTimeout` stays `5000ms`.
2. **Additional Finding — `packages/ui/vitest.config.ts:1-18`**:
   - `rgaa-modals-escape-unsaved-guard.test.tsx` (`601` L, heavy jsdom + React 19 + Radix Dialog rendering/event testing across 5 `describe` blocks) is located in `packages/ui/src/__tests__/rgaa-modals-escape-unsaved-guard.test.tsx`, governed by `packages/ui/vitest.config.ts` (not `apps/web/vitest.config.ts`).
   - `packages/ui/vitest.config.ts` currently defines **no `maxWorkers` cap at all** (even under `--coverage`).
3. **AST Audit Contention (`apps/web/src/__tests__/i18n-hardcoded-locale-ast-audit.test.ts:36-54`)**:
   - Single `it(...)` block synchronously reads and AST-parses all `.ts`/`.tsx` files across both `apps/web/src` and `packages/ui/src` via `ts.createSourceFile(...)` under the default `5000ms` timeout. Under unbounded worker contention (plus Turbo workspace parallelism), both audit specs flake at `5000ms`.
4. **Configuration Precedence**:
   - In Vitest, CLI `--maxWorkers=<N>` overrides `test.maxWorkers` in `vitest.config.ts`. Setting a default `maxWorkers: resolveVitestMaxWorkers()` (default `4`, overridable via a valid positive integer `VITEST_MAX_WORKERS` env var) in both `apps/web/vitest.config.ts` and `packages/ui/vitest.config.ts` enforces safe default concurrency while preserving CLI `--maxWorkers` and env override precedence and keeping `testTimeout` strictly untouched (`5000ms` default, `15000ms` only under `--coverage` in `apps/web`).

---

#### Defect 3 — `FileNotFoundError` on Unstaged Deletions (`test_confidentiality_scrub_hygiene.py`)

- `tests/unit/tooling/test_confidentiality_scrub_hygiene.py:20-22`:
  - `_tracked_files()` executes `git ls-files -z`, which queries the git index and returns paths still staged in `HEAD`/index even when deleted from the working tree (` D <path>`).
- `tests/unit/tooling/test_confidentiality_scrub_hygiene.py:31-42`:
  - `test_tracked_text_files_contain_zero_forbidden_legacy_tokens()` runs `raw = (REPO_ROOT / rel).read_bytes()` at line 35 without verifying `(REPO_ROOT / rel).is_file()`, raising `FileNotFoundError` during any cleanup/decommissioning story with unstaged deletions.
- Note: `test_tracked_filenames_contain_zero_forbidden_legacy_tokens()` (`L25-28`) only inspects path strings and does not touch disk; filtering missing files (or parameterizing `_tracked_files(repo_root: Path, *, existing_only: bool = False)`) keeps filename checks intact while safely skipping deleted working-tree files before `.read_bytes()`.

---

### 1.3 Existing Test Estate & Reuse Inventory

- `tests/conftest.py` (`36` L) — global session fixture location for the autouse fast-suite socket guard.
- `tests/security/test_routes_scope_and_observer_hardening.py` (`227` L) & `tests/security/_routes_hardening_fixtures.py` (`168` L) — existing 18-route + IDOR security matrix (`ORCIA_ENV_FILE`, `DATABASE_URL`, `ORCIA_ENABLE_PG_SESSION_MAKER` isolation fix).
- `tests/integration/api/test_routes_scope_hardening_postgres18.py` (`200+` L) — existing real PG18 integration coverage (must be preserved and unaffected by the fast-suite socket guard).
- `tests/unit/tooling/test_confidentiality_scrub_hygiene.py` (`49` L) — existing scrub guard (extend directly with `repo_root: Path = REPO_ROOT` helpers + `tmp_path` unstaged-deletion regression tests).
- `apps/web/vitest.config.ts` (`30` L) & `packages/ui/vitest.config.ts` (`18` L) — the only two Vitest configs in the workspace.
- `apps/web/src/__tests__/i18n-hardcoded-locale-ast-audit.test.ts` & `packages/ui/src/__tests__/rgaa-modals-escape-unsaved-guard.test.tsx` — target audit specs to verify under default Vitest concurrency without `--coverage` or CLI `--maxWorkers`.

---

### 1.4 Scope Fence, Guardrails & Open Confirmations

- **In scope (P0 — Test Hermeticity only):**
  1. Stdlib fast-suite socket guard (`tests/_fast_suite_socket_guard.py`, `tests/conftest.py`, `pyproject.toml`, `tests/README.md`, `tests/unit/tooling/test_fast_suite_hermeticity.py`).
  2. Fixing the PG18 leak root cause (`apps/api/src/orcia_api/routers/datasource_webhooks.py`, `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py`, `tests/security/_routes_hardening_fixtures.py`).
  3. Unconditional Vitest `maxWorkers` cap (`apps/web/vitest.config.ts`, `packages/ui/vitest.config.ts`).
  4. Unstaged deletion resilience (`tests/unit/tooling/test_confidentiality_scrub_hygiene.py`).
- **Out of scope:** Token telemetry, Playwright E2E sharding, refactoring `apps/api/src/orcia_api/routers/` callers that are already gated behind `is_pg_runtime_active()`, relaxing Vitest `testTimeout`, or committing changes without explicit request.
- **Guardrails:** `.venv/bin/*` only (`[R-CORE-01]`), zero new third-party dependencies (`[R-CORE-06]` / `lint_spine.py = 0`), files `<= 300–400` L (`[R-CORE-11]`), executable `diff-cover >= 80%` (`[R-CORE-02]`), no `&&` chains in verification (`[R-CORE-12]`).
- **Approved design decisions:**
  1. **Include `packages/ui/vitest.config.ts`:** Confirmed applying unconditional `maxWorkers: 4` (with `VITEST_MAX_WORKERS` positive-integer env override and CLI `--maxWorkers` precedence) to both `apps/web/vitest.config.ts` and `packages/ui/vitest.config.ts`.
  2. **Loopback test handling:** Confirmed reserving `@pytest.mark.allow_local_socket` strictly for `tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py` and refactoring `tests/security/test_epic_18_sources_and_codegraph_security.py:326` (`test_zero_canary_secret_in_provider_http_error_log`) to use `httpx.MockTransport` (zero TCP sockets).

---

## 2. Implementation Plan

### Step 0 — Worktree Bootstrap (Upon Approval)
- [x] Run `bash scripts/init_worktree.sh` to create `.venv` and worktree tooling links (`[R-CORE-01]`), plus `pnpm install --frozen-lockfile --offline` for workspace `node_modules`.

### 2.1 Lot 1 — Fast-Suite Socket Guard & PG18 Leak Fix
- [x] **Create `tests/_fast_suite_socket_guard.py`** (`<= 140` L, pure Python stdlib):
  - Define `class FastSuiteNetworkBlockedError(RuntimeError)` with actionable error messaging including target `(host, port)` and guidance (`InMemory*` fake, `SharedIntegrationTopology` under `tests/integration/`, or `@pytest.mark.allow_local_socket` for ephemeral in-process loopback tests).
  - Define `BLOCKED_INFRA_PORTS = frozenset({5432, 5433, 6379, 6380, 8333, 9000, 9200, 9333})` and `EXEMPT_MARKERS = frozenset({"integration", "pg18", "e2e", "perf", "contract_fuzz"})`.
  - Provide `is_fast_suite_guarded(node_path: str, marker_names: AbstractSet[str]) -> bool` returning `False` if `"tests/integration/"` is in normalized `node_path` or `marker_names & EXEMPT_MARKERS` is non-empty.
  - Provide a context manager / patcher that wraps `socket.socket.connect` and `socket.socket.connect_ex`:
    - Pass through immediately for non-`AF_INET`/`AF_INET6` families (`AF_UNIX`, `socket.socketpair()`).
    - Parse `(host, port)` safely; always raise `FastSuiteNetworkBlockedError` for any `port in BLOCKED_INFRA_PORTS` (even when `allow_local_socket` is set) and for any non-loopback host, or for loopback hosts when `allow_local_socket` is not active.
- [x] **Wire autouse fixture in `tests/conftest.py` & register marker in `pyproject.toml`:**
  - Add `@pytest.fixture(autouse=True)` `_enforce_fast_suite_socket_hermeticity(request: pytest.FixtureRequest)` in `tests/conftest.py` calling `fast_suite_socket_guard(...)` based on `request.node.nodeid` and markers.
  - Register `"allow_local_socket: allow ephemeral loopback TCP sockets on non-infra ports in fast-suite tests"` in `pyproject.toml` `[tool.pytest.ini_options].markers`.
  - Regenerate `tests/README.md` via `.venv/bin/python scripts/generate_test_fixture_index.py`.
- [x] **Fix root cause in `apps/api/src/orcia_api/routers/datasource_webhooks.py` & `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py`:**
  - Replace `get_or_create_shared_db_engine(request)` with `get_configured_db_engine(request)` at `datasource_webhooks.py:98` (`ingest_datasource_webhook`) and `datasource_webhooks.py:217` (`reconcile_workspace_staleness`).
  - Guard `datasource_webhooks.py:218-220` with `if engine is not None else []`.
  - Type `engine: AsyncEngine | None` in `sql_datasource_freshness.py` (`get_datasource_webhook_context_from_postgres18`, `record_webhook_delivery_and_outbox`, `update_datasource_freshness_state`) and fail closed (`return None` / `return False` / `return None`) when `engine is None`.
- [x] **Fix env isolation in `tests/security/_routes_hardening_fixtures.py`:**
  - Remove obsolete `("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")`.
  - Add `monkeypatch.setenv("ORCIA_ENV_FILE", "/nonexistent/.env")`, `monkeypatch.delenv("DATABASE_URL", raising=False)`, and `monkeypatch.delenv("ORCIA_ENABLE_PG_SESSION_MAKER", raising=False)` before `create_app()`.
- [x] **Mark approved ephemeral loopback test & refactor mock-transport test:**
  - Add `@pytest.mark.allow_local_socket` strictly to `test_sandbox_daemon_http_auth_tmp_isolation_and_roles_cli` in `tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py`.
  - Refactor `tests/security/test_epic_18_sources_and_codegraph_security.py:326` (`test_zero_canary_secret_in_provider_http_error_log`) to inject `httpx.AsyncClient(transport=httpx.MockTransport(...))`.
- [x] **Add deterministic unit tests in `tests/unit/tooling/test_fast_suite_hermeticity.py`:**
  - Assert `socket.create_connection(("127.0.0.1", 5433), timeout=0.1)` and `sock.connect_ex(("127.0.0.1", 5433))` raise `FastSuiteNetworkBlockedError` immediately inside the fast-suite.
  - Assert `socket.socketpair()`, `asyncio.run(...)`, and FastAPI `TestClient` continue to succeed.
  - Assert `is_fast_suite_guarded` skips `tests/integration/...` paths and `integration`/`pg18` markers, and blocks infra ports even when `allow_local_socket=True`.
  - Assert `sql_datasource_freshness.py` helpers fail closed on `engine=None` and `datasource_webhooks` routes do not mutate `app.state.db_engine`.

### 2.2 Lot 2 — Unconditional Bounded Concurrency in Vitest
- [x] **Update `apps/web/vitest.config.ts` and `packages/ui/vitest.config.ts`:**
  - Resolve `maxWorkers` unconditionally (outside `isCoverageRun`) via `resolveVitestMaxWorkers()` (default `4`, overridable via positive-integer `VITEST_MAX_WORKERS` env var, preserving CLI `--maxWorkers` precedence).
  - Keep `testTimeout` untouched (`isCoverageRun ? { testTimeout: 15000 } : {}` in `apps/web/vitest.config.ts`, default `5000ms` otherwise).

### 2.3 Lot 3 — Unstaged Deletion Resilience in `test_confidentiality_scrub_hygiene.py`
- [x] **Refactor `tests/unit/tooling/test_confidentiality_scrub_hygiene.py`:**
  - Parameterize `_tracked_files(repo_root: Path = REPO_ROOT, *, existing_only: bool = False) -> list[str]` to skip paths missing from the working tree when `existing_only=True`.
  - Extract `find_forbidden_filename_violations(repo_root: Path = REPO_ROOT) -> list[str]` and `find_forbidden_content_violations(repo_root: Path = REPO_ROOT) -> list[str]`.
  - Add isolated `tmp_path` git-repo tests verifying unstaged deletion resilience and continued violation detection on remaining tracked files.

### 2.4 Lot 4 — Verification Matrix (Individual Commands, Exit Code `0` Required)
Run individually (no `&&` chains, `timeout -k 10s` on long commands) after the final edit:
1. Targeted Python fast-suite tests (with `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC=1`):
   - `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC=1 .venv/bin/pytest -q --tb=short tests/security/test_routes_scope_and_observer_hardening.py tests/unit/tooling/test_fast_suite_hermeticity.py tests/unit/tooling/test_confidentiality_scrub_hygiene.py`
2. Full fast-suite sweep (to verify whether any other fast-suite tests attempt TCP connections):
   - `timeout -k 10s 300s env ORCIA_DISABLE_PG_BOOTSTRAP_SYNC=1 .venv/bin/pytest -q --tb=short -n 4 --dist loadfile -m "not contract_fuzz and not perf" tests/unit tests/security tests/contract tests/conformance tests/evals`
3. Vitest without `--coverage` and without CLI `--maxWorkers`:
   - `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run --reporter=dot src/__tests__/i18n-hardcoded-locale-ast-audit.test.ts`
   - `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/ui exec vitest run --reporter=dot src/__tests__/rgaa-modals-escape-unsaved-guard.test.tsx`
   - `timeout -k 10s 180s env DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run --reporter=dot`
   - `timeout -k 10s 180s env DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/ui exec vitest run --reporter=dot`
4. Python static & architectural gates:
   - `.venv/bin/ruff check <touched_python_files>`
   - `.venv/bin/ruff format --check <touched_python_files>`
   - `.venv/bin/mypy --strict <touched_python_files>`
   - `.venv/bin/python scripts/lint_tests.py`
   - `.venv/bin/python scripts/lint_spine.py`
   - `.venv/bin/python scripts/generate_test_fixture_index.py --check`
   - `.venv/bin/python scripts/check_implementation_docs.py`
5. Executable `diff-cover >= 80%` on touched Python lines (via `coverage run --parallel-mode` + `coverage combine` + `coverage xml` + `.venv/bin/diff-cover coverage.xml --compare-branch=HEAD`).
6. Update `§3. Summary of Changes` in this TLR with exact modified files, verification commands, exit codes, and fast-suite TCP-leak sweep results.

---

## 3. Summary of Changes

### 3.1 Modified & Created Files
- **Created:**
  - `tests/_fast_suite_socket_guard.py` — Pure stdlib TCP socket guard intercepting `AF_INET`/`AF_INET6` `connect`/`connect_ex` in fast-suite runs, raising `FastSuiteNetworkBlockedError(RuntimeError)` with target `host:port` while preserving `AF_UNIX`, `socket.socketpair()`, `TestClient`/`ASGITransport`, `tests/integration/`, and exempt markers (`integration`, `pg18`, `e2e`, `perf`, `contract_fuzz`). Reserved infra ports (`5432, 5433, 6379, 6380, 8333, 9000, 9200, 9333`) and non-loopback hosts remain blocked even under `@pytest.mark.allow_local_socket`.
  - `tests/unit/tooling/test_fast_suite_hermeticity.py` — Deterministic unit tests verifying PG18/external TCP blocking, `socketpair()`/`asyncio`/`TestClient` allowance, path/marker exclusions, infra-port enforcement under `allow_local_socket=True`, null-engine fail-closed helpers, and non-poisoning of `app.state.db_engine` by datasource webhook/staleness routes.
  - `docs/implementation-artifacts/tech-lead-reports/2026-12-04-fix-test-hermeticity-defects-tech-lead-report.md` — Tech Lead Report (`§1–§3`).
- **Modified:**
  - `tests/conftest.py` — Wired autouse `_enforce_fast_suite_socket_hermeticity` fixture.
  - `pyproject.toml` — Registered `allow_local_socket` pytest marker.
  - `tests/README.md` — Regenerated fixture index via `scripts/generate_test_fixture_index.py`.
  - `apps/api/src/orcia_api/routers/datasource_webhooks.py` — Replaced `get_or_create_shared_db_engine(request)` with `get_configured_db_engine(request)` in `ingest_datasource_webhook` and `reconcile_workspace_staleness` (guarded with `if engine is not None else []`).
  - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` — Added `AsyncEngine | None` typing and fail-closed `engine is None` guards to `get_datasource_webhook_context_from_postgres18`, `record_webhook_delivery_and_outbox`, and `update_datasource_freshness_state`.
  - `tests/security/_routes_hardening_fixtures.py` — Removed obsolete `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` and added `ORCIA_ENV_FILE="/nonexistent/.env"` + `delenv("DATABASE_URL")` / `delenv("ORCIA_ENABLE_PG_SESSION_MAKER")`.
  - `tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py` — Added `@pytest.mark.allow_local_socket` to `test_sandbox_daemon_http_auth_tmp_isolation_and_roles_cli`.
  - `tests/security/test_epic_18_sources_and_codegraph_security.py` — Refactored `test_zero_canary_secret_in_provider_http_error_log` to inject `httpx.MockTransport` instead of dialing `127.0.0.1:59999`.
  - `apps/web/vitest.config.ts` & `packages/ui/vitest.config.ts` — Applied unconditional `maxWorkers: resolveVitestMaxWorkers()` (default `4`, positive-integer `VITEST_MAX_WORKERS` override, CLI `--maxWorkers` precedence preserved, `testTimeout` untouched).
  - `tests/unit/tooling/test_confidentiality_scrub_hygiene.py` — Filtered out deleted working-tree files in `_tracked_files(..., existing_only=True)`, extracted `find_forbidden_filename_violations` / `find_forbidden_content_violations`, and added `tmp_path` git-repo regression tests.
  - `docs/implementation-artifacts/tech-lead-reports/README.md` — Regenerated via `scripts/generate_tlr_index.py`.

### 3.2 Architectural Choice Summary
- **`resolve_run_workspace_server_side` & `test_routes_scope_and_observer_hardening.py`:** Kept `test_routes_scope_and_observer_hardening.py` in the fast `tests/security/` tier (since live PG18 coverage for those exact routes already exists in `tests/integration/api/test_routes_scope_hardening_postgres18.py`) and eliminated the root cause of `app.state.db_engine` poisoning by switching `datasource_webhooks.py` to `get_configured_db_engine(request)` with null-safe fail-closed PG18 helpers and proper env isolation in `_routes_hardening_fixtures.py`.
- **Fast-suite socket guard:** Implemented via stdlib `socket.socket.connect`/`connect_ex` monkeypatching (zero new third-party dependencies, `lint_spine.py` = `0`).

### 3.3 Verification Results & Fast-Suite Sweep
- **Targeted Python hermeticity suite** (`ORCIA_DISABLE_PG_BOOTSTRAP_SYNC=1 .venv/bin/pytest -q --tb=short tests/security/test_routes_scope_and_observer_hardening.py tests/security/test_epic_18_sources_and_codegraph_security.py tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py tests/unit/tooling/test_fast_suite_hermeticity.py tests/unit/tooling/test_confidentiality_scrub_hygiene.py`): **Exit `0`** (80 passed).
- **Full fast-suite sweep** (`timeout -k 10s 300s env ORCIA_DISABLE_PG_BOOTSTRAP_SYNC=1 .venv/bin/pytest -q --tb=short -n 4 --dist loadfile -m "not contract_fuzz and not perf" tests/unit tests/security tests/contract tests/conformance tests/evals`): **0 `FastSuiteNetworkBlockedError` failures** across all 1,600+ fast-suite tests, confirming no other fast-suite tests attempt unauthorized TCP socket connections. *(Observed 3 unrelated failures in the initial sweep prior to index sync: 2 expected `tech-lead-reports/README.md` drift checks subsequently fixed and re-verified green below, and 1 pre-existing untouched failure on `HEAD` `3a83a5f5` in `tests/unit/test_e2e_reset_day0_guard.py::test_reset_day0_environment_reads_state_when_omitted`.)*
- **Vitest (no `--coverage`, no CLI `--maxWorkers`):**
  - `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run --reporter=dot src/__tests__/i18n-hardcoded-locale-ast-audit.test.ts`: **Exit `0`** (1 file, 3 tests in 11.60s).
  - `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/ui exec vitest run --reporter=dot src/__tests__/rgaa-modals-escape-unsaved-guard.test.tsx`: **Exit `0`** (1 file, 10 tests in 6.48s).
  - `timeout -k 10s 180s env DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/ui exec vitest run --reporter=dot`: **Exit `0`** (49 files, 167 tests in 35.56s).
  - `timeout -k 10s 180s env DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run --reporter=dot`: **Exit `0`** (117 files, 421 tests in 140.37s).
  - `pnpm --filter @orcia/web typecheck` & `pnpm --filter @orcia/ui typecheck` & `pnpm --filter @orcia/web lint` & `pnpm --filter @orcia/ui lint`: **Exit `0`**.
- **Static & Architectural Gates:**
  - `.venv/bin/ruff check` & `.venv/bin/ruff format --check` (all 9 touched Python files): **Exit `0`**.
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker tests/_fast_suite_socket_guard.py tests/conftest.py tests/security/test_epic_18_sources_and_codegraph_security.py tests/unit/tooling/test_fast_suite_hermeticity.py tests/unit/tooling/test_confidentiality_scrub_hygiene.py`: **Exit `0`** (`970` source files, 0 issues; pre-existing mypy errors remain only in untouched lines of `test_story_7_0c` and `_routes_hardening_fixtures.py`).
  - `.venv/bin/python scripts/lint_tests.py`: **Exit `0`**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **Exit `0`** (`ok: true`, `0` findings).
  - `.venv/bin/lint-imports`: **Exit `0`** (`5 kept, 0 broken`).
  - `.venv/bin/python scripts/generate_test_fixture_index.py --check`: **Exit `0`**.
  - `.venv/bin/python scripts/check_implementation_docs.py` & `tests/unit/test_site_catalog_sync.py` & `tests/unit/tooling/test_generate_tlr_index.py`: **Exit `0`** (post TLR index sync).
- **Executable `diff-cover`:** `100%` (`11/11` changed executable lines covered in `datasource_webhooks.py` and `sql_datasource_freshness.py`; `.venv/bin/python -m diff_cover.diff_cover_tool coverage.xml --compare-branch=HEAD --fail-under=80` exited **`0`**).
