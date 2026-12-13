---
date: 2026-12-13
story: "story-real-git-clone-indexing-ephemeral-ssh-transport-and-sync-status"
domain: "General (feature)"
summary: "Execute real shallow Git clone/fetch inside `codegraph_indexer` using public HTTPS, PAT, or ephemeral `0600` SSH keyfiles, persist actual remote `HEAD` SHAs, propagate auth failures cleanly, and surf…"
status: done
route: dispatch
baseline_commit: "fcdb69ce0b81bd0a082a5958722551e8843c56e7" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-real-git-clone-indexing-ephemeral-ssh-transport-and-sync-status — Real Git Clone Indexing, Ephemeral SSH Transport and Sync Status

- **Date**: 2026-12-13
- **Story / Sprint Key**: `story-real-git-clone-indexing-ephemeral-ssh-transport-and-sync-status`
- **Capability(ies)**: `REQ-09`, `REQ-10`, `REQ-11`, `REQ-12`
- **Author / Context**: Execute real shallow Git clone/fetch inside `codegraph_indexer` using public HTTPS, PAT, or ephemeral `0600` SSH keyfiles, persist actual remote `HEAD` SHAs, propagate auth failures cleanly, and surface webhook setup guidance. | Risk: Tier-1 (`high`)
- **Associated Commits**: `b2f7c54a`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-09`, `REQ-10`, `REQ-11`, `REQ-12`, `OKR-3`, `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`

**Problem:** `codegraph_indexer.py` falls back to a stubbed `"head-ast-ready"` placeholder without cloning repositories, ignores datasource-level Git URIs and SSH deploy keys, writes an invalid `"SYNC_ERROR"` codegraph status without updating `freshness_status`, and the attach modal shows no webhook endpoint or setup instructions when `WEBHOOK_PUSH` is selected.

**Approach:** Add a hardened shallow Git transport module in `orcia_connectors` reusing Story 1's URI/SSRF/scrubbing primitives, wire `codegraph_indexer` and `sql_datasource_freshness` to execute real `--depth=1` clone/fetch over Public HTTPS, vaulted PAT, or ephemeral `0600` SSH keyfiles while synchronizing freshness and codegraph statuses, and render bilingual `WEBHOOK_PUSH` setup guidance inside the attach modal.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-13T08:16:11Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/tickets/story-real-git-clone-indexing-ephemeral-ssh-transport-and-sync-status.md`
- **Story ID**: `story-real-git-clone-indexing-ephemeral-ssh-transport-and-sync-status`
- **Targets**: `6` | **Query tokens**: `and, clone, ephemeral, git, indexing, real, req, ssh, status, sync, transport`
- **Scope Ceiling**: `6/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `apps/api/src/orcia_api/routers/workspace_datasources.py` (`265` L, bounded-read required (>200 L)): 5 symbol(s)
- `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx` (`398` L, bounded-read required (>200 L)): 2 symbol(s)
- `apps/worker/src/orcia_worker/codegraph_indexer.py` (`248` L, bounded-read required (>200 L)): 6 symbol(s)
- `packages/orcia-connectors/src/orcia_connectors/adapters/git_provider.py` (`99` L, compact): 5 symbol(s)
- `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py` (`299` L, bounded-read required (>200 L)): 17 symbol(s)
- `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py` (`387` L, bounded-read required (>200 L)): 16 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:62-81` | `async def list_workspace_datasources` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:90-127` | `async def create_workspace_datasource` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:135-174` | `async def update_workspace_datasource` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:182-205` | `async def delete_workspace_datasource` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:213-262` | `async def trigger_workspace_datasource_sync` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx:31-54` | `export WorkspaceSourceAttachModalProps` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx:56-398` | `export WorkspaceSourceAttachModal` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:45-53` | `class CodegraphIndexExecutionResult` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:56-78` | `def resolve_confined_graph_dir` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:81-95` | `def purge_confined_graph_dir` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:98-207` | `async def execute_codegraph_index_job_async` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:210-231` | `def execute_codegraph_index_job` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:235-248` | `def codegraph_indexer_actor` |
| `packages/orcia-connectors/src/orcia_connectors/adapters/git_provider.py:21-99` | `class GitProviderConnector` |
| `packages/orcia-connectors/src/orcia_connectors/adapters/git_provider.py:30-36` | `GitProviderConnector.healthcheck` |
| `packages/orcia-connectors/src/orcia_connectors/adapters/git_provider.py:38-53` | `GitProviderConnector.read` |
| `packages/orcia-connectors/src/orcia_connectors/adapters/git_provider.py:55-76` | `GitProviderConnector.preview_write` |
| `packages/orcia-connectors/src/orcia_connectors/adapters/git_provider.py:78-99` | `GitProviderConnector.execute_write` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:35-81` | `class CodegraphBackendProvider` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:40-40` | `CodegraphBackendProvider.provider_healthcheck` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:42-48` | `CodegraphBackendProvider.locate_symbol` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:50-57` | `CodegraphBackendProvider.get_call_hierarchy` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:59-64` | `CodegraphBackendProvider.find_references` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:66-72` | `CodegraphBackendProvider.calculate_blast_radius` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:74-81` | `CodegraphBackendProvider.read_span` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:84-277` | `class GitNexusMcpHttpProvider` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:104-109` | `GitNexusMcpHttpProvider._get_headers` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:111-145` | `GitNexusMcpHttpProvider._post_tool_call` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:147-152` | `GitNexusMcpHttpProvider.provider_healthcheck` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:154-169` | `GitNexusMcpHttpProvider.locate_symbol` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:171-197` | `GitNexusMcpHttpProvider.get_call_hierarchy` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:199-211` | `GitNexusMcpHttpProvider.find_references` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:213-247` | `GitNexusMcpHttpProvider.calculate_blast_radius` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:249-277` | `GitNexusMcpHttpProvider.read_span` |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py:280-289` | `def build_codegraph_provider` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:49-56` | `class NormalizedGitUri` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:60-65` | `class GeneratedSshKeypair` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:68-90` | `def _validate_safe_host` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:93-114` | `def validate_safe_connector_base_url` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:117-193` | `def normalize_and_validate_git_uri` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:196-218` | `def generate_ed25519_deploy_keypair` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:221-230` | `def extract_url_host` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:233-240` | `def compute_secret_fingerprint` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:243-258` | `def pack_encrypted_secret` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:261-279` | `def unpack_encrypted_secret` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:288-293` | `def resolve_connector_base_url` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:296-307` | `def validate_connector_auth_mode` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:310-325` | `def pack_connector_ssh_key` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:328-355` | `def unpack_connector_probe_secrets` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:358-370` | `def validate_probe_target_matches_bound_uri` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:373-387` | `def reencrypt_secret_host` |

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` [canonical; parametrize: `test_requester_delegation_intersection_matrix`:L157, `test_workspace_acl_and_broker_denial_matrix`:L187, `test_human_approval_v5_and_anchor_gates_matrix`:L221] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._runtime_delegation)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L87, `test_can_manage_workspace_codegraph_matrix`:L204, `test_codegraph_read_span_anti_path_traversal`:L237, `test_codegraph_read_span_bounds_validation`:L254 (+1)] *(via reverse_import:orcia_api.routers.datasource_webhooks, reverse_import:orcia_connectors.codegraph)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via reverse_import:orcia_core.permissions, reverse_import:tests.unit.fakes)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via reverse_import:orcia_core.permissions, reverse_import:tests.security._routes_hardening_cases)*
- `tests/security/test_story_20_1_delegation_and_audit_isolation.py` [legacy-story-file] *(via reverse_import:orcia_core.permissions, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.pack_import_deps, reverse_import:orcia_core.packs)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- *(+21 more)*
##### Unit (`tests/unit/`)
- `tests/unit/connectors/test_git_deploy_key_and_probe.py` [canonical] *(via reverse_import:orcia_api.routers._git_connector_probe_routes, reverse_import:orcia_api.routers.enterprise_connectors)*
- `tests/unit/test_rag_reindexing_and_blocking.py` [canonical] *(via reverse_import:orcia_api.routers._ai_models_reindex_helpers, reverse_import:orcia_core.permissions)*
- `tests/unit/test_story_26_3_turn_reliability_and_async_loop.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/unit/test_story_26_5_real_context_and_budget.py` [legacy-story-file] *(via reverse_import:orcia_core.ontology, reverse_import:orcia_core.ontology.context_ranker)*
- `tests/unit/test_story_29_2_workspace_patch_and_sync.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies._topology_sync, reverse_import:orcia_api.errors)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/unit/connectors/test_connector_protocol_and_write_preview.py` [canonical] *(via reverse_import:orcia_connectors.adapters, reverse_import:orcia_connectors.adapters.codegraph_mcp)*
- `tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py` [legacy-story-file] *(via reverse_import:orcia_connectors.adapters, reverse_import:orcia_connectors.adapters.codegraph_mcp)*
- *(+202 more)*
##### Contract & Evals
- `tests/evals/test_assistant_and_ontology_evals.py` [canonical; parametrize: `test_golden_assistant_and_ontology_case`:L73] *(via reverse_import:orcia_core.ontology, reverse_import:orcia_core.ontology.errors)*
- `tests/evals/test_assistant_tool_output_injection.py` [canonical; parametrize: `test_golden_tool_output_injection_neutralized`:L94] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.orchestration.assistant_harness)*
- `tests/evals/test_citations_golden_dataset.py` [canonical; parametrize: `test_golden_case_keeps_valid_and_strips_phantom_citations`:L72] *(via reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard, reverse_import:orcia_core.orchestration.assistant_turn_engine)*
- `tests/evals/test_live_model_evals_drift.py` [canonical] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_sanitization)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop, reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard)*
- `tests/evals/test_story_26_5_ontology_relevance_evals.py` [legacy-story-file; parametrize: `test_golden_ontology_relevance_axioms_and_hat_translation_in_layer_2`:L113] *(via reverse_import:orcia_core.ontology, reverse_import:orcia_core.ontology.context_ranker)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts, reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.orchestration.ai_models_crypto, reverse_import:orcia_core.permissions)*
- `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:tests.integration.api._pg18_story_26_5_helpers, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:orcia_core.orchestration._internal, reverse_import:orcia_core.orchestration._internal.dbos_engine)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via reverse_import:tests.integration.api._assistant_turn_engine_pg18_helpers, reverse_import:tests.integration.api._pg18_story_26_5_helpers)*
- `tests/integration/api/test_dbos_return_loops_and_claim_check.py` [canonical; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, reverse_import:tests.integration.api._story_30_3_fixtures)*
- `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_core.bootstrap._internal.sql_org_units_queries, reverse_import:tests.integration._shared_topology_fixture)*
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, reverse_import:orcia_core.bootstrap._internal.smtp_otp_delivery)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- *(+103 more)*
##### Frontend (`Vitest` / `Playwright`)
- Vitest related `apps/web`: `src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx`
- `apps/web/src/__tests__/scope-switcher-and-org-sync.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-19-3-ai-models-real-connection-test-and-no-dead-buttons.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-19-7-reindexing-banner-hub-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-guided-git-sources-onboarding-and-unified-health.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/status-badge-and-anti-lastpass-inputs.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/story-30-5-agent-modal-save-and-status.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-002` | Catalogue fédéré multi-sources (db/git/nexus/confluence/jira) et surc… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-006` | Monolithe modulaire, persistance SQLAlchemy asyncio, bus Outbox, SPA… | foundation | live | runtime | — | 0 |
| `CAP-030` | Sandbox hors processus bimodale (wasmtime T1 / conteneur T2) et gates… | feature | live | runtime | UJ-6 | 1 |
| `CAP-054` | Hub Connecteurs (Git, Jira, Confluence, SMTP_MAIL) et gestion des sec… | feature | live | runtime | UJ-15 | 1 |
| `CAP-066` | Site de présentation /showcase et site statique autonome (sync auto) | feature | live | runtime | UJ-20 | 1 |
| `CAP-076` | Refactorisation LLM agnostique/async et vrai streaming SSE ; intégrat… | feature | live | runtime | UJ-17 | 1 |
| `CAP-083` | Atelier orcia-pack-builder (processus 1-5, generate-and-attach, valid… | feature | live | runtime | UJ-10, UJ-19 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/orgUnitsScopeHelpers.ts` | Vitest setup/mock helper module. | `computeOrgSubtreeAndAncestors`, `countAttachedWorkspacesForUnit`, `getAllMockKnownOrgUsers`, `hydrateMockOrgUnitsFromSetup`, `isMockUserKnown`, `resolveMockOrgActor`, `syncSetupOrgUnitsFromMock` |
| `apps/web/src/__tests__/setup/transportAndOpenApiValidator.ts` | Vitest setup/mock helper module. | `vitestFetchTransport` |
| `tests/integration/_shared_topology_fixture.py` | Session-scoped PG18/Redis/SeaweedFS topology and `flock` template cloning helpers. | `SharedIntegrationTopology`, `clone_worker_database_from_template()`, `open_shared_integration_topology()`, `prepare_dbos_template_database()`, `prepare_pg18_template_database()`, `resolve_template_clone_lock_path()`, `resolve_worker_identity()`, `run_alembic_upgrade_head()`, `run_dbos_schema_migrations()` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |

