import React, { useEffect, useState } from "react";
import { OrciaIcon } from "../components/icons";
import { OrciaTooltip } from "./RadixDesignSystemPrimitives";
export {
  AssistantInBubbleCitations,
  AssistantReplyBubble,
  AssistantUserQuestionBubble,
  extractMentionedAgentSlug,
  sanitizeAssistantDisplayReply,
  type AssistantInBubbleCitationsProps,
  type AssistantReplyBubbleProps,
  type AssistantUserQuestionBubbleProps,
} from "./AssistantQuestionBubbleAndSanitizer";

export interface UiAssistantRagCitationItem {
  readonly title: string;
  readonly uri: string;
  readonly snippet?: string | null;
  readonly kind?: "source" | "glossary" | "tool";
  readonly detail?: string | null;
  readonly tag?: string;
}

const THINKING_DOT_BASE_STYLE: React.CSSProperties = {
  display: "inline-block",
  width: "6px",
  height: "6px",
  borderRadius: "9999px",
  backgroundColor: "var(--color-action-primary)",
  animation: "orciaThinkingBounce 1.1s infinite ease-in-out",
};

export function ThinkingDots({
  className = "text-action-primary",
  ariaLabel,
}: {
  className?: string;
  ariaLabel?: string;
}): React.JSX.Element {
  return (
    <span
      role="status"
      aria-label={ariaLabel}
      data-testid="assistant-thinking-pulsing-dots"
      style={{ display: "inline-flex", alignItems: "center", gap: "4px" }}
      className={`inline-flex items-center gap-1 ${className}`}
    >
      <span
        style={{ ...THINKING_DOT_BASE_STYLE, animationDelay: "-0.3s" }}
        className="orcia-thinking-dot h-1.5 w-1.5 rounded-full bg-current animate-bounce [animation-delay:-0.3s]"
      />
      <span
        style={{ ...THINKING_DOT_BASE_STYLE, animationDelay: "-0.15s" }}
        className="orcia-thinking-dot h-1.5 w-1.5 rounded-full bg-current animate-bounce [animation-delay:-0.15s]"
      />
      <span
        style={THINKING_DOT_BASE_STYLE}
        className="orcia-thinking-dot h-1.5 w-1.5 rounded-full bg-current animate-bounce"
      />
    </span>
  );
}

export interface AssistantThinkingSliderIndicatorProps {
  readonly statusText: string;
  readonly dotsAriaLabel?: string;
}

export function AssistantThinkingSliderIndicator({
  statusText,
  dotsAriaLabel,
}: AssistantThinkingSliderIndicatorProps): React.JSX.Element {
  return (
    <div
      data-testid="assistant-thinking-slider-indicator"
      role="status"
      aria-live="polite"
      className="w-full max-w-md space-y-1.5 text-xs"
    >
      <div className="flex items-center gap-2 text-text-secondary">
        <ThinkingDots {...(dotsAriaLabel ? { ariaLabel: dotsAriaLabel } : {})} />
        <span>{statusText}</span>
      </div>
      <div
        className="h-1 w-48 overflow-hidden rounded-full bg-surface-secondary"
        aria-hidden="true"
      >
        <div
          data-testid="assistant-thinking-progress-bar"
          className="h-full rounded-full animate-pulse"
          style={{
            width: "65%",
            backgroundColor: "var(--color-action-primary)",
          }}
        />
      </div>
    </div>
  );
}

export interface AssistantResponseFooterLabels {
  readonly likeLabel: string;
  readonly dislikeLabel: string;
  readonly copyLabel: string;
  readonly copiedLabel: string;
  readonly regenerateLabel: string;
  readonly saveDraftLabel: string;
  readonly draftSavedLabel: string;
  readonly continueProcessLabel: string;
  readonly detailsLabel: string;
  readonly consultedSourcesHeading: string;
  readonly actionsToolbarAriaLabel: string;
  readonly deepenFallbackLabel: string;
  readonly feedbackThanksText: string;
  readonly modelPrefix: string;
  readonly effortPrefix: string;
  readonly defaultModelLabel?: string;
  readonly defaultEffortLabel?: string;
}

export interface AssistantResponseFooterActionsAndCitationsProps {
  readonly responseText: string;
  readonly labels: AssistantResponseFooterLabels;
  readonly modelLabel?: string;
  readonly effortLabel?: string;
  readonly ragCitations?: readonly UiAssistantRagCitationItem[];
  readonly hideCitations?: boolean;
  readonly initialFeedback?: "LIKE" | "DISLIKE" | null;
  readonly canDeepen?: boolean;
  readonly lowEvidence?: boolean;
  readonly deepenLabel?: string;
  readonly deepenLowEvidenceLabel?: string;
  readonly onDeepen?: () => void;
  readonly onRegenerate?: () => void;
  readonly onSaveDraft?: (content: string) => void;
  readonly onContinueInProcess?: (content: string) => void;
  readonly onFeedbackChange?: (feedback: "LIKE" | "DISLIKE" | null) => void;
  readonly onInspectCitation?: (source: UiAssistantRagCitationItem, index: number) => void;
}

