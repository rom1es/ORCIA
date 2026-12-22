---
type: epic
title: "Agent Gates and FinOps Closure Hardening"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
sources:
  - scripts/agent_check_lib/gate_runner.py
  - scripts/agent_check_lib/gate_contracts.py
  - scripts/agent_check_lib/static_gates.py
  - scripts/agent_check_lib/close_story.py
  - scripts/agent_check_lib/close_story_helpers.py
  - scripts/agent_check_lib/token_kpi.py
  - scripts/preflight_story_scope.py
  - scripts/agent_token_report.py
  - scripts/agent_finops_audit.py
  - scripts/agent_check_lib/finops_audit_meta.py
  - scripts/agent_check_lib/finops_audit_render.py
  - scripts/lint_agent_governance.py
  - scripts/check_agent_rules.py
  - _bmad/custom/bmad-build-auto.toml
  - _bmad/custom/bmad-build.toml
  - _bmad/custom/rules.toml
  - AGENTS.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/strategy/strategie-agentique-hybride.md
  - .agents/skills/orcia-finops-audit/SKILL.md
  - .agents/skills/orcia-finops-audit/references/audit-prompt-templates.md
companions: []
after: []
refined: true
risk: medium
---

# Agent Gates and FinOps Closure Hardening

## Description

Recent FinOps and execution audits exposed four concrete gaps in ORCIA's deterministic gates, BMAD closure governance, and audit skill tooling: (1) `post-worker` and `post-fixer` deterministic gates skip TypeScript `typecheck` and fast UI Vitest audit guardrails, letting frontend regressions slip until late closure; (2) `_bmad/custom/bmad-build-auto.toml` lags behind `bmad-build.toml` on `Q-08` 2-session split (`FIN-01`) and `Q-08b` Git isolation, the proactive pre-`close-story` rotation trigger (`150k-180k`) fires too late, and Step 9 lacks explicit unchained `run_command` sub-steps banning `&&`; (3) `close_story.py` does not fail closed on missing or placeholder `plan_conv_id` frontmatter, leaving a `21.2%` TLR §3.4 attribution gap when orchestrator or multi-session execution UUIDs are omitted; and (4) `orcia-finops-audit` epic audits take `10` turns / `236k` WtU due to manual project lookup, deferred template reads, and ad-hoc `sqlite3`/`--help`/`grep` discovery.

## Outcome

