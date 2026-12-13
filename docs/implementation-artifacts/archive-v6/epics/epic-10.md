## Epic 10: All-in-One `Mon Assistant` (EXEMPLE Style) — 4-Level Customization (Mode A & Mode B), 3-Speed Routing (`TTFT < 1.2 s`), Deterministic Citations (`[S1]/[G1]/[O1]`) & Collaborative Thematic Folders (`📁 Folders`)

Enable business and technical teams to have in **`Mon Assistant`** a complete conversational workspace: customizable at 4 levels (`USER`, `WORKSPACE`, `TEAM`, `PLATFORM`) either in **Mode A (3-Tab Quick Form)** or **Mode B (`@xyflow/react` Visual Studio)** inside the unalterable `🔒 AssistantHarness` boundaries (`AD-15`), guaranteeing **`TTFT < 1.2 s`** through Redis caching of the 5-layer assembled prompt and **3-Speed Routing (`⚡ Fast`, `🔍 Agent & MCP Tools`, `🧠 Deep`)**, grounding every claim with **Deterministic Citations (`[S1]`, `[G1]`, `[O1]`)** resolved via SSE `citation_map` with per-reader `READ_SOURCE` filtering (`AD-21`) and `< 5 ms` anti-phantom-citation guard, and structuring long-term work in **Thematic Folders (`📁 Folders`)** equipped with Layer 5 memory continuity, 3-level collaborative sharing (`🔒 Private | 👥 Shared | 📦 Space`), a lightweight Redis turn lock (`SET NX EX 60`), and individual per-message `Passthrough` identity (`Principles B, H, K, K.4, K.5, K.6`).

### Story 10.1: Governance & 4-Level Customization of `Mon Assistant` (`🔒 AssistantHarness` Boundaries, Mode A 3-Tab Quick Form & Mode B Visual Studio)

As a Business Contributor, Team Lead, or Architect (`Hélène UJ-1`, `Marc UJ-5`, `Antoine UJ-2`),
I want to customize `Mon Assistant` behavior according to my 4-level rights (`USER`, `WORKSPACE`, `TEAM`, `PLATFORM`) either via the simple 3-tab `⚙ Assistant Settings` modal (**Mode A**) or via the `@xyflow/react` visual editor (**Mode B** `☍ Customize in Studio`), while ensuring `🔒 AssistantHarness` security boundaries remain unalterable,
So that each user and team adapts the tone, priority sources, and reasoning of their assistant without ever being able to bypass security or Human Anchor rules (`Principles B, H, K`, `AD-14`, `AD-15`, `AD-19`, `AD-21`).

**Acceptance Criteria:**

**Given** the `orcia://system/workflows/assistant-agent` system workflow (5 directed nodes: `1. Intent Router`, `2. Query Planner & Ontological Expansion`, `3. Parallel Fan-Out`, `4. Critical Triage & Axiom Verification`, `5. Adaptive Synthesizer`) framed by the **`🔒 AssistantHarness`** Python input/output boundaries (`AD-15`)
**When** a user opens `Mon Assistant › ⚙ Assistant Settings` (**Mode A**)
**Then** the modal displays **3 tabs** adapted to their permissions:
1. **`👤 My Preferences (Layer 5 — USER)`**: tone/conciseness, preferred response format, default business role, and permanent personal instructions;
2. **`📦 Space Settings (Layer 4 — WORKSPACE)`** (editable by `TEAM_LEAD`, read-only otherwise): Space business instructions, default checked sources, recommended `@` agents, arbitration policy, and **`🔌 Expose Space Assistant via MCP (`/api/v1/mcp` — tool `assistant.ask`)`** toggle (subject to the Funnel Rule `Principle G` if frozen by Team or Base, with `📋 Copy MCP config` button — `Principle M.4`);
3. **`👁️ Full Assembly (Read-Only)`**: transparent visualization of the **5 active prompt layers** (`1. 🔒 Constitution`, `2. Business Pack`, `3. Team`, `4. Space`, `5. User`).

