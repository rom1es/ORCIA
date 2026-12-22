import {
  ORCIA_MODULE_ICON_NAMES,
  OrciaIcon,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  StatusBadge,
} from "@orcia/ui";
import React from "react";
import { useI18n } from "../../i18n";
import type { CockpitActivityWindow } from "./CockpitRunsSection";

export type CockpitTab = "overview" | "reviews" | "activity";

export interface CockpitHeaderAndToolbarProps {
  readonly activeTab: CockpitTab;
  readonly onSelectTab: (tab: CockpitTab) => void;
  readonly roleLabel: string;
  readonly greetingName: string;
  readonly pendingCount: number;
  readonly activityCount: number;
  readonly searchQuery: string;
  readonly onChangeSearchQuery: (value: string) => void;
  readonly activityWindow: CockpitActivityWindow;
  readonly onChangeActivityWindow: (window: CockpitActivityWindow) => void;
  readonly toolbarCountLabel: string;
  readonly onOpenActivityLog: () => void;
}

export function CockpitHeaderAndToolbar({
  activeTab,
  onSelectTab,
  roleLabel,
  greetingName,
  pendingCount,
  activityCount,
  searchQuery,
  onChangeSearchQuery,
  activityWindow,
  onChangeActivityWindow,
  toolbarCountLabel,
  onOpenActivityLog,
}: CockpitHeaderAndToolbarProps): React.ReactElement {
  const { dictionary } = useI18n();
  const dashCopy = dictionary.featureCockpitGates.cockpit.dashboard;
  const runsCopy = dictionary.featureCockpitGates.cockpit.runsSection;

  return (
    <>
      <OrciaIntegratedPageHeader
        testId="cockpit-page-header"
        icon={ORCIA_MODULE_ICON_NAMES.cockpit}
        title={dictionary.fourZoneShell.menuEntries.cockpit}
        subtitle={
          greetingName
            ? dashCopy.greetingTemplate.replace("{name}", greetingName)
            : dictionary.modulePages.cockpit.subtitle
        }
        contextBadge={<StatusBadge testId="cockpit-role-badge" label={roleLabel} tone="cobalt" />}
        secondaryActions={
          <button
            type="button"
            data-testid="cockpit-open-activity-log-btn"
            onClick={onOpenActivityLog}
            className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
          >
            <OrciaIcon name="activity" size={14} />
            <span>{dashCopy.openActivityLogCta}</span>
          </button>
        }
        tabs={
          <OrciaTabStrip<CockpitTab>
            testId="cockpit-tab-strip"
            testIdPrefix="cockpit-tab"
            ariaLabel={dashCopy.tabsAriaLabel}
            variant="underline"
            activeTabId={activeTab}
            onSelectTab={onSelectTab}
            tabs={[
              { key: "overview", label: dashCopy.tabOverview, icon: "cockpit" },
              {
                key: "reviews",
                label: dashCopy.tabReviews,
                icon: "scale",
                count: pendingCount,
              },
              {
                key: "activity",
                label: dashCopy.tabActivity,
                icon: "activity",
                count: activityCount,
              },
            ]}
          />
        }
      />

      <div
        data-testid="cockpit-toolbar"
        className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3"
      >
        <div className="flex min-w-[240px] flex-1 flex-wrap items-center gap-2.5">
          <div className="relative min-w-[220px] max-w-md flex-1">
            <OrciaIcon
              name="search"
              size={14}
              className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]"
            />
            <input
              type="text"
              autoComplete="off"
              data-lpignore="true"
              data-1p-ignore="true"
              data-bwignore="true"
              data-form-type="other"
              data-testid="cockpit-search-input"
              aria-label={dashCopy.searchAriaLabel}
              value={searchQuery}
              onChange={(e) => onChangeSearchQuery(e.target.value)}
              placeholder={dashCopy.searchPlaceholder}
              className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
            />
            {searchQuery.length > 0 && (
              <button
                type="button"
                data-testid="cockpit-search-clear-btn"
                onClick={() => onChangeSearchQuery("")}
                title={dashCopy.searchClearLabel}
                aria-label={dashCopy.searchClearLabel}
                className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
              >
                <OrciaIcon name="close" size={14} />
              </button>
            )}
          </div>

          {(activeTab === "overview" || activeTab === "activity") && (
            <div
              role="group"
              aria-label={dashCopy.timeframeGroupAriaLabel}
              className="inline-flex items-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] p-0.5 text-xs"
            >
              {(
                [
                  ["24h", runsCopy.window24hLabel, "cockpit-activity-window-24h"],
                  ["7d", runsCopy.window7dLabel, "cockpit-activity-window-7d"],
                ] as const
              ).map(([winKey, winLabel, testId]) => {
                const active = activityWindow === winKey;
                return (
                  <button
                    key={winKey}
                    type="button"
                    data-testid={testId}
                    aria-pressed={active}
                    onClick={() => onChangeActivityWindow(winKey)}
                    className={
                      active
                        ? "rounded-md bg-[var(--color-badge-cobalt-bg)] px-2.5 py-1 font-medium text-[var(--color-badge-cobalt-fg)] transition-colors whitespace-nowrap"
                        : "rounded-md px-2.5 py-1 font-medium text-[var(--color-muted-foreground)] transition-colors hover:text-[var(--color-foreground)] whitespace-nowrap"
                    }
                  >
                    {winLabel}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <span
          data-testid="cockpit-toolbar-count"
          className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
        >
          {toolbarCountLabel}
        </span>
      </div>
    </>
  );
}
