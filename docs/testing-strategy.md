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

    subgraph CrossCutting["Cross-Cutting Gates (3-Tier Cadence)"]
        SEC["Security & Red-Team (tests/security/)\nSingle canonical matrices: SSRF, RBAC, 403 Observer, Tenant Isolation, Canary Secrets"]
        PERF["Performance Benchmarks (@pytest.mark.perf)\nHybrid: SQL invariants in CI PR; p95 <= 50ms Nightly/manual (--no-cov)"]
        REG["Capabilities Registry & Test Hygiene\npnpm site:check | scripts/lint_tests.py | scripts/agent_check.py budget (Local + CI PR)"]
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
| **L1a — Python Unit**               | `tests/unit/`                                                                                 | Pure domain logic, state machines, validators, parsing, pure helpers, architectural AST gates                                                   | Purely declarative schemas/locales/error catalogs; security rules already locked exhaustively in `tests/security/` | `< 100 ms` target (`<= 1.0 s` strict local cap; suite wall-time + relaxed per-test cap in CI PR); `<= 5` mocks target (`> 10` forbidden); zero per-test `create_app()` (use session-scoped `seeded_test_app` in `tests/unit/conftest.py`; legacy callers & `slow_unit_test_allowlist` burn-down tracked in `OPT-10`); run parallel (`-n auto` / `-n 4 --dist loadfile`) |
| **L1b — TS / React Unit**           | `apps/web/src/__tests__/`, `packages/ui/src/__tests__/`, `packages/api-client/src/__tests__/` | UI components, state transitions, RGAA/keyboard guards, `fr`/`en` i18n, `F5` unmount/remount                                                    | Backend-only, docs, or config stories                                                                              | Zero `isJsdom` short-circuits; fail-closed OpenAPI mocks; `@vitest/coverage-v8` configured across all 3 packages (`@orcia/web`, `@orcia/ui`, `@orcia/api-client`); split monolithic UI test files `> 1,000` L when touched |
| **L2 — Real Container Integration** | `tests/integration/`                                                                          | SQL queries, Alembic migrations, transactions, triggers, PG18 `pgvector`, Redis locks/outbox, SeaweedFS S3, HTTP->DB vertical wiring            | Pure Python logic, UI-only, prompt-text-only, or config changes with no persistence/SQL/broker impact              | Mandatory `SharedIntegrationTopology` (`_shared_topology_fixture.py`); standalone container ONLY for crash/kill/restart justified in TLR `§1.2`; real `SELECT` or SQL catalog assertions; never `pytest --cov` plugin |
| **L3 — Contract & Conformance**     | `tests/contract/`, `tests/conformance/`                                                       | FastAPI route/schema changes, RFC 9457 error envelopes, new/modified `ConnectorPort` implementations                                            | Internal refactors with zero API schema, error envelope, or connector port changes                                 | Session-scoped read-only `create_app()` + `app.openapi()` fixture; `0-diff` OpenAPI SDK & Vitest mocks; exclude `contract_fuzz` from fast runs |
| **L4 — Cognitive Evals (`$0`)**     | `tests/evals/`                                                                                | Prompt assembly (`AssistantHarness`), citation verifier, human-anchor refusal, ontology conflict rules, golden datasets                         | Non-cognitive backend/UI/infra stories                                                                             | `$0` `DeterministicCassetteLLM` only; `0` phantom citations                                                                                                                                                           |
| **Security / Red-Team**             | `tests/security/`                                                                             | Auth/IAM, RBAC/ABAC, SSRF, `READ_ONLY_OBSERVER`, webhook HMAC, tenant isolation, prompt sanitization, canary secrets                            | Changes with zero security boundary or privilege impact                                                            | **Single canonical matrix per policy** (plus at most 1 thin wiring check per entry point); zero mirroring in `tests/unit/`                                                                                            |
| **L5 — Playwright E2E**             | `apps/web/e2e/`                                                                               | ONLY when explicitly required by the story Acceptance Criteria (new end-to-end user journey, multi-actor SSE, or critical UI/navigation change) | Backend-only stories, internal refactors, or flows already covered by existing E2E specs                           | Zero `waitForTimeout(...)`, zero `.only`, zero untracked `.skip`; `@mobile` explicit (`testMatch`); never repeat Day-0 boot/smoke assertions in feature specs                                                         |
| **Perf — Latency Benchmarks**       | `@pytest.mark.perf`                                                                           | Hot-path SQL/prompt/cache SLA regressions                                                                                                       | Standard functional stories                                                                                        | Hybrid cadence: deterministic SQL hot-path invariants (`_assert_zero_hot_path_sql_defects`, query-count bounds) in CI PR; full `p95 <= 50 ms` over `>= 20` warm samples in Nightly / manual runs; always excluded from `--cov` |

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
| **Tier-1 High-Risk Modules**         | Auth / IAM / OIDC / 2FA (`_auth_*`, `_iam_*`, `hierarchical_rbac.py`); LLM Bridge & Prompt Sanitization (`assistant_llm_*`, `_assistant_prompt_sanitization.py`, `_assistant_context_assembly.py`); Destructive Ops & Isolation (`_workflows_delete_routes.py`, `_personal_workspace_sync.py`, `_org_units_*`, `assistant_folders_and_sharing.py`); Core Pack Closure & Export (`_pack_closure_analyzer.py`, `_pack_export_*`, `rag/reindex.py`) | **`>= 80%` real branch coverage** (excluding declarative omits): currently **18 Wave-1 hardened modules** are hard-blocked at `>= 80%`, while **16 modules** sit on non-regression ratcheted floors (`44%–76%` in `scripts/agent_check_lib/tier1_risk.py`: `9` in `auth_iam`, `4` in `destructive_isolation`, `3` in `core_worker_packs_rag`; `0` in `llm_safety`) targeted for burn-down to `>= 80%` in `OPT-13`. **`>= 75%` `mutmut` mutation score** via `scripts/run_mutmut_gate.py` on Nightly/weekly scheduled CI + mandatory local TLR proof for `Consolidate/Delete` and critical Tier-1 changes (**not** a blocking per-PR gate). |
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
| **`agent_check.py budget`** | Strict **`<= 1.0 s`** per unit test (outside `slow_unit_test_allowlist`) + suite wall-time caps (`tests/unit <= 120 s`, `evals+security+contract+conformance <= 45 s`) | Suite wall-time + relaxed per-test cap (e.g., `2.5 s`) to absorb GitHub Actions CPU variance *(CI wiring tracked in `OPT-13`)* | Covered by PR |
| **`@pytest.mark.perf`** | Manual diagnostic (`--no-cov` mandatory) | Hybrid: deterministic structural SQL invariants (`_assert_zero_hot_path_sql_defects`, query-count bounds) *(split tracked in `OPT-13`)* | Full latency SLAs (`p95 <= 50 ms` over `>= 20` warm samples, `--no-cov`) |
| **`mutmut >= 75%`** | Mandatory via `scripts/run_mutmut_gate.py` (with TLR `§3.2` proof) for `Consolidate/Delete` and critical Tier-1 changes | **Not a blocking per-PR gate** | Scheduled Nightly/weekly Tier-1 sweep via `scripts/run_mutmut_gate.py --min-score 75` (fail-closed; *workflow tracked in `OPT-13`*) |

