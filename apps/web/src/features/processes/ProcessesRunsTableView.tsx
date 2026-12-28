import { OrciaButton, OrciaDataCard, OrciaIcon, StatusBadge, type StatusBadgeTone } from "@orcia/ui";
import React, { useMemo, useState } from "react";
import { formatI18nTemplate, useI18n } from "../../i18n";
import { formatAgentHumanLabel } from "./execution/interactiveRunFormatters";
import type { WorkflowDefinitionV2Item } from "./processStudioV2Data";
import type { HubRunSummaryItem } from "./useProcessesHubData";

export interface ProcessesRunsTableViewProps {
  readonly mode: "active" | "completed";
  readonly runs: readonly HubRunSummaryItem[];
  readonly workflows: readonly WorkflowDefinitionV2Item[];
  readonly isLoading: boolean;
  readonly readOnlyObserver?: boolean;
  readonly onOpenRun: (run: HubRunSummaryItem) => void;
  readonly onRequestCancel?: (run: HubRunSummaryItem) => void;
}

function resolveRunTone(status: string): StatusBadgeTone {
  const upper = status.toUpperCase();
  if (upper === "COMPLETED" || upper === "COMPLETED_APPROVED") return "emerald";
  if (upper === "FAILED_GATES" || upper === "FAILED") return "crimson";
  if (upper === "CANCELLED") return "neutral";
  if (upper.startsWith("WAITING_") || upper === "RETURN_LOOP_TRIGGERED" || upper === "PAUSED") {
    return "amber";
  }
  return "cobalt";
}

function resolveProgressPercent(run: HubRunSummaryItem): number {
  const total = run.total_steps_count ?? 0;
  const completed = run.completed_steps_count ?? 0;
  if (total > 0) return Math.min(100, Math.round((completed / total) * 100));
  if (run.status === "COMPLETED" || run.status === "COMPLETED_APPROVED") return 100;
  return 0;
}

