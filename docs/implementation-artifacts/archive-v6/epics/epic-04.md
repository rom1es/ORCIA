## Epic 4: Tri-Modal Gates Pipeline, Chunked Cognitive Validation & Execution Ecosystem (Jira Actions, Sandbox & IDE MCP)

Enable Tech Leads, SecOps, Developers, and Auditors (`Yanis UJ-3`, `Marc UJ-5`, `Sophie UJ-6`, `Arthur UJ-10`) to validate each step via the chain of *Deterministic Gates* in an *out-of-process bimodal isolated Sandbox* (`AD-9`, `AD-19`, `Q3: 3A`, `Q5`: Tier 1 `wasmtime-py < 5s / 256MB` for pure rules and Tier 2 isolated container `gVisor/Rootless < 60s / 1024MB` networkless for linters, compilers, and TDD tests `UJ-12`, without Rust in the MVP), *Agentic Gates* with *Model Orthogonality*, reversible PII pseudonymization (`PiiReversibleScrubber`), and a 5-lens DAG (including `fact_verification` and Step $N$ vs. Step 1 cross-check), and *Adaptive Human Gates* (`mandatory_full`, `risk_or_exception_based`, `sampling`) equipped with the *Review Briefing (4 blocks)*, *Chunked Validation*, and the anti-*Rubber-Stamping* guard (`< 15s`); while executing in a governed way (in Gate-validated *Staged* mode) creation, modification, and *Jira workflow transitions* (+ receiving `jira:issue_updated` Webhooks) and querying ORCIA from their IDE via the *Governed MCP Server (`/api/v1/mcp`)*.

### Story 4.1: Out-of-Process Tier 1 Isolated Deterministic Sandbox (`wasmtime-py < 5 s`, Networkless), Pattern Drift Detection & `init-existing-project` / `init-skill` System Workflows

As a Tech Lead or SecOps Engineer (`Marc UJ-5`, `Sophie UJ-6`),
I want to run fast Deterministic Gates and pure Skills via `orcia_kernel.ports.SandboxPort` by out-of-process delegation to the `sandbox-runner` service (isolated MCP/subprocess protocol, Tier 1 `wasmtime-py 27.0.0`, `< 5 s`, `256 MB`, `0` network, without Rust in the MVP per `Q5`), automatically detect any Pattern Drift relative to `ARCHITECTURE-SPINE.md`, and certify projects/skills via `init-existing-project` and `init-skill`,
So that no generated code or validation script can compromise the orchestration worker, exfiltrate data, or introduce unauthorized dependencies or architectural patterns (`FR-17`, `FR-28`, `AD-9`, `AD-19`, `M8`, `Q3: 3A`, `Q5`, `NFR-SEC-1`).

**Acceptance Criteria:**

**Given** the Alembic migration creating `gate_evaluations`, as well as the `orcia_kernel.ports.SandboxPort` delegating out-of-process to the Tier 1 sandbox runner (`infra/sandbox/`, WebAssembly runtime `wasmtime-py 27.0.0`, `Q3: 3A`, `Q5`)
**When** a fast *Deterministic Gate* or pure *Skill* (`sandbox_tier: TIER_1_WASM`) executes at the end of a Step
**Then** the `sandbox-runner` subprocess/service runs without root privileges, with zero network access, an ephemeral read-only filesystem (except `64 MB` in-memory `/tmp`), a `256 MB` RAM ceiling, and a hard `5,000 ms` timeout (`AD-9`, `NFR-SEC-1`)
**And** it verifies (1) the *Artifact Template* JSON/YAML schema, (2) formal *Ontology* axioms, and (3) **Pattern Drift** static analysis rules (rejecting any library or pattern absent from the reference `ARCHITECTURE-SPINE.md`, `FR-17`), then publishes `GateEvaluated` to `domain_events_outbox` (`AD-19`).

**Given** an existing project (*Brownfield*) or a new *Skill* submitted to the Catalog
**When** the user runs `orcia://system/bootstrap/init-existing-project` or `init-skill` (`FR-28`, `AD-16`)
**Then** `init-existing-project` scans the `git://` repository to generate and obtain a signature on an initial `ARCHITECTURE-SPINE.md` (`[ADOPTED]`) serving as the anti-*Pattern Drift* baseline, and `init-skill` refuses to publish any *Skill* failing Sandbox isolation constraints (`< 5,000 ms`, `0` network calls)
**And** `lint-imports` passes with `0` violations and unit and integration tests (including network and memory escape tests on the out-of-process sandbox) cover $\ge 90\%$ of `packages/orcia-core/gates` (`AD-17`, `AD-19`).

