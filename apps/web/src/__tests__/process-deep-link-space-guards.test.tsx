// @vitest-environment jsdom
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { resetBackgroundAssistantStreamForTests } from "../features/inbox/assistantBackgroundStreamStore";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { epic31MockStore } from "./setup/vitestEpic31MockState";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ALLOWED = "0195f332-0000-7000-8000-000000000301";
const WS_SECOND = "0195f332-0000-7000-8000-000000000304";
const WS_FORBIDDEN = "0195f332-0000-7000-8000-000000000302";
const WS_NOT_FOUND = "0195f332-0000-7000-8000-000000000303";

function seedWorkspaces(hydrating = false, withPersonalSecond = false) {
  const email = "deeplink@orcia.test";
  const orgId = "0195f332-0000-7000-8000-000000000030";
  const baseWs = { ownerOrgUnitId: orgId, ownerOrgUnitName: "Platform", visibilityMode: "STANDARD" as const, lifecyclePhase: "BUILD" as const, accessMode: "CONTRIBUTOR_ACTION_REQUIRED" as const, finopsCostUsd: 0 };
  seedVitestPlatformSetupState(
    {
      org_units: [{ id: orgId, name: "Platform", slug: "platform", kind: "TEAM", level: "TEAM", parentId: null, billingEnabled: true }],
      workspaces: [
        { workspaceId: WS_ALLOWED, slug: "ws-allowed", name: "Allowed Space", ...baseWs },
        { workspaceId: WS_SECOND, slug: "ws-second", name: "Second Space", ...(withPersonalSecond ? { isPersonal: true } : {}), ...baseWs },
      ],
    },
    { email, displayName: "Deep Link User", roles: ["TEAM_LEAD"] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true, isHydrating: hydrating, accessToken: "mock-token-deeplink", // pragma: allowlist secret
    email, displayName: "Deep Link User", roles: ["TEAM_LEAD"], activeHat: "TEAM_LEAD", readOnlyObserver: false,
  });
  epic31MockStore.wsStateMap[WS_ALLOWED] = { sdlc: { is_active: true, priority_order: 1, slot_bindings: [] }, "orcia-docs": { is_active: false, priority_order: null, slot_bindings: [] } };
  epic31MockStore.wsStateMap[WS_SECOND] = { sdlc: { is_active: true, priority_order: 1, slot_bindings: [] }, "orcia-docs": { is_active: false, priority_order: null, slot_bindings: [] } };
}

async function mountPath(path: string, locale: "fr" | "en" = "fr") {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [path] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const view = render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { router, view };
}

function problemJson(status: number, errorCode: string, detail: string) {
  return new Response(
    JSON.stringify({
      type: "https://orcia.io/problems/test",
      title: errorCode,
      status,
      detail,
      error_code: errorCode,
    }),
    { status, headers: { "Content-Type": "application/problem+json" } },
  );
}

function buildRunJson(runId: string, workspaceId: string | null) {
  return new Response(
    JSON.stringify({
      run: {
        run_id: runId,
        workspace_id: workspaceId,
        workflow_id: "wf-01-qualification-prd",
        workflow_slug: "wf-01-qualification-prd",
        workflow_version: "1.0.0",
        execution_mode: "native_orcia",
        status: "WAITING_FINAL_ANCHOR",
        iteration: 1,
        reentry_mode: "initial",
        current_sub_step_index: 0,
        inputs: {},
        sub_step_records: [],
        trace_events: [],
        audit_trail: [],
      },
    }),
    { status: 200, headers: { "Content-Type": "application/json" } },
  );
}

beforeEach(() => {
  resetVitestApiBackend();
  clearPlatformSetupStorage();
  clearSavedActiveScopeId();
  resetBackgroundAssistantStreamForTests();
});

afterEach(() => {
  vi.restoreAllMocks();
  cleanup();
  resetAuthSessionStore();
});

