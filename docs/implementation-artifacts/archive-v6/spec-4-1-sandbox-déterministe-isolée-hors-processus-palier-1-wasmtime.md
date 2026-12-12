# Implementation Specification — Story 4.1: Isolated Out-of-Process Deterministic Sandbox Tier 1 (`wasmtime-py < 5 s`, No Network), Pattern Drift Detection & System Workflows `init-existing-project` / `init-skill`

- **Story Key**: `4-1-sandbox-déterministe-isolée-hors-processus-palier-1-wasmtime`
- **Epic**: `Epic 4` — Tri-Modal Gate Pipeline, Chunked Cognitive Validation & Execution Ecosystem
- **Status**: `done`
- **References**: `FR-17`, `FR-28`, `AD-9`, `AD-12`, `AD-16`, `AD-19`, `M8`, `Q3: 3A`, `Q5`, `NFR-SEC-1`

---

## 1. Objective & Scope

1. **`gate_evaluations` Table (Alembic Migration `0017_story_4_1`)**:
   - Stores Gate evaluations (`DETERMINISTIC`, `AGENTIC`, `HUMAN`), sandbox tier (`TIER_1_WASM`, `TIER_2_CONTAINER`, `NONE`), verdict (`PASS`, `FAIL`, `ERROR`, `PENDING_HUMAN_REVIEW`), score (`0.0..1.0`), validation flags (`schema_validation_passed`, `ontology_axioms_passed`, `pattern_drift_passed`), JSONB findings (`pattern_drift_findings_jsonb`, `lens_findings_jsonb`, `briefing_4blocks_jsonb`), and execution duration (`duration_ms`).
2. **Tier 1 Out-of-Process Sandbox (`infra/sandbox/tier1_runner.py` & `SubprocessTier1SandboxAdapter` behind `SandboxPort`)**:
   - Isolated out-of-process execution without root privileges, with zero network access (`socket` locked -> `exit_code = 126`), read-only filesystem except ephemeral `/tmp` capped at `64 MB`, memory limit `256 MB` (`RLIMIT_DATA` / allocation control -> `exit_code = 137`), and strict hardware timeout of `5,000 ms` (`exit_code = 124`).
   - Supports execution of WebAssembly modules (`wasmtime` if present) and the pure deterministic evaluator in an isolated subprocess.
3. **Deterministic Gate Evaluator & Pattern Drift Detection (`packages/orcia-core/src/orcia_core/gates/deterministic.py`)**:
   - Verifies inside the Tier 1 Sandbox:
     1. The JSON/YAML schema of the *Artifact Template* (required sections, field types).
     2. Formal *Ontology* axioms (`immutable: true`, invariant expressions).
     3. Static analysis rules for **Pattern Drift (`FR-17`)** against `ARCHITECTURE-SPINE.md` (rejecting any banned library or pattern or any absent from the reference Spine).
   - Publishes `GateEvaluated` to `domain_events_outbox`.
   - Integrates as a `SKILL` executor in `orcia.step_executors` and classifies errors in the `orcia_kernel.errors` taxonomy (timeout $\rightarrow$ retryable `UpstreamTimeoutError`; network/FS/memory escape $\rightarrow$ non-retryable `PolicyDeniedError`).
4. **System Workflows `init-existing-project` & `init-skill` (`FR-28`, `AD-16`)**:
   - `orcia://system/bootstrap/init-existing-project`: scans an existing (*Brownfield*) project to generate and have signed an initial `ARCHITECTURE-SPINE.md` (`[ADOPTED]`) serving as the anti-*Pattern Drift* baseline.
   - `orcia://system/bootstrap/init-skill`: certifies a candidate *Skill* in the Tier 1 Sandbox (`< 5,000 ms`, `0` network calls, `<= 256 MB` RAM) before registering it in the Federated Catalog, and rejects any *Skill* violating isolation constraints.
