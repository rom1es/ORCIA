# ORCIA Architecture Audit: Decoupling, Extensibility & Enterprise Maturity

> **Role**: Principal Architect, adversarial review ("Blind Hunter").
> **Audited code version**: `fb7d460` (stories 3.2a, 3.2s, and 3.2b delivered), on 28/10/2026.
> **Method**: Code reading, pattern searches, live import of `orcia_core.orchestration` in `.venv`, `lint-imports` (3 contracts respected), reading migrations `0001` to `0012`.
> **Convention**: All `file:Lnn` references are relative to `packages/orcia-core/src/orcia_core/` unless noted otherwise.

> [!NOTE]
> Several terms from the specification **do not exist in the codebase**: "Sanctum", Spec-Kit, and DBOS-specific locks. I note this each time rather than assuming.

---

## 1. Isolation Between the Platform and the SDLC Domain

### Decoupling Score: **2 / 5**

| What Works (✅) | What Is Problematic (❌) |
|---|---|
| `orcia_kernel` depends on no framework. Its ports are generic (`LLMPort`, `ObjectStoragePort`, `OutboxRelayPort`, `SandboxPort`, `BlackboardPort`, `ClockPort`). | SDLC vocabulary is present **in the kernel**, in **the workflow model**, in **its validator**, and in **the execution engine**. |
| `import-linter` enforces 3 contracts (layers, no cycles, framework-free kernel): **0 violations**. | Connector schemes are **closed lists**, copied in 5 places in the code and in 4 database `CHECK` constraints. |
| `entry_points` plugins bootstrapped (`orcia.uri_resolvers`, `orcia.llm_gateways`). | Importing `orcia_core.orchestration` loads **the BMAD adapter** and the **Permission Broker wired to Jira**. |
| `domain_events_outbox` Outbox and `OutboxRelayPort` independent of the engine (Q2 = 2A). | The engine still executes **simulated steps**, with hardcoded SDLC demo strings. |

### 1.1 Business Vocabulary Leaks, with Evidence

| # | Severity | Location | Observed Leak |
|---|---|---|---|
| L1 | 🔴 | `packages/orcia-kernel/src/orcia_kernel/enums.py:L54-L61` | `MemlogMarkerType` contains `BUG_CODE_SUSPECTED` and `DOC_OBSOLETE_SUSPECTED`: SDLC vocabulary **in the universal kernel**. |
| L2 | 🔴 | `orchestration/models.py:L22` | `WorkflowEngineeringMode = Literal["standard", "brownfield_bootstrap"]`: a software engineering mode in the generic workflow model. |
| L3 | 🔴 | `orchestration/models.py:L71-L73` | `WorkflowStepSpec.declares_intention`, `writes_code`, `reverse_doc_from_code`: SDLC attributes on **every step**, regardless of domain. Exposed in the API (`apps/api/.../routers/orchestration.py:L92-L94`). |
| L4 | 🔴 | `orchestration/yaml_validator.py:L158-L185` | The FR-13 "intention → code" rule and the restriction to `brownfield_bootstrap` mode are **hardcoded in the Core validator**. |
| L5 | 🔴 | `orchestration/engine.py:L258-L275` | Execution produces a dummy deliverable (`"artifact"`, `"adr"`, `"report"`). In background task mode, it injects `` `Divergence … Confluence (seuil 500€) et git://core-engine (seuil 350€)` ``. |
| L6 | 🔴 | `orchestration/engine.py:L349-L370`, `L380-L388` | `_build_fast_path_markers` builds `BUG_CODE_SUSPECTED` and `DOC_OBSOLETE_SUSPECTED` markers. `run_background_fast_path_audit` defaults to `` `Confluence v12 … vs Codebase git://` ``. |
| L7 | 🟠 | `orchestration/seeds.py:L29-L158` | `claims-engineering-delivery` demo workflows (with `git://`, `confluence://`, `jira_key`) placed in the domain package. Used by `build_default_orchestration_setup_service`. |
| L8 | 🟠 | `rag/__init__.py:L49-L95` | Demo data (`ws-claims-alpha`, `ds-jira-claims`, `git://claims/core-engine`) in the RAG domain's `__init__`. |
| L9 | 🟠 | `rag/models.py:L11-L15`, `L57`, `L155` | Closed indexing modes (`CODE_AST_GRAPH`, `UNIFIED_JIRA`, `AST_SYMBOL`), `source_scheme` restricted to `confluence`, `jira`, `git`, and `db`, and `[BUG_CODE_SUSPECTED]` marker. |
| L10 | 🟠 | `permissions/broker.py:L202-L209` and migration `0004:L72` (`jira_request_url TEXT NOT NULL`) | The access request flow **must go through Jira** (`jira://IAM/...`). |
| L11 | 🟡 | `catalog/models.py:L16` (`CatalogSourceFormat = "ORCIA" \| "BMAD_PACK"`) and `catalog/bmad_adapter.py` | The BMAD format (`SKILL.md`, `steps/*.md`) is part of the Core catalog. |

