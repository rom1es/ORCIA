// @vitest-environment jsdom
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import {
  resetPersistedWorkflowsV2,
  type WorkflowDefinitionV2Item,
} from "../features/processes/processStudioV2Data";
import {
  mapApiWorkflowV2ToUiItem,
  mapUiItemToApiWorkflowV2,
} from "../features/processes/studio/studioLabelsAndMappers";
import { WorkflowCanvas } from "../features/processes/studio/canvas/WorkflowCanvas";
import { WorkflowHistoryView } from "../features/processes/studio/canvas/WorkflowHistoryView";
import { WorkflowInspector } from "../features/processes/studio/canvas/WorkflowInspector";
import {
  applyCanvasProjectionToWorkflowV2,
  autoLayoutGraph,
  connectEdgeWithSinglePortRule,
  hasSuboptimalOrderInLoop,
  projectWorkflowV2ToCanvas,
  validateCanvasForPublish,
  wouldCreateCycle,
  type WorkflowCanvasEdge,
  type WorkflowCanvasNode,
} from "../features/processes/studio/canvas/workflowGraphAdapter";
import {
  resetVitestApiBackend,
  seedVitestPlatformSetupState,
} from "./vitest.setup";

function makeAdrSampleWorkflow(): WorkflowDefinitionV2Item {
  return {
    id: "wf-adr-sample",
    slug: "wf-adr-sample",
    title: "Qualification PRD",
    pack_id: "pack-sdlc",
    vsm_step_num: "01",
    version: "1.2.0-draft",
    status: "draft",
    orchestration_type: "deterministic_dbos",
    execution_mode: "native_orcia",
    agent_ref: "pack://sdlc/agents/orchestrateur-produit.md",
    skills_refs: ["prd-qualify", "other-skill"],
    knowledge_base_refs: ["kb://product-specs"],
    triggers: [
      {
        trigger_type: "webhook",
        source_label: "GitHub PR",
        condition_expression: "opened",
      },
    ],
    contract: {
      inputs: ["ticket_key (Ticket)"],
      outputs: ["# Qualification"],
      exit_criteria: ["All sections complete"],
      expected_format: "markdown",
    },
    sub_steps: [
      {
        id: "s1",
        name: "Draft PRD",
        short_label: "Draft",
        step_executor_type: "agent_executor",
        trigger_condition_label: "always",
        role_description: "Drafts PRD",
        instruction_prompt_or_ref: "Write structured PRD",
        output_description: "PRD draft",
        mcp_tools_allowed: ["tracker (read)"],
        skill_refs: ["prd-qualify"],
        knowledge_base_refs: ["kb://step-1"],
        guardrails: ["step-guard-1"],
        write_preview_required: true,
        requires_human_checkpoint: true,
        human_authored_required: true,
        approver_rbac_role: "workspace:owner",
        checkpoint_question: "Approve PRD?",
        enabled: true,
      },
      {
        id: "s2",
        name: "Normalize fields",
        short_label: "Normalize",
        step_executor_type: "program_executor",
        trigger_condition_label: "after_s1",
        role_description: "Normalizes payload",
        instruction_prompt_or_ref: "Normalize JSON",
        output_description: "Normalized JSON",
        mcp_tools_allowed: [],
        skill_refs: [],
        write_preview_required: false,
        requires_human_checkpoint: false,
        human_authored_required: false,
        enabled: true,
      },
    ],
    controls: {
      deterministic_gates: [
        {
          id: "dg1",
          name: "Sections check",
          runner: "markdown_contract_runner",
          config: { required_headings: ["# Qualification"] },
          blocking: true,
          max_self_heal_retries: 2,
        },
      ],
      probabilistic_evaluations: [
        {
          id: "pg1",
          name: "Risk critique",
          agent_ref: "pack://sdlc/agents/critique.md",
          rubric_ref: "rubric://risk",
          blocking: true,
          trigger_condition: "after_deterministic_pass",
        },
      ],
    },
    guardrails: ["no-direct-si-write"],
  };
}

