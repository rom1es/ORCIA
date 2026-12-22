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

const WS_ID = "0195f201-0000-7000-8000-000000000201";

function seedFixture(roles: readonly string[] = ["TEAM_LEAD"]) {
  const email = "lead201@orcia.test";
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: "0195f201-0000-7000-8000-000000000010",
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
          slug: "ws-packs-s21",
          name: "Space S2.1",
          ownerOrgUnitId: "0195f201-0000-7000-8000-000000000010",
          ownerOrgUnitName: "Product Eng",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    { email, displayName: "Lead S2.1", roles: [...roles] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "mock-token-s21", // pragma: allowlist secret
    email,
    displayName: "Lead S2.1",
    roles: [...roles],
    activeHat: roles[0] ?? "CONTRIBUTOR",
    readOnlyObserver: false,
  });
}

async function mountPacksRoute(locale: "fr" | "en" = "fr") {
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
  const history = createMemoryHistory({ initialEntries: [`/spaces/${WS_ID}/packs`] });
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

describe("S2.1 — Space Packs Route Integration (E02-REQ-01 & E02-REQ-02)", () => {
  it("renders OrciaIntegratedPageHeader in integratedLayout without redundant badge, with tabs, search, Cards/List switcher, runtime badges, and collapsible catalog", async () => {
    seedFixture(["TEAM_LEAD"]);
    await mountPacksRoute("fr");

    const main = await screen.findByTestId("four-zone-central-workspace");
    expect(main.getAttribute("data-integrated-layout")).toBe("true");

    const header = await screen.findByTestId("space-packs-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(document.querySelectorAll("h1").length).toBe(1);
    expect(screen.queryByTestId("space-packs-badge")).toBeNull();
    expect(screen.getByTestId("space-packs-plugin-tier-badges")).toBeDefined();

    // Tabs + active counter
    expect(screen.getByTestId("workspace-packs-tab-all")).toBeDefined();
    expect(screen.getByTestId("workspace-packs-tab-active")).toBeDefined();
    expect(screen.getByTestId("workspace-packs-tab-available")).toBeDefined();
    expect(screen.getByTestId("workspace-packs-active-counter").textContent).toContain("1 / 2");

    // Search + List switcher
    const search = screen.getByTestId("workspace-packs-search-input");
    fireEvent.change(search, { target: { value: "sdlc" } });
    expect(screen.getByTestId("workspace-pack-row-sdlc")).toBeDefined();
    fireEvent.click(screen.getByTestId("workspace-packs-search-clear"));

    fireEvent.click(screen.getByTestId("workspace-packs-view-list"));
    expect(screen.getByTestId("workspace-packs-table")).toBeDefined();
    fireEvent.click(screen.getByTestId("workspace-packs-view-cards"));
    expect(screen.queryByTestId("workspace-packs-table")).toBeNull();

    // Styled collapsible catalog header keeps 4-layer catalog mounted
    const disclosure = screen.getByTestId("space-packs-catalog-explorer-disclosure");
    const summaryBtn = screen.getByTestId("space-packs-catalog-explorer-summary");
    expect(disclosure.tagName).toBe("SECTION");
    expect(summaryBtn.getAttribute("aria-expanded")).toBe("false");
    expect(screen.getByTestId("embedded-catalog-explorer-space")).toBeDefined();

    fireEvent.click(summaryBtn);
    expect(summaryBtn.getAttribute("aria-expanded")).toBe("true");
  });

  it("preserves activation, priority reorder, and PackSlotBindingDrawer in EN locale", async () => {
    seedFixture(["TEAM_LEAD"]);
    await mountPacksRoute("en");

    const toggleSdlc = (await screen.findByTestId("workspace-pack-toggle-sdlc")) as HTMLButtonElement;
    fireEvent.click(toggleSdlc);

    await waitFor(() => {
      expect(screen.getByTestId("workspace-packs-active-counter").textContent).toContain("2 / 2");
    });

    // Priority move up/down visible and functional when >= 2 active packs
    const moveBtn = screen.queryByTestId("workspace-pack-move-up-sdlc") ??
      screen.queryByTestId("workspace-pack-move-down-sdlc");
    expect(moveBtn).not.toBeNull();
    fireEvent.click(moveBtn!);

    await waitFor(() => {
      expect(screen.getByTestId("workspace-packs-status-banner")).toBeDefined();
    });

    // Open PackSlotBindingDrawer
    fireEvent.click(screen.getByTestId("workspace-pack-slots-btn-sdlc"));
    expect(await screen.findByTestId("pack-slot-drawer-cancel-btn")).toBeDefined();
    fireEvent.click(screen.getByTestId("pack-slot-drawer-cancel-btn"));

    // Verify EN labels rendered
    await waitFor(() => {
      expect(screen.getByTestId("workspace-packs-tab-all").textContent).toContain("All");
    });
    expect(screen.getByTestId("workspace-packs-view-cards").textContent).toContain("Cards");
    expect(screen.getByTestId("workspace-packs-view-list").textContent).toContain("List");
  });
});