> The words `commit` and `branch` present in `orchestration` and `blackboard` refer to **database commits** and **snapshot branches**: these are legitimate technical terms, not leaks.

### 1.2 Can a Non-SDLC Process Be Executed Without Any Developer Tooling?

**Not today.** Three pieces of evidence:

1. **What the import loads**: `import orcia_core.orchestration` loads 43 modules, including `orcia_core.catalog.bmad_adapter`, `orcia_core.permissions.broker` (wired to Jira), and `orcia_core.ontology`.
2. **The model**: an invoice reconciliation workflow would still carry the `writes_code`, `declares_intention`, and `mode` fields (L2, L3). It would pass the FR-13 validator, but remain semantically polluted.
3. **Execution**: no `AGENT` or `SKILL` step actually calls an agent or a tool. `engine.py` simulates the deliverable (L5), and the DBOS durable step writes a hardcoded payload (`orchestration/_internal/dbos_engine.py:L231-L251`: `{"engine": "dbos-transact-pg18"}`). **No process, SDLC or otherwise, actually executes end-to-end.**

### 1.3 Strong Couplings

| Type | Evidence |
|---|---|
| **Closed list of schemes copied in 5 places** | `catalog/cas_resolver.py:L24` (`ALLOWED_SCHEMES`), `catalog/models.py:L14`, `permissions/models.py:L23`, `permissions/broker_models.py:L16`, `rag/models.py:L57` |
| **Rigid database schema** | `CHECK (scheme IN ('git','jira','confluence','db','nexus'))` in `0002:L98`, `0002:L174`, `0004:L25`, `0004:L61`; `jira_issue_key` and `justifying_jira_key` columns (`0009:L41`, `L59`); `code_graph_edges` table (`0008:L78`) |
| **Closed and duplicated step types** | `WorkflowStepType` defined in both `orcia_kernel/enums.py:L14` **and** `orchestration/models.py:L23` (`AGENT`, `SKILL`, `SUB_WORKFLOW`, `POST_ACTION_VERIFICATION`), with an `if step_type == "SUB_WORKFLOW"` in `engine.py:L223` |
| **Global process state** | `orchestration/_internal/dbos_engine.py:L26-L32` (`_ACTIVE_ENGINE` global) and `L105` (call to **private API** `DBOS._recover_pending_workflows()`) |
| **Two engines in parallel** | `DurableOrchestrationEngine` (`engine.py:L119`, simulated) and `DbosDurableWorkflowEngine` (`_internal/dbos_engine.py`). Neither is wired into `apps/api/src/orcia_api/dependencies.py`. |

---

## 2. Extensibility and Connectors

### 2.1 Today's Cost of Adding a Connector (Example: `sap://`)

| Mandatory Step | File | Note |
|---|---|---|
| 1. Add `sap` to `ALLOWED_SCHEMES` | `catalog/cas_resolver.py:L24` | Otherwise `parse_federated_uri` rejects the URI (`L41`) |
| 2-5. Add `sap` to the 4 other `Literal` types | `catalog/models.py`, `permissions/models.py`, `permissions/broker_models.py`, `rag/models.py` | 4 modifications to the **Core** |
| 6. New migration modifying 4 `CHECK` constraints | `infra/migrations/versions/0013_*` | Expand → Contract schema |
| 7. Declare an `orcia.uri_resolvers` plugin | Plugin's `pyproject.toml` | ⚠️ The current descriptor (`bootstrap/plugin_registry.py`, `UriSchemePluginDescriptor`) contains **only metadata** (`scheme`, `description`). There is **no fetch, action, or healthcheck contract**. |
| 8. Implement actual fetching | — | **Impossible without modifying the Core**: `FederatedUriResolver` only knows how to read back manually registered payloads (`register_upstream_payload`, `cas_resolver.py:L193`). The plugin registry **is not wired** to the resolver. |
| 9. Add a non-Jira access request flow | `permissions/broker.py` | Hardcoded for Jira |