**Always:**
- `INV-1` (Write-Only Secret & SSH Key Vault): Decrypt PATs and Ed25519 SSH private keys only in memory / `0600` temp files unlinked in `finally`; scrub PATs, Basic auth headers, URL creds, and PEM blocks from all logs and exceptions.
- `INV-2` (SSRF & Git Transport Guard): Validate all Git URIs via `normalize_and_validate_git_uri`, reject flag injection on URIs and `target_ref`, run `shell=False` with `GIT_TERMINAL_PROMPT=0`, `GCM_INTERACTIVE=never`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, `-c http.followRedirects=false`, and `--` before URI.
- `INV-3` (Architecture DAG & Zero Unapproved Dependencies): Respect `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/orcia_worker` (`lint-imports` = 0, `lint_spine.py` = 0); zero new packages.
- `INV-4` (Single Unified Source Health State): Propagate auth and transport failures consistently to both `freshness_status` and `codegraph_status` so no row shows paused/error alongside synced/ready.
- `INV-5` (Backward Compatibility & AD-17 Gates): Preserve `resolve_confined_graph_dir`, `purge_confined_graph_dir`, the `index_runner` test hook, existing `DatasourceWebhookContext` call sites (defaults on new fields), FR/EN typed i18n parity, `<= 400 L` per modified/created file, and `diff-cover >= 80%`.

