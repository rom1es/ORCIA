---
id: 10
type: story
title: "Hybrid Agentic Simplifications, Always-On Tooling & 400L Alignment"
parent: backlog
invariants: [R-CORE-01, R-CORE-11, R-CORE-12, R-CORE-13]
context:
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - AGENTS.md
  - _bmad/custom/rules.toml
  - _bmad/custom/eng-guardrails.toml
after: []
refined: true
hitl: false
risk: medium
---

# Hybrid Agentic Simplifications, Always-On Tooling & 400L Alignment

## Description

Expose `scout_pack.py` and `agent_check.py close-story` concisely in `AGENTS.md`, enforce `DEBUG_PRINT_LIMIT=1000` in Vitest config instead of BMAD prose, align the legacy 300-line AST check to `R-CORE-11` (`<= 400` L), and simplify BMAD custom rules around the Hybrid profile with deduplicated rules and lenses.

## Requirements

- **REQ-01 — Always-on tooling exposure:** WHEN agents read root instructions, `AGENTS.md` shall expose `scout_pack.py` and `agent_check.py close-story` within `4,096` B (or `5,120` B max).
- **REQ-02 — Deterministic Vitest print limit:** WHEN frontend tests run, `apps/web/package.json` and `apps/web/vitest.config.ts` shall enforce `DEBUG_PRINT_LIMIT=1000` without BMAD prose rules.
- **REQ-03 — Line-count cap alignment:** WHEN `test_story_26_4a` audits Story 26.4a files, the assertion shall enforce `<= 400` lines per `R-CORE-11`.
- **REQ-04 — Hybrid profile default:** WHEN a story is single-lot (`<= 12` files), BMAD custom workflows shall default to Hybrid (`1` `quick` flash lens) and reserve `bmad-dev-worker` for multi-lot waves.
- **REQ-05 — Thorough review scoping & deduplication:** WHEN resolving BMAD custom TOMLs, shared `persistent_facts` and lenses shall be deduplicated while scoping `thorough` (`3` lenses) to Tier-1, security, or epic closure.
- **REQ-06 — Fail-closed governance gate:** IF any governance linter, customization schema check, or runtime-exclusion check fails, THEN validation shall exit non-zero.

## Invariants & Boundaries

- Binding invariants: `R-CORE-01` (`.venv/bin/*` tooling), `R-CORE-11` (`<= 400` L modules, TLR §1–§2 pre-edit & §3 at closure), `R-CORE-12` (`agent_check.py` and 0-token code-intel), `R-CORE-13` (`Q-08` session rotation & compact plans).
- Must not change: zero runtime code changes under frontend or backend packages (only `apps/web/package.json` and `apps/web/vitest.config.ts` test config); stay `<= 15` files; preserve non-code skill exclusions (`bmad-brainstorming`, `bmad-party-mode`, `bmad-forge-idea`, `bmad-ingest`, `bmad-shard-pro`, `bmad-advanced-elicitation`); preserve `"Approve and stop"` strictly in `bmad-build.toml`; preserve blind `edge-case-hunter` raw-JSON contract and `on_complete` closure in `bmad-build.toml` and `bmad-build-auto.toml`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | Root `AGENTS.md` byte & governance lint | `AGENTS.md` lists `scout_pack.py` and `close-story` within cap (`<= 4096` B or `5120` B) | `check_agent_rules.py`, `lint_agent_governance.py` |
| REQ-02 | Web test script & Vitest config | `DEBUG_PRINT_LIMIT=1000` set in Vitest script/config; absent from `rules.toml` | Tooling unit test + config inspection |
| REQ-03 | Story 26.4a AST size test | `test_zero_runtime_ddl_and_zero_ephemeral_httpx_clients_and_file_size_cap` enforces `<= 400` L | `.venv/bin/pytest` on `test_story_26_4a*` |
| REQ-04 | Single-lot vs multi-lot & Tier-1 routing | Resolved `bmad-build`/`bmad-build-auto` default to Hybrid; multi-lot uses `bmad-dev-worker`; Tier-1/security/closure uses `thorough` | `resolve_customization.py --check` + tooling tests |
| REQ-05 | Merged BMAD custom TOMLs | Zero duplicate `persistent_facts` or lenses across TOMLs; resolved skills pass schema & contract tests | Tooling unit suite + `resolve_customization.py` |
| REQ-06 | Scope & runtime constraint | `<= 15` files touched; zero runtime edits in app or package sources; `static` exits `0` | `git diff --stat` + `agent_check.py static` |

Verify: `check_agent_rules.py`, `lint_agent_governance.py`, `resolve_customization.py --check`, targeted tooling unit tests plus `test_story_26_4a`, and `agent_check.py static` all exit `0`.

## References

- governance — docs/agent-playbooks/GOVERNANCE-SSOT.md
- rules — AGENTS.md
- custom — _bmad/custom/rules.toml
- guardrails — _bmad/custom/eng-guardrails.toml

## Notes

- Standalone governance/tooling simplification story; stay `<= 15` files with zero runtime changes in app or package sources; never push.
- Target files:
  - `AGENTS.md`
  - `apps/web/package.json`
  - `apps/web/vitest.config.ts`
  - `tests/unit/test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py`
  - `_bmad/custom/rules.toml`
  - `_bmad/custom/bmad-build.toml`
  - `_bmad/custom/bmad-build-auto.toml`
  - `_bmad/custom/bmad-code-review.toml`
  - `tests/unit/tooling/test_bmad_cli_drift.py`
  - `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py`
- Conditional fallback only if `AGENTS.md > 4,096 B` (currently `3,766 B` with `330 B` headroom): update `max_agents_bytes = 5120` in `_bmad/custom/eng-guardrails.toml` and `guardrails_config.py`.
