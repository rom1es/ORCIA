# ORCIA Test Strategy, Honest Coverage & Anti-Bloat Governance (`AD-17`)

> **Human & Onboarding Reference Only (`R-READ-02`)**: AI agents MUST NOT full-read this document during routine story execution. Operational test constraints live directly in `AGENTS.md`, `TECH-LEAD-REPORT-TEMPLATE.md`, and the on-demand playbooks under `docs/agent-playbooks/`. Use `grep_search` + bounded line reads here only when an exceptional reference detail is needed (e.g., monorepo `mutmut` configuration).

This document is the **Single Source of Truth (SSOT)** for ORCIA's scoped `AD-17` verification pyramid, honest executable coverage policy, anti-coverage-padding guardrails, runtime budgets, and test consolidation protocol.

---

## 1. Philosophy & Five Non-Negotiable Principles

A test suite protects an agentic orchestration platform only when it locks **real system seams and behavioral invariants** — without degenerating into coverage-padding, brittle mock choreography, or duplicated slow suites.

1. **Behavioral Sobriety & Anti-Coverage-Padding**:
   - Every test MUST lock a clear business invariant, boundary condition, security boundary, or failure mode.
   - Never write tests solely to inflate coverage metrics (`*_cov.py`, `*_for_90_coverage`, zero-assertion tests, mock-only call-chain tests that do not observe state or contract outputs, "no-throw" tests, or tests exercising purely declarative schemas/locales/error catalogs).
   - **Extend-Before-Create & Single Canonical Layer**: extend existing domain matrices (`@pytest.mark.parametrize`) before creating new files, and maintain **one** canonical exhaustive matrix per invariant at a given assertion layer (plus at most one thin wiring test per entry point — never mirror identical matrices across `tests/unit/` and `tests/security/`). **Distinct cross-boundary verification** remains encouraged when each layer locks a different boundary defect (e.g., pure domain logic in `L1a`, real SQL/trigger/lock semantics in `L2`, and policy enforcement in `tests/security/`).
2. **Zero Simulated Persistence in Integration & E2E**:
   - Fast unit tests (`L1a`) use lightweight domain fakes under `tests/unit/fakes/`.
   - From `L2` (Integration) and `L5` (End-to-End) onward, 100% of persistence tests run against real PostgreSQL 18 + `pgvector`, Redis 7.4, and SeaweedFS S3 containers to verify real SQL constraints (`UUIDv7`, append-only triggers `BEFORE UPDATE OR DELETE RAISE EXCEPTION`, GIN/HNSW indexes, `FOR UPDATE SKIP LOCKED`, `LOCK TABLE ... IN EXCLUSIVE MODE`, Redis `SET NX`).
3. **Full Vertical Wiring (`UI -> OpenAPI SDK -> FastAPI -> Domain -> PG18`) & `F5` Survival**:
   - Features touching persistence or UI state are verified across the real boundary: HTTP requests via `AsyncClient(transport=ASGITransport(app=app))` followed by direct PostgreSQL 18 `SELECT` assertions on the backend, and `unmount()` -> `render()` (Vitest) or `page.reload()` (Playwright E2E) on the frontend.
4. **Absolute Determinism & `$0` CI Cost for AI Calls**:
   - Automated tests never call billed external LLM APIs. `DeterministicCassetteLLM` and Golden Datasets (`tests/evals/golden/*.jsonl`) guarantee 100% reproducible, `$0` verification of prompt assembly, citation stripping (`[S1]/[G1]/[O1]`), human-anchor refusal (`FR-4`), and model orthogonality (`AD-10`).
5. **Complete (N:N) Capability Traceability (`capabilities.yaml`)**:
   - Every FastAPI route and TanStack Router screen maps to one or more `CAP-xxx` entries in `docs/product/capabilities.yaml`, and a capability may span multiple routes and tests (`N:N` completeness, not a strict 1:1 mapping). Every `live` capability MUST reference existing test files in `tests:` with `verification: runtime` (enforced by `pnpm site:check`).

---

## 2. Scoped `AD-17` Test Pyramid & Layer Decision Matrix

Stories MUST NOT blindly add tests across all layers. Every Tech Lead Report (`§2.5`) scopes testing strictly to **impacted layers** and explicitly marks unimpacted layers as `N/A (<justification>)`.

