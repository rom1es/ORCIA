---
type: epic
title: "AD-17 Test Strategy Evolution — Resilience, Agentic Security, Live Evals & Governance Hardening"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
sources:
  - docs/testing-strategy.md
  - docs/testing-strategy-analysis.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - AGENTS.md
companions:
  - docs/testing-strategy.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md
after: []
refined: true
risk: high
---

# AD-17 Test Strategy Evolution — Resilience, Agentic Security, Live Evals & Governance Hardening

## Description

An independent architectural audit of `AD-17` (`docs/testing-strategy.md`) confirmed ORCIA's anti-padding guardrails (`lint_tests.py`, `SharedIntegrationTopology`, `capabilities.yaml`, and `$0` PR LLM cassettes) while exposing critical verification blind spots across distributed orchestration resilience, runtime agentic authorization, live LLM drift detection, statistical benchmark rigor, Pydantic validator coverage, and governance meta-testing. This epic executes four incremental hardening tracks—**Track 1 (Strategy Precision & Honest Coverage)**, **Track 2 (Distributed Resilience & Agentic Security)**, **Track 3 (Live Model Evals `L4b` & Statistical `@pytest.mark.perf`)**, and **Track 4 (Runner Meta-Testing, Flake Quarantine & Mutant Triage)**—maximizing verified risk reduction without weakening AI anti-bloat guardrails.

## Outcome

Engineering and CI pipelines verify distributed concurrency, agentic tool security, live model drift, statistical performance SLOs, and runner reliability while preserving `$0` PR LLM runs and strict anti-bloat governance.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Strategy precision, validator coverage & floor integrity | `Bijective` wording; `schemas/*` blanket-omitted; `0` absolute per-module floor for ratchets | Track 1 docs synced; `schemas/*` validators measured; `>= 70%` absolute floor active | `AGENTS.md <= 4,096 B`; `0` stale `OPT-12/13` playbook refs; narrow `no_throw_invariant` lint | All Tier-1 & tool-security modules `>= 80%` branch with `0` unmeasured validators | `check_agent_rules.py`, `lint_tests.py`, `coverage_gate.py`, `site:check` | `1, 2` |
| OKR-2 | Distributed resilience & agentic security verification | `0` multi-worker lock/crash-before-ack/degradation tests; fragmented agent security checks | `resilience` marker live; core lock/crash/SSE/auth/redaction matrices green in CI | Full concurrency, out-of-order, transient PG/Redis/LLM timeout & cross-tenant memory matrices | Zero regression on `SharedIntegrationTopology` budget (`<= 12m` CI PG18) | `pytest -m resilience`, `pytest tests/security/`, `ci.yml` timing | `3, 4, 5` |
| OKR-3 | Live model drift (`L4b`) & statistical `@pytest.mark.perf` | `L4` cassette-only (`eval_live` missing); `2` duplicated `20`-sample perf tests (`p95 <= 50 ms`) | `eval_live` split live & budget-capped; `perf` uses warm-up + `>= 100` samples | Nightly `L4b` reports groundedness/injection/version diff; tracked `perf` baseline + IQR/p99 | Zero PR `$0` regression; SQL/HTTP/orchestration SLOs trended nightly | `nightly-quality.yml` `eval_live` & `perf` JSON reports, `ci.yml` `$0` guard | `6, 7` |
| OKR-4 | Runner meta-testing, flake quarantine & mutant triage | Partial runner self-tests; `0` flake registry; Nightly `mutmut` aggregate-only (`>= 75%`) | Sentinel meta-tests, quarantine registry, test-data doc & boundary mutant report live | All `4` receipt-invalidation axes + synthetic mutant test verified; `0` expired quarantines | Tracked pipeline flake rate `< 1%`; per-module Tier-1 survivor trend `0` regressions | `pytest tests/unit/tooling/`, `lint_tests.py`, `nightly-quality.yml` | `8, 9` |

## Invariants