export function ProcessesRunsTableView({
  mode,
  runs,
  workflows,
  isLoading,
  readOnlyObserver = false,
  onOpenRun,
  onRequestCancel,
}: ProcessesRunsTableViewProps): React.JSX.Element {
  const { locale, dictionary } = useI18n();
  const hubCopy = dictionary.processStudioUi.hub;
  const c = hubCopy.s54;
  const [subFilter, setSubFilter] = useState<string>("all");

  const filteredRuns = useMemo(() => {
    if (subFilter === "all") return runs;
    if (mode === "active") {
      if (subFilter === "waiting") {
        return runs.filter(
          (r) =>
            r.status.startsWith("WAITING_") ||
            r.status === "RETURN_LOOP_TRIGGERED" ||
            r.status === "PAUSED",
        );
      }
      return runs.filter((r) => r.status === "RUNNING" || r.status === "INITIALIZED");
    }
    if (subFilter === "done") return runs.filter((r) => r.status === "COMPLETED" || r.status === "COMPLETED_APPROVED");
    if (subFilter === "error") return runs.filter((r) => r.status === "FAILED_GATES" || r.status === "FAILED");
    return runs.filter((r) => r.status === "CANCELLED");
  }, [mode, runs, subFilter]);

  const pendingCount = runs.filter((r) => r.is_pending).length;
  const featuredRun = filteredRuns[0] ?? null;
  const metaBadgeLabel =
    mode === "active"
      ? pendingCount === 0
        ? hubCopy.noPendingValidationsBadge
        : pendingCount === 1
          ? hubCopy.pendingValidationSingleBadge
          : formatI18nTemplate(hubCopy.pendingValidationsPluralBadgeTemplate, { count: pendingCount })
      : String(runs.length);

  const subFilterTabs =
    mode === "active"
      ? ([
          { key: "all", label: c.allFilter },
          { key: "running", label: c.runningFilter },
          { key: "waiting", label: c.waitingFilter },
        ] as const)
      : ([
          { key: "all", label: c.allFilter },
          { key: "done", label: c.doneFilter },
          { key: "error", label: c.errorFilter },
          { key: "cancelled", label: c.cancelledFilter },
        ] as const);

  return (
    <OrciaDataCard
      testId={mode === "active" ? "processes-active-dossiers-card" : "processes-completed-runs-card"}
      title={mode === "active" ? hubCopy.activeDossiersTitle : c.completedTitle}
      subtitle={mode === "active" ? hubCopy.activeDossiersSubtitle : c.completedSubtitle}
      metaBadge={
        <StatusBadge
          tone={mode === "active" && pendingCount > 0 ? "amber" : "neutral"}
          label={metaBadgeLabel}
        />
      }
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <div className="orcia-ds-tabs">
            {subFilterTabs.map((tab) => (
              <button
                key={tab.key}
                type="button"
                aria-pressed={subFilter === tab.key}
                data-testid={`runs-subfilter-${mode}-${tab.key}`}
                onClick={() => setSubFilter(tab.key)}
                className="orcia-ds-filter-pill"
              >
                {tab.label}
              </button>
            ))}
          </div>
          {mode === "active" && featuredRun ? (
            <button
              type="button"
              data-testid="resume-featured-dossier-btn"
              onClick={() => onOpenRun(featuredRun)}
              className="orcia-ds-btn orcia-ds-btn-cobalt-outline orcia-ds-btn-sm orcia-ds-nowrap"
            >
              <OrciaIcon name="play" size={14} />
              <span>{hubCopy.reviewPendingDossierBtn}</span>
            </button>
          ) : null}
        </div>
      }
    >
      {filteredRuns.length === 0 ? (
        <div
          data-testid={mode === "active" ? "processes-empty-pending-runs" : "processes-empty-completed-runs"}
          className="rounded border border-[var(--color-border-subtle)] bg-[var(--color-bg-elevated)] p-3 text-xs text-[var(--color-text-secondary)]"
        >
          <strong className="block text-sm font-semibold text-[var(--color-text-primary)]">
            {isLoading
              ? hubCopy.loadingPendingRunsLabel
              : mode === "active"
                ? hubCopy.emptyPendingRunsTitle
                : c.emptyCompletedTitle}
          </strong>
          {!isLoading ? (
            <p className="mt-1 mb-0">
              {mode === "active" ? hubCopy.emptyPendingRunsBody : c.emptyCompletedBody}
            </p>
          ) : null}
        </div>
      ) : (
        <div
          className="overflow-x-auto"
          data-testid={mode === "active" ? "processes-pending-runs-list" : "processes-completed-runs-list"}
        >
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--color-border)] text-[var(--color-muted-foreground)]">
                <th className="py-2 pr-3 font-medium">{c.colInstance}</th>
                <th className="py-2 pr-3 font-medium">{c.colVersion}</th>
                <th className="py-2 pr-3 font-medium">{c.colStatus}</th>
                <th className="py-2 pr-3 font-medium">{c.colProgress}</th>
                <th className="py-2 pr-3 font-medium">{c.colDueDate}</th>
                <th className="py-2 text-right font-medium">{c.colActions}</th>
              </tr>
            </thead>
            <tbody>
              {filteredRuns.map((run) => {
                const matchedWf = workflows.find(
                  (w) => (run.workflow_id && w.id === run.workflow_id) || (run.workflow_slug && w.slug === run.workflow_slug),
                );
                const title = run.instance_title || run.workflow_title || matchedWf?.title || run.workflow_slug || run.run_id;
                const versionLabel = run.workflow_version
                  ? `v${run.workflow_version.replace(/^v/i, "")}`
                  : matchedWf?.version
                    ? `v${matchedWf.version.replace(/^v/i, "")}`
                    : c.noVersion;
                const statusLabel =
                  run.status === "CANCELLED"
                    ? c.cancelledBadge
                    : hubCopy.pendingRunStatusLabels[run.status] ?? run.status;
                const pct = resolveProgressPercent(run);
                const actorLabel = formatAgentHumanLabel(matchedWf?.agent_ref ?? run.actor_slug, locale);

                return (
                  <tr
                    key={run.run_id}
                    data-testid={`pending-run-row-${run.run_id}`}
                    className="border-b border-[var(--color-border-subtle)] hover:bg-[var(--color-bg-elevated)]"
                  >
                    <td className="py-2.5 pr-3">
                      <div className="font-semibold text-[var(--color-text-primary)]">{title}</div>
                      <div className="text-[var(--color-text-secondary)]">
                        {actorLabel} · {run.run_id}
                      </div>
                    </td>
                    <td className="py-2.5 pr-3">
                      <span data-testid={`run-version-badge-${run.run_id}`}>
                        <StatusBadge label={versionLabel} tone="cyan" monospace />
                      </span>
                    </td>
                    <td className="py-2.5 pr-3">
                      <span data-testid={`pending-run-status-${run.run_id}`}>
                        <StatusBadge label={statusLabel} tone={resolveRunTone(run.status)} />
                      </span>
                    </td>
                    <td className="min-w-[130px] py-2.5 pr-3">
                      <div
                        className="flex items-center gap-2"
                        data-testid={`run-progress-bar-${run.run_id}`}
                      >
                        <div className="h-1.5 flex-1 overflow-hidden rounded bg-[var(--color-bg-elevated)]">
                          <div
                            className="h-full rounded bg-[var(--color-primary-cobalt)]"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="font-mono text-[var(--color-text-secondary)]">{pct}%</span>
                      </div>
                    </td>
                    <td className="py-2.5 pr-3 text-[var(--color-text-secondary)]">
                      {run.target_end_date || c.noDueDate}
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center justify-end gap-1.5">
                        <OrciaButton
                          type="button"
                          variant="secondary"
                          size="sm"
                          testId={`open-pending-run-btn-${run.run_id}`}
                          aria-label={c.openAria}
                          onClick={() => onOpenRun(run)}
                        >
                          <OrciaIcon name="eye" size={14} />
                          <span>{hubCopy.openDeliverableBtn}</span>
                        </OrciaButton>
                        {mode === "active" && onRequestCancel ? (
                          <OrciaButton
                            type="button"
                            variant="danger"
                            size="sm"
                            testId={`cancel-run-btn-${run.run_id}`}
                            aria-label={c.cancelAria}
                            disabled={readOnlyObserver}
                            onClick={() => onRequestCancel(run)}
                          >
                            <OrciaIcon name="stopSquare" size={14} />
                          </OrciaButton>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </OrciaDataCard>
  );
}
