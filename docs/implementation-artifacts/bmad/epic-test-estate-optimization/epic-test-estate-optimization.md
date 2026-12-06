---
type: epic
title: "Test Estate Optimization — CI Speed, Consolidation & Tier-1 Coverage (OPT-06 to OPT-13)"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5, OKR-6]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-6]
sources:
  - docs/testing-strategy.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
companions:
  - docs/testing-strategy.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
after: []
refined: true
risk: high
---

# Test Estate Optimization — CI Speed, Consolidation & Tier-1 Coverage (OPT-06 to OPT-13)

## Description

Now that P0 fixes (`OPT-01`–`OPT-05`, commit `389cb1e4`) and `docs/testing-strategy.md` alignment (`e987ba4b`) are complete, this epic executes the remaining `OPT-06`–`OPT-13` optimization backlog from the verified Step 2 test estate audit. It delivers two ordered waves: **Wave 1 (Performance & CI Efficiency)** eliminates PG18 container/lock contention, CI build duplication, Vitest jsdom overhead, and Playwright mobile/bootstrap waste; **Wave 2 (Hygiene, Consolidation & Coverage Burn-Down)** eliminates legacy per-test `create_app()` callers, remaining standalone PG18 boots, Story 4 test duplicates with `mutmut` proof, all `16` ratcheted Tier-1 coverage gaps, SQL/UI/`@orcia/api-client` blind spots, and wires the 3-tier CI governance model.

## Outcome

Developers and CI pipelines run a hermetic, non-duplicated test pyramid with sub-10-minute parallel PG18 integration, lean E2E shards, zero ratcheted Tier-1 coverage blind spots, and automated 3-tier governance.

## OKRs

| ID | Measure | Baseline (`e987ba4b`) | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | CI PG18 integration wall-time (`coverage run` + `-n 4`) | `15–17m` (`-n 2`); `30m 16s` serial | `<= 12m` (`-n 4`) | `<= 10m` (`-n 4`) | `<= 8m` (`-n 4`) | CI `python-integration-pg18` job duration & `pytest` timing | `1, 6` |
| OKR-2 | CI PR runner-minutes saved by caching & single SPA build | `0m` (`4×` Vite builds, uncached `uv`/Chromium) | `>= 5m` saved, `1` SPA build | `>= 7m` saved, `1` SPA build | `>= 9m` saved, `1` SPA build | `.github/workflows/{ci,e2e}.yml` PR timing delta | `2, 4` |
| OKR-3 | `@orcia/web` Vitest setup+env CPU & timer determinism | `225.8s` setup+env CPU; `5` raw `setTimeout` | `<= 150s` setup+env, `0` `setTimeout` | `<= 120s` setup+env, `0` `setTimeout` | `<= 100s` setup+env, `0` `setTimeout` | `vitest run --coverage` timing + static `setTimeout` scan | `3` |
| OKR-4 | Playwright PR mobile parity & skip/bootstrap hygiene | `2/3` mobile excluded on PR; `12` `.skip` allowlisted; `19` UI admin boots | `3/3` `@mobile` on PR, `0` `.skip` allowlist | `3/3` `@mobile`, `0` allowlist, `<= 2` UI admin | `3/3` `@mobile`, `0` allowlist, `1` UI admin (`01-day0`) | `playwright test --list` + `lint_tests_ratchet.json` | `4` |
| OKR-5 | L1a speed, container & consolidation hygiene | `108` `create_app()`, `126` slow allowlist, `343s` serial, `7` standalone PG18 | `0` new `create_app()`, `<= 4` standalone PG18, `0` survivors | `<= 20` slow allowlist, `< 180s` serial, `0` survivors | `0` `create_app()` callers, `< 120s` serial, `0` survivors | `agent_check.py budget`, `lint_tests.py`, `run_mutmut_gate.py` | `5, 6, 7` |
| OKR-6 | Tier-1 branch coverage, blind spots & 3-tier CI wiring | `16` Tier-1 `< 80%`; `@orcia/api-client` `55.57%`/`45.8%`; `7` `0%` `@orcia/web` | `0` Tier-1 `< 80%`; `@orcia/api-client >= 75%` stmts; 3-tier CI live | All targets + SQL/Redis blind spots `>= 75%` + `0` `0%` UI behavioral | All targets `>= 80%` + zero ratchets + nightly `mutmut >= 75%` | `coverage_gate --mode enforce`, Vitest `--coverage`, CI + Nightly logs | `8` |

## Invariants

