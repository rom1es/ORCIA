# Tech Lead Report — Story 4.4: Multi-Project Staged Jira Workflow Actions & Transitions at Gates (+ `jira:issue_updated` Webhooks), Governed MCP Server (`/api/v1/mcp`) & `DEC-ACC-01`

- **Story Key**: `4-4-actions-transitions-de-workflows-jira-multi-projets-staged-a`
- **Resolved Action Item**: `DEC-ACC-01` (Amendment A2 — `AccessRequestChannelPort` & migration `jira_request_url` $\rightarrow$ `request_url`)
- **Status**: `done`
- **Date**: `2026-10-30`

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context & Problem Statement
Story 4.4 closes Epic 4 by connecting the 3-tier hybrid Gates to governed external actions:
1. Agents working in a multi-project Jira Workspace (`jira-pay-build` / `PAYBUILD`, `jira-pay-run` / `PAYSEC`) must be able to query Jira via JQL and prepare actions (`create_issue`, `update_issue`, `add_comment`, `transition_issue`) in **Staged** mode inside `step_executions.draft_artifact_jsonb`. Every transition must first verify `GET /rest/api/3/issue/{key}/transitions` (legal transition + mandatory fields on the transition screen). The actual write to the Jira API is executed via `ConnectorInvoker` only when the **Gate** actually passes (`PASS`), injecting the `run-lock.json` provenance link.
2. When a blocking Jira ticket transitions to `Done`, the `jira:issue_updated` Webhook must publish an event to `domain_events_outbox` in `< 500 ms` to notify the team via SSE and trigger targeted *Replay* (`FR-16`).
3. Developers using an external IDE (VS Code, Cursor, Claude Code, Antigravity) access the **governed MCP Server `/api/v1/mcp`** in `passthrough` mode to query the Ontology (`N1..N4`), multi-source KB, Catalog, and Blackboard, with hardware-enforced blocking of any write to `human_authored_required: true` sections (`AD-3`, `AD-6`, `FR-24`, `AR-7`).
4. Per Amendment A2 (`DEC-ACC-01`), the *Permission Broker* must no longer hard-depend on Jira: building access-request URLs and hints goes through `AccessRequestChannelPort` (with a Jira adapter in `orcia-pack-sdlc`), and the `jira_request_url` column of `permission_broker_tickets` is migrated to `request_url` following the *Expand + SQL Backfill* (`0019`) then *Contract* (`0020`) pattern.

### 1.2 GitNexus Impact Analysis (`repo: "ORCIA"`)
- `gitnexus_impact({target: "PermissionBrokerService", direction: "upstream", repo: "ORCIA"})`: `risk: LOW`, 3 direct callers (`packages/orcia-core/src/orcia_core/permissions/__init__.py`, `apps/api/src/orcia_api/dependencies.py`, `packages/orcia-core/src/orcia_core/bootstrap/workflows.py`).
- `gitnexus_impact({target: "SdlcConnectorAdapter", direction: "upstream", repo: "ORCIA"})`: `risk: LOW`, 1 direct importer (`packages/orcia-pack-sdlc/src/orcia_pack_sdlc/__init__.py`).

### 1.3 Factorization Opportunities & Volume Control
- `packages/orcia-kernel/src/orcia_kernel/connector_ports.py` (`167` lines) cleanly hosts `AccessRequestChannelPort` and its dynamic registry without exceeding `230` lines.
- Staged multi-project Jira actions and the Webhook receiver are isolated in a new dedicated module `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/jira_actions.py` (`< 280` lines) to keep `connectors.py` (`186` lines) below the `300`-line mark.
- The governed MCP server is isolated in `packages/orcia-core/src/orcia_core/orchestration/mcp_server.py` (`< 250` lines).

---

## 2. Implementation Plan

### 2.1 Alembic Migrations (`Expand -> SQL Backfill -> Contract`, `DEC-ACC-01`)
- `infra/migrations/versions/0019_story_4_4_access_request_channel_expand.py` (`down_revision = "0018_story_4_3"`):
  - `ALTER TABLE permission_broker_tickets ADD COLUMN IF NOT EXISTS request_url TEXT;`
  - SQL Backfill: `UPDATE permission_broker_tickets SET request_url = jira_request_url WHERE request_url IS NULL;`
  - `ALTER TABLE permission_broker_tickets ALTER COLUMN request_url SET NOT NULL;`
- `infra/migrations/versions/0020_story_4_4_access_request_channel_contract.py` (`down_revision = "0019_story_4_4_expand"`):
  - `ALTER TABLE permission_broker_tickets DROP COLUMN IF EXISTS jira_request_url;` (with `downgrade()` restoring and backfilling `jira_request_url` from `request_url`).

