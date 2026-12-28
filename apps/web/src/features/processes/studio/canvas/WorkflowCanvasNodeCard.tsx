import {
  OrciaIcon,
  WorkflowPortAnchor,
  type OrciaIconName,
  type WorkflowPortAnchorTone,
} from "@orcia/ui";
import React from "react";
import { formatI18nTemplate } from "../../../../i18n";
import type { ProcessStudio2dLabels } from "../../../../i18n/locales/process_studio_2d_labels";
import type { WorkflowBrickKind, WorkflowCanvasPortName } from "../../processStudioV2Types";
import { NODE_CARD_WIDTH } from "./WorkflowCanvasEdgeLayer";
import {
  getPortsForBrickKind,
  hasSuboptimalOrderInLoop,
  type WorkflowCanvasEdge,
  type WorkflowCanvasNode,
} from "./workflowGraphAdapter";

export type CanvasNodeRunStatus =
  | "idle"
  | "running"
  | "completed"
  | "waiting"
  | "failed";

export interface WorkflowCanvasNodeCardProps {
  readonly node: WorkflowCanvasNode;
  readonly nodesById: ReadonlyMap<string, WorkflowCanvasNode>;
  readonly edges: ReadonlyArray<WorkflowCanvasEdge>;
  readonly selected: boolean;
  readonly readOnly: boolean;
  readonly connectingSource: { sourceId: string; sourcePort: WorkflowCanvasPortName } | null;
  readonly labels: ProcessStudio2dLabels;
  readonly runStatus?: CanvasNodeRunStatus;
  readonly onMouseDown: (event: React.MouseEvent<HTMLDivElement>) => void;
  readonly onClick: () => void;
  readonly onStartPortConnection: (
    port: WorkflowCanvasPortName,
    event: React.MouseEvent<HTMLButtonElement>,
  ) => void;
  readonly onCompletePortConnection: () => void;
}

function getBrickMeta(
  kind: WorkflowBrickKind,
  labels: ProcessStudio2dLabels,
): { icon: OrciaIconName; label: string; badgeBg: string; badgeColor: string } {
  switch (kind) {
    case "fixed_action":
      return {
        icon: "tools",
        label: labels.bricks.fixedAction,
        badgeBg: "var(--color-bg-elevated)",
        badgeColor: "var(--color-text-secondary)",
      };
    case "ai_action":
      return {
        icon: "sparkles",
        label: labels.bricks.aiAction,
        badgeBg: "var(--color-action-primary-subtle)",
        badgeColor: "var(--color-primary-cobalt)",
      };
    case "fixed_rule":
      return {
        icon: "shield",
        label: labels.bricks.fixedRule,
        badgeBg: "var(--color-gate-emerald-bg)",
        badgeColor: "var(--color-gate-emerald)",
      };
    case "ai_judge":
      return {
        icon: "scale",
        label: labels.bricks.aiJudge,
        badgeBg: "var(--color-ontology-bg)",
        badgeColor: "var(--color-ontology-cyan)",
      };
    case "human_action":
      return {
        icon: "user",
        label: labels.bricks.humanAction,
        badgeBg: "var(--color-arbitration-bg)",
        badgeColor: "var(--color-arbitration-amber)",
      };
    case "trial_zone":
    default:
      return {
        icon: "regenerate",
        label: labels.bricks.trialZone,
        badgeBg: "var(--color-action-primary-subtle)",
        badgeColor: "var(--color-primary-cobalt)",
      };
  }
}

function getPortTone(port: WorkflowCanvasPortName): WorkflowPortAnchorTone {
  if (port === "pass" || port === "loop_valid") return "emerald";
  if (port === "fail" || port === "error") return "crimson";
  if (port === "loop_limit") return "amber";
  return "cobalt";
}

function getPortLabel(port: WorkflowCanvasPortName, labels: ProcessStudio2dLabels): string {
  switch (port) {
    case "pass":
      return labels.ports.pass;
    case "fail":
      return labels.ports.fail;
    case "error":
      return labels.ports.error;
    case "loop_valid":
      return labels.ports.loopValid;
    case "loop_limit":
      return labels.ports.loopLimit;
    case "out":
    default:
      return labels.ports.out;
  }
}