- **INV-1 — Hermetic L1a Boundary:** `tests/conftest.py` shall block outbound sockets and infrastructure ports across `tests/unit/`, `tests/security/`, `tests/contract/`, `tests/conformance/`, and `tests/evals/`.
- **INV-2 — Safe Integration Coverage:** `scripts/agent_check.py` and CI workflows shall collect integration coverage via `coverage run --parallel-mode --branch -m pytest --no-cov`, never `pytest --cov`.
- **INV-3 — Fail-Closed Mutation Proof:** `scripts/run_mutmut_gate.py` shall reject any consolidation producing `suspicious > 0`, `killed + survived == 0`, or new surviving mutants.
- **INV-4 — Strict Test Hygiene:** `scripts/lint_tests.py` shall fail any PR introducing zero-assertion tests, `> 10` mocks, padding files, unapproved `.skip`, or raw sleeps.
- **INV-5 — Real PG18 Catalog Verification:** Integration and Alembic reversibility tests shall assert real PostgreSQL 18 row state or `information_schema`/`pg_indexes` catalog state.
- **INV-6 — Atomic Worker Lot Cap:** Every worker execution lot implementing an optimization story shall touch at most `12` modified files (`R-ROUTE-02`).

## Requirements

### Wave 1 — Performance & CI Efficiency

- **REQ-01 — Pre-Templated DBOS Database (`OPT-06`):** WHEN `open_shared_integration_topology()` initializes a worker PG18 container, the fixture shall pre-migrate `orcia_dbos_template` once and clone `orcia_dbos_<worker>` per test.
- **REQ-02 — Split Infra Fixtures & Per-Container Lock (`OPT-06`):** WHEN tests request PG18 without Redis or SeaweedFS, `tests/integration/conftest.py` shall skip unused containers and scope clone locks.
- **REQ-03 (OKR-1) — CI PG18 `-n 4` Unlock (`OPT-06`):** WHEN `.github/workflows/ci.yml` executes `python-integration-pg18`, the job shall run `tests/integration` at `-n 4 --dist loadfile` within `10` minutes.
- **REQ-04 — CI `uv` and Playwright Browser Caches (`OPT-07`):** WHEN CI jobs run in `.github/workflows/ci.yml` and `.github/workflows/e2e.yml`, `setup-uv` and Playwright Chromium shall restore version-keyed caches.
- **REQ-05 — Single Prebuilt E2E SPA Artifact (`OPT-07`):** WHEN `.github/workflows/e2e.yml` runs 4 E2E shards, a single build job shall compile `apps/web/dist` once for all shards.
- **REQ-06 (OKR-2) — Lean E2E Merge Job (`OPT-07`):** WHEN `e2e-merge-and-check` merges shard JSON reports, the job shall omit `uv sync`, `pnpm install`, and duplicate `pnpm site:check`.
- **REQ-07 — Pure-Node Vitest Audit Project (`OPT-08`):** WHEN `apps/web/vitest.config.ts` executes pure-Node static audit tests, Vitest shall run them in `node` environment without loading `jsdom` or `vitest.setup.ts`.
- **REQ-08 — Deterministic Fake Timers (`OPT-08`):** WHEN `@orcia/web` and `@orcia/api-client` test async delays or SSE backoff, Vitest tests shall use `vi.useFakeTimers()` instead of raw `setTimeout` sleeps.
- **REQ-09 (OKR-3) — Vitest Setup Overhead Reduction (`OPT-08`):** WHEN `pnpm --filter @orcia/web exec vitest run --coverage` finishes, setup plus environment CPU time shall remain at or below `150` seconds.
- **REQ-10 — Explicit Playwright `@mobile` Tags (`OPT-09`):** WHEN Playwright classifies mobile companion journeys, `05-mobile`, `12-finops`, and `13-epic-7` shall carry `@mobile` tags and run on PRs via `grep`.
- **REQ-11 — API Admin Bootstrap & Zero Allowlisted Skips (`OPT-09`):** WHEN non-Day-0 E2E specs provision an admin, specs shall call the API bootstrap helper and empty `e2e_untracked_skip_allowlist`.
- **REQ-12 (OKR-4) — Canonical 90s E2E Timeout Alignment (`OPT-09`):** WHEN `.github/workflows/e2e.yml` runs Playwright shards, the workflow shall honor `playwright.config.ts` `90000ms` timeout without a `--timeout=35000` override.

### Wave 2 — Test Hygiene, Consolidation & Coverage Burn-Down