**Never:**
- Never invoke `git` or `ssh` with `shell=True`, never interpolate secrets into CLI args or `GIT_SSH_COMMAND`, and never leave ephemeral SSH keyfiles on disk after success or exception.
- Never alter confined path-traversal guards, remove `index_runner`, or break legacy non-Git connectors (`GITLAB`, `JIRA`, `CONFLUENCE`, `OIDC_SSO`, `S3_OBJECT_STORE`, `SMTP_MAIL`).

### 1.3 Acceptance Criteria
- REQ-09: WHEN `codegraph_indexer` syncs a Git source, the worker shall execute `--depth=1` clone or fetch over public HTTPS, vaulted PAT, or ephemeral `0600` SSH keyfile with `GIT_TERMINAL_PROMPT=0` and `shell=False`.
- REQ-10: IF Git credentials are missing, revoked, or rejected during sync, THEN the worker shall set `freshness_status` to `SYNC_ERROR` and `codegraph_status` to `PAUSED_REFERENT_RENEWAL_REQUIRED` (or `ERROR` on non-auth failure) without `READY`.
- REQ-11: WHEN a Git sync succeeds, the worker shall persist the actual 40/64-character remote `HEAD` commit SHA in `codegraph_head_sha` along with `SYNCED`/`READY` timestamps.
- REQ-12: WHEN `WEBHOOK_PUSH` is selected in `WorkspaceSourceAttachModal`, the UI shall display the copyable datasource webhook endpoint and localized FR/EN HMAC-SHA256 setup instructions.

