---
date: 2026-12-18
story: "3"
domain: "General (feature)"
summary: "Build `scripts/agent_check_lib/gitnexus_client.py` as a 0-token deterministic API (`<= 500ms` timeout, fail-open local AST fallback, `git status` dirty-file merge) and wire 1-hop caller/callee edges…"
status: built
route: dispatch
baseline_commit: "adab79e21926504ede7666c4322ce34a115f2106" # pragma: allowlist secret
review_loop_iteration: 1
---

# 3 — Deterministic GitNexus CodeGraph API Integration

- **Date**: 2026-12-18
- **Story / Sprint Key**: `3`
- **Capability(ies)**: `REQ-12`, `REQ-13`, `REQ-14`, `REQ-15`
- **Author / Context**: Build `scripts/agent_check_lib/gitnexus_client.py` as a 0-token deterministic API (`<= 500ms` timeout, fail-open local AST fallback, `git status` dirty-file merge) and wire 1-hop caller/callee edges into `scripts/scout_pack.py`, `agent_check.py phase0` (`scripts/agent_check_lib/finops_helpers.py` -> `scripts/preflight_story_scope.py --impact-json`), and `scripts/agent_check_lib/stage_diff.py` without exposing any direct LLM MCP tool. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-12`, `REQ-12b`, `REQ-13`, `REQ-14`, `REQ-15`, `OKR-4`, `INV-1`, `INV-3`, `INV-5`

**Problem:** Phase 0 scoping, preflight, and diff signatures lack 1-hop blast-radius telemetry without LLM MCP exposure or offline blocking.

**Approach:** Add a stdlib GitNexus client (`<= 500ms`, AST fallback, `git status` dirty overlay) and wire 1-hop edges into `scout_pack.py`, `finops_helpers.py`/`preflight_story_scope.py`, and `stage_diff.py`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1` (`diff-cover >= 80%`, Tier-1, sandbox audits), `INV-3` (CLI Python-only GitNexus, `<= 500ms`, AST + dirty merge, zero LLM MCP), `INV-5` (`<= 400` L/prod file, `ruff`/`mypy`/`lint-imports`, `L1a` socket hermetic).

**Never:** Expose GitNexus as LLM MCP; add non-stdlib deps; block CLI tools offline; exceed `400` L/prod file.

### 1.3 Acceptance Criteria
- `REQ-12`/`OKR-4`: Offline/`> 500ms` stall returns AST + dirty edges `< 0.6s`, 0 leaked sockets.
- `REQ-13`/`OKR-4`: `build_scout_pack()` emits `## 1b. Transitive Blast Radius (1-hop)` with Tier-1 tags.
- `REQ-14`/`OKR-4`: `phase0` writes impact JSON and feeds `impact_json` to `preflight_story_scope.py`.
- `REQ-15`/`OKR-4`: `stage_filtered_diff()` appends 1-hop signatures online and offline.

