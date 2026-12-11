---
id: 3
type: story
title: "ORC-03: Harden ORCIA agentic tooling (scripts/) and BMAD contracts (_bmad/custom/)"
parent: epic-agent-orchestration-optimization
covers: [REQ-09, REQ-10, REQ-11, REQ-12, REQ-13]
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5]
invariants: [INV-1, INV-3, INV-6]
context:
  - scripts/scout_pack.py
  - scripts/run_mutmut_gate.py
  - scripts/agent_check_lib/mutmut_gate.py
  - scripts/agent_check_lib/_mutmut_ephemeral.py
  - scripts/agent_search.py
  - scripts/agent_check.py
  - scripts/agent_check_lib/gate_runner.py
  - scripts/generate_story_tlr.py
  - scripts/tlr_generator_lib/renderer.py
  - _bmad/custom/rules.toml
  - _bmad/custom/bmad-build.toml
  - _bmad/custom/bmad-build-auto.toml
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
after: [2]
refined: true
hitl: false
risk: medium
---

# ORC-03: Harden ORCIA agentic tooling (`scripts/`) and BMAD contracts (`_bmad/custom/`)

## Description

Eliminate the remaining orchestration and token-efficiency regressions observed in multi-lot runs via a 2-wave (`Q-08`), 6-micro-lot hardening pass across `scripts/` (Wave A: Lots 1a, 1b, 2a, 2b) and `_bmad/custom/` (Wave B: Lots 3, 4):

1. Restore 0-token Phase 0 scouting (`scripts/scout_pack.py --story <path>`) and add `--regex` / usage hint ergonomics to `scripts/agent_search.py`.
2. Eliminate parent single-wakeup loops via batched `mutmut` manifest execution (`scripts/run_mutmut_gate.py --batch <manifest.json>`) with strict `exit 2` input/baseline guards and partial-failure continuation (`exit 1`).
3. Enforce a deterministic, non-bypassable disk-backed `fixer-guard` (`max_fixer_calls = 3`, `max_consecutive_failures = 2`) in `scripts/agent_check.py` and `gate --profile post-worker`.
4. Automate `mutmut` results table rendering, `.agent_check/tmp/triage-<story_id>.json` fallback, and `--story` scout-pack auto-resolution in `scripts/generate_story_tlr.py` (default `status: built`).
5. Align `_bmad/custom/` worker and orchestrator contracts (`Q-08` wave partitioning, no worker-side `mutmut`, mandatory worker `mypy --strict`, hard `fixer-guard` HALT, and CLI-to-prompt drift test).

## Requirements

- **REQ-09 (INV-6, OKR-3, OKR-4) — Phase 0 `--story` Scouting & Search Ergonomics:** WHEN `scripts/scout_pack.py --story <path>` runs, it shall parse YAML frontmatter (`context:`, `depends_on:`) and `## Target Files` / `## Scope` sections at 0 tokens, exit `2` if missing/invalid or zero targets resolve, write `.agent_check/tmp/scout_pack-<story_id>.md` (unless `--out` is given) with a freshness header; and `scripts/agent_search.py` shall accept `--regex` and emit a canonical usage example on `argparse` error.
- **REQ-10 (INV-6, OKR-1, OKR-4) — Batched `mutmut` Execution & Strict `exit 2` Guards:** WHEN `scripts/run_mutmut_gate.py --batch <manifest.json>` runs, it shall execute all targets in a single invocation, continue remaining targets on mutation/test failure (`exit 1`), always emit a consolidated Markdown table and `.agent_check/tmp/mutmut-results-<story_id>.json`, and exit `2` on empty `only_mutate`, empty `test_selection`/`--test-path`, or baseline `package`/`only_mutate` mismatch or missing metadata.
- **REQ-11 (INV-1, OKR-2) — Stateful Fixer Hard-Cap:** WHEN `scripts/agent_check.py fixer-guard --story <id>` runs, it shall persist `.agent_check/state/<story_id>.json`, enforce `fixer_calls < 3` and `consecutive_failures < 2` (`exit 2` + `HALT_OPERATOR_REQUIRED`), separate `--record-dispatch` from `--record-outcome --success|--failure` to prevent double-counting, require `--operator-ack` on `--reset`, and surface/enforce the cap in `gate --profile post-worker --story-id <id>`.
- **REQ-12 (OKR-1, OKR-5) — Automated TLR `mutmut` & Triage Rendering:** WHEN `scripts/generate_story_tlr.py` runs with `--mutmut-results <json>`, `--plan <plan.md>`, and optional `--story <id>`, it shall auto-resolve `.agent_check/tmp/scout_pack-<id>.md` (overridable via `--scout-pack`), render the `§3` `mutmut` table, load `.agent_check/tmp/triage-<story_id>.json` when `## Review Triage Log` is absent, and default `status` fallback to `built`.
- **REQ-13 (INV-1, INV-6, OKR-1..OKR-4) — BMAD Worker/Orchestrator Contracts & CLI Drift Test (Wave B):** WHEN `_bmad/custom/{rules,bmad-build,bmad-build-auto}.toml` and `docs/agent-playbooks/GOVERNANCE-SSOT.md` are updated, they shall enforce worker `mypy --strict`, forbid worker `mutmut`, enforce `bmad-scout` preconditions (`<= 10` tool calls), mandate `Q-08` wave partitioning (`> 3` lots or `> 25` files), enforce `fixer-guard --check` before fixer dispatch, and pass a `pytest` CLI-to-prompt drift test.

