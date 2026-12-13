# 2026-11-21 — In-Depth Audit of the "My Assistant" Harness & Debt Remediation Plan (Proposed Epic 26)

- **Date**: 2026-11-21
- **Story / Sprint Key**: `2026-11-21-audit-harnais-assistant-et-plan-remediation` (`Cross-Cutting Adjustment` — audit + plan, **zero application code changes**)
- **Branch**: `chore/assistant-harness-debt-remediation`
- **Capability(ies)**: `CAP-022` (assistant DAG), `CAP-069` (telemetry), `CAP-070` (4-level governance), `CAP-071` (3 speeds), `CAP-072` (citations / V5), `CAP-073` (folders), `CAP-074` (LLM bridge), `CAP-075` (background turns), `CAP-076` (Gemini), `CAP-160` (reflexive runtime), `CAP-190` (RAG / embedding) — classification: `hygiene` (debt + security + architecture). The `live` statuses of `CAP-022`, `CAP-070`, and `CAP-072` are **overstated** given the actual wiring observed (see §1.2.2).
- **Author / Context**: Tech Lead audit requested by the user ("is the assistant harness fit for a product like ORCIA? strengths? weaknesses?"), followed by in-depth analysis and remediation plan. Covered requirements: `FR-4` (constitutional refusal), `AD-1`, `AD-2`, `AD-3`, `AD-8`, `AD-10`, `AD-12`, `AD-15`, `AD-16`, `AD-17`, `AD-19`, `AD-21`, `AD-24`, `NFR` Speed 1 TTFT `< 1.2 s`.
- **Associated Commits**: none (audit report; remediation will be delivered by the `26-x` stories proposed in §2).

> [!IMPORTANT]
> **Method and limitations.**
> 1. Five independent, parallel static analyses: topology & Composition Root, agentic loop & gates, context engineering, runtime robustness & security, tests & governance.
> 2. Consolidation and deduplication.
> 3. **Critical `VALIDATE` review** (`bmad-architect-worker`) that re-verified in code the 14 P0 findings, `H-30`, and 5 P1 findings: **13 P0s confirmed, 1 partial (`H-13`, nuanced below)**, checked P1s confirmed. Line numbers cited without `~` were directly verified.
>
> The GitNexus index lags `HEAD` by 6 commits, and several `assistant_*` symbols have an empty `filePath` there; callers were verified via `cypher` + direct file reads. Each `26-x` story must re-run `npx gitnexus analyze` then `gitnexus_impact` before coding.

---

## Executive Summary

**Verdict: the harness is not fit as-is for ORCIA production usage. Its building blocks, however, almost all are.**

ORCIA promises **governed** AI: inviolable human anchors, IS writes strictly through Gates, deterministic citations, business ontology, sovereignty, FinOps traceability, multi-user isolation, and F5 survival. Yet the path actually taken by the UI (`/three-speed/stream`) is a **parallel, minimal, in-memory pipeline**:
- it bypasses `AssistantHarness`, RAG/Blackboard fan-out, citation verification, and human-anchor refusal;
- it implements a dummy tool loop;
- its access controls are incomplete;
- its critical state lives in RAM.

The mature components (`NonDeterministicReflexiveRuntime`, `PermissionBrokerService`, `SurgicalContextExplorer`, Lock V5, `SqlHybridRagRepository`, Tier 1/2 sandbox, governed MCP exposure) exist, but are **disconnected from the Assistant path**.

| Axis | Rating | Summary |
| :--- | :---: | :--- |
| Streaming & multi-provider | 🟢 | Real `aiter_lines()` SSE, `reasoning`/`content` separation, 3 provider families, decoupled task. |
| Deterministic governance (V5, `READ_SOURCE`) | 🟡 | Solid **in the core**, but absent from the UI path. |
| Architecture / topology | 🔴 | 3 paths, 2 prompt builders, double LLM execution, ~2,100 L of business logic in `routers/`. |
| Tool loop & gates | 🔴 | Dummy tools (non-stream) or broken tools (stream); `save_and_launch_workflow` bypasses `AD-3`. |
| Context engineering | 🔴 | Empty ontology `[:8]`, test-seeded RAG on the DAG, zero RAG on the UI path, Blackboard `lambda: ()`, unbounded history. |
| Security | 🔴 | `OBSERVER` check after `200`, missing `ScopeAccessGuard` (IDOR), `READ_SOURCE` rights supplied by client, Layer 1 overridable. |
| Robustness & scalability | 🔴 | RAM state (turns, cache, governance, locks), turn collisions, event-loop blocking, nothing multi-worker safe. |
| Observability & FinOps | 🟡 | Idempotent `audit_ledger`, but masked errors, FinOps loss on `/stop`, zero Outbox, zero per-tool audit. |
| Tests | 🟡 | 5 layers present; `testclient` short-circuits in production code; zero tool-loop evals. |

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement

#### 1.1.1 Current Behavior: 3 Competing Paths

```mermaid
flowchart TD
    UI["apps/web — useInboxPanelController / useAssistantStreamingTurn"]
    UI -->|"ACTIVE: always"| P1["POST /assistant/three-speed/stream"]
    UI -->|"ACTIVE: in deep or @agent mode, IN PARALLEL"| P3["POST /executions/reflexive"]
    P2["POST /assistant/chat and /chat/stream (0 UI callers)"]

    P1 --> R3["AssistantThreeSpeedRouterService — hardcoded steps and latencies, InMemoryPromptCacheStore"]
    R3 --> BR["assistant_llm_bridge (apps/api/routers) — build_assistant_system_instructions, ontology [:8], dummy tools"]
    BR --> PROV["assistant_llm_providers — real OpenAI / Anthropic / Gemini SSE"]
    BR --> BG["assistant_background_turns — module-level ACTIVE_WORKSPACE_TURNS dict"]
    BG --> LEDGER["audit_ledger PG18 (idempotent)"]

    P2 --> DAG["AssistantAgentService — 5-node DAG"]
    DAG --> H["AssistantHarness.assemble_prompt — 5 layers"]
    DAG --> RAG["build_seeded_rag_service (test seed) + empty lambda blackboard"]
    DAG --> SYNC["_run_llm_sync — blocking ThreadPoolExecutor .result()"]

    P3 --> RR["NonDeterministicReflexiveRuntime — PG18 + Redis + budgets + WritePreviewCard"]
    RR --> GLLM["GatewayReflexiveLlmAdapter — minimal prompt WITHOUT the 5 layers"]
```

- **Path 1 (Real UI)**: `stream_three_speed_turn_endpoint` (`assistant_workspace.py:249-311`) executes `stream_three_speed_turn_sse`, which produces steps and placeholder text, then **overwrites** the text via `stream_configured_llm_for_assistant_turn`. The 3-speed routing service therefore only produces synthetic step labels and latencies.
- **Path 2 (`AD-15` DAG)**: the only path executing `AssistantHarness.assemble_prompt` (`assistant_agent.py:310`, sole non-test caller), but **zero UI callers**.
- **Path 3 (Epic 16 reflexive runtime)**: technically the most mature. In `deep` or `@agent` mode, it is triggered **in parallel** with Path 1 (`useInboxPanelController.ts:239-264`: `startExecution` L245 + `sendTurn` L264): **2 independent LLM executions** for a single user turn, one producing the UI trace and the other the text.

#### 1.1.2 Expected Behavior (ORCIA Vision) vs Observed Behavior

| ORCIA Promise | Expected | Observed on UI Path |
| :--- | :--- | :--- |
| `AD-15` 5-layer harness | Immutable Layer 1, ontology, profile, federated context, intent | Parallel builder `build_assistant_system_instructions`, missing Layer 4 RAG, overridable Layer 1 (`system_instructions_override`). |
| `AD-3` Human anchors | Deterministic refusal to author a `human_authored_required` deliverable | 5-phrase heuristic in `classify_intent`, never called on `/three-speed/*`. |
| `AD-15` Lock V5 | No IS writes outside Gates | Applied only on `/artifacts/action` (0 UI callers); absent from any tool loop. |
| Deterministic citations `[S1]/[G1]/[O1]` | Server `EvidenceTable` + verification before `turn_completed` | `verify-turn` has **0 callers**; citations **fabricated client-side** (hardcoded `authorityTier="REFERENCE"`, `freshness="FRESH"`). |
| `AD-8` Hybrid RAG | `halfvec(1024)` + `tsvector` RRF | `SqlHybridRagRepository` absent from Assistant pipeline (only used on `POST /rag/search`); test seed on DAG; zero RAG on Path 1. |
| Tool-equipped agents (Speed 2/3) | Bounded, governed, audited loop | Fabricated tool result (non-stream), `tool_calls` dropped (stream) -> `stream_error`. |
| Multi-user, F5, scale-out | PG18/Redis state | Turns, cache, governance, citations, locks, feedback **in RAM**; Redis unused by the harness. |
| `RunAccessGuard` / `ScopeAccessGuard` / Observer | Guard **before** any mutation | Guard missing on most of `/assistant/*`; Observer check runs after `200` headers. |

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt

#### 1.2.1 GitNexus Impact Analysis (`repo: "ORCIA"`)