- **Ticket `verify`**: Unit tests verify `< 500ms` fail-open timeout handling, local AST fallback, dirty-file merging, `## 1b. Transitive Blast Radius (1-hop)` emission in `scout_pack.py`, end-to-end `phase0` -> `--impact-json` -> `preflight_story_scope.py` wiring, and 1-hop signature enrichment in `stage_diff.py`.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-12 | Stalled / offline | `2.0s` stalled TCP/Unix mock or unset URL | AST 1-hop edges `< 0.6s`, `source="ast_fallback"`, 0 leaked sockets | Close in `finally:` |
| REQ-12b | Dirty overlay | Online GitNexus + dirty `.py`/`.ts`/`.tsx` | Merges dirty-file AST callers/callees | Skip if non-git |
| REQ-13 | Scout blast | Seed targets + Tier-1 1-hop neighbor | `## 1b. Transitive Blast Radius (1-hop)` + Tier-1 flag | Fail-open |
| REQ-14 | Phase 0 impact | `agent_check.py phase0 --story <path>` | Writes `.agent_check/tmp/impact-<story_id>.json`, passes `impact_json` | Fail-open |
| REQ-15 | Diff signatures | Modified `.py`/`.ts`/`.tsx` in `stage_filtered_diff()` | Appends `## 1-Hop Caller & Callee Interface Signatures` | Omit if empty |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] Create `scripts/agent_check_lib/gitnexus_client.py` -- `BlastRadiusResult`, `<= 500ms` TCP/Unix JSON-RPC query, `.py`/`.ts`/`.tsx` AST graph, `git status` dirty overlay, `write_phase0_impact_json()`, `format_blast_radius_section()` (`REQ-12`, `REQ-12b`, `INV-3`, `INV-5`).
- [x] `scripts/scout_pack.py` -- accept `blast_radius`, emit `## 1b. Transitive Blast Radius (1-hop)`, tag Tier-1 neighbors (`REQ-13`).
- [x] `scripts/agent_check_lib/finops_helpers.py` & `scripts/preflight_story_scope.py` -- emit impact JSON in `run_phase0()`, pass `impact_json`, reuse `blast`, union `callers`/`callees` in `load_impact_json()` (`REQ-14`).
- [x] `scripts/agent_check_lib/scout_story.py` & `scripts/agent_check_lib/stage_diff.py` -- `extract_interface_signatures()` + 1-hop signatures in `diff-<short_sha>-signatures.md` (`REQ-15`).
- [x] Create `tests/unit/tooling/test_gitnexus_client.py` & extend `tests/unit/tooling/test_{scout_pack,preflight_and_governance_lint,finops_phase0_and_fmt_check,stage_diff_and_bmad_overrides}.py` -- `2.0s` stalled TCP (`allow_local_socket`) & Unix (`< 0.6s`, 0 `ResourceWarning`), dirty overlay, Tier-1, `phase0`, `stage_diff` (`INV-1`, `INV-3`, `INV-5`).

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | Create | `tests/unit/tooling/test_gitnexus_client.py` | `2.0s` dead-socket `< 0.6s` (`allow_local_socket`), AST fallback, dirty merge (`REQ-12`, `INV-3`). |
| L1a | Extend | `tests/unit/tooling/test_{scout_pack,preflight_and_governance_lint,finops_phase0_and_fmt_check,stage_diff_and_bmad_overrides}.py` | `scout_pack`, `phase0` `--impact-json`, `stage_diff` signatures (`REQ-13..15`, `INV-1`, `INV-5`). |
| L1b | N/A | — | CLI tooling only; web UI untouched. |
| L2 | N/A | — | No API, core, connectors, PG18, or Redis. |
| L3 | N/A | — | No OpenAPI, DTO, or `api-client` changes. |
| L4 | N/A | — | No LLM, RAG, or cassette runtime. |
| Security | N/A | — | No auth/sandbox code; CLI-only (`INV-3`). |
| L5 | N/A | — | No web journeys or E2E specs affected. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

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
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 1.10 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/mypy --strict apps/api apps/worker pa…` |
| `lint-tests` | `PASS` | 0 | 7.56 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.45 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python -m pytest tests/unit/test_i18n…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.23 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python -m pytest tests/unit/test_inte…` |
| `lint-imports` | `PASS` | 0 | 0.51 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/lint_spine.py --worksp…` |
| `rules-lint` | `PASS` | 0 | 0.08 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.44 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/lint_agent_governance.…` |
| `fixture-index` | `PASS` | 0 | 0.20 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/generate_test_fixture_…` |
| `openapi-check` | `PASS` | 0 | 10.26 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/export_openapi.py --ch…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/generate_vitest_openap…` |
| `coverage-gate` | `PASS` | 0 | 0.39 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/agent_check_lib/covera…` |
| `diff-cover` | `PASS` | 0 | 0.56 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python -m diff_cover.diff_cover_tool…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `15,482,525` / `6,774,038` |
| Weighted Cost / Pro Share | `4,859,461.75` units / `14.2%` |
| Cache Hit / Duplicate `read_file` Rate | `90.3%` / `4.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `23d4fe16-c0aa-46df-af96-d4de8d7eddf2, 4751e986-b117-4719-a33c-18ea683708e1, b9e09961-adaf-40b4-8506-ca49c5f2ed6c, cbd09daa-ce61-466e-b7d4-9…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 96 | 11,700,242 | 93.2% | 130,509 | 2,402,676.80 | 49.4% |
| `gemini-4-hydrogen-tiered-high` | 17 | 1,069,832 | 81.3% | 53,148 | 499,396.10 | 10.3% |
| `gemini-4-hydrogen-tiered-xhigh` | 7 | 343,354 | 74.8% | 29,487 | 690,743.10 | 14.2% |
| `gemini-4-neon-high` | 34 | 2,369,097 | 81.9% | 55,429 | 1,266,645.75 | 26.1% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 15 | 1,642,850 |
| `other_tool` | 15 | 1,671,239 |
| `read_docs` | 3 | 151,524 |
| `read_src` | 36 | 2,154,711 |
| `read_test` | 20 | 1,739,779 |
| `run_test_or_check` | 27 | 3,897,619 |
| `shell_explore` | 10 | 965,372 |
| `write_docs` | 5 | 536,381 |
| `write_src` | 15 | 1,586,410 |
| `write_test` | 8 | 1,136,640 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **[Accepted | `arch-orcia`]** Path traversal / `..` filter bypass in GitNexus RPC edges, `load_impact_json()`, and `stage_diff` neighbor reads -> Added `sanitize_repo_rel_path()` in `gitnexus_ast.py` and wired into `is_source_code_file`, `gitnexus_client.py`, `stage_diff.py`, and `preflight_story_scope.py`.
- **[Accepted | `edge-case-hunter`, `arch-orcia`]** Empty HTTP header `IndexError`, `git status` missing `-uall` / `errors="replace"` / `OSError`, `ast.parse` NUL `ValueError`, socket FD leak on non-ASCII URL, and fail-open wrappers -> Fixed HTTP header check, `-uall` + `errors="replace"`, `(SyntaxError, ValueError)` + `(OSError, ValueError, RuntimeError)`, pre-socket header encoding, and fail-open guards in `stage_diff.py` and `finops_helpers.py`.
- **[Accepted | `edge-case-hunter`, `arch-orcia`]** `<= 500ms` budget only bounded socket I/O, not `git status` / `compute_ast_edges` -> Threaded shared monotonic deadline from `query_blast_radius()` through `_list_dirty_source_files()`, `_query_endpoint()`, and `compute_ast_edges()` (using `posixpath` string ops).
- **[Accepted | `verification-gap`, `edge-case-hunter`]** `stage_filtered_diff` omitted `diff_excludes`, and caller slicing starved callees / duplicated mutual edges / wasted slots on empty neighbors -> Wired `diff_excludes=effective_excludes` and `_collect_hop_sig_blocks()` (balanced caller/callee budget, `caller/callee` dedup, non-empty filter).
- **[Accepted | `verification-gap`]** Untested `run_phase0` fail-open (`OSError`/`ScoutStoryError`), non-timeout GitNexus errors, and oversized `timeout_ms=2000` clamp -> Added L1a tests across `test_gitnexus_client.py`, `test_finops_phase0_and_fmt_check.py`, and `test_stage_diff_and_bmad_overrides.py` (`92` L1a tests PASS, `0` `ResourceWarning`s).
