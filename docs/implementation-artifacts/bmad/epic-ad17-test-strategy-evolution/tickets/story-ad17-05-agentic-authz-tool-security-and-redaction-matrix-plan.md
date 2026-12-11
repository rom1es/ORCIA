---
title: 'AD17-05: Build canonical Agent Authorization, Tool Execution, Redaction, and Cross-Tenant Memory security matrix'
type: feature
ticket: 5
created: '2026-12-10'
status: done
baseline_revision: 'd66290b8e8264e8f21a8c8ccd45f7dbd22ae3756'  # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 1
context:
  - packages/orcia-core/src/orcia_core/agents/governed_tool_router.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py
  - packages/orcia-core/src/orcia_core/agents/_runtime_delegation.py
  - packages/orcia-core/src/orcia_core/permissions/broker.py
  - tests/security/test_story_26_10_assistant_security_redteam.py
  - tests/security/test_story_26_1_assistant_security_hardening.py
  - tests/evals/test_assistant_tool_output_injection.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-11, REQ-12, INV-1, INV-4, OKR-2

**Problem:** Agentic security checks are fragmented across legacy story tests, and production code exposes real gaps in runtime requester-delegation intersection, OpenTelemetry span redaction, PII scrubbing across structured logs/async outbox/SSE events, sub-agent scratchpad neutralization, and cross-tenant folder/session memory isolation.

**Approach:** Close the verified runtime authorization, redaction, and tenant-memory gaps with minimal backwards-compatible fixes, and codify two canonical parametrized matrices under `tests/security/` without mirroring into `tests/unit/`.

## Boundaries & Constraints

**Always:** `INV-1` (Strict Anti-Bloat Guardrails: `<= 5` mocks target, `> 10` forbidden, zero no-assertion/padding tests), `INV-4` (Existing L1-L5 Directory Taxonomy: canonical security matrices strictly in `tests/security/` with `@pytest.mark.security` and `@pytest.mark.story("AD17-05")`); keep each file `<= 350` lines; maintain `diff-cover >= 80%`, Tier-1 branch coverage `>= 80%`, and `evals+security+contract+conformance` budget `<= 45s`.

**Never:** Never mirror payload/role security matrices into `tests/unit/`; never delete assertions from `tests/security/test_story_26_10_assistant_security_redteam.py`; never add live LLM calls (`AD17-06`, ref `6`) or PG18/Redis container resilience tests (`AD17-04`, ref `4`); never break `actor_email` audit attribution in `AuditLedgerOutboxSubscriber` or default `AssistantToolExecutionRequest.user_role` behavior.

## I/O & Edge-Case Matrix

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

</frozen-after-approval>

## Code Map

