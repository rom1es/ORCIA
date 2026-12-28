import { PROCESS_STUDIO_2D_FR_LABELS } from "../../../../i18n/locales/process_studio_2d_labels";
import type {
  WorkflowBrickKind,
  WorkflowCanvasGraphSpec,
  WorkflowCanvasPortName,
  WorkflowDefinitionV2Item,
} from "../../processStudioV2Types";

export type AutonomyLevel = "prudent" | "balanced" | "creative";

interface CanvasLoopData {
  maxAttempts: number;
  strategy: "fail_fast" | "aggregated_audit";
  rememberPreviousRejections: boolean;
  items: string[];
}

export interface WorkflowCanvasNode {
  id: string;
  kind: WorkflowBrickKind;
  title: string;
  summary: string;
  x: number;
  y: number;
  sourceSubStepId?: string | null;
  sourceControlId?: string | null;
  config: Record<string, unknown>;
  loopData?: CanvasLoopData;
}

export interface WorkflowCanvasEdge {
  id: string;
  sourceId: string;
  sourcePort: WorkflowCanvasPortName;
  targetId: string;
}

export interface WorkflowCanvasProjection {
  nodes: WorkflowCanvasNode[];
  edges: WorkflowCanvasEdge[];
  usedAutoLayout: boolean;
}

type CanvasPublishIssueCode = "cycle_detected" | "loop_limit_unwired" | "loop_max_attempts_invalid";
interface CanvasPublishIssue { code: CanvasPublishIssueCode; nodeId?: string; edgeId?: string; }
export interface CanvasPublishValidation { valid: boolean; issues: CanvasPublishIssue[]; }

export function getPortsForBrickKind(kind: WorkflowBrickKind): WorkflowCanvasPortName[] {
  if (kind === "fixed_rule" || kind === "ai_judge") return ["pass", "fail"];
  if (kind === "trial_zone") return ["loop_valid", "loop_limit"];
  return ["out", "error"];
}

function mapEffortToAutonomy(effort?: WorkflowDefinitionV2Item["effort"]): AutonomyLevel {
  return effort === "low" ? "prudent" : effort === "high" ? "creative" : "balanced";
}

function mapAutonomyToEffort(level: AutonomyLevel): NonNullable<WorkflowDefinitionV2Item["effort"]> {
  return level === "prudent" ? "low" : level === "creative" ? "high" : "medium";
}

export function wouldCreateCycle(edges: ReadonlyArray<WorkflowCanvasEdge>, sourceId: string, targetId: string): boolean {
  if (sourceId === targetId) return true;
  const adj = new Map<string, string[]>();
  for (const e of edges) adj.set(e.sourceId, [...(adj.get(e.sourceId) ?? []), e.targetId]);
  const visited = new Set<string>();
  const stack = [targetId];
  while (stack.length > 0) {
    const cur = stack.pop()!;
    if (cur === sourceId) return true;
    if (visited.has(cur)) continue;
    visited.add(cur);
    for (const nxt of adj.get(cur) ?? []) if (!visited.has(nxt)) stack.push(nxt);
  }
  return false;
}

export function connectEdgeWithSinglePortRule(
  edges: ReadonlyArray<WorkflowCanvasEdge>,
  sourceId: string,
  sourcePort: WorkflowCanvasPortName,
  targetId: string,
): { ok: true; edges: WorkflowCanvasEdge[] } | { ok: false; reason: "cycle_detected"; edges: WorkflowCanvasEdge[] } {
  const pruned = edges.filter((e) => !(e.sourceId === sourceId && e.sourcePort === sourcePort));
  if (wouldCreateCycle(pruned, sourceId, targetId)) return { ok: false, reason: "cycle_detected", edges: [...edges] };
  return { ok: true, edges: [...pruned, { id: `e-${sourceId}-${sourcePort}-${targetId}`, sourceId, sourcePort, targetId }] };
}

