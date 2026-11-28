import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useGatesAdaptiveHumanReview } from "../features/gates/useGatesAdaptiveHumanReview";
import type { AlertFeedbackInput } from "../features/shared/alertFeedback";
import { useAuthSessionStore } from "../stores/authSessionStore";

const FORBIDDEN_FALLBACK_UUID = "0192c4e0-0000-7000-8000-000000000201";
const HYDRATED_WS_ID = "0195f000-0000-7000-8000-000000000999";
const SECOND_WS_ID = "0195f000-0000-7000-8000-000000000888";

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function makeEvaluation(workspaceId: string, evalId: string) {
  return {
    id: evalId,
    workspace_id: workspaceId,
    run_id: "0195f000-0000-7000-8000-000000000701",
    step_execution_id: "0195f000-0000-7000-8000-000000000801",
    step_key: "step-architecture-gate",
    gate_type: "HUMAN",
    status: "PASS",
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

function makeStagedJira(workspaceId: string, actionId: string) {
  return {
    staged_action_id: actionId,
    workspace_id: workspaceId,
    run_id: "0195f000-0000-7000-8000-000000000701",
    step_execution_id: "0195f000-0000-7000-8000-000000000801",
    project_alias: "jira:product",
    action_type: "transition_issue",
    issue_key: "PAYBUILD-101",
    target_transition: "Submit for Review",
    status: "EXECUTED",
  };
}

describe("useGatesAdaptiveHumanReview pre-hydration and auth/scope guards", () => {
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

  it("issues zero API calls while unauthenticated, auth-hydrating, or workspace-hydrating even with a workspace ID", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(jsonResponse({ evaluations: [] }));
    const onFeedback = vi.fn();

    // 1. Auth hydrating even with a populated workspace ID -> blocked.
    useAuthSessionStore.setState({
      isAuthenticated: true,
      isHydrating: true,
      accessToken: null,
      email: "lead@orcia.local",
    });

    const { result, rerender } = renderHook(
      ({
        activeWorkspaceId,
        isWorkspaceHydrating,
      }: {
        activeWorkspaceId?: string;
        isWorkspaceHydrating: boolean;
      }) =>
        useGatesAdaptiveHumanReview({
          activeWorkspaceId,
          isWorkspaceHydrating,
          isFr: false,
          onFeedback,
        }),
      {
        initialProps: { activeWorkspaceId: HYDRATED_WS_ID as string | undefined, isWorkspaceHydrating: false },
      },
    );

    expect(result.current.canOpenReview).toBe(false);
    expect(fetchSpy).not.toHaveBeenCalled();

    await act(async () => {
      await result.current.handleOpenHumanReview();
    });
    expect(fetchSpy).not.toHaveBeenCalled();

    // 2. Auth hydration done, but unauthenticated with populated workspace ID -> blocked.
    act(() => {
      useAuthSessionStore.setState({ isHydrating: false, isAuthenticated: false, accessToken: null });
    });
    rerender({ activeWorkspaceId: HYDRATED_WS_ID, isWorkspaceHydrating: false });
    expect(result.current.canOpenReview).toBe(false);
    expect(fetchSpy).not.toHaveBeenCalled();

    // 3. Authenticated, but workspace hydration still active -> blocked.
    rerender({ activeWorkspaceId: undefined, isWorkspaceHydrating: true });
    act(() => {
      useAuthSessionStore.setState({ isHydrating: false, isAuthenticated: true, accessToken: "tok-1" });
    });
    expect(result.current.canOpenReview).toBe(false);
    expect(fetchSpy).not.toHaveBeenCalled();

    // 4. Workspace hydration complete, but blank workspace ID -> blocked.
    rerender({ activeWorkspaceId: "   ", isWorkspaceHydrating: false });
    expect(result.current.canOpenReview).toBe(false);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("clears stale state immediately on workspace switch/unhydration and ignores token rotation or inline callback churn", async () => {
    useAuthSessionStore.setState({
      isAuthenticated: true,
      isHydrating: false,
      accessToken: "tok-1",
      email: "lead@orcia.local",
    });

    let resolveSecondEval!: (res: Response) => void;
    const secondEvalPromise = new Promise<Response>((resolve) => {
      resolveSecondEval = resolve;
    });

    const requestedUrls: string[] = [];
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      requestedUrls.push(url);
      if (url.includes(`workspace_id=${HYDRATED_WS_ID}`) && url.includes("/evaluations")) {
        return Promise.resolve(jsonResponse({ evaluations: [makeEvaluation(HYDRATED_WS_ID, "eval-ws-1")] }));
      }
      if (url.includes(`workspace_id=${HYDRATED_WS_ID}`) && url.includes("/staged")) {
        return Promise.resolve(jsonResponse({ actions: [makeStagedJira(HYDRATED_WS_ID, "jira-ws-1")] }));
      }
      if (url.includes(`workspace_id=${SECOND_WS_ID}`) && url.includes("/evaluations")) {
        return secondEvalPromise;
      }
      if (url.includes(`workspace_id=${SECOND_WS_ID}`) && url.includes("/staged")) {
        return Promise.resolve(jsonResponse({ actions: [] }));
      }
      return Promise.resolve(jsonResponse({}));
    });

    const onFeedback = vi.fn();
    const { result, rerender } = renderHook(
      ({
        activeWorkspaceId,
        cb,
      }: {
        activeWorkspaceId?: string;
        cb: (message: AlertFeedbackInput) => void;
      }) =>
        useGatesAdaptiveHumanReview({
          activeWorkspaceId,
          isWorkspaceHydrating: false,
          isFr: false,
          onFeedback: cb,
        }),
      {
        initialProps: {
          activeWorkspaceId: HYDRATED_WS_ID as string | undefined,
          cb: onFeedback as (message: AlertFeedbackInput) => void,
        },
      },
    );

    await waitFor(() => {
      expect(result.current.evaluation?.id).toBe("eval-ws-1");
      expect(result.current.stagedJira?.staged_action_id).toBe("jira-ws-1");
    });

    const fetchCountAfterWs1 = requestedUrls.length;
    const feedbackCallsAfterWs1 = onFeedback.mock.calls.length;

    // Inline callback churn + silent JWT rotation must NOT trigger re-fetch or clear banners.
    rerender({ activeWorkspaceId: HYDRATED_WS_ID, cb: (m) => onFeedback(m) });
    act(() => {
      useAuthSessionStore.setState({ accessToken: "tok-2-rotated" });
    });
    expect(requestedUrls.length).toBe(fetchCountAfterWs1);
    expect(onFeedback.mock.calls.length).toBe(feedbackCallsAfterWs1);

    // Switching ws-1 -> ws-2 must clear ws-1 state immediately while ws-2 is still pending.
    rerender({ activeWorkspaceId: SECOND_WS_ID, cb: onFeedback });
    expect(result.current.evaluation).toBeNull();
    expect(result.current.stagedJira).toBeNull();

    // If ws-2 fails, ws-1 data stays cleared and error banner appears.
    await act(async () => {
      resolveSecondEval(jsonResponse({ detail: "boom" }, 500));
      await Promise.resolve();
    });
    await waitFor(() => {
      expect(onFeedback).toHaveBeenCalledWith(expect.objectContaining({ tone: "crimson" }));
    });
    expect(result.current.evaluation).toBeNull();
    expect(result.current.stagedJira).toBeNull();

    // Unhydrating clears state without issuing fallback-UUID requests.
    rerender({ activeWorkspaceId: undefined, cb: onFeedback });
    expect(result.current.canOpenReview).toBe(false);
    expect(requestedUrls.some((u) => u.includes(FORBIDDEN_FALLBACK_UUID))).toBe(false);
  });
});