## Invariants & Boundaries

- Binding invariants: `INV-1` (`AGENTS.md <= 4,096 B`, `lint_agent_governance.py` `0` drift), `INV-6` (`<= 6` modified files per lot), `R-CORE-11` (`<= 400 L` per file), `R-ROUTE-01` (Parent Orchestrator delegates code/test edits to `bmad-dev-worker`).
- Two-wave `Q-08` execution: Wave A (`Lots 1a, 1b, 2a, 2b`) stops cleanly after passing gates so Wave B (`Lots 3, 4`) runs in a fresh session.

## Target Files

### Wave A — Deterministic Tooling (`scripts/`)
- **Lot 1a (5 files):**
  - `scripts/agent_check_lib/scout_story.py` (new)
  - `scripts/scout_pack.py`
  - `tests/unit/tooling/test_scout_pack.py`
  - `scripts/agent_search.py`
  - `tests/unit/tooling/test_agent_search.py`
- **Lot 1b (4–5 files):**
  - `scripts/agent_check_lib/_mutmut_ephemeral.py`
  - `scripts/agent_check_lib/mutmut_batch.py` (new)
  - `scripts/agent_check_lib/mutmut_gate.py`
  - `tests/unit/tooling/test_mutmut_batch.py` (new)
  - `tests/unit/tooling/test_mutmut_gate.py` (update only if validation exit-code expectations change)
- **Lot 2a (4 files):**
  - `scripts/agent_check_lib/fixer_guard.py` (new)
  - `scripts/agent_check.py`
  - `scripts/agent_check_lib/gate_runner.py`
  - `tests/unit/tooling/test_fixer_guard.py` (new)
- **Lot 2b (5 files):**
  - `scripts/tlr_generator_lib/mutmut_render.py` (new)
  - `scripts/generate_story_tlr.py`
  - `scripts/tlr_generator_lib/renderer.py`
  - `scripts/tlr_generator_lib/__init__.py`
  - `tests/unit/tooling/test_tlr_mutmut_and_triage.py` (new)

### Wave B — BMAD Contracts & Drift Test (`_bmad/custom/`)
- **Lot 3 (2 files):**
  - `_bmad/custom/rules.toml`
  - `docs/agent-playbooks/GOVERNANCE-SSOT.md`
- **Lot 4 (4 files):**
  - `_bmad/custom/rules.toml`
  - `_bmad/custom/bmad-build.toml`
  - `_bmad/custom/bmad-build-auto.toml`
  - `tests/unit/tooling/test_bmad_cli_drift.py` (new)

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Create / Extend | `tests/unit/tooling/` (`test_scout_pack.py`, `test_agent_search.py`, `test_mutmut_batch.py` new, `test_fixer_guard.py` new, `test_tlr_mutmut_and_triage.py` new, `test_bmad_cli_drift.py` new) | Verifies deterministic CLI scripts, guards, TLR rendering, and BMAD CLI drift |
| **L1b — TS / Vitest** | N/A | — | N/A: Python tooling and BMAD TOML/Markdown contracts only |
| **L2 — PG18 / Redis / S3** | N/A | — | N/A: no database, Redis, or SeaweedFS code touched |
| **L3 — Contract & Conformance** | N/A | — | N/A: no FastAPI/OpenAPI or connector schema change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: deterministic tooling and prompt contract checks |
| **Security / Red-Team** | N/A | — | N/A: no runtime auth/RBAC/SSRF code change |
| **L5 — Playwright E2E** | N/A | — | N/A: no web UI or E2E spec change |

## Verification

- `.venv/bin/ruff check` and `.venv/bin/mypy --strict` on all touched Python files.
- `.venv/bin/pytest tests/unit/tooling/ --no-cov -q` passes cleanly.
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker` passes after every lot.
- `.venv/bin/python scripts/lint_agent_governance.py` and `.venv/bin/python scripts/check_agent_rules.py` exit `0`.