| Symbol | `impactedCount` (index) | Real Non-Test Callers | Refactoring Risk |
| :--- | :---: | :--- | :--- |
| `stream_configured_llm_for_assistant_turn` | missing (stale index) | `assistant_workspace.py:~L278` | **CRITICAL**: sole live LLM streamer for the UI. |
| `AssistantThreeSpeedRouterService.stream_three_speed_turn_sse` | 179 (ambiguous) | `assistant_workspace.py:~L254` | **HIGH**: carries the UI stream. |
| `NonDeterministicReflexiveRuntime` | 2 (`LOW` in index) | `process_dispatcher.py:~L53,134,223`, `executions_trace.py`, `reflexive_execution.py:~L90` | **Real HIGH**: shared between Processes and Assistant. |
| `AssistantFourLevelGovernanceService` | 179 (ambiguous) | `assistant_workspace_governance.py:~L42`, `assistant_three_speed_router.py:~L186`, `portal_and_assistant.py:~L146` | **MEDIUM** |
| `assistant_llm_bridge` (+ `system_instructions_override`) | — | `agents_and_skills.py:13,169,317` (non-assistant consumer) | **MEDIUM**: must migrate before any deletion. |
| `AssistantHarness.assemble_prompt` | 179 (ambiguous) | `assistant_agent.py:310` (sole) | **LOW** technically, **CRITICAL** for `AD-15` contract. |
| `AssistantAgentService.run_conversation_turn` | 249 (ambiguous) | `assistant.py:~L129-138`, `assistant_agent.py:~L439` | **LOW** (route has no UI caller). |
| `AssistantCitationAndV5GuardService.verify_and_sanitize_citations` | 179 (ambiguous) | `assistant_workspace_citations.py:~L86` | **LOW** (route has no UI caller). |

#### 1.2.2 Inventory of `/api/v1/assistant/*` and Related Endpoints

| Endpoint | UI Caller | Status |
| :--- | :--- | :--- |
| `POST /three-speed/stream` | `useAssistantStreamingTurn.ts:~L257` | **ACTIVE** (Path 1) |
| `GET /three-speed/active-turn`, `POST /three-speed/stop` | `useAssistantStreamingTurn.ts` | **ACTIVE** (RAM dict) |
| `POST /three-speed/feedback` | `inboxTurnSyncHelpers.ts:~L154` | **ACTIVE** (RAM dict, not PG18) |
| `POST /folders`, `/threads`, `/folders/{id}/share`, `GET /workspaces/{id}/overview` | `useServerAssistantFolders.ts` | **ACTIVE** (PG18) |
| `POST /executions/reflexive` (+ `trace-stream`, `synthesize-now`, `cancel`, `approve-write`) | `useReflexiveExecutionController.ts` | **ACTIVE** (Path 3, PG18 + Redis) |
| `POST /chat`, `POST /chat/stream`, `POST /workflows/save-and-launch` | none | **UI DEAD** (Path 2) |
| `POST /three-speed/turn`, `POST /three-speed/invalidate-cache` | none | **UI DEAD** |
| `GET /governance`, `PUT /governance/mode-a/{user,workspace}`, `POST /governance/mode-b/{save,reset}` | none (UI uses `localStorage`) | **UI DEAD** |
| `POST /citations/verify-turn`, `POST /artifacts/action` | none | **UI DEAD** |
| `POST /folders/{id}/launch-process`, `POST /threads/{id}/turns` | none (stubbed in `inbox/index.tsx`) | **UI DEAD** |
| `POST /mcp/spaces/{ws}/invoke` (`assistant.ask`) | external | **PARTIAL** (`governed_mcp_exposure.py:~L251` stubbed) |

**Summary: 13 out of 22 assistant endpoints have zero UI callers.** Several `live` capabilities in the registry are therefore verified only by API rather than actual usage.

#### 1.2.3 Detailed Findings (Deduplicated, Identifiers `H-xx`)

##### Axis A — Topology & Boundaries (`AD-1`, `AD-15`, `AD-19`)

| ID | Sev. | Finding | Evidence | Story |
| :--- | :---: | :--- | :--- | :---: |
| H-01 | **P0** | The UI path bypasses the real harness: neither `AssistantHarness`, nor RAG/Blackboard fan-out, nor citation verification, nor human-anchor refusal. | `assistant_workspace.py:249-311`, `assistant_llm_prompts.py:172-268`, `assistant_agent.py:310` | 26-7 |
| H-02 | **P0** | Parallel double LLM execution (Path 1 + Path 3) in `deep`/`@agent` mode: 2x cost, potentially inconsistent replies between trace and text. | `useInboxPanelController.ts:239-264` | 26-7 |
| H-25 | **P1** | ~2,100 L of LLM/prompt/SSRF/telemetry business logic inside `apps/api/routers/` (`assistant_llm_{bridge,prompts,providers,resolver,gemini_adapter}.py`, `assistant_background_turns.py`, `_assistant_usage_telemetry.py`, `_assistant_workspace_context.py`), cross-router import (`agents_and_skills.py:13`), `_internal` imports from `orcia_api` (`assistant_llm_resolver.py:87`, `dependencies/portal_and_assistant.py:20`), and `testing.cassette_llm` import inside core (`assistant_agent.py:40`). | see cited files | 26-2 |
| H-26 | **P1** | UI disconnected from governance, citations, threads, and process-launch endpoints (`localStorage` only, `assembledLayers={[]}`, `studioNodes={[]}`). | `InboxAuxiliaryPanels.tsx:~L85-147,204`, `inbox/index.tsx` | 26-9 |

##### Axis B — Tool Loop, Permissions & Gates (`AD-2`, `AD-3`, `AD-15` V5, `AD-12`)

| ID | Sev. | Finding | Evidence | Story |
| :--- | :---: | :--- | :--- | :---: |
| H-03 | **P0** | **Dummy tool loop.** In non-stream mode, a fake `user` message ("Workspace context verified") replaces execution, then the provider is called again with `tools=None`. If `content` and `tool_calls` coexist, `tool_calls` are ignored. In stream mode, `tool_calls` / `input_json_delta` / `functionCall` deltas are dropped, `emitted_tokens=False`, and the turn ends with a "no tokens" `stream_error`. | `assistant_llm_bridge.py:202-218`, `assistant_llm_providers.py:235-254`, `assistant_llm_gemini_adapter.py:142-155`, `assistant_background_turns.py:242-263` | 26-6a / 26-6b |
| H-04 | **P0** | No iteration, token budget, or wall-clock cap on the bridge (even though the reflexive runtime already bounds: `STANDARD` 4 turns / 8k, `APPROFONDI` 25 turns / 48k). | `assistant_llm_bridge.py:78,191-221`, `assistant_llm_providers.py:269-352`, `reflexive_schemas.py:36-39` | 26-6a |
| H-05 | **P0** | `save_and_launch_workflow` executes all steps (`commit_immediately=True`) without `require_human_anchor`. A `human_authored_required: true` step is therefore executed **without human signature** (`AD-3` violation). Execution runs through the in-memory `WorkflowEngineService` rather than DBOS + PG18 (`AD-2`): nothing is persisted (`workflow_runs`, `step_executions`, `blackboard_snapshots`, `domain_events_outbox`). | `assistant_agent.py:488-531`, `engine.py:87`, `human_anchors_and_arbitration.py:258-270`, `assistant.py:189-215` | 26-8 |
| H-27 | **P1** | Static tool catalog: 1 hardcoded tool + <= 10 RAM skills with fixed `{input_text}` schema. `enabled_in_workspace`, `input_parameters`, `mcp_tool_permissions`, and RBAC are ignored. The OpenAI 404 fallback omits `tools`, and native Ollama `tool_calls` are ignored. | `assistant_llm_prompts.py:~L320-356`, `assistant_llm_providers.py:~L163-167,203-209` | 26-6a / 26-6b |
| H-28 | **P1** | Purely lexical human-anchor refusal (5 FR/EN phrases). `HumanArbitrationRequested` is pushed only to RAM (`self._outbox_events`) outside the Blackboard route. | `assistant_agent.py:~L137-147`, `human_anchors_and_arbitration.py:~L417-425` | 26-6b |
| H-29 | **P1** | Critical guardrail for convergence (D1): `ConnectorReflexiveWriteGateAdapter` runs `connector.execute_write` after `WritePreviewCard`. Wired as-is onto My Assistant, it would **violate V5**. The Assistant profile must forbid this path. | `orcia_connectors/reflexive_write_gate.py:93-130` | 26-6b |
| H-22 | **P1** | Zero `domain_events_outbox` events emitted by the harness (fake in-memory `outbox_event_id`). Zero `audit_ledger` rows per tool call (only `ASSISTANT_TURN_COMPLETED` with `invoked_targets[0]`). | `assistant_three_speed_router.py:~L288`, `_assistant_usage_telemetry.py:~L93-152` | 26-4a / 26-6b |

##### Axis C — Context Engineering (`AD-8`, `AD-15`, ontology)

