# Tech Lead Implementation Report — Story 4.2: Agentic Gates with Model Orthogonality, Reversible PII Pseudonymization (`PiiReversibleScrubber`) & 5-Lens DAG (including `fact_verification`) + `DEC-SEC-01` / `SEC-03`

- **Story Key**: `4-2-gates-agentiques-avec-orthogonalité-des-modèles-pseudonymisa`
- **Associated Actions**: `DEC-SEC-01`, `SEC-03`
- **Epic**: `Epic 4` — Tri-Modal Gate Pipeline, Chunk-Based Cognitive Validation & Execution Ecosystem (Jira Actions, Sandbox & IDE MCP)
- **Date**: `2026-10-30`
- **Author**: Tech Lead / Senior Dev (`Amelia`, `Sophie` & `Karim`)
- **Status**: `done`
- **Architecture & UX References**: `FR-18`, `AD-6`, `AD-10`, `AD-12`, `AD-19`, `NFR-SEC-2`, `NFR-SEC-4`, `DEC-SEC-01`, `SEC-03`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business & Technical Context and Problem Statement
After passing the Deterministic Gate (Tiers 1 and 2, `Stories 4.1` and `4.1a`), each workflow step subject to cognitive validation goes through an **Agentic Gate (`AD-10`, `FR-18`)**. Three major risks threaten the reliability and security of LLM-based evaluations:
1. **Self-confirmation bias and cognitive anchoring**: a model evaluating its own family ($F_{\text{eval}} = F_{\text{exec}}$) or reading the executor agent's *Chain-of-Thought* wrongly validates its own reasoning shortcuts.
2. **Cross-step "telephone game" drift and factual hallucinations**: step $N$ may silently drift away from the foundational requirements of step 1 (`PRD`) or step 2 (`Architecture`), or fabricate facts contradicting the *Ontology (N1..N4)* and pinned *Knowledge Bases (KBs)*.
3. **PII exfiltration and provider secret leakage (`NFR-SEC-2`, `NFR-SEC-4`, `DEC-SEC-01`, `SEC-03`)**: personal data must never leave the platform in cleartext toward a Cloud LLM, and no provider secret (`api_key`) may carry a hardcoded default (`sk-orcia-local`) or ever appear in `dbos.*`, `audit_ledger`, `domain_events_outbox`, `step_executions`, or `structlog` logs.

### 1.2 GitNexus Impact Analysis (Pre-Coding)
- **`gitnexus_impact({target: "ModelRouterService", direction: "upstream", repo: "ORCIA"})`**:
  - Risk `LOW` (`3` importing files in `orcia_core/bootstrap/`).
- **`gitnexus_impact({target: "LiteLLMAdapter", direction: "upstream", repo: "ORCIA"})`**:
  - Risk `LOW` (`1` direct importer `bootstrap/plugin_registry.py` + `1` test `test_story_3_2b_persistence_dbos_otel.py`).
- **`gitnexus_impact({target: "configure_structlog", direction: "upstream", repo: "ORCIA"})`**:
  - `risk: UNKNOWN` in the static graph, confirmed by text search (`apps/api/src/orcia_api/main.py:L33` and `tests/unit/test_orcia_core_and_api.py:L172`).

### 1.3 Exploration & Key Figures
- **Volume Control (`< 300-400` lines)**:
  - `packages/orcia-kernel/src/orcia_kernel/ports.py` reached `487` lines. In **Step 0 (Pre-Story Refactoring)**, we extracted connector contracts into `packages/orcia-kernel/src/orcia_kernel/connector_ports.py` (`177` lines) and created `packages/orcia-kernel/src/orcia_kernel/secret_ports.py` (`85` lines) for `SecretRef` and `SecretProviderPort` (while re-exporting them in `orcia_kernel.ports` for `0` import breakage), bringing `ports.py` down to `377` lines.

### 1.4 Factorization Opportunities (`DRY`) & Technical Debt
- Shared placement of `ConnectorInvoker` in `packages/orcia-core/src/orcia_core/permissions/connector_invoker.py` (Layer 4 of `AD-19 Contract 2`, re-exported in `orchestration/connector_invoker.py`) so that `bootstrap` (`LiteLLMAdapter`), `gates` (`AgenticGateService`), and `orchestration` share the same circuit breaker, `Retry-After` handling, and 6-error taxonomy without violating sibling-domain isolation (`bootstrap | orchestration`).
- Joint closure of `DEC-SEC-01` and `SEC-03` via `SecretRef`, `SecretProviderPort`, and per-Workspace DEK/KEK envelope encryption.

---

## 2. Implementation Plan

### 2.1 Hexagonal Core: `SecretRef`, `SecretProviderPort` & Split of `orcia_kernel/ports.py` (`packages/orcia-kernel/`)
- Creation of `packages/orcia-kernel/src/orcia_kernel/connector_ports.py` (clean extraction of `ConnectorPort` and the `orcia.connectors` registry).
- Creation of `packages/orcia-kernel/src/orcia_kernel/secret_ports.py`:
  - `SecretRef`: non-cleartext-serializable immutable reference (`__repr__` and `__str__` return only `SecretRef(uri='secret://...')`, never the secret value).
  - `WorkspaceEnvelopeKeyRecord` & `SecretRotationAuditEntry` (`SEC-03`: per-Workspace DEK encrypted by a KMS/Vault KEK).
  - `SecretProviderPort` (`resolve_secret(ref)`, `rotate_workspace_dek(workspace_id, actor_id)`).

