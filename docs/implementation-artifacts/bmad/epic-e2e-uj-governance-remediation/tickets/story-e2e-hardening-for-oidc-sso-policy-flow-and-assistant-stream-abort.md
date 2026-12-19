---
id: 6
type: story
title: "E2E Hardening for OIDC SSO Policy Flow and Assistant Stream Abort"
parent: "epic-e2e-uj-governance-remediation"
covers: [REQ-11, REQ-12]
okrs: [OKR-4]
invariants: [INV-1, INV-4]
context:
  - apps/web/e2e/02-assistant-streaming-and-folders.spec.ts
  - apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts
  - apps/web/e2e/support/localLlmCassetteServer.ts
  - apps/web/e2e/support/authAndOrgHelpers.ts
after: [1, 2]
refined: true
hitl: false
risk: medium
---

# E2E Hardening for OIDC SSO Policy Flow and Assistant Stream Abort

## Description

Closes the two partial-depth E2E blind spots identified inside existing `runtime` capabilities: adds a deterministic local loopback OIDC SSO policy/flow test in `14-auth-2fa-account-and-profile.spec.ts` (`CAP-001`/`UJ-13`), and adds a deterministic slow-chunk SSE Stop/Abort button test verifying turn abort persistence and Lock V5 release in `02-assistant-streaming-and-folders.spec.ts` (`CAP-075`/`UJ-17`).

## Requirements

- **REQ-11 (OKR-4) — OIDC SSO Policy & Flow E2E:** `14-auth-2fa-account-and-profile.spec.ts` shall exercise switching to `OIDC` against a deterministic local loopback OIDC stub, exclusive local-login lockout, callback session issuance, and safe switch-back to `LOCAL` across cold F5.
- **REQ-12 (OKR-4) — Assistant Stop/Abort SSE Streaming E2E:** `02-assistant-streaming-and-folders.spec.ts` and `localLlmCassetteServer.ts` shall support slow-chunk SSE mode, click Stop mid-stream, verify aborted turn persistence in PG18, confirm Lock V5 release, and verify a follow-up turn succeeds cleanly after cold F5.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-4` (File Size, DAG & No-Padding Discipline).
- Zero external IdP calls or live LLM traffic; local loopback OIDC stub and cassette server only.
- Keep all modified spec and support files `<= 400` lines (extract a small local OIDC stub helper into `apps/web/e2e/support/` if needed).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-11 | Switch auth policy to `OIDC` pointing to local loopback discovery/token stub | Local password login rejected/locked out (`403` / disabled form); OIDC callback issues session; switch-back to `LOCAL` persists across cold F5 | Playwright E2E (`14`) |
| REQ-12a | Send Assistant prompt with slow-chunk SSE cassette active and click **Stop** mid-stream | Stream halts promptly in UI; turn recorded as aborted/partial in PG18 | Playwright E2E (`02`) + PG18 assertion |
| REQ-12b | Send a follow-up Assistant turn immediately and after cold F5 | No stale Lock V5 deadlock; follow-up turn streams and completes normally | Playwright E2E (`02`) |

Verify: Targeted Playwright runs on `02-assistant-streaming-and-folders.spec.ts` and `14-auth-2fa-account-and-profile.spec.ts`, plus `.venv/bin/python scripts/agent_check.py gate --profile pre-merge`, exit `0`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/epic-e2e-uj-governance-remediation.md`
- auth spec — `apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts`
- assistant spec — `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts`
- cassette — `apps/web/e2e/support/localLlmCassetteServer.ts`

## Notes

- Remember to ensure the OIDC stub cleans up its loopback port in `finally` / `test.afterEach` so repeated or parallel runs never collide.
