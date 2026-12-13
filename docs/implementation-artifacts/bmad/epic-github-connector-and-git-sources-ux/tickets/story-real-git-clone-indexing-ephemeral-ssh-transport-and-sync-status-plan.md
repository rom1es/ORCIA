---
title: 'Real Git Clone Indexing, Ephemeral SSH Transport and Sync Status'
type: feature
ticket: '3'
created: '2026-12-13'
status: done
baseline_revision: 'fcdb69ce0b81bd0a082a5958722551e8843c56e7' # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran:
  - edge-case-hunter
  - verification-gap
  - arch-orcia
review_loop_iteration: 0
context:
  - apps/worker/src/orcia_worker/codegraph_indexer.py
  - packages/orcia-connectors/src/orcia_connectors/git_probe.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py
  - packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py
  - apps/api/src/orcia_api/routers/datasource_webhooks.py
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx
  - .agent_check/tmp/scout_pack-story-real-git-clone-indexing-ephemeral-ssh-transport-and-sync-status.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-09`, `REQ-10`, `REQ-11`, `REQ-12`, `OKR-3`, `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`

**Problem:** `codegraph_indexer.py` falls back to a stubbed `"head-ast-ready"` placeholder without cloning repositories, ignores datasource-level Git URIs and SSH deploy keys, writes an invalid `"SYNC_ERROR"` codegraph status without updating `freshness_status`, and the attach modal shows no webhook endpoint or setup instructions when `WEBHOOK_PUSH` is selected.

**Approach:** Add a hardened shallow Git transport module in `orcia_connectors` reusing Story 1's URI/SSRF/scrubbing primitives, wire `codegraph_indexer` and `sql_datasource_freshness` to execute real `--depth=1` clone/fetch over Public HTTPS, vaulted PAT, or ephemeral `0600` SSH keyfiles while synchronizing freshness and codegraph statuses, and render bilingual `WEBHOOK_PUSH` setup guidance inside the attach modal.

## Boundaries & Constraints

**Always:**
- `INV-1` (Write-Only Secret & SSH Key Vault): Decrypt PATs and Ed25519 SSH private keys only in memory / `0600` temp files unlinked in `finally`; scrub PATs, Basic auth headers, URL creds, and PEM blocks from all logs and exceptions.
- `INV-2` (SSRF & Git Transport Guard): Validate all Git URIs via `normalize_and_validate_git_uri`, reject flag injection on URIs and `target_ref`, run `shell=False` with `GIT_TERMINAL_PROMPT=0`, `GCM_INTERACTIVE=never`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, `-c http.followRedirects=false`, and `--` before URI.
- `INV-3` (Architecture DAG & Zero Unapproved Dependencies): Respect `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/orcia_worker` (`lint-imports` = 0, `lint_spine.py` = 0); zero new packages.
- `INV-4` (Single Unified Source Health State): Propagate auth and transport failures consistently to both `freshness_status` and `codegraph_status` so no row shows paused/error alongside synced/ready.
- `INV-5` (Backward Compatibility & AD-17 Gates): Preserve `resolve_confined_graph_dir`, `purge_confined_graph_dir`, the `index_runner` test hook, existing `DatasourceWebhookContext` call sites (defaults on new fields), FR/EN typed i18n parity, `<= 400 L` per modified/created file, and `diff-cover >= 80%`.

**Never:**
- Never invoke `git` or `ssh` with `shell=True`, never interpolate secrets into CLI args or `GIT_SSH_COMMAND`, and never leave ephemeral SSH keyfiles on disk after success or exception.
- Never alter confined path-traversal guards, remove `index_runner`, or break legacy non-Git connectors (`GITLAB`, `JIRA`, `CONFLUENCE`, `OIDC_SSO`, `S3_OBJECT_STORE`, `SMTP_MAIL`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-09 | Public HTTPS shallow clone | `https://github.com/org/repo.git`, no connector/SSH key, empty dir | Runs `git -c http.followRedirects=false clone --depth=1 --single-branch -- <uri> <dir>` then `rev-parse HEAD` | `GitTransportError` -> `freshness_status=SYNC_ERROR`, `codegraph_status=ERROR` |
| REQ-09 | Subsequent shallow fetch | Existing `.git` in confined dir + `target_ref="main"` | Runs `git -c http.followRedirects=false -C <dir> fetch --depth=1 -- <uri> main` + `rev-parse FETCH_HEAD` | Non-zero exit scrubbed and classified |
| REQ-09 | PAT & Ephemeral SSH transport | Vaulted PAT (`GIT_CONFIG_COUNT=1` `http.extraHeader`) or `ssh-datasource:`/`ssh-connector:` PEM (`0600` temp file + `GIT_SSH_COMMAND`) | Executes non-interactively (`GIT_TERMINAL_PROMPT=0`), unlinks `0600` keyfile in `finally` | Temp keyfile unlinked even on subprocess error/timeout; zero secret echo |
| REQ-10 | Missing token / missing SSH key / rejected auth | Revoked referent token, missing connector secret, SSH URI without key, or 401/403/`publickey` stderr | Updates BOTH `freshness_status="SYNC_ERROR"` and `codegraph_status="PAUSED_REFERENT_RENEWAL_REQUIRED"`; returns paused result without `READY` | Zero Dramatiq retry storm on deterministic auth rejection |
| REQ-11 | Real remote HEAD SHA persistence | Successful shallow clone/fetch returning 40/64-char hex SHA | Persists `codegraph_head_sha=<sha>`, `codegraph_status="READY"`, `freshness_status="SYNCED"`, `last_sync_at`, `codegraph_last_indexed_at` | Invalid non-hex SHA raises `GitTransportError` (never writes placeholder) |
| REQ-12 | `WEBHOOK_PUSH` selected in attach modal | User selects `WEBHOOK_PUSH` (create or edit mode) | Renders copyable `/api/v1/webhooks/datasources/<id>` (or `<datasource-id>` placeholder on unsaved create) + HMAC-SHA256 setup steps in FR/EN | Copy fallback handled safely without uncaught clipboard errors |
| INV-2 | SSRF or flag-injection URI / `target_ref` | `http://169.254.169.254/...`, `file:///etc/passwd`, `--upload-pack=...`, `target_ref="--exec"` | Rejected before spawning any subprocess | Raises `UnsafeConnectorEndpointUrlError` / `ValidationDomainError` |