```mermaid
flowchart TD
    subgraph Pyramid["ORCIA Scoped Test Pyramid (AD-17)"]
        L5["L5 — Isolated Dual-Server E2E (Playwright)\napps/web/e2e/ | Explicit ACs, Technical Risk, or Critical-Journey Risk"]
        L4b["L4b — Live Model Evals (eval_live, Nightly Budget-Capped)\ntests/evals/ -m eval_live (ORCIA_L4B_MAX_BUDGET_USD)"]
        L4a["L4a — Cassette Evals ($0)\ntests/evals/ -m 'eval and not eval_live' + golden/*.jsonl + DeterministicCassetteLLM"]
        L3["L3 — OpenAPI 3.1 Contract (0-diff) & Connector Conformance\ntests/contract/ + tests/conformance/ (contract_fuzz excluded from fast runs)"]
        L2["L2 — Vertical Integration on Real Containers\ntests/integration/ via SharedIntegrationTopology (PG18 + Redis + SeaweedFS)"]
        L1["L1a / L1b — Fast Unit, Property-Based, UI Components & AST Audits\ntests/unit/ (< 100ms target, <= 5 mocks) | Vitest (apps/web, packages/ui, packages/api-client)"]
    end

    subgraph CrossCutting["Cross-Cutting Gates (3-Tier Cadence)"]
        SEC["Security & Red-Team (tests/security/)\nSingle canonical matrices: SSRF, RBAC, 403 Observer, Tenant Isolation, Canary Secrets"]
        PERF["Performance Benchmarks (@pytest.mark.perf)\nHybrid: SQL invariants in CI PR; >= 100-sample SLOs Nightly/manual (--no-cov)"]
        REG["Capabilities Registry & Test Hygiene\npnpm site:check | scripts/lint_tests.py | scripts/agent_check.py budget (Local + CI PR)"]
    end

    L1 --> L2 --> L3 --> L4a --> L5
    L4a -.-> L4b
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
| **L1a — Python Unit**               | `tests/unit/`                                                                                 | Pure domain logic, state machines, validators, parsing, pure helpers, architectural AST gates                                                   | Purely declarative schemas/locales/error catalogs; security rules already locked exhaustively in `tests/security/` | `< 100 ms` target (`<= 1.0 s` strict local cap; suite wall-time + `--max-unit-test-s 2.5` cap in CI PR); `<= 5` mocks target (`> 10` forbidden); zero per-test `create_app()` (use session-scoped `seeded_test_app` in `tests/conftest.py`); run parallel (`-n auto` / `-n 4 --dist loadfile`) |
| **L1b — TS / React Unit**           | `apps/web/src/__tests__/`, `packages/ui/src/__tests__/`, `packages/api-client/src/__tests__/` | UI components, state transitions, RGAA/keyboard guards, `fr`/`en` i18n, `F5` unmount/remount                                                    | Backend-only, docs, or config stories                                                                              | Zero `isJsdom` short-circuits; fail-closed OpenAPI mocks; `@vitest/coverage-v8` configured across all 3 packages (`@orcia/web`, `@orcia/ui`, `@orcia/api-client`); split monolithic UI test files `> 1,000` L when touched |
| **L2 — Real Container Integration** | `tests/integration/`                                                                          | SQL queries, Alembic migrations, transactions, triggers, PG18 `pgvector`, Redis locks/outbox, SeaweedFS S3, HTTP->DB vertical wiring            | Pure Python logic, UI-only, prompt-text-only, or config changes with no persistence/SQL/broker impact              | Mandatory `SharedIntegrationTopology` (`_shared_topology_fixture.py`); standalone container ONLY for crash/kill/restart justified in TLR `§1.2`; real `SELECT` or SQL catalog assertions; never `pytest --cov` plugin |
| **L3 — Contract & Conformance**     | `tests/contract/`, `tests/conformance/`                                                       | FastAPI route/schema changes, RFC 9457 error envelopes, new/modified `ConnectorPort` implementations                                            | Internal refactors with zero API schema, error envelope, or connector port changes                                 | Session-scoped read-only `create_app()` + `app.openapi()` fixture; `0-diff` OpenAPI SDK & Vitest mocks; exclude `contract_fuzz` from fast runs |
| **L4a — Cassette Evals (`$0`)**     | `tests/evals/` (`-m "eval and not eval_live"`)                                                | Prompt assembly (`AssistantHarness`), citation verifier, human-anchor refusal, ontology conflict rules, golden datasets                         | Non-cognitive backend/UI/infra stories                                                                             | `$0` `DeterministicCassetteLLM` only; `0` phantom citations; socket-guarded ALWAYS                                                                                                                                   |
| **L4b — Live Model Evals (`eval_live`)** | `tests/evals/` (`-m eval_live`)                                                          | Nightly / manual drift verification against live endpoints (groundedness, phantom citations, tenant leak, injection resistance)                 | PR CI, default fast runs, non-cognitive stories                                                                    | Excluded from PR CI (`-m "not eval_live"`); sockets blocked unless `ORCIA_L4B_LIVE_ENABLED=true`; fail-closed `ORCIA_L4B_MAX_BUDGET_USD` / `ORCIA_L4B_MAX_TOKENS`; skips cleanly if credentials unset            |
| **Security / Red-Team**             | `tests/security/`                                                                             | Auth/IAM, RBAC/ABAC, SSRF, `READ_ONLY_OBSERVER`, webhook HMAC, tenant isolation, prompt sanitization, canary secrets                            | Changes with zero security boundary or privilege impact                                                            | **Single canonical matrix per policy** (plus at most 1 thin wiring check per entry point); zero mirroring in `tests/unit/`                                                                                            |
| **L5 — Playwright E2E**             | `apps/web/e2e/`                                                                               | Triggered by (1) **Explicit Story ACs** (new user journey), (2) **Technical Risk** (SSE/streaming transport, auth/RBAC/session cookie/reload boundaries, cross-route router/SDK wiring), or (3) **Business / Critical-Journey Risk** (destructive ops, approval gates, export/closure flows) | Backend-only stories, internal refactors, or low-risk UI flows already covered by existing E2E specs and `L1b`      | Zero `waitForTimeout(...)`, zero `.only`, zero untracked `.skip`; `@mobile` explicit (`testMatch`); never repeat Day-0 boot/smoke assertions in feature specs                                                         |
| **Perf — Latency Benchmarks**       | `@pytest.mark.perf`                                                                           | Hot-path SQL/prompt/cache SLA regressions                                                                                                       | Standard functional stories                                                                                        | Hybrid cadence: deterministic unmarked SQL hot-path invariants (`assert_zero_hot_path_sql_defects`, query-count bounds) in CI PR; explicit warm-up + `>= 100`-sample SQL/HTTP/orchestration SLOs with dispersion (`p50`/`p95`/`p99`/`IQR`/`stddev`) against `perf_slo_baseline.json` in Nightly / manual runs (`--no-cov` mandatory) |

---

## 3. Honest Coverage Policy, Risk Tiers & Mutation Verification

Headline global percentages hide blind spots when inflated by 0-branch declarative files. ORCIA enforces **honest, executable, risk-tiered coverage**:

### 3.1 Declarative Exclusions (`[tool.coverage.run] omit`)
Declarative and test-only files MUST NOT inflate coverage metrics and MUST NOT receive dedicated padding tests:
- `apps/api/src/orcia_api/schemas/e2e_test_hooks.py` (test-only E2E schema definitions; executable `@field_validator`, `@model_validator`, and schema helpers under `apps/api/src/orcia_api/schemas/` remain measured)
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
| **Tier-1 High-Risk Modules**         | Auth / IAM / OIDC / 2FA (`_auth_*`, `_iam_*`, `hierarchical_rbac.py`, `permissions/broker.py`); LLM Safety & Agent Tool Security (`assistant_llm_*`, `_assistant_prompt_sanitization.py`, `_assistant_context_assembly.py`, `governed_tool_router.py`, `_assistant_tool_*`); Destructive Ops & Isolation (`_workflows_delete_routes.py`, `_personal_workspace_sync.py`, `_org_units_*`, `assistant_folders_and_sharing.py`); Core Pack Closure, Worker Outbox & DBOS Runner (`_pack_closure_analyzer.py`, `_pack_export_*`, `rag/reindex.py`, `orcia_worker/outbox_relay.py`, `orcia_worker/dbos_workflow_runner.py`) | **`>= 80%` real branch coverage** (excluding declarative omits) + **`>= 70%` absolute per-module branch floor** (`TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT = 70.0`, preventing high-coverage siblings or ratchets from masking a `< 70%` module): all `4` Tier-1 domains (`auth_iam`, `destructive_isolation`, `core_worker_packs_rag`, `llm_safety`) are hard-blocked at `>= 80%` with `0` remaining ratchets (`TIER1_MODULE_RATCHET_FLOORS == {}` in `scripts/agent_check_lib/tier1_risk.py`). **`>= 75%` `mutmut` mutation score** via `scripts/run_mutmut_gate.py` in scheduled Nightly CI (`.github/workflows/nightly-quality.yml`) + mandatory local TLR proof for `Consolidate/Delete` and critical Tier-1 changes (**not** a blocking per-PR gate). |
| **Frontend (TypeScript / React)**    | `apps/web/src/`, `packages/ui/src/`, `packages/api-client/src/` (excluding `packages/api-client/src/generated/`)                                                                                                                                                                                                                                                                                                               | All 3 packages configure `vitest.config.ts` + `@vitest/coverage-v8`, measured via `pnpm turbo run test -- --coverage` (or `pnpm --filter <pkg> exec vitest run --coverage`); prioritize behavioral state, RGAA, and `F5` survival over line counts. |

### 3.3 Monorepo `mutmut` Execution (`apps/api` & `packages/orcia-core`)
Run mutation testing through the fail-closed monorepo gate wrapper (backed by `scripts/agent_check_lib/mutmut_gate.py`) rather than invoking raw `mutmut`:

```bash
.venv/bin/python scripts/run_mutmut_gate.py --package apps/api --min-score 75
.venv/bin/python scripts/run_mutmut_gate.py --package packages/orcia-core --min-score 75
```

- **How Monorepo Resolution Works**: `[tool.mutmut]` in `apps/api/pyproject.toml` and `packages/orcia-core/pyproject.toml` sets `source_paths = ["src"]` and `also_copy = []` (avoiding copying the entire monorepo into `<pkg>/mutants/`), combined with `pytest_add_cli_args` passing `-c ../../../pyproject.toml`, `--rootdir=../../..`, `-p scripts.agent_check_lib.mutmut_pytest_plugin` (rewrites repo-relative test nodeids when `mutmut` executes from `<pkg>/mutants/`), and `pythonpath` prioritizing `<pkg>/mutants/src`.
- **Fail-Closed Guarantees**: `scripts/run_mutmut_gate.py` exits non-zero whenever `suspicious > 0`, `killed + survived == 0`, `mutmut` returns a non-zero exit code, or `score < --min-score`. It automatically removes `<pkg>/mutants/` on exit unless `--keep-mutants` is passed; keep `mutants/` gitignored.

### 3.4 3-Tier Governance Cadence (Local vs. CI PR vs. Nightly)

| Gate / Check | Local (Developer / Agent) | CI PR (Blocking) | Nightly / Weekly / Manual |
| :--- | :--- | :--- | :--- |
| **`agent_check.py budget`** | Strict **`<= 1.0 s`** per unit test (outside `slow_unit_test_allowlist`) + suite wall-time caps (`tests/unit <= 120 s`, `evals+security+contract+conformance <= 45 s`) | Suite wall-time + `--max-unit-test-s 2.5` (`ORCIA_BUDGET_MAX_UNIT_TEST_S`) to absorb GitHub Actions CPU variance (`.github/workflows/ci.yml`) | Covered by PR |
| **`@pytest.mark.perf`** | Manual diagnostic (`--no-cov` mandatory) | Unmarked PR PG18 SQL hot-path invariants (`assert_zero_hot_path_sql_defects`, query-count bounds in `test_assistant_hot_path_sql_invariants_postgres18.py`) | Statistical SQL/HTTP/orchestration SLOs (`>= 100` warm samples, dispersion + baseline diff JSON report, `--no-cov` in `.github/workflows/nightly-quality.yml`) |
| **`mutmut >= 75%`** | Mandatory via `scripts/run_mutmut_gate.py` (with TLR `§3.2` proof) for `Consolidate/Delete` and critical Tier-1 changes | **Not a blocking per-PR gate** | Scheduled Nightly sweep (`.github/workflows/nightly-quality.yml`) via `scripts/run_mutmut_gate.py --min-score 75` for `apps/api` & `packages/orcia-core` (fail-closed) |
| **`eval` (`L4a`) vs `eval_live` (`L4b`)** | `L4a` included by default (`DeterministicCassetteLLM`, `$0`); `L4b` excluded unless `-m eval_live` + `ORCIA_L4B_LIVE_ENABLED=true` | **`L4a` blocking** (`-m "not contract_fuzz and not perf and not eval_live"`, `$0`, socket-guarded) | **`L4b` Nightly / manual dispatch** (`.github/workflows/nightly-quality.yml` `live-model-evals-l4b`, budget-capped via `ORCIA_L4B_MAX_BUDGET_USD`) |

---

## 4. Operational Standards per Layer

### 4.1 Python Unit (`L1a`) & Contract (`L3`)
- **Mock Cap**: target `<= 5` mocks per test; **`> 10` mocks is forbidden** (enforced via `scripts/lint_tests.py`). Never write white-box tests coupled to SQLAlchemy session/connection call sequences; use `tests/unit/fakes/` or promote the check to an `L2` PG18 test.
- **No Repeated App Boot**: never invoke `create_app()` or `app.openapi()` per unit test. Use the session-scoped `seeded_test_app` (`tests/conftest.py`) for unit route/app checks, while contract and route-audit tests (`tests/contract/`, OpenAPI security/route AST audits) MUST share `shared_readonly_fastapi_app` / `shared_openapi_schema` (`tests/conftest.py`); `scripts/lint_tests.py` blocks per-test `create_app()` calls in `tests/unit/`.
- **No Unverified Helpers or No-Throw Checks**: every test must assert observable state, return values, or RFC 9457 error contracts (helpers named `_assert*` / `_run_*_assertions` are valid when containing real assertions). The sole narrow exemption in `scripts/lint_tests.py` is `@pytest.mark.no_throw_invariant(reason="...", category="idempotence"|"parser_acceptance")` on individual test functions, strictly rejecting blank reasons, positional args, or unapproved categories.
- **Coverage vs `testcontainers` (`R-CORE-03`)**: never combine the `pytest --cov` plugin with `testcontainers` (causes greenlet stalls). When combined Unit + PG18 coverage is required (Stage 3 / CI), use `coverage run --parallel-mode -m pytest --no-cov ...` followed by `coverage combine` and `coverage xml`. Never collect coverage on `@pytest.mark.perf`.

### 4.2 Real Container Integration (`L2`)
- **Mandatory Shared Topology**: all PG18/Redis/S3 integration tests MUST use `tests/integration/_shared_topology_fixture.py` (`SharedIntegrationTopology` with pre-templated DBOS and per-test template database cloning).
- **Standalone Container Exception**: spawning a dedicated container is permitted ONLY for infrastructure crash/kill/restart scenarios explicitly justified in TLR `§1.2`.
- **Standardized Image Tags**: `pgvector/pgvector:pg18`, `redis:7.4.2-alpine`, `chrislusf/seaweedfs:4.17` (no mixed Redis tags or legacy MinIO images).
- **Alembic Reversibility**: migration reversibility tests (`upgrade -> downgrade -> upgrade`) MUST assert real PostgreSQL catalog state (`information_schema` / `pg_indexes` / triggers) before and after downgrade/re-upgrade — never only `subprocess.run(..., check=True)`.
- **Zero Overrides**: `L2` HTTP tests boot real `create_app()` without `dependency_overrides` or manual `app.state.*` injection and confirm writes via SQL `SELECT`.

### 4.3 Security (`tests/security/`)
- Maintain **one** canonical parametrized security matrix per policy (e.g., SSRF `is_safe_llm_endpoint_url`, Codegraph RBAC, webhook HMAC, `READ_ONLY_OBSERVER` `403`, tenant/confidential isolation, canary secret redaction).
- Entry-point tests outside `tests/security/` verify at most that the endpoint delegates to the canonical guard (1 thin wiring check), never repeating the full payload/role matrix.

### 4.4 Frontend (`L1b`) & Playwright E2E (`L5`)
- **Vitest (`L1b`)**: zero ad-hoc `isJsdom` checks (centralized in `apps/web/src/lib/runtimeEnv.ts`); fail-closed OpenAPI transport mocks (`vitest.setup.ts`); pure-Node TS AST audits run in Vitest `node` environment without `jsdom` (`apps/web/vitest.config.ts`); `@vitest/coverage-v8` configured across all 3 packages (`@orcia/web`, `@orcia/ui`, `@orcia/api-client`); split monolithic UI test files exceeding `1,000` lines by feature area when touched.
  - **`F5` State Classification**:
    - **Persistent** (server-backed PG18/API state): MUST survive full reload (`unmount()` -> `render()` in `L1b`; `page.reload()` in `L5` when triggered).
    - **Session** (URL query/params, `sessionStorage`/`localStorage`, auth session): MUST survive session-scoped reload (`unmount()` -> `render()` or router state restoration).
    - **Ephemeral** (transient UI chrome: hover, tooltips, unsubmitted modal chrome): verify clean reset on remount; do NOT force artificial `F5` persistence tests.
- **Playwright E2E (`L5`)**: triggered by Explicit Story ACs, Technical Risk (SSE/streaming, auth/RBAC/cookie/reload, cross-route SDK wiring), or Business / Critical-Journey Risk (§2); runs against the isolated dual-server stack (`orcia_e2e` ephemeral PG18 + Redis via `infra/scripts/e2e/e2e_stack.py`, API `:8100` with `ORCIA_USE_CASSETTE_LLM=true` and zero `ORCIA_E2E_SEED_FIXTURES`, Vite `:3101`).
  - **Zero `waitForTimeout(...)`**: wait on locators, network responses, or DOM state.
  - **Zero `.only` and zero untracked `.skip` / `.fixme`**.
  - **Zero-Retry Policy**: `retries: 0` in `apps/web/playwright.config.ts` and `--retries=0` in `.github/workflows/e2e.yml` so flaky tests fail visibly rather than being masked by silent retries (see `§4.6`).
  - **Desktop vs Mobile Separation**: `mobile-companion` executes ONLY specs explicitly tagged `@mobile` (`grep: /@mobile/` in `apps/web/playwright.config.ts`; `desktop-cockpit` uses `grepInvert: /@mobile/`), with zero untracked `.skip` guards, API admin bootstrap in non-Day-0 specs, and a `90000 ms` test timeout.
  - **No Repeated Smoke**: do not duplicate Day-0 admin boot or global shell smoke checks across feature specs.

### 4.5 Cognitive Evals (`L4a` Cassette vs. `L4b` Live Model Evals)
- **`L4a` (`eval`, PR-Blocking, `$0`)**: every non-`eval_live` test under `tests/evals/` auto-receives `eval` in `tests/conftest.py`, runs under `DeterministicCassetteLLM` and `_enforce_fast_suite_socket_hermeticity` with zero outbound network access, and gates PR CI.
- **`L4b` (`eval_live`, Nightly / Manual Dispatch)**: tests decorated with `@pytest.mark.eval_live` do NOT receive `eval` in `tests/conftest.py` and are deselected by `pyproject.toml` `addopts`, PR `ci.yml`, `agent_check_lib`, and `run_test_audit.py`. Sockets remain blocked unless `ORCIA_L4B_LIVE_ENABLED=true`. Execution enforces fail-closed `ORCIA_L4B_MAX_BUDGET_USD` / `ORCIA_L4B_MAX_TOKENS` caps, records `model_id`/`model_version` drift metadata without leaking secrets, and skips cleanly when live credentials are unset.

### 4.6 Flake Quarantine Protocol & CI Reliability Telemetry
- **Zero Silent Retries**: Playwright CI runs with `retries: 0` (`apps/web/playwright.config.ts`) and `--retries=0` (`.github/workflows/e2e.yml`). Flakes must be fixed at the root cause or explicitly quarantined through the governed registry.
- **Registry Contract (`scripts/test_quarantine.json`)**: Every quarantined Python (`@pytest.mark.quarantine`) or Playwright (`@quarantine` tag or `test.skip`/`test.fixme` mentioning `quarantine` or `flaky`) test MUST have a matching entry in `scripts/test_quarantine.json` (`schema_version: 1`, `entries: [...]`) with:
  - `test_id`: unique repo-relative test key (`<rel>::<test_fn>` or `<rel>`),
  - `owner`: concrete assignee (placeholders `tbd`, `none`, `unknown`, `n/a` are rejected),
  - `ticket`: tracking key (`KEY-123`, `#123`, or `ACTION_ITEM-123`),
  - `expires_on`: strict ISO-8601 date (`YYYY-MM-DD`),
  - optional `reason`: non-empty explanation.
