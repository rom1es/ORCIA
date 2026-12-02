import {
  StatusBadge,
  type ControlCenterWorkspaceGovItem,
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
}

export function CockpitRunsSection({
  isFr,
  workspaces,
  activityRuns,
  activityWindow,
  onChangeActivityWindow,
  onOpenSpaceProcesses,
  onNavigateToWorkspaces,
}: CockpitRunsSectionProps): React.ReactElement {
  const { dictionary } = useI18n();
  const runsCopy = dictionary.featureCockpitGates.cockpit.runsSection;
  return (
    <section
      data-testid="cockpit-prompt-and-runs-section"
      className="orcia-bento-card"
      style={{ display: "flex", flexDirection: "column", gap: "14px" }}
    >
      {workspaces.length === 0 ? (
        <div
          data-testid="cockpit-no-workspace-empty-state"
          style={{
            padding: "16px",
            borderRadius: "var(--radius-md)",
            border: "1px dashed var(--color-border)",
            backgroundColor: "var(--color-surface-bg)",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: "12px",
          }}
        >
          <div>
            <strong>{runsCopy.emptyTitle}</strong>
            <p
              style={{
                margin: "4px 0 0 0",
                fontSize: "13px",
                color: "var(--color-muted-foreground)",
              }}
            >
              {runsCopy.emptyDescription}
            </p>
          </div>
          <button
            type="button"
            data-testid="cockpit-go-create-workspace-btn"
            onClick={onNavigateToWorkspaces}
            style={{
              padding: "7px 14px",
              borderRadius: "var(--radius-sm)",
              border: "none",
              backgroundColor: "var(--color-primary-cobalt)",
              color: "var(--color-primary-foreground)",
              fontWeight: 600,
              cursor: "pointer",
            }}
          >
            {runsCopy.createWorkspaceCta}
          </button>
        </div>
      ) : null}

      <div
        data-testid="cockpit-activity-feed-section"
        style={{ display: "flex", flexDirection: "column", gap: "10px" }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: "8px",
          }}
        >
          <h3 style={{ margin: 0, fontSize: "14px", fontWeight: 600 }}>
            {runsCopy.activityFeedTitle}
          </h3>
          <div
            role="group"
            aria-label={runsCopy.activityFeedTitle}
            className="flex items-center gap-1.5"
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
                      ? "orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm"
                      : "orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
                  }
                >
                  {winLabel}
                </button>
              );
            })}
          </div>
        </div>

        {activityRuns.length > 0 ? (
          <div
            data-testid="cockpit-active-runs-list"
            style={{ display: "grid", gap: "8px" }}
          >
            {activityRuns.map((run) => (
              <div
                key={run.runId}
                data-testid={`cockpit-run-card-${run.runId}`}
                style={{
                  padding: "10px 12px",
                  borderRadius: "var(--radius-sm)",
                  border: "1px solid var(--color-border)",
                  backgroundColor: "var(--color-surface-bg)",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: "8px",
                }}
              >
                <div>
                  <strong>{run.title}</strong>
                  <span
                    style={{
                      marginLeft: "8px",
                      fontSize: "12px",
                      color: "var(--color-muted-foreground)",
                    }}
                  >
                    ({run.workspaceName} · {formatStepKeyLabel(run.currentStepKey, isFr)})
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge
                    label={formatStepStatusLabel(run.status, isFr)}
                    tone={run.status === "COMPLETED" ? "emerald" : "cobalt"}
                  />
                  <button
                    type="button"
                    data-testid={`cockpit-activity-open-process-${run.runId}`}
                    onClick={() => onOpenSpaceProcesses(run.workspaceId, run.runId)}
                    className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
                  >
                    {runsCopy.openSpaceProcessCta}
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p
            data-testid="cockpit-activity-empty-state"
            style={{
              margin: 0,
              fontSize: "13px",
              color: "var(--color-muted-foreground)",
            }}
          >
            {runsCopy.emptyActivityInWindow}
          </p>
        )}
      </div>
    </section>
  );
}
