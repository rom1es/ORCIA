---
id: 1
type: story
title: "Deterministic Tooling Guardrails and FinOps Telemetry"
parent: "epic-finops-hardening-wave-3"
covers: [REQ-01, REQ-02, REQ-03, REQ-04, REQ-05]
okrs: [OKR-1, OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-5]
context:
  - scripts/agent_check_lib/stage_diff.py
  - scripts/agent_check_lib/scout_story.py
  - scripts/preflight_story_scope.py
  - scripts/agent_check_lib/impact.py
  - scripts/agent_check.py
  - scripts/agent_check_lib/finops_helpers.py
  - scripts/agent_token_report.py
  - scripts/agent_check_lib/token_parser.py
  - tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py
  - tests/unit/connectors/test_connector_protocol_and_write_preview.py
  - tests/unit/tooling/test_stage_diff_and_bmad_overrides.py
  - tests/unit/tooling/test_preflight_and_governance_lint.py
  - tests/unit/tooling/test_agent_check_output_and_impact.py
  - tests/unit/tooling/test_finops_phase0_and_fmt_check.py
  - tests/unit/tooling/test_agent_token_report.py
after: []
refined: true
hitl: false
risk: medium
---

# Deterministic Tooling Guardrails and FinOps Telemetry

## Description

Implements the pure Python CLI and FinOps telemetry hardening items (`FIN-05`, `FIN-06`, `FIN-07`, `FIN-08`, `FIN-10`) in `scripts/` with full `L1a` unit coverage in `tests/unit/tooling/`. Eliminates blind post-edit re-reads, non-blocking oversized plans, missed sandbox/connector audit tests, multi-step formatting retries, and epic-level telemetry blind spots.

## Requirements

- **REQ-01 (OKR-2, OKR-3) — Diff Signature Manifest (`FIN-05`):** `stage_filtered_diff()` shall write `.agent_check/tmp/diff-<short_sha>-signatures.md` for modified or untracked Python and TypeScript files using `scout_story.py` helpers.
- **REQ-01b (OKR-2, OKR-3) — `StageDiffResult` Path Exposure (`FIN-05`):** `StageDiffResult` shall expose `signatures_path: Path | None` pointing to the generated signature manifest or `None` when empty.
- **REQ-02 (OKR-1, OKR-3) — Fail-Closed Plan Token Cap (`FIN-06`):** `preflight_story_scope.py` shall compute `est_tokens` without `## Review Triage Log` and fail closed above `1600` tokens unless overridden.
- **REQ-02b (OKR-1, OKR-3) — Plan Frontmatter and AD-17 Schema (`FIN-06`):** When validating `*-plan.md`, `preflight_story_scope.py` shall require `plan_conv_id` frontmatter and fail closed on invalid `### AD-17 Test Delta` columns or statuses.
- **REQ-03 (OKR-3) — Bimodal Sandbox Audit Selection (`FIN-07`):** `impact.py` shall include `tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py` inside `DEFAULT_ALWAYS_RUN_AUDITS`.
- **REQ-03b (OKR-3) — Connector Protocol Impact Trigger (`FIN-07`):** When any touched file path contains `connector`, `impact.py` shall select `tests/unit/connectors/test_connector_protocol_and_write_preview.py`.
- **REQ-04 (OKR-1, OKR-3) — Single-Call `fmt-fix` Subcommand (`FIN-08`):** `agent_check.py fmt-fix <files>` shall execute `ruff check --fix`, `ruff format`, and `wc -l <= 400` verification in one bounded call.
- **REQ-05 (OKR-2, OKR-3) — KV-Cache Cliff Cost Metric (`FIN-10`):** `token_parser.py` and `agent_token_report.py` shall compute `cliff_excess_wtu` in `aggregate_reports()` and render it in `format_markdown()`.
- **REQ-05b (OKR-2, OKR-3) — Epic Project Telemetry Rollup (`FIN-10`):** `agent_token_report.py` shall accept `--project-id <uuid>` to roll up all epic threads including post-close commit and standalone Git sessions.

## Invariants & Boundaries

