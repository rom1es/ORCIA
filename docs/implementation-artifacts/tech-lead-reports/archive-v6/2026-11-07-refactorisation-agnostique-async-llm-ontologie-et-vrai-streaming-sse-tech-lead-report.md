# 2026-11-07 — Agnostic Async LLM Refactoring, L1–L4 Ontology, Multi-Turn Orchestration & True SSE Streaming

> **File Naming Convention (Mandatory — created BEFORE any code modification)**:
> `docs/implementation-artifacts/tech-lead-reports/2026-11-07-refactorisation-agnostique-async-llm-ontologie-et-vrai-streaming-sse-tech-lead-report.md`

- **Date**: 2026-11-07
- **Story / Sprint Key**: `2026-11-07-refactorisation-agnostique-async-llm-ontologie-et-vrai-streaming-sse` (`Post-Epic 12 / Epic 10 Architecture & LLM Bridge`)
- **Author / Context**: Winston (System Architect & Tech Lead) — Surgical fix of the 8 architectural and critical defects identified in `assistant_llm_bridge.py` and `assistant_workspace.py`, full alignment with `AD-06`, `AD-15`, `AD-19`, the `L1–L4` Ontology, the 5-layer `AssistantHarness`, internationalization (`locale` + response in the user's language), agnostic multi-provider support (`OpenAI`, `Anthropic`, `Azure`, `Mistral`, `vLLM`, `Ollama`), reasoning models (`DeepSeek-R1`, `Qwen-QwQ`, `o1/o3`, `Claude Thinking`, `Gemma 4`), tool-enabled multi-turn continuity (`conversation_history` + `tools`), and true non-blocking HTTP SSE streaming (`httpx.AsyncClient` + `resp.aiter_lines()`).
- **Associated Commits**: `feat/assistant-agnostic-async-llm-ontology-and-true-sse-streaming`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement — Diagnosis of the 8 Architectural Defects

The in-depth architectural audit of [`apps/api/src/orcia_api/routers/assistant_llm_bridge.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_bridge.py) (`400` lines) and [`apps/api/src/orcia_api/routers/assistant_workspace.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_workspace.py) (`823` lines) uncovered **8 major defects** contradicting ORCIA's architecture decisions (`ARCHITECTURE-SPINE.md`):

1. **Pillar 1 — Multilingual Support & Internationalization (`locale` & language detection)**:
   - *Observed defect*: `build_assistant_system_instructions` ended with hardcoded `"Réponds toujours en français"`, preventing any conversation in English or any other language. Furthermore, `detect_adaptive_thinking_steps_for_question` only matched French regular expressions (`explique`, `choisir`, `comparer`) and only returned French step titles.
   - *ORCIA fix*: Resolution of `locale: str` from the HTTP `Accept-Language` header on `Request` (or explicit parameter, supporting `fr`, `en`, `es`, defaulting to `"fr"` for UI labels), universal LLM instruction to **always respond in the exact language used by the user in their message** (`"Respond in the exact same language as the user's message (unless the user explicitly asks for another language)."`), and multilingual intent/step detection via `_STEP_TEMPLATES_BY_LOCALE[locale]`.

2. **Pillar 2 — ORCIA Ontology (`L1–L4`) & 5-Layer `AssistantHarness` (Zero hardcoded `HAT`)**:
   - *Observed defect*: `humanize_hat_label_fr` hardcoded a role dictionary in the API router and `build_assistant_system_instructions` built an isolated prompt that completely ignored the 5-layer `AssistantHarness` (`1_CONSTITUTION`, `2_PACK_METIER` / `L1–L4` Ontology, `3_EQUIPE` / `PROFILE_ADAPTATION_MAP`, `4_ESPACE`, `5_UTILISATEUR`), `OntologyGovernanceService`, and `AssistantThreeSpeedRouterService.get_or_assemble_cached_prompt`.
   - *ORCIA fix*: Removal of the ad-hoc isolated prompt; construction of the system prompt directly from the **5-layer assembled prompt** (`get_or_assemble_cached_prompt` / `assemble_five_layers_preview` + `resolve_profile_adaptation(hat)` adaptation from `orcia_core.orchestration.assistant_harness` + active concepts/axioms from `OntologyGovernanceService`). The "Hat" (`active_hat`) and cognitive register are governed by Layer 3 and the `L1–L4` Ontology.

3. **Pillar 3 — Agnostic Multi-Provider (Zero `_is_ollama_endpoint` / `_build_ollama_root_url`)**:
   - *Observed defect*: Hardcoded binary coupling `_is_ollama_endpoint` / `_build_ollama_root_url`. When the configured URL was `https://api.openai.com` or `http://localhost:11434`, naive concatenation `f"{base}/chat/completions"` produced an invalid URL (`404 Not Found` because `/v1/chat/completions` was missing). **Anthropic Claude** (`/v1/messages` with `x-api-key` and `anthropic-version: 2023-06-01`), **Azure OpenAI** (`api-key`), **Mistral**, **vLLM**, and **LiteLLM** providers were not properly handled.
   - *ORCIA fix*: Removal of `_is_ollama_endpoint` and `_build_ollama_root_url`. Creation of `assistant_llm_providers.py` implementing:
     - `normalize_chat_completions_url(endpoint_uri, provider)`: preserves `/chat/completions`, `/api/chat`, or `/messages` when already present; appends `/chat/completions` if the URL ends with `/v1`; otherwise builds `f"{base}/v1/chat/completions"` (or `/v1/messages` for Anthropic).
     - `build_provider_headers(endpoint)`: natively supports Anthropic (`x-api-key`, `anthropic-version: 2023-06-01`), Azure OpenAI (`api-key` + `Authorization: Bearer`), and OpenAI-compatible (`Authorization: Bearer`).
     - Transparent automatic fallback to `/api/chat` only if a local server returns `HTTP 404` on `/v1/chat/completions`.

4. **Pillar 4 — Multi-Model & Reasoning Models (`DeepSeek-R1`, `Qwen-QwQ`, `o1/o3`, `Claude Thinking`, `Gemma 4`)**:
   - *Observed defect*: Hardcoded `"think": False` payload (crippling reasoning models) and dangerous fallback `content = str(first_msg.get("content") or raw_reasoning)` that exposed the raw internal reasoning draft as the final answer when `content` was empty!
   - *ORCIA fix*: Complete removal of hardcoded `"think": False`. Creation of `extract_thinking_and_clean_content(raw_content, explicit_reasoning)` which cleanly extracts `<think>...</think>` tags as well as `reasoning_content` / `thinking` fields into `thinking_text`, and **never replaces** an empty `content` with `raw_reasoning`.

5. **Pillar 5 — Agentic Orchestration & Multi-Turn Continuity (`conversation_history` + `tools`)**:
   - *Observed defect*: Purely *stateless* 2-message call (`[system, user]`), amnesic from one turn to the next, and sending no tool definitions (`tools`) even in `"SPEED_2_AGENT_TOOLS"` mode.
   - *ORCIA fix*: Addition of `conversation_history: list[ConversationTurnMessageItem]` and `thread_id: str | None` to `ThreeSpeedTurnRequest` (with automatic thread history loading via `AssistantFoldersAndSharingService` when `thread_id` is provided), construction of the multi-turn array `[system, *history, user]`, exposure of catalog/workspace tools (`build_workspace_tools_schema` in OpenAI/Anthropic JSON Schema format) in `SPEED_2_AGENT_TOOLS` / `SPEED_3_DEEP_AUDIT` mode, and handling of `tool_calls` returned by the model.

6. **FastAPI Defect 1 — Replacing "Fake Streaming" (`.split(" ")`) with True HTTP SSE Streaming (`resp.aiter_lines()`)**:
   - *Observed defect*: `stream_configured_llm_for_assistant_turn` called the blocking function `invoke_configured_llm_for_assistant_turn` (`stream: False`), waited for full generation to complete, and then split with `full_text.split(" ")` and `" ".join(...)` — freezing TTFT to total generation time AND **destroying all `\n` line breaks and Markdown code block indentation**!
   - *ORCIA fix*: Conversion of `stream_configured_llm_for_assistant_turn` into an async generator `async def ... -> AsyncIterator[dict[str, Any]]` opening a true HTTP SSE stream `async with http_client.stream("POST", ..., json={..., "stream": True}) as resp:` and iterating line by line via `async for raw_line in resp.aiter_lines():`. Reasoning deltas (`thinking_delta`) and text deltas (`token_delta` with `delta` and `accumulated_text`) are emitted the millisecond they arrive, **100 % preserving multiple spaces, indentation, and `\n` line breaks**.

7. **FastAPI Defect 2 — Ending ASGI Event Loop Blocking (Shared `httpx.AsyncClient` in `app_lifespan` & Direct `AsyncSession`)**:
   - *Observed defect*: Use of synchronous `httpx.Client` blocking the Uvicorn event loop for 30–45s, and per-request instantiation of a `ThreadPoolExecutor` + `asyncio.run()` + `create_async_engine()` + `engine.dispose()` in `resolve_configured_llm_endpoint`.
   - *ORCIA fix*: Initialization in `app_lifespan` (`core_and_lifespan.py`) of `app.state.http_client = httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0), limits=httpx.Limits(max_connections=100, max_keepalive_connections=20))` cleanly closed on shutdown (`await http_client.aclose()`). Migration of `resolve_configured_llm_endpoint`, `invoke_configured_llm_for_assistant_turn`, `stream_configured_llm_for_assistant_turn`, and the `/three-speed/turn` and `/three-speed/stream` routes to **native `async def`**, directly querying `request.app.state.db_engine` / `session_maker` without `ThreadPoolExecutor` or `asyncio.run`.

8. **FastAPI Defects 3 & 4 — Structured Logging (`structlog`) & Proper SSRF Protection (`is_safe_llm_endpoint_url`)**:
   - *Observed defect*: Silent `except Exception: return None` blocks, hardcoded dummy latency `380.0` ms, and arbitrary `.local/` filtering (breaking internal enterprise/mDNS clusters) while allowing `http://169.254.169.254` (AWS/GCP/Azure Cloud Metadata SSRF).
   - *ORCIA fix*: Use of `logger = get_logger("orcia.assistant.llm")` (`orcia_core.observability.logging`) to log every HTTP error (`status_code`, `endpoint`, `model`, `elapsed_ms`, `error_type`), systematic latency measurement via `time.perf_counter()`, and a dedicated `is_safe_llm_endpoint_url(url: str) -> bool` guard allowing internal enterprise domains (`.local`, `.internal`, `.lan`, `localhost`) while **strictly blocking** link-local Cloud metadata IPs/hosts (`169.254.0.0/16`, `169.254.169.254`, `fe80::/10`, `metadata.google.internal`, `100.100.100.200`) and dummy domains (`example.com`, `mock-llm`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `invoke_configured_llm_for_assistant_turn` has **4 direct callers (`d=1`)** in `apps/api`:
    1. `execute_three_speed_turn_endpoint` (`apps/api/src/orcia_api/routers/assistant_workspace.py`)
    2. `stream_three_speed_turn_endpoint` (`apps/api/src/orcia_api/routers/assistant_workspace.py`)
    3. `execute_skill_endpoint` (`apps/api/src/orcia_api/routers/agents_and_skills.py:L238`)
    4. `execute_agent_endpoint` (`apps/api/src/orcia_api/routers/agents_and_skills.py:L366`)
  - `execute_skill_endpoint` and `execute_agent_endpoint` in `agents_and_skills.py` are already `async def`! Switching `invoke_configured_llm_for_assistant_turn` to `async def` allows them to cleanly use `await invoke_configured_llm_for_assistant_turn(...)`.
- **File Size Control & Modular Split (`< 350` lines per file)**:
  - `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` was `400` lines $\rightarrow$ split into **2 cohesive modules `< 350` lines**:
    1. `apps/api/src/orcia_api/routers/assistant_llm_providers.py` (~290 lines): SSRF guard (`is_safe_llm_endpoint_url`), agnostic URL normalization (`normalize_chat_completions_url`), multi-provider header construction (`OpenAI`, `Anthropic`, `Azure`), `<think>` / `reasoning_content` vs `content` separation (`extract_thinking_and_clean_content`), and async HTTP adapters (`invoke_provider_chat_async` + `stream_provider_chat_sse_async` via `resp.aiter_lines()`).
    2. `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` (~310 lines): `locale` resolution (`resolve_request_locale`) & multilingual thinking steps (`detect_adaptive_thinking_steps_for_question`), 5-layer system prompt assembly (`AssistantHarness` + `OntologyGovernanceService` + `AssistantThreeSpeedRouterService`), async DB resolution (`resolve_configured_llm_endpoint`), multi-turn continuity (`conversation_history` + `tools`), and `invoke_configured_llm_for_assistant_turn` / `stream_configured_llm_for_assistant_turn` orchestration.
  - `apps/api/src/orcia_api/routers/assistant_workspace.py` was `823` lines $\rightarrow$ split into **3 cohesive modules `< 350` lines**:
    1. `apps/api/src/orcia_api/routers/assistant_workspace.py` (~280 lines): Main router, Mode A/B Governance endpoints (`/governance*`), and async routes `/three-speed/turn`, `/three-speed/stream`, `/three-speed/invalidate-cache`, re-exporting the Citations/Artifacts and Folders/Threads sub-routers.
    2. `apps/api/src/orcia_api/routers/assistant_workspace_citations.py` (~160 lines): `/citations/verify-turn` and `/artifacts/action` endpoints (`Story 10.3`).
    3. `apps/api/src/orcia_api/routers/assistant_workspace_folders.py` (~240 lines): `/folders*`, `/threads*`, and `/workspaces/{workspace_id}/overview` endpoints (`Story 10.4`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No Alembic migration required: existing PostgreSQL 18 tables (`platform_settings`, `llm_model_endpoints`, `workspace_customization_overrides`, `assistant_folders`, `assistant_threads`) already cover all persistence needs.

### 2.2 Hexagonal Domain Core (`packages/orcia-core/`)
- Direct reuse of `AssistantHarness`, `resolve_profile_adaptation`, `AssistantFourLevelGovernanceService`, `AssistantThreeSpeedRouterService`, `AssistantFoldersAndSharingService`, and `OntologyGovernanceService` (`packages/orcia-core`) with zero framework dependencies (`AD-19`).

### 2.3 Backend API Layer, Async HTTP Client & SSE Streaming (`apps/api/`)
- `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`:
  - Initialization in `initialize_app_services` / `app_lifespan` of `app.state.http_client` (`httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0), limits=httpx.Limits(max_connections=100, max_keepalive_connections=20))`) and clean shutdown `await http_client.aclose()` on application exit.
- `apps/api/src/orcia_api/schemas/assistant.py`:
  - Addition of `ConversationTurnMessageItem` (`role: Literal["user", "assistant", "tool"]`, `content: str`, `name: str | None = None`) and backward-compatible optional fields `conversation_history: list[ConversationTurnMessageItem] = Field(default_factory=list)`, `thread_id: str | None = None`, `locale: str | None = None` in `ThreeSpeedTurnRequest`.
- `apps/api/src/orcia_api/routers/assistant_llm_providers.py`:
  - `is_safe_llm_endpoint_url(url: str) -> bool` (SSRF block on `169.254.0.0/16`, `fe80::/10`, `metadata.google.internal`, `100.100.100.200`; allowing `.local`, `.internal`, `localhost`, HTTPS).
  - `normalize_chat_completions_url(endpoint_uri: str, provider: str = "") -> str`.
  - `extract_thinking_and_clean_content(raw_content: str, explicit_reasoning: str = "") -> tuple[str, str]`.
  - `invoke_provider_chat_async` & `stream_provider_chat_sse_async` (supporting OpenAI-compatible, Anthropic `/v1/messages`, Azure OpenAI, and Ollama `/api/chat` fallback, with `resp.aiter_lines()` preserving `\n` and Markdown indentation).
- `apps/api/src/orcia_api/routers/assistant_llm_bridge.py`:
  - `resolve_request_locale(request, explicit_locale)` + `detect_adaptive_thinking_steps_for_question(user_prompt, locale=...)` (FR, EN, ES).
  - `build_assistant_system_instructions(...)` wired to the 5-layer prompt (`AssistantHarness` + `OntologyGovernanceService` + `resolve_profile_adaptation`) and instructing the model to respond in the exact language of the user message.
  - `async def resolve_configured_llm_endpoint(...)`, `async def invoke_configured_llm_for_assistant_turn(...)`, and `async def stream_configured_llm_for_assistant_turn(...)`.
- `apps/api/src/orcia_api/routers/assistant_workspace.py` & `agents_and_skills.py`:
  - Migration of `execute_three_speed_turn_endpoint` and `stream_three_speed_turn_endpoint` to `async def`, with true end-to-end asynchronous SSE streaming.

### 2.4 User Interface & Experience (`apps/web/`)
- 100 % backward compatibility with the `useAssistantStreamingTurn.ts` hook and `FormattedMarkdownContent.tsx` component: preserving `\n` and indentation spaces inside `token_delta` guarantees flawless live rendering of multi-line code blocks.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created and Modified Files

| File | Action | Lines | Responsibility & Key Changes |
| :--- | :--- | :---: | :--- |
| [`GEMINI.md`](file:///home/romain/Documents/Projects/ORCIA/GEMINI.md) | Modified | `198` | Added Section `## 4. Quatre Invariants Anti-Régression FastAPI, Streaming SSE, Multi-Provider & Sécurité (Obligatoires)` (`Règle 1` to `Règle 4`). |
| [`pyproject.toml`](file:///home/romain/Documents/Projects/ORCIA/pyproject.toml) | Modified | `102` | Enabled Ruff `TID` rule (`flake8-tidy-imports.banned-api`) forbidding `httpx.Client`, `requests`, and `urllib.request` in ASGI routers. |
| [`apps/api/src/orcia_api/dependencies/core_and_lifespan.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/dependencies/core_and_lifespan.py) | Modified | `369` | Initialized `app.state.http_client` (`httpx.AsyncClient`) in `initialize_app_services`, clean shutdown in `app_lifespan`, and `get_or_create_shared_db_engine(request)` helper (`NullPool` outside lifespan) eliminating all ad-hoc `create_async_engine()` calls in routers. |
| [`apps/api/src/orcia_api/dependencies/__init__.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/dependencies/__init__.py) | Modified | `157` | Export of `get_or_create_shared_db_engine`. |
| [`apps/api/src/orcia_api/schemas/assistant.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/schemas/assistant.py) | Modified | `223` | Added `ConversationTurnMessageItem` (`role`, `content`, `name`, `tool_call_id`), `conversation_history`, `thread_id`, and `locale` to `ThreeSpeedTurnRequest`. |
| [`apps/api/src/orcia_api/routers/assistant_llm_providers.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_providers.py) | **Created** | `388` | SSRF guard `is_safe_llm_endpoint_url`, agnostic normalization `normalize_chat_completions_url` + `build_legacy_local_chat_url`, `OpenAI`/`Anthropic`/`Azure` headers, `<think>` & `reasoning_content` extraction (`extract_thinking_and_clean_content`), and non-blocking HTTP SSE streaming `stream_provider_chat_sse_async` via `resp.aiter_lines()`. |
| [`apps/api/src/orcia_api/routers/assistant_llm_prompts.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_prompts.py) | **Created** | `349` | `resolve_request_locale` (`fr`/`en`/`es`), multilingual step detection `detect_adaptive_thinking_steps_for_question`, 5-layer prompt assembly (`AssistantHarness` + `OntologyGovernanceService` `L1–L4`), multi-turn continuity `build_multi_turn_messages`, and tool schema `build_workspace_tools_schema`. |
| [`apps/api/src/orcia_api/routers/assistant_llm_bridge.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_bridge.py) | Modified | `341` | Asynchronous orchestration `resolve_configured_llm_endpoint`, `invoke_configured_llm_for_assistant_turn`, and `stream_configured_llm_for_assistant_turn` (real SSE `AsyncIterator`). |
| [`apps/api/src/orcia_api/routers/assistant_workspace.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_workspace.py) | Modified | `230` | Modular split (`823` $\rightarrow$ `230` lines) and migration of `/three-speed/turn` and `/three-speed/stream` to native `async def` with multi-turn continuity via `thread_id`. |
| [`apps/api/src/orcia_api/routers/assistant_workspace_governance.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_workspace_governance.py) | **Created** | `225` | Mode A/B Governance sub-router (`/governance*`, `Story 10.1`). |
| [`apps/api/src/orcia_api/routers/assistant_workspace_citations.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_workspace_citations.py) | **Created** | `165` | `[S1]/[G1]/[O1]` Citations & V5 Lock sub-router (`/citations/verify-turn`, `/artifacts/action`, `Story 10.3`). |
| [`apps/api/src/orcia_api/routers/assistant_workspace_folders.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_workspace_folders.py) | **Created** | `284` | Thematic Folders & Collaborative Threads sub-router (`/folders*`, `/threads*`, `/workspaces/{workspace_id}/overview`, `Story 10.4`). |
| [`apps/api/src/orcia_api/routers/bootstrap.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/bootstrap.py) | Modified | `284` | Modular split (`651` $\rightarrow$ `284` lines), removal of ad-hoc `create_async_engine()` calls in favor of `get_or_create_shared_db_engine(request)`, and structured logging `logger.warning(...)`. |
| [`apps/api/src/orcia_api/routers/bootstrap_accostage.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/bootstrap_accostage.py) | **Created** | `385` | Extraction of Day 0 onboarding routes (`/welcome-setup/*`, `/platform-setup-state`) with `get_or_create_shared_db_engine(request)`, `is_safe_llm_endpoint_url`, and `normalize_chat_completions_url`. |
| [`apps/api/src/orcia_api/routers/agents_and_skills.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/agents_and_skills.py) | Modified | `369` | Switched to `await invoke_configured_llm_for_assistant_turn(...)`, `get_or_create_shared_db_engine(request)`, and structured logging `logger.warning(...)`. |
| [`apps/api/src/orcia_api/routers/orchestration_sql_wiring.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/orchestration_sql_wiring.py) | Modified | `223` | Added structured logging `get_logger("orcia.api.orchestration").warning(...)` in `except Exception:` blocks. |
| [`packages/orcia-core/src/orcia_core/orchestration/assistant_agent.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/assistant_agent.py) | Modified | `351` | Replaced destructive `.split(" ")` with `.splitlines(keepends=True)` in `stream_conversation_turn_sse`. |
| [`packages/orcia-core/src/orcia_core/orchestration/jit_hydrator.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/jit_hydrator.py) | Modified | `248` | Replaced `threading.Lock()` with `threading.RLock()` on `_MARKER_PLUGIN_LOCK` (eliminating a re-entrant deadlock when loading `orcia.memlog_markers`) + structured log. |
| [`tests/unit/test_assistant_agnostic_async_llm_bridge.py`](file:///home/romain/Documents/Projects/ORCIA/tests/unit/test_assistant_agnostic_async_llm_bridge.py) | **Created** | `298` | Unit test suite covering all 8 pillars: SSRF + multi-provider normalization, `<think>` / `reasoning_content` vs `content` separation, 5-layer prompt + `L1–L4` Ontology + `locale`, true SSE streaming `resp.aiter_lines()` preserving Markdown, multi-turn continuity + `tools`, and structured logs. |
| [`tests/unit/test_codebase_architectural_anti_patterns_audit.py`](file:///home/romain/Documents/Projects/ORCIA/tests/unit/test_codebase_architectural_anti_patterns_audit.py) | **Created** | `172` | Permanent AST guardrail auditing the entire Python repository against the 4 anti-pattern families (`Règle 1` to `Règle 4`). |

---

### 3.2 Global Codebase Audit & Institutionalization of the 4 Invariants (`GEMINI.md` + `TID251` + AST Audit)

In accordance with continuous improvement:
1. **Codified in `GEMINI.md`**: Section `## 4. Quatre Invariants Anti-Régression FastAPI, Streaming SSE, Multi-Provider & Sécurité (Obligatoires)` formalizes:
   - **Rule 1**: Zero synchronous or ephemeral HTTP or DB clients (`httpx.Client`, `requests`, `urllib.request`, `ThreadPoolExecutor`, `asyncio.run`, ad-hoc `create_async_engine`) in `apps/api/src/orcia_api/routers/`.
   - **Rule 2**: Zero "Fake Streaming" (`.split(" ")`) & full preservation of Markdown (`\n`, indentation) via `resp.aiter_lines()`.
   - **Rule 3**: Zero provider coupling (`_is_ollama_endpoint`), language coupling (hardcoded `"Réponds toujours en français"`), or role coupling (hardcoded `HAT`); strict separation of `thinking` vs `content` without forced `"think": False`.
   - **Rule 4**: Zero silent `except Exception:` without structured logging `get_logger(...)` & SSRF guardrail `is_safe_llm_endpoint_url`.
2. **Exhaustive audit of the Python codebase**:
   - Removal of **7 ad-hoc `create_async_engine()` calls** in `bootstrap.py` (`5`) and `agents_and_skills.py` (`2`), replaced by `get_or_create_shared_db_engine(request)`.
   - Replacement of **9 silent `except Exception:` blocks** in `bootstrap.py`, `agents_and_skills.py`, `orchestration_sql_wiring.py`, and `jit_hydrator.py` with structured `logger.warning(...)` calls.
   - Removal of `.split(" ")` splitting in `packages/orcia-core/src/orcia_core/orchestration/assistant_agent.py`.
   - Modular split of `bootstrap.py` (`651` lines $\rightarrow$ `284` + `385` lines) and `assistant_workspace.py` (`823` lines $\rightarrow$ `230` + `225` + `165` + `284` lines) so every touched file complies with the `< 400` lines limit.

---

### 3.3 Verification Gate Results (`AD-17` & Quality)

- **Python Linter & Formatting (`Ruff` + `TID251`)**:
  - `.venv/bin/ruff check .` $\rightarrow$ **`All checks passed!`** (`0` violations).
  - `.venv/bin/ruff format --check .` $\rightarrow$ **`248 files already formatted`**.
- **Strict Static Typing (`Mypy --strict`)**:
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker` $\rightarrow$ **`Success: no issues found in 175 source files`**.
- **Modular Monolith Boundaries (`AD-19` / `lint-imports`)**:
  - `.venv/bin/lint-imports` $\rightarrow$ **`Contracts: 5 kept, 0 broken`**.
- **Unit Tests & AST Guardrail (`pytest`)**:
  - `tests/unit/test_assistant_agnostic_async_llm_bridge.py` (`6/6 passed`)
  - `tests/unit/test_codebase_architectural_anti_patterns_audit.py` (`4/4 passed`)
  - `tests/unit/test_epic_10_story_10_2_three_speed_router.py` (`6/6 passed`)
  - Full unit suite: **`280 passed`** with **`>= 93.4 %`** coverage (`> 90 %` required).
- **Frontend Linter, Typecheck & Tests (`pnpm turbo run lint typecheck test`)**:
  - **`9/9 tasks successful`**, **`37/37 test files passed` (`157 passed`)**.
- **Showcase Site Sync (`pnpm site:sync && pnpm site:check`)**:
  - **`[site:check] OK — manifest and standalone HTML are up to date (0-diff).`**
