import React from "react";
import { OrciaIcon } from "../components/icons";
import { OrciaAlertBanner } from "./OrciaAlertBanner";
import { OrciaDataCard } from "./OrciaDataCard";
import type { UiWorkspacePackItem, WorkspacePacksPanelLabels } from "./PackUiTypes";
import { WorkspacePackCard } from "./WorkspacePackCard";

export interface WorkspacePacksPanelProps {
  readonly packs: readonly UiWorkspacePackItem[];
  readonly readOnlyObserver?: boolean;
  readonly canManagePacks?: boolean;
  readonly busySlug?: string | null;
  readonly errorMessage?: string | null;
  readonly errorSlot?: React.ReactNode;
  readonly copyFeedback?: string | null;
  readonly labels: WorkspacePacksPanelLabels;
  readonly onToggleActivate: (pack: UiWorkspacePackItem) => void;
  readonly onMovePriority: (packSlug: string, direction: "up" | "down") => void;
  readonly onOpenSlotDrawer: (pack: UiWorkspacePackItem) => void;
  readonly onNavigateToSources?: () => void;
  readonly onCopyRequest?: () => void;
}

export function WorkspacePacksPanel({
  packs,
  readOnlyObserver = false,
  canManagePacks,
  busySlug = null,
  errorMessage = null,
  errorSlot = null,
  copyFeedback = null,
  labels,
  onToggleActivate,
  onMovePriority,
  onOpenSlotDrawer,
  onNavigateToSources,
  onCopyRequest,
}: WorkspacePacksPanelProps): React.ReactElement {
  const effectiveCanManage = canManagePacks ?? !readOnlyObserver;
  const activePacks = packs
    .filter((p) => p.isActive)
    .sort((a, b) => (a.priorityOrder ?? 999) - (b.priorityOrder ?? 999));

  const counterText = labels.activeCounterTemplate
    .replace("{active}", String(activePacks.length))
    .replace("{total}", String(packs.length));

  return (
    <OrciaDataCard
      testId="workspace-packs-panel"
      icon="pack"
      title={labels.cardTitle}
      subtitle={labels.cardSubtitle}
      metaBadge={
        <span
          data-testid="workspace-packs-active-counter"
          className="text-xs font-medium tabular-nums text-[var(--orcia-text-secondary)]"
        >
          {counterText}
        </span>
      }
    >
      {errorSlot ? (
        errorSlot
      ) : errorMessage ? (
        <OrciaAlertBanner tone="crimson" role="alert" testId="workspace-packs-error-alert">
          {errorMessage}
        </OrciaAlertBanner>
      ) : null}

      {readOnlyObserver ? (
        <OrciaAlertBanner
          tone="amber"
          role="status"
          testId="workspace-packs-observer-banner"
          action={
            onCopyRequest ? (
              <button
                type="button"
                data-testid="workspace-packs-copy-request-btn"
                onClick={onCopyRequest}
                className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
              >
                <OrciaIcon name="copy" size={13} />
                <span>{labels.copyRequestBtn}</span>
              </button>
            ) : undefined
          }
        >
          {labels.observerReadOnlyNotice}
        </OrciaAlertBanner>
      ) : !effectiveCanManage ? (
        <div
          data-testid="workspace-packs-contributor-notice"
          className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-lg border px-4 py-3 text-xs"
          style={{
            borderColor: "var(--color-border-subtle)",
            backgroundColor: "var(--color-surface-card)",
            color: "var(--orcia-text-secondary)",
          }}
        >
          <div className="flex items-center gap-2">
            <OrciaIcon name="lock" size={14} />
            <span>{labels.contributorReadOnlyNotice}</span>
          </div>
          {onCopyRequest ? (
            <button
              type="button"
              data-testid="workspace-packs-copy-request-btn"
              onClick={onCopyRequest}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm shrink-0"
            >
              <OrciaIcon name="copy" size={13} />
              <span>{labels.copyRequestBtn}</span>
            </button>
          ) : null}
        </div>
      ) : null}

      {copyFeedback ? (
        <OrciaAlertBanner tone="emerald" role="status" testId="workspace-packs-copy-feedback">
          {copyFeedback}
        </OrciaAlertBanner>
      ) : null}

      {packs.length === 0 ? (
        <p
          data-testid="workspace-packs-empty"
          className="m-0 text-xs text-[var(--orcia-text-secondary)]"
        >
          {labels.emptyMessage}
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          {packs.map((pack) => (
            <WorkspacePackCard
              key={pack.bundleId || pack.slug}
              pack={pack}
              activeIndex={activePacks.findIndex((a) => a.slug === pack.slug)}
              activeCount={activePacks.length}
              canManage={effectiveCanManage}
              readOnlyObserver={readOnlyObserver}
              isBusy={busySlug === pack.slug}
              labels={labels}
              onToggleActivate={onToggleActivate}
              onMovePriority={onMovePriority}
              onOpenSlotDrawer={onOpenSlotDrawer}
              onNavigateToSources={onNavigateToSources}
            />
          ))}
        </div>
      )}
    </OrciaDataCard>
  );
}
