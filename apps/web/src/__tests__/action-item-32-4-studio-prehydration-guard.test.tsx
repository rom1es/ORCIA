// @vitest-environment jsdom
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PlatformSetupProvider } from "../components/platformSetupStore";
import { WorkflowFiveBlocksCanvas } from "../features/processes/studio/WorkflowFiveBlocksCanvas";
import { resetPersistedWorkflowsV2 } from "../features/processes/processStudioV2Data";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { backendState, setVitestMockRefreshFails } from "./setup/mockBackendState";
import {
  getRecordedVitestApiCalls,
  resetVitestApiBackend,
  seedVitestPlatformSetupState,
} from "./vitest.setup";

const FORBIDDEN_FALLBACK_UUID = "0192c4e0-0000-7000-8000-000000000201";
const REAL_HYDRATED_UUID = "0195f000-0000-7000-8000-000000000777";

describe("ACTION_ITEM-32.4 — Process Studio Pre-Hydration Fallback UUID Guard", () => {
  beforeEach(() => {
    resetPersistedWorkflowsV2();
    resetVitestApiBackend();
    resetAuthSessionStore();
    seedVitestPlatformSetupState({});
  });

  afterEach(() => {
    vi.useRealTimers();
    cleanup();
    resetAuthSessionStore();
  });

  it("emits zero requests with fallback UUID 0192c4e0-...-0201 while hydrating, unauthenticated, or without workspaces", async () => {
    const preHydrationCases = [
      { isAuthenticated: false, isHydrating: true },
      { isAuthenticated: false, isHydrating: false },
      { isAuthenticated: true, isHydrating: false }, // authenticated but empty workspaces
    ] as const;

    for (const tc of preHydrationCases) {
      backendState.recordedCalls = [];
      backendState.workspaces = [];
      setVitestMockRefreshFails(!tc.isAuthenticated || tc.isHydrating);
      useAuthSessionStore.getState().setAuthSession({
        isAuthenticated: tc.isAuthenticated,
        isHydrating: tc.isHydrating,
        email: tc.isAuthenticated ? "lead@orcia.test" : null,
        displayName: tc.isAuthenticated ? "Lead User" : null,
        roles: tc.isAuthenticated ? ["TEAM_LEAD"] : [],
      });

      const queryClient = createOrciaQueryClient();
      const view = render(
        <I18nProvider initialLocale="fr">
          <QueryClientProvider client={queryClient}>
            <PlatformSetupProvider>
              <WorkflowFiveBlocksCanvas workflowId="wf-01-qualification-prd" />
            </PlatformSetupProvider>
          </QueryClientProvider>
        </I18nProvider>,
      );

      await waitFor(() => {
        expect(screen.getByTestId("workflow-five-blocks-studio-page")).toBeDefined();
      });
      vi.useFakeTimers();
      try {
        await act(async () => {
          await vi.advanceTimersByTimeAsync(50);
        });
      } finally {
        vi.useRealTimers();
      }

      const calls = getRecordedVitestApiCalls();
      expect(calls.filter((c) => c.path.includes(FORBIDDEN_FALLBACK_UUID))).toEqual([]);
      expect(
        calls.filter((c) => c.path.includes("/autonomy-contract") || c.path.includes("/triggers")),
      ).toEqual([]);
      if (!tc.isAuthenticated || tc.isHydrating) {
        expect(calls.filter((c) => c.path.includes("/api/v1/workflows/v2/"))).toEqual([]);
      }
      view.unmount();
    }
  });

  it("issues autonomy-contract and triggers requests with the real hydrated workspace UUID once hydrated", async () => {
    backendState.recordedCalls = [];
    backendState.workspaces = [
      {
        id: REAL_HYDRATED_UUID,
        slug: "hydrated-ws",
        name: "Hydrated Workspace",
        owner_org_unit_id: "0192c4e0-0000-7000-8000-000000000001",
        owner_org_unit_name: "ORCIA Root Organization",
        visibility_mode: "STANDARD",
        lifecycle_phase: "BUILD",
        effective_role: "TEAM_LEAD",
        access_mode: "ADMIN",
        access_origin: "DIRECT_TEAM",
        is_personal: false,
        finops_cost_usd: 0,
      },
    ];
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

    await waitFor(() => {
      const calls = getRecordedVitestApiCalls();
      expect(
        calls.some((c) => c.path.includes(`/workspaces/${REAL_HYDRATED_UUID}/workflows/`)),
      ).toBe(true);
    });
    const allCalls = getRecordedVitestApiCalls();
    expect(allCalls.filter((c) => c.path.includes(FORBIDDEN_FALLBACK_UUID))).toEqual([]);
  });
});
