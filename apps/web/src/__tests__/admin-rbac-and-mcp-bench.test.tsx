import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AdminConnectorsMcpBenchSection } from "../features/admin/connectors/AdminConnectorsMcpBenchSection";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import {
  ALL_SETTINGS_TABS,
  resetAuthSessionStore,
  resolveRequestedSettingsTabAccess,
  resolveSettingsAccess,
  useAuthSessionStore,
} from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ID = "0195f330-0000-7000-8000-000000000101";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  clearPlatformSetupStorage();
  resetAuthSessionStore();
  resetVitestApiBackend();
});

async function mountAt(path: string) {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [path] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { router };
}

describe("Story 33.2b Lot 2 — /admin per-tab RBAC, explicit 403 guard & Admin MCP Test Bench", () => {
  it("resolves visible tabs and explicit 403 access checks without silent fallback", () => {
    const adminAccess = resolveSettingsAccess({ roles: ["PLATFORM_ADMIN"] });
    expect(adminAccess.visibleTabs).toEqual(ALL_SETTINGS_TABS);
    expect(resolveRequestedSettingsTabAccess(adminAccess, null)).toEqual({
      allowed: true,
      resolvedTab: "iam",
    });

    const secopsAccess = resolveSettingsAccess({ roles: ["SECOPS"] });
    expect(secopsAccess.visibleTabs).toEqual(["iam", "connectors"]);
    expect(resolveRequestedSettingsTabAccess(secopsAccess, undefined)).toEqual({
      allowed: true,
      resolvedTab: "iam",
    });
    expect(resolveRequestedSettingsTabAccess(secopsAccess, "connectors")).toEqual({
      allowed: true,
      resolvedTab: "connectors",
    });
    for (const forbidden of ["authentication", "models", "packs", "unknown_tab"]) {
      expect(resolveRequestedSettingsTabAccess(secopsAccess, forbidden)).toEqual({
        allowed: false,
        statusCode: 403,
        requestedTab: forbidden,
      });
    }

    const contribAccess = resolveSettingsAccess({ roles: ["CONTRIBUTOR"] });
    expect(contribAccess.isReadOnlyRestricted).toBe(true);
    expect(resolveRequestedSettingsTabAccess(contribAccess, null)).toEqual({
      allowed: false,
      statusCode: 403,
      requestedTab: null,
    });
    expect(resolveRequestedSettingsTabAccess(contribAccess, "iam")).toEqual({
      allowed: false,
      statusCode: 403,
      requestedTab: "iam",
    });
  });

  it("renders explicit 403 guard for SECOPS on forbidden tabs and legacy /settings/{packs,ai-models} without silent fallback", async () => {
    seedVitestPlatformSetupState(
      {
        workspaces: [
          {
            workspaceId: WS_ID,
            name: "Space Alpha",
            visibilityMode: "STANDARD",
            ownerOrgUnitName: "Core Team",
            lifecyclePhase: "RUN",
            suggestedWorkflows: [],
            accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
            finopsCostUsd: 0,
          },
        ],
      },
      { email: "secops@orcia.test", displayName: "SecOps", roles: ["SECOPS"] },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "secops@orcia.test",
      displayName: "SecOps",
      roles: ["SECOPS"],
      activeHat: "SECOPS",
    });

    const { router } = await mountAt("/admin?tab=models");
    const forbidden = await screen.findByTestId("settings-tab-forbidden-banner");
    expect(forbidden.getAttribute("data-http-status")).toBe("403");
    expect(screen.queryByTestId("settings-panel-models")).toBeNull();
    expect(screen.queryByTestId("settings-panel-iam")).toBeNull();
    expect(screen.getByTestId("settings-forbidden-back-cockpit-btn")).toBeDefined();

    fireEvent.click(screen.getByTestId("settings-forbidden-goto-allowed-tab-btn"));
    expect(await screen.findByTestId("settings-panel-iam")).toBeDefined();

    await router.navigate({ to: "/admin", search: { tab: "packs" } });
    expect(await screen.findByTestId("settings-tab-forbidden-banner")).toBeDefined();
    expect(screen.queryByTestId("settings-panel-packs")).toBeNull();

    await router.navigate({ to: "/admin", search: { tab: "models" } });
    expect(await screen.findByTestId("settings-tab-forbidden-banner")).toBeDefined();
    expect(screen.queryByTestId("settings-panel-models")).toBeNull();
  });

  it("mounts AdminMcpTestBenchCard in /admin?tab=connectors for SECOPS wired to test-and-discover without Space MCP exposure calls, and routes sources to /spaces/$wsId/sources", async () => {
    const fetchUrls: string[] = [];
    const origFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const urlStr = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      fetchUrls.push(urlStr);
      if (urlStr.includes("/api/v1/settings/connectors/test-and-discover")) {
        return new Response(
          JSON.stringify({
            protocol: "MCP_STREAMABLE_HTTP_SSE",
            endpoint_url: "https://mcp.corp.test/sse",
            identity_mode: "SECRET_REF",
            can_activate: true,
            dry_run_audit_actor_type: "ADMIN_CONNECTION_TEST",
            dry_run_run_id: "dry-run-1",
            finops_meta_usage: {},
            steps: [
              {
                step_number: 1,
                step_code: "1_NETWORK_TLS_ANTI_SSRF",
                status: "PASS",
                detail_fr: "TLS verified",
              },
            ],
            discovered_capabilities: [
              {
                tool_name: "search_documents",
                qualification: "READ_ONLY",
                badge_fr: "Read-only",
              },
            ],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      return origFetch(input, init);
    });

    seedVitestPlatformSetupState(
      {
        workspaces: [
          {
            workspaceId: WS_ID,
            name: "Space Alpha",
            visibilityMode: "STANDARD",
            ownerOrgUnitName: "Core Team",
            lifecyclePhase: "RUN",
            suggestedWorkflows: [],
            accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
            finopsCostUsd: 0,
          },
        ],
      },
      { email: "secops@orcia.test", displayName: "SecOps", roles: ["SECOPS"] },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "secops@orcia.test",
      displayName: "SecOps",
      roles: ["SECOPS"],
      activeHat: "SECOPS",
    });

    const { router } = await mountAt("/admin?tab=connectors");
    expect(await screen.findByTestId("settings-panel-connectors")).toBeDefined();
    expect(screen.getByTestId("outbound-mcp-server-card")).toBeDefined();
    expect(screen.queryByTestId("governed-mcp-exposure-panel")).toBeNull();

    // Zero hardcoded placeholder URL when 0 datasources exist; bench run is disabled until URL is entered
    expect(document.body.textContent ?? "").not.toContain("mcp.entreprise.interne");
    const mcpUrlInput = screen.getByTestId("admin-mcp-endpoint-url-input") as HTMLInputElement;
    expect(mcpUrlInput.value).toBe("");
    const runBenchBtn = screen.getByTestId("run-test-bench-btn") as HTMLButtonElement;
    expect(runBenchBtn.disabled).toBe(true);
    expect(screen.getByTestId("admin-mcp-endpoint-empty-hint")).toBeDefined();

    fireEvent.change(mcpUrlInput, { target: { value: "https://mcp.corp.test/sse" } });
    expect(runBenchBtn.disabled).toBe(false);

    fireEvent.click(runBenchBtn);
    expect(await screen.findByTestId("test-bench-step-1")).toBeDefined();
    expect(fetchUrls.some((u) => u.includes("/api/v1/settings/connectors/test-and-discover"))).toBe(true);
    expect(fetchUrls.some((u) => u.includes("/api/v1/mcp/exposure"))).toBe(false);

    fireEvent.click(screen.getByTestId("settings-goto-workspace-sources-btn"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${WS_ID}/sources`);
    });
  });

  it("disables deported sources shortcut cleanly when workspaces list is empty", async () => {
    seedVitestPlatformSetupState(
      { workspaces: [] },
      { email: "admin@orcia.test", displayName: "Admin", roles: ["PLATFORM_ADMIN"] },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "admin@orcia.test",
      displayName: "Admin",
      roles: ["PLATFORM_ADMIN"],
      activeHat: "PLATFORM_ADMIN",
    });

    await mountAt("/admin?tab=connectors");
    const btn = (await screen.findByTestId(
      "settings-goto-workspace-sources-btn",
    )) as HTMLButtonElement;
    expect(btn.disabled).toBe(true);
  });

  it("pre-fills MCP endpoint from configured datasource when available and disables run when cleared", () => {
    render(
      <AdminConnectorsMcpBenchSection
        isFr={false}
        datasources={[
          {
            id: "ds-mcp-1",
            workspaceName: "Platform",
            alias: "mcp-gateway",
            scheme: "https",
            uri: "https://mcp.internal.example/v1",
            executionIdentity: "SERVICE_ACCOUNT",
            freshnessTtlDays: 7,
            tripartiteStatus: "ALIGNED",
          },
        ]}
        canMutate={true}
      />,
    );

    const urlInput = screen.getByTestId("admin-mcp-endpoint-url-input") as HTMLInputElement;
    const runBtn = screen.getByTestId("run-test-bench-btn") as HTMLButtonElement;
    expect(urlInput.value).toBe("https://mcp.internal.example/v1");
    expect(runBtn.disabled).toBe(false);

    fireEvent.change(urlInput, { target: { value: "   " } });
    expect(runBtn.disabled).toBe(true);
    expect(screen.getByTestId("admin-mcp-endpoint-empty-hint")).toBeDefined();
  });
});
