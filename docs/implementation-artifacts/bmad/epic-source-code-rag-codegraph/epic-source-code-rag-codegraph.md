---
type: epic
title: "Source Code RAG Indexing, Workspace URI Authorization and Governed CodeGraph Tools"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-6]
sources:
  - apps/api/src/orcia_api/routers/workspace_datasources.py
  - apps/api/src/orcia_api/dependencies/core_and_lifespan.py
  - apps/api/src/orcia_api/dependencies/_assistant_guards.py
  - apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py
  - apps/api/src/orcia_api/dependencies/assistant_tools.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_workspace_datasources_sync.py
  - packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py
  - packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_catalog.py
  - packages/orcia-core/src/orcia_core/agents/governed_tool_router.py
  - packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py
  - apps/worker/src/orcia_worker/codegraph_indexer.py
  - apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py
  - infra/docker/docker-compose.yml
  - infra/k8s/base/deployment-worker-indexing.yaml
companions: []
after: []
refined: true
risk: high
---

# Source Code RAG Indexing, Workspace URI Authorization and Governed CodeGraph Tools

## Description

An architectural audit showed why ORCIA's Assistant ignores declared and synced `SOURCE_CODE` Git repositories even when the UI displays `À jour` and `READY`: datasource sync flips statuses in SQL without cloning, persists a single 1-line stub with `embedding=None`, and never dispatches `codegraph_indexer` (`engine=None` also purges graph directories); `filter_allowed_source_uris_with_evaluator` drops `https://` datasource URIs; `GitNexusMcpHttpProvider` uses a mismatched token env var and fabricates fallback spans while `codegraph_*` tools are unwired from `GovernedAssistantToolRouter`; and `POLLING_24H` (`Sonde 24h`) never polls remotes. This epic delivers truthful async Dramatiq indexing, real Git doc plus AST RAG extraction, canonical workspace URI authorization, governed `codegraph_*` Speed 2/3 tools, and SHA-gated `POLLING_24H` scheduling.

## Outcome

Workspace users attach or sync public or authenticated Git repositories, get truthful indexing health and real `Standard` mode `[S*]` citations from repository documentation, explore code symbols safely in `Approfondir` mode, and receive automatic SHA-gated `Sonde 24h` updates.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Truthful Async Sync & Dramatiq Plumbing | SQL flips `SYNCED`/`READY` synchronously; 1-line stub written; `apps/api` lacks `RedisBroker`; worker omits `codegraph_indexer` | `RedisBroker` initialized in `apps/api`; `orcia_worker.indexing_worker` loads all indexing actors; sync sets `INDEXING` and enqueues post-commit | Concurrent syncs serialize via `pg_try_advisory_lock`; `POST`/`PATCH`/`DELETE` lifecycle triggers enqueue or purge cleanly | `0` premature `READY` states; `0` `apps/api -> orcia_worker` imports (`lint-imports` = 0) | API/worker unit & PG18/Redis integration tests | `1` |
| OKR-2 | Real Git Doc + AST Indexing & RRF Hygiene | `codegraph_indexer_actor` runs with `engine=None` and writes `0` KB rows; `PARENT` chunks enter re-index queue; `NULL` vectors crowd top-5 | Worker resolves PG18 `AsyncEngine`, cipher, and optional `EmbeddingPort`; indexes `README*`/`docs/**/*.md` (`DOC_PARENT_CHILD`) + `AST_SYMBOL` + `code_graph_edges` | Re-sync prunes deleted files and legacy stubs; `codegraph_status` truthfully reports `ERROR` (`CODEGRAPH_SIDECAR_UNAVAILABLE`) when sidecar is down | Pre-filtered vector/lexical RRF CTEs return relevant repo doc chunks with active or zero embedding models (`AD-24.6`) | Worker unit & PG18 `SharedIntegrationTopology` tests | `2` |
| OKR-3 | Workspace URI Authorization & `Standard` RAG Parity | `filter_allowed_source_uris_with_evaluator` drops all `https://` datasource URIs; `_rag_search` returns `[]` without embedding model | Canonicalized active-workspace `workspace_datasources` URI prefixes pass `EvidenceTable` authorization (`Standard` cites `[S1]..[Sn]`) | Prefix confusion (`../repo-evil`, `..`) blocked; Catalog ACL / `CONFIDENTIAL_RESTRICTED` / `READ_ONLY_OBSERVER` rules override prefix match | `_rag_search` matches pre-turn RAG lexical parity with `build_websearch_or_query` at `0` active embedding models | Unit security matrix & PG18 context-assembly tests | `3` |
| OKR-4 | Governed `codegraph_*` Tools & Reliable Sidecar | `GitNexusMcpHttpProvider` reads wrong token env var and fabricates `ok=True` / `// file_path`; `codegraph_*` absent from Assistant | Token env mismatch fixed; fake `healthcheck`/`read_span` outputs removed; `PgAstFallbackCodegraphProvider` added for explicit `CODEGRAPH_PROVIDER=pg_ast` | `GovernedAssistantToolRouter` exposes 5 read-only `codegraph_*` tools in `SPEED_2`/`SPEED_3` exclusively for `READY` repos | Full `audit_ledger`, `verify_repo_access`, `<untrusted_tool_output>` wrapping; `SPEED_1_FAST` remains tool-free (`AD-25`) | Unit router/provider tests & API Speed 2/3 tests | `4` |
| OKR-5 | Automated `POLLING_24H` (`Sonde 24h`) Sweep | `POLLING_24H` datasources never refresh automatically after creation | `trigger-dispatcher` runs `git ls-remote` sweep and skips clone when remote `HEAD` equals `codegraph_head_sha` | Changed remote `HEAD` enqueues `codegraph_indexer` on `indexing` queue and updates `last_probe_at` | `$0` LLM cost on unchanged sweeps; `0` duplicate enqueues under advisory lock | Worker unit & Redis/PG18 sweep tests | `5` |

