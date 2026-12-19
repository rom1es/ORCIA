---
title: "Phase 0a HTTP CSP Headers and PiiScrubberPort Wiring"
type: feature
ticket: "1"
created: "2026-12-19"
status: "done"
baseline_revision: "dc3f4aa0de14a81c2524859cf2963f4e49986291" # pragma: allowlist secret
plan_conv_id: "a79dd30d-5a9b-4010-aece-db00ded6c63c"
route: "full"
route_source: "pinned"
risk: "high"
review: "thorough"
review_source: "pinned"
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 1
context:
  - docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md
  - infra/docker/nginx.conf
  - apps/api/src/orcia_api/main.py
  - apps/api/src/orcia_api/dependencies/assistant_tools.py
  - packages/orcia-core/src/orcia_core/gates/pii_scrubber.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_sanitization.py
  - packages/orcia-core/src/orcia_core/agents/governed_tool_router.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py
  - .agent_check/tmp/scout_pack-story-phase0-csp-headers-and-pii-scrubber-port.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, INV-1, INV-3, INV-4, INV-5, OKR-1

**Problem:** ORCIA emits zero enforcing HTTP CSP/security headers, lacks a hexagonal `PiiScrubberPort` for `AD-19` isolation between `orcia_core.agents` and `orcia_core.gates`, and Step E tool sanitization omits reversible PII pseudonymization (`[PII_*]`) and `pii_redacted_count` audit tracking.

**Approach:** Add baseline enforcing security headers (no `navigate-to 'none'`) in `nginx.conf` and pure ASGI FastAPI middleware; define `PiiScrubberPort` in `orcia_core/ports/` wired at the Composition Root with a resilient sync Redis vault; and integrate secret-first + `PiiScrubberPort` scrubbing in Step E with `pii_redacted_count` persisted in `audit_ledger` metadata.

## Boundaries & Constraints

**Always:** INV-1 (reuse existing `PiiReversibleScrubber`, `audit_ledger`, `GovernedAssistantToolRouter`), INV-3 (`lint-imports = 0`, zero `orcia_core.agents` -> `orcia_core.gates` imports, files `<= 400` L), INV-4 (PREREQ-26.1..3 closure), INV-5 (`diff-cover >= 80%`, Tier-1 branch coverage `>= 80%`, socket-hermetic `L1a`).

