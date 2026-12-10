# Tech Lead Report — Story 34.4f: PG18 Shared Topology (API Epics 16–18)

**Date:** 2026-12-01
**Story:** `34.4f` — PG18 Shared Topology — API Epics 16–18 (8 Files)
**Wave:** Wave 1 — Integration Speedup Lot F

---

## 1. Needs Analysis

The 8 API integration test modules covering Epics 16–18 each booted per-file standalone `PostgresContainer` or `DockerContainer` (`pgvector/pgvector:pg18` + `redis:7.4.2-alpine`) instances and ran manual `alembic upgrade head` (and redundant downgrade/upgrade cycles in module fixtures). Migrating them to the session-scoped `isolated_worker_pg18_env: SharedIntegrationTopology` fixture (`tests/integration/conftest.py`) eliminates per-module container startup overhead while preserving per-test database and Redis isolation via template cloning.

In `test_story_16_2_reflexive_runtime_and_sse_postgres18.py`, the explicit Alembic reversibility check (`upgrade head` -> `downgrade 20261108_0910` -> `upgrade head`) inside `test_alembic_20261111_01_upgrade_downgrade_and_vertical_f5_suspend_resume` and direct Redis inspection must remain functional against the worker database and `redis_url` endpoint.

---

## 2. Implementation Plan

1. Replace standalone `PostgresContainer` / `DockerContainer` fixtures and manual fixture-level `alembic` subprocess invocations across all 8 Epics 16–18 integration files with `isolated_worker_pg18_env: SharedIntegrationTopology`.
2. In `test_story_16_1_sources_surgical_api.py`, `test_story_17_2_org_units_hierarchy_postgres18.py`, `test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py`, `test_story_17_5_ai_models_hub_postgres18.py`, `test_story_18_1_workspace_sources_postgres18.py`, and `test_story_18_2_webhooks_outbox_and_freshness_postgres18.py`, convert `database_url` to a function-scoped fixture returning `isolated_worker_pg18_env.async_database_url`.
3. In `test_story_16_2_reflexive_runtime_and_sse_postgres18.py`, inject `isolated_worker_pg18_env` into both test functions, retain the in-test Alembic `20261111_01` reversibility assertion on the worker DB, and connect the Redis verification client via `redis.Redis.from_url(redis_url, decode_responses=True)`.
4. In `test_story_16_3_dual_mode_processes_api.py`, inject `isolated_worker_pg18_env` and remove the redundant container setup and manual `upgrade head` call.
5. Verify zero remaining standalone containers in the 8 files, run `ruff check`, `scripts/lint_tests.py`, `scripts/check_implementation_docs.py`, and the 8-file pytest verification suite.

---

## 3. Summary of Changes

### Modified Files (8)
- `tests/integration/api/test_story_16_1_sources_surgical_api.py`
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py`
- `tests/integration/api/test_story_16_3_dual_mode_processes_api.py`
- `tests/integration/api/test_story_17_2_org_units_hierarchy_postgres18.py`
- `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py`
- `tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py`
- `tests/integration/api/test_story_18_1_workspace_sources_postgres18.py`
- `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py`

### Created Files (1)
- `docs/implementation-artifacts/tech-lead-reports/2026-12-01-story-34-4f-wave1-tech-lead-report.md`

### Verification Results
- `.venv/bin/pytest tests/integration/api/test_story_16_1_sources_surgical_api.py tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py tests/integration/api/test_story_16_3_dual_mode_processes_api.py tests/integration/api/test_story_17_2_org_units_hierarchy_postgres18.py tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py tests/integration/api/test_story_18_1_workspace_sources_postgres18.py tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py -q --no-cov --tb=short`: `12 passed` (`[100%]`).
- `.venv/bin/ruff check` on all 8 modified files: `All checks passed!`.
- `.venv/bin/python scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations`.
- Zero standalone `PostgresContainer` / `RedisContainer` / `DockerContainer` references remain in the 8 modified files.
