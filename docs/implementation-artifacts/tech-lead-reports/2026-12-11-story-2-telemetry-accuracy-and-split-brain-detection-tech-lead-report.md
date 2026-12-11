---
date: 2026-12-11
story: "2"
domain: "Tooling & Agentic Governance (feature)"
summary: "Aggregate Plan and Exec Q-08 sessions via repeatable or comma-separated `--conv` UUIDs (including Story 1's `close-story` CLI passthrough), weight `xhigh`-tiered models as `deep`, and detect `step_in…"
status: built
route: dispatch
baseline_commit: "1eb785873948fb2ad9771a671290b3abae9b13f1" # pragma: allowlist secret
review_loop_iteration: 0
---

# 2 — Telemetry Accuracy and Split-Brain Detection

- **Date**: 2026-12-11
- **Story / Sprint Key**: `2`
- **Capability(ies)**: `REQ-07`, `REQ-08`, `REQ-09`
- **Author / Context**: Aggregate Plan and Exec Q-08 sessions via repeatable or comma-separated `--conv` UUIDs (including Story 1's `close-story` CLI passthrough), weight `xhigh`-tiered models as `deep`, and detect `step_index_inversions` split-brain transcripts. | Risk: Standard (`low`)
- **Associated Commits**: `1bea54b9`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`low`)
**Traces:** REQ-07, REQ-08, REQ-09, INV-1, INV-3, OKR-3
**Problem:** Q-08 Plan `--conv` drops on comma/repeat in `close-story`; `*-xhigh` scores `quick`; `step_index` inversions go unreported.
**Approach:** Normalize `--conv` in `token_parser.py`, `agent_token_report.py`, `close_story.py`; score catalog `xhigh` as `deep` in `model_catalog.py`; report `step_index_inversions`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1` static/governance/docs/unit exit `0`; `INV-3` `.agents/skills/bmad*` (`model-catalog.toml`) untouched & `FALLBACK_MODEL_CATALOG` 1:1; keep single-`--conv`, `SKIP:` stderr exit `0`, `<= 400 L` files.
**Never:** Edit `.agents/skills/bmad*`, `FALLBACK_MODEL_CATALOG`, `_bmad/custom/config.user.toml`; break MD Hygiene/KPI/Peak lines; `git push`.

### 1.3 Acceptance Criteria
- OKR-3/REQ-07: WHEN repeated/comma `--conv` pass to `agent_token_report.py`/`close-story`, roots sum once with deduped subs.
- OKR-3/REQ-08/INV-3: WHEN `classify_catalog_model` checks `*-xhigh` vs `*-high`, returns `"deep"` vs `"quick"` keeping catalog 1:1.
- OKR-3/REQ-09: WHEN `step_index` is non-monotonic, JSON+MD emit `step_index_inversions > 0` + warning; `0` otherwise.
- INV-1: WHEN tooling tests and `agent_check.py static` run, all exit `0`.

- **Ticket `verify`**: Unit tests confirm multi-`--conv` Plan+Exec aggregation (plus `close-story` passthrough), `*-xhigh` -> `deep` classification with `FALLBACK_MODEL_CATALOG` parity preserved, and `step_index_inversions` reporting in `agent_token_report.py`.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Input | Expected & Error |
|---|---|---|
| REQ-07 | `--conv a,b` or repeated `--conv` (shared subs) | Sums roots once (`root_conversations==2`), dedups subs; `close-story` emits `--conv <id>` each |
| REQ-08/INV-3 | `hydrogen-tiered-xhigh`/`neon-xhigh` vs `tiered-high` vs unknown | `"deep"` (`3.0x`) vs `"quick"` (`1.0x`) vs `"unknown"`; `FALLBACK_MODEL_CATALOG == model-catalog.toml` |
| REQ-09 | `step_index` `[0,2,1]`/`[0,1,1]` vs `[0,1,2]`/missing/bool | `step_index_inversions > 0` + `> WARNING:` on rewind/dup; `0` (no warning) otherwise |
| INV-1 | Single `--conv` or unset/missing `--transcripts-dir` | Identical single-conv discovery and `SKIP:` stderr + exit `0` |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/token_kpi.py` -- Add `normalize_conv_ids`, `record_step_index_transition` (`curr<=prev`, non-bool `int`), `KpiStatsLike.step_index_inversions`.
- [x] `scripts/agent_check_lib/token_parser.py` -- Add `step_index_inversions: int = 0`; track `last_step_index` pre-`_is_llm_turn_record`; normalize `convs`.
- [x] `scripts/agent_check_lib/model_catalog.py` -- Return `"deep"` when catalog-matched & `"xhigh" in tokens`.
- [x] `scripts/agent_token_report.py` -- Normalize `args.conv`; sum `step_index_inversions` (total+per-conv); emit count + `> WARNING:` if `> 0`.
- [x] `scripts/agent_check_lib/close_story.py` -- `--conv` `action="append", default=[]`; widen `conv`; emit `--conv <id>` per UUID.
- [x] `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` -- Update L158 (`xhigh`->`"deep"`); test `3.0x` vs `1.0x` & unknown `-xhigh` (`REQ-08`,`INV-3`).
- [x] `tests/unit/tooling/test_agent_token_report_sessions_and_inversions.py` -- Create `REQ-07` (multi/comma `--conv`) & `REQ-09` (`step_index`) JSON+MD tests.
- [x] `tests/unit/tooling/test_close_story.py` -- Test repeated/comma `--conv` passthrough (`REQ-07`).

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | Create `test_agent_token_report_sessions_and_inversions.py` + existing tooling tests | Hermetic `<= 1.0 s` |
| L1b/L2/L3/L4/Security/L5 | N/A | — | Dev-only CLI |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/bmad/epic-agentic-closure-and-telemetry-hardening/tickets/story-telemetry-accuracy-and-split-brain-detection-plan.md` | Created | `+95 / -0` |
| `scripts/agent_check_lib/close_story.py` | Modified | `+14 / -7` |
| `scripts/agent_check_lib/model_catalog.py` | Modified | `+1 / -1` |
| `scripts/agent_check_lib/token_kpi.py` | Modified | `+31 / -0` |
| `scripts/agent_check_lib/token_parser.py` | Modified | `+8 / -2` |
| `scripts/agent_token_report.py` | Modified | `+18 / -5` |
| `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` | Modified | `+42 / -42` |
| `tests/unit/tooling/test_agent_token_report_sessions_and_inversions.py` | Created | `+260 / -0` |
| `tests/unit/tooling/test_close_story.py` | Modified | `+88 / -0` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+1` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
.../test_agent_token_report_catalog_and_output.py  |  84 +++----
 ...t_agent_token_report_sessions_and_inversions.py | 260 +++++++++++++++++++++
 tests/unit/tooling/test_close_story.py             |  88 +++++++
 3 files changed, 390 insertions(+), 42 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.76 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/mypy --strict apps/api apps/worker packages/orcia…` |
| `lint-tests` | `PASS` | 0 | 7.81 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.01 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python -m pytest tests/unit/test_i18n_backend_cat…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.20 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python -m pytest tests/unit/test_integration_no_m…` |
| `lint-imports` | `PASS` | 0 | 0.43 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/lint_spine.py --workspace docs/arc…` |
| `rules-lint` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.39 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/generate_test_fixture_index.py --c…` |
| `openapi-check` | `PASS` | 0 | 10.68 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/generate_vitest_openapi_mocks.py -…` |
| `coverage-gate` | `PASS` | 0 | 0.30 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/agent_check_lib/coverage_gate.py -…` |
| `diff-cover` | `PASS` | 0 | 0.41 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `9,658,014` / `2,980,111` |
| Weighted Cost / Pro Share | `2,717,969.95` units / `13.2%` |
| Cache Hit / Duplicate `read_file` Rate | `90.4%` / `12.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `1651582f-2e53-4f4b-a7f2-4f556e7286fc, 67b6351d-6e8f-4b0a-a5df-4e9576282b1e, ce509564-15e8-49c6-80f5-e1031872a90c, e1264445-8358-4b09-accb-0…` |
| Always-On Rule Bytes | `AGENTS.md=3736 B`, `always-on=3747 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 35 | 4,253,882 | 90.2% | 20,686 | 883,395.30 | 32.5% |
| `gemini-4-hydrogen-tiered-high` | 49 | 4,358,000 | 93.0% | 75,137 | 1,009,542.10 | 37.1% |
| `gemini-4-hydrogen-tiered-xhigh` | 5 | 188,285 | 70.7% | 12,735 | 358,305.00 | 13.2% |
| `gemini-4-neon-high` | 13 | 857,847 | 81.9% | 21,451 | 466,727.55 | 17.2% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 20 | 2,346,059 |
| `other_tool` | 9 | 924,664 |
| `read_docs` | 4 | 217,863 |
| `read_src` | 18 | 941,340 |
| `read_test` | 13 | 827,812 |
| `run_test_or_check` | 14 | 1,650,506 |
| `shell_explore` | 13 | 1,444,366 |
| `write_docs` | 6 | 701,395 |
| `write_src` | 1 | 102,216 |
| `write_test` | 4 | 501,793 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
| Lens | Location | Verdict | Route | Evidence |
|---|---|---|---|---|
| `edge-case-hunter` | `scripts/agent_token_report.py:276` | `false` | reject | `format_markdown` is only called with `aggregate_reports(...)` output, which always sets `step_index_inversions` to an `int` sum; `None` is unreachable. |
| `edge-case-hunter` | `scripts/agent_check_lib/token_kpi.py:155-156` | `false` | reject | `normalize_conv_ids` requires `str \| Sequence[str] \| None` (`mypy --strict`) and all callers pass `list[str]`, `str`, or `None`; `None` elements inside the sequence are unreachable. |
| `edge-case-hunter` | `scripts/agent_token_report.py:366` | `medium` | `patch` | Passing `--conv " , "` or `" "` without `--story` leaves `args.conv` truthy while `normalize_conv_ids(args.conv)` returns `[]`, causing `discover_transcript_files` to treat the filter as unset and aggregate all transcripts in `transcripts_dir`. |
| `edge-case-hunter` | `scripts/agent_check_lib/close_story.py:119-120` | `false` | reject | Conversation IDs are UUIDs or folder names that do not start with `-`, and `test_close_story.py` plus the frozen matrix require discrete `["--conv", "<id>"]` tokens. |
