# ORCIA Agent Governance — Single Source of Truth (SSOT)

Canonical parameter authority for AD-17 quality targets, model routing, review cadence, retry tracking, and session lifecycle. Secondary playbooks, agent definitions, and `_bmad/custom/*.toml` cross-reference this file rather than duplicating thresholds.

## 1. AD-17 Quality & Verification Targets

| Metric / Guard | Canonical Target | Hard Rules |
| :--- | :--- | :--- |
| Executable `diff-cover` | `>= 80%` | Never combine `pytest --cov` with `testcontainers`; use `coverage run --parallel-mode` + `combine` + `xml` + `diff-cover --fail-under=80`, then remove `.coverage*` / `coverage.xml`. |
| Tier-1 Branch Coverage | `>= 80%` | Required on Auth/IAM, LLM safety, destructive ops, and core pack closure/export. |
| Mutation Score (`mutmut`) | `>= 75%` Tier-1; `0` new survivors on `Consolidate/Delete` | Run from `apps/api` for `orcia_api.*`; clean `mutants/` and `apps/api/mutants/` afterward. |
| `L1a` Unit Budget & Mocks | `< 100 ms` target (`<= 1.0 s` cap); `<= 5` mocks (`> 10` forbidden) | Socket/DB-hermetic; zero per-test `create_app()` / `app.openapi()`. |
| `L2` Integration Topology | Mandatory `SharedIntegrationTopology` | Dedicated standalone containers only when crash/kill/restart is approved in TLR `§1.2`. |
| Anti-Padding & Matrix Reuse | `0` violations (`scripts/lint_tests.py`) | Extend canonical domain matrices first; Single Canonical Layer per invariant (zero `unit/` vs `security/` mirrors); zero `*_cov.py`, no-assertion, mock-only, or declarative-code tests. |

## 2. Model Routing & Turn Ceilings

| Role / Agent | Tier & Mode | Ceiling | Scope Boundary |
| :--- | :--- | :--- | :--- |
| Parent Orchestrator | Coordinator | `<= 45` turns | Rotate to fresh conversation at `> 45` turns; zero direct edits under `apps/`/`packages/`/`tests/` or debug loops (`R-ROUTE-01`, `R-ROUTE-06`). |
| `bmad-dev-worker` | `flash` (edit) | `<= 50` turns, `<= 12` files/lot | Implements assigned lot & scoped TLR `§2.5` Test Delta only (`R-ROUTE-02`). |
| `bmad-architect-worker` | `pro` (docs-only) | `<= 20` turns | Edits `docs/` and `_bmad/` only; zero source/test edits and zero `run_command` (`R-ARCH-01`). |
| `bmad-scout` | `flash` (read-only) | `<= 10` turns | Dispatched only after `scripts/scout_pack.py` when call-graph or prototype ambiguity remains (`R-ROUTE-02`). |
| `bmad-fixer-worker` | `flash` (stateless edit) | `1` focused attempt / call | Sequential (`1` active at a time); executes 1 attempt from minimal digest and returns structured status. |

## 3. Review Cadence (`T-D3`) & Deterministic Gates

- **Per-Story `pro` Review**: Required for Tier-1, security-heavy, architecture-boundary, or `Consolidate/Delete` stories (`bmad-architect-worker` pre-impl TLR gate + post-impl filtered `git diff`).
- **Epic-Level `pro` Batch Review**: Standard stories skip per-story post-impl `pro` review and are reviewed as an epic batch at the final story (`1..N-1` + final diff).
- **Deterministic Zero-Trust Gate (Every Story)**: `scripts/agent_check.py gate --profile <post-worker|post-fixer|pre-merge>` replaces the retired LLM verifier.

## 4. Artifact Ownership, Retry & Escalation (`R-ROUTE-03`)

- **`.agent_check/story_intent.md` Ownership**: Authored by the Parent Orchestrator (`< 500` tokens) in Phase 0; strictly **read-only** for `bmad-dev-worker` and `bmad-fixer-worker`.
- **Deterministic Retry Tracking**: The Parent Orchestrator tracks `max_consecutive_failures = 2` (same root cause, strict priority) and `max_fixer_calls_per_story = 3`. Stateless `bmad-fixer-worker` never self-counts calls or global retries.
- **Valid Escalation Targets**:
  - **Design / Contract / Spec Ambiguity** -> `bmad-architect-worker` (`pro`, docs-only diagnosis report written under `docs/`).
  - **Code / Runtime / Environment Execution Blockers** -> Human operator / parent planning turn with a 3-point diagnostic (command/error, root cause, attempts/blocker). **Never** assign code edits or `run_command` to a `docs-only` agent.

## 5. KV-Cache Phase-Boundary Session Rotation (Q-08)

- **Checkpoint 1 Rotation (`Approve and stop`)**: Always rotate to a fresh session at Checkpoint 1 whenever planning context exceeds ~3k tokens (`W_plan > 3k`, `N_seuil = 1`, since `Plan -> Execute` resets KV-cache to `0%`).
- **Warm Execution Cache**: Do NOT rotate mid-execution for stories `<= 25` turns (stay in the warm execution cache; hard coordinator ceiling remains `<= 45` turns).
- **Story/Wave Boundaries**: Close and start a fresh conversation between individual stories, multi-lot waves, and after idle gaps. Rely on disk handoffs (TLR, `.agent_check/story_intent.md`, `.agent_check/scout_pack.md`, review reports) rather than stale conversation context.
