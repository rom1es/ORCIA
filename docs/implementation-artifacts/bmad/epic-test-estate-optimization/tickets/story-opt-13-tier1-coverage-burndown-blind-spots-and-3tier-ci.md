---
id: 8
type: story
title: "OPT-13: Burn down 16 Tier-1 ratchets (>= 80%), close SQL/Web/@orcia/api-client blind spots, and wire 3-tier CI governance"
parent: epic-test-estate-optimization
covers: [REQ-22, REQ-23, REQ-24]
okrs: [OKR-6]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-6]
context:
  - scripts/agent_check_lib/tier1_risk.py
  - scripts/agent_check_lib/budgets.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_patch.py
  - packages/orcia-core/src/orcia_core/agents/_internal/redis_event_stream.py
  - packages/api-client/vitest.config.ts
  - .github/workflows/ci.yml
  - docs/testing-strategy.md
after: [2, 3, 5, 7]
refined: true
hitl: false
risk: high
---

# OPT-13: Burn down 16 Tier-1 ratchets (>= 80%), close SQL/Web/@orcia/api-client blind spots, and wire 3-tier CI governance

## Description

Burn down all `16` ratcheted Tier-1 Python modules (`46.7%–78.2%` -> `>= 80%` branch), close top non-Tier-1 SQL/Redis (`sql_workspace_patch.py`, `redis_event_stream.py`), `7` `0%` `@orcia/web` files, and `@orcia/api-client` (`55.57%` stmts / `45.8%` functions measured in P0) coverage blind spots, and implement the 3-tier CI governance model.

## Requirements

- **REQ-22 — Tier-1 Ratchet Burn-Down:** WHEN behavioral L1a/L2/Security tests cover the `16` ratcheted Tier-1 modules, `coverage_gate --mode enforce` shall enforce `>= 80%` branch coverage with `0` ratchets.
- **REQ-23 — SQL, Web & `@orcia/api-client` Blind-Spot Closure:** WHEN closing non-Tier-1 blind spots, `sql_workspace_patch.py`, `redis_event_stream.py`, `6` behavioral `@orcia/web` files, and `@orcia/api-client` shall reach `>= 75%` statement coverage.
- **REQ-24 (OKR-6) — 3-Tier CI Governance Wiring:** WHEN CI workflows execute, PR CI shall run `budget` plus SQL invariants while nightly runs `perf` SLAs and Tier-1 `mutmut`.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Hermetic L1a), `INV-2` (Safe Integration Coverage), `INV-3` (Fail-Closed Mutation Proof), `INV-4` (Strict Test Hygiene — zero coverage-padding tests), `INV-5` (Real PG18 Verification), `INV-6` (`<= 12` modified files per lot).
- Must not change: Never add `*_cov.py`, zero-assertion, or mock-only padding tests; keep `@pytest.mark.perf` latency runs strictly `--no-cov`.

## Target Files & CI Changes