</frozen-after-approval>

## Code Map

- `packages/orcia-connectors/src/orcia_connectors/git_probe.py` -- Reuse `_scrub_secrets`, `_classify_git_failure`, `_default_git_runner`, `GitCommandRunner` (`248 L`).
- `packages/orcia-connectors/src/orcia_connectors/git_transport.py` -- New (`<= 240 L`): `GitShallowSyncResult`, `GitTransportError`, `GitTransportAuthError`, `sync_git_repository_shallow`.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` -- Extend (`337 L -> <= 395 L`): add optional URI/auth/SSH flags to `DatasourceWebhookContext`, support `admin:{cid}` PAT unpack in `resolve_codegraph_indexer_token`, add `resolve_codegraph_ssh_private_key`.
- `apps/worker/src/orcia_worker/codegraph_indexer.py` -- Replace `"head-ast-ready"` stub (`248 L -> <= 330 L`) with `sync_git_repository_shallow`, unified credential resolution, real `HEAD` SHA + dual freshness/codegraph status updates; preserve `resolve_confined_graph_dir`, `purge_confined_graph_dir`, and `index_runner`.
- `apps/web/src/features/workspaces/sources/WorkspaceSourceWebhookGuidance.tsx` -- New (`<= 100 L`): copyable webhook URL + bilingual setup steps.
- `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx` -- Render `WorkspaceSourceWebhookGuidance` when `syncMode === "WEBHOOK_PUSH"`.
- `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx` -- Pass `datasourceId={editingDatasource?.id ?? activeDatasourceId}` (keep `<= 398 L`).
- `apps/web/src/i18n/locales/epic18_sources_labels{,_fr,_en}.ts` -- Add typed FR/EN `webhookGuidance` labels.
- Scout pack: `.agent_check/tmp/scout_pack-story-real-git-clone-indexing-ephemeral-ssh-transport-and-sync-status.md`.

## Tasks & Acceptance

**Execution:**
- [x] `packages/orcia-connectors/src/orcia_connectors/git_transport.py` -- Implement `sync_git_repository_shallow`, `GitShallowSyncResult`, `GitTransportError`, `GitTransportAuthError` reusing `git_probe` helpers -- `REQ-09`, `REQ-11`, `INV-1`, `INV-2`, `INV-3`.
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` -- Extend `DatasourceWebhookContext` with backward-compatible fields (`datasource_uri`, `connector_auth_mode`, `has_datasource_ssh_key`, `has_connector_ssh_key`), fix `admin:{cid}` PAT decryption fallback, and add `resolve_codegraph_ssh_private_key` -- `REQ-09`, `REQ-10`, `INV-1`, `INV-5`.
- [x] `apps/worker/src/orcia_worker/codegraph_indexer.py` -- Replace `"head-ast-ready"` stub with `sync_git_repository_shallow` (injectable `git_runner`), support Public HTTPS / PAT / SSH deploy keys, persist real `HEAD` SHA + `SYNCED`/`READY`, and propagate auth/transport failures consistently to both `freshness_status` and `codegraph_status` -- `REQ-09`, `REQ-10`, `REQ-11`, `INV-1`, `INV-2`, `INV-4`, `INV-5`.
- [x] `apps/web/src/i18n/locales/epic18_sources_labels.ts`, `epic18_sources_labels_fr.ts`, `epic18_sources_labels_en.ts` -- Add typed bilingual `webhookGuidance` copy -- `REQ-12`, `R-CORE-10`.
- [x] `apps/web/src/features/workspaces/sources/WorkspaceSourceWebhookGuidance.tsx`, `WorkspaceSourceAttachSyncFields.tsx`, `WorkspaceSourceAttachModal.tsx` -- Render copyable webhook endpoint (`/api/v1/webhooks/datasources/{id}`) and HMAC-SHA256 setup steps when `WEBHOOK_PUSH` is selected while keeping every file `<= 400 L` -- `REQ-12`, `R-CORE-11`.
- [x] `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py`, `tests/security/test_epic_18_sources_and_codegraph_security.py`, `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py`, `apps/web/src/__tests__/story-webhook-push-setup-guidance.test.tsx` -- Add AD-17 unit, security, PG18 integration, and Vitest coverage -- `REQ-09..12`, `INV-1..5`.

