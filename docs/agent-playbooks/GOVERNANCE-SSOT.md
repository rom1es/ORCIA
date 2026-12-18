# ORCIA Agent Governance — Single Source of Truth (SSOT)

Canonical parameter authority for AD-17 quality targets, model routing, review cadence, retry tracking, and session lifecycle. Secondary playbooks, agent definitions, and `_bmad/custom/*.toml` cross-reference this file rather than duplicating thresholds.

## 1. AD-17 Quality & Verification Targets

| Metric / Guard | Canonical Target | Hard Rules |
| :--- | :--- | :--- |
| Executable `diff-cover` | `>= 80%` | Never combine `pytest --cov` with `testcontainers`; use `coverage run --parallel-mode` + `combine` + `xml` + `diff-cover --fail-under=80`, then remove `.coverage*` / `coverage.xml`. |
| Tier-1 Branch Coverage | `>= 80%` | Required on Auth/IAM, LLM safety, destructive ops, and core pack closure/export (all `4` Tier-1 domains hard-blocked at `>= 80%`; `TIER1_MODULE_RATCHET_FLOORS == {}` with `0` remaining ratchets in `scripts/agent_check_lib/tier1_risk.py`). |
| Mutation Score (`mutmut`) | `>= 75%` Tier-1; `0` new survivors on Tier-1/Security/semantics-changing `Consolidate/Delete` | Run via `.venv/bin/python scripts/run_mutmut_gate.py --package <apps/api\|packages/orcia-core> --min-score 75` or orchestrator-only batch runner `.venv/bin/python scripts/run_mutmut_gate.py --batch <manifest.json> --story-id <story_id>` (fail-closed on `suspicious > 0` or `killed + survived == 0`; **never** run `run_mutmut_gate.py` inside `bmad-dev-worker` or `bmad-fixer-worker`); Nightly/weekly CI + mandatory local TLR proof on Tier-1/Security/semantics-changing `Consolidate/Delete` & critical Tier-1 changes (non-critical parametrization preserving 100% of assertions is Tech Lead delegated per `docs/testing-strategy.md` §5.1; not blocking per-PR). |
| `L1a` Unit Budget & Mocks | `< 100 ms` target (`<= 1.0 s` local cap); `<= 5` mocks (`> 10` forbidden) | Socket/DB-hermetic; strict `<= 1.0 s` locally and suite wall-time + relaxed per-test cap in CI PR; zero per-test `create_app()` / `app.openapi()` (`seeded_test_app` / `shared_readonly_fastapi_app`). |
| `L2` Integration Topology | Mandatory `SharedIntegrationTopology` | Dedicated standalone containers only when crash/kill/restart is approved in `*-plan.md` (`### AD-17 Test Delta`). |
| Anti-Padding & Matrix Reuse | `0` violations (`scripts/lint_tests.py`) | Extend canonical domain matrices first; Single Canonical Layer per invariant at a given assertion layer (zero same-layer `unit/` vs `security/` mirrors; distinct cross-boundary verification across `L1a` / `L2` / `Security` permitted); zero `*_cov.py`, no-assertion, mock-only, or declarative-code tests. |

## 2. Model Routing & Turn Ceilings

