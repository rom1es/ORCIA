---
title: 'Native GitHub Connector, Ed25519 Deploy Keys and Live Probe'
type: feature
ticket: '1'
created: '2026-12-12'
status: built
baseline_revision: 'f4c1966073f37d027344c9ffdbed51846392c1d1' # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 0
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
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`, `REQ-05`, `OKR-1`, `INV-1`, `INV-2`, `INV-3`, `INV-5`

**Problem:** ORCIA lacks a native `GITHUB` connector kind, rejects SSH/`git@` Git URIs and SSH deploy keys, has no live Git reachability probe, and renders unfiltered auth modes plus a hardcoded MCP URL in Admin Connectors.

**Approach:** Add `GITHUB` and `SSH_DEPLOY_KEY` across domain, PG18 Alembic constraints, OpenAPI/api-client, and provider-adaptive Admin UI; add normalized Git URI SSRF validation, Ed25519 AES-256-GCM deploy-key generation, and scrubbed `git ls-remote` probing in `orcia-connectors`.

## Boundaries & Constraints

**Always:**
- `INV-1`: Encrypt PATs and Ed25519 SSH private keys via `PassthroughVaultCipher` (AES-256-GCM); expose only `ssh_public_key` (`ssh-ed25519 ...`) and `SHA256:...` fingerprint; zero plaintext secrets in responses, OpenAPI examples, or logs.
- `INV-2`: Enforce anti-SSRF host/IP/scheme checks and reject Git flag injection (`-...`) across HTTPS, `ssh://`, and `git@host:org/repo.git`.
- `INV-3`: Keep DAG `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker`; use existing `cryptography>=44.0.0`.
- `INV-5`: Keep existing `GITLAB`, `JIRA`, `CONFLUENCE`, `OIDC_SSO`, `S3_OBJECT_STORE`, `SMTP_MAIL` contracts intact; pass AD-17 `diff-cover >= 80%` and Tier-1 `>= 80%`.

**Never:**
- Do not modify Story 2 UI (`WorkspaceSourceAttachModal`, `WorkspaceSourcesMasterRow`, ref `2`) or Story 3 worker (`codegraph_indexer.py`, ref `3`).
- Do not add GPG signing, GitHub App tokens, `shell=True`, or unapproved dependencies.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-01 | Create GitHub connector | `POST /api/v1/settings/connectors` `GITHUB` + `PERSONAL_ACCESS_TOKEN` (empty `base_url`) | Persists `GITHUB` with `https://github.com`, 201 | Invalid auth mode -> 422; Observer -> 403 |
| REQ-02 | Valid Git URIs | `git@github.com:org/repo.git`, `ssh://git@gitlab.corp/r.git`, `https://github.com/org/repo/` | Normalizes to `ssh://git@github.com/org/repo.git`, `ssh://git@gitlab.corp/r.git`, `https://github.com/org/repo` | No error expected |
| REQ-02 / INV-2 | Blocked Git URIs | `http://169.254.169.254/a`, `git@169.254.169.254:o/r.git`, `file:///etc/passwd`, `ext::sh`, `-u./evil` | Rejects before network/subprocess calls | 422 `UnsafeConnectorEndpointUrlError` |
| REQ-03 / INV-1 | Generate Ed25519 key | `POST .../settings/connectors/{id}/ssh-key` or `.../datasources/{ds}/ssh-key` | Vaults PEM private key (AES-256-GCM); returns `ssh-ed25519 ...` + `SHA256:...` only | Observer/non-lead -> 403; missing -> 404 |
| REQ-04 / INV-1 | Live Git probe | `POST .../connectors/{id}/probe` or `.../datasources/{ds}/probe` (ok/401/unreachable/timeout) | Returns `{reachable, status_code, head_sha, latency_ms, remediation}`; unlinks `0600` key in `finally` | Scrubs PAT/key from errors; zero echo |
| REQ-05 | Provider-adaptive UI | Switch `GITHUB` vs `SMTP_MAIL`; open MCP bench with 0 datasources | `GITHUB` defaults `https://github.com` & filters auth modes; `SMTP_MAIL` shows `SERVICE_SECRET`; zero hardcoded MCP URL | Empty MCP URL disables bench run |

</frozen-after-approval>

## Code Map

Baseline symbols: `.agent_check/tmp/scout_pack-story-native-github-connector-ed25519-deploy-keys-and-live-probe.md`.

