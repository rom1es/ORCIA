---
id: 5
type: story
title: "OPT-10: Migrate remaining 86 create_app() unit callers to seeded_test_app and enforce lint_tests.py ratchet"
parent: epic-test-estate-optimization
covers: [REQ-13, REQ-14, REQ-15]
okrs: [OKR-5]
invariants: [INV-1, INV-4, INV-6]
context:
  - tests/conftest.py
  - tests/unit/conftest.py
  - tests/unit/fakes/test_app_helpers.py
  - scripts/lint_tests.py
  - scripts/lint_tests_ratchet.json
  - scripts/test_budgets.json
after: []
refined: true
hitl: false
risk: medium
---

# OPT-10: Migrate remaining 86 create_app() unit callers to seeded_test_app and enforce lint_tests.py ratchet

## Description

Promote `seeded_test_app` to root `tests/conftest.py`, migrate the `86` remaining fast-suite files (`108` direct `create_app()` calls) in bounded lots, add a `lint_tests.py` guard blocking new per-test `create_app()` calls, and burn down `slow_unit_test_allowlist`.

## Requirements

- **REQ-13 — Shared Root `seeded_test_app` Promotion:** WHEN fast-suite tests require an ASGI test application, `tests/conftest.py` shall expose session-scoped `seeded_test_app` to eliminate direct `create_app()` calls.
- **REQ-14 — Per-Test `create_app()` Lint Ratchet:** IF a unit test adds a new direct `create_app()` call outside allowlisted fixtures, THEN `scripts/lint_tests.py` shall reject the violation.
- **REQ-15 (OKR-5) — Slow Unit Allowlist Burn-Down:** WHEN `tests/unit/` migration completes across lots, `slow_unit_test_allowlist` shall hold at most `20` entries with `agent_check.py budget` passing.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Hermetic L1a Boundary), `INV-4` (Strict Test Hygiene), `INV-6` (Atomic Worker Lot Cap — `<= 12` files per lot).
- Must not change: `shared_readonly_fastapi_app` and `shared_openapi_schema` (`tests/conftest.py`) stay intact for read-only OpenAPI/route-audit tests (`tests/contract/`, `test_openapi_security.py`); `test_app_helpers.py` snapshot/restore isolation remains hermetic across tests.

## Target Files & CI Changes

- **Target Files (`Step 2 Audit`, execute in bounded `<= 12`-file worker lots):**
  - `tests/conftest.py` (promote `seeded_test_app` fixture from `tests/unit/conftest.py`), `tests/unit/conftest.py`, `tests/unit/fakes/test_app_helpers.py`.
  - Remaining `86` fast-suite files holding `108` direct `create_app()` calls (highest offenders first: `test_zero_fictional_data_and_mocks_in_prod.py` `5×`, `test_story_19_7_rag_reindexing_and_blocking.py` `3×`, `test_story_25_5_assistant_without_embedding_and_datasource_guard.py` `3×`, `test_story_3_5_challenge_and_replay.py` `3×`, `test_story_17_2_org_hierarchy.py` `3×`, plus remaining `81` files).
  - `scripts/lint_tests.py` + `scripts/lint_tests_lib/` (new rule forbidding per-test `create_app()` / `app.openapi()` in `tests/unit/`, backed by ratchet allowlist).
  - `scripts/lint_tests_ratchet.json` & `scripts/test_budgets.json` (`126` `slow_unit_test_allowlist` -> `<= 20`; `108` `create_app()` callers -> `0` non-exempt).
  - `tests/unit/tooling/` (unit test covering the new `lint_tests.py` `create_app()` / slow-ratchet rule).
- **CI Workflow Changes:** None (`ci.yml` already enforces `scripts/lint_tests.py` in `static-and-contracts`).

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Extend | `tests/unit/tooling/` + `.venv/bin/python scripts/agent_check.py budget` + `.venv/bin/pytest tests/unit -q --no-cov` | Verifies new lint rule, `slow_unit_test_allowlist <= 20`, serial L1a `< 180s`, and `budget` `rc=0` |
| **L1b — TS / Vitest** | N/A | — | N/A: Python fast-suite & linter change only |
| **L2 — PG18 / Redis / S3** | N/A | — | N/A: no integration container test modified |
| **L3 — Contract & Conformance** | N/A | — | N/A: `shared_readonly_fastapi_app` unchanged |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no cognitive eval change |
| **Security / Red-Team** | Extend | `tests/security/` (if any security file adopts root `seeded_test_app`) | Only verify touched security files if migrated from `create_app()` |
| **L5 — Playwright E2E** | N/A | — | N/A: no E2E spec modified |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-13 | Inspect `tests/conftest.py` and search `tests/unit/` for direct `create_app()` calls | `seeded_test_app` lives in `tests/conftest.py`; `0` non-exempt direct `create_app()` callers remain in `tests/unit/` | `scripts/agent_search.py` + `pytest tests/unit -q --no-cov` |
| REQ-14 | `.venv/bin/python scripts/lint_tests.py` + new unit fixture injecting `create_app()` in a unit test | `lint_tests.py` exits non-zero on unapproved `create_app()` and passes (`rc=0`) on clean repo | `scripts/lint_tests.py` + `tests/unit/tooling/` test |
| REQ-15 (OKR-5) | `.venv/bin/python scripts/agent_check.py budget` + serial `pytest tests/unit --no-cov -q` | `slow_unit_test_allowlist <= 20`; `budget` exits `0` (`<= 1.0s`/test, `tests/unit <= 120s`); serial L1a `< 180s` | `agent_check.py budget` + serial `pytest` timing |

Verify: Run `scripts/lint_tests.py`, `scripts/agent_check.py budget`, and serial `pytest tests/unit --no-cov -q`, confirming `slow_unit_test_allowlist <= 20`, `budget` green, and serial L1a `< 180s`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-test-estate-optimization/epic-test-estate-optimization.md`, section Requirements
- strategy — `docs/testing-strategy.md`, sections 2 & 4.1 (`No Repeated App Boot`)
- audit (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step2-optimization-audit.md`, sections 2.2 & 3 (`OPT-10`)

## Notes

- Risk `medium`: Multi-lot refactoring across `86` test files (`108` calls); execute strictly in `<= 12`-file lots (`INV-6` / `R-ROUTE-02`), starting with `tests/conftest.py` + `lint_tests.py` ratchet + top repeat callers, then batching remaining files cleanly.
