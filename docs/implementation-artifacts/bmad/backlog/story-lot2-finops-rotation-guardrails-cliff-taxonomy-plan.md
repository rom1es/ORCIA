---
title: 'Lot 2: Rotation Guardrails, async_task_wakeup_cold_miss & FinOps Audit'
type: feature
ticket: 'lot2-finops-rotation-guardrails-cliff-taxonomy'
created: '2026-12-19'
status: built
baseline_revision: '46d354dc4e8af541056f058844e04848f22662c0' # pragma: allowlist secret
plan_conv_id: '19d93902-1e57-4150-ba3b-29a329df920a'
route: full
route_source: pinned
risk: low
review: quick
review_source: pinned
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-01`, `REQ-02`, `REQ-03`, `INV-5`, `R-CORE-11`, `R-CORE-12`, `R-CORE-13`, `AD-17`

**Problem:** Remaining `AD-26`, `E2E-UJ`, and `42fcf42a` findings: (1) async task-wakeup cold misses bucket into `other_cold_miss`; (2) long sessions (incl. Playwright E2E debug loops) exceed `180k–220k`, short `NotificationTimeoutSeconds` on `close-story` at `> 150k` causes double `0%`-hit cliffs, and non-docs/config merges risk skipping committed TLRs; (3) routine `orcia-finops-audit` runs cost `~158k WtU` (4 turns).

**Approach:** Add `async_task_wakeup_cold_miss` cliff taxonomy, encode rotation/async-wait/TLR guardrails in `AGENTS.md` (`<= 4,096 B`) + BMAD configs, and optimize `orcia-finops-audit` with Step 1 1-line anomaly summaries (max 3) and `fast`/Low-Medium verbatim-table guidance.

## Boundaries & Constraints

**Always:** `INV-5` modified Python `<= 400` L; `AGENTS.md <= 4,096 B`; always-on `<= 20,480 B`; preserve `model_switch_plan_to_exec`, `idle_ttl_expiry`, `other_cold_miss`; `L1a` tooling tests only.

**Never:** No edits under `apps/`, `packages/`, DB, auth, or sandbox; no weakening governance caps or existing cliff categories.

## I/O & Edge-Case Matrix

| ID | Scenario | Input | Expected Output | Error Handling |
|---|---|---|---|---|
| REQ-01 | Task wakeup cliff | `SYSTEM_MESSAGE` `sender=<conv>/task-*` + same-model cliff (`gap < 300s`/`None`) | `async_task_wakeup_cold_miss`; `async_task_wakeup_cliff_count += 1` | `model_switch_*`/`idle_ttl_expiry` win; `USER_INPUT` resets flag |
| REQ-01 | Non-task cliff | Same-model cliff without task wakeup or after `sender=<uuid>` | `other_cold_miss` | Non-`SYSTEM_MESSAGE` text ignored |
| REQ-02 | Governance caps | Updated `AGENTS.md`, BMAD TOMLs, SSOT | Rules & governance linters exit `0` | Fail if `AGENTS.md > 4,096 B` or TOML invalid |
| REQ-03 | Step 1 anomalies | `unrecognized_model`/`other_cold_miss`/`async_task_wakeup_cold_miss` | 1-line `(kind, conv:step, model, tools)` up to `3` | `> 3` capped at `3`; `0` omits section |
| REQ-03 | Audit skill | Updated skill & prompt templates | `fast`/Low-Medium (`35k–75k WtU`) + verbatim tables | Keeps word-cap & read-only rules |

</frozen-after-approval>

## Code Map

- `scripts/agent_check_lib/token_parser.py` (`309` L) -- `ASYNC_TASK_WAKEUP_SENDER_RE`, `is_async_task_wakeup_message(rec)`, `ConversationStats.async_task_wakeup_cliff_count`, track/reset `saw_async_task_wakeup`.
- `scripts/agent_check_lib/finops_audit_forensics.py` (`308` L) -- `_classify_cliff_trigger(..., saw_async_task_wakeup=False)` before `other_cold_miss`; collect `anomalies` (`kind, conv_id, step_index, model, tools`).
- `scripts/agent_finops_audit.py` (`312` L) -- aggregate sorted `forensics_summary["anomalies"][:3]`.
- `scripts/agent_check_lib/finops_audit_render.py` (`160` L) -- render up to 3 one-line anomaly lines in `format_audit_markdown()`.
- `AGENTS.md`, `_bmad/custom/bmad-build.toml`, `_bmad/custom/rules.toml`, `docs/agent-playbooks/GOVERNANCE-SSOT.md` -- rotation (`150k–180k`/45t, hard `< 220k`/65t, incl. E2E loops), no short `NotificationTimeoutSeconds` (`600s`) on `close-story` at `> 150k`, committed TLR before non-docs/config merge.
- `.agents/skills/orcia-finops-audit/SKILL.md`, `.agents/skills/orcia-finops-audit/references/audit-prompt-templates.md` -- `fast`/Low-Medium (`35k–75k WtU`), 3-turn flow, verbatim-table rule.

## Tasks & Acceptance

**Execution:**
- [x] `token_parser.py` & `finops_audit_forensics.py`: task-wakeup detection, `async_task_wakeup_cold_miss`, and `anomalies` (`REQ-01`, `REQ-03`).
- [x] `agent_finops_audit.py` & `finops_audit_render.py`: wire & render `anomalies[:3]` (`REQ-03`, `INV-5`).
- [x] `AGENTS.md`, `_bmad/custom/bmad-build.toml`, `_bmad/custom/rules.toml`, `GOVERNANCE-SSOT.md`: rotation, async-wait, TLR-merge guardrails (`REQ-02`).
- [x] `SKILL.md` & `audit-prompt-templates.md`: `fast`/Low-Medium & verbatim-table guidance (`REQ-03`).
- [x] Extend `L1a` tooling tests in AD-17 (`AD-17`).

**Acceptance Criteria:**
- REQ-01: Task-wakeup cliff -> `async_task_wakeup_cold_miss`; `model_switch_*`, `idle_ttl_expiry`, `other_cold_miss` unchanged.
- REQ-02: Guardrails present across `AGENTS.md <= 4,096 B`, BMAD TOMLs, SSOT; `check_agent_rules.py` & `lint_agent_governance.py` exit `0`.
- REQ-03: Step 1 Markdown emits 1-line `(step_index, model, tools)` for `<= 3` anomalies; skill/templates encode `fast`/Low-Medium & verbatim tables.
- INV-5: All modified Python files `<= 400` L.

## Design Notes

- Regex `r"\bsender=[^\s/]+/task-[^\s\]>\"']+"` (`re.I`); deduplicate `unrecognized_model` per `(conv_id, model)` before `[:3]`; keep `AGENTS.md` delta `<= 220 B`.

## Verification

- `.venv/bin/python -m pytest tests/unit/tooling/test_agent_finops_audit.py tests/unit/tooling/test_preflight_and_governance_lint.py --no-cov -q` -> `0` failures.
- `.venv/bin/python scripts/agent_check.py fmt-check` on touched `scripts/` -> `PASS`, `<= 400` L.
- `.venv/bin/python scripts/check_agent_rules.py` and `.venv/bin/python scripts/lint_agent_governance.py` (separate runs) -> `PASS`.

### AD-17 Test Delta

| Layer | Action | Targets | Justification |
| :--- | :--- | :--- | :--- |
| L1a | Extend | `tests/unit/tooling/test_agent_finops_audit.py`, `tests/unit/tooling/test_preflight_and_governance_lint.py` | Cliff taxonomy, anomalies, governance & skill lints |
| L1b | N/A | none | Rules & Python tooling only |
| L2 | N/A | none | Rules & Python tooling only |
| L3 | N/A | none | Rules & Python tooling only |
| L4 | N/A | none | Rules & Python tooling only |
| Security | N/A | none | Rules & Python tooling only |
| L5 | N/A | none | Rules & Python tooling only |

## Review Triage Log

`T-D3` `review: "quick"` (`edge-case-hunter` + `verification-gap`, `flash`) on `diff-46d354dc4e8a.diff` + `diff-46d354dc4e8a-signatures.md`:

- **Accepted & Fixed (`scripts/agent_check_lib/token_parser.py`, converged by both lenses):** Track `last_exit_plan_turn` in `analyze_transcript` and require `since_epm is None or since_epm > 2` before incrementing `async_task_wakeup_cliff_count`, matching `_classify_cliff_trigger`'s `post_exit_plan_mode_prefix` precedence (`354` L `<= 400` L).
- **Accepted & Fixed (`tests/unit/tooling/test_agent_finops_audit.py`, `verification-gap`):** Added assertions covering (1) `post_exit_plan_mode_prefix` vs `async_task_wakeup_cold_miss` precedence in both `analyze_transcript` and `analyze_transcript_forensics`, (2) `async_task_wakeup_cold_miss` anomaly emission, ordering after `other_cold_miss`, and Markdown rendering, and (3) multi-conversation `conv_id` sorting and per-`(conv_id, model)` `unrecognized_model` deduplication.
- **Dismissed:** None.
- **Post-fix Verification:** `pytest` (`19/19` PASS), `check_agent_rules.py` (`AGENTS.md=3886 B <= 4096 B`, PASS), `lint_agent_governance.py` (`0 drift`, PASS); `fmt-fix` wrapped line 290 E501 cleanly.
