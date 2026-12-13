---
date: 2026-12-12
story: "story-native-github-connector-ed25519-deploy-keys-and-live-probe"
domain: "Enterprise Connectors & Git Sources (feature)"
summary: "Add native `GITHUB` connector support, HTTPS/SSH/`git@` URI normalization with anti-SSRF validation, Ed25519 SSH deploy key generation into the AES-256-GCM vault, live Git probe diagnostics, and prov…"
status: built
route: dispatch
baseline_commit: "f4c1966073f37d027344c9ffdbed51846392c1d1" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-native-github-connector-ed25519-deploy-keys-and-live-probe — Native GitHub Connector, Ed25519 Deploy Keys and Live Probe

- **Date**: 2026-12-12
- **Story / Sprint Key**: `story-native-github-connector-ed25519-deploy-keys-and-live-probe`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`, `REQ-05`
- **Author / Context**: Add native `GITHUB` connector support, HTTPS/SSH/`git@` URI normalization with anti-SSRF validation, Ed25519 SSH deploy key generation into the AES-256-GCM vault, live Git probe diagnostics, and provider-adaptive Admin Connectors UI. | Risk: Tier-1 (`high`)
- **Associated Commits**: `da088180`, `05e7edd0`, `7141f6b6`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`, `REQ-05`, `OKR-1`, `INV-1`, `INV-2`, `INV-3`, `INV-5`

**Problem:** ORCIA lacks a native `GITHUB` connector kind, rejects SSH/`git@` Git URIs and SSH deploy keys, has no live Git reachability probe, and renders unfiltered auth modes plus a hardcoded MCP URL in Admin Connectors.

