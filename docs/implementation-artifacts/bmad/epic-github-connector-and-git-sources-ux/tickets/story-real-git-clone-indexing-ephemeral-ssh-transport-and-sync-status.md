---
id: 3
type: story
title: "Real Git Clone Indexing, Ephemeral SSH Transport and Sync Status"
parent: "epic-github-connector-and-git-sources-ux"
covers: [REQ-09, REQ-10, REQ-11, REQ-12]
okrs: [OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context:
  - apps/worker/src/orcia_worker/codegraph_indexer.py
  - packages/orcia-connectors/src/orcia_connectors/adapters/git_provider.py
  - packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py
  - packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py
  - apps/api/src/orcia_api/routers/workspace_datasources.py
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx
after: [1, 2]
refined: true
hitl: false
risk: high
---

# Real Git Clone Indexing, Ephemeral SSH Transport and Sync Status

## Description

Replaces the stubbed `head-ast-ready` fallback in `codegraph_indexer` with real shallow `git clone` / `git fetch` execution over public HTTPS, vaulted PAT, or ephemeral `0600` SSH keyfiles, propagates auth failures consistently across both freshness and codegraph statuses, and surfaces `WEBHOOK_PUSH` instructions.

## Requirements

- **REQ-09 (OKR-3) — Real Shallow Git Transport Execution:** WHEN `codegraph_indexer` syncs a Git source, the worker shall run shallow clone or fetch via HTTPS, PAT, or ephemeral `0600` SSH keyfile.
- **REQ-10 (OKR-3) — Deterministic Auth Failure Propagation:** IF Git authentication fails or a key or token is missing, THEN the worker shall set freshness and codegraph status to paused or error.
- **REQ-11 (OKR-3) — Real Remote HEAD SHA Persistence:** WHEN a Git sync succeeds, the worker shall persist the actual remote `HEAD` commit SHA.
- **REQ-12 (OKR-3) — Webhook Push Setup Guidance:** WHEN a user selects `WEBHOOK_PUSH`, the attach modal shall display the workspace webhook endpoint and setup instructions.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Write-Only Secret & SSH Key Vault), `INV-2` (SSRF & Git Transport Guard), `INV-3` (Architecture DAG & Zero Unapproved Dependencies), `INV-4` (Single Unified Source Health State), `INV-5` (Backward Compatibility & AD-17 Gates)
- Must not change: Confined storage path traversal guards (`resolve_confined_graph_dir`, `purge_confined_graph_dir`) or existing `index_runner` dependency-injection test hook.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-09 | Public HTTPS, PAT, and SSH deploy-key Git sync runs | Executes `--depth=1` clone/fetch with `GIT_TERMINAL_PROMPT=0`; `0600` keyfile deleted in `finally` | Worker unit & integration tests |
| REQ-10 | Missing/revoked token or rejected SSH key during sync | Both `freshness_status` and `codegraph_status` transition consistently to paused/error without `READY` | Worker negative tests |
| REQ-11 | Successful shallow clone/fetch on Git source | Persists actual 40-char remote `HEAD` commit SHA on datasource | Worker unit & integration tests |
| REQ-12 | `WEBHOOK_PUSH` selected in attach modal | Modal renders copyable workspace webhook endpoint and setup steps | Vitest UI tests |

Verify: Triggering sync on a Git repository clones/fetches at `--depth=1`, stores the real `HEAD` commit SHA, leaves zero temporary SSH keyfiles on disk, and fails cleanly when credentials are missing.

## References

- parent — `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/epic-github-connector-and-git-sources-ux.md`, section Requirements
- worker — `apps/worker/src/orcia_worker/codegraph_indexer.py`, `execute_codegraph_index_job_async`
- connector — `packages/orcia-connectors/src/orcia_connectors/adapters/git_provider.py`, `GitProviderConnector`
- crypto — `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py`, `unpack_encrypted_secret`

## Notes

- High-risk security check: Verify via negative unit tests that ephemeral SSH private key temp files are always unlinked on both success and exception paths, `GIT_SSH_COMMAND` uses `StrictHostKeyChecking=accept-new` or pinned known hosts without shell interpolation (`shell=False`), and PATs are never echoed in subprocess error logs (`INV-1`, `INV-2`).