- Binding invariants: `INV-1 — Zero Coverage and Security Posture Regression`, `INV-2 — Fail-Closed Preflight and Audit Guardrails`, `INV-5 — AD-17 Quality Gates and File Size Cap`.
- Every modified module under `scripts/` shall remain `<= 400` lines (split helpers into `finops_helpers.py` or dedicated submodules if needed).
- `preflight_story_scope.py` shall not accept `--allow-oversize` without a non-empty `--reason`.
- `stage_filtered_diff()` shall reuse `extract_py_symbol_slices`, `extract_ts_symbol_slices`, and `format_symbol_manifest_table` rather than duplicating AST parsing.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | Given modified/untracked `.py`, `.ts`, and `.tsx` files, when `stage_filtered_diff()` runs, then `.agent_check/tmp/diff-<short_sha>-signatures.md` is created and `StageDiffResult.signatures_path` points to it | Signature manifest table exists with non-empty slices | `L1a` unit test in `test_stage_diff_and_bmad_overrides.py` |
| REQ-02 | Given a `*-plan.md` exceeding `1600` tokens outside `## Review Triage Log`, missing `plan_conv_id`, or with invalid `### AD-17 Test Delta` columns/statuses, when `preflight_story_scope.py` runs without override, then it exits non-zero (`passed=False`); with `--allow-oversize --reason` on a valid-schema plan, token cap passes | Fail-closed exit on violations; logged override only with `--reason` | `L1a` unit test in `test_preflight_and_governance_lint.py` |
| REQ-03 | Given any code change or a touched path containing `connector`, when `select_impacted_targets()` runs, then `test_story_4_1a_bimodal_sandbox_and_roles.py` is always included and `tests/unit/connectors/test_connector_protocol_and_write_preview.py` is included on `connector` touches | Both security/protocol unit suites appear in selected targets | `L1a` unit test in `test_agent_check_output_and_impact.py` |
| REQ-04 | Given unformatted Python files or a file `> 400` lines, when `agent_check.py fmt-fix <files>` runs, then valid files are lint-fixed and formatted while `> 400` line files fail closed | Exit 0 on compliant files; non-zero on `> 400` lines | `L1a` unit test in `test_finops_phase0_and_fmt_check.py` |
| REQ-05 | Given session token logs with KV-cache cliff turns and multi-thread `--project-id <uuid>` records, when `aggregate_reports()` and `format_markdown()` run, then `cliff_excess_wtu` (per pinned audit formula) and full epic/Git thread totals are reported | `cliff_excess_wtu` matches `(fresh_input * (1.0 - cached_input_weight)) * tier_multiplier` and `--project-id` aggregates Git threads | `L1a` unit test in `test_agent_token_report.py` |

Verify: AD-17 impacted layers: `tooling` (`L1a` units) only (`api`/`core`/`connectors`/`web`: N/A). Run `.venv/bin/pytest tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_preflight_and_governance_lint.py tests/unit/tooling/test_agent_check_output_and_impact.py tests/unit/tooling/test_finops_phase0_and_fmt_check.py tests/unit/tooling/test_agent_token_report.py -q` and `.venv/bin/python scripts/agent_check.py static` with `diff-cover >= 80%`.

## References

- epic — `docs/implementation-artifacts/bmad/epic-finops-hardening-wave-3/epic-finops-hardening-wave-3.md`, `REQ-01..REQ-05`
- stage-diff — `scripts/agent_check_lib/stage_diff.py`, `StageDiffResult` & `stage_filtered_diff`
- scout-story — `scripts/agent_check_lib/scout_story.py`, `extract_py_symbol_slices`, `extract_ts_symbol_slices`, `format_symbol_manifest_table`
- preflight — `scripts/preflight_story_scope.py`, `MAX_PLAN_ESTIMATED_TOKENS`
- impact — `scripts/agent_check_lib/impact.py`, `DEFAULT_ALWAYS_RUN_AUDITS` & `lifespan_touched`
- token-report — `scripts/agent_token_report.py` & `scripts/agent_check_lib/token_parser.py`, `aggregate_reports` & `format_markdown`

## Notes

- Disk path verified as `tests/unit/connectors/test_connector_protocol_and_write_preview.py` (located under `tests/unit/connectors/`).
- Audit baseline formula (`FIN-10` / `REQ-05`): compute `cliff_excess_wtu` on KV-cache cliff turns as `(fresh_input * (1.0 - cached_input_weight)) * tier_multiplier` to preserve cross-epic comparability.