**Approach:** Add `GITHUB` and `SSH_DEPLOY_KEY` across domain, PG18 Alembic constraints, OpenAPI/api-client, and provider-adaptive Admin UI; add normalized Git URI SSRF validation, Ed25519 AES-256-GCM deploy-key generation, and scrubbed `git ls-remote` probing in `orcia-connectors`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-12T20:50:03Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/tickets/story-native-github-connector-ed25519-deploy-keys-and-live-probe.md`
- **Story ID**: `story-native-github-connector-ed25519-deploy-keys-and-live-probe`
- **Targets**: `9` | **Query tokens**: `and, connector, deploy, ed25519, github, keys, live, native, probe, req`
- **Scope Ceiling**: `9/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `apps/api/src/orcia_api/routers/enterprise_connectors.py` (`498` L, bounded-read required (>200 L)): 14 symbol(s)
- `apps/api/src/orcia_api/routers/workspace_datasources.py` (`259` L, bounded-read required (>200 L)): 5 symbol(s)
- `apps/api/src/orcia_api/schemas/enterprise_connectors.py` (`280` L, bounded-read required (>200 L)): 18 symbol(s)
- `apps/web/src/features/admin/connectors/AdminConnectorsMcpBenchSection.tsx` (`147` L, compact): 2 symbol(s)
- `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx` (`283` L, bounded-read required (>200 L)): 2 symbol(s)
- `apps/web/src/i18n/locales/feature_admin_catalog_settings_labels_fr.ts` (`186` L, compact): 1 symbol(s)
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py` (`627` L, bounded-read required (>200 L)): 12 symbol(s)
- `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py` (`363` L, bounded-read required (>200 L)): 17 symbol(s)
- `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py` (`117` L, compact): 5 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:81-82` | `def _trace` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:85-88` | `def _pg_enabled` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:91-99` | `def _get_in_memory_service` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:102-131` | `def _enforce_mutation_access` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:134-149` | `def _serialize_connector` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:152-168` | `def _serialize_passthrough_view` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:181-210` | `async def list_enterprise_connectors` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:219-257` | `async def create_enterprise_connector` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:265-301` | `async def update_enterprise_connector` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:309-329` | `async def delete_enterprise_connector` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:342-397` | `async def get_user_account_profile` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:405-423` | `async def list_user_passthrough_tokens` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:431-462` | `async def upsert_user_passthrough_token` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py:470-498` | `async def revoke_user_passthrough_token` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:59-78` | `async def list_workspace_datasources` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:87-124` | `async def create_workspace_datasource` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:132-171` | `async def update_workspace_datasource` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:179-202` | `async def delete_workspace_datasource` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py:210-259` | `async def trigger_workspace_datasource_sync` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:35-42` | `class ConnectorSecretStatusResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:45-58` | `class EnterpriseConnectorItemResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:61-67` | `class EnterpriseConnectorsListResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:70-80` | `class EnterpriseConnectorCreateRequest` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:83-93` | `class EnterpriseConnectorUpdateRequest` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:96-103` | `class EnterpriseConnectorDeleteResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:106-116` | `class UserAccountOrgUnitItemResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:119-130` | `class UserAccountProfileResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:133-145` | `class UserPassthroughConnectorItemResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:148-154` | `class UserPassthroughTokensListResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:157-163` | `class UpsertPassthroughTokenRequest` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:166-173` | `class RevokePassthroughTokenResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:176-208` | `class WorkspaceDatasourceItemResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:211-217` | `class WorkspaceDatasourcesListResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:220-239` | `class CreateWorkspaceDatasourceRequest` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:242-260` | `class UpdateWorkspaceDatasourceRequest` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:263-271` | `class WorkspaceDatasourceDeleteResponse` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py:274-280` | `class TriggerWorkspaceDatasourceSyncResponse` |
| `apps/web/src/features/admin/connectors/AdminConnectorsMcpBenchSection.tsx:15-19` | `export AdminConnectorsMcpBenchSectionProps` |
| `apps/web/src/features/admin/connectors/AdminConnectorsMcpBenchSection.tsx:21-147` | `export AdminConnectorsMcpBenchSection` |
| `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx:10-15` | `export EnterpriseConnectorsSettingsSectionProps` |
| `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx:26-283` | `export EnterpriseConnectorsSettingsSection` |
| `apps/web/src/i18n/locales/feature_admin_catalog_settings_labels_fr.ts:3-186` | `export FEATURE_ADMIN_CATALOG_SETTINGS_FR` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:43-51` | `class UserAccountOrgUnitSummary` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:55-63` | `class UserAccountProfileRecord` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:66-103` | `async def ensure_enterprise_connectors_schema` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:106-122` | `def _row_to_connector_record` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:125-144` | `async def list_enterprise_connectors_from_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:147-220` | `async def create_enterprise_connector_on_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:223-323` | `async def update_enterprise_connector_on_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:326-350` | `async def delete_enterprise_connector_on_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:353-448` | `async def get_user_account_profile_from_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:451-496` | `async def list_user_passthrough_tokens_from_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:499-595` | `async def upsert_user_passthrough_token_on_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py:598-627` | `async def revoke_user_passthrough_token_on_postgres18` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:74-75` | `def _now_iso` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:79-84` | `class ConnectorSecretStatus` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:88-99` | `class EnterpriseConnectorRecord` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:103-113` | `class UserPassthroughConnectorView` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:116-363` | `class EnterpriseConnectorsGovernanceService` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:126-127` | `EnterpriseConnectorsGovernanceService.list_connectors` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:129-180` | `EnterpriseConnectorsGovernanceService.create_connector` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:182-235` | `EnterpriseConnectorsGovernanceService.update_connector` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:237-243` | `EnterpriseConnectorsGovernanceService.delete_connector` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:245-264` | `EnterpriseConnectorsGovernanceService.list_user_passthrough_tokens` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:266-309` | `EnterpriseConnectorsGovernanceService.upsert_user_passthrough_token` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:311-316` | `EnterpriseConnectorsGovernanceService.revoke_user_passthrough_token` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:318-319` | `EnterpriseConnectorsGovernanceService.active_token_pairs` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:321-322` | `EnterpriseConnectorsGovernanceService.list_workspace_datasources` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:324-329` | `EnterpriseConnectorsGovernanceService.register_workspace_datasource` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:331-339` | `EnterpriseConnectorsGovernanceService.delete_workspace_datasource` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:341-363` | `EnterpriseConnectorsGovernanceService.request_workspace_datasource_sync` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:34-62` | `def validate_safe_connector_base_url` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:65-68` | `def extract_url_host` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:71-78` | `def compute_secret_fingerprint` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:81-96` | `def pack_encrypted_secret` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py:99-117` | `def unpack_encrypted_secret` |

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` [canonical; parametrize: `test_requester_delegation_intersection_matrix`:L157, `test_workspace_acl_and_broker_denial_matrix`:L187, `test_human_approval_v5_and_anchor_gates_matrix`:L221] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._runtime_delegation)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L87, `test_can_manage_workspace_codegraph_matrix`:L204, `test_codegraph_read_span_anti_path_traversal`:L237, `test_codegraph_read_span_bounds_validation`:L254 (+1)] *(via reverse_import:orcia_api.routers.datasource_webhooks, reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via reverse_import:orcia_core.permissions, reverse_import:tests.unit.fakes)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via reverse_import:orcia_core.permissions, reverse_import:tests.security._routes_hardening_cases)*
- `tests/security/test_story_20_1_delegation_and_audit_isolation.py` [legacy-story-file] *(via reverse_import:orcia_core.permissions, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.pack_import_deps, reverse_import:orcia_core.packs)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- *(+21 more)*
##### Unit (`tests/unit/`)
- `tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py` [legacy-story-file] *(via reverse_import:orcia_connectors.bounded_workflow_v2, reverse_import:orcia_core.permissions)*
- `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py` [legacy-story-file] *(via reverse_import:orcia_api.routers._auth_passthrough_routes, reverse_import:orcia_api.schemas)*
- `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py` [legacy-story-file] *(via reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness, reverse_import:orcia_core.permissions)*
- `tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.reflexive_execution, reverse_import:orcia_api.routers._workflows_pending_runs)*
- `tests/unit/test_story_3_2e_sdlc_pack_and_connectors.py` [legacy-story-file] *(via reverse_import:orcia_core.orchestration.yaml_validator, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/unit/connectors/test_connector_protocol_and_write_preview.py` [canonical] *(via query-match)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/unit/connectors/test_bounded_workflow_v2_encapsulation.py` [canonical] *(via reverse_import:orcia_connectors.bounded_workflow_v2, reverse_import:orcia_core.agents)*
- *(+200 more)*
##### Contract & Evals
- `tests/evals/test_assistant_and_ontology_evals.py` [canonical; parametrize: `test_golden_assistant_and_ontology_case`:L73] *(via reverse_import:orcia_core.ontology, reverse_import:orcia_core.ontology.errors)*
- `tests/evals/test_live_model_evals_drift.py` [canonical] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_sanitization)*
- `tests/evals/test_assistant_tool_output_injection.py` [canonical; parametrize: `test_golden_tool_output_injection_neutralized`:L94] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.orchestration.assistant_harness)*
- `tests/evals/test_citations_golden_dataset.py` [canonical; parametrize: `test_golden_case_keeps_valid_and_strips_phantom_citations`:L72] *(via reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard, reverse_import:orcia_core.orchestration.assistant_turn_engine)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop, reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard)*
- `tests/evals/test_story_26_5_ontology_relevance_evals.py` [legacy-story-file; parametrize: `test_golden_ontology_relevance_axioms_and_hat_translation_in_layer_2`:L113] *(via reverse_import:orcia_core.ontology, reverse_import:orcia_core.ontology.context_ranker)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts, reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/integration/api/test_story_30_3_pending_runs_and_live_guard_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:tests.integration.api._story_30_3_fixtures, router_prefix:apps/api/src/orcia_api/routers/_workflows_delete_routes.py)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via reverse_import:tests.integration.api._assistant_turn_engine_pg18_helpers, reverse_import:tests.integration.api._pg18_story_26_5_helpers)*
- `tests/integration/api/test_dbos_return_loops_and_claim_check.py` [canonical; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, reverse_import:tests.integration.api._story_30_3_fixtures)*
- `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_core.bootstrap._internal.sql_org_units_queries, reverse_import:tests.integration._shared_topology_fixture)*
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, reverse_import:orcia_core.bootstrap._internal.smtp_otp_delivery)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:tests.integration.api._story_17_3_fixtures, router_prefix:apps/api/src/orcia_api/routers/_auth_session_routes.py)*
- *(+103 more)*
##### Frontend (`Vitest` / `Playwright`)
- Vitest related `apps/web`: `src/features/admin/connectors/AdminConnectorsMcpBenchSection.tsx`, `src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx`, `src/i18n/locales/feature_admin_catalog_settings_labels_fr.ts`
- `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts` *(query-match)*
- `apps/web/src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-28-3-scoped-sources-deliverables-and-members-tabs.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-6-4-finops-connector-quotas-and-circuit.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-030` | Sandbox hors processus bimodale (wasmtime T1 / conteneur T2) et gates… | feature | live | runtime | UJ-6 | 1 |
| `CAP-050` | Modèle d'habilitations RBAC/ABAC à 6 verbes, matrice native des 7 rôl… | feature | live | runtime | UJ-14 | 1 |
| `CAP-083` | Atelier orcia-pack-builder (processus 1-5, generate-and-attach, valid… | feature | live | runtime | UJ-10, UJ-19 | 1 |
| `CAP-001` | Authentification exclusive gouvernée (LOCAL ou SSO OIDC), double fact… | feature | live | runtime | UJ-13 | 3 |
| `CAP-002` | Catalogue fédéré multi-sources (db/git/nexus/confluence/jira) et surc… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Exécution passthrough / service principal et Permission Broker (lien… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Workflows système d'amorçage Jour 0 et onboarding d'équipe | feature | live | runtime | UJ-13 | 1 |
| `CAP-005` | Persistance admin Jour 0 et réinitialisation BDD (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |
| `apps/web/src/__tests__/setup/dnaMechanismsMockHandlers.ts` | Vitest setup/mock helper module. | `handleDnaMechanismsMockRoute` |

**Always:**
- `INV-1`: Encrypt PATs and Ed25519 SSH private keys via `PassthroughVaultCipher` (AES-256-GCM); expose only `ssh_public_key` (`ssh-ed25519 ...`) and `SHA256:...` fingerprint; zero plaintext secrets in responses, OpenAPI examples, or logs.
- `INV-2`: Enforce anti-SSRF host/IP/scheme checks and reject Git flag injection (`-...`) across HTTPS, `ssh://`, and `git@host:org/repo.git`.
- `INV-3`: Keep DAG `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker`; use existing `cryptography>=44.0.0`.
- `INV-5`: Keep existing `GITLAB`, `JIRA`, `CONFLUENCE`, `OIDC_SSO`, `S3_OBJECT_STORE`, `SMTP_MAIL` contracts intact; pass AD-17 `diff-cover >= 80%` and Tier-1 `>= 80%`.

