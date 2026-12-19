---
title: "Phase 0b Tier 2 RBAC Tool Bridge and Prompt Parity"
type: feature
ticket: "2"
created: "2026-12-19"
status: "done"
baseline_revision: "dae9d5bd690fba1bae414d2054821ae604d6f978" # pragma: allowlist secret
plan_conv_id: "f3d3488c-ae3e-42d8-be82-1bfbfe2cc45e"
route: "full"
route_source: "pinned"
risk: "high"
review: "thorough"
review_source: "pinned"
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 1
context:
  - docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md
  - apps/api/src/orcia_api/routers/_packs_scope_guards.py
  - apps/api/src/orcia_api/routers/_workspace_packs_guards.py
  - packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py
  - packages/orcia-core/src/orcia_core/agents/governed_tool_router.py
  - packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py
  - packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py
  - packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py
  - packages/orcia-core/src/orcia_core/orchestration/_assistant_turn_engine_plan.py
  - .agent_check/tmp/scout_pack-story-phase0-tier2-rbac-tool-bridge-and-prompt-parity.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-04, REQ-05, REQ-06, INV-1, INV-3, INV-4, INV-5, OKR-1

**Problem:** Any non-admin writer can import/activate packs containing Tier 2 UI assets without digest approval, no governed HTTP endpoint bridges Tier 2 `callTool` requests through `GovernedAssistantToolRouter` (and `_assistant_tool_guards.py:135` skips ACL checks on `"scope-global"`), and 5-layer prompt definitions diverge between runtime assembly and Tab 3 governance preview.

**Approach:** Enforce a `PLATFORM_ADMIN`/`SECOPS` `platform_settings` digest allowlist (`If-Match` `428`/`412` + `SettingsChanged`) on Tier 2 pack imports and activations; expose `POST /api/v1/workspaces/{workspace_id}/assistant/turns/{turn_id}/plugin-tool-call` with strict JWT/cookie identity, concrete UUID enforcement, active `PUBLISHED` pack membership, `passthrough` lock, `user ∩ plugin` delegation ceiling, and Steps A–E routing (`origin="TIER2_WEBVIEW"`); and unify the 5-layer prompt IDs/immutability/SHA-256 hashing across runtime and preview with sanitized `<plugin_formatting_capabilities>` blocks.

## Boundaries & Constraints

**Always:** INV-1 (reuse existing `platform_settings`, `declarative_pack_bundles`, `workspace_pack_activations`, `GovernedAssistantToolRouter`, `audit_ledger`, `domain_events_outbox`), INV-3 (`lint-imports = 0`, files `<= 400` L), INV-4 (`PREREQ-26.4..26.6` closure), INV-5 (`diff-cover >= 80%`, Tier-1 branch coverage `>= 80%`, OpenAPI 0-diff).

**Never:** Never pass `contributes.promptCapabilities` via `system_instructions_override`; never allow non-admin Tier 2 import/activation or unapproved digests; never bypass Step B (`CONTINUE_IN_PROCESS` + `HumanArbitrationRequested`); never use `persona_key` fallback on `plugin-tool-call`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-04 | Tier 2 RBAC & allowlist | Non-admin import/activation or unapproved digest; allowlist mutation | `403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED`; allowlist update requires approver + `If-Match` | `428`/`412` on missing/stale `If-Match`; `403` on non-approver |
| REQ-05 | `plugin-tool-call` bridge | `"scope-global"`, undeclared tool, observer, valid read tool, SI write | Invalid scope `400`; undeclared/observer `403`; valid runs Steps A–E with `origin="TIER2_WEBVIEW"` | Step B returns `APPROVAL_REQUIRED` + `CONTINUE_IN_PROCESS` |
| REQ-06 | 5-layer prompt parity | Identical workspace/user/pack/plugin inputs; `[LAYER_1]` injection | Identical layer IDs, immutability, SHA-256 across runtime and preview; markers escaped | `<= 800` chars/plugin, `<= 2,400` chars total |

</frozen-after-approval>

## Code Map

