---
title: 'Workspace Datasource URI Authorization and RAG Parity'
type: feature
ticket: '3'
created: '2026-12-13'
status: built
plan_conv_id: '173ab54a-3bb7-4a65-ab26-3932ad5a0eee'
baseline_revision: 'f98027de7e566e7a9057f64b44e7bf726487efab' # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: thorough
review_source: pinned
lenses_ran:
  - edge-case-hunter
  - verification-gap
  - arch-orcia
review_loop_iteration: 0
context:
  - apps/api/src/orcia_api/dependencies/_assistant_guards.py
  - apps/api/src/orcia_api/routers/_assistant_context_assembly.py
  - apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py
  - packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py
  - .agent_check/tmp/scout_pack-story-workspace-datasource-uri-authorization-and-rag-parity.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-10, REQ-11, REQ-12` | `INV-1, INV-3, INV-4, INV-6` | `OKR-3`

**Problem:** `filter_allowed_source_uris_with_evaluator` drops `https://` repository URIs attached via `workspace_datasources` so `Standard` mode (`SPEED_1_FAST`) omits repository `[S*]` citations, lacks centralized `READ_ONLY_OBSERVER`/`confidential://` precedence inside the evaluator guard, and `_rag_search` (`kb.search`) returns `[]` without an active embedding model instead of executing lexical BM25 fallback.

**Approach:** Add canonical URI prefix matching for active non-paused workspace datasources inside `prepare_server_source_uri_authorizer` and `filter_allowed_source_uris_with_evaluator` with strict deny-wins precedence over datasource prefixes, eliminate per-read DDL overhead in `list_workspace_datasources_from_postgres18` to preserve `< 50 ms` `SPEED_1_FAST` assembly, and bring `build_websearch_or_query` lexical BM25 parity to `_rag_search`.

## Boundaries & Constraints

**Always:**
- `INV-1`: Preserve `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` DAG (`lint-imports` = 0, import `list_workspace_datasources_from_postgres18` from public `orcia_core.bootstrap`, zero new deps outside `ARCHITECTURE-SPINE.md`), all production files `<= 400 L`.
- `INV-3`: Zero-embedding resilience (`AD-24.6`): both `SPEED_1_FAST` context assembly and `_rag_search` return authorized repo doc hits with `0` active embedding models via `build_websearch_or_query` + `execute_lexical_only_bm25_search`.
- `INV-4`: Strict tenant, RBAC & URI boundary (`AD-06`, `AD-14`, `AD-21`, `AD-25`): `candidate == base or candidate.startswith(base + "/")`, fail-closed on DB error or unknown workspace, `reader_allowed_source_uris` stays banned, `< 50 ms` `SPEED_1_FAST` pre-turn budget preserved.
- `INV-6`: Single Canonical Layer (`tests/security/` for URI auth/precedence matrix; zero `tests/unit/` mirrors), `L1a` + `L2` PG18 (`SharedIntegrationTopology`), `diff-cover >= 80%`, Tier-1 branch `>= 80%`, `mutmut >= 75%` on changed security/Tier-1 targets, `thorough` review (`arch-orcia`, `edge-case-hunter`, `verification-gap`).

