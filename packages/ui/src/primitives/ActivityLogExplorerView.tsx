import React, { useEffect, useState } from "react";
import { OrciaIcon } from "../components/icons";
import { ActivityLogEventsList } from "./ActivityLogEventsList";
import { ActivityLogFiltersBar } from "./ActivityLogFiltersBar";
import { OrciaDataCard } from "./OrciaDataCard";
import { OrciaIntegratedPageHeader } from "./OrciaIntegratedPageHeader";
import {
  matchesScopeSelection,
  matchesTimeWindow,
  type ActivityLogExplorerLabels,
  type ActivityLogProvenanceLabels,
  type ActivityMaxLimitOption,
  type ActivityTimeWindowOption,
  type UiActivityLogEventItem,
  type UiActivityScopeFilterOption,
} from "./activityLogHelpers";
import { ActivityLogProvenanceExportBar } from "./ActivityLogProvenanceExportBar";

export type {
  ActivityLogExplorerLabels,
  ActivityLogProvenanceLabels,
  ActivityMaxLimitOption,
  ActivityTimeWindowOption,
  UiActivityLogEventItem,
  UiActivityScopeFilterOption,
};

export interface ActivityLogExplorerViewProps {
  readonly events: readonly UiActivityLogEventItem[];
  readonly scopeOptions: readonly UiActivityScopeFilterOption[];
  readonly activeObservationScopeId: string;
  readonly activeObservationScopeLabel: string;
  readonly allowAllScopesOption?: boolean;
  readonly connectedUserName?: string;
  readonly nowTimestampMs?: number;
  readonly labels: ActivityLogExplorerLabels;
  readonly onOpenHelpSection?: (sectionId: string) => void;
  readonly selectedRunId?: string;
  readonly onSelectRunId?: (runId: string) => void;
  readonly onInspectProvenance?: (runId: string) => void;
  readonly onExportProvenance?: (runId: string, format: "json" | "md") => void;
  readonly isExporting?: boolean;
  readonly provenanceLabels?: ActivityLogProvenanceLabels;
  readonly alertSlot?: React.ReactNode;
}

