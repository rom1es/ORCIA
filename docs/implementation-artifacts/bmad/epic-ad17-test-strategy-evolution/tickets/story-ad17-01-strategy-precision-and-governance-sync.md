---
id: 1
type: story
title: "AD17-01: Refine AD-17 strategy precision, proportional consolidation, and governance companion docs"
parent: epic-ad17-test-strategy-evolution
covers: [REQ-01, REQ-02, REQ-03, REQ-04]
okrs: [OKR-1]
invariants: [INV-1, INV-3, INV-4, INV-5]
context:
  - docs/testing-strategy.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/agent-playbooks/layers/backend.md
  - docs/agent-playbooks/layers/frontend.md
  - docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md
  - AGENTS.md
  - _bmad/custom/rules.toml
after: []
refined: true
hitl: false
risk: medium
---

# AD17-01: Refine AD-17 strategy precision, proportional consolidation, and governance companion docs

## Description

**Track:** Track 1 — Strategy Precision, Honest Coverage & Proportional Governance (`P0`). **Dependencies:** None.
Refine `docs/testing-strategy.md` (`AD-17`) and eliminate hidden governance drift across `AGENTS.md`, `TECH-LEAD-REPORT-TEMPLATE.md`, `docs/agent-playbooks/`, and `_bmad/custom/rules.toml` without breaching the `4,096 B` `AGENTS.md` cap (`253 B` headroom).

## Target Files & Modules

- `docs/testing-strategy.md` (modify: §1 Principle 5 *Complete (N:N)*, Single Canonical Layer multi-boundary clarification, §2 `L5` triggers, §4.4 `F5` state classification, §5.1 proportional consolidation, §6 row 1, §8.1 `full-pg18` receipt truth table)
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (modify: §1 & §3 Tech Lead vs Architect consolidation delegation)
- `docs/agent-playbooks/layers/backend.md` (modify: remove stale `OPT-12`/`OPT-13` phrasing, align schema validator coverage & consolidation delegation)
- `docs/agent-playbooks/layers/frontend.md` (modify: classify `F5` UI states into Persistent/Session/Ephemeral, expand `L5` triggers beyond explicit ACs)
- `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md` (modify: §1.4 multi-boundary note, §2.5 `L4a`/`L4b` and `L5` risk-trigger guidance)
- `AGENTS.md` (modify: concise terminology sync staying strictly `<= 4,096 B`)
- `_bmad/custom/rules.toml` (modify: `T-D3 Upgrade Rule` distinguishing Tier-1/Security consolidation from non-critical parametrization)

## Requirements

- **REQ-01 — Complete Traceability & Multi-Boundary Clarification:** WHEN updating `docs/testing-strategy.md`, the spec shall replace *Bijective* with *Complete (N:N)* and allow distinct cross-boundary verification.
- **REQ-02 — F5 State Classification & L5 Triggers:** WHEN classifying UI tests, `docs/testing-strategy.md` and `frontend.md` shall separate `F5` states and expand `L5` risk triggers.
- **REQ-03 — Proportional Consolidation & Receipt Semantics:** WHEN consolidating non-critical tests or skipping `full-pg18`, `docs/testing-strategy.md`, `GOVERNANCE-SSOT.md`, and `rules.toml` shall codify Tech Lead delegation and receipt rules.
- **REQ-04 (OKR-1) — Synced Companion Rules Budget:** WHEN syncing `AGENTS.md`, `TECH-LEAD-REPORT-TEMPLATE.md`, and `docs/agent-playbooks/`, `scripts/check_agent_rules.py` shall verify `AGENTS.md <= 4,096 B` and clean stale `OPT` references.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Strict Anti-Bloat Guardrails), `INV-3` (Lightweight Capability Traceability), `INV-4` (Existing L1-L5 Directory Taxonomy), `INV-5` (Zero-Dollar PR LLM Cost).
- Must not change: Do not weaken `L1a` mock caps, `SharedIntegrationTopology`, or `pnpm site:check`; do not exceed `4,096 B` on `AGENTS.md` or `20,480 B` cumulative always-on rules.

## Scoped AD-17 Test Layers

| Layer | Action | Target / Scope | Justification |
| --- | --- | --- | --- |
| `L1a — Python Unit` | `Extend` | `tests/unit/tooling/test_agent_rules_and_fixture_index.py` | Verify updated `AGENTS.md` / playbook / `rules.toml` sizes and non-stale governance assertions |
| `L1b — TS / Vitest` | `N/A` | — | Pure documentation and governance config changes |
| `L2 — PG18 / Redis / S3` | `N/A` | — | No SQL, broker, or container runtime change |
| `L3 — Contract & Conformance` | `N/A` | — | No OpenAPI or port contract change |
| `L4a / L4b — Cognitive Evals` | `N/A` | — | No prompt or eval harness code change |
| `Security / Red-Team` | `N/A` | — | No runtime security boundary change |
| `L5 — Playwright E2E` | `N/A` | — | No UI flow change |
| `Perf — Latency` | `N/A` | — | No hot-path SQL/API change |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | Search `Bijective` / `Bijection` in `docs/testing-strategy.md` | `0` hits; `Complete (N:N)` and multi-boundary clause documented | `agent_search.py` + inspection |
| REQ-02 | Inspect `F5` and `L5` sections in `docs/testing-strategy.md` and `frontend.md` | Persistent/Session/Ephemeral states + Technical/Business/Critical-Journey `L5` triggers present | Document & TLR template check |
| REQ-03 | Inspect `§5.1`, `§8.1`, `GOVERNANCE-SSOT.md`, and `_bmad/custom/rules.toml` | Architect vs Tech Lead consolidation tiers and `full-pg18` receipt table match `stages.py` | Unit test + inspection |
| REQ-04 | Run rule-size, doc, and site gates | `check_agent_rules.py`, `check_implementation_docs.py`, `pnpm site:check` exit `0` | CLI gates |

Verify: Running `.venv/bin/python scripts/check_agent_rules.py`, `.venv/bin/python scripts/check_implementation_docs.py`, and `pnpm site:check` all exit `0` with `AGENTS.md <= 4,096 B`.

**Definition of Done:**
- `.venv/bin/python scripts/agent_check.py static` exits `0`.
- `.venv/bin/python scripts/check_agent_rules.py` and `.venv/bin/python scripts/check_implementation_docs.py` exit `0`.
- `pnpm site:check` exits `0` and `tests/unit/tooling/test_agent_rules_and_fixture_index.py` passes.

## References

- parent — `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/epic-ad17-test-strategy-evolution.md`, section Requirements
- strategy — `docs/testing-strategy.md`, Sections 1, 2, 4.4, 5.1, 6, 8.1
- governance — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, Sections 1, 3