- **INV-1 — Strict Anti-Bloat Guardrails:** `scripts/lint_tests.py` shall reject `> 10` mocks and zero-assertion tests except explicit `@pytest.mark.no_throw_invariant` cases.
- **INV-2 — Shared Container Topology:** `L2` and `resilience` integration suites shall reuse `SharedIntegrationTopology` without splitting into separate container topologies.
- **INV-3 — Lightweight Capability Traceability:** `infra/scripts/capabilities_registry.py` and `pnpm site:check` shall remain the lightweight registry without manual traceability matrices.
- **INV-4 — Existing L1-L5 Directory Taxonomy:** `tests/` shall preserve its existing `L1`–`L5` folders and add capabilities via pytest markers.
- **INV-5 — Zero-Dollar PR LLM Cost:** Pull-request CI workflows shall execute `L4a` (`DeterministicCassetteLLM`) at `$0` billed model cost.

## Requirements

### Track 1 — Strategy Precision, Honest Coverage & Proportional Governance

- **REQ-01 — Complete Traceability & Multi-Boundary Clarification:** WHEN updating `docs/testing-strategy.md`, the spec shall replace *Bijective* with *Complete (N:N)* and allow distinct cross-boundary verification.
- **REQ-02 — F5 State Classification & L5 Triggers:** WHEN classifying UI tests, `docs/testing-strategy.md` and `frontend.md` shall separate `F5` states and expand `L5` risk triggers.
- **REQ-03 — Proportional Consolidation & Receipt Semantics:** WHEN consolidating non-critical tests or skipping `full-pg18`, `docs/testing-strategy.md`, `GOVERNANCE-SSOT.md`, and `rules.toml` shall codify Tech Lead delegation and receipt rules.
- **REQ-04 (OKR-1) — Synced Companion Rules Budget:** WHEN syncing `AGENTS.md`, `TECH-LEAD-REPORT-TEMPLATE.md`, and `docs/agent-playbooks/`, `scripts/check_agent_rules.py` shall verify `AGENTS.md <= 4,096 B` and clean stale `OPT` references.
- **REQ-05 — Measurable Schema Validator Coverage:** WHEN measuring coverage, `pyproject.toml` shall exclude only declarative schema definitions while exposing `@field_validator`, `@model_validator`, and helpers.
- **REQ-06 (OKR-1) — Per-Module Branch Floor & Tier-1 Expansion:** WHEN `scripts/agent_check_lib/tier1_risk.py` evaluates coverage, it shall enforce a `>= 70%` per-module floor and include agent-security and worker-resilience modules.
- **REQ-07 — Normalized No-Throw Invariant Marker:** IF a test carries `@pytest.mark.no_throw_invariant` with an explicit reason, THEN `scripts/lint_tests.py` shall allow justified idempotence or parser invariants.

### Track 2 — Distributed Resilience & Agentic Security

- **REQ-08 — Concurrent Lock & Claim Mutual Exclusion:** WHEN concurrent workers contend on one job or lock, `resilience` tests shall verify `FOR UPDATE SKIP LOCKED` and Redis `SET NX` exclusivity.
- **REQ-09 — Crash-Before-Ack & Event Ordering:** WHEN a worker crashes after side effects or receives duplicate out-of-order events, `resilience` tests shall verify DBOS idempotency without duplication.
- **REQ-10 — SSE Reconnect, Degradation & LLM Timeout:** WHEN SSE drops, PG18 or Redis transiently fails, or LLM calls time out, `resilience` tests shall verify compliant recovery.
- **REQ-11 — Runtime Tool Authorization & Escalation:** WHEN an agent executes governed tools, `tests/security/` shall verify requester-delegation intersection, approval gates, and confused-deputy blocking.
- **REQ-12 — Prompt Injection, Redaction & Tenant Memory:** WHEN tool outputs inject prompts or emit telemetry, `tests/security/` shall verify neutralization, trace/event redaction, and cross-tenant memory isolation.
- **REQ-13 (OKR-2) — Resilience Marker & CI Budget Guard:** WHEN `pytest -m resilience` runs on `SharedIntegrationTopology`, `.github/workflows/ci.yml` shall keep PG18 integration within `12` minutes.