**Acceptance Criteria:**
- REQ-09: WHEN `codegraph_indexer` syncs a Git source, the worker shall execute `--depth=1` clone or fetch over public HTTPS, vaulted PAT, or ephemeral `0600` SSH keyfile with `GIT_TERMINAL_PROMPT=0` and `shell=False`.
- REQ-10: IF Git credentials are missing, revoked, or rejected during sync, THEN the worker shall set `freshness_status` to `SYNC_ERROR` and `codegraph_status` to `PAUSED_REFERENT_RENEWAL_REQUIRED` (or `ERROR` on non-auth failure) without `READY`.
- REQ-11: WHEN a Git sync succeeds, the worker shall persist the actual 40/64-character remote `HEAD` commit SHA in `codegraph_head_sha` along with `SYNCED`/`READY` timestamps.
- REQ-12: WHEN `WEBHOOK_PUSH` is selected in `WorkspaceSourceAttachModal`, the UI shall display the copyable datasource webhook endpoint and localized FR/EN HMAC-SHA256 setup instructions.

## Implementation Notes

- Delivered hardened shallow Git transport (`git_transport.py`, 302 L) supporting Public HTTPS, vaulted PAT (`GIT_CONFIG_COUNT=1` `http.extraHeader`), and ephemeral `0600` SSH keyfiles unlinked in `finally`, with `shell=False`, `GIT_ALLOW_PROTOCOL=http:https:ssh`, `reset --hard FETCH_HEAD` on fetch, stale dir cleanup on interrupted clone, and 40/64-char SHA verification.
- Extended `sql_datasource_freshness.py` (393 L) with backward-compatible `DatasourceWebhookContext` fields, `admin:{cid}`/legacy PAT decryption fallback, and `resolve_codegraph_ssh_private_key`.
- Replaced `"head-ast-ready"` stub in `codegraph_indexer.py` (369 L) with real shallow clone/fetch, bound-URI host/scheme validation, `workspace_id` tenant check, unified `freshness_status` + `codegraph_status` propagation, and non-retrying Dramatiq handling for deterministic validation/`NOT_FOUND` errors.
- Added `WorkspaceSourceWebhookGuidance.tsx` (94 L) with FR/EN parity in `epic18_sources_labels{,_fr,_en}.ts` wired into `WorkspaceSourceAttachSyncFields.tsx` (153 L) and `WorkspaceSourceAttachModal.tsx` (399 L).
- Verified with L1a/Security pytest (`86 passed`), Vitest full web suite (`124/124 files, 451 passed`), PG18 integration (`2 passed`), and `gate --profile post-fixer` (`PASS 6/6`).

## Plan Change Log

## Review Triage Log