export function hasSuboptimalOrderInLoop(
  items: ReadonlyArray<string>,
  nodesById: ReadonlyMap<string, WorkflowCanvasNode>,
  controlKindsById?: ReadonlyMap<string, WorkflowBrickKind>,
): boolean {
  let seenJudge = false;
  for (const id of items) {
    const kind =
      controlKindsById?.get(id) ??
      nodesById.get(id)?.kind ??
      (id.startsWith("pg") || id.startsWith("nd") ? "ai_judge" : id.startsWith("dg") ? "fixed_rule" : undefined);
    if (kind === "ai_judge") seenJudge = true;
    else if (kind === "fixed_rule" && seenJudge) return true;
  }
  return false;
}

function detectGraphCycleEdge(edges: ReadonlyArray<WorkflowCanvasEdge>): string | null {
  const adj = new Map<string, WorkflowCanvasEdge[]>();
  for (const e of edges) adj.set(e.sourceId, [...(adj.get(e.sourceId) ?? []), e]);
  const color = new Map<string, 1 | 2>();
  const dfs = (id: string): string | null => {
    color.set(id, 1);
    for (const e of adj.get(id) ?? []) {
      const s = color.get(e.targetId);
      if (s === 1) return e.id;
      if (!s) { const hit = dfs(e.targetId); if (hit) return hit; }
    }
    color.set(id, 2);
    return null;
  };
  for (const id of adj.keys()) if (!color.has(id)) { const hit = dfs(id); if (hit) return hit; }
  return null;
}

export function validateCanvasForPublish(nodes: ReadonlyArray<WorkflowCanvasNode>, edges: ReadonlyArray<WorkflowCanvasEdge>): CanvasPublishValidation {
  const issues: CanvasPublishIssue[] = [];
  const cycleEdgeId = detectGraphCycleEdge(edges);
  if (cycleEdgeId) issues.push({ code: "cycle_detected", edgeId: cycleEdgeId });
  for (const n of nodes) {
    if (n.kind !== "trial_zone") continue;
    const maxAttempts = n.loopData?.maxAttempts ?? 0;
    if (!Number.isInteger(maxAttempts) || maxAttempts < 1 || maxAttempts > 10) {
      issues.push({ code: "loop_max_attempts_invalid", nodeId: n.id });
    }
    if (!edges.some((e) => e.sourceId === n.id && e.sourcePort === "loop_limit")) {
      issues.push({ code: "loop_limit_unwired", nodeId: n.id });
    }
  }
  return { valid: issues.length === 0, issues };
}

export function autoLayoutGraph(nodes: ReadonlyArray<WorkflowCanvasNode>, edges: ReadonlyArray<WorkflowCanvasEdge>): WorkflowCanvasNode[] {
  if (nodes.length === 0) return [];
  const nodeIds = new Set(nodes.map((n) => n.id));
  const inDeg = new Map<string, number>(nodes.map((n) => [n.id, 0]));
  const out = new Map<string, string[]>(nodes.map((n) => [n.id, []]));
  for (const e of edges) {
    if (!nodeIds.has(e.sourceId) || !nodeIds.has(e.targetId)) continue;
    out.get(e.sourceId)!.push(e.targetId);
    inDeg.set(e.targetId, (inDeg.get(e.targetId) ?? 0) + 1);
  }
  const layer = new Map<string, number>();
  const queue = nodes.filter((n) => (inDeg.get(n.id) ?? 0) === 0).map((n) => { layer.set(n.id, 0); return n.id; });
  for (let i = 0; i < queue.length; i += 1) {
    const id = queue[i]!;
    const cur = layer.get(id) ?? 0;
    for (const t of out.get(id) ?? []) {
      layer.set(t, Math.max(layer.get(t) ?? 0, cur + 1));
      const d = (inDeg.get(t) ?? 1) - 1;
      inDeg.set(t, d);
      if (d === 0) queue.push(t);
    }
  }
  const buckets = new Map<number, WorkflowCanvasNode[]>();
  for (const n of nodes) {
    const l = layer.get(n.id) ?? 0;
    buckets.set(l, [...(buckets.get(l) ?? []), n]);
  }
  const pos = new Map<string, { x: number; y: number }>();
  for (const [l, list] of buckets.entries()) list.forEach((n, idx) => pos.set(n.id, { x: 80 + l * 320, y: 120 + idx * 190 }));
  return nodes.map((n) => ({ ...n, ...(pos.get(n.id) ?? { x: n.x, y: n.y }) }));
}