| Role / Agent | Tier & Mode | Ceiling | Scope Boundary |
| :--- | :--- | :--- | :--- |
| Parent Orchestrator | Coordinator | `<= 45` turns | Rotate to fresh conversation at `> 45` turns; zero direct edits under `apps/`/`packages/`/`tests/` or debug loops (`R-ROUTE-01`, `R-ROUTE-06`). |
| `bmad-dev-worker` | `flash` (edit) | `<= 50` turns (`<= 220k` tokens / `<= 65` turns hard cap), `<= 12` files/lot | Implements assigned lot & scoped `*-plan.md` (`### AD-17 Test Delta`) only (`R-ROUTE-02`, `R-CORE-12`); mandatory `scripts/agent_check.py fmt-fix` + `fmt-check` (`ruff format` + `ruff check` + `mypy --strict` + line counts) + targeted `pytest` before return (`<= 400 L` enforced on production modules; `tests/**` warn-only); no `run_mutmut_gate.py`; batch independent reads (`duplicate_read_rate < 5%`). |
| `bmad-architect-worker` | `pro` (docs-only) | `<= 20` turns | Edits `docs/` and `_bmad/` only; zero source/test edits and zero `run_command` (`R-ARCH-01`). |
| `bmad-scout` | `flash` (read-only) | `<= 10` tool calls / turns | Hard precondition `.venv/bin/python scripts/agent_check.py phase0 --story <story_path>` (runs preflight + `scout_pack.py --story <story_path>` -> `.agent_check/tmp/scout_pack-<story_id>.md` + ticket lookup synchronously; forbids parallel async `run_command` in Phase 0); dispatched only if call-graph or prototype ambiguity remains (`R-ROUTE-02`). |
| `bmad-fixer-worker` | `flash` (stateless edit) | `1` focused attempt / call | Sequential (`1` active at a time), gated by parent `.venv/bin/python scripts/agent_check.py fixer-guard --story <id> --check`; executes 1 attempt from minimal digest using `fmt-fix` + `fmt-check` (warn-only on `<= 400 L` during post-review passes and on `tests/**`; no `run_mutmut_gate.py`) and returns structured status. |

- **Single-Lot Execution Continuity**: Once the initial plan is approved in single-lot Hybrid execution, keep minor lint/test/formatting fixes inside the active execution turn (via `fmt-fix`, `fmt-check`, and `gate --auto-format`) without mid-execution `[plan review]` bounces back to `standard`/`neon`.
- **Lean Planning & 2-Session Execution Split (`Q-08` / `FIN-09`)**: Keep planning `< 60k` context using turn-1 `.venv/bin/python scripts/agent_check.py phase0 --story <story_path>` + `scout_pack` reuse and a single batched `exit_plan_mode` write handoff; split heavy execution into Exec-A (`post-worker` stop) and Exec-B (`stage-diff` / review / `close-story`) or enforce the `220k` tokens / `65` turns worker cap.

## 3. Review Cadence (`T-D3`) & Deterministic Gates

- **Per-Story `thorough` Review**: Default `T-D3` reviews to `flash`-only (`deep <= 7%`); require `thorough` (`arch-orcia` (`pro`, sole `pro` lens) + `edge-case-hunter` (`flash`) + `verification-gap` (`flash`) on filtered `git diff`; `bmad-code-review` also runs `intent-alignment` (`flash`)) strictly for Tier-1, contract/schema/security/spine boundaries, `risk == "high"`, semantics-changing `Consolidate/Delete` stories, or epic closure audits.
- **Standard-Story `quick` & Epic-Level Batch Review**: Standard stories (including Tech Lead delegated non-critical test parametrization preserving 100% of assertions) run `quick` (`flash`) per story and receive a `thorough` epic batch review at the final story (`1..N-1` + final diff).
- **Workspace-Local Filtered Diff Staging**: Stage `{diff_file}` and `diff-<short_sha>-signatures.md` under `.agent_check/tmp/` via `.venv/bin/python scripts/agent_check.py stage-diff --base <baseline_revision>` (reads `diff_excludes` from `guardrails_config.py` / `_bmad/custom/eng-guardrails.toml` and prints the exact path).
- **Deterministic Zero-Trust Gate (Every Story)**: `scripts/agent_check.py gate --profile <post-worker|post-fixer|pre-merge>` (optional `--auto-format` runs deterministic `ruff check --fix` + `ruff format` pre-check; optional `--story-id <story_id>` on `gate --profile post-worker|post-fixer` enforces `fixer-guard`) replaces the retired LLM verifier. Phase 0 uses `.venv/bin/python scripts/agent_check.py phase0 --story <story_path>` synchronously (parallel async `run_command` calls in Phase 0 are forbidden).
- **Reviewer Guardrails & Verdict Reuse (`_bmad/custom/`)**: Parent passes a 1-line `post-worker` `.agent_check/gate_verdict.json` verdict plus `{plan_file}` `## Code Map` to non-blind lenses (`quick`, `arch-orcia`, `verification-gap`). Reviewers are inspection-only: never run `agent_check.py static`, `pytest`, `ruff`, or `mypy`, never audit unmodified governance files, and never re-read diff-visible files (`edge-case-hunter` stays blind until Step 5 and emits raw JSON only).

