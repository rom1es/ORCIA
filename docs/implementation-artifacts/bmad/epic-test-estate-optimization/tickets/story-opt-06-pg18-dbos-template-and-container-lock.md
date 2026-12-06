---
id: 1
type: story
title: "OPT-06: Pre-template DBOS database, split Redis/S3 fixtures, and scope per-container PG18 lock"
parent: epic-test-estate-optimization
covers: [REQ-01, REQ-02, REQ-03]
okrs: [OKR-1]
invariants: [INV-2, INV-5]
context:
  - tests/integration/_shared_topology_fixture.py
  - tests/integration/conftest.py
  - .github/workflows/ci.yml
  - docs/testing-strategy.md
after: []
refined: true
hitl: false
risk: high
---

# OPT-06: Pre-template DBOS database, split Redis/S3 fixtures, and scope per-container PG18 lock

## Description

Eliminate repeated DBOS DDL migrations, unused Redis/SeaweedFS container boots for PG18-only tests, and global `flock` contention across workers so CI `python-integration-pg18` scales safely from `-n 2` to `-n 4 --dist loadfile`.

## Requirements

- **REQ-01 — Pre-Templated DBOS Database:** WHEN `open_shared_integration_topology()` initializes a worker PG18 container, the fixture shall pre-migrate `orcia_dbos_template` once and clone `orcia_dbos_<worker>` per test.
- **REQ-02 — Split Infra Fixtures & Per-Container Lock:** WHEN tests request PG18 without Redis or SeaweedFS, `tests/integration/conftest.py` shall skip unused containers and scope clone locks.
- **REQ-03 (OKR-1) — CI PG18 `-n 4` Unlock:** WHEN `.github/workflows/ci.yml` executes `python-integration-pg18`, the job shall run `tests/integration` at `-n 4 --dist loadfile` within `10` minutes.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Safe Integration Coverage — never `pytest --cov` with `testcontainers`), `INV-5` (Real PG18 Catalog Verification).
- Must not change: Existing test database isolation semantics (`DROP DATABASE ... WITH (FORCE)` + `CREATE DATABASE ... TEMPLATE` cleanly resets worker state between integration tests).

## Target Files & CI Changes

- **Target Files (`Step 2 Audit`):**
  - `tests/integration/_shared_topology_fixture.py` (`L132–215`: pre-migrate `orcia_dbos_template` once per PG18 session; clone `orcia_dbos_<worker>` via `TEMPLATE`; replace global `/tmp/orcia_pg18_template_clone.lock` default with per-container lock path such as `sock_dir / "template_clone.lock"`).
  - `tests/integration/conftest.py` (split optional Redis and SeaweedFS fixtures or lazy-start helpers so PG18-only integration files avoid booting unused containers).
  - `tests/unit/tooling/` (unit test verifying per-container lock path scoping and DBOS template clone SQL construction without real sockets).
- **CI Workflow Changes:**
  - `.github/workflows/ci.yml` (`python-integration-pg18`, `L159–160`): raise `-n 2 --dist loadfile` (`6` containers) to `-n 4 --dist loadfile` once `OPT-06` eliminates `46–97s` lock/container contention.

## Scoped AD-17 Verification

| AD-17 Layer | Status | Target / Command | Rationale / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Extend | `tests/unit/tooling/` | Lock-path scoping & DBOS template helper unit checks |
| **L1b — TS / Vitest** | N/A | — | N/A: Python integration fixture & CI change only |
| **L2 — PG18 / Redis / S3** | Extend | `tests/integration -n 4 --dist loadfile --no-cov -m "not perf"` | Full PG18 parallel stress + branch coverage via `coverage run --parallel-mode` |
| **L3 — Contract & Conformance** | N/A | — | N/A: no OpenAPI or connector port change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no prompt or eval change |
| **Security / Red-Team** | N/A | — | N/A: no auth/RBAC/SSRF boundary change |
| **L5 — Playwright E2E** | N/A | — | N/A: Playwright uses `infra/scripts/e2e/e2e_stack.py`, not `_shared_topology_fixture.py` |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| :--- | :--- | :--- | :--- |
| REQ-01 | `open_shared_integration_topology()` + `clone_worker_database_from_template()` | `orcia_dbos_template` created once; per-test DBOS clone completes without re-running 40+ DBOS migrations | `.venv/bin/pytest tests/integration/api/test_story_26_8_continue_in_process_dbos_postgres18.py --no-cov -q` |
| REQ-02 | Concurrent workers with distinct `sock_dir` + PG18-only integration file | Per-container lock paths differ per `sock_dir`; `0` `ObjectInUseError`; PG18-only test skips Redis/SeaweedFS boot | Unit test + `.venv/bin/pytest tests/integration -n auto --dist loadfile --no-cov -m "not perf" -q` |
| REQ-03 (OKR-1) | CI command at `-n 4 --dist loadfile` with `cov_hook` + `--no-cov` | All `135+` integration cases pass (`rc=0`) in `<= 10m` (`600s`) | `.venv/bin/coverage run --parallel-mode --branch -m pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` |

Verify: Run `coverage run --parallel-mode --branch -m pytest tests/integration -n 4 --dist loadfile --no-cov -m "not perf" -q` and confirm `0` failures, `<= 10m` wall-time, and clean `coverage combine`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-test-estate-optimization/epic-test-estate-optimization.md`, section Requirements
- strategy — `docs/testing-strategy.md`, sections 4.2 & 8.4 (`PG18 Worker Cap`)
- audit (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step2-optimization-audit.md`, section 2.2 & 3 (`OPT-06`)

## Notes

- Risk `high`: Touches session-scoped PG18/DBOS topology shared across `90+` integration files; requires `plan_checkpoint = true` and full `-n 4` integration verification.