## Invariants

- **INV-1 — Architecture DAG & File Size Cap:** All modules shall preserve the `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` DAG without cycles, SDLC core coupling, or files exceeding 400 lines.
- **INV-2 — Truthful Source Health & Advisory Concurrency:** Datasource sync mutations shall serialize via `pg_try_advisory_lock` and withhold `SYNCED` or `READY` until worker indexing finishes.
- **INV-3 — Real Embeddings & Zero-Embedding Resilience:** `SOURCE_CODE` indexing shall index lexically without active embedding models while embedding `DOC_PARENT_CHILD` child chunks via `EmbeddingPort` when active.
- **INV-4 — Strict Tenant, RBAC & URI Boundary:** Workspace URI authorization shall enforce canonical path boundaries, Catalog ACL and observer precedence, and zero `gitnexus_graphs` mount on `apps/api`.
- **INV-5 — Reliable Sidecar & Governed Tool Execution:** `SPEED_1_FAST` shall remain tool-free while `SPEED_2` and `SPEED_3` execute `codegraph_*` tools through `GovernedAssistantToolRouter` without fabricated spans.
- **INV-6 — AD-17 Quality Gates:** Every story shall pass `L1a` hermetic unit tests, `L2` PG18/Redis integration tests, `diff-cover >= 80%`, Tier-1 `>= 80%`, and `lint-imports` = 0.

## Requirements