**Given** `Story 3.2f` delivered (Amendment A2)
**When** a *Deterministic Gate* is executed
**Then** it is invoked as a `SKILL` executor from the `orcia.step_executors` registry, and its failures are classified in the `orcia_kernel.errors` taxonomy (timeout → `UpstreamTimeoutError`, isolation violation → `PolicyDeniedError`) so that `ConnectorInvoker` retries only transient errors (`AD-12`).

### Story 4.1a: Phase E — Out-of-Process Tier 2 Bimodal Sandbox (Isolated Container `gVisor/Rootless`, `< 60 s`, `1024 MB`, `--network=none`) & Separation of the 5 Deployment Roles (`Docling` Isolation)

As a SecOps Engineer or SRE (`Sophie UJ-6`, `Karim UJ-9/UJ-12`),
I want to complement the Tier 1 WASM Sandbox (`< 5 s`) with an out-of-process Tier 2 runner in an isolated networkless ephemeral container (`gVisor runsc` in Kubernetes / `Podman/Docker rootless --network=none --read-only --pids-limit=64 --memory=1024m`, `< 60 s`, without Rust per `Q5`) and configure the single backend container image to run under 5 distinct operational roles (`api`, `worker-orchestration`, `worker-indexing` isolating `Docling 2.91`, `trigger-dispatcher`, `sandbox-runner`),
So that linters, compilers, and `pytest`/`vitest` unit test suites in the TDD auto-remediation loop (`Red -> Green`, `UJ-12`) run within a realistic, hermetic budget, and `Docling`'s heavy CPU/RAM consumption never degrades API or orchestration worker latency (`FR-17`, `FR-29`, `AD-9`, `AD-18`, `AD-19`, `P5`, `M8`, `M9`, `Q3: 3A`, `Q5`).

**Acceptance Criteria:**

**Given** a *Deterministic Gate* or TDD reproduction/fix step (`UJ-12`) declaring `sandbox_tier: TIER_2_CONTAINER`
**When** the out-of-process `sandbox-runner` service (`ContainerSandboxRunner`) launches execution over the read-only mounted CAS snapshot (`SeaweedFS`)
**Then** the container runs with `--network=none`, `--read-only`, `--tmpfs /tmp:rw,noexec,nosuid,size=256m`, `--memory=1024m`, `--cpus=2.0`, `--pids-limit=64`, and a strict `60,000 ms` hard timeout (`AD-9`, `P5`, with no dependency on host Kubernetes `user namespaces` or Rust binary in the MVP `Q5`)
**And** it supports running `pytest`, `ruff`, `mypy`, `tsc`, and `vitest` to verify that a unit test reproducing a bug fails before fix (`Red`) and passes at `100 %` after fix (`Green`).

**Given** the packaging configuration `apps/worker/pyproject.toml` (with optional extra `orcia-worker[indexing]` for `docling 2.91.0`) and `infra/docker/docker-compose.yml` (`M9`, `AD-19`)
**When** the platform is deployed
**Then** the same container image runs in **5 separated roles** via startup command and extras: (1) `api` (FastAPI REST + SSE), (2) `worker-orchestration` (DBOS Transact, without loading `Docling`), (3) `worker-indexing` (Dramatiq + `Docling` + `tree-sitter`), (4) `trigger-dispatcher` (Webhooks, Log Sink, Cron), and (5) `sandbox-runner` (Wasmtime Tier 1 & gVisor/Podman Tier 2)
**And** `lint-imports` verifies that `apps/api` and orchestration code never import `docling`, with network/filesystem isolation integration tests covering $\ge 90\%$.

### Story 4.2: Agentic Gates with Model Orthogonality, Reversible PII Pseudonymization (`PiiReversibleScrubber`) & 5-Lens DAG (including `fact_verification`)

As a SecOps Engineer or Architect (`Sophie UJ-6`, `Antoine UJ-2`, `Arthur UJ-10`),
I want an Agentic Gate to mandatorily route evaluation to a distinct model family from the executor (without its Chain-of-Thought), reversibly pseudonymize PII before any Cloud call, and execute the 4 audit lenses in parallel (including `fact_verification` and Step 1 Cross-Check) followed by the synthesis lens,
So that LLM self-sycophancy bias, inter-step telephone-game drift, and factual hallucinations are neutralized at the source (`FR-18`, `AD-10`, `NFR-SEC-2`).

**Acceptance Criteria:**

