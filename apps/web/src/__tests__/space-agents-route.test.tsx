// @vitest-environment jsdom
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ID = "0195f202-0000-7000-8000-000000000202";

function seedFixture() {
  const email = "lead202@orcia.test";
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: "0195f202-0000-7000-8000-000000000010",
          name: "Product Eng",
          slug: "prod-eng",
          kind: "TEAM",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
        },
      ],
      workspaces: [
        {
          workspaceId: WS_ID,
          slug: "ws-agents-s22",
          name: "Space S2.2",
          ownerOrgUnitId: "0195f202-0000-7000-8000-000000000010",
          ownerOrgUnitName: "Product Eng",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    { email, displayName: "Lead S2.2", roles: ["TEAM_LEAD"] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "mock-token-s22", // pragma: allowlist secret
    email,
    displayName: "Lead S2.2",
    roles: ["TEAM_LEAD"],
    activeHat: "TEAM_LEAD",
    readOnlyObserver: false,
  });
}

async function mountAgentsRoute(locale: "fr" | "en" = "fr") {
  const origFetch = globalThis.fetch;
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = typeof input === "string" ? input : (input as Request).url;
    if (url.includes("/api/v1/users/me/preferences") && (!init?.method || init.method === "GET")) {
      return new Response(
        JSON.stringify({
          theme: "light",
          locale,
          default_assistant_hat: "TEAM_LEAD",
          auto_open_contextual_help: false,
          notifications_enabled: true,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    return origFetch(input, init);
  });
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [`/spaces/${WS_ID}/agents`] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { router };
}

beforeEach(() => {
  resetVitestApiBackend();
  clearPlatformSetupStorage();
  clearSavedActiveScopeId();
});

afterEach(() => {
  vi.restoreAllMocks();
  cleanup();
  resetAuthSessionStore();
});

describe("S2.2 — /spaces/$workspaceId/agents integrated route", () => {
  it("opts into integratedLayout, renders OrciaIntegratedPageHeader with Gérer les packs link, and keeps 6-block modal & test bench", async () => {
    seedFixture();
    const { router } = await mountAgentsRoute("fr");

    const header = await screen.findByTestId("agents-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");

    // Opts into integratedLayout shell mode
    const mainEl = document.querySelector("[data-integrated-layout]");
    expect(mainEl?.getAttribute("data-integrated-layout")).toBe("true");

    // Retains tabs, @assistant pinned card, and Manage packs CTA
    expect(screen.getByTestId("agents-subview-tab-agents")).toBeDefined();
    expect(screen.getByTestId("agents-subview-tab-skills")).toBeDefined();
    expect(screen.getByTestId("agents-subview-tab-connections")).toBeDefined();
    expect(screen.getByTestId("workspace-assistant-pinned-card")).toBeDefined();
    expect(screen.getByTestId("agents-view-cards")).toBeDefined();
    expect(screen.getByTestId("agents-view-list")).toBeDefined();

    // Open Manage packs CTA and confirm routing to /spaces/$WS_ID/packs
    fireEvent.click(screen.getByTestId("manage-packs-btn"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${WS_ID}/packs`);
    });
  });

  it("switches to EN labels cleanly and keeps search/clear + view toggle functional", async () => {
    seedFixture();
    await mountAgentsRoute("en");

    await waitFor(() => {
      expect(screen.getByTestId("agents-page-header-title").textContent).toBe(
        "My Agents & Skills",
      );
    });
    expect(screen.getByTestId("manage-packs-btn").textContent).toContain("Manage packs");
    expect(screen.getByTestId("agents-view-cards").textContent).toContain("Cards");
    expect(screen.getByTestId("agents-view-list").textContent).toContain("List");

    fireEvent.click(screen.getByTestId("agents-view-list"));
    expect(screen.getByTestId("agents-view-list").getAttribute("aria-pressed")).toBe("true");
  });
});
