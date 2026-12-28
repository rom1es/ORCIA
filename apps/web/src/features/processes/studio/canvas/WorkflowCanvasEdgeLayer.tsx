import React from "react";
import type { ProcessStudio2dLabels } from "../../../../i18n/locales/process_studio_2d_labels";
import type { WorkflowCanvasPortName } from "../../processStudioV2Types";
import type { ConnectingWireState } from "./useWorkflowCanvasInteraction";
import {
  getPortsForBrickKind,
  type WorkflowCanvasEdge,
  type WorkflowCanvasNode,
} from "./workflowGraphAdapter";

export const NODE_CARD_WIDTH = 252;
const NODE_HEADER_OFFSET_Y = 58;

export interface WorkflowCanvasEdgeLayerProps {
  readonly nodes: ReadonlyArray<WorkflowCanvasNode>;
  readonly edges: ReadonlyArray<WorkflowCanvasEdge>;
  readonly connecting: ConnectingWireState | null;
  readonly readOnly: boolean;
  readonly labels: ProcessStudio2dLabels;
  readonly onDeleteEdge: (edgeId: string) => void;
}

function getPortStrokeColor(port: WorkflowCanvasPortName): string {
  switch (port) {
    case "pass":
    case "loop_valid":
      return "var(--color-gate-emerald)";
    case "fail":
    case "error":
      return "var(--color-stale-crimson)";
    case "loop_limit":
      return "var(--color-arbitration-amber)";
    case "out":
    default:
      return "var(--color-primary-cobalt)";
  }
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

function buildCubicBezierPath(
  sx: number,
  sy: number,
  tx: number,
  ty: number,
): string {
  const dx = Math.max(64, Math.abs(tx - sx) * 0.5);
  return `M ${sx} ${sy} C ${sx + dx} ${sy}, ${tx - dx} ${ty}, ${tx} ${ty}`;
}

function getSourcePortCoords(
  node: WorkflowCanvasNode,
  port: WorkflowCanvasPortName,
): { x: number; y: number } {
  const ports = getPortsForBrickKind(node.kind);
  const idx = Math.max(0, ports.indexOf(port));
  const yOffset = node.kind === "trial_zone" ? 76 + idx * 34 : NODE_HEADER_OFFSET_Y + idx * 28;
  return {
    x: node.x + NODE_CARD_WIDTH,
    y: node.y + yOffset,
  };
}

function getTargetPortCoords(node: WorkflowCanvasNode): { x: number; y: number } {
  return {
    x: node.x,
    y: node.y + NODE_HEADER_OFFSET_Y,
  };
}

export function WorkflowCanvasEdgeLayer({
  nodes,
  edges,
  connecting,
  readOnly,
  labels,
  onDeleteEdge,
}: WorkflowCanvasEdgeLayerProps): React.ReactElement {
  const nodeById = new Map<string, WorkflowCanvasNode>();
  for (const node of nodes) {
    nodeById.set(node.id, node);
  }

  const maxX = Math.max(1400, ...nodes.map((n) => n.x + NODE_CARD_WIDTH + 240));
  const maxY = Math.max(820, ...nodes.map((n) => n.y + 380));

  const previewNode = connecting ? nodeById.get(connecting.sourceId) : undefined;
  const previewStart =
    connecting && previewNode
      ? getSourcePortCoords(previewNode, connecting.sourcePort)
      : null;

  return (
    <svg
      data-testid="workflow-canvas-edge-layer"
      width={maxX}
      height={maxY}
      viewBox={`0 0 ${maxX} ${maxY}`}
      className="pointer-events-none absolute left-0 top-0 overflow-visible"
      aria-hidden="false"
    >
      {edges.map((edge) => {
        const source = nodeById.get(edge.sourceId);
        const target = nodeById.get(edge.targetId);
        if (!source || !target) return null;
        const start = getSourcePortCoords(source, edge.sourcePort);
        const end = getTargetPortCoords(target);
        const path = buildCubicBezierPath(start.x, start.y, end.x, end.y);
        const midX = (start.x + end.x) / 2;
        const midY = (start.y + end.y) / 2;
        const stroke = getPortStrokeColor(edge.sourcePort);
        const portText = getPortLabel(edge.sourcePort, labels);

        return (
          <g key={edge.id} data-testid={`workflow-edge-${edge.id}`}>
            <path
              d={path}
              fill="none"
              stroke={stroke}
              strokeWidth={2}
              strokeDasharray={edge.sourcePort === "error" || edge.sourcePort === "fail" ? "5 4" : undefined}
            />
            <circle cx={end.x} cy={end.y} r={3.5} fill={stroke} />
            <g transform={`translate(${midX}, ${midY})`}>
              <rect
                x={-38}
                y={-10}
                width={76}
                height={20}
                rx={10}
                fill="var(--color-surface-card)"
                stroke="var(--color-border-subtle)"
                strokeWidth={1}
              />
              <text
                x={0}
                y={4}
                textAnchor="middle"
                fontSize={10}
                fontWeight={600}
                fill={stroke}
              >
                {portText}
              </text>
              {!readOnly ? (
                <g
                  role="button"
                  tabIndex={0}
                  aria-label={`${labels.canvas.edgeDeleteAriaLabel}: ${portText}`}
                  data-testid={`workflow-edge-delete-${edge.id}`}
                  className="pointer-events-auto cursor-pointer"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteEdge(edge.id);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      onDeleteEdge(edge.id);
                    }
                  }}
                >
                  <circle
                    cx={38}
                    cy={-8}
                    r={7}
                    fill="var(--color-surface-card)"
                    stroke="var(--color-stale-crimson)"
                    strokeWidth={1}
                  />
                  <text
                    x={38}
                    y={-4.5}
                    textAnchor="middle"
                    fontSize={10}
                    fontWeight={700}
                    fill="var(--color-stale-crimson)"
                  >
                    ×
                  </text>
                </g>
              ) : null}
            </g>
          </g>
        );
      })}

      {connecting && previewStart ? (
        <path
          data-testid="workflow-edge-preview"
          d={buildCubicBezierPath(
            previewStart.x,
            previewStart.y,
            connecting.pointerX,
            connecting.pointerY,
          )}
          fill="none"
          stroke="var(--color-primary-cobalt)"
          strokeWidth={2}
          strokeDasharray="6 4"
        />
      ) : null}
    </svg>
  );
}