| Review Lens | Tier | Turn Ceiling | Scope |
| :--- | :--- | :--- | :--- |
| `arch-orcia` | `pro` (sole `pro` lens) | `<= 12` turns, `<= 15` `read_file` calls | Architecture DAG, tenant/RBAC, SSRF/LLM, SQL/migration & `Consolidate/Delete` safety on `{diff_file}` + `diff-<short_sha>-signatures.md` (if present) for Tier-1, contract/schema/security/spine, `risk == "high"`, semantics-changing `Consolidate/Delete`, or epic audits only. |
| `edge-case-hunter` | `flash` | `<= 20` turns | Behavioral edge cases against staged filtered diff (batch reads, compact findings). |
| `verification-gap` | `flash` | `<= 20` turns | Semantic AC-to-test and Alembic SQL-catalog gaps against staged filtered diff. |
| `quick` | `flash` | `<= 15` turns | Unmet ACs, `R-CORE-*` violations, and concrete bugs in standard-story review. |
| `intent-alignment` | `flash` | `<= 15` turns | Verbatim-intent vs. diff surface alignment (`bmad-code-review` only). |

## 4. Artifact Ownership, Retry & Escalation (`R-ROUTE-03`)

- **`.agent_check/story_intent.md` Ownership**: Authored by the Parent Orchestrator (`< 500` tokens) in Phase 0; strictly **read-only** for `bmad-dev-worker` and `bmad-fixer-worker`.
- **Deterministic Retry Tracking**: The Parent Orchestrator enforces disk-backed `.venv/bin/python scripts/agent_check.py fixer-guard --story <id> --check` (`--record-dispatch`, `--record-outcome --success|--failure`, `--reset --operator-ack`; `exit 2` -> immediate operator `HALT`) tracking `max_consecutive_failures = 2` (same root cause, strict priority) and `max_fixer_calls_per_story = 3`. Stateless `bmad-fixer-worker` never self-counts calls or global retries.
- **Stateless Fixer Only (`_bmad/custom/rules.toml`)**: Never re-engage `bmad-dev-worker` after `step-03` returns for Step 4 `patch` findings or gate repairs; always launch a fresh stateless `bmad-fixer-worker` (`flash`, 1 attempt/call, exact findings, paths, and lines).
- **Valid Escalation Targets**:
  - **Design / Contract / Spec Ambiguity** -> `bmad-architect-worker` (`pro`, docs-only diagnosis report written under `docs/`).
  - **Code / Runtime / Environment Execution Blockers** -> Human operator / parent planning turn with a 3-point diagnostic (command/error, root cause, attempts/blocker). **Never** assign code edits or `run_command` to a `docs-only` agent.

## 5. KV-Cache Phase-Boundary Session Rotation (Q-08)

