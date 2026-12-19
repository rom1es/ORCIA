import { createOrciaApiClient, type PinnedMcpAppItem } from "@orcia/api-client";
import { OrciaAlertBanner, StatusBadge } from "@orcia/ui";
import React, { useCallback, useEffect, useState } from "react";
import { resolveLocaleForFlag } from "../../../i18n";
import { getPluginGovernanceLabels } from "../../../i18n/locales/plugin_governance_labels";
import { formatRfc9457ErrorToBanner } from "../../../lib/formatRfc9457ErrorToBanner";
import { resolveWebApiBaseUrl, useAuthSessionStore } from "../../../stores/authSessionStore";

export interface Tier2PluginGovernancePanelProps {
  readonly isFr: boolean;
}

const APPROVER_ROLES = new Set(["PLATFORM_ADMIN", "SECOPS"]);

export function Tier2PluginGovernancePanel({
  isFr,
}: Tier2PluginGovernancePanelProps): React.JSX.Element {
  const copy = getPluginGovernanceLabels(isFr);
  const locale = resolveLocaleForFlag(isFr);
  const roles = useAuthSessionStore((s) => s.roles);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const canApprove = !readOnlyObserver && roles.some((r) => APPROVER_ROLES.has(r));

  const [approvedDigests, setApprovedDigests] = useState<readonly string[]>([]);
  const [executeApprovedDigests, setExecuteApprovedDigests] = useState<readonly string[]>([]);
  const [pinnedApps, setPinnedApps] = useState<readonly PinnedMcpAppItem[]>([]);
  const [etag, setEtag] = useState<string>("");
  const [digestInput, setDigestInput] = useState<string>("");
  const [isSaving, setIsSaving] = useState(false);
  const [feedback, setFeedback] = useState<{ readonly tone: "emerald" | "crimson"; readonly message: string } | null>(null);

  const loadState = useCallback(async () => {
    const client = createOrciaApiClient({ baseUrl: resolveWebApiBaseUrl(), locale });
    try {
      const res = await client.listAdminMcpApps();
      setApprovedDigests(res.approved_digests ?? []);
      setExecuteApprovedDigests(res.execute_approved_digests ?? []);
      setPinnedApps(res.items ?? []);
      setEtag(res.etag ?? "");
    } catch (err: unknown) {
      setFeedback({
        tone: "crimson",
        message: formatRfc9457ErrorToBanner(err, locale, copy.tier2PanelTitle).fullText,
      });
    }
  }, [copy.tier2PanelTitle, locale]);

  useEffect(() => {
    void loadState();
  }, [loadState]);

  const submitAllowlist = async (nextDigests: readonly string[], action: "approve" | "revoke") => {
    if (!canApprove || !etag) return;
    setIsSaving(true);
    setFeedback(null);
    const client = createOrciaApiClient({ baseUrl: resolveWebApiBaseUrl(), locale });
    try {
      const pinnedMap: Record<string, unknown> = {};
      for (const app of pinnedApps) {
        pinnedMap[app.ui_uri] = { ...app };
      }
      const updated = await client.patchTier2PluginAllowlist(
        nextDigests,
        etag,
        pinnedMap,
        executeApprovedDigests,
      );
      const val = updated.value_jsonb;
      setApprovedDigests(Array.isArray(val?.approved_digests) ? (val.approved_digests as string[]) : nextDigests);
      setEtag(updated.etag);
      setDigestInput("");
      setFeedback({
        tone: "emerald",
        message: action === "approve" ? copy.digestApprovedFeedback : copy.digestRevokedFeedback,
      });
    } catch (err: unknown) {
      setFeedback({
        tone: "crimson",
        message: formatRfc9457ErrorToBanner(err, locale, copy.tier2PanelTitle).fullText,
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleApprove = () => {
    const raw = digestInput.trim().toLowerCase();
    if (!raw) return;
    const normalized = raw.startsWith("sha256:") ? raw : `sha256:${raw}`;
    const merged = Array.from(new Set([...approvedDigests, normalized])).sort();
    void submitAllowlist(merged, "approve");
  };

  const handleRevoke = (digest: string) => {
    const filtered = approvedDigests.filter((d) => d !== digest);
    void submitAllowlist(filtered, "revoke");
  };

  return (
    <section
      data-testid="tier2-plugin-governance-panel"
      className="orcia-bento-card flex flex-col gap-3"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="m-0 text-sm font-semibold text-[var(--orcia-text-primary)]">
            {copy.tier2PanelTitle}
          </h3>
          <p className="m-0 mt-0.5 text-xs text-[var(--orcia-text-secondary)]">
            {copy.tier2PanelSubtitle}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <StatusBadge label={copy.tier1Badge} tone="emerald" />
          <StatusBadge label={copy.tier2Badge} tone="amber" />
          <StatusBadge label={copy.mcpAppBadge} tone="cobalt" />
        </div>
      </div>

      {feedback ? (
        <OrciaAlertBanner
          tone={feedback.tone}
          role={feedback.tone === "crimson" ? "alert" : "status"}
          testId="tier2-governance-feedback-banner"
        >
          {feedback.message}
        </OrciaAlertBanner>
      ) : null}

      {!canApprove ? (
        <p data-testid="tier2-governance-readonly-notice" className="m-0 text-xs text-[var(--orcia-text-secondary)]">
          {copy.readOnlyNotice}
        </p>
      ) : (
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="text"
            data-testid="tier2-digest-input"
            autoComplete="off"
            data-lpignore="true"
            data-1p-ignore="true"
            data-bwignore="true"
            data-form-type="other"
            value={digestInput}
            onChange={(e) => setDigestInput(e.target.value)}
            placeholder={copy.digestInputPlaceholder}
            disabled={isSaving}
            className="orcia-ds-input flex-1 min-w-[260px] text-xs"
            style={{ fontFamily: "var(--font-mono)" }}
          />
          <button
            type="button"
            data-testid="tier2-approve-digest-btn"
            onClick={handleApprove}
            disabled={isSaving || !digestInput.trim() || !etag}
            className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm"
          >
            {copy.approveDigestBtn}
          </button>
        </div>
      )}

      <div className="flex flex-col gap-1.5">
        <span className="text-[11px] font-semibold text-[var(--orcia-text-secondary)]">
          {copy.approvedDigestsHeading} ({approvedDigests.length})
        </span>
        {approvedDigests.length === 0 ? (
          <p className="m-0 text-xs text-[var(--orcia-text-secondary)]">{copy.noApprovedDigests}</p>
        ) : (
          <ul data-testid="tier2-approved-digests-list" className="m-0 list-none p-0 flex flex-col gap-1.5">
            {approvedDigests.map((digest) => (
              <li
                key={digest}
                className="flex flex-wrap items-center justify-between gap-2 rounded border border-[var(--orcia-border-subtle)] px-2.5 py-1.5 text-xs"
              >
                <span style={{ fontFamily: "var(--font-mono)" }}>{digest}</span>
                {canApprove ? (
                  <button
                    type="button"
                    data-testid={`tier2-revoke-digest-btn-${digest.slice(7, 15)}`}
                    onClick={() => handleRevoke(digest)}
                    disabled={isSaving || !etag}
                    className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
                  >
                    {copy.revokeDigestBtn}
                  </button>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