Every frontend or cross-package TS change is verified by `ts-typecheck:<pkg>` (including transitive `@orcia/web` consumer checks) and fast `*-audit.test.ts(x)` Vitest guardrails at `post-worker` and `post-fixer` without duplicating `pre-merge`. Both interactive and unattended BMAD workflows enforce the `Q-08` 2-session split, `Q-08b` post-close Git isolation, proactive `> 100k` token (or `> 45` turns) pre-`close-story` rotation, and unchained Step 9 Git commands. `close-story` enforces non-placeholder `plan_conv_id` validation whenever a transcripts directory is active and merges optional `exec_conv_ids` frontmatter end to end with shared helpers keeping every module `<= 400` lines. `orcia-finops-audit` resolves the active Git worktree directly via `--current-worktree` (and lists projects via `--list-projects`) with Turn-1 batched template reads and strict tool/output caps, bringing epic audits down to `<= 3` turns / `38k–55k` WtU.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Early TS & UI Regression Detection (`post-worker` and `post-fixer`) | `gate_runner.py` skips TS `typecheck` and UI Vitest audit files until `close-story` | `ts-typecheck:<pkg>` runs for touched TS packages in `post-worker` and `post-fixer` | Transitive `@orcia/web` typecheck and shell-free `*-audit.test.ts(x)` Vitest guardrails also pass at `post-worker` and `post-fixer` | Zero `pre-merge` duplication and zero fast-verdict cache regression | `test_deterministic_gate_runner.py` and `test_budget_receipts_and_fast_verdict_reuse.py` (`L1a`) | `1` |
| OKR-2 | Rotation Discipline & Unchained Step 9 Hygiene | `bmad-build-auto.toml` lacks `FIN-01` and `Q-08b`; rotation triggers at `150k-180k`; Step 9 is narrative prose | `bmad-build-auto.toml` aligned without forbidden duplicate tokens; Step 9 split into explicit separate commands banning `&&` | Proactive pre-`close-story` rotation lowered to `> 100k` tokens or `> 45` turns across `AGENTS.md`, TOMLs, SSOT, and strategy doc | `AGENTS.md <= 4096 B`; `> 150k` async timeout guard preserved; `lint_agent_governance.py` and `check_agent_rules.py` exit `0` | `lint_agent_governance.py`, `check_agent_rules.py`, and governance unit tests (`L1a`) | `2` |
| OKR-3 | End-to-End TLR §3.4 Cost Attribution Completeness | `21.2%` attribution gap; `close_story.py` accepts missing/placeholder `plan_conv_id` | `validate_close_story_preconditions()` fails closed on missing/placeholder `plan_conv_id` when transcripts dir is active | Optional `exec_conv_ids` frontmatter supported in `close_story.py` and `token_kpi.py`; shared validation avoids duplication | `_bmad/custom/rules.toml` and `GOVERNANCE-SSOT.md` mandate `plan_conv_id` and document `exec_conv_ids` without touching virgin `.agents/skills/` templates | `test_close_story.py`, `test_agent_token_report.py`, and `test_preflight_and_governance_lint.py` (`L1a`) | `3` |
| OKR-4 | `orcia-finops-audit` Self-FinOps Efficiency | `10` turns / `236k` WtU per epic audit | `--current-worktree` and `--list-projects` resolve projects without `sqlite3`/`--help`/`grep` | Turn-1 batched template read, strict tool bans, `<= 2,500` output tokens, and `fast` / Low-Medium effort guidance | `<= 3` turns / `38k–55k` WtU; exact-basename collision protection and active-conv exclusion verified | `test_agent_finops_audit.py`, `test_preflight_and_governance_lint.py`, and CLI smoke run (`L1a`) | `4` |

## Invariants

- **INV-1 — File Size Cap (`<= 400 L`) and Acyclic `agent_check_lib` DAG:** Every modified Python module (`gate_runner.py`, `close_story.py`, `preflight_story_scope.py`, `agent_finops_audit.py`, `finops_audit_meta.py`, `finops_audit_render.py`) shall stay strictly `<= 400` lines by placing pure helpers in `gate_contracts.py`, `token_kpi.py`, `close_story_helpers.py`, `finops_audit_meta.py`, and `finops_audit_render.py` with zero import cycles.
- **INV-2 — Zero `pre-merge` Duplication or Fast-Verdict Regression:** New `post-worker` and `post-fixer` TS/UI checks shall never run inside `pre-merge` or alter `pre-merge-fast` verdict reuse contracts.
- **INV-3 — `AGENTS.md <= 4096 B` and Zero BMAD TOML Drift or Duplication:** Always-on rule budgets stay within `4096 B`, deduplication rules across `rules.toml`, `bmad-build.toml`, and `bmad-build-auto.toml` remain intact, and `lint_agent_governance.py` and `check_agent_rules.py` exit `0`.
- **INV-4 — Virgin Upstream BMAD Skill Preservation:** Do not modify virgin upstream BMAD v7 skills (`bmad-*`, `bmod-*`) under `.agents/skills/`; express all plan-frontmatter mandates and workflow overrides inside `_bmad/custom/` and SSOT documentation. ORCIA-owned custom skills such as `.agents/skills/orcia-finops-audit/` may be edited directly.
- **INV-5 — AD-17 Quality Gates (`L1a` Matrix & `diff-cover >= 80%`):** Every story extends existing canonical `tests/unit/tooling/` suites and passes `scripts/agent_check.py static` with `diff-cover >= 80%`.

## Requirements

