---
type: epic
title: "Agent Orchestration, KV-Cache & Tooling Optimization (ORC-01 to ORC-03)"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-6]
sources:
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - AGENTS.md
companions:
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - _bmad/custom/rules.toml
after: []
refined: true
risk: medium
---

# Agent Orchestration, KV-Cache & Tooling Optimization (ORC-01 to ORC-03)

## Description

During the 5-agent BMAD v7 execution of `OPT-06` (`story-opt-06-pg18-dbos-template-and-container-lock.md`), functional delivery succeeded, but transcript telemetry exposed **639k+ uncached input tokens** (`cache_read=0`), severe KV-cache misses, duplicated exploration across agents, and CLI/diff hygiene bugs:

- **Parent Orchestrator (`5bae289b`)**: Peaked at `~180k` tokens with a **135k** cache miss (step 93) from running deep exploration directly instead of delegating to a `flash` scout and skipping `Q-08` Checkpoint 1 rotation.
- **Dev Worker (`f548409d`)**: Peaked at `~424k` tokens with two full cache misses — **201k** (step 177, after a `604s` `pytest -n 4` run evicted the provider KV-cache) and **303k** (step 301, after being re-engaged 46 minutes later for 7 review fixes per upstream `step-04-review.md` L87 instead of spawning a stateless `bmad-fixer-worker`). Spent 15+ turns fighting an ad-hoc `<= 350 L` line-golfing cap against `ruff format`, causing **9 `edit_file` failures** and `R-CORE-12` (`&&` chaining) drift.
- **`arch-orcia` Reviewer (`a71a749d`, `pro`)**: Peaked at `~274k` tokens after slicing a 1,233-line diff into 9×150-line reads (to comply with `AGENTS.md` `R-READ-01`), drifting into 8 unmodified governance scripts, and executing `agent_check.py static` (`38s`) despite being inspection-only.
- **4x–5x Duplicated Exploration & Prompt/CLI Bugs**: Agents independently re-inspected the same runtime signatures and integration fixtures; `stage-diff` leaked `story-opt-06-...-plan.md` into `.agent_check/tmp/diff-*.diff` (breaking blind `claims-check` isolation for `edge-case-hunter`); `_bmad/custom/rules.toml` & `bmad-code-review.toml` told `edge-case-hunter` to return Markdown while `edge-case-hunter.md` requires a strict JSON array; `scripts/agent_search.py` failed 5 times on positional patterns; and `.lstrip("./")` stripped leading dots from paths such as `.github/workflows/ci.yml` across **6 call sites** (`changes.py`, `stage_diff.py`, `gate_contracts.py`, `playwright_shards.py`, `tier1_risk.py`, `preflight_story_scope.py`).

This standalone 3-story epic covering `ORC-01` to `ORC-03` lands deterministic tooling, blind diff isolation, KPI telemetry, BMAD v7 precedence overrides, and agentic tooling & BMAD contract hardening before executing `OPT-08`–`OPT-13`.

## Outcome

Multi-agent story runs execute with fail-closed blind review diffs, zero reused dev-worker sessions, bounded peak context on coordinator and `pro` reviewers, zero CLI/path-normalization friction, and automated KPI visibility in `scripts/agent_token_report.py`.

## OKRs

