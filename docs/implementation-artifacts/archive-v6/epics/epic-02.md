## Epic 2: 4-Level Dynamic Ontology, Impact Simulation (*What-If*) & Hybrid RAG on Tripartite Graph (`Confluence ↔ Jira ↔ Git`)

Enable Business Stewards, PMs, Architects, and Tech Leads (`Hélène UJ-1`, `Antoine UJ-2`, `Yanis UJ-3`, `Arthur UJ-10`) to structure and evolve the *4-level Ontology* (*1. Enterprise $\rightarrow$ 2. BU $\rightarrow$ 3. Hierarchical Team `3_TEAM` & Solution `3_WORKSPACE` $\rightarrow$ 4. Run*) with inheritance, real-time semantic extraction, *Impact Simulation (What-If)* before governed promotion, and triple active execution; to incrementally and differentially index their multiple *Confluence* spaces (`1..N confluence://` in *Parent-Child*), multiple reference *Jira* projects (`1..N jira://`), multiple *Git* repositories (`1..N git://` in *AST + Code Graph*), and DB schemas (`db://`) within a *Multi-Source Tripartite Graph `Confluence ↔ Jira ↔ Git`* (`halfvec(1024)` + BM25) per Workspace; and to detect/resolve any documentation staleness (`[STALE_WARNING]`, `data-freshness` block) in module **🧬 4. Ontology & KB**.

### Story 2.1: Relational-Graph Modeling of the 4-Level Ontology (`3_TEAM` Team Tree & `3_WORKSPACE` Solution), CTE Inheritance (`< 15 ms`) & Triple Active Execution

As a Business Steward, Team Lead, or IT Architect (`Hélène UJ-1`, `Antoine UJ-2`, `Marc UJ-5`),
I want to structure the Ontology into 4 hierarchical levels (`1_ENTERPRISE`, `2_DOMAIN`, `3_TEAM` along the `Parent Team -> Sub-Team` tree and `3_WORKSPACE` specific to each software solution, `4_RUN_EPHEMERAL`) with axiom inheritance, business synonyms, and triple active execution (Blackboard/Template typing, Human Profile translation, RAG expansion & axiom checks),
So that a team's shared vocabulary is automatically shared across all its software solutions while allowing each Workspace to add its own application concepts with `< 15 ms` resolution (`FR-8`, `FR-10`, `AD-7`, `NFR-PERF-3`).

**Acceptance Criteria:**

**Given** the Alembic migration creating the `ontology_concepts`, `ontology_relations`, and `ontology_axioms` tables indexed on `(level, scope_id, canonical_term)`
**When** the `packages/orcia-core/ontology` engine resolves the effective ontology for a *Workspace* (software solution) or a *Workflow Run*
**Then** the PostgreSQL 18 recursive CTE query merges in priority order `4_RUN_EPHEMERAL -> 3_WORKSPACE -> 3_TEAM [Sub-Team -> Parent Team] -> 2_DOMAIN -> 1_ENTERPRISE` in `< 15 ms` (up to $10^6$ concepts/relations, `NFR-PERF-3`)
**And** a concept defined at Level 1 (e.g., `"Strategic Asset"`) or at Level `3_TEAM` of a parent team is automatically inherited by all its sub-teams and all its solution `Workspaces`, and can be linked to a local synonym (e.g., `"Tier-1 Microservice"`) in `profile_translations_jsonb`, whereas any specialization attempt violating a parent axiom marked `immutable: true` raises a blocking `ONTOLOGY_CONFLICT` error (`FR-8`, `AD-7`).

**Given** an active ontology resolved for a step
**When** the execution service activates the ontology across its 3 planes (`FR-10`)
**Then** (1) the schema validator verifies that *Blackboard* and *Artifact Template* entities comply with ontological types and cardinalities, (2) `ProfileSemanticTranslator` translates concepts according to the signed-in *Human Profile* archetype (`Executive`, `PM/Business`, `Architect/Dev`, `SecOps`), and (3) the expansion engine enriches RAG queries with synonyms and related concepts while detecting banned/ambiguous terms
**And** unit tests (`pytest` + `hypothesis`) and integration tests (`testcontainers` PostgreSQL 18) cover $\ge 90\%$ of `packages/orcia-core/ontology`.

### Story 2.2: Real-Time Ontology Extraction (L4 Branch-Isolated), Impact Simulation (*What-If*) & 4-Column Explorer

