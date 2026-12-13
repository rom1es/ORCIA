---
id: 3
type: story
title: "Workspace Datasource URI Authorization and RAG Parity"
parent: "epic-source-code-rag-codegraph"
covers: [REQ-10, REQ-11, REQ-12]
okrs: [OKR-3]
invariants: [INV-1, INV-3, INV-4, INV-6]
context:
  - apps/api/src/orcia_api/dependencies/_assistant_guards.py
  - apps/api/src/orcia_api/routers/_assistant_context_assembly.py
  - apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py
after: [2]
refined: true
hitl: false
risk: high
---

# Workspace Datasource URI Authorization and RAG Parity

## Description

Updates `filter_allowed_source_uris_with_evaluator` to authorize canonicalized URI prefixes of attached `workspace_datasources` for the active workspace while preserving strict tenant, Catalog ACL, confidential, and observer guards, and brings lexical `build_websearch_or_query` parity to `_rag_search` (`kb.search`) so `Standard` mode cites repository documentation `[S1]..[Sn]`.

## Requirements

- **REQ-10 (OKR-3) — Canonical Workspace Datasource URI Authorization:** WHEN `filter_allowed_source_uris_with_evaluator` evaluates hits, it shall authorize normalized active-workspace `workspace_datasources` prefixes using `urlsplit`, `posixpath.normpath`, `..` rejection, and trailing-slash/`.git` stripping.
- **REQ-11 (OKR-3) — Security Precedence Over Workspace Prefixes:** IF a URI matches a Catalog ACL denial, `CONFIDENTIAL_RESTRICTED` rule, or `READ_ONLY_OBSERVER` restriction, THEN authorization shall deny it despite datasource prefix match.
- **REQ-12 (OKR-3) — Lexical Tool Search Parity:** IF no embedding model is active, THEN `_rag_search` (`kb.search`) shall execute lexical BM25 fallback using `build_websearch_or_query`.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Architecture DAG & `<= 400 L` files), `INV-3` (`AD-24.6` zero-embedding resilience), `INV-4` (Strict Tenant, RBAC & URI Boundary per `AD-06`, `AD-14`, `AD-21`, `AD-25`), `INV-6` (`AD-17` Quality Gates)
- Architecture guardrails: Pre-turn RAG in `SPEED_1_FAST` remains `< 50 ms` (datasource URI prefix list loaded once per turn in parallel inside `prepare_server_source_uri_authorizer` / `assemble_real_workspace_context_for_turn_async`); zero client-supplied allowlists (`reader_allowed_source_uris` remains banned per `AD-25`).
- Must not change: `SPEED_1_FAST` tool-free execution path (`AD-25`), `PermissionBrokerService` policy matching for unattached URIs, or cross-workspace non-enumerable `403`/`404` isolation (`AD-14`).

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-10 | Given workspace `ws-orcia` attaches `https://github.com/romles/ORCIA.git`, when hit URI is `https://github.com/romles/ORCIA/blob/<sha>/README.md` vs `.../ORCIA-evil` or `/../secret`, then authorizer filters | Exact base URI and bounded `/...` subpaths allowed; `ORCIA-evil`, `..` traversal, query-smuggled, and cross-workspace URIs denied | `L1a` unit security matrix |
| REQ-11 | Given an attached datasource URI with explicit Catalog ACL deny, `confidential://` scheme, or `READ_ONLY_OBSERVER` caller, when authorizer runs, then deny wins | `EvidenceTable` excludes the denied URI and never leaks protected snippets | `L1a` negative RBAC/ACL unit tests |
| REQ-12 | Given an indexed repo in PG18 and either active or zero embedding model, when `Standard` mode or `_rag_search` queries `"a quoi sert ORCIA"`, then hits return | `EvidenceTable` includes `[S1]` citing `.../README.md` alongside `[G*]` ontology items | `L1a` + `L2` PG18 context-assembly test |

Verify: Asking `"a quoi sert ORCIA"` in `Standard` mode (`SPEED_1_FAST`) on workspace `ws-orcia` with an indexed Git repository returns `[S1]` citing `https://github.com/romles/ORCIA/blob/<sha>/README.md` in `EvidenceTable`, both with and without an active embedding model.

## References

- parent — `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/epic-source-code-rag-codegraph.md`, section Requirements
- guards — `apps/api/src/orcia_api/dependencies/_assistant_guards.py`, `filter_allowed_source_uris_with_evaluator` & `prepare_server_source_uri_authorizer`
- context-assembly — `apps/api/src/orcia_api/routers/_assistant_context_assembly.py`, `assemble_real_workspace_context_for_turn_async`
- rag-tool — `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py`, `_rag_search`
- queries — `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py`, `list_workspace_datasources_from_postgres18`

## Notes

- High-risk security check: Canonicalize both datasource URIs and candidate URIs with `urllib.parse.urlsplit` (lowercase scheme & netloc, reject userinfo/fragments, reject `..` segments before `posixpath.normpath`, strip trailing `/` and `.git`), and require `candidate == base or candidate.startswith(base + "/")`.
- Note on paused datasources: Exclude datasources in `PAUSED_REFERENT_RENEWAL_REQUIRED` or belonging to another workspace from the authorized URI set.