| ID | Measure | Baseline (`OPT-06` Audit) | Passable | Good | Excellent | How Measured | Owning Stories |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **OKR-1** | Uncached input tokens & KV-cache cliffs per comparable `risk: high` / `thorough` story | `639k+` uncached input; `3` severe cliffs (`135k`, `201k`, `303k`) | `>= 40%` uncached reduction; `kv_cache_cliff_count == 0` | `>= 50%` uncached reduction; `0` cliffs | `>= 60%` reduction; `cache_hit_rate >= 85%` | `scripts/agent_token_report.py --format json` | `1, 2, 3` |
| **OKR-2** | Stateless fixer compliance (`0` reused dev-worker sessions) | `1` dev worker reused `46m` later (`303k` miss) | `0` reused worker sessions (`reused_worker_session_count == 0`) | `0` reused workers; `100%` stateless `bmad-fixer-worker` | `0` reused workers; `<= 1` fixer call/story | `agent_token_report.py` (`reused_worker_session_count`) | `1, 2, 3` |
| **OKR-3** | Peak context ceilings (`arch-orcia` & pre-rotation parent) | `arch-orcia` `~274k`; Parent `~180k` | `max_subagent_peak_context_tokens < 100k`; parent `< 40k` pre-rotation | Reviewer `< 75k`; parent `< 30k` pre-rotation | Reviewer `< 50k`; parent `< 25k` pre-rotation | `agent_token_report.py` (`per_conversation_peaks`) | `1, 2, 3` |
| **OKR-4** | Read discipline, `edit_file` stability & CLI hygiene | `9` `edit_file` failures; `5` `agent_search.py` failures; `6` `.lstrip("./")` sites | `duplicate_read_rate < 5%`; `0` CLI/dot-path failures; `<= 1` `edit_file` failure | `< 3%` dup reads; `0` CLI failures; `0` `edit_file` failures | `< 2%` dup reads; `0` `&&` chains; `0` `edit_file` failures | `agent_token_report.py` + `tests/unit/tooling/` | `1, 2, 3` |
| **OKR-5** | Blind review integrity (plan & TLR isolation in staged diff) | `*-plan.md` leaked into staged diff | `0` plan/TLR bytes in default `stage-diff`; JSON contract aligned | `0` leaks + ~20% smaller review diffs | `0` leaks + `0` `edge-case-hunter` JSON parse errors | `stage-diff` inspection + `test_stage_diff_and_bmad_overrides.py` | `1, 2, 3` |

## Invariants

- **INV-1 — SSOT Precedence & `AGENTS.md` Budget:** `docs/agent-playbooks/GOVERNANCE-SSOT.md` remains the lean parameter authority (preserving `W_plan > 3k` Checkpoint 1 rotation in `§5`); `AGENTS.md` stays `<= 4,096 B` and `scripts/lint_agent_governance.py` passes with `0` drift.
- **INV-2 — Fail-Closed Blind Diff Isolation:** `scripts/agent_check.py stage-diff` excludes `docs/implementation-artifacts/bmad/**/tickets/*-plan.md`, `docs/implementation-artifacts/bmad/**/tickets/*-claims.md`, and `docs/implementation-artifacts/tech-lead-reports/**` by default (opt-out `--include-planning-artifacts` only), and `edge-case-hunter` remains strictly blind until Step 5 (never inject plan-derived facts into its dispatch prompt).
- **INV-3 — No 4th Phase-0 Artifact:** Reuse `{plan_file}` `## Code Map` + deterministic `.agent_check/scout_pack.md` + a 1-line `post-worker` gate verdict summary from `.agent_check/gate_verdict.json` for `arch-orcia` instead of creating a new Phase-0 manifest file.
- **INV-4 — Shared Safe Path Normalization:** A single `normalize_rel_posix_path()` helper in `scripts/agent_check_lib/changes.py` replaces all 6 `.lstrip("./")` sites without stripping leading dots from `.github/...` or other hidden paths.
- **INV-5 — Automated KPI Measurement:** All 5 OKRs (`per_conversation_peaks`, `root_peak_context_tokens`, `max_subagent_peak_context_tokens`, `edit_file_failure_count`, `reused_worker_session_count`) are computed deterministically by `scripts/agent_token_report.py` (`token_parser.py`).
- **INV-6 — Atomic Worker Lot Cap:** Every implementation worker lot modifies at most `12` files (`R-ROUTE-02`).

## Requirements

### Story 1 (`ORC-01`) — Tooling, Blind Diff, Path Normalization & KPI Telemetry

