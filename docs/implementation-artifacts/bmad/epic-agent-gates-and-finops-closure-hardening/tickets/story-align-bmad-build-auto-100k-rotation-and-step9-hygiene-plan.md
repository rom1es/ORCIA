---
title: 'Align bmad-build-auto 100k Rotation and Step 9 Hygiene'
type: chore
ticket: '2'
created: '2026-12-22'
status: built
plan_conv_id: '74d052ef-f102-4985-a8bb-2402921d952a'
baseline_revision: 'cfabba75af17edab3597d6df53a0a59c1f72cbda' # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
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
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-04, REQ-05, REQ-06, INV-3, INV-4, INV-5, OKR-2

**Problem:** `bmad-build-auto.toml` lacks `FIN-01` and `Q-08b`, soft rotation (`150k-180k`) fires too late, and Step 9 is narrative prose without unchained `run_command` sub-steps.

**Approach:** Align `bmad-build-auto.toml`, lower soft rotation to `> 100k` / `45t` across 6 files, split Step 9 into `9a`–`9d` (syncing strategy §4.3), and update `L1a` tests.

## Boundaries & Constraints

**Always:**
- **INV-3:** `AGENTS.md <= 4096 B`; deduped `persistent_facts`; keep `lint_agent_governance.py` and `check_agent_rules.py` exit `0`.
- **INV-4:** Edit only `_bmad/custom/` and docs (English); preserve `> 150k` timeout guard (`>= 600s`) and `220k`/`65` hard cap.
- **INV-5:** Extend `tests/unit/tooling/` (`L1a`); pass `agent_check.py static`.

