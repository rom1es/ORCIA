# Implementation Specification — Story 8.4: Connectors Hub (`/settings/connectors`), Ingestion Guardrails (`C0-C3`, `0 char`, PII) & RAG Reciprocity Test (`AD-21`, `UX-DR19`)

- **Story Key**: `8-4-hub-connecteurs-et-gestion-des-secrets`
- **Epic**: `Epic 8` (`AD-21`, `UX-DR19`)

## 1. Acceptance Criteria & Invariants
1. **Fail-Fast Connection Test (`< 5 s`)**:
   - `POST /api/v1/settings/connectors/{id}/test-connection` executes a check bounded to `5 000 ms` and returns `HEALTHY | DEGRADED | UNREACHABLE` with latency and diagnostics.
2. **Document Ingestion Guardrails (`UX-DR19`)**:
   - Mandatory classification `C0_C2_STANDARD` vs `C3_CONFIDENTIAL_RESTRICTED`: any attempt to ingest a `C3` document into a `STANDARD` Workspace is rejected with `HTTP 403 ERR_C3_WORKSPACE_REQUIRED`.
   - `0 char` OCR Linter: any empty document or non-OCR'd scan is rejected fail-fast with `HTTP 422 ERR_EMPTY_OR_UNREADABLE_DOCUMENT`.
   - PII Detector (`EMAIL`, `IBAN`, `PHONE`, `NIR`): pauses ingestion in `WAITING_FOR_PII_ARBITRATION` with 3 explicit choices (`PSEUDONYMIZE`, `INDEX_AS_IS_AUDITED`, `CANCEL_IMPORT`).
3. **1-Click RAG Reciprocity Test (`Verify it responds` / `Vérifier qu'il répond`)**:
   - `POST /api/v1/settings/connectors/documents/{id}/verify-reciprocity` verifies that the answer explicitly cites the document URI and its `chunk_id`.
