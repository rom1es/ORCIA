---
title: 'ORC-03: Harden ORCIA agentic tooling (scripts/) and BMAD contracts (_bmad/custom/)'
type: feature
ticket: '3'
created: '2026-12-08'
status: built
baseline_revision: 'a40a69159b2fd1798f9f4de68a6ffdd26d2a0ddc'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: thorough
review_source: upgraded
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 0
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
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-09..REQ-13, INV-1, INV-3, INV-6, OKR-1..OKR-5

**Problem:** Multi-lot runs still rely on prompt-only rules for fixer caps, manual `scout_pack.py` target wiring, per-target `mutmut` parent wakeups, and manual TLR `mutmut`/triage edits, while `_bmad/custom/` lacks `Q-08` wave partitioning and CLI drift tests.

**Approach:** Execute a 2-wave (`Q-08`), 6-micro-lot (`<= 6` files/lot, `<= 400 L`/file) hardening pass: Wave A (`Lots 1a, 1b, 2a, 2b`) delivers deterministic Python CLI tooling + unit tests, followed by a clean `Q-08` session stop; Wave B (`Lots 3, 4`) aligns `_bmad/custom/` + `GOVERNANCE-SSOT.md` and adds a CLI-to-prompt drift regression test.

## Boundaries & Constraints

**Always:** `INV-1` (`AGENTS.md <= 4,096 B`, `lint_agent_governance.py` `0` drift), `INV-6` (`<= 6` files/lot), `R-CORE-11` (`<= 400 L` per file via helper extraction), `R-CORE-01` (`.venv/bin/*`), `R-CORE-12` (no `&&`, no `grep`/`rg`), `R-ROUTE-01` (Parent delegates code/test edits to `bmad-dev-worker`).

**Never:** Exceed `400 L` on any file; run `run_mutmut_gate.py` inside `bmad-dev-worker`; double-count `fixer_calls` in `fixer-guard`; modify unrelated untracked OPT-13 docs.

## I/O & Edge-Case Matrix

| ID | Case | Input | Expected Output | On Violation |
|---|---|---|---|---|
| REQ-09 | `scout_pack.py --story` | Story w/ or w/o frontmatter; missing path; empty targets | Writes `.agent_check/tmp/scout_pack-<story_id>.md` + freshness header; `exit 2` if missing/empty | `test_scout_pack.py` fails |
| REQ-09 | `agent_search.py` | `--regex`, conflict, or bad CLI args | `--regex` matches `--pattern`; `argparse` error prints canonical example | `test_agent_search.py` fails |
| REQ-10 | `run_mutmut_gate.py --batch` | Manifest JSON w/ mixed pass/fail or invalid inputs | Continues all targets on mutation fail (`exit 1`), always writes JSON + MD; `exit 2` on empty/mismatch | `test_mutmut_batch.py` fails |
| REQ-11 | `agent_check.py fixer-guard` | `--check`, `--record-dispatch`, `--record-outcome`, `--reset` | `exit 2` (`HALT_OPERATOR_REQUIRED`) at `calls>=3` or `failures>=2`; no double-count; `gate` fails on breach | `test_fixer_guard.py` fails |
| REQ-12 | `generate_story_tlr.py` | `--mutmut-results`, `--story`, `--plan`, `triage-<id>.json` | Renders `§3` `mutmut` table, triage fallback, auto-resolves `scout_pack-<id>.md`, defaults `status: built` | `test_tlr_mutmut_and_triage.py` fails |
| REQ-13 | `_bmad/custom/` & drift test | Wave B contracts & `test_bmad_cli_drift.py` | Every referenced `scripts/*.py` subcommand/flag exists in `--help`; `lint_agent_governance.py` passes | `test_bmad_cli_drift.py` fails |

</frozen-after-approval>

## Code Map