**Summary**: roughly 7 Core files and 1 migration to modify, without even getting real execution. **The half-day target is out of reach**, and adding a connector breaks the principle "the Core does not change when adding an extension".

### 2.2 What Already Facilitates Extensions

| Building Block | Location | What It Provides | Maturity |
|---|---|---|---|
| `LLMPort` and `orcia.llm_gateways` plugins | `orcia_kernel/ports.py:L73`, `bootstrap/plugin_registry.py` | Swap LLM provider without touching the Core | 🟢 Working |
| `OutboxRelayPort` and `DomainEvent` | `orcia_kernel/ports.py:L136`, `orcia_kernel/events.py` | Connectors subscribe to events (`StepCompleted`, `GateEvaluated`…) without touching the engine | 🟢 Working; relay with `SKIP LOCKED` (`_internal/outbox_repository.py:L65-L86`) |
| `ObjectStoragePort` and SHA-256 digest storage | `orcia_kernel/ports.py:L106`, `catalog/cas_resolver.py` | Universal, immutable, digest-verified binary input/output format | 🟢 |
| Version pinning (`run-lock.json`) | `orchestration/run_lock_service.py` | Every external resource is pinned by its digest: a run is reproducible regardless of vertical | 🟢 |
| Workflow-as-Code, `input_mapping`, and `output_mapping` | `orchestration/models.py`, `yaml_loader.py` | Declarative input-output contract between steps | 🟡 Generic, but polluted by L2 and L3 |
| `SUB_WORKFLOW` (depth ≤ 3) | `engine.py:L223` | Reuse a process from one vertical in another | 🟡 |
| Idempotency via `SetWorkflowID` | `_internal/dbos_engine.py:L178-L181` | No duplicate triggers (webhook, cron) | 🟢 Engine-side |
| Triggers (`WEBHOOK`, `CRON`, `LOG_SINK_ALERT`) and `webhook_secret_vault_ref` | `orchestration/models.py:L24`, `L255-L264` | Start a process via an external event; secret **passed by reference** | 🟡 Model only |
| `SandboxPort` | `orcia_kernel/ports.py:L175` | Isolated execution of deterministic checks, regardless of domain | 🟡 Port only |
| 4-level Ontology | `ontology/` | **Major asset for Legal and Finance**: business vocabulary, synonyms, axioms per vertical | 🟢 |
| Multi-audience document templates | `orchestration/template_compiler.py` | Markdown deliverables for humans, JSON Schema for agents, in any domain | 🟢 |
| RFC 9457 Errors (`OrciaDomainError`) | `orcia_kernel/errors.py:L155` | Uniform, translated error envelope | 🟢 HTTP-side only (see §3.1) |
| Passthrough and per-user encrypted vault | `permissions/crypto.py:L121` (`PassthroughVaultCipher`, AES-256-GCM) | Connector acts under the user's identity | 🟢 |
| `import-linter` contracts | `pyproject.toml:L72-L103` | Boundaries enforced in CI | 🟢 |
| OpenTelemetry and `trace_id` | `observability/` | End-to-end call traceability | 🟡 |

### 2.3 What Prevents Adding a Connector in Under Half a Day
1. No **connector port** with a behavioral contract (fetch, action, health, capabilities, error mapping).
2. Schemes as **closed lists**, duplicated and frozen in the database (§1.3).
3. Plugin registry **used only to describe** connectors, without being wired up.
4. **Closed step types**: impossible to add an `HTTP_ACTION` or `HUMAN_TASK` type via a plugin.
5. No **error classification**, nor a shared retry mechanism (§3.1).
6. The access request flow is **hardwired to Jira**.
7. No **conformance test kit** to provide to connector authors.

---

## 3. Cross-Cutting Questions

### 3.1 Errors and Retries: Distinguishing a Transient Outage from a Business Error

**What the code does today: nothing distinguishes them.**
- `orcia_kernel/errors.py` only defines **business or HTTP** errors (`ValidationDomainError`, `ScopeAccessDeniedError`…). There is no `Transient…` class, nor any notion of `retry_after` or "retriable error".
- `bootstrap/_internal/litellm_adapter.py:L82`, `L91`: `raise_for_status()` lets the raw `httpx` error propagate. A 429 response or timeout is not recognized as such.
- `_internal/dbos_engine.py:L231`: `@DBOS.step()` is used **without any retry parameter**. The `max_agent_retries` field exists (`L144`) but is wired to no mechanism.
- Each connector would therefore have to rewrite its own retry logic, which is exactly what this audit aims to avoid.