- **Fail-Closed Enforcement (`scripts/lint_tests.py` `[quarantine]`)**: Unregistered quarantine markers, malformed schemas, placeholder owners, invalid ticket IDs, or expired `expires_on` dates fail CI immediately (`[quarantine]`).
- **CI Reliability & Mutant Triage Telemetry**: `scripts/ci_reliability_summary.py` emits per-suite pass and flake rates (`e2e-reliability-summary.json` in `e2e.yml`, `nightly-reliability-summary.json` in `nightly-quality.yml`), and `scripts/run_mutmut_gate.py --triage-report` groups surviving mutants with Tier-1 / Security boundary modules listed first (`[TIER-1:<domain>]`).

### 4.7 Test Data Strategy & Golden Dataset Hygiene
- **Factories & Ephemeral Isolation**: Unit tests (`L1a`) construct inputs via deterministic helpers and in-memory fakes under `tests/unit/fakes/`. Integration tests (`L2`) use `SharedIntegrationTopology` per-test template database cloning with unique `UUIDv7` / scoped identifiers and zero shared mutable rows. E2E (`L5`) runs with `ORCIA_E2E_SEED_FIXTURES` disabled against an ephemeral Day-0 stack.
- **Golden Dataset Versioning (`tests/evals/golden/*.jsonl`)**: Version golden prompt/citation/ontology evaluation datasets in Git alongside `DeterministicCassetteLLM` (`L4a`), reviewing diffs whenever prompt contracts or scoring rubrics change, and keeping `L4b` live-eval subsets strictly bounded.
- **PII & Canary Secret Hygiene**: Never commit real customer PII, production dumps, or live credentials in test fixtures, golden JSONL files, or LLM cassettes. Use non-routable synthetic domains (`@example.invalid`) and explicit synthetic canary tokens (e.g., `TENANT_B_CANARY`, `.secrets.baseline` allowlisted markers) verified by `tests/security/`.

