import { OrciaIcon, OrciaSpinner } from "@orcia/ui";
import React, { useEffect, useRef, useState } from "react";
import { formatI18nTemplate, useI18n } from "../../i18n";
import type { TranslationDictionary } from "../../i18n/types";

export interface InboxDisabledBannerProps {
  readonly hasActiveChatModel: boolean;
  readonly hasActiveEmbeddingModel: boolean;
  readonly supportsTools?: boolean;
  readonly activeModelName?: string | null;
  readonly ragSourceCount?: number;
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
  ragSourceCount = 0,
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
  const [popoverOpen, setPopoverOpen] = useState<boolean>(false);
  const [copiedSource, setCopiedSource] = useState<"inline" | "popover" | null>(null);
  const wrapperRef = useRef<HTMLDivElement | null>(null);
  const triggerRef = useRef<HTMLButtonElement | null>(null);

  const closePopover = (restoreFocus: boolean) => {
    setPopoverOpen(false);
    setCopiedSource((prev) => (prev === "popover" ? null : prev));
    if (restoreFocus) {
      triggerRef.current?.focus();
    }
  };

  useEffect(() => {
    if (!popoverOpen) return;
    const handleMouseDown = (event: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target as Node)) {
        closePopover(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        const shouldRestore = Boolean(wrapperRef.current?.contains(document.activeElement));
        closePopover(shouldRestore);
      }
    };
    document.addEventListener("mousedown", handleMouseDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleMouseDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [popoverOpen]);

  const handleCopyRequest = (source: "inline" | "popover") => {
    const requestText = formatI18nTemplate(capCopy.copyRequestTemplate, {
      spaceName: (workspaceName ?? workspaceId).trim() || "ORCIA",
    });
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(requestText).catch((err: unknown) => {
        console.warn("[assistant.capability_copy_request] clipboard write failed:", err);
      });
    }
    setCopiedSource(source);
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
  const popoverRagLabel = isReindexing
    ? formatI18nTemplate(capCopy.embeddingsReindexingTemplate, { progress: progressPercentage })
    : isReindexFailed
      ? capCopy.embeddingsReindexFailedBadge
      : hasActiveEmbeddingModel
        ? formatI18nTemplate(capCopy.popoverRagReadyTemplate, { count: ragSourceCount })
        : capCopy.popoverRagUnconfigured;

  const needsConfiguration =
    !hasActiveChatModel || !hasActiveEmbeddingModel || isReindexFailed || !supportsTools;

  const pillToneClass = !hasActiveChatModel || isReindexFailed || !hasActiveEmbeddingModel || !supportsTools
    ? "border-[var(--color-arbitration-amber)]/35 bg-[var(--color-arbitration-bg)] text-[var(--color-foreground)]"
    : "border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] hover:bg-[var(--color-surface-muted)]";

  const statusTestId = !hasActiveChatModel
    ? "assistant-no-chat-model-banner"
    : !hasActiveEmbeddingModel || isReindexing || isReindexFailed
      ? "assistant-rag-inactive-notice"
      : "assistant-capability-status";

  const pillTitle =
    errorMessage ||
    (!hasActiveChatModel
      ? noChatLabels.bannerDescription
      : isReindexing
        ? ragNoticeLabels.reindexingDescription
        : isReindexFailed
          ? ragNoticeLabels.reindexFailedDescription
          : !hasActiveEmbeddingModel
            ? ragNoticeLabels.noEmbeddingDescription
            : capCopy.popoverTitle);

  return (
    <div ref={wrapperRef} className="relative inline-flex max-w-full flex-wrap items-center gap-2">
      <span
        role={!hasActiveChatModel ? "alert" : "status"}
        data-testid={statusTestId}
        className="inline-flex max-w-full"
      >
        <button
          ref={triggerRef}
          type="button"
          data-testid="assistant-capability-pill"
          aria-expanded={popoverOpen}
          aria-haspopup="dialog"
          aria-controls={popoverOpen ? "assistant-capability-popover" : undefined}
          title={pillTitle}
          onClick={() => {
            if (popoverOpen) {
              closePopover(false);
            } else {
              setPopoverOpen(true);
            }
          }}
          className={`inline-flex max-w-full flex-wrap items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium text-[var(--color-foreground)] transition-colors ${pillToneClass}`}
        >
          {isReindexing ? (
            <OrciaSpinner size="xs" />
          ) : (
            <OrciaIcon
              name={needsConfiguration ? "warning" : "infoBadge"}
              size={13}
              className={
                needsConfiguration
                  ? "text-[var(--color-arbitration-amber)]"
                  : "text-[var(--color-muted-foreground)]"
              }
            />
          )}
          <span data-testid="assistant-capability-model-name" className="truncate font-semibold">
            {modelLabel}
          </span>
          {hasActiveChatModel ? (
            <>
              <OrciaIcon name="bulletDot" size={10} />
              <span
                data-testid={
                  supportsTools
                    ? "assistant-capability-tools-badge"
                    : "assistant-tools-unsupported-notice"
                }
                className="text-[var(--color-muted-foreground)]"
              >
                {toolsLabel}
              </span>
              <OrciaIcon name="bulletDot" size={10} />
              <span
                data-testid="assistant-capability-embeddings-badge"
                className="text-[var(--color-muted-foreground)]"
              >
                {embeddingLabel}
              </span>
            </>
          ) : null}
        </button>
      </span>

      {canConfigureAiModels && isReindexFailed ? (
        <button
          type="button"
          data-testid="assistant-relaunch-reindex-btn"
          onClick={onRelaunchReindex}
          className="inline-flex items-center gap-1 text-[11px] font-medium text-[var(--color-primary-cobalt)] underline hover:opacity-80"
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
            className="shrink-0 text-[11px] font-medium text-[var(--color-primary-cobalt)] underline hover:opacity-80"
          >
            {capCopy.configureInAdminCta}
          </a>
        ) : (
          <span className="inline-flex items-center gap-1.5 text-[11px]">
            <button
              type="button"
              data-testid="assistant-capability-copy-request-btn"
              onClick={() => handleCopyRequest("inline")}
              className="inline-flex items-center gap-1 rounded-full border border-[var(--color-border)] bg-[var(--color-surface-card)] px-2 py-0.5 font-medium text-[var(--color-foreground)] hover:bg-[var(--color-surface-hover)]"
            >
              <OrciaIcon name="copy" size={11} />
              <span>{capCopy.copyRequestCta}</span>
            </button>
            {copiedSource === "inline" ? (
              <span
                role="status"
                data-testid="assistant-capability-copied-feedback"
                className="font-medium text-[var(--color-foreground)]"
              >
                {capCopy.copiedRequestFeedback}
              </span>
            ) : null}
          </span>
        )
      ) : null}

      {popoverOpen ? (
        <div
          id="assistant-capability-popover"
          role="dialog"
          aria-label={capCopy.popoverTitle}
          data-testid="assistant-capability-popover"
          className="absolute bottom-full left-0 z-30 mb-2 w-80 max-w-[calc(100vw-2rem)] space-y-3 rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] p-4 text-xs shadow-xl sm:w-96"
        >
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-[var(--color-foreground)]">
              {capCopy.popoverTitle}
            </span>
            <button
              type="button"
              data-testid="assistant-capability-popover-close-btn"
              aria-label={capCopy.closePopoverAriaLabel}
              onClick={() => closePopover(true)}
              className="rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-muted)] hover:text-[var(--color-foreground)]"
            >
              <OrciaIcon name="times" size={14} />
            </button>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex items-center justify-between gap-2 border-b border-[var(--color-border)] py-1">
              <span className="text-[var(--color-muted-foreground)]">
                {capCopy.popoverModelLabel}
              </span>
              <span className="truncate font-medium text-[var(--color-foreground)]">
                {modelLabel}
              </span>
            </div>
            <div className="flex items-center justify-between gap-2 border-b border-[var(--color-border)] py-1">
              <span className="text-[var(--color-muted-foreground)]">
                {capCopy.popoverToolsLabel}
              </span>
              <span
                className={`font-medium ${
                  supportsTools
                    ? "text-[var(--color-gate-emerald)]"
                    : "text-[var(--color-arbitration-amber)]"
                }`}
              >
                {supportsTools ? capCopy.popoverToolsEnabled : capCopy.popoverToolsDisabled}
              </span>
            </div>
            <div className="flex items-center justify-between gap-2 py-1">
              <span className="text-[var(--color-muted-foreground)]">
                {capCopy.popoverRagLabel}
              </span>
              <span
                className={`font-medium ${
                  hasActiveEmbeddingModel && !isReindexFailed
                    ? "text-[var(--color-gate-emerald)]"
                    : "text-[var(--color-arbitration-amber)]"
                }`}
              >
                {popoverRagLabel}
              </span>
            </div>
            {isReindexFailed && errorMessage ? (
              <div className="rounded-lg border border-[var(--color-arbitration-amber)]/35 bg-[var(--color-arbitration-bg)] px-2.5 py-1.5 text-[11px] text-[var(--color-foreground)]">
                <span className="font-semibold">{capCopy.popoverReindexErrorLabel}: </span>
                <span>{errorMessage}</span>
              </div>
            ) : null}
          </div>

          {needsConfiguration ? (
            <div className="space-y-2 border-t border-[var(--color-border)] pt-2">
              {canConfigureAiModels && isReindexFailed ? (
                <button
                  type="button"
                  data-testid="assistant-capability-popover-relaunch-btn"
                  onClick={() => {
                    onRelaunchReindex();
                  }}
                  className="flex w-full items-center justify-between rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] px-3 py-2 text-xs font-medium text-[var(--color-foreground)] transition-colors hover:bg-[var(--color-surface-hover)]"
                >
                  <span>{ragNoticeLabels.relaunchReindexCta}</span>
                  <OrciaIcon name="regenerate" size={14} />
                </button>
              ) : null}
              {canConfigureAiModels ? (
                <button
                  type="button"
                  data-testid="assistant-capability-popover-configure-btn"
                  onClick={() => {
                    closePopover(false);
                    onNavigateAiModels();
                  }}
                  className="flex w-full items-center justify-between rounded-lg bg-[var(--color-badge-cobalt-bg)] px-3 py-2 text-xs font-medium text-[var(--color-primary-cobalt)] transition-colors hover:opacity-90"
                >
                  <span>{capCopy.configureInAdminCta}</span>
                  <OrciaIcon name="arrowRight" size={14} />
                </button>
              ) : (
                <div className="space-y-2">
                  <p className="text-[11px] leading-relaxed text-[var(--color-muted-foreground)]">
                    {capCopy.nonAdminGuidance}
                  </p>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      data-testid="assistant-capability-popover-copy-btn"
                      onClick={() => handleCopyRequest("popover")}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] px-3 py-1.5 text-xs font-medium text-[var(--color-foreground)] transition-colors hover:bg-[var(--color-surface-hover)]"
                    >
                      <OrciaIcon name="copy" size={13} />
                      <span>{capCopy.copyRequestCta}</span>
                    </button>
                    {copiedSource === "popover" ? (
                      <span
                        role="status"
                        data-testid="assistant-capability-popover-copied-feedback"
                        className="text-[11px] font-medium text-[var(--color-gate-emerald)]"
                      >
                        {capCopy.copiedRequestFeedback}
                      </span>
                    ) : null}
                  </div>
                </div>
              )}
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
