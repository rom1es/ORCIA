---
title: "Deterministic GitNexus CodeGraph API Integration"
type: feature
ticket: 3
story_id: "story-deterministic-gitnexus-codegraph-api-integration"
source: "docs/implementation-artifacts/bmad/epic-finops-hardening-wave-3/tickets/story-deterministic-gitnexus-codegraph-api-integration.md"
created: "2026-12-18"
status: done
baseline_revision: "adab79e21926504ede7666c4322ce34a115f2106"  # pragma: allowlist secret
plan_conv_id: "b9e09961-adaf-40b4-8506-ca49c5f2ed6c"
route: "full"
route_source: "pinned"
risk: "high"
review: "thorough"
review_source: "pinned"
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 1
covers: [REQ-12, REQ-13, REQ-14, REQ-15]
okrs: [OKR-4]
invariants: [INV-1, INV-3, INV-5]
context: [scripts/scout_pack.py, scripts/preflight_story_scope.py, scripts/agent_check_lib/finops_helpers.py, scripts/agent_check_lib/stage_diff.py, scripts/agent_check_lib/scout_story.py]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-12`, `REQ-12b`, `REQ-13`, `REQ-14`, `REQ-15`, `OKR-4`, `INV-1`, `INV-3`, `INV-5`

**Problem:** Phase 0 scoping, preflight, and diff signatures lack 1-hop blast-radius telemetry without LLM MCP exposure or offline blocking.

**Approach:** Add a stdlib GitNexus client (`<= 500ms`, AST fallback, `git status` dirty overlay) and wire 1-hop edges into `scout_pack.py`, `finops_helpers.py`/`preflight_story_scope.py`, and `stage_diff.py`.

## Boundaries & Constraints

**Always:** `INV-1` (`diff-cover >= 80%`, Tier-1, sandbox audits), `INV-3` (CLI Python-only GitNexus, `<= 500ms`, AST + dirty merge, zero LLM MCP), `INV-5` (`<= 400` L/prod file, `ruff`/`mypy`/`lint-imports`, `L1a` socket hermetic).

**Never:** Expose GitNexus as LLM MCP; add non-stdlib deps; block CLI tools offline; exceed `400` L/prod file.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| :--- | :--- | :--- | :--- | :--- |
| REQ-12 | Stalled / offline | `2.0s` stalled TCP/Unix mock or unset URL | AST 1-hop edges `< 0.6s`, `source="ast_fallback"`, 0 leaked sockets | Close in `finally:` |
| REQ-12b | Dirty overlay | Online GitNexus + dirty `.py`/`.ts`/`.tsx` | Merges dirty-file AST callers/callees | Skip if non-git |
| REQ-13 | Scout blast | Seed targets + Tier-1 1-hop neighbor | `## 1b. Transitive Blast Radius (1-hop)` + Tier-1 flag | Fail-open |
| REQ-14 | Phase 0 impact | `agent_check.py phase0 --story <path>` | Writes `.agent_check/tmp/impact-<story_id>.json`, passes `impact_json` | Fail-open |
| REQ-15 | Diff signatures | Modified `.py`/`.ts`/`.tsx` in `stage_filtered_diff()` | Appends `## 1-Hop Caller & Callee Interface Signatures` | Omit if empty |

</frozen-after-approval>

## Code Map

- **Scout Pack:** `.agent_check/tmp/scout_pack-story-deterministic-gitnexus-codegraph-api-integration.md`
- Create `scripts/agent_check_lib/gitnexus_client.py` (`<= 350` L); modify `scripts/scout_pack.py` (`367` L), `scripts/agent_check_lib/finops_helpers.py` (`374` L), `scripts/preflight_story_scope.py` (`391` L), `scripts/agent_check_lib/scout_story.py` (`259` L), `scripts/agent_check_lib/stage_diff.py` (`282` L).

## Tasks & Acceptance

