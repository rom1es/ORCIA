---
title: 'Telemetry Accuracy and Split-Brain Detection'
type: feature
ticket: '2'
created: '2026-12-11'
status: built
baseline_revision: '1eb785873948fb2ad9771a671290b3abae9b13f1'  # pragma: allowlist secret
route: full
route_source: pinned
risk: low
review: thorough
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 0
context: [scripts/agent_check.py, scripts/agent_check_lib/close_story.py, scripts/agent_token_report.py, scripts/agent_check_lib/token_parser.py, scripts/agent_check_lib/token_kpi.py, scripts/agent_check_lib/model_catalog.py, tests/unit/tooling/test_agent_token_report.py, tests/unit/tooling/test_agent_token_report_catalog_and_output.py, tests/unit/tooling/test_close_story.py, docs/strategy/strategie-agentique-hybride.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-07, REQ-08, REQ-09, INV-1, INV-3, OKR-3
**Problem:** Q-08 Plan `--conv` drops on comma/repeat in `close-story`; `*-xhigh` scores `quick`; `step_index` inversions go unreported.
**Approach:** Normalize `--conv` in `token_parser.py`, `agent_token_report.py`, `close_story.py`; score catalog `xhigh` as `deep` in `model_catalog.py`; report `step_index_inversions`.

## Boundaries & Constraints

**Always:** `INV-1` static/governance/docs/unit exit `0`; `INV-3` `.agents/skills/bmad*` (`model-catalog.toml`) untouched & `FALLBACK_MODEL_CATALOG` 1:1; keep single-`--conv`, `SKIP:` stderr exit `0`, `<= 400 L` files.
**Never:** Edit `.agents/skills/bmad*`, `FALLBACK_MODEL_CATALOG`, `_bmad/custom/config.user.toml`; break MD Hygiene/KPI/Peak lines; `git push`.

## I/O & Edge-Case Matrix

| ID | Input | Expected & Error |
|---|---|---|
| REQ-07 | `--conv a,b` or repeated `--conv` (shared subs) | Sums roots once (`root_conversations==2`), dedups subs; `close-story` emits `--conv <id>` each |
| REQ-08/INV-3 | `hydrogen-tiered-xhigh`/`neon-xhigh` vs `tiered-high` vs unknown | `"deep"` (`3.0x`) vs `"quick"` (`1.0x`) vs `"unknown"`; `FALLBACK_MODEL_CATALOG == model-catalog.toml` |
| REQ-09 | `step_index` `[0,2,1]`/`[0,1,1]` vs `[0,1,2]`/missing/bool | `step_index_inversions > 0` + `> WARNING:` on rewind/dup; `0` (no warning) otherwise |
| INV-1 | Single `--conv` or unset/missing `--transcripts-dir` | Identical single-conv discovery and `SKIP:` stderr + exit `0` |

</frozen-after-approval>

## Code Map

- `.agent_check/tmp/scout_pack-story-telemetry-accuracy-and-split-brain-detection.md` (path-linked); `agent_check.py` L192–197 forwards `close-story` verbatim.
- Add `normalize_conv_ids` & `record_step_index_transition` to `token_kpi.py` (144 L) so `token_parser.py`/`agent_token_report.py` stay `<= 400 L`.
- Pitfalls: exclude `bool` from `int`; keep `test_agent_token_report*.py <= 400 L` via new subdomain file; keep MD strings (`test_agent_token_report_catalog_and_output.py:270,331-338`); final epic story -> T-D3 `thorough` review.

## Tasks & Acceptance

**Execution:**

### Lot 2a (8 files)
- [x] `scripts/agent_check_lib/token_kpi.py` -- Add `normalize_conv_ids`, `record_step_index_transition` (`curr<=prev`, non-bool `int`), `KpiStatsLike.step_index_inversions`.
- [x] `scripts/agent_check_lib/token_parser.py` -- Add `step_index_inversions: int = 0`; track `last_step_index` pre-`_is_llm_turn_record`; normalize `convs`.
- [x] `scripts/agent_check_lib/model_catalog.py` -- Return `"deep"` when catalog-matched & `"xhigh" in tokens`.
- [x] `scripts/agent_token_report.py` -- Normalize `args.conv`; sum `step_index_inversions` (total+per-conv); emit count + `> WARNING:` if `> 0`.
- [x] `scripts/agent_check_lib/close_story.py` -- `--conv` `action="append", default=[]`; widen `conv`; emit `--conv <id>` per UUID.
- [x] `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` -- Update L158 (`xhigh`->`"deep"`); test `3.0x` vs `1.0x` & unknown `-xhigh` (`REQ-08`,`INV-3`).
- [x] `tests/unit/tooling/test_agent_token_report_sessions_and_inversions.py` -- Create `REQ-07` (multi/comma `--conv`) & `REQ-09` (`step_index`) JSON+MD tests.
- [x] `tests/unit/tooling/test_close_story.py` -- Test repeated/comma `--conv` passthrough (`REQ-07`).

**Acceptance Criteria:**
- OKR-3/REQ-07: WHEN repeated/comma `--conv` pass to `agent_token_report.py`/`close-story`, roots sum once with deduped subs.
- OKR-3/REQ-08/INV-3: WHEN `classify_catalog_model` checks `*-xhigh` vs `*-high`, returns `"deep"` vs `"quick"` keeping catalog 1:1.
- OKR-3/REQ-09: WHEN `step_index` is non-monotonic, JSON+MD emit `step_index_inversions > 0` + warning; `0` otherwise.
- INV-1: WHEN tooling tests and `agent_check.py static` run, all exit `0`.

## Implementation Notes

- Added `normalize_conv_ids` and `record_step_index_transition` to `scripts/agent_check_lib/token_kpi.py` (`175 L`) and wired them through `token_parser.py` (`398 L`), `agent_token_report.py` (`391 L`), and `close_story.py` (`297 L`).
- Updated `classify_catalog_model` in `scripts/agent_check_lib/model_catalog.py` (`176 L`) to classify catalog-matched `xhigh` variants as `"deep"` while leaving `FALLBACK_MODEL_CATALOG` and `.agents/skills/bmad/assets/model-catalog.toml` untouched (`INV-3`).
- Preserved `<= 400 L` on all modified/created Python files, splitting multi-session `--conv` and `step_index_inversions` tests into `tests/unit/tooling/test_agent_token_report_sessions_and_inversions.py` (`260 L`).
- Patched `agent_token_report.py` after `edge-case-hunter` triage so whitespace/comma-only `--conv` without `--story` matches 0 transcripts instead of scanning the entire `transcripts_dir`.

## Plan Change Log

## Review Triage Log

| Lens | Location | Verdict | Route | Evidence |
|---|---|---|---|---|
| `edge-case-hunter` | `scripts/agent_token_report.py:276` | `false` | reject | `format_markdown` is only called with `aggregate_reports(...)` output, which always sets `step_index_inversions` to an `int` sum; `None` is unreachable. |
| `edge-case-hunter` | `scripts/agent_check_lib/token_kpi.py:155-156` | `false` | reject | `normalize_conv_ids` requires `str \| Sequence[str] \| None` (`mypy --strict`) and all callers pass `list[str]`, `str`, or `None`; `None` elements inside the sequence are unreachable. |
| `edge-case-hunter` | `scripts/agent_token_report.py:366` | `medium` | `patch` | Passing `--conv " , "` or `" "` without `--story` leaves `args.conv` truthy while `normalize_conv_ids(args.conv)` returns `[]`, causing `discover_transcript_files` to treat the filter as unset and aggregate all transcripts in `transcripts_dir`. |
| `edge-case-hunter` | `scripts/agent_check_lib/close_story.py:119-120` | `false` | reject | Conversation IDs are UUIDs or folder names that do not start with `-`, and `test_close_story.py` plus the frozen matrix require discrete `["--conv", "<id>"]` tokens. |

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | Create `test_agent_token_report_sessions_and_inversions.py` + existing tooling tests | Hermetic `<= 1.0 s` |
| L1b/L2/L3/L4/Security/L5 | N/A | — | Dev-only CLI |

**Commands:** `.venv/bin/pytest tests/unit/tooling/test_agent_token_report*.py tests/unit/tooling/test_close_story.py --no-cov -q`, `.venv/bin/python scripts/agent_check.py static`