**Given** an *Agentic Gate* triggered after a step executed by a model from family $F_{\text{exec}}$ (e.g., `anthropic/claude-*`)
**When** `ModelRouterService` (LiteLLM) prepares invocation of the *Evaluator Agent*
**Then** it enforces by construction that `evaluator_model_family != executor_model_family` (e.g., `google/gemini-*` or `openai/gpt-*`, raising a blocking error if violated), and completely strips the executor's internal *Chain-of-Thought* (`FR-18`, `AD-10`)
**And** it routes data classified as sensitive by the Ontology exclusively to local models (Ollama/vLLM) and applies on the fly the **`PiiReversibleScrubber` (`anonymize_pii_reversible: true`)** filter, replacing personal data or secrets with deterministic tokens stored in Redis for the duration of `run_id` and locally re-hydrating them upon return (`NFR-SEC-2`).

**Given** the candidate artifact sent to the *Agentic Gate*
**When** the Gate engine executes the **Evaluation Lens DAG (`AD-10`)**
**Then** it runs in parallel without cross-visibility the **4 Independent Lenses**:
1. *Lens 1 — Step 1 Cross-Alignment*: verifies that the Step $N$ artifact does not contradict any requirement or invariant of the `PRD` (Step 1) or `Architecture` (Step 2).
2. *Lens 2 — Atomic Fact Verification (`fact_verification`)*: decomposes the artifact into atomic factual assertions, checks each against the *Ontology (N1..N4)* and pinned *KBs* with a confidence score (`0..1`), and blocks any assertion below the configured threshold.
3. *Lens 3 — Adversarial Attack & Edge-Cases*.
4. *Lens 4 — Domain & Security Compliance*.
**And** *Lens 5 — Synthesis & Structure* (`after`) consolidates `lens_findings_jsonb`, incorporates `step_memlog_jsonb`, computes `agentic_score`, structures the **4-Block Review Briefing** in `gate_evaluations.briefing_4blocks_jsonb`, and publishes `GateEvaluated` to `domain_events_outbox` (`AD-19`)
**And** `lint-imports` passes with `0` violations and unit (`pytest` on orthogonality, CoT stripping, and `PiiReversibleScrubber`), integration (`testcontainers` PG18 + Redis), and `DeterministicCassetteLLM` tests cover $\ge 90\%$ of the module (`AD-17`, `AD-19`).

**Given** `Story 3.2f` delivered and action `DEC-SEC-01` (linked to `SEC-03`) (Amendment A2)
**When** an *Agentic Gate* calls a model via LiteLLM with a canary secret injected into the provider configuration
**Then** the call passes through `ConnectorInvoker` (transient retries, `Retry-After`, `AD-12` budget), the provider key is a `SecretRef` resolved by `SecretProviderPort` (removing the hardcoded default `sk-orcia-local` from `bootstrap/_internal/litellm_adapter.py:L31`), and the **canary secret test** verifies the canary's absence in `dbos.*`, `audit_ledger`, `domain_events_outbox`, `step_executions`, and masked structlog logs (`NFR-SEC-4`).

### Story 4.3: Adaptive Human Gates, 4-Block Review Briefing (`review-briefing-grid`), Chunked Validation (`chunk-validation-card`) & Anti-Rubber-Stamping Guard (`< 15 s`)

As a Business Reviewer, Tech Lead, or SecOps (`Hélène UJ-1`, `Nadia UJ-4`, `Sophie UJ-6`),
I want to inspect at the top of every artifact the 4-Block Review Briefing, validate or amend the artifact section by section (*Chunked Validation*), benefit from the 3 Adaptive Gate policies, and be protected against Rubber-Stamping (`< 15 s`),
So that the blind-approval rate stays strictly $< 5\%$ while automating passage of low-risk fully compliant steps (`FR-6`, `FR-19`, `AD-11`, `AD-19`, `UX-DR4`, `UX-DR5`, `UX-DR10`).

**Acceptance Criteria:**

**Given** the Alembic migration creating `chunk_approvals`, as well as module **🛡️ 5. Gates & Permissions** (`g g`, `apps/web/src/features/gates/`) allowing configuration of a *Human Gate*'s policy (`mandatory_full`, `risk_or_exception_based`, `sampling`)
**When** a step reaches a *Human Gate* configured as `risk_or_exception_based`
**Then** the Gate passes automatically if and only if `deterministic_status == PASS` **AND** `agentic_score >= 0.85` **AND** `ontology_conflicts == 0` **AND** `stale_warnings == 0` (and no section carries `human_authored_required: true`); otherwise, or in `20 %` of cases in `sampling` mode, it requires human intervention (`FR-19`, `AD-11`).

