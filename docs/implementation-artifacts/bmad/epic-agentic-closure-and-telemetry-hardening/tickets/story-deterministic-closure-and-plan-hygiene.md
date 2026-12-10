---
id: 1
type: story
title: "Deterministic Closure and Plan Hygiene"
parent: epic-agentic-closure-and-telemetry-hardening
covers: [REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-06]
okrs: [OKR-1, OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [scripts/agent_check.py, scripts/check_implementation_docs.py, scripts/generate_story_tlr.py, scripts/tlr_generator_lib/renderer.py, scripts/preflight_story_scope.py, _bmad/custom/bmad-build.toml, _bmad/custom/bmad-build-auto.toml, _bmad/custom/rules.toml, docs/agent-playbooks/GOVERNANCE-SSOT.md]
after: []
refined: true
hitl: false
risk: medium
---

# Deterministic Closure and Plan Hygiene

## Description

Consolidate `on_complete` steps 1–8 into one fail-closed `agent_check.py close-story` command, enforce v7 TLR telemetry checks and non-stuttered filenames, warn on oversized plans, and embed Q-08, gate-isolation, scout-pack link, and secret-allowlist guards into `_bmad/custom/bmad-build*.toml`.

## Requirements

- **REQ-01 (OKR-1) — Unified Deterministic Closure Command:** WHEN `agent_check.py close-story` runs on a built plan, the runner shall execute `on_complete` steps 1 through 8 sequentially.
- **REQ-02 (OKR-1) — Fail-Closed Closure Preconditions:** IF plan status is not `built` or `done` or `baseline_revision` is empty or `NO_VCS`, THEN `close-story` shall exit non-zero before running steps.
- **REQ-03 (OKR-1) — v7 TLR Telemetry Enforcement:** WHEN `check_implementation_docs.py` validates non-exempt active reports dated `>= 2026-12-11`, the validator shall require a `pre-merge` gate verdict plus `### 3.4` telemetry.
- **REQ-04 (OKR-1) — Canonical Non-Stuttered TLR Filenames:** WHEN `derive_tlr_filename` builds a report filename from story key and title, the generator shall omit duplicate `story-` prefixes or repeated slug segments.
- **REQ-05 (OKR-2) — Plan Token Budget Preflight Gate:** IF a story plan exceeds `1,600` estimated tokens, THEN `preflight_story_scope.py` shall emit a plan-oversize warning citing the `1,300`-token target.
- **REQ-06 (OKR-2) — Build Workflow Hygiene and Q-08 Guards:** WHEN `_bmad/custom/bmad-build*.toml` renders workflows, the rules shall mandate `close-story`, Q-08 stop, isolated gates, path-linked scout packs, and allowlisted `baseline_revision:`.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Zero Governance and Toolchain Regression), `INV-2` (Historical TLR Immutability), `INV-3` (Upstream BMAD Skill Isolation), `INV-4` (Fail-Closed Closure Guards)
- Must not change: Existing `diff-cover >= 80%`, Tier-1 `>= 80%`, or `<= 1.0 s` unit budget thresholds, immutable TLRs dated `<= 2026-12-10` or under `archive-v6/`, or upstream `.agents/skills/bmad*` files; `close-story` runs steps 1–8 and never runs `git push` (Step 9 local closure commit stays in `_bmad/custom/bmad-build*.toml`).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | Valid `built` plan with `baseline_revision` passed to `agent_check.py close-story` | Steps 1–8 (`full -> pre-merge -> budget -> token-report -> generate-tlr -> site:sync -> check_docs -> site:check`) run sequentially and exit `0` | Unit test (`agent_check` runner) |
| REQ-02 | Plan with `status: in-progress`, missing `baseline_revision`, or `NO_VCS` | `close-story` exits non-zero before invoking `full` or `generate_story_tlr.py` | Negative unit test |
| REQ-03 | Active report `>= 2026-12-11` missing `pre-merge` or `### 3.4` vs `<= 2026-12-10` or `telemetry_exempt: true` | `check_implementation_docs.py` fails on non-exempt `>= 2026-12-11` gap and passes legacy/exempt files | Unit test (`check_implementation_docs`) |
| REQ-04 | `derive_tlr_filename` with `story_ref="story-guardrails-..."` or `orc-03` matching title prefix | Emits single `story-` prefix without repeated slug tokens | Unit test (`test_generate_story_tlr.py`) |
| REQ-05 | Plan file exceeding `1,600` estimated tokens passed to `preflight_story_scope.py` | Output includes plan-oversize warning citing `1,300`-token target | Unit test (`test_preflight_and_governance_lint.py`) |
| REQ-06 | Updated `_bmad/custom/bmad-build*.toml` | Rendered `resolve_customization.py` output for `bmad-build` & `bmad-build-auto` asserts all 5 guards (`close-story`, Q-08 stop, isolated gates, path-linked scout packs, allowlisted `baseline_revision:`); `lint_agent_governance.py` & `static` exit `0` | Unit test (`test_stage_diff_and_bmad_overrides.py`) + CLI |

Verify: Running tooling unit tests for `close-story`, `check_implementation_docs`, `derive_tlr_filename`, `preflight_story_scope`, rendered `bmad-build*` overrides, plus `resolve_customization.py --check` and `agent_check.py static` exits `0`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-agentic-closure-and-telemetry-hardening/epic-agentic-closure-and-telemetry-hardening.md`, section Requirements
- strategy — `docs/strategy/strategie-agentique-hybride.md`, §3–§5
- governance — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, §3 and §5
- custom — `_bmad/custom/bmad-build.toml`, `persistent_facts` and `on_complete`

## Notes

- Decision (2026-12-10): Enforce `pre-merge` + `### 3.4` telemetry checks only on non-exempt active reports dated `>= 2026-12-11` (`INV-2`).
- Decision (2026-12-10): Also update `.agents/skills/bmod-eng-guardrails/scripts/eng_guardrails_cli.py` ONLY if needed for `close-story` exposure while leaving installed upstream `.agents/skills/bmad*` untouched (`INV-3`).
- Decision (2026-12-10): `close-story` executes `on_complete` steps 1–8 and exposes `--conv` for Story 2 passthrough; Step 9 (selective local closure commit & `git status --porcelain` check) remains in `_bmad/custom/bmad-build*.toml`.