| ID | Sev. | Finding | Evidence | Story |
| :--- | :---: | :--- | :--- | :---: |
| H-12 | **P0** | **Disconnected ontology.** `list(ont_svc.concepts)[:8]` on an **empty** runtime bundle (`build_empty_ontology_service()`): no scope, no relevance, no axioms, no `ProfileSemanticTranslator`. `OntologyGovernanceService.resolve_snapshot` is never called by the harness. Governance Layer 2 is static text. | `assistant_llm_prompts.py:300-310`, `_core_providers.py:167-182`, `ontology/__init__.py:56-58`, `assistant_governance.py:513-516` | 26-5 |
| H-13 | **P0** | *(verified partial)* The assistant DAG is wired to a **test-seeded** RAG (`build_seeded_rag_service`) and an empty Blackboard snapshot provider. The UI path queries no RAG at all. `SqlHybridRagRepository.search_hybrid_rrf` (`halfvec` + `ts_rank_cd` RRF k=60) is operational but has **zero callers in the Assistant pipeline**: only `POST /rag/search` calls it. | `core_and_lifespan.py:384-391`, `ontology_and_rag.py:251`, `rag/_internal/sql_repository.py:49-174` | 26-5 |
| H-14 | **P0** | Citation verification: 0 callers (UI, SDK, bridge, DAG). Sources are guessed client-side via substring matching (`filterUsedRagSourcesForTurn`) and enriched with fabricated metadata: **phantom citation risk**, contradicting the product promise. | `assistant_workspace_citations.py:41-138`, `assistantAutocompleteHelpers.ts:20-54`, `inboxCitationHelpers.ts:41-54` | 26-7 / 26-9 |
| H-18 | **P1** | **Unbounded history**: all of `localStorage` is sent on every turn, with no window or budget. `thread_id` is never sent. The API fallback re-splits `thread_summary` on `" \| "` with `role="user"`. `max_tokens_budget` from `workspace_llm_tier_mappings` is ignored. | `assistantBackgroundStreamStore.ts:~L185-197`, `assistantTurnPayloadHelper.ts:~L50-73`, `_assistant_workspace_context.py:~L37-53`, `assistant_llm_prompts.py:~L359-379` | 26-5 / 26-9 |
| H-19 | **P1** | Prompt cache `InMemoryPromptCacheStore` (300 s TTL) instead of Redis. Invalidation via forged `outbox_event_id`, not triggered by `GLOSSARY_PROMOTED` / `SETTINGS_CHANGED`. | `portal_and_assistant.py:~L157-168`, `assistant_three_speed_router.py:~L76-102,187,270-291` | 26-4a |
| H-31 | **P2** | French leaks in the prompt when `locale="en"` (`Ton attendu`, `Registre`, `Profil adaptatif`, `CONSTITUTIONAL_LAYER_1_TEXT`, `PROFILE_ADAPTATION_MAP`, `step_label`, `[Pièces jointes…]`). | `assistant_llm_prompts.py:~L160-164,244-245,264-265`, `assistant_harness.py:~L45-141` | 26-2 |

##### Axis D — Runtime Robustness & Scalability

| ID | Sev. | Finding | Evidence | Story |
| :--- | :---: | :--- | :--- | :---: |
| H-09 | **P0** | **Critical state in RAM**, lost on restart and incompatible with multiple workers: 4-level governance (`_user_prefs`, `_workspace_settings`, `_team_*`, `_studio_graphs`, `_overrides`), citations (`_phantom_audit_log`, `_saved_drafts`), `_folder_meta` (attachments, `evidence_tags`: folders are only partially in PG18), `_active_proposals`, `_turn_locks`, `PROMPT_TELEMETRY_LOG`, prompt cache. Redis (`app.state.redis_client`) is **unused** by the harness, even though table `workspace_customization_overrides` has existed since migration `0003`. | `assistant_governance.py:263-270`, `assistant_citations_and_v5_guard.py:179-181`, `assistant_folders_and_sharing.py:55-59`, `_sql_assistant_folders_queries.py:24-45`, `assistant_agent.py:127`, `assistant_background_turns.py:48-49` | 26-4a / 26-4b |
| H-10 | **P0** | `ACTIVE_WORKSPACE_TURNS` is keyed by `workspace_id` alone. A second tab or user overwrites the state without cancelling the prior task: lost handle, `Task` GC risk, phantom LLM spend. Event buffers are never purged (memory leak). | `assistant_background_turns.py:43-49,167,325` | 26-3 |
| H-11 | **P0** | Event-loop blocking on the DAG path (`ThreadPoolExecutor(max_workers=1).result()` inside an `async` route), synchronous SSE generators, and embedding silently skipped when the loop is running (`if loop.is_running(): pass` -> `NoActiveEmbeddingModelError`). | `step_executors.py:33-48`, `assistant_agent.py:412`, `assistant.py:129,160,174`, `assistant_three_speed_router.py:511`, `context_adapters.py:59-61`, `hybrid_rag_service.py:141-158` | 26-3 |
| H-21 | **P1** | `/stop`: `task.cancel()` without awaiting or terminal event. `_finalize()` is skipped, causing **FinOps loss** of already-streamed tokens. No SSE reattachment route by `turn_id` (JSON polling only). | `assistant_background_turns.py:~L67-78,314-316`, `assistant_workspace.py:~L187` | 26-3 |
| H-32 | **P2** | DDL (`ensure_ai_model_mappings_schema_on_postgres18`: `CREATE/ALTER/INDEX`) executed on **every turn**. Ephemeral `httpx.AsyncClient()` without `aclose()` (including in the guard introduced by `25-5`). | `assistant_llm_resolver.py:93`, `dependencies/_rag_availability_guards.py:76,85` | 26-4a |
| H-33 | **P2** | Neither retry nor backoff on `429/502/503` before the first byte, no inter-chunk inactivity timeout (only `Timeout(300, connect=10)`). | `assistant_llm_bridge.py:~L77`, `core_and_lifespan.py:~L407` | 26-3 |
| H-35 | **P2** | `app.state.platform_setup_snapshot`: infinite cache with no TTL or invalidation after AI Model Hub edits. | `assistant_llm_resolver.py:~L72,112` | 26-4a |

##### Axis E — Security (`AD-6`, `AD-10`, `AD-21`, RBAC)

| ID | Sev. | Finding | Evidence | Story |
| :--- | :---: | :--- | :--- | :---: |
| H-06 | **P0** | The `READ_ONLY_OBSERVER` check on `/three-speed/stream` executes **inside the generator**, after `200` headers are sent: ASGI crash mid-stream instead of `403`. Header `X-Orcia-Access-Mode` is not checked on `/three-speed/*`, `/chat*`, `/governance*`, `/citations/*`, `/artifacts/action`, `/threads*`, `/folders/{id}/share`, `/folders/{id}/launch-process`. | `assistant_workspace.py:241-311`, `assistant_three_speed_router.py:308-309`, `_auth_token_issuer.py:30-41`, `assistant_workspace_folders.py:87-98` | 26-1 |
| H-07 | **P0** | **IDOR**: zero `resolve_workspace_access` / `ScopeAccessGuard` on `assistant_workspace.py`, `assistant_workspace_governance.py`, `assistant_workspace_citations.py`, or 4 of 6 folder routes. `_enforce_workspace_guard` skips the check if `workspace_id` is a slug or unknown, whereas `evaluator.py:93-98` knows how to resolve slugs. Any `ARCHITECT\|TECH_LEAD\|EXECUTIVE\|SECOPS` can edit governance for any workspace. A hardcoded `scope_id` UUID is used in LLM model resolution (also breaks multi-workspace). | `assistant_workspace_folders.py:93,124,151,189,213`, `assistant_workspace_governance.py:104-225`, `assistant_workspace_citations.py:41-165`, `assistant_governance.py:771-775`, `assistant_llm_resolver.py:97` | 26-1 |
| H-08 | **P0** | No `CONFIDENTIAL_RESTRICTED` masking or server-side `READ_SOURCE` filtering before sending to the LLM. `reader_allowed_source_uris` is **supplied by the client** on `verify-turn`. | `assistant_workspace_citations.py:80-85`, `schemas/assistant_citations_and_folders.py:102`, `assistant_llm_prompts.py:271-317`, `assistant_agent.py:223-241` | 26-1 |
| H-15 | **P1** | Bypass of constitutional Layer 1 via `system_instructions_override`. Arbitrary `role: "tool"` accepted from client history. Workspace / personal instructions / pinned notes unsanitized against `[LAYER_*]` / `[CONSTITUTIONAL_*]` tags. **Note**: `agents_and_skills.py:169,317` legitimately uses `system_instructions_override`, to be migrated without regression. | `assistant_llm_prompts.py:146-168,189-190,371` | 26-1 |
| H-16 | **P1** | Partial SSRF: no DNS validation (rebinding toward `169.254.169.254`) and no re-validation of `rec.endpoint_uri` read from PG18 by the resolver. *Nuance*: blanket-blocking loopback / RFC 1918 would break legitimate on-prem LLMs (Ollama, vLLM). Needs a **configurable policy** (D3) rather than a global block. | `assistant_llm_providers.py:73-93`, `assistant_llm_resolver.py:102-109` | 26-1 |
| H-17 | **P1** | Secret leaks: plaintext `apiKey` in `platform_setup_snapshot`, unbounded `_REGISTERED_SECRET_VALUES`, `str(exc)` not passed through scrubber. **Priority check needed**: `GET /bootstrap/platform-setup-state` (`bootstrap_accostage.py:502`) is unauthenticated; verify it returns no secrets (otherwise reclassify P0). | `assistant_llm_resolver.py:29-30`, `bootstrap_accostage.py:483,502,552,575`, `ecs_formatter.py:61,110-133`, `assistant_background_turns.py:320` | 26-1 |
| H-23 | **P1** | No rate or concurrency limit per user or workspace on `/assistant/*` (cost and DoS risk). | — | 26-3 |

