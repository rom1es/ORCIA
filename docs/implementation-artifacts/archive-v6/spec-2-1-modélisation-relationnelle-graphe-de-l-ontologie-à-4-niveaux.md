---
title: 'Story 2.1: Relational-Graph Modeling of the 4-Level Ontology & Active Triple Execution'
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

**Problem:** Business, architecture, and engineering teams use different vocabularies to refer to the same critical assets, causing ambiguities in Blackboard deliverables and RAG queries.

**Approach:** Create Alembic revision `0006_story_2_1_ontology_4_levels.py` (`ontology_concepts`, `ontology_relations`, `ontology_axioms` with `UUIDv7` keys), implement in `packages/orcia-core/ontology/{models.py,resolver.py}` the 4-level hierarchical CTE resolver (`1_ENTERPRISE -> 2_DOMAIN -> 3_TEAM [Parent Team -> Sub-Team] -> 3_WORKSPACE -> 4_RUN_EPHEMERAL`) in `< 15 ms` (`NFR-PERF-3`), block any contradiction of an `immutable: true` axiom with `HTTP 422 ERR_ONTOLOGY_CONFLICT`, and enable triple execution (Blackboard validation, `ProfileSemanticTranslator` for the 6 human profiles, and RAG semantic expansion).

## Boundaries & Constraints

**Always:**
- Maintain `0` `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, or `litellm` imports in `packages/orcia-core/ontology/`.
- Resolve the 4-level hierarchy in `< 15 ms` (`NFR-PERF-3`) and verify `immutable: true` axioms along `canonical_term` and `parent_concept_id` (including between Sub-Team `3_TEAM` and Parent Team `3_TEAM`).
- Expose the 4-column view in `@orcia/ui` (`OntologyAndKbExplorerPanel.tsx`) with Human Profile translation selector and default empty state.

**Never:**
- Never include in the effective ontology a `4_RUN_EPHEMERAL` concept whose `snapshot_branch_status` branch is `SUPERSEDED`.
- Never allow a `READ_ONLY_OBSERVER` (`OBSERVER` / `BU_DIRECTOR`) to mutate an ontology concept (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`).

</frozen-after-approval>

## Code Map

- `infra/migrations/versions/0006_story_2_1_ontology_4_levels.py` — `ontology_concepts`, `ontology_relations`, and `ontology_axioms` tables.
- `packages/orcia-core/src/orcia_core/ontology/models.py` — `OntologyConceptEntity`, `OntologyRelationEntity`, `OntologyAxiomEntity`, `ResolvedOntologySnapshot` entities.
- `packages/orcia-core/src/orcia_core/ontology/resolver.py` — `build_ontology_resolution_cte_sql()`, `OntologyHierarchyResolver`, and `ProfileSemanticTranslator`.
- `apps/api/src/orcia_api/routers/ontology_and_rag.py` — Endpoints `/api/v1/ontology-rag/state`, `/ontology/resolve`, `/ontology/concepts`.
- `packages/ui/src/shell/OntologyAndKbExplorerPanel.tsx` — `@orcia/ui` 4-column Design System component + Human Profile selector.
- `tests/unit/test_ontology_and_what_if.py` — Unit tests, `hypothesis` properties, and FastAPI contract tests.