- `scripts/scout_pack.py` (369 L): CLI & `build_scout_pack`; extract `--story` parser into `scripts/agent_check_lib/scout_story.py`.
- `scripts/agent_search.py` (204 L): `main()` CLI parser (`--pattern`, `--regex`, error usage hint).
- `scripts/agent_check_lib/_mutmut_ephemeral.py` (190 L) & `mutmut_gate.py` (326 L): ephemeral staging, baseline validation, CLI `--batch` dispatch via `scripts/agent_check_lib/mutmut_batch.py`.
- `scripts/agent_check.py` (269 L) & `scripts/agent_check_lib/gate_runner.py` (393 L): subcommand dispatch (`fixer-guard` via `scripts/agent_check_lib/fixer_guard.py`) and `GateVerdict` cap enforcement.
- `scripts/generate_story_tlr.py` (176 L), `scripts/tlr_generator_lib/{renderer.py (379 L), __init__.py (41 L)}`: `--mutmut-results`, `--story`, triage fallback via `scripts/tlr_generator_lib/mutmut_render.py`.
- `_bmad/custom/{rules.toml (128 L), bmad-build.toml (32 L), bmad-build-auto.toml (28 L)}` & `docs/agent-playbooks/GOVERNANCE-SSOT.md` (57 L): Wave B contracts.

## Tasks & Acceptance

**Execution (2-Wave / 6-Micro-Lot Sequential Plan, <= 6 files/lot):**

### Wave A — Deterministic Tooling (`scripts/`)

#### Lot 1a — Phase 0 Scouting (`--story`) & Search Ergonomics (5 files)
- [x] `scripts/agent_check_lib/scout_story.py` (new) -- Parse story frontmatter (`story_id`/`context`/`depends_on`/`covers`) and `## Target Files` / `## Scope` paths, derive `<story_id>`, and raise `ScoutStoryError` (`exit 2`) on missing file or zero targets.
- [x] `scripts/scout_pack.py` -- Add `--story <path>`, default `.agent_check/tmp/scout_pack-<story_id>.md` when `--story` is passed, emit freshness metadata header, and exit `2` with hint on `ScoutStoryError`.
- [x] `tests/unit/tooling/test_scout_pack.py` -- Test valid frontmatter story, no-frontmatter story, missing path (`exit 2`), empty targets (`exit 2`), and default output paths.
- [x] `scripts/agent_search.py` -- Add `--regex` alias for `--pattern` and emit a single-line canonical usage example on `argparse` error.
- [x] `tests/unit/tooling/test_agent_search.py` -- Test `--regex` alias, conflict handling, and usage example on CLI error.

#### Lot 1b — `mutmut` Batch Runner & Strict `exit 2` Validation (4–5 files)
- [x] `scripts/agent_check_lib/_mutmut_ephemeral.py` -- Add `MutmutValidationError` and fail closed on empty `only_mutate`/`test_selection` and missing or mismatched baseline `package`/`only_mutate`.
- [x] `scripts/agent_check_lib/mutmut_batch.py` (new) -- Load/validate `--batch <manifest.json>`, run all targets sequentially (continuing remaining targets on mutation/test failure `exit 1`), write `.agent_check/tmp/mutmut-results-<story_id>.json`, and print consolidated Markdown table.
- [x] `scripts/agent_check_lib/mutmut_gate.py` -- Refactor reusable `execute_mutmut_gate`, make `--package` / `--batch` mutually exclusive, add `--story-id` / `--results-out`, and exit `2` on `MutmutValidationError`.
- [x] `tests/unit/tooling/test_mutmut_batch.py` (new) -- Test batch execution, partial-failure continuation (`exit 1` + full report), JSON schema, and all 3 `exit 2` validation guards.
- [x] `tests/unit/tooling/test_mutmut_gate.py` -- Update validation exit-code assertions (`1` -> `2`) only if tightened guards break existing checks (`<= 400 L`).

#### Lot 2a — Stateful Fixer Hard-Cap (4 files)
- [x] `scripts/agent_check_lib/fixer_guard.py` (new) -- Atomic `.agent_check/state/<story_id>.json` state (`max_fixer_calls=3`, `max_consecutive_failures=2`), `--check` (`exit 2` + `HALT_OPERATOR_REQUIRED`), `--record-dispatch` (`fixer_calls += 1`), `--record-outcome --success|--failure` (`consecutive_failures` only), `--reset --operator-ack`.
- [x] `scripts/agent_check.py` -- Register `fixer-guard` subcommand and `--story-id` on `gate`.
- [x] `scripts/agent_check_lib/gate_runner.py` -- Add `fixer_guard` field to `GateVerdict`, evaluate `story_id` on `post-worker`/`post-fixer`, and fail the gate on cap breach (`<= 400 L`).
- [x] `tests/unit/tooling/test_fixer_guard.py` (new) -- Test cap boundaries, zero double-counting between dispatch/outcome, `--reset --operator-ack`, and `gate --profile post-worker --story-id` breach failure.

