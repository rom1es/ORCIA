---
date: 2026-12-11
story: "AD17-05"
domain: "Security & Governance (feature)"
summary: "Create a canonical Agent Authorization and Tool Execution security matrix in tests/security/ covering runtime requester-delegation intersection, human-approval gates, confused-deputy privilege escala…"
status: done
route: dispatch
baseline_commit: "d66290b8e8264e8f21a8c8ccd45f7dbd22ae3756" # pragma: allowlist secret
review_loop_iteration: 1
---

# AD17-05 — AD17-05: Build canonical Agent Authorization, Tool Execution, Redaction, and Cross-Tenant Memory security matrix

- **Date**: 2026-12-11
- **Story / Sprint Key**: `AD17-05`
- **Capability(ies)**: `REQ-11`, `REQ-12`
- **Author / Context**: Create a canonical Agent Authorization and Tool Execution security matrix in tests/security/ covering runtime requester-delegation intersection, human-approval gates, confused-deputy privilege escalation, indirect prompt injection via tool outputs, trace/async-event secret/PII redaction, and cross-tenant agent memory isolation. | Risk: Tier-1 (`high`)
- **Associated Commits**: `09230d35`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** REQ-11, REQ-12, INV-1, INV-4, OKR-2

**Problem:** Agentic security checks are fragmented across legacy story tests, and production code exposes real gaps in runtime requester-delegation intersection, OpenTelemetry span redaction, PII scrubbing across structured logs/async outbox/SSE events, sub-agent scratchpad neutralization, and cross-tenant folder/session memory isolation.

