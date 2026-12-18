---
id: 2
type: story
title: "Execution Architecture T-D3 Review Discipline and Strategy Sync"
parent: "epic-finops-hardening-wave-3"
covers: [REQ-06, REQ-07, REQ-08, REQ-09, REQ-10, REQ-11]
okrs: [OKR-1, OKR-2]
invariants: [INV-1, INV-4, INV-5]
context:
  - _bmad/custom/bmad-build.toml
  - _bmad/custom/rules.toml
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/strategy/strategie-agentique-hybride.md
  - tests/unit/tooling/test_bmad_cli_drift.py
  - tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py
  - tests/unit/tooling/test_read_waste_governance_rules.py
after: [1]
refined: true
hitl: false
risk: medium
---

# Execution Architecture T-D3 Review Discipline and Strategy Sync

## Description

Codifies the Wave 3 orchestration rules and strategy documentation updates (`FIN-01`, `FIN-02`, `FIN-03`, `FIN-04`, `FIN-09`, `FIN-11`) across `_bmad/custom/bmad-build.toml`, `_bmad/custom/rules.toml`, `docs/agent-playbooks/GOVERNANCE-SSOT.md`, and `docs/strategy/strategie-agentique-hybride.md` so execution threads stay below `220k` tokens / `65` turns, post-close Git threads run isolated, KV-cache cliffs are avoided, and `T-D3` review tiering constrains `deep` (`3.0x`) usage to `<= 7%`.

## Requirements

- **REQ-06 (OKR-1) — Mandatory 2-Session `Q-08` Split (`FIN-01`):** `_bmad/custom/bmad-build.toml` and `GOVERNANCE-SSOT.md` shall mandate the 2-session `Q-08` Exec split or `bmad-dev-worker` delegation capped at `220k` tokens or `65` turns.
- **REQ-07 (OKR-1, OKR-2) — Post-Close Git Thread Isolation (`FIN-02`):** `_bmad/custom/bmad-build.toml` and `docs/strategy/strategie-agentique-hybride.md` shall define `Q-08b` forbidding post-close `git commit` or `merge` in `> 200k`-token or `> 5 min` idle threads.
- **REQ-07b (OKR-1, OKR-2) — Fresh Git Thread Cost Ceiling (`FIN-02`):** Rule `Q-08b` shall require post-close Git operations to execute in a fresh dedicated Git thread (`<= 0.35M WtU`).
- **REQ-08 (OKR-1, OKR-2) — Post-`exit_plan_mode` KV-Cache Hygiene (`FIN-03`):** `_bmad/custom/rules.toml` and `_bmad/custom/bmad-build.toml` shall forbid backgrounding short commands right after `exit_plan_mode` and forbid serial raw `pytest` loops.
- **REQ-08b (OKR-1, OKR-2) — Impact, `fmt-fix`, and Zero-Re-Read Enforcement (`FIN-03`):** `_bmad/custom/rules.toml` and `_bmad/custom/bmad-build.toml` shall mandate `agent_check.py impact`, `fmt-fix`, zero `&&` chains, and zero post-edit confirmatory re-reads.
- **REQ-09 (OKR-2) — Strict `T-D3` Review Cadence (`FIN-04`):** `bmad-build.toml` and `rules.toml` shall default reviews to `flash`-only and restrict `arch-orcia` (`deep 3.0x`) to Tier-1, contract/schema, or epic audits.
- **REQ-09b (OKR-2) — `arch-orcia` Turn and Read Cap (`FIN-04`):** `bmad-build.toml` and `rules.toml` shall cap `arch-orcia` at `<= 12` turns and `<= 15` `read_file` calls on `diff-<sha>.diff` plus `diff-<sha>-signatures.md`.
- **REQ-10 (OKR-1) — Lean Planning Handshake (`FIN-09`):** `_bmad/custom/bmad-build.toml` shall enforce `< 60k` planning context, `phase0` plus `scout_pack` on turn 1, and a single batched `exit_plan_mode` write handoff.
- **REQ-11 (OKR-1, OKR-2) — Strategy SSOT Sync (`FIN-11`):** `docs/strategy/strategie-agentique-hybride.md` shall document the 11-step `close-story`, `phase0`, `fmt-fix`, split receipts, Native Plan-Execute 2-session contract, `Q-08b`, and `T-D3` matrix.

## Invariants & Boundaries

