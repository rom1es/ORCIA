---
title: 'Deterministic Closure and Plan Hygiene'
type: feature
ticket: '1'
created: '2026-12-10'
status: built
baseline_revision: 'f013f909a8e13307617750db554352964dbace0d'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [scripts/agent_check.py, scripts/check_implementation_docs.py, scripts/generate_story_tlr.py, scripts/tlr_generator_lib/renderer.py, scripts/preflight_story_scope.py, _bmad/custom/bmad-build.toml, _bmad/custom/bmad-build-auto.toml, _bmad/custom/rules.toml, docs/agent-playbooks/GOVERNANCE-SSOT.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-06, INV-1, INV-2, INV-3, INV-4, OKR-1, OKR-2
**Problem:** 8-turn manual closure, stuttering TLR names, unwarned oversized plans, missing TOML hygiene guards.
**Approach:** Fail-closed `agent_check.py close-story`, `>= 2026-12-11` TLR gate, deduped filenames, `> 1,600`-tok warning, hardened `_bmad/custom/bmad-build*.toml` + `rules.toml`.

## Boundaries & Constraints

**Always:** `INV-1` static/governance/BMAD/unit exit `0`; `INV-2` `<= 2026-12-10` & `docs/implementation-artifacts/tech-lead-reports/archive-v6/` untouched; `INV-3` `.agents/skills/bmad*` untouched & catalog parity; `INV-4` `close-story` aborts non-zero (0 steps) on bad status or empty/`NO_VCS` rev.
**Never:** Edit `.agents/skills/bmad*`, `.agents/skills/bmod-eng-guardrails/scripts/eng_guardrails_cli.py`, AD-17 thresholds, or `_bmad/custom/config.user.toml`; commit/push in `close-story`; touch Story 2 (`epic-agentic-closure-and-telemetry-hardening/2`).

## I/O & Edge-Case Matrix

| ID | Input | Expected & Error |
|---|---|---|
| REQ-01 | `built`/`done` plan + rev | Steps 1–8 (`full->pre-merge->budget->token-report->generate-tlr->site:sync->check_docs->site:check`); fail-fast |
| REQ-02/INV-4 | `in-progress`/missing/empty/`NO_VCS` | Exits non-zero (`FAIL [close-story]`); 0 steps |
| REQ-03/INV-2 | Active `>= 2026-12-11` vs legacy/exempt/archive | Needs `profile=pre-merge` + `### 3.4` table on non-exempt `>= 2026-12-11`; passes others |
| REQ-04 | `story-guardrails-...` or `orc-03` + matching title | Single `story-` prefix, no repeated slug |
| REQ-05 | Plan `> 1,600` vs `<= 1,600` tok | `> 1,600`: `estimated_tokens`+`warnings` (`1,300`)+stderr (`passed: true`); `<= 1,600`: 4-key JSON |
| REQ-06 | Rendered `bmad-build*` | 5 guards (`Approve and stop` only in `bmad-build`); checks exit `0` |

</frozen-after-approval>

## Code Map

- `.agent_check/tmp/scout_pack-1.md` (path-linked); reuse `parse_yaml_frontmatter` (`scripts/tlr_generator_lib/parsers.py`) & `resolve_toolchain_env`.
- Pitfalls: 4-key JSON `<= 1,600` (`test_preflight_and_governance_lint.py:378`); `VALID_AGENT_CHECK_SUBCOMMANDS` (`test_bmad_cli_drift.py:22`); no `"Approve and stop"` in `rules.toml`/`bmad-build-auto.toml` (L264); tests `<= 400 L`.

## Tasks & Acceptance

**Execution:**

### Lot 1a (9 files)
- [x] `scripts/agent_check_lib/close_story.py` -- Create 8-step runner (`--plan`, `--story`, `--domain`, `--conv`, `--transcripts-dir`, `--mutmut-results`, `--base-rev`, `--date`, `--root`)
- [x] `scripts/agent_check.py` -- Dispatch `close-story` in `_dispatch_subcommand`
- [x] `scripts/check_implementation_docs.py` -- Enforce `profile=pre-merge` + `### 3.4` (`>= 2026-12-11`, `telemetry_exempt: true`, skip archive)
- [x] `scripts/tlr_generator_lib/renderer.py` -- Dedup `story-` & `id_kebab` slug in `derive_tlr_filename` (L48–67)
- [x] `scripts/preflight_story_scope.py` -- Warn `(len(text)+3)//4 > 1,600` citing `1,300`
- [x] `tests/unit/tooling/test_close_story.py` -- Create REQ-01/02 tests; extend `test_generate_tlr_index.py`, `test_generate_story_tlr.py`, `test_preflight_and_governance_lint.py`

### Lot 1b (6 files)
- [x] `_bmad/custom/bmad-build.toml` & `_bmad/custom/bmad-build-auto.toml` -- Use `close-story` in `on_complete`; keep Step 9 & Q-08 stop
- [x] `_bmad/custom/rules.toml` -- Isolated gate turns, path-linked `.agent_check/tmp/scout_pack-<story_id>.md` (`<= 1,300`), `baseline_revision:` `# pragma: allowlist secret`
- [x] `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` -- Assert 5 REQ-06 guards; update `test_bmad_cli_drift.py` & `test_bmad_tickets_layout.py`

**Acceptance Criteria:**
- OKR-1/OKR-2 (`REQ-01..06`, `INV-1..4`): WHEN unit suites, `resolve_customization.py --check`, `lint_agent_governance.py`, `check_implementation_docs.py`, and `agent_check.py static` run, all exit `0`.

## Implementation Notes
- **Lot 1a:** Created `scripts/agent_check_lib/close_story.py` (290 L) & `tests/unit/tooling/test_close_story.py` (198 L); updated `agent_check.py`, `check_implementation_docs.py`, `renderer.py`, `preflight_story_scope.py`, and 3 tooling test files (all <= 400 L; ruff/mypy/targeted pytest/lint_tests/check_implementation_docs passed; `agent_check.py impact` hit pre-existing `openapi-check` failure).
- **Lot 1b:** Updated `_bmad/custom/{bmad-build.toml,bmad-build-auto.toml,rules.toml}` and `tests/unit/tooling/{test_stage_diff_and_bmad_overrides.py,test_bmad_cli_drift.py,test_bmad_tickets_layout.py}` (all <= 400 L; ruff/mypy/tooling pytest/lint_agent_governance/check_implementation_docs/lint_tests passed; `agent_check.py impact` hit same pre-existing `openapi-check` failure).

## Plan Change Log

## Review Triage Log
- **Quick (`quick`, flash):** 0 findings (`PASS [gate:post-fixer]: 6/6 checks`; all `REQ-01..06` and `INV-1..4` verified against `diff-84c88ae02936.diff`).

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | New `tests/unit/tooling/test_close_story.py` + `tests/unit/tooling/` | Hermetic `<= 1.0 s` |
| L1b | N/A | — | No UI |
| L2 | N/A | — | No DB |
| L3 | N/A | — | No API |
| L4 | N/A | — | No E2E |
| Security | N/A | — | No auth |
| L5 | N/A | — | No perf |

**Commands:** `.venv/bin/pytest tests/unit/tooling/ --no-cov -q`, `.venv/bin/python scripts/lint_agent_governance.py`, `.venv/bin/python scripts/check_implementation_docs.py`, `.venv/bin/python scripts/agent_check.py static`