| Source | Location | Claim | Verdict | Route | Evidence & Action |
|---|---|---|---|---|---|
| `arch-orcia` #1 | `codegraph_indexer.py:194-205` | `ds_ctx.datasource_uri` not checked against bound `connector_base_url` | `high` | `patch` | Verified; `ds_ctx.connector_id` + `connector_base_url` could send PAT to another host or `http://`. Enforced `validate_probe_target_matches_bound_uri`. |
| `arch-orcia` #2 | `codegraph_indexer.py:173-242` | Missing `ds_ctx.workspace_id == workspace_id` tenant isolation check | `medium` | `patch` | Verified; `get_datasource_webhook_context_from_postgres18` queries by `ds.id` only. Added `ds_ctx.workspace_id != workspace_id` guard before cred/disk ops. |
| `edge-case-hunter` #1 | `codegraph_indexer.py:116-138` | HTTPS repo with PAT connector + leftover SSH key skips PAT resolution | `medium` | `patch` | Verified; `has_connector_ssh_key`/`has_datasource_ssh_key` forced SSH even when `connector_id` uses `PERSONAL_ACCESS_TOKEN`. Scoped fallback to `connector_id is None`. |
| `edge-case-hunter` #2 / `arch-orcia` #3a | `codegraph_indexer.py:194-224` | URI validation / `confined_dir` outside `try:` leaves `INDEXING` stuck | `medium` | `patch` | Verified; moved URI validation, bound check, credential lookup, and `confined_dir` setup inside `try:` so failures persist `SYNC_ERROR`+`ERROR`. |
| `arch-orcia` #3b | `codegraph_indexer.py:284-338` | Deterministic errors re-raised into `@dramatiq.actor(max_retries=3)` | `medium` | `patch` | Verified; suppressed Dramatiq retries in `codegraph_indexer_actor` on deterministic `UnsafeConnectorEndpointUrlError`, `ValidationDomainError`, and `NOT_FOUND`. |
| `edge-case-hunter` #3 / `arch-orcia` #4b | `git_transport.py:135-150` | Subsequent `fetch` updates `FETCH_HEAD` without updating working tree | `medium` | `patch` | Verified; added `git -C <dir> reset --hard FETCH_HEAD` after `fetch` succeeds. |
| `edge-case-hunter` #4 / `arch-orcia` #4a | `git_transport.py:151-168` | Non-empty `target_dir` without `.git` causes `git clone` failure | `medium` | `patch` | Verified; cleared stale non-empty dir without `.git` via `shutil.rmtree(target_dir)` before `clone`. |
| `edge-case-hunter` #5 | `git_transport.py:160-166` | Commit SHA in `target_ref` fails `git clone --branch` | `low` | `reject` | Low everyday likelihood (`target_ref` is branch/tag in UI); adding `git init`+`fetch` flow adds subprocess complexity outside plan. |
| `arch-orcia` #4c | `git_transport.py:161-166` | `refs/heads/-evil` strips prefix to `-evil` | `low` | `patch` | Verified; rejected empty or leading-`-` `branch_name` after stripping `refs/heads/`/`refs/tags/`. |
| `arch-orcia` #5 | `enterprise_connectors_crypto.py:68-90` & `git_transport.py:112` | Missing `GIT_ALLOW_PROTOCOL` and pre-existing `.internal` host policy | `low` | `patch`/`defer` | Added `GIT_ALLOW_PROTOCOL=http:https:ssh` in `_build_git_env` (`patch`); `_validate_safe_host` `.internal` support is pre-existing Story 1 behavior (`defer`). |
| `edge-case-hunter` #6 / `arch-orcia` #6a | `WorkspaceSourceWebhookGuidance.tsx:25-37` | Missing `navigator.clipboard` sets `copied=true` falsely | `low` | `patch` | Verified; changed fallback when `clipboard.writeText` is absent to `setCopied(false)`. |
| `arch-orcia` #6b | `codegraph_indexer.py:30`, `git_transport.py:16`, `codegraph_indexer.py:324` | `_internal` / sibling helper imports & pre-existing actor default cipher | `low` | `reject`/`defer` | `lint-imports` passes (`0` violations) and matches plan Code Map (`reject`); actor DB/cipher bootstrap is pre-existing Story 18.2 scope (`defer`). |
| `verification-gap` #1 | `git_transport.py:198` | `runner=None` (`_default_git_runner` / `shell=False`) unverified | `medium` | `patch` | Added unit test invoking `sync_git_repository_shallow(..., runner=None)` with `create_subprocess_exec` monkeypatched. |
| `verification-gap` #2 | `codegraph_indexer.py:194-197` | Pre-credential SSRF / flag-injection guard unverified at worker boundary | `medium` | `patch` | Added unit test on `execute_codegraph_index_job_async` asserting SSRF/flag-injection fails before cred/disk ops and writes `SYNC_ERROR`+`ERROR`. |
| `verification-gap` #3 | `git_transport.py:242-251` | Non-zero `rev-parse` exit and stderr scrubbing unverified | `medium` | `patch` | Extended `test_shallow_sync_rejects_invalid_sha_and_classifies_failures` with `rev-parse` `rc=128` + scrubbed stderr assertion. |