As a Product Manager, Tech Lead, or Steward (`Hélène UJ-1`, `Yanis UJ-3`),
I want to extract new concepts on the fly at Level 4 (Run) isolated on the active branch, simulate the impact (*What-If*) prior to any modification or promotion, and drive governed promotion in the 4-Column Ontology Explorer,
So that at least 5 concepts discovered during execution are capitalized into the Team or BU Ontology without ever polluting a Replay or breaking existing workflows (`FR-9`, `AD-7`, `UX-DR14`).

**Acceptance Criteria:**

**Given** a new business term or rule resolved during conversation or KB analysis
**When** the ontology extractor records the concept at level `4_RUN_EPHEMERAL` with the `introduced_in_snapshot_id` reference
**Then** the resolution CTE includes this L4 concept only for steps belonging to the `ACTIVE` snapshot lineage (automatically excluding any L4 concept from a `SUPERSEDED` branch after a *Replay*, `AD-7`)
**And** a promotion proposal card (badge `{colors.ontology-cyan}` `#0284C7`) is submitted for governance toward Level 3 (Tech Lead / PM approval) or Levels 2 and 1 (Steward Human Gate).

**Given** a user opening module **🧬 4. Ontology & KB** (`g o`, `UX-DR14`) and selecting a concept to promote or modify an axiom
**When** they open the `TermPromotionDrawer` and launch the **Ontological Impact Simulation (*What-If*)**
**Then** `ImpactSimulatorService` executes a graph traversal (CTE across `ontology_relations`, `workflow_definitions`, and `blackboard_snapshots`) and displays the exact list of impacted *Artifact Templates*, Catalog *Workflows*, and active *Workflow Runs* before confirmation (`FR-9`, `AD-7`)
**And** unit tests (`Vitest` on the 4-column explorer and `pytest` on `ImpactSimulatorService`) and integration tests (`testcontainers` PG18) reach $\ge 90\%$ coverage.

### Story 2.3: Multi-Source Incremental Differentiated Indexing (N × Confluence & N × Reference Jira Projects *Parent-Child*, N × Code Repos *AST + Code Graph*, DB Schema) & `halfvec(1024)` + BM25 Hybrid Search

As a Tech Lead or Architect (`Yanis UJ-3`, `Arthur UJ-10`),
I want to incrementally index according to 3 tailored regimes a Workspace's multiple Confluence spaces and multiple reference Jira projects with *Parent-Child* chunking, its multiple Git repositories with *AST + cross-repo Code Graph* syntactic chunking, and only the DDL schema of its `db://` databases into `halfvec(1024)` vectors paired with BM25,
So that agents retrieve exact context in `< 50 ms` across all repositories and spaces of the software solution without suffering from the "wiki graveyard syndrome" or splitting code functions in half (`FR-23`, `AD-8`, `AR-6`, `NFR-PERF-3`).

**Acceptance Criteria:**

**Given** the Alembic migration creating `kb_documents`, `kb_chunks` (with `workspace_id`, `datasource_id`, HNSW index on `embedding halfvec(1024)`, and GIN index on `search_tsv tsvector`), and `code_graph_edges`
**When** the `docling_indexer` Dramatiq worker indexes or incrementally updates (by `SHA-256` delta on each Git repo, `page.version.number` on each Confluence space, or `updated` timestamp on each Jira project in the Workspace) the sources enrolled via `init-datasource`
**Then** it strictly applies the **3 indexing regimes (`AD-8`)**:
1. **Regime 1 — Documentation, Multi-Confluence Spaces (`1..N confluence://`) & Multi-Reference Jira Projects (`1..N jira://`)**: CQL filtering per space (`space_key`, root page, `orcia-kb` labels, exclusion of `draft`/`archived`) and JQL filtering per Jira project (only *Epics, User Stories, resolved Bugs with Root Cause, Post-mortems*); parsing via `Docling 2.142.1` into *Parent-Child* chunks where the **child chunk (`256-512` tokens)** prefixed by its *Contextual Header* (`[Source Alias: Space/Project > Parent > Title | Ontology Concepts]`) carries the `halfvec(1024)` vector, while the **parent chunk (`1024-2048` tokens)** is stored for prompt injection (and 1 unified `256-1024` token chunk per reference Jira issue).
2. **Regime 2 — Multi-Codebases (`1..N git://` via `tree-sitter 0.24.0`)**: Strict syntactic AST symbol chunking (`150-800` tokens per function/class/method/Pydantic model) across each Git repository dedicated to the Workspace and deterministic extraction of the intra- and cross-repo *Code Property Graph* (`DEFINES`, `CALLS`, `IMPORTS`, `IMPLEMENTS_CONCEPT`, `TESTED_BY`).
3. **Regime 3 — Databases (`db://`)**: Exclusive indexing of the DDL schema (`CREATE TABLE`, foreign keys, comments) and its ontological mapping (**0 transactional rows** indexed in RAG).

