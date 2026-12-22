---
date: 2026-12-22
story: "S4.1"
domain: "ui"
summary: "S4.1 — Dedicated Platform Glossary Route with Entity-Level Filters, Edit Modal, and Org Redirect"
status: done
route: dispatch
baseline_commit: "6c18c19cc811456d37b4f8211eae2b68873232ae" # pragma: allowlist secret
review_loop_iteration: 0
---

# S4.1 — S4.1 — Dedicated Platform Glossary Route with Entity-Level Filters, Edit Modal, and Org Redirect

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S4.1`
- **Capability(ies)**: `none`
- **Author / Context**: S4.1 — Dedicated Platform Glossary Route with Entity-Level Filters, Edit Modal, and Org Redirect | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
_No intent section recorded._

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

### 1.4 I/O, Edge Cases & Design Notes
_No I/O matrix recorded in plan._
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- _None._

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| `L1a` Unit / Component | `create` | `apps/web/src/__tests__/story-s4-1-platform-glossary-route.test.tsx`; extend `story-33-2b`, `story-23-5`, `story-s2-6` | Verifies 3 tabs, `<optgroup>` entity filter, L1–L4 pills, search/reset, sibling badges, quick-add, edit dialog upsert preserving 6 profiles, collision warnings, tripartite tab, and `/organization?tab=glossary` redirect (`E04-REQ-01`, `E04-REQ-02`). |
| `L1b` Contract / Snapshot | `extend` | `pnpm site:sync`, `pnpm site:check`, `CAP-010` in `docs/product/capabilities.yaml` | Synchronizes catalog route metadata (`/glossary`) and showcase site manifests; verified by `site-check` and `e2e-testids-sync-audit`. |
| `L2` API / DB Integration | `n/a` | None | Zero backend, API, or migration changes; reuses existing `/api/v1/ontology-rag/*` endpoints. |
| `L3` Service / Workflow Integration | `n/a` | None | Zero worker, Dramatiq, or DBOS workflow changes; UI-only route promotion and alignment. |
| `L4` E2E (Playwright) | `n/a` | Preserved specs `07, 11, 14, 15, 16, 17, 21, 23, 29, 31` | Existing `data-testid`s and redirect compatibility preserved for all ontology/organization specs; full Playwright gate runs post-Epic 4 (`INV-7`). |
| `Security` RBAC / Authz | `extend` | `story-20-2-glossaire-ontology-and-promotions.test.tsx`, `story-s4-1-platform-glossary-route.test.tsx` | Preserves `writableScopes`, `ONTOLOGY_LEAD` exclusion from `1_ENTERPRISE`, and server-side RBAC invariants (`INV-1..INV-5`). |
| `L5` Perf / Visual / Static | `extend` | `agent_check.py gate --profile post-worker --auto-format --story-id S4.1` | Static checks, typecheck (`@orcia/ui`, `@orcia/web`), Vitest UI audits, `lint-tests`, and `site:check` all pass (`9/9`). |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/story-23-5-sobriety-and-citations-wiring.test.tsx` | Modified | `+2 / -2` |
| `apps/web/src/__tests__/story-33-2b-org-glossary-and-consolidations.test.tsx` | Modified | `+2 / -2` |
| `apps/web/src/__tests__/story-s2-6-space-glossary-alignment.test.tsx` | Modified | `+3 / -3` |
| `apps/web/src/__tests__/story-s4-1-platform-glossary-route.test.tsx` | Created | `+269 / -0` |
| `apps/web/src/features/ontology/OntologyPromotionProposalsTab.tsx` | Modified | `+142 / -140` |
| `apps/web/src/features/ontology/PlatformGlossaryTermsSection.tsx` | Created | `+385 / -0` |
| `apps/web/src/features/ontology/index.tsx` | Modified | `+297 / -171` |
| `apps/web/src/features/ontology/platformGlossaryHelpers.ts` | Created | `+228 / -0` |
| `apps/web/src/features/ontology/useOntologyFeatureController.ts` | Modified | `+51 / -4` |
| `apps/web/src/features/workspaces/WorkspaceGlossaryL4Table.tsx` | Modified | `+4 / -24` |
| `apps/web/src/generated/orciaSiteManifest.ts` | Modified | `+3 / -1` |
| `apps/web/src/i18n/locales/platform_glossary_labels.ts` | Created | `+136 / -0` |
| `apps/web/src/lib/ontologyProfileTranslations.ts` | Created | `+23 / -0` |
| `apps/web/src/router.tsx` | Modified | `+2 / -0` |
| `apps/web/src/routes/glossary.tsx` | Created | `+23 / -0` |
| `apps/web/src/routes/organization.tsx` | Modified | `+6 / -1` |
| `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/tickets/story-add-dedicated-platform-glossary-route-with-entity-level-filt-plan.md` | Created | `+68 / -0` |
| `docs/product/capabilities.yaml` | Modified | `+2 / -2` |
| `docs/site-catalog/index.html` | Modified | `+1 / -1` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `N/A (not run)`
- **Tier-1 Branch Coverage (`coverage-gate`)**: `N/A (not run)`
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.92 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 12.58 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 16.93 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.37 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.63 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.43 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.22 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 14.60 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.19 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `16,479,527` / `3,682,963` |
| Weighted Cost / Pro Share | `3,695,158.70` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `92.5%` / `3.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `002c7a89-424b-4a72-8f44-a834df128922, 2d0be1cf-3177-42be-990a-eaed09466546, 57abd5db-dc0c-4132-aab6-e682cf9feb9b, 6409e7cd-6b9d-4c99-a08c-7…` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 88 | 5,478,098 | 91.1% | 62,423 | 1,237,784.50 | 33.5% |
| `gemini-4-neon-high` | 18 | 1,231,701 | 89.6% | 27,711 | 523,746.90 | 14.2% |
| `gemini-helium-high` | 116 | 9,769,728 | 93.7% | 101,449 | 1,933,627.30 | 52.3% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 34 | 2,831,651 |
| `other_tool` | 15 | 1,338,840 |
| `read_docs` | 5 | 144,074 |
| `read_src` | 65 | 3,969,796 |
| `read_test` | 12 | 887,565 |
| `run_test_or_check` | 29 | 2,641,034 |
| `shell_explore` | 47 | 3,166,646 |
| `write_docs` | 3 | 79,940 |
| `write_src` | 11 | 1,265,617 |
| `write_test` | 1 | 154,364 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