### Track 3 — Live Model Evaluations (`L4b`) & Statistical Performance Testing

- **REQ-14 — Split L4a Cassette vs L4b Live Evals:** WHEN registering eval suites in `pyproject.toml`, `tests/evals/` shall separate `$0` PR `L4a` from Nightly `L4b` (`eval_live`).
- **REQ-15 (OKR-3) — Budget-Capped Live Eval Harness:** WHEN `L4b` runs on Nightly or dispatch, the harness shall enforce a strict spend cap and record model-version diffs.
- **REQ-16 — Live Groundedness & Injection Drift Metrics:** WHEN `L4b` executes against real endpoints, the suite shall measure groundedness, phantom citations, cross-tenant leakage, and injection resistance.
- **REQ-17 — Statistical Warm-Up & Dispersion Benchmarks:** WHEN `@pytest.mark.perf` benchmarks execute, the runner shall run explicit warm-up plus `>= 100` samples and record `p50`, `p95`, `p99`, and dispersion.
- **REQ-18 (OKR-3) — Per-Operation SLOs & Baseline Diff:** WHEN Nightly CI evaluates `@pytest.mark.perf`, it shall enforce per-operation SQL, HTTP, and orchestration SLOs against a tracked baseline.

### Track 4 — Governance Meta-Testing, Flakiness & Test Data

- **REQ-19 — Runner Meta-Test Sentinel Coverage:** WHEN testing `scripts/agent_check.py`, `tests/unit/tooling/` shall verify Tier-1 impact recall, dependency/env receipt invalidation, and missing-XML fail-closed exits.
- **REQ-20 (OKR-4) — Synthetic Mutant Regression Detection:** WHEN verifying `scripts/run_mutmut_gate.py`, tooling tests shall confirm deterministic detection of an injected synthetic surviving mutant.
- **REQ-21 — Zero-Retry Playwright & Quarantine Protocol:** WHEN Nightly detects a flaky test, `scripts/lint_tests.py` shall require time-boxed quarantine metadata with owner, ticket, and expiry.
- **REQ-22 (OKR-4) — Pipeline Reliability Telemetry:** WHEN Nightly CI finishes E2E and quality jobs, CI reporting shall record per-suite pass and flake rates.
- **REQ-23 — Documented Test Data & Golden Hygiene:** WHEN authoring fixtures or golden datasets, `docs/testing-strategy.md` shall specify factory conventions, dataset versioning, and PII/canary hygiene.
- **REQ-24 (OKR-4) — Tier-1 Boundary Mutant Triage:** WHEN Nightly CI runs `scripts/run_mutmut_gate.py`, reporting shall surface surviving mutants per Tier-1 and security boundary module.

## Story Coverage Matrix