**Given** a `TEAM_LEAD` or `PLATFORM_ADMIN` clicking **`☍ Customize in Studio`** (**Mode B**)
**When** they modify sub-layers (`LAYERS · N`), add a sub-agent, or adjust `AI Pre-Prompt`, test in `▷ Test`, and click **`Save for this Space / Team`** (or **`↺ Reset to default configuration`**)
**Then** the `🔒 AssistantHarness` boundaries (Layer 1 Input/Output) are locked and impossible to delete or bypass (`HTTP 422 ERR_IMMUTABLE_HARNESS_BOUNDARY` on any API attempt), the customization is saved as a scoped override (`TEAM` or `WORKSPACE`) in `workspace_customization_overrides` without altering the base workflow, and the `↺ Reset` button restores standard behavior in 1 click
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 10.2: Latency Guarantee (`TTFT < 1.2 s`), Redis Caching of the Assembled Prompt & 3-Speed Conversational Routing (`⚡ Fast`, `🔍 Agent & Tools`, `🧠 Deep`)

As a User of `Mon Assistant` (`Hélène UJ-1`, `Yanis UJ-3`, `Lucas UJ-7`),
I want `Mon Assistant` to display the first word of its answer in under `1.2 seconds` (`TTFT < 1.2 s`) thanks to Redis caching of the assembled prompt and deterministic `< 80 ms` execution of nodes 1 to 4, and to switch between 3 execution speeds (`⚡ Fast`, `🔍 Agent & MCP Tools`, `🧠 Deep`),
So that daily conversation feels as fluid as instant chat while allowing mobilization of MCP tools or a multi-step audit when the question demands it (`Principle K.4`, `AD-8`, `AD-15`, `AD-19`, `NFR-PERF-1`).

**Acceptance Criteria:**

**Given** a user sending a message in `Mon Assistant`
**When** the execution pipeline starts in **`⚡ Speed 1 (Fast / Direct — default)`**
**Then**:
1. The merged 5-layer system prompt is read in **`< 5 ms`** from the Redis cache (`assistant:prompt:<workspace_id>:<user_id>:<hat>`, `ttl=300s`, automatically invalidated on Outbox `SettingsChanged` event, override edit, or Glossary promotion);
2. Nodes 1 to 4 run in deterministic Python/SQL in **`< 80 ms` with `0` intermediate LLM calls**, via a single parallel SQL query (`UNION ALL` combining `pgvector` HNSW + `tsvector` RRF over checked sources and active Glossary);
3. A **single LLM call** is triggered at node 5 over **direct SSE streaming** (`text/event-stream`), delivering the first token in **`TTFT < 1.2 s`** (`NFR-PERF-1`).

**Given** the **`⚡ Standard ⌄ / 🧠 Deep`** speed pill in the `Mon Assistant` input bar and Node 1 intent detection
**When** the user invokes `@Agent` / `/Skill` (**`🔍 Speed 2`**) or selects **`🧠 Deep`** (**`🧠 Speed 3`**)
**Then** `Speed 2` displays a real-time step indicator (`🔍 Querying Jira...`) during the `ConnectorInvoker` call (`TTFT < 2.5 s`), whereas `Speed 3` activates intermediate LLM planning and multi-lens verification (`AD-10`) with a step-by-step progress bar
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 + Redis measuring `< 5 ms` cache hit and Outbox invalidation) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 10.3: Deterministic Citation & Source Verification (`[S1]`, `[G1]`, `[O1]`), Per-Reader `READ_SOURCE` Filtering & Anti-Phantom-Citation Guard

As a Business User, Architect, or Auditor (`Hélène UJ-1`, `Antoine UJ-2`, `Sophie UJ-6`),
I want every answer from `Mon Assistant` to rely on a Numbered Evidence Table (`[S1]`, `[G1]`, `[O1]`), display clickable citation pills opening the exact highlighted excerpt (while hiding the excerpt if a co-reader lacks the `READ_SOURCE` right), and automatically neutralize any fabricated citation,
So that no URI or line number can ever be hallucinated and no discussion sharing ever causes document leakage (`Principle K.5`, `AD-5`, `AD-8`, `AD-15`, `AD-19`, `AD-21`).

**Acceptance Criteria:**

