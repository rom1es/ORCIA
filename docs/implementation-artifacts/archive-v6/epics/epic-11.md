## Epic 11: Business Governance of the Space (5-Tab `Mes Espaces`, Causal DNA Chain `DIRECTIVE ➔ NORME ➔ MÉCANISME`, Tier 1b `< 2 ms` `Text-to-Starlark` Compiler, Glossary Lifecycle `✨ To Validate`, 4-Level Artifact Routing), MCP/A2A Exposure & Test Bench `🔌` & `orcia-pack-builder` Studio

Enable Space Leads (`TEAM_LEAD`), Business Stewards (`ONTOLOGY_STEWARD_L3`), and Pack Designers to steer their spaces in **`Mes Espaces` structured into 5 sub-tabs** (`Overview`, `Documents & Sources`, `Deliverables & Artifacts`, `Glossary & Business Rules`, `Members & Team`), govern the location and publication of produced deliverables via a **4-Level Cascade** (with `local://` confinement, `ResourceLeasePort` lease `AD-4`, alias `orcia://workspaces/<ws>/artifacts/<type>/<slug>@v<N>`, **Waived Exceptions Registry `workspace_exception_waivers` `Lock V1` governed by the Causal DNA Chain `DIRECTIVE ➔ NORME ➔ MÉCANISME` `AD-7`**, and **External Edit Rebase `ExternalEditRebaser` marking sections edited in Git/Confluence as `🔒 HUMAN_AMENDED_EXTERNAL` `Lock V2`**), compile at Design-Time French business rules into **Tier 1b `Starlark` scripts (`starlark-pyo3` + `google-re2` $O(n)$, `< 2 ms`, `$0` LLM at Run-Time, self-tested on `PASS`/`FAIL` cases, `AD-9`)**, feed their **Business Glossary (`✨ To Validate`, capped at `max 15` FIFO and promoted *In-Flow* in the 4-Block Briefing `Lock V4`)** via cost-controlled 2-pass extraction (`$0` deterministic on `git push` + `Top-15` batch only on MR/PR/Sync/Gate), multi-select, and *What-If* simulation (`AD-7`), declare and hot-test **MCP Services/Servers and `@Remote Agents (MCP / A2A)`** via a **4-Step Test Bench (`🔌`)** AND **expose via Governed MCP (`/api/v1/mcp`) Local Library Agents as well as `Mon Assistant`** under the 7 hardware security locks (including **Orthogonality Confinement by `SovereigntyTier C0..C3` `Lock V3`**), and design/evolve/document Business Packs via the **`packages/orcia-pack-builder`** system pack (`Principles D.4, I, J, L, M.1, M.2, M.4`, `Sections 3 & 4`).

### Story 11.1: Overhaul of `Mes Espaces` into 5 Sub-Tabs, 4-Level Produced Artifact Location Cascade, `ExternalEditRebaser` (`Lock V2`), DNA-Chain-Governed `workspace_exception_waivers` (`Lock V1`) & Pilot Workflow `sdlc/ticket-to-tech-spec`

As a Space Lead, Product Manager, or Tech Lead (`Marc UJ-5`, `Hélène UJ-1`, `Yanis UJ-3`),
I want to manage my Space across 5 clear sub-tabs (`Overview`, `Documents & Sources`, `Deliverables & Artifacts`, `Glossary & Business Rules`, `Members & Team`), classify my sources as `Read-Only` vs. `Read & Write (Target)`, waive once and for all a known local doc discrepancy as long as its `sha256` does not change while protecting inviolable Enterprise Directives (`Lock V1` + `AD-7`), protect as `🔒 HUMAN_AMENDED_EXTERNAL` any artifact section modified in Git/Confluence after publication (`Lock V2`), and run the Week-1 Pilot Workflow `sdlc/ticket-to-tech-spec`,
So that we always know exactly where every deliverable produced by ORCIA is stored, with zero validation fatigue on known discrepancies and zero overwriting of human edits made in the IDE (`Principles I & J`, `AD-3`, `AD-4`, `AD-5`, `AD-7`, `AD-11`, `AD-14`, `AD-19`, `AD-20`, `AD-21`).

**Acceptance Criteria:**