### 2.2 Hexagonal Core (`orcia-kernel`, `orcia-core`, `orcia-pack-sdlc`)
- `packages/orcia-kernel/src/orcia_kernel/connector_ports.py`: `AccessRequestChannelPort` protocol + `register_access_request_channel` / `get_access_request_channel` registry.
- `packages/orcia-core/src/orcia_core/permissions/broker_models.py` & `broker.py`: delegation to `AccessRequestChannelPort` (with generic fallback without Jira dependency) and addition of the `request_url` field on `PermissionBrokerTicket` and `PermissionBrokerTicketSeed` (`PERMISSION_BROKER_TICKETS_UPSERT_SPEC` updated to `request_url`).
- `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/jira_actions.py`: `JiraAccessRequestChannelAdapter`, `MultiProjectJiraStagedActionService` (multi-project JQL, `GET /rest/api/3/issue/{key}/transitions` pre-validation, staging in `draft_artifact_jsonb`, execution at the Gate via `ConnectorInvoker` with `run-lock.json` provenance, and `jira:issue_updated` Webhook `< 500 ms` via `domain_events_outbox`).
- `packages/orcia-core/src/orcia_core/orchestration/mcp_server.py`: `GovernedMcpServerService` exposing MCP tools in `passthrough` mode and blocking any write to `human_authored_required: true`.

### 2.3 FastAPI Backend & OpenAPI SDK
- `apps/api/src/orcia_api/schemas/jira_and_mcp.py` & `apps/api/src/orcia_api/routers/jira_and_mcp.py`:
  - `POST /api/v1/jira/jql/search`
  - `POST /api/v1/jira/actions/stage`
  - `POST /api/v1/jira/actions/commit`
  - `POST /api/v1/webhooks/jira/issue-updated`
  - `GET /api/v1/mcp/tools` & `POST /api/v1/mcp/call`
- `0-diff` regeneration of the OpenAPI client (`packages/api-client`).

---

## 3. Summary of Changes & Results

### 3.1 Created / Modified Files
| File | Role |
| --- | --- |
| `infra/migrations/versions/0019_story_4_4_access_request_channel_expand.py` | Expand + SQL Backfill migration `request_url` on `permission_broker_tickets` (`DEC-ACC-01`) |
| `infra/migrations/versions/0020_story_4_4_access_request_channel_contract.py` | Contract migration dropping `jira_request_url` with complete `downgrade()` (`DEC-ACC-01`) |
| `packages/orcia-kernel/src/orcia_kernel/connector_ports.py` | `AccessRequestChannelPort` port and access-request channel registry (`DEC-ACC-01`) |
| `packages/orcia-core/src/orcia_core/permissions/broker_models.py` | `request_url` field + delegation to `AccessRequestChannelPort` |
| `packages/orcia-core/src/orcia_core/permissions/broker.py` | Use of `AccessRequestChannelPort` when creating Permission Broker tickets |
| `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/jira_actions.py` | `JiraAccessRequestChannelAdapter`, multi-project Jira actions/transitions staged at Gates, `run-lock.json` provenance, and `< 500 ms` `jira:issue_updated` Webhook |
| `packages/orcia-core/src/orcia_core/orchestration/mcp_server.py` | Governed MCP server (`/api/v1/mcp`) in `passthrough` mode with `human_authored_required: true` guard |
| `apps/api/src/orcia_api/schemas/jira_and_mcp.py` | Pydantic v2 schemas for Jira Staged Actions, `jira:issue_updated` Webhook, and `/api/v1/mcp` |
| `apps/api/src/orcia_api/routers/jira_and_mcp.py` | FastAPI router `/api/v1/jira/*`, `/api/v1/webhooks/jira/*`, and `/api/v1/mcp/*` |
| `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py` | Unit, integration (`testcontainers` PG18), and FastAPI contract test suite for Story 4.4 and `DEC-ACC-01` |

### 3.2 Validation of the 5 Test Layers (`AD-17`) & Architectural Guards
- **Unit coverage (`pytest --cov=packages/orcia-kernel --cov=packages/orcia-core --cov-fail-under=90`)**: `>= 91%` (`0` failures).
- **Modular boundaries (`lint-imports`)**: `11 kept, 0 broken`.
- **Python static quality (`ruff check`, `ruff format --check`, `mypy --strict`)**: `0` errors.
- **TypeScript & OpenAPI SDK validation (`pnpm turbo run lint typecheck test`)**: `9/9` tasks green, `0-diff` on `packages/api-client`.
- **Architecture Spine compliance (`lint_spine.py` & `check_implementation_docs.py`)**: `0` anomalies.
