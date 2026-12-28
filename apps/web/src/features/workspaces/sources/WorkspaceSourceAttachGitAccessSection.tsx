import type {
  EnterpriseConnectorItemResponse,
  GitProbeResponse,
} from "@orcia/api-client";
import React from "react";
import { formatI18nTemplate } from "../../../i18n";
import type { Epic18SourcesLabels } from "../../../i18n/locales/workspace_sources_labels";
import type { GitAccessMode } from "./gitSourceOnboardingHelpers";
import { modalInputStyle } from "./WorkspaceSourceAttachCodegraphFields";

export interface WorkspaceSourceAttachGitAccessSectionProps {
  readonly accessMode: GitAccessMode;
  readonly connectorId: string;
  readonly compatibleConnectors: readonly EnterpriseConnectorItemResponse[];
  readonly isWorkspaceLead: boolean;
  readonly sshPublicKey: string | null;
  readonly sshKeyFingerprint: string | null;
  readonly isGeneratingSshKey: boolean;
  readonly isCopiedSshKey: boolean;
  readonly isProbing: boolean;
  readonly probeResult: GitProbeResponse | null;
  readonly gitActionError: string | null;
  readonly canProbe: boolean;
  readonly copy: Epic18SourcesLabels["modal"]["gitOnboarding"];
  readonly onAccessModeChange: (mode: GitAccessMode) => void;
  readonly onConnectorIdChange: (connectorId: string) => void;
  readonly onGenerateSshKey: () => void;
  readonly onCopySshKey: () => void;
  readonly onProbeGit: () => void;
}