##### Axis F — Errors, Observability & Tests

| ID | Sev. | Finding | Evidence | Story |
| :--- | :---: | :--- | :--- | :---: |
| H-20 | **P1** | Swallowed or masked errors: `except Exception: pass` on `resolve_mapping`, provider HTTP error turned into "no tokens", `status="ERROR"` without a `stream_error` event. No RFC 9457 envelope or `trace_id` in SSE errors. | `assistant_agent.py:~L389-390`, `step_executors.py:~L96-97`, `assistant_llm_providers.py:~L349-352`, `assistant_background_turns.py:~L254-262,317-320` | 26-3 |
| H-24 | **P1** | Test branches in production code: `client_host == "testclient"` short-circuits the LLM call, hides the "no tokens" error, and injects synthetic `thinking_delta` events. `"pytest" in sys.modules` is checked in `core_and_lifespan.py`. | `assistant_llm_bridge.py:~L142-144,268-275`, `assistant_background_turns.py:~L253-263`, `assistant_workspace.py:~L264-274`, `core_and_lifespan.py:~L115,131` | 26-2 |
| H-30 | **P1/P2** | Hardcoded values. P1: `assert det_ms < 80.0` in prod (raises `AssertionError`, or disappears under `-O`). P2: synthetic latencies (`14.5`, `380`, `520`, `640`, `820`, `1460` ms, `min(…, 4.2)`), inconsistent default hats (`PLATFORM_ADMIN`, an RBAC role, vs `PM` vs `ARCHITECT`), `pack_key="orcia-pack-sdlc"`, frozen pilot URI. | `assistant_three_speed_router.py:325` (assert) + `41,57,200,207,324-487`, `assistant_workspace.py:98,251`, `assistant_agent.py:175`, `assistant_citations_and_v5_guard.py:254` | 26-1 (assert) / 26-2 |
| H-34 | **P2** | 13 files beyond the 300–400 L threshold: `assistant_governance.py` (775), `assistant_three_speed_router.py` (576), `assistant_agent.py` (531), `assistant_citations_and_v5_guard.py` (421), `schemas/assistant.py` (388), `assistant_llm_prompts.py` (379), `assistant_folders_and_sharing.py` (376), `assistant_llm_providers.py` (352), `useAssistantStreamingTurn.ts` (349), `assistant_llm_bridge.py` (348), `assistant_background_turns.py` (347), `reflexive_runtime.py` (343), `assistant_workspace.py` (334). | `wc -l` | 26-2 (+ each story) |
| H-36 | **P2** | Test gaps: `dependency_overrides` in `test_story_3_3_*` (`~L274-275`), hardcoded-list `require_rag_available` audit (impacted by `25-5`), limited evals (7 citations + 7 assistant/ontology), **zero evals** for tool loop, tool-output injection, IDOR, or multi-worker behavior. | `tests/unit/…`, `tests/evals/…` | 26-10 |
| H-37 | **P3** | Partially closed planning items: `BUG-E2E-01b` keeps attachments / `_folder_meta` tags in RAM and a `test.fixme` in `e2e/02`; `AUTH-01` keeps PG18 notifications and non-test persona purging to close (only `orcia_env` was made dynamic, `dependencies/portal_and_assistant.py:56-75`). | `sprint-status.yaml:1115-1149` | 26-4b / 26-10 |
| H-38 | **P3** | GitNexus index lags by 6 commits; `assistant_*` symbols missing `filePath`. | GitNexus | 26-0 |

#### 1.2.4 Strengths to Preserve (Non-Negotiable During Remediation)

1. **Real multi-provider streaming** (`assistant_llm_providers.py`, `assistant_llm_gemini_adapter.py`): `aiter_lines()`, shared `httpx.AsyncClient`, strict `reasoning`/`content` separation (`GEMINI.md` rule 2). Must be **moved** into core, not rewritten.
2. **Background task decoupled from SSE** (turn survives network disconnect): the concept is sound. Must be moved onto Redis and bounded.
3. **Idempotent `audit_ledger`** by `turn_id` (`uuid5` + `ON CONFLICT (source_event_id) DO NOTHING`).
4. **`NonDeterministicReflexiveRuntime`**: the only end-to-end asynchronous, persistent (PG18 `reflexive_execution_sessions`), Redis-streamed engine with budgets, LLM-free `cancel`, `synthesize_now`, F5-resilient `WritePreviewCard`, and a real Composition Root integration test (`test_story_16_2_*`).
5. **Mature governance building blocks**: `PermissionBrokerService` (PG18, anti-Confused-Deputy), Lock V5, `SurgicalContextExplorer` (4 `#Lstart-end` primitives, masking), Tier 1/2 sandbox, governed MCP (7 locks + `QuotaGuard`), `ConnectorInvoker` (`idempotency_key`), `SqlHybridRagRepository` (operational on `/rag/search`).
6. **Automatic guardrails with zero assistant exceptions**: `import-linter` (5 contracts), `TID251`, anti-pattern audit, orphan SQL adapter audit.
7. **5-layer `AD-17` coverage** already present (unit, real PG18, `$0` evals, security, Playwright `02`, `12`, `16`, `21`).
8. **`25-5` gains** to strictly preserve: `get_optional_embedding_port`, `ensure_active_chat_model_if_live` (`usage='chat'`), `inbox/index.tsx` split (261 L), never reintroduce `require_rag_available`.

#### 1.2.5 Fitness for ORCIA: Reasoned Answer

- **The conceptual model is fit.** Layered constitutional prompt, hats, L1–L4 ontology, 3 speeds, authority-tiered citations, V5, and human anchors: this is precisely ORCIA's differentiator over a generic chat.
- **The served path implementation is not.** The system verified by tests (DAG, citations, governance) is not the one executed by the user (`three-speed` + bridge). That is the major risk: an **illusion of compliance**. Several capabilities are `live` in the registry, yet their guarantees do not apply to the real path.
- **The most promising path already exists** (reflexive runtime). Remediation is therefore primarily a **convergence and wiring** effort, not a reinvention.

#### 1.2.6 Refactoring & Technical Debt Opportunities