**Never:**
- Do not modify Story 2 UI (`WorkspaceSourceAttachModal`, `WorkspaceSourcesMasterRow`, ref `2`) or Story 3 worker (`codegraph_indexer.py`, ref `3`).
- Do not add GPG signing, GitHub App tokens, `shell=True`, or unapproved dependencies.

### 1.3 Acceptance Criteria
- REQ-01: WHEN an admin creates `GITHUB`, the API persists `GITHUB` defaulting `base_url` to `https://github.com` with synced OpenAPI/`@orcia/api-client`.
- REQ-02: WHEN a Git URI is validated, valid HTTPS/`ssh://`/`git@` URIs normalize and unsafe/flag-injection URIs raise 422 `ERR_UNSAFE_CONNECTOR_ENDPOINT_URL`.
- REQ-03: WHEN an Ed25519 key is generated, the private key is AES-256-GCM vaulted and only `ssh-ed25519 ...` + `SHA256:...` are exposed.
- REQ-04: WHEN a live Git probe runs, it returns pass/remediation details without leaking secrets and deletes ephemeral `0600` keyfiles.
- REQ-05: WHEN an admin switches connector kinds, auth modes filter per provider and `AdminConnectorsMcpBenchSection` has zero hardcoded placeholder MCP URLs.

- **Ticket `verify`**: API and unit tests confirm `GITHUB` persistence, SSH/`git@` URI SSRF enforcement, public-only Ed25519 key response, live probe verdicts, and provider-filtered Admin UI.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-01 | Create GitHub connector | `POST /api/v1/settings/connectors` `GITHUB` + `PERSONAL_ACCESS_TOKEN` (empty `base_url`) | Persists `GITHUB` with `https://github.com`, 201 | Invalid auth mode -> 422; Observer -> 403 |
| REQ-02 | Valid Git URIs | `git@github.com:org/repo.git`, `ssh://git@gitlab.corp/r.git`, `https://github.com/org/repo/` | Normalizes to `ssh://git@github.com/org/repo.git`, `ssh://git@gitlab.corp/r.git`, `https://github.com/org/repo` | No error expected |
| REQ-02 / INV-2 | Blocked Git URIs | `http://169.254.169.254/a`, `git@169.254.169.254:o/r.git`, `file:///etc/passwd`, `ext::sh`, `-u./evil` | Rejects before network/subprocess calls | 422 `UnsafeConnectorEndpointUrlError` |
| REQ-03 / INV-1 | Generate Ed25519 key | `POST .../settings/connectors/{id}/ssh-key` or `.../datasources/{ds}/ssh-key` | Vaults PEM private key (AES-256-GCM); returns `ssh-ed25519 ...` + `SHA256:...` only | Observer/non-lead -> 403; missing -> 404 |
| REQ-04 / INV-1 | Live Git probe | `POST .../connectors/{id}/probe` or `.../datasources/{ds}/probe` (ok/401/unreachable/timeout) | Returns `{reachable, status_code, head_sha, latency_ms, remediation}`; unlinks `0600` key in `finally` | Scrubs PAT/key from errors; zero echo |
| REQ-05 | Provider-adaptive UI | Switch `GITHUB` vs `SMTP_MAIL`; open MCP bench with 0 datasources | `GITHUB` defaults `https://github.com` & filters auth modes; `SMTP_MAIL` shows `SERVICE_SECRET`; zero hardcoded MCP URL | Empty MCP URL disables bench run |