---

## 5. Controlled Test Consolidation Protocol & Preserved Categories

Reducing redundant tests is encouraged when mathematically verified. Raw line-count ratchets (`added_assert_lines >= removed_assert_lines`) MUST NOT block valid deduplication or parametrization.

### 5.1 Consolidation Rules (Proportional Tiers When Removing or Merging Tests)
Any story or cleanup batch that merges, parametrizes, or deletes existing tests MUST declare the target nodes and canonical owner in **TLR `§1.2` & `§2.5`** (`Consolidate/Delete`), update `docs/product/capabilities.yaml` `tests:` if any referenced file is retired (`pnpm site:sync && pnpm site:check`), and follow the proportional tier below:
- **Tier A — Tier-1 / Security / Semantics-Changing `Consolidate/Delete`**:
  1. Obtain **Architect (`pro`) approval** via `thorough` / `arch-orcia` review.
  2. Record the `mutmut` baseline on the target production module(s) before deletion via `scripts/run_mutmut_gate.py --package <apps/api|packages/orcia-core>`.
  3. Verify **`0` new surviving mutants** (fail-closed: `suspicious == 0`, `killed + survived > 0`) after consolidation and record the proof in **TLR `§3.2`**.
- **Tier B — Non-Critical Deduplication / Parametrization (Tech Lead Delegated)**:
  1. Mechanical parametrization or duplicate-case collapse on non-Tier-1 / non-security suites preserving 100% of input/output assertions is delegated to **Tech Lead review** (`quick` review; no mandatory Architect `pro` escalation or `mutmut` run when zero assertions are weakened).

