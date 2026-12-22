import React, { useMemo, useState } from "react";
import { OrciaIcon, type OrciaIconName } from "../components/icons";
import { OrciaAlertBanner } from "./OrciaAlertBanner";
import { OrciaDataCard } from "./OrciaDataCard";
import { OrciaIntegratedPageHeader } from "./OrciaIntegratedPageHeader";
import { OrciaTabStrip } from "./OrciaTabStrip";
import type { UiWorkspacePackItem, WorkspacePacksPanelLabels } from "./PackUiTypes";
import { WorkspacePackCard } from "./WorkspacePackCard";
import { WorkspacePacksTable } from "./WorkspacePacksTable";

export type WorkspacePacksStatusTab = "all" | "active" | "available";
export type WorkspacePacksViewMode = "cards" | "list";

export interface WorkspacePacksIntegratedHeaderConfig {
  readonly title: string;
  readonly subtitle?: string;
  readonly icon?: OrciaIconName;
  readonly contextBadge?: React.ReactNode;
  readonly testId?: string;
}

export interface WorkspacePacksPanelProps {
  readonly packs: readonly UiWorkspacePackItem[];
  readonly readOnlyObserver?: boolean;
  readonly canManagePacks?: boolean;
  readonly busySlug?: string | null;
  readonly errorMessage?: string | null;
  readonly errorSlot?: React.ReactNode;
  readonly copyFeedback?: string | null;
  readonly labels: WorkspacePacksPanelLabels;
  readonly layoutMode?: "card" | "integrated";
  readonly integratedHeader?: WorkspacePacksIntegratedHeaderConfig;
  readonly alertSlot?: React.ReactNode;
  readonly aboveContent?: React.ReactNode;
  readonly belowContent?: React.ReactNode;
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
  layoutMode = "card",
  integratedHeader,
  alertSlot = null,
  aboveContent = null,
  belowContent = null,
  onToggleActivate,
  onMovePriority,
  onOpenSlotDrawer,
  onNavigateToSources,
  onCopyRequest,
}: WorkspacePacksPanelProps): React.ReactElement {
  const effectiveCanManage = canManagePacks ?? !readOnlyObserver;
  const [activeTab, setActiveTab] = useState<WorkspacePacksStatusTab>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [viewMode, setViewMode] = useState<WorkspacePacksViewMode>("cards");

  const activePacks = useMemo(
    () =>
      packs
        .filter((p) => p.isActive)
        .sort((a, b) => (a.priorityOrder ?? 999) - (b.priorityOrder ?? 999)),
    [packs],
  );
  const availableCount = packs.length - activePacks.length;

  const filteredPacks = useMemo(() => {
    if (layoutMode !== "integrated") return packs;
    const q = searchQuery.trim().toLowerCase();
    return packs.filter((pack) => {
      if (activeTab === "active" && !pack.isActive) return false;
      if (activeTab === "available" && pack.isActive) return false;
      if (!q) return true;
      return (
        pack.name.toLowerCase().includes(q) ||
        pack.slug.toLowerCase().includes(q) ||
        pack.description.toLowerCase().includes(q) ||
        pack.declaredSlots.some(
          (slot) =>
            slot.slotKey.toLowerCase().includes(q) ||
            slot.description.toLowerCase().includes(q),
        ) ||
        (pack.missingDatasourceSlots ?? []).some(
          (s) =>
            s.slotId.toLowerCase().includes(q) ||
            s.label.toLowerCase().includes(q),
        )
      );
    });
  }, [activeTab, layoutMode, packs, searchQuery]);

  const counterText = labels.activeCounterTemplate
    .replace("{active}", String(activePacks.length))
    .replace("{total}", String(packs.length));

  const noticesBlock = (
    <>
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
          className="flex flex-col justify-between gap-3 rounded-xl border px-5 py-3 text-xs sm:flex-row sm:items-center"
          style={{
            borderColor: "var(--color-border)",
            backgroundColor: "var(--color-surface-card)",
            color: "var(--color-muted-foreground)",
          }}
        >
          <div className="flex items-center gap-2.5">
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
    </>
  );

  const cardsGrid = (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
      {filteredPacks.map((pack) => (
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
  );

  if (layoutMode !== "integrated") {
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
        {noticesBlock}
        {packs.length === 0 ? (
          <p
            data-testid="workspace-packs-empty"
            className="m-0 text-xs text-[var(--orcia-text-secondary)]"
          >
            {labels.emptyMessage}
          </p>
        ) : (
          cardsGrid
        )}
      </OrciaDataCard>
    );
  }

  return (
    <div
      data-testid="workspace-packs-panel"
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <OrciaIntegratedPageHeader
        testId={integratedHeader?.testId ?? "space-packs-header"}
        icon={integratedHeader?.icon ?? "pack"}
        title={integratedHeader?.title ?? labels.cardTitle}
        subtitle={integratedHeader?.subtitle ?? labels.cardSubtitle}
        contextBadge={integratedHeader?.contextBadge}
        alertSlot={alertSlot}
        tabs={
          <OrciaTabStrip<WorkspacePacksStatusTab>
            ariaLabel={labels.tabsAriaLabel}
            variant="underline"
            activeTabId={activeTab}
            onSelectTab={setActiveTab}
            testId="workspace-packs-tabs"
            testIdPrefix="workspace-packs-tab"
            tabs={[
              { key: "all", label: labels.tabAllLabel, icon: "pack", count: packs.length },
              { key: "active", label: labels.tabActiveLabel, icon: "check", count: activePacks.length },
              { key: "available", label: labels.tabAvailableLabel, icon: "plus", count: availableCount },
            ]}
          />
        }
      />

      <div className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3">
        <div className="relative min-w-[220px] max-w-md flex-1">
          <span
            aria-hidden="true"
            className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-[var(--color-muted-foreground)]"
          >
            <OrciaIcon name="search" size={14} />
          </span>
          <input
            type="text"
            autoComplete="off"
            data-lpignore="true"
            data-1p-ignore="true"
            data-bwignore="true"
            data-form-type="other"
            data-testid="workspace-packs-search-input"
            aria-label={labels.searchAriaLabel}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={labels.searchPlaceholder}
            className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pr-8 pl-9 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
          />
          {searchQuery.length > 0 ? (
            <button
              type="button"
              data-testid="workspace-packs-search-clear"
              onClick={() => setSearchQuery("")}
              title={labels.clearSearchAriaLabel}
              aria-label={labels.clearSearchAriaLabel}
              className="absolute top-1/2 right-2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
            >
              <OrciaIcon name="close" size={13} />
            </button>
          ) : null}
        </div>

        <div className="flex shrink-0 items-center gap-3">
          <span
            data-testid="workspace-packs-active-counter"
            className="text-xs font-medium tabular-nums text-[var(--color-muted-foreground)]"
          >
            {counterText}
          </span>

          <div
            role="group"
            aria-label={labels.viewModeAriaLabel}
            className="inline-flex items-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] p-0.5 text-xs"
          >
            <button
              type="button"
              data-testid="workspace-packs-view-cards"
              aria-pressed={viewMode === "cards"}
              title={labels.cardsViewTooltip}
              onClick={() => setViewMode("cards")}
              className={
                viewMode === "cards"
                  ? "inline-flex items-center gap-1.5 rounded-md bg-[var(--color-badge-cobalt-bg)] px-2.5 py-1 font-medium text-[var(--color-badge-cobalt-fg)] transition-colors"
                  : "inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 font-medium text-[var(--color-muted-foreground)] transition-colors hover:text-[var(--color-foreground)]"
              }
            >
              <OrciaIcon name="layoutGrid" size={13} />
              <span className="hidden sm:inline">{labels.cardsViewLabel}</span>
            </button>
            <button
              type="button"
              data-testid="workspace-packs-view-list"
              aria-pressed={viewMode === "list"}
              title={labels.listViewTooltip}
              onClick={() => setViewMode("list")}
              className={
                viewMode === "list"
                  ? "inline-flex items-center gap-1.5 rounded-md bg-[var(--color-badge-cobalt-bg)] px-2.5 py-1 font-medium text-[var(--color-badge-cobalt-fg)] transition-colors"
                  : "inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 font-medium text-[var(--color-muted-foreground)] transition-colors hover:text-[var(--color-foreground)]"
              }
            >
              <OrciaIcon name="list" size={13} />
              <span className="hidden sm:inline">{labels.listViewLabel}</span>
            </button>
          </div>
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto flex max-w-7xl flex-col gap-5">
          {aboveContent}
          {noticesBlock}

          {filteredPacks.length === 0 ? (
            <div
              data-testid="workspace-packs-empty"
              className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] px-6 py-12 text-center text-sm text-[var(--color-muted-foreground)] shadow-[var(--shadow-card)]"
            >
              {packs.length === 0 ? labels.emptyMessage : labels.emptyFilteredMessage}
            </div>
          ) : viewMode === "cards" ? (
            cardsGrid
          ) : (
            <WorkspacePacksTable
              packs={filteredPacks}
              activePacks={activePacks}
              canManage={effectiveCanManage}
              readOnlyObserver={readOnlyObserver}
              busySlug={busySlug}
              labels={labels}
              onToggleActivate={onToggleActivate}
              onMovePriority={onMovePriority}
              onOpenSlotDrawer={onOpenSlotDrawer}
              onNavigateToSources={onNavigateToSources}
            />
          )}

          {belowContent}
        </div>
      </div>
    </div>
  );
}