- Binding invariants: `INV-1 — Zero Coverage and Security Posture Regression`, `INV-4 — Governance SSOT and Custom Contract Integrity`, `INV-5 — AD-17 Quality Gates and File Size Cap`.
- Must preserve existing `test_bmad_tickets_layout.py` contracts in `_bmad/custom/bmad-build.toml` (`{plan_file}`, `built`/`done`/`blocked`, `--base-rev`, `agent_check.py close-story`, `Step 9`, `git status --porcelain`, `git push`).
- Prose edits in `GOVERNANCE-SSOT.md` and `docs/strategy/strategie-agentique-hybride.md` must pass repository markdown hygiene checks.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-06 | Given updated `_bmad/custom/bmad-build.toml` and `GOVERNANCE-SSOT.md`, when inspected by governance tests, then 2-session `Q-08` split (`post-worker` stop before Session B `stage-diff`/`close-story`), `bmad-dev-worker` option, and `220k` / `65`-turn caps are present | `Q-08` split and `220k`/`65` caps enforced without breaking `on_complete` contracts | `L1a` unit test in `test_bmad_cli_drift.py` & `test_guardrails_ssot_and_p2_hardening.py` |
| REQ-07 | Given `_bmad/custom/bmad-build.toml` and `docs/strategy/strategie-agentique-hybride.md`, when checked, then `Q-08b` forbids post-close `git commit`/`merge` in `> 200k` or `> 5 min` idle threads and requires a `<= 0.35M WtU` Git thread | `Q-08b` rule matches identically across config and strategy SSOT | `L1a` unit test in `test_guardrails_ssot_and_p2_hardening.py` |
| REQ-08 | Given `_bmad/custom/rules.toml` and `_bmad/custom/bmad-build.toml`, when validated, then post-`exit_plan_mode` short-command backgrounding ban, `impact`, `fmt-fix`, `0` `&&` chains, and `0` confirmatory re-reads are codified | All KV-cache cliff and read-waste rules active | `L1a` unit test in `test_read_waste_governance_rules.py` |
| REQ-09 | Given `_bmad/custom/bmad-build.toml` and `_bmad/custom/rules.toml`, when validated, then `flash`-only default (`edge-case-hunter` + `verification-gap`), narrow `arch-orcia` triggers, and `<= 12` turns / `<= 15` reads on `diff-<sha>` + signatures are present | `T-D3` matrix and `arch-orcia` caps enforced | `L1a` unit test in `test_bmad_cli_drift.py` & `test_read_waste_governance_rules.py` |
| REQ-10, REQ-11 | Given updated `bmad-build.toml` and `docs/strategy/strategie-agentique-hybride.md`, when checked, then `< 60k` planning batch handoff (`story_intent.md`, `*-plan.md`, `preflight`) and all 11-step `close-story`/`phase0`/`fmt-fix`/split-receipt sections match repo reality | Zero SSOT drift between strategy doc and CLI tooling | `L1a` unit test in `test_guardrails_ssot_and_p2_hardening.py` & `test_bmad_tickets_layout.py` |

Verify: AD-17 impacted layers: `governance/docs/tooling` (`L1a` units) only (`api`/`core`/`connectors`/`web`: N/A). Run `.venv/bin/pytest tests/unit/tooling/test_bmad_cli_drift.py tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py tests/unit/tooling/test_read_waste_governance_rules.py tests/unit/tooling/test_bmad_tickets_layout.py -q` and `.venv/bin/python scripts/agent_check.py static`.

## References

- epic — `docs/implementation-artifacts/bmad/epic-finops-hardening-wave-3/epic-finops-hardening-wave-3.md`, `REQ-06..REQ-11`
- build-toml — `_bmad/custom/bmad-build.toml`, `workflow.on_complete` & review cadence
- rules-toml — `_bmad/custom/rules.toml`, KV-cache & read-waste rules
- ssot — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, Q-08 execution governance
- strategy — `docs/strategy/strategie-agentique-hybride.md`, Wave 3 FinOps strategy

## Notes

- Depends on Story 1 (`after = [1]`) so `fmt-fix` and `diff-<short_sha>-signatures.md` exist before `FIN-03`, `FIN-04`, and `FIN-11` reference them.
- Check whether `docs/strategy/strategie-agentique-hybride.md` is exempted or included in `test_check_markdown_english.py` before editing, and keep `GOVERNANCE-SSOT.md` English-only.
