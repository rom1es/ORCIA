## Epic 8: Post-Day-0 Settings Hub (`/settings/*`), 6-Verb Enterprise Governance (`RBAC/ABAC`), Abstract Cognitive Routing (`simple|medium|complex|auto` & Effort), Advanced Visual Studio (`Layers`, `Contract`, `Pre-Prompt`) & Durable Initialization Wizards

Enable Platform Administrators (`Karim UJ-9`), SecOps Engineers (`Sophie UJ-6`), BU Directors (`Claire UJ-8`), and Team Leads / Tech Leads (`Marc UJ-5`, `Yanis UJ-3`) to administer ORCIA after Day 0 without redeployment via the **Settings Hub (`/settings/{iam,connectors,ai-models,packs,workflows,audit}`)** protected by optimistic concurrency (`ETag`/`If-Match` `412`) and write-only secret contract (`SecretInput`/`SecretStatus`), apply a hierarchical **6-verb RBAC/ABAC permission model (`create, read, update, delete, execute, grant`)** distinguishing usage (`execute`) from secret reading (`read`) with bounded delegation (`grant`), abstract LLM models into **Cognitive Tiers (`simple €, medium €€, complex €€€, auto ⚡`)** and **Effort levels** with deterministic replayable escalation under DBOS, enrich the **Visual Workflow Studio** (5 lifecycle tabs, published version immutability, `AI Pre-Prompt`, `Workflow Contract`, `Triggers`, `▷ Test`, **`LAYERS · N`** inspector, and per-step connector least privilege), and onboard any new team with zero blank pages via **3 DBOS Durable Initialization Wizards (`/wizards/*`)**.

### Story 8.1: Hierarchical 6-Verb RBAC/ABAC Permission Model (`create, read, update, delete, execute, grant`), Bounded Delegation & Anti-Lockout Invariants

As a SecOps Engineer, Platform Administrator, or Team Lead (`Sophie UJ-6`, `Karim UJ-9`, `Marc UJ-5`),
I want to evaluate all permissions against a 6-atomic-verb hierarchical matrix (`create, read, update, delete, execute, grant`) across the `Organization -> BU -> Team -> Workspace -> Pack -> Resource -> Action` tree, allow a `TEAM_LEAD` holding the `grant` verb to locally delegate a subset of their rights without privilege escalation, and prevent any accidental administrative lockout,
So that a contributor or agent can run (`execute`) a connector, AI model, or workflow without ever reading (`read`) its secrets, unauthorized resources remain passively discoverable (`🔒 Unauthorized` + access request), and the last administrator or IdP can never be disabled (`FR-27`, `AD-6`, `AD-19`, `AD-21`, `NFR-SEC-3`).

**Acceptance Criteria:**

**Given** the Alembic migration creating/extending hierarchical permission tables (`role_permission_grants` with `scope_path`, `verb IN ('create','read','update','delete','execute','grant')`, plus preparatory columns `effect DEFAULT 'ALLOW'`, `inheritance_block DEFAULT FALSE`, `conditions_jsonb DEFAULT '{}'`, and `hidden_when_unauthorized DEFAULT FALSE` for `ACTION_ITEM-8.1..8.3`)
**When** the *Permission Broker* (`packages/orcia-core/permissions`) evaluates an access or execution request on a resource
**Then** a subject holding `execute` without `read` can invoke the resource via `ConnectorInvoker` / `LLMPort` but is denied (`HTTP 403`) any read access to secret parameters or detailed configuration
**And** if the subject holds neither `read` nor `execute`, the API returns passive discovery public metadata (`locked: true`, `reason: "MISSING_PERMISSION"`, *Request access* button emitting `AccessRequested` in `domain_events_outbox`), unless `hidden_when_unauthorized: true` in which case the API returns `HTTP 404` (`AD-21`).

