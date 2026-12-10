---
id: 9
type: story
title: "AD17-09: Formalize flaky test quarantine protocol, test data strategy, and Tier-1 surviving mutant triage"
parent: epic-ad17-test-strategy-evolution
covers: [REQ-21, REQ-22, REQ-23, REQ-24]
okrs: [OKR-4]
invariants: [INV-1, INV-3, INV-4]
context:
  - apps/web/playwright.config.ts
  - .github/workflows/e2e.yml
  - .github/workflows/nightly-quality.yml
  - scripts/lint_tests.py
  - scripts/lint_tests_ratchet.json
  - scripts/agent_check_lib/mutmut_gate.py
  - scripts/agent_check_lib/_mutmut_ephemeral.py
  - docs/testing-strategy.md
after: [1, 5, 8]
refined: true
hitl: false
risk: medium
---

# AD17-09: Formalize flaky test quarantine protocol, test data strategy, and Tier-1 surviving mutant triage

## Description

**Track:** Track 4 — Meta-Testing the Governance System, Anti-Flakiness & Test Data (`P1`). **Dependencies:** `AD17-01`, `AD17-05`, `AD17-08`.
Preserve `--retries=0` in Playwright CI while adding Nightly flake tracking, a lint-enforced time-boxed quarantine registry (requiring owner, ticket ID, and expiry date), documented Test Data Strategy conventions in `docs/testing-strategy.md` (factories, golden dataset versioning, PII/canary hygiene), and per-module Tier-1 / security boundary surviving-mutant triage reporting in `scripts/run_mutmut_gate.py` and `.github/workflows/nightly-quality.yml`.

## Target Files & Modules

- `scripts/test_quarantine.json` (create: schema-validated quarantine registry `test_id`, `owner`, `ticket`, `expires_on`)
- `scripts/lint_tests_lib/anti_padding.py` & `scripts/lint_tests.py` (modify: validate `test_quarantine.json` — fail on missing owner/ticket, expired `expires_on`, or untracked `.skip`/quarantine)
- `scripts/agent_check_lib/mutmut_gate.py` & `scripts/agent_check_lib/_mutmut_ephemeral.py` (modify: group and emit per-module surviving mutant summary highlighting Tier-1 / Security boundary modules in JSON & stdout)
- `.github/workflows/e2e.yml` (modify: compute and upload E2E pass/flake reliability telemetry summary from shard JSON while preserving `--retries=0`)
- `.github/workflows/nightly-quality.yml` (modify: upload per-module Tier-1 surviving mutant triage report artifact and aggregate reliability summary)
- `docs/testing-strategy.md` (modify: add Test Data Strategy subsection covering factory/fixture conventions, golden JSONL versioning, PII/canary hygiene, plus Flake Quarantine Protocol)
- `tests/unit/tooling/test_lint_tests_ratchet.py` & `tests/unit/tooling/test_mutmut_gate.py` (extend: test quarantine expiry/owner validation and per-module Tier-1 survivor grouping)

## Requirements

- **REQ-21 — Zero-Retry Playwright & Quarantine Protocol:** WHEN Nightly detects a flaky test, `scripts/lint_tests.py` shall require time-boxed quarantine metadata with owner, ticket, and expiry.
- **REQ-22 (OKR-4) — Pipeline Reliability Telemetry:** WHEN Nightly CI finishes E2E and quality jobs, CI reporting shall record per-suite pass and flake rates.
- **REQ-23 — Documented Test Data & Golden Hygiene:** WHEN authoring fixtures or golden datasets, `docs/testing-strategy.md` shall specify factory conventions, dataset versioning, and PII/canary hygiene.
- **REQ-24 (OKR-4) — Tier-1 Boundary Mutant Triage:** WHEN Nightly CI runs `scripts/run_mutmut_gate.py`, reporting shall surface surviving mutants per Tier-1 and security boundary module.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Strict Anti-Bloat Guardrails), `INV-3` (Lightweight Capability Traceability), `INV-4` (Existing L1-L5 Directory Taxonomy).
- Must not change: `apps/web/playwright.config.ts` and `.github/workflows/e2e.yml` MUST keep `retries: 0` / `--retries=0`; never auto-quarantine silently without an owner, ticket, and expiry date.

## Scoped AD-17 Test Layers

| Layer | Action | Target / Scope | Justification |
| --- | --- | --- | --- |
| `L1a — Python Unit` | `Extend` | `tests/unit/tooling/test_lint_tests_ratchet.py`, `tests/unit/tooling/test_mutmut_gate.py` | Verify quarantine expiry/owner enforcement and per-module survivor triage report |
| `L1b — TS / Vitest` | `N/A` | — | Python lint, CI workflow, and docs scope |
| `L2 — PG18 / Redis / S3` | `N/A` | — | No SQL or container schema change |
| `L3 — Contract & Conformance` | `N/A` | — | No OpenAPI or connector port change |
| `L4a / L4b — Cognitive Evals` | `N/A` | — | Golden dataset versioning is documented, not altered at runtime |
| `Security / Red-Team` | `N/A` | — | No runtime security matrix change |
| `L5 — Playwright E2E` | `N/A` | — | Preserves `--retries=0`; only CI JSON telemetry summary added in `e2e.yml` |
| `Perf — Latency` | `N/A` | — | No latency benchmark change |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-21 | Quarantine entry with expired `expires_on` or missing `owner`/`ticket` | `scripts/lint_tests.py` exits non-zero citing expired/invalid quarantine | `test_lint_tests_ratchet.py` |
| REQ-22 | Parse shard JSON in `e2e.yml` reliability step | Emits pass/flake rate summary while `--retries=0` remains intact | `e2e.yml` inspection + script unit check |
| REQ-23 | Inspect `docs/testing-strategy.md` Test Data Strategy section | Documents factories, golden JSONL versioning, and PII/canary hygiene | Document inspection + `site:check` |
| REQ-24 | Run `mutmut_gate` on sample survivor output with Tier-1 boundary modules | Report groups survivors per Tier-1 / Security boundary module | `test_mutmut_gate.py` |

Verify: `.venv/bin/python scripts/lint_tests.py`, `.venv/bin/pytest tests/unit/tooling/test_lint_tests_ratchet.py tests/unit/tooling/test_mutmut_gate.py --no-cov -q`, and `pnpm site:check` exit `0`.

**Definition of Done:**
- `.venv/bin/python scripts/agent_check.py static` and `scripts/agent_check.py full` exit `0`.
- `scripts/lint_tests.py` enforces quarantine expiry/owner/ticket.
- Epic `AD-17` closure checks (`tickets.py status`, `tickets.py trace`, `spec_lint.py`, `check_implementation_docs.py`, `pnpm site:check`) all pass.

## References

- parent — `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/epic-ad17-test-strategy-evolution.md`, section Requirements
- e2e — `apps/web/playwright.config.ts`, `.github/workflows/e2e.yml`
- mutmut — `scripts/agent_check_lib/mutmut_gate.py`, `.github/workflows/nightly-quality.yml`
- strategy — `docs/testing-strategy.md`
