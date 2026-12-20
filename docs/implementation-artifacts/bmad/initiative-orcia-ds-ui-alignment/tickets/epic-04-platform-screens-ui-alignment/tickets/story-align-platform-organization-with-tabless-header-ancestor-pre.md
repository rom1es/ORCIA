---
id: 3
type: story
title: "Align Platform Organization with Tabless Header Ancestor-Preserving Search and Icon-Action Cards"
parent: epic-04-platform-screens-ui-alignment
covers: [E04-REQ-05]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/routes/organization.tsx, apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx, apps/web/src/routes/SettingsOrganizationUnitRow.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1]
refined: true
hitl: false
risk: medium
---

# Align Platform Organization with Tabless Header Ancestor-Preserving Search and Icon-Action Cards

## Description

Removes the relocated Glossary tab from `/organization`, adopts a tabless `OrciaIntegratedPageHeader` with `Ouvrir Mes Espaces`, `Inviter`, and `Nouvelle unité` actions, adds an ancestor-preserving search toolbar, and aligns indented unit cards with `CornerDownRight` connectors and `32x32` icon actions while keeping `capabilitiesById`, `ontologyLeadUserIds`, and temporary-password invites.

## Requirements

- **E04-REQ-05 — Organization Tabless Tree Alignment:** `Organization` shall render a tabless `OrciaIntegratedPageHeader`, ancestor-preserving search toolbar, and indented unit cards with `CornerDownRight` and icon-only actions while preserving `capabilitiesById`, `ontologyLeadUserIds`, and temporary-password invites.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: Per-unit RBAC dimming, `ManageOrgUnitMembersModal`, `ConfirmDeleteOrgUnitModal`, or `TemporaryPasswordInvitationModal`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-05a | Search for a deep leaf team name | Retains matching team and its ancestor BU/Pole cards with updated count | Vitest |
| E04-REQ-05b | Render unit with child units and ontology lead | Disables delete icon with tooltip and shows ontology lead badge | Vitest |

Verify: Unit tests verify ancestor preservation during tree filtering, read-only dimming on ancestor/sibling units, ontology lead badges, and intact member/invite/delete modals.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/epic-04-platform-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [PlatformViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/PlatformViews.tsx) (`OrganizationView`)
