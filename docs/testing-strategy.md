# ORCIA Test Strategy, Honest Coverage & Anti-Bloat Governance (`AD-17`)

> **Human & Onboarding Reference Only (`R-READ-02`)**: AI agents MUST NOT full-read this document during routine story execution. Operational test constraints live directly in `AGENTS.md`, `TECH-LEAD-REPORT-TEMPLATE.md`, and the on-demand playbooks under `docs/agent-playbooks/`. Use `grep_search` + bounded line reads here only when an exceptional reference detail is needed (e.g., monorepo `mutmut` configuration).

This document is the **Single Source of Truth (SSOT)** for ORCIA's scoped `AD-17` verification pyramid, honest executable coverage policy, anti-coverage-padding guardrails, runtime budgets, and test consolidation protocol.

---

## 1. Philosophy & Five Non-Negotiable Principles

A test suite protects an agentic orchestration platform only when it locks **real system seams and behavioral invariants** — without degenerating into coverage-padding, brittle mock choreography, or duplicated slow suites.

1. **Behavioral Sobriety & Anti-Coverage-Padding**:
   - Every test MUST lock a clear business invariant, boundary condition, security boundary, or failure mode.
   - Never write tests solely to inflate coverage metrics (`*_cov.py`, `*_for_90_coverage`, zero-assertion tests, mock-only call-chain tests that do not observe state or contract outputs, "no-throw" tests, or tests exercising purely declarative schemas/locales/error catalogs).
   - **Extend-Before-Create & Single Canonical Layer**: extend existing domain matrices (`@pytest.mark.parametrize`) before creating new files, and maintain **one** canonical exhaustive matrix per invariant (plus at most one thin wiring test per entry point — never mirror matrices across `tests/unit/` and `tests/security/`).
2. **Zero Simulated Persistence in Integration & E2E**:
   - Fast unit tests (`L1a`) use lightweight domain fakes under `tests/unit/fakes/`.
   - From `L2` (Integration) and `L5` (End-to-End) onward, 100% of persistence tests run against real PostgreSQL 18 + `pgvector`, Redis 7.4, and SeaweedFS S3 containers to verify real SQL constraints (`UUIDv7`, append-only triggers `BEFORE UPDATE OR DELETE RAISE EXCEPTION`, GIN/HNSW indexes, `FOR UPDATE SKIP LOCKED`, `LOCK TABLE ... IN EXCLUSIVE MODE`, Redis `SET NX`).
3. **Full Vertical Wiring (`UI -> OpenAPI SDK -> FastAPI -> Domain -> PG18`) & `F5` Survival**:
   - Features touching persistence or UI state are verified across the real boundary: HTTP requests via `AsyncClient(transport=ASGITransport(app=app))` followed by direct PostgreSQL 18 `SELECT` assertions on the backend, and `unmount()` -> `render()` (Vitest) or `page.reload()` (Playwright E2E) on the frontend.
4. **Absolute Determinism & `$0` CI Cost for AI Calls**:
   - Automated tests never call billed external LLM APIs. `DeterministicCassetteLLM` and Golden Datasets (`tests/evals/golden/*.jsonl`) guarantee 100% reproducible, `$0` verification of prompt assembly, citation stripping (`[S1]/[G1]/[O1]`), human-anchor refusal (`FR-4`), and model orthogonality (`AD-10`).
5. **Bijective Capability Traceability (`capabilities.yaml`)**:
   - Every FastAPI route and TanStack Router screen maps to a `CAP-xxx` entry in `docs/product/capabilities.yaml`. Every `live` capability MUST reference existing test files in `tests:` with `verification: runtime` (enforced by `pnpm site:check`).

---

## 2. Scoped `AD-17` Test Pyramid & Layer Decision Matrix

Stories MUST NOT blindly add tests across all layers. Every Tech Lead Report (`§2.5`) scopes testing strictly to **impacted layers** and explicitly marks unimpacted layers as `N/A (<justification>)`.