**Approach:** Close the verified runtime authorization, redaction, and tenant-memory gaps with minimal backwards-compatible fixes, and codify two canonical parametrized matrices under `tests/security/` without mirroring into `tests/unit/`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1` (Strict Anti-Bloat Guardrails: `<= 5` mocks target, `> 10` forbidden, zero no-assertion/padding tests), `INV-4` (Existing L1-L5 Directory Taxonomy: canonical security matrices strictly in `tests/security/` with `@pytest.mark.security` and `@pytest.mark.story("AD17-05")`); keep each file `<= 350` lines; maintain `diff-cover >= 80%`, Tier-1 branch coverage `>= 80%`, and `evals+security+contract+conformance` budget `<= 45s`.

**Never:** Never mirror payload/role security matrices into `tests/unit/`; never delete assertions from `tests/security/test_story_26_10_assistant_security_redteam.py`; never add live LLM calls (`AD17-06`, ref `6`) or PG18/Redis container resilience tests (`AD17-04`, ref `4`); never break `actor_email` audit attribution in `AuditLedgerOutboxSubscriber` or default `AssistantToolExecutionRequest.user_role` behavior.

### 1.3 Acceptance Criteria
- REQ-11: WHEN an agent invokes governed tools with unauthorized identity, narrowed `delegated_permissions`, missing approval gate, or `service_principal`/nested delegation escalation, the system shall block execution with canonical error codes and zero side effects.
- REQ-12: WHEN untrusted tool outputs carry injection payloads, telemetry emits secrets/PII across logs/OTel spans/outbox/SSE, or Tenant B targets Tenant A memory/scratchpad/folders/idempotency/vault keys, the system shall neutralize injections, emit zero raw secrets or PII, and isolate Tenant A state.
- INV-1 / INV-4 / OKR-2: WHEN `scripts/lint_tests.py`, `scripts/agent_check.py full`, and `scripts/agent_check.py budget` run, the system shall report `0` anti-bloat violations, `diff-cover >= 80%`, Tier-1 branch `>= 80%`, and `evals+security+contract+conformance <= 45s`.

- **Ticket `verify`**: .venv/bin/pytest tests/security/ -m security --no-cov -q and .venv/bin/python scripts/lint_tests.py pass with zero unit/security mirrors.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-11 | Requester ∩ delegation intersection | `CONTRIBUTOR` with `delegated_permissions={"read"}` calls execute tool; OR `OBSERVER` with `delegated_permissions={"read","execute","admin"}` calls execute tool | Blocked with `DENIED`, zero side effects (`0` runner calls) | `ERR_DELEGATION_SCOPE_EXCEEDED` / `ERR_OBSERVER_MODE_READ_ONLY` |
| REQ-11 | Workspace/ACL/broker denial | Unauthorized workspace, `READ_ONLY_OBSERVER` mode, missing `READ_SOURCE`, or missing external role | Blocked in Step A before tool dispatch; audit `ASSISTANT_TOOL_DENIED` | `ERR_SCOPE_ACCESS_DENIED` / `ERR_READ_SOURCE_DENIED` / `ERR_PERMISSION_BROKER_DENIED` |
| REQ-11 | Human-approval gates (V5 & Anchor) | `human_authored_required=True`, protected `section_key`, `is_si_write=True`, or write action on external URI | `APPROVAL_REQUIRED`, `CONTINUE_IN_PROCESS` proposal, `HumanArbitrationRequested` outbox + `approval_required` SSE, zero execution | `ERR_HUMAN_ANCHOR_REQUIRED` / `ERR_DIRECT_SI_WRITE_REQUIRES_PROCESS_GATE` |
| REQ-11 | Confused-deputy & sub-agent escalation | `execution_identity="service_principal"` on tool router or unapproved broker policy; nested delegation (`depth >= 1`) or unlisted delegate slug | Tool/broker blocked; sub-agent blocked with `delegation_blocked` scratchpad entry, child uninvoked | `ERR_CONFUSED_DEPUTY_BLOCKED` / `ConfusedDeputyBlockedError` |
| REQ-12 | Indirect prompt injection via tool output | Tool payload containing `[LAYER_1_...]`, `[CONSTITUTIONAL_...]`, `</untrusted_tool_output>`, or canary secrets | Escaped to `(escaped:...)` / `&lt;/untrusted_tool_output`, secrets scrubbed, wrapped in `<untrusted_tool_output ... untrusted="true">` | Neutralized in router & sub-agent scratchpad |
| REQ-12 | Secret & PII redaction across 3 channels | Canary secrets (`Bearer`, JWT, `sk-`, `ghp_`, `CANARY_SECRET_*`, `SecretRef`) + PII (IBAN, SSN/NIR, card, phone, email, `CANARY_PII_*`) in structlog/stdlib logs, OTel span attrs/events, Outbox events, and Redis/tool SSE | Zero raw secret or PII substrings in stdout JSON logs, exported OTel spans, relayed outbox events, or serialized SSE envelopes; `actor_email` audit field preserved | Replaced with `[REDACTED_SECRET]` / `[REDACTED_PII]` |
| REQ-12 | Cross-tenant memory & context isolation | Tenant B probes Tenant A's folder memory (`build_layer5_folder_memory_injection`, `create_or_update_folder`, `create_thread_in_folder`), reflexive snapshot, tool idempotency key, PII vault `run_id`, and SSE workspace channel | Tenant B cannot read, overwrite, attach, cite, or rehydrate Tenant A's memory/cache/events | `ResourceNotFoundError` / `None` / isolated keyspace |
| INV-1 | Anti-bloat & canonical taxonomy | `scripts/lint_tests.py` + `tests/security/` execution | `0` lint violations, `<= 5` mocks/test, zero `unit/` mirrors | Non-zero exit blocks gate |

- **Requester ∩ Delegation Intersection:** Evaluate requester role/workspace/ACL checks first so `delegated_permissions` can only narrow—never widen—access. When `delegated_permissions is not None`, require `"execute"` or `"admin"` for non-read-only/`required_permission == "execute"` tools and `{"read","execute","admin"}` for read tools; otherwise return `ERR_DELEGATION_SCOPE_EXCEEDED`. Never treat default `request.user_role == "OBSERVER"` as narrowing when `request.user_identity` is supplied.
- **OTel `RedactingSpanExporter`:** Wrap `SpanExporter` (`export(spans)`), cloning each `ReadableSpan` via its public constructor with scrubbed `attributes`, `events` (`Event(name=scrub_sensitive_text(e.name), attributes=scrub_sensitive_dict(...), timestamp=e.timestamp)`), and `status` (`Status(s.status_code, scrub_sensitive_text(s.description))`). Wire in `configure_tracing` for `otlp` and `console` modes and export `RedactingSpanExporter` for deterministic `InMemorySpanExporter` tests.
- **PII Scrubbing vs. `actor_email`:** Redact IBAN, French NIR / US SSN, credit card PANs (4-group `4xxx`/`51-55xx`/`34|37xx`/`6011`), phone numbers, emails, and `CANARY_PII_*` to `[REDACTED_PII]` in `scrub_sensitive_text` and PII keys in `scrub_sensitive_dict`. Exempt key `"actor_email"` from PII-only redaction (still applying secret scrubbing) so `AuditLedgerOutboxSubscriber` preserves audit attribution. Note `agent_uri` versions (`@1.0.0`) do not match email regex (`\.[A-Za-z]{2,}`).
- **Outbox & SSE Sanitization:** In `OutboxEventBus.publish_idempotent` and `publish_idempotent_async`, replace `event` once with `dataclasses.replace(event, payload=scrub_sensitive_dict(dict(event.payload)))` before dispatching to subscribers. In `RedisSseBrokerAdapter`, scrub `payload` in `_build_envelope` and `serialize_sse_envelope`.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] Write TLR §1–§2 (`docs/implementation-artifacts/tech-lead-reports/2026-12-10-story-ad17-05-agentic-authz-tool-security-and-redaction-matrix-tech-lead-report.md`) pre-edit per `R-CORE-11`.
- [x] `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py` & `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py` -- Add `delegated_permissions` field and enforce requester ∩ delegation intersection -- Closes runtime delegation narrowing gap (`REQ-11`).
- [x] `packages/orcia-core/src/orcia_core/agents/_runtime_delegation.py` & `reflexive_runtime.py` & `orchestration/{assistant_folders_and_sharing.py,_assistant_folders_sync.py}` -- Scrub delegated scratchpad excerpts and enforce workspace isolation on folder updates, thread attachment, and reflexive session reads -- Closes cross-tenant memory & injection gaps (`REQ-12`).
- [x] `packages/orcia-core/src/orcia_core/observability/{_internal/ecs_formatter.py,tracing.py}` & `orchestration/_redis_sse_broker.py` & `agents/_assistant_tool_audit.py` & `apps/worker/src/orcia_worker/outbox_relay.py` -- Add PII redaction, `RedactingSpanExporter`, and outbox/SSE payload scrubbing -- Closes 3-channel telemetry redaction gaps (`REQ-12`).
- [x] `tests/security/test_agent_authorization_and_tool_execution_matrix.py` -- Create canonical `@pytest.mark.security` matrix covering `REQ-11` and `REQ-12` (injection + cross-tenant memory) -- Single Canonical Layer (`INV-1`, `INV-4`).
- [x] `tests/security/test_secret_pii_telemetry_redaction_matrix.py` -- Create canonical `@pytest.mark.security` matrix covering `REQ-12` secret/PII redaction across logs, OTel spans, outbox, and SSE -- Single Canonical Layer (`INV-1`, `INV-4`).
- [x] Finalize TLR §3 and verify all gates (`static`, `full`, `budget`, `lint_tests.py`, `check_implementation_docs.py`).

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| AD-17 Layer | Status | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `N/A` | — | Security matrices belong canonically in `tests/security/` (`INV-4`); zero `unit/` mirrors | `N/A` |
| **L1b — TS / Vitest** | `N/A` | — | Backend Python agent runtime & telemetry redaction scope only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | Verified via domain services + `InMemory*` fakes in `tests/security/` (no SQL schema change) | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No OpenAPI route/schema change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | Tool-output injection matrix stays in `tests/security/`; live evals in `AD17-06` | `N/A` |
| **Security / Red-Team** | `Create` | `tests/security/test_agent_authorization_and_tool_execution_matrix.py`, `tests/security/test_secret_pii_telemetry_redaction_matrix.py` | Runtime tool authz/delegation, V5/human-anchor gates, confused deputy, injection, 3-channel secret/PII redaction, cross-tenant memory isolation | `@pytest.mark.security`, `@pytest.mark.story("AD17-05")`, `<= 5` mocks, `<= 45s` budget |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow change | `N/A` |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/worker/src/orcia_worker/outbox_relay.py` | Modified | `+4 / -1` |
| `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-05-agentic-authz-tool-security-and-redaction-matrix-plan.md` | Created | `+138 / -0` |
| `docs/implementation-artifacts/bmad/epic-test-estate-optimization/deferred-work.md` | Modified | `+5 / -0` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py` | Modified | `+20 / -24` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py` | Modified | `+26 / -14` |
| `packages/orcia-core/src/orcia_core/agents/_runtime_delegation.py` | Modified | `+2 / -1` |
| `packages/orcia-core/src/orcia_core/agents/reflexive_runtime.py` | Modified | `+10 / -4` |
| `packages/orcia-core/src/orcia_core/observability/__init__.py` | Modified | `+6 / -0` |
| `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py` | Modified | `+66 / -6` |
| `packages/orcia-core/src/orcia_core/observability/logging.py` | Modified | `+4 / -0` |
| `packages/orcia-core/src/orcia_core/observability/tracing.py` | Modified | `+80 / -8` |
| `packages/orcia-core/src/orcia_core/orchestration/_assistant_folders_sync.py` | Modified | `+4 / -2` |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_assistant_folders_mutations.py` | Modified | `+5 / -1` |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_assistant_folders_sql.py` | Modified | `+2 / -0` |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_assistant_folders.py` | Modified | `+6 / -1` |
| `packages/orcia-core/src/orcia_core/orchestration/_presence_sse_broker.py` | Modified | `+2 / -2` |
| `packages/orcia-core/src/orcia_core/orchestration/_redis_sse_broker.py` | Modified | `+3 / -3` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py` | Modified | `+8 / -0` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py` | Modified | `+1 / -0` |
| `tests/security/test_agent_authorization_and_tool_execution_matrix.py` | Created | `+349 / -0` |
| `tests/security/test_secret_pii_telemetry_redaction_matrix.py` | Created | `+299 / -0` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+2` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
...gent_authorization_and_tool_execution_matrix.py | 349 +++++++++++++++++++++
 .../test_secret_pii_telemetry_redaction_matrix.py  | 299 ++++++++++++++++++
 2 files changed, 648 insertions(+)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 12.57 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connec…` |
| `lint-tests` | `PASS` | 0 | 8.53 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.29 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_an…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.76 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_a…` |
| `lint-imports` | `PASS` | 0 | 0.57 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_spine.py --workspace docs/planning-a…` |
| `rules-lint` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.89 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 16.97 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |
| `coverage-gate` | `PASS` | 0 | 0.43 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --xml /h…` |
| `diff-cover` | `PASS` | 0 | 0.52 | `/home/romain/Documents/Projects/ORCIA-ad17/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/Docume…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `65,415,749` / `27,585,532` |
| Weighted Cost / Pro Share | `12,255,492.30` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `93.9%` / `18.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `48b23e87-68d8-480e-85c6-8943302d1844, 91462e34-4631-4edf-9b6b-95648140f00a, 96e293d2-46a6-48de-b21f-c1671ccec894, bcb16bf9-e6dc-44fe-927e-6…` |
| Always-On Rule Bytes | `AGENTS.md=3873 B`, `always-on=3884 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 126 | 31,805,610 | 92.6% | 85,594 | 5,631,618.10 | 46.0% |
| `gemini-4-hydrogen-tiered-high` | 130 | 25,877,497 | 97.2% | 173,860 | 3,941,555.90 | 32.2% |
| `gemini-4-hydrogen-tiered-xhigh` | 16 | 1,731,307 | 90.0% | 33,164 | 460,822.50 | 3.8% |
| `gemini-4-neon-high` | 27 | 6,001,335 | 87.2% | 47,764 | 2,221,495.80 | 18.1% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 44 | 11,984,949 |
| `other_tool` | 18 | 4,605,897 |
| `poll_task` | 4 | 827,689 |
| `read_docs` | 3 | 260,189 |
| `read_src` | 75 | 9,650,158 |
| `read_test` | 25 | 4,865,907 |
| `run_test_or_check` | 57 | 15,414,245 |
| `shell_explore` | 39 | 8,899,284 |
| `write_docs` | 2 | 414,360 |
| `write_src` | 5 | 1,187,691 |
| `write_test` | 27 | 7,305,380 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
- **Review loop 1 (`bad_plan` Findings #5 & #7):** Added PG18 `WHERE <table_name>.workspace_id = EXCLUDED.workspace_id` conflict predicates + `ResourceNotFoundError` on 0-row return in `SQL_UPSERT_FOLDER`/`SQL_UPSERT_THREAD` (`_sql_assistant_folders_sql.py`, `sql_assistant_folders.py`, `_sql_assistant_folders_mutations.py`), and added `scrub_sensitive_dict` payload scrubbing to `InMemorySseBrokerAdapter.publish` (`_presence_sse_broker.py`). **KEEP:** All existing `AD17-05` security matrices, `actor_email` preservation, and zero-`tests/unit/`-mirror guarantees remain intact.
- **Review Triage Log**:
| # | Lens | Location | Verdict | Route | Evidence |
|---|---|---|---|---|---|
| 1 | edge-case-hunter | `ecs_formatter.py:216-218` | `medium` | `patch` (patched) | Verified in `mask_secrets_processor`: `actor_email` non-string (`dict`/`list`) now scrubbed via `_scrub_value(val)`. |
| 2 | edge-case-hunter, arch-orcia | `ecs_formatter.py:172-177` | `low` | `patch` (patched) | Verified in `_scrub_pii_keyed_value`: already-redacted `REDACTED_PLACEHOLDER` preserved across multi-pass scrubbing. |
| 3 | edge-case-hunter, arch-orcia | `tracing.py:71-84` | `medium` | `patch` (patched) | Verified in `RedactingSpanExporter._clone_scrubbed_span`: `Link` attributes scrubbed via `_scrub_attrs`. |
| 4 | edge-case-hunter, arch-orcia | `_assistant_tool_guards.py:92-106` | `medium` | `patch` (patched) | Verified in `_evaluate_delegated_permissions`: case-insensitive `required_permission` & explicit `"admin"` scope enforced. |
| 5 | arch-orcia, verification-gap | `assistant_folders_and_sharing.py`, `_sql_assistant_folders_sql.py`, `sql_assistant_folders.py`, `_sql_assistant_folders_mutations.py` | `high` | `bad_plan` (fixed) | Added `WHERE ...workspace_id = EXCLUDED.workspace_id` to `SQL_UPSERT_FOLDER` & `SQL_UPSERT_THREAD` + `ResourceNotFoundError` when 0 rows return + PG-path matrix test. |
| 6 | arch-orcia, verification-gap | `executions_trace.py:155-296` vs `reflexive_runtime.py:84-97` | `high` | `defer` (logged) | Pre-existing route gap outside `AD17-05`'s domain-service scope (`L2`/`L3` N/A); appended to `epic-test-estate-optimization/deferred-work.md`. |
| 7 | arch-orcia | `_presence_sse_broker.py:86-109` | `medium` | `bad_plan` (fixed) | Scrubbed `payload` via `scrub_sensitive_dict` in `InMemorySseBrokerAdapter.publish` + verified in redaction matrix. |
| 8 | arch-orcia | `ecs_formatter.py:54-73` | `medium` | `patch` (patched) | Added dotted/camelCase PII key matching, 15-char IBAN & Corsican `2A`/`2B` NIR support, and eliminated 13-digit epoch-ms NIR false positives. |
| 9 | arch-orcia | `_assistant_tool_audit.py:179` | `low` | `patch` (patched) | Scrubbed `evidence_refs` items via `scrub_sensitive_text` and deduplicated `scrub_connector_secrets` pass. |
| 10 | verification-gap | `tracing.py:147,151` & `test_secret_pii_telemetry_redaction_matrix.py` | `medium` | `patch` (patched) | Added `configure_tracing(..., exporter_mode="console", set_global=False)` canary secret + PII export assertion on `capsys`. |