export function ActivityLogExplorerView({
  events,
  scopeOptions,
  activeObservationScopeId,
  activeObservationScopeLabel,
  allowAllScopesOption = true,
  connectedUserName,
  nowTimestampMs,
  labels,
  provenanceLabels,
  selectedRunId,
  onSelectRunId,
  onInspectProvenance,
  onExportProvenance,
  isExporting = false,
  alertSlot,
}: ActivityLogExplorerViewProps): React.ReactElement {
  const resolvedDefaultScopeId =
    !allowAllScopesOption &&
    (activeObservationScopeId === "ALL" || activeObservationScopeId === "scope-global")
      ? (scopeOptions.find((o) => o.id !== "ALL" && o.id !== "scope-global")?.id ??
        activeObservationScopeId)
      : activeObservationScopeId;

  const [selectedScopeId, setSelectedScopeId] = useState<string>(resolvedDefaultScopeId);
  const [selectedActor, setSelectedActor] = useState<string>("ALL");
  const [actorSearchQuery, setActorSearchQuery] = useState<string>("");
  const [maxLimit, setMaxLimit] = useState<ActivityMaxLimitOption>(100);
  const [timeWindow, setTimeWindow] = useState<ActivityTimeWindowOption>("ALL");
  const [dateFrom, setDateFrom] = useState<string>("");
  const [dateTo, setDateTo] = useState<string>("");

  useEffect(() => {
    setSelectedScopeId(resolvedDefaultScopeId);
  }, [resolvedDefaultScopeId]);

  const distinctActors = Array.from(
    new Set(events.map((e) => e.actorName).filter(Boolean)),
  ).sort();

  const nowMs = nowTimestampMs ?? Date.now();

  const matchingEvents = events
    .filter((event) => matchesScopeSelection(event, selectedScopeId, scopeOptions))
    .filter((event) => {
      if (selectedActor !== "ALL" && event.actorName !== selectedActor) {
        return false;
      }
      if (actorSearchQuery.trim()) {
        const queryLower = actorSearchQuery.trim().toLowerCase();
        const matchName = event.actorName.toLowerCase().includes(queryLower);
        const matchEmail = (event.actorEmail ?? "").toLowerCase().includes(queryLower);
        if (!matchName && !matchEmail) {
          return false;
        }
      }
      return true;
    })
    .filter((event) =>
      matchesTimeWindow(event.timestampIso, timeWindow, dateFrom, dateTo, nowMs),
    );

  const visibleEvents = matchingEvents.slice(0, maxLimit);

  const isScopeBroadened = selectedScopeId !== activeObservationScopeId;

  return (
    <div
      data-testid="activity-log-explorer-page"
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <OrciaIntegratedPageHeader
        testId="activity-page-header"
        icon="activity"
        title={labels.pageTitle}
        subtitle={labels.pageSubtitle}
        contextBadge={
          <div
            data-testid="activity-observation-scope-banner"
            className="inline-flex flex-wrap items-center gap-2"
          >
            <div
              data-testid="activity-observation-scope-badge"
              className="inline-flex items-center gap-1.5 text-xs"
            >
              <span className="text-[var(--color-muted-foreground)]">
                {labels.observationScopeBannerPrefix}
              </span>
              <span className="inline-flex items-center gap-1 rounded-[var(--radius-sm)] bg-[var(--color-action-primary-subtle)] px-2 py-0.5 text-xs font-semibold text-[var(--color-primary-cobalt)]">
                <OrciaIcon name="spaces" size={12} />
                {activeObservationScopeLabel}
              </span>
            </div>
          </div>
        }
        secondaryActions={
          isScopeBroadened ? (
            <button
              type="button"
              data-testid="activity-reset-observation-scope-btn"
              onClick={() => setSelectedScopeId(activeObservationScopeId)}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              {labels.resetToObservationScopeCta}
            </button>
          ) : undefined
        }
        alertSlot={alertSlot}
      />

      <div
        data-testid="activity-filters-card"
        className="flex shrink-0 flex-col gap-2.5 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3"
      >
        <ActivityLogFiltersBar
          labels={labels}
          scopeOptions={scopeOptions}
          selectedScopeId={selectedScopeId}
          onScopeChange={setSelectedScopeId}
          allowAllScopesOption={allowAllScopesOption}
          distinctActors={distinctActors}
          selectedActor={selectedActor}
          onActorChange={setSelectedActor}
          actorSearchQuery={actorSearchQuery}
          onActorSearchChange={setActorSearchQuery}
          maxLimit={maxLimit}
          onMaxLimitChange={setMaxLimit}
          timeWindow={timeWindow}
          onTimeWindowChange={setTimeWindow}
          dateFrom={dateFrom}
          onDateFromChange={setDateFrom}
          dateTo={dateTo}
          onDateToChange={setDateTo}
        />
        <div className="flex justify-end">
          <span
            data-testid="activity-results-counter"
            className="text-xs font-semibold tabular-nums text-[var(--color-muted-foreground)]"
          >
            {labels.resultsCounterPrefix} {visibleEvents.length} / {matchingEvents.length}
          </span>
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto flex max-w-7xl flex-col gap-4">
          {selectedRunId && (
            <ActivityLogProvenanceExportBar
              selectedRunId={selectedRunId}
              onInspectProvenance={onInspectProvenance}
              onExportProvenance={onExportProvenance}
              isExporting={isExporting}
              labels={provenanceLabels ?? labels.provenanceLabels}
            />
          )}

          <OrciaDataCard testId="activity-events-card" className="overflow-hidden">
            <ActivityLogEventsList
              visibleEvents={visibleEvents}
              selectedRunId={selectedRunId}
              labels={labels}
              onSelectRunId={onSelectRunId}
              onInspectProvenance={onInspectProvenance}
              onExportProvenance={onExportProvenance}
              isExporting={isExporting}
            />
          </OrciaDataCard>
        </div>
      </div>
    </div>
  );
}
