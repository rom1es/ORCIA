# Deferred Work

No active deferred items.


- source_plan: `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/tickets/story-ad17-05-agentic-authz-tool-security-and-redaction-matrix-plan.md`
  summary: Enforce workspace membership checks on `executions_trace.py` HTTP/SSE routes (`GET /{id}`, `/trace-stream`, `/synthesize-now`, `/cancel`, `/approve-write`) using `get_session_snapshot(..., workspace_id=...)`.
  evidence: Verified at `apps/api/src/orcia_api/routers/executions_trace.py:155-296`: handlers resolve the caller but call `runtime.get_session_snapshot(execution_id)` without checking caller access to `snapshot.workspace_id`. Pre-existing route gap outside `AD17-05`'s domain-service scope (`L2`/`L3` N/A).
