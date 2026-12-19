---
title: 'E2E Depth Hardening for Single Spec User Journeys UJ2 and UJ15'
type: feature
ticket: '7'
created: '2026-12-19'
status: done
baseline_revision: '62309c5c5e834a88e06cc699206a713ab578be72'  # pragma: allowlist secret
route: full
route_source: pinned
risk: low
review: quick
review_source: pinned
context:
  - apps/web/e2e/support/localLlmCassetteServer.ts
  - apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts
  - apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-13, REQ-14, OKR-4, INV-1, INV-2, INV-4

**Problem:** Two single-spec User Journeys required depth hardening: (1) `UJ-15` in spec `16` covered `GITLAB` only (plus `GITHUB` in spec `32`), leaving `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` persistence and write-only secret masking uncovered in E2E; (2) `UJ-2` in spec `19` needed an audit to confirm whether What-If challenge creation, impact artifact persistence, and targeted step-N replay are genuinely exercised through the UI without API-only shortcuts.

**Approach:**
1. Add typed `registerEnterpriseConnectorViaUi` helper to `apps/web/e2e/support/localLlmCassetteServer.ts` (keeping `registerGitLabConnectorAndAssertBadge` untouched).
2. Extend spec `16` with one concise test covering `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` creation via UI, cold F5 reload, API/DOM write-only secret masking, and PG18 `enterprise_connectors` ciphertext-at-rest verification (`<= 400 L`).
3. **UJ-2 Audit Verdict (`19-orchestration-whatif-replay-and-gates.spec.ts`):** Test #1 already drives Human Anchor signing, What-If challenge input/submit, and step-N replay through real Cockpit UI components (`CockpitHumanLedGovernanceSection`, `CockpitUpstreamChallengePanel` / `UpstreamChallengeRewindModal`); only test fixture run instantiation uses `POST /api/v1/orchestration/runs/instantiate`. **Do NOT duplicate spec `19`** (`[R-CORE-02]`, `INV-4`). Fix 3 confirmed assertion/race gaps in-place: (a) wait for live `POST .../challenge/preview` and verify server-computed summary & non-empty invalidated steps/sections, (b) serialize `POST .../challenge` submit + feedback before clicking replay + verify `POST .../replay` and feedback, and (c) assert `blackboard_snapshots` active step and `upstream_challenges` `status='REPLAYED'`, `translated_summary`, and non-empty `invalidated_steps_jsonb`/`invalidated_sections_jsonb`.

## Boundaries & Constraints

- **Always:** `INV-1` (`$0` deterministic hermetic E2E), `INV-2` (strict line-1 `@uj`/`@cap` header parity, write-only secret masking), `INV-4` (`<= 400 L` per file, zero redundant spec duplication).
- **Never:** External network calls, production code edits, new SQL tables, or committing before user review.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / Condition | Expected Output / Behavior |
| --- | --- | --- | --- |
| REQ-13 | Multi-provider connectors (`UJ-15`) | Register `JIRA`, `CONFLUENCE`, `SMTP_MAIL` via UI; cold F5 reload | `201`, `SMTP_MAIL` auth locked to `SERVICE_SECRET` (1 option), secrets cleared & never returned in DOM/API/plaintext DB, fingerprints & rows survive cold F5 in PG18 `enterprise_connectors` |
| REQ-14 | What-If challenge & replay UI (`UJ-2`) | Fill reason, submit challenge, trigger step-N replay via Cockpit UI; cold F5 | Live `POST .../challenge/preview` updates summary & invalidated sets, sequential `challenge` -> `replay` (`200`), stale banner shown, PG18 `upstream_challenges` has `status='REPLAYED'` with persisted impact JSONB and `blackboard_snapshots` `ACTIVE` |

</frozen-after-approval>

## Code Map

- `apps/web/e2e/support/localLlmCassetteServer.ts` (`262 L`) — `registerEnterpriseConnectorViaUi` helper.
- `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts` (`399 L`) — `REQ-13` `JIRA`/`CONFLUENCE`/`SMTP_MAIL` persistence & write-only secret masking test.
- `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` (`368 L`) — `REQ-14` hardened live What-If preview, serialized submit->replay, and deepened PG18 assertions.

