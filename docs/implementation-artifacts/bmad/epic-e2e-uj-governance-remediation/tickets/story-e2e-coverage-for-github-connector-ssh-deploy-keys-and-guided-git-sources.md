---
id: 4
type: story
title: "E2E Coverage for GitHub Connector SSH Deploy Keys and Guided Git Sources"
parent: "epic-e2e-uj-governance-remediation"
covers: [REQ-09]
okrs: [OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4]
context:
  - apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts
  - apps/web/e2e/support/workspaceAndCatalogHelpers.ts
  - packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py
  - apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
after: [2]
refined: true
hitl: false
risk: high
---

# E2E Coverage for GitHub Connector SSH Deploy Keys and Guided Git Sources

## Description

Creates `apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts` (`@uj UJ-15, UJ-18` | `@cap CAP-054, CAP-180, CAP-320`) exercising the full browser UI journey for native `GITHUB` enterprise connector creation, Ed25519 SSH deploy key generation (public-only display, write-only private key), SSRF/probe checks, guided Git repository onboarding in Workspace Sources, PG18 persistence across cold F5 reload, and promotes `CAP-320` from `verification: docs` (`e2e_remediation_ref`) to `verification: runtime`.

## Requirements

- **REQ-09 (OKR-3) — GitHub Connector & Ed25519 SSH Deploy Keys E2E:** `32-github-connector-ssh-keys-and-git-sources.spec.ts` shall verify native `GITHUB` connector creation, Ed25519 deploy key generation (public-only display, write-only private key), SSRF/probe check, guided Git repository attachment, PG18 persistence across cold F5, and promote `CAP-320` to `verification: runtime`.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-3` (Lockstep Cross-Artifact Consistency), `INV-4` (File Size, DAG & No-Padding Discipline).
- Must not depend on live GitHub.com connectivity or real SSH credentials; use deterministic local/loopback stubs or validated probe fixtures.
- Assert zero private-key or plaintext secret exposure in DOM and API responses.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-09a | Admin creates `GITHUB` connector with Ed25519 deploy key in `/admin` / `/settings` | Public OpenSSH key (`ssh-ed25519 ...`) shown; private key absent from API response & DOM; survives cold F5 | Playwright E2E + PG18 assertion |
| REQ-09b | Probe & SSRF validation on blocked metadata host vs valid Git URI | Blocked target rejected cleanly; connector persisted in `enterprise_connectors` | Playwright E2E |
| REQ-09c | Attach Git repository via guided modal in `/spaces/$wsId/sources` | Auto-detected provider/alias, single access selector, unified non-contradictory health badge, survives cold F5 | Playwright E2E + PG18 assertion |
| REQ-09d | Promote `CAP-320` in `capabilities.yaml` | `verification: runtime`, `e2e_remediation_ref` removed, spec `32` linked; `capabilities-index.md` & `pnpm site:check` pass | `uj_e2e_coverage.py` + `agent_check.py gate --profile pre-merge` |

Verify: Targeted Playwright run on `32-github-connector-ssh-keys-and-git-sources.spec.ts`, `.venv/bin/python scripts/generate_capabilities_index.py`, `pnpm site:sync && pnpm site:check`, `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py -q`, and `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` pass.

## References

- parent — `docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/epic-e2e-uj-governance-remediation.md`
- related epic — `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/epic-github-connector-and-git-sources-ux.md`
- core — `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py`
- ui — `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx` & `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx`

## Notes

- Remember to link spec `32` in `CAP-054`, `CAP-180`, and `CAP-320` in `capabilities.yaml` so Story 1's header↔YAML parity gate stays green.
