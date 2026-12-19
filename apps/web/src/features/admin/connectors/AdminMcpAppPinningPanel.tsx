import { createOrciaApiClient, type PinnedMcpAppItem } from "@orcia/api-client";
import { OrciaAlertBanner, StatusBadge } from "@orcia/ui";
import React, { useCallback, useEffect, useState } from "react";
import { resolveLocaleForFlag } from "../../../i18n";
import { getPluginGovernanceLabels } from "../../../i18n/locales/plugin_governance_labels";
import { formatRfc9457ErrorToBanner } from "../../../lib/formatRfc9457ErrorToBanner";
import { resolveWebApiBaseUrl } from "../../../stores/authSessionStore";

export interface AdminMcpAppPinningPanelProps {
  readonly isFr: boolean;
  readonly canMutate: boolean;
}

export function AdminMcpAppPinningPanel({
  isFr,
  canMutate,
}: AdminMcpAppPinningPanelProps): React.JSX.Element {
  const copy = getPluginGovernanceLabels(isFr);
  const locale = resolveLocaleForFlag(isFr);

  const [items, setItems] = useState<readonly PinnedMcpAppItem[]>([]);
  const [etag, setEtag] = useState<string>("");
  const [uiUri, setUiUri] = useState<string>("");
  const [snapshotContent, setSnapshotContent] = useState<string>("");
  const [toolsCsv, setToolsCsv] = useState<string>("");
  const [isSaving, setIsSaving] = useState(false);
  const [feedback, setFeedback] = useState<{ readonly tone: "emerald" | "crimson"; readonly message: string } | null>(null);

  const loadPinned = useCallback(async () => {
    const client = createOrciaApiClient({ baseUrl: resolveWebApiBaseUrl(), locale });
    try {
      const res = await client.listAdminMcpApps();
      setItems(res.items ?? []);
      setEtag(res.etag ?? "");
    } catch (err: unknown) {
      setFeedback({
        tone: "crimson",
        message: formatRfc9457ErrorToBanner(err, locale, copy.mcpPinPanelTitle).fullText,
      });
    }
  }, [copy.mcpPinPanelTitle, locale]);

  useEffect(() => {
    void loadPinned();
  }, [loadPinned]);

  const handlePin = async () => {
    if (!canMutate || !uiUri.trim() || !snapshotContent.trim()) return;
    setIsSaving(true);
    setFeedback(null);
    const client = createOrciaApiClient({ baseUrl: resolveWebApiBaseUrl(), locale });
    try {
      const declaredTools = toolsCsv
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
      const pinned = await client.pinAdminMcpApp(
        {
          ui_uri: uiUri.trim(),
          snapshot_content: snapshotContent,
          declared_tools: declaredTools,
        },
        etag || undefined,
      );
      setEtag(pinned.etag ?? etag);
      setUiUri("");
      setSnapshotContent("");
      setToolsCsv("");
      setFeedback({ tone: "emerald", message: copy.mcpPinnedFeedback });
      await loadPinned();
    } catch (err: unknown) {
      setFeedback({
        tone: "crimson",
        message: formatRfc9457ErrorToBanner(err, locale, copy.mcpPinPanelTitle).fullText,
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleRevoke = async (targetUri: string) => {
    if (!canMutate || !etag) return;
    setIsSaving(true);
    setFeedback(null);
    const client = createOrciaApiClient({ baseUrl: resolveWebApiBaseUrl(), locale });
    try {
      const res = await client.revokeAdminMcpApp(targetUri, etag);
      setEtag(res.etag ?? etag);
      setFeedback({ tone: "emerald", message: copy.mcpRevokedFeedback });
      await loadPinned();
    } catch (err: unknown) {
      setFeedback({
        tone: "crimson",
        message: formatRfc9457ErrorToBanner(err, locale, copy.mcpPinPanelTitle).fullText,
      });
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <section
      data-testid="admin-mcp-app-pinning-panel"
      className="orcia-bento-card flex flex-col gap-3"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="m-0 text-sm font-semibold text-[var(--orcia-text-primary)]">
            {copy.mcpPinPanelTitle}
          </h3>
          <p className="m-0 mt-0.5 text-xs text-[var(--orcia-text-secondary)]">
            {copy.mcpPinPanelSubtitle}
          </p>
        </div>
        <StatusBadge label={copy.mcpAppBadge} tone="cobalt" />
      </div>

      {feedback ? (
        <OrciaAlertBanner
          tone={feedback.tone}
          role={feedback.tone === "crimson" ? "alert" : "status"}
          testId="admin-mcp-pin-feedback-banner"
        >
          {feedback.message}
        </OrciaAlertBanner>
      ) : null}

      {canMutate ? (
        <div className="flex flex-col gap-2">
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <label className="flex flex-col gap-1 text-xs">
              <span className="font-medium text-[var(--orcia-text-secondary)]">{copy.mcpUriLabel}</span>
              <input
                type="text"
                data-testid="admin-mcp-pin-uri-input"
                autoComplete="off"
                data-lpignore="true"
                data-1p-ignore="true"
                data-bwignore="true"
                data-form-type="other"
                value={uiUri}
                onChange={(e) => setUiUri(e.target.value)}
                placeholder={copy.mcpUriPlaceholder}
                disabled={isSaving}
                className="orcia-ds-input text-xs"
              />
            </label>
            <label className="flex flex-col gap-1 text-xs">
              <span className="font-medium text-[var(--orcia-text-secondary)]">{copy.mcpToolsLabel}</span>
              <input
                type="text"
                data-testid="admin-mcp-pin-tools-input"
                autoComplete="off"
                data-lpignore="true"
                data-1p-ignore="true"
                data-bwignore="true"
                data-form-type="other"
                value={toolsCsv}
                onChange={(e) => setToolsCsv(e.target.value)}
                placeholder={copy.mcpToolsPlaceholder}
                disabled={isSaving}
                className="orcia-ds-input text-xs"
              />
            </label>
          </div>
          <label className="flex flex-col gap-1 text-xs">
            <span className="font-medium text-[var(--orcia-text-secondary)]">{copy.mcpSnapshotLabel}</span>
            <textarea
              data-testid="admin-mcp-pin-snapshot-input"
              autoComplete="off"
              data-lpignore="true"
              data-1p-ignore="true"
              data-bwignore="true"
              data-form-type="other"
              value={snapshotContent}
              onChange={(e) => setSnapshotContent(e.target.value)}
              placeholder={copy.mcpSnapshotPlaceholder}
              disabled={isSaving}
              rows={2}
              className="orcia-ds-input text-xs"
              style={{ fontFamily: "var(--font-mono)" }}
            />
          </label>
          <div>
            <button
              type="button"
              data-testid="admin-mcp-pin-submit-btn"
              onClick={() => void handlePin()}
              disabled={isSaving || !uiUri.trim() || !snapshotContent.trim() || !etag}
              className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm"
            >
              {copy.mcpPinBtn}
            </button>
          </div>
        </div>
      ) : null}

      {items.length === 0 ? (
        <p className="m-0 text-xs text-[var(--orcia-text-secondary)]">{copy.mcpNoPinnedApps}</p>
      ) : (
        <ul data-testid="admin-mcp-pinned-list" className="m-0 list-none p-0 flex flex-col gap-1.5">
          {items.map((item) => (
            <li
              key={item.ui_uri}
              className="flex flex-wrap items-center justify-between gap-2 rounded border border-[var(--orcia-border-subtle)] px-2.5 py-1.5 text-xs"
            >
              <div className="flex flex-col gap-0.5">
                <span className="font-semibold">{item.ui_uri}</span>
                <span
                  className="text-[11px] text-[var(--orcia-text-secondary)]"
                  style={{ fontFamily: "var(--font-mono)" }}
                >
                  {copy.shaLabel}: {item.asset_sha256}
                </span>
              </div>
              {canMutate ? (
                <button
                  type="button"
                  data-testid={`admin-mcp-revoke-btn-${item.ui_uri.replace(/[^a-z0-9]/gi, "-")}`}
                  onClick={() => void handleRevoke(item.ui_uri)}
                  disabled={isSaving || !etag}
                  className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
                >
                  {copy.mcpRevokeBtn}
                </button>
              ) : null}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