#### Lot 2b — 0-Token TLR `mutmut` & Triage Automation (5 files)
- [x] `scripts/tlr_generator_lib/mutmut_render.py` (new) -- Load `--mutmut-results` JSON, render `§3` `mutmut` Markdown table, load `.agent_check/tmp/triage-<story_id>.json` fallback, and resolve `.agent_check/tmp/scout_pack-<story_id>.md` when `--story` is given.
- [x] `scripts/generate_story_tlr.py` -- Add `--story`, `--mutmut-results`, `--triage-json`, and auto-resolve `.agent_check/tmp/scout_pack-<story_id>.md` (with explicit `--scout-pack` override).
- [x] `scripts/tlr_generator_lib/renderer.py` -- Render `mutmut` table in `§3.2`, triage fallback in `§3.5`, and change default status fallback from `"done"` to `"built"` (`<= 400 L`).
- [x] `scripts/tlr_generator_lib/__init__.py` -- Export `mutmut_render` helpers.
- [x] `tests/unit/tooling/test_tlr_mutmut_and_triage.py` (new) -- Verify deterministic `mutmut` table, triage fallback, `--story` scout-pack resolution + override, `status: built` default, and `check_implementation_docs.py` compliance.

### Wave B — BMAD Contracts & Drift Regression Test (`_bmad/custom/`) — Execute in Fresh Session (`Q-08`)

#### Lot 3 — Worker Agent Contracts (2 files)
- [x] `_bmad/custom/rules.toml` -- Require worker `ruff check`, `mypy --strict`, targeted `pytest`; forbid worker `run_mutmut_gate.py`; reinforce `R-CORE-12`; require `scout_pack.py --story` precondition + `<= 10` tool calls on `bmad-scout`; keep stateless `bmad-fixer-worker` scope.
- [x] `docs/agent-playbooks/GOVERNANCE-SSOT.md` -- Sync concise cross-references for worker `mypy --strict`, no-`mutmut`, `scout_pack.py --story`, `fixer-guard`, and `run_mutmut_gate.py --batch`.

#### Lot 4 — Orchestrator Discipline, `Q-08` Waves & CLI Drift Test (4 files)
- [x] `_bmad/custom/rules.toml` -- Enforce `fixer-guard --story <id> --check` before `bmad-fixer-worker` (`exit 2` -> immediate operator `HALT`) and forbid parent shell fan-out (`run_mutmut_gate.py --batch` / single multi-path `pytest`).
- [x] `_bmad/custom/bmad-build.toml` -- Add `Q-08` wave partitioning (`> 3` lots or `> 25` files), Checkpoint 1 artifact-write hygiene, and `on_complete` `generate_story_tlr.py --story <id> --plan ... --mutmut-results ...` (default `status: built`).
- [x] `_bmad/custom/bmad-build-auto.toml` -- Mirror `Q-08` wave/KV-cache hygiene, `fixer-guard`, and `on_complete` TLR command.
- [x] `tests/unit/tooling/test_bmad_cli_drift.py` (new) -- Scan `_bmad/custom/*.toml` for `scripts/*.py` subcommands/flags and assert each exists in `--help`.

**Acceptance Criteria:**
- REQ-09: WHEN `scout_pack.py --story <path>` runs, it resolves targets/queries at 0 tokens, writes `.agent_check/tmp/scout_pack-<story_id>.md` with a freshness header, and exits `2` on missing/empty targets; `agent_search.py` supports `--regex` and emits a canonical example on `argparse` error.
- REQ-10: WHEN `run_mutmut_gate.py --batch <manifest.json>` runs, it executes all targets in one invocation, continues on mutation failure (`exit 1`), always writes `.agent_check/tmp/mutmut-results-<story_id>.json` and Markdown summary, and exits `2` on empty `only_mutate`/`test_selection` or baseline metadata mismatch/omission.
- REQ-11: WHEN `agent_check.py fixer-guard --story <id>` runs, it enforces `fixer_calls < 3` and `consecutive_failures < 2` on disk without double-counting dispatch vs outcome, requires `--operator-ack` to reset, and causes `gate --profile post-worker --story-id <id>` to fail on breach.
- REQ-12: WHEN `generate_story_tlr.py` runs with `--mutmut-results` and optional `--story`, it deterministically renders the `§3` `mutmut` table, triage JSON fallback, auto-resolved `scout_pack-<story_id>.md`, and `status: built` fallback.
- REQ-13: WHEN Wave B contracts and `test_bmad_cli_drift.py` run, every CLI flag referenced in `_bmad/custom/*.toml` matches `--help` and `lint_agent_governance.py` passes cleanly.