**Never:**
- Alter `SPEED_1_FAST` tool-free execution path (`AD-25`), `PermissionBrokerService` matching for unattached URIs, cross-workspace non-enumerable `403`/`404` isolation (`AD-14`), or `evaluator.py` (`398 L`).
- Reach into Story `4` (`GitNexusMcpHttpProvider`, `PgAstFallbackCodegraphProvider`, `codegraph_*` tools) or Story `5` (`POLLING_24H` sweep).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-10 | Canonical workspace prefix allow | Active `ws-orcia` attaches `https://github.com/romles/ORCIA.git`; candidates: exact base, trailing `/`, `HTTPS://GITHUB.COM:443/.../README.md`, `/blob/<sha>/README.md` | Exact base and bounded `/...` subpaths allowed; `EvidenceTable` cites `[S1]` | Invalid/unattached URIs fail closed (`False`) |
| REQ-10 | Prefix confusion & smuggling deny | Candidates: `.../ORCIA-evil/README.md`, `.../ORCIA/../secret`, `%2e%2e` / `%252e%252e`, `\..\`, `user:pass@github.com/...`, `?next=evil`, `#frag`, `http://` or `:8443`, paused (`PAUSED_REFERENT_RENEWAL_REQUIRED`) or other-workspace datasource | All denied (`frozenset()` excludes them) | Malformed ports/control chars/DB load errors fail closed without raising |
| REQ-11 | Security precedence deny-wins | Attached datasource matches candidate, PLUS explicit Catalog ACL deny (`can_read_source=False` on exact, canonical, or base URI), `confidential://` scheme, `CONFIDENTIAL_RESTRICTED` non-member, or `READ_ONLY_OBSERVER` caller/header | Deny wins over datasource prefix; `EvidenceTable` excludes URI and leaks zero snippets; observer still keeps workspace blackboard | `OrciaDomainError` from `evaluate_catalog_resource` denies URI |
| REQ-12 | `_rag_search` lexical BM25 parity | `emb_port is None` or `embed_query` raises `NoActiveEmbeddingModelError`; query `"a quoi sert ORCIA"` | Calls `search_hybrid_rrf(query_text=build_websearch_or_query(query), query_embedding=None)` and authorizes hits via `prepare_server_source_uri_authorizer` | `RagReindexInProgressError` or empty query returns `[]` |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-workspace-datasource-uri-authorization-and-rag-parity.md` (note: `phase0` `preflight_story_scope.py` flagged `.../README.md` and `confidential://` as prose-regex false positives; all 4 target repo files exist).

- `apps/api/src/orcia_api/dependencies/_source_uri_canonicalizer.py` *(new, `<= 120 L`)* -- pure `is_confidential_uri`, `canonicalize_source_uri` (`urlsplit`, lowercase scheme/netloc, default-port normalization, userinfo/query/fragment/backslash/control-char rejection, raw + double-unquoted `..` rejection prior to `posixpath.normpath`, trailing `/` and non-`/.git` `.git` stripping), `canonicalize_workspace_datasource_prefixes`, `matches_workspace_datasource_prefix`.
- `apps/api/src/orcia_api/dependencies/_assistant_guards.py` (`252 -> ~335 L`) -- extend `filter_allowed_source_uris_with_evaluator` with optional `workspace_datasource_uris` & `is_observer` parameters and strict precedence (`confidential://` -> Catalog ACL exact/canonical/matching-base -> workspace blackboard -> `READ_ONLY_OBSERVER` denies datasource prefixes & non-blackboard URIs -> workspace datasource prefix -> broker); update `prepare_server_source_uri_authorizer` to load active non-paused workspace datasources once per turn via `orcia_core.bootstrap.list_workspace_datasources_from_postgres18` in parallel with `broker.list_policies_async()`; harden `_is_observer_request` for headerless test stubs.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py` (`381 -> ~397 L`) -- in `list_workspace_datasources_from_postgres18`, add engine-scoped `WeakSet[AsyncEngine]` schema-verification cache + `engine.connect()` read path AND use a dedicated `ds`-aliased `LEFT JOIN enterprise_connectors ec ON ec.id = ds.connector_id` query with `COALESCE(NULLIF(BTRIM(ds.uri), ''), ec.base_url, '')` fallback when `ds.uri` is blank (keep shared `_SELECT_DATASOURCES_SQL` untouched so sync/mutation callers avoid ambiguous `id` errors).
- `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py` (`227 -> ~250 L`) -- update `_rag_search` to build `build_websearch_or_query(query)`, fall back to lexical BM25 (`query_embedding=None`) when `emb_port is None` or `NoActiveEmbeddingModelError`, pass `active_embedding_model_id` when active, and filter via `prepare_server_source_uri_authorizer`.
- `apps/api/src/orcia_api/routers/_assistant_context_assembly.py` *(Tier-1, `300 L`, unchanged)* -- already runs `_fetch_authorizer()` in parallel inside `asyncio.gather(...)` and feeds `allowed_uris` to `build_server_evidence_table_for_turn`; verified end-to-end in `L2` PG18 tests.

## Tasks & Acceptance

**Execution:**
- [x] `apps/api/src/orcia_api/dependencies/_source_uri_canonicalizer.py` -- implement canonical URI normalizer, `confidential://` detector, and bounded prefix matcher -- `REQ-10`, `REQ-11`, `INV-1`, `INV-4`.
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py` -- cache one-time schema DDL per `AsyncEngine` (`WeakSet`, `TypeError`-safe), use `engine.connect()` on read, and add `LEFT JOIN enterprise_connectors` `COALESCE(NULLIF(BTRIM(ds.uri), ''), ec.base_url, '')` fallback in `list_workspace_datasources_from_postgres18` (leaving `_SELECT_DATASOURCES_SQL` untouched, `<= 400 L`) -- `REQ-10`, `REQ-12` (`< 50 ms` budget).
- [x] `apps/api/src/orcia_api/dependencies/_assistant_guards.py` -- wire parallel datasource prefix loading (excluding `PAUSED_REFERENT_RENEWAL_REQUIRED` and other workspaces) in `prepare_server_source_uri_authorizer` and enforce strict deny-wins precedence in `filter_allowed_source_uris_with_evaluator` -- `REQ-10`, `REQ-11`, `INV-4`.
- [x] `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py` -- add `build_websearch_or_query` lexical BM25 fallback and active model ID propagation in `_rag_search` -- `REQ-12`, `INV-3`.
- [x] `tests/security/test_workspace_datasource_uri_authorization_matrix.py`, `tests/unit/test_rag_zero_embedding_and_assistant_decoupling.py`, `tests/unit/test_story_26_6b_security_and_composition_root.py` (align L1145-1155), `tests/integration/api/test_workspace_datasource_uri_auth_and_rag_parity_postgres18.py` -- implement `AD-17` matrix -- `INV-6`, `OKR-3`.

**Acceptance Criteria:**
- REQ-10: WHEN `filter_allowed_source_uris_with_evaluator` evaluates candidate URIs for an active workspace, it shall allow exact base and `/...` subpaths of non-paused `workspace_datasources` prefixes and deny prefix-confusion, `..`/encoded traversal, userinfo, query, fragment, paused, and cross-workspace URIs.
- REQ-11: IF a candidate matches a Catalog ACL denial (exact, canonical, or base URI), `confidential://` scheme, `CONFIDENTIAL_RESTRICTED` non-member restriction, or `READ_ONLY_OBSERVER` caller/header, THEN authorization shall deny it despite datasource prefix match and `EvidenceTable` shall exclude it.
- REQ-12 / OKR-3: WHEN `"a quoi sert ORCIA"` runs in `Standard` mode (`SPEED_1_FAST`, `< 50 ms` warm assembly) or `_rag_search` (`kb.search`) on `ws-orcia` with an indexed Git repository, THEN `[S1]` citing `https://github.com/romles/ORCIA/blob/<sha>/README.md` is returned alongside `[G*]` ontology items both with and without an active embedding model.

