# Epic 2 Context — Living Enterprise Ontology (4 Levels) & Multi-Source Tripartite Knowledge (`AD-7`, `AD-8`, `FR-8..11`, `UX-DR12`)

- **Pure Hexagonal Core (`packages/orcia-core/ontology` & `packages/orcia-core/rag`)**: Zero imports of `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, or `litellm`.
- **4-Level Active Ontology (`AD-7`, `FR-8`, `FR-9`)**:
  - `1_ENTERPRISE -> 2_DOMAIN -> 3_TEAM (Parent Team -> Sub-Team) -> 3_WORKSPACE -> 4_RUN_EPHEMERAL`.
  - Hierarchical recursive CTE resolution in `< 15 ms` (`NFR-PERF-3`), rejecting any contradictory override of an `immutable: true` axiom with `HTTP 422 ERR_ONTOLOGY_CONFLICT` (**RFC 9457**).
  - Triple active execution: Blackboard schema/cardinality validation, `ProfileSemanticTranslator` (6 human profiles), and semantic expansion of RAG queries.
  - Branch-isolated `4_RUN_EPHEMERAL` extraction (`introduced_in_snapshot_id`, marked `SUPERSEDED` after Replay), *What-If* impact simulator (`ImpactSimulatorService`), and governed promotion `L4 -> L3 -> L2 -> L1`.
- **3-Regime Differentiated Indexing, Hybrid RAG & Tripartite Graph (`AD-8`, `FR-10`, `FR-11`, `UJ-10`)**:
  - Regime 1 (`DOC_PARENT_CHILD`): Confluence CQL (`orcia-kb`, excluding `draft`/`archived`) and reference Jira JQL with contextual header `[Source Alias: Space/Project > Parent > Title | Ontology Concepts]`.
  - Regime 2 (`CODE_AST_GRAPH`): Python AST syntactic splitting by symbol + `CodeGraphEdge` (`IMPORTS`, `DEFINES`, `CALLS`, `TESTED_BY`, `IMPLEMENTS_CONCEPT`).
  - Regime 3 (`DB_DDL_ONLY`): DDL schema only (`CREATE`/`ALTER`/`COMMENT ON`), rejecting any transactional query (`INSERT`, `UPDATE`, `DELETE`, `COPY`, `SELECT ... FROM`) with `HTTP 422 ERR_DDL_ONLY_TRANSACTIONAL_DATA_FORBIDDEN`.
  - Hybrid search combining `halfvec(1024)` (HNSW) + `BM25` (`tsvector` GIN) merged via *Reciprocal Rank Fusion* (`RRF`) in `< 50 ms` (`NFR-PERF-4`) with per-source *Passthrough* filtering.
  - Tripartite Graph `Confluence 1..N <-> Jira 1..N <-> Git 1..N <-> Ontology` (6 relationship types: `DOCUMENTS`, `SPECIFIES`, `FIXES`, `BLOCKS`, `IMPLEMENTS_ISSUE`, `AFFECTS_CONCEPT`), `data-freshness` component (`[STALE_WARNING]`), and `[DOC_OBSOLETE_SUSPECTED]` vs `[BUG_CODE_SUSPECTED]` qualification.