- **REQ-13 — Shared Root `seeded_test_app` Promotion (`OPT-10`):** WHEN fast-suite tests require an ASGI test application, `tests/conftest.py` shall expose session-scoped `seeded_test_app` to eliminate direct `create_app()` calls.
- **REQ-14 — Per-Test `create_app()` Lint Ratchet (`OPT-10`):** IF a unit test adds a new direct `create_app()` call outside allowlisted fixtures, THEN `scripts/lint_tests.py` shall reject the violation.
- **REQ-15 (OKR-5) — Slow Unit Allowlist Burn-Down (`OPT-10`):** WHEN `tests/unit/` migration completes across lots, `slow_unit_test_allowlist` shall hold at most `20` entries with `agent_check.py budget` passing.
- **REQ-16 — Standalone PG18 Container Burn-Down (`OPT-11`):** WHEN `26_4a` and `test_alembic_migrations_{core,governance}_pg18.py` migrate to `SharedIntegrationTopology`, standalone container files shall total at most `4`.
- **REQ-17 — Zero Integration Deprecation Warnings (`OPT-11`):** WHEN pytest runs `tests/integration/`, container helpers and `infra/migrations/alembic.ini` shall emit zero `wait_for_logs`, `testcontainers.postgres`, or `path_separator` warnings.
- **REQ-18 (OKR-5) — Hardened `26_7` Alembic Catalog Checks (`OPT-11`):** WHEN `test_story_26_7_alembic_upgrade_downgrade_postgres18` runs downgrade and re-upgrade, the test shall verify `information_schema` and `pg_indexes` state on PG18.
- **REQ-19 — Story 4 Consolidation with Zero New Mutants (`OPT-12`):** WHEN consolidating the `5` unit/security clusters and `1` PG18 overlap, `scripts/run_mutmut_gate.py` shall prove zero new surviving mutants.
- **REQ-20 — Directory-Based Pytest Layer Markers (`OPT-12`):** WHEN pytest collects tests under `tests/`, `tests/conftest.py` shall attach `unit`, `security`, `contract`, `eval`, and `integration` markers automatically.
- **REQ-21 (OKR-5) — Capabilities Registry Sync on Retired Files (`OPT-12`):** IF any test file cited by `docs/product/capabilities.yaml` retires during consolidation, THEN `pnpm site:sync && pnpm site:check` shall update and pass.
- **REQ-22 — Tier-1 Ratchet Burn-Down (`OPT-13`):** WHEN behavioral L1a/L2/Security tests cover the `16` ratcheted Tier-1 modules, `coverage_gate --mode enforce` shall enforce `>= 80%` branch coverage with `0` ratchets.
- **REQ-23 — SQL, Web & `@orcia/api-client` Blind-Spot Closure (`OPT-13`):** WHEN closing non-Tier-1 blind spots, `sql_workspace_patch.py`, `redis_event_stream.py`, `6` behavioral `@orcia/web` files, and `@orcia/api-client` shall reach `>= 75%` statement coverage.
- **REQ-24 (OKR-6) — 3-Tier CI Governance Wiring (`OPT-13`):** WHEN CI workflows execute, PR CI shall run `budget` plus SQL invariants while nightly runs `perf` SLAs and Tier-1 `mutmut`.

## Story Coverage Matrix

| Story | Wave & Optimization | Chunky Delivery Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- | --- |
| **S1** | Wave 1 — `OPT-06` | Pre-template DBOS DB, split Redis/S3 fixtures, scope lock per PG18 container, raise CI to `-n 4` | `REQ-01, REQ-02, REQ-03` | `INV-2, INV-5` | `OKR-1` |
| **S2** | Wave 1 — `OPT-07` | Add `uv` & Chromium CI caches, build Vite SPA once across 4 shards, strip `e2e-merge-and-check` | `REQ-04, REQ-05, REQ-06` | `INV-2` | `OKR-2` |
| **S3** | Wave 1 — `OPT-08` | Move pure-Node TS AST audits out of `jsdom` + `vitest.setup.ts`, replace `5` `setTimeout` sleeps | `REQ-07, REQ-08, REQ-09` | `INV-4` | `OKR-3` |
| **S4** | Wave 1 — `OPT-09` | Enforce Playwright `@mobile` tags on PRs, remove `12` `.skip` allowlist guards, API admin bootstrap, `90s` timeout | `REQ-10, REQ-11, REQ-12` | `INV-4` | `OKR-4, OKR-2` |
| **S5** | Wave 2 — `OPT-10` | Promote `seeded_test_app`, migrate `86` `create_app()` unit callers in lots, add `lint_tests.py` ratchet | `REQ-13, REQ-14, REQ-15` | `INV-1, INV-4, INV-6` | `OKR-5` |
| **S6** | Wave 2 — `OPT-11` | Migrate `3` standalone PG18 files, remove `wait_for_logs`/`alembic` warnings, harden `26_7` DDL check | `REQ-16, REQ-17, REQ-18` | `INV-2, INV-5` | `OKR-1, OKR-5` |
| **S7** | Wave 2 — `OPT-12` | Consolidate `5` unit/security + `1` PG18 overlaps with `mutmut` proof, auto-apply layer markers | `REQ-19, REQ-20, REQ-21` | `INV-1, INV-2, INV-3, INV-4, INV-5, INV-6` | `OKR-5` |
| **S8** | Wave 2 — `OPT-13` | Burn down `16` Tier-1 ratchets (`>= 80%`), close SQL/Web/`@orcia/api-client` blind spots, wire 3-tier CI | `REQ-22, REQ-23, REQ-24` | `INV-1, INV-2, INV-3, INV-4, INV-5, INV-6` | `OKR-6` |

