---
title: 'Story 2.4: Multi-Source Tripartite Graph (Confluence 1..N <-> Jira 1..N <-> Git 1..N) & [STALE_WARNING] Alerts (data-freshness)'
type: 'feature'
created: '2026-10-25'
status: 'done'
route: 'dispatch'
baseline_commit: 'd0230a1e8f92e15a7822e4f0e12d4a50b18c0e11' # pragma: allowlist secret
review_loop_iteration: 1
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/docs/implementation-artifacts/epic-2-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** In a *Brownfield* project, a Confluence specification can diverge from Git code following an evolution delivered via a subsequent Jira ticket in the `Done` state without the Confluence page having been updated. Without a tripartite graph linking `Confluence <-> Jira <-> Git`, an audit agent would wrongly classify the gap as a code bug instead of obsolete documentation (`[DOC_OBSOLETE_SUSPECTED]`).

**Approach:** Create Alembic revision `0009_story_2_4_tripartite_graph_and_stale_alerts.py` (`tripartite_trace_edges`, `kb_stale_alerts`), implement in `packages/orcia-core/rag/tripartite_and_freshness.py` the Jira key regex extractor (`extract_jira_issue_keys`), the tripartite graph with 6 relation types (`DOCUMENTS`, `SPECIFIES`, `FIXES`, `BLOCKS`, `IMPLEMENTS_ISSUE`, `AFFECTS_CONCEPT`), the `data-freshness` module (`evaluate_data_freshness` emitting `[STALE_WARNING]`), and the cross-audit `audit_doc_vs_code_divergence` (`[DOC_OBSOLETE_SUSPECTED]` vs `[BUG_CODE_SUSPECTED]` vs `[ALIGNED]`), deliver the maintenance script `05_backfill_ontology_and_rag_graph.py` (`--dry-run` / `--apply`), and expose the tripartite graph and freshness alerts in `OntologyAndKbExplorerPanel` (`@orcia/ui`).

## Boundaries & Constraints

**Always:**
- Emit the 6 tripartite relation types (`DOCUMENTS`, `SPECIFIES`, `FIXES`, `BLOCKS`, `IMPLEMENTS_ISSUE`, `AFFECTS_CONCEPT`) and raise `ResourceNotFoundError` if `mark_document_stale` is called on an unknown `doc_key`.
- Test `05_backfill_ontology_and_rag_graph.py` in `--dry-run` (0 rows persisted) and `--apply` modes on PostgreSQL 18 (`testcontainers`).

**Never:**
- Never classify as `[BUG_CODE_SUSPECTED]` a Doc vs Code divergence justified by a subsequent Jira ticket in the `Done` state linked to the Git commit (`[DOC_OBSOLETE_SUSPECTED]`).

</frozen-after-approval>

## Code Map

- `infra/migrations/versions/0009_story_2_4_tripartite_graph_and_stale_alerts.py` — `tripartite_trace_edges` and `kb_stale_alerts` tables.
- `packages/orcia-core/src/orcia_core/rag/tripartite_and_freshness.py` — `TripartiteGraphAndFreshnessService` and `extract_jira_issue_keys`.
- `infra/scripts/maintenance/05_backfill_ontology_and_rag_graph.py` — Idempotent backfill `--dry-run` / `--apply` for Epic 2.
- `packages/ui/src/shell/OntologyAndKbExplorerPanel.tsx` — `tripartite-graph-section` and `stale-alerts-section` sections with replay action `stale-alert-replay-btn-*`.
- `tests/unit/test_hybrid_rag_and_tripartite.py` & `tests/integration/test_real_containers.py` — Unit, FastAPI, and PostgreSQL 18 tests.
