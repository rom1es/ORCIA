import { act, cleanup, render, renderHook, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { GatesAdaptiveHumanReviewSection } from "../features/gates/GatesAdaptiveHumanReviewSection";
import { useGatesAdaptiveHumanReview } from "../features/gates/useGatesAdaptiveHumanReview";
import { I18nProvider } from "../i18n";
import { useAuthSessionStore } from "../stores/authSessionStore";

const WS_A = "0195f000-0000-7000-8000-000000000111";
const WS_B = "0195f000-0000-7000-8000-000000000222";

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function makeEval(workspaceId: string, id: string, status = "PENDING_HUMAN_REVIEW") {
  return {
    id,
    workspace_id: workspaceId,
    run_id: "0195f000-0000-7000-8000-000000000701",
    step_execution_id: "0195f000-0000-7000-8000-000000000801",
    step_key: "step-architecture-gate",
    gate_type: "HUMAN",
    status,
    policy: "mandatory_full",
    total_word_count: 1450,
    review_duration_ms: 19200,
    hypotheses_block_inspected: true,
    explicit_hypotheses_confirmation: true,
    ontology_conflicts: 0,
    stale_warnings: 0,
    briefing_4blocks_jsonb: {},
    chunks: [],
  };
}

function makeJira(workspaceId: string, id: string, status = "STAGED") {
  return {
    staged_action_id: id,
    workspace_id: workspaceId,
    run_id: "0195f000-0000-7000-8000-000000000701",
    step_execution_id: "0195f000-0000-7000-8000-000000000801",
    project_alias: "jira:product",
    action_type: "transition_issue",
    issue_key: "PAYBUILD-101",
    target_transition: "Submit for Review",
    status,
  };
}

describe("GatesAdaptiveHumanReviewSection button gating & mutation race/error guards", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    cleanup();
    useAuthSessionStore.setState({
      isAuthenticated: false,
      isHydrating: false,
      accessToken: null,
      email: null,
    });
  });

  it("disables and dims gates-open-human-review-btn until auth and workspace hydration complete", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(jsonResponse({ evaluations: [], actions: [] }));
    const onFeedback = vi.fn();

    useAuthSessionStore.setState({
      isAuthenticated: false,
      isHydrating: false,
      accessToken: null,
      email: null,
    });

    const { rerender } = render(
      <I18nProvider>
        <GatesAdaptiveHumanReviewSection
          activeWorkspaceId={WS_A}
          isWorkspaceHydrating={true}
          isFr={false}
          onFeedback={onFeedback}
        />
      </I18nProvider>,
    );

    const openBtn = screen.getByTestId("gates-open-human-review-btn") as HTMLButtonElement;
    expect(openBtn.disabled).toBe(true);
    expect(openBtn.style.opacity).toBe("0.6");

    act(() => {
      useAuthSessionStore.setState({
        isAuthenticated: true,
        isHydrating: false,
        accessToken: "tok-ready",
        email: "lead@orcia.local",
      });
    });

    rerender(
      <I18nProvider>
        <GatesAdaptiveHumanReviewSection
          activeWorkspaceId={WS_A}
          isWorkspaceHydrating={false}
          isFr={false}
          onFeedback={onFeedback}
        />
      </I18nProvider>,
    );

    await waitFor(() => {
      const enabledBtn = screen.getByTestId("gates-open-human-review-btn") as HTMLButtonElement;
      expect(enabledBtn.disabled).toBe(false);
      expect(enabledBtn.style.opacity).toBe("1");
    });
  });

  it("discards in-flight mutation responses after workspace switch and prevents duplicate concurrent submissions", async () => {
    useAuthSessionStore.setState({
      isAuthenticated: true,
      isHydrating: false,
      accessToken: "tok-ready",
      email: "lead@orcia.local",
    });

    let resolveWsAOpen!: (res: Response) => void;
    const wsAOpenPromise = new Promise<Response>((resolve) => {
      resolveWsAOpen = resolve;
    });
    let evaluatePostCount = 0;

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url.includes(`workspace_id=${WS_A}`)) {
        return Promise.resolve(jsonResponse({ evaluations: [], actions: [] }));
      }
      if (method === "GET" && url.includes(`workspace_id=${WS_B}`)) {
        return Promise.resolve(
          jsonResponse({
            evaluations: [makeEval(WS_B, "eval-b", "PASS")],
            actions: [makeJira(WS_B, "jira-b", "EXECUTED")],
          }),
        );
      }
      if (url.includes("/api/v1/gates/human/evaluate") && method === "POST") {
        evaluatePostCount += 1;
        return wsAOpenPromise;
      }
      if (url.includes("/api/v1/jira/actions/stage") && method === "POST") {
        return Promise.resolve(jsonResponse({ staged_action: makeJira(WS_A, "jira-a") }));
      }
      return Promise.resolve(jsonResponse({}));
    });

    const onFeedback = vi.fn();
    const { result, rerender } = renderHook(
      ({ wsId }: { wsId: string }) =>
        useGatesAdaptiveHumanReview({ activeWorkspaceId: wsId, isWorkspaceHydrating: false, isFr: false, onFeedback }),
      { initialProps: { wsId: WS_A } },
    );

    await waitFor(() => expect(result.current.canOpenReview).toBe(true));

    // Fire two concurrent handleOpenHumanReview calls; second must be ignored while busy.
    let firstPromise!: Promise<void>;
    act(() => {
      firstPromise = result.current.handleOpenHumanReview();
      void result.current.handleOpenHumanReview();
    });
    expect(evaluatePostCount).toBe(1);

    // Switch to WS_B while WS_A POST is still in-flight.
    rerender({ wsId: WS_B });
    await waitFor(() => {
      expect(result.current.evaluation?.id).toBe("eval-b");
    });

    // Resolving WS_A's stale POST must NOT overwrite WS_B's evaluation.
    await act(async () => {
      resolveWsAOpen(jsonResponse({ evaluation: makeEval(WS_A, "eval-a") }));
      await firstPromise;
    });
    expect(result.current.evaluation?.id).toBe("eval-b");
    expect(result.current.stagedJira?.staged_action_id).toBe("jira-b");
  });

  it("preserves PASS evaluation and STAGED Jira action with partial-failure banner if Jira commit fails", async () => {
    useAuthSessionStore.setState({
      isAuthenticated: true,
      isHydrating: false,
      accessToken: "tok-ready",
      email: "lead@orcia.local",
    });

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url.includes("/evaluations")) {
        return Promise.resolve(jsonResponse({ evaluations: [makeEval(WS_A, "eval-pass")] }));
      }
      if (method === "GET" && url.includes("/staged")) {
        return Promise.resolve(jsonResponse({ actions: [makeJira(WS_A, "jira-staged", "STAGED")] }));
      }
      if (url.includes("/finalize") && method === "POST") {
        return Promise.resolve(jsonResponse({ evaluation: makeEval(WS_A, "eval-pass", "PASS") }));
      }
      if (url.includes("/api/v1/jira/actions/commit") && method === "POST") {
        return Promise.resolve(jsonResponse({ detail: "Jira timeout" }, 502));
      }
      return Promise.resolve(jsonResponse({}));
    });

    const onFeedback = vi.fn();
    const { result } = renderHook(() =>
      useGatesAdaptiveHumanReview({ activeWorkspaceId: WS_A, isWorkspaceHydrating: false, isFr: false, onFeedback }),
    );

    await waitFor(() => expect(result.current.evaluation?.id).toBe("eval-pass"));

    await act(async () => {
      await result.current.handleFinalizeGate({
        explicitHypothesesConfirmation: true,
        fastApprovalWarning: false,
      });
    });

    expect(result.current.evaluation?.status).toBe("PASS");
    expect(result.current.stagedJira?.status).toBe("STAGED");
    expect(onFeedback).toHaveBeenCalledWith(
      expect.objectContaining({
        tone: "crimson",
        message: expect.stringContaining("Gate finalized (PASS), but Jira action commit failed:"),
      }),
    );
  });
});