- `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py` (L114-136) -- Add optional `delegated_permissions: frozenset[str] | None = None` to `AssistantToolExecutionRequest`.
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py` (L102-204) -- Enforce requester ∩ `delegated_permissions` intersection in `evaluate_permission_broker_step` after requester/workspace checks.
- `packages/orcia-core/src/orcia_core/agents/_runtime_delegation.py` (L39-92) -- Scrub `child_snap.final_markdown` via `neutralize_untrusted_text` before writing `sub_agent_result` to `snapshot.scratchpad`.
- `packages/orcia-core/src/orcia_core/agents/reflexive_runtime.py` (L84-91) -- Add optional `workspace_id: str | None = None` filter to `get_session_snapshot`.
- `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py` (L15-181) -- Add `REDACTED_PII_PLACEHOLDER`, inline/key PII scrubbing (`IBAN`, `SSN/NIR`, card, phone, email, `CANARY_PII_*`) while exempting `actor_email` from PII-only redaction in `scrub_sensitive_dict`.
- `packages/orcia-core/src/orcia_core/observability/tracing.py` (L42-99) -- Add `RedactingSpanExporter` cloning `ReadableSpan` with scrubbed attributes, events, and status description; wire in `configure_tracing`.
- `packages/orcia-core/src/orcia_core/orchestration/_redis_sse_broker.py` (L29-46, L85-109) -- Scrub SSE `payload` via `scrub_sensitive_dict` in `_build_envelope` and `serialize_sse_envelope`.
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py` (L141-163) -- Scrub `approval_proposal` dict in `build_tool_sse_events`.
- `apps/worker/src/orcia_worker/outbox_relay.py` (L78-105) -- Sanitize `DomainEvent.payload` via `dataclasses.replace(event, payload=scrub_sensitive_dict(dict(event.payload)))` in `OutboxEventBus.publish_idempotent` / `publish_idempotent_async`.
- `packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py` (L80-115), `_assistant_folders_sync.py` (L115-120), `_internal/_sql_assistant_folders_sql.py` (L7-59), `_internal/sql_assistant_folders.py` (L70-106), & `_internal/_sql_assistant_folders_mutations.py` (L56-77) -- Reject cross-workspace `folder_id`/`thread_id` upsert/update/thread attachment with `ResourceNotFoundError` (including PG18 `ON CONFLICT ... WHERE workspace_id = EXCLUDED.workspace_id`).
- `packages/orcia-core/src/orcia_core/orchestration/_presence_sse_broker.py` (L86-110) -- Scrub SSE `payload` via `scrub_sensitive_dict` in `InMemorySseBrokerAdapter.publish`.
- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` (create) -- Canonical `REQ-11` + `REQ-12` (injection & cross-tenant memory) parametrized matrix (`<= 350` L).
- `tests/security/test_secret_pii_telemetry_redaction_matrix.py` (create) -- Canonical `REQ-12` secret & PII redaction matrix across logs, OTel spans, outbox, and SSE (`<= 300` L).
- Do NOT modify: `tests/security/test_story_26_10_assistant_security_redteam.py`, `tests/unit/` (no mirrors).

## Tasks & Acceptance

**Execution:**
- [x] Write TLR §1–§2 (`docs/implementation-artifacts/tech-lead-reports/2026-12-10-story-ad17-05-agentic-authz-tool-security-and-redaction-matrix-tech-lead-report.md`) pre-edit per `R-CORE-11`.
- [x] `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py` & `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py` -- Add `delegated_permissions` field and enforce requester ∩ delegation intersection -- Closes runtime delegation narrowing gap (`REQ-11`).
- [x] `packages/orcia-core/src/orcia_core/agents/_runtime_delegation.py` & `reflexive_runtime.py` & `orchestration/{assistant_folders_and_sharing.py,_assistant_folders_sync.py}` -- Scrub delegated scratchpad excerpts and enforce workspace isolation on folder updates, thread attachment, and reflexive session reads -- Closes cross-tenant memory & injection gaps (`REQ-12`).
- [x] `packages/orcia-core/src/orcia_core/observability/{_internal/ecs_formatter.py,tracing.py}` & `orchestration/_redis_sse_broker.py` & `agents/_assistant_tool_audit.py` & `apps/worker/src/orcia_worker/outbox_relay.py` -- Add PII redaction, `RedactingSpanExporter`, and outbox/SSE payload scrubbing -- Closes 3-channel telemetry redaction gaps (`REQ-12`).
- [x] `tests/security/test_agent_authorization_and_tool_execution_matrix.py` -- Create canonical `@pytest.mark.security` matrix covering `REQ-11` and `REQ-12` (injection + cross-tenant memory) -- Single Canonical Layer (`INV-1`, `INV-4`).
- [x] `tests/security/test_secret_pii_telemetry_redaction_matrix.py` -- Create canonical `@pytest.mark.security` matrix covering `REQ-12` secret/PII redaction across logs, OTel spans, outbox, and SSE -- Single Canonical Layer (`INV-1`, `INV-4`).
- [x] Finalize TLR §3 and verify all gates (`static`, `full`, `budget`, `lint_tests.py`, `check_implementation_docs.py`).

**Acceptance Criteria:**
- REQ-11: WHEN an agent invokes governed tools with unauthorized identity, narrowed `delegated_permissions`, missing approval gate, or `service_principal`/nested delegation escalation, the system shall block execution with canonical error codes and zero side effects.
- REQ-12: WHEN untrusted tool outputs carry injection payloads, telemetry emits secrets/PII across logs/OTel spans/outbox/SSE, or Tenant B targets Tenant A memory/scratchpad/folders/idempotency/vault keys, the system shall neutralize injections, emit zero raw secrets or PII, and isolate Tenant A state.
- INV-1 / INV-4 / OKR-2: WHEN `scripts/lint_tests.py`, `scripts/agent_check.py full`, and `scripts/agent_check.py budget` run, the system shall report `0` anti-bloat violations, `diff-cover >= 80%`, Tier-1 branch `>= 80%`, and `evals+security+contract+conformance <= 45s`.

## Implementation Notes

## Plan Change Log

- **Review loop 1 (`bad_plan` Findings #5 & #7):** Added PG18 `WHERE <table_name>.workspace_id = EXCLUDED.workspace_id` conflict predicates + `ResourceNotFoundError` on 0-row return in `SQL_UPSERT_FOLDER`/`SQL_UPSERT_THREAD` (`_sql_assistant_folders_sql.py`, `sql_assistant_folders.py`, `_sql_assistant_folders_mutations.py`), and added `scrub_sensitive_dict` payload scrubbing to `InMemorySseBrokerAdapter.publish` (`_presence_sse_broker.py`). **KEEP:** All existing `AD17-05` security matrices, `actor_email` preservation, and zero-`tests/unit/`-mirror guarantees remain intact.

## Review Triage Log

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

## Design Notes

- **Requester ∩ Delegation Intersection:** Evaluate requester role/workspace/ACL checks first so `delegated_permissions` can only narrow—never widen—access. When `delegated_permissions is not None`, require `"execute"` or `"admin"` for non-read-only/`required_permission == "execute"` tools and `{"read","execute","admin"}` for read tools; otherwise return `ERR_DELEGATION_SCOPE_EXCEEDED`. Never treat default `request.user_role == "OBSERVER"` as narrowing when `request.user_identity` is supplied.
- **OTel `RedactingSpanExporter`:** Wrap `SpanExporter` (`export(spans)`), cloning each `ReadableSpan` via its public constructor with scrubbed `attributes`, `events` (`Event(name=scrub_sensitive_text(e.name), attributes=scrub_sensitive_dict(...), timestamp=e.timestamp)`), and `status` (`Status(s.status_code, scrub_sensitive_text(s.description))`). Wire in `configure_tracing` for `otlp` and `console` modes and export `RedactingSpanExporter` for deterministic `InMemorySpanExporter` tests.
- **PII Scrubbing vs. `actor_email`:** Redact IBAN, French NIR / US SSN, credit card PANs (4-group `4xxx`/`51-55xx`/`34|37xx`/`6011`), phone numbers, emails, and `CANARY_PII_*` to `[REDACTED_PII]` in `scrub_sensitive_text` and PII keys in `scrub_sensitive_dict`. Exempt key `"actor_email"` from PII-only redaction (still applying secret scrubbing) so `AuditLedgerOutboxSubscriber` preserves audit attribution. Note `agent_uri` versions (`@1.0.0`) do not match email regex (`\.[A-Za-z]{2,}`).
- **Outbox & SSE Sanitization:** In `OutboxEventBus.publish_idempotent` and `publish_idempotent_async`, replace `event` once with `dataclasses.replace(event, payload=scrub_sensitive_dict(dict(event.payload)))` before dispatching to subscribers. In `RedisSseBrokerAdapter`, scrub `payload` in `_build_envelope` and `serialize_sse_envelope`.

## Verification

### AD-17 Test Delta

| AD-17 Layer | Status | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `N/A` | — | Security matrices belong canonically in `tests/security/` (`INV-4`); zero `unit/` mirrors | `N/A` |
| **L1b — TS / Vitest** | `N/A` | — | Backend Python agent runtime & telemetry redaction scope only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | Verified via domain services + `InMemory*` fakes in `tests/security/` (no SQL schema change) | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No OpenAPI route/schema change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | Tool-output injection matrix stays in `tests/security/`; live evals in `AD17-06` | `N/A` |
| **Security / Red-Team** | `Create` | `tests/security/test_agent_authorization_and_tool_execution_matrix.py`, `tests/security/test_secret_pii_telemetry_redaction_matrix.py` | Runtime tool authz/delegation, V5/human-anchor gates, confused deputy, injection, 3-channel secret/PII redaction, cross-tenant memory isolation | `@pytest.mark.security`, `@pytest.mark.story("AD17-05")`, `<= 5` mocks, `<= 45s` budget |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow change | `N/A` |

**Commands:**
- `.venv/bin/pytest tests/security/test_agent_authorization_and_tool_execution_matrix.py tests/security/test_secret_pii_telemetry_redaction_matrix.py -m security --no-cov -q` -- expected: all cases pass in `< 5s`
- `.venv/bin/pytest tests/security/ -m security --no-cov -q` -- expected: `0` failures, `<= 45s`
- `.venv/bin/python scripts/lint_tests.py` -- expected: exit `0`, `0` violations
- `.venv/bin/python scripts/agent_check.py static` -- expected: exit `0`
- `.venv/bin/python scripts/agent_check.py full --base-rev d66290b8e8264e8f21a8c8ccd45f7dbd22ae3756 --skip-docs-site` -- expected: exit `0`, `diff-cover >= 80%`, Tier-1 branch `>= 80%`
- `.venv/bin/python scripts/agent_check.py budget` -- expected: `evals+security+contract+conformance <= 45s`
- `.venv/bin/python scripts/check_implementation_docs.py` -- expected: exit `0`
