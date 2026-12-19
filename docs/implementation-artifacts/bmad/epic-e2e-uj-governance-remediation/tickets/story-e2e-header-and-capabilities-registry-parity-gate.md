---
id: 1
type: story
title: "E2E Header and Capabilities Registry Parity Gate"
parent: "epic-e2e-uj-governance-remediation"
covers: [REQ-01, REQ-02, REQ-03]
okrs: [OKR-1]
invariants: [INV-2, INV-4]
context:
  - infra/scripts/uj_e2e_coverage.py
  - tests/unit/test_uj_e2e_coverage_gate.py
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
  - apps/web/e2e/00-stack-smoke.spec.ts
  - apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts
  - apps/web/e2e/12-epic16-reflexive-trace-and-line-inspector.spec.ts
  - apps/web/e2e/15-organization-iam-secops-inbox-and-observer.spec.ts
  - apps/web/e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts
  - apps/web/e2e/22-assistant-tool-loop-approval-and-reattach.spec.ts
  - apps/web/e2e/29-epic-29-canonical-headers-bilingual.spec.ts
  - apps/web/e2e/30-epic-30-ux-hardening-and-lifecycle.spec.ts
  - apps/web/e2e/31-epic-31-declarative-apm-packs-roundtrip.spec.ts
after: []
refined: true
hitl: false
risk: medium
---

# E2E Header and Capabilities Registry Parity Gate

## Description

Hardens `infra/scripts/uj_e2e_coverage.py` by removing the dead `_ = parse_e2e_spec_headers(e2e_dir)` discard and enforcing bidirectional parity between `apps/web/e2e/*.spec.ts` `@uj`/`@cap` headers and `docs/product/capabilities.yaml`. Adds the missing `@uj` header to spec `22`, realigns all 9 drifted E2E spec headers (`00`, `11`, `12-epic16`, `15`, `21`, `22`, `29`, `30`, `31`), and expands unit tests in `tests/unit/test_uj_e2e_coverage_gate.py`.

## Requirements

- **REQ-01 (OKR-1) — Bidirectional Header Parity Gate:** WHEN `check_uj_e2e_coverage()` runs, it shall validate `@uj` and `@cap` headers on `apps/web/e2e/*.spec.ts` and fail on missing tags, unknown UJs/CAPs, or header↔`capabilities.yaml` mismatches (tolerating foundation capabilities with `uj: []`).
- **REQ-02 (OKR-1) — Align 9 Drifted E2E Spec Headers:** All 9 drifted E2E specs (`00`, `11`, `12-epic16`, `15`, `21`, `22`, `29`, `30`, `31`), including adding `@uj UJ-1, UJ-17` to spec `22`, shall match `capabilities.yaml` with `0` discrepancies.
- **REQ-03 (OKR-1) — Parity Gate Unit Tests:** `tests/unit/test_uj_e2e_coverage_gate.py` shall cover missing `@uj`, missing `@cap`, header-only `@cap`, yaml-only `tests:`, unknown `@uj` in header, and foundation-capability tolerance.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-4` (File Size, DAG & No-Padding Discipline).
- Must not change: Existing test assertions inside the 9 E2E spec files (metadata header edits only), or foundation capability exemptions (`CAP-006`, `CAP-100`, `CAP-202`).
- Keep `infra/scripts/uj_e2e_coverage.py` and `tests/unit/test_uj_e2e_coverage_gate.py` `<= 400` lines each.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01a | Spec missing `@uj` or `@cap` header | `check_uj_e2e_coverage()` returns a blocking error naming the spec file | Unit test in `test_uj_e2e_coverage_gate.py` |
| REQ-01b | `@cap` only in header or spec only in `capabilities.yaml` `tests:` | `check_uj_e2e_coverage()` returns a blocking mismatch error | Unit test in `test_uj_e2e_coverage_gate.py` |
| REQ-01c | Foundation capability with `uj: []` referenced by a spec header | Gate accepts it without requiring a UJ from that foundation cap | Unit test in `test_uj_e2e_coverage_gate.py` |
| REQ-02 | Run parity check against all 29 repository specs (`00`..`31`, `shell`) | `0` errors and `0` header↔YAML mismatches (spec `22` declares `@uj UJ-1, UJ-17`) | `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py -q` |
| REQ-03 | Regenerate index and sync showcase site | `capabilities-index.md` updated cleanly; `pnpm site:sync` & `pnpm site:check` exit `0` | CLI gate + `agent_check.py gate --profile pre-merge` |

Verify: Running `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_uj_prd_experience_consistency.py -q`, `pnpm site:check`, and `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` passes with zero header↔YAML drift across all 29 E2E specs.

## References

- parent — `docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/epic-e2e-uj-governance-remediation.md`
- gate — `infra/scripts/uj_e2e_coverage.py`, `parse_e2e_spec_headers` & `check_uj_e2e_coverage`
- tests — `tests/unit/test_uj_e2e_coverage_gate.py`
- registry — `docs/product/capabilities.yaml` & `docs/product/capabilities-index.md`

## Notes

- Reconcile each of the 9 drifted specs honestly against what the spec actually asserts:
  - `00-stack-smoke.spec.ts`: header `CAP-004` vs YAML
  - `11-screens-smoke-without-server-errors.spec.ts`: header `CAP-002` vs YAML `CAP-060`
  - `12-epic16-reflexive-trace-and-line-inspector.spec.ts`: YAML `CAP-140`
  - `15-organization-iam-secops-inbox-and-observer.spec.ts`: header `CAP-040`, `CAP-050`, `CAP-065`, `CAP-067`
  - `21-assistant-citations-v5-audit-help-showcase.spec.ts`: YAML `CAP-260`
  - `22-assistant-tool-loop-approval-and-reattach.spec.ts`: missing `@uj`; header `CAP-075` vs YAML `CAP-022`, `CAP-070`
  - `29-epic-29-canonical-headers-bilingual.spec.ts`: header `CAP-001` vs YAML `CAP-060`, `CAP-064`, `CAP-090`, `CAP-203`
  - `30-epic-30-ux-hardening-and-lifecycle.spec.ts`: YAML `CAP-022`, `CAP-071`, `CAP-072`, `CAP-091`, `CAP-100`
  - `31-epic-31-declarative-apm-packs-roundtrip.spec.ts`: YAML `CAP-090`, `CAP-091`, `CAP-100`, `CAP-200`, `CAP-260`