## Done when

- **OKR-1 / Wave 1:** `.github/workflows/ci.yml` executes `python-integration-pg18` at `-n 4 --dist loadfile` in `<= 10m` with zero `ObjectInUseError`, and `e2e.yml` builds the SPA once with cached `uv` and Chromium (`OKR-2`).
- **OKR-3 / OKR-4:** `@orcia/web` pure-Node AST audits execute without `jsdom`, `0` raw `setTimeout` sleeps exist in Vitest, all `3` `@mobile` Playwright journeys run on PRs with `0` `e2e_untracked_skip_allowlist` entries, and `90000ms` timeout aligns with `playwright.config.ts`.
- **OKR-5:** Zero non-exempt unit files call `create_app()` directly (`slow_unit_test_allowlist <= 20`, `agent_check.py budget` green), `<= 4` standalone PG18 container files remain, all `6` consolidation clusters pass `scripts/run_mutmut_gate.py` with `0` new survivors, and pytest directory markers auto-apply.
- **OKR-6:** `TIER1_MODULE_RATCHET_FLOORS` is empty (`0` modules `< 80%` branch), `sql_workspace_patch.py`, `redis_event_stream.py`, `6` behavioral `@orcia/web` files, and `@orcia/api-client` meet `>= 75%` statements (`>= 70%` functions on `@orcia/api-client`), and both PR CI (`budget` + SQL invariants) and Nightly CI (`perf` + Tier-1 `mutmut >= 75%`) are active.

## Boundaries

- Non-goal: Re-implementing P0 fixes `OPT-01`–`OPT-05` (already landed in `389cb1e4`) or rewriting `docs/testing-strategy.md` baseline sections already aligned in `e987ba4b`.
- Non-goal: Calling billed external LLM APIs (`$0` `DeterministicCassetteLLM` only) or adding coverage-padding / mock-only tests (`INV-4`).
- Non-goal: Deleting preserved OpenAPI/AST architectural gates, security decision matrices, or clean `< 100ms` unit tests on coverage subsumption alone.

## References

- source — `docs/testing-strategy.md`, Sections 2–8 (post-P0 SSOT, 3-tier governance cadence, `OPT-06`–`OPT-13` anchors)
- source — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, Sections 1–3 (`AD-17` targets, worker lot ceiling, review cadence)
- audit (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step2-optimization-audit.md`, Sections 1–4
- baseline (external) — `/home/romain/.gemini/antigravity/brain/86aedb6c-e294-440b-9331-d2e6be7b73ed/step1-current-test-strategy.md`, Sections 2–4

## Notes

- Decision (2026-12-06): Structured in two explicit waves (`OPT-06`–`OPT-09` Wave 1 Performance & CI; `OPT-10`–`OPT-13` Wave 2 Hygiene, Consolidation & Coverage Burn-Down) per Step 2 audit Section 4.2.
- Decision (2026-12-06): `OPT-07` sequences after `OPT-06` in CI-land coordination, `OPT-09` builds on `OPT-07` (`e2e.yml` updates), `OPT-11` requires `OPT-06` (`SharedIntegrationTopology` lock/fixture split), `OPT-12` requires `OPT-10` and `OPT-11` so `mutmut` proofs run on low-latency unit suites and clean PG18 topology, and `OPT-13` closes the epic after `OPT-07`, `OPT-08`, `OPT-10`, and `OPT-12`.
- Decision (2026-12-06): `OPT-13` explicitly includes `@orcia/api-client` (`55.57%` stmts / `45.8%` functions measured in P0) alongside the `16` ratcheted Tier-1 Python modules, `sql_workspace_patch.py`, `redis_event_stream.py`, and the `7` `0%` `@orcia/web` files, plus the 3-tier CI governance workflows (`budget` + SQL invariants on PR; `perf` SLAs + Tier-1 `mutmut >= 75%` nightly).
- Decision (2026-12-06): Stories touching `> 12` files (`OPT-09`, `OPT-10`, `OPT-12`, `OPT-13`) must execute in bounded sequential worker lots (`<= 12` modified files per lot per `INV-6` / `R-ROUTE-02`).
