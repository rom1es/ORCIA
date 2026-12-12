# 2026-11-15 — Non-Regression, Test Suite Adaptation & Overall Coverage ≥ 90% (Epic 19)

> **File naming convention (Mandatory — create BEFORE any code change)**:
> - Adjustment, fix, or out-of-story evolution request: `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-{short-description}-tech-lead-report.md`
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-15
- **Story / Sprint Key**: `2026-11-15-epic-19-non-regression-tests-et-couverture` (Epic 19 / Finalization & Cross-Cutting Non-Regression)
- **Capability(ies)**: `CAP-190`, `CAP-191`, `CAP-192`, `CAP-193`, `CAP-194` (test compliance update) — classification: `hygiène`
- **Author / Context**: ORCIA Tech Lead — Resolution of test regressions introduced by the architectural hardening of Epic 19 (AD-24: decoupling of LLM models and semantic embeddings, elimination of hardcoded names and silent fallbacks). Restoring the full `pytest` suite to green and raising overall coverage to $\ge 90\%$.
- **Associated Commits**: `61b0308` (upstream commit), `a1691c2` (base)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- As part of Epic 19 ("AI Model Hub & Semantic Embeddings"), ORCIA banned any hardcoded LLM or embedding model in production code (AD-24). Strict exceptions were introduced when no model is configured or active: `NoActiveEmbeddingModelError` and `TierModelNotConfiguredError`.
- These production guardrails legitimately broke legacy pre-Epic 19 tests that implicitly assumed the existence of a default model or did not initialize a tier mapping / active embedding model.
- In addition, architecture compliance and vertical wiring tests (`test_story_3_2e_sdlc_pack_and_connectors.py`, `test_epics_1_7_vertical_wiring.py`), as well as the Schemathesis OpenAPI contract test (`test_openapi_contract.py` ReadTimeout 10s), require adaptation to reflect the new tables, routes, and behaviors of Epic 19.
- Total test coverage prior to fixes stood at 88.49%, below the mandatory 90% threshold enforced by GEMINI.md (`--cov-fail-under=90`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - Changes primarily touch the test infrastructure (`tests/conftest.py`, `tests/unit/fakes/`, and existing test files under `tests/unit/`, `tests/integration/`, `tests/evals/`).
  - If a test uncovers unexpected behavior or a bug in Epic 19 production code, a targeted fix will be applied without ever weakening security invariants or reintroducing hardcoded defaults.
- **Refactoring Opportunities & Shared Fixtures**:
  - Centralize in `tests/conftest.py` or shared fakes the automatic registration and activation of a deterministic embedding model (in-memory fake or testcontainers) and a default tier mapping for test suites executing cross-cutting workflows.
  - Avoid duplicating model setup code in every test file.
- **Technical Debt Remediation**:
  - Precise diagnosis of the Schemathesis timeout in `test_openapi_contract.py`: determine whether spec generation or app startup causes the timeout (slow fixture vs single request).
  - Remove obsolete assertions on outdated table or route inventories.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No production schema migration required. The current state of Alembic migrations (including `0021_epic19_model_hub_and_embeddings.py`) is preserved.
- Verify compatibility of PostgreSQL 18 integration tests with the Epic 19 schema.

### 2.2 Hexagonal Business Core, Orchestration & Test Fixtures
- Provide in `tests/conftest.py` (or dedicated fixtures):
  - A fixture or helper to configure a fake active embedding model (deterministic `FakeEmbeddingAdapter`) and an LLM tier mapping (`FAST`, `SMART`, `REASONING`) for tests requiring RAG or orchestration without touching production code.
  - Adapt assistant and eval tests (`tests/evals/test_assistant_and_ontology_evals.py`, `tests/unit/test_epic_9_story_9_3_two_speed_search.py`, `tests/integration/test_durable_orchestration_and_blackboard.py`, etc.).

### 2.3 Backend API, Security & Contracts Layer (`apps/api/`)
- Update `test_openapi_contract.py`:
  - Analyze why Schemathesis hits a 10s timeout. If the FastAPI app reinitializes connections or if the 10s timeout is insufficient for Schemathesis test-case generation, adjust the Schemathesis configuration with clear rationale or cache the OpenAPI schema.
- Update architecture and hygiene tests (`test_story_3_2e_sdlc_pack_and_connectors.py`, `test_epics_1_7_vertical_wiring.py`) to include the new Epic 19 components (Hub, Embeddings, associated services).

### 2.4 Additional Tests & Coverage $\ge 90\%$
- Inspect the `--cov-report=term-missing` report across `packages/orcia-core`, `apps/api`, and `apps/worker`.
- Add targeted unit tests for Epic 19 branches lacking coverage (e.g., error handling, embedding dimension validation edge cases, provider adapters, API key encryption, rotation, etc.).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit Tests `tests/unit/`)**: Fix failing unit tests, add coverage tests to reach $\ge 90\%$.
- **Layer 2 (Integration `tests/integration/`)**: Resolve tier and embedding failures in testcontainers tests.
- **Layer 3 (OpenAPI Contracts)**: Resolve the `test_openapi_contract.py` Schemathesis test.
- **Layer 4 (Evals)**: Adapt assistant and ontology evaluation tests.
- **Security / Red-Team Layer**: Preserve all SSRF guardrails and AES-256-GCM encryption.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed and Modified Files