### 5.2 Explicitly Preserved Categories (Do NOT Delete on Coverage Subsumption Alone)
- **OpenAPI, Route & Architectural AST Gates** (`test_openapi_contract.py`, `test_openapi_security.py`, architectural anti-pattern and route audits) — keep distinct invariants; optimize runtime via session-scoped `create_app()`.
- **Parametrized Decision-Table & Security Matrices** (IDOR, public OpenAPI classification, prompt-injection neutralization, observer/cross-tenant `403` matrices).
- **Clean, Fast Unit Tests** (`< 100 ms`, `<= 3` mocks) even when their lines are also exercised by slower `L2` PG18 integration tests.

---

## 6. Automated Anti-Test-Debt Guardrails

| #      | Guardrail                                              | Enforcement Mechanism                                                                                                           | Defect Prevented                                                                                                                                                                                                                                                   |
| :----- | :----------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------ | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1**  | **Complete (N:N) Capability <-> Route <-> Test**       | `infra/scripts/capabilities_registry.py`, `pnpm site:check`                                                                     | Orphan API/SPA routes or `live` capabilities without real test files.                                                                                                                                                                                              |
| **2**  | **Anti-Bloat, Anti-Padding & Security Test Lint**      | `scripts/lint_tests.py` (strict default)                                                                                        | Fake SQL engines in `tests/unit/`, new `test_story_*` files, unguarded workspace/run routes, zero-assertion tests, `> 10` mocks ratchet, padding names (`*_cov.py` / `*_for_90_coverage`), Playwright `waitForTimeout`/`.only`/untracked `.skip`, expired/unregistered quarantine entries (`scripts/test_quarantine.json` `[quarantine]`), and unapproved assertion removals. |
| **3**  | **Runtime Budget Gate**                                | `scripts/agent_check.py budget` + `scripts/test_budgets.json` (Local + CI PR)                                                   | Slow unit tests (`<= 1.0 s` strict locally; wall-time + relaxed per-test cap in CI PR) and wall-time drift (`tests/unit <= 120 s`, `evals+security+contract+conformance <= 45 s`). |
| **4**  | **Honest Executable Diff-Cover & Tier-1 Mutation**     | `coverage combine` + `diff-cover >= 80%` + `tier1_risk.py` (PR) & `scripts/run_mutmut_gate.py` (`>= 75%`, Nightly + local TLR) | Coverage illusion from declarative files and under-tested Auth/LLM/deletion/pack logic (all `4` Tier-1 domains hard-blocked at `>= 80%` branch with `0` remaining ratchets; `mutmut` is scheduled Nightly CI + local TLR proof, not blocking per-PR). |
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
- **Story Traceability Metadata**: tag Python tests with `@pytest.mark.story("<id>")` when story traceability is needed (`scripts/lint_tests.py` blocks all new Python `test_story_*` files, while grandfathered Python/TS/E2E story-named files are burned down over time).
- **File Size vs Cohesion (`<= 300–400` L)**: keep test files readable by splitting along **coherent subdomains or capabilities**, never by creating a new file per story. Prefer compact `@pytest.mark.parametrize` tables over duplicated test functions.

