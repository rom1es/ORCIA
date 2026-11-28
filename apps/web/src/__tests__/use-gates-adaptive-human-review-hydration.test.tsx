import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useGatesAdaptiveHumanReview } from "../features/gates/useGatesAdaptiveHumanReview";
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

describe("useGatesAdaptiveHumanReview pre-hydration workspace guard", () => {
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

  it("issues zero API calls before auth and workspace hydration complete and never sends fallback UUID", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(jsonResponse({ evaluations: [] }));
    const onFeedback = vi.fn();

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
        initialProps: { activeWorkspaceId: undefined as string | undefined, isWorkspaceHydrating: true },
      },
    );

    expect(result.current.canOpenReview).toBe(false);
    expect(fetchSpy).not.toHaveBeenCalled();

    await act(async () => {
      await result.current.handleOpenHumanReview();
    });
    expect(fetchSpy).not.toHaveBeenCalled();

    // Auth done, but workspace hydration still in progress -> still zero requests.
    act(() => {
      useAuthSessionStore.setState({ isHydrating: false, accessToken: "tok-hydrated" });
    });
    rerender({ activeWorkspaceId: undefined, isWorkspaceHydrating: true });
    expect(result.current.canOpenReview).toBe(false);
    expect(fetchSpy).not.toHaveBeenCalled();

    // Workspace hydration done, but workspace ID empty/whitespace -> still zero requests.
    rerender({ activeWorkspaceId: "   ", isWorkspaceHydrating: false });
    expect(result.current.canOpenReview).toBe(false);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("fetches evaluations and staged Jira actions once real workspace ID hydrates, and ignores stale responses on switch", async () => {
    useAuthSessionStore.setState({
      isAuthenticated: true,
      isHydrating: false,
      accessToken: "tok-hydrated",
      email: "lead@orcia.local",
    });

    let resolveFirstEval!: (res: Response) => void;
    const firstEvalPromise = new Promise<Response>((resolve) => {
      resolveFirstEval = resolve;
    });

    const requestedUrls: string[] = [];
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      requestedUrls.push(url);
      if (url.includes(`workspace_id=${HYDRATED_WS_ID}`) && url.includes("/api/v1/gates/human/evaluations")) {
        return firstEvalPromise;
      }
      if (url.includes(`workspace_id=${HYDRATED_WS_ID}`) && url.includes("/api/v1/jira/actions/staged")) {
        return Promise.resolve(jsonResponse({ actions: [makeStagedJira(HYDRATED_WS_ID, "jira-1")] }));
      }
      if (url.includes(`workspace_id=${SECOND_WS_ID}`) && url.includes("/api/v1/gates/human/evaluations")) {
        return Promise.resolve(
          jsonResponse({ evaluations: [makeEvaluation(SECOND_WS_ID, "eval-ws-2")] }),
        );
      }
      if (url.includes(`workspace_id=${SECOND_WS_ID}`) && url.includes("/api/v1/jira/actions/staged")) {
        return Promise.resolve(jsonResponse({ actions: [makeStagedJira(SECOND_WS_ID, "jira-ws-2")] }));
      }
      return Promise.resolve(jsonResponse({}));
    });

    const onFeedback = vi.fn();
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
        initialProps: { activeWorkspaceId: undefined as string | undefined, isWorkspaceHydrating: true },
      },
    );

    expect(fetchSpy).not.toHaveBeenCalled();

    // Hydrate first workspace -> starts fetch for HYDRATED_WS_ID.
    rerender({ activeWorkspaceId: HYDRATED_WS_ID, isWorkspaceHydrating: false });
    expect(result.current.canOpenReview).toBe(true);
    await waitFor(() => {
      expect(requestedUrls.some((u) => u.includes(HYDRATED_WS_ID))).toBe(true);
    });

    // Switch to second workspace before first workspace resolves.
    rerender({ activeWorkspaceId: SECOND_WS_ID, isWorkspaceHydrating: false });
    await waitFor(() => {
      expect(result.current.evaluation?.id).toBe("eval-ws-2");
      expect(result.current.stagedJira?.staged_action_id).toBe("jira-ws-2");
    });

    // Late resolution for first workspace must not overwrite second workspace state.
    await act(async () => {
      resolveFirstEval(jsonResponse({ evaluations: [makeEvaluation(HYDRATED_WS_ID, "eval-ws-1")] }));
      await Promise.resolve();
    });

    expect(result.current.evaluation?.id).toBe("eval-ws-2");
    expect(result.current.stagedJira?.staged_action_id).toBe("jira-ws-2");
    expect(requestedUrls.some((u) => u.includes(FORBIDDEN_FALLBACK_UUID))).toBe(false);
    expect(
      requestedUrls.some(
        (u) => u.includes(`/api/v1/gates/human/evaluations?workspace_id=${SECOND_WS_ID}`),
      ),
    ).toBe(true);
    expect(
      requestedUrls.some(
        (u) => u.includes(`/api/v1/jira/actions/staged?workspace_id=${SECOND_WS_ID}`),
      ),
    ).toBe(true);
  });
});