---

## 4. Operational Standards per Layer

### 4.1 Python Unit (`L1a`) & Contract (`L3`)
- **Mock Cap**: target `<= 5` mocks per test; **`> 10` mocks is forbidden** (enforced via `scripts/lint_tests.py`). Never write white-box tests coupled to SQLAlchemy session/connection call sequences; use `tests/unit/fakes/` or promote the check to an `L2` PG18 test.
- **No Repeated App Boot**: never invoke `create_app()` or `app.openapi()` per unit test. Use the session-scoped `seeded_test_app` (`tests/unit/conftest.py`) for unit route/app checks, while contract and route-audit tests (`tests/contract/`, OpenAPI security/route AST audits) MUST share `shared_readonly_fastapi_app` / `shared_openapi_schema` (`tests/conftest.py`). *(Remaining legacy `create_app()` unit callers and `slow_unit_test_allowlist` burn-down are tracked in `OPT-10`.)*
- **No Unverified Helpers or No-Throw Checks**: every test must assert observable state, return values, or RFC 9457 error contracts (helpers named `_assert*` / `_run_*_assertions` are valid when containing real assertions).
- **Coverage vs `testcontainers` (`R-CORE-03`)**: never combine the `pytest --cov` plugin with `testcontainers` (causes greenlet stalls). When combined Unit + PG18 coverage is required (Stage 3 / CI), use `coverage run --parallel-mode -m pytest --no-cov ...` followed by `coverage combine` and `coverage xml`. Never collect coverage on `@pytest.mark.perf`.

