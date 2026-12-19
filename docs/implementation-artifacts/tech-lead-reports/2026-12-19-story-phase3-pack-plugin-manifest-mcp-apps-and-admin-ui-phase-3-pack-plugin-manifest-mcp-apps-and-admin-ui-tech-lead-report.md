---
date: 2026-12-19
story: "story-phase3-pack-plugin-manifest-mcp-apps-and-admin-ui"
domain: "General (feature)"
summary: "Add `PackDraftEntityType.ASSISTANT_PLUGIN` (`x-orcia.assistant_plugins` / `orcia-plugin.json`) in `packs/models.py` and `ApmPackCodec`; persist per-asset SeaweedFS CAS `cas/plugins/<sha256>` with dig…"
status: built
route: dispatch
baseline_commit: "77ca0b55b3e5d1ef72ad080723822dfbc06155da" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-phase3-pack-plugin-manifest-mcp-apps-and-admin-ui — Phase 3 Pack Plugin Manifest MCP Apps and Admin UI

- **Date**: 2026-12-19
- **Story / Sprint Key**: `story-phase3-pack-plugin-manifest-mcp-apps-and-admin-ui`
- **Capability(ies)**: `REQ-13`, `REQ-14`, `REQ-15`, `REQ-16`
- **Author / Context**: Add `PackDraftEntityType.ASSISTANT_PLUGIN` (`x-orcia.assistant_plugins` / `orcia-plugin.json`) in `packs/models.py` and `ApmPackCodec`; persist per-asset SeaweedFS CAS `cas/plugins/<sha256>` with digest-verified `GET /api/v1/workspaces/<ws_id>/packs/<bundle_id>/plugin-assets/<asset_sha256>` (`409 ERR_PLUGIN_INTEGRITY_MISMATCH`); render CAS-pinned MCP App `ui://` resources (`422 ERR_PLUGIN_DIGEST_UNPINNED`); record `PLUGIN_TIER2_APPROVED/REVOKED`, `PLUGIN_INTEGRITY_MISMATCH`, and `PLUGIN_SECURITY_VIOLATION` in `audit_ledger` (routine loads/render errors to `structlog`/OTel); and surface Tier badges plus approve/revoke digest controls in existing `/admin` and Space views. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-13`, `REQ-14`, `REQ-15`, `REQ-16` | `OKR-4` | `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`

**Problem:** Business Packs cannot yet declare `ASSISTANT_PLUGIN` (`orcia-plugin.json`) entities, store/serve per-asset Tier 2 Webview bundles from SeaweedFS CAS with SHA-256 verification, render CAS-pinned MCP App `ui://` resources in `<PluginWebviewFrame />`, or manage Tier 2 digest approvals inside existing `/admin` and Space views.