**Given** excerpts retrieved in `< 60 ms` at nodes 2–4 (with metadata `source_uri`, `title`, `section_or_symbol`, `page_or_lines`, `version_sha256`, `authority_role: REFERENCE | ACTIVE`, and `freshness_status: FRESH | STALE_WARNING`)
**When** `AssistantHarness` assembles node 5 context and opens the SSE stream
**Then**:
1. It injects a **Numbered Evidence Table** with short identifiers (`[S1..Sn]` RAG Sources where `REFERENCE` takes precedence over `ACTIVE`, `[G1..Gn]` Glossary/Axioms, `[O1..On]` MCP Tools) and emits at `t = 80 ms` the SSE `citation_map` event;
2. When a user views the discussion, the API dynamically filters each entry of `citation_map` via `PermissionGuard` (`AD-21`): if the reader lacks `READ_SOURCE` on the underlying source, `snippet` is purged server-side and the pill renders as **`[S1 · 🔒 Restricted source — Request access]`**;
3. Post-stream (`< 5 ms`), the deterministic verifier checks that every emitted `[S1]`/`[G1]`/`[O1]` tag belongs to `citation_map` and replaces any out-of-bounds tag with an **`[Unverified citation]`** warning badge logged in `audit_ledger`.

**Given** a response containing `[S1]`, `[G1]`, `[O1]` pills or an Artifact Card in `Mon Assistant`
**When** an authorized user hovers or clicks a pill, expands the **`📚 N cited sources`** banner, or clicks **`📤 Publish to a source...` / `📌 Formalize in Vault (@v1)`**
**Then** a Popover displays the title, **`📚 REFERENCE`** / **`🛠️ ACTIVE`** (or **`⚠️ STALE_WARNING`**) badge, exact section/lines, highlighted passage, and **`Open full document →`** button, whereas any direct write or `@v1` formalization action toward external IT systems (`git://`, `confluence://`, `jira://`) is materially blocked (`HTTP 422 ERR_DIRECT_SI_WRITE_REQUIRES_PROCESS_GATE`, **Lock V5 `AD-15`**) and mandatorily routes through the **Process Validation & Publication Gate**
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 verifying `READ_SOURCE` masking, anti-phantom-citation guard, and Lock V5) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 10.4: Thematic Folders (`📁 Folders`), Layer 5 Memory Continuity, Collaborative Sharing (`🔒 Private | 👥 Shared | 📦 Space`) & Redis Turn Lock

As a Team Member or Team Lead (`Hélène UJ-1`, `Yanis UJ-3`, `Marc UJ-5`),
I want to organize my exchanges in `Mon Assistant` within thematic `📁 Folders` featuring pinned notes, shared memory across discussions in the same folder, and a 1-click Process launch button, and be able to share a folder or discussion with Space colleagues in `👁️ Read-Only` or `✍️ Co-Contributor` mode under individual `Passthrough` identity,
So that we never start from scratch across discussions and can co-author framing together without write conflicts or identity impersonation (`Principle K.6`, `AD-4`, `AD-6`, `AD-15`, `AD-19`, `AD-21`, Component 15).

**Acceptance Criteria:**

**Given** the clean 3-tab header of `Mon Assistant` (**3 tabs**: `💬 Active discussion` with `📁 Folder ⌄` pill and `📌 Folder notes` button, `📁 Folders (N)`, `🕘 History & Search`)
**When** the user creates or selects a `📁 Folder` (e.g., `📁 Checkout Funnel Redesign`), pins decisions in `📌 Folder notes`, and opens a new discussion in this folder
**Then** `AssistantHarness` automatically injects into **Layer 5 (`AD-15`)** the pinned notes, attachments/working deliverables, and consolidated summaries of previous discussions in the folder, and the **`☍ Launch a Process from this folder →`** button pre-fills the input parameters (`Workflow Contract`) of a process (including the **Week-1 Pilot Workflow `orcia://pack-sdlc/workflows/ticket-to-tech-spec`**) with the folder summary.

**Given** a `📁 Folder` or discussion owner clicking **`👥 Share`**
**When** they select one of the **3 visibility levels** strictly confined to members of the current Space (`🔒 Private` by default, `👥 Shared with selected colleagues` in `👁️ Read-Only` or `✍️ Co-Contributor`, or `📦 Open to the whole Space`)
**Then**:
1. If the discussion cites restricted sources, the modal displays a preventive warning indicating that their excerpts will be hidden (`🔒 Restricted source`) for unauthorized colleagues;
2. When a **Co-Contributor (`✍️`)** sends a message, the engine acquires a **lightweight Redis turn lock** (`SET lock:thread:<thread_id> <user_id> NX EX 60`), broadcasts in real time via SSE to present peers the indicator `✍️ {FirstName} is querying the assistant...` followed by streamed tokens, and executes all external connectors and MCP tools with **the message author's personal `Passthrough` identity** (`AD-6`)
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 + Redis verifying the turn lock, `Passthrough` isolation, and Space confinement) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).
