---
date: 2026-12-18
story: "story-execution-architecture-t-d3-review-discipline-and-strategy-sync"
domain: "Tooling & Governance (chore)"
summary: "Execution Architecture T-D3 Review Discipline and Strategy Sync"
status: built
route: dispatch
baseline_commit: "8b51c1f68077723a458c41161bf68a7bfa95f660" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-execution-architecture-t-d3-review-discipline-and-strategy-sync — Execution Architecture T-D3 Review Discipline and Strategy Sync

- **Date**: 2026-12-18
- **Story / Sprint Key**: `story-execution-architecture-t-d3-review-discipline-and-strategy-sync`
- **Capability(ies)**: `none`
- **Author / Context**: Execution Architecture T-D3 Review Discipline and Strategy Sync | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
_No intent section recorded._

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-18T11:09:20Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-finops-hardening-wave-3/tickets/story-execution-architecture-t-d3-review-discipline-and-strategy-sync.md`
- **Story ID**: `story-execution-architecture-t-d3-review-discipline-and-strategy-sync`
- **Targets**: `7` | **Query tokens**: `and, architecture, discipline, execution, req, review, strategy, sync`
- **Scope Ceiling**: `7/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `_bmad/custom/bmad-build.toml` (`24` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/rules.toml` (`136` L, compact): *(no top-level exported symbols)*
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`69` L, compact): *(no top-level exported symbols)*
- `docs/strategy/strategie-agentique-hybride.md` (`1088` L, bounded-read required (>200 L)): *(no top-level exported symbols)*
- `tests/unit/tooling/test_bmad_cli_drift.py` (`351` L, bounded-read required (>200 L)): 12 symbol(s)
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` (`379` L, bounded-read required (>200 L)): 7 symbol(s)
- `tests/unit/tooling/test_read_waste_governance_rules.py` (`136` L, compact): 6 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `tests/unit/tooling/test_bmad_cli_drift.py:56-62` | `class CliInvocation` |
| `tests/unit/tooling/test_bmad_cli_drift.py:65-73` | `def _iter_toml_strings` |
| `tests/unit/tooling/test_bmad_cli_drift.py:76-101` | `def _extract_command_tail` |
| `tests/unit/tooling/test_bmad_cli_drift.py:104-119` | `def scan_cli_invocations` |
| `tests/unit/tooling/test_bmad_cli_drift.py:123-135` | `def _capture_help` |
| `tests/unit/tooling/test_bmad_cli_drift.py:138-159` | `def validate_cli_invocations` |
| `tests/unit/tooling/test_bmad_cli_drift.py:246-251` | `def test_wave_a_cli_help_surfaces_expose_contract_flags` |
| `tests/unit/tooling/test_bmad_cli_drift.py:255-267` | `def test_bmad_custom_tomls_have_zero_cli_subcommand_or_flag_drift` |
| `tests/unit/tooling/test_bmad_cli_drift.py:271-280` | `def test_cli_drift_scanner_fails_closed_on_unknown_flag_or_subcommand` |
| `tests/unit/tooling/test_bmad_cli_drift.py:284-294` | `def _resolve_workflow` |
| `tests/unit/tooling/test_bmad_cli_drift.py:298-334` | `def test_orc03_wave_b_contracts_in_bmad_tomls_and_ssot` |
| `tests/unit/tooling/test_bmad_cli_drift.py:337-351` | `def test_always_on_tooling_in_agents_md_and_vitest_debug_print_limit` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:41-55` | `def _make_minimal_env` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:58-179` | `def test_p2_5_ssot_overrides_propagate_to_gate_rules_governance_impact_ai_lint_scout_and_tests` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:182-202` | `def test_p2_6_audit_code_defaults_to_cwd_not_parent` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:205-241` | `def test_p2_6_governance_lint_ignores_skills_checks_rules_and_passes_root` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:244-325` | `def test_p2_6_stages_coverage_xml_guard_pg18_receipt_and_skip_docs_site` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:328-347` | `def test_p2_6_coverage_gate_untracked_diff_with_noprefix_and_impact_paths_exist` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:350-379` | `def test_p2_6_audit_tests_and_anti_padding_share_ast_signal_logic` |
| `tests/unit/tooling/test_read_waste_governance_rules.py:17-22` | `def _load_config_utils` |
| `tests/unit/tooling/test_read_waste_governance_rules.py:25-32` | `def _load_wf` |
| `tests/unit/tooling/test_read_waste_governance_rules.py:35-48` | `def test_agent_rules_lint_passes_with_unique_read_and_edit_rule_ids` |
| `tests/unit/tooling/test_read_waste_governance_rules.py:52-72` | `def test_build_workflows_enforce_exec_zero_source_read_edit_batching_and_pagination` |
| `tests/unit/tooling/test_read_waste_governance_rules.py:76-87` | `def test_review_lenses_enforce_diff_anchored_inspection_without_full_rereads` |
| `tests/unit/tooling/test_read_waste_governance_rules.py:90-136` | `def test_scout_pack_emits_compact_symbol_and_line_range_manifest_for_py_and_ts` |

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` [canonical; parametrize: `test_requester_delegation_intersection_matrix`:L157, `test_workspace_acl_and_broker_denial_matrix`:L187, `test_human_approval_v5_and_anchor_gates_matrix`:L221] *(via query-match)*
##### Unit (`tests/unit/`)
- `tests/unit/connectors/test_connector_protocol_and_write_preview.py` [canonical] *(via query-match)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit)*
- `tests/unit/test_story_26_3_turn_reliability_and_async_loop.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_story_26_6b_execution_profile_and_loop.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_story_29_2_workspace_patch_and_sync.py` [legacy-story-file] *(via query-match)*
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` [canonical] *(via touched_test:tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py)*
- `tests/unit/tooling/test_bmad_cli_drift.py` [canonical; parametrize: `test_wave_a_cli_help_surfaces_expose_contract_flags`:L246] *(via touched_test:tests/unit/tooling/test_bmad_cli_drift.py)*
- `tests/unit/tooling/test_read_waste_governance_rules.py` [canonical; parametrize: `test_build_workflows_enforce_exec_zero_source_read_edit_batching_and_pagination`:L52, `test_review_lenses_enforce_diff_anchored_inspection_without_full_rereads`:L76] *(via touched_test:tests/unit/tooling/test_read_waste_governance_rules.py)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` *(query-match)*
- `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` *(query-match)*
- `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` *(query-match)*
- `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` *(query-match)*
- `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` *(query-match)*
- `apps/web/e2e/10-command-palette-search.spec.ts` *(query-match)*
- `apps/web/e2e/12-epic16-reflexive-trace-and-line-inspector.spec.ts` *(query-match)*
- `apps/web/e2e/12-finops-and-audit-provenance.spec.ts` *(query-match)*
- `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` *(query-match)*
- `apps/web/src/__tests__/scope-switcher-and-org-sync.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-30-4-processes-tabbed-hub-and-focus-review.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/story-16-4-agent-execution-trace-and-inspector.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-066` | Showcase site (/showcase) and standalone static site (auto-sync) | feature | live | runtime | UJ-20 | 1 |
| `CAP-076` | Provider-agnostic async LLM refactoring and real SSE streaming; Gemin… | feature | live | runtime | UJ-17 | 1 |
| `CAP-090` | Agent and skill management, creation, and execution | feature | live | runtime | UJ-9, UJ-19 | 4 |
| `CAP-201` | Autonomous execution under contract, idempotent event triggers, and p… | feature | live | runtime | UJ-11, UJ-12 | 2 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 1 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/orgUnitsScopeHelpers.ts` | Vitest setup/mock helper module. | `computeOrgSubtreeAndAncestors`, `countAttachedWorkspacesForUnit`, `getAllMockKnownOrgUsers`, `hydrateMockOrgUnitsFromSetup`, `isMockUserKnown`, `resolveMockOrgActor`, `syncSetupOrgUnitsFromMock` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |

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
| Layer | Status | Targets | Justification / Invariants |
| :--- | :--- | :--- | :--- |
| `L1a` Unit / Tooling | `Extend` | `test_bmad_cli_drift.py`, `test_guardrails_ssot_and_p2_hardening.py`, `test_read_waste_governance_rules.py`, `test_bmad_tickets_layout.py` | Covers `REQ-06..11`, `INV-4/5`, CLI drift, English prose, `on_complete`. |
| `L1b` Frontend Unit | `N/A` | `N/A` | No `apps/web` or `packages/ui` files touched. |
| `L2` Integration (PG18) | `N/A` | `N/A` | No DB, migration, or runtime repo touched. |
| `L3` Contract / API | `N/A` | `N/A` | No FastAPI routes, DTOs, or OpenAPI touched. |
| `L4` Eval / Replay | `N/A` | `N/A` | No LLM pipeline or eval harness touched. |
| `Security` | `N/A` | `N/A` | No auth/RBAC/sandbox code touched (`INV-1` via `static`). |
| `L5` E2E (Playwright) | `N/A` | `N/A` | No UI routes or browser flows touched. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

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
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.62 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/mypy --strict apps/api apps/worker pa…` |
| `lint-tests` | `PASS` | 0 | 7.55 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.93 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python -m pytest tests/unit/test_i18n…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.93 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python -m pytest tests/unit/test_inte…` |
| `lint-imports` | `PASS` | 0 | 0.37 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/lint_spine.py --worksp…` |
| `rules-lint` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.45 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/lint_agent_governance.…` |
| `fixture-index` | `PASS` | 0 | 0.19 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/generate_test_fixture_…` |
| `openapi-check` | `PASS` | 0 | 11.14 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/export_openapi.py --ch…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/generate_vitest_openap…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `6,622,199` / `2,710,474` |
| Weighted Cost / Pro Share | `2,277,067.25` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `87.3%` / `4.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `36b8da97-eef5-40fc-be33-02a971da9356, 7339c696-2487-4004-a327-6b7de321fc4f, 8413c0aa-8589-414d-9209-37411c4ea784, cae08085-817a-4041-bc5f-4…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 48 | 4,058,172 | 89.7% | 51,709 | 989,164.60 | 43.4% |
| `gemini-4-hydrogen-tiered-high` | 21 | 1,307,956 | 84.8% | 45,198 | 490,871.20 | 21.6% |
| `gemini-4-neon-high` | 22 | 1,256,071 | 82.3% | 51,404 | 797,031.45 | 35.0% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 11 | 1,002,613 |
| `other_tool` | 9 | 735,044 |
| `read_docs` | 3 | 113,547 |
| `read_src` | 17 | 931,107 |
| `read_test` | 21 | 1,346,419 |
| `run_test_or_check` | 12 | 1,018,119 |
| `shell_explore` | 9 | 683,548 |
| `write_docs` | 2 | 187,191 |
| `write_src` | 3 | 258,675 |
| `write_test` | 4 | 345,936 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Mode (`T-D3` `review: quick`, `flash`-only):** Ran `edge-case-hunter` (`flash`) and `verification-gap` (`flash`) in parallel against `.agent_check/tmp/diff-8b51c1f68077.diff` + `.agent_check/tmp/diff-8b51c1f68077-signatures.md` (10 findings total: 6 edge-case, 4 verification-gap; `0` High, `10` Medium).
- **Accepted & Fixed (9 Medium):**
  - `_bmad/custom/rules.toml`, `_bmad/custom/bmad-build.toml`, `docs/agent-playbooks/GOVERNANCE-SSOT.md`: added `(if present)` for `diff-<short_sha>-signatures.md`, aligned `FIN-04` and `T-D3` `arch-orcia` trigger scope (`Tier-1`, `contract/schema/security/spine`, `risk == "high"`, semantics-changing `Consolidate/Delete`, epic closure audits), aligned `bmad-dev-worker` turn soft target (`<= 50` turns / `<= 220k` tokens or `<= 65` turns hard cap), added `fmt-fix` alongside `fmt-check` for `bmad-fixer-worker`, and updated `bmad-build.toml` `on_complete` `--conv` template to `--conv <plan_uuid>,<exec_a_uuid>,<exec_b_uuid>`.
  - `tests/unit/tooling/{test_bmad_cli_drift.py,test_bmad_tickets_layout.py,test_read_waste_governance_rules.py}`: strengthened assertions to eliminate vacuous substring matches (`Exec-A`/`Exec-B`, `<= 12 turns, <= 15 \`read_file\` calls`, `Q-08b` `> 200k` / `idle > 5 min` / `0.35M WtU`), and verified resolved `bmad-build`, `bmad-build-auto`, and `bmad-code-review` workflows via `_load_wf(...)`.
- **Deferred / Out of Scope (1 Medium):**
  - `_bmad/custom/bmad-build-auto.toml` `Q-08b` / 11-step `on_complete` sync: deferred as out of Story 2's frozen scope (`_bmad/custom/bmad-build-auto.toml` not in Story 2 `context` or tasks).
- **Post-Triage Verification:** `fmt-fix` PASS (3 Python files), `pytest` PASS (74 `L1a` tests across all 6 suites including `test_check_markdown_english.py`).