**Never:** Do not include `navigate-to` in CSP headers; never pass async `aioredis` client to sync `PiiTokenVaultBackendPort`; never store raw secrets in `pii:vault:run:<turn_id>`; never rehydrate `[PII_*]` tokens in tool payloads (`C2`/`C3`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | Baseline HTTP headers | FastAPI `/api/v1/health`, `/ready`, error response, `nginx.conf` | All 4 headers present (`always` in nginx); zero `navigate-to` | Route override via `setdefault` preserved |
| REQ-02 | Hexagonal DI & DAG | `get_governed_assistant_tool_router(req)` + `lint-imports` | `PiiReversibleScrubber` injected; `lint-imports = 0` | Sync Redis failure falls back to in-memory vault |
| REQ-03 | Step E PII + secret scrub | Tool output with email, IBAN, SSN, phone, API secret | Secrets -> `[REDACTED_SECRET]` (not in vault); PII -> `[PII_*]`; `pii_redacted_count >= 4` in `audit_ledger` | `pii_scrubber=None` preserves legacy behavior |

</frozen-after-approval>

## Code Map

See `.agent_check/tmp/scout_pack-story-phase0-csp-headers-and-pii-scrubber-port.md` for full symbol manifest.
- `infra/docker/nginx.conf` — server-level baseline security headers (`always`).
- `apps/api/src/orcia_api/middleware/security_headers.py` (new) & `main.py` — pure ASGI `SecurityHeadersMiddleware`.
- `packages/orcia-core/src/orcia_core/ports/pii_scrubber_port.py` (new) & `ports/__init__.py` — hexagonal port contracts.
- `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py` — implements `PiiScrubberPort`.
- `apps/api/src/orcia_api/dependencies/assistant_tools.py` — resilient sync Redis vault & DI wiring.
- `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py` & `logging.py` — `scrub_secrets_only_*` & `[PII_*]` preservation.
- `packages/orcia-core/src/orcia_core/agents/{_assistant_tool_sanitization,_assistant_tool_audit,governed_tool_router}.py` — Step E integration.
- `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py` — `pii_redacted_count` field.

## Tasks & Acceptance

**Execution:**
- [x] `infra/docker/nginx.conf`, `apps/api/src/orcia_api/middleware/security_headers.py`, `middleware/__init__.py`, `main.py` — add baseline security headers (no `navigate-to`).
- [x] `packages/orcia-core/src/orcia_core/ports/pii_scrubber_port.py`, `ports/__init__.py`, `gates/pii_scrubber.py`, `apps/api/src/orcia_api/dependencies/assistant_tools.py` — define and wire `PiiScrubberPort`.
- [x] `observability/_internal/ecs_formatter.py`, `observability/logging.py`, `ports/assistant_tool_executor_port.py`, `agents/_assistant_tool_sanitization.py`, `agents/_assistant_tool_audit.py`, `agents/governed_tool_router.py` — Step E secret-first + PII scrub & audit metadata.
- [x] Extend `tests/unit/test_assistant_workspace_guards_and_sanitization.py`, create `tests/unit/test_ad26_phase0a_csp_and_pii_port.py`, extend `tests/integration/api/test_story_26_6b_tool_router_audit_outbox_postgres18.py`.

**Acceptance Criteria:**
- REQ-01: WHEN FastAPI responds or `nginx.conf` is parsed, all 4 headers exist without `navigate-to`.
- REQ-02: WHEN `lint-imports` runs and DI builds the router, `0` DAG violations occur and `PiiReversibleScrubber` implements `PiiScrubberPort`.
- REQ-03: WHEN Step E sanitizes a tool payload with PII + secrets, secrets are masked before PII vaulting, PII becomes un-rehydrated `[PII_*]` tokens, and `audit_ledger` metadata records `pii_redacted_count`.

## Implementation Notes

- All 3 `AD-26` prerequisites (`PREREQ-26.1..26.3`) implemented without `navigate-to` in CSP headers.
- `lint-imports`: 5 kept, 0 broken (`1037` files, `7739` dependencies).
- Removed 2 pre-existing unused `# type: ignore[union-attr]` comments in `tests/integration/api/test_story_26_6b_tool_router_audit_outbox_postgres18.py`.

## Plan Change Log

## Review Triage Log

Pass 1 (`thorough`: `arch-orcia` pro, `edge-case-hunter` flash blind, `verification-gap` flash):
- **Fixed (High)**: Added `socket_connect_timeout=0.5`, `socket_timeout=0.5`, `retry_on_timeout=False` on sync Redis vault client; skipped `_save_token_map` when no new tokens are added (`pii_scrubber.py`).
- **Fixed (Medium)**: Added `close()` on `_ResilientSyncRedisPiiVault` + shutdown hook in `_lifespan_infra.py`; guarded `json.loads` with `(ValueError, TypeError)` and added TTL eviction on `_memory_vault` (`pii_scrubber.py`); relaxed `_PII_TOKEN_RE` to preserve delimiter-separated `[PII_*]` token-only lists (`ecs_formatter.py`); replaced `"default"` fallback with `uuid4().hex` (`_assistant_tool_sanitization.py`).
- **Fixed (Verification Gaps #1–6)**: Expanded L1a and L2 assertions for barrel re-exports, async-vs-sync Redis DI guard + `from_url` failure fallback, corrupt JSON + degraded memory vault, `C2`/`C3` non-rehydration spy, `DEDUPLICATED` output + L2 Redis TTL/replay, non-zero `_finalize_denied` `pii_redacted_count`, nested dict/list/`SecretRef`/scalar/secret-in-PII-key scrubbing, `run_id` whitespace fallback, non-HTTP ASGI pass-through, SSE headers, and nginx CSP directives.
- **Deferred/Accepted**: Keep exact Redis key `pii:vault:run:<turn_id>` per `REQ-03`; keep `default-src 'none'` on FastAPI baseline (`setdefault` allows `/docs` or `/plugin-assets/*` override); `test_story_26_6b_tool_router_audit_outbox_postgres18.py` was pre-existing >400L (`tests/**` warn-only); atomic Redis `HSETNX` and late Redis attach remain follow-ups.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | `Create` | `tests/unit/test_ad26_phase0a_csp_and_pii_port.py` | Socket-hermetic FastAPI header/override/SSE assertions, `nginx.conf` directive checks, `PiiScrubberPort` contract/re-exports, resilient sync Redis vault & `from_url` fallback, Step E `EXECUTED`/`DEDUPLICATED`/`DENIED` + `C2`/`C3` non-rehydration spy (`REQ-01..03`, `INV-1,3,5`). |
| L1b | `Extend` | `tests/unit/test_assistant_workspace_guards_and_sanitization.py` | Secret-first ordering, nested dict/list/`SecretRef`/scalar/secret-in-PII-key scrubbing, multi-token `[PII_*]` preservation, `run_id` whitespace fallback (`REQ-03`, `INV-3,5`). |
| L2 | `Extend` | `tests/integration/api/test_story_26_6b_tool_router_audit_outbox_postgres18.py` | Real PG18 `audit_ledger.metadata_jsonb` `pii_redacted_count >= 4` + real Redis 7.4 `pii:vault:run:<turn_id>` TTL & zero-secret check + Redis-backed `DEDUPLICATED` replay (`REQ-02, REQ-03`, `INV-1,5`). |
| L3 | `N/A` | — | No API contract / OpenAPI schema or frontend route/DTO changes (`web`, `connectors` untouched). |
| L4 | `N/A` | — | No LLM prompt, cassette, or model evaluation behavior changed (pure header + deterministic PII scrubber wiring). |
| Security | `Extend` | `tests/security/test_story_26_10_assistant_security_redteam.py` | Re-executed existing assistant red-team matrix verifying zero regression on secret/injection sanitization alongside `AD-19` AST check in `test_ad26_phase0a_csp_and_pii_port.py` (`INV-3,4`). |
| L5 | `N/A` | — | No Tier 2 Webview or UI rendering shipped in Phase 0a (Playwright header checks deferred to Story 4 per `AD-26`). |

**Commands:**
- `.venv/bin/pytest tests/unit/test_ad26_phase0a_csp_and_pii_port.py tests/unit/test_assistant_workspace_guards_and_sanitization.py tests/unit/test_story_4_2_agentic_gates_and_secrets.py tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py tests/unit/test_story_26_6b_security_and_composition_root.py tests/security/test_story_26_10_assistant_security_redteam.py` -- expected: PASS
- `.venv/bin/pytest tests/integration/api/test_story_26_6b_tool_router_audit_outbox_postgres18.py` -- expected: PASS
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id story-phase0-csp-headers-and-pii-scrubber-port` -- expected: PASS
- `.venv/bin/python scripts/agent_check.py close-story --story-id story-phase0-csp-headers-and-pii-scrubber-port --base dc3f4aa0de14a81c2524859cf2963f4e49986291` -- expected: PASS