- **Single prompt builder**: merge `AssistantHarness.assemble_prompt`, `build_assistant_system_instructions`, and `assemble_five_layers_preview` into a single core `AssistantPromptBuilder`, localized `fr`/`en`, fed from PG18.
- **Single turn engine**: generalize `NonDeterministicReflexiveRuntime` by **execution profile** (`ASSISTANT` vs `PROCESS`) instead of duplicating a tool loop in the bridge, with an out-of-runtime **Speed 1 fast-path**.
- **Single hat resolution** (`active_hat`): source = user profile (`human_profile_archetype`), never an RBAC role.
- **Single multi-provider streamer** with unified tool deltas (OpenAI `delta.tool_calls`, Anthropic `tool_use`/`input_json_delta`, Gemini `functionCall`, Ollama `message.tool_calls`).
- **Tickets**: the scope far exceeds 20% of a story. **Epic 26 is registered (2026-11-21)** in [`epics.md`](../../planning-artifacts/epics.md) (13 stories with acceptance criteria) and in [`sprint-status.yaml`](../sprint-status.yaml) (`epic-26: backlog`, stories `ready-for-dev`, **not started**). Its master plan is [`sprint-change-proposal-2026-11-21-epic-26-harnais-assistant-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-21-epic-26-harnais-assistant-remediation-plan.md) (8 batches).

---

## 2. Implementation Plan (Remediation)

### 2.0 Target Architecture, Decisions to Arbitrate & Splitting

#### 2.0.1 Target Architecture: A Single, Governed Turn Engine

```mermaid
flowchart TD
    UI["apps/web — 1 single trigger per turn"] -->|"POST /assistant/turns (202 + turn_id)"| API["orcia_api — thin handlers: ScopeAccessGuard + Observer + RateLimit BEFORE stream"]
    UI -->|"GET /assistant/turns/{id}/stream?after=cursor"| SSE["SSE from Redis Streams (reattachable, F5)"]
    API --> ENG["AssistantTurnEngine (orcia_core)"]
    ENG --> N1["N1 deterministic IntentGuard — AD-3 anchors, V5, effective speed, supports_tools"]
    N1 --> N2["N2 Planner + Ontology — resolve_snapshot, relevance, ProfileSemanticTranslator, axioms"]
    N2 --> N3{"Speed"}
    N3 -->|"Speed 1: single-shot fast-path"| PF["Bounded RAG pre-fetch (SqlHybridRagRepository) — persistence AFTER 1st byte"]
    N3 -->|"Speed 2 / 3: ASSISTANT profile of reflexive runtime"| LOOP["Bounded tool loop (runtime budgets)"]
    LOOP --> TR["GovernedAssistantToolRouter: PermissionBroker → V5/anchor → executor → timeout → scrub → audit_ledger"]
    PF --> N4["N4 server EvidenceTable — READ_SOURCE, CONFIDENTIAL, freshness, authority"]
    TR --> N4
    N4 --> N5["N5 streaming synthesis — single AssistantPromptBuilder (5 layers, immutable Layer 1)"]
    N5 --> CG["CitationGuard.verify_and_sanitize BEFORE turn_completed + citation_map SSE"]
    CG --> PERS["PG18: session, thread messages, audit_ledger, Outbox / Redis: stream, cache, locks"]
```

Guiding principles:
1. **Strangler fig**: `/three-speed/stream` becomes a facade that **relays the Redis stream** of the new engine (`26-7`) before the UI cutover (`26-9`), so Playwright specs `02`, `12`, `16`, and `21` do not break. Dead routes (`/chat`, `/chat/stream`, `/three-speed/turn`, `/invalidate-cache`) are deprecated and removed once the SDK is regenerated.
2. **Speed 1 = tool-less single-shot fast-path**, outside the reflexive runtime, to meet TTFT `< 1.2 s`. Bounded RAG pre-fetch (`< 50 ms` hybrid, degraded to `[STALE_WARNING]`), direct stream, session persistence **after** the first byte. Creating `reflexive_execution_sessions` before the first token would penalize TTFT.
3. **Zero IS writes from the Assistant**: any mutating tool is rejected by V5 or converted into `approval_required` -> `CONTINUE_IN_PROCESS` (DBOS `WorkflowRun` + Human Gate). `ConnectorReflexiveWriteGateAdapter` is forbidden in the `ASSISTANT` profile.
4. **Zero RAM state**: PG18 for durable data (session, messages, governance, drafts, feedback, audit), Redis for shared ephemeral state (event streams, prompt cache, turn locks, rate limits).
5. **`AD-19`**: `httpx` remains confined to adapters (`adapters/`), zero SDK imports in `domain/` / `ports/`.

#### 2.0.2 Decisions to Arbitrate Before Implementation (ADR — `bmad-architect-worker`)

| # | Decision | Recommendation | Spine Impact |
| :---: | :--- | :--- | :--- |
| D1 | Single engine: literal 5-node DAG (`AD-15`) **or** profiled reflexive runtime where the 5 nodes become phases | **Profiled reflexive runtime for Speed 2/3** + **single-shot fast-path for Speed 1**. The amendment must also formalize how Mode B Studio (`@xyflow/react`, 5 nodes / sublayers) configures the `ASSISTANT` profile phases. | **Amendment `AD-15`** (+ `lint_spine` at 0) |
| D2 | Turn protocol and hosting: `asyncio.Task` in the API (lost on pod restart) **or** Dramatiq actor (`apps/worker`) relaying via Redis Streams | **202 + reattachable SSE** (Redis Streams, cursor); bounded task + graceful shutdown for Speed 1; **idempotent Dramatiq actor (`turn_id`) for Speed 2/3** | OpenAPI v2 contract + SDK; `AD-2` consistency |
| D3 | SSRF policy for on-prem LLMs | Administered allowlist (hosts / CIDR); permanent block on metadata / link-local; `.local` / `.internal` allowed (`GEMINI.md` rule 4); **connection-time DNS validation** (`getaddrinfo` *pinning*); authentication on `GET /bootstrap/platform-setup-state` | Amendment `AD-21` / `AD-24` |
| D4 | Thread message persistence | New `assistant_thread_messages` table (vs JSONB in `assistant_threads`) | `architecture.md` ERD |
| D5 | Models without native function calling (some local models) | `supports_tools` capability flag discovered by AI Hub (`AD-24`, 0 tokens); explicit **UI fallback** (Speed 2/3 disabled with localized message) | `AD-24` |
| D6 | Fate of `save_and_launch_workflow` (0 UI callers, in-memory engine) | Fixing `execute_step` is insufficient: **wire `CONTINUE_IN_PROCESS` to real DBOS + PG18 execution (`AD-2`)** with `WAITING_FOR_HUMAN_ANCHOR` (`AD-3`), **or deprecate** `/assistant/workflows/save-and-launch` | `AD-2`, `AD-3` |

#### 2.0.3 Proposed Epic 26: "Unified, Governed & Persistent Assistant Harness"

Numbering follows execution order. The three densest stories were split following the `VALIDATE` review.

| Story (proposed key) | Purpose | Covered Findings | Size | Depends On |
| :--- | :--- | :--- | :---: | :--- |
| `26-0-adr-moteur-de-tour-unique-et-contrat-sse-v2` | ADR D1–D6; `AD-15` / `AD-21` / `AD-24` amendments; SSE v2 contract (`thinking_delta`, `tool_call`, `tool_result`, `approval_required`, `token_delta`, `citation_map`, `turn_completed`, `turn_stopped`, `stream_error` RFC 9457); `npx gitnexus analyze` | H-38, prerequisite | S | `25-5` closed |
| `26-1-durcissement-securite-immediat-assistant` | Guards **before** `StreamingResponse`; `ScopeAccessGuard` + Observer on **all** `/assistant/*` mutations (slug + UUID resolution via `evaluator`); real `scope_id`; server-side `READ_SOURCE` + `CONFIDENTIAL_RESTRICTED` masking (removal of client `reader_allowed_source_uris`); non-overridable Layer 1 (without breaking `agents_and_skills`); history restricted to `user\|assistant` + tag sanitization; DNS SSRF + resolver re-validation (D3); authentication on `GET /bootstrap/platform-setup-state`; `apiKey` excluded from snapshot; scrubber on `str(exc)`; removal of prod `assert` | H-06, H-07, H-08, H-15, H-16, H-17, H-30 (assert) | M | `26-0` (D3) |
| `26-2-extraction-noyau-llm-et-prompt-builder-unique` | **Step 0 of convergence**: move providers, bridge, prompts, and telemetry from `routers/` into `orcia_core` (`LlmStreamingPort` ports + `httpx` adapters modeled on `embedding_httpx.py`); migrate `agents_and_skills.py` consumer; single `fr`/`en` localized `AssistantPromptBuilder`; hat from profile; remove `testclient` / `pytest in sys.modules` branches via Composition Root `LLMPort` injection; zero `_internal` in `orcia_api`; split all files `> 300 L` | H-24, H-25, H-30 (P2), H-31, H-34 | L | `26-1` |
| `26-3-fiabilite-des-tours-redis-et-event-loop` | Redis turn registry keyed by `(workspace, user, turn_id)` + task `set` + `add_done_callback` + TTL; `/stop` with terminal event and partial FinOps in `finally`; cursor-reattachable SSE; turn hosting per D2; RFC 9457 `stream_error` + `trace_id` everywhere; bounded retry before first byte + idle timeout; sliding-window rate limit + per-user turn semaphore; native `async` `LLMPort` / RAG (eliminating `ThreadPoolExecutor.result()` and `loop.is_running(): pass`) | H-10, H-11, H-20, H-21, H-23, H-33 | M | `26-2` |
| `26-4a-redis-cache-verrous-outbox-assistant` | `RedisPromptCacheStore` + invalidation consumed from `domain_events_outbox` (`GLOSSARY_PROMOTED`, `SETTINGS_CHANGED`); `RedisThreadTurnLock` (`SET NX EX`); harness Outbox emission; TTL + invalidation on `platform_setup_snapshot`; remove per-request DDL (`assistant_llm_resolver.py:93`, `_rag_availability_guards.py:85`) in favor of Alembic; shared HTTP client | H-09 (partial), H-19, H-22 (Outbox), H-32, H-35 | M | `26-2` (parallelizable with `26-3`) |
| `26-4b-persistance-pg18-gouvernance-citations-feedback` | Alembic + SQL repos: Mode A governance on `workspace_customization_overrides` (migration `0003`), Mode B `assistant_studio_graphs`; `assistant_citation_drafts`; `assistant_turn_feedback`; `assistant_folders` attachments/tags (closes `BUG-E2E-01b`) | H-09 (remainder), H-37 (partial) | M | `26-2` |
| `26-5-contexte-reel-ontologie-rag-blackboard-budget` | Ontology hydrated from PG18 + `resolve_snapshot(workspace_scope_id)` + lexical/vector relevance + `ProfileSemanticTranslator` + axioms; async `SqlHybridRagRepository` wired into Assistant pipeline (optional embedding per `25-5`); SQL provider for active Blackboard snapshots; server `EvidenceTable` (N4); token-budget trimmer (`max_tokens_budget`, model window, PG18 summary); remove test-seeded RAG from prod | H-12, H-13, H-18 (server) | L | `26-4a`, `26-4b` |
| `26-6a-llm-streaming-port-tool-calls-multi-dialectes` | `tool_calls` deltas across 4 dialects (OpenAI, Anthropic, Gemini, native Ollama) in `LlmStreamingPort`; stop on `finish_reason=tool_calls` / `stop_reason=tool_use`; `supports_tools` flag (D5); iteration / token / wall-clock budgets; `DeterministicCassetteLLM` cassettes extended to `tool_calls` | H-03 (transport), H-04, H-27 (dialects) | M | `26-5` |
| `26-6b-governed-assistant-tool-router` | `AssistantToolExecutorPort` + `GovernedAssistantToolRouter`; dynamic catalog (PG18 `enabled_in_workspace` skills + RBAC + MCP exposure + 4 surgical primitives + `kb.search` + ontology lookup); chain PermissionBroker -> V5/anchor (per-tool deterministic guard) -> executor (sandbox for skills) -> `asyncio.wait_for` -> `scrub_connector_secrets` -> `audit_ledger` `ASSISTANT_TOOL_INVOKED/DENIED` + Outbox; `idem:{turn}:{iter}:{tool_call_id}` idempotency; tool output isolation (anti-injection); `HumanArbitrationRequested` via Outbox; `ASSISTANT` profile without `ConnectorReflexiveWriteGateAdapter` | H-03 (execution), H-22 (tools), H-27 (catalog), H-28, H-29 | M | `26-6a` |
| `26-7-convergence-moteur-unique-et-citations-serveur` | `AssistantTurnEngine` (Speed 1 fast-path, Speed 2/3 reflexive); `CitationGuard` before `turn_completed` + `citation_map` SSE; single LLM trigger per turn; `/three-speed/stream` facade relaying Redis Streams; wire `assistant.ask` (MCP `POST /mcp/spaces/{ws}/invoke`) to single engine or deprecate; deprecate `/chat*`, `/three-speed/turn`, `/invalidate-cache` | H-01, H-02, H-14 (server) | L | `26-6b` |
| `26-8-continue-in-process-dbos-et-ancres-humaines` | D6: wire `CONTINUE_IN_PROCESS` / `approval_required` to DBOS + PG18 execution (`AD-2`), `human_authored_required` steps in `WAITING_FOR_HUMAN_ANCHOR` (`AD-3`), halt at first `WAITING_*`, persistence (`workflow_runs`, `step_executions`, Outbox); or deprecate `/assistant/workflows/save-and-launch` | H-05 | M | `26-7` |
| `26-9-cablage-ui-sdk-gouvernance-citations-fils` | Governance panel on API (end `localStorage`); citations from `citation_map` (end client fabrication); history and `thread_id` from PG18; `threads/{id}/turns`, `launch-process`; `tool_call` / `tool_result` trace and `approval_required` cards; `supports_tools=false` fallback; F5 survival and zero dead buttons; regenerated SDK (`0-diff`) | H-14 (UI), H-18 (UI), H-26 | M | `26-7` (and `26-8` for approval cards) |
| `26-10-evals-red-team-et-cloture-epic-26` | Golden evals: tool loop, anchors, V5, tool-output injection, phantom citations; security: IDOR, Observer before `200`, DNS SSRF; multi-worker test (2 instances + Redis); new AST audits (no module-level mutable dict in harness, declared guard on every `/assistant` route, no `testclient` in `src/`); close `AUTH-01` / `BUG-E2E-01b`; `capabilities.yaml` (actual statuses); `pnpm site:sync` | H-36, H-37 | M | `26-9` |

```mermaid
flowchart LR
    S255["25-5 (in-progress)"] --> S0["26-0 ADR"]
    S0 --> S1["26-1 Security"]
    S1 --> S2["26-2 Core extraction"]
    S2 --> S3["26-3 Turn reliability"]
    S2 --> S4a["26-4a Redis / Outbox"]
    S2 --> S4b["26-4b PG18 persistence"]
    S3 --> S5["26-5 Real context"]
    S4a --> S5
    S4b --> S5
    S5 --> S6a["26-6a Multi-dialect tool calls"]
    S6a --> S6b["26-6b Governed tool router"]
    S6b --> S7["26-7 Convergence + citations"]
    S7 --> S8["26-8 CONTINUE_IN_PROCESS DBOS"]
    S7 --> S9["26-9 UI & SDK"]
    S8 --> S9
    S9 --> S10["26-10 Evals & closure"]
```

> [!NOTE]
> **`25-5` is closed** (`9517eb2`, `epic-25: done`). Its gains (§1.2.4, point 8) are non-regression invariants for all of Epic 26. Line numbers in this audit were captured on the `25-5` working state; `Story 26.0` revalidates them after `npx gitnexus analyze`.
>
> **Final story keys**: see `sprint-status.yaml` and `epics.md` (for example `26-0-adr-moteur-de-tour-unique-contrat-sse-v2-et-politique-ssrf`). The keys in this table are indicative.

**Quick wins (under one day each, to place at the head of `26-1`)**:
1. Inspect the payload of `GET /bootstrap/platform-setup-state` (unauthenticated).
2. Remove the production `assert`.
3. Move guards before `StreamingResponse`.
4. Use the real `scope_id`.
5. Remove `system_instructions_override` on Assistant Layer 1.
6. Filter history roles.
7. Key turns by `(workspace, user, turn_id)` + task `set`.
8. Remove per-request DDL execution.
9. Reuse `app.state.http_client`.

### 2.1 Database Schema & Alembic Migrations (`infra/migrations/versions/…`)

All migrations are incremental, in raw SQL (`op.execute(sa.text(...))`), using `UUIDv7`, with tested `upgrade()` / `downgrade()`, following the *Expand -> Backfill -> Contract* pattern:
- `26-4a`: Alembic migration for the DDL currently executed on the fly by `ensure_ai_model_mappings_schema_on_postgres18` (and by the RAG availability guard).
- `26-4b`: reuse `workspace_customization_overrides` (migration `0003`) for Workspace / Team / User levels of Mode A governance. New tables `assistant_studio_graphs` (Mode B, versioned), `assistant_citation_drafts` (drafts + phantom audit), and `assistant_turn_feedback`. Columns `working_attachments_uris JSONB` and `evidence_tags TEXT[]` on `assistant_folders`.
- `26-5` (per D4): `assistant_thread_messages` (`id`, `thread_id` FK, `turn_id`, `role CHECK IN ('user','assistant')`, `content`, `citation_map JSONB`, `token_count`, `created_at`), index `(thread_id, created_at)`.
- `26-6b` / `26-7`: extend `reflexive_execution_sessions` with `execution_profile` (`ASSISTANT | PROCESS`, default `PROCESS` for backward compatibility), `speed_mode`, and `thread_id`.
- No append-only trigger (`audit_ledger`, `blackboard_snapshots`) is modified.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)

- **Ports** (zero SDK imports): `LlmStreamingPort` (messages, `ToolDefinition`, `ContentDelta | ReasoningDelta | ToolCallDelta | Usage | Finish` deltas), `AssistantToolExecutorPort`, `AssembledPromptCachePort` (existing, Redis implementation), `TurnEventStreamPort` (Redis Streams), `TurnRegistryPort`, `AssistantGovernanceRepositoryPort`, `CitationDraftRepositoryPort`.
- **Orchestration**:
  - `AssistantTurnEngine`: Speed 1 fast-path + composition of `NonDeterministicReflexiveRuntime` with the `ASSISTANT` profile for Speed 2/3 (zero forks). Non-regression of `process_dispatcher` is guarded by `test_non_deterministic_reflexive_runtime.py` and `test_story_16_2_*`.
  - Single `AssistantPromptBuilder`: immutable, localized Layer 1; Layers 2 to 5 from PG18; delimited and sanitized user blocks.
- **Tools**: `GovernedAssistantToolRouter` in `orcia_core/agents/`, reusing `PermissionBrokerService`, `AssistantCitationAndV5GuardService`, `SurgicalContextExplorer`, `SqlHybridRagRepository`, `OntologyGovernanceService`, `AgentsAndSkillsManagementService` + Tier 1/2 sandbox, and `ConnectorInvoker` (read-only).
- **Domains**: errors in `orchestration/errors.py` (`ToolExecutionDeniedError`, `TurnBudgetExceededError`, `TurnAlreadyActiveError`), inheriting from `OrciaDomainError`. Zero new circular dependencies (`lint-imports` 5/5).
- **Worker** (per D2): idempotent Dramatiq actor (`turn_id` = idempotency key) for Speed 2/3 turns, with the API solely relaying the Redis stream.

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)

- **Thin handlers**: `orcia_api/routers/assistant_turns.py` (`POST /assistant/turns`, `GET /assistant/turns/{id}/stream`, `POST /assistant/turns/{id}/{stop,approve,synthesize-now}`). Dependencies `Depends(enforce_assistant_scope(require_write=True))`, `Depends(reject_read_only_observer)`, and `Depends(assistant_rate_limit)` are resolved **before** any stream opens.
- **Schemas**: `schemas/assistant.py` (388 L) split into `schemas/assistant_turns.py`, `schemas/assistant_governance.py`, and `schemas/assistant_citations.py`.
- **Errors**: RFC 9457 + `trace_id`, including in the SSE `stream_error` event; localized catalog (`Accept-Language`) with invariant `error_code`.
- **SDK**: sharded OpenAPI 3.1 SDK regeneration (`0-diff`) on every story modifying the contract, followed by removal of SDK functions for deprecated routes.

### 2.4 User Interface & Experience (`apps/web/`, `packages/ui/`)

- `useInboxPanelController`: **one single** trigger per turn (ending the dual `three-speed` + `reflexive` call).
- `useAssistantStreamingTurn` (349 L) split: reattachable SSE transport (cursor), turn store rehydrated via `GET`, rendering.
- Citations: render exclusively from server `citation_map`; remove `filterUsedRagSourcesForTurn` and client-side `[Sn]` fabrication.
- Mode A/B governance: `@orcia/api-client` for reads and writes, ending business `localStorage`.
- `@orcia/ui` components: `AssistantToolCallTrace`, `AssistantApprovalRequiredCard` (routing to the process Gate), and "tools unavailable for this model" state (`supports_tools=false`). Microcopy in `i18n/locales/{fr,en}.ts`, zero hex colors outside `tokens.css`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)

- **Layer 1a**: turn engine (fast-path, profiles, budgets, stop, idempotency), tool router (Broker / V5 / anchor refusal, timeout, scrub), tool-delta parser across 4 dialects, prompt builder (immutable Layer 1, `en` locale without FR, sanitization), budget trimmer. Removal of `dependency_overrides` in `test_story_3_3_*`. Coverage `>= 90 %`.
- **Layer 1b**: real `RouterProvider` Vitest; F5 survival of active turn (SSE reattachment); citations from `citation_map`; governance rehydrated from API.
- **Layer 2**: real `create_app()` without overrides (PG18 + Redis + SeaweedFS): Speed 1 / 2 / 3 turn -> `SELECT` on `assistant_thread_messages`, `audit_ledger` (`ASSISTANT_TOOL_INVOKED`), and `domain_events_outbox`; cold reload after cache eviction; **multi-worker test** (2 apps on the same Redis: cross-worker `stop` and reattachment); Speed 1 TTFT p95 measurement.
- **Layer 3**: `0-diff` OpenAPI, Schemathesis on `/assistant/turns*`, `lint-imports` 5/5, `lint_spine` at 0 after amendments.
- **Layer 4**: new golden datasets `tests/evals/golden/assistant_tool_loop.jsonl` (tool call -> result -> citation), `assistant_anchor_and_v5.jsonl`, `assistant_tool_output_injection.jsonl`, with `DeterministicCassetteLLM` extended to `tool_calls`.
- **Security**: cross-workspace IDOR (slug + UUID); `403` Observer **before** first byte; DNS rebinding SSRF; zero `apiKey` leaks (logs, errors, snapshot, `GET /bootstrap/platform-setup-state`); `CONFIDENTIAL_RESTRICTED` masking in the outbound prompt.
- **Layer 5**: updates to Playwright specs `02` (including the `test.fixme`), `12`, `16`, and `21`; new spec `22-assistant-tool-loop-approval-and-reattach.spec.ts` (visible tool, approval card -> Gate, mid-turn F5 with reattachment).

### 2.6 Epic 26 Exit Criteria (Measurable Definition of Done)

| Indicator | Target |
| :--- | :--- |
| LLM execution paths for a user turn | **1** |
| Prompt builders | **1** (immutable Layer 1, tested) |
| Mutating `/assistant/*` routes without declared scope and Observer guard | **0** (AST audit) |
| Module-level mutable business state or `InMemory*` in harness prod code | **0** (AST audit) |
| `testclient` / `pytest in sys.modules` branches in `src/` | **0** |
| Assistant endpoints without UI caller or documented consumer | **0** |
| Tool calls audited in `audit_ledger` | **100 %** |
| Citations emitted without an entry in server `EvidenceTable` | **0** (golden eval) |
| Speed 1 TTFT p95 (cassette, real PG18) | `< 1.2 s` |
| Turn surviving `stop` / reattachment on another worker | ✅ |
| Harness files `> 300 L` | **0** |
| Unit coverage | `>= 90 %` |

### 2.7 Risks & Mitigations

| Risk | Mitigation |
| :--- | :--- |
| Process regression (shared reflexive runtime, HIGH risk) | Profile-based composition, zero changes to default `PROCESS` behavior, guarded by `16-2` and `process_dispatcher` tests. |
| Speed 1 TTFT degradation | Out-of-runtime fast-path, bounded pre-fetch (`< 50 ms`), persistence after first byte, Layer 2 p95 measurement. |
| Turn loss on API pod restart | D2: idempotent Dramatiq actor for Speed 2/3, graceful shutdown for Speed 1. |
| Regression in `agents_and_skills` (bridge and `system_instructions_override` consumer) | Explicit migration in `26-2` before any deletion; guarded by existing tests. |
| Provider function-calling heterogeneity | `supports_tools` flag (D5) + UI fallback; per-dialect cassettes (`26-6a`). |
| Convergence big-bang breaking E2E specs | Strangler fig: `/three-speed/stream` facade relaying Redis Streams until `26-9`, deletions only in `26-10`. |
| Conflict or regression with `25-5` | Epic 26 start gated on `25-5` closure; its gains become non-regression invariants. |
| Overstated `live` capabilities in registry | Honest requalification in `26-10` (`verification: runtime` only after E2E on the real path). |

---

## 3. Summary of Changes & Results (Post-Implementation)

> Epic 26 remediation completed across Stories `26.0` through `26.10` on branch `feat/epic-26-assistant-harness-debt-remediation` (`AD-25` + `R1–R9`). Final `H-01..H-38` closure mapping below; full `AD-17` verification details reside in `26-10-golden-evals-red-team-multi-worker-and-epic-26-closure-tech-lead-report.md`.

### 3.1 Epic 26 Closure Matrix (`H-01..H-38`)

| ID | Sev. | Story | Final Status | Implemented Resolution & Verification Surface |
| :--- | :---: | :---: | :--- | :--- |
| `H-01` | P0 | `26-7` | Closed | Converged UI & API onto single `AssistantTurnEngine` (`N1–N5` + `CitationGuard`) on `/api/v1/assistant/turns*`; deleted `/three-speed/*`, `/chat*`, `/citations/verify-turn`, `/artifacts/action` (`test_story_26_7_unified_turn_engine_postgres18.py`, `26-10` AST audit). |
| `H-02` | P0 | `26-7`, `26-9` | Closed | Removed parallel `POST /api/v1/executions/reflexive` trigger in `apps/web`; single turn submission (`202` + `turn_id`) with Speed 2/3 `execution_profile='ASSISTANT'` (`22-assistant-tool-loop-approval-and-reattach.spec.ts`). |
| `H-03` | P0 | `26-6a`, `26-6b` | Closed | Implemented real streamed & non-streamed native `tool_calls` on OpenAI-compatible + Anthropic (`llm_tool_dialects.py`, `R7`) and sequential `GovernedAssistantToolRouter` (`test_story_26_6a_*`, `test_story_26_6b_*`, `26-10` golden evals). |
| `H-04` | P0 | `26-6a` | Closed | Enforced deterministic iteration, token, and wall-clock budgets via `AssistantLoopBudgetController` (`assistant_loop_budgets.py`, `loop-06-budget-cap-halt` golden eval). |
| `H-05` | P0 | `26-8` | Closed | Wired `/turns/{id}/approve` and `/folders/{id}/launch-process` to DBOS + PG18 via `AssistantProcessLauncherService` halting at `WAITING_FOR_HUMAN_ANCHOR` (`422 ERR_HUMAN_ANCHOR_REQUIRED`); deleted `/workflows/save-and-launch` (`test_story_26_8_*`). |
| `H-06` | P0 | `26-1`, `26-7` | Closed | Moved `READ_ONLY_OBSERVER` & `X-Orcia-Access-Mode` `403 ERR_OBSERVER_MODE_READ_ONLY` checks into pre-stream FastAPI dependencies (`enforce_assistant_workspace_guard`) across all `/api/v1/assistant/*` mutations (`test_story_26_1_*`, `26-10` AST & red-team). |
| `H-07` | P0 | `26-1` | Closed | Enforced `ScopeAccessGuard` + `MatrixPermissionEvaluator` (UUID + slug resolution) and real workspace `scope_id` LLM tier resolution across all assistant routes (`test_story_26_1_assistant_security_hardening.py`). |
| `H-08` | P0 | `26-1`, `26-5` | Closed | Removed client `reader_allowed_source_uris` (`extra='forbid'`); enforced server-side `READ_SOURCE` & `CONFIDENTIAL_RESTRICTED` masking before LLM dispatch and in `EvidenceTable` (`test_story_26_1_*`, `test_story_26_5_*`). |
| `H-09` | P0 | `26-4a`, `26-4b`, `26-5` | Closed | Migrated turns/locks/rate-limits to Redis 7.4 and Mode A governance (`workspace_customization_overrides`), feedback (`assistant_turn_feedback`), folder metadata (`assistant_folders`), messages (`assistant_thread_messages`), and phantom audit (`audit_ledger`) to PG18 (`0` RAM business state, `26-10` AST audit). |
| `H-10` | P0 | `26-3` | Closed | Replaced `ACTIVE_WORKSPACE_TURNS` dict with Redis registry keyed by `(workspace_id, user_id, turn_id)`, tracked `app.state.assistant_turn_tasks` (`add_done_callback`), and bounded `SIGTERM` drain (`test_story_26_3_*`, `26-10` multi-worker PG18+Redis). |
| `H-11` | P0 | `26-3` | Closed | Converted step executors, hybrid RAG search, and SSE generators to native `async`/`await` (`0` `ThreadPoolExecutor.result()` / `loop.is_running()` skips in `apps/api/src/` and assistant core, `26-10` AST audit). |
| `H-12` | P0 | `26-5` | Closed | Hydrated ontology from PG18 via `resolve_snapshot(workspace_scope_id)`, relevance ranker (`rank_ontology_snapshot_for_query`), `ProfileSemanticTranslator`, and L1–L4 axioms (`test_story_26_5_ontology_relevance_evals.py`). |
| `H-13` | P0 | `26-5` | Closed | Wired async `SqlHybridRagRepository` (`halfvec(1024)` + `ts_rank_cd` RRF `k=60`) into assistant turn context assembly while preserving `AD-24.6` optional-embedding decoupling (`test_story_26_5_*`). |
| `H-14` | P0 | `26-7`, `26-9` | Closed | Enforced server `CitationGuard` before `turn_completed` + `citation_map` SSE (`ASSISTANT_PHANTOM_CITATION_PURGED` in `audit_ledger`); deleted client `filterUsedRagSourcesForTurn` & fabricated pills (`test_citations_golden_dataset.py`, `26-10` golden evals). |
| `H-15` | P1 | `26-1` | Closed | Sealed constitutional Layer 1 (`ImmutableHarnessBoundaryError` for assistant, preserving `agents_and_skills`), restricted history to `user\|assistant`, and sanitized `[LAYER_*]`/`[CONSTITUTIONAL_*]` tags (`test_story_26_1_*`, `26-10` red-team). |
| `H-16` | P1 | `26-1` | Closed | Implemented `ORCIA_LLM_ALLOWED_PRIVATE_HOSTS` env allowlist (`D3`/`R8`), permanent metadata/internal-port blocks, and connection-time `getaddrinfo` DNS pinning (`ssrf_guard.py`, `ai_models_pinned_http.py`, `ACTION_ITEM-26.5` deferred). |
| `H-17` | P1 | `26-1` | Closed | Restricted unauthenticated `GET /bootstrap/platform-setup-state` to `{is_initialized, step}`, stripped `apiKey` from `platform_setup_snapshot`, bounded `_REGISTERED_SECRET_VALUES` LRU (`<= 2048`), and scrubbed `str(exc)` (`test_story_26_1_*`). |
| `H-18` | P1 | `26-5`, `26-9` | Closed | Replaced `localStorage` history & `" \| "` summary split with PG18 `assistant_thread_messages`, `GET /threads/{id}/messages`, and `max_tokens_budget` history trimmer (`test_story_26_5_*`, `e2e/22`). |
| `H-19` | P1 | `26-4a` | Closed | Removed `InMemoryPromptCacheStore`, `AssembledPromptCachePort`, and forged `outbox_event_id` (`R6`); measured warm SQL assembly `29.3–66.8 ms` (`ACTION_ITEM-26.3` deferred). |
| `H-20` | P1 | `26-3` | Closed | Emitted RFC 9457 `stream_error` envelopes carrying W3C `trace_id` and structured `orcia.*` logging without swallowing exceptions (`test_story_26_3_*`, `test_codebase_architectural_anti_patterns_audit.py`). |
| `H-21` | P1 | `26-3` | Closed | Wired Redis cross-worker `stop` + `finally` idempotent `audit_ledger` FinOps flush + cursor-reattachable `?after=<cursor>` Redis Streams SSE (`test_story_26_3_*`, `test_story_26_10_multi_worker_sse_stop_recovery_postgres18.py`). |
| `H-22` | P1 | `26-4a`, `26-6b` | Closed | Emitted real `domain_events_outbox` rows via `AssistantOutboxEmitter` and per-tool `ASSISTANT_TOOL_INVOKED`/`ASSISTANT_TOOL_DENIED` rows in `audit_ledger` (`test_story_26_4a_*`, `test_story_26_6b_*`). |
| `H-23` | P1 | `26-3` | Closed | Enforced Redis sliding-window rate limiting and per-user concurrency semaphores (`429 ERR_ASSISTANT_RATE_LIMITED` / `ERR_ASSISTANT_CONCURRENCY_LIMIT`, `test_story_26_3_redis_multi_worker_turns_postgres18.py`). |
| `H-24` | P1 | `26-2` | Closed | Eliminated all `testclient`, `pytest in sys.modules`, and `ORCIA_FORCE_LIVE_LLM_IN_TESTS` production branches via Composition Root `LlmStreamingPort` injection (`26-10` AST audit). |
| `H-25` | P1 | `26-2` | Closed | Extracted hexagonal `LlmStreamingPort`, HTTPX streaming/dialect adapters, `AssistantPromptBuilder`, and telemetry into `orcia_core`, removed `_internal` imports in `orcia_api`, and decoupled `agents_and_skills` (`lint-imports` `5/5`). |
| `H-26` | P1 | `26-9` | Closed | Wired Mode A governance UI, `citation_map` pills, PG18 thread history, `launch-process`, `AssistantToolCallTrace`, `AssistantApprovalRequiredCard`, and `"Deepen"` flow via `@orcia/api-client` (`e2e/22`, zero-dead-buttons audit). |
| `H-27` | P1 | `26-6a`, `26-6b` | Closed | Scoped native `tool_calls` to OpenAI-compatible & Anthropic (`R7`; Gemini/non-`/v1` Ollama `supports_tools=false` deferred to `ACTION_ITEM-26.4`) and built dynamic per-turn PG18/RBAC/MCP catalog (`test_story_26_6b_*`). |
| `H-28` | P1 | `26-6b` | Closed | Replaced lexical refusal heuristics on tool calls with deterministic `evaluate_tool_v5_and_human_anchor_guard` and real `HumanArbitrationRequested` emission to `domain_events_outbox` (`test_story_26_6b_*`, `26-10` golden evals). |
| `H-29` | P1 | `26-6b` | Closed | Sealed `ExecutionProfile='ASSISTANT'` against `ConnectorReflexiveWriteGateAdapter` (`ERR_ASSISTANT_WRITE_GATE_FORBIDDEN`, `test_story_26_6b_execution_profile_and_loop.py`). |
| `H-30` | P1/P2 | `26-1`, `26-2` | Closed | Removed production `assert` (`assistant_three_speed_router.py`), replaced hardcoded latencies with `perf_counter()`, unified hat resolution via `resolve_default_hat`, and removed hardcoded `pack_key`/URIs (`test_story_26_1_*`, `test_story_26_2_*`). |
| `H-31` | P2 | `26-2` | Closed | Isolated bilingual `fr`/`en` prompt templates in `assistant_prompt_locales.py` with `0` French leaks in `en` (`test_story_26_2_core_llm_streaming_and_prompt_builder.py`). |
| `H-32` | P2 | `26-4a` | Closed | Moved `ai_model_mappings` DDL to Alembic `20261122_264a` (`0` per-request DDL) and shared `app.state.http_client` (`test_story_26_4a_*`). |
| `H-33` | P2 | `26-3` | Closed | Added pre-first-byte retry/backoff (`429`/`502`/`503`) and inter-chunk idle timeout (`LlmStreamTimeoutError` -> `stream_error` RFC 9457, `test_story_26_3_turn_reliability_and_async_loop.py`). |
| `H-34` | P2 | `26-2..26-9` | Closed | Split all Epic 26 assistant harness modules (`apps/api` + `orcia_core`) to `<= 300` lines (`26-10` AST/size audit). |
| `H-35` | P2 | `26-4a` | Closed | Added bounded TTL + Redis marker invalidation on `app.state.platform_setup_snapshot` across AI Hub mutations (`setup_snapshot_cache.py`, `test_story_26_4a_*`). |
| `H-36` | P2 | `26-10` | Closed | Removed `dependency_overrides` & `require_rag_available` from `test_story_3_3_*`, shipped 3 Golden Eval suites (`tool_loop`, `anchor_and_v5`, `tool_output_injection`), Red-Team security, 2-instance PG18+Redis tests, and AST + 0-uncalled-route audits. |
| `H-37` | P3 | `26-4b`, `26-10` | Closed | Closed `BUG-E2E-01b` (PG18 `assistant_folders` metadata + active `e2e/02` test) and updated `AUTH-01` in `sprint-status.yaml` with explicit remaining legacy `local`/`test` `persona_key` scope (`test_story_26_4b_*`, `26-10`). |
| `H-38` | P3 | `26-0..26-10` | Closed | Refreshed GitNexus index (`npx gitnexus analyze --index-only .`) and validated impact queries across Epic 26 stories. |

### 3.2 Created & Modified Files
| File | Action | Summary Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-21-audit-harnais-assistant-et-plan-remediation-tech-lead-report.md` | Modified | Audit matrix `H-01..H-38` finalized in Section 3. |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Indexed audit and `26-0..26-10` Tech Lead reports. |
| `docs/planning-artifacts/sprint-change-proposal-2026-11-21-epic-26-harnais-assistant-remediation-plan.md` | Created | Epic 26 master remediation plan (`8` batches, `D1–D11` + `R1–R9`). |
| `docs/planning-artifacts/epics.md` | Modified | Added Epic 26 (`26.0`–`26.10`) with acceptance criteria. |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Tracked `epic-26` (`26-0..26-10`), `BUG-E2E-01b` (`done`), `AUTH-01` remaining scope, and `ACTION_ITEM-26.1..26.5`. |

### 3.3 Quantitative Results, Metrics & Quality
- Consolidated findings remediated: **`38 / 38`** (`H-01..H-38`, including all `14` P0s, `16` P1s, `6` P2s, `2` P3s).
- Assistant HTTP surface: **`16` canonical `/api/v1/assistant/*` endpoints** (`0` uncalled UI endpoints, `0` legacy `deprecated` routes) + governed MCP `assistant.ask` (`POST /api/v1/mcp/spaces/{workspace_slug}/invoke`).
- Harness file sizes: **`0` Epic 26 harness file `> 300` lines**.

### 3.4 Validation & Test Procedure
- Verified via `AD-17` 5-layer pyramid in Story `26.10` (`26-10-golden-evals-red-team-multi-worker-and-epic-26-closure-tech-lead-report.md`).
