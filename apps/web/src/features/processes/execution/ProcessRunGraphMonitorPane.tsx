import { OrciaIcon, StatusBadge, type UiAgentTraceEventItem } from "@orcia/ui";
import React, { useMemo, useState } from "react";
import { formatI18nTemplate, resolveDictionaryForFlag } from "../../../i18n";
import type { WorkflowDefinitionV2Item } from "../processStudioV2Data";
import type { WorkflowCanvasGraphSpec } from "../processStudioV2Types";
import { WorkflowCanvas } from "../studio/canvas/WorkflowCanvas";
import type { CanvasNodeRunStatus } from "../studio/canvas/WorkflowCanvasNodeCard";
import { projectWorkflowV2ToCanvas } from "../studio/canvas/workflowGraphAdapter";
import type { InteractiveProcessDrawerStatus } from "./interactiveRunFormatters";
import type {
  RunAuditEntrySummary,
  RunSubStepRecordSummary,
} from "./interactiveRunSyncHelpers";

export interface ProcessRunGraphMonitorPaneProps {
  readonly isFr: boolean;
  readonly workflow: WorkflowDefinitionV2Item;
  readonly workflowSnapshot: WorkflowCanvasGraphSpec | null;
  readonly status: InteractiveProcessDrawerStatus;
  readonly currentSubIndex: number;
  readonly subStepRecords: readonly RunSubStepRecordSummary[];
  readonly traceEvents: readonly UiAgentTraceEventItem[];
  readonly auditTrail: readonly RunAuditEntrySummary[];
}

function mapRecordStatusToCanvasStatus(raw: string): CanvasNodeRunStatus {
  const upper = raw.toUpperCase();
  if (upper === "COMPLETED" || upper === "COMPLETED_APPROVED" || upper === "SKIPPED") {
    return "completed";
  }
  if (upper === "FAILED" || upper === "FAILED_GATES" || upper === "CANCELLED") {
    return "failed";
  }
  if (upper.startsWith("WAITING_")) return "waiting";
  if (upper === "RUNNING") return "running";
  return "idle";
}

function getToneForNodeStatus(status: CanvasNodeRunStatus): "emerald" | "amber" | "cobalt" | "crimson" | "neutral" {
  if (status === "completed") return "emerald";
  if (status === "waiting") return "amber";
  if (status === "running") return "cobalt";
  if (status === "failed") return "crimson";
  return "neutral";
}

