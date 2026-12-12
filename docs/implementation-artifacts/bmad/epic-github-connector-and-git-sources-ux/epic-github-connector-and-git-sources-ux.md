---
type: epic
title: "GitHub Connector, SSH Deploy Keys & Guided Git Sources UX"
okrs: [OKR-1, OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
sources:
  - packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py
  - packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py
  - packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py
  - apps/worker/src/orcia_worker/codegraph_indexer.py
  - apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx
companions: []
after: []
refined: true
risk: high
---

# GitHub Connector, SSH Deploy Keys & Guided Git Sources UX

## Description

An audit of ORCIA's enterprise connector and workspace sources flows revealed four gaps blocking real GitHub onboarding: `EnterpriseConnectorKind` lacks `GITHUB` (forcing users onto `GITLAB`), `validate_safe_connector_base_url` and `auth_mode` reject SSH keys and `git@github.com:org/repo.git` URIs, `codegraph_indexer.py` falls back to a stubbed `"head-ast-ready"` placeholder without cloning, and `WorkspaceSourceAttachModal` + `WorkspaceSourcesMasterRow` dump 12 raw fields (including duplicate RAG/GitNexus identity inputs, raw `SOURCE_CODE` enum strings, and contradictory paused-vs-ready status badges). This standalone epic delivers native GitHub & Ed25519 SSH Deploy Key support, a guided Add Git Repository UX with unified health status, and real shallow Git transport execution.

## Outcome

Workspace leads and platform admins connect public, PAT, or SSH-deploy-key GitHub and GitLab repositories through a guided single-access flow, verify connectivity live, and index real repository `HEAD` commits without contradictory status badges.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Native GitHub & SSH Deploy Key Connectivity | `0` `GITHUB` kind; `0` SSH deploy key support; hardcoded MCP URL in Admin UI | `GITHUB` kind + `SSH_DEPLOY_KEY` auth + normalized HTTPS/SSH URI validation + live probe endpoint | Admin form filters auth modes per provider; Ed25519 public key copyable with private key vaulted | `100%` Tier-1 vault/SSRF/probe unit & API tests pass with zero plaintext secret leakage | API schema/router tests, crypto unit tests, Vitest admin tests | `1` |
| OKR-2 | Guided Git Repository Onboarding UX & Unified Health Status | 12-field modal with manual `scheme`, duplicate auth inputs, raw `SOURCE_CODE`, contradictory row badges | Modal auto-detects provider/alias from URL, hides `scheme`, exposes single access selector | Workspace Sources table shows localized nature labels, accurate provider copy, and one health status | `0` contradictory paused+ready row states across all sync/codegraph combinations | Vitest modal/table tests, i18n checks | `2` |
| OKR-3 | Real Git Clone/Fetch Indexing & Consistent Error Semantics | `codegraph_indexer.py` defaults to stubbed `head-ast-ready` without executing `git` | Shallow `git clone`/`fetch` runs via public HTTPS, PAT, or ephemeral `0600` SSH keyfile | Real `HEAD` SHA persisted; auth/key failures propagate to both freshness and codegraph status; webhook URL guidance shown | Ephemeral SSH keyfiles always cleaned up in `finally`; AD-17 `diff-cover >= 80%` passes | Worker unit tests, integration tests, Vitest webhook UI tests | `3` |

## Invariants

- **INV-1 — Write-Only Secret & SSH Key Vault:** The platform shall encrypt PATs and SSH private keys with AES-256-GCM and omit plaintext credentials from API responses and logs.
- **INV-2 — SSRF & Git Transport Guard:** IF a connector URL or Git URI targets a blocked metadata host, link-local IP, or unsupported scheme, THEN validation shall reject it.
- **INV-3 — Architecture DAG & Zero Unapproved Dependencies:** GitHub crypto and Git transport modules shall respect `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` using existing `cryptography>=44.0.0`.
- **INV-4 — Single Unified Source Health State:** A workspace source row shall never simultaneously display a paused or error badge alongside a healthy synced or ready badge.
- **INV-5 — Backward Compatibility & AD-17 Gates:** Existing GitLab, Jira, Confluence, OIDC, S3, and SMTP connectors shall keep current contracts and pass AD-17 `diff-cover >= 80%` and Tier-1 `>= 80%` gates.

## Requirements

- **REQ-01 (OKR-1) — Native GitHub Connector Kind:** WHEN an admin creates a GitHub connector, the API shall persist kind `GITHUB` with `https://github.com` default and valid auth modes.
- **REQ-02 (OKR-1) — HTTPS & SSH Git URI Normalization:** WHEN a user submits an HTTPS, `ssh://`, or `git@host:org/repo.git` URI, validation shall normalize it and enforce anti-SSRF rules.
- **REQ-03 (OKR-1) — Ed25519 SSH Deploy Key Generation:** WHEN a workspace lead generates an SSH deploy key, the API shall vault the Ed25519 private key and return only the OpenSSH public key.
- **REQ-04 (OKR-1) — Live Git Connection Probe:** WHEN a user tests a Git connector or repository source, the backend shall probe remote reachability and return pass or remediation details.
- **REQ-05 (OKR-1) — Provider-Adaptive Admin Connectors UI:** WHEN an admin opens `Administration › Connecteurs`, the form shall filter auth modes per provider and remove hardcoded placeholder MCP URLs.
- **REQ-06 (OKR-2) — Guided Git Repository Attach Modal:** WHEN a workspace lead attaches a Git repository, the modal shall auto-detect provider and alias from URL and hide manual `scheme` fields.
- **REQ-07 (OKR-2) — Single Unified Git Access Selector:** WHEN configuring a Git repository, the modal shall present one access selector (`Public`, `SSH Deploy Key`, `Platform Connector`) without duplicate identity blocks.
- **REQ-08 (OKR-2) — Unified Sources Table Health & Labels:** WHEN rendering Workspace Sources, each row shall show localized nature labels, provider-accurate delegation copy, and one non-contradictory health status badge.
- **REQ-09 (OKR-3) — Real Shallow Git Transport Execution:** WHEN `codegraph_indexer` syncs a Git source, the worker shall run shallow clone or fetch via HTTPS, PAT, or ephemeral `0600` SSH keyfile.
- **REQ-10 (OKR-3) — Deterministic Auth Failure Propagation:** IF Git authentication fails or a key or token is missing, THEN the worker shall set freshness and codegraph status to paused or error.
- **REQ-11 (OKR-3) — Real Remote HEAD SHA Persistence:** WHEN a Git sync succeeds, the worker shall persist the actual remote `HEAD` commit SHA.
- **REQ-12 (OKR-3) — Webhook Push Setup Guidance:** WHEN a user selects `WEBHOOK_PUSH`, the attach modal shall display the workspace webhook endpoint and setup instructions.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Native GitHub Connector, Ed25519 Deploy Keys and Live Probe | `REQ-01, REQ-02, REQ-03, REQ-04, REQ-05` | `INV-1, INV-2, INV-3, INV-5` | `OKR-1` |
| **S2** | Guided Git Repository Onboarding and Unified Sources Table UX | `REQ-06, REQ-07, REQ-08` | `INV-1, INV-2, INV-4, INV-5` | `OKR-2` |
| **S3** | Real Git Clone Indexing, Ephemeral SSH Transport and Sync Status | `REQ-09, REQ-10, REQ-11, REQ-12` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-3` |

## Done when

- `EnterpriseConnectorKind` supports `GITHUB`, URI normalization validates HTTPS/SSH/`git@` Git URLs against SSRF, Ed25519 SSH deploy keys generate with AES-256-GCM vault storage, live Git probe returns diagnostic results, and Admin Connectors UI adapts per provider (`OKR-1`, `INV-1`, `INV-2`, `INV-3`).
- `WorkspaceSourceAttachModal` guides Git repo onboarding with auto-detected provider/alias and a single access selector, and `WorkspaceSourcesMasterRow` renders localized nature labels with one non-contradictory health state (`OKR-2`, `INV-4`).
- `codegraph_indexer` executes real shallow Git clone/fetch with ephemeral `0600` SSH keyfile cleanup, persists remote `HEAD` SHA, propagates auth failures to freshness and codegraph statuses, and the UI surfaces webhook instructions for `WEBHOOK_PUSH` (`OKR-3`, `INV-1`, `INV-2`).
- Static checks, OpenAPI/api-client typegen, `lint-imports`, `lint_spine.py`, and AD-17 unit/integration suites exit `0` with `diff-cover >= 80%` and Tier-1 `>= 80%` (`INV-3`, `INV-5`).

## Boundaries

- Non-goal: GPG commit/tag signing is not a Git transport authentication mechanism and is excluded from connector auth.
- Non-goal: GitHub App (`.pem` installation token exchange and org-wide auto-discovery) is deferred to a follow-up epic.
- Non-goal: Do not introduce breaking changes to existing `GITLAB`, `JIRA`, `CONFLUENCE`, `OIDC_SSO`, `S3_OBJECT_STORE`, or `SMTP_MAIL` contracts.
- Non-goal: Do not add Python or TypeScript dependencies outside `docs/architecture/ARCHITECTURE-SPINE.md`.

## References

- core — `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py`, `EnterpriseConnectorKind` & `EnterpriseConnectorAuthMode`
- crypto — `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py`, `validate_safe_connector_base_url` & vault helpers
- governance — `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py`, `WorkspaceDatasourceRecord` & `evaluate_codegraph_governance_health`
- worker — `apps/worker/src/orcia_worker/codegraph_indexer.py`, `execute_codegraph_index_job_async`
- ui — `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx`, platform connector form
- ui — `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx`, workspace source attach modal
- ui — `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx`, workspace sources table row

## Notes

- Decision (2026-12-12): Support Public HTTPS (no auth), ORCIA-generated Ed25519 SSH Deploy Key, and Fine-grained PAT as first-class GitHub/Git auth modes; exclude GPG commit signing from transport auth and defer GitHub App installation tokens to a follow-up epic.
- Decision (2026-12-12): Slice into 3 sequential vertical stories (`S1 -> S2 -> S3`) so backend contracts and SSH keypair primitives land before the guided Sources UI and real worker clone/fetch execution.