- **REQ-01 (OKR-1) — Post-Worker/Fixer TS Typecheck Wiring (`Fix 1`):** `scripts/agent_check_lib/gate_runner.py` (`_build_gate_plan_impl`) shall reuse `resolve_ts_packages` from `scripts/agent_check_lib/static_gates.py` to schedule `pnpm --filter <pkg> typecheck` for touched TS packages exclusively on `post-worker` and `post-fixer` profiles.
- **REQ-02 (OKR-1) — Transitive `@orcia/web` Consumer Expansion (`Fix 1`):** Whenever `@orcia/ui` or `@orcia/api-client` is selected for `post-worker` or `post-fixer` typecheck and `apps/web/package.json` exists, gate planning shall also include `@orcia/web` so cross-package type breakages fail fast before closure.
- **REQ-03 (OKR-1) — Shell-Free Fast UI Vitest Guardrails (`Fix 1`):** Whenever code, style, or config files under `packages/ui/` or `apps/web/` are touched in `post-worker` or `post-fixer`, gate planning shall discover sorted `*-audit.test.ts` and `*-audit.test.tsx` files in `apps/web/src/__tests__` (via pure helper in `gate_contracts.py`, no shell globs) and execute them via `vitest run` with `DEBUG_PRINT_LIMIT=1000`.
- **REQ-04 (OKR-2) — Align `bmad-build-auto.toml` with `FIN-01` and `Q-08b` (`Fix 2`):** Propagate the `Q-08` 2-session split (`FIN-01`), `Q-08b` post-close Git isolation (`> 200k`, `idle > 5 min`, `0.35M WtU`), `<plan_uuid>,<exec_a_uuid>,<exec_b_uuid>` `--conv` template, and `NotificationTimeoutSeconds >= 600s` (> `150k`) guard into `_bmad/custom/bmad-build-auto.toml` without adding forbidden duplicate tokens (`Approve and stop`, `Tiered Reviewer Model Routing`, `R-READ-05`).
- **REQ-05 (OKR-2) — Lower Proactive Pre-`close-story` Rotation to `> 100k` (`Fix 2`):** Lower the proactive pre-`close-story` / Exec-B rotation trigger from `150k-180k` to `> 100k` tokens or `> 45` turns (handing off only `{plan_file}` and `.agent_check/gate_verdict.json`) across `bmad-build-auto.toml`, `bmad-build.toml`, `rules.toml`, `AGENTS.md` (staying `<= 4096 B`), `GOVERNANCE-SSOT.md`, and `strategie-agentique-hybride.md`, while preserving `> 150k` for `NotificationTimeoutSeconds >= 600s` and `220k` / `65` turns as the hard ceiling.
- **REQ-06 (OKR-2) — Unchained Explicit Step 9 `run_command` Sub-Steps (`Fix 2`):** Rewrite Step 9 in both `bmad-build.toml` and `bmad-build-auto.toml` (and mirror in `strategie-agentique-hybride.md`) as four separate numbered `run_command` calls (`git add`, `git diff --cached --quiet`, conditional `git commit`, `git status --porcelain`) with an explicit ban on `&&` chaining (`R-CORE-12`) and `git push`.
- **REQ-07 (OKR-3) — Shared Frontmatter Conv Validation Helpers (`Fix 3`):** Extract canonical `PLACEHOLDER_CONV_IDS`, `validate_plan_conv_ids`, and `exec_conv_ids` extraction helpers into `scripts/agent_check_lib/token_kpi.py` (with merging helpers in `close_story_helpers.py`) and reuse them from both `scripts/preflight_story_scope.py` and `scripts/agent_check_lib/close_story.py` to keep all three files strictly `<= 400` lines.
- **REQ-08 (OKR-3) — Fail-Closed `plan_conv_id` and Optional `exec_conv_ids` in `close-story` (`Fix 3`):** Extend `validate_close_story_preconditions()` with `require_plan_conv_id=False` (passed `True` by `run_close_story()` when the transcripts directory exists on disk) to reject missing or placeholder `plan_conv_id` (and placeholder `exec_conv_ids` entries), while merging deduplicated `plan_conv_id`, optional frontmatter `exec_conv_ids`, and CLI/env execution conv IDs into `agent_token_report.py` `--conv` flags (keeping execution conv ID mandatory when transcripts exist).
- **REQ-09 (OKR-3) — Upgrade-Safe BMAD Plan-Writing Instructions (`Fix 3`):** Strengthen `_bmad/custom/rules.toml` and `docs/agent-playbooks/GOVERNANCE-SSOT.md` to mandate `plan_conv_id: "<uuid>"` and document optional `exec_conv_ids: ["<exec_a_uuid>", "<exec_b_uuid>"]` in every `*-plan.md` frontmatter without editing virgin upstream BMAD templates.
- **REQ-10 (OKR-4) — Exact Worktree Resolution and Active-Conv Exclusion (`Fix 4`):** Add `--current-worktree` and `--list-projects` to `scripts/agent_finops_audit.py`, backed by exact-path / exact-basename URI matching (`resolve_project_by_worktree` + `list_projects`) in `scripts/agent_check_lib/finops_audit_meta.py` (never loose substring matching that lets `ORCIA` collide with `ORCIA-source-code-rag`), excluding active `ANTIGRAVITY_CONVERSATION_ID` (and its subagents) before the `--max-project-convs` guard and transcript discovery.
- **REQ-11 (OKR-4) — Turn-1 Batched Template Read and Strict Tool Bans (`Fix 4`):** Harden `.agents/skills/orcia-finops-audit/SKILL.md` (and sync `references/audit-prompt-templates.md` template C to `--current-worktree`) to mandate Turn-1 parallel read of `references/audit-report-template.md`, explicitly forbid `agent_finops_audit.py --help`, raw `grep`/`rg` (`R-CORE-12`), and ad-hoc `sqlite3` queries against `conversation_summaries.db`, enforce `<= 2,500` output tokens (preserving all tokens checked by `test_preflight_and_governance_lint.py`), and recommend `fast` (`quick`) or `standard` Low-Medium effort.
- **REQ-12 (OKR-4) — `L1a` Unit Coverage and No-Hardcoded-Home-Path Invariant (`Fix 4`):** Extend `tests/unit/tooling/test_agent_finops_audit.py` and `tests/unit/tooling/test_preflight_and_governance_lint.py` to test `--current-worktree`, `--list-projects`, exact-basename collision protection (`ORCIA` vs `ORCIA-source-code-rag`), active `ANTIGRAVITY_CONVERSATION_ID` exclusion, mutual-exclusivity errors, and zero home-directory literal paths across the exact `7` files asserted by `test_no_hardcoded_home_paths_in_new_files`.

