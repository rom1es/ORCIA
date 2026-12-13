---
id: 3
type: story
title: "Base-Rev Granular Stage 3 Receipts and Bounded PG18 Workers"
parent: "epic-agent-check-closure-performance"
covers: [REQ-07, REQ-08, REQ-09]
okrs: [OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context:
  - scripts/agent_check_lib/stages.py
  - scripts/agent_check_lib/receipts.py
  - scripts/agent_check_lib/impact.py
  - tests/integration/_shared_topology_fixture.py
  - tests/unit/tooling/test_agent_check_stages.py
  - tests/unit/tooling/test_agent_check_stages_and_edge_cases.py
  - tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py
after: [1, 2]
refined: true
hitl: false
risk: medium
---

# Base-Rev Granular Stage 3 Receipts and Bounded PG18 Workers

## Description

Hardens Stage 3 (`full`) receipt reuse and PG18 execution throughput in `scripts/agent_check_lib/stages.py` and `scripts/agent_check_lib/impact.py`. Removes the blanket `and not base_rev` guard that disables granular receipts on `--base-rev` runs by binding `full-pg18` and `full-diff-cover` receipts to `(code_digest, base_rev)` and verifying on-disk `coverage_xml_sha256` before skipping the coupled `full-unit` + `full-pg18` + `full-diff-cover` bundle; scales PG18 xdist workers adaptively up to 8 isolated containers via `ORCIA_PG18_WORKERS`; and replaces blanket 92-file `lifespan_touched` fan-out with a curated PG18 startup smoke subset.

## Requirements

- **REQ-07 (OKR-3) — Base-Rev-Bound Granular Stage 3 Receipts:** Replace `and not base_rev` in `run_stage_full()` (`scripts/agent_check_lib/stages.py`) with `(code_digest, base_rev)` receipt keying for `full-pg18` and `full-diff-cover` plus on-disk `coverage_xml_sha256` verification before skipping the coupled `full-unit` + `full-pg18` + `full-diff-cover` bundle (requiring `coverage_parallel=True` whenever `full-pg18` runs to populate `coverage.xml` and keeping `evals-security-contract` unskipped).
- **REQ-08 (OKR-3) — Adaptive Bounded PG18 xdist Parallelism:** Compute PG18 worker count in `run_stage_full()` via `ORCIA_PG18_WORKERS` (default `4` when `len(impacted_pg18) < 24`, `6` when `len(impacted_pg18) >= 24`, hard-clamped to `1 <= n <= 8`).
- **REQ-09 (OKR-3) — Curated PG18 Lifespan Smoke Subset:** Replace the `allow_main_hub` blanket bypass in `select_impacted_targets()` (`scripts/agent_check_lib/impact.py`) that pulls all 92 `orcia_api.main` integration files on any `lifespan` edit with a curated PG18 lifespan/startup smoke subset plus direct reverse-importers of the edited lifespan module, while preserving full `tests/unit` + `ESC` coverage in Stage 3.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Zero Core/Tier-1 Recall Regression), `INV-2` (Mandatory Combined PG18 Coverage), `INV-3` (Fail-Closed Receipts), `INV-4` (Container Isolation & `<= 8` Worker Bound), `INV-5` (`<= 400 L` files).
- Forbidden shortcut: Never disable `coverage_parallel=True` on `full-pg18`, never skip `full-unit` while re-running `full-pg18` to rebuild `coverage.xml` (because `cleanup_coverage_artifacts()` clears `.coverage.*`), and never permit PG18 workers `> 8` (`resolve_worker_identity()` wraps `% 8`).
- Respect `stages.py` (`366 L`) and `receipts.py` (`389 L`) 400-line limits — extract any new receipt payload helpers cleanly if needed.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-07 | Given `full-unit`, `full-pg18`, and `full-diff-cover` passed for `(code_digest, base_rev_A)` with valid `coverage.xml`, when `run_stage_full(base_rev=base_rev_A)` retries vs `base_rev=base_rev_B` or tampered `coverage.xml`, then `base_rev_A` skips coupled bundle and `base_rev_B`/tampered reruns | Coupled skip on exact `(code_digest, base_rev, coverage_xml_sha256)`; fail-closed rerun on any mismatch | `L1a` unit tests in `test_agent_check_stages.py` & `test_guardrails_ssot_and_p2_hardening.py` |
| REQ-08 | Given `len(impacted_pg18)` = 10 vs 40 and `ORCIA_PG18_WORKERS` in `{None, "0", "6", "16"}`, when `run_stage_full()` builds `pg18_extra`, then workers resolve to `4`, `6`, `1`, `6`, and `8` | Worker count strictly clamped `1 <= n <= 8` | `L1a` unit test in `test_agent_check_stages_and_edge_cases.py` |
| REQ-09 | Given `apps/api/src/orcia_api/dependencies/_lifespan_infra.py` is touched, when `select_impacted_targets()` runs, then curated PG18 lifespan smoke tests + direct importers are selected without pulling all 92 `orcia_api.main` files | `test_shared_test_infra.py` + curated PG18 lifespan smoke tests selected; `< 20` PG18 files instead of `92` | `L1a` unit tests in `test_stage3_coverage_and_impact_recall.py` |

Verify: All `tests/unit/tooling/` tests pass, `agent_check.py full` preserves combined unit + ESC + PG18 coverage XML and Tier-1 branch coverage (`>= 80%`), and all modified files remain `<= 400` lines.

## References

- epic — `docs/implementation-artifacts/bmad/epic-agent-check-closure-performance/epic-agent-check-closure-performance.md`, Requirements `REQ-07..REQ-09`
- stages — `scripts/agent_check_lib/stages.py`, `run_stage_full`
- receipts — `scripts/agent_check_lib/receipts.py`, `has_matching_receipt` & `write_full_receipt`
- topology — `tests/integration/_shared_topology_fixture.py`, `resolve_worker_identity` (`% 8`)

## Notes

- Keep `full-unit` and `full-pg18` coupled whenever `has_py_changes` is true so `coverage combine` never produces a partial `coverage.xml` missing either unit or PG18 SQL branches.
