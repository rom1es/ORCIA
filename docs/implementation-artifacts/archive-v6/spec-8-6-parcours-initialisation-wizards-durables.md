# Implementation Specification — Story 8.6: Role-Guided Initialization Journeys (DBOS Durable Wizards) & Pre-Filled Demo Workspace (*Zero Empty-State*) (`AD-21`, `UX-DR20`)

- **Story Key**: `8-6-parcours-initialisation-wizards-durables`
- **Epic**: `Epic 8` (`AD-16`, `AD-21`, `UX-DR20`)

## 1. Acceptance Criteria & Invariants
1. **3 Role-Guided Durable Wizards (`wizard_sessions`)**:
   - 5-step journeys for `sdlc_tech_lead`, `ops_manager`, and `secops_admin`.
   - Durable persistence in `wizard_sessions` associated with a `dbos_workflow_id` allowing exact resumption at step $k/5$ after tab closure or reconnection.
2. **Zero Plaintext Secrets in `wizard_sessions`**:
   - Any sensitive key (`password`, `secret`, `api_key`, `private_key`) passed in `state_jsonb` is rejected; secrets transit exclusively via `SecretInputSpec` and `SecretProviderPort` (`SecretRef`).
3. **Per-Step Fail-Fast Validation & Final RAG Reciprocity**:
   - Each step validates its fail-fast check before advancing, and step 5 validates RAG reciprocity.
4. **Pre-Filled Demo Workspace (*Zero Empty-State Demo*)**:
   - Idempotent 1-click provisioning (`POST /api/v1/wizards/demo-workspace`) with `0` plaintext secrets (`plaintext_secrets_count == 0`).