- **Checkpoint 1 Rotation (`Approve and stop`)**: On any `route="full"` or multi-lot story (`W_plan > 3k` tokens, `N_seuil = 1`, since `Plan -> Execute` resets KV-cache to `0%`), write plan/intent artifacts cleanly and explicitly recommend `"Approve and stop"` (NOT `"Approve and continue"`) at Checkpoint 1 (Checkpoint 1 artifact-write KV-cache hygiene) so execution resumes in a fresh conversation without carrying planning history across the `Plan -> Execute` model switch.
- **Warm Execution Cache**: Do NOT rotate mid-execution for stories `<= 25` turns (stay in the warm execution cache; hard coordinator ceiling remains `<= 45` turns).
- **Story/Wave Boundaries & `Q-08` Wave Partitioning**: Partition multi-lot execution into `Q-08` waves whenever a story spans `> 3` lots or `> 25` files, and close/start a fresh conversation between individual stories, multi-lot waves, and after idle gaps. Record `plan_conv_id: "<uuid>"` in `*-plan.md` YAML frontmatter alongside `baseline_revision` so `agent_check.py close-story` / `agent_token_report.py` aggregates Plan + Exec + Subagents end to end. Rely on disk handoffs (`*-plan.md` `### AD-17 Test Delta`, `.agent_check/story_intent.md`, `.agent_check/scout_pack.md`, `.agent_check/tmp/scout_pack-<story_id>.md`, review reports; the TLR is emitted once at closure via `agent_check.py close-story` / `generate_story_tlr.py`, with no manual pre-edit §1–§2 TLR) rather than stale conversation context.
- **2-Session Execution Split (`Q-08` / `FIN-01`)**: For execution stories, stop cleanly in Exec-A once `.venv/bin/python scripts/agent_check.py gate --profile post-worker` passes and run `stage-diff`, review lenses, and `agent_check.py close-story` in a fresh Exec-B session (or enforce the `220k` tokens / `65` turns cap on `bmad-dev-worker`).
- **Post-Close Git Isolation (`Q-08b` / `FIN-02`)**: Never run post-close `git commit`, `git merge`, or worktree cleanup in any thread `> 200k` tokens or idle `> 5 min`; always rotate to a fresh `<= 0.35M WtU` Git thread.
- **Ad-Hoc Heavy Planning Rotation & Compact Plans**: Apply `Q-08` rotation before execution whenever ad-hoc planning context exceeds `> 40-50k` tokens, keep handoff plans compact (`<= 1,300` tokens), and never reuse a heavy planning or execution thread for post-merge Git or worktree housekeeping.
- **Worktree CWD Self-Deletion Safety (`R-CORE-13`)**: Never delete the git worktree matching active `PWD` without explicitly warning the operator to rotate sessions immediately.

## 6. Read & Edit Waste Discipline

- **[R-READ-05]** **Exec Coordinator Zero Source-Read**: After Checkpoint 1 (`Q-08`), the Execution Orchestrator reads only `<leaf-stem>-plan.md`, `.agent_check/story_intent.md`, and deterministic gate/verdict summaries — never source or test files owned by `bmad-dev-worker`.
- **[R-READ-06]** **Diff-Anchored Reviewers**: Review lenses anchor inspection strictly on `.agent_check/tmp/diff-<sha>.diff` hunks and targeted symbol line ranges rather than re-reading entire modified modules.
- **[R-EDIT-01]** **Batched Multi-Site Edits & No Confirmatory Re-Reads**: `bmad-dev-worker` and `bmad-fixer-worker` batch multiple edits in the same file into a single `edit_file(Edits=[...])` call and rely on tool success + `.venv/bin/python scripts/agent_check.py impact` instead of confirmatory `read_file` calls.
- **[R-READ-07]** **Strict Non-Overlapping Pagination**: When paginating `read_file`, set `StartLine = prev_EndLine + 1` (e.g., `1–150` then `151–300`, never repeating `prev_EndLine`).
- **[R-READ-08]** **0-Token Lookup Before Large Reads**: Run `.venv/bin/python scripts/agent_search.py` before `read_file` on files `> 150` lines to hit the exact line window on the first read.
- **[R-READ-09]** **Single Verdict Read**: Prefer compact CLI stdout summaries and read `.agent_check/gate_verdict.json` at most once per gate execution.
- **Composite Lint/Format/Line-Count Pass**: Mandate `.venv/bin/python scripts/agent_check.py fmt-fix <files>` (plus `fmt-check` for read-only verification) in execution and fixer loops instead of sequential `ruff`/`mypy`/`wc -l` micro-turns.
- **KV-Cache & Tool Hygiene (`FIN-03`)**: Ban post-`exit_plan_mode` short-command backgrounding, serial raw `pytest` loops, `&&` chains, and confirmatory `read_file` calls after successful edits; mandate `.venv/bin/python scripts/agent_check.py impact --files ...` and `.venv/bin/python scripts/agent_check.py fmt-fix <files>`.
