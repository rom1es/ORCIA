"""Differentiated Hybrid RAG (`halfvec(1024)` + BM25) & Tripartite Graph package (`AD-8`, `AD-20`).

Production hybrid search runs exclusively on PostgreSQL 18 via `SqlHybridRagRepository`.
In-memory `HybridRagService` lives in `tests/unit/fakes/in_memory_hybrid_rag.py` (`AD-19`).
"""

from __future__ import annotations

from orcia_core.rag._internal.sql_federated_search import (
    load_federated_search_candidates_pg18,
)
from orcia_core.rag._internal.sql_repository import SqlHybridRagRepository
from orcia_core.rag.connector_hub_and_ingestion import (
    ConnectorConnectionTestResult,
    ConnectorHealthKind,
    ConnectorHubAndIngestionService,
    ConnectorInstanceRecord,
    DataSecurityClassification,
    DocumentIngestionReport,
    PiiArbitrationDecision,
    RagReciprocityVerificationResult,
    detect_pii_categories,
    scrub_pii_reversibly,
)
from orcia_core.rag.context_adapters import (
    CatalogAndBlackboardContextSourceAdapter,
    HybridRagVectorStoreAdapter,
)
from orcia_core.rag.indexer_and_rrf import (
    ALLOWED_JIRA_REFERENCE_TYPES,
    EMBEDDING_DIM,
    DifferentiatedIncrementalIndexer,
    build_contextual_header,
    cosine_similarity,
)
from orcia_core.rag.models import (
    ChunkRole,
    CodeGraphEdgeEntity,
    CodeGraphEdgeType,
    CoreChunkRole,
    CoreIndexingRegime,
    DocVsCodeAuditFinding,
    HybridRagHit,
    IndexingRegime,
    KbChunkEntity,
    KbDocumentEntity,
    KbStaleAlertEntity,
    RagReindexJobRecord,
    RagReindexJobStatus,
    RagReindexPendingIngestionRecord,
    StaleAlertReason,
    TripartiteNodeType,
    TripartiteRelationType,
    TripartiteTraceEdgeEntity,
)
from orcia_core.rag.source_freshness_reconciler import (
    FreshnessEvaluationResult,
    RemoteFingerprintProbePort,
    evaluate_24h_freshness_probe,
    reconcile_incoming_fingerprint,
)
from orcia_core.rag.tripartite_and_freshness import (
    TripartiteGraphAndFreshnessService,
    extract_jira_issue_keys,
)
from orcia_core.rag.two_speed_search import (
    SEVEN_SEARCH_FAMILIES,
    FederatedSearchCandidate,
    FederatedSearchHit,
    SearchFamilyKey,
    SearchScopeMode,
    TwoSpeedFederatedSearchService,
    TwoSpeedSearchReport,
    build_speed2_redis_cache_key,
)

DOMAIN_NAME: str = "rag"


__all__ = [
    "ALLOWED_JIRA_REFERENCE_TYPES",
    "CatalogAndBlackboardContextSourceAdapter",
    "ChunkRole",
    "CodeGraphEdgeEntity",
    "CodeGraphEdgeType",
    "ConnectorConnectionTestResult",
    "ConnectorHealthKind",
    "ConnectorHubAndIngestionService",
    "ConnectorInstanceRecord",
    "CoreChunkRole",
    "CoreIndexingRegime",
    "DataSecurityClassification",
    "DifferentiatedIncrementalIndexer",
    "DocVsCodeAuditFinding",
    "DocumentIngestionReport",
    "EMBEDDING_DIM",
    "FederatedSearchCandidate",
    "FederatedSearchHit",
    "FreshnessEvaluationResult",
    "HybridRagHit",
    "HybridRagVectorStoreAdapter",
    "IndexingRegime",
    "KbChunkEntity",
    "KbDocumentEntity",
    "KbStaleAlertEntity",
    "PiiArbitrationDecision",
    "RagReciprocityVerificationResult",
    "RagReindexJobRecord",
    "RagReindexJobStatus",
    "RagReindexPendingIngestionRecord",
    "RemoteFingerprintProbePort",
    "SEVEN_SEARCH_FAMILIES",
    "SearchFamilyKey",
    "SearchScopeMode",
    "SqlHybridRagRepository",
    "StaleAlertReason",
    "TripartiteGraphAndFreshnessService",
    "TripartiteNodeType",
    "TripartiteRelationType",
    "TripartiteTraceEdgeEntity",
    "TwoSpeedFederatedSearchService",
    "TwoSpeedSearchReport",
    "build_contextual_header",
    "build_speed2_redis_cache_key",
    "cosine_similarity",
    "detect_pii_categories",
    "evaluate_24h_freshness_probe",
    "extract_jira_issue_keys",
    "load_federated_search_candidates_pg18",
    "reconcile_incoming_fingerprint",
    "scrub_pii_reversibly",
]