describe("Story 33.2b — Process Deep-Link Hydration & 403/404 Guards", () => {
  it("hydrates /processes/runs/$runId from run.workspace_id and falls back to /lock only when 200 with workspace_id=null", async () => {
    seedWorkspaces(false);
    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const path = new URL(url, "http://localhost").pathname;
      if (path === "/api/v1/runs/run-ws-hydrated") return buildRunJson("run-ws-hydrated", WS_ALLOWED);
      if (path === "/api/v1/runs/run-null-ws") return buildRunJson("run-null-ws", null);
      if (path === "/api/v1/runs/run-null-ws/lock") {
        return new Response(JSON.stringify({ workspace_id: WS_SECOND }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return originalFetch(input, init);
    });

    const { router } = await mountPath("/processes/runs/run-ws-hydrated", "fr");
    expect(await screen.findByTestId("process-run-focus-review-page")).toBeDefined();
    fireEvent.click(screen.getByTestId("focus-review-back-to-processes-btn"));
    await waitFor(() => expect(router.state.location.pathname).toBe(`/spaces/${WS_ALLOWED}/processes`));

    cleanup();
    const { router: router2 } = await mountPath("/processes/runs/run-null-ws", "fr");
    expect(await screen.findByTestId("process-run-focus-review-page")).toBeDefined();
    fireEvent.click(screen.getByTestId("focus-review-back-to-processes-btn"));
    await waitFor(() => expect(router2.state.location.pathname).toBe(`/spaces/${WS_SECOND}/processes`));
  });

  it("fails closed on 403 and 404 from GET /api/v1/runs/{run_id} without consulting /lock or ?workspaceId=", async () => {
    seedWorkspaces(false);
    const originalFetch = globalThis.fetch;
    const seenPaths: string[] = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const path = new URL(url, "http://localhost").pathname;
      seenPaths.push(path);
      if (path === "/api/v1/runs/run-forbidden") {
        return problemJson(403, "ERR_SCOPE_ACCESS_DENIED", "Forbidden");
      }
      if (path === "/api/v1/runs/run-missing") {
        return problemJson(404, "ERR_RESOURCE_NOT_FOUND", "Not found");
      }
      return originalFetch(input, init);
    });

    const { router } = await mountPath(`/processes/runs/run-forbidden?workspaceId=${WS_ALLOWED}`, "fr");
    const guard403 = await screen.findByTestId("process-deep-link-403");
    expect(guard403.getAttribute("data-http-status")).toBe("403");
    expect(screen.queryByTestId("process-run-focus-review-page")).toBeNull();
    expect(seenPaths).not.toContain("/api/v1/runs/run-forbidden/lock");
    expect(seenPaths).not.toContain(`/api/v1/workspaces/${WS_ALLOWED}/packs`);
    fireEvent.click(screen.getByTestId("process-deep-link-back-to-cockpit"));
    await waitFor(() => expect(router.state.location.pathname).toBe("/cockpit"));

    cleanup();
    seenPaths.length = 0;
    await mountPath(`/processes/runs/run-missing?workspaceId=${WS_ALLOWED}`, "en");
    const guard404 = await screen.findByTestId("process-deep-link-404");
    expect(guard404.getAttribute("data-http-status")).toBe("404");
    expect(screen.queryByTestId("process-run-focus-review-page")).toBeNull();
    expect(seenPaths).not.toContain("/api/v1/runs/run-missing/lock");
    expect(seenPaths).not.toContain(`/api/v1/workspaces/${WS_ALLOWED}/packs`);
  });

  it("gates /processes/{vsm,studio}/* on hydration, enforces 403/404, and short-circuits cold pack-space probes", async () => {
    seedWorkspaces(true);
    const originalFetch = globalThis.fetch;
    const seenPaths: string[] = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const path = new URL(url, "http://localhost").pathname;
      seenPaths.push(path);
      if (path === `/api/v1/workspaces/${WS_FORBIDDEN}/packs`) {
        return problemJson(403, "ERR_SCOPE_ACCESS_DENIED", "Forbidden");
      }
      if (path === `/api/v1/workspaces/${WS_NOT_FOUND}/packs`) {
        return problemJson(404, "ERR_RESOURCE_NOT_FOUND", "Not found");
      }
      if (path === "/api/v1/vsm/vsm-sdlc-idea-to-prod") {
        return new Response(
          JSON.stringify({
            id: "vsm-sdlc-idea-to-prod",
            slug: "vsm-sdlc-idea-to-prod",
            title: "Chaîne SDLC",
            subtitle: "De l'idée à la prod",
            pack_id: "orcia-pack-sdlc",
            phases: [],
            nodes: [],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      return originalFetch(input, init);
    });

    // Cold hydration gate directly via ProcessDeepLinkGuardView while isHydrating=true
    const { ProcessDeepLinkGuardView } = await import(
      "../features/processes/ProcessDeepLinkGuardView"
    );
    const guardView = render(
      <I18nProvider initialLocale="fr">
        <ProcessDeepLinkGuardView
          kind="vsm"
          resourceId="vsm-sdlc-idea-to-prod"
          searchWorkspaceId={WS_FORBIDDEN}
        >
          {(wsId) => <div data-testid="guarded-child-mounted">{wsId}</div>}
        </ProcessDeepLinkGuardView>
      </I18nProvider>,
    );
    expect(screen.getByTestId("process-deep-link-hydrating")).toBeDefined();
    expect(screen.queryByTestId("guarded-child-mounted")).toBeNull();
    expect(seenPaths.filter((p) => p.includes("/vsm/"))).toHaveLength(0);
    guardView.unmount();

    seedWorkspaces(false);
    await mountPath(`/processes/vsm/vsm-sdlc-idea-to-prod?workspaceId=${WS_FORBIDDEN}`, "fr");
    expect(await screen.findByTestId("process-deep-link-403")).toBeDefined();
    expect(screen.queryByTestId("vsm-interactive-view")).toBeNull();

    cleanup();
    await mountPath(`/processes/studio/wf-01-qualification-prd?workspaceId=${WS_NOT_FOUND}`, "en");
    expect(await screen.findByTestId("process-deep-link-404")).toBeDefined();
    expect(screen.queryByTestId("workflow-five-blocks-studio-page")).toBeNull();

    // Cold deep-link without ?workspaceId= short-circuits on first Space where pack_id is active
    cleanup();
    seenPaths.length = 0;
    await mountPath("/processes/vsm/vsm-sdlc-idea-to-prod", "fr");
    expect(await screen.findByTestId("vsm-interactive-view")).toBeDefined();
    expect(seenPaths).toContain(`/api/v1/workspaces/${WS_ALLOWED}/packs`);
    expect(seenPaths).not.toContain(`/api/v1/workspaces/${WS_SECOND}/packs`);
  });

  it("fails closed on cold /processes/{vsm,studio}/* without ?workspaceId= on 403/404 and short-circuits when !packId", async () => {
    seedWorkspaces(false, true);
    const originalFetch = globalThis.fetch;
    const seenPaths: string[] = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const path = new URL(url, "http://localhost").pathname;
      seenPaths.push(path);
      if (path === "/api/v1/vsm/vsm-403") return problemJson(403, "ERR_SCOPE_ACCESS_DENIED", "Forbidden");
      if (path === "/api/v1/vsm/vsm-404") return problemJson(404, "ERR_RESOURCE_NOT_FOUND", "Not found");
      if (path === "/api/v1/workflows/v2/wf-403") return problemJson(403, "ERR_SCOPE_ACCESS_DENIED", "Forbidden");
      if (path === "/api/v1/workflows/v2/wf-404") return problemJson(404, "ERR_RESOURCE_NOT_FOUND", "Not found");
      if (path === "/api/v1/vsm/vsm-no-pack") {
        return new Response(
          JSON.stringify({ id: "vsm-no-pack", slug: "vsm-no-pack", title: "Custom", subtitle: "S", pack_id: null, phases: [], nodes: [] }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      return originalFetch(input, init);
    });

    await mountPath("/processes/vsm/vsm-403", "fr");
    expect(await screen.findByTestId("process-deep-link-403")).toBeDefined();
    expect(seenPaths.filter((p) => p.endsWith("/packs"))).toHaveLength(0);

    cleanup();
    seenPaths.length = 0;
    await mountPath("/processes/vsm/vsm-404", "en");
    expect(await screen.findByTestId("process-deep-link-404")).toBeDefined();
    expect(seenPaths.filter((p) => p.endsWith("/packs"))).toHaveLength(0);

    cleanup();
    seenPaths.length = 0;
    await mountPath("/processes/studio/wf-403", "fr");
    expect(await screen.findByTestId("process-deep-link-403")).toBeDefined();
    expect(seenPaths.filter((p) => p.endsWith("/packs"))).toHaveLength(0);

    cleanup();
    seenPaths.length = 0;
    await mountPath("/processes/studio/wf-404", "en");
    expect(await screen.findByTestId("process-deep-link-404")).toBeDefined();
    expect(seenPaths.filter((p) => p.endsWith("/packs"))).toHaveLength(0);

    // !packId short-circuits on personal space (WS_SECOND) without probing WS_ALLOWED
    cleanup();
    seenPaths.length = 0;
    await mountPath("/processes/vsm/vsm-no-pack", "fr");
    expect(await screen.findByTestId("vsm-interactive-view")).toBeDefined();
    expect(seenPaths).toContain(`/api/v1/workspaces/${WS_SECOND}/packs`);
    expect(seenPaths).not.toContain(`/api/v1/workspaces/${WS_ALLOWED}/packs`);
  });
});
