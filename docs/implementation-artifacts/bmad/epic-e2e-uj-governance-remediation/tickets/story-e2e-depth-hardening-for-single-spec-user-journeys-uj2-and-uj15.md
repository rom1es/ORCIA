---
id: 7
type: story
title: "E2E Depth Hardening for Single Spec User Journeys UJ2 and UJ15"
parent: "epic-e2e-uj-governance-remediation"
covers: [REQ-13, REQ-14]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-4]
context:
  - apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts
  - apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts
after: [4]
refined: true
hitl: false
risk: low
---

# E2E Depth Hardening for Single Spec User Journeys UJ2 and UJ15

## Description

Evaluates and hardens the two single-spec User Journeys identified in the audit: `UJ-15` (now spanning specs `16` and `32` once Story 4 lands) is extended in spec `16` to cover `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` connector persistence with write-only secret masking, and `UJ-2` (`19-orchestration-whatif-replay-and-gates.spec.ts`) is audited to confirm full UI-driven What-If challenge creation, Architect impact artifact persistence, and targeted step-N replay without redundant test padding.

## Requirements

- **REQ-13 (OKR-4) — Multi-Provider Connector Coverage (`UJ-15`):** `16-ai-models-reindex-connectors-and-broker.spec.ts` shall cover `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` connector persistence with write-only secret masking alongside GitHub (`32`).
- **REQ-14 (OKR-4) — `UJ-2` UI Depth Audit & Hardening:** Audit `19-orchestration-whatif-replay-and-gates.spec.ts` to confirm UI-driven What-If challenge creation, Architect impact artifact persistence, and targeted step-N replay; add explicit UI assertions only where any leg is currently API-shortcutted.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-4` (File Size, DAG & No-Padding Discipline).
- Zero redundant test padding (`[R-CORE-02]`): do not duplicate `19` into a second spec file solely to inflate spec counts if UI depth is already solid; document the audit verdict in the story TLR.
- Keep modified specs `<= 400` lines.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-13 | Create/reload `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` connectors in spec `16` | Persisted in PG18 `enterprise_connectors`, write-only secret never returned in API/DOM, survives cold F5 | Playwright E2E (`16`) + PG18 assertion |
| REQ-14 | Audit & run `19-orchestration-whatif-replay-and-gates.spec.ts` | What-If challenge, Architect impact artifact, and step-N replay verified via UI assertions (no API-only blind spots); verdict recorded in TLR | Playwright E2E (`19`) + TLR note |

Verify: Targeted Playwright runs on `16-ai-models-reindex-connectors-and-broker.spec.ts` and `19-orchestration-whatif-replay-and-gates.spec.ts`, plus `.venv/bin/python scripts/agent_check.py gate --profile pre-merge`, exit `0`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/epic-e2e-uj-governance-remediation.md`
- connectors spec — `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts`
- orchestration spec — `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts`

## Notes

- Depends on Story 4 (`after: [4]`) so `UJ-15` already spans specs `16` and `32` before final multi-provider verification.