```mermaid
flowchart TD
    subgraph Pyramid["ORCIA Scoped Test Pyramid (AD-17)"]
        L5["L5 — Isolated Dual-Server E2E (Playwright)\napps/web/e2e/ | Only when explicitly required by story ACs"]
        L4["L4 — Cognitive, Citation & Ontology Evals ($0)\ntests/evals/ + tests/evals/golden/*.jsonl + DeterministicCassetteLLM"]
        L3["L3 — OpenAPI 3.1 Contract (0-diff) & Connector Conformance\ntests/contract/ + tests/conformance/ (contract_fuzz excluded from fast runs)"]
        L2["L2 — Vertical Integration on Real Containers\ntests/integration/ via SharedIntegrationTopology (PG18 + Redis + SeaweedFS)"]
        L1["L1a / L1b — Fast Unit, Property-Based, UI Components & AST Audits\ntests/unit/ (< 100ms target, <= 5 mocks) | Vitest (apps/web, packages/ui, packages/api-client)"]
    end

    subgraph CrossCutting["Cross-Cutting Blocking Gates"]
        SEC["Security & Red-Team (tests/security/)\nSingle canonical matrices: SSRF, RBAC, 403 Observer, Tenant Isolation, Canary Secrets"]
        PERF["Performance Benchmarks (@pytest.mark.perf)\nIsolated from --cov; true p95 over >= 20 warm samples"]
        REG["Capabilities Registry & Test Hygiene\npnpm site:check | scripts/lint_tests.py | scripts/agent_check.py budget"]
    end

    L1 --> L2 --> L3 --> L4 --> L5
    SEC -.-> L1
    SEC -.-> L2
    SEC -.-> L5
    REG -.-> L1
    REG -.-> L2
    REG -.-> L5
```

### Layer Scoping & Explicit `N/A` Criteria

| Layer                               | Directory / Scope                                                                             | When Required                                                                                                                                   | Explicit `N/A` Criteria (Do NOT Add Tests)                                                                         | Hard Runtime / Structural Constraints                                                                                                                                                                                 |
| :---------------------------------- | :-------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **L1a — Python Unit**               | `tests/unit/`                                                                                 | Pure domain logic, state machines, validators, parsing, pure helpers, architectural AST gates                                                   | Purely declarative schemas/locales/error catalogs; security rules already locked exhaustively in `tests/security/` | `< 100 ms` target (`<= 1.0 s` hard cap via `agent_check.py budget`); `<= 5` mocks target (`> 10` forbidden); zero per-test `create_app()`; run parallel (`-n auto` / `-n 4 --dist loadfile`)                          |
| **L1b — TS / React Unit**           | `apps/web/src/__tests__/`, `packages/ui/src/__tests__/`, `packages/api-client/src/__tests__/` | UI components, state transitions, RGAA/keyboard guards, `fr`/`en` i18n, `F5` unmount/remount                                                    | Backend-only, docs, or config stories                                                                              | Zero `isJsdom` short-circuits; fail-closed OpenAPI mocks; split monolithic UI test files `> 1,000` L when touched                                                                                                     |
| **L2 — Real Container Integration** | `tests/integration/`                                                                          | SQL queries, Alembic migrations, transactions, triggers, PG18 `pgvector`, Redis locks/outbox, SeaweedFS S3, HTTP->DB vertical wiring            | Pure Python logic, UI-only, prompt-text-only, or config changes with no persistence/SQL/broker impact              | Mandatory `SharedIntegrationTopology` (`_shared_topology_fixture.py`); standalone container ONLY for crash/kill/restart justified in TLR `§1.2`; real `SELECT` or SQL catalog assertions; never `pytest --cov` plugin |
| **L3 — Contract & Conformance**     | `tests/contract/`, `tests/conformance/`                                                       | FastAPI route/schema changes, RFC 9457 error envelopes, new/modified `ConnectorPort` implementations                                            | Internal refactors with zero API schema, error envelope, or connector port changes                                 | Session-scoped read-only `create_app()` + `app.openapi()` fixture; `0-diff` OpenAPI SDK & Vitest mocks; exclude `contract_fuzz` from fast runs                                                                        |
| **L4 — Cognitive Evals (`$0`)**     | `tests/evals/`                                                                                | Prompt assembly (`AssistantHarness`), citation verifier, human-anchor refusal, ontology conflict rules, golden datasets                         | Non-cognitive backend/UI/infra stories                                                                             | `$0` `DeterministicCassetteLLM` only; `0` phantom citations                                                                                                                                                           |
| **Security / Red-Team**             | `tests/security/`                                                                             | Auth/IAM, RBAC/ABAC, SSRF, `READ_ONLY_OBSERVER`, webhook HMAC, tenant isolation, prompt sanitization, canary secrets                            | Changes with zero security boundary or privilege impact                                                            | **Single canonical matrix per policy** (plus at most 1 thin wiring check per entry point); zero mirroring in `tests/unit/`                                                                                            |
| **L5 — Playwright E2E**             | `apps/web/e2e/`                                                                               | ONLY when explicitly required by the story Acceptance Criteria (new end-to-end user journey, multi-actor SSE, or critical UI/navigation change) | Backend-only stories, internal refactors, or flows already covered by existing E2E specs                           | Zero `waitForTimeout(...)`, zero `.only`, zero untracked `.skip`; `@mobile` explicit (`testMatch`); never repeat Day-0 boot/smoke assertions in feature specs                                                         |
| **Perf — Latency Benchmarks**       | `@pytest.mark.perf`                                                                           | Hot-path SQL/prompt/cache SLA regressions                                                                                                       | Standard functional stories                                                                                        | Excluded from default fast runs and ALL coverage instrumentation; true `p95` computed over `>= 20` warm samples                                                                                                       |

