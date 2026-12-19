---
id: 2
type: story
title: "Phase 0b Tier 2 RBAC Tool Bridge and Prompt Parity"
parent: "epic-ad26-assistant-plugins-webview"
covers: [REQ-04, REQ-05, REQ-06]
okrs: [OKR-1]
invariants: [INV-1, INV-3, INV-4, INV-5]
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
after: [1]
refined: true
hitl: false
risk: high
---

# Phase 0b Tier 2 RBAC Tool Bridge and Prompt Parity

## Description

Closes the remaining three mandatory `AD-26` prerequisites (`PREREQ-26.4`, `PREREQ-26.5`, `PREREQ-26.6`) before any Tier 2 Webview ships. Locks down Tier 2 UI asset import and activation via a `PLATFORM_ADMIN`/`SECOPS` digest allowlist in `platform_settings` (`If-Match`), exposes a governed `POST /api/v1/workspaces/<ws_id>/assistant/turns/<turn_id>/plugin-tool-call` bridge backed by `GovernedAssistantToolRouter` (Steps A–E) with strict workspace UUID enforcement, and aligns the 5-layer prompt definitions across runtime assembly and Tab 3 governance preview with exact SHA-256 parity.

## Requirements

- **REQ-04 (OKR-1) — `PREREQ-26.4` Tier 2 Pack RBAC & Allowlist Gate:** Reject non-`PLATFORM_ADMIN`/`SECOPS` imports or activations containing Tier 2 UI assets (`TIER_2_WEBVIEW`, `MCP_APP_UI`) with `HTTP 403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED` in `_packs_scope_guards.py` and `_workspace_packs_guards.py`, validating approved digests against `platform_settings` (`If-Match` optimistic locking + `SettingsChanged` outbox).
- **REQ-05 (OKR-1) — `PREREQ-26.5` Governed `plugin-tool-call` Endpoint:** Add `POST /api/v1/workspaces/<ws_id>/assistant/turns/<turn_id>/plugin-tool-call` that rehydrates `UserIdentity` from JWT/Redis, explicitly rejects empty/`"scope-global"` workspace IDs before `_assistant_tool_guards.py:135`, enforces `ScopeAccessGuard` and `READ_ONLY_OBSERVER`, verifies active `PUBLISHED` pack membership, hardcodes `execution_identity="passthrough"`, caps `delegated_permissions = user_perms ∩ plugin_declared_perms` (default Tier 2 ceiling: `read`), and runs `GovernedAssistantToolRouter.execute_tool_call()` (Steps A–E).
- **REQ-06 (OKR-1) — `PREREQ-26.6` 5-Layer Prompt Parity:** Align layer IDs and immutability flags between `assistant_prompt_builder.py` (`assemble_prompt`) and `assistant_prompt_preview.py` (`build_five_layers_preview_items`), injecting sanitized, length-capped (`<= 800` chars/plugin, `<= 2,400` chars total) `<plugin_formatting_capabilities>` below sealed Layer 1 and Ontology axioms with identical SHA-256 hashes in runtime and preview.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-3`, `INV-4`, `INV-5`.
- Never pass `contributes.promptCapabilities` via `system_instructions_override` (`ImmutableHarnessBoundaryError`).
- Step B (`AD-3`, `AD-15`) must remain non-bypassable: SI writes and human-anchor targets always halt with `CONTINUE_IN_PROCESS` + `HumanArbitrationRequested`.
- Regenerate OpenAPI client (`packages/api-client/`) if HTTP schema changes (`AD-1`, `AD-17`). Keep files `<= 400` lines.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-04 | Given a non-admin contributor attempting to import/activate a pack with Tier 2 UI assets, or an unapproved digest, when guarded routes run, then access is denied | `403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED`; allowlist mutations enforce `If-Match` (`412`/`428`) | Negative RBAC unit/integration tests |
| REQ-05 | Given a `plugin-tool-call` request with `"scope-global"`, undeclared tool, or observer role, when the endpoint runs, then it fails closed; valid read-only calls run Steps A–E | `400`/`403` on invalid scope/role; valid call emits `ASSISTANT_TOOL_INVOKED` with `origin="TIER2_WEBVIEW"` | Unit + `L2` API/PG18 integration + OpenAPI contract test |
| REQ-06 | Given identical workspace, user, pack, and plugin capabilities, when runtime assembly and Tab 3 preview execute, then layer IDs, immutability flags, and SHA-256 digests match | Exact parity + injection attempts like `[LAYER_1]` escaped by `sanitize_layer_marker_tags()` | `L1a` unit tests |

Verify: AD-17 impacted layers: `core`, `api`, `api-client` (OpenAPI 0-diff). Run `.venv/bin/python scripts/agent_check.py impact` and targeted `pytest` suites with `diff-cover >= 80%`.

## References

- adr — `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md`, Rules 4, 5, 6 & `PREREQ-26.4..6`
- guards — `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py`, `_evaluate_delegated_permissions` & line 135
- prompt — `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py` & `assistant_prompt_preview.py`

## Notes

- Depends on Story 1 (`after = [1]`) so `plugin-tool-call` reuses the `PiiScrubberPort` pipeline wired in Phase 0a.
- Planned new files (intentionally omitted from `context:` until created): `apps/api/src/orcia_api/routers/assistant_plugin_tools.py` (or helper under `routers/`), schema DTOs in `apps/api/src/orcia_api/schemas/`, and associated tests.