**Given** a human reviewer opening in the **Canvas** a step submitted to a *Human Gate* (or an artifact $> 1,500$ words / $> 3$ sections)
**When** the validation view renders
**Then** it displays at the top the $2 \times 2$ **`Cognitive Review Briefing` (`review-briefing-grid`, `UX-DR4`)** (*1. Executive Summary*, *2. Key Elements & Cross-Step Check*, *3. Decisions Made*, *4. Assumptions Retained* framed in amber `#D97706` until inspected), followed by **`Chunked Validation Card` (`chunk-validation-card`, `UX-DR5`)** cards navigable via `Alt + ↑ / ↓` with 3 actions per section (*Approve section*, *Co-edit* with signature in `human_anchor_signatures`, or *Challenge / Rewind upstream*), **with no "Approve all in 1 click" button** until all mandatory sections are `APPROVED` (`FR-6`)
**And** if the reviewer submits an approval on a $> 1,000$-word artifact in under `15 seconds` of active reading, the **`Anti-Rubber-Stamping Guard` (`UX-DR10`)** modal requires explicit confirmation of the assumptions and records `fast_approval_warning: true` (`AD-11`)
**And** `lint-imports` passes with `0` violations and unit (`pytest`, `Vitest`), integration (`testcontainers` PG18), and E2E (`Playwright`) tests cover $\ge 90\%$ of these components and rules (`AD-17`, `AD-19`).

### Story 4.4: Gate-Staged Multi-Project Jira Actions & Workflow Transitions (+ `jira:issue_updated` Webhooks) & Governed MCP Server (`/api/v1/mcp` for IDE)

As a Tech Lead, Developer, or Architect (`Yanis UJ-3`, `Lucas UJ-7`, `Arthur UJ-10`),
I want agents to query the multiple Jira projects attached to the Workspace via live JQL, prepare Jira issue creations/updates/transitions (routing to the appropriate Jira project by alias/component) in *Staged* mode subject to Gates, wake a Run on `jira:issue_updated` Webhook, and expose ORCIA's Governed MCP Server (`/api/v1/mcp`) to my IDE (VS Code, Cursor, Claude Code, Antigravity),
So that Jira workflows across the solution's various projects advance automatically and safely as soon as a Gate is passed and developers access ORCIA's governed context directly from their code editor (`FR-24`, `AD-5`, `AD-6`, `AD-19`, `AR-7`).

**Acceptance Criteria:**

**Given** a *Step* using the **Jira (`jira://`)** connector/Skill in *Passthrough* mode (OAuth 2.0 3LO / PAT) in a Workspace attaching one or more dedicated Jira projects (e.g., `jira:product`, `jira:secops`)
**When** the *Executor Agent* proposes creating an issue (`create_issue` selecting the target `project_key` among the Workspace's projects), updating/commenting on it (`update_issue`, `add_comment`), or advancing its Jira workflow (`transition_issue`)
**Then** the connector first queries `GET /rest/api/3/issue/{key}/transitions` on the relevant project to validate that the target transition is legal and that all required fields of the transition screen are supplied, then records the operation as a **Staged Action** in `step_executions.draft_artifact_jsonb` (displayed as a reviewable card in *Chunked Validation* `UX-DR5`)
**And** the write or transition call to Jira REST API v3 is executed only upon actual passage of the step's **Gate** (`AD-5`, `AD-11`), automatically recording the `run-lock.json` provenance link in the Jira issue.

**Given** a paused *Workflow Run* waiting for resolution of an issue in one of the linked Jira projects (`UJ-3`), or a developer connected from their external IDE (VS Code, Cursor, Claude Code, Antigravity)
**When** Jira emits the `jira:issue_updated` Webhook (status transitioned to `Done`) **OR** the IDE calls the **Governed MCP Server `/api/v1/mcp`** (`AR-7`)
**Then** the Jira Webhook notifies the team in `< 500 ms` via `domain_events_outbox` / SSE to trigger targeted *Replay* (`FR-16`), and the `/api/v1/mcp` server exposes in *Passthrough* mode tools for querying the *Ontology (N1..N4)*, multi-source *KB*, *Catalog*, and *Blackboard* while materially blocking any write to `human_authored_required: true` sections (`AD-3`, `AD-6`, `FR-24`)
**And** `lint-imports` passes with `0` violations and unit, contract, and integration (`testcontainers` PG18 + Redis) tests cover $\ge 90\%$ of the staged multi-project Jira actions connector, Webhook receiver, and `/api/v1/mcp` server (`AD-17`, `AD-19`).

**Given** `Story 3.2e` delivered and action `DEC-ACC-01` (Amendment A2)
**When** an agent prepares a *Staged* Jira action or an access denial triggers the *Permission Broker*
**Then** Jira is a `ConnectorPort` adapter in the `orcia-pack-sdlc` pack (`invoke(action, payload, idempotency_key)` via `ConnectorInvoker`), access requests pass through `AccessRequestChannelPort` with the generic `request_url` column (new *Expand* revision + SQL backfill, then *Contract* of `jira_request_url`), and the MCP server remains out-of-process (`Q3 = 3A`, `NFR-EXT-1`).
