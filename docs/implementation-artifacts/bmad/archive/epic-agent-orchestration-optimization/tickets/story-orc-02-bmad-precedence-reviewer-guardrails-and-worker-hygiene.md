---
id: 2
type: story
title: "ORC-02: BMAD v7 stateless-fixer precedence, reviewer guardrails, R-READ-01 diff carve-out, and worker hygiene"
parent: epic-agent-orchestration-optimization
covers: [REQ-05, REQ-06, REQ-07, REQ-08]
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5]
invariants: [INV-1, INV-2, INV-3, INV-6]
context:
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - _bmad/custom/rules.toml
  - _bmad/custom/bmad-code-review.toml
  - AGENTS.md
  - .agents/skills/bmad-build/step-04-review.md
  - .agents/skills/bmad-build/step-03-implement.md
  - .agents/skills/bmad-build/review-prompts/edge-case-hunter.md
after: [1]
refined: true
hitl: false
risk: medium
---

# ORC-02: BMAD v7 stateless-fixer precedence, reviewer guardrails, R-READ-01 diff carve-out, and worker hygiene

## Description

Eliminate the BMAD v7 prompt conflicts and orchestration gaps identified in `OPT-06` without bloating `GOVERNANCE-SSOT.md` or introducing a 4th Phase-0 manifest: add an explicit `ORCIA Precedence` rule superseding upstream dev-worker re-engagement (`step-04-review.md` L87 / `step-03-implement.md` L31), align `edge-case-hunter`'s JSON output contract, bound `arch-orcia` (`pro`) and `flash` reviewers to diff scope without running `agent_check.py static`, carve out `.agent_check/tmp/*.diff` in `AGENTS.md` `[R-READ-01]` within the `4,096 B` cap, and tighten `bmad-dev-worker` dev-loop testing and formatting hygiene.

## Requirements

- **REQ-05 (INV-1, OKR-1, OKR-2) — Stateless Fixer Precedence Override:** WHEN Step 4 review produces `patch` findings, `_bmad/custom/rules.toml` shall declare an `ORCIA Precedence` rule explicitly superseding upstream `step-04-review.md` (`patch` auto-fix: "Re-engage the step-03 implementation subagent") and `step-03-implement.md` ("keep the subagent available for re-engagement"), mandating a fresh stateless `bmad-fixer-worker` (`TypeName="self", Model="flash"`, 1 focused attempt/call, receiving only structured findings, target file paths, and exact line ranges), while `GOVERNANCE-SSOT.md` retains `W_plan > 3k` Checkpoint 1 rotation intact.
- **REQ-06 (INV-2, OKR-5) — `edge-case-hunter` Output Contract Alignment:** WHEN `bmad-build`, `bmad-build-auto`, or `bmad-code-review` launches `edge-case-hunter`, `_bmad/custom/rules.toml` (`L111`) and `_bmad/custom/bmad-code-review.toml` (`L43`) shall remove `"return Markdown findings only"` and mandate the exact strict JSON array contract defined in `review-prompts/edge-case-hunter.md`, keeping `{claims_file}` unread until Step 5.
- **REQ-07 (INV-1, INV-3, OKR-3, OKR-4) — Reviewer Scope Guardrails & `R-READ-01` `.diff` Carve-Out:** WHEN `arch-orcia` (`pro`) or `flash` lenses run, `_bmad/custom/rules.toml` and `_bmad/custom/bmad-code-review.toml` shall forbid running `agent_check.py static`/`pytest`/`ruff`/`mypy` (parent supplies a 1-line `post-worker` gate verdict from `.agent_check/gate_verdict.json`), restrict scope to `{diff_file}` and directly referenced symbols (forbidding out-of-scope audits of unmodified governance/lint scripts and re-reading files already fully visible in `{diff_file}`), reuse `{plan_file}` `## Code Map` for verified signatures/fixtures (zero 4th manifest; zero plan facts injected into blind `edge-case-hunter`), and `AGENTS.md` `[R-READ-01]` shall permit `400–600 L` chunked reads on `.agent_check/tmp/*.diff` while remaining `<= 4,096 B`.
- **REQ-08 (OKR-1, OKR-4) — Worker Dev-Loop Test Scope & Formatting/Line-Cap Hygiene:** WHEN `bmad-dev-worker` executes `implementation_handoff` in `_bmad/custom/rules.toml`, instructions shall forbid full `tests/integration/ -n 4` runs inside the worker (use `agent_check.py impact --files ...` / targeted file tests only so `> 5m` suites never evict worker KV-cache), require running `ruff format` once per edit batch (or re-reading the target hunk after external formatting before subsequent `edit_file` calls), enforce `R-CORE-11` (`<= 400 L` via upfront extraction, zero ad-hoc `<= 350 L` line-golfing), and reinforce `R-CORE-12` (zero `&&` chaining).

## Invariants & Boundaries

