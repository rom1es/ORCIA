import { act, cleanup, fireEvent, render, renderHook, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { GatesFeaturePanel } from "../features/gates";
import { PlatformSetupProvider } from "../components/platformSetupStore";
import { useGatesAdaptiveHumanReview } from "../features/gates/useGatesAdaptiveHumanReview";
import { I18nProvider } from "../i18n";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_A = "0195f000-0000-7000-8000-000000000111";
const WS_B = "0195f000-0000-7000-8000-000000000222";
const RUN_A = "0195f000-0000-7000-8000-000000000a01";
const RUN_B = "0195f000-0000-7000-8000-000000000b02";
const STEP_A = "0195f000-0000-7000-8000-000000000801";
const STEP_B = "0195f000-0000-7000-8000-000000000802";

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function makeEval(
  workspaceId: string,
  id: string,
  options: {
    readonly runId?: string;
    readonly stepExecutionId?: string;
    readonly stepKey?: string;
    readonly status?: "PENDING_HUMAN_REVIEW" | "PASS" | "FAIL";
    readonly hypothesesBlockInspected?: boolean;
    readonly summary?: string;
    readonly chunks?: Array<Record<string, unknown>>;
  } = {},
) {
  return {
    id,
    workspace_id: workspaceId,
    run_id: options.runId ?? RUN_A,
    step_execution_id: options.stepExecutionId ?? STEP_A,
    step_key: options.stepKey ?? "frame-architecture-intent",
    gate_type: "HUMAN",
    status: options.status ?? "PENDING_HUMAN_REVIEW",
    policy: "mandatory_full",
    total_word_count: 1450,
    review_duration_ms: 19200,
    hypotheses_block_inspected: options.hypothesesBlockInspected ?? true,
    explicit_hypotheses_confirmation: true,
    ontology_conflicts: 0,
    stale_warnings: 0,
    briefing_4blocks_jsonb: {
      block_1_executive_summary: { summary: options.summary ?? "Synthèse réelle du workflow." },
      block_3_decisions_taken: { decisions: ["Décision D1"] },
      block_4_retained_hypotheses: { hypotheses: ["Hypothèse H1"] },
    },
    chunks: options.chunks ?? [],
  };
}

function makeJira(
  workspaceId: string,
  id: string,
  options: {
    readonly runId?: string;
    readonly stepExecutionId?: string;
    readonly issueKey?: string;
    readonly status?: "STAGED" | "EXECUTED";
  } = {},
) {
  return {
    staged_action_id: id,
    workspace_id: workspaceId,
    run_id: options.runId ?? RUN_A,
    step_execution_id: options.stepExecutionId ?? STEP_A,
    project_alias: "jira:product",
    action_type: "transition_issue",
    issue_key: options.issueKey ?? "ORCIA-42",
    target_transition: "Submit for Review",
    status: options.status ?? "STAGED",
  };
}

describe("Gates pending queue hydration, run_id Jira pairing & mutation race/error guards", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    cleanup();
    resetVitestApiBackend();
    useAuthSessionStore.setState({
      isAuthenticated: false,
      isHydrating: false,
      accessToken: null,
      email: null,
    });
  });

  it("gates gates-empty-state-panel on !hasPendingReviews, hides demo button, and pairs Jira strictly by run_id", async () => {
    resetVitestApiBackend();
    seedVitestPlatformSetupState({
      workspaces: [
        {
          workspaceId: WS_A,
          name: "Espace Queue",
          visibilityMode: "STANDARD",
          ownerOrgUnitName: "Equipe A",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    });
    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const path = new URL(url, "http://localhost").pathname;
      const method = (init?.method ?? "GET").toUpperCase();
      if (path === "/api/v1/gates/human/evaluations" && method === "GET") {
        return jsonResponse({
          evaluations: [
            makeEval(WS_A, "eval-pass-b", { runId: RUN_B, stepExecutionId: STEP_B, status: "PASS" }),
            makeEval(WS_A, "eval-pending-a", {
              runId: RUN_A,
              stepExecutionId: STEP_A,
              status: "PENDING_HUMAN_REVIEW",
            }),
          ],
          trace_id: "0195f000000070008000000000000111",
        });
      }
      if (path === "/api/v1/jira/actions/staged" && method === "GET") {
        return jsonResponse({
          actions: [
            makeJira(WS_A, "jira-run-b", { runId: RUN_B, stepExecutionId: STEP_B, issueKey: "ORCIA-99", status: "EXECUTED" }),
            makeJira(WS_A, "jira-run-a", { runId: RUN_A, stepExecutionId: STEP_A, issueKey: "ORCIA-42", status: "STAGED" }),
          ],
          trace_id: "0195f000000070008000000000000111",
        });
      }
      return originalFetch(input, init);
    });

    useAuthSessionStore.setState({
      isAuthenticated: false,
      isHydrating: false,
      accessToken: null,
      email: null,
    });

    const { rerender } = render(
      <I18nProvider initialLocale="en">
        <PlatformSetupProvider>
          <GatesFeaturePanel workspaceId={WS_A} />
        </PlatformSetupProvider>
      </I18nProvider>,
    );

    expect(screen.queryByTestId("gates-open-human-review-btn")).toBeNull();
    expect(screen.getByTestId("gates-empty-state-panel")).toBeDefined();

    act(() => {
      useAuthSessionStore.setState({
        isAuthenticated: true,
        isHydrating: false,
        accessToken: "tok-ready",
        email: "lead@orcia.local",
      });
    });

    rerender(
      <I18nProvider initialLocale="en">
        <PlatformSetupProvider>
          <GatesFeaturePanel workspaceId={WS_A} />
        </PlatformSetupProvider>
      </I18nProvider>,
    );

    await waitFor(() => {
      expect(screen.queryByTestId("gates-empty-state-panel")).toBeNull();
      expect(screen.queryByTestId("gates-open-human-review-btn")).toBeNull();
      const queueTable = screen.getByTestId("gates-pending-review-queue");
      expect(queueTable.tagName).not.toBe("SELECT");
      expect(screen.getByTestId("review-row-eval-pending-a").getAttribute("data-selected")).toBe("true");
      expect(screen.getByTestId("review-row-eval-pending-a").getAttribute("data-run-id")).toBe(RUN_A);
      expect(screen.getByTestId("gates-human-evaluation-status-badge").getAttribute("data-status")).toBe(
        "PENDING_HUMAN_REVIEW",
      );
      const jiraBadge = screen.getByTestId("gates-staged-jira-status-badge");
      expect(jiraBadge.textContent).toContain("ORCIA-42");
      expect(jiraBadge.textContent).not.toContain("ORCIA-99");
    });
  });

  it("discards in-flight handleInspectHypotheses and handleFinalizeGate responses after workspace switch and prevents duplicate concurrent submissions", async () => {
    useAuthSessionStore.setState({
      isAuthenticated: true,
      isHydrating: false,
      accessToken: "tok-ready",
      email: "lead@orcia.local",
    });

    let resolveWsAInspect!: (res: Response) => void;
    const wsAInspectPromise = new Promise<Response>((resolve) => {
      resolveWsAInspect = resolve;
    });
    let resolveWsAFinalize!: (res: Response) => void;
    const wsAFinalizePromise = new Promise<Response>((resolve) => {
      resolveWsAFinalize = resolve;
    });
    let inspectPostCount = 0;
    let finalizePostCount = 0;

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url.includes(`workspace_id=${WS_A}`) && url.includes("/evaluations")) {
        return Promise.resolve(
          jsonResponse({
            evaluations: [
              makeEval(WS_A, "eval-a", {
                runId: RUN_A,
                status: "PENDING_HUMAN_REVIEW",
                hypothesesBlockInspected: false,
              }),
            ],
          }),
        );
      }
      if (method === "GET" && url.includes(`workspace_id=${WS_A}`) && url.includes("/staged")) {
        return Promise.resolve(jsonResponse({ actions: [makeJira(WS_A, "jira-a", { runId: RUN_A })] }));
      }
      if (method === "GET" && url.includes(`workspace_id=${WS_B}`) && url.includes("/evaluations")) {
        return Promise.resolve(
          jsonResponse({
            evaluations: [makeEval(WS_B, "eval-b", { runId: RUN_B, status: "PASS" })],
          }),
        );
      }
      if (method === "GET" && url.includes(`workspace_id=${WS_B}`) && url.includes("/staged")) {
        return Promise.resolve(
          jsonResponse({ actions: [makeJira(WS_B, "jira-b", { runId: RUN_B, status: "EXECUTED" })] }),
        );
      }
      if (url.includes("/inspect-hypotheses") && method === "POST") {
        inspectPostCount += 1;
        return wsAInspectPromise;
      }
      if (url.includes("/finalize") && method === "POST") {
        finalizePostCount += 1;
        return wsAFinalizePromise;
      }
      return Promise.resolve(jsonResponse({}));
    });

    const onFeedback = vi.fn();
    const { result, rerender } = renderHook(
      ({ wsId }: { wsId: string }) =>
        useGatesAdaptiveHumanReview({ activeWorkspaceId: wsId, isWorkspaceHydrating: false, isFr: false, onFeedback }),
      { initialProps: { wsId: WS_A } },
    );

    await waitFor(() => expect(result.current.evaluation?.id).toBe("eval-a"));

    // 1. Concurrent handleInspectHypotheses calls: second must be ignored while busy.
    let inspectPromise!: Promise<void>;
    act(() => {
      inspectPromise = result.current.handleInspectHypotheses();
      void result.current.handleInspectHypotheses();
    });
    expect(inspectPostCount).toBe(1);

    // Switch to WS_B while WS_A inspect POST is still in-flight.
    rerender({ wsId: WS_B });
    await waitFor(() => {
      expect(result.current.evaluation?.id).toBe("eval-b");
    });

    await act(async () => {
      resolveWsAInspect(
        jsonResponse({
          evaluation: makeEval(WS_A, "eval-a", {
            runId: RUN_A,
            status: "PENDING_HUMAN_REVIEW",
            hypothesesBlockInspected: true,
          }),
        }),
      );
      await inspectPromise;
    });
    expect(result.current.evaluation?.id).toBe("eval-b");
    expect(result.current.stagedJira?.staged_action_id).toBe("jira-b");

    // 2. Switch back to WS_A and guard handleFinalizeGate against concurrent calls and workspace switch.
    rerender({ wsId: WS_A });
    await waitFor(() => expect(result.current.evaluation?.id).toBe("eval-a"));

    let finalizePromise!: Promise<void>;
    act(() => {
      finalizePromise = result.current.handleFinalizeGate({
        explicitHypothesesConfirmation: true,
        fastApprovalWarning: false,
      });
      void result.current.handleFinalizeGate({
        explicitHypothesesConfirmation: true,
        fastApprovalWarning: false,
      });
    });
    expect(finalizePostCount).toBe(1);

    rerender({ wsId: WS_B });
    await waitFor(() => expect(result.current.evaluation?.id).toBe("eval-b"));

    await act(async () => {
      resolveWsAFinalize(jsonResponse({ evaluation: makeEval(WS_A, "eval-a", { runId: RUN_A, status: "PASS" }) }));
      await finalizePromise;
    });
    expect(result.current.evaluation?.id).toBe("eval-b");
    expect(result.current.stagedJira?.staged_action_id).toBe("jira-b");
  });

  it("preserves PASS evaluation and STAGED Jira action with partial-failure banner if Jira commit fails, and reveals gates-empty-state-panel when queue empties", async () => {
    resetVitestApiBackend();
    seedVitestPlatformSetupState({
      workspaces: [
        {
          workspaceId: WS_A,
          name: "Espace Finalize",
          visibilityMode: "STANDARD",
          ownerOrgUnitName: "Equipe A",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    });
    useAuthSessionStore.setState({
      isAuthenticated: true,
      isHydrating: false,
      accessToken: "tok-ready",
      email: "lead@orcia.local",
    });

    const approvedChunks = [
      {
        id: "0195f000-0000-7000-8000-00000000c001",
        gate_evaluation_id: "eval-pass",
        workspace_id: WS_A,
        run_id: RUN_A,
        step_execution_id: STEP_A,
        chunk_key: "sec-architecture",
        section_title: "Architecture",
        section_index: 0,
        content_markdown: "Contenu approuvé",
        word_count: 1450,
        human_authored_required: false,
        status: "APPROVED",
        reviewer_user_id: "user-lead",
        human_anchor_signature_id: null,
        human_anchor_sha256: null,
        challenge_reason: null,
        reviewed_at: null,
      },
    ];
    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url.includes("/evaluations")) {
        return Promise.resolve(
          jsonResponse({ evaluations: [makeEval(WS_A, "eval-pass", { runId: RUN_A, chunks: approvedChunks })] }),
        );
      }
      if (method === "GET" && url.includes("/staged")) {
        return Promise.resolve(jsonResponse({ actions: [makeJira(WS_A, "jira-staged", { runId: RUN_A, status: "STAGED" })] }));
      }
      if (url.includes("/finalize") && method === "POST") {
        return Promise.resolve(
          jsonResponse({ evaluation: makeEval(WS_A, "eval-pass", { runId: RUN_A, status: "PASS", chunks: approvedChunks }) }),
        );
      }
      if (url.includes("/api/v1/jira/actions/commit") && method === "POST") {
        return Promise.resolve(jsonResponse({ detail: "Jira timeout" }, 502));
      }
      return originalFetch(input, init);
    });

    const onFeedback = vi.fn();
    const { result } = renderHook(() =>
      useGatesAdaptiveHumanReview({ activeWorkspaceId: WS_A, isWorkspaceHydrating: false, isFr: false, onFeedback }),
    );

    await waitFor(() => expect(result.current.evaluation?.id).toBe("eval-pass"));
    expect(result.current.hasPendingReviews).toBe(true);

    await act(async () => {
      await result.current.handleFinalizeGate({
        explicitHypothesesConfirmation: true,
        fastApprovalWarning: false,
      });
    });

    expect(result.current.evaluation?.status).toBe("PASS");
    expect(result.current.hasPendingReviews).toBe(false);
    expect(result.current.stagedJira?.status).toBe("STAGED");
    expect(onFeedback).toHaveBeenCalledWith(
      expect.objectContaining({
        tone: "crimson",
        message: expect.stringContaining("Gate finalized (PASS), but Jira action commit failed:"),
      }),
    );

    // Panel test: finalizing the last pending review reveals gates-empty-state-panel while keeping PASS inspectable above it
    cleanup();
    render(
      <I18nProvider initialLocale="en">
        <PlatformSetupProvider>
          <GatesFeaturePanel workspaceId={WS_A} />
        </PlatformSetupProvider>
      </I18nProvider>,
    );
    await waitFor(() => expect(screen.queryByTestId("gates-empty-state-panel")).toBeNull());
    const finalizeBtn = screen.getByTestId("finalize-human-gate-btn") as HTMLButtonElement;
    expect(finalizeBtn.disabled).toBe(false);
    fireEvent.click(finalizeBtn);
    await waitFor(() => {
      expect(screen.getByTestId("gates-empty-state-panel")).toBeDefined();
      expect(screen.getByTestId("gates-human-evaluation-status-badge").getAttribute("data-status")).toBe("PASS");
      expect((screen.getByTestId("finalize-human-gate-btn") as HTMLButtonElement).disabled).toBe(true);
    });
  });

  it("switches displayed evaluation, briefing, and run_id-paired Jira badge via master table row selection and keeps finalized PASS pinned while another pending run exists", async () => {
    resetVitestApiBackend();
    seedVitestPlatformSetupState({
      workspaces: [
        {
          workspaceId: WS_A,
          name: "Espace Multi-Queue",
          visibilityMode: "STANDARD",
          ownerOrgUnitName: "Equipe A",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    });
    useAuthSessionStore.setState({
      isAuthenticated: true,
      isHydrating: false,
      accessToken: "tok-ready",
      email: "lead@orcia.local",
    });

    const approvedChunkA = [
      {
        id: "0195f000-0000-7000-8000-00000000c101",
        gate_evaluation_id: "eval-pending-a",
        workspace_id: WS_A,
        run_id: RUN_A,
        step_execution_id: STEP_A,
        chunk_key: "sec-architecture",
        section_title: "Architecture A",
        section_index: 0,
        content_markdown: "Contenu A",
        word_count: 1200,
        human_authored_required: false,
        status: "APPROVED",
        reviewer_user_id: "user-lead",
        human_anchor_signature_id: null,
        human_anchor_sha256: null,
        challenge_reason: null,
        reviewed_at: null,
      },
    ];
    const pendingChunkB = [
      {
        id: "0195f000-0000-7000-8000-00000000c102",
        gate_evaluation_id: "eval-pending-b",
        workspace_id: WS_A,
        run_id: RUN_B,
        step_execution_id: STEP_B,
        chunk_key: "sec-security",
        section_title: "Security B",
        section_index: 0,
        content_markdown: "Contenu B",
        word_count: 1100,
        human_authored_required: false,
        status: "PENDING",
        reviewer_user_id: null,
        human_anchor_signature_id: null,
        human_anchor_sha256: null,
        challenge_reason: null,
        reviewed_at: null,
      },
    ];

    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url.includes("/evaluations")) {
        return Promise.resolve(
          jsonResponse({
            evaluations: [
              makeEval(WS_A, "eval-pending-a", {
                runId: RUN_A,
                stepExecutionId: STEP_A,
                status: "PENDING_HUMAN_REVIEW",
                summary: "Briefing Run A",
                chunks: approvedChunkA,
              }),
              makeEval(WS_A, "eval-pending-b", {
                runId: RUN_B,
                stepExecutionId: STEP_B,
                status: "PENDING_HUMAN_REVIEW",
                summary: "Briefing Run B",
                chunks: pendingChunkB,
              }),
            ],
          }),
        );
      }
      if (method === "GET" && url.includes("/staged")) {
        return Promise.resolve(
          jsonResponse({
            actions: [
              makeJira(WS_A, "jira-run-a", { runId: RUN_A, stepExecutionId: STEP_A, issueKey: "ORCIA-42", status: "STAGED" }),
              makeJira(WS_A, "jira-run-b", { runId: RUN_B, stepExecutionId: STEP_B, issueKey: "ORCIA-99", status: "STAGED" }),
            ],
          }),
        );
      }
      if (url.includes("/eval-pending-a/finalize") && method === "POST") {
        return Promise.resolve(
          jsonResponse({
            evaluation: makeEval(WS_A, "eval-pending-a", {
              runId: RUN_A,
              stepExecutionId: STEP_A,
              status: "PASS",
              summary: "Briefing Run A",
              chunks: approvedChunkA,
            }),
          }),
        );
      }
      if (url.includes("/api/v1/jira/actions/commit") && method === "POST") {
        return Promise.resolve(jsonResponse({ detail: "Jira timeout" }, 502));
      }
      return originalFetch(input, init);
    });

    render(
      <I18nProvider initialLocale="en">
        <PlatformSetupProvider>
          <GatesFeaturePanel workspaceId={WS_A} />
        </PlatformSetupProvider>
      </I18nProvider>,
    );

    const queueTable = await screen.findByTestId("gates-pending-review-queue");
    expect(queueTable.tagName).not.toBe("SELECT");
    const rowA = screen.getByTestId("review-row-eval-pending-a");
    const rowB = screen.getByTestId("review-row-eval-pending-b");
    expect(rowA.getAttribute("data-selected")).toBe("true");
    expect(rowA.getAttribute("data-run-id")).toBe(RUN_A);
    expect(screen.getByTestId("gates-human-evaluation-status-badge").getAttribute("data-status")).toBe("PENDING_HUMAN_REVIEW");
    expect(screen.getByTestId("review-briefing-grid").textContent).toContain("Briefing Run A");
    expect(screen.getByTestId("gates-staged-jira-status-badge").textContent).toContain("ORCIA-42");
    expect(screen.getByTestId("gates-staged-jira-status-badge").textContent).not.toContain("ORCIA-99");

    // Select RUN_B via master table row click and verify evaluation briefing + Jira badge switch to ORCIA-99
    fireEvent.click(rowB);
    await waitFor(() => {
      expect(screen.getByTestId("review-row-eval-pending-b").getAttribute("data-selected")).toBe("true");
      expect(screen.getByTestId("gates-human-evaluation-status-badge").getAttribute("data-status")).toBe("PENDING_HUMAN_REVIEW");
      expect(screen.getByTestId("review-briefing-grid").textContent).toContain("Briefing Run B");
      const jiraBadge = screen.getByTestId("gates-staged-jira-status-badge");
      expect(jiraBadge.textContent).toContain("ORCIA-99");
      expect(jiraBadge.textContent).not.toContain("ORCIA-42");
    });

    // Switch back to RUN_A and finalize while Jira commit fails -> PASS + STAGED ORCIA-42 stays pinned and read-only even though RUN_B is still pending
    fireEvent.click(screen.getByTestId("review-row-eval-pending-a"));
    await waitFor(() => {
      expect(screen.getByTestId("review-briefing-grid").textContent).toContain("Briefing Run A");
    });

    fireEvent.click(screen.getByTestId("finalize-human-gate-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("gates-human-evaluation-status-badge").getAttribute("data-status")).toBe("PASS");
      expect(screen.getByTestId("gates-staged-jira-status-badge").getAttribute("data-status")).toBe("STAGED");
      expect(screen.getByTestId("gates-staged-jira-status-badge").textContent).toContain("ORCIA-42");
      expect(screen.getByTestId("gates-action-feedback-banner").textContent).toContain(
        "Gate finalized (PASS), but Jira action commit failed:",
      );
      expect((screen.getByTestId("finalize-human-gate-btn") as HTMLButtonElement).disabled).toBe(true);
      expect((screen.getByTestId("chunk-approve-btn-sec-architecture") as HTMLButtonElement).disabled).toBe(true);
      expect(screen.queryByTestId("gates-empty-state-panel")).toBeNull();
    });
  });
});
