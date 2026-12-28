import { OrciaAlertBanner, OrciaIcon, type OrciaIconName } from "@orcia/ui";
import React, { useMemo, useState } from "react";
import { formatI18nTemplate, resolveDictionaryForFlag } from "../../../../i18n";
import type { WorkflowBrickKind } from "../../processStudioV2Types";
import { useWorkflowCanvasInteraction } from "./useWorkflowCanvasInteraction";
import { WorkflowCanvasEdgeLayer } from "./WorkflowCanvasEdgeLayer";
import {
  WorkflowCanvasNodeCard,
  type CanvasNodeRunStatus,
} from "./WorkflowCanvasNodeCard";
import {
  autoLayoutGraph,
  validateCanvasForPublish,
  type WorkflowCanvasEdge,
  type WorkflowCanvasNode,
} from "./workflowGraphAdapter";

export interface WorkflowCanvasProps {
  readonly nodes: ReadonlyArray<WorkflowCanvasNode>;
  readonly edges: ReadonlyArray<WorkflowCanvasEdge>;
  readonly selectedNodeId: string | null;
  readonly isFr: boolean;
  readonly readOnly?: boolean;
  readonly nodeRunStatuses?: Readonly<Record<string, CanvasNodeRunStatus>>;
  readonly onSelectNode: (nodeId: string | null) => void;
  readonly onChangeGraph: (
    nextNodes: WorkflowCanvasNode[],
    nextEdges: WorkflowCanvasEdge[],
  ) => void;
}

const PALETTE_BRICKS: ReadonlyArray<{ kind: WorkflowBrickKind; icon: OrciaIconName }> = [
  { kind: "fixed_action", icon: "tools" },
  { kind: "ai_action", icon: "sparkles" },
  { kind: "fixed_rule", icon: "shield" },
  { kind: "ai_judge", icon: "scale" },
  { kind: "human_action", icon: "user" },
  { kind: "trial_zone", icon: "regenerate" },
];

