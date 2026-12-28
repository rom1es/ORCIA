import { OrciaIcon } from "@orcia/ui";
import React, { useState } from "react";
import { formatI18nTemplate, resolveDictionaryForFlag } from "../../../../i18n";

interface WorkflowHistoryTimelineEntry {
  readonly id: string;
  readonly nodeTitle: string;
  readonly outcome: "success" | "error" | "warning";
  readonly detail: string;
  readonly timestamp: string;
  readonly replayData?: Record<string, unknown>;
}

export interface WorkflowHistoryRunItem {
  readonly id: string;
  readonly workflowTitle: string;
  readonly scenarioLabel: string;
  readonly startedAt: string;
  readonly finalStatus: "success" | "error" | "warning";
  readonly stepsExecuted: number;
  readonly attemptsSummary?: string;
  readonly entries: ReadonlyArray<WorkflowHistoryTimelineEntry>;
}

export interface WorkflowHistoryViewProps {
  readonly runs: ReadonlyArray<WorkflowHistoryRunItem>;
  readonly isFr: boolean;
}

export function WorkflowHistoryView({
  runs,
  isFr,
}: WorkflowHistoryViewProps): React.ReactElement {
  const labels = resolveDictionaryForFlag(isFr).processStudio2d.history;
  const [selectedRunId, setSelectedRunId] = useState<string>(runs[0]?.id ?? "");
  const [showReplayData, setShowReplayData] = useState<boolean>(false);

  const selectedRun =
    runs.find((r) => r.id === selectedRunId) ?? runs[0] ?? null;

  const getStatusMeta = (status: "success" | "error" | "warning") => {
    if (status === "success") {
      return {
        icon: "checkFilled" as const,
        color: "var(--color-gate-emerald)",
        label: labels.statusSuccess,
      };
    }
    if (status === "error") {
      return {
        icon: "crossFilled" as const,
        color: "var(--color-stale-crimson)",
        label: labels.statusError,
      };
    }
    return {
      icon: "warning" as const,
      color: "var(--color-arbitration-amber)",
      label: labels.statusWarning,
    };
  };

  if (!selectedRun) {
    return (
      <div
        data-testid="workflow-history-empty"
        className="flex min-h-[260px] items-center justify-center rounded-xl border p-8 text-center"
        style={{
          backgroundColor: "var(--color-surface-card)",
          borderColor: "var(--color-border-subtle)",
        }}
      >
        <div className="max-w-md space-y-2">
          <div
            className="text-sm font-semibold"
            style={{ color: "var(--color-text-primary)" }}
          >
            {labels.emptyTitle}
          </div>
          <p
            className="text-xs leading-relaxed"
            style={{ color: "var(--color-text-secondary)" }}
          >
            {labels.emptyDescription}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div
      data-testid="workflow-history-view"
      className="grid grid-cols-1 gap-4 lg:grid-cols-[280px_minmax(0,1fr)]"
    >
      <section className="space-y-2">
        <div className="flex items-center justify-between px-1">
          <h3
            className="text-xs font-semibold"
            style={{ color: "var(--color-text-primary)" }}
          >
            {labels.title}
          </h3>
          <span
            className="text-xs tabular-nums"
            style={{ color: "var(--color-text-secondary)" }}
          >
            {runs.length}
          </span>
        </div>

        <div className="space-y-2">
          {runs.map((run) => {
            const active = run.id === selectedRun.id;
            const status = getStatusMeta(run.finalStatus);
            return (
              <button
                key={run.id}
                type="button"
                data-testid={`history-run-item-${run.id}`}
                onClick={() => setSelectedRunId(run.id)}
                className="w-full rounded-xl border p-3 text-left transition-colors"
                style={{
                  backgroundColor: "var(--color-surface-card)",
                  borderColor: active
                    ? "var(--color-primary-cobalt)"
                    : "var(--color-border-subtle)",
                }}
              >
                <div
                  className="flex items-center justify-between gap-2 text-[11px] tabular-nums"
                  style={{ color: "var(--color-text-secondary)" }}
                >
                  <span
                    className="truncate font-medium"
                    style={{ color: "var(--color-text-primary)" }}
                  >
                    {run.workflowTitle}
                  </span>
                  <span className="shrink-0">{run.startedAt}</span>
                </div>
                <div
                  className="mt-1 text-xs font-semibold"
                  style={{ color: "var(--color-text-primary)" }}
                >
                  {run.scenarioLabel}
                </div>
                <div className="mt-2 flex items-center justify-between gap-2 text-[11px]">
                  <span
                    className="inline-flex items-center gap-1 font-medium"
                    style={{ color: status.color }}
                  >
                    <OrciaIcon name={status.icon} size={12} />
                    <span>{status.label}</span>
                  </span>
                  <span
                    className="shrink-0 tabular-nums"
                    style={{ color: "var(--color-text-secondary)" }}
                  >
                    {formatI18nTemplate(labels.stepsCountTemplate, {
                      count: run.stepsExecuted,
                    })}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </section>

      <section
        className="overflow-hidden rounded-xl border"
        style={{
          backgroundColor: "var(--color-surface-card)",
          borderColor: "var(--color-border-subtle)",
        }}
      >
        <div
          className="flex flex-wrap items-center justify-between gap-3 border-b px-4 py-3"
          style={{ borderColor: "var(--color-border-subtle)" }}
        >
          <div>
            <div
              className="flex flex-wrap items-center gap-2 text-xs"
              style={{ color: "var(--color-text-secondary)" }}
            >
              <span>{selectedRun.workflowTitle}</span>
              <span>·</span>
              <span className="tabular-nums">{selectedRun.startedAt}</span>
              {selectedRun.attemptsSummary ? (
                <>
                  <span>·</span>
                  <span style={{ color: "var(--color-text-primary)" }}>
                    {selectedRun.attemptsSummary}
                  </span>
                </>
              ) : null}
            </div>
            <h3
              className="mt-0.5 text-sm font-semibold"
              style={{ color: "var(--color-text-primary)" }}
            >
              {labels.timelineTitle}
            </h3>
          </div>
          <button
            type="button"
            data-testid="history-toggle-replay-data-btn"
            onClick={() => setShowReplayData((prev) => !prev)}
            className="orcia-ds-btn-secondary inline-flex items-center gap-1.5 text-xs"
          >
            <OrciaIcon name="document" size={12} />
            <span>
              {showReplayData
                ? labels.replayDataToggleHide
                : labels.replayDataToggleShow}
            </span>
          </button>
        </div>

        <div className="space-y-3 p-4">
          {selectedRun.entries.length === 0 ? (
            <p className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
              {labels.noTimelineEntries}
            </p>
          ) : (
            selectedRun.entries.map((entry) => {
              const st = getStatusMeta(entry.outcome);
              return (
                <div
                  key={entry.id}
                  data-testid={`history-entry-${entry.id}`}
                  className="rounded-lg border p-3"
                  style={{
                    backgroundColor: "var(--color-bg-elevated)",
                    borderColor: "var(--color-border-subtle)",
                  }}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className="inline-flex items-center gap-1.5 text-xs font-semibold"
                      style={{ color: "var(--color-text-primary)" }}
                    >
                      <OrciaIcon name={st.icon} size={13} />
                      <span>{entry.nodeTitle}</span>
                    </span>
                    <span
                      className="text-[11px] tabular-nums"
                      style={{ color: "var(--color-text-secondary)" }}
                    >
                      {entry.timestamp}
                    </span>
                  </div>
                  <p
                    className="mt-1 text-xs"
                    style={{ color: "var(--color-text-secondary)" }}
                  >
                    {entry.detail}
                  </p>
                  {showReplayData && entry.replayData ? (
                    <pre
                      data-testid={`history-replay-json-${entry.id}`}
                      className="mt-2 overflow-x-auto rounded border p-2 text-[11px]"
                      style={{
                        backgroundColor: "var(--color-surface-card)",
                        borderColor: "var(--color-border-subtle)",
                        color: "var(--color-text-primary)",
                      }}
                    >
                      {JSON.stringify(entry.replayData, null, 2)}
                    </pre>
                  ) : null}
                </div>
              );
            })
          )}
        </div>
      </section>
    </div>
  );
}
