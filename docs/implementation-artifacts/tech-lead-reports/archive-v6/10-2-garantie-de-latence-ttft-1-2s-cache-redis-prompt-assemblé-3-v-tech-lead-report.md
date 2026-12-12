# Tech Lead Report — Story 10.2: Latency Guarantee (`TTFT < 1.2s`), Assembled Prompt Redis Cache & 3 Conversational Speeds

- **Story Key**: `10-2-garantie-de-latence-ttft-1-2s-cache-redis-prompt-assemblé-3-v`
- **Epic**: `Epic 10 — Mon Assistant All-in-One (Governed Companion, 3 Speeds, Citations & Folders)`
- **Date**: `2026-10-31`
- **Status**: `done`
- **Author**: Tech Lead / Senior Dev Agent (`AD-15`, `AD-19`, `NFR-PERF-1`)

---

## 1. Needs Analysis & Tech Lead Impact Assessment

### 1.1 Context & Problem Statement
To ensure the 5-node DAG of `orcia://system/workflows/assistant-agent` (`Story 3.3`) and the 5-layer harness assembly (`Story 10.1`) do not degrade conversational interactivity (`NFR-PERF-1`: `TTFT < 1.2 s` in standard mode), **Story 10.2** implements:
1. **A dedicated Redis cache for the 5-layer assembled system prompt** (`assistant:prompt:<workspace_id>:<user_id>:<hat>`, `TTL = 300s`, lookup `< 5 ms`) with deterministic invalidation on:
   - Outbox event `SettingsChanged` (`domain_events_outbox`),
   - Modification of a `workspace_customization_overrides` entry (`USER`, `WORKSPACE`, `TEAM`),
   - Promotion of a term to the Workspace Glossary (`GLOSSARY_PROMOTED`).
2. **Three explicit conversational speeds**:
   - **Speed 1 (`⚡ Rapide` / `SPEED_1_FAST`, default)**: Nodes `1..4` executed as pure deterministic functions in `< 80 ms` (`0` intermediate LLM calls) + **1 single SSE streaming LLM call** at Node `5` (`TTFT < 1.2 s`).
   - **Speed 2 (`@Agent` / `/Skill` / `SPEED_2_AGENT_TOOLS`)**: Triggered by `@Agent` or `/Skill` mention; real-time SSE streaming of the query step (`🔍 Interrogation de Jira...`, `⚙️ Invocation du connecteur...`) and `ConnectorInvoker` call (`TTFT < 2.5 s`).
   - **Speed 3 (`🧠 Approfondi` / `SPEED_3_DEEP_AUDIT`)**: Triggered by the `🧠 Approfondi` pill; enables intermediate LLM planning, multi-faceted verification (`AD-10`), and step-by-step progress display.

### 1.2 GitNexus Impact Analysis (`repo: "ORCIA"`)
- `gitnexus_impact({target: "AssistantAgentService", direction: "upstream", repo: "ORCIA"})`: `risk: LOW` (`impactedCount: 2` — `orchestration/__init__.py` and `assistant_governance.py`).
- `gitnexus_impact({target: "AssistantFourLevelGovernanceService", direction: "upstream", repo: "ORCIA"})`: `risk: UNKNOWN` (new service from `Story 10.1`, called only by `dependencies.py` and `epic10_assistant.py`).
- To comply with the `300–400` line limit per file and `AD-19` (`0` `redis` imports in `orcia_core`), we create `packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py` with a pure injectable `AssembledPromptCachePort` protocol (adaptable to Redis 7.4 in production and `testcontainers` or in-memory for unit tests).

### 1.3 Refactoring Opportunities & Technical Debt
- Direct reuse of `AssistantFourLevelGovernanceService.assemble_five_layers_preview` (`Story 10.1`) to build the `assistant:prompt:<workspace_id>:<user_id>:<hat>` cache payload.
- No residual technical debt identified.

---

## 2. Implementation Plan

### 2.1 Database & Redis Cache (`infra/migrations/`)
- No new SQL table required (invalidation events go through the existing `domain_events_outbox` table and overrides through `workspace_customization_overrides`).
- Redis key: `assistant:prompt:{workspace_id}:{user_id}:{hat}` (`SETEX 300`).

### 2.2 Hexagonal Core (`packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py`)
- `AssembledPromptCachePort` (`get`, `set_with_ttl`, `delete_by_prefix` protocol).
- `AssistantThreeSpeedRouterService`:
  - `get_or_assemble_cached_prompt(workspace_id, user_id, hat)` (`cache_hit: bool`, `lookup_latency_ms: float < 5.0`, `ttl_seconds = 300`).
  - `invalidate_prompt_cache(workspace_id, reason, user_id=None)` triggered on `SETTINGS_CHANGED`, `OVERRIDE_UPDATED`, or `GLOSSARY_PROMOTED`.
  - `execute_three_speed_turn(...)` and `stream_three_speed_turn_sse(...)` handling `SPEED_1_FAST`, `SPEED_2_AGENT_TOOLS`, and `SPEED_3_DEEP_AUDIT`.

### 2.3 FastAPI Backend (`apps/api/src/orcia_api/routers/epic10_assistant.py`)
- `POST /api/v1/assistant/three-speed/turn`
- `POST /api/v1/assistant/three-speed/stream`
- `POST /api/v1/assistant/three-speed/invalidate-cache`

### 2.4 SPA Interface (`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`)
- Speed selector (`⚡ Rapide`, `🛠️ @Agent / /Skill`, `🧠 Approfondi`), Redis Cache badge (`⚡ Cache 5 couches < 5 ms · HIT/MISS`), `TTFT` timer, and real-time step log (`🔍 Interrogation de Jira...`, `🔬 Vérification multi-facettes AD-10...`).

---

## 3. Summary of Changes & Results

| File | Action | Role |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py` | Created | `assistant:prompt:<ws>:<user>:<hat>` cache (`TTL 300s`) + 3-speed router |
| `apps/api/src/orcia_api/schemas/assistant.py` | Modified | `ThreeSpeedTurnRequest/Response`, `InvalidatePromptCacheRequest/Response` schemas |
| `apps/api/src/orcia_api/routers/epic10_assistant.py` | Modified | `/three-speed/turn`, `/three-speed/stream`, `/three-speed/invalidate-cache` endpoints |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Created | `@orcia/ui` Direction C UI primitive for the 3 conversational speeds |
| `tests/unit/test_epic_10_story_10_2_three_speed_router.py` | Created | Unit & API tests for the 3 speeds + cache invalidation |
| `tests/integration/test_story_10_2_redis_prompt_cache_and_outbox.py` | Created | Real Redis 7.4 + PostgreSQL 18 integration test (`testcontainers`) |
| `packages/ui/src/__tests__/epic10-assistant.test.tsx` | Modified | Vitest test for `AssistantSpeedSelectorAndStreamView` |