### 2.2 Secret Security, `LiteLLMAdapter` without `sk-orcia-local` & Structlog Masking (`DEC-SEC-01`, `SEC-03`)
- Creation of `packages/orcia-core/src/orcia_core/permissions/secret_manager.py`: `EnvelopeVaultSecretProvider` implementation (`SecretRef` resolution, per-Workspace AES-256-GCM DEK/KEK envelope encryption, immutable rotation audit, and registration of sensitive values for masking).
- Update of `packages/orcia-core/src/orcia_core/observability/logging.py`: addition of the `mask_secrets_processor` processor automatically masking any secret pattern (`sk-*`, `Bearer *`, sensitive keys, and registered canary secrets) in `structlog` while preserving numeric counters (`prompt_tokens`, `completion_tokens`).
- Update of `packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py`: removal of the `sk-orcia-local` default, on-the-fly `SecretRef` resolution via `SecretProviderPort`, and governed invocation via `ConnectorInvoker` (`AD-12`, `DEC-SEC-01`).

### 2.3 `PiiReversibleScrubber` & 5-Lens Agentic Gate Engine (`packages/orcia-core/src/orcia_core/gates/`)
- Creation of `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py` (`271` lines):
  - `PiiReversibleScrubber`: deterministic per-`run_id` pseudonymization (email addresses, phone numbers, IBANs, SSN/NIRs, secrets, and custom entities) with Redis storage (or memory isolated per `run_id`) and local re-hydration (`rehydrate_text` / `rehydrate_payload`).
  - `purge_executor_chain_of_thought`: complete removal of `<thinking>...</thinking>`, `[THOUGHT]`, `chain_of_thought`, `reasoning_content` blocks, and internal executor traces.
- Creation of `packages/orcia-core/src/orcia_core/gates/agentic_lenses.py` (`323` lines) and `packages/orcia-core/src/orcia_core/gates/agentic.py` (`376` lines):
  - Orthogonal routing (`evaluator_model_family != executor_model_family`) and sovereign routing to a local model (`local/ollama-*`) when the ontological classification is `SENSITIVE` or `RESTRICTED`.
  - Parallel execution without cross-visibility of the **4 Independent Lenses** (`transverse_alignment_step1`, `fact_verification`, `adversarial_edge_cases`, `domain_and_security_compliance`), followed by **Lens 5 (`synthesis_and_structure`)** generating `briefing_4blocks_jsonb`, computing `agentic_score`, and publishing `GateEvaluated` (`gate_type="AGENTIC"`) to `domain_events_outbox`.

### 2.4 FastAPI Backend Layer & OpenAPI Contracts (`apps/api/`, `packages/api-client/`)
- Exposure of `POST /api/v1/gates/agentic/evaluate` in `apps/api/src/orcia_api/routers/gates.py` and `schemas/gates.py`.
- Regeneration of the OpenAPI 3.1 SDK (`0-diff`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Lines | Role |
| :--- | :--- | :---: | :--- |
| `packages/orcia-kernel/src/orcia_kernel/connector_ports.py` | Created | `177` | Extraction of `ConnectorPort` and the `orcia.connectors` registry (`< 300-400` lines). |
| `packages/orcia-kernel/src/orcia_kernel/secret_ports.py` | Created | `85` | `SecretRef`, `SecretProviderPort`, `WorkspaceEnvelopeKeyRecord`, `SecretRotationAuditEntry`. |
| `packages/orcia-kernel/src/orcia_kernel/ports.py` | Modified | `377` | Non-breaking re-export of `connector_ports` and `secret_ports`. |
| `packages/orcia-core/src/orcia_core/permissions/secret_manager.py` | Created | `238` | `EnvelopeVaultSecretProvider` (per-Workspace AES-256-GCM DEK/KEK, audited rotation, canary secret test). |
| `packages/orcia-core/src/orcia_core/permissions/connector_invoker.py` | Created | `282` | Shared Layer 4 `ConnectorInvoker` (`AD-19 Contract 2`). |
| `packages/orcia-core/src/orcia_core/observability/logging.py` | Modified | `278` | `mask_secrets_processor` processor and `structlog` masking allowlist. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py` | Modified | `191` | Removal of `sk-orcia-local`, `SecretRef` resolution via `SecretProviderPort` + `ConnectorInvoker`. |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py` | Created | `271` | `PiiReversibleScrubber` (Redis TTL per `run_id`) & `purge_executor_chain_of_thought`. |
| `packages/orcia-core/src/orcia_core/gates/agentic_lenses.py` | Created | `323` | 5-lens evaluation logic (`transverse_alignment_step1`, `fact_verification`, `adversarial_edge_cases`, `domain_and_security_compliance`, `synthesis_and_structure`). |
| `packages/orcia-core/src/orcia_core/gates/agentic.py` | Created | `376` | `AgenticGateService` (orthogonality, `SENSITIVE`/`RESTRICTED` local routing, 4+1 parallel DAG, Outbox `GateEvaluated`). |
| `apps/api/src/orcia_api/routers/gates.py` & `schemas/gates.py` | Modified | `149` / `231` | `POST /api/v1/gates/agentic/evaluate` endpoint + `READ_ONLY_OBSERVER` guard. |
| `tests/unit/test_story_4_2_agentic_gates_and_secrets.py` | Created | `272` | Test suite covering `Story 4.2`, `DEC-SEC-01` (canary secret), and `SEC-03` (DEK/KEK envelope). |

### 3.2 Metrics & Test Coverage (`AD-17`)
- **Python unit tests (`pytest`)**: `97 passed` in `35.84 s`, global coverage **`91.51%`** (`>= 90%` required).
- **Static quality & boundaries (`AD-19`)**:
  - `ruff check .` & `ruff format --check .`: `0` errors.
  - `mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: `0` errors (`151` files).
  - `lint-imports`: **`5 contracts kept, 0 broken`**.
- **TypeScript tests & OpenAPI 3.1 SDK (`0-diff`)**: `pnpm turbo run lint typecheck test` (`9/9` tasks green).