**Given** a local lead (`TEAM_LEAD` or `BU_DIRECTOR`) holding the `grant` verb on their scope or an administrator modifying access in `/settings/iam`
**When** they delegate a role/right to a member or Service Principal **OR** attempt to remove the last active `PLATFORM_ADMIN` / disable the last active authentication method
**Then** the engine enforces the confinement invariant $\text{Delegated rights} \subseteq \text{Held rights}$ (rejecting any escalation with `HTTP 403 ERR_GRANT_ESCALATION_FORBIDDEN`), rejects any lockout attempt with `HTTP 422 ERR_ADMIN_LOCKOUT_PREVENTED`, and publishes every grant/revocation to `domain_events_outbox` (`PermissionGranted`, `PermissionRevoked`, `SettingsChanged`) consumed by `audit_ledger`
**And** any revocation of a Service Principal or `execute` right takes effect no later than the **next `@DBOS.step` boundary** of in-flight runs (`AD-21`)
**And** `lint-imports` passes with `0` violations and unit (`pytest` + `hypothesis` on the inheritance tree and `grant` confinement invariant) and integration (`testcontainers` PG18) tests cover $\ge 90\%$ of the module (`AD-17`, `AD-19`).

### Story 8.2: Cognitive Abstraction of LLM Models (`simple, medium, complex, auto`), Effort Levels (`default, fast, balanced, deep`), Hierarchical Budgets & DBOS Deterministic Escalation (`PROC-01`)

As an AI Architect, BU Director, or Workflow Designer (`Karim UJ-9`, `Claire UJ-8`, `Yanis UJ-3`),
I want workflow steps to reference only abstract cognitive tiers (`simple €, medium €€, complex €€€, auto ⚡`) and effort levels (`default, fast, balanced, deep`) mapped per Workspace in `/settings/ai-models` to physical LiteLLM providers/models, with deterministic automatic escalation in `auto` mode and `HTTP 409` protection of models pinned by active runs,
So that we can hot-swap AI models or providers without editing any workflow, automatically optimize FinOps costs via the `auto` tier without breaking DBOS replay determinism, and uphold Model Orthogonality (`FR-19`, `FR-24`, `AD-10`, `AD-12`, `AD-19`, `AD-21`, `PROC-01`).

**Acceptance Criteria:**

**Given** the Alembic migration creating `workspace_llm_tier_mappings` (associating per `scope_id` each `InferenceTier: simple | medium | complex | auto` and `effort` level `default | fast | balanced | deep` to a `LiteLLM` provider/model, `secret_ref`, inference parameters, token budget, and fallback order) and `inference_attempts`
**When** a `@DBOS.step` executes an LLM call with `inference_tier: auto` (or an explicit tier, default `medium`)
**Then** the cognitive router resolves the Workspace's active mapping, verifies that the **Model Orthogonality (`AD-10`)** invariant between Executor Agent and Evaluator Agent holds, starts in `auto` mode on the `simple` tier, and—only if the *Deterministic Gate* (JSON/Pydantic schema or Sandbox assertion) fails—escalates to `medium` then `complex` while recording each attempt as an idempotent sub-step in `inference_attempts` (ensuring a DBOS replay after crash does not re-execute already-attempted tiers) (`AD-21`).

**Given** an administrator in `/settings/ai-models` lowering a hierarchical budget cap (`GLOBAL -> BU -> TEAM -> WORKSPACE`) or attempting to delete a physical model currently pinned in the `run-lock.json` of an active *Workflow Run*
**When** the request is submitted to the API
**Then** any budget reduction applies immediately on the **next expensive LLM call** without retroactively failing already-validated steps, whereas deletion of a pinned model is rejected with `HTTP 409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS` returning the list of active runs and explicit **Drain** (block new runs) or **Force** (`PLATFORM_ADMIN` only) options
**And** per **`PROC-01`**, a real end-to-end *Workflow Run* traverses the API (`instantiation -> execution with auto tier -> pause -> restart -> resume`) with `0` simulated content and $\ge 90\%$ coverage (`AD-17`, `AD-19`, `AD-21`).

### Story 8.3: Versioned Settings Foundation (`platform_settings`, `ETag`/`If-Match` `412`), Write-Only Secret Contract (`SecretInput`/`SecretStatus`), `/settings/*` Shell, `<PermissionGuard>` / `<SecretField>` Primitives & Outbox Replay Console

