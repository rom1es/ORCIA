import React from "react";
import { OrciaIcon } from "../components/icons";
import type { ActivityLogExplorerLabels, UiActivityLogEventItem } from "./activityLogHelpers";
import { StatusBadge } from "./StatusBadge";

export interface ActivityLogEventsListProps {
  readonly visibleEvents: readonly UiActivityLogEventItem[];
  readonly selectedRunId?: string;
  readonly labels: ActivityLogExplorerLabels;
  readonly onSelectRunId?: (runId: string) => void;
  readonly onInspectProvenance?: (runId: string) => void;
  readonly onExportProvenance?: (runId: string, format: "json" | "md") => void;
  readonly isExporting?: boolean;
}

export function ActivityLogEventsList({
  visibleEvents,
  selectedRunId,
  labels,
  onSelectRunId,
  onInspectProvenance,
  onExportProvenance,
  isExporting = false,
}: ActivityLogEventsListProps): React.ReactElement {
  const showActionsColumn = Boolean(onInspectProvenance || onExportProvenance);

  return (
    <section data-testid="settings-audit-section">
      {visibleEvents.length === 0 ? (
        <p
          data-testid="audit-events-empty-state"
          className="m-0 px-6 py-10 text-center text-sm text-[var(--color-muted-foreground)]"
        >
          {labels.emptyStateMessage}
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table
            data-testid="activity-log-table"
            className="w-full border-collapse text-left"
          >
            <thead>
              <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                <th className="px-4 py-2.5">{labels.eventColLabel ?? labels.scopePrefix}</th>
                <th className="whitespace-nowrap px-3 py-2.5">
                  {labels.actorColLabel ?? labels.actorPrefix}
                </th>
                <th className="whitespace-nowrap px-3 py-2.5">
                  {labels.scopeColLabel ?? labels.scopePrefix}
                </th>
                <th className="whitespace-nowrap px-3 py-2.5">
                  {labels.timestampColLabel ?? labels.timestampPrefix}
                </th>
                {showActionsColumn ? (
                  <th className="whitespace-nowrap px-4 py-2.5 text-right">
                    {labels.actionsColLabel ?? ""}
                  </th>
                ) : null}
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border)] text-xs">
              {visibleEvents.map((ev) => {
                const isSelected = Boolean(ev.runId && ev.runId === selectedRunId);
                return (
                  <tr
                    key={ev.id}
                    data-testid={`audit-event-row-${ev.id}`}
                    data-selected={isSelected ? "true" : "false"}
                    onClick={() => ev.runId && onSelectRunId?.(ev.runId)}
                    className={`transition-colors ${
                      ev.runId ? "cursor-pointer" : "cursor-default"
                    } ${
                      isSelected
                        ? "bg-[var(--color-action-primary-subtle)]"
                        : "hover:bg-[var(--color-surface-hover)]"
                    }`}
                  >
                    <td className="px-4 py-2.5 align-top">
                      <div className="flex flex-wrap items-center gap-2">
                        <StatusBadge label={ev.eventTypeLabel} tone={ev.badgeTone ?? "cobalt"} />
                        <span className="font-semibold text-[var(--color-foreground)]">
                          {ev.summary}
                        </span>
                      </div>
                      {ev.runId ? (
                        <div className="mt-1 text-[11px] text-[var(--color-muted-foreground)]">
                          {labels.runPrefix ?? ""}{" "}
                          <code className="font-mono">{ev.runId.slice(0, 8)}...</code>
                        </div>
                      ) : null}
                    </td>

                    <td className="px-3 py-2.5 align-top text-[var(--color-muted-foreground)]">
                      <span data-testid={`activity-event-actor-${ev.id}`}>
                        {labels.actorPrefix}{" "}
                        <strong className="font-medium text-[var(--color-foreground)]">
                          {ev.actorName}
                          {ev.actorEmail && !ev.actorName.includes(ev.actorEmail)
                            ? ` (${ev.actorEmail})`
                            : ""}
                        </strong>
                      </span>
                    </td>

                    <td className="px-3 py-2.5 align-top text-[var(--color-muted-foreground)]">
                      <span data-testid={`activity-event-scope-${ev.id}`}>
                        {labels.scopePrefix}{" "}
                        <strong className="font-medium text-[var(--color-foreground)]">
                          {ev.scopeLabel}
                        </strong>
                      </span>
                    </td>

                    <td className="whitespace-nowrap px-3 py-2.5 align-top tabular-nums text-[var(--color-muted-foreground)]">
                      <span data-testid={`activity-event-timestamp-${ev.id}`}>
                        {labels.timestampPrefix} {ev.formattedTimestamp}
                      </span>
                    </td>

                    {showActionsColumn ? (
                      <td className="whitespace-nowrap px-4 py-2.5 text-right align-top">
                        {ev.runId ? (
                          <div className="inline-flex items-center justify-end gap-1">
                            {onInspectProvenance ? (
                              <button
                                type="button"
                                data-testid={`activity-row-inspect-btn-${ev.id}`}
                                title={labels.inspectRowAriaLabel}
                                aria-label={labels.inspectRowAriaLabel}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  onSelectRunId?.(ev.runId!);
                                  onInspectProvenance(ev.runId!);
                                }}
                                className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] text-[var(--color-foreground)] transition-colors hover:bg-[var(--color-surface-hover)]"
                              >
                                <OrciaIcon name="search" size={14} />
                              </button>
                            ) : null}
                            {onExportProvenance ? (
                              <>
                                <button
                                  type="button"
                                  disabled={isExporting}
                                  data-testid={`activity-row-export-json-btn-${ev.id}`}
                                  title={labels.exportJsonRowAriaLabel}
                                  aria-label={labels.exportJsonRowAriaLabel}
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    onSelectRunId?.(ev.runId!);
                                    onExportProvenance(ev.runId!, "json");
                                  }}
                                  className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] text-[var(--color-primary-cobalt)] transition-colors hover:bg-[var(--color-surface-hover)] disabled:opacity-50"
                                >
                                  <OrciaIcon name="arrowDown" size={14} />
                                </button>
                                <button
                                  type="button"
                                  disabled={isExporting}
                                  data-testid={`activity-row-export-md-btn-${ev.id}`}
                                  title={labels.exportMdRowAriaLabel}
                                  aria-label={labels.exportMdRowAriaLabel}
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    onSelectRunId?.(ev.runId!);
                                    onExportProvenance(ev.runId!, "md");
                                  }}
                                  className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] text-[var(--color-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] disabled:opacity-50"
                                >
                                  <OrciaIcon name="document" size={14} />
                                </button>
                              </>
                            ) : null}
                          </div>
                        ) : null}
                      </td>
                    ) : null}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
