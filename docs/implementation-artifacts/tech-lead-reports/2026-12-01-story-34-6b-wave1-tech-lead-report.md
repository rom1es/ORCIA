# Story 34.6b — Core/Worker SQL, Daemon & Claim-Check Tier-1 Gate

## 1. Needs Analysis

Combined unit + PG18 coverage for the six Wave 1 Core/Worker blind-spot modules ranged from `0%` to `58.3%` branch coverage (`sql_declarative_packs.py`, `sql_vsm_v2.py`, `_sql_pack_composer_scope.py`, `trigger_dispatcher_daemon.py`, `finops_and_triggers.py`, and `claim_check.py`), while the `core_worker_packs_rag` Tier-1 domain in `scripts/agent_check_lib/coverage_gate.py` and `.github/workflows/ci.yml` remained report-only and did not yet include those six modules.

## 2. Implementation Plan

1. Add `tests/unit/test_core_worker_daemon_and_claim_check.py` covering `ClaimCheckStorageService` (inline threshold overflow, CAS fallback, integrity mismatch, `amend_diff_in_s3`, `ensure_claim_check_pointer`), `run_trigger_dispatcher_cycle`, `serve_trigger_dispatcher_daemon` (`once=True` and deterministic `SIGINT` shutdown with `once=False` wrapped in `asyncio.wait_for`), all nine FastAPI DI providers in `finops_and_triggers.py`, and pure domain helpers for VSM extraction, scope visibility, and bundle JSON parsing.
2. Extend `tests/integration/db/test_story_31_1_declarative_packs_v2_postgres18.py` against real PG18 to cover v1/v2 `upsert_declarative_pack_bundles_sql`, `list_declarative_pack_bundles_sql`, `get_declarative_pack_bundle_sql`, `upsert_vsm_definitions_v2_sql`, `SqlVsmDefinitionsV2Store` (strict/lenient + missing-table fallback), and `assert_bundle_visible_conn`.
3. Configure module-targeted `mutmut` in `packages/orcia-core/pyproject.toml` and run mutation testing on pure domain logic (`claim_check.py` and `_sql_pack_composer_scope.py` helpers, targeting `>= 75%`).
4. Promote `core_worker_packs_rag` (including all six `34.6b` modules) to hard-blocking `>= 85%` branch enforcement alongside `auth_iam` and `destructive_isolation` in `scripts/agent_check_lib/coverage_gate.py` and `.github/workflows/ci.yml`.

## 3. Summary of Changes

- **Created:** `tests/unit/test_core_worker_daemon_and_claim_check.py`
- **Modified:**
  - `tests/integration/db/test_story_31_1_declarative_packs_v2_postgres18.py`
  - `packages/orcia-core/pyproject.toml`
  - `scripts/agent_check_lib/coverage_gate.py`
  - `.github/workflows/ci.yml`
- **Verification & Metrics (after final edit):**
  - Combined branch coverage on the 6 target modules (`coverage combine` across `test_core_worker_daemon_and_claim_check.py`, `test_story_31_1_declarative_packs_v2_postgres18.py`, `test_story_31_5_pack_composer_and_export_postgres18.py`, `test_story_24_1_jira_mcp_vsm_postgres18.py`):
    - `apps/api/src/orcia_api/dependencies/finops_and_triggers.py`: `99%` total (`34/36` branches = `94.4%` branch)
    - `apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py`: `98%` total (`15/16` branches = `93.8%` branch)
    - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_declarative_packs.py`: `99%` total (`19/20` branches = `95.0%` branch)
    - `packages/orcia-core/src/orcia_core/packs/_internal/_sql_pack_composer_scope.py`: `100%` total (`40/40` branches = `100.0%` branch)
    - `packages/orcia-core/src/orcia_core/storage/claim_check.py`: `100%` total (`12/12` branches = `100.0%` branch)
    - `packages/orcia-core/src/orcia_core/workflows/_internal/sql_vsm_v2.py`: `98%` total (`57/60` branches = `95.0%` branch)
  - Targeted `mutmut` on pure domain logic: `claim_check.py` `105/118` killed (`89.0%`); `_sql_pack_composer_scope.py` pure helpers `128/155` killed (`82.6%`); combined `233/273` (`85.3%`).
  - `ruff check`, `scripts/lint_tests.py`, and temporary artifact cleanup (`mutants/`, `.coverage*`) passed cleanly.