### 7.2 Canonical Pytest Marker Taxonomy
All Python tests MUST use only registered markers from `pyproject.toml`. `pytest_collection_modifyitems` in `tests/conftest.py` automatically attaches canonical layer markers (`unit`, `security`, `contract`, `eval`, `integration`) by top-level `tests/<layer>/` directory and attaches `resilience` (alongside `integration`) for `tests/integration/resilience/`, while `perf`, `contract_fuzz`, `allow_local_socket`, `no_throw_invariant`, `quarantine`, and `story("<id>")` are applied explicitly.

| Marker               | Purpose                                                                      | Default Fast Run                    | Coverage Allowed                                                  |
| :------------------- | :--------------------------------------------------------------------------- | :---------------------------------- | :---------------------------------------------------------------- |
| `unit`               | Fast isolated tests (`< 100 ms` target; auto-marked via `tests/conftest.py`) | Included (`tests/unit/`)            | Yes                                                               |
| `security`           | Canonical security & red-team matrices (auto-marked via `tests/conftest.py`) | Included (`tests/security/`)        | Yes                                                               |
| `contract`           | OpenAPI 3.1, RFC 9457, connector conformance (auto-marked via `tests/conftest.py`) | Included (`tests/contract/`, `tests/conformance/`) | Yes                                                |
| `eval`               | `$0` deterministic `L4a` cognitive/citation/ontology evals (auto-marked via `tests/conftest.py` unless `eval_live`) | Included (`tests/evals/`, `-m "eval and not eval_live"`) | Yes                                                               |
| `eval_live`          | `L4b` budget-capped live model evaluations (`ORCIA_L4B_MAX_BUDGET_USD`; Nightly / manual dispatch) | Excluded (`-m "not eval_live"`)     | No (`--no-cov`)                                                   |
| `integration`        | Real PG18 / Redis / SeaweedFS container tests (auto-marked via `tests/conftest.py`) | Excluded (`tests/integration/`)     | Stage 3 / CI via `coverage run --parallel-mode` + `--no-cov` only |
| `resilience`         | L2 concurrency, crash-before-ack, ordering & fault tests (auto-marked for `tests/integration/resilience/`) | Excluded (`tests/integration/resilience/`) | Stage 3 / CI via `coverage run --parallel-mode` + `--no-cov` only |
| `perf`               | SQL hot-path invariants (CI PR) & latency SLAs (`>= 20` samples, Nightly)    | Excluded (`-m "not perf"`)          | **Never** (`--no-cov` mandatory)                                  |
| `contract_fuzz`      | Heavy Schemathesis fuzzing (`agent_check.py fuzz`)                           | Excluded (`-m "not contract_fuzz"`) | No                                                                |
| `allow_local_socket` | Permits non-infra ephemeral loopback binds inside socket-hermetic fast suite | Included                            | Yes                                                               |
| `quarantine`         | Time-boxed flaky test quarantine requiring valid non-expired `scripts/test_quarantine.json` entry (§4.6) | Included (tracked via `scripts/lint_tests.py`) | Yes                                                               |
| `story("<id>")`      | Optional traceability metadata                                               | N/A                                 | N/A                                                               |