- **Ticket `verify`**: Worker and UI tests confirm shallow clone/fetch execution, guaranteed SSH keyfile cleanup, real `HEAD` SHA persistence, synchronized paused/error status propagation, and `WEBHOOK_PUSH` instructions.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-09 | Public HTTPS shallow clone | `https://github.com/org/repo.git`, no connector/SSH key, empty dir | Runs `git -c http.followRedirects=false clone --depth=1 --single-branch -- <uri> <dir>` then `rev-parse HEAD` | `GitTransportError` -> `freshness_status=SYNC_ERROR`, `codegraph_status=ERROR` |
| REQ-09 | Subsequent shallow fetch | Existing `.git` in confined dir + `target_ref="main"` | Runs `git -c http.followRedirects=false -C <dir> fetch --depth=1 -- <uri> main` + `rev-parse FETCH_HEAD` | Non-zero exit scrubbed and classified |
| REQ-09 | PAT & Ephemeral SSH transport | Vaulted PAT (`GIT_CONFIG_COUNT=1` `http.extraHeader`) or `ssh-datasource:`/`ssh-connector:` PEM (`0600` temp file + `GIT_SSH_COMMAND`) | Executes non-interactively (`GIT_TERMINAL_PROMPT=0`), unlinks `0600` keyfile in `finally` | Temp keyfile unlinked even on subprocess error/timeout; zero secret echo |
| REQ-10 | Missing token / missing SSH key / rejected auth | Revoked referent token, missing connector secret, SSH URI without key, or 401/403/`publickey` stderr | Updates BOTH `freshness_status="SYNC_ERROR"` and `codegraph_status="PAUSED_REFERENT_RENEWAL_REQUIRED"`; returns paused result without `READY` | Zero Dramatiq retry storm on deterministic auth rejection |
| REQ-11 | Real remote HEAD SHA persistence | Successful shallow clone/fetch returning 40/64-char hex SHA | Persists `codegraph_head_sha=<sha>`, `codegraph_status="READY"`, `freshness_status="SYNCED"`, `last_sync_at`, `codegraph_last_indexed_at` | Invalid non-hex SHA raises `GitTransportError` (never writes placeholder) |
| REQ-12 | `WEBHOOK_PUSH` selected in attach modal | User selects `WEBHOOK_PUSH` (create or edit mode) | Renders copyable `/api/v1/webhooks/datasources/<id>` (or `<datasource-id>` placeholder on unsaved create) + HMAC-SHA256 setup steps in FR/EN | Copy fallback handled safely without uncaught clipboard errors |
| INV-2 | SSRF or flag-injection URI / `target_ref` | `http://169.254.169.254/...`, `file:///etc/passwd`, `--upload-pack=...`, `target_ref="--exec"` | Rejected before spawning any subprocess | Raises `UnsafeConnectorEndpointUrlError` / `ValidationDomainError` |

