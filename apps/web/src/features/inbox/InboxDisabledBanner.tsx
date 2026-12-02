import { OrciaIcon, OrciaSpinner } from "@orcia/ui";
import React, { useState } from "react";
import { formatI18nTemplate, useI18n } from "../../i18n";
import type { TranslationDictionary } from "../../i18n/types";

export interface InboxDisabledBannerProps {
  readonly hasActiveChatModel: boolean;
  readonly hasActiveEmbeddingModel: boolean;
  readonly supportsTools?: boolean;
  readonly activeModelName?: string | null;
  readonly isReindexing: boolean;
  readonly isReindexFailed: boolean;
  readonly progressPercentage: number;
  readonly errorMessage: string | null;
  readonly canConfigureAiModels?: boolean;
  readonly workspaceId?: string;
  readonly workspaceName?: string;
  readonly noChatLabels: TranslationDictionary["assistantNoChatModel"];
  readonly ragNoticeLabels: TranslationDictionary["assistantRagNotice"];
  readonly onRelaunchReindex: () => void;
  readonly onNavigateAiModels: () => void;
}

export function InboxDisabledBanner({
  hasActiveChatModel,
  hasActiveEmbeddingModel,
  supportsTools = true,
  activeModelName = null,
  isReindexing,
  isReindexFailed,
  progressPercentage,
  errorMessage,
  canConfigureAiModels = false,
  workspaceId = "",
  workspaceName,
  noChatLabels,
  ragNoticeLabels,
  onRelaunchReindex,
  onNavigateAiModels,
}: InboxDisabledBannerProps): React.JSX.Element {
  const { dictionary } = useI18n();
  const capCopy = dictionary.assistantCapabilityPill;
  const [copiedFeedback, setCopiedFeedback] = useState<string | null>(null);

  const handleCopyRequest = () => {
    const requestText = formatI18nTemplate(capCopy.copyRequestTemplate, {
      spaceName: (workspaceName ?? workspaceId).trim() || "ORCIA",
    });
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(requestText).catch((err: unknown) => {
        console.warn("[assistant.capability_copy_request] clipboard write failed:", err);
      });
    }
    setCopiedFeedback(capCopy.copiedRequestFeedback);
  };

  const modelLabel = !hasActiveChatModel
    ? capCopy.noChatModelLabel
    : activeModelName?.trim() ||
      dictionary.featureInboxAssistant.savedConversations.defaultModelLabel;
  const toolsLabel = supportsTools ? capCopy.toolsActiveBadge : capCopy.toolsDirectOnlyBadge;
  const embeddingLabel = isReindexing
    ? formatI18nTemplate(capCopy.embeddingsReindexingTemplate, { progress: progressPercentage })
    : isReindexFailed
      ? capCopy.embeddingsReindexFailedBadge
      : hasActiveEmbeddingModel
        ? capCopy.embeddingsReadyBadge
        : capCopy.embeddingsInactiveBadge;

  const needsConfiguration =
    !hasActiveChatModel || !hasActiveEmbeddingModel || isReindexFailed || !supportsTools;

  const pillToneClass = !hasActiveChatModel
    ? "border-status-warning/40 bg-status-warning/10 text-text-primary"
    : "border-border-subtle bg-surface-secondary text-text-secondary";

  const statusTestId = !hasActiveChatModel
    ? "assistant-no-chat-model-banner"
    : !hasActiveEmbeddingModel || isReindexing || isReindexFailed
      ? "assistant-rag-inactive-notice"
      : "assistant-capability-status";

  return (
    <div
      data-testid="assistant-capability-pill"
      className={`inline-flex max-w-full flex-wrap items-center gap-2 rounded-full border px-3 py-1 text-[11px] ${pillToneClass}`}
      title={errorMessage || (!hasActiveChatModel ? noChatLabels.bannerDescription : ragNoticeLabels.noEmbeddingDescription)}
    >
      <span
        role={!hasActiveChatModel ? "alert" : "status"}
        data-testid={statusTestId}
        className="inline-flex min-w-0 flex-wrap items-center gap-1.5 font-medium text-text-primary"
      >
        {isReindexing ? (
          <OrciaSpinner size="xs" />
        ) : (
          <OrciaIcon
            name={!hasActiveChatModel || isReindexFailed ? "warning" : "infoBadge"}
            size={13}
          />
        )}
        <span data-testid="assistant-capability-model-name" className="truncate font-semibold">
          {modelLabel}
        </span>
        {hasActiveChatModel ? (
          <>
            <OrciaIcon name="bulletDot" size={10} />
            <span
              data-testid={supportsTools ? "assistant-capability-tools-badge" : "assistant-tools-unsupported-notice"}
              className="text-text-secondary"
            >
              {toolsLabel}
            </span>
            <OrciaIcon name="bulletDot" size={10} />
            <span data-testid="assistant-capability-embeddings-badge" className="text-text-secondary">
              {embeddingLabel}
            </span>
          </>
        ) : null}
      </span>

      {canConfigureAiModels && isReindexFailed ? (
        <button
          type="button"
          data-testid="assistant-relaunch-reindex-btn"
          onClick={onRelaunchReindex}
          className="inline-flex items-center gap-1 font-medium text-action-primary underline hover:opacity-80"
        >
          <OrciaIcon name="regenerate" size={12} />
          <span>{ragNoticeLabels.relaunchReindexCta}</span>
        </button>
      ) : null}

      {needsConfiguration ? (
        canConfigureAiModels ? (
          <a
            href="/admin?tab=models"
            data-testid={
              !hasActiveChatModel
                ? "assistant-configure-chat-model-link"
                : "assistant-configure-embedding-link"
            }
            onClick={(e) => {
              e.preventDefault();
              onNavigateAiModels();
            }}
            className="shrink-0 font-medium text-action-primary underline hover:opacity-80"
          >
            {capCopy.configureInAdminCta}
          </a>
        ) : (
          <span className="inline-flex items-center gap-1.5">
            <button
              type="button"
              data-testid="assistant-capability-copy-request-btn"
              onClick={handleCopyRequest}
              className="inline-flex items-center gap-1 rounded-full border border-border-subtle bg-surface-primary px-2 py-0.5 font-medium text-text-primary hover:bg-surface-elevated"
            >
              <OrciaIcon name="copy" size={11} />
              <span>{capCopy.copyRequestCta}</span>
            </button>
            {copiedFeedback ? (
              <span
                role="status"
                data-testid="assistant-capability-copied-feedback"
                className="font-medium text-text-primary"
              >
                {copiedFeedback}
              </span>
            ) : null}
          </span>
        )
      ) : null}
    </div>
  );
}