export function ProcessRunGraphMonitorPane({
  isFr,
  workflow,
  workflowSnapshot,
  status,
  currentSubIndex,
  subStepRecords,
  traceEvents,
  auditTrail,
}: ProcessRunGraphMonitorPaneProps): React.JSX.Element {
  const dict = resolveDictionaryForFlag(isFr);
  const execCopy = dict.processVsmExecutionUi.execution;
  const trialZoneLabel = dict.processStudio2d.bricks.trialZone;
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const projection = useMemo(() => {
    const wfForGraph: WorkflowDefinitionV2Item = workflowSnapshot
      ? { ...workflow, canvas_graph: workflowSnapshot }
      : workflow;
    return projectWorkflowV2ToCanvas(wfForGraph, trialZoneLabel);
  }, [workflow, workflowSnapshot, trialZoneLabel]);

  const recordBySubStepId = useMemo(() => {
    const map = new Map<string, RunSubStepRecordSummary>();
    for (const rec of subStepRecords) {
      map.set(rec.sub_step_id, rec);
    }
    return map;
  }, [subStepRecords]);

  const nodeRunStatuses = useMemo<Record<string, CanvasNodeRunStatus>>(() => {
    const statuses: Record<string, CanvasNodeRunStatus> = {};
    const enabledSubSteps = workflow.sub_steps.filter((s) => s.enabled);
    const activeSubStepId = enabledSubSteps[currentSubIndex]?.id;
    const isTerminalOk = status === "COMPLETED_APPROVED";
    const isTerminalFail = status === "FAILED_GATES" || status === "CANCELLED";

    for (const node of projection.nodes) {
      const linkedId = node.sourceSubStepId ?? undefined;
      if (linkedId && recordBySubStepId.has(linkedId)) {
        statuses[node.id] = mapRecordStatusToCanvasStatus(recordBySubStepId.get(linkedId)!.status);
        continue;
      }
      if (isTerminalOk) {
        statuses[node.id] = "completed";
      } else if (linkedId && activeSubStepId && linkedId === activeSubStepId) {
        statuses[node.id] = isTerminalFail
          ? "failed"
          : status === "RUNNING"
            ? "running"
            : "waiting";
      } else if (isTerminalFail && subStepRecords.length === 0) {
        statuses[node.id] = "failed";
      } else {
        statuses[node.id] = "idle";
      }
    }
    return statuses;
  }, [projection.nodes, workflow.sub_steps, currentSubIndex, status, recordBySubStepId, subStepRecords.length]);

  const selectedNode = useMemo(
    () => projection.nodes.find((n) => n.id === selectedNodeId) ?? null,
    [projection.nodes, selectedNodeId],
  );

  const filteredEvents = useMemo(() => {
    if (!selectedNode) return traceEvents;
    const needle = (selectedNode.sourceSubStepId || selectedNode.title || "").toLowerCase();
    if (!needle) return traceEvents;
    const matched = traceEvents.filter((ev) => {
      const haystack = `${ev.label} ${ev.thoughtContent ?? ""} ${ev.groupKey ?? ""} ${ev.actorSlug}`.toLowerCase();
      return haystack.includes(needle);
    });
    return matched.length > 0 ? matched : traceEvents;
  }, [selectedNode, traceEvents]);

  return (
    <section
      data-testid="process-run-graph-monitor-pane"
      className="flex flex-col gap-3 rounded-lg border p-3"
      style={{
        borderColor: "var(--color-border-subtle)",
        backgroundColor: "var(--color-bg-surface)",
      }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <OrciaIcon name="processes" size={16} />
          <h2
            className="text-sm font-semibold"
            style={{ color: "var(--color-text-primary)" }}
          >
            {execCopy.graphMonitorTitle}
          </h2>
        </div>
        <span className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
          {execCopy.graphMonitorReadOnlyNote}
        </span>
      </div>

      <div className="flex flex-wrap gap-2">
        {(["completed", "running", "waiting", "failed", "idle"] as const).map((key) => (
          <StatusBadge
            key={key}
            tone={getToneForNodeStatus(key)}
            label={execCopy.graphStepStatusLabels[key] ?? key}
          />
        ))}
      </div>

      <WorkflowCanvas
        nodes={projection.nodes}
        edges={projection.edges}
        selectedNodeId={selectedNodeId}
        isFr={isFr}
        readOnly={true}
        nodeRunStatuses={nodeRunStatuses}
        onSelectNode={setSelectedNodeId}
        onChangeGraph={() => {
          /* read-only execution monitor */
        }}
      />

      <div
        data-testid="graph-monitor-logs-panel"
        className="grid gap-3 rounded-lg border p-3 md:grid-cols-2"
        style={{
          borderColor: "var(--color-border-subtle)",
          backgroundColor: "var(--color-bg-elevated)",
        }}
      >
        <div className="flex flex-col gap-2">
          <div className="flex items-center justify-between gap-2">
            <h3
              className="text-xs font-semibold uppercase tracking-wide"
              style={{ color: "var(--color-text-secondary)" }}
            >
              {execCopy.graphLogsTitle}
            </h3>
            <span
              data-testid="graph-monitor-selected-step"
              className="text-xs"
              style={{ color: "var(--color-text-primary)" }}
            >
              {selectedNode
                ? formatI18nTemplate(execCopy.graphSelectedStepTemplate, {
                    step: selectedNode.title,
                  })
                : execCopy.graphAllStepsLabel}
            </span>
          </div>
          {filteredEvents.length === 0 ? (
            <p className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
              {execCopy.graphLogsEmpty}
            </p>
          ) : (
            <ul className="flex max-h-48 flex-col gap-1.5 overflow-y-auto text-xs">
              {filteredEvents.map((ev) => (
                <li
                  key={ev.eventId}
                  className="rounded border px-2 py-1.5"
                  style={{
                    borderColor: "var(--color-border-subtle)",
                    backgroundColor: "var(--color-bg-surface)",
                  }}
                >
                  <div className="flex items-center justify-between gap-2 font-medium">
                    <span style={{ color: "var(--color-text-primary)" }}>{ev.label}</span>
                    <span className="font-mono" style={{ color: "var(--color-text-secondary)" }}>
                      {ev.groupKey || ev.actorSlug}
                    </span>
                  </div>
                  {ev.thoughtContent ? (
                    <p className="mt-0.5" style={{ color: "var(--color-text-secondary)" }}>
                      {ev.thoughtContent}
                    </p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="flex flex-col gap-2">
          <h3
            className="text-xs font-semibold uppercase tracking-wide"
            style={{ color: "var(--color-text-secondary)" }}
          >
            {execCopy.graphAuditTitle}
          </h3>
          {auditTrail.length === 0 ? (
            <p className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
              {execCopy.graphNoAuditEntries}
            </p>
          ) : (
            <ul className="flex max-h-48 flex-col gap-1.5 overflow-y-auto text-xs">
              {auditTrail.map((entry, idx) => (
                <li
                  key={`${entry.event ?? "audit"}-${entry.at_iso ?? idx}`}
                  className="rounded border px-2 py-1.5"
                  style={{
                    borderColor: "var(--color-border-subtle)",
                    backgroundColor: "var(--color-bg-surface)",
                  }}
                >
                  <div className="flex items-center justify-between gap-2 font-mono">
                    <span style={{ color: "var(--color-text-primary)" }}>
                      {entry.event || "EVENT"}
                    </span>
                    <span style={{ color: "var(--color-text-secondary)" }}>
                      {entry.actor_id || ""}
                    </span>
                  </div>
                  {entry.reason ? (
                    <p className="mt-0.5" style={{ color: "var(--color-text-secondary)" }}>
                      {entry.reason}
                    </p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  );
}
