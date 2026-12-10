---
id: 5
type: story
title: "AD17-05: Build canonical Agent Authorization, Tool Execution, Redaction, and Cross-Tenant Memory security matrix"
parent: epic-ad17-test-strategy-evolution
covers: [REQ-11, REQ-12]
okrs: [OKR-2]
invariants: [INV-1, INV-4]
context:
  - packages/orcia-core/src/orcia_core/agents/governed_tool_router.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py
  - packages/orcia-core/src/orcia_core/agents/_runtime_delegation.py
  - packages/orcia-core/src/orcia_core/permissions/broker.py
  - tests/security/test_story_26_10_assistant_security_redteam.py
  - tests/security/test_story_26_1_assistant_security_hardening.py
  - tests/evals/test_assistant_tool_output_injection.py
after: [2]
refined: true
hitl: false
risk: high
---

# AD17-05: Build canonical Agent Authorization, Tool Execution, Redaction, and Cross-Tenant Memory security matrix

## Description

**Track:** Track 2 — Distributed Resilience & Agentic Security (`P0`). **Dependencies:** `AD17-02`.
Create one canonical, exhaustive **Agent Authorization & Tool Execution Security** matrix under `tests/security/` covering runtime tool-execution authorization (requester identity, delegation scope, effective permissions, human-approval gates), confused-deputy and privilege-escalation prevention, indirect prompt injection via tool outputs, secret/PII redaction across structured logs, OpenTelemetry traces, and async events, and cross-tenant agent memory/context isolation.

## Target Files & Modules

- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` (create: canonical `@pytest.mark.parametrize` matrix for runtime tool authorization, requester-delegation intersection, human-approval gates, confused deputy, and cross-tenant memory/scratchpad isolation)
- `tests/security/test_secret_pii_telemetry_redaction_matrix.py` (create or extend canonical matrix: extend canary secret/PII redaction across structured `structlog` logs, OTel span attributes, and async outbox/SSE event payloads)
- `tests/security/test_story_26_10_assistant_security_redteam.py` (modify only if deduplicating overlapping tool-injection assertions into canonical matrix with `mutmut` proof)
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py` (modify only if matrix exposes a genuine authorization/redaction gap)
- `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py` (modify only if matrix exposes a genuine runtime gate or delegation gap)
- `packages/orcia-core/src/orcia_core/agents/_runtime_delegation.py` (modify only if matrix exposes a genuine confused-deputy escalation gap)

## Requirements

- **REQ-11 — Runtime Tool Authorization & Escalation:** WHEN an agent executes governed tools, `tests/security/` shall verify requester-delegation intersection, approval gates, and confused-deputy blocking.
- **REQ-12 — Prompt Injection, Redaction & Tenant Memory:** WHEN tool outputs inject prompts or emit telemetry, `tests/security/` shall verify neutralization, trace/event redaction, and cross-tenant memory isolation.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Strict Anti-Bloat Guardrails), `INV-4` (Existing L1-L5 Directory Taxonomy).
- Must not change: Single canonical matrix per security policy in `tests/security/` (zero mirrors in `tests/unit/`); `<= 10` mocks (`<= 5` target); if removing/moving any existing test assertion, prove `0` new surviving mutants via `scripts/run_mutmut_gate.py`.

## Scoped AD-17 Test Layers

| Layer | Action | Target / Scope | Justification |
| --- | --- | --- | --- |
| `L1a — Python Unit` | `N/A` | — | Security matrices belong canonically in `tests/security/` (`INV-4`) |
| `L1b — TS / Vitest` | `N/A` | — | Backend agent runtime and telemetry redaction scope |
| `L2 — PG18 / Redis / S3` | `N/A` | — | Addressed via `InMemory*` fakes + runtime router in `tests/security/` unless PG18 RLS/query changes |
| `L3 — Contract & Conformance` | `N/A` | — | No OpenAPI schema change |
| `L4a / L4b — Cognitive Evals` | `N/A` | — | Indirect tool-output injection security matrix stays in `tests/security/` (live model injection eval covered in `AD17-06`) |
| `Security / Red-Team` | `Create` | `tests/security/test_agent_authorization_and_tool_execution_matrix.py`, `test_secret_pii_telemetry_redaction_matrix.py` | Single canonical matrices for agent authz, confused deputy, redaction, and tenant memory |
| `L5 — Playwright E2E` | `N/A` | — | No UI journey change |
| `Perf — Latency` | `N/A` | — | No latency benchmark change |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-11 | Unauthorized requester, narrowed delegation, missing human approval, or confused-deputy escalation | Tool execution blocked with canonical `403`/policy error; zero side effects | `test_agent_authorization_and_tool_execution_matrix.py` |
| REQ-12 (Injection/Memory) | Tool output containing injection payload or cross-tenant scratchpad/memory key | Injection neutralized; tenant B cannot read/cite tenant A memory | `test_agent_authorization_and_tool_execution_matrix.py` |
| REQ-12 (Redaction) | Canary secret & PII passed into logs, OTel spans, and async outbox/SSE events | Zero raw canary/PII substrings in emitted logs, spans, or events | `test_secret_pii_telemetry_redaction_matrix.py` |

Verify: `.venv/bin/pytest tests/security/ -m security --no-cov -q`, `.venv/bin/python scripts/lint_tests.py`, and `.venv/bin/python scripts/agent_check.py full` all pass.

**Definition of Done:**
- `.venv/bin/python scripts/agent_check.py static` and `scripts/agent_check.py full` exit `0`.
- `diff-cover >= 80%` and Tier-1 branch floors (`>= 80%`) pass for touched agent-security modules.
- Zero `unit/` vs `security/` mirror duplication (`scripts/lint_tests.py` green).

## References

- parent — `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/epic-ad17-test-strategy-evolution.md`, section Requirements
- router — `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py`
- guards — `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py`
- delegation — `packages/orcia-core/src/orcia_core/agents/_runtime_delegation.py`