- **REQ-01 (OKR-1) — API Dramatiq RedisBroker Lifespan:** WHEN `apps/api` starts, the lifespan setup shall configure `RedisBroker` (`StubBroker` in test mode) without importing `orcia_worker`.
- **REQ-02 (OKR-1) — Unified Worker Indexing Entrypoint:** WHEN `worker-indexing` boots in Compose or Kubernetes, `orcia_worker.indexing_worker` shall register `docling_indexer`, `codegraph_indexer`, and `rag_reindexer` on queues `default` and `indexing`.
- **REQ-03 (OKR-1) — Truthful Lifecycle Sync & Post-Commit Enqueue:** WHEN `POST`, relevant `PATCH`, or `POST .../sync` runs on `SOURCE_CODE`, the API shall omit stub chunks, set `INDEXING`, and enqueue post-commit.
- **REQ-04 (OKR-1) — Advisory Lock Sync Serialization:** IF concurrent sync calls target one datasource, THEN PostgreSQL `pg_try_advisory_lock` shall serialize execution without duplicate Dramatiq enqueues.
- **REQ-05 (OKR-2) — Worker PG18 Engine & Cipher Resolution:** WHEN `codegraph_indexer_actor` executes, the worker shall resolve PG18 `AsyncEngine`, `PassthroughVaultCipher`, and optional `EmbeddingPort` and close clients in `finally`.
- **REQ-06 (OKR-2) — Git Documentation & AST Extraction:** WHEN `codegraph_indexer` indexes a Git repo, the worker shall extract Markdown into `DOC_PARENT_CHILD` and code into `AST_SYMBOL` plus `code_graph_edges`.
- **REQ-07 (OKR-2) — Incremental Re-Sync Pruning:** WHEN a Git repository re-syncs, the worker shall delete obsolete `kb_documents`, legacy stub records, and stale `code_graph_edges` for that datasource.
- **REQ-08 (OKR-2) — Reindex Exclusion & Pre-Filtered RRF:** Reindex queries shall skip `PARENT` chunks while `_SQL_HYBRID_RRF_SEARCH` pre-filters non-null vector and matching lexical `search_tsv` CTE candidates.
- **REQ-09 (OKR-2) — Decoupled Freshness & Sidecar Codegraph Status:** IF `gitnexus` sidecar is unreachable, THEN worker finalization shall set `freshness_status='SYNCED'` and `codegraph_status='ERROR'` (`READY` on PG18 AST only when `CODEGRAPH_PROVIDER=pg_ast`).
- **REQ-10 (OKR-3) — Canonical Workspace Datasource URI Authorization:** WHEN `filter_allowed_source_uris_with_evaluator` evaluates hits, it shall authorize normalized active-workspace `workspace_datasources` prefixes using `urlsplit`, `posixpath.normpath`, `..` rejection, and trailing-slash/`.git` stripping.
- **REQ-11 (OKR-3) — Security Precedence Over Workspace Prefixes:** IF a URI matches a Catalog ACL denial, `CONFIDENTIAL_RESTRICTED` rule, or `READ_ONLY_OBSERVER` restriction, THEN authorization shall deny it despite datasource prefix match.
- **REQ-12 (OKR-3) — Lexical Tool Search Parity:** IF no embedding model is active, THEN `_rag_search` (`kb.search`) shall execute lexical BM25 fallback using `build_websearch_or_query`.
- **REQ-13 (OKR-4) — Honest GitNexus Sidecar Provider:** `GitNexusMcpHttpProvider` shall read `ORCIA_CODEGRAPH_INTERNAL_TOKEN` (fallback `CODEGRAPH_INTERNAL_TOKEN`), report `ok=False` when unreachable, and return explicit unavailability instead of fake `read_span` text.
- **REQ-14 (OKR-4) — Explicit PG18 AST CodeGraph Provider:** WHEN `CODEGRAPH_PROVIDER=pg_ast` is configured, `PgAstFallbackCodegraphProvider` shall answer read-only symbol, reference, and call-graph queries from PG18 `kb_chunks` and `code_graph_edges`.
- **REQ-15 (OKR-4) — Governed CodeGraph Tool Catalog Registration:** WHEN a user runs `SPEED_2` or `SPEED_3` in a workspace with `READY` `SOURCE_CODE` repos, `GovernedAssistantToolRouter` shall expose the 5 `codegraph_*` tools.
- **REQ-16 (OKR-4) — Confined CodeGraph Tool Governance:** WHEN any `codegraph_*` tool runs, `GovernedAssistantToolRouter` shall enforce `workspace_id`, `verify_repo_access`, `audit_ledger`, and `<untrusted_tool_output>`, while keeping `SPEED_1_FAST` tool-free.
- **REQ-17 (OKR-5) — Non-Cloning `POLLING_24H` Remote Probe:** WHEN `trigger-dispatcher` sweeps `POLLING_24H` (`Sonde 24h`) sources and remote `HEAD` equals `codegraph_head_sha`, it shall update `last_probe_at` without cloning.
- **REQ-18 (OKR-5) — SHA-Change Enqueue in `POLLING_24H` Sweep:** WHEN `git ls-remote` reports a changed `HEAD` SHA for a `POLLING_24H` datasource, `trigger-dispatcher` shall enqueue `codegraph_indexer` on `indexing`.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Dramatiq Plumbing, Truthful Sync State and Concurrency Guard | `REQ-01, REQ-02, REQ-03, REQ-04` | `INV-1, INV-2, INV-6` | `OKR-1` |
| **S2** | Real Git Repository Doc and AST Indexing with RRF Hygiene | `REQ-05, REQ-06, REQ-07, REQ-08, REQ-09` | `INV-1, INV-2, INV-3, INV-6` | `OKR-2` |
| **S3** | Workspace Datasource URI Authorization and RAG Parity | `REQ-10, REQ-11, REQ-12` | `INV-1, INV-3, INV-4, INV-6` | `OKR-3` |
| **S4** | Governed CodeGraph Assistant Tools and Reliable Sidecar Provider | `REQ-13, REQ-14, REQ-15, REQ-16` | `INV-1, INV-4, INV-5, INV-6` | `OKR-4` |
| **S5** | Periodic `POLLING_24H` Git Change Sweep in Trigger Dispatcher | `REQ-17, REQ-18` | `INV-1, INV-2, INV-6` | `OKR-5` |

