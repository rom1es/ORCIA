import {
  OrciaIcon,
  OrciaTooltip,
  StatusBadge,
  type ControlCenterWorkspaceGovItem,
  type StatusBadgeTone,
} from "@orcia/ui";
import React from "react";
import { useI18n } from "../../i18n";
import { formatStepKeyLabel, formatStepStatusLabel } from "./cockpitGovernanceHelpers";

export type CockpitActivityWindow = "24h" | "7d";

export interface CockpitActivityRunItem {
  readonly runId: string;
  readonly workspaceId: string | null;
  readonly workspaceName: string;
  readonly title: string;
  readonly currentStepKey: string;
  readonly status: string;
  readonly updatedAtIso?: string;
}

export interface CockpitRunsSectionProps {
  readonly isFr: boolean;
  readonly workspaces: readonly ControlCenterWorkspaceGovItem[];
  readonly activityRuns: readonly CockpitActivityRunItem[];
  readonly activityWindow: CockpitActivityWindow;
  readonly onChangeActivityWindow: (window: CockpitActivityWindow) => void;
  readonly onOpenSpaceProcesses: (workspaceId: string | null, runId: string) => void;
  readonly onNavigateToWorkspaces: () => void;
  readonly showWindowToggle?: boolean;
  readonly showSectionHeader?: boolean;
  readonly isFiltered?: boolean;
}

function resolveRunStatusTone(status: string): StatusBadgeTone {
  const upper = status.toUpperCase();
  if (upper === "COMPLETED" || upper === "COMPLETED_APPROVED" || upper === "COMMITTED") {
    return "emerald";
  }
  if (upper.includes("WAITING") || upper.includes("PAUSED") || upper.includes("STALE")) {
    return "amber";
  }
  if (upper === "FAILED" || upper === "ERROR" || upper === "KILL_SWITCH_STOPPED") {
    return "crimson";
  }
  return "cobalt";
}

function formatTimestamp(iso: string | undefined, isFr: boolean): string {
  if (!iso) return "—";
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return "—";
  return parsed.toLocaleString(isFr ? "fr-FR" : "en-US", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function CockpitRunsSection({
  isFr,
  workspaces,
  activityRuns,
  activityWindow,
  onChangeActivityWindow,
  onOpenSpaceProcesses,
  onNavigateToWorkspaces,
  showWindowToggle = true,
  showSectionHeader = true,
  isFiltered = false,
}: CockpitRunsSectionProps): React.ReactElement {
  const { dictionary } = useI18n();
  const runsCopy = dictionary.featureCockpitGates.cockpit.runsSection;
  const dashCopy = dictionary.featureCockpitGates.cockpit.dashboard;

  return (
    <section
      data-testid="cockpit-prompt-and-runs-section"
      className="flex flex-col gap-3.5"
    >
      {workspaces.length === 0 ? (
        <div
          data-testid="cockpit-no-workspace-empty-state"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-dashed border-[var(--color-border)] bg-[var(--color-surface-base)] p-4"
        >
          <div>
            <strong className="text-sm text-[var(--color-foreground)]">{runsCopy.emptyTitle}</strong>
            <p className="mt-1 text-xs text-[var(--color-muted-foreground)]">
              {runsCopy.emptyDescription}
            </p>
          </div>
          <button
            type="button"
            data-testid="cockpit-go-create-workspace-btn"
            onClick={onNavigateToWorkspaces}
            className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm"
          >
            {runsCopy.createWorkspaceCta}
          </button>
        </div>
      ) : null}

      <div data-testid="cockpit-activity-feed-section" className="flex flex-col gap-2.5">
        {showSectionHeader ? (
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="m-0 text-sm font-semibold text-[var(--color-foreground)]">
                {runsCopy.activityFeedTitle}
              </h2>
              <p className="mt-0.5 text-xs text-[var(--color-muted-foreground)]">
                {dashCopy.activitySectionSubtitle}
              </p>
            </div>
            {showWindowToggle ? (
              <div
                role="group"
                aria-label={runsCopy.activityFeedTitle}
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
            ) : (
              <span className="text-xs font-medium tabular-nums text-[var(--color-muted-foreground)]">
                {(activityRuns.length === 1
                  ? dashCopy.runsCountSingularTemplate
                  : dashCopy.runsCountPluralTemplate
                )
                  .replace("{count}", String(activityRuns.length))
                  .replace(
                    "{window}",
                    activityWindow === "7d" ? runsCopy.window7dLabel : runsCopy.window24hLabel,
                  )}
              </span>
            )}
          </div>
        ) : null}

        <div className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]">
          {activityRuns.length > 0 ? (
            <div data-testid="cockpit-active-runs-list" className="overflow-x-auto">
              <table
                data-testid="cockpit-activity-runs-table"
                className="w-full border-collapse text-left"
              >
                <thead>
                  <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                    <th className="px-4 py-3">{dashCopy.tableColProcess}</th>
                    <th className="whitespace-nowrap px-3 py-3">{dashCopy.tableColSpace}</th>
                    <th className="whitespace-nowrap px-3 py-3">{dashCopy.tableColStatus}</th>
                    <th className="whitespace-nowrap px-3 py-3">{dashCopy.tableColTimestamp}</th>
                    <th className="whitespace-nowrap px-4 py-3 text-right">
                      {dashCopy.tableColAction}
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)] text-xs">
                  {activityRuns.map((run) => (
                    <tr
                      key={run.runId}
                      data-testid={`cockpit-run-card-${run.runId}`}
                      onClick={() => onOpenSpaceProcesses(run.workspaceId, run.runId)}
                      className="group cursor-pointer transition-colors hover:bg-[var(--color-surface-hover)]"
                    >
                      <td className="px-4 py-3">
                        <div className="font-semibold text-[var(--color-foreground)] transition-colors group-hover:text-[var(--color-primary-cobalt)]">
                          {run.title}
                        </div>
                        <div className="mt-0.5 line-clamp-1 text-[11px] text-[var(--color-muted-foreground)]">
                          {formatStepKeyLabel(run.currentStepKey, isFr)}
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 font-medium text-[var(--color-foreground)]">
                        {run.workspaceName}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        <StatusBadge
                          label={formatStepStatusLabel(run.status, isFr)}
                          tone={resolveRunStatusTone(run.status)}
                        />
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 tabular-nums text-[var(--color-muted-foreground)]">
                        <span className="inline-flex items-center gap-1">
                          <OrciaIcon name="clock" size={12} />
                          <span>{formatTimestamp(run.updatedAtIso, isFr)}</span>
                        </span>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right">
                        <OrciaTooltip content={dashCopy.openProcessTooltip}>
                          <button
                            type="button"
                            data-testid={`cockpit-activity-open-process-${run.runId}`}
                            aria-label={`${runsCopy.openSpaceProcessCta} — ${run.title}`}
                            onClick={(e) => {
                              e.stopPropagation();
                              onOpenSpaceProcesses(run.workspaceId, run.runId);
                            }}
                            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)]"
                          >
                            <OrciaIcon name="arrowRight" size={14} />
                          </button>
                        </OrciaTooltip>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div
              data-testid="cockpit-activity-empty-state"
              className="px-6 py-8 text-center text-xs text-[var(--color-muted-foreground)]"
            >
              {isFiltered ? dashCopy.emptyFilteredRuns : runsCopy.emptyActivityInWindow}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