## Implementation Notes

- Created `apps/api/src/orcia_api/dependencies/_source_uri_canonicalizer.py` (`128 L`) for pure canonicalization (`urlsplit`, default ports, userinfo/query/fragment/backslash/control-char/traversal rejection, trailing `/` & `.git` stripping) and bounded prefix matching.
- Updated `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py` (`397 L`) with `WeakSet[AsyncEngine]` DDL caching (`engine.connect()` read path) and enabled-connector `COALESCE(NULLIF(BTRIM(ds.uri), ''), ec.base_url, '')` fallback.
- Updated `apps/api/src/orcia_api/dependencies/_assistant_guards.py` (`371 L`) with parallel datasource prefix loading (excluding paused/cross-workspace sources) and strict deny-wins precedence (`confidential://` -> Catalog ACL -> canonical blackboard -> `READ_ONLY_OBSERVER` -> datasource prefix -> broker).
- Updated `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py` (`248 L`) for `_rag_search` `build_websearch_or_query` lexical BM25 parity, empty-vector fallback, UUID validation, and active model ID propagation.
- Verified with `L1a` security/unit suites, real `SharedIntegrationTopology` PG18 `L2` (`< 50 ms` warm `SPEED_1_FAST` assembly), `thorough` review (`edge-case-hunter`, `verification-gap`, `arch-orcia`), and `mutmut` (`84.14%` on `_source_uri_canonicalizer.py`, `76.08%` on `_assistant_guards.py`, `0` suspicious).

## Plan Change Log

## Review Triage Log