function getRunStatusBorder(status?: CanvasNodeRunStatus): string | undefined {
  if (status === "running") return "var(--color-primary-cobalt)";
  if (status === "completed") return "var(--color-gate-emerald)";
  if (status === "waiting") return "var(--color-arbitration-amber)";
  if (status === "failed") return "var(--color-stale-crimson)";
  return undefined;
}

export function WorkflowCanvasNodeCard({
  node,
  nodesById,
  edges,
  selected,
  readOnly,
  connectingSource,
  labels,
  runStatus,
  onMouseDown,
  onClick,
  onStartPortConnection,
  onCompletePortConnection,
}: WorkflowCanvasNodeCardProps): React.ReactElement {
  const meta = getBrickMeta(node.kind, labels);
  const ports = getPortsForBrickKind(node.kind);
  const isTargetCandidate = Boolean(
    connectingSource && connectingSource.sourceId !== node.id && !readOnly,
  );
  const suboptimalLoop =
    node.kind === "trial_zone" && node.loopData
      ? hasSuboptimalOrderInLoop(node.loopData.items, nodesById)
      : false;
  const hasLoopLimitEdge =
    node.kind === "trial_zone"
      ? edges.some((e) => e.sourceId === node.id && e.sourcePort === "loop_limit")
      : true;
  const runBorder = getRunStatusBorder(runStatus);
  const externalToolLabel =
    typeof node.config.externalToolLabel === "string" ? node.config.externalToolLabel : "";

  return (
    <div
      role="button"
      tabIndex={0}
      data-testid={`workflow-node-card-${node.id}`}
      data-node-kind={node.kind}
      data-run-status={runStatus ?? "idle"}
      onMouseDown={onMouseDown}
      onClick={(e) => {
        e.stopPropagation();
        if (isTargetCandidate) {
          onCompletePortConnection();
          return;
        }
        onClick();
      }}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onClick();
        }
      }}
      style={{
        position: "absolute",
        left: `${node.x}px`,
        top: `${node.y}px`,
        width: `${NODE_CARD_WIDTH}px`,
        backgroundColor: "var(--color-surface-card)",
        borderColor: selected
          ? "var(--color-primary-cobalt)"
          : (runBorder ?? "var(--color-border-subtle)"),
        boxShadow: selected ? "0 0 0 2px var(--color-action-primary-subtle)" : "var(--shadow-card)",
      }}
      className="rounded-xl border transition-shadow select-none"
    >
      {!readOnly ? (
        <div
          className="absolute -left-2 top-[51px] z-10"
          onMouseUp={(e) => {
            if (isTargetCandidate) {
              e.stopPropagation();
              onCompletePortConnection();
            }
          }}
        >
          <WorkflowPortAnchor
            tone="neutral"
            validTarget={isTargetCandidate}
            ariaLabel={`${labels.ports.out} → ${node.title}`}
            testId={`workflow-port-in-${node.id}`}
            onClick={(e) => {
              e.stopPropagation();
              if (isTargetCandidate) onCompletePortConnection();
            }}
          />
        </div>
      ) : null}

      <div
        className="flex items-center justify-between gap-2 border-b px-3 py-2"
        style={{ borderColor: "var(--color-border-subtle)" }}
      >
        <span
          className="inline-flex items-center gap-1.5 rounded px-2 py-0.5 text-[11px] font-semibold"
          style={{ backgroundColor: meta.badgeBg, color: meta.badgeColor }}
        >
          <OrciaIcon name={meta.icon} size={12} />
          <span>{meta.label}</span>
        </span>
        {node.kind === "trial_zone" && node.loopData ? (
          <span
            className="text-[10px] font-semibold tabular-nums"
            style={{ color: "var(--color-text-secondary)" }}
          >
            {formatI18nTemplate(labels.canvas.trialZoneAttemptsTemplate, {
              count: node.loopData.maxAttempts,
            })}
          </span>
        ) : null}
      </div>

      <div className="space-y-2 px-3 py-2.5">
        <div
          className="truncate text-xs font-semibold"
          style={{ color: "var(--color-text-primary)" }}
        >
          {node.title}
        </div>
        {node.summary ? (
          <p
            className="line-clamp-2 text-[11px]"
            style={{ color: "var(--color-text-secondary)" }}
          >
            {node.summary}
          </p>
        ) : null}

        {externalToolLabel ? (
          <div
            data-testid={`workflow-node-external-badge-${node.id}`}
            className="inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-semibold"
            style={{
              backgroundColor: "var(--color-bg-elevated)",
              color: "var(--color-text-secondary)",
            }}
          >
            <OrciaIcon name="plug" size={11} />
            <span>
              {labels.canvas.externalDelegatedBadge}: {externalToolLabel}
            </span>
          </div>
        ) : null}

        {node.kind === "trial_zone" && node.loopData ? (
          <div className="space-y-1.5">
            <div className="flex flex-wrap gap-1">
              <span
                className="rounded px-1.5 py-0.5 text-[10px] font-medium"
                style={{
                  backgroundColor: "var(--color-bg-elevated)",
                  color: "var(--color-text-secondary)",
                }}
              >
                {node.loopData.strategy === "aggregated_audit"
                  ? labels.canvas.strategyAggregated
                  : labels.canvas.strategyFailFast}
              </span>
              {node.loopData.rememberPreviousRejections ? (
                <span
                  className="rounded px-1.5 py-0.5 text-[10px] font-medium"
                  style={{
                    backgroundColor: "var(--color-bg-elevated)",
                    color: "var(--color-text-secondary)",
                  }}
                >
                  {labels.canvas.rememberRejectionsBadge}
                </span>
              ) : null}
            </div>
            {node.loopData.items.length > 0 ? (
              <div className="flex flex-wrap gap-1">
                {node.loopData.items.map((itemId) => (
                  <span
                    key={itemId}
                    className="rounded border px-1.5 py-0.5 text-[10px]"
                    style={{
                      borderColor: "var(--color-border-subtle)",
                      color: "var(--color-text-secondary)",
                    }}
                  >
                    {itemId}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-[10px]" style={{ color: "var(--color-text-secondary)" }}>
                {labels.canvas.trialZoneEmptyMembers}
              </p>
            )}
            {suboptimalLoop ? (
              <div
                data-testid={`workflow-loop-suboptimal-${node.id}`}
                className="flex items-start gap-1 rounded px-2 py-1 text-[10px]"
                style={{
                  backgroundColor: "var(--color-arbitration-bg)",
                  color: "var(--color-arbitration-amber)",
                }}
              >
                <OrciaIcon name="warning" size={12} />
                <span>{labels.canvas.loopSuboptimalOrderWarning}</span>
              </div>
            ) : null}
          </div>
        ) : null}

        <div className="space-y-1.5 pt-1">
          {ports.map((port) => {
            const connected = edges.some(
              (e) => e.sourceId === node.id && e.sourcePort === port,
            );
            const active =
              connectingSource?.sourceId === node.id &&
              connectingSource.sourcePort === port;
            const missingLimit = port === "loop_limit" && !hasLoopLimitEdge;
            return (
              <div
                key={port}
                className="relative flex items-center justify-end gap-1.5 pr-1 text-[10px] font-medium"
                style={{ color: "var(--color-text-secondary)" }}
              >
                {missingLimit ? (
                  <span
                    className="rounded px-1 text-[9px] font-semibold"
                    style={{
                      backgroundColor: "var(--color-arbitration-bg)",
                      color: "var(--color-arbitration-amber)",
                    }}
                  >
                    {labels.canvas.loopLimitRequiredTag}
                  </span>
                ) : null}
                <span>{getPortLabel(port, labels)}</span>
                <div className="-mr-[22px]">
                  <WorkflowPortAnchor
                    tone={getPortTone(port)}
                    connected={connected}
                    active={active}
                    ariaLabel={`${node.title} — ${getPortLabel(port, labels)}`}
                    testId={`workflow-port-${node.id}-${port}`}
                    onMouseDown={(e) => {
                      e.stopPropagation();
                      if (!readOnly) onStartPortConnection(port, e);
                    }}
                    onClick={(e) => {
                      e.stopPropagation();
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
