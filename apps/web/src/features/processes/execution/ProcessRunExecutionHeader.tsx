import {
  OrciaIcon,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  StatusBadge,
} from "@orcia/ui";
import React from "react";
import { formatI18nTemplate, resolveDictionaryForFlag } from "../../../i18n";
import type { InteractiveProcessDrawerStatus } from "./interactiveRunFormatters";

export type ExecutionFocusViewMode = "hitl" | "graph" | "split";

export interface ProcessRunExecutionHeaderProps {
  readonly isFr: boolean;
  readonly title: string;
  readonly agentLabel: string;
  readonly runId: string;
  readonly status: InteractiveProcessDrawerStatus;
  readonly statusLabel: string;
  readonly workflowVersion: string;
  readonly targetEndDate?: string | null;
  readonly completedSteps: number;
  readonly totalSteps: number;
  readonly isReflexiveRunning: boolean;
  readonly runNotFound: boolean;
  readonly viewMode: ExecutionFocusViewMode;
  readonly alertSlot?: React.ReactNode;
  readonly onChangeViewMode: (mode: ExecutionFocusViewMode) => void;
  readonly onStopReflexive: () => void;
  readonly onBackToProcesses: () => void;
}

export function ProcessRunExecutionHeader({
  isFr,
  title,
  agentLabel,
  runId,
  status,
  statusLabel,
  workflowVersion,
  targetEndDate,
  completedSteps,
  totalSteps,
  isReflexiveRunning,
  runNotFound,
  viewMode,
  alertSlot,
  onChangeViewMode,
  onStopReflexive,
  onBackToProcesses,
}: ProcessRunExecutionHeaderProps): React.JSX.Element {
  const execCopy = resolveDictionaryForFlag(isFr).processVsmExecutionUi.execution;

  const statusTone =
    status === "COMPLETED_APPROVED"
      ? "emerald"
      : status === "FAILED_GATES" || status === "CANCELLED"
        ? "crimson"
        : status === "RUNNING" || status === "SLA_SUSPENDED"
          ? "cobalt"
          : "amber";

  const normalizedVersion = (workflowVersion || "1.0.0").replace(/^v/i, "");
  const safeTotal = Math.max(totalSteps, 0);
  const clampedDone = safeTotal > 0 ? Math.min(Math.max(completedSteps, 0), safeTotal) : 0;
  const progressPct =
    status === "COMPLETED_APPROVED"
      ? 100
      : safeTotal > 0
        ? Math.round((clampedDone / safeTotal) * 100)
        : 0;

  const barColor =
    status === "CANCELLED" || status === "FAILED_GATES"
      ? "var(--color-stale-crimson)"
      : status === "COMPLETED_APPROVED"
        ? "var(--color-gate-emerald)"
        : "var(--color-primary-cobalt)";

  const contextMeta = (
    <div className="flex flex-wrap items-center gap-2">
      <StatusBadge tone={statusTone} label={statusLabel} />
      <span data-testid="execution-header-version-badge">
        <StatusBadge
          tone="cyan"
          monospace
          label={formatI18nTemplate(execCopy.versionBadgeTemplate, {
            version: normalizedVersion,
          })}
        />
      </span>
      {targetEndDate ? (
        <span
          data-testid="execution-header-due-date"
          className="inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-medium"
          style={{
            borderColor: "var(--color-border-subtle)",
            backgroundColor: "var(--color-bg-elevated)",
            color: "var(--color-text-secondary)",
          }}
        >
          <OrciaIcon name="clock" size={12} />
          {formatI18nTemplate(execCopy.dueDateBadgeTemplate, { date: targetEndDate })}
        </span>
      ) : null}
    </div>
  );

  return (
    <OrciaIntegratedPageHeader
      testId="process-run-focus-header"
      icon="processes"
      title={title}
      subtitle={`${agentLabel} · ${runId}`}
      contextBadge={contextMeta}
      secondaryActions={
        <>
          {isReflexiveRunning ? (
            <button
              type="button"
              data-testid="process-stop-execution-btn"
              onClick={onStopReflexive}
              className="orcia-ds-btn orcia-ds-btn-danger orcia-ds-btn-sm orcia-ds-nowrap inline-flex items-center gap-1.5"
            >
              <OrciaIcon name="stopSquare" size={13} />
              {execCopy.stopBtn}
            </button>
          ) : null}
          <button
            type="button"
            data-testid="focus-review-back-to-processes-btn"
            onClick={onBackToProcesses}
            className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm orcia-ds-nowrap inline-flex items-center gap-1.5"
          >
            <OrciaIcon name="arrowLeft" size={13} />
            {execCopy.backToProcessesBtn}
          </button>
        </>
      }
      tabs={
        !runNotFound ? (
          <OrciaTabStrip<ExecutionFocusViewMode>
            testId="execution-view-mode-switcher"
            ariaLabel={execCopy.viewModeAriaLabel}
            variant="underline"
            activeTabId={viewMode}
            onSelectTab={onChangeViewMode}
            tabs={[
              {
                key: "hitl",
                label: execCopy.viewModeHitl,
                icon: "document",
                testId: "execution-view-mode-hitl",
              },
              {
                key: "graph",
                label: execCopy.viewModeGraph,
                icon: "processes",
                testId: "execution-view-mode-graph",
              },
              {
                key: "split",
                label: execCopy.viewModeSplit,
                icon: "target",
                testId: "execution-view-mode-split",
              },
            ]}
          />
        ) : undefined
      }
      scopeBar={
        !runNotFound ? (
          <div
            data-testid="execution-header-progress"
            className="flex min-w-[200px] flex-col gap-1"
          >
            <div
              className="flex items-center justify-between gap-2 text-xs"
              style={{ color: "var(--color-text-secondary)" }}
            >
              <span>
                {formatI18nTemplate(execCopy.progressStepsTemplate, {
                  done: status === "COMPLETED_APPROVED" && safeTotal > 0 ? safeTotal : clampedDone,
                  total: safeTotal,
                })}
              </span>
              <span className="font-mono tabular-nums">{`${progressPct}%`}</span>
            </div>
            <div
              role="progressbar"
              aria-label={execCopy.progressBarAriaLabel}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={progressPct}
              className="h-1.5 w-full overflow-hidden rounded-full"
              style={{ backgroundColor: "var(--color-surface-muted)" }}
            >
              <div
                className="h-full rounded-full transition-all"
                style={{ width: `${progressPct}%`, backgroundColor: barColor }}
              />
            </div>
          </div>
        ) : undefined
      }
      alertSlot={alertSlot}
    />
  );
}