| File | Type | Description & Role |
| :--- | :--- | :--- |
| `apps/api/src/orcia_api/routers/assistant_llm_resolver.py` | Fix | Explicit prioritization of `ORCIA_FORCE_LIVE_LLM_IN_TESTS == "1"` over `ORCIA_USE_CASSETTE_LLM` to allow real LLM bridge tests to query the live mock. |
| `infra/scripts/maintenance/04_backfill_system_bootstrap.py` | Hygiene | Removed obsolete `llm_endpoints_count >= 2` assertion rendered moot by the legitimate purge of hardcoded fake models (Story 19.4). |
| `tests/evals/test_assistant_and_ontology_evals.py` | Test Adaptation | Injected `FakeDeterministicEmbeddingAdapter` and configured `require_rag_available` for golden-dataset RAG evals, multi-turn dialogue, and ontology concept resolution. |
| `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py` | Test Adaptation | Explicit configuration of LLM test tiers on the orchestration engine for the PostgreSQL 18 vertical test. |
| `tests/integration/test_real_containers.py` | Test Adaptation | Explicit configuration of LLM test tiers on the DBOS/Blackboard engine for real containers. |
| `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` | Test Adaptation | Inserted test tier mappings into the database inside the testcontainers workspace. |
| `tests/security/test_api_security_baseline.py` | Fixture Isolation | `try...finally` isolation of environment variables (`ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`, `ORCIA_USE_CASSETTE_LLM`) to eliminate leakage into subsequent session tests. |
| `tests/security/test_epic_18_sources_and_codegraph_security.py` | Fixture Isolation | `try...finally` isolation of environment variables inside the `client` fixture. |
| `tests/unit/test_auth_pg_rehydration_after_reload.py` | Test Robustness | Preventive cleanup of `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` via `monkeypatch.delenv`. |
| `tests/unit/test_epics_1_7_vertical_wiring.py` | Compliance | Registered the 5 new Epic 19 SQL adapters (`sql_ai_model_queries.py`, `sql_ai_model_mutations.py`, `sql_reindex_queries.py`, `sql_reindex_jobs.py`, `sql_reindex_chunks.py`) in the audited adapter catalog. |
| `tests/unit/test_hybrid_rag_and_tripartite.py` | Test Adaptation | Explicit injection of the deterministic embedding port on the hybrid RAG service. |
| `tests/unit/test_orcia_core_and_api.py` | Test Adaptation | Explicit configuration of test LLM tiers (`FAST`, `SMART`, `REASONING`) on the orchestration engine and test router. |
| `tests/unit/test_story_3_3_assistant_agent_5_nodes_and_context_ports.py` | Test Adaptation | Injected `FakeDeterministicEmbeddingAdapter` and overrode `require_rag_available` for the `/api/v1/assistant/chat` endpoint. |
| `tests/unit/test_zero_fictional_data_and_mocks_in_prod.py` | Test Adaptation | Injected the deterministic embedding port for `/api/v1/search` with `force_semantic=true`. |

---

### 3.2 Quantitative Results, Metrics & Test Coverage ($\ge 90\%$)
- **Executed Test Suites**:
  - **`pytest` Layers 1 to 4 (`tests/conformance`, `tests/contract`, `tests/evals`, `tests/integration`, `tests/security`, `tests/unit`)**:
    - **Result**: **603 passed / 0 failed / 0 skipped** in 2m32s.
    - **Actual code coverage**: **90.95%** (24,565 stmts, 1,558 miss, 4,494 branch, 778 brpart) — threshold $\ge 90\%$ met (`--cov-fail-under=90`).
  - **TypeScript (`pnpm turbo run lint typecheck test`)**: 9/9 tasks succeeded (`FULL TURBO`).
  - **Capability Consistency Audit (`pnpm site:check`)**: 58/58 live capabilities verified.
  - **Python Linters & Typing**: `ruff check` (0 errors), `ruff format` (compliant), `lint-imports` (5 kept, 0 broken), `mypy --strict` (0 errors across 358 files).

---

### 3.3 Validation of the Test Pyramid (`AD-17`) & Guardrails
1. **Layer 1a (Unit Tests)**: 100% passing across `packages/orcia-core`, `apps/api`, `apps/worker`.
2. **Layer 2 (PostgreSQL 18 & Redis 7.4 Integration via testcontainers)**: 100% passing on real containers.
3. **Layer 3 (OpenAPI Contracts / Schemathesis)**: 100% passing without any timeout.
4. **Layer 4 (Assistant & RAG Golden Dataset Evals)**: Citations and relevance validated with the deterministic fake.
5. **Layer 5 (Security & Red-Team)**: SSRF guard, RBAC, and absence of variable leaks confirmed.
6. **Architecture Invariants (AD-24)**: 0 hardcoded models in production, 0 SHA-256 hashing in prod, 0 mock fallbacks in prod.