---

## 3. Honest Coverage Policy, Risk Tiers & Mutation Verification

Headline global percentages hide blind spots when inflated by 0-branch declarative files. ORCIA enforces **honest, executable, risk-tiered coverage**:

### 3.1 Declarative Exclusions (`[tool.coverage.run] omit`)
Declarative and test-only files MUST NOT inflate coverage metrics and MUST NOT receive dedicated padding tests:
- `apps/api/src/orcia_api/schemas/*` (Pydantic DTO definitions)
- `apps/api/src/orcia_api/locales/*` and `packages/orcia-core/src/orcia_core/**/*_locales.py`
- `*_error_catalog.py` and static exception-class registries
- Pure protocol/interface definitions (`packages/orcia-core/src/orcia_core/ports/*.py`, `orcia_kernel/*.py` re-exports)
- Test-only runtime hooks (`apps/api/src/orcia_api/routers/e2e_test_hooks.py`, `packages/orcia-core/src/orcia_core/testing/*`)
- Generated TypeScript SDK (`packages/api-client/src/generated/*`)

Use `# pragma: no cover` only for genuinely unreachable defensive guards or typing-only branches, with an inline rationale.

### 3.2 Risk-Tiered Coverage & Mutation Targets

| Risk Tier                            | Scope                                                                                                                                                                                                                                                                                                                                                                                                                                            | Required Gate                                                                                                                         |
| :----------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------ |
| **Default (All Executable Changes)** | All modified executable lines across `apps/api`, `packages/orcia-core`, `packages/orcia-connectors`, `apps/worker`                                                                                                                                                                                                                                                                                                                               | `diff-cover >= 80%` on executable diff lines (combined Unit + PG18 coverage via `coverage run --parallel-mode` + `coverage combine`). |
| **Tier-1 High-Risk Modules**         | Auth / IAM / OIDC / 2FA (`_auth_*`, `_iam_*`, `hierarchical_rbac.py`); LLM Bridge & Prompt Sanitization (`assistant_llm_*`, `_assistant_prompt_sanitization.py`, `_assistant_context_assembly.py`); Destructive Ops & Isolation (`_workflows_delete_routes.py`, `_personal_workspace_sync.py`, `_org_units_*`, `assistant_folders_and_sharing.py`); Core Pack Closure & Export (`_pack_closure_analyzer.py`, `_pack_export_*`, `rag/reindex.py`) | **`>= 80%` real branch coverage** (excluding declarative omits) AND **`>= 75%` `mutmut` mutation score**.                             |
| **Frontend (TypeScript / React)**    | `apps/web/src/`, `packages/ui/src/` (excluding `packages/api-client/src/generated/`)                                                                                                                                                                                                                                                                                                                                                             | Measured via `pnpm turbo run test -- --coverage`; prioritize behavioral state, RGAA, and `F5` survival over line counts.              |