- Binding invariants: `INV-1` (SSOT Precedence & `AGENTS.md <= 4,096 B` Budget), `INV-2` (Blind `edge-case-hunter` Isolation), `INV-3` (No 4th Phase-0 Artifact), `INV-6` (`<= 12` modified files/lot).
- Single bounded lot (`6` files <= `12`).
- Must not change: Upstream vendored files under `.agents/skills/bmad-build/` or `Q-08` `W_plan > 3k` Checkpoint 1 rotation threshold in `GOVERNANCE-SSOT.md` `§5`.

## Target Files (Single Bounded Lot — `6` Files)

- `_bmad/custom/rules.toml`:
  - Add `ORCIA Precedence` superseding `step-04-review.md` L87 & `step-03-implement.md` L31 (stateless `bmad-fixer-worker` only; never re-engage `bmad-dev-worker`).
  - Update `implementation_handoff` (`L70–L78`): targeted tests via `agent_check.py impact --files ...` (no full `tests/integration/ -n 4` in worker), single `ruff format` pass per batch / hunk re-read, `R-CORE-11` `<= 400 L` upfront extraction (no ad-hoc `<= 350 L` golfing), `R-CORE-12` no `&&` chaining.
  - Update `arch-orcia`, `edge-case-hunter`, `verification-gap`, and `quick` lens instructions (`L80–L122`): forbid `agent_check.py static`/test runs (pass 1-line `post-worker` verdict), forbid auditing unmodified governance scripts, forbid re-reading diff-visible files, and fix `edge-case-hunter` strict JSON array output.
- `_bmad/custom/bmad-code-review.toml` (`L11–L54`): Sync the exact same `arch-orcia`, `edge-case-hunter` (strict JSON array), `verification-gap`, and `quick` guardrails.
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`§3` / `§4`): Add concise cross-reference stating parent passes 1-line `post-worker` gate verdict to `arch-orcia` and never re-engages `bmad-dev-worker` for Step 4 fixes (keep `§5` `W_plan > 3k` intact and file concise).
- `AGENTS.md` (`[R-READ-01]`): Add concise carve-out allowing `400–600 L` chunked reads on `.agent_check/tmp/*.diff` while keeping `AGENTS.md <= 4,096 B` (currently `3,791 B`, `305 B` headroom).
- Canonical tooling unit tests:
  - `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` (assert stateless-fixer precedence override, `edge-case-hunter` JSON-not-Markdown alignment across `rules.toml` & `bmad-code-review.toml`, and `arch-orcia` no-static-run guardrail).
  - `tests/unit/tooling/test_preflight_and_governance_lint.py` (verify `lint_agent_governance.py` & `check_agent_rules.py` pass with updated `AGENTS.md` carve-out and byte cap).

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Extend | `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py`, `tests/unit/tooling/test_preflight_and_governance_lint.py` | Asserts TOML override precedence, JSON prompt alignment, and `AGENTS.md` byte budget |
| **L1b — TS / Vitest** | N/A | — | N/A: BMAD governance & prompt customization files only |
| **L2 — PG18 / Redis / S3** | N/A | — | N/A: no database, Redis, or SeaweedFS code touched |
| **L3 — Contract & Conformance** | N/A | — | N/A: no FastAPI/OpenAPI or connector contract change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: workflow orchestration rules verified deterministically via governance lint + next-story telemetry |
| **Security / Red-Team** | N/A | — | N/A: no runtime auth/RBAC/SSRF code change |
| **L5 — Playwright E2E** | N/A | — | N/A: no web UI or E2E spec change |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-05..08 | Updated `_bmad/custom/{rules,bmad-code-review}.toml`, `GOVERNANCE-SSOT.md`, `AGENTS.md` | `AGENTS.md <= 4,096 B`, valid TOML resolution across all BMAD skills, `0` drift | `.venv/bin/python scripts/lint_agent_governance.py` |
| Always-on budget | Updated `AGENTS.md` + `.agents/rules/` | Total always-on bytes `<= 20,480 B`, `0` rule lint failures | `.venv/bin/python scripts/check_agent_rules.py` |
| Override contracts | `test_stage_diff_and_bmad_overrides.py` + `test_preflight_and_governance_lint.py` | Stateless-fixer override present, `edge-case-hunter` JSON aligned, `arch-orcia` constrained, `0` failures | `.venv/bin/pytest tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_preflight_and_governance_lint.py --no-cov -q` |

## References

- parent — `docs/implementation-artifacts/bmad/epic-agent-orchestration-optimization/epic-agent-orchestration-optimization.md`
- upstream (read-only) — `.agents/skills/bmad-build/step-04-review.md` (`L87`), `.agents/skills/bmad-build/step-03-implement.md` (`L31`), `.agents/skills/bmad-build/review-prompts/edge-case-hunter.md` (`L58–L71`)

## Notes

- Risk `medium`: Modifies always-on `AGENTS.md` (`<= 4,096 B` cap) and cross-skill `_bmad/custom/rules.toml`; requires `plan_checkpoint = true` and `done_checkpoint = true` (final story of epic) plus `ORC-01` (`after: [1]`) landed first so `ORC-02` dogfoods the updated diff & telemetry tooling.