As a Platform Administrator or SecOps Engineer (`Karim UJ-9`, `Sophie UJ-6`),
I want the versioned relational `platform_settings` foundation protected by `ETag`/`If-Match` (`HTTP 412`), the write-only secret contract (`SecretInput`/`SecretStatus`) paired with `<SecretField />`, the `/settings/{iam,connectors,ai-models,packs,workflows,audit}` shell guarded by `<PermissionGuard />`, and an `/settings/audit` console enabling bounded (`--dry-run`) Outbox event replay,
So that all post-Day-0 configuration is versioned without concurrent edit conflicts, no secret can ever leak or be overwritten by its visual mask, and the Outbox backlog is safely governable (`AD-6`, `AD-12`, `AD-19`, `AD-21`, `NFR-SEC-4`).

**Acceptance Criteria:**

**Given** the Alembic migration creating `platform_settings` (`id` UUIDv7, `scope_level`, `scope_id`, `category`, `key`, `value_jsonb` without secrets, nullable `secret_ref` UUIDv7, `version`, `etag`, `updated_at`, `updated_by`) and the Pydantic v2 schemas `SecretInput` (`action: "keep" | "set" | "clear"`) and `SecretStatus` (`configured`, `fingerprint: "sha256:<8-hex salted by resource_id>"`, `updated_at`, `updated_by`) in `apps/api/src/orcia_api/schemas/settings.py`
**When** a client calls `PATCH /api/v1/settings/...`
**Then** the API requires the `If-Match` header (`HTTP 428 ERR_PRECONDITION_REQUIRED` if missing, `HTTP 412 ERR_SETTINGS_VERSION_CONFLICT` if stale), rejects any `READ_ONLY_OBSERVER` with `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`, applies `SecretInput` via `SecretProviderPort` without ever returning the secret value, and emits exactly one `SettingsChanged` event in `domain_events_outbox`
**And** the **canary secret test (`DEC-SEC-01`)** proves that the secret value never appears in any API response, `structlog` log, or in `platform_settings`, `domain_events_outbox`, `audit_ledger`, `step_executions`, or `dbos.*` (`NFR-SEC-4`, `AD-21`).

**Given** the TanStack Router tree `/settings/{iam,connectors,ai-models,packs,workflows,audit}` and the `@orcia/ui` components **`<PermissionGuard />`** and **`<SecretField />`**
**When** a user visits `/settings/*` or triggers a replay from `/settings/audit` (`POST /api/v1/admin/outbox/replays`)
**Then** every route checks permissions in `beforeLoad`, `<SecretField />` renders only the `sha256` fingerprint and *Replace* / *Clear* actions (never pre-filling `••••••••`), and the Outbox replay endpoint caps the batch at $\le 500$ events, targets a declared idempotent consumer, and defaults to `dry_run: true`
**And** `lint-imports` passes with `0` violations, the `@orcia/api-client` OpenAPI SDK is regenerated at `0-diff`, and unit (`pytest`, `Vitest`), contract (`schemathesis`), and integration (`testcontainers` PG18) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`, `AD-21`).

### Story 8.4: Connector Hub (`/settings/connectors`), DBOS Fail-Fast Connection Test, Ingestion Guards (`C0–C3`, PII Arbitration, `0 char` OCR Linter) & RAG Reciprocity Test

As a Team Lead, Product Owner, or SecOps Engineer (`Marc UJ-5`, `Hélène UJ-1`, `Sophie UJ-6`),
I want to administer data source instances per scope in `/settings/connectors` with DBOS fail-fast connectivity testing, enforce `C0–C2` vs. `C3` classification on document ingestion, automatic PII detection with a human arbitration modal, immediate rejection of empty scanned PDFs (`0 char`), and 1-click verification of RAG reciprocity with mandatory citation,
So that no misconfigured source, unauthorized `C3` document, un-arbitrated personal data, or empty PDF shell ever pollutes the Tripartite Graph or agent prompts (`FR-10`, `FR-16`, `FR-17`, `AD-5`, `AD-8`, `AD-10`, `AD-19`, `AD-21`).

**Acceptance Criteria:**

**Given** the `/settings/connectors` screen (accompanied by the 5-step `<GuidanceDrawer />`) and a connector registered in `orcia.connectors` (`git://`, `jira://`, `confluence://`, `db://`, `nexus://`, `s3://`, `mcp://`)
**When** an authorized user creates or updates an instance in `workspace_datasources` via `<SecretField />` and clicks **`Test connection`** (`POST /api/v1/settings/connectors/{id}/test-connection`)
**Then** a short-timeout (`< 5 s`) healthcheck `@DBOS.step` verifies authentication and actual scope against the target system, persists status (`HEALTHY` / `DEGRADED` / `UNREACHABLE`), and returns an actionable RFC 9457 diagnostic on failure (`AD-21`).

