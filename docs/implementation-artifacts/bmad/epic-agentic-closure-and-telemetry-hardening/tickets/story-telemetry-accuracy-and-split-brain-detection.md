---
id: 2
type: story
title: "Telemetry Accuracy and Split-Brain Detection"
parent: epic-agentic-closure-and-telemetry-hardening
covers: [REQ-07, REQ-08, REQ-09]
okrs: [OKR-3]
invariants: [INV-1, INV-3]
context: [scripts/agent_check.py, scripts/agent_token_report.py, scripts/agent_check_lib/token_parser.py, scripts/agent_check_lib/model_catalog.py, tests/unit/tooling/test_agent_token_report.py, tests/unit/tooling/test_agent_token_report_catalog_and_output.py, docs/strategy/strategie-agentique-hybride.md]
after: [1]
refined: true
hitl: false
risk: low
---

# Telemetry Accuracy and Split-Brain Detection

## Description

Restore full-story telemetry accuracy by aggregating repeated or comma-separated Plan and Exec `--conv` roots, weighting `xhigh`-suffixed tiered models as `deep`, and flagging `step_index_inversions` split-brain transcripts.

## Requirements

- **REQ-07 (OKR-3) — Multi-Session Q-08 Telemetry Aggregation:** WHEN `agent_token_report.py` or `close-story` receives repeated or comma-separated `--conv` UUIDs, telemetry shall aggregate all roots with deduplicated subagents.
- **REQ-08 (OKR-3) — Effort-Tiered xhigh Model Weighting:** WHEN `classify_catalog_model` classifies an `xhigh`-suffixed tiered model, the classifier shall assign the `deep` tier without mutating `model-catalog.toml`.
- **REQ-09 (OKR-3) — Split-Brain Inversion Detection:** IF a transcript contains non-monotonic `step_index` transitions, THEN `token_parser.py` shall record `step_index_inversions` for split-brain reporting in `agent_token_report.py`.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Zero Governance and Toolchain Regression), `INV-3` (Upstream BMAD Skill Isolation)
- Must not change: `.agents/skills/bmad/assets/model-catalog.toml` or `FALLBACK_MODEL_CATALOG` 1:1 parity, single-`--conv` transcript matching semantics, or existing `agent_token_report.py` `SKIP:` stderr behavior.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-07 | `agent_token_report.py` & `close-story` given repeated or comma-separated `--conv plan_uuid,exec_uuid` with shared/child subagents | Combined report sums both roots once with deduplicated subagents | Unit test (`test_agent_token_report.py`, `close-story` test) |
| REQ-08 | `classify_catalog_model("gemini-4-hydrogen-tiered-xhigh")` vs `"gemini-4-hydrogen-tiered-high"` | Returns `"deep"` for `xhigh` (`3.0x` cost) and `"quick"` for `high`, while `FALLBACK_MODEL_CATALOG` matches `model-catalog.toml` 1:1 | Unit test (`test_agent_token_report_catalog_and_output.py`) |
| REQ-09 | JSONL transcript with non-monotonic `step_index` vs strictly monotonic transcript | JSON + Markdown reports emit `step_index_inversions > 0` split-brain warning on inverted transcript and `0` on monotonic | Unit test (`test_agent_token_report_catalog_and_output.py`) |

Verify: Running `test_agent_token_report.py`, `test_agent_token_report_catalog_and_output.py`, `close-story` passthrough tests, and `agent_check.py static` exits `0`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-agentic-closure-and-telemetry-hardening/epic-agentic-closure-and-telemetry-hardening.md`, section Requirements
- strategy — `docs/strategy/strategie-agentique-hybride.md`, §7.3
- catalog — `.agents/skills/bmad/assets/model-catalog.toml`, `gemini-hydrogen` entry

## Notes

- Decision (2026-12-10): Preserve `FALLBACK_MODEL_CATALOG` 1:1 parity with `.agents/skills/bmad/assets/model-catalog.toml` and update `test_agent_token_report_catalog_and_output.py:158` to assert `"deep"` for `gemini-4-hydrogen-tiered-xhigh`.
- Decision (2026-12-10): Story 2 depends on Story 1 (`after = [1]`) so `close-story` forwards multi-`--conv` flags to `agent_token_report.py`.