| Lens | Location | Verdict | Route | Evidence |
|---|---|---|---|---|
| `edge-case-hunter` | `_assistant_guards.py:222-227` | `low` | `patch` | `evaluator.get_catalog_acl_by_uri` uses exact equality (`evaluator.py:115`), so trailing-slash ACL variants like `.../ORCIA/` missed lookup; added `f"{b}/"` lookup keys via public `get_catalog_acl_by_uri` without touching `_catalog_acls`. |
| `edge-case-hunter` | `_assistant_guards.py:213-215` | `medium` | `patch` | Raw `uri.startswith("orcia://blackboard/...")` allowed `..`/query/fragment after prefix even when `canonical_uri is None`; switched `is_blackboard` to check `canonical_uri is not None` and `canonical_uri.startswith(...)`. |
| `edge-case-hunter` | `_assistant_tools_helpers.py:144-153` | `low` | `patch` | `scope-global` or unmapped slug passed non-UUID to `CAST(:workspace_id AS uuid)`; added `UUID(target_ws)` validation returning `[]` on `ValueError`. |
| `edge-case-hunter` | `_assistant_tools_helpers.py:134-143` | `low` | `patch` | Empty `embed_query()` result `[]` produced zero-padded vector instead of `None`; guarded `tuple(raw_vec) if raw_vec else None`. |
| `edge-case-hunter` | `sql_workspace_datasources_queries.py:278-282` | `low` | `patch` | Blank `ds.uri` joined disabled connectors; added `AND ec.enabled = TRUE` to `LEFT JOIN enterprise_connectors`. |
| `edge-case-hunter` | `sql_workspace_datasources_queries.py:286-295` | `low` | `reject` | Concurrent cold DDL on unmigrated engine is unlikely on Alembic-migrated PG18 DBs and `WeakKeyDictionary`/lock adds complexity near `400 L` cap (`397 L`). |
| `arch-orcia` | `_assistant_guards.py:223-235` | `low` | `defer` | Subpath Catalog ACL prefix matching requires `evaluator.py` (`398 L`, frozen by intent) or `_catalog_acls` private access; trailing-slash public lookup patched above. |
| `arch-orcia` | `_assistant_guards.py:191-199,250-266` | `low` | `reject` | `ws is None` still allows `is_blackboard`/`broker` intentionally to preserve minimal legacy unit-test stubs while forcing `effective_ds_uris = ()`. |
| `arch-orcia` | `sql_workspace_datasources_queries.py:297-309,343-368` | `low` | `defer` | Single-row `get_workspace_datasource_from_postgres18` is pre-existing/unmodified and unused by assistant auth; deferred outside Story 3. |
| `arch-orcia` | `_assistant_tools_helpers.py:156-171` & `_source_uri_canonicalizer.py:48` | `false` | `reject` | Redundant `_rag_search` observer check is already masked by `authorizer` (which checks role/roles/header), and rejecting `@`/userinfo is required by `REQ-10`. |
| `verification-gap` | `_assistant_guards.py:228-230` | `high` | `patch` | Pre-verified gap: `READ_ONLY_OBSERVER` precedence over `can_read_source=True` Catalog ACL had no test; extended security matrix with `CatalogAclEntry(can_read_source=True)`. |
| `verification-gap` | `_assistant_guards.py:222-248` | `high` | `patch` | Pre-verified gap: overlapping exact allow + base deny ACLs had no test; added `test_overlapping_exact_allow_and_base_deny_acls_deny_wins`. |

## Design Notes

- **Canonicalizer split:** Isolating pure URI canonicalization in `_source_uri_canonicalizer.py` keeps `_assistant_guards.py` well under `400 L` and gives `mutmut` a clean security-critical target without touching `evaluator.py` (`398 L`).
- **Catalog ACL precedence without private access:** Check `evaluator.get_catalog_acl_by_uri(...)` on raw `uri`, canonical `uri`, and matching raw/canonical datasource base URIs so repo-root ACL denials override prefix authorization without touching `evaluator._catalog_acls`.
- **Fail-closed unknown workspace:** When `evaluator.get_workspace(workspace_id)` is `None` or `resolve_workspace_access` is `None`, never grant `workspace_datasource_uris`; preserve existing unit test compatibility when `evaluator` is a minimal stub (e.g. `test_accostage_and_backfill_optimizations.py`).
- **Legacy test alignment:** `tests/unit/test_story_26_6b_security_and_composition_root.py:1145-1155` previously stubbed `_build_sql_rag_repo` to `object()` assuming early `return []` when `emb_port is None`; update that assertion to verify `REQ-12` lexical fallback (`query_embedding=None`).