| Story | Track & Priority | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- | --- |
| **S1 (`AD17-01`)** | Track 1 (`P0`) | Refine `AD-17` strategy precision, proportional §5.1 consolidation, receipt truth table, and sync `AGENTS.md` / TLR / playbooks | `REQ-01, REQ-02, REQ-03, REQ-04` | `INV-1, INV-3, INV-4, INV-5` | `OKR-1` |
| **S2 (`AD17-02`)** | Track 1 (`P0`) | Expose Pydantic validators in coverage, enforce `>= 70%` absolute floor + expanded Tier-1 modules, and add `@pytest.mark.no_throw_invariant` | `REQ-05, REQ-06, REQ-07` | `INV-1, INV-4` | `OKR-1` |
| **S3 (`AD17-03`)** | Track 2 (`P0`) | Add `resilience` marker and `L2` concurrent worker contention (`SKIP LOCKED` / `SET NX`), crash-before-ack DBOS recovery, and out-of-order events | `REQ-08, REQ-09, REQ-13` | `INV-2, INV-4` | `OKR-2` |
| **S4 (`AD17-04`)** | Track 2 (`P0`) | Extend `L2` `resilience` suite for SSE drop/reconnect, transient PG18/Redis unavailability, and LLM timeout/late-response recovery | `REQ-10, REQ-13` | `INV-2, INV-4, INV-5` | `OKR-2` |
| **S5 (`AD17-05`)** | Track 2 (`P0`) | Build canonical Agent Authorization, Tool Execution, Confused-Deputy, Log/Trace/Async Redaction, and Cross-Tenant Memory security matrix | `REQ-11, REQ-12` | `INV-1, INV-4` | `OKR-2` |
| **S6 (`AD17-06`)** | Track 3 (`P0`) | Split `L4a` (`$0` cassette) / `L4b` (`eval_live`) and wire budget-capped Nightly live model evaluation harness with version tracking | `REQ-14, REQ-15, REQ-16` | `INV-4, INV-5` | `OKR-3` |
| **S7 (`AD17-07`)** | Track 3 (`P1`) | Upgrade `@pytest.mark.perf` to explicit warm-up + `>= 100` samples, dispersion stats, tracked JSON baseline, and per-operation SLOs | `REQ-17, REQ-18` | `INV-2, INV-4` | `OKR-3` |
| **S8 (`AD17-08`)** | Track 4 (`P1`) | Harden `agent_check.py` / `run_mutmut_gate.py` meta-tests for Tier-1 impact recall, full receipt invalidation, fail-closed errors, and mutant catch | `REQ-19, REQ-20` | `INV-1` | `OKR-4` |
| **S9 (`AD17-09`)** | Track 4 (`P1`) | Formalize zero-retry Playwright flake quarantine lint + telemetry, Test Data Strategy docs, and Nightly per-module Tier-1 mutant triage | `REQ-21, REQ-22, REQ-23, REQ-24` | `INV-1, INV-3, INV-4` | `OKR-4` |

## Dependency Graph & Recommended Execution Sequence

```mermaid
flowchart LR
    S1["S1 (AD17-01): Track 1 Docs & Governance Sync [P0]"]
    S2["S2 (AD17-02): Track 1 Coverage Floors & Lint Marker [P0]"]
    S3["S3 (AD17-03): Track 2 L2 Concurrency & Crash Recovery [P0]"]
    S4["S4 (AD17-04): Track 2 L2 SSE, Infra Fault & LLM Timeout [P0]"]
    S5["S5 (AD17-05): Track 2 Agentic AuthZ & Redaction Matrix [P0]"]
    S6["S6 (AD17-06): Track 3 L4a/L4b Live Model Evals [P0]"]
    S7["S7 (AD17-07): Track 3 Statistical Perf & SLOs [P1]"]
    S8["S8 (AD17-08): Track 4 Runner & Mutmut Meta-Tests [P1]"]
    S9["S9 (AD17-09): Track 4 Flake Quarantine, Data & Mutant Triage [P1]"]

    S1 --> S2
    S1 --> S3
    S3 --> S4
    S2 --> S5
    S1 --> S6
    S5 --> S6
    S1 --> S7
    S3 --> S7
    S2 --> S8
    S1 --> S9
    S5 --> S9
    S8 --> S9
```

- **Wave 1 (Foundation):** `S1` (`AD17-01`) — establishes updated `AD-17` definitions, `§5.1` governance, `F5` classification, and `L5` triggers.
- **Wave 2 (Parallel Core Enforcement & Resilience Foundation):** `S2` (`AD17-02`) + `S3` (`AD17-03`).
- **Wave 3 (Parallel P0 Deep Hardening & Runner Sentinel):** `S4` (`AD17-04`) + `S5` (`AD17-05`) + `S8` (`AD17-08`).
- **Wave 4 (Parallel Nightly Evals & Statistical Perf):** `S6` (`AD17-06`) + `S7` (`AD17-07`).
- **Wave 5 (Governance Closure):** `S9` (`AD17-09`).