---

## 8. Reference Commands & `scripts/agent_check.py` Runner Contract

Agents MUST invoke `scripts/agent_check.py` (wrapped in `timeout -k 10s`) rather than chaining `ruff && mypy && pytest` shell one-liners.

### 8.1 Runner Stages (`scripts/agent_check.py`)
- **Environment**: auto-resolves `<repo>/.venv` (or `ORCIA_VENV`) and builds `PYTHONPATH` from `pyproject.toml`.
- **`static`**: runs `ruff format` + `ruff check --fix` (never `--unsafe-fixes`) on touched `.py` files, then check-only `ruff check`, `ruff format --check`, `mypy --strict` (touched packages), `lint-imports`, `scripts/export_openapi.py --check`, `scripts/generate_vitest_openapi_mocks.py --check`, `scripts/check_agent_rules.py`, `scripts/generate_test_fixture_index.py --check`, strict `scripts/lint_tests.py`, TS `lint` + `typecheck`, `lint_spine.py`, and `detect-secrets-hook` on touched files. (`--files` never writes a full-worktree `static` receipt.)
- **`impact`**: selects touched tests, reverse-import targets (static AST graph), FastAPI router-prefix HTTP tests, fast always-run audits, and `vitest related`; supports `--maxfail N` and `--explain`.
- **`full`**: runs `tests/unit` (`full-unit`, receipt-skippable), `tests/evals tests/security tests/contract tests/conformance -m "not contract_fuzz and not perf"`, impacted PG18 suites (`full-pg18`, receipt-skippable) + `coverage combine` + `diff-cover >= 80%`, full Vitest suites (`full-vitest`, receipt-skippable), `scripts/check_implementation_docs.py`, and `pnpm site:check`.
- **`budget`**: runs raw `--no-cov` wall-time and per-test duration checks against `scripts/test_budgets.json` (`tests/unit <= 120 s`, `evals+security+contract+conformance <= 45 s`, no unit test `> 1.0 s` outside `slow_unit_test_allowlist`).
- **`all`**: runs `static`, `impact`, and `full` sequentially.
- **`fuzz`**: runs slow Schemathesis fuzzing (`tests/contract -m contract_fuzz`).
- **Output & Receipts**: passing/skipped stages emit 1 line (`PASS [...]` or `SKIP [...]`); failures print every failing ID, `<= 3` compact tracebacks, and `LOG: .agent_check/logs/<stage>-<ts>.log`. Deterministic receipts live in `.agent_check/receipts/` (`SKIPPABLE_STAGES = {"static", "full-unit", "full-pg18", "full-vitest", "full-diff-cover"}` in `scripts/agent_check_lib/receipts.py`). `tests/evals + security + contract + conformance` and Playwright E2E (`e2e-shards`) are never receipt-skipped; `--no-skip` forces re-execution of every stage. Exact `full-pg18` receipt semantics (`scripts/agent_check_lib/stages.py::run_stage_full`):

  | `impacted_pg18` | `--no-skip` / `--base-rev` | `can_skip_unit` (`full-unit` + `full-diff-cover` + `.agent_check/coverage.xml`) | `full-pg18` receipt matches digest | Observed `full-pg18` behavior |
  | :--- | :--- | :--- | :--- | :--- |
  | Empty (`[]`) | Any | Any | Any | `full-pg18` not executed (no `SKIP` line emitted) |
  | Non-empty | Both unset | `True` | Matches | `SKIP [full-pg18]` emitted (`can_skip_unit and can_skip_pg18`) |
  | Non-empty | Both unset | `False` | Matches | Re-runs `full-pg18` with `coverage_parallel=True` for combined `diff-cover` XML; writes fresh `full-pg18` receipt on pass |
  | Non-empty | Either set, OR both unset | Any | Missing / stale (or `--no-skip` / `--base-rev` set) | Executes `full-pg18` (`coverage_parallel=not can_skip_unit`), writes `full-pg18` receipt on pass (or removes `.agent_check/coverage.xml` on failure) |