**Recommendation**:
1. In `orcia_kernel`, a **shared error taxonomy**:
   - `TransientInfraError(retry_after_s: float | None)`, with subclasses `RateLimitedError` and `UpstreamTimeoutError`;
   - `FunctionalConnectorError(code, retriable=False)`;
   - `PolicyDeniedError` (for the Permission Broker);
   - `PermanentInfraError`.
2. A **shared `ConnectorInvoker`**, executed as a durable DBOS step. It alone handles:
   - retries solely on `TransientInfraError` (exponential backoff with jitter, honoring `Retry-After`);
   - the idempotency key `(run_id, step_key, attempt)`;
   - a **per-connector circuit breaker**;
   - a retry budget linked to AD-12;
   - transitioning to `FAILED`, then to human arbitration or fallback, on `FunctionalConnectorError`.
3. The connector simply **maps** its exceptions (HTTP 429, 503, SAP business codes) to this taxonomy in 20 to 40 lines. Conformance tests verify this conversion.

### 3.2 Secrets: Separated from Process Descriptors, and Leak-Free in Audit?

| Aspect | Status | Evidence |
|---|---|---|
| Secrets read from files (`_FILE`) | ✅ | `config.py:L81-L94` |
| User credentials encrypted (AES-256-GCM, per-user derived key) | ✅ | `permissions/crypto.py:L121-L160` |
| Webhook secret passed **by reference** (`*_vault_ref`) | ✅ | `orchestration/models.py:L264` |
| Secret value **hardcoded** as a default value | ❌ | `bootstrap/_internal/litellm_adapter.py:L31` (`api_key="sk-orcia-local"`) |
| `SecretRef` type and `SecretProviderPort` (Vault, KMS) | ❌ Missing | The `SEC-03` `action_item` is still open |
| Secret masking in logs (structlog) | ❌ No masking processor | `observability/logging.py:L153-L157` |
| Outbox and audit content control (field allowlist) | ❌ Free-form `payload_jsonb` | `0012_story_3_2c_domain_events_outbox.py` |
| DBOS system tables | ⚠️ DBOS **stores step and workflow arguments and results** in its system tables. A secret passed as a step argument would remain there unchecked. These are not ORCIA's append-only audit tables, but they are equally persistent. | `_internal/dbos_engine.py:L254-L262` (`run_id`, `steps` as arguments) |
| Personal data pseudonymization (`PiiReversibleScrubber`) | ⏳ Planned in Story 4.2, absent from code | — |
| Connector mTLS | ❌ Not planned | — |

**Answer**: separation is **partial**. YAML descriptors do not contain plaintext secrets (`vault_ref` references), yet **nothing technically guarantees** that no secret leaks.

**Recommendation**:
1. A `SecretRef` type in `orcia_kernel`, **non-serializable** (masked `__repr__`, forbidden `__reduce__`), and a `SecretProviderPort` port (Vault, Infisical, or KMS; mTLS certificates provided in memory).
2. Rule: **only `SecretRef`s flow between steps**. The secret is resolved inside `ConnectorInvoker`, at call time, and never returned.
3. A structlog masking processor, plus a **field allowlist** (Pydantic schema per `event_type`) for the outbox and `audit_ledger`.
4. A **"canary secret" test** in CI: inject a canary value, execute a run, and verify it appears in no table (`dbos.*`, `audit_ledger`, `domain_events_outbox`, `step_executions`) and in no log.
5. Remove the hardcoded default value in `LiteLLMAdapter`.

### 3.3 Memory and Context: Dependency on Local Markdown or Not?

- **"Sanctum" does not exist in the codebase**, and no wake-up hydration relies on local files.
- **Current hydration**: `JitStepHydrator` (`orchestration/engine.py:L34-L95`) populates `resolved_inputs` from **Blackboard JSON snapshots** (`artifact_payload`, `content_type="application/json"`, `blackboard/store.py:L83`) and collects declared URIs. Persistent context is therefore **JSON in the database**, not Markdown.
- **Markdown appears in only two places**: BMAD pack imports (`catalog/bmad_adapter.py:L84-L125`) and templates. Both are acceptable, provided BMAD is moved out of the Core (§4).
- **Limitations**:
  - no `ContextSourcePort`: URIs are **collected, but their content is not fetched**;
  - a PDF can only enter via RAG indexing (Docling, worker-side), not as a direct step input;
  - the only vector store is pgvector, with no port allowing it to be swapped;
  - indexing regimes are closed and SDLC-oriented (L9).

