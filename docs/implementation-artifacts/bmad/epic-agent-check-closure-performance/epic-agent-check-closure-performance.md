---
type: epic
title: "Agent Check & Close-Story Performance Hardening"
okrs: [OKR-1, OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
sources:
  - scripts/agent_check.py
  - scripts/agent_check_lib/impact.py
  - scripts/agent_check_lib/guardrails_config.py
  - scripts/agent_check_lib/budgets.py
  - scripts/agent_check_lib/receipts.py
  - scripts/agent_check_lib/gate_runner.py
  - scripts/agent_check_lib/close_story.py
  - scripts/agent_check_lib/stages.py
  - scripts/tlr_generator_lib/lineage.py
  - scripts/tlr_generator_lib/renderer.py
  - tests/integration/_shared_topology_fixture.py
companions: []
after: []
refined: true
risk: medium
---

# Agent Check & Close-Story Performance Hardening

## Description

An empirical counter-analysis of `agent_check.py close-story` on a representative high-risk story (`story-dramatiq-plumbing-truthful-sync-state-and-concurrency-guard`) measured `full-pg18` taking `425.09s` (56.1% of Stage 3's `757.88s` runtime) by selecting `101/113` PG18 integration test files, alongside `95.04s` for uncached `budget`, `43.5s` of duplicated `pre-merge-fast` vs `pre-merge` gate checks, and `and not base_rev` disabling granular Stage 3 receipts whenever `--base-rev` is passed. Root-cause tracing revealed that `_collect_router_paths()` emits the generic `"/api/v1"` prefix from 11 public routers (matching `91/113` integration files) and truncates `{param}` routes to overly broad prefixes like `"/api/v1/workspaces"` (`40/113` files instead of `11/113` for `"/datasources"`), while unexcluded DI hubs (`orcia_api.dependencies._core_providers`, `orcia_core.gates`) and blanket `lifespan_touched` fan-out pull in nearly the entire PG18 suite. This epic eliminates false-positive PG18 fan-out, caches `budget` receipts, reuses digest-verified `pre-merge-fast` gate verdicts, unlocks `(code_digest, base_rev)` granular Stage 3 receipts, and scales PG18 xdist workers safely without weakening fail-closed invariants or coverage recall.

## Outcome

Story verification and `close-story` execute dramatically faster on both clean and retry runs by scoping PG18 test selection to actual impacted endpoints and lifespan smoke coverage, eliminating redundant static and budget re-runs via digest-verified receipts, and scaling isolated PG18 containers up to 6-8 workers while preserving 100% of core-to-router recall, combined PG18 coverage, and full 15-check TLR verdicts.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Impact Selection Precision & PG18 Blast Radius | Generic `"/api/v1"` matches 91/113 PG18 tests; `{param}` routes match broad prefixes (`40` vs `11`); DI hubs missing from `DEFAULT_BARREL_HUB_MODULES` | Generic root prefixes excluded from standalone `router_literals`; static sub-resource segments extracted; verified DI hubs added | Single-router `/api/v1` edits (e.g., `health.py`, `workspace_datasources.py`) cut PG18 fan-out by >=60% | 100% pass on all 12 recall cases in `test_stage3_coverage_and_impact_recall.py` + fan-out ceiling tests | Unit impact & recall suite (`L1a`) | `1` |
| OKR-2 | Closure Step Deduplication & Budget Receipts | `budget` (`95.04s`) uncached; Step 6 `pre-merge` duplicates all 13 `pre-merge-fast` checks (`43.5s`) | `"budget"` receipt keyed on `code_digest` honors `--no-skip`; Step 3 stamps `worktree_digest` | Step 6 `--reuse-fast-verdict` runs only `coverage-gate` + `diff-cover` (`~1s`) when digest matches | Full 15-check `profile="pre-merge"` `gate_verdict.json` preserved with zero `N/A (not run)` TLR entries | Unit receipt, gate runner & `close-story` tests (`L1a`) | `2` |
| OKR-3 | Base-Rev Granular Receipts & Bounded PG18 Parallelism | `and not base_rev` disables granular Stage 3 receipts; `-n 4` hard-coded; `lifespan_touched` selects all 92 `orcia_api.main` PG18 tests | Granular `full-pg18` & `full-diff-cover` receipts bind `(code_digest, base_rev)` + `coverage_xml_sha256` | Adaptive PG18 `-n` (`ORCIA_PG18_WORKERS`, default `4` for `<24`, `6` for `>=24`, cap `<=8`) | Curated PG18 lifespan smoke subset replaces blanket 92-file fan-out without startup coverage loss | Unit stages, edge-case & guardrails tests (`L1a`) | `3` |

## Invariants

- **INV-1 — Zero Core/Tier-1 Recall Regression:** `select_impacted_targets()` shall never restrict `router_literals` to `/routers/`-only callers; core SQL, orchestration, and Tier-1 modules must retain transitive `router_prefix` recall to HTTP PG18 integration tests.
- **INV-2 — Mandatory Combined PG18 Coverage:** Stage 3 (`full`) shall never disable `coverage_parallel=True` on `full-pg18`; SQL and router paths executed only in PG18 tests must always feed `coverage combine`, `diff-cover >= 80%`, and Tier-1 branch floors.
- **INV-3 — Fail-Closed Receipts & Full 15-Check TLR Verdict Parity:** Every receipt and verdict reuse path (`budget`, `pre-merge-fast` -> `pre-merge`, `full-unit` + `full-pg18` + `full-diff-cover`) shall validate cryptographic digests (`code_digest` or `worktree_digest`), `base_rev`, `skip_docs_site`, and `coverage_xml_sha256`, failing closed to full re-execution on any mismatch or `--no-skip`, and emitting all 15 checks in `gate_verdict.json`.
- **INV-4 — Container Isolation & `<= 8` PG18 Worker Bound:** PG18 xdist parallelism shall remain strictly clamped to `1 <= n <= 8` (`resolve_worker_identity()` `worker_idx % 8` and 0-swap RAM ceiling), preserving per-worker PG18/Redis/SeaweedFS isolation.
- **INV-5 — AD-17 Quality Gates & File Size Cap:** Every story shall keep modified modules `<= 400` lines, maintain English-only prose, and pass `ruff`, `mypy`, `lint-imports`, `diff-cover >= 80%`, and `tests/unit/tooling/` regression suites.

## Requirements

- **REQ-01 (OKR-1) — Specific Router Literal & Sub-Resource Extraction:** `_collect_router_paths()` shall exclude generic root prefixes (`{"/", "/api", "/api/v1", "/api/v2"}`) from standalone `router_literals`, emit joined `prefix + static_route_prefix` literals, and extract static sub-resource segments following `{param}` placeholders (e.g., `"/datasources"` under `"/api/v1/workspaces"`).
- **REQ-02 (OKR-1) — Composition & DI Hub Filtering:** `DEFAULT_BARREL_HUB_MODULES` in `scripts/agent_check_lib/guardrails_config.py` shall include verified DI composition hubs (`orcia_api.dependencies._core_providers` and `orcia_core.gates`) so leaf core/gate edits do not fan out through shared provider aggregators into unrelated routers.
- **REQ-03 (OKR-1) — Recall Preservation & Fan-Out Ceiling Guard:** `select_impacted_targets()` shall pass 100% of existing recall cases in `test_stage3_coverage_and_impact_recall.py` while keeping single `/api/v1` router edits bounded to domain-matching tests.
- **REQ-04 (OKR-2) — Code-Digest-Keyed `budget` Receipt:** `"budget"` shall be added to `SKIPPABLE_STAGES` and keyed on `compute_code_digest(repo_root, env_info)` (respecting `--no-skip`) so unchanged-code retries and doc-only edits skip the `95s` raw suite budget re-run safely.
- **REQ-05 (OKR-2) — Digest-Verified `pre-merge-fast` Verdict Reuse:** Step 3 (`pre-merge-fast`) shall record `worktree_digest`, `base_rev`, and `skip_docs_site` metadata alongside its 13 `GateCheckResult`s, and Step 6 (`pre-merge --reuse-fast-verdict`) shall execute only `coverage-gate` and `diff-cover` when the exact `worktree_digest`, `base_rev`, and `skip_docs_site` match, merging all 15 checks into `.agent_check/gate_verdict.json`.
- **REQ-06 (OKR-2) — Fail-Closed Verdict Fallback & TLR Parity:** Whenever `worktree_digest`, `base_rev`, or `skip_docs_site` differs, prior fast verdict data is missing/corrupt, or `--no-skip` is passed, Step 6 shall execute all 15 `pre-merge` checks and produce zero `N/A (not run)` metrics in `generate_story_tlr.py`.
- **REQ-07 (OKR-3) — Base-Rev-Bound Granular Stage 3 Receipts:** `run_stage_full()` shall replace `and not base_rev` with `(code_digest, base_rev)` receipt binding on `full-pg18` and `full-diff-cover` plus on-disk `coverage_xml_sha256` verification before skipping the coupled `full-unit` + `full-pg18` + `full-diff-cover` coverage bundle, while keeping `evals-security-contract` and `coverage_parallel=True` intact.
- **REQ-08 (OKR-3) — Adaptive Bounded PG18 xdist Parallelism:** `run_stage_full()` shall scale PG18 `-n` adaptively (`4` for `< 24` files, `6` for `>= 24` files, overridable via `ORCIA_PG18_WORKERS` and hard-clamped to `1 <= n <= 8`).
- **REQ-09 (OKR-3) — Curated PG18 Lifespan Smoke Subset:** When `lifespan` files are touched, `select_impacted_targets()` shall select a curated PG18 startup/lifespan smoke subset alongside direct/domain tests instead of unleashing all 92 `orcia_api.main` integration files, while preserving full `tests/unit` + `ESC` coverage in Stage 3.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Impact Router Prefix Precision and Composition Hub Hygiene | `REQ-01, REQ-02, REQ-03` | `INV-1, INV-5` | `OKR-1` |
| **S2** | Budget Receipts and Digest-Verified Pre-Merge Verdict Reuse | `REQ-04, REQ-05, REQ-06` | `INV-3, INV-5` | `OKR-2` |
| **S3** | Base-Rev Granular Stage 3 Receipts and Bounded PG18 Workers | `REQ-07, REQ-08, REQ-09` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-3` |

## Done when

- Single `/api/v1` router and DI-leaf edits cut false-positive PG18 test selection sharply while all 12 recall invariants in `test_stage3_coverage_and_impact_recall.py` pass (`OKR-1`, `INV-1`).
- `budget` receipts skip unchanged-code retries (`~95s` saved) and `pre-merge --reuse-fast-verdict` skips the 13 duplicated static/contract checks (`~43.5s` saved) while emitting a complete 15-check `gate_verdict.json` (`OKR-2`, `INV-3`).
- `run_stage_full()` reuses granular `(code_digest, base_rev, coverage_xml_sha256)` receipts on `--base-rev` retries, scales PG18 workers adaptively (`<= 8`), and narrows `lifespan_touched` PG18 fan-out to a curated startup smoke suite (`OKR-3`, `INV-1`..`INV-5`).

## Boundaries

- Non-goal: Never restrict `router_literals` collection to `current` inside `/routers/` (breaks core/Tier-1 SQL-to-HTTP PG18 recall).
- Non-goal: Never disable `coverage_parallel=True` on `full-pg18` (breaks `diff-cover >= 80%` and Tier-1 branch coverage for PG18-only SQL paths).
- Non-goal: Never merge `budget` (`--no-cov`) into `full` (coverage instrumentation increases wall-time by 2.2x-3.1x and breaks raw SLA thresholds).
- Non-goal: Never allow PG18 xdist workers `> 8` or `-n auto` (`worker_idx % 8` wrap and 0-swap RAM limits).

## References

- spine — `docs/architecture/ARCHITECTURE-SPINE.md`, AD-17 Quality Gates & Fail-Closed Closure
- tooling — `scripts/agent_check_lib/impact.py`, `select_impacted_targets` and `_collect_router_paths`
- closure — `scripts/agent_check_lib/close_story.py`, 11-step fail-closed story closure
- stages — `scripts/agent_check_lib/stages.py`, Stage 3 (`full`) execution and receipt gating
- topology — `tests/integration/_shared_topology_fixture.py`, `resolve_worker_identity` (`% 8`)

## Notes

- Decision (2026-12-13): Reject Hypothesis 2's `/routers/`-only `router_literals` filter and Hypothesis 4's PG18 coverage disablement based on empirical counter-analysis; replace them with prefix/sub-resource precision, DI hub curation, curated lifespan smoke selection, `budget` + fast-verdict reuse, and `(code_digest, base_rev)` Stage 3 receipts.
