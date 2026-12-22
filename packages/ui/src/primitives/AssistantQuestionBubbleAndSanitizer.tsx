import React, { useState } from "react";
import { OrciaIcon } from "../components/icons";
import type { UiAssistantAttachedFileItem } from "./AssistantPromptPlusAndAutocomplete";
import type { UiAssistantRagCitationItem } from "./AssistantResponseFooterActionsAndCitations";

export function sanitizeAssistantDisplayReply(rawText: string): string {
  if (!rawText) {
    return "";
  }
  let cleaned = rawText.replace(
    /^\s*\[(?:⚡|🛠️|🧠)\s*Vitesse\s*\d[^\]]*\]\s*/i,
    "",
  );
  cleaned = cleaned.replace(
    /Réponse directe générée avec prompt 5 couches \((?:HIT|MISS) Redis\)\s*:\s*/gi,
    "",
  );
  cleaned = cleaned.replace(
    /\s*\(rôle(?:\s+actif)?\s*:\s*PLATFORM_ADMIN\)/gi,
    "",
  );
  cleaned = cleaned.replace(/\bPLATFORM_ADMIN\b/g, "Administrateur");
  cleaned = cleaned.replace(
    /\s*«\s*([^»]+)\s*»\s*(?:\[(?:S\d+|G\d+|O\d+)\]\s*)+(\.?)$/i,
    (_, inner: string, dot: string) => ` « ${inner.trim()} »${dot || "."}`,
  );
  cleaned = cleaned.replace(
    /(?:\s*\[(?:S\d+|G\d+|O\d+)\])+(\.?)\s*$/g,
    (_, trailingDot: string) => (trailingDot ? "." : ""),
  );
  return cleaned.trim();
}

export interface AssistantUserQuestionBubbleProps {
  readonly userPrompt: string;
  readonly isFr?: boolean;
  readonly modelLabel?: string;
  readonly effortLabel?: string;
  readonly attachedFiles?: readonly UiAssistantAttachedFileItem[];
  readonly testId?: string;
}

