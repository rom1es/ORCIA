---
date: 2026-12-10
story: "AD17-01"
domain: "Governance & Testing Strategy (doc)"
summary: "Update docs/testing-strategy.md and sync AGENTS.md, TECH-LEAD-REPORT-TEMPLATE.md, playbooks, and _bmad/custom/rules.toml with Complete (N:N) traceability, F5 state classes, expanded L5 triggers, prop…"
status: done
route: dispatch
baseline_commit: "5fd8b63bb60b638a6daa4be0effa7c163df653f2" # pragma: allowlist secret
review_loop_iteration: 0
---

# AD17-01 — AD17-01: Refine AD-17 strategy precision, proportional consolidation, and governance companion docs

- **Date**: 2026-12-10
- **Story / Sprint Key**: `AD17-01`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`
- **Author / Context**: Update docs/testing-strategy.md and sync AGENTS.md, TECH-LEAD-REPORT-TEMPLATE.md, playbooks, and _bmad/custom/rules.toml with Complete (N:N) traceability, F5 state classes, expanded L5 triggers, proportional §5.1 consolidation, and receipt semantics. | Risk: Standard (`medium`)
- **Associated Commits**: `4c2310a6`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Align `docs/testing-strategy.md` (`AD-17`) and all companion governance documents (`AGENTS.md`, `GOVERNANCE-SSOT.md`, `docs/agent-playbooks/layers/backend.md`, `docs/agent-playbooks/layers/frontend.md`, `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md`, and `_bmad/custom/rules.toml`) with the AD-17 audit precision updates (`REQ-01`..`REQ-04`) and extend the canonical tooling unit test suite (`tests/unit/tooling/test_agent_rules_and_fixture_index.py`).

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-10T19:14:50Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-01-strategy-precision-and-governance-sync.md`
- **Story ID**: `story-ad17-01-strategy-precision-and-governance-sync`
- **Targets**: `7` | **Query tokens**: `01:, ad17, and, companion, consolidation, docs, governance, precision, proportional, refine, req, strategy`
- **Scope Ceiling**: `7/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `AGENTS.md` (`29` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/rules.toml` (`129` L, compact): *(no top-level exported symbols)*
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`57` L, compact): *(no top-level exported symbols)*
- `docs/agent-playbooks/layers/backend.md` (`24` L, compact): *(no top-level exported symbols)*
- `docs/agent-playbooks/layers/frontend.md` (`19` L, compact): *(no top-level exported symbols)*
- `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md` (`159` L, compact): *(no top-level exported symbols)*
- `docs/testing-strategy.md` (`284` L, bounded-read required (>200 L)): *(no top-level exported symbols)*

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_30_5_agent_governance_and_lifecycle_pg18.py` [legacy-story-file; shared-topology] *(via query-match)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` *(query-match)*
- `apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts` *(query-match)*
- `apps/web/src/__tests__/direction-c-shell-mobile-companion-and-dynamic-help.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-33-2b-org-glossary-and-consolidations.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/agents-and-skills-studio-and-governance.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/workspace-governance-and-packs.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-030` | Sandbox hors processus bimodale (wasmtime T1 / conteneur T2) et gates… | feature | live | runtime | UJ-6 | 1 |
| `CAP-083` | Atelier orcia-pack-builder (processus 1-5, generate-and-attach, valid… | feature | live | runtime | UJ-10, UJ-19 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |
| `apps/web/src/__tests__/setup/dnaMechanismsMockHandlers.ts` | Vitest setup/mock helper module. | `handleDnaMechanismsMockRoute` |

- **Invariants:** `INV-1` (Strict Anti-Bloat Guardrails), `INV-3` (Lightweight Capability Traceability), `INV-4` (Existing L1-L5 Directory Taxonomy), `INV-5` (Zero-Dollar PR LLM Cost).
- **Budgets & Drift:** Keep `AGENTS.md <= 4,096 B` and cumulative always-on rules `<= 20,480 B`. Preserve `80%` threshold wording without introducing `70%` per-module floor wording (`AD17-02`). Do not modify `scripts/lint_tests.py` or weaken mock/assertion caps.
- **Preserved Tokens:** Retain all existing tokens checked by `test_bmad_cli_drift.py`, `test_bmad_tickets_layout.py`, `test_preflight_and_governance_lint.py`, and `test_stage_diff_and_bmad_overrides.py`.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: .venv/bin/python scripts/check_agent_rules.py, .venv/bin/python scripts/check_implementation_docs.py, and pnpm site:check exit 0 with AGENTS.md <= 4,096 B and zero stale Bijective or OPT-12/13 refs.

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
| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend` | `tests/unit/tooling/test_agent_rules_and_fixture_index.py` | Verifies `AGENTS.md <= 4,096 B`, zero `Biject`/`OPT-12`/`OPT-13` drift, `F5`/`L5`/§5.1/§8.1 truth table & governance sync | `< 100 ms` target (`<= 1.0 s`), `0` mocks, `@pytest.mark.story("AD17-01")` |
| **L1b — TS / Vitest** | `N/A` | — | Pure documentation and governance configuration changes with zero frontend source changes | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | No SQL, schema, worker, or container runtime change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No FastAPI route, OpenAPI schema, or connector port change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No prompt assembly, cassette, or eval harness code change | `N/A` |
| **Security / Red-Team** | `N/A` | — | No runtime security boundary or authorization logic change | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow or E2E spec change | `N/A` |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `AGENTS.md` | Modified | `+2 / -2` |
| `_bmad/custom/rules.toml` | Modified | `+1 / -1` |
| `docs/agent-playbooks/GOVERNANCE-SSOT.md` | Modified | `+4 / -4` |
| `docs/agent-playbooks/layers/backend.md` | Modified | `+4 / -4` |
| `docs/agent-playbooks/layers/frontend.md` | Modified | `+2 / -2` |
| `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md` | Modified | `+8 / -8` |
| `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-01-strategy-precision-and-governance-sync-plan.md` | Created | `+90 / -0` |
| `docs/testing-strategy.md` | Modified | `+27 / -14` |
| `tests/unit/tooling/test_agent_rules_and_fixture_index.py` | Modified | `+62 / -0` |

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
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
.../tooling/test_agent_rules_and_fixture_index.py  | 62 ++++++++++++++++++++++
 1 file changed, 62 insertions(+)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.99 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connec…` |
| `lint-tests` | `PASS` | 0 | 9.20 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.35 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_an…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.76 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_a…` |
| `lint-imports` | `PASS` | 0 | 0.60 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_spine.py --workspace docs/planning-a…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.09 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 17.10 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `9,971,913` / `2,711,028` |
| Weighted Cost / Pro Share | `2,731,432.65` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `86.7%` / `2.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `36bba7ee-2c95-44e2-82a7-300736acc96a, 9f08d4dd-89f7-44d4-9386-7d074d17e247` |
| Always-On Rule Bytes | `AGENTS.md=3873 B`, `always-on=3884 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 52 | 8,141,973 | 88.1% | 32,870 | 1,813,962.20 | 66.4% |
| `gemini-4-hydrogen-tiered-high` | 9 | 264,058 | 79.6% | 6,648 | 101,382.70 | 3.7% |
| `gemini-4-neon-high` | 18 | 1,565,882 | 80.5% | 28,232 | 816,087.75 | 29.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 17 | 2,520,443 |
| `other_tool` | 5 | 653,915 |
| `poll_task` | 1 | 164,918 |
| `read_docs` | 2 | 161,280 |
| `read_src` | 14 | 1,223,490 |
| `read_test` | 5 | 507,087 |
| `run_test_or_check` | 13 | 1,909,259 |
| `shell_explore` | 16 | 1,957,406 |
| `write_docs` | 2 | 343,140 |
| `write_src` | 2 | 236,293 |
| `write_test` | 2 | 294,682 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._
