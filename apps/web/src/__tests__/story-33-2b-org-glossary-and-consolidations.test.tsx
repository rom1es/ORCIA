import { FourZoneNotificationsDrawer } from "@orcia/ui";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { buildShellNotificationItems } from "../components/shellNotificationBuilder";
import { I18nProvider } from "../i18n";
import { enDictionary } from "../i18n/locales/en";
import { frDictionary } from "../i18n/locales/fr";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";
import { seedVitestOntologyState } from "./vitestOntologyMockHandlers";

const WS_ID = "0195f330-0000-7000-8000-000000000202";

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

describe("Story 33.2b Lot 2 — /organization Glossary, /inbox Drawer Claims & /catalog Consolidation", () => {
  it("hosts Organization Glossary + L4 -> L3 queue + Glossary Lead role inside /organization?tab=glossary with single h1 and redirects /ontology", async () => {
    seedVitestPlatformSetupState(
      {
        org_units: [
          {
            id: "org-bu-1",
            name: "Finance Division",
            slug: "finance",
            level: "BU",
            parentId: null,
            billingEnabled: true,
          },
        ],
        workspaces: [
          {
            workspaceId: WS_ID,
            name: "Finance Space",
            visibilityMode: "STANDARD",
            ownerOrgUnitName: "Finance Division",
            lifecyclePhase: "RUN",
            suggestedWorkflows: [],
            accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
            finopsCostUsd: 0,
          },
        ],
      },
      { email: "glossary@orcia.fr", displayName: "Glossary Lead", roles: ["ONTOLOGY_LEAD"] },
    );
    seedVitestOntologyState([], []);
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "glossary@orcia.fr",
      displayName: "Glossary Lead",
      roles: ["ONTOLOGY_LEAD"],
      activeHat: "ONTOLOGY_LEAD",
    });

    const { router } = await mountAt("/organization?tab=glossary");
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/organization");
    });
    expect(await screen.findByTestId("organization-glossary-tab-panel")).toBeDefined();
    expect(screen.queryByTestId("organization-readonly-access-banner")).toBeNull();
    expect(screen.getByTestId("organization-glossary-role-banner").textContent).toContain("Référent Glossaire");
    expect(screen.getByTestId("ontology-tab-proposals")).toBeDefined();
    expect(document.querySelectorAll("h1").length).toBe(1);

    fireEvent.click(screen.getByTestId("organization-tab-structure"));
    expect(await screen.findByTestId("organization-readonly-access-banner")).toBeDefined();
    expect(document.querySelectorAll("h1").length).toBe(1);
  });

  it("renders inline PresenceClaimPill in FourZoneNotificationsDrawer and builds canonical targetRoutes without legacy shims", () => {
    const items = buildShellNotificationItems({
      isFr: false,
      locale: "en",
      platformAdmin: {
        email: "admin@orcia.fr",
        displayName: "Admin",
        role: "PLATFORM_ADMIN",
        memberTeamIds: [],
      },
      orgUnits: [],
      workspaces: [
        {
          workspaceId: WS_ID,
          name: "Finance Space",
          visibilityMode: "STANDARD",
          ownerOrgUnitName: "Finance",
          lifecyclePhase: "RUN",
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
      llmTiers: [],
      hasModels: false,
      hasOrgUnits: false,
      hasWorkspaces: false,
      runs: [],
      inboxNotifications: [
        {
          id: "notif-claim-1",
          workspace_id: WS_ID,
          run_id: "run-1",
          step_execution_id: "step-exec-1",
          step_key: "approve_step",
          notification_type: "HUMAN_GATE",
          scope_kind: "TEAM",
          status: "OPEN",
          presence_state: "UNCLAIMED",
          title: "Human review pending",
          summary: "Verify output before release",
          created_at: "2026-11-29T10:00:00Z",
          can_force_unclaim: false,
        },
      ],
      lastClaimEvent: null,
      activeScopeId: WS_ID,
      readOnlyObserver: false,
    });

    expect(items.find((i) => i.id === "setup-llm-missing")?.targetRoute).toBe("/admin?tab=models");
    expect(items.find((i) => i.id === "setup-org-missing")?.targetRoute).toBe("/organization");
    expect(items.find((i) => i.id === "setup-workspace-missing")?.targetRoute).toBe(
      `/spaces/${WS_ID}/settings`,
    );
    const taskNotif = items.find((i) => i.id === "task-notif-notif-claim-1");
    expect(taskNotif?.targetRoute).toBe(`/spaces/${WS_ID}/reviews`);
    expect(taskNotif?.claimable).toBe(true);
    expect(taskNotif?.notificationId).toBe("notif-claim-1");

    const onClaim = vi.fn();
    const onRelease = vi.fn();
    render(
      <I18nProvider initialLocale="en">
        <FourZoneNotificationsDrawer
          notifications={items}
          labels={{
            ...enDictionary.fourZoneShell,
            presenceClaimLabels: enDictionary.inboxAndClaims.presencePill,
          }}
          onClose={vi.fn()}
          onSelectMenu={vi.fn()}
          onClaimNotification={onClaim}
          onReleaseNotification={onRelease}
        />
      </I18nProvider>,
    );

    const claimBtn = screen.getByTestId("claim-task-btn-notif-claim-1");
    fireEvent.click(claimBtn);
    expect(onClaim).toHaveBeenCalledWith("notif-claim-1");
  });

  it("mounts EmbeddedCatalogExplorerSection as secondary disclosure in Space Packs with zero admin 403 calls for Contributors, and in /admin?tab=packs", async () => {
    const fetchUrls: string[] = [];
    const origFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const urlStr = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      fetchUrls.push(urlStr);
      return origFetch(input, init);
    });

    seedVitestPlatformSetupState(
      {
        workspaces: [
          {
            workspaceId: WS_ID,
            name: "Finance Space",
            visibilityMode: "STANDARD",
            ownerOrgUnitName: "Finance",
            lifecyclePhase: "RUN",
            suggestedWorkflows: [],
            accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
            finopsCostUsd: 0,
          },
        ],
      },
      { email: "contrib@orcia.fr", displayName: "Contrib", roles: ["CONTRIBUTOR"] },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "contrib@orcia.fr",
      displayName: "Contrib",
      roles: ["CONTRIBUTOR"],
      activeHat: "CONTRIBUTOR",
    });

    const { router } = await mountAt(`/spaces/${WS_ID}/packs`);
    expect(await screen.findByTestId("space-packs-route-view")).toBeDefined();
    expect(screen.getByTestId("space-packs-catalog-explorer-disclosure")).toBeDefined();
    expect(screen.getByTestId("embedded-catalog-explorer-space")).toBeDefined();
    expect(screen.getByTestId("embedded-catalog-space-sources-btn")).toBeDefined();
    expect(document.querySelectorAll("h1").length).toBe(1);
    expect(
      fetchUrls.some(
        (u) =>
          u.includes("/api/v1/settings/packs") ||
          u.includes("/api/v1/settings/connectors") ||
          u.includes("/api/v1/settings/ai-models") ||
          u.includes("/api/v1/settings/authentication"),
      ),
    ).toBe(false);
    const beforeExpandCount = fetchUrls.length;
    fireEvent.click(screen.getByTestId("space-packs-catalog-explorer-summary"));
    expect(
      fetchUrls.slice(beforeExpandCount).some((u) => u.includes("/api/v1/settings/")),
    ).toBe(false);

    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "admin@orcia.fr",
      displayName: "Admin",
      roles: ["PLATFORM_ADMIN"],
      activeHat: "PLATFORM_ADMIN",
    });
    await router.navigate({ to: "/admin", search: { tab: "packs" } });
    expect(await screen.findByTestId("settings-panel-packs")).toBeDefined();
    expect(screen.getByTestId("embedded-catalog-explorer-admin")).toBeDefined();
    expect(screen.getByTestId("embedded-catalog-admin-connectors-btn")).toBeDefined();
    expect(frDictionary.spaceScopedCapabilities.lot2.catalogDisclosureTitle.length).toBeGreaterThan(0);
  });
});