**Given** a user uploading or syncing a document into a Workspace RAG source
**When** the ingestion pipeline pre-analyzes the file
**Then**:
1. **Mandatory security classification**: the user must classify the source as `C0–C2 (Internal / Standard)` or `C3 (Confidential Restricted — requiring a C3-cleared Workspace)`;
2. **Empty-shell linter (`0 char` OCR fail-fast)**: any scanned PDF or document whose text extraction yields `0` usable characters is immediately rejected with `HTTP 422 ERR_EMPTY_OR_UNREADABLE_DOCUMENT` prior to any vectorization;
3. **PII guard with Human Arbitration**: if the scanner detects personal data (emails, SSN/NIR, phone numbers, IBANs), indexing pauses and displays a human arbitration modal offering **3 explicit choices**: *Pseudonymize before indexing* (via `PiiReversibleScrubber`), *Index as-is (audited waiver in `audit_ledger`)*, or *Cancel import*;
4. **1-click RAG Reciprocity Test (*"Verify it answers"*)**: once indexed, a button triggers a control micro-query on the document and verifies that the agent returns a response explicitly citing the document's URI and chunk (`AD-8`, `AD-21`)
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`) and integration (`testcontainers` PG18 + SeaweedFS) tests cover $\ge 90\%$ of the module (`AD-17`, `AD-19`).

### Story 8.5: Enriched Visual Workflow Studio (5 Lifecycle Tabs, `Pre-Prompt`/`Contract`/`Triggers`/`Test` Governance Bar, `LAYERS · N` Inspector, Least-Privilege Connector) & Pack Registry (`/settings/packs`)

As an Architect, Tech Lead, or Product Manager (`Antoine UJ-2`, `Yanis UJ-3`, `Hélène UJ-1`),
I want to manage my workflows in a Studio structured into 5 lifecycle tabs (`Published`, `Drafts`, `Trash`, `Active Executions`, `Paused on Arbitration`) where editing a published version automatically creates a draft branch (`vX.Y.Z-draft`), configure in the top bar the `AI Pre-Prompt`, `Workflow Contract` (typed parameters `p_1..p_n` + mandatory Markdown sections), `Triggers`, and `▷ Test` sandbox, inspect and toggle on the fly the sub-layers of a macro-step via the **`LAYERS · N`** popover, restrict each connector to `Read` vs. `Write` per step, and enable Business Packs per scope in `/settings/packs`,
So that Workflow Studio provides complete industrial governance from design through dry-run testing (*What-If*) without ever compromising immutability of production versions (`FR-1`, `FR-11`, `FR-14`, `FR-26`, `FR-30`, `AD-2`, `AD-5`, `AD-18`, `AD-19`, `AD-20`, `AD-21`).

**Acceptance Criteria:**

**Given** the Workflows Hub (`/studio` and `/settings/workflows`) structured into **5 tabs with real-time counters** (`Published`, `Drafts`, `Trash`, `Active Executions`, `Paused on Arbitration`)
**When** a user clicks **`Edit`** on a workflow in `PUBLISHED` state (e.g., `v1.0.0`)
**Then** version `v1.0.0` remains strictly immutable for existing `run-lock.json` manifests and the system automatically creates an editable `v1.1.0-draft` revision in the `@xyflow/react` Canvas (`AD-14`, `AD-21`).

**Given** a workflow opened in the `/studio/$workflowId` visual editor
**When** the designer uses the **Top Governance Bar (`<WorkflowTopGovernanceBar />`)**, graph nodes, and **`<LayersInspectorPopover />` (`LAYERS · N`)** popover
**Then**:
1. **`AI Pre-Prompt`**: allows editing the workflow's global system instructions, pinned by `SHA-256` digest in `run-lock.json`;
2. **`Workflow Contract`**: defines typed input parameters (`p_1..p_n`, linked to Ontology concepts) and the list of mandatory Markdown output sections (automatically checked by a structural *Deterministic Gate*);
3. **`▷ Test` (*What-If* Dry-Run)**: dynamically generates a test form from the `Workflow Contract` and launches an isolated simulation execution with zero external writes;
4. **Bimodal distinction & Per-step Least Privilege**: each node visually distinguishes a `Program Executor` (deterministic) from an `Agent Executor` (`InferenceTier` and `Effort` selectors), renders Gates on edges, and constrains each connector attached to the step to **`Read` (`READ_ONLY`)** or **`Write` (`READ_WRITE_STAGED`)** mode;
5. **`LAYERS · N` Inspector on macro-steps (`SUB_WORKFLOW`)**: displays sub-layers grouped into 3 zones (*1. Inputs & Context*, *2. Capabilities & Reasoning*, *3. Deliverables & Pre-Gates*), and allows reordering, deleting, or toggling the eye icon `👁️` (`enabled: false`), which marks the sub-step `SKIPPED` in the DBOS checkpoint without breaking the graph (`AD-21`).

**Given** the `/settings/packs` screen listing Business Packs discovered via `entry_points` (`AD-20`, e.g., `orcia-pack-sdlc`)
**When** an administrator activates, configures (via the JSON Schema exposed by the pack), or deactivates a pack on a scope (`GLOBAL | BU | TEAM | WORKSPACE`)
**Then** disabling a pack used by active runs is protected by `HTTP 409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS` (*Drain* / *Force*), an uninstalled pack still referenced in the database displays in `ORPHANED` status without crashing startup, and unit (`pytest`, `Vitest`), integration (`testcontainers` PG18), and E2E (`Playwright`) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`, `AD-20`, `AD-21`).

