# Tech Lead Report — Story 34.6a2 (Tier-1 Coverage & Mutation: Destructive Ops, Isolation & `orcia-core` `mutmut` Setup)

- **Story:** `34.6a2` (Epic 34 Wave 1)
- **Date:** 2026-12-01
- **Status:** Implemented & Verified

## 1. Needs Analysis

Six Tier-1 production modules governing destructive entity deletions, tenant/personal-workspace isolation, organizational unit mutation guards, permission-broker access channels, and hierarchical 6-verb RBAC/ABAC evaluation previously exhibited `0%–65.6%` baseline branch coverage (`23%–76%` combined in targeted baseline run). Additionally, `packages/orcia-core` lacked `[tool.mutmut]` configuration, and the `destructive_isolation` Tier-1 domain in `scripts/agent_check_lib/coverage_gate.py` and `.github/workflows/ci.yml` remained report-only.

Target modules:
1. `apps/api/src/orcia_api/routers/_workflows_delete_routes.py`
2. `apps/api/src/orcia_api/routers/_personal_workspace_sync.py`
3. `packages/orcia-core/src/orcia_core/storage/entity_delete_tx.py`
4. `apps/api/src/orcia_api/routers/_org_units_helpers.py`
5. `packages/orcia-core/src/orcia_core/permissions/_broker_access_channel.py`
6. `packages/orcia-core/src/orcia_core/permissions/hierarchical_rbac.py`

## 2. Implementation Plan

1. Configure `[tool.mutmut]` in `packages/orcia-core/pyproject.toml` scoped strictly to the 3 `orcia-core` target modules (`entity_delete_tx.py`, `_broker_access_channel.py`, `hierarchical_rbac.py`) and their associated unit test files.
2. Create `tests/unit/test_destructive_ops_and_tenant_isolation.py` covering pure domain, validation, serialization, error classification, access-channel URL/hint rendering, and RBAC revocation/anti-lockout branches with zero fake SQL engines and strict assertions.
3. Extend `tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py` with real PG18 transactional tests for guarded `DELETE /api/v1/workflows/v2/{id}` and `DELETE /api/v1/vsm/{id}` (`404`, `403`, `409` anti-hostage draft guard, `200` unlink + memory fallback eviction/absent branches), `entity_delete_tx` pack ownership & child concept rollbacks, and `ensure_{user,email}_personal_workspace_from_pg`.
4. Add `orcia_core/storage/entity_delete_tx.py` and `orcia_core/permissions/_broker_access_channel.py` to `TIER1_DOMAIN_SPECS["destructive_isolation"]`, set `TIER1_ENFORCED_DOMAINS = frozenset({"destructive_isolation"})` in `scripts/agent_check_lib/coverage_gate.py`, and promote `.github/workflows/ci.yml` to `--mode enforce --enforce-domain destructive_isolation`.

## 3. Summary of Changes

- **`packages/orcia-core/pyproject.toml`**: Added `[tool.mutmut]` targeting `entity_delete_tx.py`, `_broker_access_channel.py`, and `hierarchical_rbac.py`.
- **`tests/unit/test_destructive_ops_and_tenant_isolation.py`**: Created unit/contract matrix covering `_broker_access_channel.py`, `hierarchical_rbac.py`, `_org_units_helpers.py`, and unit guard paths for `_workflows_delete_routes.py`, `entity_delete_tx.py`, and `_personal_workspace_sync.py`.
- **`tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py`**: Added `test_destructive_delete_routes_entity_tx_and_personal_sync_pg18` exercising PG18 transactions, rollbacks, draft unlinking, and personal workspace sync.
- **`scripts/agent_check_lib/coverage_gate.py` & `.github/workflows/ci.yml`**: Added `entity_delete_tx.py` and `_broker_access_channel.py` to `destructive_isolation`, added `TIER1_ENFORCED_DOMAINS`, and promoted CI Tier-1 gate for `destructive_isolation` to blocking `--mode enforce`.
- **Verification & Cleanup**: Combined branch coverage across all 6 modules exceeded `>= 85%`; `mutmut` on `packages/orcia-core` achieved `527/673` killed (`78.3%`, `>= 75%`; executed with `mutants/tests -> ../../../tests` symlink inside temporary `mutants/` due to monorepo root test layout); `ruff check` and `scripts/lint_tests.py` passed with `0` violations; temporary `mutants/` and `.coverage*` artifacts removed.