### 3.3 Monorepo `mutmut` Execution (`apps/api`)
When running `mutmut` on `apps/api` modules, run from the `apps/api` working directory (with `[tool.mutmut] source_paths = ["src"]` and `also_copy = ["../../packages", "../../tests", "../../scripts", "../../packs"]`, `pytest_add_cli_args = ["-q", "--no-cov", "-c", "../../pyproject.toml"]`) so module keys resolve as `orcia_api.*` rather than `apps.api.src.orcia_api.*`. Always delete `mutants/` afterward and keep `mutants/` gitignored.

---

## 4. Operational Standards per Layer

### 4.1 Python Unit (`L1a`) & Contract (`L3`)
- **Mock Cap**: target `<= 5` mocks per test; **`> 10` mocks is forbidden** (enforced via `scripts/lint_tests.py`). Never write white-box tests coupled to SQLAlchemy session/connection call sequences; use `tests/unit/fakes/` or promote the check to an `L2` PG18 test.
- **No Repeated App Boot**: never invoke `create_app()` or `app.openapi()` per unit test. Contract and route-audit tests (`tests/contract/`, OpenAPI security/route AST audits) MUST share a **read-only session-scoped `create_app()` fixture**.
- **No Unverified Helpers or No-Throw Checks**: every test must assert observable state, return values, or RFC 9457 error contracts (helpers named `_assert*` / `_run_*_assertions` are valid when containing real assertions).
- **Coverage vs `testcontainers` (`R-CORE-03`)**: never combine the `pytest --cov` plugin with `testcontainers` (causes greenlet stalls). When combined Unit + PG18 coverage is required (Stage 3 / CI), use `coverage run --parallel-mode -m pytest --no-cov ...` followed by `coverage combine` and `coverage xml`. Never collect coverage on `@pytest.mark.perf`.

### 4.2 Real Container Integration (`L2`)
- **Mandatory Shared Topology**: all PG18/Redis/S3 integration tests MUST use `tests/integration/_shared_topology_fixture.py` (`SharedIntegrationTopology` with per-test template database cloning).
- **Standalone Container Exception**: spawning a dedicated container is permitted ONLY for infrastructure crash/kill/restart scenarios explicitly justified in TLR `§1.2`.
- **Standardized Image Tags**: `pgvector/pgvector:pg18`, `redis:7.4.2-alpine`, `chrislusf/seaweedfs:4.17` (no mixed Redis tags or legacy MinIO images).
- **Alembic Reversibility**: migration reversibility tests (`upgrade -> downgrade -> upgrade`) MUST assert real PostgreSQL catalog state (`information_schema` / `pg_indexes` / triggers) before and after downgrade/re-upgrade — never only `subprocess.run(..., check=True)`.
- **Zero Overrides**: `L2` HTTP tests boot real `create_app()` without `dependency_overrides` or manual `app.state.*` injection and confirm writes via SQL `SELECT`.

### 4.3 Security (`tests/security/`)
- Maintain **one** canonical parametrized security matrix per policy (e.g., SSRF `is_safe_llm_endpoint_url`, Codegraph RBAC, webhook HMAC, `READ_ONLY_OBSERVER` `403`, tenant/confidential isolation, canary secret redaction).
- Entry-point tests outside `tests/security/` verify at most that the endpoint delegates to the canonical guard (1 thin wiring check), never repeating the full payload/role matrix.

### 4.4 Frontend (`L1b`) & Playwright E2E (`L5`)
- **Vitest (`L1b`)**: zero ad-hoc `isJsdom` checks (centralized in `apps/web/src/lib/runtimeEnv.ts`); fail-closed OpenAPI transport mocks (`vitest.setup.ts`); split monolithic UI test files exceeding `1,000` lines by feature area when touched.
- **Playwright E2E (`L5`)**: runs against the isolated dual-server stack (`orcia_e2e` ephemeral PG18 + Redis via `infra/scripts/e2e/e2e_stack.py`, API `:8100` with `ORCIA_USE_CASSETTE_LLM=true` and zero `ORCIA_E2E_SEED_FIXTURES`, Vite `:3101`).
  - **Zero `waitForTimeout(...)`**: wait on locators, network responses, or DOM state.
  - **Zero `.only` and zero untracked `.skip` / `.fixme`**.
  - **Desktop vs Mobile Separation**: `mobile-companion` executes ONLY specs explicitly tagged `@mobile` or matched by `testMatch` in `apps/web/playwright.config.ts` (never execute desktop-only specs on mobile just to skip them internally).
  - **No Repeated Smoke**: do not duplicate Day-0 admin boot or global shell smoke checks across feature specs.

