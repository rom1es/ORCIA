---
id: 3
type: story
title: "Deterministic GitNexus CodeGraph API Integration"
parent: "epic-finops-hardening-wave-3"
covers: [REQ-12, REQ-13, REQ-14, REQ-15]
okrs: [OKR-4]
invariants: [INV-1, INV-3, INV-5]
context:
  - scripts/scout_pack.py
  - scripts/preflight_story_scope.py
  - scripts/agent_check_lib/finops_helpers.py
  - scripts/agent_check_lib/stage_diff.py
  - scripts/agent_check_lib/scout_story.py
  - tests/unit/tooling/test_scout_pack.py
  - tests/unit/tooling/test_preflight_and_governance_lint.py
  - tests/unit/tooling/test_stage_diff_and_bmad_overrides.py
after: [1]
refined: true
hitl: false
risk: high
---

# Deterministic GitNexus CodeGraph API Integration

## Description

Integrates GitNexus strictly as a 0-token deterministic Python API inside CLI tooling (never exposed as a direct LLM MCP tool in execution or review loops). Adds `scripts/agent_check_lib/gitnexus_client.py` with a `<= 500ms` timeout, fail-open local AST fallback, and dirty-file overlay via `git status` plus local AST, then wires 1-hop caller/callee blast-radius intelligence into `scout_pack.py`, `preflight_story_scope.py`, and `stage_diff.py`.

## Requirements

- **REQ-12 (OKR-4) — Bounded Timeout and Fail-Open Fallback:** `gitnexus_client.py` shall query GitNexus with a `<= 500ms` timeout and fall back to local AST analysis when GitNexus is unavailable or offline.
- **REQ-12b (OKR-4) — Dirty-File Overlay Merge:** `gitnexus_client.py` shall merge uncommitted files from `git status` parsed via local AST on top of GitNexus graph results.
- **REQ-13 (OKR-4) — Scout Pack 1-Hop Transitive Blast Radius:** `scout_pack.py` shall emit `## 1b. Transitive Blast Radius (1-hop)` listing source callers and callees for Phase 0 scoping and Tier-1 detection.
- **REQ-14 (OKR-4) — Phase 0 Impact Wiring:** `agent_check.py phase0` (`finops_helpers.py`) shall emit GitNexus transitive impact JSON and pass `--impact-json` to `preflight_story_scope.py`.
- **REQ-15 (OKR-4) — Diff Signature 1-Hop Enrichment:** `stage_filtered_diff()` shall enrich `diff-<short_sha>-signatures.md` with 1-hop caller and callee interface signatures for `arch-orcia`.

## Invariants & Boundaries

- Binding invariants: `INV-1 — Zero Coverage and Security Posture Regression`, `INV-3 — Zero-Token Fail-Open CodeGraph Boundary`, `INV-5 — AD-17 Quality Gates and File Size Cap`.
- GitNexus shall never be registered or invoked as a direct LLM MCP tool inside BMAD execution/review prompts.
- Every client call shall fail open without raising uncaught exceptions or blocking `scout_pack.py`, `preflight_story_scope.py`, or `stage_diff.py`.
- `gitnexus_client.py` and all modified modules shall stay `<= 400` lines and keep `L1a` unit tests socket-hermetic.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-12 | Given an offline, unindexed, or stalled (`> 500ms`) GitNexus backend plus dirty files from `git status`, when `gitnexus_client.py` is queried, then it returns within `500ms` using local AST plus dirty-file edges | Fail-open response in `<= 500ms` with dirty-file callers/callees included | `L1a` unit test in `tests/unit/tooling/test_gitnexus_client.py` |
| REQ-13 | Given seed files in `scout_pack.py`, when `scout_pack.py` builds the Phase 0 pack, then `## 1b. Transitive Blast Radius (1-hop)` lists source callers/callees and flags Tier-1 neighbors | Section `## 1b. Transitive Blast Radius (1-hop)` present in Markdown output | `L1a` unit test in `test_scout_pack.py` |
| REQ-14 | Given seed files in `agent_check.py phase0` (`finops_helpers.py`), when `phase0` runs, then it generates GitNexus-backed transitive impact JSON and passes `--impact-json` to `preflight_story_scope.py` | End-to-end `phase0` -> `--impact-json` -> `preflight` scope validation passes | `L1a` unit test in `test_preflight_and_governance_lint.py` & `test_finops_phase0_and_fmt_check.py` |
| REQ-15 | Given modified `.py`/`.ts`/`.tsx` files, when `stage_filtered_diff()` emits `diff-<short_sha>-signatures.md`, then 1-hop caller/callee interface signatures are appended in both online and AST-fallback modes | `diff-<short_sha>-signatures.md` includes 1-hop interface signatures | `L1a` unit test in `test_stage_diff_and_bmad_overrides.py` |

Verify: AD-17 impacted layers: `tooling` (`L1a` units) only (`api`/`core`/`connectors`/`web`: N/A). Run `.venv/bin/pytest tests/unit/tooling/test_gitnexus_client.py tests/unit/tooling/test_scout_pack.py tests/unit/tooling/test_preflight_and_governance_lint.py tests/unit/tooling/test_stage_diff_and_bmad_overrides.py -q` and `.venv/bin/python scripts/agent_check.py static` with `diff-cover >= 80%`.

## References

- epic — `docs/implementation-artifacts/bmad/epic-finops-hardening-wave-3/epic-finops-hardening-wave-3.md`, `REQ-12..REQ-15`
- scout — `scripts/scout_pack.py` & `scripts/agent_check_lib/scout_story.py`, Phase 0 scouting & AST slicing
- preflight — `scripts/preflight_story_scope.py`, `load_impact_json`
- phase0 — `scripts/agent_check_lib/finops_helpers.py`, `phase0` preflight orchestration
- stage-diff — `scripts/agent_check_lib/stage_diff.py`, `stage_filtered_diff`

## Notes

- Depends on Story 1 (`after = [1]`) because `REQ-15` enriches the `diff-<short_sha>-signatures.md` artifact introduced by `FIN-05`.
- High-risk extra check (beyond table criteria): test `gitnexus_client.py` against a local mock TCP/Unix server that accepts connections and sleeps for `2.0s` (never replying) to prove elapsed wall-time remains strictly `< 0.6s` (`500ms` timeout enforced) with zero socket leaks in `L1a`.
- New files to be created during Story 3 execution (intentionally omitted from `context:` until created): `scripts/agent_check_lib/gitnexus_client.py` and `tests/unit/tooling/test_gitnexus_client.py`.