**Given** the **`Mes Espaces › [Active Space]`** screen structured into **5 sub-tabs** and the **`workspace_exception_waivers`** registry (`Lock V1`, `AD-11`) coupled with the recursive `dna_chain` CTE (`DIRECTIVE ➔ NORME ➔ MÉCANISME`, `AD-7`)
**When** the Space Lead configures sub-tab **`2. Documents & Sources`**, arbitrates a `[STALE_WARNING]` / `ONTOLOGY_CONFLICT` discrepancy with the **`[✓] Waive this discrepancy as long as the source does not change`** checkbox, or configures the **"Output & Location"** block of a step in `Mes Processus › Studio`
**Then**:
1. Every Space source is qualified by role (**`📚 REFERENCE`** vs. **`🛠️ ACTIVE`**) and access mode (**`👁️ Read-Only`** vs. **`✍️ Read & Write (Artifact Target)`**), with a **`📌 Default destination for Space deliverables`** selector (`ORCIA S3 CAS Internal Vault` by default or an external target source);
2. Any discrepancy waived on a local `NORM` (`3_WORKSPACE` / `3_TEAM`) is recorded in `workspace_exception_waivers` under `(workspace_id, source_uri, source_sha256, conflict_rule_id, expires_at)` and no longer blocks automatic `risk_or_exception_based` passage (`AD-11`) while `source_sha256` remains unchanged; by contrast, if `dna_chain` traces up to an `1_ENTERPRISE` `DIRECTIVE` marked `inviolable: true`, local waiving by a mere `TEAM_LEAD` is rejected (`HTTP 403 ERR_ENTERPRISE_DIRECTIVE_WAIVER_FORBIDDEN` — badge `🔒 Organizational Directive`) and requires `PLATFORM_ADMIN` or `SECOPS`;
3. When producing an artifact (notably via the **Week-1 Pilot Workflow `orcia://pack-sdlc/workflows/ticket-to-tech-spec`** in 3 steps: *1. Jira Ingestion + 1 Human Anchor + Tripartite Graph Traversal $\rightarrow$ 2. Technical Spec & Git AST Impact with `SovereigntyTier`-Confined Orthogonal Gate (`Lock V3`) $\rightarrow$ 3. 4-Block Briefing & Staged Publication*), the engine resolves its destination via the **4-level cascade**.

**Given** an artifact validated at a Gate and published to a target destination (`git://` or `confluence://`), then directly edited by a developer in Git or Confluence outside ORCIA (external `@v(N+1)`)
**When** a subsequent Run or Replay resolves this artifact and the user views sub-tab **`3. Deliverables & Artifacts`**
**Then**:
1. Any write to `local://` is confined to the Space's authorized root (`os.path.realpath`, rejecting `HTTP 403 ERR_PATH_TRAVERSAL_DENIED` on any `../`), any publication to a shared source acquires a **`ResourceLeasePort`** lease (`AD-4`), and each validated version receives an immutable `cas/<sha256>` digest in `SeaweedFS` plus a canonical URI `orcia://workspaces/<ws_slug>/artifacts/<type>/<slug>@v<N>` (`AD-5`);
2. **`ExternalEditRebaser` (`Lock V2`, `AD-3` / `AD-5`)** detects the `SHA-256` divergence with the external target, runs a section-by-section diff, imports the external version without ever overwriting it, automatically marks human-edited sections as **`chunk_approvals.status = HUMAN_AMENDED_EXTERNAL`** (inviolable by the downstream agent), and marks prior conflicting assumptions in `step_memlog_jsonb` as `[SUPERSEDED_BY_HUMAN_COMMIT]`
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 + SeaweedFS) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 11.2: Causal DNA Chain (`DIRECTIVE ➔ NORME ➔ MÉCANISME`), Tier 1b `Text-to-Starlark` Compiler (`starlark-pyo3` + `google-re2` $O(n)$ `< 2 ms`), Glossary Lifecycle (`✨ To Validate <= 15 FIFO`) & *In-Flow* Promotion (`Lock V4`)

As a Business Lead / Ontology Steward, Architect, or Team Lead (`Hélène UJ-1`, `Antoine UJ-2`, `Marc UJ-5`),
I want to structure my business rules along the causal chain `🛡️ DIRECTIVE ➔ 📏 NORM ➔ ⚙️ MECHANISM`, compile in 1 click a Norm expressed in plain language into a self-tested deterministic `Starlark` Gate mechanism (`PASS`/`FAIL` in `< 5 ms` at Design-Time via `starlark-pyo3` + `google-re2` $O(n)$, then `$0` LLM and `< 2 ms` at Run-Time), and populate the Glossary via 2-pass extraction (`$0` on `git push` + `Top-15` batch on MR/PR/Sync/Gate) and *In-Flow* promotion inside the 4-Block Briefing (`Lock V4`),
So that every governance rule is explainable end to end (from strategic *Why* to executable *How*) and verified in under `2 ms` with zero Run-Time LLM cost or admin chore (`Principle L`, `AD-7`, `AD-8`, `AD-9`, `AD-11`, `AD-19`, Component 16).