---

## 5. Controlled Test Consolidation Protocol & Preserved Categories

Reducing redundant tests is encouraged when mathematically verified. Raw line-count ratchets (`added_assert_lines >= removed_assert_lines`) MUST NOT block valid deduplication or parametrization.

### 5.1 Consolidation Rules (When Removing or Merging Tests)
Any story or cleanup batch that merges, parametrizes, or deletes existing tests MUST:
1. Declare the exact redundant nodes and their canonical owner in **TLR `§1.2` & `§2.5`** (`Consolidate/Delete`) and obtain Architect (`pro`) approval.
2. Record the `mutmut` baseline on the target production module(s) before deletion.
3. Verify **`0` new surviving mutants** after consolidation and record the proof in **TLR `§3.2`**.
4. Update `docs/product/capabilities.yaml` `tests:` if any referenced test file is retired, and run `pnpm site:sync && pnpm site:check`.

### 5.2 Explicitly Preserved Categories (Do NOT Delete on Coverage Subsumption Alone)
- **OpenAPI, Route & Architectural AST Gates** (`test_openapi_contract.py`, `test_openapi_security.py`, architectural anti-pattern and route audits) — keep distinct invariants; optimize runtime via session-scoped `create_app()`.
- **Parametrized Decision-Table & Security Matrices** (IDOR, public OpenAPI classification, prompt-injection neutralization, observer/cross-tenant `403` matrices).
- **Clean, Fast Unit Tests** (`< 100 ms`, `<= 3` mocks) even when their lines are also exercised by slower `L2` PG18 integration tests.

---

## 6. Automated Anti-Test-Debt Guardrails

