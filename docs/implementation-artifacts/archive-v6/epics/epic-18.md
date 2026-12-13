## Epic 18: Multi-Nature Redesign of Workspace Sources (`/workspaces/$wsId/sources`), Differential Freshness Engine (`SHA-256` & `24h` Probe), Standardized `codegraph-mcp` Tool Contract & Sovereign `GitNexus` Service

Strictly decouple **Enterprise Connectors** (global infrastructure administered once in `/settings`) from **Workspace Sources** (attached by each team in `/workspaces/$wsId/sources`), support their real quadruple nature (`DOCUMENT_KB` Confluence/docs, `WORK_TRACKER` Jira, `SOURCE_CODE` Git with lightweight `$0` LLM AST indexing + deterministic `GitNexus` graph toggleable by the Workspace Lead via `SERVICE_ACCOUNT` or personal token `WORKSPACE_LEAD_TOKEN`, and `RELATIONAL_SCHEMA` DDL), industrialize the freshness engine (`WEBHOOK_PUSH` via `domain_events_outbox`, `SHA-256` *no-op* short-circuit, and lightweight `24h` probe), standardize deterministic code exploration behind the read-only `codegraph-mcp` contract (`5` agnostic `GitNexus` / `Sourcegraph SCIP` tools in `packages/orcia-connectors`), and harden the `gitnexus-mcp` Docker sidecar mounted strictly read-only (`:ro`, internal network with no Git token) (`FR-17`, `FR-23`, `FR-24`, `FR-34`, `FR-35`, `AD-17`, `AD-19`, `AD-21`).

### Story 18.1: Moving Sources to `/workspaces/$wsId/sources`, Direction C Multi-Nature Filters, `OrciaDialog` Modal & `GitNexus` Governance by Workspace Lead

As a Workspace Lead (`TEAM_LEAD` / `BU_LEAD`),
I want to view, filter by nature, attach in a centered `OrciaDialog` modal, manually sync, and govern `GitNexus` activation (using a service account or my encrypted personal token) for sources directly under `/workspaces/$wsId/sources`,
So that global administration `/settings` remains strictly dedicated to core connectors and each team controls the scope and indexing engine of its repositories and document bases (`FR-23`, `FR-34`, `AD-19`, `AD-21`).

**Acceptance Criteria:**

**Given** a user navigating to `/workspaces/$wsId/sources` or `/workspaces/$wsId` (synchronized with the space switcher and breadcrumb)
**When** the page loads
**Then** it displays the Direction C filter pills (`All | Knowledge | Backlog & Tickets | Code & Contracts | SQL Schemas`), freshness timestamp (`last_sync_at`), `fingerprint_hash`, mode (`WEBHOOK_PUSH` / `POLLING_24H`), an active `Sync` button (`POST /api/v1/workspaces/{ws_id}/datasources/{id}/sync`), and — for `SOURCE_CODE` sources — a `GitNexus` toggle (`SERVICE_ACCOUNT` vs `WORKSPACE_LEAD_TOKEN`)
**And** in `/settings`, the old residual `register-connector-form` / `datasources-table` block is permanently purged in favor of a link to `/workspaces/$wsId/sources`.