**Acceptance Criteria:**

**Given** the `ontology_concepts`, `ontology_axioms`, and `ontology_relations` tables enriched with `dna_stereotype` (`CONCEPT | DIRECTIVE | NORM | MECHANISM`), `mechanism_payload_jsonb`, and predicates `OPERATIONALIZES_DIRECTIVE` / `IMPLEMENTS_NORM` (`AD-7`), as well as the isolated adapter `StarlarkMechanismSandbox` (`packages/orcia-core/src/orcia_core/gates/_internal/starlark_sandbox.py` using `starlark-pyo3` `max_steps = 100,000` and **`google-re2` `max_mem = 8 MB`** in $O(n)$ linear time, `AD-9` Tier 1b)
**When** a user clicks **`⚡ Generate Gate Mechanism (Starlark)`** from a Glossary `Norm` (**Path A**) or types a plain-language rule in the assisted editor of `Mes Processus › Studio` (**Path B**)
**Then**:
1. `TextToStarlarkCompilerService.compile_from_natural_language()` generates in 1 LLM call a `GeneratedStarlarkMechanism` (`starlark_code`, `passing_test_payload`, `failing_test_payload`, `explanation_fr`), first validates both test payloads against `target_json_schema`, then immediately runs `StarlarkMechanismSandbox.evaluate_script()` in `< 5 ms` to prove that `passing_test_payload` yields `PASS` and `failing_test_payload` yields `FAIL` on `rule_id` (with 1 automatic *Self-Correction* loop on Starlark syntax error, non-RE2 regex, or assertion mismatch);
2. The UI displays the **`✓ Verified on test cases (PASS/FAIL in < 5 ms)`** badge, the human-readable explanation, and the **`✍️ Sign & Activate Gate`** button which seals the `sha256` in `mechanism_payload_jsonb`;
3. At Run-Time, the mechanism runs in **`< 2 ms` and `0` LLM tokens** (with `orcia_sys.emit_effect` confined solely to **Staged Actions** `step_executions.draft_artifact_jsonb`), and `CognitiveReviewBriefing` displays on 1 line the complete causal breadcrumb: `🛡️ [DIRECTIVE N1] ➔ 📏 [NORM N2/N3] ➔ ⚙️ Verified by: <script>.star`.

**Given** indexing of a source via `domain_events_outbox`, a `git push` / Merge Request opening, or passage of a Human Gate
**When** `OntologyExtractor` (`packages/orcia-core/ontology`) analyzes content and the reviewer opens the 4-Block Briefing or `Mes Espaces › Glossary & Business Rules › ✨ To Validate (N <= 15)`
**Then**:
1. **Pass 1 deterministic (`$0` LLM calls, the only pass allowed on a plain `git push`)**: extracts candidates via `tree-sitter` and `Docling`, deduplicates against `ontology_concepts`, and filters out previously dismissed digests (`REJECTED_CANDIDATE`);
2. **Pass 2 bounded LLM consolidation (1 single `simple €` batch call on the `Top-15` per source, triggered only on MR/PR, manual sync, or Gate passage)**: drafts the concise definition, detects any **`⚠️ ONTOLOGY_CONFLICT`**, caps the **`✨ To Validate (N)`** queue at **maximum `15` active candidates per Space** (with 30-day TTL purge of unpromoted `4_RUN_EPHEMERAL` entries), and displays the **`Top-3` L4 terms ($\ge 0.85$) as pre-checked boxes (`[✓] Promote to Space Glossary`) directly inside the 4-Block Review Briefing (`Lock V4`)**;
3. Any promotion or edit triggers the `ImpactSimulatorService` preview (*What-If*, `AD-7`) on conflict, transitions terms to `ACTIVE` in `3_WORKSPACE`, and immediately invalidates the `Mon Assistant` prompt Redis cache
**And** `lint-imports` passes with `0` violations (guaranteeing no `orcia_kernel` or `orcia_core.*.domain` module imports `starlark` or `re2`) and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 + Redis) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 11.3: Guided Declaration of MCP Services / Servers & `@Remote Agents (MCP / A2A)`, Governed MCP Exposure of Library Agents & `Mon Assistant` (`/api/v1/mcp`) and 4-Step Hot Test Bench (`🔌`)

