# Implementation Specification — Story 3.2e: Separation of Core and SDLC Pack (`orcia-pack-sdlc`), Universal Connector Interface (`ConnectorPort`) & Seed Hygiene

- **Story Key**: `3-2e-séparation-core-et-pack-sdlc-orcia-pack-sdlc-interface-de-co`
- **Epic**: Epic 3 — Durable Execution Engine, Adaptive Governance & Resilience
- **Related Decisions**: `AD-20`, `AD-19`, `AD-5`, `AD-6`, `AD-8`, `AD-16`, `DEC-SEED-01`, `DEC-P0-01`, `DEC-P0-02`
- **Status**: `done`

---

## 1. Objective & Scope

1. **Step 0 (`AC-E0` — `DEC-SEED-01`)**: Move all demo YAML manifests (`DEFAULT_*_WORKFLOW_YAML`), the ADR template (`DEFAULT_ADR_TEMPLATE_SEED`), and RAG seeding (`populate_rag_test_dataset`) out of `orcia_core.orchestration.seeds` and `orcia_core.rag` into `orcia_core.bootstrap.{orchestration_seeds,rag_seeds}`.
2. **`AC-E1` (5th `uv` package `packages/orcia-pack-sdlc` + 4th `import-linter` contract)**: Create `packages/orcia-pack-sdlc` registering its extensions via `importlib.metadata.entry_points` (`orcia.connectors`, `orcia.workflow_policies`, `orcia.memlog_markers`, `orcia.catalog_formats`, `orcia.rag_indexers`) and enforce via a 4th `import-linter` contract (`type = forbidden`) the complete absence of `orcia_pack_sdlc` imports from `orcia_kernel` and `orcia_core`.
3. **`AC-E2` (Zero SDLC vocabulary in `orcia-kernel` & `orcia-core/orchestration`)**: Replace `MemlogMarkerType = Literal[...]` with a dynamic namespaced `str` registry (`sdlc.bug_code_suspected`, `sdlc.doc_obsolete_suspected` + compatibility aliases `BUG_CODE_SUSPECTED`, `DOC_OBSOLETE_SUSPECTED`), add `tags: tuple[str, ...]` and `policies: tuple[str, ...]` on `WorkflowStepSpec`, and raise `UnknownWorkflowPolicyError` (`ERR_UNKNOWN_WORKFLOW_POLICY`, RFC 9457) on any unregistered policy.
4. **`AC-E3` & `AC-E4` (`ConnectorPort`, removal of scheme `Literal`s & third-party `sap://` connector `< 150` lines)**: Define `ConnectorPort` (`capabilities`, `fetch`, `invoke` idempotent, `health`, `map_error`) in `orcia_kernel.ports`, remove `ALLOWED_SCHEMES` and the 4 hardcoded `Literal`s (`FederatedScheme`, `DatasourceScheme`, `BrokerConnectorScheme`, `KbDocumentEntity.source_scheme`), deliver `tests/fixtures/plugins/orcia_connector_sap_fake` (`130` lines) and the `tests/conformance/connector_port/` suite.
5. **`AC-E5` (Alembic Migrations `0013` Expand & `0014` Contract)**: Create the `connector_schemes` table populated by idempotent upsert, attach 4 `NOT VALID` foreign keys followed by `VALIDATE CONSTRAINT` (`0013`), and drop the 4 hardcoded `CHECK` constraints (`0014`), with `downgrade()` tested on a real `PostgreSQL 18` container with existing rows.