| #      | Guardrail                                              | Enforcement Mechanism                                                                                                           | Defect Prevented                                                                                                                                                                                                                                                   |
| :----- | :----------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------ | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1**  | **Capability <-> Route <-> Test Bijection**            | `infra/scripts/capabilities_registry.py`, `pnpm site:check`                                                                     | Orphan API/SPA routes or `live` capabilities without real test files.                                                                                                                                                                                              |
| **2**  | **Anti-Bloat, Anti-Padding & Security Test Lint**      | `scripts/lint_tests.py` (strict default)                                                                                        | Fake SQL engines in `tests/unit/`, new `test_story_*` files, unguarded workspace/run routes, zero-assertion tests, `> 10` mocks ratchet, padding names (`*_cov.py` / `*_for_90_coverage`), Playwright `waitForTimeout`/`.only`, and unapproved assertion removals. |
| **3**  | **Runtime Budget Gate**                                | `scripts/agent_check.py budget` + `scripts/test_budgets.json`                                                                   | Slow unit tests (`> 1.0 s` outside allowlist) and wall-time drift (`tests/unit <= 120 s`, `evals+security+contract <= 45 s`).                                                                                                                                      |
| **4**  | **Honest Executable Diff-Cover & Tier-1 Mutation**     | `coverage combine` + `diff-cover >= 80%` + `mutmut` (`>= 75%` Tier-1)                                                           | Coverage illusion from declarative files and under-tested Auth/LLM/deletion/pack logic.                                                                                                                                                                            |
| **5**  | **UI Wiring & Fail-Closed OpenAPI Mocks**              | `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `vitest.setup.ts`, `generate_vitest_openapi_mocks.py --check`            | Dead UI buttons, `.catch(() => undefined)`, mismatched `data-testid`, or empty `{}` mock responses.                                                                                                                                                                |
| **6**  | **Centralized `isJsdomTestEnv()` & `F5` Survival**     | `runtime-env-guard-audit.test.ts` + Vitest `unmount()`/`render()` + Playwright `page.reload()`                                  | Ephemeral `useState` stores lost on reload or divergent jsdom branches.                                                                                                                                                                                            |
| **7**  | **AST Anti-Pattern & Async Hygiene (`TID251`)**        | `test_codebase_architectural_anti_patterns_audit.py`, `ruff` (`TID251`)                                                         | Sync HTTP/DB clients in routers, fake `.split(" ")` SSE streaming, vendor coupling, silent `except Exception:`.                                                                                                                                                    |
| **8**  | **Zero Mock / Fictional Data in Production**           | `test_zero_fictional_data_and_mocks_in_prod.py`                                                                                 | Test doubles (`InMemory*`, `DeterministicCassetteLLM`) or fixture strings leaking into production packages.                                                                                                                                                        |
| **9**  | **Hexagonal Architecture Contracts (`AD-19`/`AD-20`)** | `.venv/bin/lint-imports`, `scripts/lint_spine.py`                                                                               | Package cycles, cross-domain `_internal` imports, SDKs in domain/ports, undeclared dependencies.                                                                                                                                                                   |
| **10** | **Pre-Implementation TLR & Architect Gate (`pro`)**    | `TECH-LEAD-REPORT-TEMPLATE.md` (`§1.2`, `§1.4`, `§2.5`), `scripts/check_implementation_docs.py`, `scripts/check_agent_rules.py` | Unscoped "Full-Pyramid" bloat, duplicate story files, and standalone container proliferation before code is written.                                                                                                                                               |

---

## 7. Domain-Oriented Naming, Granularity & Canonical Pytest Markers

### 7.1 Naming & File Granularity
- **Zero Story/Epic Traces in Names**: never embed Epic (`epic_8`), Story (`story_3_2b`), AC (`ac1`), or UJ (`uj10`) identifiers in test filenames, classes, Python `def test_*` names, or Vitest `describe`/`it` titles. Name everything by **domain and verified invariant**:
  - `tests/unit/test_<domain>_<invariant>.py`
  - `tests/integration/test_<domain>_<vertical_flow>_postgres18.py`
  - `tests/security/test_<policy>_matrix.py`
  - `apps/web/e2e/<NN>-<user-journey>.spec.ts`
  - `packages/*/src/__tests__/<domain-or-invariant>.test.ts(x)`
- **Story Traceability Metadata**: tag Python tests with `@pytest.mark.story("<id>")` when story traceability is needed (enforced alongside the `test_story_*` filename ban in `scripts/lint_tests.py`).
- **File Size vs Cohesion (`<= 300–400` L)**: keep test files readable by splitting along **coherent subdomains or capabilities**, never by creating a new file per story. Prefer compact `@pytest.mark.parametrize` tables over duplicated test functions.

### 7.2 Canonical Pytest Marker Taxonomy
All Python tests MUST use only registered markers from `pyproject.toml`:

| Marker          | Purpose                                                   | Default Fast Run                    | Coverage Allowed                                                  |
| :-------------- | :-------------------------------------------------------- | :---------------------------------- | :---------------------------------------------------------------- |
| `unit`          | Fast isolated tests (`< 100 ms` target)                   | Included                            | Yes                                                               |
| `security`      | Canonical security & red-team matrices                    | Included                            | Yes                                                               |
| `contract`      | OpenAPI 3.1, RFC 9457, connector conformance              | Included                            | Yes                                                               |
| `eval`          | `$0` deterministic cognitive/citation evals               | Included                            | Yes                                                               |
| `integration`   | Real PG18 / Redis / SeaweedFS container tests             | Excluded (`tests/integration/`)     | Stage 3 / CI via `coverage run --parallel-mode` + `--no-cov` only |
| `perf`          | Latency/SLA benchmarks (`>= 20` warm samples, true `p95`) | Excluded (`-m "not perf"`)          | **Never** (`--no-cov` mandatory)                                  |
| `contract_fuzz` | Heavy Schemathesis fuzzing (`agent_check.py fuzz`)        | Excluded (`-m "not contract_fuzz"`) | No                                                                |
| `story("<id>")` | Optional traceability metadata                            | N/A                                 | N/A                                                               |

---

## 8. Reference Commands & `scripts/agent_check.py` Runner Contract

Agents MUST invoke `scripts/agent_check.py` (wrapped in `timeout -k 10s`) rather than chaining `ruff && mypy && pytest` shell one-liners.

### 8.1 Runner Stages (`scripts/agent_check.py`)
- **Environment**: auto-resolves `<repo>/.venv` (or `ORCIA_VENV`) and builds `PYTHONPATH` from `pyproject.toml`.
- **`static`**: runs `ruff format` + `ruff check --fix` (never `--unsafe-fixes`) on touched `.py` files, then check-only `ruff check`, `ruff format --check`, `mypy --strict` (touched packages), `lint-imports`, `scripts/export_openapi.py --check`, `scripts/generate_vitest_openapi_mocks.py --check`, `scripts/check_agent_rules.py`, `scripts/generate_test_fixture_index.py --check`, strict `scripts/lint_tests.py`, TS `lint` + `typecheck`, `lint_spine.py`, and `detect-secrets-hook` on touched files. (`--files` never writes a full-worktree `static` receipt.)
- **`impact`**: selects touched tests, reverse-import targets (static AST graph), FastAPI router-prefix HTTP tests, fast always-run audits, and `vitest related`; supports `--maxfail N` and `--explain`.
- **`full`**: runs `tests/unit` (receipt-skippable), `tests/evals tests/security tests/contract -m "not contract_fuzz and not perf"`, impacted PG18 suites + `coverage combine` + `diff-cover >= 80%`, full Vitest suites (`full-vitest`, receipt-skippable), `scripts/check_implementation_docs.py`, and `pnpm site:check`.
- **`budget`**: runs raw `--no-cov` wall-time and per-test duration checks against `scripts/test_budgets.json` (`tests/unit <= 120 s`, `evals+security+contract <= 45 s`, no unit test `> 1.0 s` outside `slow_unit_test_allowlist`).
- **`all`**: runs `static`, `impact`, and `full` sequentially.
- **`fuzz`**: runs slow Schemathesis fuzzing (`tests/contract -m contract_fuzz`).
- **Output & Receipts**: passing/skipped stages emit 1 line (`PASS [...]` or `SKIP [...]`); failures print every failing ID, `<= 3` compact tracebacks, and `LOG: .agent_check/logs/<stage>-<ts>.log`. Deterministic receipts live in `.agent_check/receipts/` (`--no-skip` forces re-execution; integration and E2E are never skippable).

### 8.2 Direct Reference Commands (Manual / Diagnostic Use)
```bash
# Fast Python suites (parallel, no coverage overhead, excluding fuzz & perf)
.venv/bin/pytest tests/unit tests/security tests/contract tests/evals -n auto --dist loadfile --no-cov -m "not contract_fuzz and not perf" -q

# Executable diff-cover (non-container or Stage 3 combined with PG18 via --no-cov)
.venv/bin/coverage run --parallel-mode -m pytest --no-cov -q --tb=short <targets>
.venv/bin/coverage combine && .venv/bin/coverage xml
.venv/bin/python -m diff_cover.diff_cover_tool coverage.xml --compare-branch=main --fail-under=80
rm -f .coverage .coverage.* coverage.xml

# Runtime budget check (raw --no-cov wall time & per-test cap)
.venv/bin/python scripts/agent_check.py budget

# Targeted mutation testing (from apps/api for orcia_api.* modules)
(cd apps/api && ../../.venv/bin/mutmut run) && rm -rf apps/api/mutants mutants

# TypeScript lint, typecheck, and Vitest with coverage
pnpm turbo run lint typecheck
pnpm turbo run test -- --coverage

# Scoped Playwright E2E (single spec, Desktop or explicit @mobile)
cd apps/web && npx playwright test e2e/02-assistant-streaming-and-folders.spec.ts --project=desktop-cockpit

# Capabilities registry sync & verification
pnpm site:sync && pnpm site:check
```

### 8.3 Mandatory Artifact Cleanup
Before closing any story or commit, remove all transient coverage and mutation artifacts (`.coverage`, `.coverage.*`, `coverage.xml`, `mutants/`, `apps/api/mutants/`) and confirm clean `git status`.
