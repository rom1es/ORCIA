---
id: 1
type: story
title: "Phase 0a HTTP CSP Headers and PiiScrubberPort Wiring"
parent: "epic-ad26-assistant-plugins-webview"
covers: [REQ-01, REQ-02, REQ-03]
okrs: [OKR-1]
invariants: [INV-1, INV-3, INV-4, INV-5]
context:
  - docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md
  - infra/docker/nginx.conf
  - apps/api/src/orcia_api/main.py
  - apps/api/src/orcia_api/dependencies/assistant_tools.py
  - packages/orcia-core/src/orcia_core/gates/pii_scrubber.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_sanitization.py
  - packages/orcia-core/src/orcia_core/agents/governed_tool_router.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py
after: []
refined: true
hitl: false
risk: high
---

# Phase 0a HTTP CSP Headers and PiiScrubberPort Wiring

## Description

Closes the first three mandatory `AD-26` prerequisites (`PREREQ-26.1`, `PREREQ-26.2`, `PREREQ-26.3`) before any Tier 2 Webview ships. Adds baseline enforcing HTTP security headers (`Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`, `Permissions-Policy`) in `nginx.conf` and FastAPI, introduces a hexagonal `PiiScrubberPort` in `orcia_core/ports/` wired at the Composition Root to preserve `AD-19` domain isolation, and integrates `PiiReversibleScrubber` into Assistant tool sanitization alongside existing secret scrubbing with `pii_redacted_count` persisted in `audit_ledger` metadata.

## Requirements

- **REQ-01 (OKR-1) — `PREREQ-26.1` HTTP CSP & Security Headers:** Configure enforcing baseline `Content-Security-Policy` (without `navigate-to 'none'`), `X-Frame-Options`, `X-Content-Type-Options: nosniff`, and restrictive `Permissions-Policy` in `infra/docker/nginx.conf` and FastAPI middleware in `apps/api/src/orcia_api/main.py`.
- **REQ-02 (OKR-1) — `PREREQ-26.2` Hexagonal `PiiScrubberPort`:** Define `PiiScrubberPort` in `packages/orcia-core/src/orcia_core/ports/` and inject `PiiReversibleScrubber` inside `apps/api/src/orcia_api/dependencies/assistant_tools.py` with zero cross-domain `orcia_core.agents` -> `orcia_core.gates` imports.
- **REQ-03 (OKR-1) — `PREREQ-26.3` Assistant Tool/Webview PII Scrubbing:** Invoke `PiiScrubberPort` inside `_assistant_tool_sanitization.py` and `governed_tool_router.py` Step E alongside `scrub_connector_secrets` / `scrub_sensitive_text`, replacing emails, IBANs, SSNs, and phones with `[PII_*]` tokens scoped to `turn_id` (`pii:vault:run:<turn_id>`) and recording `pii_redacted_count` in `audit_ledger` metadata.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-3`, `INV-4`, `INV-5`.
- Preserve `lint-imports = 0` violations (`AD-19`); `orcia_core.agents` must depend only on `PiiScrubberPort`, never on `orcia_core.gates.pii_scrubber`.
- Do not break existing SPA assets, SSE streams, or Vite dev proxy with overly broad or malformed CSP headers.
- Keep all new and edited files `<= 400` lines and keep `L1a` unit tests socket-hermetic.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | Given FastAPI HTTP responses and nginx config, when headers are inspected, then CSP, `X-Frame-Options`, `X-Content-Type-Options`, and `Permissions-Policy` are present without `navigate-to 'none'` | All 4 baseline headers present; zero `navigate-to` directive | `L1a` API header test + nginx config assertion |
| REQ-02 | Given `PiiScrubberPort` wired in `dependencies/assistant_tools.py`, when `lint-imports` runs, then zero hexagonal DAG violations occur | `lint-imports` exits `0`; DI supplies `PiiReversibleScrubber` | `lint-imports` + DI unit test |
| REQ-03 | Given a tool output containing email, IBAN, SSN, phone, and API secret, when Step E executes in `GovernedAssistantToolRouter`, then secrets are scrubbed, PII becomes `[PII_*]` tokens, and `pii_redacted_count` is logged | No raw PII/secret in returned payload; `audit_ledger` metadata contains `pii_redacted_count >= 4` | `L1a` unit test + `L2` PG18/Redis test if vault path changed |

Verify: AD-17 impacted layers: `core`, `api`, `infra` (`nginx.conf`). Web/connectors: N/A. Run `.venv/bin/python scripts/agent_check.py impact` and targeted `pytest` suites with `lint-imports` and `diff-cover >= 80%`.

## References

- adr — `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md`, Rules 3, 6 & `PREREQ-26.1..3`
- pii — `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py`, `PiiReversibleScrubber`
- router — `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py`, Step E sanitization

## Notes

- Planned new files (intentionally omitted from `context:` until created): `packages/orcia-core/src/orcia_core/ports/pii_scrubber_port.py` and targeted unit test files.
- High-risk note: ensure `C2`/`C3` sovereignty handling keeps pseudonymized `[PII_*]` tokens un-rehydrated in tool payloads intended for Tier 2 Webviews.
