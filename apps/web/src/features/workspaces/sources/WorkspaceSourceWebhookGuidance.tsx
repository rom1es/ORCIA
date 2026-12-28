import React, { useEffect, useState } from "react";
import type { Epic18SourcesLabels } from "../../../i18n/locales/workspace_sources_labels";

export interface WorkspaceSourceWebhookGuidanceProps {
  readonly datasourceId?: string | null;
  readonly copy: Epic18SourcesLabels["modal"]["webhookGuidance"];
}

export function WorkspaceSourceWebhookGuidance({
  datasourceId,
  copy,
}: WorkspaceSourceWebhookGuidanceProps): React.ReactElement {
  const [copied, setCopied] = useState(false);

  const trimmedId = datasourceId?.trim() ?? "";
  const isSaved = trimmedId.length > 0;
  const origin = typeof window !== "undefined" && window.location?.origin ? window.location.origin : "";
  const webhookUrl = `${origin}/api/v1/webhooks/datasources/${isSaved ? trimmedId : "<datasource-id>"}`;

  useEffect(() => {
    setCopied(false);
  }, [webhookUrl]);

  const handleCopy = () => {
    const clipboard = typeof navigator !== "undefined" ? navigator.clipboard : undefined;
    if (clipboard && typeof clipboard.writeText === "function") {
      void Promise.resolve(clipboard.writeText(webhookUrl))
        .then(() => setCopied(true))
        .catch((err: unknown) => {
          console.warn("Webhook URL clipboard copy failed", err);
          setCopied(false);
        });
      return;
    }
    setCopied(false);
  };

  return (
    <div
      data-testid="modal-webhook-push-guidance"
      style={{
        padding: "10px",
        borderRadius: "var(--radius-sm)",
        backgroundColor: "var(--color-bg-elevated)",
        border: "1px solid var(--color-border-subtle)",
        display: "flex",
        flexDirection: "column",
        gap: "6px",
      }}
    >
      <div style={{ fontSize: "12px", fontWeight: 600 }}>{copy.title}</div>
      <div style={{ fontSize: "11px", color: "var(--color-text-secondary)" }}>
        {copy.endpointLabel}
      </div>
      <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
        <code
          data-testid="modal-webhook-endpoint-url"
          style={{
            flex: 1,
            fontSize: "11px",
            padding: "5px 8px",
            borderRadius: "var(--radius-sm)",
            backgroundColor: "var(--color-surface-card)",
            border: "1px solid var(--color-border)",
            overflowWrap: "anywhere",
          }}
        >
          {webhookUrl}
        </code>
        <button
          type="button"
          data-testid="modal-webhook-copy-url-btn"
          className="orcia-ds-btn orcia-ds-btn-secondary"
          onClick={handleCopy}
        >
          {copied ? copy.copiedUrlBtn : copy.copyUrlBtn}
        </button>
      </div>
      {!isSaved ? (
        <div
          data-testid="modal-webhook-unsaved-hint"
          style={{ fontSize: "11px", color: "var(--color-text-secondary)" }}
        >
          {copy.unsavedPlaceholderHint}
        </div>
      ) : null}
      <div style={{ display: "flex", flexDirection: "column", gap: "2px", fontSize: "11px" }}>
        <span>{copy.step1Endpoint}</span>
        <span>{copy.step2Secret}</span>
        <span>{copy.step3SignatureHeader}</span>
      </div>
    </div>
  );
}