## Story Coverage Matrix

| Story | Priority | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- | --- |
| **S1** | P0 | Wire TS Typecheck and Fast UI Audits into `post-worker` and `post-fixer` Gates | `REQ-01, REQ-02, REQ-03` | `INV-1, INV-2, INV-5` | `OKR-1` |
| **S2** | P1 | Align `bmad-build-auto.toml`, Lower Rotation to `100k`, and Ban `&&` in Step 9 | `REQ-04, REQ-05, REQ-06` | `INV-3, INV-4, INV-5` | `OKR-2` |
| **S3** | P2 | Enforce `plan_conv_id` in `close_story.py` and Attribute Orchestrator Cost | `REQ-07, REQ-08, REQ-09` | `INV-1, INV-4, INV-5` | `OKR-3` |
| **S4** | Skill / P2 | Harden `orcia-finops-audit` CLI and Skill Self-FinOps | `REQ-10, REQ-11, REQ-12` | `INV-1, INV-5` | `OKR-4` |

## Done when

- Story 1 wires `ts-typecheck:<pkg>` (with transitive `@orcia/web` consumer expansion) and shell-free `ui-vitest-audits` exclusively into `post-worker` and `post-fixer`, keeping `gate_runner.py <= 400 L` and `pre-merge` fast-verdict reuse unchanged, passing tooling tests and `agent_check.py static`.
- Story 2 aligns `bmad-build-auto.toml`, `bmad-build.toml`, `rules.toml`, `AGENTS.md` (`<= 4096 B`), `GOVERNANCE-SSOT.md`, and `strategie-agentique-hybride.md` on `FIN-01`, `Q-08b`, `> 100k` proactive rotation, preserved `> 150k` async timeout guard, and explicit unchained Step 9 sub-steps, passing `lint_agent_governance.py`, `check_agent_rules.py`, and governance tests.
- Story 3 centralizes `plan_conv_id` / `exec_conv_ids` helpers in `token_kpi.py`, enforces fail-closed `plan_conv_id` in `close_story.py` when transcripts exist, updates `_bmad/custom/rules.toml` and `GOVERNANCE-SSOT.md` without modifying virgin upstream BMAD templates, and passes `test_close_story.py`, `test_agent_token_report.py`, `test_preflight_and_governance_lint.py`, and `agent_check.py static`.
- Story 4 adds `--current-worktree` and `--list-projects` to `scripts/agent_finops_audit.py` with exact-basename URI matching and active-conv exclusion, hardens ORCIA-owned `.agents/skills/orcia-finops-audit/` for `<= 3`-turn / `38k–55k` WtU audits, and passes `test_agent_finops_audit.py`, `test_preflight_and_governance_lint.py`, `agent_check.py static`, and CLI markdown smoke verification.