**Approach:** Extend `PackDraftEntityType` + `ApmPackCodec` + `PackCasStoragePort` (`cas/plugins/<sha256>`), add digest-verified `/plugin-assets/{asset_sha256}` and CAS-pinned MCP App `ui://` resolution/pinning endpoints, wire `audit_ledger` governance/security events (keeping UI telemetry in `structlog`/OTel), and surface Tier badges plus Approve/Revoke controls inside existing `/admin` and Space screens.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-19T10:58:58Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-ad26-assistant-plugins-webview/tickets/story-phase3-pack-plugin-manifest-mcp-apps-and-admin-ui.md`
- **Story ID**: `story-phase3-pack-plugin-manifest-mcp-apps-and-admin-ui`
- **Targets**: `7` | **Query tokens**: `admin, and, apps, manifest, mcp, pack, phase, plugin, req`
- **Scope Ceiling**: `7/15` files
- **Risk Tier Hint**: `Tier-1 (branches>=80%, mutmut>=75%)`

#### 1. Target Symbols & Line Ranges
- `apps/api/src/orcia_api/routers/packs.py` (`285` L, bounded-read required (>200 L)): 7 symbol(s)
- `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md` (`91` L, compact): *(no top-level exported symbols)*
- `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py` (`298` L, bounded-read required (>200 L)): 13 symbol(s)
- `packages/orcia-core/src/orcia_core/packs/import_service.py` (`295` L, bounded-read required (>200 L)): 13 symbol(s)
- `packages/orcia-core/src/orcia_core/packs/models.py` (`278` L, bounded-read required (>200 L)): 18 symbol(s)
- `packages/orcia-core/src/orcia_core/packs/ports.py` (`87` L, compact): 13 symbol(s)
- `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py` (`281` L, bounded-read required (>200 L)): 16 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/api/src/orcia_api/routers/packs.py:70-81` | `async def _load_pg_connectors_by_kind` |
| `apps/api/src/orcia_api/routers/packs.py:84-87` | `async def _list_pg_bundles` |
| `apps/api/src/orcia_api/routers/packs.py:91-105` | `async def list_declarative_packs` |
| `apps/api/src/orcia_api/routers/packs.py:109-146` | `async def check_packs_connectors_health` |
| `apps/api/src/orcia_api/routers/packs.py:174-218` | `async def import_declarative_pack_archive` |
| `apps/api/src/orcia_api/routers/packs.py:226-254` | `async def delete_declarative_pack_bundle` |
| `apps/api/src/orcia_api/routers/packs.py:267-285` | `async def export_declarative_pack_bundle_zip` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:31-295` | `class GovernedMcpExposureService` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:39-46` | `GovernedMcpExposureService._require_repository_when_strict` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:48-62` | `GovernedMcpExposureService.register_pat_mcp_token` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:64-80` | `GovernedMcpExposureService.register_pat_mcp_token_async` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:85-115` | `GovernedMcpExposureService.configure_agent_mcp_exposure` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:117-147` | `GovernedMcpExposureService.configure_agent_mcp_exposure_async` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:149-158` | `GovernedMcpExposureService.list_exposed_agents_async` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:160-173` | `GovernedMcpExposureService.list_governed_mcp_tools` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:175-189` | `GovernedMcpExposureService.list_governed_mcp_tools_async` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:191-221` | `GovernedMcpExposureService.invoke_governed_mcp_tool` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:223-234` | `GovernedMcpExposureService.verify_pat_token_for_workspace_async` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:236-270` | `GovernedMcpExposureService.invoke_governed_mcp_tool_async` |
| `packages/orcia-core/src/orcia_core/orchestration/governed_mcp_exposure.py:272-295` | `GovernedMcpExposureService.invoke_governed_mcp_read_only_for_assistant_async` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:26-41` | `class PackImportOutcome` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:44-255` | `class PackImportService` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:60-62` | `PackImportService.set_engine` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:64-65` | `PackImportService.set_cas_storage` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:67-70` | `PackImportService._require_engine` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:72-107` | `PackImportService.import_zip_bytes` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:109-141` | `PackImportService.import_directory` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:143-162` | `PackImportService.delete_bundle` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:164-171` | `PackImportService.list_bundles` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:173-175` | `PackImportService.get_bundle` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:177-204` | `PackImportService._apply_scope_overrides` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:206-255` | `PackImportService._persist_bundle` |
| `packages/orcia-core/src/orcia_core/packs/import_service.py:258-292` | `async def seed_system_packs_on_engine` |
| `packages/orcia-core/src/orcia_core/packs/models.py:16-20` | `class PackBundleKind` |
| `packages/orcia-core/src/orcia_core/packs/models.py:23-27` | `class PackScopeType` |
| `packages/orcia-core/src/orcia_core/packs/models.py:30-34` | `class PackSourceOrigin` |
| `packages/orcia-core/src/orcia_core/packs/models.py:37-40` | `class PackBundleStatus` |
| `packages/orcia-core/src/orcia_core/packs/models.py:43-54` | `class PackDraftEntityType` |
| `packages/orcia-core/src/orcia_core/packs/models.py:57-61` | `class PackSlotTargetKind` |
| `packages/orcia-core/src/orcia_core/packs/models.py:64-66` | `class PackReadinessStatus` |
| `packages/orcia-core/src/orcia_core/packs/models.py:69-79` | `class PackSlotSpec` |
| `packages/orcia-core/src/orcia_core/packs/models.py:82-86` | `class PackQuickActionSpec` |
| `packages/orcia-core/src/orcia_core/packs/models.py:89-99` | `class PackAgentSpec` |
| `packages/orcia-core/src/orcia_core/packs/models.py:102-113` | `class PackSkillSpec` |
| `packages/orcia-core/src/orcia_core/packs/models.py:116-121` | `class PackInstructionSpec` |
| `packages/orcia-core/src/orcia_core/packs/models.py:124-132` | `class PackDnaMechanismSpec` |
| `packages/orcia-core/src/orcia_core/packs/models.py:135-143` | `class PackPolicySpec` |
| `packages/orcia-core/src/orcia_core/packs/models.py:146-152` | `class PackHelpArticleSpec` |
| `packages/orcia-core/src/orcia_core/packs/models.py:155-158` | `class PackLockFileEntry` |
| `packages/orcia-core/src/orcia_core/packs/models.py:161-164` | `class PackLockSpec` |
| `packages/orcia-core/src/orcia_core/packs/models.py:167-189` | `class PackManifestV2` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:16-29` | `class PackCodecPort` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:19-21` | `PackCodecPort.decode_directory` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:23-25` | `PackCodecPort.decode_zip_bytes` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:27-29` | `PackCodecPort.encode_zip_bytes` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:33-53` | `class PackCasStoragePort` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:36-45` | `PackCasStoragePort.put_archive_zip` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:47-49` | `PackCasStoragePort.get_archive_zip` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:51-53` | `PackCasStoragePort.head_archive_zip` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:57-84` | `class PackBundleRepositoryPort` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:60-67` | `PackBundleRepositoryPort.upsert_bundle_v2` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:69-76` | `PackBundleRepositoryPort.list_bundles_v2` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:78-80` | `PackBundleRepositoryPort.get_bundle_v2` |
| `packages/orcia-core/src/orcia_core/packs/ports.py:82-84` | `PackBundleRepositoryPort.delete_bundle` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:41-278` | `class WorkspacePacksService` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:47-48` | `WorkspacePacksService.set_engine` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:50-51` | `WorkspacePacksService.has_engine` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:53-56` | `WorkspacePacksService._require_engine` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:58-67` | `WorkspacePacksService.list_workspace_packs` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:69-92` | `WorkspacePacksService.bind_pack_slots` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:94-123` | `WorkspacePacksService.activate_pack` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:125-144` | `WorkspacePacksService.deactivate_pack` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:146-165` | `WorkspacePacksService.reorder_packs` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:167-184` | `WorkspacePacksService.enforce_run_start_readiness` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:186-215` | `WorkspacePacksService.pin_run_lock` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:217-221` | `WorkspacePacksService.sync_run_status` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:223-234` | `WorkspacePacksService.attach_pinned_packs_to_run_lock` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:236-240` | `WorkspacePacksService.get_run_lock` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:242-261` | `WorkspacePacksService.inspect_pack_for_activation` |
| `packages/orcia-core/src/orcia_core/packs/workspace_packs_service.py:263-278` | `WorkspacePacksService.resolve_active_published_pack_plugin` |

#### 1b. Transitive Blast Radius (1-hop)
- Source: `ast_fallback` (`511.3ms`) | Callers: `0` | Callees: `33` | Fallback: `endpoint_unset`
- **Tier-1 1-Hop Neighbors**: `apps/api/src/orcia_api/routers/auth.py` (auth_iam)
##### Callees (`33`)
- `apps/api/src/orcia_api/dependencies/__init__.py`
- `apps/api/src/orcia_api/dependencies/_core_providers.py`
- `apps/api/src/orcia_api/routers/_pack_composer_helpers.py`
- `apps/api/src/orcia_api/routers/_packs_export_legacy_route.py`
- `apps/api/src/orcia_api/routers/_packs_router_helpers.py`
- `apps/api/src/orcia_api/routers/_packs_scope_guards.py`
- `apps/api/src/orcia_api/routers/auth.py` **[TIER-1: auth_iam]**
- `apps/api/src/orcia_api/schemas/_pack_composer.py`
- `apps/api/src/orcia_api/schemas/packs.py`
- `apps/api/src/orcia_api/schemas/process_studio_v2.py`
- `packages/orcia-connectors/src/orcia_connectors/adapters/__init__.py`
- `packages/orcia-core/src/orcia_core/bootstrap/__init__.py`
- `packages/orcia-core/src/orcia_core/observability/logging.py`
- `packages/orcia-core/src/orcia_core/orchestration/_governed_mcp_helpers.py`
- `packages/orcia-core/src/orcia_core/orchestration/errors.py`
- `packages/orcia-core/src/orcia_core/orchestration/remote_test_bench_models.py`
- `packages/orcia-core/src/orcia_core/packs/__init__.py`
- `packages/orcia-core/src/orcia_core/packs/_internal/_sql_pack_delete_tx.py`
- `packages/orcia-core/src/orcia_core/packs/_internal/_sql_pack_import_tx.py`
- `packages/orcia-core/src/orcia_core/packs/_internal/_sql_pack_plugin_lookup.py`
- *(+13 more)*

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via reverse_import:tests.unit.fakes.test_app_helpers, router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.pack_import_deps, reverse_import:orcia_core.packs)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L107, `test_can_manage_workspace_codegraph_matrix`:L224, `test_codegraph_read_span_anti_path_traversal`:L261, `test_codegraph_read_span_bounds_validation`:L278 (+3)] *(via reverse_import:orcia_api.routers._assistant_llm_tools_and_budget, reverse_import:tests.unit.fakes.test_app_helpers)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_31_7_packs_red_team_security.py` [legacy-story-file; parametrize: `test_archive_red_team_zip_slip_symlink_and_hooks_fail_closed`:L109] *(via reverse_import:tests.security._packs_red_team_fixtures, router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_4_observer_and_rbac_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- *(+13 more)*
##### Unit (`tests/unit/`)
- `tests/unit/packs/test_soft_pack_activation_and_preflight.py` [canonical] *(via reverse_import:orcia_api.routers._pack_readiness_preflight, reverse_import:orcia_api.routers._workspace_packs_guards)*
- `tests/unit/packs/test_story_31_1_apm_codec_and_security.py` [legacy-story-file] *(via reverse_import:orcia_core.packs, router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py)*
- `tests/unit/packs/test_story_31_1_codec_synthesis_and_seeder.py` [legacy-story-file; parametrize: `test_apm_codec_rejects_malformed_manifests_frontmatter_and_vectors`:L95] *(via reverse_import:orcia_core.packs, reverse_import:orcia_core.packs._internal)*
- `tests/unit/packs/test_story_31_1_security_and_starlark_dos.py` [legacy-story-file; parametrize: `test_apm_codec_rejects_unsafe_starlark_ast`:L69] *(via reverse_import:orcia_api.errors, reverse_import:orcia_api.errors._registry_classes)*
- `tests/unit/packs/test_story_31_3_namespacing_and_flat_ontology.py` [legacy-story-file] *(via reverse_import:orcia_core.packs, reverse_import:orcia_core.packs.namespacing)*
- `tests/unit/packs/test_story_31_3_ontology_and_autocomplete.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/unit/packs/test_story_31_4_slot_guard_and_errors.py` [legacy-story-file] *(via reverse_import:orcia_api.errors, reverse_import:orcia_api.errors.registry)*
- `tests/unit/packs/test_story_31_5_closure_analyzer_and_helpers.py` [legacy-story-file] *(via reverse_import:orcia_core.packs, reverse_import:orcia_core.packs._internal)*
- *(+112 more)*
##### Contract & Evals
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via reverse_import:tests.unit.fakes.test_app_helpers, router_prefix:apps/api/src/orcia_api/routers/assistant_plugin_tools.py)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/test_declarative_packs_and_wizards_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_core.packs, router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py)*
- `tests/integration/api/test_ad26_phase0b_plugin_tool_bridge_postgres18.py` [canonical; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_plugin_tools.py, router_prefix:apps/api/src/orcia_api/routers/workspace_packs.py)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_plugin_tools.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/integration/test_soft_pack_activation_and_slot_guard_postgres18.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_workflows_delete_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_plugin_tools.py)*
- `tests/integration/test_story_11_3_mcp_and_test_bench_postgres18_redis.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/mcp_and_test_bench.py)*
- `tests/integration/test_story_24_3_mcp_audit_and_redis_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/mcp_and_test_bench.py, router_prefix:apps/api/src/orcia_api/routers/packs.py)*
- `tests/integration/test_story_31_2_pack_import_and_day0_postgres18_s3.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py, router_prefix:apps/api/src/orcia_api/routers/_workflows_delete_routes.py)*
- `tests/integration/test_story_31_5_pack_composer_and_export_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
- *(+57 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` *(query-match)*
- `apps/web/e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts` *(query-match)*
- `apps/web/src/__tests__/declarative-packs-and-durable-wizards-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/epics-14-15-process-studio-v2-and-declarative-packs.test.tsx` *(query-match)*
- `apps/web/src/__tests__/shell-settings-packs-and-activity.test.tsx` *(query-match)*
- `apps/web/src/__tests__/space-pack-scoping-and-empty-state.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-24-3-mcp-bench-packs-health-and-cockpit-wfkey.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-33-2b-admin-rbac-and-mcp-bench.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-055` | Workflow studio and pack registry | feature | live | runtime | UJ-19 | 2 |
| `CAP-082` | MCP services, remote A2A agents, and test bench | feature | live | runtime | UJ-9, UJ-19 | 3 |
| `CAP-083` | orcia-pack-builder workshop (processes 1-5, generate-and-attach, vali… | feature | live | runtime | UJ-10, UJ-19 | 1 |
| `CAP-084` | My Workspaces — glossary/ontology integration (option A) and pack-bui… | feature | live | runtime | UJ-18 | 1 |
| `CAP-092` | 'My Agents' menu — pack visibility and bridge to assistant | feature | live | runtime | UJ-19 | 1 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/installedPacksMockHandler.ts` | Vitest setup/mock helper module. | `handleInstalledPacksRoute`, `seedVitestActivePacks` |
| `apps/web/src/__tests__/setup/vitestEpic31MockState.ts` | Vitest setup/mock helper module. | `DEFAULT_SDLC_SLOTS`, `EPIC31_TRACE_ID`, `MockEpic31DraftPack`, `MockWsPackState`, `checkAndUnlinkDraftMembership`, `epic31MockStore`, `getEpic31WsState`, `isEpic31Observer`, `resetVitestEpic31PackState`, `seedMockDraftPackForEntity` |
| `apps/web/src/__tests__/setup/vitestEpic31PackHandlers.ts` | Vitest setup/mock helper module. | `handleVitestEpic31PackRoute`, `listMockImportedPacks` |
| `apps/web/src/__tests__/setup/vitestEpic31WorkspacePacksMock.ts` | Vitest setup/mock helper module. | `handleVitestEpic31WorkspacePackRoute` |
| `tests/integration/_shared_pg18_seeds_fixture.py` | Typed PG18 seed and Day-0 reset module helpers for Layer 2 integration tests. | `ActivatedPackSlotsResult`, `SeededWorkspaceAdmin`, `activate_pack_with_slots()`, `load_reset_db_first_boot_module()`, `load_script_module()`, `seed_org_workspace_admin()` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |

**Always:** `INV-1` (reuse `declarative_pack_bundles`, `PackCasStoragePort`, `workspace_pack_activations`, `platform_settings`, `audit_ledger`; zero parallel tables/auth/tabs), `INV-2` (zero `dangerouslySetInnerHTML`, opaque `sandbox="allow-scripts"`, zero-egress CSP without `navigate-to 'none'` or `'unsafe-eval'`), `INV-3` (`lint-imports = 0`, zero dynamic Python imports `AD-20`, files `<= 400` L), `INV-4` (preserve Phase 0 `PREREQ-26.1..6` gates), `INV-5` (`AD-17` `diff-cover >= 80%`, `lint_spine.py = 0`, `pnpm site:sync` + `pnpm site:check = 0`, real PG18/SeaweedFS integration + Playwright E2E).

**Never:** No parallel plugin tables or auth paths; no new top-level `/admin` or sidebar navigation tab (`AD-14` A3); no Node `.vsix` runtime or `vscode` API shim; no unpinned remote MCP App `ui://` execution; no routine Webview load or benign syntax-error writes to `audit_ledger`; no `@orcia/api-client` or network imports inside `packages/ui`.

### 1.3 Acceptance Criteria
- REQ-13: WHEN a `.zip` pack with `x-orcia.assistant_plugins` or `orcia-plugin.json` is imported and exported, the system shall persist `PackDraftEntityType.ASSISTANT_PLUGIN` metadata in `declarative_pack_bundles`, round-trip deterministically, and reject any dynamic Python import (`422`).
- REQ-14: WHEN `GET /api/v1/workspaces/{ws}/packs/{bid}/plugin-assets/{sha}` is requested for an active `PUBLISHED` approved asset, the system shall return `200` with zero-egress CSP, `X-Orcia-SRI`, and `Cache-Control: immutable`, AND WHEN CAS bytes diverge from `{sha}`, fail closed with `409 ERR_PLUGIN_INTEGRITY_MISMATCH` and record `PLUGIN_INTEGRITY_MISMATCH` in `audit_ledger`.
- REQ-15: WHEN an unpinned or drifted MCP App `ui://` resource is requested, the system shall fail closed with `422 ERR_PLUGIN_DIGEST_UNPINNED`, AND WHEN pinned in CAS/manifest, render inside `<PluginWebviewFrame />`.
- REQ-16: WHEN SecOps/Admin approves or revokes a Tier 2 digest in existing `/admin` (`Global Packs` or `Connectors/MCP Bench`), the system shall write `PLUGIN_TIER2_APPROVED`/`PLUGIN_TIER2_REVOKED` to `audit_ledger` without adding top-level tabs, AND WHEN benign render errors or routine Webview loads occur, emit only `structlog`/OTel with zero `audit_ledger` rows.

- **Ticket `verify`**: Integration (`testcontainers` PG18/SeaweedFS) and Playwright E2E tests confirm manifest round-trip, CAS SHA-256 verification (`409` on tamper), unpinned MCP App rejection (`422`), `audit_ledger` security events only, and `/admin` approve/revoke UX without new top-level menus.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-13 | Pack manifest round-trip | `.zip` with `x-orcia.assistant_plugins` / `orcia-plugin.json` + static UI asset | Decodes `PackDraftEntityType.ASSISTANT_PLUGIN`, pins `asset_sha256`/`cas_object_key`, exports deterministically | `422 ERR_PACK_EXECUTABLE_HOOK_FORBIDDEN` on `.py`/dynamic import; `422 ERR_PACK_INVALID_ARCHIVE` on bad asset/hash |
| REQ-14 | Valid vs tampered CAS asset | `GET /api/v1/workspaces/{ws}/packs/{bid}/plugin-assets/{sha}` | Valid returns `200` + zero-egress CSP + `X-Orcia-SRI` + `Cache-Control: private, max-age=31536000, immutable` | Tampered CAS bytes -> `409 ERR_PLUGIN_INTEGRITY_MISMATCH` + `PLUGIN_INTEGRITY_MISMATCH` audit; unapproved -> `403` |
| REQ-15 | Pinned vs drifted MCP App `ui://` | Workspace resolves `ui://app/view` with pinned vs unpinned/drifted digest | Pinned returns CAS bytes + metadata rendered in `<PluginWebviewFrame />` | Unpinned or drifted -> `422 ERR_PLUGIN_DIGEST_UNPINNED` fail-closed |
| REQ-16 | Approval/security vs benign UI noise | SecOps approve/revoke digest + security violation vs benign Mermaid syntax error | Approve/revoke writes `PLUGIN_TIER2_APPROVED`/`REVOKED`; violation writes deduplicated `PLUGIN_SECURITY_VIOLATION` (`error_fingerprint_sha256`) | Benign render error emits `structlog`/OTel only (`0` `audit_ledger` rows) |
| INV-1 | Admin & Space UI placement | `/admin` (`packs`, `connectors`) & Space (`packs`, `sources`, `agents/mcp`) | Tier badges, SHA-256, scopes, Approve/Revoke rendered in existing screens only | Zero new top-level `/admin` tabs; Space writers/observers cannot approve digests |

- **Zero Parallel Storage (`INV-1`):** Reuse `GLOBAL/global/packs/tier2_plugin_approved_digests` (`platform_settings`, `If-Match` + `SettingsChanged` outbox) extending its `value_jsonb` with optional `pinned_mcp_apps` map alongside `approved_digests` and `execute_approved_digests`.
- **File-Size Cap (`<= 400` L):** Existing routers/views (`apm_codec.py` 266 L, `workspace_packs.py` 255 L, `PluginWebviewFrame.tsx` 378 L) are near ceiling; isolate new Story 5 logic in dedicated modules (`_assistant_plugin_codec.py`, `plugin_assets.py`, `mcp_app_resources.py`, `McpAppWebviewCard.tsx`, `Tier2PluginGovernancePanel.tsx`, `AdminMcpAppPinningPanel.tsx`).
- **CSP Reuse (`INV-2`):** Build `/plugin-assets/*` zero-egress CSP via a shared helper in `apps/api/src/orcia_api/middleware/security_headers.py` (omitting `navigate-to 'none'` and `'unsafe-eval'`; allowing `wasm-unsafe-eval` only if `allow_wasm=True`), overriding middleware `setdefault`.
- **E2E Capability Parity & Audit Registration:** Give `apps/web/e2e/35-ad26-phase3-admin-digests-and-mcp-apps.spec.ts` a valid line-1 `/** @uj ... | @cap ... */` header with strict 1:1 parity in `docs/product/capabilities.yaml`, run `.venv/bin/python scripts/generate_capabilities_index.py`, `pnpm site:sync`, and `pnpm site:check`, and register the spec in `tests/unit/test_e2e_sql_coverage_audit.py`.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [ ] `packages/orcia-core/src/orcia_core/packs/{assistant_plugin_models.py,models.py,errors.py,_error_catalog.py,_internal/_assistant_plugin_codec.py,_internal/apm_codec.py,_internal/_pack_export_renderer.py,_internal/_pack_closure_analyzer.py}` -- Implement `PackDraftEntityType.ASSISTANT_PLUGIN`, plugin manifest models, `409`/`422` domain errors, and `ApmPackCodec` round-trip with zero dynamic Python imports -- satisfies `REQ-13`, `INV-3`.
- [ ] `packages/orcia-core/src/orcia_core/packs/{ports.py,_internal/seaweedfs_pack_cas.py,import_service.py,slot_guard.py,_internal/_sql_pack_import_tx.py,_internal/_sql_pack_publish_export.py,_internal/_sql_workspace_pack_views.py,_internal/_sql_pack_plugin_lookup.py}` & `tests/unit/fakes/in_memory_pack_cas.py` -- Store/read `cas/plugins/<sha256>` via `PackCasStoragePort`, pin `asset_sha256` in `manifest_jsonb` + `run_lock_manifests`, enrich lifecycle `audit_ledger` metadata (`plugin_ids`, `plugin_tiers`, `asset_sha256_map`, `cas_object_key`) -- satisfies `REQ-14`, `REQ-16`, `INV-1`.
- [ ] `packages/orcia-core/src/orcia_core/permissions/_tier2_allowlist.py`, `packages/orcia-core/src/orcia_core/orchestration/mcp_app_pinning.py`, `apps/api/src/orcia_api/routers/{plugin_assets.py,mcp_app_resources.py,settings_and_studio.py,_router_registry.py}` & `apps/api/src/orcia_api/schemas/{packs.py,plugin_assets.py}` -- Add `GET .../plugin-assets/{asset_sha256}` (CSP, SRI, `immutable`, `409` tamper + audit), `POST /api/v1/admin/mcp-apps/pin` + `POST /api/v1/workspaces/{ws}/mcp-apps/resolve` (`422 ERR_PLUGIN_DIGEST_UNPINNED`), `POST .../plugin-security-events` (`error_fingerprint_sha256` dedup), and `PLUGIN_TIER2_APPROVED`/`REVOKED` audit logging on allowlist mutations -- satisfies `REQ-14`, `REQ-15`, `REQ-16`.
- [ ] Tests (`L1a`, `L1b`, `L2` PG18+SeaweedFS, `Security`, `L5` Playwright E2E) -- Cover all I/O matrix cases, negative RBAC/tamper/drift checks, `audit_ledger` vs `structlog` separation, and UI controls -- satisfies `INV-5`.

### 2.3 Backend API, Security & Contracts
- [ ] `packages/api-client/` + `openapi.json` + Vitest OpenAPI mocks + `docs/` (`pnpm site:sync`) -- Regenerate OpenAPI schema, `@orcia/api-client` SDK, Vitest mock handlers, and synced route/capability catalog -- satisfies `INV-5`, `R-CORE-11`.

### 2.4 User Interface & Experience
- [ ] `packages/ui/src/components/plugins/{McpAppWebviewCard.tsx,mcpAppMimePlugin.tsx}` & `packages/ui/src/index.ts` -- Render CAS-pinned MCP App `ui://` and typed MIME outputs inside `<PluginWebviewFrame />` with zero `dangerouslySetInnerHTML` and zero network calls -- satisfies `REQ-15`, `INV-2`.
- [ ] `apps/web/src/features/{settings/packs/Tier2PluginGovernancePanel.tsx,admin/connectors/AdminMcpAppPinningPanel.tsx,spaces/PluginRuntimeTierBadges.tsx,assistant/usePinnedMcpAppResource.ts}` + existing `/admin` (`SettingsPacksSection`, `AdminConnectorsMcpBenchSection`) & Space (`Packs`, `Sources`, `Agents/MCP Exposure`) views + i18n (`fr`/`en`) -- Surface Runtime Tier badges, pinned SHA-256, declared scopes, and SecOps/Admin Approve/Revoke (`If-Match`) controls with zero new top-level tabs -- satisfies `REQ-15`, `REQ-16`, `INV-1`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Rationale / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | Create | `tests/unit/packs/test_ad26_phase3_plugin_manifest_and_cas.py`, `tests/unit/test_ad26_phase3_mcp_apps_and_audit.py` | Verifies `REQ-13` codec/no-Python, `REQ-14` CAS hash & SRI, `REQ-15` `ui://` pin/drift `422`, `REQ-16` audit dedup vs `structlog`. |
| L1b | Create | `packages/ui/src/__tests__/mcp-app-webview-card.test.tsx`, `apps/web/src/__tests__/ad26-phase3-admin-and-space-plugins.test.tsx` | Verifies `<McpAppWebviewCard />` zero-egress/no-`dangerouslySetInnerHTML`, `/admin` Approve/Revoke (`If-Match`), Space Tier badges, zero new top-level tabs. |
| L2 | Create | `tests/integration/api/test_ad26_phase3_plugin_assets_and_mcp_apps_postgres18.py` (`SharedIntegrationTopology` PG18 + SeaweedFS) | Proves real PG18 `declarative_pack_bundles`/`run_lock_manifests`/`audit_ledger` + SeaweedFS `cas/plugins/<sha256>` `200` vs `409` tamper + `422` unpinned `ui://`. |
| L3 | Extend | `tests/contract/test_openapi_contract.py` | Verifies OpenAPI 3.1 contract parity for new `/plugin-assets/*` and `/mcp-apps/*` routes. |
| L4 | N/A | N/A | No live LLM invocation changed in Story 5. |
| Security | Extend | `tests/unit/packs/test_ad26_phase3_plugin_manifest_and_cas.py`, `tests/integration/api/test_ad26_phase3_plugin_assets_and_mcp_apps_postgres18.py` | Negative matrix: dynamic `.py` import block, `409` tamper, `422` unpinned/drifted `ui://`, non-admin approve `403`, observer read-only, `error_fingerprint_sha256` dedup. |
| L5 | Create | `apps/web/e2e/35-ad26-phase3-admin-digests-and-mcp-apps.spec.ts` | Proves `/admin` SecOps digest approve/revoke -> `audit_ledger`, pinned `ui://` rendering in `<PluginWebviewFrame />`, benign Mermaid syntax error producing `0` `audit_ledger` rows, and unchanged top-level `/admin` tabs. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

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
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.91 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/mypy --strict apps/api apps/worker pac…` |
| `lint-tests` | `PASS` | 0 | 9.71 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.54 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_i18n_…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.38 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_integ…` |
| `lint-imports` | `PASS` | 0 | 0.59 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_spine.py --workspa…` |
| `rules-lint` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.55 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.22 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_test_fixture_i…` |
| `openapi-check` | `PASS` | 0 | 11.88 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/export_openapi.py --che…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_vitest_openapi…` |
| `coverage-gate` | `PASS` | 0 | 0.24 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/agent_check_lib/coverag…` |
| `diff-cover` | `PASS` | 0 | 0.34 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m diff_cover.diff_cover_tool /…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `65,019,679` / `17,522,754` |
| Weighted Cost / Pro Share | `13,662,238.30` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `90.6%` / `2.3%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `05f42c20-4408-4c14-85b6-59e44957ffe7, 3992a9ec-145a-411b-9a46-c878dd870bb3, b471e847-a3c0-4b08-9022-1c3837a16b5c, ca165635-0628-435e-a85a-5…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 31 | 2,269,235 | 89.5% | 42,546 | 610,992.50 | 4.5% |
| `gemini-4-neon-high` | 40 | 5,942,319 | 89.3% | 49,162 | 2,043,954.60 | 15.0% |
| `gemini-helium-high` | 172 | 56,808,125 | 90.8% | 157,137 | 11,007,291.20 | 80.6% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 27 | 9,229,347 |
| `other_tool` | 16 | 4,207,224 |
| `read_docs` | 7 | 671,936 |
| `read_src` | 72 | 14,892,985 |
| `read_test` | 10 | 2,130,087 |
| `run_test_or_check` | 35 | 12,017,862 |
| `shell_explore` | 43 | 12,929,298 |
| `write_docs` | 4 | 1,471,335 |
| `write_src` | 19 | 4,094,800 |
| `write_test` | 10 | 3,374,805 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- Quick flash review lens (`fce3aaca-1785-449a-b87a-6ccb44cecb52`) on `diff-77ca0b55b3e5.diff` surfaced 6 findings; all 6 fixed:
  1. Preserved `execute_approved_digests` (+ `pinned_mcp_apps`) in `AdminMcpAppListResponse`, `patchTier2PluginAllowlist`, `Tier2PluginGovernancePanel`, and server-side `_settings_ingestion_helpers.py`.
  2. Made `revoke_pinned_mcp_app` no-op when URI is absent and skip discarding shared digests still referenced by other pinned MCP Apps.
  3. Restricted `GET /api/v1/admin/mcp-apps` to `PLATFORM_ADMIN`/`SECOPS`.
  4. Validated `If-Match` (`428`/`412` `SettingsVersionConflictError`) before writing to SeaweedFS CAS in `pin_mcp_app_snapshot`.
  5. Bounded `_SEEN_SECURITY_FINGERPRINTS` with `OrderedDict` (max 10,000 FIFO eviction).
  6. Rejected binary `application/wasm` in `resolve_pinned_mcp_app` UTF-8 response and fixed `useCallback` dependencies in `Tier2PluginGovernancePanel` and `AdminMcpAppPinningPanel`.