## Design Notes

- **Credential & Public HTTPS Precedence:** Public HTTPS (`connector_id is None`, no SSH key, `http(s)://` URI, `codegraph_auth_mode != "WORKSPACE_LEAD_TOKEN"`) proceeds with `pat_token=None, ssh_private_key_pem=None`. SSH URIs (`ssh://`, `git@...`) or `SSH_DEPLOY_KEY` connectors require a decrypted `ssh-datasource:{id}` or `ssh-connector:{cid}` key; otherwise fail with `PAUSED_REFERENT_RENEWAL_REQUIRED` + `SYNC_ERROR`. Connector PAT / `WORKSPACE_LEAD_TOKEN` keeps calling `resolve_codegraph_indexer_token` so existing unit-test monkeypatches remain green (`INV-5`).
- **Ephemeral SSH Key Safety:** Reuse `tempfile.mkstemp(prefix="orcia-ssh-", suffix=".pem")` + `os.fchmod(fd, 0o600)` + `GIT_SSH_COMMAND` with `shlex.quote(key_path)`, `StrictHostKeyChecking=accept-new`, `UserKnownHostsFile=/dev/null`, `GlobalKnownHostsFile=/dev/null`, `IdentitiesOnly=yes`, `BatchMode=yes`, and unlink in `finally:`.
- **Single Canonical Layer:** Put functional transport/worker/status tests in `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py` and security-negative tests (ephemeral keyfile cleanup on crash, PAT/PEM log redaction, flag-injection/SSRF rejection) in `tests/security/test_epic_18_sources_and_codegraph_security.py` with zero mirror duplication.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariant |
|---|---|---|---|
| L1a (Unit) | Create | `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py` | Verifies shallow clone/fetch argv/env, public/PAT/SSH transport, real `HEAD` SHA parsing, `index_runner` preservation, and synchronized failure status propagation (`REQ-09`, `REQ-10`, `REQ-11`, `INV-4`, `INV-5`). |
| L1b (Vitest UI) | Create | `apps/web/src/__tests__/story-webhook-push-setup-guidance.test.tsx` | Verifies `WEBHOOK_PUSH` copyable endpoint URL, unsaved placeholder hint, FR/EN i18n parity, and copy action in `WorkspaceSourceAttachModal` (`REQ-12`, `R-CORE-10`). |
| L2 (PG18 Integration) | Extend | `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` | Verifies real PG18 `execute_codegraph_index_job_async` credential decryption (vaulted PAT & SSH deploy key), `codegraph_head_sha` persistence, and `freshness_status`+`codegraph_status` consistency on `SharedIntegrationTopology` (`REQ-09`, `REQ-10`, `REQ-11`, `INV-1`, `INV-4`). |
| L3 (Contract / OpenAPI) | N/A | N/A | No OpenAPI schema or FastAPI endpoint contract changes (`POST /api/v1/webhooks/datasources/{datasource_id}` already exists). |
| L4 (LLM / Evals) | N/A | N/A | No LLM prompts, agents, or RAG eval pipelines modified; `$0` CI preserved. |
| Security | Extend | `tests/security/test_epic_18_sources_and_codegraph_security.py` | Negative tests for `0600` ephemeral SSH keyfile cleanup on success & crash, anti-SSRF / `target_ref` flag-injection rejection, and zero PAT/PEM echo in exceptions/logs (`INV-1`, `INV-2`). |
| L5 (E2E) | N/A | N/A | Existing Playwright suite covers `WEBHOOK_PUSH` selection in attach modal (`17-workspace-sources-codegraph-dna-and-ontology.spec.ts`); UI guidance is fully verified at L1b without adding E2E flakiness. |

**Commands:**
- `.venv/bin/pytest tests/unit/connectors/test_git_transport_and_codegraph_indexer.py tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py tests/security/test_epic_18_sources_and_codegraph_security.py` -- expected: exit 0, all L1a & Security tests pass.
- `pnpm --filter @orcia/web test -- --run src/__tests__/story-webhook-push-setup-guidance.test.tsx src/__tests__/story-guided-git-sources-onboarding-and-unified-health.test.tsx` -- expected: exit 0, all Vitest UI tests pass.
- `.venv/bin/pytest tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` -- expected: exit 0 on PG18 `SharedIntegrationTopology`.
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --story-id story-real-git-clone-indexing-ephemeral-ssh-transport-and-sync-status` -- expected: exit 0 (`ruff`, `mypy`, `lint-imports`, `lint_spine.py`, `diff-cover >= 80%`).