export function projectWorkflowV2ToCanvas(wf: WorkflowDefinitionV2Item, trialZoneLabel: string = PROCESS_STUDIO_2D_FR_LABELS.bricks.trialZone): WorkflowCanvasProjection {
  if (wf.canvas_graph && wf.canvas_graph.nodes.length > 0) {
    const loopMap = new Map((wf.canvas_graph.loop_containers ?? []).map((l) => [l.node_id, l]));
    const nodes: WorkflowCanvasNode[] = wf.canvas_graph.nodes.map((s) => {
      const cfg = { ...(s.config ?? {}) };
      const loop = loopMap.get(s.id);
      const subName = s.source_sub_step_id ? wf.sub_steps.find((st) => st.id === s.source_sub_step_id)?.name : undefined;
      return {
        id: s.id, kind: s.kind, title: s.label ?? subName ?? s.id,
        summary: typeof cfg.summary === "string" ? cfg.summary : "",
        x: s.x, y: s.y, sourceSubStepId: s.source_sub_step_id ?? null, sourceControlId: s.source_control_id ?? null, config: cfg,
        ...(loop ? { loopData: { maxAttempts: loop.max_attempts, strategy: loop.strategy, rememberPreviousRejections: loop.remember_previous_rejections, items: [...loop.member_ids] } } : {}),
      };
    });
    const edges = (wf.canvas_graph.edges ?? []).map((e) => ({ id: e.id, sourceId: e.source_id, sourcePort: e.source_port, targetId: e.target_id }));
    return { nodes, edges, usedAutoLayout: false };
  }

  const nodes: WorkflowCanvasNode[] = [];
  const edges: WorkflowCanvasEdge[] = [];
  const hasControls = wf.controls.deterministic_gates.length > 0 || wf.controls.probabilistic_evaluations.length > 0;
  const maxRetries = Math.max(1, Math.min(10, wf.controls.deterministic_gates[0]?.max_self_heal_retries ?? 3));
  const extCfg: Record<string, unknown> = wf.execution_mode === "external_delegated"
    ? { executionMode: "external_delegated", externalToolLabel: wf.external_tool_label ?? "", externalCompletionEvent: wf.external_completion_event ?? "" }
    : {};

  if (wf.orchestration_type === "non_deterministic") {
    nodes.push({
      id: "n-goal-root", kind: "ai_action", title: wf.title, summary: wf.reflexive_objective ?? "", x: 0, y: 0,
      config: { aiObjective: wf.reflexive_objective ?? "", autonomyLevel: mapEffortToAutonomy(wf.effort), allowedDelegateAgents: [...(wf.allowed_delegate_agents ?? [])], agentRef: wf.agent_ref, skillsRefs: [...wf.skills_refs], knowledgeBaseRefs: [...wf.knowledge_base_refs], guardrails: [...wf.guardrails] },
    });
    let prev = "n-goal-root";
    if (hasControls) {
      nodes.push({
        id: "n-loop-1", kind: "trial_zone", title: trialZoneLabel, summary: "", x: 0, y: 0, config: {},
        loopData: { maxAttempts: maxRetries, strategy: "fail_fast", rememberPreviousRejections: true, items: [...wf.controls.deterministic_gates.map((g) => g.id), ...wf.controls.probabilistic_evaluations.map((p) => p.id)] },
      });
      edges.push({ id: "e-goal-loop", sourceId: prev, sourcePort: "out", targetId: "n-loop-1" });
      prev = "n-loop-1";
    }
    nodes.push({ id: "n-human-anchor", kind: "human_action", title: wf.contract.outputs[0] ?? wf.title, summary: "", x: 0, y: 0, config: { ...extCfg, humanQueue: "validation", slaLabel: "72h" } });
    edges.push({ id: "e-prev-anchor", sourceId: prev, sourcePort: prev === "n-loop-1" ? "loop_valid" : "out", targetId: "n-human-anchor" });
    if (prev === "n-loop-1") edges.push({ id: "e-loop-limit-anchor", sourceId: prev, sourcePort: "loop_limit", targetId: "n-human-anchor" });
    return { nodes: autoLayoutGraph(nodes, edges), edges, usedAutoLayout: true };
  }

  const checkpoints = wf.sub_steps.filter((s) => s.requires_human_checkpoint);
  const nonCheckpoints = wf.sub_steps.filter((s) => !s.requires_human_checkpoint);
  if (hasControls) {
    const firstChk = checkpoints[0];
    const items = [...(firstChk ? [firstChk.id] : []), ...wf.controls.deterministic_gates.map((g) => g.id), ...wf.controls.probabilistic_evaluations.map((p) => p.id)];
    nodes.push({ id: "n-loop-1", kind: "trial_zone", title: trialZoneLabel, summary: firstChk?.name ?? "", x: 0, y: 0, config: {}, loopData: { maxAttempts: maxRetries, strategy: "fail_fast", rememberPreviousRejections: true, items } });
    let tail = "";
    for (const st of nonCheckpoints) {
      const nid = `n-${st.id}`;
      nodes.push({
        id: nid, kind: st.step_executor_type === "program_executor" ? "fixed_action" : "ai_action", title: st.name, summary: st.role_description, x: 0, y: 0, sourceSubStepId: st.id,
        config: { aiObjective: st.instruction_prompt_or_ref, operationSummary: st.output_description, autonomyLevel: mapEffortToAutonomy(wf.effort), mcpToolsAllowed: [...st.mcp_tools_allowed], skillRefs: st.skill_refs ? [...st.skill_refs] : undefined, writePreviewRequired: st.write_preview_required, humanAuthoredRequired: st.human_authored_required },
      });
      edges.push({ id: tail ? `e-${tail}-${nid}` : `e-loop-valid-${nid}`, sourceId: tail || "n-loop-1", sourcePort: tail ? "out" : "loop_valid", targetId: nid });
      tail = nid;
    }
    const anchorId = firstChk ? `n-chk-${firstChk.id}` : "n-human-anchor";
    nodes.push({ id: anchorId, kind: "human_action", title: firstChk?.checkpoint_question ?? firstChk?.name ?? wf.title, summary: firstChk?.role_description ?? "", x: 0, y: 0, sourceSubStepId: firstChk?.id ?? null, config: { ...extCfg, checkpointQuestion: firstChk?.checkpoint_question ?? "", approverRbacRole: firstChk?.approver_rbac_role ?? "workspace:member", humanAuthoredRequired: Boolean(firstChk?.human_authored_required), writePreviewRequired: Boolean(firstChk?.write_preview_required) } });
    if (!tail) edges.push({ id: `e-loop-valid-${anchorId}`, sourceId: "n-loop-1", sourcePort: "loop_valid", targetId: anchorId });
    edges.push({ id: `e-loop-limit-${anchorId}`, sourceId: "n-loop-1", sourcePort: "loop_limit", targetId: anchorId });
    return { nodes: autoLayoutGraph(nodes, edges), edges, usedAutoLayout: true };
  }

  let prev: string | null = null;
  for (const st of wf.sub_steps) {
    const nid = `n-${st.id}`;
    const kind: WorkflowBrickKind = st.requires_human_checkpoint ? "human_action" : st.step_executor_type === "program_executor" ? "fixed_action" : "ai_action";
    nodes.push({ id: nid, kind, title: st.name, summary: st.role_description, x: 0, y: 0, sourceSubStepId: st.id, config: { aiObjective: st.instruction_prompt_or_ref, operationSummary: st.output_description, autonomyLevel: mapEffortToAutonomy(wf.effort), checkpointQuestion: st.checkpoint_question ?? "", mcpToolsAllowed: [...st.mcp_tools_allowed] } });
    if (prev) edges.push({ id: `e-${prev}-${nid}`, sourceId: prev, sourcePort: "out", targetId: nid });
    prev = nid;
  }
  if (wf.execution_mode === "external_delegated" && nodes.length > 0) {
    const last = nodes[nodes.length - 1]!;
    last.config = { ...last.config, ...extCfg };
  }
  return { nodes: autoLayoutGraph(nodes, edges), edges, usedAutoLayout: true };
}