export function AssistantResponseFooterActionsAndCitations({
  responseText,
  labels,
  modelLabel,
  effortLabel,
  ragCitations = [],
  hideCitations = false,
  initialFeedback = null,
  canDeepen = false,
  lowEvidence = false,
  deepenLabel,
  deepenLowEvidenceLabel,
  onDeepen,
  onRegenerate,
  onSaveDraft,
  onContinueInProcess,
  onFeedbackChange,
  onInspectCitation,
}: AssistantResponseFooterActionsAndCitationsProps): React.JSX.Element {
  const [feedback, setFeedback] = useState<"LIKE" | "DISLIKE" | null>(initialFeedback);
  const [copied, setCopied] = useState<boolean>(false);
  const [draftSaved, setDraftSaved] = useState<boolean>(false);
  const [detailsOpen, setDetailsOpen] = useState<boolean>(false);
  const [citationsOpen, setCitationsOpen] = useState<boolean>(false);

  useEffect(() => {
    setFeedback(initialFeedback ?? null);
  }, [initialFeedback]);

  useEffect(() => {
    if (!copied) return;
    const timer = setTimeout(() => setCopied(false), 2000);
    return () => clearTimeout(timer);
  }, [copied]);

  const handleToggleLike = () => {
    const next = feedback === "LIKE" ? null : "LIKE";
    setFeedback(next);
    onFeedbackChange?.(next);
  };

  const handleToggleDislike = () => {
    const next = feedback === "DISLIKE" ? null : "DISLIKE";
    setFeedback(next);
    onFeedbackChange?.(next);
  };

  const handleCopy = () => {
    setCopied(true);
    if (typeof navigator !== "undefined" && typeof navigator.clipboard?.writeText === "function") {
      void navigator.clipboard.writeText(responseText).catch((err: unknown) => {
        if (typeof console !== "undefined") {
          console.debug("[orcia:clipboard]", err instanceof Error ? err.message : String(err));
        }
      });
    }
  };

  const handleSaveDraft = () => {
    setDraftSaved(true);
    onSaveDraft?.(responseText);
  };

  const likeLabel = labels.likeLabel;
  const dislikeLabel = labels.dislikeLabel;
  const copyLabel = copied ? labels.copiedLabel : labels.copyLabel;
  const regenerateLabel = labels.regenerateLabel;
  const saveDraftLabel = draftSaved ? labels.draftSavedLabel : labels.saveDraftLabel;
  const continueProcessLabel = labels.continueProcessLabel;
  const detailsLabel = labels.detailsLabel;
  const resolvedModelLabel = modelLabel ?? labels.defaultModelLabel ?? "";
  const resolvedEffortLabel = effortLabel ?? labels.defaultEffortLabel ?? "";
  const iconBtnClass = "h-7 w-7 inline-flex items-center justify-center rounded-md border-0 bg-transparent text-xs text-text-secondary hover:bg-surface-secondary hover:text-text-primary transition-colors";
  const activeFeedbackStyle: React.CSSProperties = { backgroundColor: "var(--color-action-primary)", color: "var(--color-primary-foreground)" };

  return (
    <div className="space-y-2 pt-1.5">
      {!hideCitations && ragCitations.length > 0 && (
        <div className="space-y-1.5">
          <button
            type="button"
            data-testid="assistant-citations-toggle-btn"
            aria-expanded={citationsOpen}
            onClick={() => setCitationsOpen((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-full border border-border-subtle bg-surface-secondary px-2.5 py-0.5 text-[11px] font-medium text-text-secondary hover:text-text-primary"
          >
            <OrciaIcon name="document" size={12} />
            <span>
              {labels.consultedSourcesHeading} ({ragCitations.length})
            </span>
            <OrciaIcon name={citationsOpen ? "chevronDown" : "chevronRight"} size={12} />
          </button>
          {citationsOpen && (
            <div data-testid="assistant-rag-citations-list" className="flex flex-wrap items-center gap-1.5">
              {ragCitations.map((source, index) => (
                <a
                  key={`${source.uri}-${index}`}
                  href={source.uri}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-testid={`assistant-rag-citation-link-${index}`}
                  onClick={(e) => {
                    if (onInspectCitation) {
                      e.preventDefault();
                      onInspectCitation(source, index);
                    }
                  }}
                  className="inline-flex items-center gap-1 rounded-full bg-surface-secondary px-2.5 py-0.5 text-[11px] font-medium text-action-primary hover:underline"
                >
                  <OrciaIcon name="document" /> {source.title} <OrciaIcon name="externalLink" />
                </a>
              ))}
            </div>
          )}
        </div>
      )}

      <div data-testid="assistant-response-actions-bar" role="toolbar" aria-label={labels.actionsToolbarAriaLabel} className="flex flex-wrap items-center gap-1">
        <OrciaTooltip content={likeLabel}><button type="button" data-testid="assistant-action-like-btn" aria-label={likeLabel} title={likeLabel} aria-pressed={feedback === "LIKE"} onClick={handleToggleLike} style={feedback === "LIKE" ? activeFeedbackStyle : undefined} className={iconBtnClass}><OrciaIcon name="like" size={14} /></button></OrciaTooltip>
        <OrciaTooltip content={dislikeLabel}><button type="button" data-testid="assistant-action-dislike-btn" aria-label={dislikeLabel} title={dislikeLabel} aria-pressed={feedback === "DISLIKE"} onClick={handleToggleDislike} style={feedback === "DISLIKE" ? activeFeedbackStyle : undefined} className={iconBtnClass}><OrciaIcon name="dislike" size={14} /></button></OrciaTooltip>
        <OrciaTooltip content={copyLabel}><button type="button" data-testid="assistant-action-copy-btn" aria-label={copyLabel} title={copyLabel} onClick={handleCopy} className={iconBtnClass}><OrciaIcon name={copied ? "check" : "copy"} size={14} /></button></OrciaTooltip>
        <OrciaTooltip content={regenerateLabel}><button type="button" data-testid="assistant-action-regenerate-btn" aria-label={regenerateLabel} title={regenerateLabel} onClick={() => onRegenerate?.()} className={iconBtnClass}><OrciaIcon name="regenerate" size={14} /></button></OrciaTooltip>
        {onSaveDraft ? (
          <OrciaTooltip content={saveDraftLabel}><button type="button" data-testid="assistant-action-save-draft-btn" aria-label={saveDraftLabel} title={saveDraftLabel} onClick={handleSaveDraft} className={iconBtnClass}><OrciaIcon name={draftSaved ? "check" : "document"} size={14} /></button></OrciaTooltip>
        ) : null}
        <button
          type="button"
          data-testid="assistant-action-continue-process-btn"
          aria-label={continueProcessLabel}
          title={continueProcessLabel}
          onClick={() => onContinueInProcess?.(responseText)}
          style={{
            backgroundColor: "var(--color-badge-cobalt-bg)",
            borderColor: "var(--color-badge-cobalt-border)",
            color: "var(--color-badge-cobalt-fg)",
          }}
          className="ml-1 inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] font-medium whitespace-nowrap transition-opacity hover:opacity-90"
        >
          <OrciaIcon name="processes" size={12} />
          <span>{continueProcessLabel}</span>
        </button>
        <OrciaTooltip content={detailsLabel}><button type="button" data-testid="assistant-action-details-btn" aria-label={detailsLabel} title={detailsLabel} aria-expanded={detailsOpen} onClick={() => setDetailsOpen((prev) => !prev)} className={iconBtnClass}><OrciaIcon name="moreHorizontal" size={14} /></button></OrciaTooltip>
        {canDeepen && onDeepen ? (
          <button
            type="button"
            data-testid="assistant-deepen-turn-btn"
            data-low-evidence={lowEvidence ? "true" : "false"}
            onClick={onDeepen}
            style={
              lowEvidence
                ? {
                    backgroundColor: "var(--color-action-primary)",
                    color: "var(--color-primary-foreground)",
                  }
                : undefined
            }
            className={
              lowEvidence
                ? "ml-1 inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-semibold transition-opacity hover:opacity-95 whitespace-nowrap"
                : "ml-1 inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-surface-card px-2.5 py-1 text-[11px] font-medium text-text-primary hover:bg-[var(--color-surface-hover)] whitespace-nowrap"
            }
          >
            <OrciaIcon name="search" size={12} />
            <span>
              {lowEvidence && deepenLowEvidenceLabel
                ? deepenLowEvidenceLabel
                : deepenLabel ?? labels.deepenFallbackLabel}
            </span>
          </button>
        ) : null}
      </div>

      {feedback !== null && (
        <div
          role="status"
          data-testid="assistant-feedback-thanks-banner"
          data-feedback-value={feedback}
          className="inline-flex items-center gap-2 rounded-lg border border-border-subtle bg-surface-secondary px-3 py-1.5 text-[11px] font-medium text-text-primary shadow-sm"
        >
          <span>{labels.feedbackThanksText}</span>
          <span className="text-text-secondary">
            · {feedback === "LIKE" ? likeLabel : dislikeLabel}
          </span>
        </div>
      )}

      {detailsOpen && (
        <div data-testid="assistant-response-details-popover" className="inline-flex flex-wrap items-center gap-2 rounded-md bg-surface-secondary px-2.5 py-1 text-[11px] text-text-secondary">
          <span>{labels.modelPrefix} <strong className="font-medium text-text-primary">{resolvedModelLabel}</strong></span>
          <OrciaIcon name="bulletDot" />
          <span>{labels.effortPrefix} <strong className="font-medium text-text-primary">{resolvedEffortLabel}</strong></span>
        </div>
      )}
    </div>
  );
}