## Boundaries

- Non-goal: Never implement or commit production code changes during epic inception.
- Non-goal: Never edit virgin upstream BMAD templates (`bmad-*`, `bmod-*`) under `.agents/skills/` (ORCIA-owned `.agents/skills/orcia-finops-audit/` is explicitly in scope for Story 4).
- Non-goal: Never add TS `typecheck` or UI audit Vitest runs to `pre-merge` where `close_story.py` and `full` already cover them.
- Non-goal: Never pass raw shell globs to `subprocess` or exceed `400` lines in any modified Python module or `4096 B` in `AGENTS.md`.
- Non-goal: Never bypass `--max-project-convs` implicitly for shared workspaces in `--current-worktree`.

## References

- gate-runner — `scripts/agent_check_lib/gate_runner.py`, `_build_gate_plan_impl`
- gate-contracts — `scripts/agent_check_lib/gate_contracts.py`, pure gate spec contracts
- static-gates — `scripts/agent_check_lib/static_gates.py`, `resolve_ts_packages`
- close-story — `scripts/agent_check_lib/close_story.py`, `validate_close_story_preconditions` & `run_close_story`
- token-kpi — `scripts/agent_check_lib/token_kpi.py`, `normalize_conv_ids` & `resolve_report_conv_ids`
- preflight — `scripts/preflight_story_scope.py`, `_validate_plan_schema`
- finops-audit — `scripts/agent_finops_audit.py`, `scripts/agent_check_lib/finops_audit_meta.py`, `scripts/agent_check_lib/finops_audit_render.py`, `.agents/skills/orcia-finops-audit/SKILL.md`
- governance — `docs/agent-playbooks/GOVERNANCE-SSOT.md` & `docs/strategy/strategie-agentique-hybride.md`

## Notes

- Decision (2026-12-22): Deep-impact inspection confirmed tight line-count headroom on `gate_runner.py` (`367` L), `close_story.py` (`398` L), and `preflight_story_scope.py` (`397` L), plus only `210 B` headroom on `AGENTS.md` (`3886 / 4096 B`). Stories 1–4 are sequenced `1 -> 2 -> 3 -> 4` to avoid concurrent edits to shared governance/test files (`_bmad/custom/rules.toml`, `docs/agent-playbooks/GOVERNANCE-SSOT.md`, `tests/unit/tooling/test_preflight_and_governance_lint.py`).
- Decision (2026-12-22): Existing unit test `test_lot2_rotation_async_tlr_guardrails_and_finops_audit_skill` couples `AGENTS.md` to the `150k` / `180k` rotation wording and asserts 9 required tokens in both `SKILL.md` and `references/audit-prompt-templates.md`; `test_close_story_fails_fast_without_exec_conv_when_transcripts_dir_exists` asserts missing-exec-conv error when `plan_conv_id=None`; `test_no_hardcoded_home_paths_in_new_files` asserts exact count `7` and zero home-directory literals.
- Decision (2026-12-22): `resolve_project_by_name` uses loose substring matching (`query in ws_uri.lower()`), which collides `ORCIA` with `ORCIA-source-code-rag`; Story 4 adds exact-path then exact-basename URI matching in `resolve_project_by_worktree`.
