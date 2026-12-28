export interface PluginGovernanceLabels {
  readonly tier2PanelTitle: string;
  readonly tier2PanelSubtitle: string;
  readonly digestInputPlaceholder: string;
  readonly approveDigestBtn: string;
  readonly revokeDigestBtn: string;
  readonly approvedDigestsHeading: string;
  readonly noApprovedDigests: string;
  readonly readOnlyNotice: string;
  readonly digestApprovedFeedback: string;
  readonly digestRevokedFeedback: string;
  readonly mcpPinPanelTitle: string;
  readonly mcpPinPanelSubtitle: string;
  readonly mcpUriLabel: string;
  readonly mcpUriPlaceholder: string;
  readonly mcpSnapshotLabel: string;
  readonly mcpSnapshotPlaceholder: string;
  readonly mcpToolsLabel: string;
  readonly mcpToolsPlaceholder: string;
  readonly mcpPinBtn: string;
  readonly mcpRevokeBtn: string;
  readonly mcpNoPinnedApps: string;
  readonly mcpPinnedFeedback: string;
  readonly mcpRevokedFeedback: string;
  readonly scopesLabel: string;
  readonly shaLabel: string;
  readonly tier1Badge: string;
  readonly tier2Badge: string;
  readonly mcpAppBadge: string;
}

export const PLUGIN_GOVERNANCE_LABELS_FR: PluginGovernanceLabels = {
  tier2PanelTitle: "Gouvernance des plugins Tier 2 & empreintes SHA-256",
  tier2PanelSubtitle:
    "Approuvez ou révoquez les empreintes SHA-256 autorisées (GLOBAL/BU, verrouillage optimiste If-Match).",
  digestInputPlaceholder: "sha256:64 caractères hexadécimaux...",
  approveDigestBtn: "Approuver l'empreinte",
  revokeDigestBtn: "Révoquer",
  approvedDigestsHeading: "Empreintes SHA-256 approuvées",
  noApprovedDigests: "Aucune empreinte Tier 2 approuvée.",
  readOnlyNotice: "Mode lecture seule : seuls PLATFORM_ADMIN ou SECOPS peuvent modifier cette liste.",
  digestApprovedFeedback: "Empreinte SHA-256 approuvée et enregistrée dans audit_ledger.",
  digestRevokedFeedback: "Empreinte SHA-256 révoquée et enregistrée dans audit_ledger.",
  mcpPinPanelTitle: "Épinglage CAS des MCP Apps (ui://)",
  mcpPinPanelSubtitle:
    "Épinglez un instantané SHA-256 dans SeaweedFS CAS avant toute exécution dans <PluginWebviewFrame />.",
  mcpUriLabel: "URI MCP App (ui://)",
  mcpUriPlaceholder: "ui://acme/dashboard",
  mcpSnapshotLabel: "Contenu instantané (HTML/JS statique)",
  mcpSnapshotPlaceholder: "<div>...</div>",
  mcpToolsLabel: "Outils déclarés (séparés par des virgules)",
  mcpToolsPlaceholder: "read_metrics, export_csv",
  mcpPinBtn: "Épingler dans CAS",
  mcpRevokeBtn: "Révoquer",
  mcpNoPinnedApps: "Aucune MCP App ui:// épinglée.",
  mcpPinnedFeedback: "MCP App épinglée dans CAS et journalisée dans audit_ledger.",
  mcpRevokedFeedback: "MCP App révoquée et journalisée dans audit_ledger.",
  scopesLabel: "Portées",
  shaLabel: "SHA-256",
  tier1Badge: "Tier 1 React",
  tier2Badge: "Tier 2 Webview",
  mcpAppBadge: "MCP App UI",
};

export const PLUGIN_GOVERNANCE_LABELS_EN: PluginGovernanceLabels = {
  tier2PanelTitle: "Tier 2 plugin governance & SHA-256 digests",
  tier2PanelSubtitle:
    "Approve or revoke allowlisted SHA-256 digests (GLOBAL/BU scope, If-Match optimistic locking).",
  digestInputPlaceholder: "sha256:64 hex characters...",
  approveDigestBtn: "Approve digest",
  revokeDigestBtn: "Revoke",
  approvedDigestsHeading: "Approved SHA-256 digests",
  noApprovedDigests: "No approved Tier 2 digests yet.",
  readOnlyNotice: "Read-only mode: only PLATFORM_ADMIN or SECOPS can modify this allowlist.",
  digestApprovedFeedback: "SHA-256 digest approved and recorded in audit_ledger.",
  digestRevokedFeedback: "SHA-256 digest revoked and recorded in audit_ledger.",
  mcpPinPanelTitle: "CAS-pinned MCP Apps (ui://)",
  mcpPinPanelSubtitle:
    "Snapshot-pin a SHA-256 digest into SeaweedFS CAS before rendering inside <PluginWebviewFrame />.",
  mcpUriLabel: "MCP App URI (ui://)",
  mcpUriPlaceholder: "ui://acme/dashboard",
  mcpSnapshotLabel: "Snapshot content (static HTML/JS)",
  mcpSnapshotPlaceholder: "<div>...</div>",
  mcpToolsLabel: "Declared tools (comma-separated)",
  mcpToolsPlaceholder: "read_metrics, export_csv",
  mcpPinBtn: "Pin to CAS",
  mcpRevokeBtn: "Revoke",
  mcpNoPinnedApps: "No pinned ui:// MCP Apps yet.",
  mcpPinnedFeedback: "MCP App snapshot pinned to CAS and recorded in audit_ledger.",
  mcpRevokedFeedback: "MCP App revoked and recorded in audit_ledger.",
  scopesLabel: "Scopes",
  shaLabel: "SHA-256",
  tier1Badge: "Tier 1 React",
  tier2Badge: "Tier 2 Webview",
  mcpAppBadge: "MCP App UI",
};

export function getPluginGovernanceLabels(isFr: boolean): PluginGovernanceLabels {
  return isFr ? PLUGIN_GOVERNANCE_LABELS_FR : PLUGIN_GOVERNANCE_LABELS_EN;
}