As a Platform Administrator, Team Lead, or Agent Designer (`Karim UJ-9`, `Marc UJ-5`, `Yanis UJ-3`, `Lucas UJ-7`),
I want to declare a remote MCP server or `@Remote Agent (MCP / A2A)` and validate them via the 4-step Hot Test & Auto-Discovery Bench (`🔌`), AND expose in 1 click any Local Agent from my library (`catalog_items`) or `Mon Assistant` (`orcia://system/workflows/assistant-agent`) on ORCIA's Governed MCP Server (`/api/v1/mcp`),
So that we consume external tools without ever enabling a broken service in production AND our developers/external systems can invoke our agents and assistant from their IDEs (VS Code, Cursor, Claude Code, Antigravity) under our 7 hardware security locks (`Principles M.1, M.2 & M.4`, `AD-3`, `AD-5`, `AD-6`, `AD-12`, `AD-15`, `AD-19`, `AD-21`, Component 19 `remote-service-test-bench`).

**Acceptance Criteria:**

**Given** the **`+ Declare an MCP Service / Server`** modal (`Configuration › Connectors` or `Mes Agents › Tools`) and the **`+ New Agent › 🌐 Remote Agent (MCP / A2A)`** modal (`Mes Agents`)
**When** the user fills in the protocol (`MCP Streamable HTTP / SSE`, `OpenAPI 3.1 REST`, `A2A / Remote Agent`, or `WASM Sandbox`), URL, execution identity (`Passthrough` `AD-6` by default or write-only `<SecretField />` `AD-21`), classification (`C0–C2` vs. `C3`), and clicks **`🔌 Test Connection & Discover Capabilities`** (`POST /api/v1/settings/connectors/test-and-discover`)
**Then** the `@orcia/ui` **`remote-service-test-bench`** component executes and displays in real time the **4 verification steps**:
1. **`1. Network, TLS & Anti-SSRF`**: DNS/TLS validation and blocking of any non-explicitly-permitted private/loopback/cloud-metadata IP;
2. **`2. Authentication`**: secret validation via `SecretProviderPort`; if the service is configured in **`Passthrough` (`AD-6`)** mode and the administrator has not linked their own personal token, the step displays **`🟠 Waiting for user token (Passthrough)`** (with optional *Test with my personal token* button), **without blocking the `Enable` button** once steps 1 and 3 are green;
3. **`3. Automatic Contract Discovery`**: `tools/list` / `resources/list` call or reading the `Agent Card` / `openapi.json`, pre-populating the tool list with automatic classification **`👁️ Read-Only`** vs. **`✍️ Write -> Mandatory Staged Action (AD-3)`**;
4. **`4. 💬 Hot Quick Trial (Dry-Run)`**: execution of a read-only test call bounded by a **strict `5 s` timeout**, a **maximum response size of `1 MB`**, and traced in `audit_ledger` under `actor_type: ADMIN_CONNECTION_TEST` (`run_id: null`), displaying the returned JSON and FinOps metrics detected in `_meta.usage` / `X-Orcia-Usage`.

