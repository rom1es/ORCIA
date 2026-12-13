---
title: 'Base-Rev Granular Stage 3 Receipts and Bounded PG18 Workers'
type: feature
ticket: '3'
created: '2026-12-13'
status: built
baseline_revision: '333628c71fba067859857c96648dbd1459a68a59'  # pragma: allowlist secret
plan_conv_id: '1bee06d8-3b8f-4e9f-a5b0-313cc13d11f7'
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
covers: [REQ-07, REQ-08, REQ-09]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context:
  - scripts/agent_check_lib/receipts.py
  - scripts/agent_check_lib/stage_full_helpers.py
  - scripts/agent_check_lib/stages.py
  - scripts/agent_check_lib/impact.py
  - tests/unit/tooling/test_agent_check_stages.py
  - tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py
  - tests/unit/tooling/test_impact_precision_and_hub_hygiene.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-07, REQ-08, REQ-09, INV-1, INV-2, INV-3, INV-4, INV-5, OKR-3
**Problem:** Stage 3 (`full`) disables granular receipts whenever `--base-rev` is passed (`and not base_rev`), hardcodes `-n 4` PG18 xdist workers regardless of suite size, and `allow_main_hub` in `impact.py` fans out any `lifespan` edit across all 90+ `orcia_api.main` PG18 integration tests.
**Approach:** Bind granular `full-pg18` and `full-diff-cover` receipts to `(code_digest, base_rev)` plus on-disk `coverage_xml_sha256` verification to gate the coupled `full-unit` + `full-pg18` + `full-diff-cover` bundle (`stage_full_helpers.py`, `stages.py`), scale PG18 workers adaptively (`4` for `< 24` files, `6` for `>= 24`, overridable via `ORCIA_PG18_WORKERS`, clamped `1 <= n <= 8`), and replace `allow_main_hub` with a curated `LIFESPAN_PG18_SMOKE_TESTS` subset in `impact.py`.

## Boundaries & Constraints

**Always:** `INV-1` preserve 100% of core/Tier-1 recall; `INV-2` keep `coverage_parallel=True` on `full-pg18` and keep `full-unit` + `full-pg18` coupled; `INV-3` fail closed on any `base_rev` mismatch, missing/tampered `coverage.xml`, legacy receipt missing `base_rev`, or `--no-skip`; `INV-4` clamp PG18 workers strictly to `1 <= n <= 8`; `INV-5` keep every modified/created file `<= 400` lines.
**Never:** Disable `coverage_parallel=True` on `full-pg18`; skip `full-unit` while re-running `full-pg18`; emit `-n auto` or `> 8` PG18 workers.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**

- [x] `scripts/agent_check_lib/receipts.py` -- Expose `non_empty_sha256` (keeping `_non_empty_sha256` alias)
- [x] `scripts/agent_check_lib/stage_full_helpers.py` -- Implement `resolve_pg18_workers`, `build_pg18_pytest_args`, `write_granular_receipt`, `has_matching_granular_receipt`, and `can_skip_stage_full_coverage_bundle`
- [x] `scripts/agent_check_lib/stages.py` -- Replace `and not base_rev` with coupled `(code_digest, base_rev, coverage_xml_sha256)` bundle gating and adaptive bounded PG18 workers while preserving `coverage_parallel=True`
- [x] `scripts/agent_check_lib/impact.py` -- Replace `allow_main_hub` bypass with curated `LIFESPAN_PG18_SMOKE_TESTS` selection
- [x] `tests/unit/tooling/test_agent_check_stages.py` -- Add unit tests for `(code_digest, base_rev, coverage_xml_sha256)` coupled bundle skipping/fail-closed behavior and `ORCIA_PG18_WORKERS` clamping (`1 <= n <= 8`)
- [x] `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` -- Update coverage XML tampering test and assert `LIFESPAN_PG18_SMOKE_TESTS` paths exist
- [x] `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` -- Add unit test verifying lifespan edits select `LIFESPAN_PG18_SMOKE_TESTS` and direct importers with `< 20` PG18 files

**Acceptance Criteria:**
- REQ-07/REQ-08/REQ-09 (`OKR-3`, `INV-1..INV-5`): Coupled Stage 3 bundle skips on exact `(code_digest, base_rev, coverage_xml_sha256)` and fails closed on any mismatch or `--no-skip`; PG18 xdist workers scale adaptively (`4` for `< 24`, `6` for `>= 24`) and clamp strictly to `1 <= n <= 8`; lifespan edits select `LIFESPAN_PG18_SMOKE_TESTS` (`< 20` PG18 files) without breaking recall; all modified/created files are `<= 400` lines.

## Review Triage Log
- **Quick (`quick`, flash):** 0 CRITICAL / 0 HIGH / 0 MEDIUM / 1 LOW informational note (`lifespan_touched` matches any path containing `"lifespan"`, now bounded to the 4 curated `LIFESPAN_PG18_SMOKE_TESTS`, no action required). Verified `REQ-07..REQ-09`, `INV-1..INV-5` (`<= 400 L` on all modified/created files) on `.agent_check/tmp/diff-333628c71fba.diff`.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `tests/unit/tooling/test_agent_check_stages.py`, `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py`, `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` | Pure Python tooling (`receipts.py`, `stage_full_helpers.py`, `stages.py`, `impact.py`); hermetic `<= 1.0 s` |
| L1b | N/A | N/A | No frontend UI or TypeScript changes |
| L2 | N/A | N/A | No database, SQL, or integration fixture changes |
| L3 | N/A | N/A | No FastAPI router runtime or OpenAPI schema changes |
| L4 | N/A | N/A | No browser or LLM evaluation changes |
| Security | N/A | N/A | No auth, RBAC, SSRF, or redaction changes |
| L5 | N/A | N/A | No production runtime or performance benchmark target |

**Commands:** `.venv/bin/pytest tests/unit/tooling/test_agent_check_stages.py tests/unit/tooling/test_agent_check_stages_and_edge_cases.py tests/unit/tooling/test_agent_check_receipts_and_bounce.py tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py tests/unit/tooling/test_impact_precision_and_hub_hygiene.py tests/unit/tooling/test_stage3_coverage_and_impact_recall.py --no-cov --durations=10 -q`, `.venv/bin/python scripts/agent_check.py fmt-check ...`, `.venv/bin/python scripts/agent_check.py close-story`
