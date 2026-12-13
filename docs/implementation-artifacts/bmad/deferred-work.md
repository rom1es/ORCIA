- source_plan: `docs/implementation-artifacts/bmad/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur-plan.md`
  summary: Wire `AssistantProcessLauncherService` in-memory fallback (`_execute_in_process_until_wait_async`) to `AdaptiveHumanGateService` via DI port when DBOS durable backend is unavailable.
  evidence: `assistant_process_launcher.py:247-272` has no `human_service` dependency injected; adding a new public constructor parameter is outside the current story's diff scope.
- source_plan: `docs/implementation-artifacts/bmad/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur-plan.md`
  summary: Add an Alembic partial unique index on `gate_evaluations (run_id, step_execution_id) WHERE gate_type = 'HUMAN' AND status = 'PENDING_HUMAN_REVIEW'` to eliminate concurrent DBOS bridge TOCTOU races.
  evidence: `human_gate_bridge.py` performs application-level deduplication; adding a PG18 partial unique index requires a new Alembic DDL migration outside this story's scope.
- source_plan: `docs/implementation-artifacts/bmad/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur-plan.md`
  summary: Purge residual hardcoded `PAYBUILD-101` / `MCIA-101` issues from `AtlassianJiraConnector._issues` (`orcia_connectors/adapters/atlassian_jira.py:37-44`).
  evidence: `ACTION_ITEM-33.2` AC (`R-CORE-10`) targets `MultiProjectJiraStagedActionService` (`jira_actions.py`), whereas `AtlassianJiraConnector` is an outside-scope connector adapter.
- source_plan: `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-05-agentic-authz-tool-security-and-redaction-matrix-plan.md`
  summary: Enforce workspace membership checks on `executions_trace.py` HTTP/SSE routes (`GET /{id}`, `/trace-stream`, `/synthesize-now`, `/cancel`, `/approve-write`) using `get_session_snapshot(..., workspace_id=...)`.
  evidence: Verified at `apps/api/src/orcia_api/routers/executions_trace.py:155-296`: handlers resolve the caller but call `runtime.get_session_snapshot(execution_id)` without checking caller access to `snapshot.workspace_id`. Pre-existing route gap outside `AD17-05`'s domain-service scope (`L2`/`L3` N/A).
- source_plan: `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-06-l4a-l4b-split-and-budgeted-live-model-evals-plan.md`
  summary: Forward `LlmEndpointConfig.max_tokens_budget` / `max_output_tokens` through `LlmStreamRequest` and `build_provider_request_body` in `orcia_core` (`llm_provider_parsing.py`).
  evidence: Verified at `packages/orcia-core/src/orcia_core/orchestration/llm_provider_parsing.py:56-91`: `build_provider_request_body` does not forward `ep.max_tokens_budget` for OpenAI-compatible or Gemini dialects (pre-existing gap outside `AD17-06` test-harness scope).
- source_plan: `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-workspace-datasource-uri-authorization-and-rag-parity-plan.md`
  summary: Support subpath prefix matching in `MatrixPermissionEvaluator.get_catalog_acl_by_uri` (requires splitting `evaluator.py`, currently `398/400 L`).
  evidence: Verified at `packages/orcia-core/src/orcia_core/permissions/evaluator.py:114-115`: `get_catalog_acl_by_uri` uses exact equality and `evaluator.py` is frozen in Story 3.
- source_plan: `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-workspace-datasource-uri-authorization-and-rag-parity-plan.md`
  summary: Add `LEFT JOIN enterprise_connectors` `ec.base_url` fallback parity to single-row `get_workspace_datasource_from_postgres18`.
  evidence: Verified at `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py:343-368`: single-row getter uses `_SELECT_DATASOURCES_SQL` without connector fallback (unused by assistant auth).