**Given** the **`🤖 Mes Agents`** screen (pinned `🤖 Space Assistant` card and `+ New Agent / Edit` cards/modal of `🤖 Local Agents` in `catalog_items`) and `GovernedMcpServerService` (`packages/orcia-core/src/orcia_core/orchestration/mcp_server.py`)
**When** an authorized Space Lead (`TEAM_LEAD`) or Designer toggles **`🔌 Expose via MCP`** on a Local Agent (choosing `👁️ Consultation & Analysis` or `✍️ Staged Governed Co-Piloting` regime) or on `🤖 Space Assistant`, and an external IDE client calls `/api/v1/mcp` (`/api/v1/mcp/spaces/{ws_slug}` or `/api/v1/mcp/agents/{agent_slug}`)
**Then**:
1. **Dynamic `tools/list` & `prompts/list` filtered by `PermissionGuard` (`AD-21`)**: the MCP server dynamically exposes **`assistant.ask`**, **`agent.invoke`**, **`agent.list_exposed`**, plus a dedicated tool **`agent.<agent_slug>`** for each Space agent marked `mcp_exposed: true` on which the caller holds the **`execute`** verb;
2. **Strict enforcement of the 7 Hardware Security Locks (`Principle M.4`)**:
   - **Scoped Auth & `< 10 ms` Revocation**: validation of `pat_mcp_*` token (hashed `SHA-256`, scoped to authorized `workspace_ids` and capabilities) or OAuth 2.1 PKCE;
   - **Mandatory `Passthrough` Identity (`AD-6`)**: execution of the agent/assistant and its connectors (`git://`, `jira://`, `confluence://`) with the caller's personal `user_passthrough_credentials` tokens and *Permission Broker* trigger on `401/403`;
   - **Intellectual Property Protection (`execute` $\neq$ `read`, `AD-21`)**: a caller holding `execute` without `read` (`READ_SOURCE`) can invoke the agent via MCP but can never read its `system_prompt` (Layers 1 to 4), its `SecretRef`s (`NFR-SEC-4`), or excerpts `[S1]` from restricted sources (`[S1 · 🔒 Restricted source]`);
   - **Traversal of `🔒 AssistantHarness` & `PiiReversibleScrubber` (`AD-15`, `Story 4.2`)**: confinement of MCP input into delimited Layer 5, PII/Secrets scan prior to any Cloud LLM call, and `< 5 ms` anti-phantom-citation check;
   - **Sanctuarization of Human Anchors (`AD-3`) & Observer Mode (`AD-4`)**: `HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED` rejection on any `human_authored_required: true` section and `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection for any `READ_ONLY_OBSERVER`;
   - **External Mutations in `Action Staged` Only (`AD-4`, `AD-5`, `AD-11`)**: zero direct writes to Jira/Git/Confluence outside `step_executions.draft_artifact_jsonb` submitted to Gate;
   - **FinOps Quotas (`_meta.usage`), Redis Rate-Limiting & Immutable Audit (`AD-12`, `Story 6.1`)**: return of `CallToolResult._meta.usage`, charging against Space quota, **`💻 Called via MCP (IDE)`** badge in history and `📊 FinOps`, and immutable write to `audit_ledger` (`actor_type: MCP_IDE_CLIENT`)
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 + Redis + MCP server/client) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 11.4: System Business Pack `packages/orcia-pack-builder` — Creation, *What-If* Evolution, Certification of `Starlark` Rules (Tier 1b `< 2 ms`) & Sandboxed Tools (Tier 2) and Space-to-Pack Promotion (Processes 1 to 4)

As a Business Architect, Tech Lead, or Platform Engineer (`Antoine UJ-2`, `Yanis UJ-3`, `Karim UJ-9`),
I want the pre-installed system pack `packages/orcia-pack-builder` bundling 4 specialized agents and 4 governed processes to create a new Business Pack (`packages/orcia-pack-{pack_slug}/`), simulate the impact of an evolution (*What-If*), compile and certify its business validation rules in Tier 1b `Starlark` (`< 2 ms` via `starlark-pyo3` + `google-re2` $O(n)$) or its heavy tools in Tier 2 Sandbox, and promote an asset from a Space to a shared Pack,
So that ORCIA can expand to new verticals (Finance, Legal, HR, Retail, Ops) without ever compiling third-party tools to WASI and with the same `AD-20` and `AD-9` isolation rigor as the SDLC pack (`Sections 3 & 4.1..4.3`, `AD-7`, `AD-9`, `AD-19`, `AD-20`).

**Acceptance Criteria:**

**Given** the Python package `packages/orcia-pack-builder` registered via `orcia.packs` `entry_points` (`AD-20`) and activatable in a "Studio" Space
**When** a designer launches one of the **first 4 governed processes** of the pack (guided by `@Architecte-Métier-Pack`, `@Ingénieur-Prompt-et-Workflow`, `@Certificateur-Sécurité-et-Sandbox`, and `@Rédacteur-Documentation-Orcia`)
**Then**:
1. **Process 1 (`create-business-pack`)**: requires a `✍️ Violet Human Anchor` of business intent, structures the base glossary's `DIRECTIVE ➔ NORME ➔ MÉCANISME` causal chain (`AD-7`), human profiles, agents, and processes, generates the full directory tree under **`packages/orcia-pack-{pack_slug}/`** (with `0` writes in `packages/orcia-kernel` or `packages/orcia-core`, verified by `lint-imports`), and validates the `pack.yaml` manifest in Tier 1a Sandbox (`< 5 s`) as well as `.star` business rules in Tier 1b (`starlark-pyo3` + `google-re2` `< 2 ms`) before publishing;
2. **Process 2 (`evolve-business-pack`)**: runs `ImpactSimulatorService` (*What-If*, `AD-7`) to identify all Spaces and Processes impacted by the new `@vX.Y.Z` version without ever altering `run-lock.json` manifests of in-flight runs;
3. **Process 3 (`certify-pack-tool`)**: prioritizes certifying deterministic business rules via `StarlarkMechanismSandbox` (**Tier 1b `starlark-pyo3` + `google-re2` $O(n)$ `< 2 ms`** over `passing_test_payload` / `failing_test_payload` vectors), or runs TDD tests and security audit of a heavy tool in **`sandbox-runner` Tier 2** (`TIER_2_CONTAINER`, `gVisor/Podman rootless --network=none < 60 s`, `AD-9`);
4. **Process 4 (`export-from-workspace-to-pack`)**: scrubs any Space-specific reference or secret and promotes a battle-tested agent, process, norm, or Starlark mechanism to a new Business Pack revision
**And** `lint-imports` passes with `0` violations and unit (`pytest`) and integration (`testcontainers` PG18 + SeaweedFS) tests cover $\ge 90\%$ of `packages/orcia-pack-builder` (`AD-17`, `AD-19`, `AD-20`).

### Story 11.5: Process 5 `generate-and-attach-help`, `validate_help_article` Deterministic Validator (Tier 1 `< 5 s`) & Hot Attachment / Git Export

As a Product Owner, Tech Lead, or Pack Creator (`Hélène UJ-1`, `Yanis UJ-3`, `Antoine UJ-2`),
I want to run Process 5 (`generate-and-attach-help`) of `orcia-pack-builder` to automatically author in French and English `HelpArticle` cards, validate them in `< 5 s` via the Deterministic Gate `validate_help_article`, and hot-attach them in `< 100 ms` to Column `❓` (`340px`), the `Aide` menu, `⌘K` search, and `REFERENCE` RAG (while exporting the `.md` file to Git),
So that no new feature or Business Pack is ever shipped without up-to-date contextual help (`Principle D.4`, `Section 4.4`, `AD-5`, `AD-9`, `AD-18`, `AD-19`, `AD-20`).

**Acceptance Criteria:**

**Given** the `orcia://pack-builder/workflows/generate-and-attach-help` workflow launched either manually with human review (`Action Staged`) or automatically upon Pack/Process publication event under `AUTONOMOUS_CONTRACT` (`AD-18`)
**When** step 2 (`@Rédacteur-Documentation-Orcia`) generates the bilingual (`fr`/`en`) Markdown article with declarative YAML frontmatter (`id`, `version`, `bound_routes`, `pack_id`, `roles_allowed`, `glossary_terms`, `related_workflows`) and submits it to step 3 (**Deterministic Gate `validate_help_article` in Tier 1 Sandbox `< 5 s`**)
**Then** `validate_help_article` automatically verifies:
1. That every route in `bound_routes` exists in the TanStack Router tree or Pack manifest;
2. That no non-existent UI component in `@orcia/ui` is referenced and that the 3 mandatory sections (`## 1. À quoi sert cet écran ?`, `## 2. Comment faire (Pas-à-pas)`, `## 3. Questions fréquentes & Dépannage` or their `en` equivalents) as well as `#` anchors are present;
3. That `glossary_terms` align with the Glossary and **zero secrets or tokens** appear in the text (`0` leaks).

**Given** a `HelpArticle` that has passed the Deterministic Gate (and Agentic Gate / Human Review depending on regime)
**When** step 4 executes hot attachment
**Then** the article is atomically persisted in `catalog_items` (`item_type = "HELP_ARTICLE"`) + `cas/<sha256>` (`SeaweedFS`), its `halfvec(1024)` + `tsvector` vector is indexed with `authority_role = "REFERENCE"`, the Redis `help:route:*` cache is invalidated for immediate display in `< 100 ms` in Column `❓` (`340px`), and the `.md` file is exported to `docs/help/{fr,en}/` or `packages/orcia-pack-{slug}/help/{fr,en}/`
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 + Redis + SeaweedFS) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).