- **REQ-01 (INV-2, OKR-5) — Fail-Closed Planning & TLR Diff Exclusion:** WHEN `scripts/agent_check.py stage-diff` builds a review diff without `--include-planning-artifacts`, `stage_diff.py` shall exclude `docs/implementation-artifacts/bmad/**/tickets/*-plan.md`, `docs/implementation-artifacts/bmad/**/tickets/*-claims.md`, and `docs/implementation-artifacts/tech-lead-reports/**` for both tracked and untracked files.
- **REQ-02 (INV-4, OKR-4) — Shared Leading-Dot-Safe Path Normalization:** WHEN normalizing CLI or diff paths across `changes.py`, `stage_diff.py`, `gate_contracts.py`, `playwright_shards.py`, `tier1_risk.py`, and `preflight_story_scope.py`, all 6 sites shall strip leading `./` segments via `normalize_rel_posix_path()` while preserving leading dots on `.github/workflows/ci.yml` and similar hidden paths.
- **REQ-03 (OKR-4) — Backward-Compatible Positional Pattern in `agent_search.py`:** WHEN `scripts/agent_search.py` is invoked with either a positional pattern (`agent_search.py "<regex>"`) or `--pattern "<regex>"`, `agent_search.py` shall execute identically and reject missing or conflicting double patterns cleanly.
- **REQ-04 (INV-5, OKR-1..OKR-4) — Peak Context, Edit-Failure & Reused-Worker KPI Telemetry:** WHEN `scripts/agent_token_report.py` analyzes root and subagent transcripts, `token_parser.py` and `agent_token_report.py` shall report `root_peak_context_tokens` / `max_subagent_peak_context_tokens` / `per_conversation_peaks` (`max(input_tokens + cache_read_tokens)` across turns), `edit_file_failure_count` (failed `edit_file` tool results/errors such as error status or `target content not found`), and `reused_worker_session_count` (same `subagent_conv_id` invoked `> 1` time by the parent, or subsequent user turn on a worker subagent after a `>= 5 min` gap) in JSON and Markdown outputs, verified against both synthetic unit fixtures and the local `OPT-06` (`--conv 5bae289b`) golden check.

### Story 2 (`ORC-02`) — BMAD v7 Precedence Overrides, Reviewer Guardrails & Worker Hygiene

- **REQ-05 (INV-1, OKR-1, OKR-2) — Stateless Fixer Precedence Override:** WHEN Step 4 review produces `patch` findings, an explicit `ORCIA Precedence` rule in `_bmad/custom/rules.toml` (and `GOVERNANCE-SSOT.md` `§4`) shall supersede upstream `step-04-review.md` L87 and `step-03-implement.md` L31 by forbidding dev-worker re-engagement and mandating a fresh stateless `bmad-fixer-worker` (`TypeName="self", Model="flash"`), while preserving `Q-08` `W_plan > 3k` Checkpoint 1 rotation.
- **REQ-06 (INV-2, OKR-5) — `edge-case-hunter` JSON Contract Alignment:** WHEN `bmad-build`, `bmad-build-auto`, or `bmad-code-review` dispatches `edge-case-hunter`, `_bmad/custom/rules.toml` and `_bmad/custom/bmad-code-review.toml` shall align with `review-prompts/edge-case-hunter.md` by requiring the strict JSON array output format with no Markdown wrapping and leaving `{claims_file}` unread until Step 5.
- **REQ-07 (INV-1, INV-3, OKR-3, OKR-4) — Reviewer Scope Guardrails & `R-READ-01` `.diff` Carve-Out:** WHEN `arch-orcia` (`pro`) or `flash` reviewers inspect `{diff_file}`, lens instructions shall forbid running `agent_check.py static`/`pytest`/`ruff`/`mypy` (receiving only a 1-line `post-worker` gate verdict from `.agent_check/gate_verdict.json`), restrict inspection to `{diff_file}` and directly referenced symbols (reusing `{plan_file}` `## Code Map`, zero unmodified governance-script drift, zero re-reads of diff-visible files), and `AGENTS.md` `[R-READ-01]` shall permit `400–600 L` chunked reads on `.agent_check/tmp/*.diff` while staying `<= 4,096 B`.
- **REQ-08 (OKR-1, OKR-4) — Worker Dev-Loop Test Scope & Formatting/Line-Cap Hygiene:** WHEN `bmad-dev-worker` executes `implementation_handoff` from `_bmad/custom/rules.toml`, worker instructions shall restrict dev-loop tests to `agent_check.py impact --files ...` (forbidding full `tests/integration/ -n 4` runs inside the worker), mandate `ruff format` once per edit batch (or hunk re-read after external formatting), enforce `R-CORE-11` (`<= 400 L` via upfront architectural extraction rather than ad-hoc `<= 350 L` line-golfing), and reinforce `R-CORE-12` (zero `&&` chaining).