describe("S5.3 — Modular 2D WorkflowCanvas, Inspector & History Bridge", () => {
  beforeEach(() => {
    resetPersistedWorkflowsV2();
    resetVitestApiBackend();
    seedVitestPlatformSetupState({});
  });

  afterEach(() => {
    cleanup();
  });

  it("round-trips deterministic_dbos, non_deterministic, and external_delegated losslessly (ADR §1.5)", () => {
    const detWf = makeAdrSampleWorkflow();
    const detProj = projectWorkflowV2ToCanvas(detWf);
    expect(detProj.usedAutoLayout).toBe(true);
    expect(detProj.nodes.some((n) => n.kind === "trial_zone")).toBe(true);
    expect(detProj.nodes.some((n) => n.kind === "fixed_action" && n.sourceSubStepId === "s2")).toBe(true);
    expect(detProj.nodes.some((n) => n.kind === "human_action" && n.sourceSubStepId === "s1")).toBe(true);

    const movedNodes = detProj.nodes.map((n) =>
      n.id === "n-s2" ? { ...n, x: 180, y: 160 } : n,
    );
    const reversed = applyCanvasProjectionToWorkflowV2(detWf, movedNodes, detProj.edges);
    expect(reversed.sub_steps[0]?.mcp_tools_allowed).toEqual(["tracker (read)"]);
    expect(reversed.sub_steps[0]?.skill_refs).toEqual(["prd-qualify"]);
    expect(reversed.sub_steps[0]?.knowledge_base_refs).toEqual(["kb://step-1"]);
    expect(reversed.sub_steps[0]?.guardrails).toEqual(["step-guard-1"]);
    expect(reversed.sub_steps[0]?.human_authored_required).toBe(true);
    expect(reversed.sub_steps[1]?.step_executor_type).toBe("program_executor");
    expect(reversed.controls.deterministic_gates[0]?.id).toBe("dg1");
    expect(reversed.controls.probabilistic_evaluations[0]?.id).toBe("pg1");
    expect(reversed.guardrails).toEqual(["no-direct-si-write"]);
    expect(reversed.triggers).toEqual(detWf.triggers);
    expect(reversed.canvas_graph?.nodes.find((n) => n.id === "n-s2")).toMatchObject({ x: 180, y: 160 });

    const rehydrated = projectWorkflowV2ToCanvas(reversed);
    expect(rehydrated.usedAutoLayout).toBe(false);
    expect(rehydrated.nodes.find((n) => n.id === "n-s2")?.x).toBe(180);

    const goalWf: WorkflowDefinitionV2Item = {
      ...detWf,
      orchestration_type: "non_deterministic",
      reflexive_objective: "Ship robust spec",
      allowed_delegate_agents: ["agent-qa"],
      effort: "high",
      execution_mode: "external_delegated",
      external_tool_label: "GitHub PR",
      external_completion_event: "git:pr_opened",
    };
    const goalProj = projectWorkflowV2ToCanvas(goalWf);
    const root = goalProj.nodes.find((n) => n.id === "n-goal-root");
    expect(root?.config.autonomyLevel).toBe("creative");
    const anchor = goalProj.nodes.find((n) => n.kind === "human_action");
    expect(anchor?.config.externalToolLabel).toBe("GitHub PR");
    const goalRev = applyCanvasProjectionToWorkflowV2(goalWf, goalProj.nodes, goalProj.edges);
    expect(goalRev.reflexive_objective).toBe("Ship robust spec");
    expect(goalRev.allowed_delegate_agents).toEqual(["agent-qa"]);
    expect(goalRev.effort).toBe("high");
    expect(goalRev.external_tool_label).toBe("GitHub PR");
    expect(goalRev.external_completion_event).toBe("git:pr_opened");
  });

  it("hardens studioLabelsAndMappers so per-sub-step fields round-trip verbatim without seed overrides", () => {
    const wf = makeAdrSampleWorkflow();
    const apiWf = mapUiItemToApiWorkflowV2(wf, "fr");
    expect(apiWf.sub_steps?.[0]?.skill_refs).toEqual(["prd-qualify"]);
    expect(apiWf.sub_steps?.[1]?.skill_refs).toEqual([]);
    expect(apiWf.sub_steps?.[1]?.step_executor_type).toBe("program_executor");

    const back = mapApiWorkflowV2ToUiItem(apiWf, wf, "fr");
    expect(back.sub_steps[0]?.skill_refs).toEqual(["prd-qualify"]);
    expect(back.sub_steps[1]?.skill_refs).toEqual([]);
    expect(back.sub_steps[0]?.human_authored_required).toBe(true);
    expect(back.sub_steps[0]?.knowledge_base_refs).toEqual(["kb://step-1"]);
    expect(back.sub_steps[0]?.guardrails).toEqual(["step-guard-1"]);
    expect(back.sub_steps[1]?.step_executor_type).toBe("program_executor");
    expect(back.triggers).toEqual(wf.triggers);
    expect(back.contract.exit_criteria).toEqual(wf.contract.exit_criteria);
  });

  it("enforces anti-cycle, single-port replacement, loop_limit publish guard, maxAttempts bounds, and suboptimal order warning", () => {
    const nodes: WorkflowCanvasNode[] = [
      { id: "a", kind: "ai_action", title: "A", summary: "", x: 0, y: 0, config: {} },
      { id: "b", kind: "trial_zone", title: "Trial", summary: "", x: 300, y: 0, config: {}, loopData: { maxAttempts: 3, strategy: "fail_fast", rememberPreviousRejections: true, items: ["pg1", "dg1"] } },
      { id: "c", kind: "human_action", title: "C", summary: "", x: 600, y: 0, config: {} },
    ];
    const baseEdges: WorkflowCanvasEdge[] = [
      { id: "e1", sourceId: "a", sourcePort: "out", targetId: "b" },
      { id: "e2", sourceId: "b", sourcePort: "loop_valid", targetId: "c" },
    ];

    expect(wouldCreateCycle(baseEdges, "c", "a")).toBe(true);
    expect(wouldCreateCycle(baseEdges, "a", "a")).toBe(true);
    expect(connectEdgeWithSinglePortRule(baseEdges, "c", "out", "a").ok).toBe(false);

    const replaced = connectEdgeWithSinglePortRule(baseEdges, "a", "out", "c");
    expect(replaced.ok).toBe(true);
    if (replaced.ok) {
      expect(replaced.edges.filter((e) => e.sourceId === "a" && e.sourcePort === "out")).toHaveLength(1);
    }

    const unwired = validateCanvasForPublish(nodes, baseEdges);
    expect(unwired.valid).toBe(false);
    expect(unwired.issues.some((i) => i.code === "loop_limit_unwired")).toBe(true);

    const badAttemptsNodes = nodes.map((n) =>
      n.id === "b" && n.loopData ? { ...n, loopData: { ...n.loopData, maxAttempts: 12 } } : n,
    );
    const badAttempts = validateCanvasForPublish(badAttemptsNodes, [
      ...baseEdges,
      { id: "e3", sourceId: "b", sourcePort: "loop_limit", targetId: "c" },
    ]);
    expect(badAttempts.valid).toBe(false);
    expect(badAttempts.issues.some((i) => i.code === "loop_max_attempts_invalid")).toBe(true);

    const laidOut = autoLayoutGraph(nodes, baseEdges);
    expect(laidOut[0]!.x).toBeLessThan(laidOut[1]!.x);
    expect(laidOut[1]!.x).toBeLessThan(laidOut[2]!.x);

    expect(hasSuboptimalOrderInLoop(["pg1", "dg1"], new Map(nodes.map((n) => [n.id, n])))).toBe(true);
    expect(hasSuboptimalOrderInLoop(["dg1", "pg1"], new Map(nodes.map((n) => [n.id, n])))).toBe(false);
  });

  it("renders WorkflowCanvas (readOnly & editable), WorkflowInspector, and WorkflowHistoryView", () => {
    const wf = makeAdrSampleWorkflow();
    const proj = projectWorkflowV2ToCanvas(wf);
    const { rerender } = render(
      <WorkflowCanvas
        nodes={proj.nodes}
        edges={proj.edges}
        selectedNodeId="n-loop-1"
        isFr={true}
        readOnly={true}
        onSelectNode={() => {}}
        onChangeGraph={() => {}}
      />,
    );
    expect(screen.getByTestId("canvas-readonly-badge")).toBeDefined();
    expect(screen.queryByTestId("canvas-add-brick-ai_action")).toBeNull();

    rerender(
      <WorkflowInspector
        node={proj.nodes.find((n) => n.id === "n-loop-1") ?? null}
        nodes={proj.nodes}
        edges={proj.edges}
        isFr={true}
        onClose={() => {}}
        onChangeGraph={() => {}}
      />,
    );
    expect(screen.getByTestId("inspector-loop-max-attempts-input")).toBeDefined();

    rerender(
      <WorkflowHistoryView
        isFr={true}
        runs={[
          {
            id: "r1",
            workflowTitle: "Qualification PRD",
            scenarioLabel: "Nominal",
            startedAt: "10:00",
            finalStatus: "success",
            stepsExecuted: 2,
            entries: [
              { id: "e1", nodeTitle: "Draft PRD", outcome: "success", detail: "OK", timestamp: "10:01", replayData: { ok: true } },
            ],
          },
        ]}
      />,
    );
    expect(screen.getByTestId("workflow-history-view")).toBeDefined();
    fireEvent.click(screen.getByTestId("history-toggle-replay-data-btn"));
    expect(screen.getByTestId("history-replay-json-e1")).toBeDefined();
  });

  it("switches seamlessly to 2D Canvas and History tabs while keeping Autonomy Contract, Triggers, Copilot, and Run Drawer intact", async () => {
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      isHydrating: false,
      email: "lead@orcia.test",
      displayName: "Lead User",
      roles: ["TEAM_LEAD"],
    });
    const queryClient = createOrciaQueryClient();
    const history = createMemoryHistory({
      initialEntries: ["/processes/studio/wf-01-qualification-prd"],
    });
    const router = createOrciaRouter({ queryClient, history });
    await router.load();

    render(
      <I18nProvider initialLocale="fr">
        <QueryClientProvider client={queryClient}>
          <RouterProvider router={router} />
        </QueryClientProvider>
      </I18nProvider>,
    );

    expect(await screen.findByTestId("workflow-five-blocks-studio-page")).toBeDefined();
    expect(screen.getByTestId("workflow-studio-header").className).toContain(
      "orcia-ds-integrated-page-header",
    );
    expect(
      screen.getByTestId("studio-view-mode-canvas").getAttribute("aria-selected"),
    ).toBe("true");
    expect(screen.getByTestId("studio-2d-canvas-bridge")).toBeDefined();
    expect(screen.getByTestId("workflow-2d-canvas")).toBeDefined();
    expect(screen.queryByTestId("studio-copilot-sidebar")).toBeNull();

    fireEvent.click(screen.getByTestId("studio-toggle-copilot-btn"));
    expect(screen.getByTestId("studio-copilot-sidebar")).toBeDefined();
    fireEvent.click(screen.getByTestId("studio-toggle-copilot-btn"));
    expect(screen.queryByTestId("studio-copilot-sidebar")).toBeNull();

    fireEvent.click(screen.getByTestId("studio-view-mode-design"));
    expect(screen.getByTestId("studio-five-blocks-canvas")).toBeDefined();
    fireEvent.click(screen.getByTestId("studio-view-mode-canvas"));
    expect(screen.getByTestId("studio-2d-canvas-bridge")).toBeDefined();
    expect(screen.getByTestId("workflow-2d-canvas")).toBeDefined();

    fireEvent.click(screen.getByTestId("studio-view-mode-history"));
    expect(screen.getByTestId("workflow-history-empty")).toBeDefined();

    fireEvent.click(screen.getByTestId("studio-autonomy-contract-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("autonomy-contract-modal")).toBeDefined();
    });
    fireEvent.keyDown(document, { key: "Escape" });

    fireEvent.click(screen.getByTestId("studio-triggers-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("workflow-triggers-modal")).toBeDefined();
    });
    fireEvent.keyDown(document, { key: "Escape" });

    fireEvent.click(screen.getByTestId("studio-launch-interactive-run-btn"));
    expect(screen.getByTestId("interactive-run-hitl-drawer")).toBeDefined();
  });
});