**Never:**
- Add `"Approve and stop"`, `"Tiered Reviewer Model Routing"`, or `"R-READ-05"` to `bmad-build-auto.toml` (nor the latter two to `bmad-build.toml`).
- Edit virgin `.agents/skills/{bmad,bmod}-*` or tickets `3`/`4`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input | Expected | Error / Edge |
|---|---|---|---|---|
| REQ-04 | Merged `bmad-build-auto` | `_resolve_workflow("bmad-build-auto")` | `Exec-A/B`, `Q-08b`, `> 200k`, `idle > 5 min`, `0.35M WtU`, `<plan_uuid>,<exec_a_uuid>,<exec_b_uuid>`, `NotificationTimeoutSeconds`, `600`, `150k`; 0 dupes | Forbidden tokens fail |
| REQ-05 | Rotation (6 files) | `AGENTS.md`, TOMLs, SSOT, strategy | `> 100k`/`45`, `{plan_file}`, `gate_verdict.json`; no `180k`; `150k` guard & `220k`/`65` cap; `<= 4096 B` | Lint fails if `> 4096 B` |
| REQ-06 | Step 9 sub-steps | Both build TOMLs, strategy §4.4 | `9a` `git add`, `9b` `git diff --cached --quiet`, `9c` conditional `git commit`, `9d` `git status --porcelain`; ban `&&`/`git push` | `9b` exit `0` skips `9c` |
| INV-3 | Schema & rules | Lint scripts + override tests | Exit `0`, 0 dupes | Fail closed |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-align-bmad-build-auto-100k-rotation-and-step9-hygiene.md`

- `_bmad/custom/bmad-build-auto.toml` (`L7-22`) -- `FIN-01`, `Q-08b`, `> 100k`, `--conv`, `> 150k` guard, 11 steps, Step 9 `9a`–`9d`.
- `_bmad/custom/bmad-build.toml` (`L10, L24-28`) -- `> 100k`, Step 9 `9a`–`9d`, keep ``idle `> 5 min` ``.
- `_bmad/custom/rules.toml` (`L116`) -- `> 100k`; keep `L22` `>150k`.
- `AGENTS.md` (`L15`, `3886 B`) -- Terse `>100k/45t via {plan_file}+gate_verdict.json`; keep `L14` `>150k`.
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`L59`) -- `> 100k`/`45`; keep `L63` `> 150k`.
- `docs/strategy/strategie-agentique-hybride.md` (`L435, L455, L499, L508, L520`) -- `> 100k`, §4.3 Story 1 gates, §4.4 `--conv` & `9a`–`9d`.
- `tests/unit/tooling/{test_preflight_and_governance_lint,test_bmad_cli_drift,test_bmad_tickets_layout}.py` -- `L1a` assertions.

## Tasks & Acceptance

**Execution:**
- [x] `_bmad/custom/bmad-build-auto.toml` -- Add `FIN-01` & `Q-08b` facts (0 forbidden/dupe tokens), update Step 1 (`--conv`, 11 steps, `> 150k` `>= 600s`), rewrite Step 9 `9a`–`9d` -- `REQ-04..06`.
- [x] `_bmad/custom/{bmad-build,rules}.toml` -- Lower to `> 100k`/`45` (`{plan_file}`, `gate_verdict.json`), rewrite `bmad-build` Step 9 `9a`–`9d` -- `REQ-05..06`.
- [x] `AGENTS.md`, `GOVERNANCE-SSOT.md`, `strategie-agentique-hybride.md` -- Apply `> 100k`/`45` (`<= 4096 B`), sync §4.3 (`ts-typecheck`, `ui-vitest-audits`) & §4.4 (`--conv`, `9a`–`9d`) -- `REQ-05..06`.
- [x] `tests/unit/tooling/` (3 files) -- `180k`->`100k`, no `180k`, merged `bmad-build-auto` checks, `9a`–`9d` + `&&` ban + §4.3 -- `REQ-04..06`, `INV-5`.

**Acceptance Criteria:**
- REQ-04: Merged `bmad-build-auto` has `FIN-01`, `Q-08b`, `--conv` template, `>= 600s` at `> 150k`, 0 dupes, 0 forbidden tokens.
- REQ-05: All 6 files mandate `> 100k`/`45` (`{plan_file}`, `gate_verdict.json`), keep `> 150k` & `220k`/`65`, omit `180k`; `AGENTS.md <= 4096 B`.
- REQ-06: Step 9 in both TOMLs & §4.4 uses separate `9a`–`9d` calls banning `&&` and `git push`.

## Implementation Notes

- Updated 6 governance/docs files (`_bmad/custom/bmad-build-auto.toml`, `_bmad/custom/bmad-build.toml`, `_bmad/custom/rules.toml`, `AGENTS.md`, `docs/agent-playbooks/GOVERNANCE-SSOT.md`, `docs/strategy/strategie-agentique-hybride.md`) and 3 `L1a` test modules (`test_preflight_and_governance_lint.py`, `test_bmad_cli_drift.py`, `test_bmad_tickets_layout.py`).
- Verified `AGENTS.md` = `3920 B` (`<= 4096 B`), `lint_agent_governance.py` exit `0`, `check_agent_rules.py` exit `0`, targeted pytest (`58 passed`), and `gate --profile post-worker --auto-format` (`PASS 6/6`).

## Plan Change Log

None.

## Review Triage Log

- `quick` (`flash` subagent `79d2394d-03be-4e83-8117-160068fc03be`) on `.agent_check/tmp/diff-cfabba75af17.diff`: 0 findings; REQ-04, REQ-05, REQ-06, INV-3, INV-4, and INV-5 verified (`review_loop_iteration: 0`).

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `test_preflight_and_governance_lint.py`, `test_bmad_cli_drift.py`, `test_bmad_tickets_layout.py` | `REQ-04..06`, `INV-3/5`, `OKR-2`. |
| L1b/L2/L3/L4/Security/L5 | N/A | None | Governance TOMLs, docs, tooling tests only. |

**Commands:**
- `.venv/bin/python scripts/lint_agent_governance.py` -- exit 0.
- `.venv/bin/python scripts/check_agent_rules.py` -- exit 0.
- `.venv/bin/pytest tests/unit/tooling/test_preflight_and_governance_lint.py tests/unit/tooling/test_bmad_cli_drift.py tests/unit/tooling/test_bmad_tickets_layout.py tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py --no-cov -q` -- exit 0.
