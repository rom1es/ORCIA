---
date: 2026-12-06
story: "2"
domain: "feature"
summary: "Add ORCIA Precedence overriding step-04-review.md L87 and step-03-implement.md L31 to mandate stateless bmad-fixer-worker dispatch, align edge-case-hunter JSON output contract, constrain arch-orcia a…"
status: built
route: dispatch
baseline_commit: "d7c68e40905fd6003ab3659ab5abf096c5f1a2e2" # pragma: allowlist secret
review_loop_iteration: 0
---

# 2 — ORC-02: BMAD v7 stateless-fixer precedence, reviewer guardrails, R-READ-01 diff carve-out, and worker hygiene

- **Date**: 2026-12-06
- **Story / Sprint Key**: `2`
- **Capability(ies)**: `REQ-05`, `REQ-06`, `REQ-07`, `REQ-08`
- **Author / Context**: Add ORCIA Precedence overriding step-04-review.md L87 and step-03-implement.md L31 to mandate stateless bmad-fixer-worker dispatch, align edge-case-hunter JSON output contract, constrain arch-orcia and flash reviewers (passing 1-line post-worker gate verdict, reusing plan Code Map), carve out 400-600 L diff chunks in AGENTS.md R-READ-01 within 4096 B, and tighten worker test-scope/formatting/line-cap rules. | Risk: Standard (`medium`)
- **Associated Commits**: `56077caa`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-05, REQ-06, REQ-07, REQ-08, INV-1, INV-2, INV-3, INV-6, OKR-1..5

**Problem:** `OPT-06` hit a 303k cache miss from dev-worker re-engagement (`step-04-review.md` L87), Markdown-vs-JSON conflict on `edge-case-hunter`, 274k `arch-orcia` peak from 150 L diff slicing + static/governance drift, and worker cache eviction + `edit_file` churn.