**Given** a click on `+ Attach a Source` or `Edit`
**When** the centered `OrciaDialog` modal opens (keeping Zone 4 Contextual Help `340px` visible)
**Then** it allows selecting `source_nature`, approved connector, `target_scope`, `target_ref`, `sync_mode`, RAG sync identity, and `GitNexus` options (`codegraph_enabled`, `codegraph_auth_mode`); mutation rejects `READ_ONLY_OBSERVER` (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`) and denies a plain `CONTRIBUTOR` from toggling `GitNexus` (`HTTP 403 ERR_CODEGRAPH_WORKSPACE_LEAD_REQUIRED`), while created/modified state persists completely in PostgreSQL 18 and survives `F5` reload.

### Story 18.2: Differential Freshness Engine, `Outbox` Webhooks, `SHA-256` Short-Circuit, `24h` Probe & `GitNexus` Disk Lifecycle

As a Developer or AI Agent user,
I want incoming HMAC-validated webhooks and the lightweight `24h` probe to reconcile indexes without unnecessary recomputation via the `SHA-256` fingerprint, and the indexing worker to maintain or immediately purge the `GitNexus` graph according to the Workspace Lead's choice,
So that responses and architecture reviews rely on up-to-date indexes at zero token cost on unchanged repositories (`$0` LLM on `git push` and quiet weekends) (`FR-23`, `FR-24`, `AD-12`, `AD-17`).

**Acceptance Criteria:**

**Given** an incoming Webhook event on `POST /api/v1/webhooks/datasources/{datasource_id}`
**When** the HMAC signature is verified in constant time (otherwise `HTTP 401 ERR_WEBHOOK_SIGNATURE_INVALID`) and delivery is deduplicated on `(datasource_id, delivery_key)` in `datasource_webhook_deliveries`
**Then** if `remote_fingerprint_sha256` equals `fingerprint_hash`, processing immediately short-circuits to `NO_OP_UNCHANGED` (`0` embeddings recomputed); otherwise the neutral event `DatasourceSyncRequested` is atomically published to `domain_events_outbox` for `worker-indexing`.

**Given** a source whose last signal was `> 24h` ago during `POST /api/v1/workspaces/{workspace_id}/datasources/reconcile-staleness`
**When** the lightweight `24h` probe (`RemoteFingerprintProbePort`, `$0` LLM) queries the target
**Then** a quiet repository with an unchanged fingerprint remains `SYNCED` (`last_probe_at` updated), a fingerprint drift triggers `AUTO_HEAL_DELTA_SYNC`, and a silent/unreachable source transitions to `STALE` with publication of `DatasourceFreshnessEvaluated`; furthermore, the `codegraph_indexer` actor uses `SERVICE_ACCOUNT` or `WORKSPACE_LEAD_TOKEN` (switching to `PAUSED_REFERENT_RENEWAL_REQUIRED` if the lead's token expires) and immediately purges `${GITNEXUS_STORAGE_ROOT}/{ws_id}/{ds_id}` when `codegraph_enabled` returns to `false`.

### Story 18.3: Standardized Read-Only `codegraph-mcp` Tool Contract (`5` Tools) & Review Workflows Integration

As an Architecture Agent or *Blind Hunter*,
I want to invoke a standardized, agnostic `codegraph-mcp` contract restricted read-only to `codegraph_enabled` repositories in the current workspace,
So that impact analysis and code exploration rely on a deterministic graph and bounded line ranges without naive vector chunking or silent drift against `run-lock.json` (`FR-17`, `FR-35`, `AD-19`, `AD-20`).

**Acceptance Criteria:**

**Given** `CodegraphMcpConnector` in `packages/orcia-connectors` (`5` tools: `codegraph_locate_symbol`, `codegraph_get_call_hierarchy`, `codegraph_find_references`, `codegraph_calculate_blast_radius`, `codegraph_read_span` bounded to `<= 250` lines without path traversal)
**When** an agent or the `/api/v1/workspaces/{workspace_id}/codegraph/invoke` router calls a tool
**Then** `workspace_id` is injected server-side (rejected if the repository is not `SOURCE_CODE` and `codegraph_enabled = true` in this workspace), `preview_write`/`execute_write` are rejected as read-only, a mismatch `indexed_commit_sha != run_lock_commit_sha` emits the explicit alert `GRAPH_MOVED_SINCE_RUN_LOCK`, and the provider is swappable by configuration (`CODEGRAPH_PROVIDER=gitnexus | sourcegraph_scip`).

**Given** a declarative review workflow (`packs/sdlc/workflows/wf-03-etude-architecture.yaml`)
**When** the impact study step executes via `mcp:codegraph` (`scope: read`)
**Then** the Agent Executor invokes `codegraph_calculate_blast_radius` while respecting `lint-imports` isolation (`orcia_core` never imports `orcia_connectors`) and `0-diff` OpenAPI consistency.

### Story 18.4: `docker-compose.yml` Infrastructure (`gitnexus-mcp` Isolated `:ro`), Capability Registry (`CAP-180`) & Complete `AD-17` Validation

As a Platform Administrator / DevOps Engineer,
I want to deploy the `gitnexus-mcp` sidecar in `infra/docker/docker-compose.yml` with a `:ro` mount of a dedicated volume on an internal network without Git tokens and trace all of `Epic 18` in `capabilities.yaml`,
So that local and CI architectures provide a sovereign, isolated, and 100% auditable code graph (`AD-17`, `AD-19`, `NFR-SEC`).

**Acceptance Criteria:**

**Given** `infra/docker/docker-compose.yml` and `.env.example`
**When** the stack is inspected and tested by infrastructure and security guardrails
**Then** `worker-indexing` mounts `gitnexus_graphs:/data/graphs` read-write (`GITNEXUS_CONTENT_RETENTION=symbol`), whereas `gitnexus-mcp` (`ghcr.io/abhigyanpatwari/gitnexus:latest`, `mcp --http --port 8095`) mounts `gitnexus_graphs:/data/graphs:ro`, runs on the `codegraph-internal` network (`internal: true`) with no exposed port or Git token, protected by `ORCIA_CODEGRAPH_INTERNAL_TOKEN` and container hardening (`read_only: true`, `no-new-privileges: true`), and the 9-service Helm chart is tracked in `DEVOPS-HELM-01` (`sprint-status.yaml`).

**Given** the registration of `CAP-180` (and updates to `CAP-054`/`CAP-080`) in `docs/product/capabilities.yaml` and the 4 Tech Lead reports in `docs/implementation-artifacts/tech-lead-reports/README.md`
**When** all CI gates run (`ruff`, `mypy --strict`, `lint-imports`, `lint_spine.py`, `export_openapi.py --check`, `pytest --cov-fail-under=90` + PG18 integration, `pnpm turbo run lint typecheck test`, `pnpm site:sync`, `pnpm site:check`)
**Then** all checks pass with `0` errors and zero bypasses.

---