### 8.2 Direct Reference Commands (Manual / Diagnostic Use)
```bash
# Fast Python suites (parallel, no coverage overhead, excluding fuzz & perf)
.venv/bin/pytest tests/unit tests/security tests/contract tests/conformance tests/evals -n auto --dist loadfile --no-cov -m "not contract_fuzz and not perf" -q

# Executable diff-cover (non-container or Stage 3 combined with PG18 via --no-cov)
.venv/bin/coverage run --parallel-mode -m pytest --no-cov -q --tb=short <targets>
.venv/bin/coverage combine && .venv/bin/coverage xml
.venv/bin/python -m diff_cover.diff_cover_tool coverage.xml --compare-branch=main --fail-under=80
rm -f .coverage .coverage.* coverage.xml

# Runtime budget check (raw --no-cov wall time & per-test cap)
.venv/bin/python scripts/agent_check.py budget

# Fail-closed mutation testing (apps/api or packages/orcia-core; cleans mutants/ automatically)
.venv/bin/python scripts/run_mutmut_gate.py --package apps/api --min-score 75
.venv/bin/python scripts/run_mutmut_gate.py --package packages/orcia-core --min-score 75

# TypeScript lint, typecheck, and Vitest with coverage (all 3 packages: @orcia/web, @orcia/ui, @orcia/api-client)
pnpm turbo run lint typecheck
pnpm turbo run test -- --coverage
# Per-package coverage (use `exec vitest run --coverage`, not `test -- --coverage` which forwards literal `--`):
pnpm --filter @orcia/api-client exec vitest run --coverage

# Scoped Playwright E2E (single spec, Desktop or explicit @mobile)
cd apps/web && npx playwright test e2e/02-assistant-streaming-and-folders.spec.ts --project=desktop-cockpit

# Capabilities registry sync & verification
pnpm site:sync && pnpm site:check
```

### 8.3 Mandatory Artifact Cleanup
Before closing any story or commit, remove all transient coverage and mutation artifacts (`.coverage`, `.coverage.*`, `coverage.xml`, `mutants/`, `apps/api/mutants/`, `packages/orcia-core/mutants/`) and confirm clean `git status`.

### 8.4 3-Tier CI Pipeline Topology (`.github/workflows/ci.yml` & `nightly-quality.yml`)

```mermaid
flowchart LR
    subgraph PR["PR / Push CI (ci.yml + e2e.yml)"]
        S["static-and-contracts (15m)\nruff, mypy, lint-imports, lint_spine,\nlint_tests, openapi, Vitest, site:check"]
        U["python-unit-evals-security (15m)\nunit+contract+conformance+evals+security\n-n auto --no-cov + cov_hook\nbudget --max-unit-test-s 2.5"]
        I["python-integration-pg18 (30m)\ntests/integration -n 4 --dist loadfile\n--no-cov + cov_hook\nunmarked PR SQL invariants"]
        G["python-coverage-gate (10m)\ncoverage combine + Tier-1 enforce\n0 ratchets + PR diff-cover >= 80%"]
        B["build-web-e2e (10m)\n@orcia/web dist artifact"]
        E["playwright-e2e-sharded\n4 shards x 30m (--retries=0)"]
        M["e2e-merge-and-check (10m)\nmerge shard JSON + PNG + e2e-reliability-summary.json"]
        S --> U --> G
        S --> I --> G
        S --> B --> E --> M
    end

    subgraph Nightly["Nightly Quality Sweep (nightly-quality.yml)"]
        P["perf-benchmarks-pg18 (30m)\npytest tests/integration -m perf --no-cov"]
        MT["mutation-tier1-gate (30m)\nrun_mutmut_gate.py --min-score 75 --triage-report\napps/api & packages/orcia-core"]
        L4B["live-model-evals-l4b (15m)\npytest tests/evals -m eval_live --no-cov\nORCIA_L4B_MAX_BUDGET_USD + drift artifact"]
        NS["nightly-reliability-summary (10m)\nci_reliability_summary.py nightly\nnightly-reliability-summary.json"]
        P --> NS
        MT --> NS
        L4B --> NS
    end
```

- **Parallel Python Coverage & PR Budget**: `static-and-contracts` runs `site:check` and Vitest, then fans out to `python-unit-evals-security` (which also enforces `agent_check.py budget --max-unit-test-s 2.5`) and `python-integration-pg18`. Both Python jobs initialize `.agent_check/cov_hook/sitecustomize.py` via `coverage_gate.prepare_coverage_env()` and export `COVERAGE_PROCESS_START` so `coverage run --parallel-mode --branch` traces xdist workers cleanly (`--no-cov` avoids `pytest-cov` + `testcontainers` greenlet stalls).
- **PG18 Worker Scaling & Unmarked PR SQL Invariants**: `python-integration-pg18` runs at `-n 4 --dist loadfile` using pre-templated DBOS (`orcia_dbos_template`) and per-container locking, including unmarked PR SQL hot-path invariants (`test_assistant_hot_path_sql_invariants_postgres18.py`).
- **Fan-In Coverage Gate & Sharded E2E**: `python-coverage-gate` combines `.coverage.unit` + `.coverage.integration` into `coverage-combined.xml`, enforces `>= 80%` branch across all `4` Tier-1 domains (`0` remaining ratchets), and checks `diff-cover >= 80%` on pull requests. Meanwhile, `e2e.yml` builds `@orcia/web` once in `build-web-e2e`, executes `4` Playwright shards (`--retries=0`), and consolidates `playwright-results-merged.json` + `e2e-reliability-summary.json` in `e2e-merge-and-check` via `scripts/ci_reliability_summary.py` (`site:check` is not duplicated after E2E).
- **Nightly Quality Sweep (`.github/workflows/nightly-quality.yml`)**: runs `@pytest.mark.perf --no-cov` PG18 statistical latency benchmarks (`perf-benchmarks-pg18`, uploading `perf-benchmarks-pg18-<sha>`), fail-closed `run_mutmut_gate.py --min-score 75 --triage-report` across `apps/api` and `packages/orcia-core` (`mutation-tier1-gate`, uploading `mutmut-triage-<pkg>-<sha>` even on failure), budget-capped `L4b` live model evaluations (`live-model-evals-l4b` via `-m eval_live --no-cov`, `ORCIA_L4B_MAX_BUDGET_USD`, uploading `l4b-live-eval-drift-<sha>`), and fans into `nightly-reliability-summary` (`scripts/ci_reliability_summary.py nightly`).