## Implementation Notes

- Phase 0 initialized `.venv`, ran `preflight_story_scope.py` (`passed: true`), and generated `.agent_check/scout_pack.md`.
- **Lot 1a (5/5 files complete):** Added `scripts/agent_check_lib/scout_story.py` (`147 L`), updated `scripts/scout_pack.py` (`395 L`) and `scripts/agent_search.py` (`220 L`), and extended `tests/unit/tooling/test_scout_pack.py` (`302 L`) + `tests/unit/tooling/test_agent_search.py` (`108 L`). `gate --profile post-worker` (`6/6` checks) and `pytest` (`44 passed`) passed.
- **Lot 1b (5/5 files complete):** Hardened `scripts/agent_check_lib/_mutmut_ephemeral.py` (`242 L`), added `scripts/agent_check_lib/mutmut_batch.py` (`245 L`), updated `scripts/agent_check_lib/mutmut_gate.py` (`365 L`), added `tests/unit/tooling/test_mutmut_batch.py` (`296 L`), and aligned 5 exit-code assertions (`1` -> `2`) in `tests/unit/tooling/test_mutmut_gate.py` (`397 L`). `gate --profile post-worker` (`6/6` checks) and `pytest` (`13 passed`) passed.
- **Lot 2a (4/4 files complete):** Added `scripts/agent_check_lib/fixer_guard.py` (`219 L`), wired `fixer-guard` and `gate --story-id` in `scripts/agent_check.py` (`282 L`), integrated `fixer_guard` in `scripts/agent_check_lib/gate_runner.py` (`399 L`), and added `tests/unit/tooling/test_fixer_guard.py` (`246 L`). `gate --profile post-worker` (`6/6` checks) and `pytest` (`30 passed`) passed.
- **Lot 2b (5/5 files complete):** Added `scripts/tlr_generator_lib/mutmut_render.py` (`159 L`), updated `scripts/generate_story_tlr.py` (`203 L`), `scripts/tlr_generator_lib/renderer.py` (`387 L`), and `scripts/tlr_generator_lib/__init__.py` (`51 L`), and added `tests/unit/tooling/test_tlr_mutmut_and_triage.py` (`244 L`). `gate --profile post-worker` (`6/6` checks) passed.
- **Lot 3 (2/2 files complete):** Updated `_bmad/custom/rules.toml` (`128 L`) and `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`57 L`) with worker `ruff check`/`mypy --strict`/targeted `pytest`, no-`mutmut` in workers, `scout_pack.py --story` precondition + `<= 10` `bmad-scout` turns, `fixer-guard`, and `--batch` cross-references. `gate --profile post-worker --story-id orc-03` (`6/6` checks), `lint_agent_governance.py` (`0` drift), and `pytest` (`24 passed`) passed.
- **Lot 4 (5/5 files complete):** Fixed `%%` argparse escaping in `scripts/agent_check_lib/mutmut_gate.py` (`367 L`), updated `_bmad/custom/{rules.toml (129 L), bmad-build.toml (33 L), bmad-build-auto.toml (30 L)}` with `fixer-guard --check` hard HALT, no parent shell fan-out, `Q-08` wave partitioning, Checkpoint 1 KV-cache hygiene, and `on_complete` TLR command, and added `tests/unit/tooling/test_bmad_cli_drift.py` (`279 L`, `< 0.3 s` runtime). `gate --profile post-fixer --story-id orc-03` (`6/6` checks) passed after formatting `test_bmad_cli_drift.py` via stateless `bmad-fixer-worker`.
- **T-D3 Review & Fixer Pass (5/5 files complete):** Extracted `evaluate_gate_fixer_guard` in `scripts/agent_check_lib/fixer_guard.py` (`252 L`) so `gate --profile post-fixer` allows the 3rd permitted fixer call on passing checks and catches `FixerGuardError` fail-closed while keeping `scripts/agent_check_lib/gate_runner.py` at `399 L`; fixed `kebab=True` and whitespace-only fallback in `scripts/tlr_generator_lib/mutmut_render.py` (`164 L`); added `post-fixer` and `--triage-json` tests in `tests/unit/tooling/test_fixer_guard.py` (`307 L`) and `tests/unit/tooling/test_tlr_mutmut_and_triage.py` (`301 L`). `gate --profile post-fixer --story-id orc-03` (`6/6` checks) and `pytest` (`40 passed`) passed.

## Plan Change Log

## Review Triage Log

| Finding | Lens(es) | Verdict | Route | Evidence & Disposition |
|---|---|---|---|---|
| 3rd allowed `bmad-fixer-worker` attempt (`calls=3`) fails `gate --profile post-fixer` | `arch-orcia` #1 | `high` | `patch` | `fixer_guard.py:105` sets `cap_breached` at `calls>=3` and `gate_runner.py:380-383` applies it identically to `post-fixer`; extract `evaluate_gate_fixer_guard` in `fixer_guard.py` so `post-fixer` passes on `calls==3` when checks pass and `failures<2`. |
| `gate --profile post-fixer --story-id` lacks `fixer-guard` execution test | `verification-gap` #1 | `medium` | `patch` | `test_fixer_guard.py:191-246` only tested `post-worker` and `pre-merge`; add `post-fixer` pass/fail tests in `test_fixer_guard.py`. |
| Unhandled `FixerGuardError` in `gate_runner.py` on corrupt state / invalid `story_id` | `edge-case-hunter` #1, `arch-orcia` #3 | `medium` | `patch` | `gate_runner.py:381` calls `evaluate_fixer_guard_state` without catching `FixerGuardError`; handle inside `evaluate_gate_fixer_guard` to fail closed into `GateVerdict`. |
| `load_triage_fallback` omits `kebab=True` and `_pick` treats whitespace as truthy | `edge-case-hunter` #2 & #5, `arch-orcia` #2 | `medium` | `patch` | `mutmut_render.py:133` misses lowercase `triage-orc-03.json` for `--story ORC-03`, and L116 skips fallback keys on whitespace strings; fix both in `mutmut_render.py`. |
| Explicit `--triage-json` valid & missing-file guard unverified | `verification-gap` #2 | `medium` | `patch` | `test_tlr_mutmut_and_triage.py` only tested implicit discovery; add CLI tests for explicit valid and missing `--triage-json` + uppercase `--story`. |
| `mutmut_batch.py` pre-validation of `pyproject.toml`/`src/` per target | `edge-case-hunter` #3, `arch-orcia` #4 | `low` | `rejected` | Unlikely in normal generated manifests and adds extra preflight guard logic beyond `REQ-10`. |
| `mutmut_gate.py` ignores extra single-target flags alongside `--batch` | `edge-case-hunter` #4 | `low` | `rejected` | `--package`/`--batch` mutual exclusion is already enforced; rejecting ignored flags adds unnecessary CLI surface complexity. |
| `scout_story.py` error hint mentions `--targets` when `--story` is empty | `arch-orcia` #5 | `low` | `rejected` | Minor cosmetic prose; `REQ-09` mandates `exit 2` on empty story targets. |

## Verification

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/tooling/{test_scout_pack,test_agent_search,test_mutmut_batch,test_fixer_guard,test_tlr_mutmut_and_triage,test_bmad_cli_drift}.py` | Covers `--story` scouting, `--regex`, `--batch` + `exit 2` guards, `fixer-guard`, TLR `mutmut`/triage, and BMAD CLI drift |
| **L1b — TS/Vitest** | N/A | — | N/A: Python tooling and BMAD TOML/Markdown contracts only |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: No database, Redis, or SeaweedFS changes |
| **L3 — Contract** | N/A | — | N/A: No OpenAPI/connector schema changes |
| **L4 — Evals ($0)** | N/A | — | N/A: Deterministic CLI/prompt checks verified in L1a |
| **Security/Red-Team** | N/A | — | N/A: No auth/RBAC/SSRF runtime changes |
| **L5 — Playwright E2E** | N/A | — | N/A: No web UI or E2E spec changes |

**Commands:**
- `.venv/bin/ruff check <touched_files>`
- `.venv/bin/mypy --strict <touched_py_files>`
- `.venv/bin/pytest tests/unit/tooling/test_scout_pack.py tests/unit/tooling/test_agent_search.py tests/unit/tooling/test_mutmut_gate.py tests/unit/tooling/test_mutmut_batch.py tests/unit/tooling/test_fixer_guard.py tests/unit/tooling/test_deterministic_gate_runner.py tests/unit/tooling/test_generate_story_tlr.py tests/unit/tooling/test_tlr_mutmut_and_triage.py --no-cov -q`
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker`
- `.venv/bin/python scripts/lint_agent_governance.py`
