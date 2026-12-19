import React, { useMemo } from "react";
import { StatusBadge } from "../../primitives/StatusBadge";
import { OrciaIcon } from "../icons";
import { PluginWebviewFrame } from "../PluginWebviewFrame";
import type {
  PluginWebviewFallbackReason,
  PluginWebviewManifest,
  PluginWebviewToolCallRequest,
  PluginWebviewToolCallResult,
} from "../pluginWebviewProtocol";

export interface McpAppWebviewCardLabels {
  readonly pinnedBadge: string;
  readonly unpinnedFallbackTitle: string;
  readonly unpinnedFallbackDetail: string;
  readonly runtimeTierLabel: string;
  readonly digestLabel: string;
  readonly renderErrorLabel: string;
}

export interface McpAppWebviewCardProps {
  readonly uiUri: string;
  readonly title?: string;
  readonly assetSha256?: string | null;
  readonly sri?: string | null;
  readonly mimeType?: string;
  readonly allowWasm?: boolean;
  readonly declaredTools?: readonly string[];
  readonly payload?: string;
  readonly runtimeScript?: string | null;
  readonly theme?: "light" | "dark";
  readonly labels?: Partial<McpAppWebviewCardLabels>;
  readonly className?: string;
  readonly onCallTool?: (
    request: PluginWebviewToolCallRequest,
  ) => Promise<PluginWebviewToolCallResult>;
  readonly onRenderError?: (message: string, reason: PluginWebviewFallbackReason) => void;
  readonly onSecurityViolation?: (detail: string, toolName?: string) => void;
}

function shortDigest(sha?: string | null): string {
  if (!sha) return "";
  const clean = sha.replace(/^sha256:/i, "");
  return clean.length > 12 ? `${clean.slice(0, 12)}...` : clean;
}

export function McpAppWebviewCard({
  uiUri,
  title,
  assetSha256,
  sri,
  mimeType = "text/html; charset=utf-8",
  allowWasm = false,
  declaredTools = [],
  payload = "{}",
  runtimeScript,
  theme = "light",
  labels,
  className = "",
  onCallTool,
  onRenderError,
  onSecurityViolation,
}: McpAppWebviewCardProps): React.JSX.Element {
  const copy: McpAppWebviewCardLabels = useMemo(
    () => ({
      pinnedBadge: labels?.pinnedBadge ?? "",
      unpinnedFallbackTitle: labels?.unpinnedFallbackTitle ?? "",
      unpinnedFallbackDetail: labels?.unpinnedFallbackDetail ?? "",
      runtimeTierLabel: labels?.runtimeTierLabel ?? "",
      digestLabel: labels?.digestLabel ?? "",
      renderErrorLabel: labels?.renderErrorLabel ?? "",
    }),
    [labels],
  );

  const normalizedUri = uiUri.trim();
  const isPinned = Boolean(
    normalizedUri.toLowerCase().startsWith("ui://") &&
      assetSha256 &&
      assetSha256.trim().length >= 64 &&
      runtimeScript &&
      runtimeScript.trim().length > 0,
  );

  const manifest: PluginWebviewManifest = useMemo(
    () => ({
      pluginId: `mcp-app:${normalizedUri}`,
      declaredTools: [...declaredTools],
      allowWasm,
    }),
    [allowWasm, declaredTools, normalizedUri],
  );

  return (
    <div
      data-testid="mcp-app-webview-card"
      data-ui-uri={normalizedUri}
      data-pinned={isPinned ? "true" : "false"}
      className={`orcia-ds-card flex flex-col gap-2 p-3 ${className}`.trim()}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <OrciaIcon name="shield" size={14} />
          <span className="text-xs font-semibold truncate">{title || normalizedUri}</span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <StatusBadge
            testId="mcp-app-tier-badge"
            label={copy.runtimeTierLabel}
            tone="cobalt"
          />
          {isPinned ? (
            <StatusBadge
              testId="mcp-app-pinned-badge"
              label={copy.pinnedBadge}
              tone="emerald"
            />
          ) : (
            <StatusBadge
              testId="mcp-app-unpinned-badge"
              label={copy.unpinnedFallbackTitle}
              tone="amber"
            />
          )}
        </div>
      </div>

      {isPinned ? (
        <>
          <div className="flex flex-wrap items-center gap-3 text-[11px] text-[var(--orcia-text-secondary)]">
            <span data-testid="mcp-app-digest" style={{ fontFamily: "var(--font-mono)" }}>
              {copy.digestLabel}: {shortDigest(assetSha256)}
            </span>
            <span>{mimeType}</span>
            {sri ? (
              <span style={{ fontFamily: "var(--font-mono)" }}>{sri.slice(0, 18)}...</span>
            ) : null}
          </div>
          <PluginWebviewFrame
            manifest={manifest}
            payload={payload}
            runtimeScript={runtimeScript || ""}
            title={title || normalizedUri}
            theme={theme}
            iframeTestId="mcp-app-webview-iframe"
            fallbackTestId="mcp-app-webview-fallback"
            onCallTool={onCallTool}
            onRenderError={onRenderError}
            onSecurityViolation={onSecurityViolation}
            renderFallback={(_reason, message) => (
              <div
                data-testid="mcp-app-render-fallback"
                className="orcia-ds-alert orcia-ds-alert-amber text-xs p-2"
              >
                <strong>{copy.renderErrorLabel}:</strong> {message}
              </div>
            )}
          />
        </>
      ) : (
        <div
          data-testid="mcp-app-unpinned-fallback"
          className="rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-card)] p-3 text-xs text-[var(--orcia-text-secondary)]"
          role="status"
        >
          <p className="m-0 font-semibold text-[var(--orcia-text-primary)]">
            {copy.unpinnedFallbackTitle}
          </p>
          <p className="m-0 mt-1">{copy.unpinnedFallbackDetail}</p>
        </div>
      )}
    </div>
  );
}