See `.agent_check/tmp/scout_pack-story-phase0-tier2-rbac-tool-bridge-and-prompt-parity.md` for full symbol manifest.
- `packages/orcia-core/src/orcia_core/packs/{errors,_error_catalog,__init__}.py` — `Tier2PluginApprovalRequiredError` (`403`).
- `packages/orcia-core/src/orcia_core/permissions/{_tier2_allowlist,platform_settings,errors,_error_catalog,__init__}.py` & `apps/api/src/orcia_api/dependencies/_lifespan_services.py` — Tier 2 digest allowlist (`approved_digests`, `execute_approved_digests`) & `WorkspaceUuidRequiredError` (`400`).
- `apps/api/src/orcia_api/routers/{_tier2_plugin_guards,_packs_scope_guards,_workspace_packs_guards,workspace_packs,_settings_ingestion_helpers}.py` — fail-closed Tier 2 import/activation gates + Bearer auth fix on `PATCH /api/v1/settings/entries`.
- `packages/orcia-core/src/orcia_core/packs/{_internal/_sql_pack_plugin_lookup,_internal/_sql_workspace_pack_queries,workspace_packs_service}.py` — active `PUBLISHED` pack plugin lookup (`scope_type IN ('GLOBAL', 'BU')`, deterministic ordering).
- `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py` & `agents/{_assistant_tool_guards,_assistant_tool_idempotency,_assistant_tool_audit,governed_tool_router}.py` — `origin="TIER2_WEBVIEW"`, concrete UUID check, sanitized plugin idempotency & collision-free audit `source_event_id`.
- `apps/api/src/orcia_api/{schemas/assistant_plugin_tools,routers/assistant_plugin_tools,_router_registry}.py` — `plugin-tool-call` endpoint.
- `packages/orcia-core/src/orcia_core/observability/prompt_sanitization.py`, `agents/_assistant_tool_sanitization.py`, `orchestration/{_plugin_prompt_capabilities,assistant_harness_types,assistant_profile_adaptation,assistant_prompt_preview,assistant_prompt_builder,_assistant_turn_engine_plan}.py` — prompt parity & capability block.
- `packages/api-client/{openapi.json,src/generated/schema.ts}` & `docs/product/capabilities.yaml` (`CAP-260`) + generated site manifests.

## Tasks & Acceptance

- [x] **REQ-04**: Add `Tier2PluginApprovalRequiredError`, `platform_settings` digest allowlist with RBAC/`If-Match`/`SettingsChanged` + server-side `execute_approved_digests`, lifespan seed, and fail-closed import/activation guards.
- [x] **REQ-05**: Add `ToolCallOrigin`, concrete UUID guard before line 135, plugin idempotency/audit metadata + collision-free `source_event_id`, `WorkspacePacksService` lookup, `plugin-tool-call` router & DTOs, regenerate OpenAPI client.
- [x] **REQ-06**: Extract `neutralize_untrusted_text` to `observability/prompt_sanitization.py`, add `_plugin_prompt_capabilities.py`, align `AssistantLayerId` & SHA-256 across `assemble_prompt` and `build_five_layers_preview_items`.
- [x] **Verification**: Add L1a unit and L2 PG18/Redis integration tests, pass targeted pytest + OpenAPI 0-diff + `gate --profile post-worker` (`7/7`) + `thorough` review + `close-story`.

## Implementation Notes

- All three `AD-26` Phase 0b prerequisites (`PREREQ-26.4..26.6`) closed with `lint-imports = 0` (`AD-19`), OpenAPI 0-diff (`AD-1`), and `pnpm site:check` green.
- Uncovered and fixed a real production bug during L2 PG18 testing: `execute_patch_platform_setting` (`apps/api/src/orcia_api/routers/_settings_ingestion_helpers.py:39`) previously called `auth.resolve_user(persona_key=...)` instead of `resolve_request_user(request, persona_key=...)`, rejecting Bearer-authenticated `PATCH /api/v1/settings/entries` with `401`.
- Kept all modified/created non-test files `<= 400` L (`platform_settings.py` = 400 L, `assistant_prompt_builder.py` = 396 L, `errors.py` = 394 L).

## Plan Change Log

## Review Triage Log