**Recommendation**: a `ContextSourcePort` (`fetch(uri) -> ContextItem{content_type, cas_sha256, text|bytes|json, metadata}`), wired to the connector registry, with three implementations (JSON, CAS, and document), and a `VectorStorePort` (pgvector by default). Indexing regimes become plugins (`orcia.indexers`).

### 3.4 Concurrency: Two Processes on the Same Resource

- **DBOS does not provide a cross-workflow resource lock.** What it guarantees:
  - unique execution per workflow ID;
  - replayable steps with memoization of their result;
  - concurrency-limited queues.

  The question "how do DBOS locks prevent deadlocks" therefore starts from a false premise.
- **In the codebase today**:
  - ✅ the outbox relay uses `FOR UPDATE SKIP LOCKED`, with no deadlocks or bottlenecks (`_internal/outbox_repository.py:L86`);
  - ⚠️ the only other locks are **in-memory** `threading.Lock`s (`catalog/cas_resolver.py:L117`, `L143`, `L189`), ineffective across multiple processes;
  - ❌ no mechanism for a **shared resource** (same Jira issue, same invoice, API quota, "shared agent");
  - ❌ the claim lock (AD-4) is not yet implemented (Story 5.1);
  - ⚠️ logical deadlock risks exist by construction: a parent workflow waiting (`DBOS.recv`) for a child waiting on the parent, or nested sub-workflows contending for a resource.
- **A "shared agent" is stateless**: there is no mutual exclusion to manage, only a **rate and quota limit**.

**Recommendation**:
1. A PostgreSQL-backed `ResourceLeasePort`: a `resource_leases(resource_key, holder_run_id, fencing_token, expires_at)` table with time-bounded leases and a **fencing token** verified by the connector at write time. **Never** hold a PostgreSQL lock during a human pause or between two steps (if needed, `pg_advisory_xact_lock` inside a short transaction only).
2. **Per-resource-class DBOS queues** (`concurrency` and rate limiter) to serialize or cap without a global bottleneck.
3. **Deadlock-prevention rules**:
   - acquire resources in canonical order (sorted `resource_key`);
   - timeout on every `recv` and every lease;
   - forbid cyclic waits between a parent and its children (checked by the validator);
   - monitor runs stuck beyond a given duration.
4. A per-connector and per-workspace quota in `ConnectorInvoker`, wired to AD-12 FinOps circuit breakers.

---

## 4. Coupling Risks and Refactoring Plan

### 4.1 Risk Matrix

| ID | Risk | Likelihood | Impact | Criticality |
|---|---|---|---|---|
| K1 | SDLC vocabulary in the kernel, model, validator, and engine (L1 to L6) | Certain | High: blocks non-IT verticals | 🔴 |
| K2 | Closed schemes copied in 5 code locations and 4 database constraints | Certain | High: cost and risk per connector | 🔴 |
| K3 | No real step execution; two engines; hardcoded DBOS step; private DBOS API; global state | Certain | Critical: platform executes nothing real | 🔴 |
| K4 | No error taxonomy or shared retry | High | High: inconsistent retries, costs | 🔴 |
| K5 | Secrets: no `SecretRef`, no masking, unchecked DBOS persistence | Medium | Critical: compliance, leak | 🟠 |
| K6 | BMAD, Jira (broker), and code-oriented RAG embedded in Core | Certain | Medium | 🟠 |
| K7 | No lease or fencing on shared resources | Medium | High: concurrent writes | 🟠 |
| K8 | No `ContextSourcePort` or `VectorStorePort` | Medium | Medium | 🟡 |
| K9 | Demo data in domain `__init__`s and `seeds` | Certain | Low to medium | 🟡 |

### 4.2 Action Plan by Priority