**Approach:** Single 6-file lot adding stateless-fixer precedence, strict JSON on `edge-case-hunter`, diff-scoped reviewer guardrails (1-line `post-worker` verdict + `Code Map` reuse), `AGENTS.md` `[R-READ-01]` `.diff` carve-out (`<= 4,096 B`), worker hygiene, and unit tests.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Targets**: `6` | **Query tokens**: `bmad, governance, override`
- **Scope Ceiling**: `6/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `AGENTS.md` (`29` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/bmad-code-review.toml` (`68` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/rules.toml` (`126` L, compact): *(no top-level exported symbols)*
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`55` L, compact): *(no top-level exported symbols)*
- `tests/unit/tooling/test_preflight_and_governance_lint.py` (`275` L, bounded-read required (>200 L)): def `_make_files` (L17-L21), def `_seed_clean_governance_repo` (L24-L53), def `test_preflight_rejects_missing_brace_paths_and_tolerates_new_and_globs` (L56-L92), def `test_preflight_scope_ceiling_override_and_impact_json_merge` (L95-L179), def `test_governance_lint_passes_real_repo_and_flags_drift_fixtures` (L182-L219), def `test_governance_lint_validates_bmad_v7_custom_tomls` (L222-L255), def `test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml` (L266-L275)
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` (`342` L, bounded-read required (>200 L)): def `_git` (L26-L33), def `_seed_stage_diff_repo` (L36-L96), def `test_stage_diff_writes_under_agent_check_tmp_and_applies_guardrails_excludes` (L99-L141), def `test_stage_diff_custom_out_empty_untracked_and_invalid_base_fail_closed` (L144-L160), def `test_stage_diff_excludes_planning_artifacts_and_dot_paths_with_opt_out` (L163-L250), def `_load_config_utils` (L254-L259), def `_resolve_skill` (L262-L271), def `test_bmad_custom_overrides_pass_schema_check` (L278-L282), def `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults` (L286-L303), def `test_rules_toml_deduplication_and_non_code_skill_scoping` (L306-L342)

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` [canonical; parametrize: `test_bmad_custom_overrides_pass_schema_check`:L278, `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults`:L286] *(via touched_test:tests/unit/tooling/test_stage_diff_and_bmad_overrides.py)*
- `tests/unit/tooling/test_preflight_and_governance_lint.py` [canonical; parametrize: `test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml`:L266] *(via touched_test:tests/unit/tooling/test_preflight_and_governance_lint.py)*
##### Contract & Evals
- `tests/evals/test_story_6_3_cognitive_governance_evals.py` [legacy-story-file; parametrize: `test_eval_rubber_stamping_fatigue_golden_dataset`:L52, `test_eval_architecture_drift_waiver_differentiation`:L105] *(via query-match)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_26_4b_pg18_persistence_governance_feedback_folders.py` [legacy-story-file; standalone-container] *(via query-match)*
- `tests/integration/api/test_story_30_5_agent_governance_and_lifecycle_pg18.py` [legacy-story-file; shared-topology] *(via query-match)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts` *(query-match)*
- `packages/ui/src/__tests__/agents-and-skills-studio-and-governance.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/assistant-workspace-governance.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/workspace-governance-and-packs.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
- *(no capability rows matched query tokens)*

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `tests/unit/fakes/in_memory_assistant_governance.py` | In-memory fake for `AssistantGovernanceStorePort` for unit tests (`tests/unit/fakes/`). | `InMemoryAssistantGovernanceStore` |

**Always:** `INV-1` (`GOVERNANCE-SSOT.md` `§5` `W_plan > 3k` intact; `AGENTS.md <= 4,096 B`; always-on `<= 20,480 B`; `lint_agent_governance.py` `0` drift); `INV-2` (`edge-case-hunter` blind until Step 5, raw JSON array, zero plan injection); `INV-3` (zero 4th manifest — reuse `{plan_file}` `## Code Map`, `.agent_check/scout_pack.md`, 1-line `post-worker` `gate_verdict.json` verdict); `INV-6` (`6 <= 12` files); `R-CORE-11` (`<= 400 L`).

**Never:** Edit `.agents/skills/bmad-build/*`; weaken `W_plan > 3k`; duplicate `"Approve and stop"` into `rules.toml` (`len(q08_hits) == 1` in `bmad-build.toml`); match non-code skills; touch `core.active_initiative`.

### 1.3 Acceptance Criteria
- REQ-05: WHEN Step 4 emits `patch` findings, resolved `bmad-build*` facts mandate stateless `bmad-fixer-worker` (`flash`), superseding `step-04-review.md` L87 & `step-03-implement.md` L31 while keeping `W_plan > 3k` in `§5`.
- REQ-06: WHEN `edge-case-hunter` runs in `bmad-build*`/`bmad-code-review`, it mandates raw JSON array output (zero Markdown), `{claims_file}` unread until Step 5, and zero plan/Code-Map injection.
- REQ-07: WHEN reviewers run, they forbid `agent_check.py static`/`pytest`/`ruff`/`mypy`, unmodified governance audits, and diff-visible re-reads; non-blind lenses reuse `## Code Map` + 1-line `post-worker` verdict; `AGENTS.md` allows `400-600` L `.diff` reads (`<= 4,096 B`).
- REQ-08: WHEN `bmad-dev-worker` runs `implementation_handoff`, it restricts tests to `agent_check.py impact`/targeted files, mandates 1 `ruff format` pass/batch or hunk re-read, enforces `<= 400 L` upfront extraction, and forbids `&&`.

- **Ticket `verify`**: .venv/bin/python scripts/lint_agent_governance.py, .venv/bin/python scripts/check_agent_rules.py, and .venv/bin/pytest tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_preflight_and_governance_lint.py --no-cov -q exit 0.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Case | Input | Expected Output | On Violation |
|---|---|---|---|---|
| REQ-05 | Step 4 `patch` | `bmad-build*` facts | Supersedes `step-04-review.md` L87 & `step-03-implement.md` L31; fresh stateless `bmad-fixer-worker` (`flash`, 1 attempt, findings+paths+lines) | Unit test fails |
| REQ-06 | `edge-case-hunter` | `rules.toml` & `bmad-code-review.toml` | Raw JSON array per `.agents/skills/bmad-build/review-prompts/edge-case-hunter.md`; no Markdown; `{claims_file}` unread until Step 5; no plan ref | Unit test fails |
| REQ-07 | Reviewers & `.diff` | `arch-orcia`/`flash` lenses + `AGENTS.md` | No `agent_check.py static`/`pytest`/`ruff`/`mypy`, unmodified governance audits, or diff-visible re-reads; 1-line verdict + `Code Map` (non-blind); `400-600` L `.diff` reads | Governance lint / test fails |
| REQ-08 | Worker hygiene | `implementation_handoff` | `agent_check.py impact --files ...`/targeted tests (no full `tests/integration/ -n 4`), 1 `ruff format` pass/batch or hunk re-read, `<= 400 L` upfront extraction (no `<= 350 L` golfing), zero `&&` | Unit test fails |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `_bmad/custom/rules.toml` -- Add `ORCIA Precedence — Stateless Fixer Only` to `persistent_facts`; pass 1-line `post-worker` `gate_verdict.json` verdict in Gate Hook (L68); tighten `implementation_handoff` (L70-78); align `quick`/`arch-orcia`/`edge-case-hunter`/`verification-gap` -- `REQ-05..08`.
- [x] `_bmad/custom/bmad-code-review.toml` -- Sync `quick`/`arch-orcia`/`edge-case-hunter` (raw JSON, blind)/`verification-gap` guardrails (L11-53) -- `REQ-06..07`.
- [x] `docs/agent-playbooks/GOVERNANCE-SSOT.md` -- Add concise cross-refs in `§3` (1-line `post-worker` verdict; no static/test runs in reviewers) & `§4` (stateless `bmad-fixer-worker` only; never re-engage `bmad-dev-worker`); preserve `§5` -- `REQ-05,07`, `INV-1,3`.
- [x] `AGENTS.md` -- Add `400-600` L `.agent_check/tmp/*.diff` carve-out to `[R-READ-01]` (L20) within `<= 4,096 B` -- `REQ-07`, `INV-1`.
- [x] `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` -- Parametrized assertions (`<= 400 L`) for REQ-05..08 & INV-2..3.
- [x] `tests/unit/tooling/test_preflight_and_governance_lint.py` -- Assert `AGENTS.md` carve-out `<= 4,096 B`, `check_agent_rules.py` `<= 20,480 B`, and `GOVERNANCE-SSOT.md` `§3`/`§4`/`§5` (`W_plan > 3k`).

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/tooling/{test_stage_diff_and_bmad_overrides,test_preflight_and_governance_lint}.py` | Precedence, JSON contract, guardrails, byte budget |
| **L1b — TS/Vitest** | N/A | — | Governance/prompt docs only |
| **L2 — PG18/Redis/S3** | N/A | — | No DB/Redis/S3 code |
| **L3 — Contract** | N/A | — | No API/connector schema change |
| **L4 — Evals ($0)** | N/A | — | Deterministic governance lint + telemetry |
| **Security/Red-Team** | N/A | — | No runtime auth/RBAC/SSRF change |
| **L5 — Playwright E2E** | N/A | — | No UI/E2E change |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `AGENTS.md` | Modified | `+1 / -1` |
| `_bmad/custom/bmad-code-review.toml` | Modified | `+8 / -7` |
| `_bmad/custom/rules.toml` | Modified | `+10 / -8` |
| `docs/agent-playbooks/GOVERNANCE-SSOT.md` | Modified | `+2 / -0` |
| `docs/implementation-artifacts/bmad/epic-agent-orchestration-optimization/tickets/story-orc-02-bmad-precedence-reviewer-guardrails-and-worker-hygiene-plan.md` | Created | `+119 / -0` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py` | Modified | `+41 / -0` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` | Modified | `+55 / -0` |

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
.../tooling/test_preflight_and_governance_lint.py  | 41 ++++++++++++++++
 .../tooling/test_stage_diff_and_bmad_overrides.py  | 55 ++++++++++++++++++++++
 2 files changed, 96 insertions(+)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.05 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/ruf…` |
| `ruff-format` | `PASS` | 0 | 0.06 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/ruf…` |
| `mypy` | `PASS` | 0 | 4.49 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/myp…` |
| `lint-tests` | `PASS` | 0 | 16.68 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/pyt…` |
| `english-dev-audit` | `PASS` | 0 | 17.90 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/pyt…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.66 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/pyt…` |
| `lint-imports` | `PASS` | 0 | 0.71 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/lin…` |
| `lint-spine` | `PASS` | 0 | 0.11 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/pyt…` |
| `rules-lint` | `PASS` | 0 | 0.17 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/pyt…` |
| `governance-lint` | `PASS` | 0 | 3.51 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/pyt…` |
| `fixture-index` | `PASS` | 0 | 0.24 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/pyt…` |
| `openapi-check` | `PASS` | 0 | 19.34 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/pyt…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.19 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-02-bmad-precedence-reviewer-worker-hygiene/.venv/bin/pyt…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `12,464,112` / `3,368,301` |
| Weighted Cost / Pro Share | `3,046,955.55` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `90.8%` / `7.1%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `009b67f0-7c57-400f-a85b-19cbcd9c2536, 125152fa-d3be-4367-a801-1b00cf55dd8e, 520e9955-3ba4-44c4-90f3-60ad51657695, a7d0be00-f2a8-4b77-8186-3…` |
| Always-On Rule Bytes | `AGENTS.md=3843 B`, `always-on=3854 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 62 | 8,079,145 | 95.3% | 29,288 | 1,266,020.70 | 41.5% |
| `gemini-4-hydrogen-tiered-high` | 57 | 2,817,946 | 83.8% | 75,718 | 996,212.30 | 32.7% |
| `gemini-4-hydrogen-tiered-xhigh` | 4 | 123,377 | 60.6% | 14,066 | 112,335.40 | 3.7% |
| `gemini-4-neon-high` | 15 | 1,443,644 | 82.2% | 18,015 | 672,387.15 | 22.1% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 27 | 2,814,209 |
| `other_tool` | 15 | 1,455,207 |
| `poll_task` | 1 | 156,531 |
| `read_docs` | 8 | 478,835 |
| `read_src` | 26 | 1,822,484 |
| `read_test` | 13 | 806,807 |
| `run_test_or_check` | 25 | 2,395,279 |
| `shell_explore` | 16 | 2,136,453 |
| `write_docs` | 2 | 163,645 |
| `write_src` | 1 | 68,447 |
| `write_test` | 4 | 166,215 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
### 2026-12-07 — Thorough Review Pass (`arch-orcia`, `verification-gap`, `edge-case-hunter`)
- verdicts: 6 findings (`arch-orcia`: 1, `verification-gap`: 0, `edge-case-hunter`: 5) — medium 3, low 2, false 0 (partial false on `step-oneshot` inside finding 5)
- findings:
  - `[low]` `[patch]` `tests/unit/tooling/test_preflight_and_governance_lint.py:187` (`arch-orcia`) — `ssot.split("## 4.")` checked `§1–§3` combined instead of strictly `§3`; patched via stateless `ORC-02 Review Fixer` to split on `"## 3."` before `"## 4."`.
  - `[medium]` `[patch]` `_bmad/custom/bmad-code-review.toml:58-69` (`edge-case-hunter` #1, grouped with #5) — `intent-alignment` omitted the 3 reviewer prohibitions (`agent_check.py static`/`pytest`/`ruff`/`mypy`, unmodified governance audits, diff-visible re-reads); patched via stateless `ORC-02 Review Fixer` + `ORC-02 Ruff Fixer` (`SIM905`) and asserted in `test_stage_diff_and_bmad_overrides.py` (`397 L`).
  - `[medium]` `[patch]` `_bmad/custom/bmad-code-review.toml:58-69` (`edge-case-hunter` #5, `kind: claim`, grouped with #1) — REQ-07 claim contradicted by `intent-alignment` omitting the 3 prohibitions; resolved in the same patch above.
  - `[low]` `[patch]` `_bmad/custom/rules.toml:76-126` (`edge-case-hunter` #2) — `gate_verdict.json` lacked `(if present)` / `post-fixer` fallback for `oneshot` or post-fixer passes; patched via stateless `ORC-02 Review Fixer` to mark `(if present; latest post-worker or post-fixer verdict)`.
  - `[medium]` `[patch]` `_bmad/custom/bmad-code-review.toml:17,33,53` (`edge-case-hunter` #3) — `no-plan` mode leaves `{plan_file}`/`{ticket_file}` empty; patched via stateless `ORC-02 Review Fixer` to mark `{ticket_file}` and `{plan_file}` as `(if present)`.
  - `[low]` `[patch]` `_bmad/custom/rules.toml:68` (`edge-case-hunter` #4) — `bmad-build-auto` L115/L117/L40 & `route=full` direct-patch fallbacks patched via stateless `ORC-02 Review Fixer`; `step-oneshot` direct patching is `false` (no dev worker in `oneshot` mode).
- Post-fixer verification: `gate --profile post-fixer` (`6/6` checks PASS after `ORC-02 Ruff Fixer`), `lint_agent_governance.py` (`AGENTS.md=3843 B`, `0` drift), `check_agent_rules.py` (`always-on=3854 B`), `pytest` (`24 passed`), `test_stage_diff_and_bmad_overrides.py` (`397 L <= 400 L`).