- `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py` -- `_validate_safe_host`, `NormalizedGitUri`, `normalize_and_validate_git_uri`, `GeneratedSshKeypair`, `generate_ed25519_deploy_keypair`, SCP-aware `extract_url_host`.
- `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py` -- `GITHUB`, `SSH_DEPLOY_KEY`, `ssh_public_key`/`ssh_key_fingerprint` on `EnterpriseConnectorRecord`, in-memory SSH key/credential helpers.
- `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py` -- Optional `ssh_public_key`/`ssh_key_fingerprint` on `WorkspaceDatasourceRecord`.
- `infra/migrations/versions/20261212_321_github_connector_ssh_deploy_keys.py` -- Revises `20261126_311`: updates CHECK constraints; adds SSH columns to `enterprise_connectors` & `workspace_datasources`.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_git_deploy_keys.py` -- New (`<= 220 L`) PG18 SSH key & probe credential loaders (re-exported in `bootstrap/__init__.py`, `_lazy_exports.py`).
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py` & `sql_workspace_datasources_queries.py` -- Nullable SSH columns in `ensure_*_schema` & read projections (omit private key).
- `packages/orcia-connectors/src/orcia_connectors/git_probe.py` -- New (`<= 200 L`) `probe_git_remote` (`git ls-remote --heads`, `shell=False`, `GIT_TERMINAL_PROMPT=0`, `GIT_CONFIG_COUNT` PAT, `0600` key cleanup in `finally`, secret scrubbing, injectable runner).
- `apps/api/src/orcia_api/schemas/enterprise_connectors.py` & `routers/_git_connector_probe_routes.py` -- `GITHUB`/`SSH_DEPLOY_KEY` literals, `SshDeployKeyResponse`, `GitProbeRequest`/`GitProbeResponse`; mount `/ssh-key` & `/probe` in `enterprise_connectors.py` & `workspace_datasources.py`.
- `packages/api-client/` (`openapi.json`, `generated/`, `src/domains/catalogAndPermissions.ts`) -- Regenerate OpenAPI + typed SSH-key & probe methods.
- `apps/web/src/features/admin/connectors/` (`connectorProviderPresets.ts`, `useEnterpriseConnectorsController.ts`, `EnterpriseConnectorsSettingsSection.tsx`, `AdminConnectorsMcpBenchSection.tsx`) & `apps/web/src/i18n/locales/feature_admin_catalog_settings_labels*.ts` -- Provider presets, SSH key copy/probe UI, editable MCP URL.

## Tasks & Acceptance

**Execution (Lot 1 — Core, DB, Probe & API):**
- [x] `enterprise_connectors_crypto.py` -- Git URI normalizer/SSRF guard & Ed25519 keypair generator -- `REQ-02`, `REQ-03`, `INV-1`, `INV-2`.
- [x] `enterprise_connectors.py` & `workspace_sources_governance.py` -- `GITHUB`, `SSH_DEPLOY_KEY`, read-only SSH metadata -- `REQ-01`, `REQ-03`, `INV-5`.
- [x] `20261212_321_github_connector_ssh_deploy_keys.py`, `sql_git_deploy_keys.py`, `sql_enterprise_connectors.py`, `sql_workspace_datasources_queries.py` -- Reversible migration & PG18 SSH key/probe persistence -- `REQ-01`, `REQ-03`, `INV-1`.
- [x] `packages/orcia-connectors/src/orcia_connectors/git_probe.py` -- Scrubbed `probe_git_remote` with `0600` temp key cleanup & injectable runner -- `REQ-04`, `INV-1`, `INV-2`, `INV-3`.
- [x] `schemas/enterprise_connectors.py`, `routers/_git_connector_probe_routes.py`, `enterprise_connectors.py`, `workspace_datasources.py`, `_workspace_datasources_helpers.py` -- Wire `GITHUB` default URL, `/ssh-key`, `/probe`; regenerate OpenAPI, `@orcia/api-client`, Vitest mocks -- `REQ-01..REQ-04`.
- [x] `tests/security/test_ssrf_policy_matrix.py`, `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py`, `tests/unit/connectors/test_git_deploy_key_and_probe.py` -- SSRF, crypto, probe & negative leak tests -- `OKR-1`, `INV-1`, `INV-2`, `INV-5`.

**Execution (Lot 2 — Admin UI, i18n & Vitest):**
- [x] `connectorProviderPresets.ts`, `useEnterpriseConnectorsController.ts`, `EnterpriseConnectorsSettingsSection.tsx`, `AdminConnectorsMcpBenchSection.tsx`, `feature_admin_catalog_settings_labels*.ts` -- Provider-filtered auth modes, `GITHUB` default, SSH copy/probe, remove hardcoded MCP URL -- `REQ-05`.
- [x] `apps/web/src/__tests__/vitestConnectorsMockHandlers.ts`, `story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx`, `story-33-2b-admin-rbac-and-mcp-bench.test.tsx` -- Provider-adaptive, SSH-key, probe & MCP empty-state tests -- `REQ-05`, `OKR-1`.