export function WorkflowCanvas({
  nodes,
  edges,
  selectedNodeId,
  isFr,
  readOnly = false,
  nodeRunStatuses,
  onSelectNode,
  onChangeGraph,
}: WorkflowCanvasProps): React.ReactElement {
  const labels = resolveDictionaryForFlag(isFr).processStudio2d;
  const [cycleAlert, setCycleAlert] = useState<boolean>(false);

  const nodesById = useMemo(
    () => new Map(nodes.map((n) => [n.id, n])),
    [nodes],
  );

  const publishValidation = useMemo(
    () => validateCanvasForPublish(nodes, edges),
    [nodes, edges],
  );

  const interaction = useWorkflowCanvasInteraction({
    nodes,
    edges,
    readOnly,
    onChangeNodes: (nextNodes) => onChangeGraph(nextNodes, [...edges]),
    onChangeEdges: (nextEdges) => {
      setCycleAlert(false);
      onChangeGraph([...nodes], nextEdges);
    },
    onSelectNode,
    onCycleRejected: () => setCycleAlert(true),
  });

  const getBrickLabel = (kind: WorkflowBrickKind): string => {
    switch (kind) {
      case "fixed_action":
        return labels.bricks.fixedAction;
      case "ai_action":
        return labels.bricks.aiAction;
      case "fixed_rule":
        return labels.bricks.fixedRule;
      case "ai_judge":
        return labels.bricks.aiJudge;
      case "human_action":
        return labels.bricks.humanAction;
      case "trial_zone":
      default:
        return labels.bricks.trialZone;
    }
  };

  const handleAddBrick = (kind: WorkflowBrickKind) => {
    if (readOnly) return;
    let seq = nodes.length + 1;
    let id = `n-${kind}-${seq}`;
    while (nodesById.has(id)) {
      seq += 1;
      id = `n-${kind}-${seq}`;
    }
    const offset = nodes.length * 28;
    const newNode: WorkflowCanvasNode = {
      id,
      kind,
      title: getBrickLabel(kind),
      summary: "",
      x: 120 + (offset % 360),
      y: 140 + Math.floor(offset / 360) * 180,
      config: kind === "ai_action" ? { autonomyLevel: "balanced", aiObjective: "" } : {},
      ...(kind === "trial_zone"
        ? {
            loopData: {
              maxAttempts: 3,
              strategy: "fail_fast",
              rememberPreviousRejections: true,
              items: [],
            },
          }
        : {}),
    };
    onChangeGraph([...nodes, newNode], [...edges]);
    onSelectNode(id);
  };

  const handleAutoLayout = () => {
    if (readOnly) return;
    onChangeGraph(autoLayoutGraph(nodes, edges), [...edges]);
  };

  const handleDeleteEdge = (edgeId: string) => {
    if (readOnly) return;
    onChangeGraph(
      [...nodes],
      edges.filter((e) => e.id !== edgeId),
    );
  };

  const publishReasons = publishValidation.issues.map((issue) => {
    if (issue.code === "cycle_detected") return labels.canvas.cycleRejectedWarning;
    if (issue.code === "loop_max_attempts_invalid") {
      return labels.canvas.loopMaxAttemptsInvalidWarning;
    }
    return labels.canvas.loopLimitUnwiredWarning;
  });

  return (
    <div
      data-testid="workflow-2d-canvas"
      data-readonly={readOnly ? "true" : "false"}
      className="flex h-full min-h-0 flex-1 flex-col gap-3 overflow-hidden p-3"
      style={{
        backgroundColor: "var(--color-surface-card)",
        borderColor: "var(--color-border-subtle)",
      }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {!readOnly ? (
            <>
              <span
                className="mr-1 text-xs font-semibold"
                style={{ color: "var(--color-text-secondary)" }}
              >
                {labels.canvas.paletteTitle}:
              </span>
              {PALETTE_BRICKS.map(({ kind, icon }) => (
                <button
                  key={kind}
                  type="button"
                  data-testid={`canvas-add-brick-${kind}`}
                  aria-label={`${labels.canvas.addBrickAriaPrefix}: ${getBrickLabel(kind)}`}
                  onClick={() => handleAddBrick(kind)}
                  className="orcia-ds-btn-secondary inline-flex items-center gap-1 px-2 py-1 text-xs"
                >
                  <OrciaIcon name={icon} size={12} />
                  <span>{getBrickLabel(kind)}</span>
                </button>
              ))}
            </>
          ) : (
            <span
              data-testid="canvas-readonly-badge"
              className="inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-semibold"
              style={{
                backgroundColor: "var(--color-bg-elevated)",
                color: "var(--color-text-secondary)",
              }}
            >
              <OrciaIcon name="eye" size={12} />
              <span>{labels.canvas.readOnlyBadge}</span>
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5">
          {!readOnly ? (
            <button
              type="button"
              data-testid="canvas-auto-layout-btn"
              onClick={handleAutoLayout}
              className="orcia-ds-btn-secondary px-2 py-1 text-xs"
            >
              {labels.canvas.autoLayoutLabel}
            </button>
          ) : null}
          <button
            type="button"
            data-testid="canvas-zoom-out-btn"
            aria-label={labels.canvas.zoomOutLabel}
            onClick={interaction.zoomOut}
            className="orcia-ds-btn-secondary px-2 py-1 text-xs"
          >
            <OrciaIcon name="minus" size={12} />
          </button>
          <span
            data-testid="canvas-zoom-level"
            className="min-w-[44px] text-center text-xs font-medium tabular-nums"
            style={{ color: "var(--color-text-secondary)" }}
          >
            {Math.round(interaction.zoom * 100)}%
          </span>
          <button
            type="button"
            data-testid="canvas-zoom-in-btn"
            aria-label={labels.canvas.zoomInLabel}
            onClick={interaction.zoomIn}
            className="orcia-ds-btn-secondary px-2 py-1 text-xs"
          >
            <OrciaIcon name="plus" size={12} />
          </button>
          <button
            type="button"
            data-testid="canvas-reset-view-btn"
            aria-label={labels.canvas.resetViewLabel}
            onClick={interaction.resetView}
            className="orcia-ds-btn-secondary px-2 py-1 text-xs"
          >
            <OrciaIcon name="target" size={12} />
          </button>
        </div>
      </div>

      {cycleAlert ? (
        <OrciaAlertBanner tone="crimson" role="alert" testId="canvas-cycle-rejected-banner">
          {labels.canvas.cycleRejectedWarning}
        </OrciaAlertBanner>
      ) : null}

      {!readOnly && !publishValidation.valid ? (
        <OrciaAlertBanner tone="amber" role="status" testId="canvas-publish-guard-banner">
          {formatI18nTemplate(labels.canvas.publishBlockedSummaryTemplate, {
            reasons: publishReasons.join(" · "),
          })}
        </OrciaAlertBanner>
      ) : null}

      {interaction.connecting ? (
        <div
          role="status"
          data-testid="canvas-connecting-hint"
          className="rounded border px-3 py-1.5 text-xs"
          style={{
            backgroundColor: "var(--color-action-primary-subtle)",
            borderColor: "var(--color-primary-cobalt)",
            color: "var(--color-text-primary)",
          }}
        >
          {labels.canvas.connectPortHint}
        </div>
      ) : null}

      <div
        ref={interaction.containerRef}
        data-testid="workflow-2d-canvas-viewport"
        onMouseDown={interaction.startCanvasPan}
        className="relative min-h-[320px] w-full flex-1 overflow-auto rounded-lg border"
        style={{
          backgroundColor: "var(--color-bg-elevated)",
          borderColor: "var(--color-border-subtle)",
          backgroundImage:
            "radial-gradient(var(--color-border-subtle) 1px, transparent 1px)",
          backgroundSize: "20px 20px",
        }}
      >
        {nodes.length === 0 ? (
          <div
            className="flex h-full items-center justify-center p-6 text-xs"
            style={{ color: "var(--color-text-secondary)" }}
          >
            {labels.canvas.emptyCanvasLabel}
          </div>
        ) : (
          <div
            style={{
              position: "relative",
              minWidth: "1200px",
              minHeight: "680px",
              transform: `translate(${interaction.pan.x}px, ${interaction.pan.y}px) scale(${interaction.zoom})`,
              transformOrigin: "0 0",
            }}
          >
            <WorkflowCanvasEdgeLayer
              nodes={nodes}
              edges={edges}
              connecting={interaction.connecting}
              readOnly={readOnly}
              labels={labels}
              onDeleteEdge={handleDeleteEdge}
            />
            {nodes.map((node) => (
              <WorkflowCanvasNodeCard
                key={node.id}
                node={node}
                nodesById={nodesById}
                edges={edges}
                selected={node.id === selectedNodeId}
                readOnly={readOnly}
                connectingSource={
                  interaction.connecting
                    ? {
                        sourceId: interaction.connecting.sourceId,
                        sourcePort: interaction.connecting.sourcePort,
                      }
                    : null
                }
                labels={labels}
                runStatus={nodeRunStatuses?.[node.id]}
                onMouseDown={(e) => interaction.startNodeDrag(node, e)}
                onClick={() => onSelectNode(node.id)}
                onStartPortConnection={(port, e) =>
                  interaction.startPortConnection(node.id, port, e)
                }
                onCompletePortConnection={() =>
                  interaction.completePortConnection(node.id)
                }
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