export function AssistantUserQuestionBubble({
  userPrompt,
  attachedFiles = [],
  testId = "assistant-user-question-bubble",
}: AssistantUserQuestionBubbleProps): React.JSX.Element {
  return (
    <div className="flex flex-col items-end space-y-1">
      <div
        data-testid={testId}
        style={{
          marginLeft: "auto",
          maxWidth: "75%",
          borderRadius: "18px 18px 4px 18px",
          backgroundColor: "var(--color-action-primary)",
          color: "var(--color-primary-foreground)",
          padding: "10px 16px",
          fontWeight: 500,
        }}
        className="text-xs leading-relaxed whitespace-pre-wrap shadow-sm"
      >
        {userPrompt}
      </div>
      {attachedFiles.length > 0 && (
        <div
          data-testid="assistant-user-question-attached-files"
          className="flex flex-wrap justify-end gap-1.5 pt-0.5"
        >
          {attachedFiles.map((file) => (
            <span
              key={file.id}
              data-testid="assistant-user-question-attached-pill"
              className="inline-flex items-center gap-1 rounded-md bg-surface-secondary px-2 py-0.5 text-[11px] font-medium text-text-secondary"
            >
              <OrciaIcon
                name={file.sourceKind === "LOCAL_PC" ? "laptop" : "workspaceFolder"}
              />
              <span>{file.name}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export function extractMentionedAgentSlug(promptText?: string | null): string | null {
  if (!promptText) return null;
  const match = /^\s*@([a-z0-9][a-z0-9_-]*)\b/i.exec(promptText);
  return match?.[1] ?? null;
}

export interface AssistantInBubbleCitationsProps {
  readonly citations: readonly UiAssistantRagCitationItem[];
  readonly heading: string;
  readonly onInspectCitation?: (source: UiAssistantRagCitationItem, index: number) => void;
}

export function AssistantInBubbleCitations({
  citations,
  heading,
  onInspectCitation,
}: AssistantInBubbleCitationsProps): React.JSX.Element | null {
  const [open, setOpen] = useState<boolean>(false);
  if (citations.length === 0) return null;

  return (
    <div
      className="mt-3 border-t pt-2.5 space-y-2"
      style={{ borderColor: "var(--color-border)" }}
    >
      <button
        type="button"
        data-testid="assistant-citations-toggle-btn"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium text-text-secondary transition-colors hover:text-text-primary"
        style={{
          borderColor: "var(--color-border)",
          backgroundColor: "var(--color-surface-base)",
        }}
      >
        <OrciaIcon name="document" size={12} />
        <span>
          {heading} ({citations.length})
        </span>
        <OrciaIcon name={open ? "chevronDown" : "chevronRight"} size={12} />
      </button>
      {open && (
        <div
          data-testid="assistant-rag-citations-list"
          className="space-y-1.5"
        >
          {citations.map((item, index) => {
            const detailText = item.detail ?? item.snippet ?? null;
            const isGlossary = item.kind === "glossary";
            const isTool = item.kind === "tool";
            if (isGlossary || isTool || (!item.uri && !onInspectCitation)) {
              return (
                <div
                  key={`${item.kind ?? "source"}-${item.tag ?? item.title}-${index}`}
                  data-testid={`assistant-rag-citation-card-${index}`}
                  className="flex items-start gap-2 rounded-lg border px-3 py-2 text-xs text-text-secondary"
                  style={{
                    borderColor: "var(--color-border)",
                    backgroundColor: "var(--color-surface-base)",
                  }}
                >
                  <span
                    className="mt-0.5 shrink-0"
                    style={isGlossary ? { color: "var(--color-action-primary)" } : undefined}
                  >
                    <OrciaIcon name={isGlossary ? "bookOpen" : isTool ? "tools" : "document"} size={13} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5 font-medium text-text-primary">
                      {item.tag ? (
                        <span
                          className="rounded px-1.5 py-0.5 text-[10px] font-semibold"
                          style={{
                            backgroundColor: "var(--color-badge-cobalt-bg)",
                            color: "var(--color-badge-cobalt-fg)",
                          }}
                        >
                          {item.tag}
                        </span>
                      ) : null}
                      <span className="truncate">{item.title}</span>
                    </div>
                    {detailText ? (
                      <div className="mt-0.5 text-[11px] leading-snug text-text-secondary">
                        {detailText}
                      </div>
                    ) : null}
                  </div>
                </div>
              );
            }
            return (
              <a
                key={`${item.uri}-${index}`}
                href={item.uri}
                target="_blank"
                rel="noopener noreferrer"
                data-testid={`assistant-rag-citation-link-${index}`}
                onClick={(e) => {
                  if (onInspectCitation) {
                    e.preventDefault();
                    onInspectCitation(item, index);
                  }
                }}
                className="flex items-start gap-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] px-3 py-2 text-xs text-text-secondary transition-colors hover:border-[var(--color-badge-cobalt-border)] hover:bg-[var(--color-surface-hover)]"
              >
                <span className="mt-0.5 shrink-0 text-text-secondary">
                  <OrciaIcon name="document" size={13} />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-1.5 font-medium text-text-primary">
                    {item.tag ? (
                      <span
                        className="rounded px-1.5 py-0.5 text-[10px] font-semibold"
                        style={{
                          backgroundColor: "var(--color-badge-cobalt-bg)",
                          color: "var(--color-badge-cobalt-fg)",
                        }}
                      >
                        {item.tag}
                      </span>
                    ) : null}
                    <span className="truncate">{item.title}</span>
                    <span className="shrink-0 text-action-primary">
                      <OrciaIcon name="externalLink" size={11} />
                    </span>
                  </div>
                  {detailText ? (
                    <div className="mt-0.5 text-[11px] leading-snug text-text-secondary">
                      {detailText}
                    </div>
                  ) : null}
                </div>
              </a>
            );
          })}
        </div>
      )}
    </div>
  );
}

export interface AssistantReplyBubbleProps {
  readonly children: React.ReactNode;
  readonly agentSlug?: string | null;
  readonly citationsSlot?: React.ReactNode;
  readonly testId?: string;
}

export function AssistantReplyBubble({
  children,
  agentSlug = null,
  citationsSlot = null,
  testId = "assistant-reply-bubble",
}: AssistantReplyBubbleProps): React.JSX.Element {
  return (
    <div
      data-testid={testId}
      className="rounded-xl border px-4 py-3.5 text-xs leading-relaxed text-text-primary shadow-sm"
      style={{
        backgroundColor: "var(--color-surface-card)",
        borderColor: "var(--color-border)",
      }}
    >
      {agentSlug ? (
        <div
          data-testid="assistant-reply-agent-badge"
          className="mb-2 inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-[11px] font-semibold"
          style={{
            backgroundColor: "var(--color-badge-cobalt-bg)",
            borderColor: "var(--color-badge-cobalt-border)",
            color: "var(--color-badge-cobalt-fg)",
          }}
        >
          <OrciaIcon name="agents" size={12} />
          <span>@{agentSlug}</span>
        </div>
      ) : null}
      <div>{children}</div>
      {citationsSlot}
    </div>
  );
}
