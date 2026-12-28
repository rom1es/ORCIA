import React from "react";
import type {
  ExceptionWaiverItem,
  RebasedChunkItem,
  WorkspaceFiveTabsLabels,
  WorkspaceSourceItem,
} from "./WorkspaceFiveTabsAndExternalRebaseView";

const TECHNICAL_UUID_RE =
  /^(?:personal-)?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const EMBEDDED_PERSONAL_UUID_RE =
  /personal-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/gi;

export function sanitizeUiWorkspaceSlug(slug: string, workspaceName?: string): string {
  const trimmed = slug.trim();
  if (!trimmed || TECHNICAL_UUID_RE.test(trimmed)) {
    const cleanName = (workspaceName ?? "").trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
    return cleanName.length > 0 ? cleanName : "ws";
  }
  return trimmed;
}

export function sanitizeUiDestinationUri(uri: string, safeSlug: string): string {
  return uri.replace(EMBEDDED_PERSONAL_UUID_RE, safeSlug);
}

export interface WaiversAndRebasePanelProps {
  readonly workspaceSlug: string;
  readonly defaultArtifactDestinationUri: string;
  readonly sources: readonly WorkspaceSourceItem[];
  readonly activeWaivers: readonly ExceptionWaiverItem[];
  readonly rebasedChunks: readonly RebasedChunkItem[];
  readonly labels: WorkspaceFiveTabsLabels;
  readonly submitting?: boolean;
  readonly onRegisterWaiver?: (sourceUri: string, conflictRuleId: string) => void;
}

export const WaiversAndRebasePanel: React.FC<WaiversAndRebasePanelProps> = ({
  activeWaivers,
  rebasedChunks,
  labels,
}) => {
  if (activeWaivers.length === 0 && rebasedChunks.length === 0) {
    return null;
  }
  return (
    <div
      data-testid="workspace-waivers-and-rebase-panel"
      className="space-y-3 rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-secondary)] p-3"
    >
      {activeWaivers.length > 0 && (
        <ul className="space-y-1.5">
          {activeWaivers.map((w) => (
            <li
              key={w.waiverId}
              data-testid={`waiver-item-${w.waiverId}`}
              className="rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-primary)] p-2 text-xs"
            >
              <div className="flex items-center justify-between">
                <code className="font-mono">{w.conflictRuleId}</code>
                <span className="font-mono text-[11px]">{w.normLevel}</span>
              </div>
              <div className="text-[11px] text-[var(--orcia-text-secondary)]">
                {w.reason}
              </div>
            </li>
          ))}
        </ul>
      )}

      {rebasedChunks.length > 0 && (
        <div
          data-testid="workspace-overview-rebase-section"
          className={activeWaivers.length > 0 ? "border-t border-[var(--orcia-border-subtle)] pt-2" : undefined}
        >
          <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-[var(--orcia-text-secondary)]">
            {labels.externalRebaseTitle}
          </h3>
          <p className="mb-2 font-mono text-[11px] text-[var(--orcia-text-secondary)]">
            {labels.supersededMemlogNotice}
          </p>
          <ul className="space-y-1.5">
            {rebasedChunks.map((chunk) => (
              <li
                key={chunk.chunkKey}
                data-testid={`rebased-chunk-${chunk.chunkKey}`}
                className="flex items-center justify-between rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-primary)] p-2 text-xs"
              >
                <span className="font-medium">{chunk.sectionTitle}</span>
                {chunk.status === "HUMAN_AMENDED_EXTERNAL" && (
                  <span
                    data-testid={`human-amended-badge-${chunk.chunkKey}`}
                    className="rounded bg-[var(--orcia-surface-secondary)] px-2 py-0.5 font-mono text-[11px]"
                  >
                    {labels.humanAmendedBadge}
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

export interface SourcesTabListPanelProps {
  readonly sources: readonly WorkspaceSourceItem[];
  readonly labels: WorkspaceFiveTabsLabels;
  readonly submitting?: boolean;
  readonly onRegisterWaiver?: (sourceUri: string, conflictRuleId: string) => void;
}

export const SourcesTabListPanel: React.FC<SourcesTabListPanelProps> = ({
  sources,
  labels,
}) => (
  <div
    data-testid="workspace-sources-panel"
    className="rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-secondary)] p-3"
  >
    <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-[var(--orcia-text-secondary)]">
      {labels.tabDocumentsSources}
    </h3>
    <ul className="space-y-2">
      {sources.map((src) => (
        <li
          key={src.sourceId}
          data-testid={`workspace-source-${src.sourceId}`}
          className="flex flex-wrap items-center justify-between gap-2 rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-primary)] p-2 text-xs"
        >
          <div>
            <div className="font-medium">{src.title}</div>
            <code className="font-mono text-[11px] text-[var(--orcia-text-secondary)]">
              {src.uri}
            </code>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="rounded border border-[var(--orcia-border-subtle)] px-2 py-0.5 text-[11px]">
              {src.authorityRole === "REFERENCE"
                ? labels.roleReferenceBadge
                : labels.roleActiveBadge}
            </span>
            <span className="rounded border border-[var(--orcia-border-subtle)] px-2 py-0.5 text-[11px]">
              {src.accessMode === "READ_ONLY"
                ? labels.modeReadOnlyBadge
                : labels.modeReadWriteBadge}
            </span>
          </div>
        </li>
      ))}
    </ul>
  </div>
);