**Execution:**
- [x] Create `scripts/agent_check_lib/gitnexus_client.py` -- `BlastRadiusResult`, `<= 500ms` TCP/Unix JSON-RPC query, `.py`/`.ts`/`.tsx` AST graph, `git status` dirty overlay, `write_phase0_impact_json()`, `format_blast_radius_section()` (`REQ-12`, `REQ-12b`, `INV-3`, `INV-5`).
- [x] `scripts/scout_pack.py` -- accept `blast_radius`, emit `## 1b. Transitive Blast Radius (1-hop)`, tag Tier-1 neighbors (`REQ-13`).
- [x] `scripts/agent_check_lib/finops_helpers.py` & `scripts/preflight_story_scope.py` -- emit impact JSON in `run_phase0()`, pass `impact_json`, reuse `blast`, union `callers`/`callees` in `load_impact_json()` (`REQ-14`).
- [x] `scripts/agent_check_lib/scout_story.py` & `scripts/agent_check_lib/stage_diff.py` -- `extract_interface_signatures()` + 1-hop signatures in `diff-<short_sha>-signatures.md` (`REQ-15`).
- [x] Create `tests/unit/tooling/test_gitnexus_client.py` & extend `tests/unit/tooling/test_{scout_pack,preflight_and_governance_lint,finops_phase0_and_fmt_check,stage_diff_and_bmad_overrides}.py` -- `2.0s` stalled TCP (`allow_local_socket`) & Unix (`< 0.6s`, 0 `ResourceWarning`), dirty overlay, Tier-1, `phase0`, `stage_diff` (`INV-1`, `INV-3`, `INV-5`).

**Acceptance Criteria:**
- `REQ-12`/`OKR-4`: Offline/`> 500ms` stall returns AST + dirty edges `< 0.6s`, 0 leaked sockets.
- `REQ-13`/`OKR-4`: `build_scout_pack()` emits `## 1b. Transitive Blast Radius (1-hop)` with Tier-1 tags.
- `REQ-14`/`OKR-4`: `phase0` writes impact JSON and feeds `impact_json` to `preflight_story_scope.py`.
- `REQ-15`/`OKR-4`: `stage_filtered_diff()` appends 1-hop signatures online and offline.

## Implementation Notes

## Plan Change Log

## Review Triage Log
- **[Accepted | `arch-orcia`]** Path traversal / `..` filter bypass in GitNexus RPC edges, `load_impact_json()`, and `stage_diff` neighbor reads -> Added `sanitize_repo_rel_path()` in `gitnexus_ast.py` and wired into `is_source_code_file`, `gitnexus_client.py`, `stage_diff.py`, and `preflight_story_scope.py`.
- **[Accepted | `edge-case-hunter`, `arch-orcia`]** Empty HTTP header `IndexError`, `git status` missing `-uall` / `errors="replace"` / `OSError`, `ast.parse` NUL `ValueError`, socket FD leak on non-ASCII URL, and fail-open wrappers -> Fixed HTTP header check, `-uall` + `errors="replace"`, `(SyntaxError, ValueError)` + `(OSError, ValueError, RuntimeError)`, pre-socket header encoding, and fail-open guards in `stage_diff.py` and `finops_helpers.py`.
- **[Accepted | `edge-case-hunter`, `arch-orcia`]** `<= 500ms` budget only bounded socket I/O, not `git status` / `compute_ast_edges` -> Threaded shared monotonic deadline from `query_blast_radius()` through `_list_dirty_source_files()`, `_query_endpoint()`, and `compute_ast_edges()` (using `posixpath` string ops).
- **[Accepted | `verification-gap`, `edge-case-hunter`]** `stage_filtered_diff` omitted `diff_excludes`, and caller slicing starved callees / duplicated mutual edges / wasted slots on empty neighbors -> Wired `diff_excludes=effective_excludes` and `_collect_hop_sig_blocks()` (balanced caller/callee budget, `caller/callee` dedup, non-empty filter).
- **[Accepted | `verification-gap`]** Untested `run_phase0` fail-open (`OSError`/`ScoutStoryError`), non-timeout GitNexus errors, and oversized `timeout_ms=2000` clamp -> Added L1a tests across `test_gitnexus_client.py`, `test_finops_phase0_and_fmt_check.py`, and `test_stage_diff_and_bmad_overrides.py` (`92` L1a tests PASS, `0` `ResourceWarning`s).

## Verification

### AD-17 Test Delta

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

**Commands:**
- Add & run `.venv/bin/pytest -q` on the 5 `L1a` targets above (`0` `ResourceWarning`); `.venv/bin/python scripts/agent_check.py static` (`ruff`, `mypy`, `lint-imports`, `<= 400` L, `diff-cover >= 80%`).