**Acceptance Criteria:**
- REQ-01: WHEN an admin creates `GITHUB`, the API persists `GITHUB` defaulting `base_url` to `https://github.com` with synced OpenAPI/`@orcia/api-client`.
- REQ-02: WHEN a Git URI is validated, valid HTTPS/`ssh://`/`git@` URIs normalize and unsafe/flag-injection URIs raise 422 `ERR_UNSAFE_CONNECTOR_ENDPOINT_URL`.
- REQ-03: WHEN an Ed25519 key is generated, the private key is AES-256-GCM vaulted and only `ssh-ed25519 ...` + `SHA256:...` are exposed.
- REQ-04: WHEN a live Git probe runs, it returns pass/remediation details without leaking secrets and deletes ephemeral `0600` keyfiles.
- REQ-05: WHEN an admin switches connector kinds, auth modes filter per provider and `AdminConnectorsMcpBenchSection` has zero hardcoded placeholder MCP URLs.

## Implementation Notes

## Plan Change Log

## Review Triage Log

| # | Lens | Location / Topic | Verdict | Route | Evidence & Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `edge-case-hunter` | `enterprise_connectors_crypto.py` (`::` check on compressed IPv6 SCP) | `medium` | `patch` | Verified `"::" in raw.split("/", 1)[0]` runs before `_SCP_GIT_URI_RE.fullmatch(raw)`, rejecting `git@[2001:db8::1]:org/repo.git`. Skip `::` block when SCP regex matches; add test case. |
| 2 | `edge-case-hunter`, `arch-orcia` | `enterprise_connectors_crypto.py` (`_validate_safe_host` IPv4-mapped IPv6) | `high` | `patch` | Verified `_validate_safe_host` lacks `ip.ipv4_mapped` unwrapping (unlike `ssrf_policy.py`), allowing `::ffff:169.254.169.254`. Unwrap `ip.ipv4_mapped` and add matrix cases. |
| 3 | `arch-orcia` | `enterprise_connectors_crypto.py` (integer/hex/octal IPv4 & `PERMANENT_BLOCKED_PORTS`) | `high` | `patch` | Verified `2852039166`/`0xa9fea9fe` pass `ipaddress.ip_address` and ports `{5432,5433,6379,8333,9333,9000}` are unchecked. Validate `socket.inet_aton` and `PERMANENT_BLOCKED_PORTS`. |
| 4 | `arch-orcia` | `git_probe.py` (HTTP redirect SSRF & `HOME`/`known_hosts` isolation) | `high` | `patch` | Verified `http.followRedirects` is not disabled and `HOME` is inherited with `StrictHostKeyChecking=accept-new`. Pass `-c http.followRedirects=false`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, `UserKnownHostsFile=/dev/null`, and remove ambient `HOME`. |
| 5 | `arch-orcia` | `git_probe.py` (DNS resolution `getaddrinfo` pinning) | `medium` | `defer` | Verified `git_probe` performs syntactic URI checks only so L1a/PG18 mocked tests remain socket-hermetic; defer DNS-pinning adapter to `deferred-work.md`. |
| 6 | `arch-orcia` | `_git_connector_probe_routes.py` (`repository_uri` override exfiltration & HTTP downgrade) | `high` | `patch` | Verified `/probe` accepts arbitrary `repository_uri` host/scheme, enabling PAT exfiltration or `https->http` cleartext downgrade. Bind normalized `host == extract_url_host(default_uri)` and forbid `https->http` downgrade. |
| 7 | `arch-orcia`, `verification-gap` | `20261212_321_github_connector_ssh_deploy_keys.py` (`downgrade()` scheme FKs) | `high` | `patch` | Verified `0013` and `20261126_311` define RESTRICT/NO ACTION FKs on `connector_schemes(scheme)` across 4 tables; clean `'github'` rows in all 4 before deleting scheme. |
| 8 | `edge-case-hunter`, `arch-orcia` | `sql_git_deploy_keys.py` (canonical UUID in AAD `owner_id`) | `medium` | `patch` | Verified raw `connector_id`/`datasource_id` strings are used instead of `str(cid_uuid)`/`str(ds_uuid)`. Normalize to canonical UUID strings. |
| 9 | `edge-case-hunter`, `arch-orcia` | `sql_enterprise_connectors.py`, `enterprise_connectors.py`, `sql_workspace_datasources_mutations.py` (`PATCH` host change AAD mismatch) | `medium` | `patch` | Verified changing `base_url`/`uri` host strands AES-256-GCM AAD on stored secrets/SSH keys. Re-encrypt connector secrets/tokens on host change; clear datasource SSH key columns on `uri` host change. |
| 10 | `arch-orcia` | `_git_connector_probe_routes.py` vs `_workspace_datasources_helpers.py` (`enforce_codegraph_access` header elevation) | `high` | `patch` | Verified `_workspace_datasources_helpers.py:169-173` trusts `x-orcia-role`/`x-orcia-active-hat` for elevation. Patch `_git_connector_probe_routes.py` with non-spoofable lead/admin guard; defer pre-existing `enforce_codegraph_access` fix. |
| 11 | `arch-orcia` | `enterprise_connectors.py` (`436 L > 400 L` `R-CORE-11`) | `low` | `patch` | Verified file is 436 lines; compact re-exports/helper layout to `<= 400 L`. |
| 12 | `arch-orcia` | `sql_enterprise_connectors.py` (`ensure_enterprise_connectors_schema` missing CHECKs) | `false` | `reject` | `CREATE TABLE IF NOT EXISTS` never defined CHECKs; Alembic `20261212_321` owns CHECK constraints. |
| 13 | `verification-gap` | PG18 `GET /connectors` & `GET /datasources` SSH metadata, PAT/fallback `env` probe checks, `PATCH` validation, populated `downgrade()`, and route 403/404/422 tests | `high` | `patch` | Pre-verified across gaps #1–#5: extend unit and PG18 integration tests to assert `GET` projections, `env` injection, PAT + datasource fallback probes, `PATCH` rules, full `downgrade()` invariants, and route RBAC/404/422. |