### 4.2 Real Container Integration (`L2`)
- **Mandatory Shared Topology**: all PG18/Redis/S3 integration tests MUST use `tests/integration/_shared_topology_fixture.py` (`SharedIntegrationTopology` with per-test template database cloning). *(Remaining pre-templated `orcia_dbos_<worker>` and per-container `flock` optimization is tracked in `OPT-06`.)*
- **Standalone Container Exception**: spawning a dedicated container is permitted ONLY for infrastructure crash/kill/restart scenarios explicitly justified in TLR `§1.2`. *(Migrating the 3 remaining non-crash standalone PG18 files is tracked in `OPT-11`.)*
- **Standardized Image Tags**: `pgvector/pgvector:pg18`, `redis:7.4.2-alpine`, `chrislusf/seaweedfs:4.17` (no mixed Redis tags or legacy MinIO images).
- **Alembic Reversibility**: migration reversibility tests (`upgrade -> downgrade -> upgrade`) MUST assert real PostgreSQL catalog state (`information_schema` / `pg_indexes` / triggers) before and after downgrade/re-upgrade — never only `subprocess.run(..., check=True)`. *(Hardening `test_story_26_7_alembic_upgrade_downgrade_postgres18` is tracked in `OPT-11`.)*
- **Zero Overrides**: `L2` HTTP tests boot real `create_app()` without `dependency_overrides` or manual `app.state.*` injection and confirm writes via SQL `SELECT`.

### 4.3 Security (`tests/security/`)
- Maintain **one** canonical parametrized security matrix per policy (e.g., SSRF `is_safe_llm_endpoint_url`, Codegraph RBAC, webhook HMAC, `READ_ONLY_OBSERVER` `403`, tenant/confidential isolation, canary secret redaction).
- Entry-point tests outside `tests/security/` verify at most that the endpoint delegates to the canonical guard (1 thin wiring check), never repeating the full payload/role matrix.

### 4.4 Frontend (`L1b`) & Playwright E2E (`L5`)
- **Vitest (`L1b`)**: zero ad-hoc `isJsdom` checks (centralized in `apps/web/src/lib/runtimeEnv.ts`); fail-closed OpenAPI transport mocks (`vitest.setup.ts`); `@vitest/coverage-v8` configured across all 3 packages (`@orcia/web`, `@orcia/ui`, `@orcia/api-client`, `OPT-04`); split monolithic UI test files exceeding `1,000` lines by feature area when touched. *(Splitting pure-Node TS AST audits out of `jsdom` + `vitest.setup.ts` is tracked in `OPT-08`.)*
- **Playwright E2E (`L5`)**: runs against the isolated dual-server stack (`orcia_e2e` ephemeral PG18 + Redis via `infra/scripts/e2e/e2e_stack.py`, API `:8100` with `ORCIA_USE_CASSETTE_LLM=true` and zero `ORCIA_E2E_SEED_FIXTURES`, Vite `:3101`).
  - **Zero `waitForTimeout(...)`**: wait on locators, network responses, or DOM state.
  - **Zero `.only` and zero untracked `.skip` / `.fixme`**.
  - **Desktop vs Mobile Separation**: `mobile-companion` executes ONLY specs explicitly tagged `@mobile` or matched by `testMatch` in `apps/web/playwright.config.ts` (never execute desktop-only specs on mobile just to skip them internally). *(Migrating from `testMatch` + allowlisted `.skip` guards to `@mobile` tags, API admin bootstrap in non-Day-0 specs, and `35s`/`90s` CI timeout alignment are tracked in `OPT-09`.)*
  - **No Repeated Smoke**: do not duplicate Day-0 admin boot or global shell smoke checks across feature specs.

