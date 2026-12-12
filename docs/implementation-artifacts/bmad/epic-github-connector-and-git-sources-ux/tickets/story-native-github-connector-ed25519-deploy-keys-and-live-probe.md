---
id: 1
type: story
title: "Native GitHub Connector, Ed25519 Deploy Keys and Live Probe"
parent: "epic-github-connector-and-git-sources-ux"
covers: [REQ-01, REQ-02, REQ-03, REQ-04, REQ-05]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-3, INV-5]
context:
  - packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py
  - packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py
  - apps/api/src/orcia_api/schemas/enterprise_connectors.py
  - apps/api/src/orcia_api/routers/enterprise_connectors.py
  - apps/api/src/orcia_api/routers/workspace_datasources.py
  - apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx
  - apps/web/src/features/admin/connectors/AdminConnectorsMcpBenchSection.tsx
  - apps/web/src/i18n/locales/feature_admin_catalog_settings_labels_fr.ts
after: []
refined: true
hitl: false
risk: high
---

# Native GitHub Connector, Ed25519 Deploy Keys and Live Probe

## Description

Adds native `GITHUB` enterprise connector support, normalized HTTPS/SSH/`git@` Git URI validation with SSRF guards, ORCIA-generated Ed25519 SSH deploy keys stored write-only in the AES-256-GCM vault, live Git reachability probing, and provider-adaptive Admin Connectors UI.

## Requirements

- **REQ-01 (OKR-1) — Native GitHub Connector Kind:** WHEN an admin creates a GitHub connector, the API shall persist kind `GITHUB` with `https://github.com` default and valid auth modes.
- **REQ-02 (OKR-1) — HTTPS & SSH Git URI Normalization:** WHEN a user submits an HTTPS, `ssh://`, or `git@host:org/repo.git` URI, validation shall normalize it and enforce anti-SSRF rules.
- **REQ-03 (OKR-1) — Ed25519 SSH Deploy Key Generation:** WHEN a workspace lead generates an SSH deploy key, the API shall vault the Ed25519 private key and return only the OpenSSH public key.
- **REQ-04 (OKR-1) — Live Git Connection Probe:** WHEN a user tests a Git connector or repository source, the backend shall probe remote reachability and return pass or remediation details.
- **REQ-05 (OKR-1) — Provider-Adaptive Admin Connectors UI:** WHEN an admin opens `Administration › Connecteurs`, the form shall filter auth modes per provider and remove hardcoded placeholder MCP URLs.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Write-Only Secret & SSH Key Vault), `INV-2` (SSRF & Git Transport Guard), `INV-3` (Architecture DAG & Zero Unapproved Dependencies), `INV-5` (Backward Compatibility & AD-17 Gates)
- Must not change: Existing `GITLAB`, `JIRA`, `CONFLUENCE`, `OIDC_SSO`, `S3_OBJECT_STORE`, and `SMTP_MAIL` connector schemas or user passthrough encryption contracts.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | `POST /api/v1/settings/connectors` with `connector_kind="GITHUB"` | Persists `GITHUB` connector; OpenAPI + `@orcia/api-client` regenerated | API unit & contract tests |
| REQ-02 | `git@github.com:org/repo.git`, `ssh://git@gitlab.corp/r.git`, `http://169.254.169.254` | Valid Git URIs normalize; metadata/link-local/blocked targets raise SSRF validation error | Crypto & SSRF unit tests |
| REQ-03 | Generate SSH deploy key on datasource/connector | Response returns `ssh-ed25519 ...` public key + fingerprint; private key encrypted in vault | Vault & API unit tests |
| REQ-04 | Probe endpoint with reachable vs unreachable/unauthorized Git target | Returns structured pass or actionable failure status without leaking secrets | API probe tests (mocked subprocess) |
| REQ-05 | Select `GITHUB` vs `SMTP_MAIL` in Admin Connectors form | `GITHUB` defaults `https://github.com` and hides irrelevant auth modes; no hardcoded MCP URL | Vitest Admin Connectors tests |

Verify: An admin registers a `GITHUB` connector with filtered auth options, generates an Ed25519 deploy key seeing only the public key, and runs a live probe returning status.

## References

- parent — `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/epic-github-connector-and-git-sources-ux.md`, section Requirements
- domain — `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py`, `EnterpriseConnectorKind`
- crypto — `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py`, `validate_safe_connector_base_url`
- api — `apps/api/src/orcia_api/schemas/enterprise_connectors.py`, `EnterpriseConnectorItemResponse`
- ui — `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx`, platform connector form

## Notes

- High-risk security check: Verify Tier-1 branch coverage `>= 80%` and run `mutmut` / security negative tests confirming private SSH keys never appear in API responses, OpenAPI examples, or structured logs (`INV-1`, `INV-2`).