Pass 1 (`thorough`: `arch-orcia` pro, blind `edge-case-hunter` flash, `verification-gap` flash):
- **Fixed (High — Server-side execute approval)**: Removed trust in manifest `secops_execute_approved`; added server-side `execute_approved_digests` in `platform_settings` (`_tier2_allowlist.py`, `platform_settings.py`, `assistant_plugin_tools.py`).
- **Fixed (High — Fail-closed ZIP/manifest guards)**: Aligned `_tier2_plugin_guards.py` max entry size to `MAX_SINGLE_FILE_BYTES` (2 MiB) with bounded `zf.open().read(MAX+1)`; fail closed (`PackInvalidArchiveError`) on oversized/malformed manifests and non-list `assistant_plugins`; aligned `_collect_plugin_entries` root keys; eliminated partial-allowlist bypass via per-entry digest fallback/sentinel; verified declared `asset_path` bytes against claimed SHA-256; enforced `GLOBAL`/`BU` scope check even when `scope_type` is `None`; fail closed in `_workspace_packs_guards.py` when `bundle_row is None` with active engine.
- **Fixed (High — Audit collision, revocation & lookup)**: Namespaced `uuid5` `source_event_id` by `origin`/`workspace_id`/`user_id`/`plugin_id` (`_assistant_tool_audit.py`); enforced `approved_digests` check on all `plugin-tool-call` calls (blocking revoked digests for read tools too); fixed `("read",)` tuple fallback bug and added `dpb.scope_type IN ('GLOBAL', 'BU')` + deterministic `ORDER BY` (`_sql_pack_plugin_lookup.py`).
- **Fixed (Medium)**: Validated non-blank `turn_id`, rejected mismatched `payload.asset_sha256`, logged `asset_sha256=None` when `plugin_spec is None`, sanitized `:` in `plugin_id` inside idempotency key; appended plugin capabilities strictly *after* `ontology_block` in `build_system_instructions`; sanitized `plugin_id` marker tags (`[LAYER_1]`), guarded non-string `snippet`, capped raw text before escaping (`_plugin_prompt_capabilities.py`), and sanitized ontology text in `assistant_prompt_preview.py`.
- **Fixed (Verification Gaps)**: Expanded L1a and L2 assertions for positive BU Tier 2 import, `SECOPS` approver, `WORKSPACE`-scoped activation rejection, partial-allowlist/malformed-zip/mismatch/none-scope checks, revoked digest read denial, `execute_approved_digests` vs manifest flag, `ScopeAccessGuard` 404, HTTP `400` on `"scope-global"`/`"global"`/`"not-a-uuid"`, idempotency replay + cross-plugin audit uniqueness, `locale="fr"` parity, fallback `assemble_prompt` branch, cross-layer 2,400-char cap, `ontology_concepts_summary` ordering, and PG18 `PATCH /api/v1/settings/entries` with `If-Match` + PII absence assertion.
- **Deferred/Accepted**: PG18 persistence/sync for `PlatformSettingsService` (pre-existing in-memory service across the repo) and SeaweedFS CAS per-asset serving (`/plugin-assets/<asset_sha256>`) remain scoped to Story 5 (`AD-26` Phase 3); `allow_system_override=True` remains internal-only (`False` by default, zero untrusted callers).

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | `Create` | `tests/unit/test_ad26_phase0b_rbac_tool_bridge_and_prompt_parity.py` | Negative/positive RBAC, digest allowlist `If-Match`/`SettingsChanged`/`execute_approved_digests`, fail-closed zip/manifest checks, `plugin-tool-call` UUID/observer/revocation/mismatch/delegation/idempotency matrix, and FR/EN 5-layer SHA-256 parity + injection escaping (`REQ-04..06`, `INV-1,3,5`). |
| L1b | `Extend` | `tests/unit/test_story_3_3_assistant_agent_5_nodes_and_context_ports.py` | Updated Layer 1 ID assertion to `1_CONSTITUTION` and added `assert service._engine is not None` for strict mypy. |
| L2 | `Create` | `tests/integration/api/test_ad26_phase0b_plugin_tool_bridge_postgres18.py` | Real PG18 + Redis: unapproved activation/call `403`, `PATCH /api/v1/settings/entries` with `If-Match`, `scope-global` `400`, undeclared tool / unknown plugin `403`, valid read call + PII non-leak + `ASSISTANT_TOOL_INVOKED`/`DENIED` metadata, Step B `HumanArbitrationRequested` outbox (`REQ-04, REQ-05`, `INV-1,5`). |
| L3 | `Extend` | `tests/contract/test_openapi_contract.py` | OpenAPI 3.1 0-diff check after regenerating `packages/api-client/` (`AD-1`, `AD-17`). |
| L4 | `N/A` | — | Deterministic prompt assembly parity only; no LLM cassette/model behavior changed. |
| Security | `N/A` | — | No new security suite file required; reused existing `tests/security/test_story_31_7_packs_isolation_and_guards.py` and `tests/security/test_agent_authorization_and_tool_execution_matrix.py` (all PASS). |
| L5 | `N/A` | — | No UI/Webview component shipped in Phase 0b (deferred to Stories 3–4). |

**Commands:**
- `.venv/bin/pytest tests/unit/test_ad26_phase0b_rbac_tool_bridge_and_prompt_parity.py tests/integration/api/test_ad26_phase0b_plugin_tool_bridge_postgres18.py tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py tests/contract/test_openapi_contract.py -k "not schemathesis" --no-cov -q` -- expected: PASS
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format --story-id story-phase0-tier2-rbac-tool-bridge-and-prompt-parity` -- expected: PASS (7/7)
- `.venv/bin/python scripts/agent_check.py close-story --story-id story-phase0-tier2-rbac-tool-bridge-and-prompt-parity --base dae9d5bd690fba1bae414d2054821ae604d6f978` -- expected: PASS