## Verification

### AD-17 Test Delta

| Layer | Status | Target Files | Scope & Assertions |
| :--- | :--- | :--- | :--- |
| `L1a` Unit | `Extend` | `tests/unit/test_rag_zero_embedding_and_assistant_decoupling.py`; align `tests/unit/test_story_26_6b_security_and_composition_root.py` | `_rag_search` lexical BM25 fallback (`emb_port=None` & `NoActiveEmbeddingModelError`) using `build_websearch_or_query`, active embedding model ID propagation, `RagReindexInProgressError` -> `[]`, observer filtering, `prepare_server_source_uri_authorizer` DB-error fail-closed & headerless stub compatibility. |
| `L1b` Contract | `N/A` | `—` | No HTTP route, OpenAPI schema, or SSE event contract changes (`reader_allowed_source_uris` remains absent from `AssistantTurnCreateRequest`). |
| `L2` Integration (`SharedIntegrationTopology` PG18) | `Create` | `tests/integration/api/test_workspace_datasource_uri_auth_and_rag_parity_postgres18.py` | Real PG18 `ws-orcia` + `ws-other`, attached active (incl. blank `ds.uri` falling back to `enterprise_connectors.base_url`) + `PAUSED_REFERENT_RENEWAL_REQUIRED` datasources, indexed `README.md` + ontology `[G1]`, `assemble_real_workspace_context_for_turn_async` (`SPEED_1_FAST`, warm `< 50 ms` check) & `_rag_search` with `0` and active `FakeDeterministicEmbeddingAdapter`, plus Catalog ACL deny, `confidential://`, `CONFIDENTIAL_RESTRICTED`, and `READ_ONLY_OBSERVER` precedence. |
| `L3` Component / UI | `N/A` | `—` | Backend authorization & RAG parity only; zero frontend edits. |
| `L4` Eval / LLM | `N/A` | `—` | Zero LLM prompts or turn-engine orchestration edits (`$0` LLM tests). |
| `Security` | `Create` | `tests/security/test_workspace_datasource_uri_authorization_matrix.py` | Single Canonical Layer for `REQ-10` canonicalization/prefix-confusion/traversal/userinfo/query/fragment/paused/cross-workspace matrix and `REQ-11` Catalog ACL deny, `confidential://`, `CONFIDENTIAL_RESTRICTED`, `READ_ONLY_OBSERVER`, `AD-25` banned `reader_allowed_source_uris`, and unattached broker preservation. |
| `L5` E2E | `N/A` | `—` | Covered end-to-end across PG18 datasource queries, RAG SQL, authorizer, and `EvidenceTable` in `L2`; Playwright E2E out of Story 3 scope. |

**Commands:**
- `.venv/bin/pytest tests/security/test_workspace_datasource_uri_authorization_matrix.py tests/security/test_story_26_1_review_hardening.py tests/security/test_story_26_1_assistant_security_hardening.py tests/unit/test_rag_zero_embedding_and_assistant_decoupling.py tests/unit/test_story_26_6b_security_and_composition_root.py tests/unit/test_assistant_workspace_guards_and_sanitization.py tests/unit/test_accostage_and_backfill_optimizations.py tests/unit/test_prompt_assembly_cache_and_perf.py --no-cov -q` -- expected: all pass.
- `.venv/bin/pytest tests/integration/api/test_workspace_datasource_uri_auth_and_rag_parity_postgres18.py --no-cov -q` -- expected: all pass on `SharedIntegrationTopology` PG18.
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id story-workspace-datasource-uri-authorization-and-rag-parity` -- expected: PASS (`lint-imports`=0, `lint_tests.py`=0, `diff-cover >= 80%`, Tier-1 `>= 80%`).
- `.venv/bin/python scripts/run_mutmut_gate.py --package apps/api --min-score 75` (scoped via `--batch` manifest on `_source_uri_canonicalizer.py` & `_assistant_guards.py` during closure) -- expected: `>= 75%` score, `0` suspicious.
