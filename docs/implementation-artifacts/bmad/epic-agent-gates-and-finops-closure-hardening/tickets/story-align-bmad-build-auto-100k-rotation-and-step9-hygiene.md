---
id: 2
type: story
title: "Align bmad-build-auto 100k Rotation and Step 9 Hygiene"
parent: "epic-agent-gates-and-finops-closure-hardening"
covers: [REQ-04, REQ-05, REQ-06]
okrs: [OKR-2]
invariants: [INV-3, INV-4, INV-5]
context:
  - _bmad/custom/bmad-build-auto.toml
  - _bmad/custom/bmad-build.toml
  - _bmad/custom/rules.toml
  - AGENTS.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/strategy/strategie-agentique-hybride.md
  - scripts/lint_agent_governance.py
  - scripts/check_agent_rules.py
  - tests/unit/tooling/test_preflight_and_governance_lint.py
  - tests/unit/tooling/test_bmad_cli_drift.py
  - tests/unit/tooling/test_bmad_tickets_layout.py
  - tests/unit/tooling/test_stage_diff_and_bmad_overrides.py
  - tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py
after: [1]
refined: true
hitl: false
risk: medium
---

# Align bmad-build-auto 100k Rotation and Step 9 Hygiene

## Description

Fix 2 (P1) aligns `bmad-build-auto.toml` with `bmad-build.toml` on `Q-08` 2-session split (`FIN-01`) and `Q-08b` Git isolation, lowers proactive pre-`close-story` / Exec-B rotation to `> 100k` tokens or `> 45` turns, and rewrites Step 9 as four separate `run_command` sub-steps banning `&&` (`R-CORE-12`).

## Requirements

- **REQ-04 (OKR-2) — Align `bmad-build-auto.toml`:** Propagate `FIN-01` (Exec-A stops at `post-worker`; Exec-B reviews, triages, closes), `Q-08b` (`> 200k`, `idle > 5 min`, `0.35M WtU`), `<plan_uuid>,<exec_a_uuid>,<exec_b_uuid>` `--conv` template, and `NotificationTimeoutSeconds >= 600s` (`> 150k`).
- **REQ-05 (OKR-2) — `> 100k` Rotation Trigger:** Lower proactive pre-`close-story` / Exec-B rotation from `150k-180k` to `> 100k` tokens or `> 45` turns (handing off only `{plan_file}` and `.agent_check/gate_verdict.json`) across `bmad-build-auto.toml`, `bmad-build.toml`, `rules.toml`, `AGENTS.md`, `GOVERNANCE-SSOT.md`, and `strategie-agentique-hybride.md`. Keep `> 150k` for async timeout guard and `220k` / `65` turns hard cap.
- **REQ-06 (OKR-2) — Explicit Step 9 Sub-Steps:** Rewrite Step 9 in both build TOMLs (and strategy §4.4) as separate `run_command` calls (`9a` `git add`, `9b` `git diff --cached --quiet`, `9c` conditional `git commit` when `9b` exits `1`, `9d` `git status --porcelain`) with explicit `&&` and `git push` bans.

## Impact Analysis & Adjusted Plan

1. **Hidden `AGENTS.md` Coupling (`INV-3`):** `test_lot2_rotation_async_tlr_guardrails_and_finops_audit_skill` asserts `"150k"` and `"180k"` in `AGENTS.md`, `bmad-build.toml`, `rules.toml`, and `GOVERNANCE-SSOT.md`. `AGENTS.md` is `3,886 B` (`210 B` below the `4,096 B` cap). Edit `AGENTS.md` tersely (`>100k/45t`, keeping `>150k` on `close-story` timeout).
2. **Forbidden & Unique TOML Tokens:** Never add `"Approve and stop"`, `"Tiered Reviewer Model Routing"`, or `"R-READ-05"` to `bmad-build-auto.toml` (`test_bmad_cli_drift.py`, `test_stage_diff_and_bmad_overrides.py`). Keep `persistent_facts` unique across merged `rules.toml` (`len(facts) == len(set(facts))`). Preserve all tokens checked by `test_bmad_tickets_layout.py` and `test_guardrails_ssot_and_p2_hardening.py`.
3. **Strategy Sync:** While editing `strategie-agentique-hybride.md`, sync §4.3 `post-worker` gate summary with Story 1 (`ts-typecheck` and `ui-vitest-audits`).
4. **Steps:**
   - `bmad-build-auto.toml`: add `FIN-01`, `Q-08b`, `> 100k` handoff, `--conv <plan_uuid>,<exec_a_uuid>,<exec_b_uuid>`, `NotificationTimeoutSeconds >= 600s` (`> 150k`), and Step 9 `9a`–`9d`.
   - `bmad-build.toml`, `rules.toml`, `AGENTS.md`, `GOVERNANCE-SSOT.md`, `strategie-agentique-hybride.md`: apply `> 100k` / `45` trigger, preserve `> 150k` timeout guard and `220k` / `65` cap, update Step 9 `9a`–`9d` and §4.3.
   - Update `test_preflight_and_governance_lint.py` (`180k` -> `100k`, keep `150k`, cover `bmad-build-auto.toml`), `test_bmad_cli_drift.py`, and `test_bmad_tickets_layout.py`.

## Invariants & Boundaries

- Binding: `INV-3`, `INV-4`, `INV-5`.
- Never place forbidden duplicate tokens in `bmad-build-auto.toml`, never exceed `4096 B` in `AGENTS.md`, and keep Markdown 100% English.

## Verification

| Case | Scenario | Expected | Check |
| --- | --- | --- | --- |
| REQ-04 | Merged `bmad-build-auto` workflow | `Exec-A`, `Exec-B`, `Q-08b`, `200k`, `0.35M WtU`, `NotificationTimeoutSeconds`; 0 dupes | `L1a` `test_bmad_cli_drift.py` |
| REQ-05 | Rotation wording across 6 files | `100k` / `45` + `{plan_file}` + `gate_verdict.json`; `150k` guard & `220k`/`65` cap; `<= 4096 B` | `L1a` `test_preflight_and_governance_lint.py` |
| REQ-06 | Step 9 in both build TOMLs | Separate `9a`–`9d` commands with explicit `&&` ban | `L1a` `test_bmad_tickets_layout.py` |

Verify: AD-17 layers: `tooling` (`L1a` only; `api`/`core`/`connectors`/`web`: N/A). Run `.venv/bin/python scripts/lint_agent_governance.py`, `.venv/bin/python scripts/check_agent_rules.py`, and `.venv/bin/pytest tests/unit/tooling/test_preflight_and_governance_lint.py tests/unit/tooling/test_bmad_cli_drift.py tests/unit/tooling/test_bmad_tickets_layout.py tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py -q`.

## References

- epic — `docs/implementation-artifacts/bmad/epic-agent-gates-and-finops-closure-hardening/epic-agent-gates-and-finops-closure-hardening.md`, `REQ-04..REQ-06`