---

## 5. Controlled Test Consolidation Protocol & Preserved Categories

Reducing redundant tests is encouraged when mathematically verified. Raw line-count ratchets (`added_assert_lines >= removed_assert_lines`) MUST NOT block valid deduplication or parametrization.

### 5.1 Consolidation Rules (When Removing or Merging Tests)
Any story or cleanup batch that merges, parametrizes, or deletes existing tests MUST:
1. Declare the exact redundant nodes and their canonical owner in **TLR `§1.2` & `§2.5`** (`Consolidate/Delete`) and obtain Architect (`pro`) approval.
2. Record the `mutmut` baseline on the target production module(s) before deletion via `scripts/run_mutmut_gate.py --package <apps/api|packages/orcia-core>`.
3. Verify **`0` new surviving mutants** (fail-closed: `suspicious == 0`, `killed + survived > 0`) after consolidation and record the proof in **TLR `§3.2`**.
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
| **3**  | **Runtime Budget Gate**                                | `scripts/agent_check.py budget` + `scripts/test_budgets.json` (Local + CI PR)                                                   | Slow unit tests (`<= 1.0 s` strict locally; wall-time + relaxed per-test cap in CI PR) and wall-time drift (`tests/unit <= 120 s`, `evals+security+contract+conformance <= 45 s`). |
| **4**  | **Honest Executable Diff-Cover & Tier-1 Mutation**     | `coverage combine` + `diff-cover >= 80%` + `tier1_risk.py` (PR) & `scripts/run_mutmut_gate.py` (`>= 75%`, Nightly + local TLR) | Coverage illusion from declarative files and under-tested Auth/LLM/deletion/pack logic (`18` Tier-1 modules at `>= 80%` branch, `16` on ratcheted floors `44%–76%` -> `OPT-13`; `mutmut` is Nightly CI + local TLR proof, not blocking per-PR). |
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
All Python tests MUST use only registered markers from `pyproject.toml`. **Note on current layer selection:** `agent_check.py` and `.github/workflows/ci.yml` currently select test layers **by directory** (`tests/unit/`, `tests/security/`, `tests/contract/`, `tests/conformance/`, `tests/evals/`, `tests/integration/`) rather than `-m unit` / `-m integration`; those layer markers are not systematically applied manually today, whereas `perf`, `contract_fuzz`, `allow_local_socket`, and `story("<id>")` are actively enforced. Automatic directory-based marker attachment (`pytest_collection_modifyitems` in `tests/conftest.py`) is planned in **`OPT-12`**.