- Keep new SQL/router/UI helpers in sibling modules (`sql_git_deploy_keys.py`, `_git_connector_probe_routes.py`, `connectorProviderPresets.ts`) to respect the `<= 400 L` limit.
- Pass PATs via `GIT_CONFIG_COUNT=1` / `http.extraHeader` (never in URL/argv) so secrets never leak in `/proc` or Git stderr.
- Enforce provider auth-mode validation strictly on `GITHUB` (`PERSONAL_ACCESS_TOKEN`, `SSH_DEPLOY_KEY`, `OAUTH2_PASSTHROUGH`) while preserving legacy kinds (`INV-5`).
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `enterprise_connectors_crypto.py` -- Git URI normalizer/SSRF guard & Ed25519 keypair generator -- `REQ-02`, `REQ-03`, `INV-1`, `INV-2`.
- [x] `enterprise_connectors.py` & `workspace_sources_governance.py` -- `GITHUB`, `SSH_DEPLOY_KEY`, read-only SSH metadata -- `REQ-01`, `REQ-03`, `INV-5`.
- [x] `20261212_321_github_connector_ssh_deploy_keys.py`, `sql_git_deploy_keys.py`, `sql_enterprise_connectors.py`, `sql_workspace_datasources_queries.py` -- Reversible migration & PG18 SSH key/probe persistence -- `REQ-01`, `REQ-03`, `INV-1`.
- [x] `packages/orcia-connectors/src/orcia_connectors/git_probe.py` -- Scrubbed `probe_git_remote` with `0600` temp key cleanup & injectable runner -- `REQ-04`, `INV-1`, `INV-2`, `INV-3`.
- [x] `schemas/enterprise_connectors.py`, `routers/_git_connector_probe_routes.py`, `enterprise_connectors.py`, `workspace_datasources.py`, `_workspace_datasources_helpers.py` -- Wire `GITHUB` default URL, `/ssh-key`, `/probe`; regenerate OpenAPI, `@orcia/api-client`, Vitest mocks -- `REQ-01..REQ-04`.
- [x] `tests/security/test_ssrf_policy_matrix.py`, `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py`, `tests/unit/connectors/test_git_deploy_key_and_probe.py` -- SSRF, crypto, probe & negative leak tests -- `OKR-1`, `INV-1`, `INV-2`, `INV-5`.
- [x] `connectorProviderPresets.ts`, `useEnterpriseConnectorsController.ts`, `EnterpriseConnectorsSettingsSection.tsx`, `AdminConnectorsMcpBenchSection.tsx`, `feature_admin_catalog_settings_labels*.ts` -- Provider-filtered auth modes, `GITHUB` default, SSH copy/probe, remove hardcoded MCP URL -- `REQ-05`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- [x] `apps/web/src/__tests__/vitestConnectorsMockHandlers.ts`, `story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx`, `story-33-2b-admin-rbac-and-mcp-bench.test.tsx` -- Provider-adaptive, SSH-key, probe & MCP empty-state tests -- `REQ-05`, `OKR-1`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification / Invariants |
| :--- | :--- | :--- | :--- |
| `L1a` | `Extend` | `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py`, `tests/unit/connectors/test_git_deploy_key_and_probe.py` | Covers `GITHUB` defaults/auth modes, Ed25519 keypair, `probe_git_remote` scrubbing/`0600` cleanup, `/ssh-key` & `/probe` RBAC/host-binding (`REQ-01`, `REQ-03`, `REQ-04`, `INV-1`, `INV-5`, `mutmut >= 75%`). |
| `L1b` | `Extend` | `tests/contract/test_openapi_contract.py`, `packages/api-client/openapi.json`, `apps/web/src/__tests__/setup/generatedOpenApiMocks.ts` | Verifies OpenAPI 3.1 schema, `@orcia/api-client`, and Vitest mock sync for `GITHUB`, `SSH_DEPLOY_KEY`, `/ssh-key`, and `/probe` (`REQ-01`, `REQ-03`, `REQ-04`, `INV-5`). |
| `L2` | `Extend` | `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` | Verifies `SharedIntegrationTopology` Alembic `20261212_321` upgrade/populated-downgrade reversibility, PG18 `GITHUB` persistence, AES-256-GCM SSH keys, and live probe credential loading (`REQ-01`, `REQ-03`, `REQ-04`, `INV-1`). |
| `L3` | `Extend` | `apps/web/src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx`, `apps/web/src/__tests__/story-33-2b-admin-rbac-and-mcp-bench.test.tsx` | Verifies Admin Connectors provider-filtered auth modes, `GITHUB` default URL, SSH key generation/copy F5 survival, live Git probe UI, and zero hardcoded MCP URL (`REQ-05`, `OKR-1`). |
| `L4` | `N/A` | N/A | No LLM/agent prompt, tool loop, or cassette flow modified by Story 1; connector probing uses deterministic `git ls-remote`. |
| `Security` | `Extend` | `tests/security/test_ssrf_policy_matrix.py` | Enforces anti-SSRF host/IPv4-mapped/obfuscated-IPv4/port checks and Git flag-injection rejection across HTTPS, `ssh://`, and SCP `git@` URIs (`REQ-02`, `INV-2`, `mutmut >= 75%`). |
| `L5` | `N/A` | N/A | Deferred beyond L3 Vitest; Playwright browser E2E for the unified Git source attach flow is scoped to Story 2 (`REQ-06..08`). |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/api/src/orcia_api/routers/_git_connector_probe_routes.py` | Created | `+281 / -0` |
| `apps/api/src/orcia_api/routers/_workspace_datasources_helpers.py` | Modified | `+2 / -0` |
| `apps/api/src/orcia_api/routers/enterprise_connectors.py` | Modified | `+19 / -3` |
| `apps/api/src/orcia_api/routers/workspace_datasources.py` | Modified | `+6 / -0` |
| `apps/api/src/orcia_api/schemas/enterprise_connectors.py` | Modified | `+46 / -3` |
| `apps/web/src/__tests__/setup/generatedOpenApiMocks.ts` | Modified | `+14 / -6` |
| `apps/web/src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx` | Modified | `+108 / -1` |
| `apps/web/src/__tests__/story-33-2b-admin-rbac-and-mcp-bench.test.tsx` | Modified | `+41 / -2` |
| `apps/web/src/__tests__/vitestConnectorsMockHandlers.ts` | Modified | `+99 / -5` |
| `apps/web/src/features/admin/connectors/AdminConnectorsMcpBenchSection.tsx` | Modified | `+52 / -6` |
| `apps/web/src/features/admin/connectors/ConnectorGitActionsPanel.tsx` | Created | `+206 / -0` |
| `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx` | Modified | `+191 / -104` |
| `apps/web/src/features/admin/connectors/connectorProviderPresets.ts` | Created | `+104 / -0` |
| `apps/web/src/features/admin/connectors/useEnterpriseConnectorsController.ts` | Modified | `+116 / -6` |
| `apps/web/src/generated/orciaSiteManifest.ts` | Modified | `+3 / -2` |
| `apps/web/src/i18n/locales/feature_admin_catalog_settings_labels.ts` | Modified | `+21 / -0` |
| `apps/web/src/i18n/locales/feature_admin_catalog_settings_labels_en.ts` | Modified | `+21 / -0` |
| `apps/web/src/i18n/locales/feature_admin_catalog_settings_labels_fr.ts` | Modified | `+21 / -0` |
| `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/deferred-work.md` | Created | `+6 / -0` |
| `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/tickets/story-native-github-connector-ed25519-deploy-keys-and-live-probe-plan.md` | Created | `+144 / -0` |
| `docs/product/capabilities.yaml` | Modified | `+3 / -3` |
| `docs/site-catalog/index.html` | Modified | `+1 / -1` |
| `infra/migrations/versions/20261212_321_github_connector_ssh_deploy_keys.py` | Created | `+223 / -0` |
| `packages/api-client/openapi.json` | Modified | `+2039 / -1237` |
| `packages/api-client/src/domains/catalogAndPermissions.ts` | Modified | `+45 / -1` |
| `packages/api-client/src/generated/enterprise_connectors.ts` | Modified | `+3 / -0` |
| `packages/api-client/src/generated/schema.ts` | Modified | `+63 / -8` |
| `packages/orcia-connectors/src/orcia_connectors/git_probe.py` | Created | `+248 / -0` |
| `packages/orcia-core/src/orcia_core/bootstrap/__init__.py` | Modified | `+18 / -0` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_enterprise_connectors.py` | Modified | `+92 / -11` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_git_deploy_keys.py` | Created | `+374 / -0` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py` | Modified | `+9 / -0` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py` | Modified | `+19 / -1` |
| `packages/orcia-core/src/orcia_core/bootstrap/_lazy_exports.py` | Modified | `+8 / -0` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py` | Modified | `+200 / -164` |
| `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py` | Modified | `+283 / -13` |
| `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py` | Modified | `+2 / -0` |
| `packages/ui/src/primitives/AdminMcpTestBenchCard.tsx` | Modified | `+1 / -1` |
| `scripts/test_budgets.json` | Modified | `+1 / -0` |
| `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` | Modified | `+384 / -2` |
| `tests/security/test_ssrf_policy_matrix.py` | Modified | `+124 / -45` |
| `tests/unit/connectors/test_git_deploy_key_and_probe.py` | Created | `+396 / -0` |
| `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py` | Modified | `+191 / -119` |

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
- **Mutation Testing (`mutmut`)**: `PASS` (2 target(s), score `89.35%`, killed=`738`, survived=`88`, suspicious=`0`)

