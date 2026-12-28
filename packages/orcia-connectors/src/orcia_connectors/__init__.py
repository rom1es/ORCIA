"""ORCIA Connectors (`packages/orcia-connectors`).

Unified enterprise connectors library (`OrciaConnectorProtocol`: `healthcheck`, `read`,
`preview_write`, `execute_write`) governed by the Permission Broker & Write-Preview Gate.
"""

from __future__ import annotations

import orcia_connectors._error_catalog  # noqa: F401
from orcia_connectors._internal.sql_jira_staged_actions import SqlJiraStagedActionsRepository
from orcia_connectors.adapters import (
    AtlassianConfluenceConnector,
    AtlassianJiraConnector,
    CodegraphMcpConnector,
    GitProviderConnector,
    McpClientBridgeConnector,
    SqlReadonlyConnector,
    get_default_enterprise_connectors,
)
from orcia_connectors.autonomous_runner import (
    AutonomousActionRequest,
    AutonomousGateInput,
    AutonomousRunOutcome,
    execute_autonomous_contract_run,
)
from orcia_connectors.formats_and_indexers import (
    SdlcDocVsCodeAuditAssistantTemplate,
    create_sdlc_assistant_template_plugin,
    get_bmad_pack_format_adapter,
    get_git_code_ast_indexer,
    get_jira_hybrid_indexer,
    get_tripartite_graph_indexer,
)
from orcia_connectors.jira_actions import (
    JiraAccessRequestChannelAdapter,
    JiraTransitionSpec,
    JiraWebhookReplayNotification,
    MultiProjectJiraStagedActionService,
    StagedJiraActionItem,
    register_jira_access_request_channel,
)
from orcia_connectors.markers import (
    SDLC_BUG_CODE_MARKER,
    SDLC_DOC_OBSOLETE_MARKER,
    SdlcMemlogMarkerPlugin,
    create_sdlc_memlog_marker_plugin,
)
from orcia_connectors.policies import (
    SdlcFr13WorkflowPolicyPlugin,
    create_sdlc_fr13_policy_plugin,
)
from orcia_connectors.protocol import (
    ConnectorHealthStatus,
    OrciaConnectorProtocol,
    SignedApprovalToken,
    WritePreviewCard,
    compute_payload_sha256,
    sign_approval_token_payload,
    verify_signed_approval_token,
)
from orcia_connectors.reflexive_write_gate import (
    ConnectorReflexiveWriteGateAdapter,
    issue_broker_write_approval,
)
from orcia_connectors.sdlc_connectors import (
    SdlcConnectorAdapter,
    create_confluence_connector,
    create_git_connector,
    create_jira_connector,
    create_nexus_connector,
    register_all_sdlc_connectors,
)
from orcia_connectors.surgical import (
    SurgicalContextExplorer,
    extract_outline_nodes,
    resolve_file_badge_code,
    validate_surgical_uri_security,
)

__version__: str = "0.1.0"


def activate_sdlc_pack() -> None:
    """Idempotently register all SDLC connectors, policies, markers, indexers & templates."""
    register_all_sdlc_connectors()
    register_jira_access_request_channel()
    create_sdlc_fr13_policy_plugin()
    create_sdlc_memlog_marker_plugin()
    get_git_code_ast_indexer()
    get_jira_hybrid_indexer()
    get_tripartite_graph_indexer()
    create_sdlc_assistant_template_plugin()


activate_sdlc_pack()

__all__ = [
    "AtlassianConfluenceConnector",
    "AtlassianJiraConnector",
    "AutonomousActionRequest",
    "AutonomousGateInput",
    "AutonomousRunOutcome",
    "CodegraphMcpConnector",
    "ConnectorHealthStatus",
    "ConnectorReflexiveWriteGateAdapter",
    "GitProviderConnector",
    "JiraAccessRequestChannelAdapter",
    "JiraTransitionSpec",
    "JiraWebhookReplayNotification",
    "McpClientBridgeConnector",
    "MultiProjectJiraStagedActionService",
    "OrciaConnectorProtocol",
    "SDLC_BUG_CODE_MARKER",
    "SDLC_DOC_OBSOLETE_MARKER",
    "SdlcConnectorAdapter",
    "SdlcDocVsCodeAuditAssistantTemplate",
    "SdlcFr13WorkflowPolicyPlugin",
    "SdlcMemlogMarkerPlugin",
    "SignedApprovalToken",
    "SqlJiraStagedActionsRepository",
    "SqlReadonlyConnector",
    "StagedJiraActionItem",
    "SurgicalContextExplorer",
    "WritePreviewCard",
    "__version__",
    "activate_sdlc_pack",
    "compute_payload_sha256",
    "create_confluence_connector",
    "create_git_connector",
    "create_jira_connector",
    "create_nexus_connector",
    "create_sdlc_assistant_template_plugin",
    "create_sdlc_fr13_policy_plugin",
    "create_sdlc_memlog_marker_plugin",
    "execute_autonomous_contract_run",
    "extract_outline_nodes",
    "get_bmad_pack_format_adapter",
    "get_default_enterprise_connectors",
    "get_git_code_ast_indexer",
    "get_jira_hybrid_indexer",
    "get_tripartite_graph_indexer",
    "issue_broker_write_approval",
    "register_all_sdlc_connectors",
    "register_jira_access_request_channel",
    "resolve_file_badge_code",
    "sign_approval_token_payload",
    "validate_surgical_uri_security",
    "verify_signed_approval_token",
]
