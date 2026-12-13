# Implementation Specification — Story 4.2: Agentic Gates with Model Orthogonality, Reversible PII Pseudonymization (`PiiReversibleScrubber`) & 5-Lens DAG (Including `fact_verification`) + `DEC-SEC-01` / `SEC-03`

- **Story Key**: `4-2-gates-agentiques-avec-orthogonalité-des-modèles-pseudonymisa`
- **Related Actions**: `DEC-SEC-01`, `SEC-03`
- **Status**: `done`
- **Epic**: `Epic 4` — Tri-Modal Gate Pipeline, Chunked Cognitive Validation & Execution Ecosystem (Jira Actions, Sandbox & IDE MCP)
- **References**: `FR-18`, `AD-6`, `AD-10`, `AD-12`, `AD-19`, `NFR-SEC-2`, `NFR-SEC-4`

## 1. Objectives & Scope
1. **Model Orthogonality, Chain-of-Thought Stripping & Sovereign Routing (`FR-18`, `AD-10`)**:
   - Guarantee by construction that `evaluator_model_family != executor_model_family` on any Agentic Gate evaluation (e.g., `anthropic` $\rightarrow$ `google` or `openai`), raising `ModelOrthogonalityViolationError` (`HTTP 422 ERR_MODEL_ORTHOGONALITY_VIOLATED`) on violation.
   - Completely strip the internal reasoning chain (*Chain-of-Thought*: `<thinking>...</thinking>` tags, `[THOUGHT]`, `reasoning_content` / `chain_of_thought` fields, intermediate traces) before sending to the 4 independent lenses in order to eliminate self-confirmation bias and cognitive anchoring.
   - Automatically route any artifact classified as `SENSITIVE` or `RESTRICTED` by the Ontology to a local sovereign model (`local/ollama-*` or `local/vllm-*`).
2. **On-the-Fly Reversible PII Pseudonymization (`PiiReversibleScrubber`, `NFR-SEC-2`)**:
   - When `anonymize_pii_reversible: true`, replace personal data and secrets (email addresses, phone numbers, IBAN, SSN/NIR, API tokens/keys, and declared named entities) with deterministic tokens (`[PII_EMAIL_1]`, `[PII_PHONE_1]`, `[PII_IBAN_1]`, `[PII_SECRET_1]`, `[PII_ENTITY_1]`) stored in a per-`run_id` vault (Redis with TTL or memory isolated by `run_id`), then locally re-hydrate the evaluator response on return.
3. **5-Lens Evaluation DAG (`AD-10`, `FR-18`)**:
   - Execute in parallel with no cross-visibility the **4 Independent Lenses**:
     1. `transverse_alignment_step1` (*Lens 1 — Step 1 Transverse Alignment*): verifies that the Step $N$ artifact contradicts no requirement or invariant of the `PRD` (Step 1) or `Architecture` (Step 2).
     2. `fact_verification` (*Lens 2 — Atomic Fact Verification*): decomposes the artifact into atomic factual assertions, checks each against the *Ontology (L1..L4)* and pinned *KBs* with a confidence score (`0..1`), and blocks any assertion below the configured threshold (`fact_confidence_threshold`, default `0.80`) or contradicting an ontology axiom.
     3. `adversarial_edge_cases` (*Lens 3 — Adversarial Attack & Edge-Cases*).
     4. `domain_and_security_compliance` (*Lens 4 — Domain & Security Compliance*).
   - Then execute *Lens 5 — Synthesis & Structure* (`synthesis_and_structure`), which consolidates `lens_findings_jsonb`, incorporates `step_memlog_jsonb`, computes `agentic_score`, structures the **4-Block Review Briefing** (`briefing_4blocks_jsonb`), and publishes `GateEvaluated` (`gate_type="AGENTIC"`) to `domain_events_outbox` (`AD-19`).
4. **Secret Security: `SecretRef`, `SecretProviderPort` (DEK/KEK Envelope), `ConnectorInvoker`, Structlog Redaction & Canary Secret Test (`DEC-SEC-01`, `SEC-03`, `NFR-SEC-4`)**:
   - Introduce `SecretRef` (non-serializable in plaintext in `repr`, `str`, JSON, Pydantic, and DBOS) and `SecretProviderPort` (with per-Workspace DEK/KEK envelope encryption and immutable logging of key rotations in `audit_ledger`).
   - Remove the default `sk-orcia-local` value from `packages/orcia-core/src/orcia_core/bootstrap/_internal/litellm_adapter.py:L31` and route provider calls through `ConnectorInvoker` (transient retries, `Retry-After`, `AD-12` budget).
   - Add the `structlog` redaction processor and the outbox/audit allowlist, validated by the **canary secret test** guaranteeing `0` occurrences of the canary secret in `dbos.*`, `audit_ledger`, `domain_events_outbox`, `step_executions`, and `structlog` logs.