export function WorkspaceSourceAttachGitAccessSection({
  accessMode,
  connectorId,
  compatibleConnectors,
  isWorkspaceLead,
  sshPublicKey,
  sshKeyFingerprint,
  isGeneratingSshKey,
  isCopiedSshKey,
  isProbing,
  probeResult,
  gitActionError,
  canProbe,
  copy,
  onAccessModeChange,
  onConnectorIdChange,
  onGenerateSshKey,
  onCopySshKey,
  onProbeGit,
}: WorkspaceSourceAttachGitAccessSectionProps): React.ReactElement {
  const modes: readonly {
    readonly key: GitAccessMode;
    readonly label: string;
    readonly testId: string;
  }[] = [
    { key: "PUBLIC", label: copy.accessModePublic, testId: "modal-git-access-mode-public" },
    { key: "SSH_DEPLOY_KEY", label: copy.accessModeSsh, testId: "modal-git-access-mode-ssh" },
    {
      key: "PLATFORM_CONNECTOR",
      label: copy.accessModeConnector,
      testId: "modal-git-access-mode-connector",
    },
  ];

  return (
    <div
      data-testid="modal-git-access-section"
      style={{
        padding: "10px",
        borderRadius: "var(--radius-sm)",
        backgroundColor: "var(--color-bg-elevated)",
        border: "1px solid var(--color-border-subtle)",
        display: "flex",
        flexDirection: "column",
        gap: "8px",
      }}
    >
      <label style={{ fontSize: "11px", fontWeight: 600 }}>{copy.accessModeLabel}</label>
      <div
        role="radiogroup"
        aria-label={copy.accessModeLabel}
        data-testid="modal-git-access-mode-group"
        style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "6px" }}
      >
        {modes.map((m) => {
          const active = accessMode === m.key;
          return (
            <button
              key={m.key}
              type="button"
              role="radio"
              aria-checked={active}
              data-testid={m.testId}
              onClick={() => onAccessModeChange(m.key)}
              className="orcia-ds-btn orcia-ds-btn-secondary"
              style={{
                fontSize: "11px",
                padding: "5px 8px",
                fontWeight: active ? 700 : 500,
                backgroundColor: active
                  ? "var(--color-action-primary-subtle)"
                  : "var(--color-surface-card)",
                color: active ? "var(--color-action-primary)" : "var(--color-text-primary)",
                borderColor: active ? "var(--color-action-primary)" : "var(--color-border)",
              }}
            >
              {m.label}
            </button>
          );
        })}
      </div>

      {accessMode === "PUBLIC" ? (
        <span style={{ fontSize: "11px", color: "var(--color-muted-foreground)" }}>
          {copy.accessPublicHint}
        </span>
      ) : null}

      {accessMode === "SSH_DEPLOY_KEY" ? (
        <div
          data-testid="modal-git-ssh-panel"
          style={{ display: "flex", flexDirection: "column", gap: "6px" }}
        >
          <span style={{ fontSize: "11px", color: "var(--color-muted-foreground)" }}>
            {copy.accessSshHint}
          </span>
          <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "6px" }}>
            <button
              type="button"
              data-testid="modal-git-generate-ssh-key-btn"
              disabled={!isWorkspaceLead || isGeneratingSshKey || !canProbe}
              onClick={onGenerateSshKey}
              className="orcia-ds-btn orcia-ds-btn-secondary"
              style={{ fontSize: "11px", padding: "4px 10px" }}
            >
              {isGeneratingSshKey
                ? copy.generatingSshKeyBtn
                : sshPublicKey
                  ? copy.rotateSshKeyBtn
                  : copy.generateSshKeyBtn}
            </button>
            {sshKeyFingerprint ? (
              <span
                data-testid="modal-git-ssh-fingerprint"
                style={{
                  padding: "2px 6px",
                  borderRadius: "4px",
                  fontSize: "10px",
                  fontFamily: "monospace",
                  backgroundColor: "var(--color-surface-card)",
                  border: "1px solid var(--color-border-subtle)",
                }}
              >
                {sshKeyFingerprint}
              </span>
            ) : null}
          </div>
          {sshPublicKey ? (
            <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
              <code
                data-testid="modal-git-ssh-public-key"
                style={{
                  fontSize: "10px",
                  fontFamily: "monospace",
                  padding: "4px 6px",
                  borderRadius: "4px",
                  backgroundColor: "var(--color-surface-card)",
                  border: "1px solid var(--color-border-subtle)",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                  flex: 1,
                }}
              >
                {sshPublicKey}
              </code>
              <button
                type="button"
                data-testid="modal-git-copy-ssh-key-btn"
                onClick={onCopySshKey}
                className="orcia-ds-btn orcia-ds-btn-secondary"
                style={{ fontSize: "11px", padding: "4px 8px", whiteSpace: "nowrap" }}
              >
                {isCopiedSshKey ? copy.copiedSshKeyBtn : copy.copySshKeyBtn}
              </button>
            </div>
          ) : null}
        </div>
      ) : null}

      {accessMode === "PLATFORM_CONNECTOR" ? (
        <div
          data-testid="modal-git-connector-panel"
          style={{ display: "flex", flexDirection: "column", gap: "6px" }}
        >
          <select
            data-testid="modal-connector-select"
            value={connectorId}
            onChange={(e) => onConnectorIdChange(e.target.value)}
            style={modalInputStyle}
          >
            <option value="">{copy.connectorSelectPlaceholder}</option>
            {compatibleConnectors.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.connector_kind})
              </option>
            ))}
          </select>
          {compatibleConnectors.length === 0 ? (
            <span
              data-testid="modal-git-no-connectors-hint"
              style={{ fontSize: "11px", color: "var(--color-muted-foreground)" }}
            >
              {copy.noGitConnectorsHint}
            </span>
          ) : null}
        </div>
      ) : null}

      <div style={{ display: "flex", alignItems: "center", gap: "8px", paddingTop: "2px" }}>
        <button
          type="button"
          data-testid="modal-git-probe-btn"
          disabled={isProbing || !canProbe}
          onClick={onProbeGit}
          className="orcia-ds-btn orcia-ds-btn-secondary"
          style={{ fontSize: "11px", padding: "4px 10px" }}
        >
          {isProbing ? copy.probingBtn : copy.probeBtn}
        </button>
      </div>

      {gitActionError ? (
        <div
          role="alert"
          data-testid="modal-git-action-error"
          className="rounded-lg border border-status-danger/40 bg-status-danger/10 p-2 text-xs text-status-danger"
        >
          {gitActionError}
        </div>
      ) : null}

      {probeResult ? (
        <div
          data-testid="modal-git-probe-result"
          role={probeResult.reachable ? "status" : "alert"}
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "6px",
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
              probeResult.reachable ? copy.probeReachableTemplate : copy.probeUnreachableTemplate,
              {
                status: probeResult.status_code,
                latency: String(probeResult.latency_ms),
              },
            )}
          </strong>
          {probeResult.head_sha ? (
            <code style={{ fontFamily: "monospace", fontSize: "10px" }}>
              {formatI18nTemplate(copy.probeHeadTemplate, {
                sha: probeResult.head_sha.slice(0, 10),
              })}
            </code>
          ) : null}
          {probeResult.remediation ? <span>{probeResult.remediation}</span> : null}
        </div>
      ) : null}
    </div>
  );
}