| Marker               | Purpose                                                                      | Default Fast Run                    | Coverage Allowed                                                  |
| :------------------- | :--------------------------------------------------------------------------- | :---------------------------------- | :---------------------------------------------------------------- |
| `unit`               | Fast isolated tests (`< 100 ms` target; directory-selected today)            | Included (`tests/unit/`)            | Yes                                                               |
| `security`           | Canonical security & red-team matrices (directory-selected today)            | Included (`tests/security/`)        | Yes                                                               |
| `contract`           | OpenAPI 3.1, RFC 9457, connector conformance (directory-selected today)      | Included (`tests/contract/`, `tests/conformance/`) | Yes                                                |
| `eval`               | `$0` deterministic cognitive/citation evals (directory-selected today)       | Included (`tests/evals/`)           | Yes                                                               |
| `integration`        | Real PG18 / Redis / SeaweedFS container tests (directory-selected today)     | Excluded (`tests/integration/`)     | Stage 3 / CI via `coverage run --parallel-mode` + `--no-cov` only |
| `perf`               | SQL hot-path invariants (CI PR) & latency SLAs (`>= 20` samples, Nightly)    | Excluded (`-m "not perf"`)          | **Never** (`--no-cov` mandatory)                                  |
| `contract_fuzz`      | Heavy Schemathesis fuzzing (`agent_check.py fuzz`)                           | Excluded (`-m "not contract_fuzz"`) | No                                                                |
| `allow_local_socket` | Permits non-infra ephemeral loopback binds inside socket-hermetic fast suite | Included                            | Yes                                                               |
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
- **Output & Receipts**: passing/skipped stages emit 1 line (`PASS [...]` or `SKIP [...]`); failures print every failing ID, `<= 3` compact tracebacks, and `LOG: .agent_check/logs/<stage>-<ts>.log`. Deterministic receipts live in `.agent_check/receipts/` (`SKIPPABLE_STAGES = {"static", "full-unit", "full-pg18", "full-vitest", "full-diff-cover"}` in `scripts/agent_check_lib/receipts.py`). Specifically, `scripts/agent_check_lib/stages.py` skips `full-pg18` when `--no-skip` and `--base-rev` are unset, `full-unit` is also receipt-skipped (with matching `full-diff-cover` + `.agent_check/coverage.xml` when Python files changed), and either no PG18 tests are impacted or the `full-pg18` receipt matches the current worktree digest. `tests/evals + security + contract + conformance` and Playwright E2E (`e2e-shards`) are never receipt-skipped; `--no-skip` forces re-execution of every stage.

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

### 8.4 CI Parallel Pipeline Topology (`.github/workflows/ci.yml`)

```mermaid
flowchart LR
    S["static-and-contracts (15m)<br/>ruff, mypy, lint-imports, lint_spine,<br/>lint_tests, openapi, Vitest, site:check"]
    U["python-unit-evals-security (15m)<br/>unit+contract+conformance+evals+security<br/>-n auto --dist loadfile --no-cov + cov_hook"]
    I["python-integration-pg18 (30m)<br/>tests/integration -n 2 --dist loadfile<br/>--no-cov + cov_hook"]
    G["python-coverage-gate (10m)<br/>coverage combine + Tier-1 enforce<br/>+ PR diff-cover >= 80%"]
    E["playwright-e2e (4 shards × 30m)<br/>e2e.yml workflow_call"]
    M["e2e-merge-and-check (10m)<br/>merge JSON + site:check"]
    S --> U --> G
    S --> I --> G
    S --> E --> M
```

- **Parallel Python Coverage Collection**: `static-and-contracts` fans out to `python-unit-evals-security` and `python-integration-pg18` in parallel. Both jobs initialize `.agent_check/cov_hook/sitecustomize.py` via `coverage_gate.prepare_coverage_env()` and export `COVERAGE_PROCESS_START` so `coverage run --parallel-mode --branch` traces xdist worker processes cleanly (`--no-cov` avoids `pytest-cov` + `testcontainers` greenlet stalls).
- **PG18 Worker Cap**: `python-integration-pg18` runs at `-n 2 --dist loadfile` (`6` containers total) until `OPT-06` pre-templates DBOS and scopes per-container locking.
- **Fan-In Coverage Gate (`python-coverage-gate`)**: combines `.coverage.unit` + `.coverage.integration` into `coverage-combined.xml`, runs `scripts.agent_check_lib.coverage_gate --mode enforce` across all 4 Tier-1 domains (`auth_iam`, `destructive_isolation`, `core_worker_packs_rag`, `llm_safety`), and enforces `diff-cover >= 80%` on pull requests.