## Done when

- `POST /datasources`, `PATCH /datasources/{id}`, `DELETE /datasources/{id}`, and `POST .../sync` use post-commit Dramatiq dispatch with `pg_try_advisory_lock` and truthful `INDEXING` state (`OKR-1`, `INV-1`, `INV-2`).
- `codegraph_indexer_actor` runs cleanly via `orcia_worker.indexing_worker`, indexes repository docs and AST into PG18, prunes stale rows, and sets decoupled `freshness_status`/`codegraph_status` (`OKR-2`, `INV-2`, `INV-3`).
- `Standard` mode (`SPEED_1_FAST`) answers `"a quoi sert ORCIA"` citing `[S*]` from indexed Git repo docs with strict canonical URI authorization and zero prefix-confusion leaks (`OKR-3`, `INV-3`, `INV-4`).
- `Approfondir` (`SPEED_2`/`SPEED_3`) exposes governed `codegraph_*` tools for `READY` repos with honest sidecar failure reporting and `PgAstFallbackCodegraphProvider` support (`OKR-4`, `INV-4`, `INV-5`).
- `trigger-dispatcher` runs SHA-gated `POLLING_24H` (`Sonde 24h`) sweeps at `$0` LLM cost, and all `AD-17` static, unit (`>=80%` `diff-cover` + Tier-1), and `SharedIntegrationTopology` PG18/Redis tests pass (`OKR-5`, `INV-6`).

## Boundaries

- Non-goal: Never mount `gitnexus_graphs` in `:ro` mode onto `apps/api`; `codegraph_read_span` remains the sole canonical bounded code reader.
- Non-goal: Do not enable LLM tool calling inside `SPEED_1_FAST` (`AD-25` `< 50 ms` pre-fetch and `< 1.2 s` TTFT budget).
- Non-goal: Do not add Python or TypeScript dependencies outside `docs/architecture/ARCHITECTURE-SPINE.md`.
- Touch point: `packages/orcia-connectors/src/orcia_connectors/git_transport.py` — consumed for shallow clone/fetch and `ls-remote`; owner: `epic-github-connector-and-git-sources-ux`.

## References

- spine — `docs/architecture/ARCHITECTURE-SPINE.md`, AD-8, AD-17, AD-19, AD-20, AD-24, AD-25
- adr — `docs/architecture/adr/AD-08-indexation-differenciee-incrementale-multi-sources-vecteurs.md`, Multi-Source Indexing Regimes
- adr — `docs/architecture/adr/AD-24-hub-des-modeles-ia-fiable-decouverte.md`, Real Embeddings & `SOURCE_CODE` Decoupling
- adr — `docs/architecture/adr/AD-25-unified-assistant-turn-engine-single-process.md`, 3-Speed Assistant & `GovernedAssistantToolRouter`
- prior-epic — `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/epic-github-connector-and-git-sources-ux.md`, Requirements

## Notes

- Decision (2026-12-13): Slice into 5 sequential incremental stories (`S1 -> S2 -> S3 -> S4`, plus `S5` after `S1` and `S2`) covering Dramatiq plumbing, real Git doc+AST indexing, workspace URI authorization, governed `codegraph_*` tools, and `POLLING_24H` scheduling.
- Decision (2026-12-13): Decouple `freshness_status='SYNCED'` from `codegraph_status`; when `gitnexus` sidecar is offline, mark `codegraph_status='ERROR'` (`CODEGRAPH_SIDECAR_UNAVAILABLE`), and mark `READY` on PG18 AST only when `CODEGRAPH_PROVIDER=pg_ast` is explicitly configured.
- Decision (2026-12-13): Do not mount `gitnexus_graphs` onto `apps/api`; `codegraph_read_span` remains the single canonical bounded code reader.