**Given** a search query issued by an Agent or user in a Workspace with a pinned `kb_snapshot_hash`
**When** `HybridRagService` executes the search across all Workspace sources (or a subset filtered by source `alias`)
**Then** it combines in `< 50 ms` (`NFR-PERF-3`) `halfvec(1024)` HNSW cosine similarity and PostgreSQL 18 native BM25 lexical score (`tsvector` + GIN + `A/B/C/D`-weighted `ts_rank_cd`, without any AGPL extension, `P7`) via *Reciprocal Rank Fusion (RRF, $k=60$)* while respecting Confluence/Jira/Git read restrictions source by source in *Passthrough* mode, and returns parent chunks along with their exact URI and revision
**And** unit tests (`pytest` on AST/Parent-Child chunking and RRF computation) and integration tests (`testcontainers` PG18 + `pgvector 0.8.7`) cover $\ge 90\%$ of `packages/orcia-core/rag`.

### Story 2.4: Multi-Source Tripartite Graph (`Confluence 1..N ↔ Jira 1..N ↔ Git 1..N`), `data-freshness` Block & `[STALE_WARNING]` Obsolescence Alert

As a Tech Lead or Architect (`Yanis UJ-3`, `Arthur UJ-10`),
I want to automatically link pages from all Confluence spaces, issues from all Jira projects, and symbols/commits from all Git repositories of a Workspace within a unified Tripartite Traceability Graph, check freshness via the `data-freshness` block, and raise a `[STALE_WARNING]` alert as soon as a document is expired or contradicted by a newer Jira issue or the code,
So that no architectural or audit decision relies on outdated documentation without immediately warning the team (`FR-23`, `AD-8`, `UX-DR11`, `UX-DR14`).

**Acceptance Criteria:**

**Given** indexing of the multiple `confluence://` spaces, multiple `jira://` projects, and multiple `git://` repositories attached to the same Workspace
**When** the cross-link extractor detects issue keys from the Workspace's various Jira projects (`[A-Z][A-Z0-9]+-[0-9]+`, e.g., `PAY-123`, `SEC-45`) in commit/PR messages of any Git repo or in pages of any Confluence space
**Then** it automatically populates the edges of the Workspace-wide **Multi-Source Tripartite Traceability Graph**: `Confluence (DOCUMENTS)` $\leftrightarrow$ `Jira (SPECIFIES / FIXES / BLOCKS)` $\leftrightarrow$ `Git Code (IMPLEMENTS_ISSUE)` $\leftrightarrow$ `Ontology (AFFECTS_CONCEPT)`, with a CTE traversal bounded to `depth <= 2` (`AD-8`, `P7`).

**Given** a document chunk or Confluence page whose `now() - last_verified_at > freshness_ttl_days` **OR** which is contradicted by a newer linked Jira issue or an updated OpenAPI contract/code in one of the Workspace's Git repos (detected during execution of the `data-freshness` workflow block or a `UJ-3` / `UJ-10` report)
**When** this document is inspected or retrieved by the RAG engine
**Then** the system automatically injects the `[STALE_WARNING]` marker into the agent context, lights up the red `!` badge (`#DC2626`, `UX-DR11`) on the **🧬 4. Ontology & KB** entry in the Sidebar, and displays in the KB explorer the list of impacted active *Workflow Runs* with update and *Replay* actions (`FR-23`, `UX-DR14`)
**And** during a Doc vs. Code audit (`UJ-10`), if the code in a Git repo differs from a Confluence page but matches a newer `Done` Jira issue linked in the Tripartite Graph, the discrepancy is classified as `[DOC_OBSOLETE_SUSPECTED]` citing the justifying Jira issue
**And** unit and integration tests cover $\ge 90\%$ of the multi-source Tripartite Graph construction and the `data-freshness` / `[STALE_WARNING]` detector.