| Priority | Action | Resolves | Effort | Verifiable Exit Criterion |
|---|---|---|---|---|
| **P0-1** | **Extract the SDLC pack** into `packages/orcia-pack-sdlc`: `writes_code` and equivalents become generic step `tags` or `policies`; the FR-13 rule becomes an `orcia.workflow_policies` plugin; `WorkflowEngineeringMode` is removed from Core; memlog markers become **namespaced strings** (`sdlc.bug_code_suspected`) validated by a registry; engine demo strings are removed | K1, K6 | 3 to 4 d | New `import-linter` contract: `orcia_kernel` and `orcia_core` never import `orcia_pack_sdlc`. `grep -riE "writes_code\|BUG_CODE\|brownfield\|confluence\|git://" orcia_kernel orcia_core/orchestration` returns nothing. |
| **P0-2** | **A single connector interface (`ConnectorPort`)**: `capabilities()`, `fetch(uri)`, `invoke(action, payload, idempotency_key)`, `health()`, `map_error(exc)`; an `orcia.connectors` registry wired to `FederatedUriResolver`; scheme = string validated by the registry, with a **single source of truth**; DB `CHECK`s replaced by a `connector_schemes` table and a foreign key (Expand → Contract migration); conformance test kit | K2 | 4 to 5 d | A dummy `sap://` connector added **without modifying any Core file**, in under 150 lines, passing the conformance kit |
| **P0-3** | **Real execution**: `orcia.step_executors` step executor registry (`AGENT`, `SKILL`, `SUB_WORKFLOW`, `HUMAN_TASK`, `HTTP_ACTION`); DBOS step calls the executor; removal of the simulated engine; removal of `_ACTIVE_ENGINE` and `DBOS._recover_pending_workflows()` (assembly via DI and DBOS config); wired into `dependencies.py` | K3 | 4 to 5 d | Real end-to-end run via API, restart survival, 0 simulated payloads |
| **P0-4** | **Error taxonomy and `ConnectorInvoker`**: retries on transient errors only, `Retry-After`, circuit breaker, idempotency, AD-12 budget | K4 | 2 d | Tests: 429 → retries then success; functional error → 0 retries and arbitration; circuit breaker opens after N failures |
| **P1-1** | **Secrets**: non-serializable `SecretRef`, `SecretProviderPort` (SEC-03), structlog masking, allowlist for outbox and audit, **canary secret test**, removal of hardcoded default | K5 | 2 to 3 d | Canary secret appears in no table and no log |
| **P1-2** | **Access request flow**: `AccessRequestChannelPort` (Jira becomes an adapter, with ServiceNow and email optional); `jira_request_url` column replaced by generic `request_url` (Expand → Contract migration) | K6 | 1 to 2 d | Broker tested with a dummy channel, without Jira |
| **P1-3** | **Resource leases**: `ResourceLeasePort` (PostgreSQL lease and fencing), per-resource-class DBOS queues, canonical acquisition order, timeouts, detection of cyclic parent-child waits | K7 | 2 to 3 d | Concurrency test (2 workflows on same resource): 0 deadlocks, 0 concurrent writes |
| **P1-4** | **Generic context**: `ContextSourcePort` (JSON, CAS, document) and `VectorStorePort`; indexing regimes as `orcia.indexers` plugins (code and Jira regimes move to the SDLC pack) | K8, K6 | 2 to 3 d | A step receives a PDF and a JSON payload as typed inputs |
| **P2-1** | **Demo data**: `rag/__init__` and `orchestration/seeds.py` moved to `bootstrap` or test fixtures | K9 | 0.5 d | No demo data in domain packages |
| **P2-2** | **Proof on a vertical**: "Invoice Reconciliation" (Finance) workflow with a dummy ERP connector, executed in CI **with the SDLC pack uninstalled** | All | 1 to 2 d | `core-without-sdlc` CI job green |

### 4.3 Where to Place This Work in the Plan
- **P0-1 through P0-4** must land **before Story 3.3** (Assistant) and before Epic 7 (autonomy). They are the foundations for all upcoming features. Proposal: an intercalated story **`3.2e` "Core and SDLC pack separation, unified connector interface, real step execution"**. `3.2c` (outbox) is already in place.
- **P1-x**: as `action_items`, tied to `4.1` and `4.2` (sandbox, PII), `5.1` (claiming and locks), and `SEC-03`.
- **P2-2** becomes the **acceptance criterion for Epic 3**: without it, the "agnostic platform" positioning is not demonstrated.

> [!IMPORTANT]
> As it stands, ORCIA is an **SDLC platform with good generic foundations** (healthy kernel, outbox, digest-based storage, ontology, version pinning), **not yet an agnostic platform**. The four P0 actions are sufficient to flip this, for roughly 13 to 16 days of work. The longer we wait, the higher the cost: every new story (3.3, 4.x) adds dependencies on SDLC fields and closed lists.