## Done when

- `docs/testing-strategy.md`, `AGENTS.md` (`<= 4,096 B`), `TECH-LEAD-REPORT-TEMPLATE.md`, `docs/agent-playbooks/`, and `_bmad/custom/rules.toml` pass `check_agent_rules.py`, `check_implementation_docs.py`, and `pnpm site:check` (`OKR-1`, `INV-3`).
- `pyproject.toml`, `scripts/agent_check_lib/tier1_risk.py`, and `scripts/lint_tests.py` measure schema validators, enforce `>= 70%` per-module floors across expanded Tier-1 specs, and support `@pytest.mark.no_throw_invariant` without weakening `> 10` mock or zero-assertion bans (`OKR-1`, `INV-1`).
- `pytest -m resilience` and `pytest tests/security/` pass against `SharedIntegrationTopology` with `ci.yml` `python-integration-pg18` completing in `<= 12m` (`OKR-2`, `INV-2`, `INV-4`).
- `tests/evals/` separates `$0` PR `L4a` from budget-capped Nightly `L4b` (`eval_live`), and Nightly `@pytest.mark.perf` enforces `>= 100`-sample warm SLOs against a tracked baseline (`OKR-3`, `INV-5`).
- `tests/unit/tooling/` sentinel meta-tests, quarantine registry linting, Test Data Strategy documentation, and per-module Nightly Tier-1 survivor reporting all execute green (`OKR-4`, `INV-1`).

## Boundaries

- Non-goal: Do NOT relax `scripts/lint_tests.py` `> 10` mocks ban or zero-assertion / no-throw ban outside the narrow, reasoned `@pytest.mark.no_throw_invariant` marker (`INV-1`).
- Non-goal: Do NOT split `SharedIntegrationTopology` (`tests/integration/_shared_topology_fixture.py`) into 4 separate container topologies (`INV-2`).
- Non-goal: Do NOT replace `capabilities.yaml` + `pnpm site:check` with a manual requirements-risk-tests matrix (`INV-3`).
- Non-goal: Do NOT reorganize `tests/` into a 2D folder taxonomy; preserve `L1`–`L5` directories and add targeted pytest markers (`INV-4`).
- Non-goal: Do NOT introduce billed live LLM calls into PR CI workflows (`INV-5`).

## References

- strategy — `docs/testing-strategy.md`, Sections 1–8
- audit — `docs/testing-strategy-analysis.md`, Sections 1–5
- governance — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, Sections 1–3
- playbooks — `docs/agent-playbooks/layers/backend.md`, `docs/agent-playbooks/layers/frontend.md`
- template — `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md`, Sections 1–3
- rules — `AGENTS.md`, `_bmad/custom/rules.toml`

## Notes

- Decision (2026-12-10): Placed epic under `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/` using BMAD v7.2 semantic slug naming (consistent with `epic-test-estate-optimization` and `epic-agent-orchestration-optimization`; `docs/planning-artifacts/epics/epic-01..34.md` are legacy BMAD v6).
- Decision (2026-12-10): Verified `scripts/agent_check_lib/tier1_risk.py` already enforces per-module `>= 80%` branch coverage (`TIER1_MODULE_RATCHET_FLOORS = {}`) across 4 existing domains; Story `AD17-02` therefore adds an explicit absolute floor (`>= 70%`) guarding any future ratchets/critical checks AND expands `TIER1_DOMAIN_SPECS` to cover agent tool-security and worker-resilience modules.
- Decision (2026-12-10): Verified `AGENTS.md` currently sits at `3,843 B` vs `MAX_AGENTS_CORE_BYTES = 4,096 B` (`253 B` headroom); Story `AD17-01` must keep `AGENTS.md` strictly `<= 4,096 B` by delegating verbose `AD-17` rules to `GOVERNANCE-SSOT.md` and layer playbooks.
- Decision (2026-12-10): Every story targets `<= 12` modified/created files (`R-ROUTE-02`) for single-conversation agent execution.