## Design Notes

- Keep new SQL/router/UI helpers in sibling modules (`sql_git_deploy_keys.py`, `_git_connector_probe_routes.py`, `connectorProviderPresets.ts`) to respect the `<= 400 L` limit.
- Pass PATs via `GIT_CONFIG_COUNT=1` / `http.extraHeader` (never in URL/argv) so secrets never leak in `/proc` or Git stderr.
- Enforce provider auth-mode validation strictly on `GITHUB` (`PERSONAL_ACCESS_TOKEN`, `SSH_DEPLOY_KEY`, `OAUTH2_PASSTHROUGH`) while preserving legacy kinds (`INV-5`).

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariants |
| :--- | :--- | :--- | :--- |
| `L1a` | `Extend` | `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py`, `tests/unit/connectors/test_git_deploy_key_and_probe.py` | Covers `GITHUB` defaults/auth modes, Ed25519 keypair, `probe_git_remote` scrubbing/`0600` cleanup, `/ssh-key` & `/probe` RBAC/host-binding (`REQ-01`, `REQ-03`, `REQ-04`, `INV-1`, `INV-5`, `mutmut >= 75%`). |
| `L1b` | `Extend` | `tests/contract/test_openapi_contract.py`, `packages/api-client/openapi.json`, `apps/web/src/__tests__/setup/generatedOpenApiMocks.ts` | Verifies OpenAPI 3.1 schema, `@orcia/api-client`, and Vitest mock sync for `GITHUB`, `SSH_DEPLOY_KEY`, `/ssh-key`, and `/probe` (`REQ-01`, `REQ-03`, `REQ-04`, `INV-5`). |
| `L2` | `Extend` | `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` | Verifies `SharedIntegrationTopology` Alembic `20261212_321` upgrade/populated-downgrade reversibility, PG18 `GITHUB` persistence, AES-256-GCM SSH keys, and live probe credential loading (`REQ-01`, `REQ-03`, `REQ-04`, `INV-1`). |
| `L3` | `Extend` | `apps/web/src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx`, `apps/web/src/__tests__/story-33-2b-admin-rbac-and-mcp-bench.test.tsx` | Verifies Admin Connectors provider-filtered auth modes, `GITHUB` default URL, SSH key generation/copy F5 survival, live Git probe UI, and zero hardcoded MCP URL (`REQ-05`, `OKR-1`). |
| `L4` | `N/A` | N/A | No LLM/agent prompt, tool loop, or cassette flow modified by Story 1; connector probing uses deterministic `git ls-remote`. |
| `Security` | `Extend` | `tests/security/test_ssrf_policy_matrix.py` | Enforces anti-SSRF host/IPv4-mapped/obfuscated-IPv4/port checks and Git flag-injection rejection across HTTPS, `ssh://`, and SCP `git@` URIs (`REQ-02`, `INV-2`, `mutmut >= 75%`). |
| `L5` | `N/A` | N/A | Deferred beyond L3 Vitest; Playwright browser E2E for the unified Git source attach flow is scoped to Story 2 (`REQ-06..08`). |

**Commands:**
- `.venv/bin/python scripts/export_openapi.py` and `.venv/bin/python scripts/generate_vitest_openapi_mocks.py` -- expected: exit 0
- `.venv/bin/pytest tests/security/test_ssrf_policy_matrix.py tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py tests/unit/connectors/test_git_deploy_key_and_probe.py tests/contract/test_openapi_contract.py --no-cov -q` -- expected: all pass
- `pnpm --filter @orcia/web test -- --run src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx src/__tests__/story-33-2b-admin-rbac-and-mcp-bench.test.tsx` -- expected: all pass
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` -- expected: exit 0