### Story 8.6: Role-Guided Initialization Journeys (3 DBOS Durable Wizards `wizard_sessions`), Pre-Populated Demo Space (*Zero Empty-State*) & End-to-End Validation

As a New Administrator, SDLC Tech Lead, or Business Manager (`Karim UJ-9`, `Yanis UJ-3`, `Hélène UJ-1`),
I want to be guided when creating or configuring a space by one of 3 DBOS Durable Wizards tailored to my Human Profile (`Tech Lead SDLC`, `Business/Ops Manager`, `Platform/SecOps Admin`) with automatic progress saving (`wizard_sessions`), fail-fast testing at every step, and a pre-populated Demo Space option (*Zero Empty-State*),
So that any team can configure its sources, AI tiers, and Gate policies and launch its first validated Workflow Run in under 10 minutes without ever facing a blank page or losing progress upon interruption (`FR-28`, `AD-2`, `AD-16`, `AD-19`, `AD-21`).

**Acceptance Criteria:**

**Given** the Alembic migration creating `wizard_sessions` (`id` UUIDv7, `wizard_type IN ('sdlc_tech_lead', 'ops_manager', 'secops_admin')`, `user_id`, `scope_id`, `current_step_index`, `state_jsonb`, `dbos_workflow_id`, `status`) and the `/wizards/$wizardType` route
**When** a user starts an initialization Wizard, closes their browser at step 3 of 5, and then signs back in
**Then** the DBOS durable workflow restores the exact `wizard_sessions` state at step 3 (storing only `secret_ref`s via `SecretProviderPort`), enables 1-click testing of each configured connector or model before advancing, and executes at the final step a RAG reciprocity micro-query proving the space is operational (`AD-16`, `AD-21`).

**Given** a new user selecting **"Start with the Pre-Populated Demo Space (*Zero Empty-State*)"**
**When** the idempotent seeder (`packages/orcia-core/bootstrap/seeder.py`) provisions the demo space
**Then** the user immediately enters a pre-wired Workspace with a reference ontology, an indexed document corpus, a published workflow ready to test in Studio or Cockpit, and `0` plaintext secrets
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`), integration (`testcontainers` PG18 + Redis + SeaweedFS testing Wizard interruption recovery), and E2E (`Playwright`) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`, `AD-21`).
