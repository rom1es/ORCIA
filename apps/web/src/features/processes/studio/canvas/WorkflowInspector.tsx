import { OrciaAlertBanner, OrciaIcon } from "@orcia/ui";
import React, { useEffect, useState } from "react";
import { resolveDictionaryForFlag } from "../../../../i18n";
import type { WorkflowCanvasPortName } from "../../processStudioV2Types";
import { WorkflowInspectorConfigForms } from "./WorkflowInspectorConfigForms";
import {
  connectEdgeWithSinglePortRule,
  getPortsForBrickKind,
  type WorkflowCanvasEdge,
  type WorkflowCanvasNode,
} from "./workflowGraphAdapter";

export interface WorkflowInspectorProps {
  readonly node: WorkflowCanvasNode | null;
  readonly nodes: ReadonlyArray<WorkflowCanvasNode>;
  readonly edges: ReadonlyArray<WorkflowCanvasEdge>;
  readonly isFr: boolean;
  readonly readOnly?: boolean;
  readonly onClose: () => void;
  readonly onChangeGraph: (
    nextNodes: WorkflowCanvasNode[],
    nextEdges: WorkflowCanvasEdge[],
  ) => void;
}

export function WorkflowInspector({
  node,
  nodes,
  edges,
  isFr,
  readOnly = false,
  onClose,
  onChangeGraph,
}: WorkflowInspectorProps): React.ReactElement {
  const labels = resolveDictionaryForFlag(isFr).processStudio2d;
  const ins = labels.inspector;
  const [cycleRejected, setCycleRejected] = useState<boolean>(false);

  useEffect(() => {
    setCycleRejected(false);
  }, [node?.id]);

  if (!node) {
    return (
      <aside
        data-testid="workflow-inspector-empty"
        className="h-full min-h-0 overflow-y-auto p-4 text-xs"
        style={{
          backgroundColor: "var(--color-surface-card)",
          borderColor: "var(--color-border-subtle)",
          color: "var(--color-text-secondary)",
        }}
      >
        <div className="font-semibold" style={{ color: "var(--color-text-primary)" }}>
          {ins.emptyTitle}
        </div>
        <p className="mt-1">{ins.emptyDescription}</p>
      </aside>
    );
  }

  const updateNode = (patch: Partial<WorkflowCanvasNode>) => {
    if (readOnly) return;
    onChangeGraph(
      nodes.map((n) => (n.id === node.id ? { ...n, ...patch } : n)),
      [...edges],
    );
  };

  const handleDeleteNode = () => {
    if (readOnly) return;
    onChangeGraph(
      nodes.filter((n) => n.id !== node.id),
      edges.filter((e) => e.sourceId !== node.id && e.targetId !== node.id),
    );
    onClose();
  };

  const handlePortTargetChange = (port: WorkflowCanvasPortName, targetId: string) => {
    if (readOnly) return;
    if (!targetId) {
      setCycleRejected(false);
      onChangeGraph(
        [...nodes],
        edges.filter((e) => !(e.sourceId === node.id && e.sourcePort === port)),
      );
      return;
    }
    const result = connectEdgeWithSinglePortRule(edges, node.id, port, targetId);
    if (result.ok) {
      setCycleRejected(false);
      onChangeGraph([...nodes], result.edges);
    } else {
      setCycleRejected(true);
    }
  };

  const ports = getPortsForBrickKind(node.kind);
  const candidateTargets = nodes.filter((n) => n.id !== node.id);
  const getPortLabel = (port: WorkflowCanvasPortName): string => {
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
  };

  return (
    <aside
      data-testid="workflow-inspector-panel"
      className="h-full min-h-0 space-y-4 overflow-y-auto p-4"
      style={{
        backgroundColor: "var(--color-surface-card)",
        borderColor: "var(--color-border-subtle)",
      }}
    >
      <div className="flex items-center justify-between gap-2">
        <h3
          className="text-sm font-semibold"
          style={{ color: "var(--color-text-primary)" }}
        >
          {ins.title}
        </h3>
        <button
          type="button"
          aria-label={ins.closeAriaLabel}
          onClick={onClose}
          className="orcia-ds-btn-secondary p-1"
        >
          <OrciaIcon name="close" size={14} />
        </button>
      </div>

      {readOnly ? (
        <OrciaAlertBanner tone="cobalt" role="status">
          {ins.readOnlyNotice}
        </OrciaAlertBanner>
      ) : null}

      {cycleRejected ? (
        <OrciaAlertBanner tone="crimson" role="alert" testId="inspector-cycle-rejected-banner">
          {labels.canvas.cycleRejectedWarning}
        </OrciaAlertBanner>
      ) : null}

      <div className="space-y-3">
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.labelField}</span>
          <input
            type="text"
            disabled={readOnly}
            data-testid="inspector-node-title-input"
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            value={node.title}
            onChange={(e) => updateNode({ title: e.target.value })}
            className="orcia-ds-input w-full"
          />
        </label>
        <label className="block space-y-1 text-xs">
          <span style={{ color: "var(--color-text-secondary)" }}>{ins.summaryField}</span>
          <textarea
            disabled={readOnly}
            rows={2}
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            value={node.summary}
            onChange={(e) => updateNode({ summary: e.target.value })}
            className="orcia-ds-input w-full"
          />
        </label>
      </div>

      {node.kind === "trial_zone" && node.loopData ? (
        <div
          className="space-y-3 border-t pt-3"
          style={{ borderColor: "var(--color-border-subtle)" }}
        >
          <label className="block space-y-1 text-xs">
            <span style={{ color: "var(--color-text-secondary)" }}>
              {ins.loopMaxAttemptsField}
            </span>
            <input
              type="number"
              min={1}
              max={10}
              disabled={readOnly}
              data-testid="inspector-loop-max-attempts-input"
              autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
              value={node.loopData.maxAttempts}
              onChange={(e) => {
                const raw = Number.parseInt(e.target.value, 10);
                const nextVal = Number.isNaN(raw) ? 1 : raw;
                updateNode({
                  loopData: { ...node.loopData!, maxAttempts: nextVal },
                });
              }}
              className="orcia-ds-input w-full tabular-nums"
            />
          </label>
          <label className="block space-y-1 text-xs">
            <span style={{ color: "var(--color-text-secondary)" }}>
              {ins.loopStrategyField}
            </span>
            <select
              disabled={readOnly}
              value={node.loopData.strategy}
              onChange={(e) =>
                updateNode({
                  loopData: {
                    ...node.loopData!,
                    strategy: e.target.value as "fail_fast" | "aggregated_audit",
                  },
                })
              }
              className="orcia-ds-input w-full"
            >
              <option value="fail_fast">{labels.canvas.strategyFailFast}</option>
              <option value="aggregated_audit">{labels.canvas.strategyAggregated}</option>
            </select>
          </label>
          <label className="flex items-center gap-2 text-xs">
            <input
              type="checkbox"
              disabled={readOnly}
              autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
              checked={node.loopData.rememberPreviousRejections}
              onChange={(e) =>
                updateNode({
                  loopData: {
                    ...node.loopData!,
                    rememberPreviousRejections: e.target.checked,
                  },
                })
              }
            />
            <span style={{ color: "var(--color-text-primary)" }}>
              {ins.loopRememberRejectionsField}
            </span>
          </label>
        </div>
      ) : (
        <div
          className="border-t pt-3"
          style={{ borderColor: "var(--color-border-subtle)" }}
        >
          <WorkflowInspectorConfigForms
            node={node}
            readOnly={readOnly}
            labels={labels}
            onUpdateNode={updateNode}
          />
        </div>
      )}

      <div
        className="space-y-2 border-t pt-3"
        style={{ borderColor: "var(--color-border-subtle)" }}
      >
        <div
          className="text-xs font-semibold"
          style={{ color: "var(--color-text-primary)" }}
        >
          {ins.outgoingPortsTitle}
        </div>
        {ports.map((port) => {
          const currentTarget =
            edges.find((e) => e.sourceId === node.id && e.sourcePort === port)
              ?.targetId ?? "";
          return (
            <label key={port} className="block space-y-1 text-xs">
              <span style={{ color: "var(--color-text-secondary)" }}>
                {getPortLabel(port)}
              </span>
              <select
                disabled={readOnly}
                data-testid={`inspector-port-select-${port}`}
                value={currentTarget}
                onChange={(e) => handlePortTargetChange(port, e.target.value)}
                className="orcia-ds-input w-full"
              >
                <option value="">{ins.targetUnassignedOption}</option>
                {candidateTargets.map((target) => (
                  <option key={target.id} value={target.id}>
                    {target.title}
                  </option>
                ))}
              </select>
            </label>
          );
        })}
      </div>

      {!readOnly ? (
        <div
          className="border-t pt-3"
          style={{ borderColor: "var(--color-border-subtle)" }}
        >
          <button
            type="button"
            data-testid="inspector-delete-node-btn"
            onClick={handleDeleteNode}
            className="orcia-ds-btn-secondary inline-flex w-full items-center justify-center gap-1.5 text-xs"
            style={{ color: "var(--color-stale-crimson)" }}
          >
            <OrciaIcon name="close" size={12} />
            <span>{ins.deleteNodeBtn}</span>
          </button>
        </div>
      ) : null}
    </aside>
  );
}
