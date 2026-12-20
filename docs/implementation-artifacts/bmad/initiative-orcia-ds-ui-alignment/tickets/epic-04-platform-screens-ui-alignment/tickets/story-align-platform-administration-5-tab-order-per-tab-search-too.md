---
id: 5
type: story
title: "Align Platform Administration 5-Tab Order Per-Tab Search Toolbars and Dense Tables"
parent: epic-04-platform-screens-ui-alignment
covers: [E04-REQ-07]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/routes/settings.tsx, apps/web/src/routes/SettingsIamOrganizationSection.tsx, apps/web/src/routes/SettingsAiModelsSection.tsx, apps/web/src/routes/SettingsSecondaryTabsSection.tsx, apps/web/src/routes/SettingsPacksSection.tsx, apps/web/src/features/admin/iam/IamAccountsDirectoryCard.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: high
---

# Align Platform Administration 5-Tab Order Per-Tab Search Toolbars and Dense Tables

## Description

Aligns `/settings` (`Administration`) onto `OrciaIntegratedPageHeader` (`shield` icon, admin badge) with tab order `iam`/`authentication`/`models`/`connectors`/`packs`, per-tab search toolbars on Accounts/Connectors/Packs, dense tables with icon-only actions, and collapsible Packs sub-sections while keeping all RBAC, OIDC, IAM/SecOps, AI Models, MCP, and Pack governance flows.

## Requirements

- **E04-REQ-07 — Administration 5-Tab Alignment:** `Administration` (`/settings`) shall adopt `OrciaIntegratedPageHeader`, tab order `iam`/`authentication`/`models`/`connectors`/`packs`, per-tab search toolbars, dense tables, and collapsible Packs sub-sections while keeping all RBAC, OIDC, IAM/SecOps, AI models, MCP, and Pack governance flows.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `resolveSettingsAccess`, `?tab=organization` redirect, OIDC write-only secret rotation/discovery, `HUMAN`/`SERVICE_PRINCIPAL` scopes, SecOps bulk exceptions, AI model rotate/delete/reindex, MCP pinning, or Tier-2 SHA-256 governance.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-07a | Inspect tab order and search Accounts, Connectors, Packs | Order matches DS (`iam, authentication, models, connectors, packs`); filters narrow tables | Vitest |
| E04-REQ-07b | Expand SecOps panel and Packs sub-sections | All SecOps exception, ZIP import/export, and Tier-2 digest controls remain operational | Vitest |

Verify: Unit tests verify tab order, search filtering on Accounts/Connectors/Packs, intact OIDC discovery/secret rotation, SecOps bulk exceptions, AI model reindex/rotate, MCP bench, and Tier-2 SHA-256 governance.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/epic-04-platform-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [PlatformViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/PlatformViews.tsx) (`AdminView`)
