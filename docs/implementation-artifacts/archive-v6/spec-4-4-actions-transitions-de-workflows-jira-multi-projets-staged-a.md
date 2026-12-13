# Technical Specification — Story 4.4: Multi-Project Jira Actions & Workflow Transitions Staged at Gates (+ `jira:issue_updated` Webhooks), Governed MCP Server (`/api/v1/mcp`) & `DEC-ACC-01` (`AccessRequestChannelPort`)

- **Story Key**: `4-4-actions-transitions-de-workflows-jira-multi-projets-staged-a`
- **Related Action Item**: `DEC-ACC-01` (Amendment A2 — `AccessRequestChannelPort` & *Expand/Backfill/Contract* migration `jira_request_url` $\rightarrow$ `request_url`)
- **Epic**: Epic 4 — Execution Governance & 3-Level Hybrid Gates
- **References**: `FR-16`, `FR-24`, `AD-3`, `AD-5`, `AD-6`, `AD-11`, `AD-12`, `AD-19`, `AD-20`, `AR-7`, `NFR-EXT-1`, `DEC-ACC-01`

## 1. Functional & Architectural Objectives

1. **`DEC-ACC-01` (`AccessRequestChannelPort` & Migrations `0019` Expand / `0020` Contract)**:
   - Define `AccessRequestChannelPort` in `orcia_kernel.connector_ports` (re-exported in `orcia_kernel.ports`) to decouple `orcia_core.permissions` from Atlassian Jira (`AD-20`).
   - Provide a generic default adapter in `orcia_core.permissions` and register `JiraAccessRequestChannelAdapter` in `orcia_pack_sdlc`.
   - Add the generic `request_url` column to `permission_broker_tickets` (`0019_story_4_4_access_request_channel_expand.py`: Expand + SQL Backfill `UPDATE permission_broker_tickets SET request_url = jira_request_url WHERE request_url IS NULL` + `SET NOT NULL`), then contract `jira_request_url` (`0020_story_4_4_access_request_channel_contract.py`), while retaining `request_url` and the `jira_request_url` alias on the domain model and API schema for backward compatibility.
2. **Multi-Project Jira Actions & Transitions Staged at Gates (`orcia_pack_sdlc.jira_actions`)**:
   - Multi-project Jira routing within a Workspace by alias/role (e.g., `jira-pay-build` $\rightarrow$ `PAYBUILD`, `jira-pay-run` $\rightarrow$ `PAYSEC`) and real-time JQL querying.
   - Pre-validation of a transition (`transition_issue`) via simulation/call to `GET /rest/api/3/issue/{key}/transitions` verifying legality of the target transition and presence of mandatory transition screen fields.
   - Recording in **Staged Action** mode (`status: "STAGED"`) in `step_executions.draft_artifact_jsonb` (no external side effect before Gate passage).
   - Actual execution only upon **Gate** passage (`gate_status == "PASS"`) via `ConnectorInvoker` (`AD-12`, idempotency by `idempotency_key`), with automatic injection of the `run-lock.json` provenance link (`run_lock_sha256`, `run_id`, `step_execution_id`).
3. **`jira:issue_updated` Webhook Receiver (`< 500 ms`, `FR-16`)**:
   - Reception of the `jira:issue_updated` payload (status transition to `Done`).
   - Immediate transactional publication (`< 500 ms`) of an event to `domain_events_outbox` to notify the team via SSE and trigger targeted *Replay* of the paused Run.
4. **Governed MCP Server (`/api/v1/mcp` for external IDEs, `FR-24`, `AR-7`, `AD-3`, `AD-6`)**:
   - Exposure of MCP tools in `passthrough` mode (`ontology.query`, `kb.search`, `catalog.get`, `blackboard.read`, `blackboard.propose_draft`).
   - Hardware-enforced blocking of any write on a section or artifact marked `human_authored_required: true` (`HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED`) as well as for any `READ_ONLY_OBSERVER` caller (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`).