### Story 3 (`ORC-03`) — Harden ORCIA Agentic Tooling (`scripts/`) and BMAD Contracts (`_bmad/custom/`)

- **REQ-09 (INV-6, OKR-3, OKR-4) — Phase 0 `--story` Scouting & Search Ergonomics:** WHEN `scripts/scout_pack.py --story <path>` runs, it shall parse YAML frontmatter (`context:`, `depends_on:`) and `## Target Files` / `## Scope` sections at 0 tokens, exit `2` if missing/invalid or zero targets resolve, write `.agent_check/tmp/scout_pack-<story_id>.md` (unless `--out` is given) with a freshness header; and `scripts/agent_search.py` shall accept `--regex` and emit a canonical usage example on `argparse` error.
- **REQ-10 (INV-6, OKR-1, OKR-4) — Batched `mutmut` Execution & Strict `exit 2` Guards:** WHEN `scripts/run_mutmut_gate.py --batch <manifest.json>` runs, it shall execute all targets in a single invocation, continue remaining targets on mutation/test failure (`exit 1`), always emit a consolidated Markdown table and `.agent_check/tmp/mutmut-results-<story_id>.json`, and exit `2` on empty `only_mutate`, empty `test_selection`/`--test-path`, or baseline `package`/`only_mutate` mismatch or missing metadata.
- **REQ-11 (INV-1, OKR-2) — Stateful Fixer Hard-Cap:** WHEN `scripts/agent_check.py fixer-guard --story <id>` runs, it shall persist `.agent_check/state/<story_id>.json`, enforce `fixer_calls < 3` and `consecutive_failures < 2` (`exit 2` + `HALT_OPERATOR_REQUIRED`), separate `--record-dispatch` from `--record-outcome --success|--failure` to prevent double-counting, require `--operator-ack` on `--reset`, and surface/enforce the cap in `gate --profile post-worker --story-id <id>`.
- **REQ-12 (OKR-1, OKR-5) — Automated TLR `mutmut` & Triage Rendering:** WHEN `scripts/generate_story_tlr.py` runs with `--mutmut-results <json>`, `--plan <plan.md>`, and optional `--story <id>`, it shall auto-resolve `.agent_check/tmp/scout_pack-<id>.md` (overridable via `--scout-pack`), render the `§3` `mutmut` table, load `.agent_check/tmp/triage-<story_id>.json` when `## Review Triage Log` is absent, and default `status` fallback to `built`.
- **REQ-13 (INV-1, INV-6, OKR-1..OKR-4) — BMAD Worker/Orchestrator Contracts & CLI Drift Test (Wave B):** WHEN `_bmad/custom/{rules,bmad-build,bmad-build-auto}.toml` and `docs/agent-playbooks/GOVERNANCE-SSOT.md` are updated, they shall enforce worker `mypy --strict`, forbid worker `mutmut`, enforce `bmad-scout` preconditions (`<= 10` tool calls), mandate `Q-08` wave partitioning (`> 3` lots or `> 25` files), enforce `fixer-guard --check` before fixer dispatch, and pass a `pytest` CLI-to-prompt drift test.