export function applyCanvasProjectionToWorkflowV2(
  wf: WorkflowDefinitionV2Item,
  nodes: ReadonlyArray<WorkflowCanvasNode>,
  edges: ReadonlyArray<WorkflowCanvasEdge>,
): WorkflowDefinitionV2Item {
  const actionBySub = new Map<string, WorkflowCanvasNode>();
  const controlMap = new Map<string, WorkflowCanvasNode>();
  let nextObjective = wf.reflexive_objective ?? null;
  let nextEffort = wf.effort;
  for (const n of nodes) {
    if (n.sourceSubStepId && n.kind !== "human_action") actionBySub.set(n.sourceSubStepId, n);
    if (n.sourceControlId) controlMap.set(n.sourceControlId, n);
    if (wf.orchestration_type === "non_deterministic" && n.id === "n-goal-root") {
      if (typeof n.config.aiObjective === "string") nextObjective = n.config.aiObjective;
      if (n.config.autonomyLevel === "prudent" || n.config.autonomyLevel === "balanced" || n.config.autonomyLevel === "creative") {
        nextEffort = mapAutonomyToEffort(n.config.autonomyLevel);
      }
    }
  }
  const sub_steps = wf.sub_steps.map((st) => {
    const act = actionBySub.get(st.id);
    const hum = nodes.find((n) => n.sourceSubStepId === st.id && n.kind === "human_action");
    return {
      ...st,
      name: act?.title ?? st.name,
      role_description: act?.summary || st.role_description,
      step_executor_type: act ? (act.kind === "fixed_action" ? ("program_executor" as const) : ("agent_executor" as const)) : st.step_executor_type,
      instruction_prompt_or_ref: typeof act?.config.aiObjective === "string" ? act.config.aiObjective : st.instruction_prompt_or_ref,
      output_description: typeof act?.config.operationSummary === "string" ? act.config.operationSummary : st.output_description,
      checkpoint_question: typeof hum?.config.checkpointQuestion === "string" && hum.config.checkpointQuestion.length > 0 ? hum.config.checkpointQuestion : st.checkpoint_question,
    };
  });
  const deterministic_gates = wf.controls.deterministic_gates.map((dg) => {
    const n = controlMap.get(dg.id);
    return n ? { ...dg, name: n.title || dg.name, config: n.config.ui_rule ? { ...dg.config, ui_rule: n.config.ui_rule } : dg.config } : dg;
  });
  const probabilistic_evaluations = wf.controls.probabilistic_evaluations.map((pg) => {
    const n = controlMap.get(pg.id);
    return n ? { ...pg, name: n.title || pg.name, rubric_ref: typeof n.config.judgeInstruction === "string" && n.config.judgeInstruction.length > 0 ? n.config.judgeInstruction : pg.rubric_ref } : pg;
  });
  const canvas_graph: WorkflowCanvasGraphSpec = {
    schema_version: 1,
    nodes: nodes.map((n) => ({
      id: n.id, kind: n.kind, x: Math.round(n.x), y: Math.round(n.y),
      source_sub_step_id: n.sourceSubStepId ?? null, source_control_id: n.sourceControlId ?? null,
      label: n.title, config: { ...n.config, ...(n.summary ? { summary: n.summary } : {}) },
    })),
    edges: edges.map((e) => ({ id: e.id, source_id: e.sourceId, source_port: e.sourcePort, target_id: e.targetId })),
    loop_containers: nodes.filter((n) => n.kind === "trial_zone" && n.loopData).map((n) => ({
      id: `loop-${n.id}`, node_id: n.id, max_attempts: n.loopData!.maxAttempts,
      strategy: n.loopData!.strategy, remember_previous_rejections: n.loopData!.rememberPreviousRejections, member_ids: [...n.loopData!.items],
    })),
  };
  return { ...wf, reflexive_objective: nextObjective, effort: nextEffort, sub_steps, controls: { deterministic_gates, probabilistic_evaluations }, canvas_graph };
}
