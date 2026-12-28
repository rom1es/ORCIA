import { useCallback, useEffect, useRef, useState } from "react";
import type { WorkflowCanvasPortName } from "../../processStudioV2Types";
import {
  connectEdgeWithSinglePortRule,
  type WorkflowCanvasEdge,
  type WorkflowCanvasNode,
} from "./workflowGraphAdapter";

export interface ConnectingWireState {
  sourceId: string;
  sourcePort: WorkflowCanvasPortName;
  pointerX: number;
  pointerY: number;
}

export interface UseWorkflowCanvasInteractionArgs {
  readonly nodes: ReadonlyArray<WorkflowCanvasNode>;
  readonly edges: ReadonlyArray<WorkflowCanvasEdge>;
  readonly readOnly: boolean;
  readonly onChangeNodes: (nextNodes: WorkflowCanvasNode[]) => void;
  readonly onChangeEdges: (nextEdges: WorkflowCanvasEdge[]) => void;
  readonly onSelectNode: (nodeId: string | null) => void;
  readonly onCycleRejected: () => void;
}

const MIN_ZOOM = 0.45;
const MAX_ZOOM = 1.65;

export function useWorkflowCanvasInteraction({
  nodes,
  edges,
  readOnly,
  onChangeNodes,
  onChangeEdges,
  onSelectNode,
  onCycleRejected,
}: UseWorkflowCanvasInteractionArgs) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [zoom, setZoom] = useState<number>(1);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [connecting, setConnecting] = useState<ConnectingWireState | null>(null);

  const dragNodeRef = useRef<{
    nodeId: string;
    startClientX: number;
    startClientY: number;
    originX: number;
    originY: number;
  } | null>(null);

  const panDragRef = useRef<{
    startClientX: number;
    startClientY: number;
    originX: number;
    originY: number;
  } | null>(null);

  const nodesRef = useRef(nodes);
  const edgesRef = useRef(edges);
  const connectingRef = useRef(connecting);
  const onChangeNodesRef = useRef(onChangeNodes);
  nodesRef.current = nodes;
  edgesRef.current = edges;
  connectingRef.current = connecting;
  onChangeNodesRef.current = onChangeNodes;

  const clientToCanvas = useCallback(
    (clientX: number, clientY: number): { x: number; y: number } => {
      const el = containerRef.current;
      const rect = el?.getBoundingClientRect();
      if (!el || !rect) return { x: clientX, y: clientY };
      return {
        x: (clientX - rect.left + el.scrollLeft - pan.x) / zoom,
        y: (clientY - rect.top + el.scrollTop - pan.y) / zoom,
      };
    },
    [pan.x, pan.y, zoom],
  );

  const startNodeDrag = useCallback(
    (node: WorkflowCanvasNode, event: React.MouseEvent<HTMLElement>) => {
      onSelectNode(node.id);
      if (readOnly || event.button !== 0) return;
      event.stopPropagation();
      dragNodeRef.current = {
        nodeId: node.id,
        startClientX: event.clientX,
        startClientY: event.clientY,
        originX: node.x,
        originY: node.y,
      };
    },
    [onSelectNode, readOnly],
  );

  const startCanvasPan = useCallback(
    (event: React.MouseEvent<HTMLDivElement>) => {
      if (event.button !== 0) return;
      onSelectNode(null);
      setConnecting(null);
      panDragRef.current = {
        startClientX: event.clientX,
        startClientY: event.clientY,
        originX: pan.x,
        originY: pan.y,
      };
    },
    [onSelectNode, pan.x, pan.y],
  );

  const startPortConnection = useCallback(
    (
      sourceId: string,
      sourcePort: WorkflowCanvasPortName,
      event: React.MouseEvent<HTMLButtonElement>,
    ) => {
      if (readOnly) return;
      event.stopPropagation();
      const pt = clientToCanvas(event.clientX, event.clientY);
      setConnecting({ sourceId, sourcePort, pointerX: pt.x, pointerY: pt.y });
    },
    [clientToCanvas, readOnly],
  );

  const completePortConnection = useCallback(
    (targetId: string) => {
      if (readOnly || !connecting) return;
      const result = connectEdgeWithSinglePortRule(
        edgesRef.current,
        connecting.sourceId,
        connecting.sourcePort,
        targetId,
      );
      setConnecting(null);
      if (!result.ok) {
        onCycleRejected();
        return;
      }
      onChangeEdges(result.edges);
    },
    [connecting, onChangeEdges, onCycleRejected, readOnly],
  );

  const cancelConnection = useCallback(() => {
    setConnecting(null);
  }, []);

  useEffect(() => {
    const handleMouseMove = (event: MouseEvent) => {
      if (dragNodeRef.current) {
        const drag = dragNodeRef.current;
        const dx = (event.clientX - drag.startClientX) / zoom;
        const dy = (event.clientY - drag.startClientY) / zoom;
        const nextNodes = nodesRef.current.map((n) =>
          n.id === drag.nodeId
            ? { ...n, x: Math.round(drag.originX + dx), y: Math.round(drag.originY + dy) }
            : n,
        );
        onChangeNodesRef.current(nextNodes);
        return;
      }
      if (panDragRef.current) {
        const p = panDragRef.current;
        setPan({
          x: p.originX + (event.clientX - p.startClientX),
          y: p.originY + (event.clientY - p.startClientY),
        });
        return;
      }
      if (connectingRef.current) {
        const pt = clientToCanvas(event.clientX, event.clientY);
        setConnecting((prev) =>
          prev ? { ...prev, pointerX: pt.x, pointerY: pt.y } : null,
        );
      }
    };

    const handleMouseUp = () => {
      dragNodeRef.current = null;
      panDragRef.current = null;
    };

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setConnecting(null);
      }
    };

    window.addEventListener("mousemove", handleMouseMove);
    window.addEventListener("mouseup", handleMouseUp);
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("mouseup", handleMouseUp);
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [clientToCanvas, zoom]);

  const zoomIn = useCallback(
    () => setZoom((z) => Math.min(MAX_ZOOM, Number((z + 0.1).toFixed(2)))),
    [],
  );
  const zoomOut = useCallback(
    () => setZoom((z) => Math.max(MIN_ZOOM, Number((z - 0.1).toFixed(2)))),
    [],
  );
  const resetView = useCallback(() => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  }, []);

  return {
    containerRef,
    zoom,
    pan,
    connecting,
    startNodeDrag,
    startCanvasPan,
    startPortConnection,
    completePortConnection,
    cancelConnection,
    zoomIn,
    zoomOut,
    resetView,
  };
}