## Tasks & Acceptance

- [x] `apps/web/e2e/support/localLlmCassetteServer.ts` — add `registerEnterpriseConnectorViaUi` helper (`262 L`).
- [x] `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts` — add `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` cold-F5 & write-only masking test (`399 L`, line-1 header preserved).
- [x] `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` — fix 3 confirmed `UJ-2` assertion/race gaps in-place without duplicating spec (`368 L`, line-1 header preserved).
- [x] Verify parity/SQL audits (`15 passed`), targeted Playwright specs `16` & `19` (`7 passed`), quick flash review, `gate --profile pre-merge`, TLR generation, and `pnpm site:sync`/`site:check`.

## Review Triage Log

- **Pass 1 (`quick`, `flash`) — `0` P0/P1/P2 findings (`3` non-blocking P3 observations):**
  - `low` (deferred): `res.url().endsWith("/challenge")` in spec `19` is safe today (no query string appended by `CockpitUpstreamChallengePanel`), though `new URL(res.url()).pathname.endsWith("/challenge")` would be query-string-safe if params are added later.
  - `low` (deferred): Mount `useEffect` fires an initial `POST .../challenge/preview`; `toContainText(challengeReason)` already guards against matching the initial preview response.
  - `low` (deferred): Spec `16` sits at `399 L` (`<= 400 L` satisfied); future additions should consolidate or extract helpers.
  - `verified clean`: `INV-1` (`$0` `.e2e.internal` hermetic), `INV-2` (line-1 `@uj`/`@cap` parity, `pragma: allowlist secret` on all 3 literals, DOM/API/input/PG18 write-only masking), `INV-4` (no duplicate specs, parameterized SQL on allowed domain tables).

## Verification

- `wc -l`: spec `16` = `399 L`, spec `19` = `368 L`, `localLlmCassetteServer.ts` = `262 L` (all `<= 400 L`).
- Unit parity & SQL coverage audit (`test_e2e_sql_coverage_audit.py`, `test_uj_e2e_coverage_gate.py`, `test_uj_prd_experience_consistency.py`): `15 passed`.
- Playwright `desktop-cockpit` (`16-ai-models-reindex-connectors-and-broker.spec.ts` + `19-orchestration-whatif-replay-and-gates.spec.ts`): `7 passed (1.5m)`.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
| --- | --- | --- | --- |
| **L1a — Python Unit** | N/A | — | No Python production or unit test code changed; existing parity/SQL audits (`test_e2e_sql_coverage_audit.py`, `test_uj_e2e_coverage_gate.py`, `test_uj_prd_experience_consistency.py`) passed (`15 passed`). |
| **L1b — TS/Vitest** | N/A | — | No frontend runtime source code changed; Story 7 hardens E2E specs and E2E support helpers only. |
| **L2 — PG18/Redis/S3** | N/A | — | Persistence for `enterprise_connectors`, `blackboard_snapshots`, and `upstream_challenges` is exercised directly against real ephemeral PG18 in L5 specs `16` and `19`. |
| **L3 — Contract** | N/A | — | No OpenAPI schema or backend contract changes; existing `/api/v1/settings/connectors` and `/api/v1/orchestration/runs/*/challenge*`/`replay` contracts are verified live. |
| **L4 — Evals ($0)** | N/A | — | No LLM prompts or eval datasets modified; specs remain `$0` deterministic. |
| **Security/Red-Team** | N/A | — | Write-only secret masking (DOM, API response, cleared input, ciphertext-at-rest without plaintext substring in PG18) is verified for `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` in spec `16`. |
| **L5 — Playwright E2E** | Extend | `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts`, `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts`, `apps/web/e2e/support/localLlmCassetteServer.ts` | Covers `REQ-13` (`JIRA`, `CONFLUENCE`, `SMTP_MAIL` cold-F5 & write-only secret masking) and `REQ-14` (`UJ-2` live What-If preview, serialized submit->replay, PG18 `REPLAYED` & impact JSONB assertions); `7 passed (1.5m)`. |