## Story Coverage Matrix & Rollout Order

| Story | Delivery Slice | Requirements Covered | Binding Invariants | OKRs Moved | Depends On |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **S1 (`ORC-01`)** | Fail-closed blind `stage-diff`, shared `normalize_rel_posix_path()` across 6 sites, `agent_search.py` positional pattern, and KPI telemetry (`token_parser.py` / `agent_token_report.py`) in 2 bounded lots | `REQ-01, REQ-02, REQ-03, REQ-04` | `INV-2, INV-4, INV-5, INV-6` | `OKR-1, OKR-2, OKR-3, OKR-4, OKR-5` | `—` |
| **S2 (`ORC-02`)** | `ORCIA Precedence` stateless-fixer override (`step-04-review.md` L87 & `step-03-implement.md` L31), `edge-case-hunter` JSON alignment, `arch-orcia` guardrails, `AGENTS.md` `R-READ-01` `.diff` carve-out, and worker hygiene | `REQ-05, REQ-06, REQ-07, REQ-08` | `INV-1, INV-2, INV-3, INV-6` | `OKR-1, OKR-2, OKR-3, OKR-4, OKR-5` | `S1 (1)` |
| **S3 (`ORC-03`)** | Hardened `scout_pack.py --story`, `agent_search.py --regex`, batched `run_mutmut_gate.py --batch`, stateful `fixer-guard`, automated TLR `mutmut`/triage rendering, and BMAD worker/orchestrator contract drift test | `REQ-09, REQ-10, REQ-11, REQ-12, REQ-13` | `INV-1, INV-3, INV-6` | `OKR-1, OKR-2, OKR-3, OKR-4, OKR-5` | `S2 (2)` |

Rollout order: **`ORC-01` -> `ORC-02` -> `ORC-03`**, so `ORC-02` immediately dogfoods `ORC-01`'s blind `stage-diff`, fixed `agent_search.py`/`scout_pack.py`, and automated KPI telemetry, and `ORC-03` hardens the agentic tooling and BMAD contracts.

## Done when

- **Static & Tooling Proof:** `ORC-01`, `ORC-02`, and `ORC-03` are `done`, `scripts/lint_agent_governance.py` passes (`AGENTS.md <= 4,096 B`, `0` drift), `scripts/check_agent_rules.py` passes, and all `tests/unit/tooling/` suites pass.
- **Normalized KPI Benchmarking Note:**
  - Validate the **>= 40–50% uncached-token reduction** (`OKR-1`) on a comparable **`risk: high` / `thorough`-reviewed** story (such as `OPT-12` or `OPT-13`) against the `OPT-06` `639k+` uncached baseline — do **not** treat a naturally smaller `risk: low` / `quick` story (`OPT-08`) as proof of the headline volume reduction.
  - On every story run immediately after `ORC-02` (including `OPT-08`–`OPT-11`), validate the workload-independent normalized hygiene KPIs: `kv_cache_cliff_count == 0`, `reused_worker_session_count == 0`, `max_subagent_peak_context_tokens < 100,000`, `root_peak_context_tokens < 40,000` (pre-rotation), `duplicate_read_rate < 5%`, `shell_and_chain_count == 0`, `edit_file_failure_count <= 1`, and `0` plan/claims/TLR bytes in `.agent_check/tmp/diff-*.diff`.

## Telemetry Validation Checklist (Next Story Benchmark vs. `OPT-06`)

