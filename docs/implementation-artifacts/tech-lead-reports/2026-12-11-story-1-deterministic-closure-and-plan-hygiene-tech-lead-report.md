---
date: 2026-12-11
story: "1"
domain: "Tooling & Agentic Governance (feature)"
summary: "Replace 8-step LLM closure with fail-closed `agent_check.py close-story` (exposing `--conv` forwarding for Story 2), enforce v7 TLR telemetry checks, deduplicate TLR filenames, warn on oversized plan…"
status: built
route: dispatch
baseline_commit: "f013f909a8e13307617750db554352964dbace0d" # pragma: allowlist secret
review_loop_iteration: 0
---

# 1 — Deterministic Closure and Plan Hygiene

- **Date**: 2026-12-11
- **Story / Sprint Key**: `1`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`, `REQ-05`, `REQ-06`
- **Author / Context**: Replace 8-step LLM closure with fail-closed `agent_check.py close-story` (exposing `--conv` forwarding for Story 2), enforce v7 TLR telemetry checks, deduplicate TLR filenames, warn on oversized plans, and harden `_bmad/custom/bmad-build*.toml`. | Risk: Standard (`medium`)
- **Associated Commits**: `4b0b59fb`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-06, INV-1, INV-2, INV-3, INV-4, OKR-1, OKR-2
**Problem:** 8-turn manual closure, stuttering TLR names, unwarned oversized plans, missing TOML hygiene guards.
**Approach:** Fail-closed `agent_check.py close-story`, `>= 2026-12-11` TLR gate, deduped filenames, `> 1,600`-tok warning, hardened `_bmad/custom/bmad-build*.toml` + `rules.toml`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-10T22:27:41Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-agentic-closure-and-telemetry-hardening/tickets/story-deterministic-closure-and-plan-hygiene.md`
- **Story ID**: `story-deterministic-closure-and-plan-hygiene`
- **Targets**: `9` | **Query tokens**: `and, closure, deterministic, hygiene, plan, req`
- **Scope Ceiling**: `9/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `_bmad/custom/bmad-build-auto.toml` (`30` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/bmad-build.toml` (`33` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/rules.toml` (`129` L, compact): *(no top-level exported symbols)*
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`57` L, compact): *(no top-level exported symbols)*
- `scripts/agent_check.py` (`296` L, bounded-read required (>200 L)): def `_build_parser` (L32-L132), def `_load_worker_finish` (L135-L142), def `_dispatch_subcommand` (L145-L191), def `main` (L194-L292)
- `scripts/check_implementation_docs.py` (`126` L, compact): def `_validate_dir_reports` (L47-L68), def `check_docs` (L71-L122)
- `scripts/generate_story_tlr.py` (`203` L, bounded-read required (>200 L)): def `_resolve_path` (L39-L40), def `build_tlr_from_args` (L43-L125), def `_parse_args` (L128-L171), def `main` (L174-L199)
- `scripts/preflight_story_scope.py` (`238` L, bounded-read required (>200 L)): def `expand_braces` (L58-L77), def `_normalize_candidate` (L80-L97), def `extract_story_paths` (L100-L120), def `load_impact_json` (L123-L143), def `_verdict` (L146-L147), def `evaluate_story_scope` (L150-L200), def `main` (L203-L234)
- `scripts/tlr_generator_lib/renderer.py` (`387` L, bounded-read required (>200 L)): class `TlrInputs` (L25-L40), def `_slugify` (L43-L45), def `derive_tlr_filename` (L48-L67), def `_sanitize_cell` (L70-L74), def `_format_gate_metrics` (L77-L115), def `_format_verification_commands` (L118-L151), def `_format_token_kpis` (L154-L237), def `render_tlr_markdown` (L240-L387)

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/packs/test_story_31_5_closure_analyzer_and_helpers.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit)*
- `tests/unit/test_rag_reindexer_vault_cipher_and_http_closure.py` [canonical] *(via query-match)*
- `tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py` [legacy-story-file] *(via query-match)*
- `tests/unit/tooling/test_agent_search_and_bounded_exec.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` [canonical; parametrize: `test_classify_model_tier_variants_and_unknown_handling`:L173] *(via reverse_import:scripts.tlr_generator_lib)*
- `tests/unit/tooling/test_deterministic_gate_runner.py` [canonical; parametrize: `test_should_trigger_site_check_paths`:L92, `test_extract_worker_claim_passed`:L107, `test_zero_trust_rejects_worker_passed_claim_on_gate_failure_or_timeout`:L125] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.scout_pack)*
- *(+12 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` *(query-match)*
- `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` *(query-match)*
- `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-030` | Sandbox hors processus bimodale (wasmtime T1 / conteneur T2) et gates… | feature | live | runtime | UJ-6 | 1 |
| `CAP-083` | Atelier orcia-pack-builder (processus 1-5, generate-and-attach, valid… | feature | live | runtime | UJ-10, UJ-19 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `tests/unit/fakes/in_memory_stores.py` | In-memory test fakes for unit tests (`tests/unit/fakes/`, AD-19, Story 3.2a). | `DeterministicClockFake`, `InMemoryObjectStorageFake`, `InMemoryOutboxRelay`, `InMemorySandboxFake` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |

**Always:** `INV-1` static/governance/BMAD/unit exit `0`; `INV-2` `<= 2026-12-10` & `docs/implementation-artifacts/tech-lead-reports/archive-v6/` untouched; `INV-3` `.agents/skills/bmad*` untouched & catalog parity; `INV-4` `close-story` aborts non-zero (0 steps) on bad status or empty/`NO_VCS` rev.
**Never:** Edit `.agents/skills/bmad*`, `.agents/skills/bmod-eng-guardrails/scripts/eng_guardrails_cli.py`, AD-17 thresholds, or `_bmad/custom/config.user.toml`; commit/push in `close-story`; touch Story 2 (`epic-agentic-closure-and-telemetry-hardening/2`).

### 1.3 Acceptance Criteria
- OKR-1/OKR-2 (`REQ-01..06`, `INV-1..4`): WHEN unit suites, `resolve_customization.py --check`, `lint_agent_governance.py`, `check_implementation_docs.py`, and `agent_check.py static` run, all exit `0`.

- **Ticket `verify`**: Unit tests confirm `close-story` steps 1-8 + fail-closed guards, `check_implementation_docs.py` `>= 2026-12-11` enforcement, clean `derive_tlr_filename`, `preflight_story_scope.py` `> 1,600` token warnings, rendered `bmad-build*` guards, and `lint_agent_governance.py` exit 0.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Input | Expected & Error |
|---|---|---|
| REQ-01 | `built`/`done` plan + rev | Steps 1–8 (`full->pre-merge->budget->token-report->generate-tlr->site:sync->check_docs->site:check`); fail-fast |
| REQ-02/INV-4 | `in-progress`/missing/empty/`NO_VCS` | Exits non-zero (`FAIL [close-story]`); 0 steps |
| REQ-03/INV-2 | Active `>= 2026-12-11` vs legacy/exempt/archive | Needs `profile=pre-merge` + `### 3.4` table on non-exempt `>= 2026-12-11`; passes others |
| REQ-04 | `story-guardrails-...` or `orc-03` + matching title | Single `story-` prefix, no repeated slug |
| REQ-05 | Plan `> 1,600` vs `<= 1,600` tok | `> 1,600`: `estimated_tokens`+`warnings` (`1,300`)+stderr (`passed: true`); `<= 1,600`: 4-key JSON |
| REQ-06 | Rendered `bmad-build*` | 5 guards (`Approve and stop` only in `bmad-build`); checks exit `0` |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/close_story.py` -- Create 8-step runner (`--plan`, `--story`, `--domain`, `--conv`, `--transcripts-dir`, `--mutmut-results`, `--base-rev`, `--date`, `--root`)
- [x] `scripts/agent_check.py` -- Dispatch `close-story` in `_dispatch_subcommand`
- [x] `scripts/check_implementation_docs.py` -- Enforce `profile=pre-merge` + `### 3.4` (`>= 2026-12-11`, `telemetry_exempt: true`, skip archive)
- [x] `scripts/tlr_generator_lib/renderer.py` -- Dedup `story-` & `id_kebab` slug in `derive_tlr_filename` (L48–67)
- [x] `scripts/preflight_story_scope.py` -- Warn `(len(text)+3)//4 > 1,600` citing `1,300`
- [x] `tests/unit/tooling/test_close_story.py` -- Create REQ-01/02 tests; extend `test_generate_tlr_index.py`, `test_generate_story_tlr.py`, `test_preflight_and_governance_lint.py`
- [x] `_bmad/custom/bmad-build.toml` & `_bmad/custom/bmad-build-auto.toml` -- Use `close-story` in `on_complete`; keep Step 9 & Q-08 stop
- [x] `_bmad/custom/rules.toml` -- Isolated gate turns, path-linked `.agent_check/tmp/scout_pack-<story_id>.md` (`<= 1,300`), `baseline_revision:` `# pragma: allowlist secret`
- [x] `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` -- Assert 5 REQ-06 guards; update `test_bmad_cli_drift.py` & `test_bmad_tickets_layout.py`

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | New `tests/unit/tooling/test_close_story.py` + `tests/unit/tooling/` | Hermetic `<= 1.0 s` |
| L1b | N/A | — | No UI |
| L2 | N/A | — | No DB |
| L3 | N/A | — | No API |
| L4 | N/A | — | No E2E |
| Security | N/A | — | No auth |
| L5 | N/A | — | No perf |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `_bmad/custom/bmad-build-auto.toml` | Modified | `+3 / -10` |
| `_bmad/custom/bmad-build.toml` | Modified | `+4 / -11` |
| `_bmad/custom/rules.toml` | Modified | `+2 / -1` |
| `docs/implementation-artifacts/bmad/epic-agentic-closure-and-telemetry-hardening/tickets/story-deterministic-closure-and-plan-hygiene-plan.md` | Created | `+92 / -0` |
| `scripts/agent_check.py` | Modified | `+8 / -1` |
| `scripts/agent_check_lib/close_story.py` | Created | `+290 / -0` |
| `scripts/check_implementation_docs.py` | Modified | `+67 / -4` |
| `scripts/preflight_story_scope.py` | Modified | `+78 / -9` |
| `scripts/tlr_generator_lib/renderer.py` | Modified | `+15 / -8` |
| `tests/unit/tooling/test_bmad_cli_drift.py` | Modified | `+17 / -1` |
| `tests/unit/tooling/test_bmad_tickets_layout.py` | Modified | `+2 / -1` |
| `tests/unit/tooling/test_close_story.py` | Created | `+198 / -0` |
| `tests/unit/tooling/test_generate_story_tlr.py` | Modified | `+80 / -84` |
| `tests/unit/tooling/test_generate_tlr_index.py` | Modified | `+67 / -0` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py` | Modified | `+74 / -78` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` | Modified | `+11 / -8` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+1` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
tests/unit/tooling/test_bmad_cli_drift.py          |  18 +-
 tests/unit/tooling/test_bmad_tickets_layout.py     |   3 +-
 tests/unit/tooling/test_close_story.py             | 198 +++++++++++++++++++++
 tests/unit/tooling/test_generate_story_tlr.py      | 164 +++++++++--------
 tests/unit/tooling/test_generate_tlr_index.py      |  67 +++++++
 .../tooling/test_preflight_and_governance_lint.py  | 152 ++++++++--------
 .../tooling/test_stage_diff_and_bmad_overrides.py  |  19 +-
 7 files changed, 449 insertions(+), 172 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.96 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/mypy --strict apps/api apps/worker packages/orcia…` |
| `lint-tests` | `PASS` | 0 | 9.50 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.26 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python -m pytest tests/unit/test_i18n_backend_cat…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.79 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python -m pytest tests/unit/test_integration_no_m…` |
| `lint-imports` | `PASS` | 0 | 0.61 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/lint_spine.py --workspace docs/arc…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.97 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/generate_test_fixture_index.py --c…` |
| `openapi-check` | `PASS` | 0 | 13.20 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/generate_vitest_openapi_mocks.py -…` |
| `coverage-gate` | `PASS` | 0 | 0.40 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/agent_check_lib/coverage_gate.py -…` |
| `diff-cover` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `27,934,736` / `8,351,517` |
| Weighted Cost / Pro Share | `6,005,085.00` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `92.0%` / `4.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `2974a8d3-e242-4d58-aa29-9899e4399e92, 97dc0970-2225-4f01-9b8d-c343f2fc78d6, a82281ae-e9d8-494c-8b7e-87d8465918b7, ef851aaa-af7d-49f2-a809-8…` |
| Always-On Rule Bytes | `AGENTS.md=3736 B`, `always-on=3747 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 93 | 14,027,394 | 90.9% | 33,869 | 2,691,673.40 | 44.8% |
| `gemini-4-hydrogen-tiered-high` | 88 | 10,038,238 | 94.7% | 128,337 | 1,998,567.40 | 33.3% |
| `gemini-4-neon-high` | 31 | 3,869,104 | 89.2% | 28,445 | 1,314,844.20 | 21.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 32 | 4,595,637 |
| `other_tool` | 15 | 2,000,139 |
| `read_docs` | 4 | 308,360 |
| `read_src` | 46 | 4,907,840 |
| `read_test` | 12 | 1,138,514 |
| `run_test_or_check` | 42 | 5,922,508 |
| `shell_explore` | 43 | 6,680,496 |
| `write_docs` | 6 | 775,252 |
| `write_src` | 2 | 315,495 |
| `write_test` | 10 | 1,290,495 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Quick (`quick`, flash):** 0 findings (`PASS [gate:post-fixer]: 6/6 checks`; all `REQ-01..06` and `INV-1..4` verified against `diff-84c88ae02936.diff`).