- **Credential & Public HTTPS Precedence:** Public HTTPS (`connector_id is None`, no SSH key, `http(s)://` URI, `codegraph_auth_mode != "WORKSPACE_LEAD_TOKEN"`) proceeds with `pat_token=None, ssh_private_key_pem=None`. SSH URIs (`ssh://`, `git@...`) or `SSH_DEPLOY_KEY` connectors require a decrypted `ssh-datasource:{id}` or `ssh-connector:{cid}` key; otherwise fail with `PAUSED_REFERENT_RENEWAL_REQUIRED` + `SYNC_ERROR`. Connector PAT / `WORKSPACE_LEAD_TOKEN` keeps calling `resolve_codegraph_indexer_token` so existing unit-test monkeypatches remain green (`INV-5`).
- **Ephemeral SSH Key Safety:** Reuse `tempfile.mkstemp(prefix="orcia-ssh-", suffix=".pem")` + `os.fchmod(fd, 0o600)` + `GIT_SSH_COMMAND` with `shlex.quote(key_path)`, `StrictHostKeyChecking=accept-new`, `UserKnownHostsFile=/dev/null`, `GlobalKnownHostsFile=/dev/null`, `IdentitiesOnly=yes`, `BatchMode=yes`, and unlink in `finally:`.
- **Single Canonical Layer:** Put functional transport/worker/status tests in `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py` and security-negative tests (ephemeral keyfile cleanup on crash, PAT/PEM log redaction, flag-injection/SSRF rejection) in `tests/security/test_epic_18_sources_and_codegraph_security.py` with zero mirror duplication.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `packages/orcia-connectors/src/orcia_connectors/git_transport.py` -- Implement `sync_git_repository_shallow`, `GitShallowSyncResult`, `GitTransportError`, `GitTransportAuthError` reusing `git_probe` helpers -- `REQ-09`, `REQ-11`, `INV-1`, `INV-2`, `INV-3`.
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` -- Extend `DatasourceWebhookContext` with backward-compatible fields (`datasource_uri`, `connector_auth_mode`, `has_datasource_ssh_key`, `has_connector_ssh_key`), fix `admin:{cid}` PAT decryption fallback, and add `resolve_codegraph_ssh_private_key` -- `REQ-09`, `REQ-10`, `INV-1`, `INV-5`.
- [x] `apps/worker/src/orcia_worker/codegraph_indexer.py` -- Replace `"head-ast-ready"` stub with `sync_git_repository_shallow` (injectable `git_runner`), support Public HTTPS / PAT / SSH deploy keys, persist real `HEAD` SHA + `SYNCED`/`READY`, and propagate auth/transport failures consistently to both `freshness_status` and `codegraph_status` -- `REQ-09`, `REQ-10`, `REQ-11`, `INV-1`, `INV-2`, `INV-4`, `INV-5`.
- [x] `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py`, `tests/security/test_epic_18_sources_and_codegraph_security.py`, `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py`, `apps/web/src/__tests__/story-webhook-push-setup-guidance.test.tsx` -- Add AD-17 unit, security, PG18 integration, and Vitest coverage -- `REQ-09..12`, `INV-1..5`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- [x] `apps/web/src/i18n/locales/epic18_sources_labels.ts`, `epic18_sources_labels_fr.ts`, `epic18_sources_labels_en.ts` -- Add typed bilingual `webhookGuidance` copy -- `REQ-12`, `R-CORE-10`.
- [x] `apps/web/src/features/workspaces/sources/WorkspaceSourceWebhookGuidance.tsx`, `WorkspaceSourceAttachSyncFields.tsx`, `WorkspaceSourceAttachModal.tsx` -- Render copyable webhook endpoint (`/api/v1/webhooks/datasources/{id}`) and HMAC-SHA256 setup steps when `WEBHOOK_PUSH` is selected while keeping every file `<= 400 L` -- `REQ-12`, `R-CORE-11`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification / Invariant |
|---|---|---|---|
| L1a (Unit) | Create | `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py` | Verifies shallow clone/fetch argv/env, public/PAT/SSH transport, real `HEAD` SHA parsing, `index_runner` preservation, and synchronized failure status propagation (`REQ-09`, `REQ-10`, `REQ-11`, `INV-4`, `INV-5`). |
| L1b (Vitest UI) | Create | `apps/web/src/__tests__/story-webhook-push-setup-guidance.test.tsx` | Verifies `WEBHOOK_PUSH` copyable endpoint URL, unsaved placeholder hint, FR/EN i18n parity, and copy action in `WorkspaceSourceAttachModal` (`REQ-12`, `R-CORE-10`). |
| L2 (PG18 Integration) | Extend | `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` | Verifies real PG18 `execute_codegraph_index_job_async` credential decryption (vaulted PAT & SSH deploy key), `codegraph_head_sha` persistence, and `freshness_status`+`codegraph_status` consistency on `SharedIntegrationTopology` (`REQ-09`, `REQ-10`, `REQ-11`, `INV-1`, `INV-4`). |
| L3 (Contract / OpenAPI) | N/A | N/A | No OpenAPI schema or FastAPI endpoint contract changes (`POST /api/v1/webhooks/datasources/{datasource_id}` already exists). |
| L4 (LLM / Evals) | N/A | N/A | No LLM prompts, agents, or RAG eval pipelines modified; `$0` CI preserved. |
| Security | Extend | `tests/security/test_epic_18_sources_and_codegraph_security.py` | Negative tests for `0600` ephemeral SSH keyfile cleanup on success & crash, anti-SSRF / `target_ref` flag-injection rejection, and zero PAT/PEM echo in exceptions/logs (`INV-1`, `INV-2`). |
| L5 (E2E) | N/A | N/A | Existing Playwright suite covers `WEBHOOK_PUSH` selection in attach modal (`17-workspace-sources-codegraph-dna-and-ontology.spec.ts`); UI guidance is fully verified at L1b without adding E2E flakiness. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/story-webhook-push-setup-guidance.test.tsx` | Created | `+126 / -0` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx` | Modified | `+1 / -0` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx` | Modified | `+12 / -0` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceWebhookGuidance.tsx` | Created | `+94 / -0` |
| `apps/web/src/i18n/locales/epic18_sources_labels.ts` | Modified | `+10 / -0` |
| `apps/web/src/i18n/locales/epic18_sources_labels_en.ts` | Modified | `+14 / -0` |
| `apps/web/src/i18n/locales/epic18_sources_labels_fr.ts` | Modified | `+14 / -0` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py` | Modified | `+155 / -34` |
| `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/tickets/story-real-git-clone-indexing-ephemeral-ssh-transport-and-sync-status-plan.md` | Created | `+148 / -0` |
| `packages/orcia-connectors/src/orcia_connectors/git_transport.py` | Created | `+302 / -0` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` | Modified | `+90 / -34` |
| `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` | Modified | `+118 / -3` |
| `tests/security/test_epic_18_sources_and_codegraph_security.py` | Modified | `+60 / -0` |
| `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py` | Created | `+379 / -0` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+1` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
...8_2_webhooks_outbox_and_freshness_postgres18.py | 121 ++++++-
 .../test_epic_18_sources_and_codegraph_security.py |  60 ++++
 .../test_git_transport_and_codegraph_indexer.py    | 379 +++++++++++++++++++++
 3 files changed, 557 insertions(+), 3 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.59 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/mypy --strict apps/api apps/worker package…` |
| `lint-tests` | `PASS` | 0 | 8.63 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.46 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python -m pytest tests/unit/test_i18n_back…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.08 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python -m pytest tests/unit/test_integrati…` |
| `lint-imports` | `PASS` | 0 | 0.35 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/lint_spine.py --workspace d…` |
| `rules-lint` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.65 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/generate_test_fixture_index…` |
| `openapi-check` | `PASS` | 0 | 12.35 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/generate_vitest_openapi_moc…` |
| `coverage-gate` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/agent_check_lib/coverage_ga…` |
| `diff-cover` | `PASS` | 0 | 0.50 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python -m diff_cover.diff_cover_tool /home…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `128,430,120` / `31,061,208` |
| Weighted Cost / Pro Share | `39,104,600.95` units / `3.3%` |
| Cache Hit / Duplicate `read_file` Rate | `89.5%` / `7.0%` |
| `R-READ-02` Full Reads | `192` |
| Matched Conversations | `0a13d51b-a184-49b4-9c3e-000e653695c6, 162edb28-7a8c-42f9-863b-2aa0c42e1184, 1e57ed3c-8b7e-41e0-b3c5-f7b3cce1aabf, 247ac1f7-9141-449f-9d3d-1…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 539 | 87,659,626 | 92.7% | 1,088,422 | 18,864,221.90 | 48.2% |
| `gemini-4-hydrogen-tiered-high` | 206 | 16,584,311 | 84.3% | 881,955 | 7,528,004.30 | 19.2% |
| `gemini-4-hydrogen-tiered-xhigh` | 14 | 1,445,868 | 87.7% | 32,235 | 1,301,185.80 | 3.3% |
| `gemini-4-neon-high` | 267 | 22,740,315 | 80.7% | 347,177 | 11,411,188.95 | 29.2% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 124 | 20,018,329 |
| `other_tool` | 87 | 12,248,983 |
| `poll_task` | 3 | 830,105 |
| `read_docs` | 88 | 5,006,600 |
| `read_src` | 180 | 16,098,785 |
| `read_test` | 76 | 10,168,597 |
| `run_test_or_check` | 86 | 15,984,043 |
| `shell_explore` | 224 | 25,660,093 |
| `write_docs` | 103 | 12,946,891 |
| `write_src` | 31 | 4,559,126 |
| `write_test` | 24 | 4,908,568 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
| Source | Location | Claim | Verdict | Route | Evidence & Action |
|---|---|---|---|---|---|
| `arch-orcia` #1 | `codegraph_indexer.py:194-205` | `ds_ctx.datasource_uri` not checked against bound `connector_base_url` | `high` | `patch` | Verified; `ds_ctx.connector_id` + `connector_base_url` could send PAT to another host or `http://`. Enforced `validate_probe_target_matches_bound_uri`. |
| `arch-orcia` #2 | `codegraph_indexer.py:173-242` | Missing `ds_ctx.workspace_id == workspace_id` tenant isolation check | `medium` | `patch` | Verified; `get_datasource_webhook_context_from_postgres18` queries by `ds.id` only. Added `ds_ctx.workspace_id != workspace_id` guard before cred/disk ops. |
| `edge-case-hunter` #1 | `codegraph_indexer.py:116-138` | HTTPS repo with PAT connector + leftover SSH key skips PAT resolution | `medium` | `patch` | Verified; `has_connector_ssh_key`/`has_datasource_ssh_key` forced SSH even when `connector_id` uses `PERSONAL_ACCESS_TOKEN`. Scoped fallback to `connector_id is None`. |
| `edge-case-hunter` #2 / `arch-orcia` #3a | `codegraph_indexer.py:194-224` | URI validation / `confined_dir` outside `try:` leaves `INDEXING` stuck | `medium` | `patch` | Verified; moved URI validation, bound check, credential lookup, and `confined_dir` setup inside `try:` so failures persist `SYNC_ERROR`+`ERROR`. |
| `arch-orcia` #3b | `codegraph_indexer.py:284-338` | Deterministic errors re-raised into `@dramatiq.actor(max_retries=3)` | `medium` | `patch` | Verified; suppressed Dramatiq retries in `codegraph_indexer_actor` on deterministic `UnsafeConnectorEndpointUrlError`, `ValidationDomainError`, and `NOT_FOUND`. |
| `edge-case-hunter` #3 / `arch-orcia` #4b | `git_transport.py:135-150` | Subsequent `fetch` updates `FETCH_HEAD` without updating working tree | `medium` | `patch` | Verified; added `git -C <dir> reset --hard FETCH_HEAD` after `fetch` succeeds. |
| `edge-case-hunter` #4 / `arch-orcia` #4a | `git_transport.py:151-168` | Non-empty `target_dir` without `.git` causes `git clone` failure | `medium` | `patch` | Verified; cleared stale non-empty dir without `.git` via `shutil.rmtree(target_dir)` before `clone`. |
| `edge-case-hunter` #5 | `git_transport.py:160-166` | Commit SHA in `target_ref` fails `git clone --branch` | `low` | `reject` | Low everyday likelihood (`target_ref` is branch/tag in UI); adding `git init`+`fetch` flow adds subprocess complexity outside plan. |
| `arch-orcia` #4c | `git_transport.py:161-166` | `refs/heads/-evil` strips prefix to `-evil` | `low` | `patch` | Verified; rejected empty or leading-`-` `branch_name` after stripping `refs/heads/`/`refs/tags/`. |
| `arch-orcia` #5 | `enterprise_connectors_crypto.py:68-90` & `git_transport.py:112` | Missing `GIT_ALLOW_PROTOCOL` and pre-existing `.internal` host policy | `low` | `patch`/`defer` | Added `GIT_ALLOW_PROTOCOL=http:https:ssh` in `_build_git_env` (`patch`); `_validate_safe_host` `.internal` support is pre-existing Story 1 behavior (`defer`). |
| `edge-case-hunter` #6 / `arch-orcia` #6a | `WorkspaceSourceWebhookGuidance.tsx:25-37` | Missing `navigator.clipboard` sets `copied=true` falsely | `low` | `patch` | Verified; changed fallback when `clipboard.writeText` is absent to `setCopied(false)`. |
| `arch-orcia` #6b | `codegraph_indexer.py:30`, `git_transport.py:16`, `codegraph_indexer.py:324` | `_internal` / sibling helper imports & pre-existing actor default cipher | `low` | `reject`/`defer` | `lint-imports` passes (`0` violations) and matches plan Code Map (`reject`); actor DB/cipher bootstrap is pre-existing Story 18.2 scope (`defer`). |
| `verification-gap` #1 | `git_transport.py:198` | `runner=None` (`_default_git_runner` / `shell=False`) unverified | `medium` | `patch` | Added unit test invoking `sync_git_repository_shallow(..., runner=None)` with `create_subprocess_exec` monkeypatched. |
| `verification-gap` #2 | `codegraph_indexer.py:194-197` | Pre-credential SSRF / flag-injection guard unverified at worker boundary | `medium` | `patch` | Added unit test on `execute_codegraph_index_job_async` asserting SSRF/flag-injection fails before cred/disk ops and writes `SYNC_ERROR`+`ERROR`. |
| `verification-gap` #3 | `git_transport.py:242-251` | Non-zero `rev-parse` exit and stderr scrubbing unverified | `medium` | `patch` | Extended `test_shallow_sync_rejects_invalid_sha_and_classifies_failures` with `rev-parse` `rc=128` + scrubbed stderr assertion. |