1. Run `.venv/bin/python scripts/agent_token_report.py --transcripts-dir "${ORCIA_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}" --conv <root_conv_uuid> --format json --output .agent_check/token_report.json` and `--format markdown` for §3.4 review:
   - [ ] `kv_cache_cliff_count == 0` (vs. `3` cliffs: `135k`, `201k`, `303k` in `OPT-06`)
   - [ ] `reused_worker_session_count == 0` (vs. `1` dev worker reused `46m` later in `OPT-06`)
   - [ ] `root_peak_context_tokens < 40,000` pre-rotation (vs. `~180k` in `OPT-06`)
   - [ ] `max_subagent_peak_context_tokens < 100,000` (vs. `~274k` on `arch-orcia` and `~424k` on dev worker in `OPT-06`)
   - [ ] `duplicate_read_rate < 0.05`, `shell_and_chain_count == 0`, `edit_file_failure_count <= 1` (vs. `9` `edit_file` failures in `OPT-06`)
   - [ ] On a comparable `risk: high` / `thorough` story (`OPT-12` or `OPT-13`): `fresh_input_tokens` reduced `>= 40–50%` vs. `639k+` baseline
2. Verify staged diff isolation via `.venv/bin/python scripts/agent_check.py stage-diff --base <baseline_rev>` followed by `.venv/bin/python scripts/agent_search.py --path .agent_check/tmp/diff-<sha>.diff "^diff --git .*(?:-plan\.md|-claims\.md|tech-lead-reports/)"`:
   - [ ] Zero matches (100% blind review integrity)
3. Verify `ORC-01` golden baseline reproduction on `OPT-06` (`--conv 5bae289b`) via `.venv/bin/python scripts/agent_token_report.py --transcripts-dir "${ORCIA_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}" --conv 5bae289b --format json`:
   - [ ] `reused_worker_session_count == 1`, `edit_file_failure_count == 9`, and peak contexts `~180k` root / `~424k` dev worker / `~274k` `arch-orcia`
4. Verify governance invariants via `.venv/bin/python scripts/lint_agent_governance.py`:
   - [ ] `PASS [governance-lint]: AGENTS.md=<=4096 B, 0 drift`

## Boundaries

- Non-goal: Modifying upstream vendored skill files under `.agents/skills/bmad-build/` directly (all workflow overrides live in `_bmad/custom/*.toml` and `docs/agent-playbooks/GOVERNANCE-SSOT.md`).
- Non-goal: Introducing a 4th Phase-0 manifest file (reuse `{plan_file}` `## Code Map` + `.agent_check/scout_pack.md` + `.agent_check/gate_verdict.json`).
- Non-goal: Weakening `Q-08` `W_plan > 3k` Checkpoint 1 rotation in `GOVERNANCE-SSOT.md` `§5` or altering `core.active_initiative` (`epic-test-estate-optimization`).

## References

- source — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, Sections 2–5 (model routing, review cadence, `Q-08` rotation)
- source — `AGENTS.md` (`[R-CORE-11]`, `[R-CORE-12]`, `[R-READ-01]`)
- companion — `_bmad/custom/rules.toml`, `_bmad/custom/bmad-code-review.toml`, `_bmad/custom/eng-guardrails.toml`

## Notes

- Decision (2026-12-06): Verified `scripts/ai_lint.py` uses `cfg.diff_excludes` solely for optional pre-commit `git diff --cached` security/architecture review (`AI_MODE=OLLAMA|GEMINI`) and does not rely on linting `*-plan.md` or `tech-lead-reports/`. Scoping `PLANNING_ARTIFACT_EXCLUDES` inside `scripts/agent_check_lib/stage_diff.py` (instead of mutating shared `DEFAULT_DIFF_EXCLUDES` in `guardrails_config.py`) avoids breaking custom-config unit fixtures while guaranteeing fail-closed default exclusion with an explicit `--include-planning-artifacts` opt-out.
- Decision (2026-12-06): Collapsed the original 5-story draft into 2 non-overlapping stories (`ORC-01` tooling/telemetry, `ORC-02` governance/prompts) to avoid 3× redundant edit/review loops on `_bmad/custom/rules.toml` and `GOVERNANCE-SSOT.md`.
- Decision (2026-12-06): `core.active_initiative` stays `epic-test-estate-optimization`; this epic lives as a standalone folder under `docs/implementation-artifacts/bmad/epic-agent-orchestration-optimization/`.