| Package | Only Mutate | Killed | Survived | Suspicious | Score | Status |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `packages/orcia-core` | `src/orcia_core/permissions/enterprise_connectors_crypto.py` | 456 | 52 | 0 | 89.76% | `PASS` |
| `packages/orcia-connectors` | `src/orcia_connectors/git_probe.py` | 282 | 36 | 0 | 88.68% | `PASS` |

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+1` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
...tors_passthrough_and_rag_referent_postgres18.py | 386 +++++++++++++++++++-
 tests/security/test_ssrf_policy_matrix.py          | 169 ++++++---
 .../connectors/test_git_deploy_key_and_probe.py    | 396 +++++++++++++++++++++
 ...17_4_connectors_passthrough_and_rag_referent.py | 310 +++++++++-------
 4 files changed, 1095 insertions(+), 166 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.60 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/mypy --strict apps/api apps/worker package…` |
| `lint-tests` | `PASS` | 0 | 8.08 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.23 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python -m pytest tests/unit/test_i18n_back…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.64 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python -m pytest tests/unit/test_integrati…` |
| `lint-imports` | `PASS` | 0 | 0.33 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/lint_spine.py --workspace d…` |
| `rules-lint` | `PASS` | 0 | 0.08 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.36 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/generate_test_fixture_index…` |
| `openapi-check` | `PASS` | 0 | 10.38 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/generate_vitest_openapi_moc…` |
| `coverage-gate` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/agent_check_lib/coverage_ga…` |
| `diff-cover` | `PASS` | 0 | 0.30 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python -m diff_cover.diff_cover_tool /home…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `99,623,195` / `43,066,193` |
| Weighted Cost / Pro Share | `19,841,845.60` units / `9.4%` |
| Cache Hit / Duplicate `read_file` Rate | `94.3%` / `3.4%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `3b308efe-ab37-455e-837b-92a739bfa818, 84dc7068-e66a-4bd4-b176-1b1774cfb00e, 8e5fb7ff-1775-4c95-b9df-42e2b70acab5, 958b43c0-f8dd-41d0-ba7d-6…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 113 | 26,411,856 | 90.9% | 76,247 | 5,116,909.70 | 25.8% |
| `gemini-4-hydrogen-tiered-high` | 293 | 58,182,824 | 96.2% | 495,234 | 9,792,789.50 | 49.4% |
| `gemini-4-hydrogen-tiered-xhigh` | 18 | 2,862,487 | 92.0% | 33,019 | 1,872,893.40 | 9.4% |
| `gemini-4-neon-high` | 41 | 12,166,028 | 93.5% | 28,954 | 3,059,253.00 | 15.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 45 | 10,340,081 |
| `other_tool` | 25 | 5,518,728 |
| `poll_task` | 1 | 346,618 |
| `read_docs` | 6 | 1,032,291 |
| `read_src` | 117 | 19,705,453 |
| `read_test` | 59 | 11,010,527 |
| `run_test_or_check` | 80 | 20,310,063 |
| `shell_explore` | 60 | 14,596,467 |
| `write_docs` | 9 | 1,851,719 |
| `write_src` | 15 | 3,165,645 |
| `write_test` | 48 | 11,745,603 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
| # | Lens | Location / Topic | Verdict | Route | Evidence & Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `edge-case-hunter` | `enterprise_connectors_crypto.py` (`::` check on compressed IPv6 SCP) | `medium` | `patch` | Verified `"::" in raw.split("/", 1)[0]` runs before `_SCP_GIT_URI_RE.fullmatch(raw)`, rejecting `git@[2001:db8::1]:org/repo.git`. Skip `::` block when SCP regex matches; add test case. |
| 2 | `edge-case-hunter`, `arch-orcia` | `enterprise_connectors_crypto.py` (`_validate_safe_host` IPv4-mapped IPv6) | `high` | `patch` | Verified `_validate_safe_host` lacks `ip.ipv4_mapped` unwrapping (unlike `ssrf_policy.py`), allowing `::ffff:169.254.169.254`. Unwrap `ip.ipv4_mapped` and add matrix cases. |
| 3 | `arch-orcia` | `enterprise_connectors_crypto.py` (integer/hex/octal IPv4 & `PERMANENT_BLOCKED_PORTS`) | `high` | `patch` | Verified `2852039166`/`0xa9fea9fe` pass `ipaddress.ip_address` and ports `{5432,5433,6379,8333,9333,9000}` are unchecked. Validate `socket.inet_aton` and `PERMANENT_BLOCKED_PORTS`. |
| 4 | `arch-orcia` | `git_probe.py` (HTTP redirect SSRF & `HOME`/`known_hosts` isolation) | `high` | `patch` | Verified `http.followRedirects` is not disabled and `HOME` is inherited with `StrictHostKeyChecking=accept-new`. Pass `-c http.followRedirects=false`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, `UserKnownHostsFile=/dev/null`, and remove ambient `HOME`. |
| 5 | `arch-orcia` | `git_probe.py` (DNS resolution `getaddrinfo` pinning) | `medium` | `defer` | Verified `git_probe` performs syntactic URI checks only so L1a/PG18 mocked tests remain socket-hermetic; defer DNS-pinning adapter to `deferred-work.md`. |
| 6 | `arch-orcia` | `_git_connector_probe_routes.py` (`repository_uri` override exfiltration & HTTP downgrade) | `high` | `patch` | Verified `/probe` accepts arbitrary `repository_uri` host/scheme, enabling PAT exfiltration or `https->http` cleartext downgrade. Bind normalized `host == extract_url_host(default_uri)` and forbid `https->http` downgrade. |
| 7 | `arch-orcia`, `verification-gap` | `20261212_321_github_connector_ssh_deploy_keys.py` (`downgrade()` scheme FKs) | `high` | `patch` | Verified `0013` and `20261126_311` define RESTRICT/NO ACTION FKs on `connector_schemes(scheme)` across 4 tables; clean `'github'` rows in all 4 before deleting scheme. |
| 8 | `edge-case-hunter`, `arch-orcia` | `sql_git_deploy_keys.py` (canonical UUID in AAD `owner_id`) | `medium` | `patch` | Verified raw `connector_id`/`datasource_id` strings are used instead of `str(cid_uuid)`/`str(ds_uuid)`. Normalize to canonical UUID strings. |
| 9 | `edge-case-hunter`, `arch-orcia` | `sql_enterprise_connectors.py`, `enterprise_connectors.py`, `sql_workspace_datasources_mutations.py` (`PATCH` host change AAD mismatch) | `medium` | `patch` | Verified changing `base_url`/`uri` host strands AES-256-GCM AAD on stored secrets/SSH keys. Re-encrypt connector secrets/tokens on host change; clear datasource SSH key columns on `uri` host change. |
| 10 | `arch-orcia` | `_git_connector_probe_routes.py` vs `_workspace_datasources_helpers.py` (`enforce_codegraph_access` header elevation) | `high` | `patch` | Verified `_workspace_datasources_helpers.py:169-173` trusts `x-orcia-role`/`x-orcia-active-hat` for elevation. Patch `_git_connector_probe_routes.py` with non-spoofable lead/admin guard; defer pre-existing `enforce_codegraph_access` fix. |
| 11 | `arch-orcia` | `enterprise_connectors.py` (`436 L > 400 L` `R-CORE-11`) | `low` | `patch` | Verified file is 436 lines; compact re-exports/helper layout to `<= 400 L`. |
| 12 | `arch-orcia` | `sql_enterprise_connectors.py` (`ensure_enterprise_connectors_schema` missing CHECKs) | `false` | `reject` | `CREATE TABLE IF NOT EXISTS` never defined CHECKs; Alembic `20261212_321` owns CHECK constraints. |
| 13 | `verification-gap` | PG18 `GET /connectors` & `GET /datasources` SSH metadata, PAT/fallback `env` probe checks, `PATCH` validation, populated `downgrade()`, and route 403/404/422 tests | `high` | `patch` | Pre-verified across gaps #1–#5: extend unit and PG18 integration tests to assert `GET` projections, `env` injection, PAT + datasource fallback probes, `PATCH` rules, full `downgrade()` invariants, and route RBAC/404/422. |
