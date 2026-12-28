import type { GitProbeResponse } from "@orcia/api-client";
import React from "react";
import { formatI18nTemplate } from "../../../i18n";
import type { FeatureAdminCatalogSettingsDictionary } from "../../../i18n/locales/feature_admin_catalog_settings_labels";

export interface ConnectorGitActionsPanelProps {
  readonly connectorId: string;
  readonly sshPublicKey: string | null | undefined;
  readonly sshKeyFingerprint: string | null | undefined;
  readonly supportsGitDeployKey: boolean;
  readonly supportsGitProbe: boolean;
  readonly canMutate: boolean;
  readonly isGeneratingSshKey: boolean;
  readonly isCopiedSshKey: boolean;
  readonly isProbing: boolean;
  readonly probeRepoUri: string;
  readonly probeResult: GitProbeResponse | undefined;
  readonly connCopy: FeatureAdminCatalogSettingsDictionary["connectors"];
  readonly onGenerateSshKey: (connectorId: string) => void;
  readonly onCopySshPublicKey: (connectorId: string, publicKey: string) => void;
  readonly onProbeRepoUriChange: (connectorId: string, value: string) => void;
  readonly onProbeConnector: (connectorId: string) => void;
}

const inputStyle: React.CSSProperties = {
  padding: "5px 8px",
  borderRadius: "var(--radius-sm)",
  border: "1px solid var(--color-border)",
  backgroundColor: "var(--color-surface-card)",
  color: "var(--color-foreground)",
  fontSize: "11px",
  flex: 1,
  minWidth: "200px",
};

export function ConnectorGitActionsPanel({
  connectorId,
  sshPublicKey,
  sshKeyFingerprint,
  supportsGitDeployKey,
  supportsGitProbe,
  canMutate,
  isGeneratingSshKey,
  isCopiedSshKey,
  isProbing,
  probeRepoUri,
  probeResult,
  connCopy,
  onGenerateSshKey,
  onCopySshPublicKey,
  onProbeRepoUriChange,
  onProbeConnector,
}: ConnectorGitActionsPanelProps): React.ReactElement | null {
  if (!supportsGitDeployKey && !supportsGitProbe) {
    return null;
  }

  return (
    <div
      data-testid={`connector-git-actions-${connectorId}`}
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "8px",
        paddingTop: "8px",
        borderTop: "1px dashed var(--color-border-subtle)",
        width: "100%",
      }}
    >
      {supportsGitDeployKey && (
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "8px" }}>
          {canMutate && (
            <button
              type="button"
              data-testid={`generate-ssh-key-btn-${connectorId}`}
              disabled={isGeneratingSshKey}
              onClick={() => onGenerateSshKey(connectorId)}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
              style={{ padding: "4px 10px", fontSize: "11px" }}
            >
              {isGeneratingSshKey
                ? connCopy.generatingSshKeyBtn
                : sshPublicKey
                  ? connCopy.rotateSshKeyBtn
                  : connCopy.generateSshKeyBtn}
            </button>
          )}
          {sshKeyFingerprint && (
            <span
              data-testid={`connector-ssh-fingerprint-${connectorId}`}
              style={{
                padding: "2px 8px",
                borderRadius: "4px",
                fontSize: "10px",
                fontFamily: "monospace",
                backgroundColor: "var(--color-surface-secondary)",
                color: "var(--color-foreground)",
                border: "1px solid var(--color-border-subtle)",
              }}
            >
              {sshKeyFingerprint}
            </span>
          )}
          {sshPublicKey && (
            <div style={{ display: "flex", alignItems: "center", gap: "6px", flex: 1, minWidth: "220px" }}>
              <code
                data-testid={`connector-ssh-public-key-${connectorId}`}
                aria-label={connCopy.sshPublicKeyLabel}
                style={{
                  fontSize: "10px",
                  fontFamily: "monospace",
                  padding: "3px 6px",
                  borderRadius: "4px",
                  backgroundColor: "var(--color-surface-secondary)",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                  maxWidth: "360px",
                }}
              >
                {sshPublicKey}
              </code>
              <button
                type="button"
                data-testid={`copy-ssh-key-btn-${connectorId}`}
                onClick={() => onCopySshPublicKey(connectorId, sshPublicKey)}
                className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
                style={{ padding: "3px 8px", fontSize: "11px" }}
              >
                {isCopiedSshKey ? connCopy.copiedSshKeyBtn : connCopy.copySshKeyBtn}
              </button>
            </div>
          )}
        </div>
      )}

      {supportsGitProbe && canMutate && (
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "8px" }}>
          <input
            type="text"
            autoComplete="off"
            data-lpignore="true"
            data-1p-ignore="true"
            data-bwignore="true"
            data-form-type="other"
            data-testid={`connector-probe-uri-input-${connectorId}`}
            value={probeRepoUri}
            onChange={(e) => onProbeRepoUriChange(connectorId, e.target.value)}
            placeholder={connCopy.probeRepoPlaceholder}
            style={inputStyle}
          />
          <button
            type="button"
            data-testid={`probe-connector-btn-${connectorId}`}
            disabled={isProbing}
            onClick={() => onProbeConnector(connectorId)}
            className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            style={{ padding: "4px 10px", fontSize: "11px", whiteSpace: "nowrap" }}
          >
            {isProbing ? connCopy.probingBtn : connCopy.probeBtn}
          </button>
        </div>
      )}

      {probeResult && (
        <div
          data-testid={`connector-probe-result-${connectorId}`}
          role={probeResult.reachable ? "status" : "alert"}
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "8px",
            padding: "5px 8px",
            borderRadius: "4px",
            fontSize: "11px",
            backgroundColor: probeResult.reachable
              ? "rgba(34, 197, 94, 0.08)"
              : "rgba(220, 38, 38, 0.08)",
            border: probeResult.reachable
              ? "1px solid rgba(34, 197, 94, 0.25)"
              : "1px solid rgba(220, 38, 38, 0.25)",
          }}
        >
          <strong>
            {formatI18nTemplate(
              probeResult.reachable ? connCopy.probeReachableTemplate : connCopy.probeUnreachableTemplate,
              {
                status: probeResult.status_code,
                latency: String(probeResult.latency_ms),
              },
            )}
          </strong>
          {probeResult.head_sha && (
            <code style={{ fontFamily: "monospace", fontSize: "10px" }}>
              {formatI18nTemplate(connCopy.probeHeadTemplate, {
                sha: probeResult.head_sha.slice(0, 10),
              })}
            </code>
          )}
          {probeResult.remediation && <span>{probeResult.remediation}</span>}
        </div>
      )}
    </div>
  );
}