- **Target Files (`Step 2 Audit` & P0 Findings, execute in bounded `<= 12`-file lots):**
  - **Tier-1 `TIER1_MODULE_RATCHET_FLOORS` (`scripts/agent_check_lib/tier1_risk.py:46-84`, remove all `16` ratchets -> `>= 80.0%`):**
    - *Auth/IAM (9):* `apps/api/src/orcia_api/routers/{_auth_passthrough_routes.py,_auth_bearer_rehydration.py,_auth_session_routes.py,_iam_accounts_passwords.py,_iam_accounts_routes_helpers.py}`, `packages/orcia-core/src/orcia_core/bootstrap/_internal/{sql_iam_account_helpers.py,sql_auth_policy.py,sql_org_iam_role_sync.py,sql_iam_grants.py}`.
    - *Destructive/Isolation (4):* `apps/api/src/orcia_api/routers/{_org_units_users.py,_org_units_evaluator_ops.py}`, `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units_queries.py`, `packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py`.
    - *Core Packs (3):* `packages/orcia-core/src/orcia_core/packs/_internal/{_pack_export_views.py,_pack_export_infra_loader.py,_pack_export_workflow_scrubber.py}`.
  - **Top Non-Tier-1 Python Blind Spots:**
    - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_patch.py` (`53.5%` / `29.4%` br -> `>= 75%` stmts / `>= 65%` br).
    - `packages/orcia-core/src/orcia_core/agents/_internal/redis_event_stream.py` (`61.7%` / `46.2%` br -> `>= 75%` stmts / `>= 65%` br).
  - **`@orcia/web` `0%` Files (`7` files `>= 20` stmts):**
    - `apps/web/src/features/workspaces/CreateWorkspaceCard.tsx` (`205` stmts), `apps/web/src/features/catalog/useCatalogRemoteTestBench.ts` (`170`), `apps/web/src/features/cockpit/PlatformOnboardingChecklistCard.tsx` (`125`), `apps/web/src/features/inbox/AssistantReindexingBanner.tsx` (`75`), `apps/web/src/features/inbox/AssistantNoEmbeddingBanner.tsx` (`40`), `apps/web/src/features/admin/organization/OrgPedagogicalCallout.tsx` (`34`), plus `apps/web/src/main.tsx` (`26` — behavioral mount smoke or documented pure-entrypoint omit).
  - **`@orcia/api-client` (`55.57%` stmts / `45.8%` functions measured in P0):**
    - `packages/api-client/src/domains/*.ts` + `packages/api-client/src/__tests__/` + `packages/api-client/vitest.config.ts` (reach `>= 75%` stmts & `>= 70%` functions).
  - **3-Tier CI Governance & Doc Closure:**
    - `scripts/agent_check_lib/budgets.py` (support CI PR relaxed per-test cap `2.5s` via flag/env while preserving strict `1.0s` locally).
    - `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` & `tests/integration/api/test_story_26_7_unified_turn_engine_postgres18.py` (split deterministic `_assert_zero_hot_path_sql_defects` SQL invariants for PR CI from `@pytest.mark.perf` `p95 <= 50ms` latency runs).
    - `docs/testing-strategy.md` (close remaining `OPT-*` tracking footnotes once landed).
- **CI Workflow Changes:**
  - `.github/workflows/ci.yml`: wire `agent_check.py budget` (CI `2.5s` per-test cap + suite wall-time caps) and deterministic hot-path SQL invariant checks into PR CI.
  - `.github/workflows/nightly-quality.yml` (new scheduled workflow): run `@pytest.mark.perf` latency SLAs (`--no-cov`) and scheduled Tier-1 `scripts/run_mutmut_gate.py --package apps/api --min-score 75` & `--package packages/orcia-core --min-score 75`.

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Extend | `tests/unit/` + `scripts/agent_check.py budget` | Covers pure-helper Tier-1 branches + `budgets.py` CI cap mode |
| **L1b — TS / Vitest** | Extend | `pnpm --filter @orcia/web exec vitest run --coverage` + `pnpm --filter @orcia/api-client exec vitest run --coverage` | Closes `7` `0%` `@orcia/web` files & lifts `@orcia/api-client` to `>= 75%` stmts / `>= 70%` fn |
| **L2 — PG18 / Redis / S3** | Extend | `coverage run --parallel-mode --branch -m pytest tests/integration --no-cov -m "not perf"` | Covers SQL/Redis blind spots (`sql_workspace_patch`, `redis_event_stream`, `sql_*`) & split SQL invariants |
| **L3 — Contract & Conformance** | N/A | — | N/A: no OpenAPI schema or connector port change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: `llm_safety` already has `0` ratcheted modules (`98.9%`) |
| **Security / Red-Team** | Extend | `tests/security/` | Covers `auth_iam` & `destructive_isolation` edge paths cleanly |
| **Perf — Benchmarks** | Extend | `@pytest.mark.perf --no-cov` | Verifies PR SQL invariant split vs nightly `p95 <= 50ms` latency SLA |
| **L5 — Playwright E2E** | N/A | — | N/A: no E2E user journey modified |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-22 | Combined Unit + PG18 `coverage-combined.xml` -> `coverage_gate --mode enforce` | `TIER1_MODULE_RATCHET_FLOORS` empty (`0` entries); all `4` Tier-1 domains pass `>= 80.0%` branch; `scripts/lint_tests.py` exits `0` | `scripts.agent_check_lib.coverage_gate` + `lint_tests.py` |
| REQ-23 | `coverage-combined.xml` + `pnpm turbo run test -- --coverage` | `sql_workspace_patch.py` & `redis_event_stream.py` `>= 75%` stmts / `>= 65%` br; `6` `@orcia/web` files `>= 70%` stmts; `@orcia/api-client >= 75%` stmts / `>= 70%` fn | Coverage XML & Vitest `--coverage` reports |
| REQ-24 (OKR-6) | Inspect `.github/workflows/{ci,nightly-quality}.yml` + run `agent_check.py budget`, SQL invariants, `@pytest.mark.perf --no-cov`, and `run_mutmut_gate.py --min-score 75` | PR CI enforces `budget` (`2.5s` cap) + SQL invariants; Nightly schedules `perf` SLAs (`--no-cov`) + fail-closed Tier-1 `mutmut >= 75%` | Local gate commands + workflow inspection |

Verify: Confirm `TIER1_MODULE_RATCHET_FLOORS == {}`, `coverage_gate --mode enforce` exits `0`, `@orcia/api-client` `>= 75%` stmts / `>= 70%` fn, `scripts/lint_tests.py` passes, and all 3-tier CI checks execute cleanly.

## References

- parent — `docs/implementation-artifacts/bmad/epic-test-estate-optimization/epic-test-estate-optimization.md`, section Requirements
- strategy — `docs/testing-strategy.md`, sections 3.2, 3.4 & 8.4 (`3-Tier Governance Cadence`)
- audit (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step2-optimization-audit.md`, sections 2.3, 3 & 4 (`OPT-13`)

## Notes

- Risk `high`: Large scope; execute strictly in bounded `<= 12`-file lots (`INV-6`): `Lot 1a` `auth_iam` (`9` ratcheted modules), `Lot 1b` `destructive_isolation` + `core_worker_packs_rag` (`7` ratcheted modules) + remove `TIER1_MODULE_RATCHET_FLOORS`, `Lot 2a` `sql_workspace_patch` + `redis_event_stream`, `Lot 2b` `@orcia/web` `7` `0%` files, `Lot 2c` `@orcia/api-client`, `Lot 3` 3-tier CI governance (`ci.yml`, `nightly-quality.yml`, `budgets.py`, `perf` split, `docs/testing-strategy.md`). Requires `thorough` review (`arch-orcia` + `edge-case-hunter` + `verification-gap`) and `done_checkpoint = true`.
